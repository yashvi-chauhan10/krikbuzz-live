"use client";
import { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";

export default function Admin() {
  const { user, error, logout } = useAuth();
  const [note, setNote] = useState("");
  if (!user) return <p role="status">{error || "Loading…"}</p>;
  if (user.role !== "admin") return <p>Admins only. <Link href="/matches/demo">Go to the match</Link></p>;
  return (
    <main>
      <h1>Admin</h1>
      <button onClick={() => api("/matches/demo/simulate", {}).then(() => setNote("Ball bowled")).catch((e) => setNote(e.message))}>Bowl one ball</button>{" "}
      <button onClick={logout}>Log out</button>
      <p role="status">{note}</p>
      <Link href="/matches/demo">Open the match</Link>
    </main>
  );
}
