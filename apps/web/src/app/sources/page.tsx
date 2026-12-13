"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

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

  if (loading) return <main style={{ padding: "2rem" }}>Loading sources...</main>;

  return (
    <main style={{ maxWidth: "900px", margin: "0 auto", padding: "2rem 1rem" }}>
      <header style={{ display: "flex", justifyContent: "space-between", marginBottom: "1.5rem" }}>
        <h1>Sources Health</h1>
        <Link href="/jobs" style={{ color: "#60a5fa", textDecoration: "none" }}>
          Jobs
        </Link>
      </header>
      <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
        {sources.map((s) => (
          <div
            key={s.id}
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              padding: "1rem",
              background: "#1e293b",
              borderRadius: "8px",
            }}
          >
            <div>
              <strong>{s.name}</strong> ({s.type}) · {s.last_job_count} jobs · Failures:{" "}
              {s.consecutive_failures}
            </div>
            <button
              onClick={() => toggle(s)}
              style={{
                padding: "0.4rem 0.8rem",
                background: s.enabled ? "#065f46" : "#334155",
                color: "#fff",
                border: "none",
                borderRadius: "6px",
                cursor: "pointer",
              }}
            >
              {s.enabled ? "Enabled" : "Disabled"}
            </button>
          </div>
        ))}
      </div>
    </main>
  );
}
