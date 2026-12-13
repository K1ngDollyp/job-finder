"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Download } from "lucide-react";
import { AppShell } from "@/components/AppShell";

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

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Application Tracker</h1>
        <a href="/api/applications/export" className="btn btn-secondary">
          <Download size={15} /> Export CSV
        </a>
      </div>

      {loading ? (
        <p style={{ color: "var(--text-muted)" }}>Loading tracker...</p>
      ) : (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
            gap: "0.85rem",
          }}
        >
          {STATUSES.map((col) => (
            <section key={col} className="card" style={{ padding: "0.85rem", minHeight: "320px" }}>
              <h2
                style={{
                  fontSize: "0.8rem",
                  textTransform: "uppercase",
                  letterSpacing: "0.05em",
                  marginBottom: "0.75rem",
                  color: "var(--text-muted)",
                }}
              >
                {col} ({apps.filter((a) => a.status === col).length})
              </h2>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
                {apps
                  .filter((a) => a.status === col)
                  .map((a) => (
                    <div
                      key={a.id}
                      style={{
                        background: "var(--bg)",
                        border: "1px solid var(--border)",
                        padding: "0.7rem",
                        borderRadius: "8px",
                        fontSize: "0.85rem",
                      }}
                    >
                      <div style={{ fontWeight: 600 }}>{a.title}</div>
                      <div style={{ color: "var(--text-muted)", marginBottom: "0.45rem" }}>
                        {a.company_name}
                      </div>
                      {a.job_is_closed && (
                        <span className="badge badge-red" style={{ marginBottom: "0.45rem" }}>
                          Closed
                        </span>
                      )}
                      <select
                        className="select"
                        value={a.status}
                        onChange={(e) => updateStatus(a.id, e.target.value)}
                        style={{ width: "100%", padding: "0.3rem 0.45rem", fontSize: "0.8rem" }}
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
      )}
    </AppShell>
  );
}
