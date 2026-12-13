"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";

interface SourceItem {
  id: string;
  slug: string;
  name: string;
  type: string;
  enabled: boolean;
  last_job_count: number;
  consecutive_failures: number;
}

export default function SourcesPage() {
  const router = useRouter();
  const [sources, setSources] = useState<SourceItem[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    const res = await fetch("/api/sources", { credentials: "include" });
    if (res.status === 401) {
      router.replace("/login");
      return;
    }
    if (res.ok) setSources(await res.json());
    setLoading(false);
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const toggle = async (s: SourceItem) => {
    await fetch(`/api/sources/${s.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ enabled: !s.enabled }),
    });
    await load();
  };

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Sources Health</h1>
      </div>

      {loading ? (
        <p style={{ color: "var(--text-muted)" }}>Loading sources...</p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          {sources.map((s) => (
            <div
              key={s.id}
              className="card"
              style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}
            >
              <div>
                <strong>{s.name}</strong>{" "}
                <span className="badge" style={{ marginLeft: "0.4rem" }}>
                  {s.type}
                </span>
                <div style={{ color: "var(--text-muted)", fontSize: "0.85rem", marginTop: "0.25rem" }}>
                  {s.last_job_count} jobs · Consecutive failures: {s.consecutive_failures}
                </div>
              </div>
              <button
                onClick={() => toggle(s)}
                className={`btn ${s.enabled ? "btn-primary" : "btn-secondary"}`}
              >
                {s.enabled ? "Enabled" : "Disabled"}
              </button>
            </div>
          ))}
        </div>
      )}
    </AppShell>
  );
}
