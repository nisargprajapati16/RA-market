import React from "react";
import { ExternalLink, Globe, Coins, Droplets } from "lucide-react";
import { Agent2MacroOutput } from "../types";
import { PctText, SentimentBadge } from "./Badge";

export function GlobalCommoditiesTab({ macro }: { macro: Agent2MacroOutput }) {
  return (
    <div className="space-y-6">
      {/* Gold & Crude Oil */}
      <section className="space-y-3">
        <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500/15 text-amber-400">
              <Coins className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-semibold text-white">
                  Gold & Crude Oil Buying / Sell-off Monitor
                </h2>
                <SentimentBadge sentiment={macro.commodities_sentiment} />
              </div>
              <p className="text-xs text-slate-400 mt-0.5">{macro.commodities_summary}</p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Gold:</span>
            <SentimentBadge sentiment={macro.gold_sentiment} size="xs" />
            <span className="text-slate-400 ml-2">Crude:</span>
            <SentimentBadge sentiment={macro.crude_sentiment} size="xs" />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {macro.commodities.map((c) => (
            <div key={c.ticker} className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-4 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  {c.category === "gold" ? (
                    <Coins className="h-4 w-4 text-amber-400" />
                  ) : (
                    <Droplets className="h-4 w-4 text-sky-400" />
                  )}
                  <div>
                    <h3 className="text-sm font-bold text-white">{c.name}</h3>
                    <span className="font-mono text-[11px] text-slate-400">
                      {c.ticker} · {c.unit}
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-mono text-base font-bold text-white">
                    {c.price ? `$${c.price.toLocaleString()}` : "—"}
                  </div>
                  <div className="flex items-center justify-end gap-2 text-xs">
                    <PctText value={c.change_pct} />
                    <span className="text-[10px] text-slate-500">
                      5D <PctText value={c.five_day_change_pct} />
                    </span>
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-900/60 border border-slate-800/70 px-3 py-2 text-xs">
                <div>
                  <span className="text-slate-400 mr-1.5">Flow:</span>
                  <span className="font-semibold text-slate-100">{c.flow_signal}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="text-[11px] text-slate-400">India Impact:</span>
                  <SentimentBadge sentiment={c.india_equity_impact} size="xs" />
                </div>
              </div>

              <p className="text-xs text-slate-300 leading-relaxed">{c.impact_rationale}</p>

              {c.news.length > 0 && (
                <div className="pt-2 border-t border-slate-800/70 space-y-1.5">
                  {c.news.map((n, idx) => (
                    <a
                      key={idx}
                      href={n.link || "#"}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-start justify-between gap-2 text-[11px] text-slate-300 hover:text-white transition-colors"
                    >
                      <span className="line-clamp-1">{n.title}</span>
                      <ExternalLink className="h-3 w-3 shrink-0 text-slate-500 mt-0.5" />
                    </a>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Global Markets & News */}
      <section className="space-y-3">
        <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-500/15 text-sky-400">
              <Globe className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-semibold text-white">Global Markets & Cross-Sector News</h2>
                <SentimentBadge sentiment={macro.global_sentiment} />
              </div>
              <p className="text-xs text-slate-400 mt-0.5">{macro.global_summary}</p>
            </div>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {Object.entries(macro.sector_bias).map(([sec, bias]) => (
              <div
                key={sec}
                className="flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900/50 px-2 py-1 text-[11px]"
              >
                <span className="text-slate-300">{sec}</span>
                <SentimentBadge sentiment={bias} size="xs" />
              </div>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2.5">
          {macro.global_markets.map((gm) => (
            <div
              key={gm.ticker}
              className="rounded-xl border border-slate-800/80 bg-[#0f1623] p-3 flex flex-col justify-between gap-1.5"
            >
              <div className="flex items-center justify-between gap-1">
                <span className="text-xs font-semibold text-slate-200 truncate">{gm.name}</span>
                <span className="text-[10px] text-slate-500">{gm.region}</span>
              </div>
              <div className="flex items-baseline justify-between">
                <span className="font-mono text-sm font-bold text-white">
                  {gm.price ? gm.price.toLocaleString() : "—"}
                </span>
                <PctText value={gm.change_pct} className="text-xs" />
              </div>
              <div className="flex items-center justify-between pt-1 border-t border-slate-800/60">
                <span className="text-[10px] text-slate-400 truncate pr-1">{gm.impact_sectors}</span>
                <SentimentBadge sentiment={gm.impact_on_india} size="xs" />
              </div>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {macro.news_impacts.map((n, idx) => (
            <a
              key={idx}
              href={n.link || "#"}
              target="_blank"
              rel="noreferrer"
              className="rounded-xl border border-slate-800/80 bg-[#0f1623] p-3.5 hover:border-slate-700 transition-all flex flex-col justify-between gap-2"
            >
              <div className="flex items-start justify-between gap-2">
                <h4 className="text-xs font-medium text-slate-100 leading-snug">{n.title}</h4>
                <SentimentBadge sentiment={n.sentiment} size="xs" />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                <span className="text-slate-400">
                  {n.source} · <span className="text-sky-400/90">{n.impact_note}</span>
                </span>
                <div className="flex flex-wrap gap-1">
                  {n.affected_stocks.slice(0, 5).map((s) => (
                    <span key={s} className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}
