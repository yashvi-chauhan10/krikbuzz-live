import asyncio
from app.db.session import Base, engine
from app.main import app  # noqa: F401  (registers all tables)
from app.seed import seed
from app.services.ai_service import safe_line
from app.services.ask import NO, compute, pick_intent
from app.simulator.engine import bowl

def test_commentary_guard():
    dot = {"runs": 0, "isWicket": False}
    assert safe_line("Tight delivery, no run there.", dot)
    assert not safe_line("Huge six!", dot)
    assert not safe_line("That is his 50th run.", dot)

def test_ask():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()
    ball = bowl()
    assert "0." in compute("score", "what is the score?")
    assert asyncio.run(pick_intent("who is the top scorer?")) == "top_scorer"
    assert asyncio.run(pick_intent("who won the 2011 world cup?")) == "unsupported"
    assert compute("unsupported", "anything") == NO
    assert ball["batter"] in compute("player_runs", f"how many runs has {ball['batter']} scored?")
