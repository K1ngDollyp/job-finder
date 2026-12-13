"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

export default function DashboardPage() {
  const router = useRouter();
  const [status, setStatus] = useState<"loading" | "waking" | "ready">("loading");
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function checkAuth() {
      try {
        const res = await fetch("/api/auth/me", { credentials: "include" });
        if (res.status === 401) {
          router.replace("/login");
          return;
        }
        if (!res.ok) {
          if (!cancelled) setStatus("waking");
          return;
        }
        const data = await res.json();
        if (!cancelled) {
          setEmail(data.email);
          setStatus("ready");
        }
      } catch {
        if (!cancelled) setStatus("waking");
      }
    }
    checkAuth();
    return () => {
      cancelled = true;
    };
  }, [router]);

  async function handleLogout() {
    await fetch("/api/auth/logout", { method: "POST", credentials: "include" });
    router.replace("/login");
  }

  if (status === "loading") {
    return <main style={{ padding: "2rem" }}>Loading...</main>;
  }

  if (status === "waking") {
    return (
      <main style={{ padding: "2rem" }}>
        <h1>Waking server...</h1>
        <p>The API is starting up. Please refresh in a moment.</p>
      </main>
    );
  }

  return (
    <main style={{ padding: "2rem", maxWidth: "800px", margin: "0 auto" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h1>Remote Job Aggregator</h1>
        <button
          onClick={handleLogout}
          style={{
            padding: "0.5rem 1rem",
            background: "#334155",
            color: "#fff",
            border: "none",
            borderRadius: "6px",
            cursor: "pointer",
          }}
        >
          Logout
        </button>
      </header>
      <p style={{ marginTop: "1rem", color: "#94a3b8" }}>Signed in as {email}</p>
      <div style={{ marginTop: "1.5rem" }}>
        <a href="/jobs" style={{ color: "#60a5fa", textDecoration: "none", fontWeight: 600 }}>
          Browse Remote Jobs →
        </a>
      </div>
    </main>
  );
}
