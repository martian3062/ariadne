"use client";

import { useEffect, useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_ARIADNE_URL ?? "http://127.0.0.1:8002";

interface Violation {
  challan_id: string;
  camera_id: string;
  violation_type: string;
  plate_number: string;
  confidence: number;
  section: string;
  fine_min: number;
  fine_max: number;
  timestamp_ist: string;
  routed: "auto_issue" | "review" | "reject";
  speed_kmh?: number;
}

const VIOLATION_LABELS: Record<string, string> = {
  overspeeding: "Overspeeding",
  red_light: "Red Light",
  wrong_way: "Wrong Way",
  no_helmet: "No Helmet",
  no_seatbelt: "No Seatbelt",
  stopped_in_live_lane: "Stopped (live lane)",
  no_parking_dwell: "No Parking",
};

const ROUTE_BADGE: Record<string, string> = {
  auto_issue: "bg-red-900 text-red-300",
  review: "bg-yellow-900 text-yellow-300",
  reject: "bg-gray-800 text-gray-500",
};

export default function ViolationsTable() {
  const [violations, setViolations] = useState<Violation[]>([]);
  const tbodyRef = useRef<HTMLTableSectionElement>(null);

  useEffect(() => {
    const es = new EventSource(`${API}/drishti/alerts/live`);
    es.onmessage = (e) => {
      const v: Violation = JSON.parse(e.data);
      setViolations((prev) => [v, ...prev].slice(0, 100));
    };
    es.onerror = () => es.close();
    return () => es.close();
  }, []);

  return (
    <section className="rounded-lg border border-gray-800 bg-gray-900">
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-800">
        <h2 className="text-sm font-semibold">Live Violations</h2>
        <span className="text-xs text-gray-500">{violations.length} events</span>
      </div>
      <div className="overflow-x-auto max-h-96 overflow-y-auto">
        <table className="w-full text-xs">
          <thead className="sticky top-0 bg-gray-900 border-b border-gray-800">
            <tr className="text-gray-500 text-left">
              <th className="px-3 py-2">Time</th>
              <th className="px-3 py-2">Plate</th>
              <th className="px-3 py-2">Violation</th>
              <th className="px-3 py-2">Camera</th>
              <th className="px-3 py-2">Speed</th>
              <th className="px-3 py-2">Section</th>
              <th className="px-3 py-2">Fine</th>
              <th className="px-3 py-2">Status</th>
            </tr>
          </thead>
          <tbody ref={tbodyRef} className="divide-y divide-gray-800">
            {violations.length === 0 && (
              <tr>
                <td colSpan={8} className="px-3 py-6 text-center text-gray-600">
                  Waiting for violations… (SSE connected)
                </td>
              </tr>
            )}
            {violations.map((v) => (
              <tr key={v.challan_id} className="hover:bg-gray-800/50 transition-colors">
                <td className="px-3 py-2 text-gray-400 whitespace-nowrap">
                  {v.timestamp_ist.slice(11, 19)}
                </td>
                <td className="px-3 py-2 font-mono font-semibold text-white">
                  {v.plate_number}
                </td>
                <td className="px-3 py-2 text-orange-400">
                  {VIOLATION_LABELS[v.violation_type] ?? v.violation_type}
                </td>
                <td className="px-3 py-2 text-gray-400">{v.camera_id}</td>
                <td className="px-3 py-2 text-gray-300">
                  {v.speed_kmh ? `${v.speed_kmh.toFixed(0)} km/h` : "—"}
                </td>
                <td className="px-3 py-2 text-gray-500 whitespace-nowrap">{v.section}</td>
                <td className="px-3 py-2 text-gray-300 whitespace-nowrap">
                  ₹{v.fine_min}–{v.fine_max}
                </td>
                <td className="px-3 py-2">
                  <span
                    className={`px-2 py-0.5 rounded text-[10px] font-medium uppercase ${
                      ROUTE_BADGE[v.routed] ?? "bg-gray-800 text-gray-400"
                    }`}
                  >
                    {v.routed}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
