"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

export default function SettingsPage() {
  const router = useRouter();
  const [targetTitles, setTargetTitles] = useState("");
  const [techPriority, setTechPriority] = useState("");
  const [minSalary, setMinSalary] = useState(60000);
  const [requireNigeria, setRequireNigeria] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      const res = await fetch("/api/settings", { credentials: "include" });
      if (res.status === 401) {
        router.replace("/login");
        return;
      }
      if (res.ok) {
        const data = await res.json();
        setTargetTitles((data.target_titles || []).join(", "));
        setTechPriority((data.tech_stack_priority || []).join(", "));
        setMinSalary(data.min_salary || 60000);
        setRequireNigeria(Boolean(data.require_nigeria_eligible));
      }
      setLoading(false);
    }
    load();
  }, [router]);

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setMsg(null);
    const currentRes = await fetch("/api/settings", { credentials: "include" });
    if (!currentRes.ok) return;
    const current = await currentRes.json();

    const updated = {
      ...current,
      target_titles: targetTitles.split(",").map((s) => s.trim()).filter(Boolean),
      tech_stack_priority: techPriority.split(",").map((s) => s.trim()).filter(Boolean),
      min_salary: Number(minSalary),
      require_nigeria_eligible: requireNigeria,
    };

    const putRes = await fetch("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(updated),
    });
    if (putRes.ok) {
      const rescoreRes = await fetch("/api/settings/rescore", {
        method: "POST",
        credentials: "include",
      });
      const rescoreData = await rescoreRes.json().catch(() => ({ rescored: 0 }));
      setMsg(`Settings saved. Rescored ${rescoreData.rescored} jobs.`);
    }
  };

  if (loading) return <main style={{ padding: "2rem" }}>Loading settings...</main>;

  return (
    <main style={{ maxWidth: "700px", margin: "0 auto", padding: "2rem 1rem" }}>
      <header style={{ display: "flex", justifyContent: "space-between", marginBottom: "1.5rem" }}>
        <h1>Settings</h1>
        <Link href="/jobs" style={{ color: "#60a5fa", textDecoration: "none" }}>
          Jobs
        </Link>
      </header>
      <form onSubmit={handleSave} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
        {msg && <p style={{ color: "#34d399" }}>{msg}</p>}
        <label>
          Target Titles (comma-separated)
          <input
            value={targetTitles}
            onChange={(e) => setTargetTitles(e.target.value)}
            style={{
              width: "100%",
              padding: "0.5rem",
              marginTop: "0.25rem",
              background: "#1e293b",
              color: "#f8fafc",
              border: "1px solid #334155",
              borderRadius: "6px",
            }}
          />
        </label>
        <label>
          Tech Stack Priority (comma-separated)
          <input
            value={techPriority}
            onChange={(e) => setTechPriority(e.target.value)}
            style={{
              width: "100%",
              padding: "0.5rem",
              marginTop: "0.25rem",
              background: "#1e293b",
              color: "#f8fafc",
              border: "1px solid #334155",
              borderRadius: "6px",
            }}
          />
        </label>
        <label>
          Minimum Annual Salary (USD)
          <input
            type="number"
            value={minSalary}
            onChange={(e) => setMinSalary(Number(e.target.value))}
            style={{
              width: "100%",
              padding: "0.5rem",
              marginTop: "0.25rem",
              background: "#1e293b",
              color: "#f8fafc",
              border: "1px solid #334155",
              borderRadius: "6px",
            }}
          />
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <input
            type="checkbox"
            checked={requireNigeria}
            onChange={(e) => setRequireNigeria(e.target.checked)}
          />
          Require Nigeria eligible (hard filter)
        </label>
        <button
          type="submit"
          style={{
            padding: "0.625rem 1.25rem",
            background: "#3b82f6",
            color: "#fff",
            border: "none",
            borderRadius: "6px",
            fontWeight: 600,
            cursor: "pointer",
            alignSelf: "flex-start",
          }}
        >
          Save & Rescore
        </button>
      </form>
    </main>
  );
}
