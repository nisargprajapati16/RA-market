import React, { useMemo, useState } from "react";
import { CheckCircle2, Clock, Info, RefreshCw, Trophy, XCircle } from "lucide-react";
import { DetailsModalPayload, TrackedCallRecord, TrackRecordSummary, TrackStatus } from "../types";
import { PctText } from "./Badge";

interface Props {
  trackRecord: TrackRecordSummary;
  onVerifyNow: () => Promise<void>;
  verifying: boolean;
  onInspectDetails: (payload: DetailsModalPayload) => void;
}

function StatusPill({ status }: { status: TrackStatus }) {
  const map: Record<TrackStatus, { label: string; cls: string; icon: React.ReactNode }> = {
    TARGET_2_HIT: { label: "Worked · Target 2 Hit", cls: "bg-emerald-500/20 text-emerald-200 border-emerald-500/40", icon: <CheckCircle2 className="h-3 w-3" /> },
    TARGET_1_HIT: { label: "Worked · Target 1 Hit", cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30", icon: <CheckCircle2 className="h-3 w-3" /> },
    EXPIRED_PROFIT: { label: "Worked · Closed Profit", cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30", icon: <CheckCircle2 className="h-3 w-3" /> },
    STOP_LOSS_HIT: { label: "Failed · Stop Loss Hit", cls: "bg-rose-500/15 text-rose-300 border-rose-500/35", icon: <XCircle className="h-3 w-3" /> },
    EXPIRED_LOSS: { label: "Failed · Closed Loss", cls: "bg-rose-500/15 text-rose-300 border-rose-500/35", icon: <XCircle className="h-3 w-3" /> },
    OPEN: { label: "Active · Tracking", cls: "bg-sky-500/15 text-sky-300 border-sky-500/30", icon: <Clock className="h-3 w-3" /> },
  };
  const cfg = map[status];
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${cfg.cls}`}>
      {cfg.icon}
      {cfg.label}
    </span>
  );
}

export function TrackRecordTab({ trackRecord, onVerifyNow, verifying, onInspectDetails }: Props) {
  const [statusFilter, setStatusFilter] = useState<"ALL" | "OPEN" | "WORKED" | "FAILED">("ALL");

  const filtered = useMemo(() => {
    return trackRecord.records.filter((r) => {
      if (statusFilter === "OPEN") return r.status === "OPEN";
      if (statusFilter === "WORKED") return ["TARGET_1_HIT", "TARGET_2_HIT", "EXPIRED_PROFIT"].includes(r.status);
      if (statusFilter === "FAILED") return ["STOP_LOSS_HIT", "EXPIRED_LOSS"].includes(r.status);
      return true;
    });
  }, [trackRecord.records, statusFilter]);

  const openDetails = (r: TrackedCallRecord) => {
    if (!r.decision_details) return;
    onInspectDetails({
      title: `${r.symbol} (${r.trade_date})`,
      subtitle: `${r.action} · Status: ${r.status.replace(/_/g, " ")}`,
      badgeText: `Archived NIFTY Call · ${r.trade_date}`,
      entry: `₹${r.entry_price}`,
      stopLoss: `₹${r.stop_loss}`,
      target1: `₹${r.target_1}`,
      target2: `₹${r.target_2}`,
      confidence: r.confidence,
      evidence: r.decision_details,
    });
  };

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/15 text-amber-400">
            <Trophy className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-white">NIFTY 50 Options Track Record</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Saved in SQLite &amp; auto-verified against live NIFTY High/Low on each refresh. Last verified:{" "}
              <span className="font-mono text-slate-300">{trackRecord.last_verified_ist}</span>
            </p>
          </div>
        </div>

        <button
          onClick={onVerifyNow}
          disabled={verifying}
          className="inline-flex items-center gap-2 rounded-xl border border-sky-500/40 bg-sky-500/15 hover:bg-sky-500/25 px-4 py-2 text-xs font-semibold text-sky-200 transition-all cursor-pointer disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${verifying ? "animate-spin" : ""}`} />
          {verifying ? "Checking Live NIFTY…" : "Check Live Status Now"}
        </button>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <div className="rounded-xl border border-slate-800 bg-[#0f1623] p-3.5">
          <div className="text-[11px] text-slate-400">Total Calls</div>
          <div className="mt-1 font-mono text-2xl font-bold text-white">{trackRecord.total_calls}</div>
        </div>
        <div className="rounded-xl border border-emerald-500/25 bg-emerald-950/15 p-3.5">
          <div className="text-[11px] text-emerald-300/80">Win Rate</div>
          <div className="mt-1 font-mono text-2xl font-bold text-emerald-300">
            {trackRecord.win_rate_pct !== null && trackRecord.win_rate_pct !== undefined ? `${trackRecord.win_rate_pct}%` : "—"}
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0f1623] p-3.5">
          <div className="text-[11px] text-slate-400">Worked (Targets)</div>
          <div className="mt-1 font-mono text-2xl font-bold text-emerald-400">{trackRecord.wins}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0f1623] p-3.5">
          <div className="text-[11px] text-slate-400">SL Hit</div>
          <div className="mt-1 font-mono text-2xl font-bold text-rose-400">{trackRecord.losses}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0f1623] p-3.5">
          <div className="text-[11px] text-slate-400">Active Open</div>
          <div className="mt-1 font-mono text-2xl font-bold text-sky-400">{trackRecord.open_calls}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0f1623] p-3.5">
          <div className="text-[11px] text-slate-400">Avg Est. P&amp;L</div>
          <div className="mt-1 text-2xl font-bold">
            <PctText value={trackRecord.avg_pnl_pct} />
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-1 rounded-xl border border-slate-800 bg-[#0f1623] p-1">
          {(["ALL", "OPEN", "WORKED", "FAILED"] as const).map((st) => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer ${
                statusFilter === st ? "bg-slate-800 text-white" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {st === "ALL" ? "All" : st === "OPEN" ? "Active" : st === "WORKED" ? "Worked ✅" : "SL Hit ❌"}
            </button>
          ))}
        </div>
        <span className="text-xs text-slate-400 font-mono">Showing {filtered.length} calls</span>
      </div>

      <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-900/70 text-[11px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">NIFTY Option</th>
                <th className="px-4 py-3">Entry / SL / Targets</th>
                <th className="px-4 py-3">Spot Range</th>
                <th className="px-4 py-3">Est. P&amp;L</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                    No NIFTY 50 option calls logged yet.
                  </td>
                </tr>
              ) : (
                filtered.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-900/40 transition-colors">
                    <td className="px-4 py-3 font-mono text-slate-200 whitespace-nowrap">{r.trade_date}</td>
                    <td className="px-4 py-3">
                      <div className="font-bold text-white">{r.symbol}</div>
                      <div className="text-[11px] text-slate-400">{r.action} · {r.expiry}</div>
                    </td>
                    <td className="px-4 py-3 font-mono whitespace-nowrap">
                      <div className="text-slate-200">Entry ₹{r.entry_price}</div>
                      <div className="text-[10px] text-slate-400">
                        <span className="text-rose-400">SL ₹{r.stop_loss}</span> ·{" "}
                        <span className="text-emerald-400">T1 ₹{r.target_1}</span> ·{" "}
                        <span className="text-emerald-300">T2 ₹{r.target_2}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono whitespace-nowrap text-slate-300">
                      {r.current_price ? `₹${r.current_price.toLocaleString("en-IN")}` : "—"}
                    </td>
                    <td className="px-4 py-3 font-bold whitespace-nowrap">
                      <PctText value={r.pnl_pct} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusPill status={r.status} />
                      <div className="text-[11px] text-slate-400 mt-1 max-w-xs">{r.outcome_note}</div>
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      {r.decision_details && (
                        <button
                          onClick={() => openDetails(r)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800/80 hover:bg-sky-500/20 hover:text-sky-200 px-2.5 py-1 text-[11px] font-medium text-slate-200 cursor-pointer"
                        >
                          <Info className="h-3 w-3" /> Details
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
