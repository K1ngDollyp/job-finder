"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, CheckCircle2, MapPin, Search } from "lucide-react";
import { AppShell } from "@/components/AppShell";

interface JobCard {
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
  scam_score: number;
  verification_state: string;
  source_slug: string;
}

export default function JobsPage() {
  const router = useRouter();
  const [jobs, setJobs] = useState<JobCard[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [nigeriaOnly, setNigeriaOnly] = useState(false);
  const [salaryOnly, setSalaryOnly] = useState(false);
  const [sort, setSort] = useState("best_fit");
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      const params = new URLSearchParams();
      if (q) params.set("q", q);
      if (nigeriaOnly) params.set("nigeria_only", "true");
      if (salaryOnly) params.set("salary_disclosed_only", "true");
      params.set("sort", sort);

      const res = await fetch(`/api/jobs?${params.toString()}`, { credentials: "include" });
      if (res.status === 401) {
        router.replace("/login");
        return;
      }
      if (res.ok && !cancelled) {
        const data = await res.json();
        setJobs(data.items || []);
        setTotal(data.total ?? (data.items || []).length);
        setNextCursor(data.next_cursor || null);
      }
      if (!cancelled) setLoading(false);
    }
    load();
    const loadMore = async () => {
    if (!nextCursor || loadingMore) return;
    setLoadingMore(true);
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (nigeriaOnly) params.set("nigeria_only", "true");
    if (salaryOnly) params.set("salary_disclosed_only", "true");
    params.set("sort", sort);
    params.set("cursor", nextCursor);

    const res = await fetch(`/api/jobs?${params.toString()}`, { credentials: "include" });
    if (res.ok) {
      const data = await res.json();
      setJobs((prev) => [...prev, ...(data.items || [])]);
      setNextCursor(data.next_cursor || null);
    }
    setLoadingMore(false);
  };

  const saveSearch = async () => {
    setSavedMsg(null);
    const name = q || (nigeriaOnly ? "Nigeria Eligible" : "Custom Search");
    const res = await fetch("/api/searches", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        name,
        filters: { q, nigeriaOnly, salaryOnly, sort },
      }),
    });
    if (res.ok) setSavedMsg(`Saved "${name}"`);
  };

  return () => {
      cancelled = true;
    };
  }, [q, nigeriaOnly, salaryOnly, sort, router]);

  const loadMore = async () => {
    if (!nextCursor || loadingMore) return;
    setLoadingMore(true);
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (nigeriaOnly) params.set("nigeria_only", "true");
    if (salaryOnly) params.set("salary_disclosed_only", "true");
    params.set("sort", sort);
    params.set("cursor", nextCursor);

    const res = await fetch(`/api/jobs?${params.toString()}`, { credentials: "include" });
    if (res.ok) {
      const data = await res.json();
      setJobs((prev) => [...prev, ...(data.items || [])]);
      setNextCursor(data.next_cursor || null);
    }
    setLoadingMore(false);
  };

  const saveSearch = async () => {
    setSavedMsg(null);
    const name = q || (nigeriaOnly ? "Nigeria Eligible" : "Custom Search");
    const res = await fetch("/api/searches", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        name,
        filters: { q, nigeriaOnly, salaryOnly, sort },
      }),
    });
    if (res.ok) setSavedMsg(`Saved "${name}"`);
  };

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Remote Jobs</h1>
        <span className="badge">{jobs.length} of {total} jobs</span>
      </div>

      <div
        className="card"
        style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "center", marginBottom: "1.25rem" }}
      >
        <div style={{ position: "relative", flex: "1 1 260px" }}>
          <Search
            size={16}
            style={{ position: "absolute", left: "0.75rem", top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }}
          />
          <input
            type="search"
            className="input"
            placeholder="Search title, company, or description..."
            value={q}
            onChange={(e) => setQ(e.target.value)}
            style={{ width: "100%", paddingLeft: "2.2rem" }}
          />
        </div>
        <label style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontSize: "0.875rem", cursor: "pointer" }}>
          <input type="checkbox" checked={nigeriaOnly} onChange={(e) => setNigeriaOnly(e.target.checked)} />
          Nigeria eligible
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: "0.4rem", fontSize: "0.875rem", cursor: "pointer" }}>
          <input type="checkbox" checked={salaryOnly} onChange={(e) => setSalaryOnly(e.target.checked)} />
          Salary disclosed
        </label>
        <select className="select" value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="best_fit">Best fit</option>
          <option value="newest">Newest</option>
          <option value="highest_salary">Highest salary</option>
          <option value="recently_verified">Recently verified</option>
          <option value="company_az">Company A-Z</option>
        </select>
        <button type="button" onClick={saveSearch} className="btn btn-secondary">
          Save search
        </button>
        {savedMsg && <span style={{ color: "#34d399", fontSize: "0.85rem" }}>{savedMsg}</span>}
      </div>

      {loading ? (
        <p style={{ color: "var(--text-muted)" }}>Loading jobs...</p>
      ) : jobs.length === 0 ? (
        <div className="card" style={{ color: "var(--text-muted)" }}>
          No active jobs match your filters.
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          {jobs.map((job) => (
            <Link
              key={job.id}
              href={`/jobs/${job.id}`}
              className="card"
              style={{ textDecoration: "none", color: "inherit", display: "block" }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", alignItems: "flex-start" }}>
                <div>
                  <h2 style={{ fontSize: "1.05rem", fontWeight: 600 }}>{job.title}</h2>
                  <p style={{ color: "var(--text-muted)", fontSize: "0.875rem", marginTop: "0.2rem", display: "flex", alignItems: "center", gap: "0.4rem" }}>
                    <span>{job.company_name}</span>
                    <span>·</span>
                    <MapPin size={13} />
                    <span>{job.location_raw || "Remote"}</span>
                  </p>
                </div>
                <div style={{ textAlign: "right", flexShrink: 0 }}>
                  <span className={`badge ${job.fit_score >= 70 ? "badge-green" : ""}`}>
                    Fit {job.fit_score}
                  </span>
                  <div style={{ color: "var(--text-muted)", fontSize: "0.75rem", marginTop: "0.3rem" }}>
                    {job.source_slug}
                  </div>
                </div>
              </div>

              <div style={{ display: "flex", gap: "0.45rem", marginTop: "0.75rem", flexWrap: "wrap" }}>
                <span className="badge">{job.remote_type}</span>
                <span
                  className={`badge ${job.nigeria_eligibility === "yes" ? "badge-green" : job.nigeria_eligibility === "no" ? "badge-red" : ""}`}
                  title={job.eligibility_evidence || undefined}
                >
                  NG: {job.nigeria_eligibility}
                </span>
                <span className="badge">
                  {job.salary_min
                    ? `${job.salary_currency || "USD"} ${job.salary_min.toLocaleString()}${job.salary_max && job.salary_max !== job.salary_min ? `–${job.salary_max.toLocaleString()}` : ""}/${job.salary_period || "yr"}`
                    : "Salary not disclosed"}
                </span>
                {job.verification_state === "verified" && (
                  <span className="badge badge-green">
                    <CheckCircle2 size={12} /> Verified
                  </span>
                )}
                {job.scam_score >= 30 && (
                  <span className="badge badge-amber">
                    <AlertTriangle size={12} /> Caution ({job.scam_score})
                  </span>
                )}
                {(job.tech_stack || []).slice(0, 4).map((tech) => (
                  <span key={tech} className="badge">
                    {tech}
                  </span>
                ))}
              </div>
            </Link>
          ))}
          {nextCursor && (
            <button
              type="button"
              onClick={loadMore}
              disabled={loadingMore}
              className="btn btn-secondary"
              style={{ alignSelf: "center", marginTop: "0.5rem" }}
            >
              {loadingMore ? "Loading..." : "Load more jobs"}
            </button>
          )}
        </div>
      )}
    </AppShell>
  );
}
