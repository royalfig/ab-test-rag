import { useState, useCallback, useMemo } from "react";
import { useGrowthBook } from "@growthbook/growthbook-react";
import type {
  ChatMessage,
  ChatApiResponse,
  FeedbackMap,
  FeedbackRating,
} from "./types";
import { stripCharts } from "./utils";

export interface UseChatReturn {
  sessionId: string;
  variant: string | null;
  messages: ChatMessage[];
  isLoading: boolean;
  inputValue: string;
  setInputValue: (v: string) => void;
  sendMessage: (e: React.FormEvent) => Promise<void>;
  feedback: FeedbackMap;
  sendFeedback: (msgId: number, rating: FeedbackRating) => Promise<void>;
  userMsgCount: number;
  thumbsUp: number;
  thumbsDown: number;
}

export function useChat(): UseChatReturn {
  const gb = useGrowthBook();
  const [sessionId] = useState(() => crypto.randomUUID());
  const [variant, setVariant] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [feedback, setFeedback] = useState<FeedbackMap>({});

  const userMsgCount = useMemo(
    () => messages.filter((m) => m.role === "user").length,
    [messages],
  );

  const thumbsUp = useMemo(
    () => Object.values(feedback).filter((v) => v === "up").length,
    [feedback],
  );

  const thumbsDown = useMemo(
    () => Object.values(feedback).filter((v) => v === "down").length,
    [feedback],
  );

  const sendFeedback = useCallback(
    async (msgId: number, rating: FeedbackRating) => {
      const prev = feedback[msgId];
      const next: FeedbackRating | null = prev === rating ? null : rating;

      setFeedback((f) => {
        const copy = { ...f };
        if (next === null) delete copy[msgId];
        else copy[msgId] = next;
        return copy;
      });

      // Track feedback in GrowthBook managed warehouse
      if (next && gb) {
        gb.logEvent("response_feedback", {
          rating: next,
          message_count: userMsgCount,
        });
      }

      try {
        await fetch("/api/feedback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            session_id: sessionId,
            message_id: String(msgId),
            rating: next,
            message_count: userMsgCount,
          }),
        });
      } catch {
        // Silently ignore — feedback is best-effort
      }
    },
    [feedback, gb, sessionId, userMsgCount],
  );

  const sendMessage = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();
      if (!inputValue.trim() || isLoading) return;

      const userMsg: ChatMessage = {
        id: Date.now(),
        role: "user",
        content: inputValue,
      };
      setMessages((prev) => [...prev, userMsg]);
      setInputValue("");
      setIsLoading(true);
      const t0 = Date.now();

      try {
        // Build compact conversation history
        const history = messages.map((m) => ({
          role: m.role,
          content:
            m.role === "assistant" ? stripCharts(m.content) : m.content,
        }));

        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: inputValue,
            session_id: sessionId,
            history,
          }),
        });

        if (!res.ok) throw new Error(`API error: ${res.status}`);
        const data: ChatApiResponse = await res.json();

        if (!variant && data.strategy) setVariant(data.strategy);

        // Track query completion in GrowthBook managed warehouse
        if (gb) {
          gb.logEvent("query_completed", {
            latency_ms: Date.now() - t0,
            strategy: data.strategy,
            num_sources: data.sources?.length ?? 0,
          });
        }

        setMessages((prev) => [
          ...prev,
          {
            id: Date.now() + 1,
            role: "assistant",
            content: data.response || "No response",
            strategy: data.strategy || "unknown",
            sources: data.sources || [],
            retrievalMs: data.retrieval_time_ms?.toFixed(0),
            generationMs: data.generation_time_ms?.toFixed(0),
            latency: Date.now() - t0,
          },
        ]);
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Unknown error";
        setMessages((prev) => [
          ...prev,
          {
            id: Date.now() + 1,
            role: "assistant",
            content: `Error: ${message}. Make sure the backend is running on localhost:8000.`,
            strategy: "error",
            latency: Date.now() - t0,
          },
        ]);
      } finally {
        setIsLoading(false);
      }
    },
    [gb, inputValue, isLoading, messages, sessionId, variant],
  );

  return {
    sessionId,
    variant,
    messages,
    isLoading,
    inputValue,
    setInputValue,
    sendMessage,
    feedback,
    sendFeedback,
    userMsgCount,
    thumbsUp,
    thumbsDown,
  };
}
