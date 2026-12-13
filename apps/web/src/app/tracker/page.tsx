"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

interface AppItem {
  id: string;
  job_id: string | null;
  company_name: string;
  title: string;
  url: string | null;
  status: string;
  job_is_closed: boolean;
}

const STATUSES = ["saved", "applied", "screening", "interview", "offer", "rejected"];

export default function TrackerPage() {
  const router = useRouter();
  const [apps, setApps] = useState<AppItem[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    const res = await fetch("/api/applications", { credentials: "include" });
    if (res.status === 401) {
      router.replace("/login");
      return;
    }
    if (res.ok) setApps(await res.json());
    setLoading(false);
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const updateStatus = async (id: string, status: string) => {
    await fetch(`/api/applications/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ status }),
    });
    await load();
  };

  if (loading) return <main style={{ padding: "2rem" }}>Loading tracker...</main>;

  return (
    <main style={{ maxWidth: "1200px", margin: "0 auto", padding: "2rem 1rem" }}>
      <header style={{ display: "flex", justifyContent: "space-between", marginBottom: "1.5rem" }}>
        <h1>Application Tracker</h1>
        <div style={{ display: "flex", gap: "1rem" }}>
          <a href="/api/applications/export" style={{ color: "#34d399", textDecoration: "none" }}>
            Export CSV
          </a>
          <Link href="/jobs" style={{ color: "#60a5fa", textDecoration: "none" }}>
            Jobs
          </Link>
        </div>
      </header>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: "1rem",
        }}
      >
        {STATUSES.map((col) => (
          <section
            key={col}
            style={{ background: "#1e293b", padding: "0.75rem", borderRadius: "8px", minHeight: "300px" }}
          >
            <h2 style={{ fontSize: "0.95rem", textTransform: "uppercase", marginBottom: "0.75rem", color: "#94a3b8" }}>
              {col} ({apps.filter((a) => a.status === col).length})
            </h2>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
              {apps
                .filter((a) => a.status === col)
                .map((a) => (
                  <div
                    key={a.id}
                    style={{ background: "#0f172a", padding: "0.65rem", borderRadius: "6px", fontSize: "0.85rem" }}
                  >
                    <div style={{ fontWeight: 600 }}>{a.title}</div>
                    <div style={{ color: "#94a3b8", marginBottom: "0.4rem" }}>{a.company_name}</div>
                    {a.job_is_closed && (
                      <span style={{ background: "#7f1d1d", padding: "0.1rem 0.4rem", borderRadius: "4px", fontSize: "0.75rem" }}>
                        Closed
                      </span>
                    )}
                    <select
                      value={a.status}
                      onChange={(e) => updateStatus(a.id, e.target.value)}
                      style={{
                        marginTop: "0.4rem",
                        width: "100%",
                        padding: "0.25rem",
                        background: "#1e293b",
                        color: "#f8fafc",
                        border: "1px solid #334155",
                        borderRadius: "4px",
                      }}
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </select>
                  </div>
                ))}
            </div>
          </section>
        ))}
      </div>
    </main>
  );
}
