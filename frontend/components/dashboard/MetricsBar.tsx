"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_ARIADNE_URL ?? "http://127.0.0.1:8002";

interface Metrics {
  co2_saved_kg: number;
  co2_saved_tonnes: number;
  fuel_saved_litres: number;
  co2_saved_pct: number;
  summary: string;
}

interface QueueStats {
  pending: number;
  confirmed: number;
}

export default function MetricsBar() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [queue, setQueue] = useState<QueueStats | null>(null);
  const [liveCo2, setLiveCo2] = useState<number>(0);

  useEffect(() => {
    fetch(`${API}/pravaha/metrics`)
      .then((r) => r.json())
      .then(setMetrics)
      .catch(() => null);

    fetch(`${API}/drishti/review-queue`)
      .then((r) => r.json())
      .then(setQueue)
      .catch(() => null);

    // SSE: live CO₂ mg/s
    const es = new EventSource(`${API}/pravaha/emissions/live`);
    es.onmessage = (e) => {
      const d = JSON.parse(e.data);
      setLiveCo2(d.co2_mg_s ?? 0);
    };
    return () => es.close();
  }, []);

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
      <Tile
        label="CO₂ Saved"
        value={metrics ? `${metrics.co2_saved_tonnes.toFixed(3)} t` : "—"}
        sub={metrics ? `${metrics.co2_saved_pct.toFixed(1)}% vs fixed-time` : "awaiting run"}
        color="emerald"
      />
      <Tile
        label="Fuel Saved"
        value={metrics ? `${metrics.fuel_saved_litres.toFixed(1)} L` : "—"}
        sub="vs fixed-time baseline"
        color="teal"
      />
      <Tile
        label="Live CO₂"
        value={`${liveCo2.toFixed(0)} mg/s`}
        sub="current simulation step"
        color="yellow"
      />
      <Tile
        label="Review Queue"
        value={queue ? String(queue.pending) : "—"}
        sub={queue ? `${queue.confirmed} confirmed` : "active-learning"}
        color="violet"
      />
    </div>
  );
}

function Tile({
  label,
  value,
  sub,
  color,
}: {
  label: string;
  value: string;
  sub: string;
  color: "emerald" | "teal" | "yellow" | "violet";
}) {
  const ring: Record<string, string> = {
    emerald: "border-emerald-800 text-emerald-400",
    teal: "border-teal-800 text-teal-400",
    yellow: "border-yellow-800 text-yellow-400",
    violet: "border-violet-800 text-violet-400",
  };
  return (
    <div className={`rounded-lg border bg-gray-900 p-4 ${ring[color]}`}>
      <p className="text-xs text-gray-500 uppercase tracking-wider">{label}</p>
      <p className={`text-2xl font-bold mt-1 ${ring[color].split(" ")[1]}`}>{value}</p>
      <p className="text-xs text-gray-500 mt-0.5">{sub}</p>
    </div>
  );
}
