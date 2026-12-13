"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";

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

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Settings</h1>
      </div>

      {loading ? (
        <p style={{ color: "var(--text-muted)" }}>Loading settings...</p>
      ) : (
        <form
          onSubmit={handleSave}
          className="card"
          style={{ maxWidth: "680px", display: "flex", flexDirection: "column", gap: "1rem" }}
        >
          {msg && <p style={{ color: "#34d399", fontSize: "0.9rem" }}>{msg}</p>}
          <label style={{ display: "flex", flexDirection: "column", gap: "0.35rem", fontSize: "0.9rem" }}>
            <span>Target Titles (comma-separated)</span>
            <input className="input" value={targetTitles} onChange={(e) => setTargetTitles(e.target.value)} />
          </label>
          <label style={{ display: "flex", flexDirection: "column", gap: "0.35rem", fontSize: "0.9rem" }}>
            <span>Tech Stack Priority (comma-separated)</span>
            <input className="input" value={techPriority} onChange={(e) => setTechPriority(e.target.value)} />
          </label>
          <label style={{ display: "flex", flexDirection: "column", gap: "0.35rem", fontSize: "0.9rem" }}>
            <span>Minimum Annual Salary (USD)</span>
            <input
              type="number"
              className="input"
              value={minSalary}
              onChange={(e) => setMinSalary(Number(e.target.value))}
            />
          </label>
          <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.9rem" }}>
            <input
              type="checkbox"
              checked={requireNigeria}
              onChange={(e) => setRequireNigeria(e.target.checked)}
            />
            Require Nigeria eligible (hard filter)
          </label>
          <button type="submit" className="btn btn-primary" style={{ alignSelf: "flex-start" }}>
            Save & Rescore
          </button>
        </form>
      )}
    </AppShell>
  );
}
