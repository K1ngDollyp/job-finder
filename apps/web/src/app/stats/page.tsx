"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";

interface StatsOverview {
  active_jobs: number;
  stale_jobs: number;
  expired_jobs: number;
  total_applications: number;
  sources_enabled: number;
}

export default function StatsPage() {
  const router = useRouter();
  const [stats, setStats] = useState<StatsOverview | null>(null);

  useEffect(() => {
    async function load() {
      const res = await fetch("/api/stats/overview", { credentials: "include" });
      if (res.status === 401) {
        router.replace("/login");
        return;
      }
      if (res.ok) setStats(await res.json());
    }
    load();
  }, [router]);

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Stats Overview</h1>
      </div>

      {!stats ? (
        <p style={{ color: "var(--text-muted)" }}>Loading stats...</p>
      ) : (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))",
            gap: "1rem",
          }}
        >
          <div className="card">
            <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Active Jobs</div>
            <div style={{ fontSize: "1.75rem", fontWeight: 700 }}>{stats.active_jobs}</div>
          </div>
          <div className="card">
            <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Stale Jobs</div>
            <div style={{ fontSize: "1.75rem", fontWeight: 700 }}>{stats.stale_jobs}</div>
          </div>
          <div className="card">
            <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Expired Jobs</div>
            <div style={{ fontSize: "1.75rem", fontWeight: 700 }}>{stats.expired_jobs}</div>
          </div>
          <div className="card">
            <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Applications</div>
            <div style={{ fontSize: "1.75rem", fontWeight: 700 }}>{stats.total_applications}</div>
          </div>
          <div className="card">
            <div style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Enabled Sources</div>
            <div style={{ fontSize: "1.75rem", fontWeight: 700 }}>{stats.sources_enabled}</div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
