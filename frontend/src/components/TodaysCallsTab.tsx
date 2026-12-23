import React from "react";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  CheckCircle2,
  ChevronRight,
  Clock,
  Coffee,
  Info,
  ShieldAlert,
  Sparkles,
  Target,
  Trophy,
} from "lucide-react";
import { DetailsModalPayload, FullAnalysisReport } from "../types";
import { SentimentBadge } from "./Badge";

interface Props {
  report: FullAnalysisReport;
  onInspectDetails: (payload: DetailsModalPayload) => void;
  onGoToTrackRecord: () => void;
}

export function TodaysCallsTab({ report, onInspectDetails, onGoToTrackRecord }: Props) {
  const call = report.agent5_option_call;
  const tr = report.track_record;
  const isCE = call.option_type === "CE";
  const isDayOff = !call.trade_possible || call.action === "ENJOY DAY OFF";

  const borderCls = isDayOff
    ? "border-slate-700/80"
    : isCE
    ? "border-emerald-500/45 ring-1 ring-emerald-500/20"
    : "border-rose-500/45 ring-1 ring-rose-500/20";

  const actionCls = isCE
    ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/35"
    : "bg-rose-500/15 text-rose-300 border-rose-500/35";

  const inspectCall = () => {
    onInspectDetails({
      title: `NIFTY ${call.strike_price} ${call.option_type}`,
      subtitle: `${call.action} · Expiry ${call.expiry} · Spot ₹${call.spot_price.toLocaleString("en-IN")}`,
      badgeText: "NIFTY 50 Naked Option Decision",
      entry: call.entry_zone,
      stopLoss: `₹${call.stop_loss} (Spot ${call.spot_stop_loss})`,
      target1: `₹${call.target_1}`,
      target2: `₹${call.target_2}`,
      riskReward: call.risk_reward,
      confidence: call.confidence,
      evidence: call.decision_details,
    });
  };

  return (
    <div className="space-y-5 max-w-4xl mx-auto">
      {/* Compact Track Record Pulse */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <Trophy className="h-4 w-4 text-amber-400" />
          <span className="font-semibold text-white">NIFTY Track Record:</span>
          <span className="font-mono rounded-lg bg-slate-800 px-2 py-0.5 text-slate-200">
            Win Rate: <strong>{tr.win_rate_pct !== null && tr.win_rate_pct !== undefined ? `${tr.win_rate_pct}%` : "Tracking"}</strong>
          </span>
          <span className="font-mono rounded-lg bg-emerald-500/15 px-2 py-0.5 text-emerald-300">{tr.wins} Worked</span>
          <span className="font-mono rounded-lg bg-rose-500/15 px-2 py-0.5 text-rose-300">{tr.losses} SL Hit</span>
          <span className="font-mono rounded-lg bg-sky-500/15 px-2 py-0.5 text-sky-300">{tr.open_calls} Active</span>
        </div>
        <button
          onClick={onGoToTrackRecord}
          className="text-xs font-semibold text-sky-400 hover:text-sky-300 inline-flex items-center gap-1 cursor-pointer"
        >
          View History <ChevronRight className="h-3.5 w-3.5" />
        </button>
      </div>

      {tr.newly_resolved_count > 0 && (
        <div className="rounded-xl border border-emerald-500/35 bg-emerald-950/20 p-3.5 space-y-1">
          <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
            <CheckCircle2 className="h-4 w-4" />
            Verified on Refresh: {tr.newly_resolved_count} past NIFTY call(s) resolved!
          </div>
          {tr.newly_resolved_notes.map((n, i) => (
            <p key={i} className="text-xs text-emerald-100/90 pl-6">• {n}</p>
          ))}
        </div>
      )}

      {/* HERO NIFTY 50 CARD OR ENJOY DAY OFF */}
      {isDayOff ? (
        <div className="rounded-3xl border border-slate-800 bg-[#0f1623] p-8 shadow-2xl shadow-black/30 text-center space-y-5">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30">
            <Coffee className="h-8 w-8" />
          </div>
          <div className="max-w-lg mx-auto">
            <span className="inline-flex items-center gap-1 rounded-full bg-slate-800 px-3 py-1 text-[11px] font-semibold text-slate-300">
              NIFTY Spot ₹{call.spot_price.toLocaleString("en-IN")} {call.india_vix ? `· VIX ${call.india_vix}` : ""}
            </span>
            <h2 className="mt-3 text-2xl sm:text-3xl font-bold tracking-tight text-white">
              Enjoy Day Off
            </h2>
            <p className="mt-2 text-sm text-slate-400 leading-relaxed">
              No high-conviction NIFTY 50 naked option setup right now. Upstream signals are mixed — protecting capital is the best trade today.
            </p>
          </div>

          {/* 5-Pillar Consensus Strip so user can see the conflict at a glance */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-left pt-2">
            {Object.entries(call.agent_votes).map(([label, vote]) => (
              <div
                key={label}
                className="rounded-xl border border-slate-800/80 bg-slate-900/45 px-3 py-2 flex flex-col gap-1.5"
              >
                <span className="text-[10px] text-slate-400 truncate">{label}</span>
                <SentimentBadge sentiment={vote} size="xs" />
              </div>
            ))}
          </div>

          <div className="pt-2">
            <button
              onClick={inspectCall}
              className="inline-flex items-center gap-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 px-4 py-2 text-xs font-semibold text-slate-200 transition-all cursor-pointer"
            >
              <Info className="h-4 w-4" />
              View Why No Trade
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      ) : (
      <div className={`rounded-3xl border bg-[#0f1623] p-6 shadow-2xl shadow-black/30 space-y-5 ${borderCls}`}>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/15 border border-sky-500/30 px-2.5 py-0.5 text-[11px] font-semibold text-sky-300">
                <Sparkles className="h-3 w-3" /> Today&apos;s NIFTY 50 Call
              </span>
              <span className={`inline-flex items-center gap-1 rounded-full border px-3 py-0.5 text-xs font-bold ${actionCls}`}>
                {isCE ? <ArrowUpRight className="h-3.5 w-3.5" /> : <ArrowDownRight className="h-3.5 w-3.5" />}
                {call.action}
              </span>
            </div>
            <h2 className="mt-2.5 text-2xl sm:text-3xl font-bold tracking-tight text-white">
              NIFTY {call.strike_price} {call.option_type}
            </h2>
            <p className="mt-1 text-xs text-slate-400 font-mono">
              Expiry: {call.expiry} · Lot: {call.lot_size} · Spot: ₹{call.spot_price.toLocaleString("en-IN")} · {call.pricing_source}
            </p>
          </div>

          <div className="text-right">
            <div className="text-[11px] uppercase tracking-wider text-slate-400">Conviction</div>
            <div className="font-mono text-3xl font-bold text-white">{call.confidence.toFixed(0)}%</div>
            {call.india_vix && (
              <div className="font-mono text-[11px] text-slate-400 mt-0.5">VIX {call.india_vix}</div>
            )}
          </div>
        </div>

        {/* 4 Key Trade Numbers */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-4">
            <div className="text-[11px] text-slate-400">Buy Entry Zone</div>
            <div className="mt-1 font-mono text-base font-bold text-white">{call.entry_zone}</div>
            <div className="text-[10px] text-slate-500 mt-0.5 font-mono">Ref ₹{call.entry_price}</div>
          </div>
          <div className="rounded-2xl border border-rose-500/30 bg-rose-950/20 p-4">
            <div className="text-[11px] text-rose-300/80">Stop Loss</div>
            <div className="mt-1 font-mono text-base font-bold text-rose-300">₹{call.stop_loss.toFixed(1)}</div>
            <div className="text-[10px] text-slate-400 mt-0.5 font-mono">Spot SL {call.spot_stop_loss}</div>
          </div>
          <div className="rounded-2xl border border-emerald-500/30 bg-emerald-950/20 p-4">
            <div className="text-[11px] text-emerald-300/80">Target 1</div>
            <div className="mt-1 font-mono text-base font-bold text-emerald-300">₹{call.target_1.toFixed(1)}</div>
            <div className="text-[10px] text-slate-400 mt-0.5">Book 50% &amp; trail SL</div>
          </div>
          <div className="rounded-2xl border border-emerald-500/40 bg-emerald-950/30 p-4">
            <div className="text-[11px] text-emerald-200/80">Target 2</div>
            <div className="mt-1 font-mono text-base font-bold text-emerald-200">₹{call.target_2.toFixed(1)}</div>
            <div className="text-[10px] text-emerald-400/90 mt-0.5 font-mono">{call.risk_reward}</div>
          </div>
        </div>

        {/* Spot Trigger */}
        <div className="rounded-xl bg-slate-900/70 border border-slate-800 px-4 py-3 flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-2 text-slate-100 font-medium">
            <Target className="h-4 w-4 text-sky-400 shrink-0" />
            <span>{call.spot_trigger}</span>
          </div>
          {call.option_chain.pcr !== null && call.option_chain.pcr !== undefined && (
            <span className="font-mono text-[11px] text-slate-300">
              PCR {call.option_chain.pcr} · Max Pain {call.option_chain.max_pain}
            </span>
          )}
        </div>

        {/* 5-Pillar Agent Consensus */}
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
          {Object.entries(call.agent_votes).map(([label, vote]) => (
            <div
              key={label}
              className="rounded-xl border border-slate-800/80 bg-slate-900/45 px-3 py-2 flex flex-col gap-1.5"
            >
              <span className="text-[10px] text-slate-400 truncate">{label}</span>
              <SentimentBadge sentiment={vote} size="xs" />
            </div>
          ))}
        </div>

        {/* Risk Notes + View Decision Details CTA */}
        <div className="flex flex-wrap items-center justify-between gap-4 pt-4 border-t border-slate-800/80">
          <div className="space-y-1 max-w-xl">
            {call.risk_warnings.slice(0, 2).map((w, i) => (
              <div key={i} className="flex items-start gap-1.5 text-xs text-amber-300/90">
                <AlertTriangle className="h-3.5 w-3.5 text-amber-400 shrink-0 mt-0.5" />
                <span>{w}</span>
              </div>
            ))}
          </div>

          <button
            onClick={inspectCall}
            className="inline-flex items-center gap-2 rounded-xl bg-sky-500/20 hover:bg-sky-500/30 border border-sky-500/40 px-4 py-2.5 text-xs font-semibold text-sky-100 transition-all cursor-pointer"
          >
            <Info className="h-4 w-4" />
            View Decision Details
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      </div>
      )}

      {/* 8:30–9:25 AM Checklist */}
      <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-4">
        <div className="flex items-center gap-2 mb-2.5">
          <Clock className="h-4 w-4 text-sky-400" />
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            8:30–9:25 AM Morning Checklist
          </h3>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
          {call.morning_checklist.map((step, i) => (
            <div key={i} className="rounded-xl border border-slate-800/70 bg-slate-900/40 p-2.5 text-[11px] text-slate-300">
              <span className="font-mono text-[10px] font-bold text-sky-400 block mb-0.5">0{i + 1}</span>
              {step}
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800/60 bg-slate-900/30 px-4 py-3 flex items-start gap-2 text-[11px] text-slate-400">
        <ShieldAlert className="h-4 w-4 text-slate-500 shrink-0 mt-0.5" />
        <span>{call.disclaimer}</span>
      </div>
    </div>
  );
}
