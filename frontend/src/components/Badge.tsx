import React from "react";
import { Sentiment } from "../types";

export function SentimentBadge({
  sentiment,
  size = "sm",
}: {
  sentiment: Sentiment;
  size?: "xs" | "sm" | "md";
}) {
  const palette: Record<Sentiment, string> = {
    Positive: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    Negative: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    Neutral: "bg-amber-500/12 text-amber-300 border-amber-500/25",
  };
  const sz =
    size === "xs"
      ? "px-1.5 py-0.5 text-[10px]"
      : size === "md"
      ? "px-2.5 py-1 text-xs"
      : "px-2 py-0.5 text-[11px]";

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border font-medium tracking-wide ${palette[sentiment]} ${sz}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          sentiment === "Positive"
            ? "bg-emerald-400"
            : sentiment === "Negative"
            ? "bg-rose-400"
            : "bg-amber-400"
        }`}
      />
      {sentiment}
    </span>
  );
}

export function PctText({ value, className = "" }: { value?: number | null; className?: string }) {
  if (value === null || value === undefined) {
    return <span className={`font-mono text-slate-500 ${className}`}>—</span>;
  }
  const color = value > 0 ? "text-emerald-400" : value < 0 ? "text-rose-400" : "text-slate-400";
  return (
    <span className={`font-mono tabular-nums ${color} ${className}`}>
      {value > 0 ? "+" : ""}
      {value.toFixed(2)}%
    </span>
  );
}
