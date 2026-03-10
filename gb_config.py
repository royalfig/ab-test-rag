"""
GrowthBook Configuration

Handles A/B testing feature flags and metric tracking using
the async GrowthBookClient.  Experiment-viewed and custom events
are sent to GrowthBook's managed-warehouse ingestion API
(us1.gb-ingest.com/track) via httpx.

The feature flag "rag-retrieval-strategy" controls which retrieval
strategy each session gets: "semantic", "keyword", or "hybrid".

See: https://docs.growthbook.io/lib/python
"""

import asyncio
import logging
import os
import uuid

import httpx

from growthbook import (
    GrowthBookClient,
    Options,
    UserContext,
)


logger = logging.getLogger(__name__)

# SDK version for tracking payloads
try:
    import growthbook as _gb_mod
    _SDK_VERSION = getattr(_gb_mod, "__version__", "unknown")
except Exception:
    _SDK_VERSION = "unknown"

# Read config once at import time
_API_HOST = os.getenv("GROWTHBOOK_API_HOST", "https://cdn.growthbook.io")
_CLIENT_KEY = os.getenv("GROWTHBOOK_CLIENT_KEY", "")
_INGEST_URL = os.getenv(
    "GROWTHBOOK_INGEST_URL",
    "https://us1.gb-ingest.com/track",
)

# Top-level attribute keys the JS SDK pulls out of attributes
# (everything else goes into context_json)
_TOP_LEVEL_KEYS = {"user_id", "device_id", "anonymous_id", "id", "page_id", "session_id"}

# Shared httpx client for sending events (created in initialize(), closed in close())
_http_client: httpx.AsyncClient | None = None

# Shared GrowthBook client (set by initialize(), cleared by close())
_client: GrowthBookClient | None = None


# ── Payload helpers ──────────────────────────────────────────────────

def _build_event_payload(
    event_name: str,
    *,
    properties: dict | None = None,
    attributes: dict | None = None,
) -> dict:
    """
    Build a single event in the flat payload shape expected by the
    GrowthBook managed-warehouse ingestion API.

    This mirrors the JS SDK's getEventPayload() from
    @growthbook/growthbook/plugins/growthbook-tracking:

        { event_name, properties_json, session_id, device_id, ...,
          sdk_language, sdk_version, context_json }

    Attributes matching _TOP_LEVEL_KEYS are promoted to the top level;
    everything else goes into context_json.
    """
    attrs = dict(attributes or {})
    top_level = {}
    context = {}

    for k, v in attrs.items():
        if k in _TOP_LEVEL_KEYS:
            top_level[k] = v
        else:
            context[k] = v

    # JS SDK maps id/anonymous_id → device_id as a fallback
    if "device_id" not in top_level:
        top_level["device_id"] = (
            top_level.pop("anonymous_id", None) or top_level.pop("id", None)
        )
    else:
        top_level.pop("anonymous_id", None)
        top_level.pop("id", None)

    return {
        "event_name": event_name,
        "properties_json": properties or {},
        # Only include top-level keys that have a value
        **{k: v for k, v in top_level.items() if v is not None},
        "sdk_language": "python",
        "sdk_version": _SDK_VERSION,
        "context_json": context,
    }


async def _post_events(events: list[dict]) -> None:
    """POST one or more events to the ingestion API. Fails silently."""
    if _http_client is None:
        logger.warning("httpx client not initialized; skipping event post")
        return
    url = f"{_INGEST_URL}?client_key={_CLIENT_KEY}"
    try:
        resp = await _http_client.post(url, json=events, timeout=5)
        resp.raise_for_status()
    except Exception as e:
        logger.warning("Failed to post %d event(s): %s", len(events), e)


# ── Tracking callback (sync, called by the SDK) ─────────────────────

def _on_experiment_viewed(experiment, result, user_context=None) -> None:
    """
    Tracking callback fired whenever a user is bucketed into an experiment.

    The SDK calls this synchronously, so we schedule the async HTTP POST
    as a background task on the running event loop.
    """
    attributes = dict(user_context.attributes) if user_context else {}

    event = _build_event_payload(
        "Experiment Viewed",
        properties={
            "experimentId": experiment.key,
            "variationId": result.key,
            "hashAttribute": result.hashAttribute,
            "hashValue": result.hashValue,
        },
        attributes=attributes,
    )

    logger.debug("Tracking experiment %s / variation %s", experiment.key, result.key)

    # Schedule the async POST without blocking
    try:
        asyncio.get_running_loop().create_task(_post_events([event]))
    except RuntimeError:
        logger.warning("No running event loop; skipping tracking for %s", experiment.key)


# ── Public API ───────────────────────────────────────────────────────

async def initialize() -> bool:
    """Initialize the GrowthBook client. Safe to call multiple times (no-op if already initialized)."""
    global _client, _http_client
    if _client is not None:
        return True

    _http_client = httpx.AsyncClient(
        headers={"Content-Type": "application/json"},
    )

    options = Options(
        api_host=_API_HOST,
        client_key=_CLIENT_KEY,
        on_experiment_viewed=_on_experiment_viewed,
    )
    client = GrowthBookClient(options)

    try:
        success = await client.initialize()
        if not success:
            logger.error("Failed to initialize GrowthBook client")
            return False
        _client = client
        logger.info("GrowthBook client initialized successfully")
        return True
    except Exception as e:
        logger.error("Error initializing GrowthBook client: %s", e)
        return False


async def close() -> None:
    """Close the GrowthBook client and httpx session. Safe to call when not initialized."""
    global _client, _http_client
    if _client is not None:
        try:
            await _client.close()
            logger.info("GrowthBook client closed successfully")
        except Exception as e:
            logger.warning("Error closing GrowthBook client: %s", e)
        _client = None
    if _http_client is not None:
        try:
            await _http_client.aclose()
        except Exception as e:
            logger.warning("Error closing httpx client: %s", e)
        _http_client = None


async def get_rag_strategy(session_id: str) -> str:
    """
    Get the retrieval strategy for a given session from GrowthBook.

    The session_id is used as the user identifier for consistent bucketing.
    Returns "semantic", "keyword", or "hybrid".
    """
    if _client is None:
        raise RuntimeError("GrowthBook client is not initialized; call gb_config.initialize() first")

    user = UserContext(attributes={"id": session_id, "session_id": session_id})
    strategy = await _client.get_feature_value("rag-retrieval-strategy", "hybrid", user)
    logger.debug("rag-retrieval-strategy for %s: %s", session_id[:8], strategy)
    return strategy


async def log_metric(
    event_name: str,
    *,
    properties: dict | None = None,
    attributes: dict | None = None,
) -> None:
    """
    Send a custom metric event to GrowthBook's ingestion API.

    Uses the same flat payload shape as the JS SDK's tracking plugin.
    """
    event = _build_event_payload(event_name, properties=properties, attributes=attributes)
    await _post_events([event])
    logger.debug("Logged metric %r", event_name)


# ── Standalone demo ──────────────────────────────────────────────────

async def _main() -> None:
    """Quick check: initialize, get a feature value, then close."""
    logging.basicConfig(level=logging.DEBUG)
    ok = await initialize()
    if not ok:
        return
    try:
        session_id = str(uuid.uuid4())
        strategy = await get_rag_strategy(session_id)
        print(f"rag-retrieval-strategy for {session_id[:8]}...: {strategy}")
    finally:
        await close()


if __name__ == "__main__":
    asyncio.run(_main())
