"""Adds the demo teams, players and match. Safe to run more than once."""
from app.db.session import SessionLocal
from app.models.match import Match, Player, Team

DEMO = [
    ("Sabarmati Kings", "SBK", "Aarav Vivaan Aditya Ishaan Kabir Reyansh Arjun Dhruv Krish Neel Yash"),
    ("Coastal Chargers", "CCH", "Rohan Kunal Farhan Manav Sahil Tejas Varun Nikhil Imran Pranav Harsh"),
]

def seed():
    with SessionLocal() as db:
        if db.get(Match, "demo"):
            return
        ids = []
        for name, short, players in DEMO:
            team = Team(name=name, short_name=short)
            db.add(team)
            db.flush()
            db.add_all(Player(team_id=team.id, name=p, batting_order=i) for i, p in enumerate(players.split(), 1))
            ids.append(team.id)
        db.add(Match(id="demo", team1_id=ids[0], team2_id=ids[1], status="live"))
        db.commit()

if __name__ == "__main__":
    seed()
    print("Demo match is ready")
