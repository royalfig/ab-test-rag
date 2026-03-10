# A/B Testing a RAG Pipeline with GrowthBook

A full-stack demo that uses [GrowthBook](https://www.growthbook.io/) to A/B test different retrieval strategies in a RAG (Retrieval-Augmented Generation) pipeline. Built with LangGraph, FastAPI, and React.

The app answers questions about 20 years of stock market data. Each user session is randomly assigned one of three retrieval strategies via a GrowthBook feature flag, and key metrics (latency, relevance feedback, conversation depth) are tracked back to GrowthBook for experiment analysis.

![Demo screenshot](https://github.com/user-attachments/assets/placeholder.png)

## Retrieval strategies

The feature flag `rag-retrieval-strategy` assigns each session one of these strategies:

### Semantic (variation 0 — control)

Pure vector similarity search. The user's query is embedded with OpenAI's `text-embedding-3-small` model and matched against a FAISS index of ~250k stock-day documents. This works well for natural-language questions ("How did tech stocks perform last year?") but can miss specific tickers or dates that don't appear in the nearest embedding neighbors.

### Keyword (variation 1)

Direct ticker and date matching on the raw pandas DataFrame. The query is scanned for ticker symbols (e.g. `AAPL`, `TSLA`) and year references (e.g. `2023`), and matching rows are returned sorted by date. Fast and precise for structured queries ("AAPL closing price in January 2024") but poor at understanding semantic intent or answering vague questions.

### Hybrid (variation 2)

Keyword pre-filter followed by semantic reranking. First, keyword matching narrows the document pool to relevant tickers/dates. Then, those candidates are re-embedded and ranked by cosine similarity to the query. This combines the precision of keyword search with the relevance ranking of semantic search — the hypothesis is that it outperforms both individual strategies.

All three strategies include special handling for aggregate queries (e.g. "What was AAPL's all-time high?") that require broad historical coverage rather than a handful of nearest neighbors.

## Project structure

```
server.py              FastAPI backend (POST /api/chat, POST /api/feedback, GET /api/health)
rag_graph.py           LangGraph StateGraph: rewrite → retrieve → generate
indexer.py             CSV → Documents → FAISS index (cached to disk after first build)
gb_config.py           GrowthBook SDK integration + event tracking
seed_events.py         Script to generate mock experiment data for testing

frontend/
  src/App.tsx          React chat UI with ticker sidebar
  src/ChartBlock.tsx   Renders inline charts from LLM responses
  src/constants.ts     Ticker catalogue and strategy metadata
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- An [OpenAI API key](https://platform.openai.com/api-keys) (for embeddings and chat)
- A [GrowthBook](https://www.growthbook.io/) account (free tier works)

## GrowthBook setup

1. **Create an SDK connection** for Python in your GrowthBook project. Note the **client key** (starts with `sdk-`).

2. **Create a feature flag** called `rag-retrieval-strategy`:
   - Type: `String`
   - Default value: `semantic`

3. **Create an experiment** on the flag with 3 variations:
   - Variation 0: `semantic` (control)
   - Variation 1: `keyword`
   - Variation 2: `hybrid`

4. **Enable the flag** in your target environment (e.g. production) and **start the experiment**.

5. **Create metrics** (optional — needed to analyze results). The app tracks these events to GrowthBook's managed warehouse:

   | Metric | Event name | Type | Value |
   |--------|-----------|------|-------|
   | Query Latency | `query_latency_ms` | Mean | `properties_json.latency_ms` |
   | Retrieval Time | `retrieval_time_ms` | Mean | `properties_json.retrieval_ms` |
   | Positive Feedback Rate | `response_feedback_up` | Proportion | (count of events) |
   | Conversation Depth | `conversation_depth` | Mean | `properties_json.depth` |

## Quick start

```bash
# 1. Clone and install Python dependencies
git clone <repo-url> && cd ab-test-rag
uv sync            # or: pip install -e .

# 2. Install frontend dependencies
cd frontend && npm install && cd ..

# 3. Configure environment variables
cp .env.example .env
# Edit .env and set:
#   OPENAI_API_KEY=sk-...
#   GROWTHBOOK_CLIENT_KEY=sdk-...

# 4. Start the backend (first run builds the FAISS index — takes a few minutes)
uv run python server.py

# 5. Start the frontend (in a second terminal)
cd frontend && npm run dev
```

- **Backend**: http://localhost:8000 (Swagger docs at `/docs`)
- **Frontend**: http://localhost:5173

## Seeding mock data

To populate your GrowthBook experiment with sample data without running real queries:

```bash
# Preview the events that would be sent
GROWTHBOOK_CLIENT_KEY=sdk-xxx python seed_events.py --dry-run

# Send 200 mock user sessions (default)
GROWTHBOOK_CLIENT_KEY=sdk-xxx python seed_events.py

# Send 500 mock user sessions
GROWTHBOOK_CLIENT_KEY=sdk-xxx python seed_events.py --users 500
```

The seed script generates realistic metric distributions across all three variations, with the hybrid strategy performing slightly better — so the experiment has something to detect.

## How tracking works

This demo sends events directly to GrowthBook's [managed-warehouse ingestion API](https://docs.growthbook.io/warehouses/managed) (`us1.gb-ingest.com/track`). The payload format mirrors the JS SDK's `growthbookTrackingPlugin`:

```json
[{
  "event_name": "Experiment Viewed",
  "properties_json": { "experimentId": "...", "variationId": "..." },
  "session_id": "abc-123",
  "device_id": "abc-123",
  "sdk_language": "python",
  "sdk_version": "2.1.4",
  "context_json": {}
}]
```

Two integration points in `gb_config.py`:

- **`_on_experiment_viewed`** — Synchronous callback registered with the GrowthBook SDK. Fires whenever a user is bucketed into an experiment. Schedules an async HTTP POST as a background task.
- **`log_metric`** — Async function called from the FastAPI endpoints to track custom events (query latency, feedback, conversation depth).

## API

**POST /api/chat**

```json
{
  "message": "How did AAPL perform in 2023?",
  "session_id": "abc-123",
  "history": []
}
```

Response:

```json
{
  "response": "Based on the data...",
  "strategy": "hybrid",
  "sources": [{ "ticker": "AAPL", "date": "2023-12-29", "close": 192.53 }],
  "retrieval_time_ms": 245.3,
  "generation_time_ms": 1250.7,
  "total_time_ms": 1502.1
}
```

**POST /api/feedback**

```json
{
  "session_id": "abc-123",
  "message_id": "msg-1",
  "rating": "up",
  "message_count": 3
}
```

## Tech stack

- **Backend**: Python, FastAPI, LangGraph, LangChain, FAISS, OpenAI, GrowthBook Python SDK
- **Frontend**: React, Vite, Tailwind CSS, GrowthBook JS SDK
- **Data**: 20 years of daily OHLCV data for ~50 major global stocks
