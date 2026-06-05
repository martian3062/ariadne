"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_ARIADNE_URL ?? "http://127.0.0.1:8002";

export default function ODMatrix() {
  const [data, setData] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetch_ = () =>
      fetch(`${API}/drishti/od-matrix`)
        .then((r) => r.json())
        .then((d) => { setData(d); setLoading(false); })
        .catch(() => setLoading(false));

    fetch_();
    const id = setInterval(fetch_, 10_000);
    return () => clearInterval(id);
  }, []);

  const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
  const max = entries[0]?.[1] ?? 1;

  return (
    <section className="rounded-lg border border-gray-800 bg-gray-900 h-full">
      <div className="px-4 py-3 border-b border-gray-800">
        <h2 className="text-sm font-semibold">OD Flow Matrix</h2>
        <p className="text-xs text-gray-500 mt-0.5">Cross-camera vehicle movements (Re-ID)</p>
      </div>
      <div className="p-3 space-y-2 overflow-y-auto max-h-80">
        {loading && (
          <p className="text-xs text-gray-600 text-center py-6">
            Waiting for Re-ID matches…
          </p>
        )}
        {entries.map(([pair, count]) => (
          <div key={pair}>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-gray-300 font-mono">{pair}</span>
              <span className="text-gray-500">{count}</span>
            </div>
            <div className="h-1.5 rounded bg-gray-800">
              <div
                className="h-1.5 rounded bg-emerald-500 transition-all duration-500"
                style={{ width: `${(count / max) * 100}%` }}
              />
            </div>
          </div>
        ))}
        {!loading && entries.length === 0 && (
          <p className="text-xs text-gray-600 text-center py-6">
            No cross-camera matches yet
          </p>
        )}
      </div>
    </section>
  );
}
