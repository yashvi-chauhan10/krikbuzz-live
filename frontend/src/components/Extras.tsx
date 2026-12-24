"use client";
import { useEffect, useState } from "react";
import type { Ball } from "@/hooks/useMatchSocket";
import { api } from "@/lib/api";

type Votes = { total: number; percent: Record<string, number>; model: { bucket: string; pace: number } | null };
type Summary = { title: string; headline: string | null; highlights: string[] } | null;

export default function Extras({ matchId, latest }: { matchId: string; latest?: Ball }) {
  const [tab, setTab] = useState<"fans" | "model">("fans");
  const [votes, setVotes] = useState<Votes>();
  const [summary, setSummary] = useState<Summary>(null);
  const [alerts, setAlerts] = useState(false);
  const inningsOver = latest?.next && latest.next.innings !== latest.innings ? latest.seq : 0;

  useEffect(() => {
    const load = () => api<Votes>(`/matches/${matchId}/votes`).then(setVotes).catch(() => {});
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [matchId]);
  useEffect(() => { api<{ summary: Summary }>(`/matches/${matchId}/summary`).then((d) => setSummary(d.summary)).catch(() => {}); }, [matchId, inningsOver]);
  useEffect(() => { navigator.serviceWorker?.register("/sw.js"); }, []);
  useEffect(() => {
    if (!latest) return;
    try { localStorage.setItem("lastScore", JSON.stringify({ ...latest.score, at: Date.now() })); } catch {}
    if (alerts && latest.isWicket) {
      try { new Notification("Wicket!", { body: latest.commentary }); } catch {}
    }
  }, [latest?.seq]);

  return (
    <div className="two">
      <section className="glass">
        <h2>📊 Next over</h2>
        <div><button aria-pressed={tab === "fans"} onClick={() => setTab("fans")}>Fan picks</button> <button aria-pressed={tab === "model"} onClick={() => setTab("model")}>Computer pick</button></div>
        {tab === "fans" ? (
          <>{Object.entries(votes?.percent ?? {}).map(([bucket, pc]) => <label key={bucket}>{bucket} runs: {pc}%<progress max={100} value={pc} /></label>)}<p>{votes?.total ?? 0} votes</p></>
        ) : <p>{votes?.model ? `${votes.model.bucket} runs, based on a recent pace of ${votes.model.pace} an over. An estimate, not a promise.` : "Waiting for balls."}</p>}
      </section>
      <section className="glass">
        <h2>📝 Innings summary</h2>
        {summary ? <><p><b>{summary.title}</b></p>{summary.headline && <p>{summary.headline}</p>}<ul>{summary.highlights.map((h) => <li key={h}>{h}</li>)}</ul></> : <p>Appears when an innings ends.</p>}
        <button aria-pressed={alerts} onClick={async () => setAlerts(!alerts && "Notification" in window && (await Notification.requestPermission()) === "granted")}>🔔 Wicket alerts {alerts ? "on" : "off"}</button>
      </section>
    </div>
  );
}
