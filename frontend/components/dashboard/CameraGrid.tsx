"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_ARIADNE_URL ?? "http://127.0.0.1:8002";

interface SignalState {
  [junctionId: string]: {
    phase: number;
    queue: Record<string, number>;
    waiting_s: Record<string, number>;
  };
}

const DEMO_CAMERAS = [
  { id: "cam_majestic_01", label: "Majestic Circle", lat: 12.9767, lon: 77.5713 },
  { id: "cam_silkboard_01", label: "Silk Board Jn.", lat: 12.9182, lon: 77.6227 },
  { id: "cam_koramangala_01", label: "Koramangala 5th Blk", lat: 12.9347, lon: 77.6267 },
  { id: "cam_hebbal_01", label: "Hebbal Flyover", lat: 13.0354, lon: 77.5970 },
];

export default function CameraGrid() {
  const [signals, setSignals] = useState<SignalState | null>(null);

  useEffect(() => {
    const fetch_ = () =>
      fetch(`${API}/pravaha/signals`)
        .then((r) => r.json())
        .then((d) => d.status !== "no_simulation_running" && setSignals(d))
        .catch(() => null);
    fetch_();
    const id = setInterval(fetch_, 5_000);
    return () => clearInterval(id);
  }, []);

  return (
    <section className="rounded-lg border border-gray-800 bg-gray-900">
      <div className="px-4 py-3 border-b border-gray-800">
        <h2 className="text-sm font-semibold">Camera & Signal Status</h2>
        <p className="text-xs text-gray-500 mt-0.5">
          {signals ? "SUMO simulation live" : "Simulation not running — showing camera registry"}
        </p>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3">
        {DEMO_CAMERAS.map((cam) => {
          const jState = signals?.[cam.id];
          const totalQueue = jState
            ? Object.values(jState.queue).reduce((a, b) => a + b, 0)
            : null;
          const maxWait = jState
            ? Math.max(...Object.values(jState.waiting_s), 0)
            : null;

          return (
            <div
              key={cam.id}
              className="rounded border border-gray-700 bg-gray-800/60 p-3 space-y-2"
            >
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                <span className="text-xs font-medium text-gray-200 truncate">{cam.label}</span>
              </div>
              <p className="text-[10px] font-mono text-gray-500">{cam.id}</p>
              {jState ? (
                <div className="space-y-1">
                  <p className="text-xs text-gray-400">
                    Phase <span className="text-white font-semibold">{jState.phase}</span>
                  </p>
                  <p className="text-xs text-gray-400">
                    Queue <span className="text-orange-400 font-semibold">{totalQueue}</span> veh
                  </p>
                  <p className="text-xs text-gray-400">
                    Max wait{" "}
                    <span className={`font-semibold ${(maxWait ?? 0) > 60 ? "text-red-400" : "text-gray-200"}`}>
                      {maxWait?.toFixed(0)}s
                    </span>
                  </p>
                </div>
              ) : (
                <p className="text-[10px] text-gray-600">
                  {cam.lat.toFixed(4)}°N {cam.lon.toFixed(4)}°E
                </p>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
