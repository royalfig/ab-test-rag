import type { Strategy, TickerInfo } from "./types";

interface StrategyMeta {
  dotClass: string;
  badgeClass: string;
}

export const STRATEGY_META: Record<Strategy, StrategyMeta> = {
  semantic: {
    dotClass: "bg-blue-500",
    badgeClass: "bg-blue-500/15 text-blue-400 border border-blue-500/30",
  },
  keyword: {
    dotClass: "bg-emerald-500",
    badgeClass: "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30",
  },
  hybrid: {
    dotClass: "bg-violet-400",
    badgeClass: "bg-violet-400/15 text-violet-300 border border-violet-400/30",
  },
  error: {
    dotClass: "bg-red-500",
    badgeClass: "bg-red-500/15 text-red-300 border border-red-500/30",
  },
};

export const STRATEGY_LEGEND = [
  { key: "semantic" as const, label: "Semantic", desc: "vector similarity" },
  { key: "keyword" as const, label: "Keyword", desc: "ticker / date match" },
  { key: "hybrid" as const, label: "Hybrid", desc: "keyword + rerank" },
];

export function getStrategyMeta(strategy: string): StrategyMeta {
  return STRATEGY_META[strategy as Strategy] ?? STRATEGY_META.error;
}

/* ── Ticker catalogue ── */

/** Logo helper – uses logo.dev for clean company logos */
const logo = (domain: string) =>
  `https://img.logo.dev/${domain}?token=pk_cOeqEzWrSxyZDQmpkdKBjA&size=64`;

export const TICKERS: TickerInfo[] = [
  // US Tech
  { ticker: "AAPL", name: "Apple", logoUrl: logo("apple.com") },
  { ticker: "MSFT", name: "Microsoft", logoUrl: logo("microsoft.com") },
  { ticker: "GOOGL", name: "Alphabet", logoUrl: logo("google.com") },
  { ticker: "AMZN", name: "Amazon", logoUrl: logo("amazon.com") },
  { ticker: "META", name: "Meta", logoUrl: logo("meta.com") },
  { ticker: "NVDA", name: "NVIDIA", logoUrl: logo("nvidia.com") },
  { ticker: "TSLA", name: "Tesla", logoUrl: logo("tesla.com") },
  { ticker: "NFLX", name: "Netflix", logoUrl: logo("netflix.com") },
  { ticker: "AMD", name: "AMD", logoUrl: logo("amd.com") },
  { ticker: "AVGO", name: "Broadcom", logoUrl: logo("broadcom.com") },
  { ticker: "ORCL", name: "Oracle", logoUrl: logo("oracle.com") },
  { ticker: "CSCO", name: "Cisco", logoUrl: logo("cisco.com") },
  { ticker: "ASML", name: "ASML", logoUrl: logo("asml.com") },
  { ticker: "PLTR", name: "Palantir", logoUrl: logo("palantir.com") },
  { ticker: "MU", name: "Micron", logoUrl: logo("micron.com") },
  { ticker: "LRCX", name: "Lam Research", logoUrl: logo("lamresearch.com") },
  { ticker: "TSM", name: "TSMC", logoUrl: logo("tsmc.com") },

  // US Finance
  { ticker: "JPM", name: "JPMorgan", logoUrl: logo("jpmorganchase.com") },
  { ticker: "V", name: "Visa", logoUrl: logo("visa.com") },
  { ticker: "MA", name: "Mastercard", logoUrl: logo("mastercard.com") },
  { ticker: "BAC", name: "Bank of America", logoUrl: logo("bankofamerica.com") },
  { ticker: "BRK-B", name: "Berkshire", logoUrl: logo("berkshirehathaway.com") },

  // US Healthcare
  { ticker: "LLY", name: "Eli Lilly", logoUrl: logo("lilly.com") },
  { ticker: "JNJ", name: "J&J", logoUrl: logo("jnj.com") },
  { ticker: "ABBV", name: "AbbVie", logoUrl: logo("abbvie.com") },
  { ticker: "MRK", name: "Merck", logoUrl: logo("merck.com") },
  { ticker: "AZN", name: "AstraZeneca", logoUrl: logo("astrazeneca.com") },

  // US Consumer / Industrial
  { ticker: "WMT", name: "Walmart", logoUrl: logo("walmart.com") },
  { ticker: "COST", name: "Costco", logoUrl: logo("costco.com") },
  { ticker: "HD", name: "Home Depot", logoUrl: logo("homedepot.com") },
  { ticker: "KO", name: "Coca-Cola", logoUrl: logo("coca-cola.com") },
  { ticker: "PG", name: "P&G", logoUrl: logo("pg.com") },
  { ticker: "CAT", name: "Caterpillar", logoUrl: logo("caterpillar.com") },
  { ticker: "GE", name: "GE", logoUrl: logo("ge.com") },

  // US Energy
  { ticker: "XOM", name: "ExxonMobil", logoUrl: logo("exxonmobil.com") },
  { ticker: "CVX", name: "Chevron", logoUrl: logo("chevron.com") },

  // International
  { ticker: "BABA", name: "Alibaba", logoUrl: logo("alibaba.com") },
  { ticker: "TM", name: "Toyota", logoUrl: logo("toyota.com") },
  { ticker: "HSBC", name: "HSBC", logoUrl: logo("hsbc.com") },
  { ticker: "0700.HK", name: "Tencent", logoUrl: logo("tencent.com") },
  { ticker: "MC.PA", name: "LVMH", logoUrl: logo("lvmh.com") },
  { ticker: "NOVN.SW", name: "Novartis", logoUrl: logo("novartis.com") },
  { ticker: "ROG.SW", name: "Roche", logoUrl: logo("roche.com") },
  { ticker: "2222.SR", name: "Aramco", logoUrl: logo("aramco.com") },
  { ticker: "005930.KS", name: "Samsung", logoUrl: logo("samsung.com") },
  { ticker: "000660.KS", name: "SK Hynix", logoUrl: logo("skhynix.com") },
  { ticker: "0939.HK", name: "CCB", logoUrl: logo("ccb.com") },
  { ticker: "1288.HK", name: "ABC Bank", logoUrl: logo("abchina.com") },
  { ticker: "1398.HK", name: "ICBC", logoUrl: logo("icbc.com.cn") },
];
