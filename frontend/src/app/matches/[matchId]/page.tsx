"use client";
import { FormEvent, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import Extras from "@/components/Extras";
import Pitch from "@/components/Pitch";
import Scorecard from "@/components/Scorecard";
import { useAuth } from "@/hooks/useAuth";
import { Ball, useMatchSocket } from "@/hooks/useMatchSocket";
import { api } from "@/lib/api";

const BUCKETS = ["0-5", "6-10", "11+"];
const QUESTIONS = ["What is the score?", "Who is the top scorer?", "Who is the top wicket taker?", "What is the target?"];
const mark = (b: Ball) => b.isWicket ? "W" : String(b.runs);
const tone = (b: Ball) => b.isWicket ? "out" : b.runs >= 6 ? "six" : b.runs >= 4 ? "four" : b.runs ? "run" : "dot";

export default function Match() {
  const { matchId } = useParams<{ matchId: string }>();
  const { user, error, logout } = useAuth();
  const { balls, chat, status } = useMatchSocket(matchId);
  const [teams, setTeams] = useState<string[]>([]);
  const [board, setBoard] = useState<{ name: string; points: number }[]>([]);
  const [pick, setPick] = useState("");
  const [note, setNote] = useState("");
  const [talk, setTalk] = useState<{ q: string; a: string }[]>([]);
  const [asking, setAsking] = useState("");
  const chatBox = useRef<HTMLUListElement>(null);
  const latest = balls[0], score = latest?.score, next = latest?.next;
  const overKey = next ? `${next.innings}-${next.over}` : "";

  useEffect(() => { api<{ teams: string[] }[]>("/matches").then(([m]) => setTeams(m.teams)).catch(() => {}); }, []);
  useEffect(() => {
    const load = () => api<{ leaderboard: typeof board }>(`/matches/${matchId}/leaderboard`).then((d) => setBoard(d.leaderboard)).catch(() => {});
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, [matchId]);
  useEffect(() => { const el = chatBox.current; if (el) el.scrollTop = el.scrollHeight; }, [chat, user]);

  const post = <T,>(action: string, body: unknown) => {
    setNote("");
    return api<T>(`/matches/${matchId}/${action}`, body).catch((e: Error) => { setNote(e.message); return null; });
  };
  async function predict(bucket: string) {
    if (await post("predictions", { ...next, bucket })) { setPick(`${overKey}:${bucket}`); setNote(`Locked in: ${bucket} runs`); }
  }
  async function say(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    if (await post("chat", { text: new FormData(form).get("text") })) form.reset();
  }
  function remove(m: { id: number; name: string; text: string }) {
    if (!confirm(`Delete this message for everyone?\n\n${m.name}: ${m.text}`)) return;
    api(`/matches/${matchId}/chat/${m.id}`, undefined, "DELETE").catch((e: Error) => alert(e.message));
  }
  async function ask(question: string) {
    if (!question.trim() || asking) return;
    setAsking(question);
    const d = await post<{ answer: string }>("ask", { question });
    if (d) setTalk((t) => [...t, { q: question, a: d.answer }].slice(-5));
    setAsking("");
  }
  function voice() {
    const w = window as any, Speech = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!Speech) return setNote("Voice isn't supported in this browser");
    const mic = new Speech();
    mic.lang = "en-IN";
    mic.onresult = (e: any) => ask(e.results[0][0].transcript);
    mic.onerror = () => setNote("Couldn't hear you. Check microphone permission");
    mic.start();
  }
  if (!user) return <main className="glass loading" role="status">{error || "Loading the stadium…"}</main>;

  const overs: Ball[][] = [];
  for (const b of balls) {
    const group = overs.at(-1);
    if (group && group[0].over === b.over && group[0].innings === b.innings) group.push(b);
    else overs.push([b]);
  }
  const [whole, part] = (score?.overs ?? "0.0").split(".").map(Number);
  const left = 120 - whole * 6 - part;
  const need = score && "target" in score && score.target ? Number(score.target) - score.runs : 0;
  const batting = teams[(latest?.innings ?? 1) - 1] ?? "Demo match";

  return (
    <div className="app">
      <nav className="glass">
        <span className="logo"><img src="/icon.svg" alt="" />Krikbuzz <em className="pixel">LIVE</em></span>
        <span className="links"><a href="#live">Match</a><a href="#predict">Predict</a><a href="#fans">Fans</a></span>
        <span>{user.name} <button onClick={logout}>Log out</button></span>
      </nav>
      <div className="mini glass"><strong>{batting}</strong><span className="num">{score ? `${score.runs}/${score.wickets} (${score.overs})` : "–"}</span></div>
      {status !== "Live" && <p className="banner" role="alert">Reconnecting… the score shown may be out of date. Missed balls will catch up.</p>}

      <section id="live" className="hero glass">
        <div>
          <p className="pixel live">● SIMULATED LIVE DEMO</p>
          <p>{teams.join(" vs ")}</p>
          <h1>{batting}</h1>
          <p className="num big" key={latest?.seq} aria-live="polite">{score ? `${score.runs}/${score.wickets}` : "–"}</p>
          <p>{score ? `${score.overs} overs · Run rate ${score.runRate}` : "A new ball is coming…"}</p>
          {need > 0 && left > 0 && <p><b>Need {need} from {left} balls</b> · Required rate {(need * 6 / left).toFixed(2)}</p>}
          <progress max={120} value={120 - left} aria-label="Innings progress" />
        </div>
        <Pitch ball={latest} />
      </section>

      <div className="two">
        <section className="glass">
          <h2>🏏 Ball by ball</h2>
          <ul className="scroll">
            {!latest && <li>A new ball is coming…</li>}
            {balls.map((b) => <li key={b.seq} className="ballrow"><span className={`dotball ${tone(b)}`}>{mark(b)}</span><span><b>{b.over - 1}.{b.ball}</b> {b.commentary}</span></li>)}
          </ul>
        </section>
        <div>
          <section id="predict" className="glass">
            <h2>🎯 Predict the next over</h2>
            <p>Can you read the game? Over {next?.over ?? "…"} locks when its first ball is bowled.</p>
            <div className="picks">{BUCKETS.map((b) => <button key={b} disabled={!next} aria-pressed={pick === `${overKey}:${b}`} onClick={() => predict(b)}>{b}<small> runs</small></button>)}</div>
            <p role="status">{note}</p>
          </section>
          <section className="glass">
            <h2>⏱ Recent overs</h2>
            {overs.slice(0, 3).map((o) => (
              <p key={o[0].seq}>Over {o[0].over} {[...o].reverse().map((b) => <span key={b.seq} className={`dotball ${tone(b)}`}>{mark(b)}</span>)} = {o.reduce((n, b) => n + b.runs, 0)}</p>
            ))}
          </section>
        </div>
      </div>

      <Extras matchId={matchId} latest={latest} />
      <Scorecard matchId={matchId} />

      <div id="fans" className="three">
        <section className="glass panel">
          <h2>🏆 Top fans</h2>
          <ol className="scroll">
            {board.length === 0 && <li>No points yet. Make the first prediction!</li>}
            {board.map((r, i) => <li key={i} className={r.name === user.name ? "me" : ""}><span>{["🥇", "🥈", "🥉"][i] ?? i + 1} {r.name}</span><b className="num">{r.points}</b></li>)}
          </ol>
        </section>
        <section className="glass panel">
          <h2>💬 The fan zone</h2>
          <ul className="scroll" ref={chatBox} aria-live="polite">
            {chat.length === 0 && <li>The stands are quiet. Say something!</li>}
            {chat.map((m) => <li key={m.id} className="bubble">{user.role === "admin" && <button className="chip delete" aria-label={`Delete message from ${m.name}: ${m.text}`} onClick={() => remove(m)}>Delete</button>}<b>{m.name}</b><br />{m.text}</li>)}
          </ul>
          <div>{["🔥", "👏", "🏏", "😱"].map((x) => <button key={x} type="button" aria-label={`Send ${x}`} onClick={() => post("chat", { text: x })}>{x}</button>)}</div>
          <form onSubmit={say}><input name="text" aria-label="Chat message" placeholder="Cheer (300 max)" required maxLength={300} /><button>Send</button></form>
        </section>
        <section className="glass panel">
          <h2>🤖 Ask the match</h2>
          <div className="scroll" aria-live="polite">
            <p>Your cricket companion. I answer from this match’s data.</p>
            {talk.map((t, i) => <div key={i}><p className="bubble you">{t.q}</p><p className="bubble">{t.a}</p></div>)}
            {asking && <p className="bubble loading">Checking the scorebook…</p>}
          </div>
          <div>{QUESTIONS.map((q) => <button key={q} className="chip" onClick={() => ask(q)}>{q}</button>)}</div>
          <form onSubmit={(e) => { e.preventDefault(); const f = e.currentTarget; ask(String(new FormData(f).get("q"))); f.reset(); }}><input name="q" aria-label="Your question" placeholder="Ask about this match" required maxLength={300} /><button type="button" aria-label="Ask by voice" onClick={voice}>🎤</button><button>Ask</button></form>
        </section>
      </div>
      <p className="pixel tag">FEEL EVERY BALL. LIVE EVERY MOMENT.</p>
    </div>
  );
}
