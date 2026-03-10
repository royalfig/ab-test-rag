import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import ChartBlock from "./ChartBlock";
import { useChat } from "./useChat";
import { parseContent } from "./utils";
import { getStrategyMeta, STRATEGY_LEGEND, TICKERS } from "./constants";
import type { ChatMessage, FeedbackRating, TickerInfo } from "./types";

/* ── Thumbs icons ── */

function ThumbUpIcon({ filled }: { filled: boolean }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 20 20"
      fill={filled ? "currentColor" : "none"}
      stroke="currentColor"
      strokeWidth={1.5}
      className="w-4 h-4"
    >
      <path d="M2 10.5a1.5 1.5 0 1 1 3 0v6a1.5 1.5 0 0 1-3 0v-6ZM6 10.333v5.43a2 2 0 0 0 1.106 1.79l.05.025A4 4 0 0 0 8.943 18h5.416a2 2 0 0 0 1.962-1.608l1.2-6A2 2 0 0 0 15.559 8H12V4a2 2 0 0 0-2-2 1 1 0 0 0-1 1v.667a4 4 0 0 1-.8 2.4L6.8 7.933a4 4 0 0 0-.8 2.4Z" />
    </svg>
  );
}

function ThumbDownIcon({ filled }: { filled: boolean }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 20 20"
      fill={filled ? "currentColor" : "none"}
      stroke="currentColor"
      strokeWidth={1.5}
      className="w-4 h-4"
    >
      <path d="M18 9.5a1.5 1.5 0 1 1-3 0v-6a1.5 1.5 0 0 1 3 0v6ZM14 9.667V4.236a2 2 0 0 0-1.106-1.789l-.05-.025A4 4 0 0 0 11.057 2H5.641a2 2 0 0 0-1.962 1.608l-1.2 6A2 2 0 0 0 4.441 12H8v4a2 2 0 0 0 2 2 1 1 0 0 0 1-1v-.667a4 4 0 0 1 .8-2.4l1.4-1.867a4 4 0 0 0 .8-2.4Z" />
    </svg>
  );
}

/* ── GrowthBook logo ── */

function GrowthBookLogo() {
  return (
    <svg
      className="w-20 h-auto"
      viewBox="0 0 313 50"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <g clipPath="url(#clip0_3_194)">
        <path
          fillRule="evenodd"
          clipRule="evenodd"
          d="M54.9045 28.4789C54.9045 38.6331 62.4985 45.2891 71.8338 45.2891C77.4447 45.2891 81.943 42.9575 85.1353 39.4106V27.2644H69.8505V32.2687H79.4762V37.3214C78.0252 38.6817 75.1231 40.236 71.8338 40.236C65.4492 40.236 60.709 35.2801 60.709 28.4784C60.709 21.6765 65.449 16.7697 71.8338 16.7697C73.4708 16.7687 75.0842 17.1606 76.5399 17.9128C77.9954 18.6649 79.251 19.7555 80.2017 21.0937L84.8452 18.4706C82.2332 14.7295 78.1218 11.7175 71.8338 11.7175C62.4985 11.7176 54.9045 18.3251 54.9045 28.4789ZM89.435 44.6575H94.5136V28.6734C95.5296 27.0215 98.3832 25.564 100.512 25.564C101.047 25.5551 101.582 25.604 102.108 25.7097V20.6571C99.0604 20.6571 96.2549 22.4059 94.5136 24.641V21.1914H89.435V44.6575ZM115.31 45.2405C122.807 45.2405 127.353 39.6534 127.353 32.9001C127.353 26.1955 122.807 20.6085 115.31 20.6085C107.909 20.6085 103.314 26.1955 103.314 32.9001C103.314 39.6534 107.909 45.2405 115.31 45.2405ZM115.31 40.7228C111.005 40.7228 108.586 37.0797 108.586 32.9007C108.586 28.7711 111.005 25.1274 115.31 25.1274C119.663 25.1274 122.081 28.7707 122.081 32.9007C122.081 37.0784 119.663 40.7228 115.31 40.7228ZM151.389 44.6575H156.71L163.965 21.1914H158.693L156.226 29.7178L153.76 38.2444L148.197 21.1914H143.747L138.185 38.2444L133.251 21.1914H127.978L135.233 44.6575H140.555L145.972 27.4588L151.389 44.6575ZM173.053 45.2405C175.423 45.2405 176.922 44.6088 177.841 43.7344L176.632 39.8955C176.245 40.3328 175.326 40.7215 174.359 40.7215C172.907 40.7215 172.134 39.5557 172.134 37.9526V25.6611H176.874V21.1914H172.134V14.7793H167.055V21.1923H163.186V25.6619H167.055V39.2161C167.055 43.1028 169.135 45.2405 173.053 45.2405ZM195.832 44.6575H200.911V28.0418C200.911 23.2327 198.396 20.6085 193.365 20.6085C189.689 20.6085 186.642 22.5518 185.094 24.3974V12.2519H180.016V44.6575H185.094V28.2847C186.304 26.6816 188.529 25.1267 191.092 25.1267C193.946 25.1267 195.832 26.2441 195.832 29.888L195.832 44.6575ZM206.179 44.6575H222.48C228.525 44.6575 231.863 40.9158 231.863 35.9124C231.863 31.9287 229.057 28.4789 225.623 27.9447C228.622 27.3131 231.234 24.5928 231.234 20.5114C231.234 15.9444 227.945 12.2519 222.045 12.2519H206.179L206.179 44.6575ZM211.838 25.6611V17.2561H220.884C223.785 17.2561 225.431 19.0537 225.431 21.4822C225.431 23.9109 223.785 25.6603 220.884 25.6603L211.838 25.6611ZM211.838 39.6534V30.6652H221.124C224.365 30.6652 226.058 32.7056 226.058 35.1351C226.058 37.9528 224.22 39.6526 221.124 39.6526L211.838 39.6534ZM246.465 45.2405C253.963 45.2405 258.51 39.6534 258.51 32.9001C258.51 26.1955 253.963 20.6085 246.465 20.6085C239.065 20.6085 234.468 26.1955 234.468 32.9001C234.468 39.6534 239.065 45.2405 246.465 45.2405ZM246.465 40.7228C242.161 40.7228 239.742 37.0797 239.742 32.9007C239.742 28.7711 242.161 25.1274 246.465 25.1274C250.82 25.1274 253.237 28.7707 253.237 32.9007C253.237 37.0784 250.82 40.7228 246.465 40.7228ZM272.726 45.2405C280.224 45.2405 284.771 39.6534 284.771 32.9001C284.771 26.1955 280.224 20.6085 272.726 20.6085C265.325 20.6085 260.731 26.1955 260.731 32.9001C260.731 39.6534 265.325 45.2405 272.726 45.2405ZM272.726 40.7228C268.421 40.7228 266.002 37.0797 266.002 32.9007C266.002 28.7711 268.421 25.1274 272.726 25.1274C277.08 25.1274 279.497 28.7707 279.497 32.9007C279.497 37.0784 277.08 40.7228 272.726 40.7228ZM303.92 44.6575H310.304L300.389 31.8312L310.112 21.1914H303.825L293.521 32.5114V12.2519H288.442V44.6575H293.521V38.3417L296.761 34.9898L303.92 44.6575Z"
          fill="white"
        />
        <path
          fillRule="evenodd"
          clipRule="evenodd"
          d="M16.2599 17.4009L46.6257 0.241112C46.6257 0.241112 43.7631 2.77026 43.8889 8.24498C44.023 14.0795 46.6257 16.249 46.6257 16.249L43.0576 14.6163L15.1247 25.5983C15.1247 25.5983 14.4465 23.6901 14.4354 22.2516C14.4066 18.7031 16.2599 17.4009 16.2599 17.4009Z"
          fill="#06B8F4"
        />
        <path
          fillRule="evenodd"
          clipRule="evenodd"
          d="M9.80093 28.6187L42.9775 16.4307C42.9775 16.4307 40.1147 18.9599 40.2408 24.4348C40.3749 30.2692 42.9775 32.4387 42.9775 32.4387L38.3426 30.6467L8.56444 36.5337C8.56444 36.5337 7.98694 34.7747 7.9764 33.4696C7.94776 29.9209 9.80093 28.6187 9.80093 28.6187Z"
          fill="#2076FF"
        />
        <path
          fillRule="evenodd"
          clipRule="evenodd"
          d="M3.34562 38.5028L38.3503 32.1962C38.3503 32.1962 35.4875 34.7254 35.6133 40.2C35.7476 46.0346 38.3503 48.2041 38.3503 48.2041H3.60698C3.60698 48.2041 1.55155 46.9502 1.52108 43.1716C1.49242 39.6229 3.34562 38.5028 3.34562 38.5028Z"
          fill="#7B45EA"
        />
      </g>
      <defs>
        <clipPath id="clip0_3_194">
          <rect
            width="312.5"
            height="49.8826"
            fill="white"
            transform="translate(0 0.011734)"
          />
        </clipPath>
      </defs>
    </svg>
  );
}

/* ── Main App component (presentation only) ── */

export default function App() {
  const {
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
  } = useChat();

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleTickerInsert = (ticker: string) => {
    const trimmed = inputValue.trim();
    setInputValue(trimmed ? `${trimmed} ${ticker}` : ticker);
  };

  return (
    <div className="h-screen w-full bg-[#09090b] text-zinc-50 overflow-hidden">
      <div className="flex h-full w-full max-w-[1800px] mx-auto border-x border-[#1e1e24]">
        {/* ── Left Sidebar ── */}
        <Sidebar
          sessionId={sessionId}
          variant={variant}
          userMsgCount={userMsgCount}
          thumbsUp={thumbsUp}
          thumbsDown={thumbsDown}
        />

        {/* ── Main ── */}
        <main className="flex-1 flex flex-col min-w-0">
          <header className="border-b border-[#1e1e24] bg-[#0f0f12] px-8 py-5 shrink-0">
            <h1 className="text-[22px] font-bold tracking-tight">
              Stock RAG Demo
            </h1>
            <p className="text-[13px] text-zinc-600 mt-0.5">
              Powered by LangGraph + GrowthBook
            </p>
          </header>

          <MessageList
            messages={messages}
            isLoading={isLoading}
            feedback={feedback}
            sendFeedback={sendFeedback}
            messagesEndRef={messagesEndRef}
          />

          <div className="border-t border-[#1e1e24] bg-[#0f0f12] px-8 py-4 shrink-0">
            <form onSubmit={sendMessage} className="flex gap-3">
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder="Ask about stock data..."
                disabled={isLoading}
                className="flex-1 bg-[#09090b] border border-zinc-800 rounded-[10px] px-4 py-3 text-sm text-zinc-50 outline-none transition-colors duration-150 focus:border-blue-500 disabled:opacity-50 placeholder:text-zinc-600"
              />
              <button
                type="submit"
                disabled={isLoading || !inputValue.trim()}
                className="rounded-[10px] px-6 py-3 text-sm font-medium transition-colors duration-150 bg-blue-600 text-white hover:bg-blue-500 disabled:bg-[#1c1c21] disabled:text-zinc-600 disabled:cursor-not-allowed"
              >
                {isLoading ? "···" : "Send"}
              </button>
            </form>
          </div>
        </main>

        {/* ── Right Sidebar: Tickers ── */}
        <TickerSidebar onInsert={handleTickerInsert} />
      </div>
    </div>
  );
}

/* ── Sidebar ── */

interface SidebarProps {
  sessionId: string;
  variant: string | null;
  userMsgCount: number;
  thumbsUp: number;
  thumbsDown: number;
}

function Sidebar({
  sessionId,
  variant,
  userMsgCount,
  thumbsUp,
  thumbsDown,
}: SidebarProps) {
  const sm = variant ? getStrategyMeta(variant) : null;

  return (
    <aside className="w-70 min-w-70 bg-[#0f0f12] border-r border-[#1e1e24] flex flex-col p-5 gap-4">
      <h2 className="text-[11px] font-semibold text-zinc-500 uppercase tracking-wider">
        Experiment Info
      </h2>

      {/* Session card */}
      <div className="bg-[#16161a] rounded-[10px] px-4 py-3.5">
        <div className="text-[10px] text-zinc-600 uppercase tracking-wide mb-1.5">
          Session
        </div>
        <div className="text-[11px] font-mono text-zinc-400 break-all leading-relaxed whitespace-nowrap overflow-hidden text-ellipsis">
          {sessionId}
        </div>
      </div>

      {/* Variant card */}
      <div className="bg-[#16161a] rounded-[10px] px-4 py-3.5">
        <div className="text-[10px] text-zinc-600 uppercase tracking-wide mb-2">
          A/B Variant
        </div>
        {variant && sm ? (
          <div className="flex items-center gap-2">
            <div className={`w-2.5 h-2.5 rounded-full ${sm.dotClass}`} />
            <span className="text-sm font-semibold capitalize">{variant}</span>
          </div>
        ) : (
          <div className="text-xs text-zinc-600 italic">
            Send a message to see your variant
          </div>
        )}
        <p className="flex items-center gap-2 text-xs mt-4">
          <span className="text-zinc-500">Powered by</span>
          <GrowthBookLogo />
        </p>
      </div>

      {/* Legend card */}
      <div className="bg-[#16161a] rounded-[10px] px-4 py-3.5">
        <div className="text-[10px] text-zinc-600 uppercase tracking-wide mb-2.5">
          Strategy Legend
        </div>
        <div className="flex flex-col gap-2">
          {STRATEGY_LEGEND.map((s) => (
            <div
              key={s.key}
              className="flex items-center gap-2 text-xs text-zinc-400"
            >
              <div
                className={`w-2 h-2 rounded-full shrink-0 ${
                  getStrategyMeta(s.key).dotClass
                }`}
              />
              <span>
                <strong className="text-zinc-300">{s.label}</strong> — {s.desc}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Metrics card */}
      <div className="bg-[#16161a] rounded-[10px] px-4 py-3.5">
        <div className="text-[10px] text-zinc-600 uppercase tracking-wide mb-2.5">
          Session Metrics
        </div>
        <div className="flex flex-col gap-2 text-xs text-zinc-400">
          <div className="flex items-center justify-between">
            <span>Conversation depth</span>
            <span className="font-mono text-zinc-300">{userMsgCount}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1">
              <ThumbUpIcon filled={false} />
              Helpful
            </span>
            <span className="font-mono text-emerald-400">{thumbsUp}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1">
              <ThumbDownIcon filled={false} />
              Unhelpful
            </span>
            <span className="font-mono text-red-400">{thumbsDown}</span>
          </div>
        </div>
      </div>

      {/* Dataset card */}
      <h2 className="text-[11px] font-semibold text-zinc-500 uppercase tracking-wider mt-2">
        Dataset
      </h2>

      <div className="bg-[#16161a] rounded-[10px] px-4 py-3.5">
        <div className="flex flex-col gap-2 text-xs text-zinc-400">
          <div className="flex items-center justify-between">
            <span>Start date</span>
            <span className="font-mono text-zinc-300">2006-01-03</span>
          </div>
          <div className="flex items-center justify-between">
            <span>End date</span>
            <span className="font-mono text-zinc-300">2026-02-20</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Tickers</span>
            <span className="font-mono text-zinc-300">49</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Data points</span>
            <span className="font-mono text-zinc-300">230k</span>
          </div>
        </div>
        <div className="mt-2.5 pt-2 border-t border-[#1e1e24]">
          <div className="text-[10px] text-zinc-600 uppercase tracking-wide mb-1.5">
            Schema
          </div>
          <div className="flex flex-wrap gap-1">
            {["Date", "Ticker", "Open", "High", "Low", "Close", "Volume"].map(
              (col) => (
                <span
                  key={col}
                  className="text-[10px] font-mono bg-[#1c1c21] border border-zinc-800 rounded px-1.5 py-0.5 text-zinc-500"
                >
                  {col}
                </span>
              )
            )}
          </div>
        </div>
      </div>

      <div className="mt-auto pt-4 border-t border-[#1e1e24]">
        <p className="text-[11px] text-zinc-700 leading-relaxed">
          Each session is assigned a retrieval strategy via a GrowthBook feature
          flag. Response latency and quality are tracked as experiment metrics.
        </p>
      </div>
    </aside>
  );
}

/* ── Message list ── */

interface MessageListProps {
  messages: ChatMessage[];
  isLoading: boolean;
  feedback: Record<number, FeedbackRating>;
  sendFeedback: (msgId: number, rating: FeedbackRating) => Promise<void>;
  messagesEndRef: React.RefObject<HTMLDivElement | null>;
}

function MessageList({
  messages,
  isLoading,
  feedback,
  sendFeedback,
  messagesEndRef,
}: MessageListProps) {
  return (
    <div className="flex-1 overflow-y-auto px-8 py-6 flex flex-col gap-3">
      {messages.length === 0 && (
        <div className="flex-1 flex items-center justify-center text-center">
          <div>
            <p className="text-lg text-zinc-600 mb-1.5">Ask about stock data</p>
            <p className="text-[13px] text-zinc-700">
              Try: &quot;How did AAPL perform in 2023?&quot; or &quot;Compare
              GOOGL and MSFT in 2024&quot;
            </p>
          </div>
        </div>
      )}

      {messages.map((msg) => (
        <MessageBubble
          key={msg.id}
          msg={msg}
          feedback={feedback}
          sendFeedback={sendFeedback}
        />
      ))}

      {isLoading && (
        <div className="flex justify-start animate-fade-in">
          <div className="bg-[#16161a] border border-[#1e1e24] rounded-xl px-4 py-3">
            <div className="flex gap-1.5">
              {[0, 1, 2].map((i) => (
                <div
                  key={i}
                  className="w-2 h-2 rounded-full bg-zinc-600 animate-bounce"
                  style={{ animationDelay: `${i * 0.15}s` }}
                />
              ))}
            </div>
          </div>
        </div>
      )}

      <div ref={messagesEndRef} />
    </div>
  );
}

/* ── Ticker sidebar (right) ── */

interface TickerSidebarProps {
  onInsert: (ticker: string) => void;
}

function TickerSidebar({ onInsert }: TickerSidebarProps) {
  const [filter, setFilter] = useState("");

  const filtered = filter
    ? TICKERS.filter(
        (t) =>
          t.ticker.toLowerCase().includes(filter.toLowerCase()) ||
          t.name.toLowerCase().includes(filter.toLowerCase())
      )
    : TICKERS;

  return (
    <aside className="w-72 min-w-72 bg-[#0f0f12] border-l border-[#1e1e24] flex flex-col">
      <div className="px-3 pt-4 pb-2">
        <h2 className="text-[11px] font-semibold text-zinc-500 uppercase tracking-wider mb-2.5">
          Tickers
        </h2>
        <input
          type="text"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Search..."
          className="w-full bg-[#09090b] border border-zinc-800 rounded-lg px-2.5 py-1.5 text-xs text-zinc-50 outline-none focus:border-blue-500 placeholder:text-zinc-600"
        />
      </div>

      <div className="flex-1 overflow-y-auto px-2 pb-3">
        <div className="grid grid-cols-2 gap-1">
          {filtered.map((t) => (
            <TickerRow key={t.ticker} ticker={t} onInsert={onInsert} />
          ))}
        </div>

        {filtered.length === 0 && (
          <p className="text-[11px] text-zinc-600 text-center mt-4 w-full">
            No matches
          </p>
        )}
      </div>

      <div className="px-3 py-2.5 border-t border-[#1e1e24]">
        <p className="text-[10px] text-zinc-700 leading-relaxed">
          Double-click a ticker to add it to your message
        </p>
      </div>
    </aside>
  );
}

function TickerRow({
  ticker,
  onInsert,
}: {
  ticker: TickerInfo;
  onInsert: (t: string) => void;
}) {
  const [imgErr, setImgErr] = useState(false);

  return (
    <button
      onDoubleClick={() => onInsert(ticker.ticker)}
      className="flex items-center gap-2 px-2 py-1.5 rounded-lg transition-colors duration-100 hover:bg-[#16161a] active:bg-[#1c1c21] cursor-pointer select-none group"
      title={`${ticker.name} (${ticker.ticker}) — double-click to insert`}
    >
      <div className="w-7 h-7 rounded-full bg-[#16161a] border border-[#1e1e24] flex items-center justify-center shrink-0 overflow-hidden">
        {!imgErr ? (
          <img
            src={ticker.logoUrl}
            alt={ticker.name}
            className="w-5 h-5 object-contain"
            loading="lazy"
            onError={() => setImgErr(true)}
          />
        ) : (
          <span className="text-[9px] font-bold text-zinc-500">
            {ticker.ticker.slice(0, 2)}
          </span>
        )}
      </div>
      <div className="text-[11px] font-semibold text-zinc-400 truncate group-hover:text-zinc-200">
        {ticker.ticker}
      </div>
    </button>
  );
}

/* ── Single message bubble ── */

interface MessageBubbleProps {
  msg: ChatMessage;
  feedback: Record<number, FeedbackRating>;
  sendFeedback: (msgId: number, rating: FeedbackRating) => Promise<void>;
}

function MessageBubble({ msg, feedback, sendFeedback }: MessageBubbleProps) {
  const sm = getStrategyMeta(msg.strategy ?? "error");

  return (
    <div
      className={`flex animate-fade-in ${
        msg.role === "user" ? "justify-end" : "justify-start"
      }`}
    >
      <div
        className={`max-w-[640px] rounded-xl px-4 py-3 ${
          msg.role === "user"
            ? "bg-blue-600 text-white"
            : "bg-[#16161a] border border-[#1e1e24] text-zinc-200"
        }`}
      >
        {/* Strategy badge + timing */}
        {msg.role === "assistant" && msg.strategy !== "error" && (
          <div className="flex items-center gap-2 mb-2 flex-wrap">
            <span
              className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full ${sm.badgeClass}`}
            >
              {msg.strategy}
            </span>
            <span className="text-[11px] text-zinc-600">
              {msg.latency}ms total
            </span>
            {msg.retrievalMs && (
              <span className="text-[11px] text-zinc-700">
                (retrieval {msg.retrievalMs}ms · generation {msg.generationMs}
                ms)
              </span>
            )}
          </div>
        )}

        {/* Render text + inline charts */}
        {parseContent(msg.content).map((seg, i) =>
          seg.type === "chart" ? (
            <ChartBlock key={i} spec={seg.value} />
          ) : (
            <div key={i} className="msg-markdown text-sm leading-[1.7]">
              <Markdown>{seg.value}</Markdown>
            </div>
          )
        )}

        {/* Sources */}
        {msg.sources && msg.sources.length > 0 && (
          <div className="mt-2.5 pt-2 border-t border-[#1e1e24]">
            <div className="text-[10px] text-zinc-600 uppercase tracking-wide mb-1.5">
              Sources
            </div>
            <div className="flex flex-wrap gap-1.5 max-h-28 overflow-y-auto">
              {msg.sources.map((src, i) => (
                <span
                  key={i}
                  className="text-[11px] bg-[#1c1c21] border border-zinc-800 rounded-md px-2 py-0.5 text-zinc-500"
                >
                  {src.ticker} · {src.date}
                  {src.close != null ? ` · $${src.close.toFixed(2)}` : ""}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Thumbs feedback */}
        {msg.role === "assistant" && msg.strategy !== "error" && (
          <div className="flex items-center gap-1 mt-2 pt-2 border-t border-[#1e1e24]">
            <button
              onClick={() => sendFeedback(msg.id, "up")}
              className={`p-1 rounded-md transition-colors duration-150 ${
                feedback[msg.id] === "up"
                  ? "text-emerald-400 bg-emerald-400/10"
                  : "text-zinc-600 hover:text-zinc-400 hover:bg-zinc-800"
              }`}
              title="Helpful"
            >
              <ThumbUpIcon filled={feedback[msg.id] === "up"} />
            </button>
            <button
              onClick={() => sendFeedback(msg.id, "down")}
              className={`p-1 rounded-md transition-colors duration-150 ${
                feedback[msg.id] === "down"
                  ? "text-red-400 bg-red-400/10"
                  : "text-zinc-600 hover:text-zinc-400 hover:bg-zinc-800"
              }`}
              title="Not helpful"
            >
              <ThumbDownIcon filled={feedback[msg.id] === "down"} />
            </button>
            {feedback[msg.id] && (
              <span className="text-[11px] text-zinc-600 ml-1">
                {feedback[msg.id] === "up" ? "Thanks!" : "Noted"}
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
