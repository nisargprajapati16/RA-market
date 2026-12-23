import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  BarChart3,
  Building2,
  Clock,
  Globe,
  Play,
  RefreshCw,
  Sparkles,
  Target,
  Trophy,
} from "lucide-react";
import {
  AgentProgressState,
  DetailsModalPayload,
  FullAnalysisReport,
  TrackRecordSummary,
} from "./types";
import { AgentProgressPanel } from "./components/AgentProgressPanel";
import { TodaysCallsTab } from "./components/TodaysCallsTab";
import { TrackRecordTab } from "./components/TrackRecordTab";
import { GlobalCommoditiesTab } from "./components/GlobalCommoditiesTab";
import { TechnicalPriceActionTab } from "./components/TechnicalPriceActionTab";
import { EquityScannerTab } from "./components/EquityScannerTab";
import { DecisionDetailsModal } from "./components/DecisionDetailsModal";

type TabKey = "call" | "track" | "research";

const INITIAL_AGENTS: AgentProgressState[] = [
  { agent_id: "agent_1", label: "Agent 1 · Nifty 50", role: "50-stock orders, changes & results", status: "idle", progress: 0, message: "" },
  { agent_id: "agent_2", label: "Agent 2 · Global & Oil", role: "US/Asia markets, Gold & Crude", status: "idle", progress: 0, message: "" },
  { agent_id: "agent_3", label: "Agent 3 · Indicators", role: "NIFTY 50 EMA, RSI, MACD, Supertrend", status: "idle", progress: 0, message: "" },
  { agent_id: "agent_4", label: "Agent 4 · Price Action", role: "NIFTY 50 structure, CPR & candles", status: "idle", progress: 0, message: "" },
  { agent_id: "agent_5", label: "Agent 5 · Option Call", role: "NIFTY 50 naked CE/PE strike, SL & T1/T2", status: "idle", progress: 0, message: "" },
];

function getIstClock() {
  const now = new Date();
  const istStr = now.toLocaleTimeString("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: true,
  });
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    weekday: "short",
    hour12: false,
  }).formatToParts(now);
  const hour = Number(parts.find((p) => p.type === "hour")?.value ?? 0);
  const minute = Number(parts.find((p) => p.type === "minute")?.value ?? 0);
  const weekday = parts.find((p) => p.type === "weekday")?.value ?? "Mon";
  const mins = hour * 60 + minute;

  let session = "After-Market Prep";
  if (weekday === "Sat" || weekday === "Sun") session = "Weekend · Market Closed";
  else if (mins >= 480 && mins < 540) session = "8:00–9:00 AM Prep Window";
  else if (mins >= 540 && mins < 555) session = "NSE Pre-Open (9:00–9:15)";
  else if (mins >= 555 && mins <= 930) session = "NSE Live Session";

  return { istStr, session };
}

export default function App() {
  const [clock, setClock] = useState(getIstClock);
  const [report, setReport] = useState<FullAnalysisReport | null>(null);
  const [standaloneTrackRecord, setStandaloneTrackRecord] = useState<TrackRecordSummary | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("call");
  const [researchSub, setResearchSub] = useState<"charts" | "stocks" | "macro">("charts");
  const [agents, setAgents] = useState<AgentProgressState[]>(INITIAL_AGENTS);
  const [phaseMessage, setPhaseMessage] = useState("Click 'Get All Details' to verify past calls & generate today's NIFTY 50 Option Call.");
  const [isRunning, setIsRunning] = useState(false);
  const [verifyingTrack, setVerifyingTrack] = useState(false);
  const [progressCollapsed, setProgressCollapsed] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [modalPayload, setModalPayload] = useState<DetailsModalPayload | null>(null);

  const esRef = useRef<EventSource | null>(null);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    const id = window.setInterval(() => setClock(getIstClock()), 1000);
    return () => window.clearInterval(id);
  }, []);

  useEffect(() => {
    fetch("/api/latest")
      .then((r) => r.json())
      .then((data) => {
        if (data?.has_report && data.report) {
          setReport(data.report);
          setStandaloneTrackRecord(data.report.track_record);
          setAgents(INITIAL_AGENTS.map((a) => ({ ...a, status: "completed", progress: 100, message: "Loaded from latest scan" })));
          setPhaseMessage(`Last scan: ${data.report.generated_at_ist} (${data.report.duration_seconds}s)`);
          setProgressCollapsed(true);
        } else if (data?.track_record) {
          setStandaloneTrackRecord(data.track_record);
        }
      })
      .catch(() => {});

    return () => {
      esRef.current?.close();
      if (timerRef.current) window.clearInterval(timerRef.current);
    };
  }, []);

  const handleGetAllDetails = () => {
    if (isRunning) return;
    esRef.current?.close();
    setErrorMsg(null);
    setIsRunning(true);
    setProgressCollapsed(false);
    setElapsedSec(0);
    setAgents(INITIAL_AGENTS.map((a) => ({ ...a, status: "idle", progress: 0, message: "Queued..." })));
    setPhaseMessage("Verifying past calls & launching 5 NIFTY 50 agents...");

    const startMs = Date.now();
    timerRef.current = window.setInterval(() => setElapsedSec((Date.now() - startMs) / 1000), 200);

    const es = new EventSource("/api/run/stream");
    esRef.current = es;

    es.addEventListener("phase", (ev: MessageEvent) => {
      try {
        setPhaseMessage(JSON.parse(ev.data).message);
      } catch {}
    });

    es.addEventListener("agent_progress", (ev: MessageEvent) => {
      try {
        const d = JSON.parse(ev.data);
        setAgents((prev) =>
          prev.map((a) => (a.agent_id === d.agent_id ? { ...a, status: d.status, progress: d.progress, message: d.message } : a))
        );
      } catch {}
    });

    es.addEventListener("complete", (ev: MessageEvent) => {
      try {
        const d = JSON.parse(ev.data);
        setReport(d.report);
        setStandaloneTrackRecord(d.report.track_record);
        setPhaseMessage(`Done in ${d.report.duration_seconds}s · Updated ${d.report.generated_at_ist}`);
      } catch {}
      setIsRunning(false);
      es.close();
      if (timerRef.current) window.clearInterval(timerRef.current);
    });

    es.addEventListener("error", (ev: MessageEvent) => {
      if (ev.data) {
        try {
          setErrorMsg(JSON.parse(ev.data).message || "Pipeline error.");
        } catch {
          setErrorMsg("Stream interrupted.");
        }
      } else if (es.readyState === EventSource.CLOSED) {
        setErrorMsg("Connection closed unexpectedly.");
      }
      setIsRunning(false);
      es.close();
      if (timerRef.current) window.clearInterval(timerRef.current);
    });
  };

  const handleVerifyTrackRecordNow = async () => {
    setVerifyingTrack(true);
    try {
      const resp = await fetch("/api/track-record/verify", { method: "POST" });
      if (resp.ok) {
        const updated: TrackRecordSummary = await resp.json();
        setStandaloneTrackRecord(updated);
        setReport((prev) => (prev ? { ...prev, track_record: updated } : prev));
      }
    } finally {
      setVerifyingTrack(false);
    }
  };

  const activeTrackRecord = report?.track_record || standaloneTrackRecord;

  return (
    <div className="min-h-screen bg-[#090d16] text-slate-100">
      <div className="pointer-events-none fixed inset-x-0 top-0 h-64 bg-gradient-to-b from-sky-500/8 via-emerald-500/4 to-transparent" />

      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#090d16]/85 backdrop-blur-xl">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-emerald-500 text-slate-950 font-bold shadow-lg shadow-sky-500/20">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-sm sm:text-base font-bold tracking-tight text-white">
                NIFTY 50 Options Desk
              </h1>
              <p className="text-[11px] text-slate-400 hidden sm:block">
                Focused Naked Option Call + Auto Outcome Tracker
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center gap-2 rounded-xl border border-slate-800 bg-[#0f1623] px-3 py-1.5 text-xs">
              <Clock className="h-3.5 w-3.5 text-sky-400" />
              <span className="font-mono text-slate-200">{clock.istStr}</span>
              <span className="text-slate-600">|</span>
              <span className="text-[11px] text-emerald-300">{clock.session}</span>
            </div>

            <button
              onClick={handleGetAllDetails}
              disabled={isRunning}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-sky-500 to-emerald-500 px-4 py-2 text-xs sm:text-sm font-semibold text-slate-950 shadow-lg shadow-sky-500/20 hover:brightness-110 active:scale-[0.98] disabled:opacity-60 transition-all cursor-pointer"
            >
              {isRunning ? (
                <>
                  <RefreshCw className="h-4 w-4 animate-spin" />
                  <span>Analyzing…</span>
                </>
              ) : (
                <>
                  <Play className="h-4 w-4 fill-current" />
                  <span>Get All Details</span>
                </>
              )}
            </button>
          </div>
        </div>
      </header>

      <main className="relative mx-auto max-w-6xl px-4 sm:px-6 py-6 space-y-5">
        {(isRunning || report) && (
          <AgentProgressPanel
            agents={agents}
            phaseMessage={phaseMessage}
            isRunning={isRunning}
            elapsedSec={elapsedSec}
            collapsed={progressCollapsed}
            onToggleCollapse={() => setProgressCollapsed((c) => !c)}
          />
        )}

        {errorMsg && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 px-4 py-3 text-xs text-rose-200">
            {errorMsg}
          </div>
        )}

        {!report && !isRunning && (
          <div className="rounded-3xl border border-slate-800/80 bg-[#0f1623]/80 p-10 text-center max-w-xl mx-auto my-8 space-y-5">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-sky-500/15 text-sky-400 ring-1 ring-sky-500/30">
              <Sparkles className="h-7 w-7" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-white">NIFTY 50 Naked Options Briefing</h2>
              <p className="mt-2 text-sm text-slate-400 leading-relaxed">
                Click <strong className="text-slate-200">Get All Details</strong> to scan all 50 Nifty stocks,
                global macro, Gold &amp; Crude, NIFTY charts, price action, and generate one clear{" "}
                <strong className="text-slate-200">NIFTY 50 Naked Option Call</strong> with Entry, Stop Loss, and Targets.
              </p>
            </div>
            <button
              onClick={handleGetAllDetails}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-sky-500 to-emerald-500 px-6 py-3 text-sm font-semibold text-slate-950 shadow-lg shadow-sky-500/20 hover:brightness-110 transition-all cursor-pointer"
            >
              <Play className="h-4 w-4 fill-current" />
              Get All Details
            </button>
          </div>
        )}

        {(report || activeTrackRecord) && (
          <div className="space-y-5">
            <div className="flex items-center justify-between flex-wrap gap-3 border-b border-slate-800/80 pb-3">
              <nav className="flex items-center gap-1.5">
                {[
                  { key: "call" as const, label: "NIFTY 50 Call", icon: <Target className="h-3.5 w-3.5" /> },
                  {
                    key: "track" as const,
                    label: `Track Record (${activeTrackRecord?.total_calls ?? 0})`,
                    icon: <Trophy className="h-3.5 w-3.5" />,
                  },
                  { key: "research" as const, label: "Research", icon: <BarChart3 className="h-3.5 w-3.5" /> },
                ].map((t) => (
                  <button
                    key={t.key}
                    disabled={!report && t.key !== "track"}
                    onClick={() => setActiveTab(t.key)}
                    className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold transition-all cursor-pointer disabled:opacity-40 ${
                      activeTab === t.key
                        ? "bg-slate-800 text-white ring-1 ring-slate-700"
                        : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"
                    }`}
                  >
                    {t.icon}
                    {t.label}
                  </button>
                ))}
              </nav>

              {report && (
                <span className="font-mono text-[11px] text-slate-500">
                  Updated: {report.generated_at_ist}
                </span>
              )}
            </div>

            {activeTab === "call" && report && (
              <TodaysCallsTab
                report={report}
                onInspectDetails={setModalPayload}
                onGoToTrackRecord={() => setActiveTab("track")}
              />
            )}

            {activeTab === "track" && activeTrackRecord && (
              <TrackRecordTab
                trackRecord={activeTrackRecord}
                onVerifyNow={handleVerifyTrackRecordNow}
                verifying={verifyingTrack}
                onInspectDetails={setModalPayload}
              />
            )}

            {activeTab === "research" && report && (
              <div className="space-y-4">
                <div className="inline-flex items-center gap-1 rounded-xl border border-slate-800 bg-[#0f1623] p-1">
                  <button
                    onClick={() => setResearchSub("charts")}
                    className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold cursor-pointer ${
                      researchSub === "charts" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    <BarChart3 className="h-3.5 w-3.5" /> NIFTY Chart &amp; CPR
                  </button>
                  <button
                    onClick={() => setResearchSub("stocks")}
                    className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold cursor-pointer ${
                      researchSub === "stocks" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    <Building2 className="h-3.5 w-3.5" /> Nifty 50 Stocks (50)
                  </button>
                  <button
                    onClick={() => setResearchSub("macro")}
                    className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-semibold cursor-pointer ${
                      researchSub === "macro" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    <Globe className="h-3.5 w-3.5" /> Global, Gold &amp; Crude
                  </button>
                </div>

                {researchSub === "charts" && (
                  <TechnicalPriceActionTab tech={report.agent3_technicals} pa={report.agent4_price_action} />
                )}
                {researchSub === "stocks" && (
                  <EquityScannerTab
                    title="Nifty 50 Constituent Scanner (All 50 Companies)"
                    subtitle={report.agent1_nifty50.summary}
                    overallSentiment={report.agent1_nifty50.sentiment}
                    overallScore={report.agent1_nifty50.score}
                    positiveCount={report.agent1_nifty50.positive_count}
                    negativeCount={report.agent1_nifty50.negative_count}
                    neutralCount={report.agent1_nifty50.neutral_count}
                    items={report.agent1_nifty50.stocks}
                  />
                )}
                {researchSub === "macro" && <GlobalCommoditiesTab macro={report.agent2_macro} />}
              </div>
            )}
          </div>
        )}
      </main>

      <DecisionDetailsModal payload={modalPayload} onClose={() => setModalPayload(null)} />
    </div>
  );
}
