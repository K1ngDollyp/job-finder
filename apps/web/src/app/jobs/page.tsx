"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

interface JobCard {
  id: string;
  title: string;
  company_name: string;
  location_raw: string | null;
  remote_type: string;
  nigeria_eligibility: string;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  salary_period: string | null;
  fit_score: number;
  scam_score: number;
  verification_state: string;
  source_slug: string;
}

export default function JobsPage() {
  const router = useRouter();
  const [jobs, setJobs] = useState<JobCard[]>([]);
  const [q, setQ] = useState("");
  const [nigeriaOnly, setNigeriaOnly] = useState(false);
  const [sort, setSort] = useState("best_fit");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      const params = new URLSearchParams();
      if (q) params.set("q", q);
      if (nigeriaOnly) params.set("nigeria_only", "true");
      params.set("sort", sort);

      const res = await fetch(`/api/jobs?${params.toString()}`, { credentials: "include" });
      if (res.status === 401) {
        router.replace("/login");
        return;
      }
      if (res.ok && !cancelled) {
        const data = await res.json();
        setJobs(data.items || []);
      }
      if (!cancelled) setLoading(false);
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [q, nigeriaOnly, sort, router]);

  return (
    <main style={{ maxWidth: "1000px", margin: "0 auto", padding: "2rem 1rem" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.5rem" }}>
        <h1>Remote Jobs</h1>
        <Link href="/" style={{ color: "#60a5fa", textDecoration: "none" }}>
          Dashboard
        </Link>
      </header>

      <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", marginBottom: "1.5rem" }}>
        <input
          type="search"
          placeholder="Search title, company, description..."
          value={q}
          onChange={(e) => setQ(e.target.value)}
          style={{
            flex: "1 1 260px",
            padding: "0.625rem",
            borderRadius: "6px",
            border: "1px solid #334155",
            background: "#1e293b",
            color: "#f8fafc",
          }}
        />
        <label style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontSize: "0.9rem" }}>
          <input
            type="checkbox"
            checked={nigeriaOnly}
            onChange={(e) => setNigeriaOnly(e.target.checked)}
          />
          Nigeria eligible
        </label>
        <select
          value={sort}
          onChange={(e) => setSort(e.target.value)}
          style={{
            padding: "0.625rem",
            borderRadius: "6px",
            border: "1px solid #334155",
            background: "#1e293b",
            color: "#f8fafc",
          }}
        >
          <option value="best_fit">Best fit</option>
          <option value="newest">Newest</option>
          <option value="highest_salary">Highest salary</option>
          <option value="recently_verified">Recently verified</option>
          <option value="company_az">Company A-Z</option>
        </select>
      </div>

      {loading ? (
        <p style={{ color: "#94a3b8" }}>Loading jobs...</p>
      ) : jobs.length === 0 ? (
        <p style={{ color: "#94a3b8" }}>No active jobs match your filters.</p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          {jobs.map((job) => (
            <Link
              key={job.id}
              href={`/jobs/${job.id}`}
              style={{
                display: "block",
                padding: "1rem",
                background: "#1e293b",
                borderRadius: "8px",
                textDecoration: "none",
                color: "inherit",
                border: "1px solid #334155",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem" }}>
                <div>
                  <h2 style={{ fontSize: "1.1rem", fontWeight: 600 }}>{job.title}</h2>
                  <p style={{ color: "#94a3b8", fontSize: "0.9rem", marginTop: "0.25rem" }}>
                    {job.company_name} · {job.location_raw || "Remote"}
                  </p>
                </div>
                <div style={{ textAlign: "right", fontSize: "0.85rem" }}>
                  <span style={{ color: "#34d399", fontWeight: 600 }}>Fit {job.fit_score}</span>
                  <div style={{ color: "#94a3b8", marginTop: "0.25rem" }}>{job.source_slug}</div>
                </div>
              </div>
              <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.75rem", flexWrap: "wrap", fontSize: "0.8rem" }}>
                <span style={{ background: "#0f172a", padding: "0.2rem 0.5rem", borderRadius: "4px" }}>
                  {job.remote_type}
                </span>
                <span style={{ background: "#0f172a", padding: "0.2rem 0.5rem", borderRadius: "4px" }}>
                  Nigeria: {job.nigeria_eligibility}
                </span>
                <span style={{ background: "#0f172a", padding: "0.2rem 0.5rem", borderRadius: "4px" }}>
                  {job.salary_min
                    ? `${job.salary_currency || "USD"} ${job.salary_min}${job.salary_max && job.salary_max !== job.salary_min ? `-${job.salary_max}` : ""}/${job.salary_period || "yr"}`
                    : "Salary not disclosed"}
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </main>
  );
}
