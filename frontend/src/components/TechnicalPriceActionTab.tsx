import React, { useState } from "react";
import { BarChart3, Layers } from "lucide-react";
import { IndexPriceActionReport, IndexTechnicalReport } from "../types";
import { PctText, SentimentBadge } from "./Badge";
import { PriceChart } from "./PriceChart";

export function TechnicalPriceActionTab({
  tech,
  pa,
}: {
  tech: IndexTechnicalReport;
  pa: IndexPriceActionReport;
}) {
  const [timeframe, setTimeframe] = useState<"15m" | "1D">("15m");
  const activeChart = timeframe === "15m" && tech.chart_data_15m?.length > 0 ? tech.chart_data_15m : tech.chart_data;
  const activeIndicators = timeframe === "15m" && tech.intraday_15m_indicators?.length > 0 ? tech.intraday_15m_indicators : tech.indicators;
  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="text-base font-bold text-white">NIFTY 50</span>
          <span className="font-mono text-sm font-semibold text-slate-200">
            ₹{tech.spot_price.toLocaleString("en-IN")}
          </span>
          <PctText value={tech.change_pct} className="text-xs" />
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs">
          <div className="flex items-center gap-1.5">
            <span className="text-slate-400">15m Candles:</span>
            <SentimentBadge sentiment={tech.intraday_15m_sentiment || "Neutral"} />
          </div>
          <div className="flex items-center gap-1.5">
            <span className="text-slate-400">Daily Ind:</span>
            <SentimentBadge sentiment={tech.sentiment} />
          </div>
          <div className="flex items-center gap-1.5">
            <span className="text-slate-400">Price Action:</span>
            <SentimentBadge sentiment={pa.sentiment} />
          </div>
          <span className="font-mono rounded-lg bg-slate-800 px-2.5 py-1 text-slate-300">
            ATR(14): {tech.atr_14} pts ({tech.atr_pct}%)
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="xl:col-span-2 rounded-2xl border border-slate-800/80 bg-[#0f1623] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-sky-400" />
              <h3 className="text-sm font-semibold text-white">
                NIFTY 50 {timeframe === "15m" ? "15-Minute Chart (Last 50 Candles)" : "Daily Chart (45 Sessions)"}
              </h3>
            </div>
            <div className="flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-900/70 p-0.5">
              {(["15m", "1D"] as const).map((tf) => (
                <button
                  key={tf}
                  onClick={() => setTimeframe(tf)}
                  className={`px-2.5 py-1 rounded-md text-[11px] font-semibold cursor-pointer transition-colors ${
                    timeframe === tf ? "bg-sky-500/20 text-sky-200" : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {tf === "15m" ? "15m Candles" : "Daily (1D)"}
                </button>
              ))}
            </div>
          </div>
          <PriceChart data={activeChart} pivot={pa.pivots.pivot} />
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400 border-t border-slate-800/70 pt-2.5">
            <span>{tech.intraday_summary}</span>
            {tech.intraday_15m_patterns?.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {tech.intraday_15m_patterns.map((p, i) => (
                  <span key={i} className="rounded-md bg-sky-500/15 border border-sky-500/30 px-2 py-0.5 text-[10px] text-sky-200">
                    {p}
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-5 flex flex-col justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Layers className="h-4 w-4 text-violet-400" />
              <h3 className="text-sm font-semibold text-white">CPR &amp; Key Price Levels</h3>
            </div>
            <div className="space-y-1.5 font-mono text-xs">
              {[
                { label: "R2 Resistance", val: pa.pivots.r2, cls: "text-rose-300" },
                { label: "R1 Resistance", val: pa.pivots.r1, cls: "text-rose-400" },
                { label: "PDH (Prev High)", val: pa.pivots.pdh, cls: "text-amber-300" },
                { label: "CPR Top (TC)", val: pa.pivots.tc, cls: "text-violet-300" },
                { label: "Central Pivot", val: pa.pivots.pivot, cls: "text-white font-bold" },
                { label: "CPR Bottom (BC)", val: pa.pivots.bc, cls: "text-violet-300" },
                { label: "PDL (Prev Low)", val: pa.pivots.pdl, cls: "text-amber-300" },
                { label: "S1 Support", val: pa.pivots.s1, cls: "text-emerald-400" },
                { label: "S2 Support", val: pa.pivots.s2, cls: "text-emerald-300" },
              ].map((row) => (
                <div key={row.label} className="flex items-center justify-between rounded-lg bg-slate-900/50 px-3 py-1.5">
                  <span className="text-slate-400 font-sans text-[11px]">{row.label}</span>
                  <span className={row.cls}>{row.val.toLocaleString("en-IN")}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl bg-violet-500/10 border border-violet-500/25 px-3 py-2 text-[11px] text-violet-200">
            CPR Width: <strong className="font-mono">{pa.pivots.cpr_width_pct}%</strong> — {pa.pivots.cpr_type}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 rounded-2xl border border-slate-800/80 bg-[#0f1623] p-5">
          <h3 className="text-sm font-semibold text-white mb-3">
            NIFTY 50 {timeframe === "15m" ? "15-Minute Candle Indicators" : "Daily Technical Indicators"}
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {activeIndicators.map((ind) => (
              <div key={ind.name} className="rounded-xl border border-slate-800/80 bg-slate-900/40 p-3 flex flex-col justify-between gap-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-200">{ind.name}</span>
                  <SentimentBadge sentiment={ind.signal} size="xs" />
                </div>
                <div className="font-mono text-xs text-sky-300">{ind.value}</div>
                <p className="text-[11px] text-slate-400 leading-snug">{ind.detail}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-5 space-y-4">
          <h3 className="text-sm font-semibold text-white">Pure Price Action Read</h3>
          <div className="space-y-3 text-xs">
            <div className="rounded-xl bg-slate-900/60 border border-slate-800 p-3">
              <div className="text-[10px] uppercase tracking-wider text-slate-500">Market Structure</div>
              <div className="mt-1 font-semibold text-slate-100">{pa.market_structure}</div>
            </div>
            <div className="rounded-xl bg-slate-900/60 border border-slate-800 p-3">
              <div className="text-[10px] uppercase tracking-wider text-slate-500">Gap &amp; Close Context</div>
              <div className="mt-1 text-slate-200">{pa.gap_context}</div>
            </div>
            <div>
              <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1.5">Candlestick Patterns</div>
              <div className="flex flex-wrap gap-1.5">
                {pa.candlestick_patterns.map((p, i) => (
                  <span key={i} className="rounded-lg bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200">{p}</span>
                ))}
              </div>
            </div>
            <div>
              <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1.5">Actionable Notes</div>
              <ul className="space-y-1.5 text-slate-300">
                {pa.setup_notes.map((n, i) => (
                  <li key={i} className="flex items-start gap-1.5">
                    <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-sky-400 shrink-0" />
                    <span>{n}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
