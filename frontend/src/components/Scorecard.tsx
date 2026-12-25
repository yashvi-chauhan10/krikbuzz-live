"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Innings = { innings: number; total: number; wickets: number; extras: number;
  batting: { name: string; runs: number; balls: number; fours: number; sixes: number; outTo: string | null }[];
  bowling: { name: string; overs: string; runs: number; wickets: number }[] };
type Result = { innings: number; over: number; pick: string; points: number; actual: number } | null;

export default function Scorecard({ matchId }: { matchId: string }) {
  const [innings, setInnings] = useState<Innings[]>([]);
  const [result, setResult] = useState<Result>(null);
  const [tab, setTab] = useState<"batting" | "bowling">("batting");

  useEffect(() => {
    const load = () => {
      api<{ innings: Innings[] }>(`/matches/${matchId}/scorecard`).then((d) => setInnings(d.innings)).catch(() => {});
      api<{ result: Result }>(`/matches/${matchId}/my-result`).then((d) => setResult(d.result)).catch(() => {});
    };
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [matchId]);

  return (
    <>
      {result && (
        <section key={`${result.innings}-${result.over}`} className="glass bubble" role="status"
          style={{ background: result.points === 10 ? "#c9efd1" : result.points ? "#fff0bd" : "#e4f6ff" }}>
          <h2>🎯 Your last result</h2>
          <p>Innings {result.innings}, over {result.over}: you picked <b>{result.pick}</b>, actual score <b>{result.actual}</b>.</p>
          <p><b>{result.points === 10 ? "Correct! +10 points" : result.points ? "So close! +3 points" : "Missed it. 0 points"}</b></p>
        </section>
      )}
      <section className="glass" style={{ overflowX: "auto" }}>
        <h2>📋 Scorecard</h2>
        <div><button aria-pressed={tab === "batting"} onClick={() => setTab("batting")}>Batting</button> <button aria-pressed={tab === "bowling"} onClick={() => setTab("bowling")}>Bowling</button></div>
        {innings.length === 0 && <p>No balls yet.</p>}
        {innings.map((i) => (
          <table key={i.innings} style={{ width: "100%", textAlign: "left", marginTop: 12 }}>
            <caption><b>Innings {i.innings}: {i.total}/{i.wickets}</b> (extras {i.extras})</caption>
            <thead><tr>{(tab === "batting" ? ["Batter", "R", "B", "4s", "6s"] : ["Bowler", "O", "R", "W"]).map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
            <tbody>
              {tab === "batting"
                ? i.batting.map((b) => <tr key={b.name}><td>{b.name} <small>{b.outTo ? `out, b ${b.outTo}` : "not out"}</small></td><td>{b.runs}</td><td>{b.balls}</td><td>{b.fours}</td><td>{b.sixes}</td></tr>)
                : i.bowling.map((b) => <tr key={b.name}><td>{b.name}</td><td>{b.overs}</td><td>{b.runs}</td><td>{b.wickets}</td></tr>)}
            </tbody>
          </table>
        ))}
      </section>
    </>
  );
}
