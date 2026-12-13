"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Briefcase, CheckCircle2, Clock, Kanban, Radio } from "lucide-react";
import { AppShell } from "@/components/AppShell";

interface StatsOverview {
  active_jobs: number;
  stale_jobs: number;
  expired_jobs: number;
  total_applications: number;
  sources_enabled: number;
}

export default function DashboardPage() {
  const router = useRouter();
  const [status, setStatus] = useState<"loading" | "waking" | "ready">("loading");
  const [email, setEmail] = useState<string | null>(null);
  const [stats, setStats] = useState<StatsOverview | null>(null);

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
    return () => {
      cancelled = true;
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
        <Link href="/jobs" className="btn btn-primary">
          <span>Browse Jobs</span>
          <ArrowRight size={16} />
        </Link>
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
            <span>Enabled Sources</span>
            <Radio size={16} />
          </div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.4rem" }}>
            {stats?.sources_enabled ?? 0}
          </div>
        </div>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: "0.85rem" }}>
            <span>Stale / Expired</span>
            <Clock size={16} />
          </div>
          <div style={{ fontSize: "1.75rem", fontWeight: 700, marginTop: "0.4rem" }}>
            {(stats?.stale_jobs ?? 0) + (stats?.expired_jobs ?? 0)}
          </div>
        </div>
      </div>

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
