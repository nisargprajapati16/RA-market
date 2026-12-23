import React, { useState } from "react";
import { CandlePoint } from "../types";

export function PriceChart({
  data,
  pivot,
}: {
  data: CandlePoint[];
  pivot?: number;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  if (!data || data.length === 0) {
    return (
      <div className="h-52 flex items-center justify-center text-xs text-slate-500">
        No chart candles available
      </div>
    );
  }

  const width = 640;
  const height = 220;
  const padL = 8;
  const padR = 54;
  const padT = 14;
  const padB = 22;
  const chartW = width - padL - padR;
  const chartH = height - padT - padB;

  const lows = data.map((d) => d.low);
  const highs = data.map((d) => d.high);
  let minP = Math.min(...lows);
  let maxP = Math.max(...highs);
  if (pivot && pivot > 0) {
    minP = Math.min(minP, pivot);
    maxP = Math.max(maxP, pivot);
  }
  const margin = (maxP - minP) * 0.08 || 1;
  minP -= margin;
  maxP += margin;

  const yOf = (val: number) => padT + ((maxP - val) / (maxP - minP)) * chartH;
  const xOf = (idx: number) => padL + ((idx + 0.5) / data.length) * chartW;
  const candleW = Math.max(3, Math.min(9, (chartW / data.length) * 0.62));

  const buildLine = (key: "ema20" | "ema50") => {
    const pts: string[] = [];
    data.forEach((d, i) => {
      const v = d[key];
      if (v !== null && v !== undefined) {
        pts.push(`${pts.length === 0 ? "M" : "L"}${xOf(i).toFixed(1)},${yOf(v).toFixed(1)}`);
      }
    });
    return pts.join(" ");
  };

  const active = hoverIdx !== null ? data[hoverIdx] : data[data.length - 1];
  const gridTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => minP + t * (maxP - minP));

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono">
        <div className="flex items-center gap-3 text-slate-300">
          <span className="text-slate-400">{active.time}</span>
          <span>O:{active.open.toLocaleString()}</span>
          <span>H:{active.high.toLocaleString()}</span>
          <span>L:{active.low.toLocaleString()}</span>
          <span className={active.close >= active.open ? "text-emerald-400" : "text-rose-400"}>
            C:{active.close.toLocaleString()}
          </span>
        </div>
        <div className="flex items-center gap-3 text-[10px]">
          <span className="flex items-center gap-1 text-sky-400">
            <span className="h-0.5 w-3 bg-sky-400 inline-block" /> EMA 20
          </span>
          <span className="flex items-center gap-1 text-amber-400">
            <span className="h-0.5 w-3 bg-amber-400 inline-block" /> EMA 50
          </span>
          {pivot ? (
            <span className="flex items-center gap-1 text-violet-400">
              <span className="h-0.5 w-3 border-t border-dashed border-violet-400 inline-block" /> Pivot
            </span>
          ) : null}
        </div>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-56 select-none overflow-visible"
        onMouseLeave={() => setHoverIdx(null)}
      >
        {/* Horizontal gridlines */}
        {gridTicks.map((val, idx) => {
          const y = yOf(val);
          return (
            <g key={idx}>
              <line
                x1={padL}
                x2={width - padR}
                y1={y}
                y2={y}
                stroke="rgba(148,163,184,0.12)"
                strokeWidth="1"
              />
              <text
                x={width - padR + 6}
                y={y + 3}
                fill="#64748b"
                fontSize="9.5"
                fontFamily="JetBrains Mono, monospace"
              >
                {Math.round(val).toLocaleString()}
              </text>
            </g>
          );
        })}

        {/* Daily Pivot reference line */}
        {pivot && pivot > 0 && (
          <line
            x1={padL}
            x2={width - padR}
            y1={yOf(pivot)}
            y2={yOf(pivot)}
            stroke="#a78bfa"
            strokeDasharray="4 4"
            strokeWidth="1"
            opacity="0.7"
          />
        )}

        {/* Candles */}
        {data.map((d, i) => {
          const x = xOf(i);
          const up = d.close >= d.open;
          const color = up ? "#10b981" : "#f43f5e";
          const bodyTop = yOf(Math.max(d.open, d.close));
          const bodyBot = yOf(Math.min(d.open, d.close));
          const bodyH = Math.max(1.5, bodyBot - bodyTop);

          return (
            <g key={i} onMouseEnter={() => setHoverIdx(i)} className="cursor-crosshair">
              {hoverIdx === i && (
                <line
                  x1={x}
                  x2={x}
                  y1={padT}
                  y2={height - padB}
                  stroke="rgba(148,163,184,0.3)"
                  strokeDasharray="2 2"
                />
              )}
              <line x1={x} x2={x} y1={yOf(d.high)} y2={yOf(d.low)} stroke={color} strokeWidth="1.2" />
              <rect
                x={x - candleW / 2}
                y={bodyTop}
                width={candleW}
                height={bodyH}
                fill={color}
                rx="1"
              />
              <rect
                x={x - chartW / data.length / 2}
                y={padT}
                width={chartW / data.length}
                height={chartH}
                fill="transparent"
              />
            </g>
          );
        })}

        {/* EMA overlays */}
        <path d={buildLine("ema20")} fill="none" stroke="#38bdf8" strokeWidth="1.5" opacity="0.9" />
        <path d={buildLine("ema50")} fill="none" stroke="#f59e0b" strokeWidth="1.5" opacity="0.85" />

        {/* X axis date ticks */}
        {[0, Math.floor(data.length / 2), data.length - 1].map((idx) => (
          <text
            key={idx}
            x={xOf(idx)}
            y={height - 5}
            textAnchor="middle"
            fill="#64748b"
            fontSize="9.5"
            fontFamily="JetBrains Mono, monospace"
          >
            {data[idx]?.time}
          </text>
        ))}
      </svg>
    </div>
  );
}
