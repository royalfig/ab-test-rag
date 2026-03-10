"""
Data Indexing Module

Reads stock CSV data, creates document chunks, and builds FAISS vector index.
Caches the index to disk so rebuilds are avoided on subsequent startups.
"""

import os
import logging
import pickle
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import faiss
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

logger = logging.getLogger(__name__)

CACHE_DIR = Path(os.path.dirname(__file__)) / "faiss_index"
FAISS_INDEX_PATH = CACHE_DIR / "index.faiss"
DOCUMENTS_PATH = CACHE_DIR / "documents.pkl"
DATAFRAME_PATH = CACHE_DIR / "dataframe.pkl"


class StockDataIndexer:
    """
    Builds a FAISS index + document store from stock CSV data.

    On first run, it:
      1. Reads the CSV into a DataFrame
      2. Converts each row into a natural-language Document
      3. Embeds documents with OpenAI text-embedding-3-small
      4. Stores the FAISS index + pickled docs to disk

    On subsequent runs it loads from cache in < 1 second.
    """

    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.df: Optional[pd.DataFrame] = None
        self.documents: list[Document] = []
        self.faiss_index: Optional[faiss.IndexFlatL2] = None

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")

        self.embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=api_key,
        )

    # ── Data loading ──────────────────────────────────────────────────

    def load_data(self) -> None:
        logger.info(f"Reading CSV from {self.csv_path} ...")
        self.df = pd.read_csv(self.csv_path)
        self.df["Date"] = pd.to_datetime(self.df["Date"])
        logger.info(
            f"Loaded {len(self.df):,} rows, "
            f"{self.df['Ticker'].nunique()} tickers, "
            f"date range {self.df['Date'].min().date()} → {self.df['Date'].max().date()}"
        )

    def create_documents(self) -> None:
        """Convert each row into a human-readable Document with metadata."""
        logger.info("Creating document chunks ...")
        self.documents = []

        for idx, row in self.df.iterrows():
            date_str = row["Date"].strftime("%Y-%m-%d")
            ticker = row["Ticker"]
            vol_m = row["Volume"] / 1_000_000

            text = (
                f"On {date_str}, {ticker} opened at ${row['Open']:.2f}, "
                f"closed at ${row['Close']:.2f} "
                f"(high: ${row['High']:.2f}, low: ${row['Low']:.2f}) "
                f"with volume of {vol_m:.1f}M shares."
            )

            self.documents.append(
                Document(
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
                )
            )

            if (idx + 1) % 50_000 == 0:
                logger.info(f"  ... {idx + 1:,} documents created")

        logger.info(f"Total documents: {len(self.documents):,}")

    # ── FAISS index ───────────────────────────────────────────────────

    def build_faiss_index(self) -> None:
        """Embed documents and build FAISS index. Batched to stay within API limits."""
        logger.info("Generating embeddings (this may take a few minutes) ...")

        texts = [d.page_content for d in self.documents]

        # Embed in batches of 2000 (API limit is 2048 for text-embedding-3-small)
        batch_size = 2000
        all_embeddings: list[list[float]] = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            batch_emb = self.embeddings.embed_documents(batch)
            all_embeddings.extend(batch_emb)
            logger.info(f"  ... embedded {min(i + batch_size, len(texts)):,} / {len(texts):,}")

        emb_array = np.array(all_embeddings, dtype="float32")
        dim = emb_array.shape[1]

        self.faiss_index = faiss.IndexFlatL2(dim)
        self.faiss_index.add(emb_array)
        logger.info(f"FAISS index built: {self.faiss_index.ntotal} vectors, dim={dim}")

    # ── Caching ───────────────────────────────────────────────────────

    def save_cache(self) -> None:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.faiss_index, str(FAISS_INDEX_PATH))
        with open(DOCUMENTS_PATH, "wb") as f:
            pickle.dump(self.documents, f)
        with open(DATAFRAME_PATH, "wb") as f:
            pickle.dump(self.df, f)
        logger.info(f"Cache saved to {CACHE_DIR}")

    def load_cache(self) -> bool:
        if not all(p.exists() for p in [FAISS_INDEX_PATH, DOCUMENTS_PATH, DATAFRAME_PATH]):
            return False

        try:
            logger.info("Loading from cache ...")
            self.faiss_index = faiss.read_index(str(FAISS_INDEX_PATH))
            with open(DOCUMENTS_PATH, "rb") as f:
                self.documents = pickle.load(f)
            with open(DATAFRAME_PATH, "rb") as f:
                self.df = pickle.load(f)
            logger.info(
                f"Cache loaded: {len(self.documents):,} docs, "
                f"{self.faiss_index.ntotal} vectors"
            )
            return True
        except Exception as e:
            logger.error(f"Cache load failed: {e}")
            return False

    # ── Public API ────────────────────────────────────────────────────

    def build_or_load(self) -> None:
        """Load from cache if available, otherwise build from scratch."""
        if self.load_cache():
            return

        logger.info("No cache found – building index from scratch ...")
        self.load_data()
        self.create_documents()
        self.build_faiss_index()
        self.save_cache()


def get_indexer(csv_path: str) -> StockDataIndexer:
    """Factory: create an indexer and build/load its index."""
    indexer = StockDataIndexer(csv_path)
    indexer.build_or_load()
    return indexer
