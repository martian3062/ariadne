import MetricsBar from "@/components/dashboard/MetricsBar";
import ViolationsTable from "@/components/dashboard/ViolationsTable";
import ODMatrix from "@/components/dashboard/ODMatrix";
import CameraGrid from "@/components/dashboard/CameraGrid";

export const metadata = {
  title: "Ariadne — Traffic Intelligence Dashboard",
};

export default function DashboardPage() {
  return (
    <main className="min-h-screen bg-gray-950 text-gray-100 p-4 space-y-4">
      <header className="flex items-center justify-between border-b border-gray-800 pb-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight">
            <span className="text-emerald-400">ARIADNE</span>
            <span className="text-gray-500 font-normal text-sm ml-2">
              Smart Traffic Intelligence
            </span>
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            DRISHTI · PRATIKRIYA · PRAVAHA — Flipkart Grid 2026
          </p>
        </div>
        <a
          href="/"
          className="text-xs text-gray-400 hover:text-white border border-gray-700 rounded px-3 py-1.5 transition-colors"
        >
          ← NYAYA-RAKSHAK Chat
        </a>
      </header>

      {/* CO₂ / fuel saved + queue stats */}
      <MetricsBar />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Live violations table — SSE */}
        <div className="lg:col-span-2">
          <ViolationsTable />
        </div>
        {/* OD flow matrix */}
        <div>
          <ODMatrix />
        </div>
      </div>

      {/* Camera grid */}
      <CameraGrid />
    </main>
  );
}
