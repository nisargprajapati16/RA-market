import React, { useEffect } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  ShieldAlert,
  Sparkles,
  X,
} from "lucide-react";
import { DetailsModalPayload } from "../types";
import { SentimentBadge } from "./Badge";

export function DecisionDetailsModal({
  payload,
  onClose,
}: {
  payload: DetailsModalPayload | null;
  onClose: () => void;
}) {
  useEffect(() => {
    if (!payload) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [payload, onClose]);

  if (!payload) return null;
  const { evidence } = payload;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm animate-fadeIn"
      onClick={onClose}
    >
      <div
        className="relative h-full w-full max-w-2xl overflow-y-auto border-l border-slate-800 bg-[#0b111d] p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4 pb-4 border-b border-slate-800">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/15 border border-sky-500/30 px-2.5 py-0.5 text-[11px] font-semibold text-sky-300">
                <Sparkles className="h-3 w-3" />
                {payload.badgeText}
              </span>
              {payload.confidence !== undefined && (
                <span className="font-mono text-xs text-slate-400">
                  Confidence: <strong className="text-white">{payload.confidence.toFixed(0)}%</strong>
                </span>
              )}
            </div>
            <h2 className="mt-2 text-xl font-bold text-white">{payload.title}</h2>
            <p className="text-xs text-slate-400 mt-0.5">{payload.subtitle}</p>
          </div>
          <button
            onClick={onClose}
            className="rounded-xl border border-slate-800 bg-slate-900 p-2 text-slate-400 hover:text-white hover:bg-slate-800 transition-colors cursor-pointer"
            aria-label="Close details"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-5 space-y-5">
          {/* Trade Plan Summary Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3">
              <div className="text-[10px] uppercase tracking-wider text-slate-400">Entry</div>
              <div className="mt-1 font-mono text-sm font-bold text-white">{payload.entry}</div>
            </div>
            <div className="rounded-xl border border-rose-500/30 bg-rose-950/20 p-3">
              <div className="text-[10px] uppercase tracking-wider text-rose-300/80">Stop Loss</div>
              <div className="mt-1 font-mono text-sm font-bold text-rose-300">{payload.stopLoss}</div>
            </div>
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-3">
              <div className="text-[10px] uppercase tracking-wider text-emerald-300/80">Target 1</div>
              <div className="mt-1 font-mono text-sm font-bold text-emerald-300">{payload.target1}</div>
            </div>
            <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/30 p-3">
              <div className="text-[10px] uppercase tracking-wider text-emerald-200/80">Target 2</div>
              <div className="mt-1 font-mono text-sm font-bold text-emerald-200">{payload.target2}</div>
            </div>
          </div>

          {/* Decision Thesis */}
          <div className="rounded-xl border border-sky-500/25 bg-sky-950/15 p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-sky-300">
              Decision Rationale Summary
            </div>
            <p className="mt-1.5 text-sm text-slate-200 leading-relaxed">{evidence.summary}</p>
          </div>

          {/* Weighted Decision Factors */}
          {evidence.factors.length > 0 && (
            <div className="space-y-2.5">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                What Drove This Call (Multi-Factor Score Breakdown)
              </h3>
              <div className="space-y-2">
                {evidence.factors.map((f, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-slate-800/90 bg-slate-900/50 p-3.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-100">{f.name}</span>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs text-slate-300">{f.score.toFixed(0)}/100</span>
                        <SentimentBadge sentiment={f.signal} size="xs" />
                      </div>
                    </div>
                    <div className="mt-2 h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          f.signal === "Positive"
                            ? "bg-emerald-400"
                            : f.signal === "Negative"
                            ? "bg-rose-400"
                            : "bg-amber-400"
                        }`}
                        style={{ width: `${Math.min(100, Math.max(4, f.score))}%` }}
                      />
                    </div>
                    <p className="mt-2 text-xs text-slate-400 leading-snug">{f.detail}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Technical Snapshot Grid */}
          {Object.keys(evidence.technical_snapshot).length > 0 && (
            <div className="space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Key Numbers & Technical Levels
              </h3>
              <div className="grid grid-cols-2 gap-2">
                {Object.entries(evidence.technical_snapshot).map(([k, v]) => (
                  <div
                    key={k}
                    className="rounded-lg border border-slate-800/80 bg-slate-900/40 px-3 py-2 flex flex-col"
                  >
                    <span className="text-[10px] text-slate-500">{k}</span>
                    <span className="font-mono text-xs font-medium text-slate-200 mt-0.5">{v}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Supporting Catalysts */}
          {evidence.catalysts.length > 0 && (
            <div className="space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Supporting Catalysts & Triggers
              </h3>
              <div className="space-y-1.5">
                {evidence.catalysts.map((c, i) => (
                  <div key={i} className="flex items-start gap-2 text-xs text-slate-200">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                    <span>{c}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Invalidation & Risk Management */}
          <div className="rounded-xl border border-amber-500/25 bg-amber-950/15 p-4 space-y-2">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-300">
              <ShieldAlert className="h-4 w-4" />
              Invalidation & Risk Rules
            </div>
            {evidence.invalidation_rule && (
              <p className="text-xs text-amber-100/90 font-medium">{evidence.invalidation_rule}</p>
            )}
            {evidence.risk_notes.map((r, i) => (
              <div key={i} className="flex items-start gap-2 text-xs text-amber-200/80">
                <AlertTriangle className="h-3.5 w-3.5 text-amber-400 shrink-0 mt-0.5" />
                <span>{r}</span>
              </div>
            ))}
          </div>

          {/* News Headlines */}
          {evidence.news.length > 0 && (
            <div className="space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Latest News & Corporate Filings Considered
              </h3>
              <div className="space-y-2">
                {evidence.news.map((n, i) => (
                  <a
                    key={i}
                    href={n.link || "#"}
                    target="_blank"
                    rel="noreferrer"
                    className="block rounded-xl border border-slate-800/80 bg-slate-900/50 p-3 hover:border-slate-700 transition-colors"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-xs text-slate-200 leading-snug">{n.title}</span>
                      <ExternalLink className="h-3.5 w-3.5 shrink-0 text-slate-500 mt-0.5" />
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-[10px] text-slate-500">
                      <span>{n.source} · {n.published}</span>
                      <SentimentBadge sentiment={n.sentiment} size="xs" />
                    </div>
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
