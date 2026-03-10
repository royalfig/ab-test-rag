"""
Seed script: generates mock experiment exposures and metric events
for the RAG Retrieval Strategy A/B test, then sends them to
GrowthBook's managed-warehouse ingestion API.

Usage:
    GROWTHBOOK_CLIENT_KEY=sdk-xxx python seed_events.py [--users 200] [--dry-run]

Each simulated user:
  1. Gets assigned a variation (semantic / keyword / hybrid)
  2. Fires an "Experiment Viewed" event
  3. Fires metric events (query_completed, query_latency_ms,
     retrieval_time_ms, response_feedback, conversation_depth)
     with realistic random values — skewed so that "hybrid" performs
     slightly better, giving the experiment something to detect.
"""

import argparse
import asyncio
import json
import os
import random
import uuid

import httpx

# ── Config ──────────────────────────────────────────────────────────
CLIENT_KEY = os.getenv("GROWTHBOOK_CLIENT_KEY", "")
INGEST_URL = os.getenv("GROWTHBOOK_INGEST_URL", "https://us1.gb-ingest.com/track")
SDK_VERSION = "2.1.4"

EXPERIMENT_KEY = "rag-retrieval-strategy-test"
VARIATIONS = [
    {"key": "0", "value": "semantic",  "name": "Semantic (Control)"},
    {"key": "1", "value": "keyword",   "name": "Keyword"},
    {"key": "2", "value": "hybrid",    "name": "Hybrid"},
]

# How many events to batch per HTTP request (ingestion API limit is 100)
BATCH_SIZE = 50


# ── Realistic metric distributions per variation ────────────────────
# Each key maps to (mean, stddev) — hybrid is tuned to be slightly better

LATENCY_MS = {
    "semantic":  (850, 200),
    "keyword":   (400, 100),
    "hybrid":    (650, 150),
}

RETRIEVAL_MS = {
    "semantic":  (500, 120),
    "keyword":   (150, 50),
    "hybrid":    (350, 90),
}

GENERATION_MS = {
    "semantic":  (350, 80),
    "keyword":   (250, 60),
    "hybrid":    (300, 70),
}

# Probability the user gives thumbs-up (vs thumbs-down)
THUMBS_UP_RATE = {
    "semantic":  0.60,
    "keyword":   0.50,
    "hybrid":    0.72,
}

# Conversation depth (mean, stddev)
CONV_DEPTH = {
    "semantic":  (3.5, 1.5),
    "keyword":   (2.8, 1.2),
    "hybrid":    (4.2, 1.8),
}


def clamp(val, lo, hi):
    return max(lo, min(hi, val))


def make_event(event_name, *, properties=None, session_id=None, context=None):
    """Build a single event in the flat JS-SDK payload shape."""
    return {
        "event_name": event_name,
        "properties_json": properties or {},
        **({"session_id": session_id} if session_id else {}),
        "sdk_language": "python",
        "sdk_version": SDK_VERSION,
        "context_json": context or {},
    }


def generate_user_events(session_id: str, variation: dict) -> list[dict]:
    """Generate a full set of events for one simulated user session."""
    strategy = variation["value"]
    events = []

    # 1. Experiment Viewed
    events.append(make_event(
        "Experiment Viewed",
        properties={
            "experimentId": EXPERIMENT_KEY,
            "variationId": variation["key"],
            "hashAttribute": "id",
            "hashValue": session_id,
        },
        session_id=session_id,
    ))

    # 2. query_completed  (with all latency sub-metrics)
    latency = clamp(random.gauss(*LATENCY_MS[strategy]), 100, 3000)
    retrieval = clamp(random.gauss(*RETRIEVAL_MS[strategy]), 30, 2000)
    generation = clamp(random.gauss(*GENERATION_MS[strategy]), 50, 1500)

    events.append(make_event(
        "query_completed",
        properties={
            "latency_ms": round(latency),
            "retrieval_ms": round(retrieval),
            "generation_ms": round(generation),
        },
        session_id=session_id,
    ))

    # 3. query_latency_ms
    events.append(make_event(
        "query_latency_ms",
        properties={"latency_ms": round(latency)},
        session_id=session_id,
    ))

    # 4. retrieval_time_ms
    events.append(make_event(
        "retrieval_time_ms",
        properties={"retrieval_ms": round(retrieval)},
        session_id=session_id,
    ))

    # 5. response_feedback_up / response_feedback_down  (some users don't leave feedback)
    if random.random() < 0.7:  # 70% leave feedback
        is_positive = random.random() < THUMBS_UP_RATE[strategy]
        event_name = "response_feedback_up" if is_positive else "response_feedback_down"
        depth = clamp(round(random.gauss(*CONV_DEPTH[strategy])), 1, 15)
        events.append(make_event(
            event_name,
            properties={
                "message_count": depth,
            },
            session_id=session_id,
        ))

    # 6. conversation_depth
    depth = clamp(round(random.gauss(*CONV_DEPTH[strategy])), 1, 15)
    events.append(make_event(
        "conversation_depth",
        properties={"depth": depth},
        session_id=session_id,
    ))

    return events


async def send_batch(client: httpx.AsyncClient, events: list[dict]) -> bool:
    """POST a batch of events to the ingestion API. Returns True on success."""
    url = f"{INGEST_URL}?client_key={CLIENT_KEY}"
    try:
        resp = await client.post(url, json=events, timeout=10)
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"  ✗ batch failed ({len(events)} events): {e}")
        return False


async def main():
    parser = argparse.ArgumentParser(description="Seed mock GrowthBook events")
    parser.add_argument("--users", type=int, default=200, help="Number of simulated users (default: 200)")
    parser.add_argument("--dry-run", action="store_true", help="Print events without sending")
    args = parser.parse_args()

    if not CLIENT_KEY and not args.dry_run:
        print("Error: set GROWTHBOOK_CLIENT_KEY env var (or use --dry-run)")
        return

    print(f"Generating events for {args.users} users across 3 variations…")

    all_events: list[dict] = []
    variation_counts = {v["value"]: 0 for v in VARIATIONS}

    for _ in range(args.users):
        session_id = str(uuid.uuid4())
        variation = random.choice(VARIATIONS)
        variation_counts[variation["value"]] += 1
        all_events.extend(generate_user_events(session_id, variation))

    print(f"  Variation split: {variation_counts}")
    print(f"  Total events: {len(all_events)}")

    if args.dry_run:
        # Print first user's events as a sample
        sample = all_events[:6]
        print("\nSample events (first user):")
        print(json.dumps(sample, indent=2))
        return

    # Send in batches
    sent = 0
    failed = 0
    async with httpx.AsyncClient(headers={"Content-Type": "application/json"}) as client:
        for i in range(0, len(all_events), BATCH_SIZE):
            batch = all_events[i : i + BATCH_SIZE]
            ok = await send_batch(client, batch)
            if ok:
                sent += len(batch)
            else:
                failed += len(batch)
            # Respect rate limit (1 req/sec)
            if i + BATCH_SIZE < len(all_events):
                await asyncio.sleep(1.1)

    print(f"\nDone! Sent {sent} events, {failed} failed.")


if __name__ == "__main__":
    asyncio.run(main())
