"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Briefcase, CheckCircle2, Clock, Kanban, Radio, RefreshCw } from "lucide-react";
import { AppShell } from "@/components/AppShell";

interface StatsOverview {
  active_jobs: number;
  stale_jobs: number;
  expired_jobs: number;
  new_today: number;
  follow_ups_due: number;
  total_applications: number;
  sources_enabled: number;
  db_size_mb: number;
  top_jobs: { id: string; title: string; company_name: string; fit_score: number }[];
}

export default function DashboardPage() {
  const router = useRouter();
  const [status, setStatus] = useState<"loading" | "waking" | "ready">("loading");
  const [email, setEmail] = useState<string | null>(null);
  const [stats, setStats] = useState<StatsOverview | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const fetchStats = async () => {
    setRefreshing(true);
    try {
      const statsRes = await fetch("/api/stats/overview", { credentials: "include" });
      if (statsRes.ok) setStats(await statsRes.json());
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const meRes = await fetch("/api/auth/me", { credentials: "include" });
        if (meRes.status === 401) {
          router.replace("/login");
          return;
        }
        if (!meRes.ok) {
          if (!cancelled) setStatus("waking");
          return;
        }
        const me = await meRes.json();
        const statsRes = await fetch("/api/stats/overview", { credentials: "include" });
        const statsData = statsRes.ok ? await statsRes.json() : null;
        if (!cancelled) {
          setEmail(me.email);
          setStats(statsData);
          setStatus("ready");
        }
      } catch {
        if (!cancelled) setStatus("waking");
      }
    }
    load();
    const timer = setInterval(fetchStats, 60000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [router]);

  if (status === "loading") {
    return (
      <AppShell>
        <p style={{ color: "var(--text-muted)" }}>Loading dashboard...</p>
      </AppShell>
    );
  }

  if (status === "waking") {
    return (
      <AppShell>
        <div className="card" style={{ maxWidth: "480px" }}>
          <h1 className="page-title" style={{ marginBottom: "0.5rem" }}>
            Waking server...
          </h1>
          <p style={{ color: "var(--text-muted)" }}>
            The Render free-tier API is starting up (30–60s cold start). Refresh in a moment.
          </p>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="page-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>Signed in as {email}</p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <button onClick={fetchStats} disabled={refreshing} className="btn btn-secondary">
            <RefreshCw size={15} />
            <span>{refreshing ? "Refreshing..." : "Refresh"}</span>
          </button>
          <Link href="/jobs" className="btn btn-primary">
            <span>Browse Jobs</span>
            <ArrowRight size={16} />
          </Link>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: "1rem",
          marginBottom: "1.5rem",
        }}
      >
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: "0.85rem" }}>
            <span>Active Jobs</span>
            <Briefcase size={16} />
          </div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.4rem" }}>
            {stats?.active_jobs ?? 0}
          </div>
        </div>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: "0.85rem" }}>
            <span>Applications</span>
            <Kanban size={16} />
          </div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.4rem" }}>
            {stats?.total_applications ?? 0}
          </div>
        </div>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: "0.85rem" }}>
            <span>New Today</span>
            <Briefcase size={16} />
          </div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.4rem" }}>
            {stats?.new_today ?? 0}
          </div>
        </div>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: "0.85rem" }}>
            <span>Follow-ups Due</span>
            <Clock size={16} />
          </div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.4rem" }}>
            {stats?.follow_ups_due ?? 0}
          </div>
        </div>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: "0.85rem" }}>
            <span>DB Storage</span>
            <Radio size={16} />
          </div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.4rem" }}>
            {stats?.db_size_mb ?? 0} MB
          </div>
          {(stats?.db_size_mb ?? 0) >= 400 && (
            <span className="badge badge-red" style={{ marginTop: "0.3rem" }}>
              Over 80% of 500 MB
            </span>
          )}
        </div>
      </div>

      {(stats?.top_jobs?.length ?? 0) > 0 && (
        <section className="card" style={{ marginBottom: "1.5rem" }}>
          <h2 style={{ fontSize: "1rem", fontWeight: 600, marginBottom: "0.75rem" }}>
            Top 5 Fit Jobs
          </h2>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
            {stats?.top_jobs.map((j) => (
              <Link
                key={j.id}
                href={`/jobs/${j.id}`}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  padding: "0.55rem 0.75rem",
                  background: "var(--bg)",
                  borderRadius: "8px",
                  textDecoration: "none",
                  color: "inherit",
                  border: "1px solid var(--border)",
                }}
              >
                <span>
                  <strong>{j.title}</strong> · <span style={{ color: "var(--text-muted)" }}>{j.company_name}</span>
                </span>
                <span className="badge badge-green">Fit {j.fit_score}</span>
              </Link>
            ))}
          </div>
        </section>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "1rem" }}>
        <Link href="/jobs" className="card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontWeight: 600 }}>
            <CheckCircle2 size={18} className="text-accent" />
            <span>Top Fit Remote Jobs</span>
          </div>
          <p style={{ color: "var(--text-muted)", fontSize: "0.875rem", marginTop: "0.4rem" }}>
            Search, filter by Nigeria eligibility, salary, and tech stack.
          </p>
        </Link>
        <Link href="/tracker" className="card" style={{ textDecoration: "none", color: "inherit" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontWeight: 600 }}>
            <Kanban size={18} className="text-accent" />
            <span>Application Tracker</span>
          </div>
          <p style={{ color: "var(--text-muted)", fontSize: "0.875rem", marginTop: "0.4rem" }}>
            Manage your pipeline from Saved to Offer and export CSV.
          </p>
        </Link>
      </div>
    </AppShell>
  );
}
