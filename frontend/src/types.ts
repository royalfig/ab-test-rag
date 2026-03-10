/** Source document metadata returned by the RAG backend. */
export interface SourceInfo {
  ticker: string;
  date: string;
  close: number | null;
}

/** A single chat message (user or assistant). */
export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  strategy?: string;
  sources?: SourceInfo[];
  retrievalMs?: string;
  generationMs?: string;
  latency?: number;
}

/** Shape of the /api/chat response body. */
export interface ChatApiResponse {
  response: string;
  strategy: string;
  sources: SourceInfo[];
  retrieval_time_ms: number;
  generation_time_ms: number;
  total_time_ms: number;
}

/** Feedback rating for a single message. */
export type FeedbackRating = "up" | "down";

/** Map from message ID → feedback rating. */
export type FeedbackMap = Record<number, FeedbackRating>;

/** Retrieval strategy identifiers. */
export type Strategy = "semantic" | "keyword" | "hybrid" | "error";

/** Parsed content segment (text or chart spec). */
export type ContentSegment =
  | { type: "text"; value: string }
  | { type: "chart"; value: ChartSpec };

/** JSON chart spec embedded in LLM output. */
export interface ChartSpec {
  type?: "line" | "bar";
  title?: string;
  labels: string[];
  datasets: ChartDataset[];
}

export interface ChartDataset {
  label: string;
  data: number[];
}

/** A ticker entry for the sidebar. */
export interface TickerInfo {
  ticker: string;
  name: string;
  logoUrl: string;
}
