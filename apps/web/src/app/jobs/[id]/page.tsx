"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";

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
  salary_usd_annual_est: number | null;
  employment_type: string | null;
  seniority: string | null;
  tech_stack: string[];
  fit_score: number;
  scam_score: number;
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
    const handleLivenessAction = async (action: "report-dead" | "reverify") => {
    setActionMsg(null);
    const res = await fetch(`/api/jobs/${params.id}/${action}`, {
      method: "POST",
      credentials: "include",
    });
    if (res.ok) {
      const data = await res.json();
      setActionMsg(`Status: ${data.status} (${data.verification_state})`);
      setJob((prev) =>
        prev ? { ...prev, verification_state: data.verification_state } : prev
      );
    }
  }

  return () => {
      cancelled = true;
    };
  }, [params.id, router]);

  if (loading) {
    return <main style={{ padding: "2rem" }}>Loading job...</main>;
  }

  if (!job) {
    const handleLivenessAction = async (action: "report-dead" | "reverify") => {
    setActionMsg(null);
    const res = await fetch(`/api/jobs/${params.id}/${action}`, {
      method: "POST",
      credentials: "include",
    });
    if (res.ok) {
      const data = await res.json();
      setActionMsg(`Status: ${data.status} (${data.verification_state})`);
      setJob((prev) =>
        prev ? { ...prev, verification_state: data.verification_state } : prev
      );
    }
  }

  return (
      <main style={{ padding: "2rem" }}>
        <p>Job not found.</p>
        <Link href="/jobs" style={{ color: "#60a5fa" }}>
          Back to jobs
        </Link>
      </main>
    );
  }

  const handleLivenessAction = async (action: "report-dead" | "reverify") => {
    setActionMsg(null);
    const res = await fetch(`/api/jobs/${params.id}/${action}`, {
      method: "POST",
      credentials: "include",
    });
    if (res.ok) {
      const data = await res.json();
      setActionMsg(`Status: ${data.status} (${data.verification_state})`);
      setJob((prev) =>
        prev ? { ...prev, verification_state: data.verification_state } : prev
      );
    }
  }

  return (
    <main style={{ maxWidth: "900px", margin: "0 auto", padding: "2rem 1rem" }}>
      <Link href="/jobs" style={{ color: "#60a5fa", textDecoration: "none", fontSize: "0.9rem" }}>
        ← Back to jobs
      </Link>

      <header style={{ marginTop: "1rem", marginBottom: "1.5rem" }}>
        <h1 style={{ fontSize: "1.6rem" }}>{job.title}</h1>
        <p style={{ color: "#94a3b8", marginTop: "0.25rem" }}>
          {job.company_name} · {job.location_raw || "Remote"} · Source: {job.source_slug}
        </p>
        <div style={{ marginTop: "1rem", display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
          <a
            href={job.apply_url}
            target="_blank"
            rel="noopener noreferrer"
            style={{
              padding: "0.625rem 1.25rem",
              background: "#3b82f6",
              color: "#fff",
              borderRadius: "6px",
              textDecoration: "none",
              fontWeight: 600,
            }}
          >
            Apply
          </a>
          <button
            onClick={() => handleLivenessAction("reverify")}
            style={{
              padding: "0.625rem 1rem",
              background: "#334155",
              color: "#fff",
              border: "none",
              borderRadius: "6px",
              cursor: "pointer",
            }}
          >
            Re-verify
          </button>
          <button
            onClick={() => handleLivenessAction("report-dead")}
            style={{
              padding: "0.625rem 1rem",
              background: "#7f1d1d",
              color: "#fff",
              border: "none",
              borderRadius: "6px",
              cursor: "pointer",
            }}
          >
            Report dead link
          </button>
        </div>
        {actionMsg && (
          <p style={{ marginTop: "0.5rem", fontSize: "0.85rem", color: "#94a3b8" }}>{actionMsg}</p>
        )}
      </header>

      <section
        style={{
          background: "#1e293b",
          padding: "1rem",
          borderRadius: "8px",
          marginBottom: "1.5rem",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: "0.75rem",
          fontSize: "0.9rem",
        }}
      >
        <div>Remote: {job.remote_type}</div>
        <div>Nigeria: {job.nigeria_eligibility}</div>
        <div>Fit score: {job.fit_score}/100</div>
        <div>Verification: {job.verification_state}</div>
        <div>
          Salary:{" "}
          {job.salary_min
            ? `${job.salary_currency || "USD"} ${job.salary_min}${job.salary_max && job.salary_max !== job.salary_min ? `-${job.salary_max}` : ""}/${job.salary_period || "yr"}`
            : "Not disclosed"}
        </div>
        {job.attribution_text && <div>Attribution: {job.attribution_text}</div>}
      </section>

      <article
        style={{
          background: "#1e293b",
          padding: "1.5rem",
          borderRadius: "8px",
          lineHeight: 1.6,
        }}
        dangerouslySetInnerHTML={{ __html: job.description_html }}
      />
    </main>
  );
}
