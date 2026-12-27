"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export type Ball = { seq: number; innings: number; over: number; ball: number; runs: number; isWicket: boolean; commentary?: string;
  score?: { runs: number; wickets: number; overs: string; runRate: number }; next?: { innings: number; over: number } };
export type Chat = { id: number; name: string; text: string };

export function useMatchSocket(matchId: string) {
  const [balls, setBalls] = useState<Ball[]>([]);
  const [chat, setChat] = useState<Chat[]>([]);
  const [status, setStatus] = useState("Connecting…");
  useEffect(() => {
    const base = process.env.NEXT_PUBLIC_WS_BASE_URL ?? "ws://localhost:8000/ws";
    let last = 0, delay = 500, stopped = false, ws: WebSocket | undefined, timer: number;
    setBalls([]); setChat([]);
    const merge = (more: Chat[]) => setChat((c) => [...new Map([...c, ...more].map((x) => [x.id, x])).values()].sort((a, b) => a.id - b.id).slice(-100));
    const connect = () => {
      ws = new WebSocket(`${base}?matchId=${encodeURIComponent(matchId)}&since=${last}`);
      ws.onopen = () => {
        delay = 500; setStatus("Live");
        api<{ messages: Chat[] }>(`/matches/${matchId}/chat`).then(({ messages }) => {
          // The server's list is the truth, so messages deleted while we were offline disappear.
          const newest = messages.at(-1)?.id ?? Infinity;
          setChat((c) => [...messages, ...c.filter((x) => x.id > newest)]);
        }).catch(() => {});
      };
      ws.onmessage = (e) => {
        const m = JSON.parse(e.data);
        if (m.type === "ball" && m.seq > last) { last = m.seq; setBalls((b) => [m, ...b].slice(0, 100)); }
        if (m.type === "commentary") setBalls((b) => b.map((x) => x.seq === m.seq ? { ...x, commentary: m.text } : x));
        if (m.type === "chat_message") merge([m]);
        if (m.type === "chat_deleted") setChat((c) => c.filter((x) => x.id !== m.id));
      };
      ws.onclose = () => {
        if (stopped) return;
        setStatus("Live feed unavailable. Reconnecting…");
        timer = window.setTimeout(connect, delay);
        delay = Math.min(delay * 2, 8000);
      };
    };
    // A new visitor starts from recent balls, not the whole history.
    api<{ lastSeq: number }[]>("/matches")
      .then(([m]) => { last = Math.max(0, m.lastSeq - 60); })
      .catch(() => {})
      .finally(() => { if (!stopped) connect(); });
    return () => { stopped = true; clearTimeout(timer); ws?.close(); };
  }, [matchId]);
  return { balls, chat, status };
}
