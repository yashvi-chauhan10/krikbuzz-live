def scorecard(balls):
    """Batting and bowling figures for each innings, from balls in order."""
    out = {}
    for b in balls:
        inn = out.setdefault(b.innings, {"innings": b.innings, "total": 0, "wickets": 0, "extras": 0, "batting": {}, "bowling": {}})
        bat = inn["batting"].setdefault(b.batter, {"name": b.batter, "runs": 0, "balls": 0, "fours": 0, "sixes": 0, "outTo": None})
        bowl = inn["bowling"].setdefault(b.bowler, {"name": b.bowler, "legal": 0, "runs": 0, "wickets": 0})
        extra = 1 if b.extra_type else 0
        inn["total"] += b.runs + extra
        inn["extras"] += extra
        bat["runs"] += b.runs
        bat["balls"] += b.extra_type != "wd"  # a no-ball is faced, a wide is not
        bat["fours"] += b.runs == 4
        bat["sixes"] += b.runs == 6
        bowl["runs"] += b.runs + extra
        bowl["legal"] += not b.extra_type
        if b.is_wicket:
            inn["wickets"] += 1
            bowl["wickets"] += 1
            bat["outTo"] = b.bowler
    for inn in out.values():
        inn["batting"] = list(inn["batting"].values())
        inn["bowling"] = [{**w, "overs": f"{w['legal'] // 6}.{w['legal'] % 6}"} for w in inn["bowling"].values()]
    return list(out.values())
