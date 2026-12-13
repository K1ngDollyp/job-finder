"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

interface CompanyItem {
  id: string;
  name: string;
  ats_type: string | null;
  ats_token: string | null;
  is_blocked: boolean;
}

export default function CompaniesPage() {
  const router = useRouter();
  const [companies, setCompanies] = useState<CompanyItem[]>([]);
  const [name, setName] = useState("");
  const [boardUrl, setBoardUrl] = useState("");
  const [atsType, setAtsType] = useState("");
  const [atsToken, setAtsToken] = useState("");
  const [loading, setLoading] = useState(true);

  const loadCompanies = async () => {
    const res = await fetch("/api/companies", { credentials: "include" });
    if (res.status === 401) {
      router.replace("/login");
      return;
    }
    if (res.ok) setCompanies(await res.json());
    setLoading(false);
  };

  useEffect(() => {
    loadCompanies();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleDiscover = async () => {
    if (!boardUrl) return;
    const res = await fetch("/api/companies/discover", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ url: boardUrl }),
    });
    if (res.ok) {
      const data = await res.json();
      if (data.ats_type) setAtsType(data.ats_type);
      if (data.ats_token) setAtsToken(data.ats_token);
    }
  };

  const handleAdd = async (e: FormEvent) => {
    e.preventDefault();
    const res = await fetch("/api/companies", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        name,
        ats_type: atsType || null,
        ats_token: atsToken || null,
        website: boardUrl || null,
      }),
    });
    if (res.ok) {
      setName("");
      setBoardUrl("");
      setAtsType("");
      setAtsToken("");
      await loadCompanies();
    }
  };

  const toggleBlock = async (c: CompanyItem) => {
    const action = c.is_blocked ? "unblock" : "block";
    await fetch(`/api/companies/${c.id}/${action}`, { method: "POST", credentials: "include" });
    await loadCompanies();
  };

  if (loading) return <main style={{ padding: "2rem" }}>Loading companies...</main>;

  return (
    <main style={{ maxWidth: "900px", margin: "0 auto", padding: "2rem 1rem" }}>
      <header style={{ display: "flex", justifyContent: "space-between", marginBottom: "1.5rem" }}>
        <h1>Companies Watchlist</h1>
        <Link href="/jobs" style={{ color: "#60a5fa", textDecoration: "none" }}>
          Jobs
        </Link>
      </header>

      <form
        onSubmit={handleAdd}
        style={{
          background: "#1e293b",
          padding: "1rem",
          borderRadius: "8px",
          marginBottom: "1.5rem",
          display: "flex",
          flexDirection: "column",
          gap: "0.75rem",
        }}
      >
        <input
          placeholder="Company name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          style={{ padding: "0.5rem", background: "#0f172a", color: "#f8fafc", border: "1px solid #334155", borderRadius: "6px" }}
        />
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <input
            placeholder="ATS board URL (e.g. https://boards.greenhouse.io/stripe)"
            value={boardUrl}
            onChange={(e) => setBoardUrl(e.target.value)}
            style={{ flex: 1, padding: "0.5rem", background: "#0f172a", color: "#f8fafc", border: "1px solid #334155", borderRadius: "6px" }}
          />
          <button
            type="button"
            onClick={handleDiscover}
            style={{ padding: "0.5rem 0.75rem", background: "#334155", color: "#fff", border: "none", borderRadius: "6px", cursor: "pointer" }}
          >
            Discover ATS
          </button>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <input
            placeholder="ATS type (greenhouse, lever, ashby...)"
            value={atsType}
            onChange={(e) => setAtsType(e.target.value)}
            style={{ flex: 1, padding: "0.5rem", background: "#0f172a", color: "#f8fafc", border: "1px solid #334155", borderRadius: "6px" }}
          />
          <input
            placeholder="ATS token"
            value={atsToken}
            onChange={(e) => setAtsToken(e.target.value)}
            style={{ flex: 1, padding: "0.5rem", background: "#0f172a", color: "#f8fafc", border: "1px solid #334155", borderRadius: "6px" }}
          />
        </div>
        <button
          type="submit"
          style={{ padding: "0.5rem 1rem", background: "#3b82f6", color: "#fff", border: "none", borderRadius: "6px", fontWeight: 600, alignSelf: "flex-start", cursor: "pointer" }}
        >
          Add / Update Company
        </button>
      </form>

      <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {companies.map((c) => (
          <div
            key={c.id}
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              padding: "0.75rem 1rem",
              background: "#1e293b",
              borderRadius: "6px",
            }}
          >
            <div>
              <strong>{c.name}</strong>
              {c.ats_type && (
                <span style={{ marginLeft: "0.5rem", color: "#94a3b8", fontSize: "0.85rem" }}>
                  ({c.ats_type}: {c.ats_token})
                </span>
              )}
            </div>
            <button
              onClick={() => toggleBlock(c)}
              style={{
                padding: "0.35rem 0.75rem",
                background: c.is_blocked ? "#7f1d1d" : "#334155",
                color: "#fff",
                border: "none",
                borderRadius: "6px",
                cursor: "pointer",
              }}
            >
              {c.is_blocked ? "Blocked (Unblock)" : "Block"}
            </button>
          </div>
        ))}
      </div>
    </main>
  );
}
