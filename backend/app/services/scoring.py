class Innings:
    """Score and strike for one innings, built up ball by ball."""
    def __init__(self):
        self.runs = self.wickets = self.legal = 0
        self.striker, self.other, self.incoming = 0, 1, 2

    def apply(self, b):
        self.runs += b.runs + (1 if b.extra_type else 0)
        if b.runs % 2:
            self.striker, self.other = self.other, self.striker
        if b.is_wicket:
            self.wickets += 1
            self.striker, self.incoming = self.incoming, self.incoming + 1
        if not b.extra_type:
            self.legal += 1
            if self.legal % 6 == 0:
                self.striker, self.other = self.other, self.striker

    def done(self, target=None):
        return self.wickets >= 10 or self.legal >= 120 or bool(target and self.runs >= target)

    def score(self, target=None):
        return {"runs": self.runs, "wickets": self.wickets, "overs": f"{self.legal // 6}.{self.legal % 6}",
                "runRate": round(self.runs * 6 / self.legal, 2) if self.legal else 0, "target": target}

def messages(balls):
    """Turn saved balls (ordered, starting at the beginning of a cycle) into feed messages."""
    innings, out = {}, []
    for b in balls:
        state = innings.setdefault((b.cycle, b.innings), Innings())
        state.apply(b)
        target = innings[(b.cycle, 1)].runs + 1 if b.innings == 2 else None
        nxt = {"innings": b.innings, "over": b.over + 1}
        if state.done(target):
            nxt = {"innings": 2 if b.innings == 1 else 1, "over": 1}
        out.append({"type": "ball", "seq": b.seq, "innings": b.innings, "over": b.over, "ball": b.ball,
                    "batter": b.batter, "bowler": b.bowler, "runs": b.runs + (1 if b.extra_type else 0),
                    "extraType": b.extra_type, "isWicket": b.is_wicket, "commentary": b.commentary,
                    "score": state.score(target), "next": nxt})
    return out
