"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Bookmark, CheckCircle2, Copy, ExternalLink, Flag, RefreshCw } from "lucide-react";
import { AppShell } from "@/components/AppShell";

interface JobDetail {
  id: string;
  title: string;
  company_name: string;
  location_raw: string | null;
  remote_type: string;
  nigeria_eligibility: string;
  eligibility_evidence: string | null;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  salary_period: string | null;
  tech_stack: string[];
  fit_score: number;
  fit_breakdown: Record<string, number>;
  scam_score: number;
  scam_flags: string[];
  verification_state: string;
  source_slug: string;
  attribution_text: string | null;
  apply_url: string;
  description_html: string;
}

export default function JobDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const [job, setJob] = useState<JobDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      const res = await fetch(`/api/jobs/${params.id}`, { credentials: "include" });
      if (res.status === 401) {
        router.replace("/login");
        return;
      }
      if (res.ok && !cancelled) {
        setJob(await res.json());
      }
      if (!cancelled) setLoading(false);
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [params.id, router]);

  const handleLivenessAction = async (action: "report-dead" | "reverify") => {
    setActionMsg(null);
    const res = await fetch(`/api/jobs/${params.id}/${action}`, {
      method: "POST",
      credentials: "include",
    });
    if (res.ok) {
      const data = await res.json();
      setActionMsg(`Status: ${data.status} (${data.verification_state})`);
      setJob((prev) => (prev ? { ...prev, verification_state: data.verification_state } : prev));
    }
  };

  const handleTrack = async (status: "saved" | "applied") => {
    setActionMsg(null);
    const res = await fetch("/api/applications", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ job_id: params.id, status }),
    });
    if (res.ok) {
      setActionMsg(status === "saved" ? "Saved to Tracker." : "Marked as Applied in Tracker.");
    }
  };

  const handleCopyPitch = async () => {
    if (!job) return;
    const stack = (job.tech_stack || []).slice(0, 6).join(", ");
    const text = `Hi,\n\nI'm applying for the ${job.title} role at ${job.company_name}.${stack ? ` My relevant stack includes ${stack}.` : ""}\n\nLink: ${job.apply_url}`;
    await navigator.clipboard.writeText(text);
    setActionMsg("Application summary copied to clipboard!");
  };

  if (loading) {
    return (
      <AppShell>
        <p style={{ color: "var(--text-muted)" }}>Loading job...</p>
      </AppShell>
    );
  }

  if (!job) {
    return (
      <AppShell>
        <p>Job not found.</p>
        <Link href="/jobs" style={{ color: "#60a5fa" }}>
          Back to jobs
        </Link>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <Link
        href="/jobs"
        style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", color: "#60a5fa", textDecoration: "none", fontSize: "0.9rem", marginBottom: "1rem" }}
      >
        <ArrowLeft size={15} /> Back to jobs
      </Link>

      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <h1 className="page-title">{job.title}</h1>
            <p style={{ color: "var(--text-muted)", marginTop: "0.25rem" }}>
              {job.company_name} · {job.location_raw || "Remote"} · Source: {job.source_slug}
            </p>
          </div>
          <span className={`badge ${job.fit_score >= 70 ? "badge-green" : ""}`} style={{ alignSelf: "flex-start" }}>
            Fit {job.fit_score}/100
          </span>
        </div>

        <div style={{ marginTop: "1rem", display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
          <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="btn btn-primary">
            <span>Apply</span>
            <ExternalLink size={14} />
          </a>
          <button onClick={() => handleTrack("saved")} className="btn btn-secondary">
            <Bookmark size={14} /> Save
          </button>
          <button onClick={() => handleTrack("applied")} className="btn btn-secondary">
            <CheckCircle2 size={14} /> Mark Applied
          </button>
          <button onClick={handleCopyPitch} className="btn btn-secondary">
            <Copy size={14} /> Copy Pitch
          </button>
          <button onClick={() => handleLivenessAction("reverify")} className="btn btn-secondary">
            <RefreshCw size={14} /> Re-verify
          </button>
          <button onClick={() => handleLivenessAction("report-dead")} className="btn btn-danger">
            <Flag size={14} /> Report dead
          </button>
        </div>

        {actionMsg && (
          <p style={{ marginTop: "0.75rem", fontSize: "0.85rem", color: "#34d399" }}>{actionMsg}</p>
        )}
      </div>

      <div
        className="card"
        style={{
          marginBottom: "1.25rem",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: "0.75rem",
          fontSize: "0.875rem",
        }}
      >
        <div>Remote: <strong>{job.remote_type}</strong></div>
        <div>Nigeria: <strong>{job.nigeria_eligibility}</strong></div>
        <div>Verification: <strong>{job.verification_state}</strong></div>
        <div>
          Salary:{" "}
          <strong>
            {job.salary_min
              ? `${job.salary_currency || "USD"} ${job.salary_min.toLocaleString()}${job.salary_max && job.salary_max !== job.salary_min ? `–${job.salary_max.toLocaleString()}` : ""}/${job.salary_period || "yr"}`
              : "Not disclosed"}
          </strong>
        </div>
        {job.eligibility_evidence && (
          <div style={{ gridColumn: "1 / -1", color: "var(--text-muted)" }}>
            Eligibility evidence: &ldquo;{job.eligibility_evidence}&rdquo;
          </div>
        )}
      </div>

      <article
        className="card prose-job"
        dangerouslySetInnerHTML={{ __html: job.description_html }}
      />

      {job.fit_breakdown && Object.keys(job.fit_breakdown).length > 0 && (
        <section className="card" style={{ marginTop: "1.25rem" }}>
          <h2 style={{ fontSize: "1rem", fontWeight: 600, marginBottom: "0.75rem" }}>
            Fit Score Breakdown
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "0.75rem" }}>
            {Object.entries(job.fit_breakdown).map(([key, val]) => (
              <div key={key} style={{ fontSize: "0.85rem" }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.25rem" }}>
                  <span style={{ color: "var(--text-muted)" }}>{key.replace(/_/g, " ")}</span>
                  <strong>{val}</strong>
                </div>
                <div style={{ height: "6px", background: "var(--bg)", borderRadius: "999px", overflow: "hidden" }}>
                  <div
                    style={{
                      width: `${Math.min(100, (val / 25) * 100)}%`,
                      height: "100%",
                      background: "var(--accent)",
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </AppShell>
  );
}
