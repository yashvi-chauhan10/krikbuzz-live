"use client";
import { FormEvent, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { useMatchSocket } from "@/hooks/useMatchSocket";
import { api, ApiError } from "@/lib/api";

export default function Match() {
  const { matchId } = useParams<{ matchId: string }>();
  const { user, error, logout } = useAuth();
  const { balls, chat, status } = useMatchSocket(matchId);
  const [note, setNote] = useState("");
  const [answer, setAnswer] = useState("");
  const [board, setBoard] = useState<{ name: string; points: number }[]>([]);
  const score = balls[0]?.score, next = balls[0]?.next;

  useEffect(() => {
    const load = () => api<{ leaderboard: typeof board }>(`/matches/${matchId}/leaderboard`).then((d) => setBoard(d.leaderboard)).catch(() => {});
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, [matchId]);

  async function send<T>(action: string, body: unknown) {
    setNote("");
    try { return await api<T>(`/matches/${matchId}/${action}`, body); }
    catch (e) { setNote((e as ApiError).status === 404 ? "This feature isn't available yet." : (e as Error).message); }
  }
  async function submit(e: FormEvent<HTMLFormElement>, action: "chat" | "ask") {
    e.preventDefault();
    const form = e.currentTarget, text = String(new FormData(form).get("text"));
    const d = await send<{ answer: string }>(action, action === "ask" ? { question: text } : { text });
    if (d) { form.reset(); if (action === "ask") setAnswer(d.answer); }
  }
  if (!user) return <p role="status">{error || "Loading…"}</p>;
  return (
    <main>
      <p>{user.name} <button onClick={logout}>Log out</button></p>
      <section className="score" aria-live="polite">
        <strong>{score ? `${score.runs}/${score.wickets}` : "–"}</strong>
        {score ? `${score.overs} overs · run rate ${score.runRate}` : "Waiting for the match"}
        <div role="status">{status}</div>
      </section>
      <p role="alert">{note}</p>
      <h2>Predict over {next?.over ?? "…"}</h2>
      {["0-5", "6-10", "11+"].map((bucket) => (
        <button key={bucket} disabled={!next} onClick={async () => { if (await send("predictions", { ...next, bucket })) setNote(`Saved ${bucket}`); }}>{bucket}</button>
      ))}
      <h2>Ball by ball</h2>
      <ul>{balls.length === 0 && <li>No balls yet.</li>}
        {balls.map((b) => <li key={b.seq}>{b.over - 1}.{b.ball}: {b.isWicket ? "Wicket" : `${b.runs} run(s)`} {b.commentary}</li>)}</ul>
      <h2>Leaderboard</h2>
      <ul>{board.length === 0 && <li>No points yet.</li>}{board.map((r, i) => <li key={i}>{i + 1}. {r.name}: {r.points}</li>)}</ul>
      <h2>Fan chat</h2>
      <ul aria-live="polite">{chat.length === 0 && <li>No messages yet.</li>}{chat.map((m, i) => <li key={i}>{m.name}: {m.text}</li>)}</ul>
      <form onSubmit={(e) => submit(e, "chat")}><input name="text" aria-label="Chat message" required maxLength={300} /> <button>Send</button></form>
      <h2>Ask the match</h2>
      <form onSubmit={(e) => submit(e, "ask")}><input name="text" aria-label="Your question" required maxLength={300} /> <button>Ask</button></form>
      <p aria-live="polite">{answer}</p>
    </main>
  );
}
