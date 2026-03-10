"""
LangGraph RAG Pipeline

Implements a state graph with retrieve and generate nodes.
Supports three retrieval strategies controlled by GrowthBook:
- semantic: Pure FAISS vector similarity search
- keyword: Ticker/date matching on pandas DataFrame
- hybrid: Keyword pre-filter + semantic rerank
"""

import logging
import time
from typing import Any
import re

import numpy as np
import pandas as pd
import faiss
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langgraph.graph import StateGraph, START, END
from typing_extensions import TypedDict

logger = logging.getLogger(__name__)

# Queries that need broad historical data (min/max/worst/best/all-time etc.)
_AGGREGATE_PATTERN = re.compile(
    r'\b(worst|best|highest|lowest|minimum|maximum|min|max|all[- ]?time|'
    r'peak|bottom|record|range|history|overview|summary|average|median|'
    r'compar(?:e|ed|ing|ison)|vs|versus)\b',
    re.IGNORECASE,
)


class RAGState(TypedDict):
    """State for the RAG graph."""
    query: str                       # original user message
    rewritten_query: str             # standalone query after coreference resolution
    history: list[dict]              # conversation history [{"role": ..., "content": ...}]
    strategy: str
    retrieved_docs: list[Document]
    response: str
    retrieval_time_ms: float
    generation_time_ms: float


class RAGGraph:
    """LangGraph RAG pipeline with multiple retrieval strategies."""

    def __init__(
        self,
        faiss_index: faiss.IndexFlatL2,
        documents: list[Document],
        dataframe: pd.DataFrame,
    ):
        self.faiss_index = faiss_index
        self.documents = documents
        self.dataframe = dataframe

        # Build a ticker -> document indices lookup for keyword search
        self._ticker_doc_map: dict[str, list[int]] = {}
        for i, doc in enumerate(documents):
            ticker = doc.metadata.get("ticker", "")
            self._ticker_doc_map.setdefault(ticker, []).append(i)

        self.embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0.3)

        self.graph = self._build_graph()

    def _build_graph(self):
        """Build the LangGraph state graph."""
        workflow = StateGraph(RAGState)

        workflow.add_node("rewrite", self._rewrite_node)
        workflow.add_node("retrieve", self._retrieve_node)
        workflow.add_node("generate", self._generate_node)

        workflow.add_edge(START, "rewrite")
        workflow.add_edge("rewrite", "retrieve")
        workflow.add_edge("retrieve", "generate")
        workflow.add_edge("generate", END)

        return workflow.compile()

    # ── Helpers ────────────────────────────────────────────────────────

    # Short tickers that commonly appear as substrings of English words.
    # These require word-boundary matching rather than simple substring search.
    _SHORT_TICKERS = {"V", "GE", "MA", "MU", "HD", "KO", "PG", "CAT", "LLY", "BAC", "TM"}

    def _detect_tickers(self, query: str) -> list[str]:
        """
        Find ticker symbols mentioned in the query.

        Uses word-boundary regex for short/ambiguous tickers (V, GE, MA, etc.)
        to avoid false positives like 'average' → V+GE or 'summary' → MA.
        Longer tickers (AAPL, MSFT, NVDA, etc.) are safe with substring matching.
        """
        q = query.upper()
        found = []
        for t in self._ticker_doc_map:
            if t in self._SHORT_TICKERS:
                # Require word boundaries for short tickers
                if re.search(rf'\b{re.escape(t)}\b', q):
                    found.append(t)
            else:
                if t in q:
                    found.append(t)
        return found

    def _detect_years(self, query: str) -> set[int]:
        """Find year references in the query."""
        return {int(y) for y in re.findall(r'\b(20[0-2]\d)\b', query)}

    def _is_aggregate_query(self, query: str) -> bool:
        """Check if query needs broad historical coverage."""
        return bool(_AGGREGATE_PATTERN.search(query))

    def _choose_top_k(self, query: str, base_k: int = 15) -> int:
        """Dynamically choose top_k based on query type."""
        if self._is_aggregate_query(query):
            # Aggregate queries need more data
            tickers = self._detect_tickers(query)
            years = self._detect_years(query)
            # ~50 docs per ticker, more if no year filter
            per_ticker = 60 if not years else 30
            k = max(per_ticker * max(len(tickers), 1), 60)
            return min(k, 200)  # cap to keep context reasonable
        return base_k

    def _balanced_select(self, per_ticker: dict[str, list[Document]], top_k: int) -> list[Document]:
        """
        Round-robin select from per-ticker buckets so each ticker gets
        roughly equal representation in the final result set.
        """
        tickers = list(per_ticker.keys())
        if not tickers:
            return []

        per = max(top_k // len(tickers), 1)
        result: list[Document] = []
        for t in tickers:
            result.extend(per_ticker[t][:per])

        # Fill remaining slots from longest buckets
        remaining = top_k - len(result)
        if remaining > 0:
            for t in tickers:
                for doc in per_ticker[t][per:]:
                    if len(result) >= top_k:
                        break
                    result.append(doc)

        return result[:top_k]

    def _docs_from_df_rows(self, df_slice: pd.DataFrame) -> list[Document]:
        """Convert DataFrame rows directly to Documents (bypasses FAISS)."""
        docs = []
        for _, row in df_slice.iterrows():
            date_str = row["Date"].strftime("%Y-%m-%d") if hasattr(row["Date"], "strftime") else str(row["Date"])[:10]
            ticker = row["Ticker"]
            vol_m = row["Volume"] / 1_000_000
            text = (
                f"On {date_str}, {ticker} opened at ${row['Open']:.2f}, "
                f"closed at ${row['Close']:.2f} "
                f"(high: ${row['High']:.2f}, low: ${row['Low']:.2f}) "
                f"with volume of {vol_m:.1f}M shares."
            )
            docs.append(Document(
                page_content=text,
                metadata={
                    "date": date_str,
                    "ticker": ticker,
                    "open": float(row["Open"]),
                    "high": float(row["High"]),
                    "low": float(row["Low"]),
                    "close": float(row["Close"]),
                    "volume": float(row["Volume"]),
                },
            ))
        return docs

    def _retrieve_via_dataframe(self, query: str, top_k: int) -> list[Document]:
        """
        Direct DataFrame retrieval for aggregate queries.
        Samples evenly across the date range to give the LLM a full picture.
        """
        mentioned = self._detect_tickers(query)
        years = self._detect_years(query)

        df = self.dataframe.copy()

        # Filter tickers
        if mentioned:
            df = df[df["Ticker"].isin(mentioned)]

        # Filter years
        if years:
            df = df[df["Date"].dt.year.isin(years)]

        if df.empty:
            return []

        # For each ticker, sample evenly across the date range
        per_ticker_k = max(top_k // max(len(mentioned), 1), 20)
        sampled_parts = []

        tickers_in_df = df["Ticker"].unique()
        for ticker in tickers_in_df:
            tdf = df[df["Ticker"] == ticker].sort_values("Date")
            if len(tdf) <= per_ticker_k:
                sampled_parts.append(tdf)
            else:
                # Take evenly spaced rows + always include min/max close rows
                n_linspace = max(per_ticker_k - 4, 2)
                indices = np.linspace(0, len(tdf) - 1, n_linspace, dtype=int)
                sampled = tdf.iloc[indices]

                # Also include the actual min/max close rows
                extremes = pd.concat([
                    tdf.nsmallest(2, "Close"),
                    tdf.nlargest(2, "Close"),
                ])
                sampled = pd.concat([sampled, extremes]).drop_duplicates().sort_values("Date")
                sampled_parts.append(sampled.head(per_ticker_k))

        result_df = pd.concat(sampled_parts).sort_values("Date")
        docs = self._docs_from_df_rows(result_df)

        logger.info(
            f"DataFrame retrieval: {len(docs)} docs "
            f"(tickers={list(tickers_in_df)}, years={years or 'all'})"
        )
        return docs[:top_k]

    # ── Retrieval strategies ──────────────────────────────────────────

    def _retrieve_semantic(self, query: str, top_k: int = 15) -> list[Document]:
        """
        Ticker-aware semantic search.
        If tickers are mentioned, runs a separate FAISS search per ticker
        and balances results. Otherwise falls back to a single global search.
        """
        # For aggregate queries, go straight to DataFrame
        if self._is_aggregate_query(query):
            return self._retrieve_via_dataframe(query, top_k)

        mentioned = self._detect_tickers(query)
        years = self._detect_years(query)

        if not mentioned:
            # Simple global search
            query_embedding = self.embeddings.embed_query(query)
            query_array = np.array([query_embedding], dtype="float32")
            distances, indices = self.faiss_index.search(query_array, top_k)
            docs = [self.documents[i] for i in indices[0] if 0 <= i < len(self.documents)]
            logger.info(f"Semantic search (global): {len(docs)} docs")
            return docs

        # Per-ticker semantic search: search a wider set, then filter to
        # each ticker's docs and balance
        fetch_k = top_k * 5
        query_embedding = self.embeddings.embed_query(query)
        query_array = np.array([query_embedding], dtype="float32")
        distances, indices = self.faiss_index.search(query_array, fetch_k)

        per_ticker: dict[str, list[Document]] = {t: [] for t in mentioned}
        for i in indices[0]:
            if i < 0 or i >= len(self.documents):
                continue
            doc = self.documents[i]
            ticker = doc.metadata.get("ticker", "")
            if ticker in per_ticker:
                if years and int(doc.metadata.get("date", "2000")[:4]) not in years:
                    continue
                per_ticker[ticker].append(doc)

        # If FAISS didn't surface enough for some tickers, supplement with
        # keyword fallback for those tickers
        for ticker in mentioned:
            if len(per_ticker[ticker]) < 3:
                candidates = self._ticker_doc_map.get(ticker, [])
                if years:
                    candidates = [
                        i for i in candidates
                        if int(self.documents[i].metadata.get("date", "2000")[:4]) in years
                    ]
                candidates.sort(
                    key=lambda i: self.documents[i].metadata.get("date", ""), reverse=True
                )
                existing_ids = {id(d) for d in per_ticker[ticker]}
                for i in candidates[:5]:
                    if id(self.documents[i]) not in existing_ids:
                        per_ticker[ticker].append(self.documents[i])

        docs = self._balanced_select(per_ticker, top_k)
        logger.info(f"Semantic search (per-ticker): {len(docs)} docs for {mentioned}")
        return docs

    def _retrieve_keyword(self, query: str, top_k: int = 15) -> list[Document]:
        """
        Ticker/date matching with balanced multi-ticker support.
        For aggregate queries, delegates to DataFrame retrieval.
        """
        # For aggregate queries, go straight to DataFrame
        if self._is_aggregate_query(query):
            return self._retrieve_via_dataframe(query, top_k)

        mentioned = self._detect_tickers(query)
        years = self._detect_years(query)

        if not mentioned:
            # No tickers found — use DataFrame for efficient date-sorted retrieval
            # instead of scanning all 230k document indices
            df = self.dataframe.copy()
            if years:
                df = df[df["Date"].dt.year.isin(years)]
            df = df.sort_values("Date", ascending=False).head(top_k)
            docs = self._docs_from_df_rows(df)
            logger.info(f"Keyword search (no tickers): {len(docs)} docs, years={years}")
            return docs

        # Per-ticker collection, balanced output
        per_ticker: dict[str, list[Document]] = {}
        for ticker in mentioned:
            candidates = self._ticker_doc_map.get(ticker, [])
            if years:
                candidates = [
                    i for i in candidates
                    if int(self.documents[i].metadata.get("date", "2000")[:4]) in years
                ]
            # Sort by date descending
            candidates.sort(
                key=lambda i: self.documents[i].metadata.get("date", ""), reverse=True
            )
            per_ticker[ticker] = [self.documents[i] for i in candidates]

        docs = self._balanced_select(per_ticker, top_k)
        logger.info(f"Keyword search: {len(docs)} docs (tickers={mentioned}, years={years})")
        return docs

    def _retrieve_hybrid(self, query: str, top_k: int = 15) -> list[Document]:
        """Keyword pre-filter → semantic rerank, with balanced multi-ticker."""
        # For aggregate queries, go straight to DataFrame
        if self._is_aggregate_query(query):
            return self._retrieve_via_dataframe(query, top_k)

        keyword_results = self._retrieve_keyword(query, top_k=top_k * 4)

        if not keyword_results:
            return self._retrieve_semantic(query, top_k=top_k)

        # Rerank with embeddings
        query_embedding = np.array(self.embeddings.embed_query(query), dtype="float32")
        doc_texts = [d.page_content for d in keyword_results]
        doc_embeddings = np.array(
            self.embeddings.embed_documents(doc_texts), dtype="float32"
        )

        norms = np.linalg.norm(doc_embeddings, axis=1) * np.linalg.norm(query_embedding)
        similarities = doc_embeddings @ query_embedding / (norms + 1e-10)

        # Group by ticker, rerank within each group, then balance
        mentioned = self._detect_tickers(query)
        if len(mentioned) > 1:
            scored = list(zip(keyword_results, similarities))
            per_ticker: dict[str, list[Document]] = {t: [] for t in mentioned}
            other: list[Document] = []
            for doc, sim in sorted(scored, key=lambda x: x[1], reverse=True):
                t = doc.metadata.get("ticker", "")
                if t in per_ticker:
                    per_ticker[t].append(doc)
                else:
                    other.append(doc)
            docs = self._balanced_select(per_ticker, top_k)
        else:
            ranked_indices = np.argsort(similarities)[::-1][:top_k]
            docs = [keyword_results[i] for i in ranked_indices]

        logger.info(f"Hybrid search: {len(docs)} docs")
        return docs

    # ── Graph nodes ───────────────────────────────────────────────────

    def _rewrite_node(self, state: RAGState) -> dict:
        """
        Resolve coreferences and implicit context from conversation history.
        Rewrites the user's query into a fully self-contained question so
        retrieval can detect tickers, years, and intent without prior context.
        """
        history = state.get("history", [])
        query = state["query"]

        # If no history, the query is already standalone
        if not history:
            logger.info(f"Rewrite (no history): '{query}'")
            return {"rewritten_query": query}

        # Build a compact conversation summary for the LLM
        turns = []
        for msg in history[-6:]:  # last 6 turns max
            role = "User" if msg["role"] == "user" else "Assistant"
            # Truncate long assistant responses to save tokens
            content = msg["content"]
            if role == "Assistant" and len(content) > 300:
                content = content[:300] + "..."
            turns.append(f"{role}: {content}")
        convo = "\n".join(turns)

        rewrite_prompt = f"""Given this conversation history and a new user message, rewrite the user message into a fully self-contained question. Resolve all pronouns ("it", "its", "they"), references ("that same period", "the first one", "those stocks"), and implicit context so the rewritten query can be understood WITHOUT the conversation history.

Rules:
- Include explicit ticker symbols (e.g. TSLA, AAPL) instead of pronouns
- Include explicit date ranges or years instead of "that period" / "same timeframe"
- Keep the rewritten query concise — just the question, no explanation
- If the query is already self-contained, return it unchanged
- Output ONLY the rewritten query, nothing else

Conversation history:
{convo}

New user message: {query}

Rewritten query:"""

        try:
            # Use a fast model for rewriting to keep latency low
            response = self.llm.invoke(rewrite_prompt)
            rewritten = response.content.strip().strip('"')
            logger.info(f"Rewrite: '{query}' → '{rewritten}'")
            return {"rewritten_query": rewritten}
        except Exception as e:
            logger.error(f"Rewrite error: {e}")
            return {"rewritten_query": query}

    def _retrieve_node(self, state: RAGState) -> dict:
        start = time.time()

        strategy = state.get("strategy", "semantic").lower()
        # Use the rewritten query for retrieval (has explicit tickers/dates)
        query = state.get("rewritten_query") or state["query"]
        top_k = self._choose_top_k(query)

        retriever = {
            "semantic": self._retrieve_semantic,
            "keyword": self._retrieve_keyword,
            "hybrid": self._retrieve_hybrid,
        }.get(strategy, self._retrieve_semantic)

        try:
            docs = retriever(query, top_k=top_k)
        except Exception as e:
            logger.error(f"Retrieval error: {e}", exc_info=True)
            docs = []

        return {
            "retrieved_docs": docs,
            "retrieval_time_ms": (time.time() - start) * 1000,
        }

    def _generate_node(self, state: RAGState) -> dict:
        start = time.time()

        docs = state.get("retrieved_docs", [])
        context = "\n".join(f"- {d.page_content}" for d in docs) or "No relevant data found."

        # Build conversation history for the generation prompt
        history = state.get("history", [])
        history_text = ""
        if history:
            turns = []
            for msg in history[-6:]:
                role = "User" if msg["role"] == "user" else "Assistant"
                content = msg["content"]
                if role == "Assistant" and len(content) > 500:
                    content = content[:500] + "..."
                turns.append(f"{role}: {content}")
            history_text = f"""
Conversation History (for context):
{chr(10).join(turns)}

"""

        prompt = f"""You are a financial analyst assistant with access to historical stock data.
Answer the user's question based on the data provided below.
{history_text}
Retrieved Stock Data ({len(docs)} data points):
{context}

User Question: {state['query']}
(Interpreted as: {state.get('rewritten_query', state['query'])})

Instructions:
- Provide a clear, data-driven answer. Reference specific numbers and dates.
- If the data doesn't fully answer the question, say so and share what insights you can.
- This is daily stock market data, so weekends, holidays, and market closures have no entries.
  If a user asks about a specific date that isn't in the data (e.g. Jan 1), use the nearest
  available trading day instead and note this briefly. Do NOT say the data is unavailable.
- For questions about extremes (best/worst/highest/lowest), scan ALL the data points provided
  and identify the actual extreme values. Do not just look at the first few rows.
- When your answer involves trends, comparisons, or time-series data, INCLUDE A CHART by
  embedding a JSON chart spec in a fenced block like this:

~~~chart
{{
  "type": "line",
  "title": "AAPL Closing Price 2023",
  "labels": ["2023-01-15", "2023-02-15", "2023-03-15"],
  "datasets": [
    {{
      "label": "AAPL Close ($)",
      "data": [150.25, 155.30, 160.10]
    }}
  ]
}}
~~~

Chart rules:
- "type" can be "line" or "bar"
- "labels" is the x-axis (dates or categories)
- "datasets" is an array; each has "label" (string) and "data" (number array, same length as labels)
- For comparisons, use multiple datasets (one per ticker)
- Use the ACTUAL numbers from the retrieved data — never fabricate values
- Only include a chart when you have at least 3 data points
- Place the chart block AFTER your text explanation"""

        try:
            response = self.llm.invoke(prompt)
            text = response.content
        except Exception as e:
            logger.error(f"Generation error: {e}", exc_info=True)
            text = f"Error generating response: {e}"

        return {
            "response": text,
            "generation_time_ms": (time.time() - start) * 1000,
        }

    # ── Public API ────────────────────────────────────────────────────

    def run(self, query: str, strategy: str = "semantic", history: list[dict] | None = None) -> dict:
        """Run the full RAG pipeline. Returns final state dict."""
        initial: RAGState = {
            "query": query,
            "rewritten_query": "",
            "history": history or [],
            "strategy": strategy,
            "retrieved_docs": [],
            "response": "",
            "retrieval_time_ms": 0.0,
            "generation_time_ms": 0.0,
        }
        return self.graph.invoke(initial)


def create_rag_graph(
    faiss_index: faiss.IndexFlatL2,
    documents: list[Document],
    dataframe: pd.DataFrame,
) -> RAGGraph:
    """Factory function to create a RAG graph instance."""
    return RAGGraph(faiss_index, documents, dataframe)
