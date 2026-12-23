"use client";
import { FormEvent, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, setToken, User } from "@/lib/api";

export default function AuthForm({ mode }: { mode: "login" | "signup" }) {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const signup = mode === "signup";
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      const d = await api<{ token: string; user: User }>(`/auth/${mode}`, Object.fromEntries(new FormData(e.currentTarget)));
      setToken(d.token);
      router.replace(d.user.role === "admin" ? "/admin" : "/matches/demo");
    } catch (x) { setError((x as Error).message); setBusy(false); }
  }
  return (
    <main className="auth">
      <h1>Krikbuzz Live</h1>
      <h2>{signup ? "Create your account" : "Log in"}</h2>
      <form onSubmit={submit}>
        {signup && <label>Name<input name="name" required maxLength={50} autoComplete="name" /></label>}
        <label>Email<input name="email" type="email" required autoComplete="email" /></label>
        <label>Password<input name="password" type="password" required minLength={signup ? 8 : 1} autoComplete={signup ? "new-password" : "current-password"} /></label>
        <p role="alert">{error}</p>
        <button disabled={busy}>{busy ? "Please wait…" : signup ? "Sign up" : "Log in"}</button>
      </form>
      <Link href={signup ? "/login" : "/signup"}>{signup ? "I already have an account" : "Create an account"}</Link>
    </main>
  );
}
