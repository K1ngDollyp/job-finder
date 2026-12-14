"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Download, X } from "lucide-react";
import { AppShell } from "@/components/AppShell";

interface AppItem {
  id: string;
  job_id: string | null;
  company_name: string;
  title: string;
  url: string | null;
  status: string;
  applied_at: string | null;
  follow_up_at: string | null;
  notes: string | null;
  job_is_closed: boolean;
}

const STATUSES = [
  "saved",
  "applied",
  "screening",
  "interview",
  "offer",
  "rejected",
  "withdrawn",
  "ghosted",
];

export default function TrackerPage() {
  const router = useRouter();
  const [apps, setApps] = useState<AppItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<AppItem | null>(null);
  const [notesDraft, setNotesDraft] = useState("");
  const [events, setEvents] = useState<{ id: string; event_type: string; at: string }[]>([]);

  const load = async () => {
    const res = await fetch("/api/applications", { credentials: "include" });
    if (res.status === 401) {
      router.replace("/login");
      return;
    }
    if (res.ok) setApps(await res.json());
    setLoading(false);
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const updateStatus = async (id: string, status: string) => {
    await fetch(`/api/applications/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ status }),
    });
    await load();
  };

  const openDrawer = async (a: AppItem) => {
    setSelected(a);
    setNotesDraft(a.notes || "");
    const res = await fetch(`/api/applications/${a.id}/events`, { credentials: "include" });
    if (res.ok) setEvents(await res.json());
  };

  const saveNotes = async () => {
    if (!selected) return;
    await fetch(`/api/applications/${selected.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ notes: notesDraft }),
    });
    await load();
    setSelected(null);
  };

  return (
    <AppShell>
      <div className="page-header">
        <h1 className="page-title">Application Tracker</h1>
        <a href="/api/applications/export" className="btn btn-secondary">
          <Download size={15} /> Export CSV
        </a>
      </div>

      {loading ? (
        <p style={{ color: "var(--text-muted)" }}>Loading tracker...</p>
      ) : (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(185px, 1fr))",
            gap: "0.85rem",
          }}
        >
          {STATUSES.map((col) => (
            <section
              key={col}
              className="card"
              style={{ padding: "0.85rem", minHeight: "320px" }}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                const appId = e.dataTransfer.getData("text/plain");
                if (appId) updateStatus(appId, col);
              }}
            >
              <h2
                style={{
                  fontSize: "0.8rem",
                  textTransform: "uppercase",
                  letterSpacing: "0.05em",
                  marginBottom: "0.75rem",
                  color: "var(--text-muted)",
                }}
              >
                {col} ({apps.filter((a) => a.status === col).length})
              </h2>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
                {apps
                  .filter((a) => a.status === col)
                  .map((a) => (
                    <div
                      key={a.id}
                      draggable
                      onDragStart={(e) => e.dataTransfer.setData("text/plain", a.id)}
                      onClick={() => openDrawer(a)}
                      style={{
                        background: "var(--bg)",
                        border: "1px solid var(--border)",
                        padding: "0.7rem",
                        borderRadius: "8px",
                        fontSize: "0.85rem",
                        cursor: "grab",
                      }}
                    >
                      <div style={{ fontWeight: 600 }}>{a.title}</div>
                      <div style={{ color: "var(--text-muted)", marginBottom: "0.35rem" }}>
                        {a.company_name}
                      </div>
                      {a.job_id && (
                        <Link
                          href={`/jobs/${a.job_id}`}
                          onClick={(e) => e.stopPropagation()}
                          style={{ color: "#60a5fa", fontSize: "0.75rem", textDecoration: "none" }}
                        >
                          View job →
                        </Link>
                      )}
                      {a.applied_at && (
                        <div style={{ color: "var(--text-muted)", fontSize: "0.75rem", marginTop: "0.25rem" }}>
                          Applied: {new Date(a.applied_at).toLocaleDateString()}
                        </div>
                      )}
                      {a.job_is_closed && (
                        <span className="badge badge-red" style={{ marginTop: "0.35rem" }}>
                          Closed
                        </span>
                      )}
                      <select
                        className="select"
                        value={a.status}
                        onClick={(e) => e.stopPropagation()}
                        onChange={(e) => updateStatus(a.id, e.target.value)}
                        style={{ width: "100%", padding: "0.3rem 0.45rem", fontSize: "0.8rem", marginTop: "0.45rem" }}
                      >
                        {STATUSES.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                    </div>
                  ))}
              </div>
            </section>
          ))}
        </div>
      )}

      {selected && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.6)",
            display: "flex",
            justifyContent: "flex-end",
            zIndex: 50,
          }}
          onClick={() => setSelected(null)}
        >
          <div
            className="card"
            style={{ width: "100%", maxWidth: "400px", height: "100%", borderRadius: 0, overflowY: "auto" }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
              <h2 style={{ fontSize: "1.1rem", fontWeight: 700 }}>{selected.title}</h2>
              <button onClick={() => setSelected(null)} className="btn btn-secondary" style={{ padding: "0.3rem" }}>
                <X size={16} />
              </button>
            </div>
            <p style={{ color: "var(--text-muted)", marginBottom: "1rem" }}>{selected.company_name}</p>
            <label style={{ display: "flex", flexDirection: "column", gap: "0.35rem", fontSize: "0.85rem", marginBottom: "1rem" }}>
              <span>Notes</span>
              <textarea
                className="input"
                rows={4}
                value={notesDraft}
                onChange={(e) => setNotesDraft(e.target.value)}
              />
            </label>
            <button onClick={saveNotes} className="btn btn-primary" style={{ marginBottom: "1.25rem" }}>
              Save Notes
            </button>
            <h3 style={{ fontSize: "0.9rem", fontWeight: 600, marginBottom: "0.5rem" }}>Timeline</h3>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem", fontSize: "0.8rem", color: "var(--text-muted)" }}>
              {events.map((ev) => (
                <div key={ev.id}>
                  {ev.event_type} · {new Date(ev.at).toLocaleString()}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
