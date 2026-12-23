import React, { useMemo, useState } from "react";
import { ChevronDown, ChevronUp, ExternalLink, Search } from "lucide-react";
import { Sentiment, StockAnalysis } from "../types";
import { PctText, SentimentBadge } from "./Badge";

interface Props {
  title: string;
  subtitle: string;
  overallSentiment: Sentiment;
  overallScore: number;
  positiveCount: number;
  negativeCount: number;
  neutralCount: number;
  items: StockAnalysis[];
  isBank?: boolean;
}

function StockCard({ stock, isBank }: { stock: StockAnalysis; isBank?: boolean }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-4 flex flex-col justify-between transition-all hover:border-slate-700/90">
      <div>
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className="text-sm font-bold text-white">{stock.symbol}</span>
              {stock.weight_hint && (
                <span className="rounded bg-sky-500/15 px-1.5 py-0.5 font-mono text-[10px] text-sky-300">
                  Wt {stock.weight_hint}
                </span>
              )}
              <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400">
                {stock.sector}
              </span>
            </div>
            <p className="text-xs text-slate-400 truncate mt-0.5">{stock.name}</p>
          </div>
          <SentimentBadge sentiment={stock.sentiment} size="sm" />
        </div>

        {/* Price & Momentum metrics */}
        <div className="mt-3 flex items-center justify-between rounded-xl bg-slate-900/60 border border-slate-800/70 px-3 py-2 text-xs">
          <div>
            <span className="font-mono font-semibold text-slate-100">
              {stock.last_price ? `₹${stock.last_price.toLocaleString("en-IN")}` : "—"}
            </span>
            <span className="ml-2">
              <PctText value={stock.change_pct} className="text-xs" />
            </span>
          </div>
          <div className="flex items-center gap-2.5 font-mono text-[11px] text-slate-400">
            <span>5D: <PctText value={stock.five_day_change_pct} /></span>
            <span>RSI: <strong className="text-slate-200">{stock.rsi_14 ?? "—"}</strong></span>
          </div>
        </div>

        {/* 3 Required Pillars */}
        <div className="mt-3 space-y-1.5">
          {[
            {
              label: isBank ? "Bulk Deal / Credit Mandate" : "New Bulk / Upcoming Order",
              pillar: stock.bulk_order,
            },
            { label: "Major Changes", pillar: stock.major_changes },
            { label: "Quarterly Results Chance", pillar: stock.quarterly_results },
          ].map(({ label, pillar }) => (
            <div
              key={label}
              className="rounded-lg border border-slate-800/70 bg-slate-900/35 px-2.5 py-1.5"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-medium text-slate-300">{label}</span>
                <SentimentBadge sentiment={pillar.status} size="xs" />
              </div>
              <p className="text-[11px] text-slate-400 mt-0.5 leading-snug">{pillar.summary}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Expandable Headlines */}
      <div className="mt-3 pt-2 border-t border-slate-800/70">
        <button
          onClick={() => setOpen((v) => !v)}
          className="w-full flex items-center justify-between text-[11px] font-medium text-slate-400 hover:text-slate-200 transition-colors"
        >
          <span>
            {stock.headlines.length > 0
              ? `${stock.headlines.length} Recent News / Filings`
              : "No recent news headlines"}
          </span>
          {stock.headlines.length > 0 &&
            (open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />)}
        </button>

        {open && stock.headlines.length > 0 && (
          <div className="mt-2 space-y-1.5 max-h-48 overflow-y-auto pr-1">
            {stock.headlines.map((h, i) => (
              <a
                key={i}
                href={h.link || "#"}
                target="_blank"
                rel="noreferrer"
                className="block rounded-lg bg-slate-900/70 p-2 hover:bg-slate-800/80 transition-colors"
              >
                <div className="flex items-start justify-between gap-1.5">
                  <span className="text-[11px] text-slate-200 leading-snug">{h.title}</span>
                  <ExternalLink className="h-3 w-3 shrink-0 text-slate-500 mt-0.5" />
                </div>
                <div className="mt-1 flex items-center justify-between text-[10px] text-slate-500">
                  <span>{h.source}</span>
                  <SentimentBadge sentiment={h.sentiment} size="xs" />
                </div>
              </a>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export function EquityScannerTab({
  title,
  subtitle,
  overallSentiment,
  overallScore,
  positiveCount,
  negativeCount,
  neutralCount,
  items,
  isBank,
}: Props) {
  const [query, setQuery] = useState("");
  const [filterSent, setFilterSent] = useState<"All" | Sentiment>("All");
  const [filterPillar, setFilterPillar] = useState<"All" | "Orders" | "Changes" | "Results">("All");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items.filter((st) => {
      if (filterSent !== "All" && st.sentiment !== filterSent) return false;
      if (filterPillar === "Orders" && st.bulk_order.status === "Neutral") return false;
      if (filterPillar === "Changes" && st.major_changes.status === "Neutral") return false;
      if (filterPillar === "Results" && st.quarterly_results.status === "Neutral") return false;
      if (q && !st.symbol.toLowerCase().includes(q) && !st.name.toLowerCase().includes(q) && !st.sector.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [items, query, filterSent, filterPillar]);

  return (
    <div className="space-y-4">
      {/* Summary Header Card */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h2 className="text-sm font-semibold text-white">{title}</h2>
            <SentimentBadge sentiment={overallSentiment} size="sm" />
            <span className="font-mono text-xs text-slate-400">
              Score {overallScore > 0 ? "+" : ""}
              {overallScore}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">{subtitle}</p>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs">
          <span className="rounded-lg bg-emerald-500/15 border border-emerald-500/25 px-2.5 py-1 text-emerald-300">
            +{positiveCount} Positive
          </span>
          <span className="rounded-lg bg-rose-500/15 border border-rose-500/25 px-2.5 py-1 text-rose-300">
            -{negativeCount} Negative
          </span>
          <span className="rounded-lg bg-slate-800 border border-slate-700 px-2.5 py-1 text-slate-300">
            {neutralCount} Neutral
          </span>
        </div>
      </div>

      {/* Filters Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search symbol, company, or sector..."
            className="w-full rounded-xl border border-slate-800 bg-[#0f1623] pl-9 pr-3 py-2 text-xs text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-sky-500/60"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center rounded-xl border border-slate-800 bg-[#0f1623] p-1">
            {(["All", "Positive", "Negative", "Neutral"] as const).map((s) => (
              <button
                key={s}
                onClick={() => setFilterSent(s)}
                className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-colors ${
                  filterSent === s
                    ? "bg-slate-800 text-white"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {s}
              </button>
            ))}
          </div>

          <div className="flex items-center rounded-xl border border-slate-800 bg-[#0f1623] p-1">
            {(["All", "Orders", "Changes", "Results"] as const).map((p) => (
              <button
                key={p}
                onClick={() => setFilterPillar(p)}
                className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-colors ${
                  filterPillar === p
                    ? "bg-sky-500/20 text-sky-300"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {p === "All" ? "All Triggers" : p}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Cards Grid */}
      {filtered.length === 0 ? (
        <div className="rounded-2xl border border-slate-800 bg-[#0f1623] p-8 text-center text-xs text-slate-400">
          No companies match the active filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3.5">
          {filtered.map((st) => (
            <StockCard key={st.symbol} stock={st} isBank={isBank} />
          ))}
        </div>
      )}
    </div>
  );
}
