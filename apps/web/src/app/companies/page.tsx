"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";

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

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Companies Watchlist</h1>
        <span className="badge">{companies.length} companies</span>
      </div>

      <form
        onSubmit={handleAdd}
        className="card"
        style={{ marginBottom: "1.25rem", display: "flex", flexDirection: "column", gap: "0.75rem" }}
      >
        <input
          className="input"
          placeholder="Company name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
        />
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <input
            className="input"
            placeholder="ATS board URL (e.g. https://boards.greenhouse.io/stripe)"
            value={boardUrl}
            onChange={(e) => setBoardUrl(e.target.value)}
            style={{ flex: 1 }}
          />
          <button type="button" onClick={handleDiscover} className="btn btn-secondary">
            Discover ATS
          </button>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <input
            className="input"
            placeholder="ATS type (greenhouse, lever, ashby...)"
            value={atsType}
            onChange={(e) => setAtsType(e.target.value)}
            style={{ flex: 1 }}
          />
          <input
            className="input"
            placeholder="ATS token"
            value={atsToken}
            onChange={(e) => setAtsToken(e.target.value)}
            style={{ flex: 1 }}
          />
        </div>
        <button type="submit" className="btn btn-primary" style={{ alignSelf: "flex-start" }}>
          Add / Update Company
        </button>
      </form>

      {loading ? (
        <p style={{ color: "var(--text-muted)" }}>Loading companies...</p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
          {companies.map((c) => (
            <div
              key={c.id}
              className="card"
              style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.85rem 1rem" }}
            >
              <div>
                <strong>{c.name}</strong>
                {c.ats_type && (
                  <span style={{ marginLeft: "0.5rem", color: "var(--text-muted)", fontSize: "0.85rem" }}>
                    ({c.ats_type}: {c.ats_token})
                  </span>
                )}
              </div>
              <button
                onClick={() => toggleBlock(c)}
                className={`btn ${c.is_blocked ? "btn-danger" : "btn-secondary"}`}
              >
                {c.is_blocked ? "Blocked (Unblock)" : "Block"}
              </button>
            </div>
          ))}
        </div>
      )}
    </AppShell>
  );
}
