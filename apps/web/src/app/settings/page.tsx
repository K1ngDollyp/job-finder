"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";

interface ResumeItem {
  id: string;
  label: string;
  filename: string;
  size_bytes: number;
}

export default function SettingsPage() {
  const router = useRouter();
  const [targetTitles, setTargetTitles] = useState("");
  const [techPriority, setTechPriority] = useState("");
  const [minSalary, setMinSalary] = useState(60000);
  const [requireNigeria, setRequireNigeria] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [resumes, setResumes] = useState<ResumeItem[]>([]);
  const [resumeLabel, setResumeLabel] = useState("");
  const [resumeFile, setResumeFile] = useState<File | null>(null);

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
      const rRes = await fetch("/api/resumes", { credentials: "include" });
      if (rRes.ok) setResumes(await rRes.json());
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

  const handleUploadResume = async (e: FormEvent) => {
    e.preventDefault();
    if (!resumeFile) return;
    const form = new FormData();
    form.append("label", resumeLabel || resumeFile.name);
    form.append("file", resumeFile);
    const res = await fetch("/api/resumes", {
      method: "POST",
      credentials: "include",
      body: form,
    });
    if (res.ok) {
      const created = await res.json();
      setResumes((prev) => [created, ...prev]);
      setResumeLabel("");
      setResumeFile(null);
      setMsg("Resume uploaded.");
    }
  };

  const handleDeleteResume = async (id: string) => {
    const res = await fetch(`/api/resumes/${id}`, { method: "DELETE", credentials: "include" });
    if (res.ok) setResumes((prev) => prev.filter((r) => r.id !== id));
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

      <section className="card" style={{ maxWidth: "680px", marginTop: "1.5rem" }}>
        <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.75rem" }}>
          Resumes (PDF, DOCX, TXT — max 2 MB)
        </h2>
        <form onSubmit={handleUploadResume} style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          <input
            className="input"
            placeholder="Label (e.g. Backend CV 2026)"
            value={resumeLabel}
            onChange={(e) => setResumeLabel(e.target.value)}
            style={{ flex: "1 1 180px" }}
          />
          <input
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
            required
            style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}
          />
          <button type="submit" className="btn btn-secondary">
            Upload
          </button>
        </form>

        <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          {resumes.map((r) => (
            <div
              key={r.id}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "0.6rem 0.75rem",
                background: "var(--bg)",
                border: "1px solid var(--border)",
                borderRadius: "8px",
                fontSize: "0.875rem",
              }}
            >
              <div>
                <strong>{r.label}</strong>{" "}
                <span style={{ color: "var(--text-muted)" }}>
                  ({r.filename} · {Math.round(r.size_bytes / 1024)} KB)
                </span>
              </div>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <a href={`/api/resumes/${r.id}/download`} className="btn btn-secondary" style={{ padding: "0.3rem 0.65rem", fontSize: "0.8rem" }}>
                  Download
                </a>
                <button
                  type="button"
                  onClick={() => handleDeleteResume(r.id)}
                  className="btn btn-danger"
                  style={{ padding: "0.3rem 0.65rem", fontSize: "0.8rem" }}
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>
    </AppShell>
  );
}
