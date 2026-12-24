import type { Ball } from "@/hooks/useMatchSocket";

const Stumps = ({ x }: { x: number }) => (
  <g fill="#fff4d6" stroke="#19354a" strokeWidth=".5">{[0, 4, 8].map((d) => <rect key={d} x={x + d} y="38" width="2" height="16" />)}</g>
);
const Person = ({ x, y, shirt }: { x: number; y: number; shirt: string }) => (
  <g transform={`translate(${x} ${y})`}><rect x="1" width="4" height="4" fill="#f2b48a" /><rect y="4" width="6" height="6" fill={shirt} /><path d="M0 10h2v4H0zM4 10h2v4H4z" fill="#19354a" /></g>
);

export default function Pitch({ ball }: { ball?: Ball }) {
  const kind = !ball ? "idle" : ball.isWicket ? "wicket" : ball.runs >= 6 ? "six" : ball.runs >= 4 ? "four" : ball.runs ? "run" : "dot";
  const overDone = ball?.score?.overs.endsWith(".0") && !ball.score.overs.startsWith("0.");
  const shout = kind === "wicket" ? "WICKET!" : kind === "six" ? "SIX! +6" : kind === "four" ? "FOUR! +4" : overDone ? "OVER UP ★" : "";
  return (
    <figure className={`pitch ${kind}`} key={ball?.seq ?? 0}>
      <svg viewBox="0 0 200 100" shapeRendering="crispEdges" role="img" aria-label={shout || "Cricket pitch"}>
        <rect width="200" height="100" rx="40" fill="#65c97b" />
        <rect x="6" y="6" width="188" height="88" rx="36" fill="none" stroke="#fff" strokeWidth="2" strokeDasharray="4 4" />
        <rect x="40" y="36" width="120" height="30" fill="#c99a6b" />
        <path d="M56 36v30M144 36v30" stroke="#fff" />
        <Stumps x={43} /><g className="stumps"><Stumps x={147} /></g>
        <Person x={137} y={39} shirt="#ffd85c" /><path className="bat" d="M136 45l-7 9 3 2 6-9z" fill="#ff8a5c" stroke="#19354a" />
        <Person x={58} y={40} shirt="#8ed8f8" />
        {[[30, 18], [100, 12], [170, 22], [24, 72], [96, 78], [172, 70]].map(([x, y]) => <Person key={x + y} x={x} y={y} shirt="#8ed8f8" />)}
        <rect className="ball" x="66" y="47" width="5" height="5" fill="#d33" stroke="#fff" />
      </svg>
      <figcaption className="pixel" role="status">{shout}</figcaption>
    </figure>
  );
}
