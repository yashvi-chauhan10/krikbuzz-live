import asyncio
import pytest
from app.db.session import Base, engine
from app.main import app  # noqa: F401  (registers all tables)
from app.seed import seed
from app.services import ai_service as ai
from app.services.ask import pick_intent
from app.simulator.engine import bowl

@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()
    monkeypatch.setattr(ai, "bank", {})
    monkeypatch.setattr(ai, "loaded", False)
    monkeypatch.setattr(ai, "last_call", float("-inf"))

def ball(**kw):
    return {"seq": 1, "batter": "Kabir", "bowler": "Harsh", "runs": 1, "extraType": None, "isWicket": False, **kw}

@pytest.mark.parametrize("text", ["Kabir runs three quickly!", "Kabir departs, clean stumped!", "Kabir finds a maximum!", "Over the ropes it goes!"])
def test_wrong_claims_are_rejected(text):
    assert not ai.safe_line(text, ball())

def test_true_claims_are_accepted():
    assert ai.safe_line("Kabir takes a quick single.", ball())
    assert ai.safe_line("Kabir is out!", ball(runs=0, isWicket=True))
    assert ai.safe_line("That is a wide from Harsh.", ball(extraType="wd"))

def test_one_ai_call_serves_many_balls(monkeypatch):
    calls = []
    async def fake(system, user, background=False):
        calls.append(background)
        return "Kabir nudges Harsh away for a single."
    monkeypatch.setattr(ai, "complete", fake)
    sent = []
    monkeypatch.setattr(ai.hub, "publish", lambda _, m: sent.append(m["text"]))
    async def go():
        await ai.commentate(ball())
        await ai.commentate(ball(batter="Neel", bowler="Imran"))
    asyncio.run(go())
    assert calls == [True]
    assert sent == ["Kabir nudges Harsh away for a single.", "Neel nudges Imran away for a single."]

def test_rare_outcomes_still_get_lines_when_common_ones_are_full(monkeypatch):
    asked = []
    async def fake(system, user, background=False):
        asked.append(user)
        return "What a moment for Kabir."
    monkeypatch.setattr(ai, "complete", fake)
    ai.bank["1"] = ai.deque([f"Line {c}" for c in "abcdefghijkl"], maxlen=ai.LINES)
    monkeypatch.setattr(ai, "last_call", ai.time.monotonic() - 11)
    asyncio.run(ai.commentate(ball()))
    assert not asked  # full: waits five minutes
    asyncio.run(ai.commentate(ball(extraType="nb")))
    assert len(asked) == 1

def test_no_ai_call_when_nobody_watches(monkeypatch):
    async def fail(*a, **k):
        raise AssertionError("AI was called")
    monkeypatch.setattr(ai, "complete", fail)
    asyncio.run(ai.commentate(ball(), watched=False))

def test_lines_survive_a_restart():
    b = bowl()
    ai.save(b["seq"], f"{b['batter']} faces up to {b['bowler']}.")
    ai.load_bank()
    assert ai.reuse({**b, "batter": "Neel", "bowler": "Imran"}) == "Neel faces up to Imran."

def test_template_lines_are_not_mistaken_for_ai():
    bowl()
    ai.load_bank()
    assert ai.bank == {}

@pytest.mark.parametrize("q,intent", [("Who has scored the most runs so far?", "top_scorer"), ("What is the score right now?", "score"),
                                      ("Who has taken the most wickets?", "top_wickets")])
def test_common_questions_work_without_ai(q, intent):
    assert asyncio.run(pick_intent(q)) == intent
