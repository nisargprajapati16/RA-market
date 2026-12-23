import React from "react";
import { CheckCircle2, Circle, Loader2, AlertCircle, Activity } from "lucide-react";
import { AgentProgressState } from "../types";

interface Props {
  agents: AgentProgressState[];
  phaseMessage: string;
  isRunning: boolean;
  elapsedSec: number;
  collapsed?: boolean;
  onToggleCollapse?: () => void;
}

export function AgentProgressPanel({
  agents,
  phaseMessage,
  isRunning,
  elapsedSec,
  collapsed = false,
  onToggleCollapse,
}: Props) {
  const completedCount = agents.filter((a) => a.status === "completed").length;
  const totalPct = Math.round(
    agents.reduce((acc, a) => acc + a.progress, 0) / Math.max(agents.length, 1)
  );

  return (
    <div className="rounded-2xl border border-slate-800/80 bg-[#0f1623]/90 backdrop-blur-md p-4 shadow-xl shadow-black/20">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div
            className={`flex h-8 w-8 items-center justify-center rounded-xl ${
              isRunning
                ? "bg-sky-500/15 text-sky-400 ring-1 ring-sky-500/30"
                : "bg-emerald-500/15 text-emerald-400 ring-1 ring-emerald-500/30"
            }`}
          >
            {isRunning ? <Loader2 className="h-4 w-4 animate-spin" /> : <Activity className="h-4 w-4" />}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-slate-100">
                NIFTY 50 5-Agent Pipeline
              </span>
              <span className="rounded-full bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-slate-300">
                {completedCount}/{agents.length} Done · {totalPct}%
              </span>
              {elapsedSec > 0 && (
                <span className="font-mono text-[11px] text-slate-400">
                  {elapsedSec.toFixed(1)}s
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-0.5">{phaseMessage}</p>
          </div>
        </div>

        {onToggleCollapse && !isRunning && (
          <button
            onClick={onToggleCollapse}
            className="text-xs font-medium text-slate-400 hover:text-slate-200 transition-colors px-2.5 py-1 rounded-lg bg-slate-800/60 hover:bg-slate-800"
          >
            {collapsed ? "Show Agent Steps" : "Hide Progress"}
          </button>
        )}
      </div>

      {/* Overall progress bar */}
      <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-800/90">
        <div
          className={`h-full rounded-full transition-all duration-300 ${
            isRunning
              ? "bg-gradient-to-r from-sky-500 via-cyan-400 to-emerald-400"
              : "bg-emerald-500"
          }`}
          style={{ width: `${totalPct}%` }}
        />
      </div>

      {!collapsed && (
        <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
          {agents.map((a) => {
            const borderStyle =
              a.status === "running"
                ? "border-sky-500/40 bg-sky-950/20"
                : a.status === "completed"
                ? "border-emerald-500/25 bg-emerald-950/10"
                : a.status === "error"
                ? "border-rose-500/40 bg-rose-950/20"
                : "border-slate-800/70 bg-slate-900/40";

            return (
              <div
                key={a.agent_id}
                className={`rounded-xl border p-3 transition-all ${borderStyle}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 min-w-0">
                    {a.status === "running" && (
                      <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-sky-400" />
                    )}
                    {a.status === "completed" && (
                      <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
                    )}
                    {a.status === "error" && (
                      <AlertCircle className="h-3.5 w-3.5 shrink-0 text-rose-400" />
                    )}
                    {a.status === "idle" && (
                      <Circle className="h-3.5 w-3.5 shrink-0 text-slate-600" />
                    )}
                    <span className="truncate text-xs font-semibold text-slate-200">
                      {a.label}
                    </span>
                  </div>
                  <span className="font-mono text-[10px] text-slate-400">{a.progress}%</span>
                </div>
                <p className="mt-1 truncate text-[11px] text-slate-400" title={a.message}>
                  {a.message || a.role}
                </p>
                <div className="mt-2 h-1 w-full overflow-hidden rounded-full bg-slate-800">
                  <div
                    className={`h-full transition-all duration-300 ${
                      a.status === "completed"
                        ? "bg-emerald-400"
                        : a.status === "running"
                        ? "bg-sky-400"
                        : "bg-slate-700"
                    }`}
                    style={{ width: `${a.progress}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
