"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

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

  if (!stats) return <main style={{ padding: "2rem" }}>Loading stats...</main>;

  return (
    <main style={{ maxWidth: "800px", margin: "0 auto", padding: "2rem 1rem" }}>
      <header style={{ display: "flex", justifyContent: "space-between", marginBottom: "1.5rem" }}>
        <h1>Stats Overview</h1>
        <Link href="/jobs" style={{ color: "#60a5fa", textDecoration: "none" }}>
          Jobs
        </Link>
      </header>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
          gap: "1rem",
        }}
      >
        <div style={{ background: "#1e293b", padding: "1rem", borderRadius: "8px" }}>
          <div style={{ color: "#94a3b8", fontSize: "0.85rem" }}>Active Jobs</div>
          <div style={{ fontSize: "1.5rem", fontWeight: 700 }}>{stats.active_jobs}</div>
        </div>
        <div style={{ background: "#1e293b", padding: "1rem", borderRadius: "8px" }}>
          <div style={{ color: "#94a3b8", fontSize: "0.85rem" }}>Stale Jobs</div>
          <div style={{ fontSize: "1.5rem", fontWeight: 700 }}>{stats.stale_jobs}</div>
        </div>
        <div style={{ background: "#1e293b", padding: "1rem", borderRadius: "8px" }}>
          <div style={{ color: "#94a3b8", fontSize: "0.85rem" }}>Expired Jobs</div>
          <div style={{ fontSize: "1.5rem", fontWeight: 700 }}>{stats.expired_jobs}</div>
        </div>
        <div style={{ background: "#1e293b", padding: "1rem", borderRadius: "8px" }}>
          <div style={{ color: "#94a3b8", fontSize: "0.85rem" }}>Applications</div>
          <div style={{ fontSize: "1.5rem", fontWeight: 700 }}>{stats.total_applications}</div>
        </div>
        <div style={{ background: "#1e293b", padding: "1rem", borderRadius: "8px" }}>
          <div style={{ color: "#94a3b8", fontSize: "0.85rem" }}>Enabled Sources</div>
          <div style={{ fontSize: "1.5rem", fontWeight: 700 }}>{stats.sources_enabled}</div>
        </div>
      </div>
    </main>
  );
}
