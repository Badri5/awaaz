"""End-to-end API tests for Awaaz. Run with:  pip install -r requirements-dev.txt && pytest -q"""
import json
import os
import tempfile

os.environ["AWAAZ_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.pop("ANTHROPIC_API_KEY", None)

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def sign_in(client, role, phone, pin="1234"):
    r = client.post("/api/login", json={"role": role, "phone": phone, "pin": pin})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def centre(client, n=1):
    return sign_in(client, "centre", f"+91 90000 0000{n}")


def volunteer(client, n=1):
    return sign_in(client, "volunteer", f"910000000{n}")


def parse(client, text, lang="te", **extra):
    return client.post("/api/parse", json={"text": text, "language": lang, **extra}).json()


# ---------- Starts without keys ----------

def test_starts_without_keys(client):
    assert client.get("/api/status").json()["ai_enabled"] is False
    for page in ["/", "/resident.html", "/centre.html", "/volunteer.html", "/static/style.css"]:
        assert client.get(page).status_code == 200


def test_demo_data(client):
    centres = client.get("/api/centres?city=vijayawada").json()
    assert len(centres) == 3 and all(c["city"] == "Vijayawada" and c["state"] == "AP" and c["verified"] for c in centres)
    assert {c["city_id"] for c in client.get("/api/centres").json()} >= {"guntur", "visakhapatnam", "hyderabad"}
    assert len(client.get("/api/volunteers").json()) == 9
    homes = client.get("/api/demo-accounts").json()["centres"]
    assert all(h["residents"] for h in homes) and "Kamala" in homes[3]["residents"]


# ---------- Understanding speech ----------

def test_telugu_mixed_request_asks_for_time_then_reads_back(client):
    first = parse(client, "Sunday carrom aadadaniki evaraina vastara?")
    assert first["language"] == "te" and first["day"] == "Sunday" and first["title"] == "Play carrom"
    assert first["question"] == "ఏ సమయానికి?"
    second = parse(client, "saayantram 5 gantalaku", previous=first)
    assert second["time"] == "5 pm" and second["question"] is None and "సరేనా" in second["say"]


def test_telugu_script_and_spoken_numbers(client):
    r = parse(client, "సండే సాయంత్రం ఐదు గంటలకు క్యారమ్ ఆడడానికి ఎవరైనా వస్తారా")
    assert (r["day"], r["time"], r["category"]) == ("Sunday", "5 pm", "games")


def test_hindi_request(client):
    r = parse(client, "शनिवार शाम पाँच बजे गाना गाने के लिए कोई आ सकता है", "hi")
    assert (r["language"], r["day"], r["time"], r["category"]) == ("hi", "Saturday", "5 pm", "music")


def test_english_need_with_quantity(client):
    r = parse(client, "We need winter blankets for ten residents", "en")
    assert (r["kind"], r["title"], r["people"]) == ("need", "Winter blankets", 10)


def test_unsure_day_asks_a_choice_and_takes_the_answer(client):
    r = parse(client, "carrom on Sunday or Monday at 5 pm", "en")
    assert r["choices"] == ["Sunday", "Monday"] and "Sunday or Monday" in r["say"]
    fixed = parse(client, "Monday", "en", previous=r)
    assert fixed["day"] == "Monday" and fixed["question"] is None


def test_correction_changes_only_that_part(client):
    r = parse(client, "carrom on Sunday at 5 pm", "en")
    fixed = parse(client, "Saturday", "en", previous=r)
    assert (fixed["day"], fixed["time"], fixed["title"]) == ("Saturday", "5 pm", "Play carrom")


def test_noise_or_empty_input_is_not_heard(client):
    r = parse(client, " ", "te")
    assert r["heard"] is False and "వినపడలేదు" in r["say"]


@pytest.mark.parametrize("text,lang", [("I fell down in the bathroom", "en"), ("నేను పడిపోయాను", "te"),
                                       ("सीने में दर्द हो रहा है", "hi"), ("chest pain, please help", "en")])
def test_emergency_is_never_a_volunteer_request(client, text, lang):
    r = parse(client, text, lang)
    assert r["emergency"] is True and "108" in r["say"]


def test_picture_buttons_answer_in_chosen_language(client):
    r = parse(client, "My medicines are finished", "te", force_language=True)
    assert r["language"] == "te" and r["category"] == "medicines" and r["urgency"] == "high"
    assert "సరేనా" in r["say"]


@pytest.mark.parametrize("text,answer", [("avunu", "yes"), ("అవును", "yes"), ("haan", "yes"), ("yes", "yes"),
                                         ("kaadu", "no"), ("కాదు", "no"), ("nahi", "no"), ("no", "no"),
                                         ("hmm", "unclear")])
def test_yes_no_in_three_languages(client, text, answer):
    assert client.post("/api/yesno", json={"text": text}).json()["answer"] == answer


# ---------- The full flow: request, approval, limit, waitlist, check-in, feedback, points ----------

def test_full_flow(client):
    req = client.post("/api/requests", json={
        "resident_id": 2, "kind": "event", "category": "games", "title": "Play carrom", "day": "Sunday",
        "time": "5 pm", "people": 2, "language": "te", "text": "Sunday carrom aadadaniki evaraina vastara?"}).json()
    rid = req["id"]
    assert req["status"] == "pending"
    feed_ids = [q["id"] for q in client.get("/api/feed").json()]
    assert rid not in feed_ids, "unapproved requests must not reach volunteers"

    sneha = centre(client, 1)
    assert client.post(f"/api/requests/{rid}/approve", json={"volunteer_limit": 1}).status_code == 401
    assert client.post(f"/api/requests/{rid}/approve", json={"volunteer_limit": 1},
                       headers=centre(client, 2)).status_code == 403  # another centre can't approve it
    assert client.post(f"/api/requests/{rid}/approve", json={"volunteer_limit": 1}, headers=sneha).json()["ok"]
    assert rid in [q["id"] for q in client.get("/api/feed").json()]

    ravi_h = volunteer(client, 1)
    assert client.post(f"/api/requests/{rid}/join", headers=sneha).status_code == 403  # centres can't join
    assert client.post(f"/api/requests/{rid}/join", headers=ravi_h).json()["status"] == "confirmed"
    assert client.post(f"/api/requests/{rid}/join", headers=volunteer(client, 2)).json()["status"] == "waitlist"
    assert client.post(f"/api/requests/{rid}/join", headers=ravi_h).status_code == 400  # no double join
    assert client.post(f"/api/requests/{rid}/join", headers=volunteer(client, 5)).status_code == 403  # ID not verified

    notes = client.get("/api/notifications/2").json()
    assert any("Ravi" in n["message"] and "వస్తారు" in n["message"] for n in notes)
    assert client.get("/api/notifications/2").json() == []  # announced only once

    assert client.get(f"/api/requests/{rid}/volunteers").status_code == 401             # not public
    assert client.get(f"/api/requests/{rid}/volunteers", headers=centre(client, 2)).status_code == 403  # other centre
    people = client.get(f"/api/requests/{rid}/volunteers", headers=sneha).json()
    assert next(p for p in people if p["name"] == "Ravi")["phone"] == "9100000001"
    ravi = next(p for p in people if p["name"] == "Ravi")
    before = client.get("/api/volunteers/1").json()["points"]
    assert client.post(f"/api/participations/{ravi['id']}/checkin", json={"hours": 2}, headers=sneha).json()["points"] == 20
    after = client.get("/api/volunteers/1").json()
    assert after["points"] == before + 20 and after["hours"] >= 2

    client.post(f"/api/requests/{rid}/feedback", json={"text": "chaala santoshanga undi"})
    client.post(f"/api/requests/{rid}/complete", headers=sneha)
    done = next(q for q in client.get("/api/requests?centre_id=1").json() if q["id"] == rid)
    assert done["status"] == "completed" and done["feedback"] == "chaala santoshanga undi"


def test_emergency_alerts_the_centre(client):
    r = client.post("/api/requests", json={"resident_id": 1, "kind": "event", "category": "conversation",
                                           "title": "Help needed", "text": "I fell", "emergency": True}).json()
    assert r["status"] == "emergency"
    first = client.get("/api/requests?centre_id=1").json()[0]
    assert first["status"] == "emergency"  # shown at the top of the centre dashboard
    assert r["id"] not in [q["id"] for q in client.get("/api/feed").json()]


def test_volunteer_suggestion_needs_approval_and_earns_points(client):
    sid = client.post("/api/suggestions", json={"centre_id": 1, "text": "The reading room needs large-print books"},
                      headers=volunteer(client, 3)).json()["id"]
    pending = next(q for q in client.get("/api/requests?centre_id=1").json() if q["id"] == sid)
    assert pending["status"] == "pending" and pending["kind"] == "need" and pending["suggested_by_name"] == "Imran"
    before = client.get("/api/volunteers/3").json()["points"]
    client.post(f"/api/requests/{sid}/approve", json={"volunteer_limit": 2}, headers=centre(client, 1))
    assert client.get("/api/volunteers/3").json()["points"] == before + 5


def test_rejected_requests_stay_hidden(client):
    rid = client.post("/api/requests", json={"resident_id": 4, "kind": "event", "category": "music",
                                             "title": "Music", "text": "songs please"}).json()["id"]
    client.post(f"/api/requests/{rid}/reject", headers=centre(client, 2))
    assert rid not in [q["id"] for q in client.get("/api/feed").json()]


# ---------- Sign-in, locations ----------

def test_sign_in_and_out(client):
    assert client.post("/api/login", json={"role": "centre", "phone": "9000000001", "pin": "9999"}).status_code == 401
    assert client.post("/api/login", json={"role": "volunteer", "phone": "9000000001", "pin": "1234"}).status_code == 401
    h = centre(client, 1)
    who = client.get("/api/me", headers=h).json()
    assert who["role"] == "centre" and who["centre_id"] == 1 and who["city_id"] == "vijayawada"
    client.post("/api/logout", headers=h)
    assert client.get("/api/me", headers=h).status_code == 401


def test_volunteer_registration_starts_unverified(client):
    bad = {"name": "Sai", "college": "Demo College", "phone": "98765", "pin": "4321", "city_id": "guntur"}
    assert client.post("/api/register", json=bad).status_code == 400
    assert client.post("/api/register", json={**bad, "phone": "9100000001"}).status_code == 400  # taken
    r = client.post("/api/register", json={**bad, "phone": "+91 98765 43210", "ngo": "NSS (National Service Scheme)"}).json()
    h = {"Authorization": f"Bearer {r['token']}"}
    assert r["role"] == "volunteer" and r["city_id"] == "guntur"
    assert client.get(f"/api/volunteers/{r['volunteer_id']}").json()["verified"] == 0
    rid = client.get("/api/feed?city=guntur").json()[0]["id"]
    assert client.post(f"/api/requests/{rid}/join", headers=h).status_code == 403  # waits for ID check
    assert client.post("/api/login", json={"role": "volunteer", "phone": "9876543210", "pin": "4321"}).status_code == 200


def test_staff_set_up_a_resident_phone(client):
    sneha = centre(client, 1)
    assert client.post("/api/resident-device", json={"resident_id": 4}, headers=sneha).status_code == 403
    r = client.post("/api/resident-device", json={"resident_id": 2}, headers=sneha).json()
    who = client.get("/api/me", headers={"Authorization": f"Bearer {r['token']}"}).json()
    assert who["role"] == "resident" and who["resident_id"] == 2 and who["name"] == "Venkata Rao"
    assert [x["id"] for x in client.get("/api/residents?centre_id=1").json()] == [1, 2, 3]


def test_locations_and_feed_by_city(client):
    states = client.get("/api/locations").json()
    ap = next(s for s in states if s["id"] == "AP")
    assert ap["name"]["te"] == "ఆంధ్రప్రదేశ్" and any(c["name"]["hi"] == "विजयवाड़ा" for c in ap["cities"])
    hyd = client.get("/api/feed?city=hyderabad").json()
    assert hyd and all(q["city_id"] == "hyderabad" for q in hyd)
    assert all(q["state"] == "AP" for q in client.get("/api/feed?state=AP").json())


def test_old_database_is_upgraded(tmp_path):
    import sqlite3
    from app import db
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.executescript("""CREATE TABLE centres (id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
        city TEXT NOT NULL, address TEXT NOT NULL, manager TEXT NOT NULL, phone TEXT NOT NULL,
        registration_no TEXT NOT NULL, verified INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE volunteers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, college TEXT NOT NULL,
        verified INTEGER NOT NULL DEFAULT 0);
        INSERT INTO centres VALUES (1, 'Sneha Old Age Home (demo)', 'old_age_home', 'Vijayawada', 'Patamata',
        'K. Saraswathi', '+91 90000 00001', 'AP-1', 1);
        INSERT INTO volunteers VALUES (1, 'Ravi', 'Demo Engineering College', 1);""")
    old.commit()
    old.close()
    saved, db.DB_PATH = db.DB_PATH, str(path)
    try:
        db.init_db()
        with db.connect() as c:
            assert c.execute("SELECT state, city_id FROM centres WHERE id = 1").fetchone()[:] == ("AP", "vijayawada")
            assert c.execute("SELECT COUNT(*) FROM centres").fetchone()[0] == 6
            assert c.execute("SELECT phone FROM volunteers WHERE id = 1").fetchone()[0] == "9100000001"
            assert c.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] >= 7
    finally:
        db.DB_PATH = saved


# ---------- Basic mode never nags ----------

def test_basic_mode_stops_asking_after_two_follow_ups(client):
    first = parse(client, "Company.", "en")
    assert first["question"]
    second = parse(client, "hmm", "en", previous=first)
    third = parse(client, "I don't know", "en", previous=second)
    assert third["question"] is None and third["day"] == "Any day" and "Is that right?" in third["say"]


# ---------- AI understanding (model calls are simulated, so no key or network is needed) ----------

@pytest.fixture
def fake_ai(monkeypatch):
    from app import ai
    monkeypatch.setattr(ai, "API_KEY", "test-key")
    replies = []
    monkeypatch.setattr(ai, "_call", lambda messages: replies.pop(0) if replies else (_ for _ in ()).throw(OSError()))
    return replies


def test_ai_asks_a_natural_follow_up_then_reads_back(client, fake_ai):
    fake_ai.append({"emergency": False, "unclear": False, "kind": "event", "category": "conversation",
                    "title": "Someone to talk to", "day": None, "time": None, "people": 1, "urgency": "low",
                    "language": "te", "question": "ఎవరైనా ఏ రోజు రావాలి?", "readback": None})
    first = parse(client, "naaku evaraina maatladataniki kaavali", "te")
    assert first["source"] == "ai" and first["say"] == "ఎవరైనా ఏ రోజు రావాలి?" and first["question"]
    fake_ai.append({"emergency": False, "unclear": False, "kind": "event", "category": "conversation",
                    "title": "Someone to talk to", "day": "Any day", "time": "evening", "people": 1,
                    "urgency": "low", "language": "te", "question": None,
                    "readback": "ఏ రోజైనా సాయంత్రం ఒకరు మాట్లాడటానికి రావాలి. ఇది సరేనా?"})
    second = parse(client, "evaraina, saayantram", "te", previous=first)
    assert second["question"] is None and second["title"] == "Someone to talk to" and "సరేనా" in second["say"]


def test_ai_unclear_speech_asks_to_repeat(client, fake_ai):
    fake_ai.append({"unclear": True, "language": "en", "question": "Sorry, could you say that again?"})
    r = parse(client, "blah grr mm", "en")
    assert r["heard"] is False and r["say"] == "Sorry, could you say that again?"


def test_ai_emergency(client, fake_ai):
    fake_ai.append({"emergency": True, "language": "hi", "kind": "event", "category": "other", "title": "Fall"})
    r = parse(client, "मैं बाथरूम में फिसल गई", "hi")
    assert r["emergency"] is True and "108" in r["say"]


def test_ai_failure_falls_back_to_basic_mode(client, fake_ai):
    r = parse(client, "Sunday carrom aadadaniki evaraina vastara?", "te")  # simulated network error
    assert r["source"] == "basic" and r["question"] == "ఏ సమయానికి?"


# ---------- Whisper speech-to-text ----------

def test_transcribe_needs_a_key(client):
    assert client.post("/api/transcribe?lang=te", content=b"x" * 2000).status_code == 400
    assert client.get("/api/status").json()["whisper"] is False


def test_transcribe_sends_audio_to_whisper(client, monkeypatch):
    from app import ai
    captured = {}

    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"text": "Sunday carrom aadadaniki evaraina vastara", "language": "telugu"}'

    def fake_urlopen(req, timeout):
        captured.update(url=req.full_url, body=req.data, ctype=req.headers["Content-type"])
        return FakeResponse()

    monkeypatch.setattr(ai, "API_KEY", "test-key")
    monkeypatch.setattr(ai.urllib.request, "urlopen", fake_urlopen)
    r = client.post("/api/transcribe?lang=te", content=b"\x1a\x45\xdf\xa3" + b"0" * 4000,
                    headers={"Content-Type": "audio/webm;codecs=opus"})
    assert r.json() == {"text": "Sunday carrom aadadaniki evaraina vastara", "language": "te"}
    assert captured["url"].endswith("/audio/transcriptions") and "multipart/form-data" in captured["ctype"]
    assert b'name="model"\r\n\r\nwhisper-large-v3-turbo' in captured["body"]
    # Whisper detects the language itself first (no forced hint), so any of the three languages works
    assert b'name="language"' not in captured["body"] and b'filename="speech.webm"' in captured["body"]
    assert b"verbose_json" in captured["body"]


def test_tiny_recordings_are_ignored(client, monkeypatch):
    from app import ai
    monkeypatch.setattr(ai, "API_KEY", "test-key")
    assert client.post("/api/transcribe?lang=en", content=b"x" * 10).json() == {"text": ""}


def test_requests_identify_awaaz_not_python_urllib(client, monkeypatch):
    from app import ai
    seen = {}

    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"text": "hello"}'

    def fake_urlopen(req, timeout):
        seen["agent"] = req.get_header("User-agent")
        return FakeResponse()

    monkeypatch.setattr(ai, "API_KEY", "test-key")
    monkeypatch.setattr(ai.urllib.request, "urlopen", fake_urlopen)
    client.post("/api/transcribe?lang=en", content=b"0" * 4000, headers={"Content-Type": "audio/webm"})
    assert seen["agent"].startswith("Awaaz/")


# ---------- Spoken replies and the system check ----------

def test_tts_streams_mp3(client, monkeypatch):
    from app import tts

    async def fake(text, lang, voice="female"):
        assert lang == "te" and text == "నమస్కారం" and voice == "male"
        yield b"ID3fake-"
        yield b"mp3"
    monkeypatch.setattr(tts, "stream", fake)
    r = client.get("/api/tts", params={"text": "నమస్కారం", "lang": "te", "voice": "male"})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/mpeg" and r.content == b"ID3fake-mp3"


def test_tts_failure_is_reported_not_crashing(client, monkeypatch):
    from app import tts

    async def broken(text, lang, voice="female"):
        tts.last_error = "Voice: no internet"
        raise RuntimeError("down")
        yield b""
    monkeypatch.setattr(tts, "stream", broken)
    r = client.get("/api/tts", params={"text": "hello", "lang": "en"})
    assert r.status_code == 502 and "no internet" in r.json()["detail"]


def test_voice_service_failure_fails_fast_afterwards(monkeypatch):
    import asyncio, time
    from app import tts
    monkeypatch.setattr(tts, "_down_until", time.time() + 60)
    started = time.time()
    with pytest.raises(RuntimeError):
        asyncio.run(tts.synthesize("a new sentence", "en"))
    assert time.time() - started < 0.5


def test_whisper_phantom_phrases_are_dropped():
    from app import ai
    for phantom in ["Thank you.", "Thanks for watching!", "  .  ", "you"]:
        assert ai._is_hallucination(phantom)
    assert not ai._is_hallucination("Sunday carrom aadadaniki evaraina vastara")


def test_selftest_runs_the_whole_chain(client, monkeypatch):
    from app import ai, tts

    async def fake_voice(text, lang):
        return b"ID3" + b"0" * 5000
    monkeypatch.setattr(tts, "synthesize", fake_voice)
    monkeypatch.setattr(ai, "API_KEY", "test-key")
    monkeypatch.setattr(ai, "transcribe", lambda audio, ctype, lang: ("ఆదివారం సాయంత్రం ఐదు గంటలకు క్యారమ్", "te"))
    monkeypatch.setattr(ai, "_call", lambda messages: {
        "reply": "ఆదివారం సాయంత్రం 5 గంటలకు క్యారమ్ ఆడటానికి సెంటర్‌ని అడగమంటారా?", "language": "te",
        "emergency": False, "awaiting_confirmation": True, "action": None})
    r = client.get("/api/selftest").json()
    assert r["voice"]["ok"] and r["listening"]["ok"] and r["understanding"]["ok"]
    assert "క్యారమ్" in r["understanding"]["detail"]


def test_selftest_without_keys_explains_basic_mode(client, monkeypatch):
    from app import tts

    async def fake_voice(text, lang):
        return b"ID3" + b"0" * 5000
    monkeypatch.setattr(tts, "synthesize", fake_voice)
    r = client.get("/api/selftest").json()
    assert r["listening"]["ok"] is None and r["understanding"]["ok"] is None


def test_ai_string_booleans_do_not_break_the_conversation(client, fake_ai):
    # Models sometimes send "false" as text; it must not be read as true (which made every reply "say again").
    fake_ai.append({"emergency": "false", "unclear": "false", "kind": "event", "category": "games",
                    "title": "Play carrom", "day": "Sunday", "time": "5 pm", "people": "2", "urgency": "low",
                    "language": "en", "question": "null", "readback": "Carrom on Sunday at 5 pm with 2 people. Is that right?"})
    r = parse(client, "can someone play carrom with me sunday 5 pm", "en")
    assert r["heard"] is True and r["emergency"] is False and r["people"] == 2
    assert r["question"] is None and r["say"].startswith("Carrom on Sunday")


def test_ai_greeting_gets_a_warm_question_not_a_repeat(client, fake_ai):
    fake_ai.append({"emergency": False, "unclear": False, "kind": "event", "category": "conversation",
                    "title": None, "day": None, "time": None, "people": None, "urgency": "low", "language": "en",
                    "question": "Hello! Would you like some company, an activity, or something you need?", "readback": None})
    r = parse(client, "Hello", "en")
    assert r["heard"] is True and r["say"].startswith("Hello! Would you like")


def test_ai_is_told_what_it_asked_last(client, monkeypatch):
    from app import ai
    seen = []
    monkeypatch.setattr(ai, "API_KEY", "test-key")
    monkeypatch.setattr(ai, "_call", lambda messages: seen.append(messages[1]["content"]) or {
        "unclear": False, "emergency": False, "kind": "event", "category": "games", "title": "Play carrom",
        "day": "Sunday", "time": "5 pm", "language": "en", "readback": "Carrom Sunday 5 pm. Is that right?"})
    first = {"kind": "event", "category": "games", "title": "Play carrom", "day": "Sunday", "time": None,
             "language": "en", "question": "What time on Sunday?", "emergency": False, "urgency": "low"}
    parse(client, "5 pm", "en", previous=first)
    assert 'You just asked them: "What time on Sunday?"' in seen[0] and "They just said: \"5 pm\"" in seen[0]


def test_whisper_retries_with_hint_when_it_detects_another_language(monkeypatch):
    from app import ai
    calls = []
    def fake(audio, ctype, language):
        calls.append(language)
        return ("ఆదివారం క్యారమ్", "kannada") if language is None else ("ఆదివారం క్యారమ్", None)
    monkeypatch.setattr(ai, "_whisper", fake)
    assert ai.transcribe(b"x", "audio/webm", "te") == ("ఆదివారం క్యారమ్", "te") and calls == [None, "te"]


def test_whisper_maps_urdu_to_hindi(monkeypatch):
    from app import ai
    monkeypatch.setattr(ai, "_whisper", lambda audio, ctype, language: ("मुझे दवाई चाहिए", "urdu"))
    assert ai.transcribe(b"x", "audio/webm", "en") == ("मुझे दवाई चाहिए", "hi")


# ---------- Free conversation (AI replies simulated) ----------

def chat(client, text, history=(), lang="te", **extra):
    return client.post("/api/chat", json={"resident_id": 2, "text": text, "language": lang,
                                          "history": list(history), **extra}).json()


def test_chat_without_ai_asks_screen_to_use_basic_mode(client):
    assert chat(client, "hello")["fallback"] is True


def test_chat_small_talk_creates_nothing(client, fake_ai):
    before = len(client.get("/api/requests?resident_id=2").json())
    fake_ai.append({"reply": "నమస్కారం వెంకట రావు గారు! బాగున్నాను. మీరు ఎలా ఉన్నారు?", "language": "te",
                    "emergency": False, "awaiting_confirmation": False, "action": None})
    r = chat(client, "namaskaram, ela unnaru?")
    assert r["heard"] and r["reply"].startswith("నమస్కారం") and r["created"] is None and not r["awaiting_confirmation"]
    assert len(client.get("/api/requests?resident_id=2").json()) == before


def test_chat_asks_before_sending_then_creates_once_agreed(client, fake_ai):
    fake_ai.append({"reply": "ఆదివారం సాయంత్రం 5 గంటలకు క్యారమ్ ఆడటానికి ఎవరినైనా పిలవమంటారా?", "language": "te",
                    "emergency": False, "awaiting_confirmation": True, "action": None})
    first = chat(client, "Sunday saayantram carrom aadali ani undi")
    assert first["awaiting_confirmation"] and first["created"] is None
    history = [{"role": "user", "text": "Sunday saayantram carrom aadali ani undi"}, {"role": "assistant", "text": first["reply"]}]
    action = {"type": "create_request", "kind": "event", "category": "games", "title": "Carrom with Venkata Rao",
              "day": "Sunday", "time": "5 pm", "people": "2", "urgency": "low"}
    fake_ai.append({"reply": "సరే, సెంటర్‌కి పంపాను.", "language": "te", "emergency": "false",
                    "awaiting_confirmation": "false", "action": action})
    second = chat(client, "avunu", history)
    assert second["created"]["title"] == "Carrom with Venkata Rao"
    q = next(x for x in client.get("/api/requests?resident_id=2").json() if x["id"] == second["created"]["id"])
    assert (q["status"], q["day"], q["time"], q["people"], q["kind"]) == ("pending", "Sunday", "5 pm", 2, "event")
    fake_ai.append({"reply": "పంపాను.", "language": "te", "emergency": False, "awaiting_confirmation": False, "action": action})
    again = chat(client, "avunu avunu", history)
    assert again["created"]["duplicate"] is True and again["created"]["id"] == second["created"]["id"]


def test_chat_sends_history_and_context(client, monkeypatch):
    from app import ai
    seen = []
    monkeypatch.setattr(ai, "API_KEY", "test-key")
    monkeypatch.setattr(ai, "_call", lambda messages: seen.append(messages) or {
        "reply": "Sure.", "language": "en", "emergency": False, "awaiting_confirmation": False, "action": None})
    chat(client, "and on Monday?", [{"role": "user", "text": "Is anyone coming on Sunday?"},
                                     {"role": "assistant", "text": "Ravi is coming on Sunday."}], "en")
    system, *turns = seen[0]
    assert "Venkata Rao" in system["content"] and "Sneha Old Age Home" in system["content"]
    assert [t["role"] for t in turns] == ["user", "assistant", "user"] and turns[-1]["content"] == "and on Monday?"


def test_chat_emergency_alerts_the_centre(client, fake_ai):
    fake_ai.append({"reply": "Help is coming. Stay where you are.", "language": "en", "emergency": True,
                    "awaiting_confirmation": False, "action": None})
    r = chat(client, "I slipped and my leg hurts badly", lang="en")
    assert r["emergency"] is True
    assert client.get("/api/requests?centre_id=1").json()[0]["status"] == "emergency"


def test_chat_emergency_words_are_caught_even_if_the_model_misses_them(client, fake_ai):
    fake_ai.append({"reply": "Oh no.", "language": "en", "emergency": False, "awaiting_confirmation": False, "action": None})
    assert chat(client, "I fell down in the bathroom", lang="en")["emergency"] is True


def test_voice_falls_back_to_another_voice_if_one_is_unavailable(monkeypatch):
    import asyncio, sys, types
    from app import tts
    tried = []

    class FakeCommunicate:
        def __init__(self, text, voice, **kw):
            tried.append((voice, kw.get("rate")))
            self.voice = voice
        async def stream(self):
            if "Expressive" in self.voice:
                raise RuntimeError("voice not found")
            yield {"type": "audio", "data": b"mp3"}

    monkeypatch.setitem(sys.modules, "edge_tts", types.SimpleNamespace(Communicate=FakeCommunicate))
    monkeypatch.setattr(tts, "_down_until", 0)
    tts._cache.clear()
    audio = asyncio.run(tts.synthesize("Hello there", "en", "female"))
    assert audio == b"mp3" and [v for v, _ in tried] == ["en-IN-NeerjaExpressiveNeural", "en-IN-NeerjaNeural"]
    assert all(rate == "+0%" for _, rate in tried)  # normal speed, not slowed down


def test_conversation_prompt_asks_for_everyday_spoken_language():
    from app import ai
    assert "colloquial spoken Telugu" in ai.CHAT_SYSTEM and "not an announcement" in ai.CHAT_SYSTEM


# ---------- Gemini Live (Google is simulated, so no key or network is needed) ----------

def test_live_needs_a_key(client):
    assert client.get("/api/live/session?resident_id=2").status_code == 400


def test_live_session_mints_a_short_lived_token_and_builds_setup(client, monkeypatch):
    import json as _json
    from app import live
    sent = {}

    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"name": "auth_tokens/abc123"}'

    def fake_urlopen(req, timeout):
        sent.update(url=req.full_url, key=req.get_header("X-goog-api-key"), body=_json.loads(req.data))
        return FakeResponse()

    monkeypatch.setattr(live, "API_KEY", "real-key-stays-on-server")
    monkeypatch.setattr(live.urllib.request, "urlopen", fake_urlopen)
    r = client.get("/api/live/session?resident_id=2&lang=te&voice=male").json()
    assert sent["url"].endswith("/v1beta/auth_tokens") and sent["key"] == "real-key-stays-on-server"
    assert sent["body"]["uses"] == 1 and "expireTime" in sent["body"] and "newSessionExpireTime" in sent["body"]
    assert r["url"].endswith("BidiGenerateContentConstrained?access_token=auth_tokens/abc123")
    assert "real-key-stays-on-server" not in _json.dumps(r)  # the browser never sees the real key
    setup = r["setup"]["setup"]
    assert setup["model"] == "models/gemini-3.8-live" and setup["generationConfig"]["responseModalities"] == ["AUDIO"]
    assert setup["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Puck"
    assert {f["name"] for f in setup["tools"][0]["functionDeclarations"]} == {"create_request", "report_emergency", "get_weather", "get_news", "check_my_requests", "rate_visit"}
    assert "Venkata Rao" in setup["systemInstruction"]["parts"][0]["text"] and "Telugu" in r["greeting"]


def test_live_bad_key_is_reported(client, monkeypatch):
    import io, urllib.error
    from app import live

    def refuse(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(b'{"error": "API key not valid"}'))
    monkeypatch.setattr(live, "API_KEY", "wrong")
    monkeypatch.setattr(live.urllib.request, "urlopen", refuse)
    r = client.get("/api/live/session?resident_id=2")
    assert r.status_code == 502 and "GEMINI_API_KEY" in r.json()["detail"]


def test_live_tool_creates_request_once_and_raises_emergencies(client):
    args = {"kind": "event", "category": "music", "title": "Old songs with Venkata Rao", "day": "Saturday",
            "time": "4 pm", "people": 3, "urgency": "low"}
    body = {"resident_id": 2, "name": "create_request", "args": args, "heard": "Saturday paatalu", "language": "te"}
    first = client.post("/api/live/action", json=body).json()
    again = client.post("/api/live/action", json=body).json()
    assert first["request"]["title"] == "Old songs with Venkata Rao" and again["request"]["duplicate"] is True
    q = next(x for x in client.get("/api/requests?resident_id=2").json() if x["id"] == first["request"]["id"])
    assert (q["status"], q["day"], q["people"]) == ("pending", "Saturday", 3)
    r = client.post("/api/live/action", json={"resident_id": 2, "name": "report_emergency",
                                              "args": {"what_happened": "fell in the bathroom"}}).json()
    assert "alerted" in r["result"]
    assert client.get("/api/requests?centre_id=1").json()[0]["status"] == "emergency"


# ---------- Weather and news for Gemini ----------

WEATHER = {"current": {"temperature_2m": 31.4, "apparent_temperature": 35.2, "relative_humidity_2m": 62,
                       "weather_code": 2, "wind_speed_10m": 9.6},
           "daily": {"temperature_2m_max": [33.1, 32.0], "temperature_2m_min": [24.2, 23.8],
                     "precipitation_probability_max": [20, 60], "weather_code": [2, 63]}}
NEWS = b"""<rss><channel>
<item><title>Prakasam Barrage gates lifted - The Hindu</title><source>The Hindu</source></item>
<item><title>New bus service to Amaravati - Eenadu</title><source>Eenadu</source></item>
</channel></rss>"""


def test_gemini_can_check_weather_and_news(client, monkeypatch):
    from app import info
    asked = []

    def fake_get(url):
        asked.append(url)
        return NEWS if "news.google" in url else json.dumps(WEATHER).encode()
    monkeypatch.setattr(info, "_get", fake_get)
    act = lambda name, args, lang="en": client.post("/api/live/action", json={
        "resident_id": 2, "name": name, "args": args, "language": lang}).json()

    w = act("get_weather", {})
    assert w["place"] == "Vijayawada" and w["now"].startswith("31°C") and "60% chance of rain" in w["tomorrow"]
    assert "latitude=16.5062" in asked[-1]
    assert act("get_weather", {"city": "హైదరాబాద్"})["place"] == "Hyderabad"  # city named in Telugu
    n = act("get_news", {}, "te")
    assert n["headlines"][0] == "Prakasam Barrage gates lifted (The Hindu)" and "hl=te" in asked[-1] and "Vijayawada" in asked[-1]
    assert "cricket" in act("get_news", {"topic": "cricket"})["about"]


def test_weather_failure_is_reported_not_invented(client, monkeypatch):
    from app import info

    def offline(url):
        raise OSError("offline")
    monkeypatch.setattr(info, "_get", offline)
    r = client.post("/api/live/action", json={"resident_id": 2, "name": "get_weather", "args": {}}).json()
    assert "Couldn't reach" in r["error"]


def test_gemini_is_told_the_resident_city_and_tools(client, monkeypatch):
    from app import live
    monkeypatch.setattr(live, "TEST_WS_URL", "ws://test")
    setup = client.get("/api/live/session?resident_id=7&lang=te").json()["setup"]["setup"]
    assert "in Guntur, India" in setup["systemInstruction"]["parts"][0]["text"]
    names = {f["name"] for f in setup["tools"][0]["functionDeclarations"]}
    assert {"get_weather", "get_news", "create_request", "report_emergency"} <= names


def test_care_home_signs_in_by_choosing_its_name(client):
    assert client.post("/api/login", json={"role": "centre", "centre_id": 1, "pin": "0000"}).status_code == 401
    r = client.post("/api/login", json={"role": "centre", "centre_id": 4, "pin": "1234"}).json()
    assert r["centre_id"] == 4 and "Annapurna" in r["name"]


def test_voice_sign_in_helper_session(client, monkeypatch):
    from app import live
    assert client.get("/api/live/signin?mode=resident").status_code in (200, 503)
    monkeypatch.setattr(live, "TEST_WS_URL", "ws://test")
    s = client.get("/api/live/signin?mode=resident&lang=te").json()["setup"]["setup"]
    text = s["systemInstruction"]["parts"][0]["text"]
    assert "care_home, pin, resident" in text and "1. Sneha Old Age Home in Vijayawada" in text and "6. Navjeevan Care Home in Hyderabad" in text and "Telugu" in text
    assert "Never say the PIN out loud" in text
    assert {f["name"] for f in s["tools"][0]["functionDeclarations"]} == {"fill_field", "submit"}


def test_resident_rates_a_visit_and_everyone_sees_it(client):
    sneha = centre(client, 1)
    phone = {"Authorization": "Bearer " + client.post("/api/resident-device", json={"resident_id": 1}, headers=sneha).json()["token"]}
    rid = client.post("/api/requests", json={"resident_id": 1, "kind": "event", "category": "music", "title": "Songs evening",
                                             "text": "paatalu"}).json()["id"]
    assert client.post(f"/api/requests/{rid}/rating", json={"rating": 3}, headers=phone).status_code == 400  # not yet
    client.post(f"/api/requests/{rid}/approve", json={"volunteer_limit": 1}, headers=sneha)
    client.post(f"/api/requests/{rid}/join", headers=volunteer(client, 3))
    pid = next(p["id"] for p in client.get(f"/api/requests/{rid}/volunteers", headers=sneha).json())
    client.post(f"/api/participations/{pid}/checkin", json={"hours": 1}, headers=sneha)
    client.get("/api/notifications/1")  # clear the "volunteer joined" note
    client.post(f"/api/requests/{rid}/complete", headers=sneha)
    assert any("Songs evening" in n["message"] for n in client.get("/api/notifications/1").json())  # asked to rate
    assert client.post(f"/api/requests/{rid}/rating", json={"rating": 3}).status_code == 401  # only the resident's phone
    assert client.post(f"/api/requests/{rid}/rating", json={"rating": 3, "text": "chaala baagundi"}, headers=phone).json()["ok"]
    q = next(x for x in client.get("/api/requests?centre_id=1").json() if x["id"] == rid)
    assert q["rating"] == 3 and q["feedback"] == "chaala baagundi"
    assert client.get("/api/volunteers/3").json()["ratings"].get("3", 0) >= 1


def test_assistant_can_track_and_rate_requests(client):
    act = lambda name, args: client.post("/api/live/action", json={"resident_id": 2, "name": name, "args": args}).json()
    mine = act("check_my_requests", {})["requests"]
    assert any(q["title"] == "Play carrom" for q in mine) and all("status" in q and "rated" in q for q in mine)
    r = act("rate_visit", {"which": "carrom", "rating": "okay", "comment": "konchem late ga vacharu"})
    assert "carrom" in r["result"].lower()
    q = next(x for x in client.get("/api/requests?resident_id=2").json() if "carrom" in x["title"].lower() and x["rating"])
    assert q["rating"] == 2


def test_resident_language_follows_their_screen(client):
    sneha = centre(client, 1)
    phone = {"Authorization": "Bearer " + client.post("/api/resident-device", json={"resident_id": 3}, headers=sneha).json()["token"]}
    assert client.post("/api/resident-language", json={"language": "en"}, headers=phone).json()["ok"]
    assert client.post("/api/resident-language", json={"language": "en"}).status_code == 401
    assert next(r for r in client.get("/api/residents").json() if r["id"] == 3)["language"] == "en"


def test_volunteer_ngo_and_not_a_student(client):
    assert "Not applicable" not in client.get("/api/ngos").json()["ngos"]  # offered separately on the form
    r = client.post("/api/register", json={"name": "Lakshmi", "college": "Not a student", "phone": "9988776655",
                                           "pin": "2468", "city_id": "vijayawada"}).json()
    v = client.get(f"/api/volunteers/{r['volunteer_id']}").json()
    assert v["college"] == "Not a student" and v["ngo"] == "Not applicable"
    assert client.get("/api/volunteers/1").json()["ngo"].startswith("NSS")


def test_placeholder_keys_count_as_not_set(monkeypatch):
    import importlib
    from app import ai, live
    monkeypatch.setenv("GEMINI_API_KEY", "your_gemini_api_key_here")
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    monkeypatch.delenv("GEMINI_LIVE_TEST_WS", raising=False)
    try:
        assert importlib.reload(live).API_KEY == "" and not live.enabled()
        assert importlib.reload(ai).API_KEY == ""
    finally:
        monkeypatch.delenv("GEMINI_API_KEY"); monkeypatch.delenv("GROQ_API_KEY")
        importlib.reload(live); importlib.reload(ai)


def test_bell_messages_for_centre_volunteer_and_resident(client):
    sneha, karthik = centre(client, 1), volunteer(client, 6)
    phone = {"Authorization": "Bearer " + client.post("/api/resident-device", json={"resident_id": 3}, headers=sneha).json()["token"]}
    client.post("/api/inbox/read", headers=sneha)
    rid = client.post("/api/requests", json={"resident_id": 3, "kind": "event", "category": "games", "title": "Play chess",
                                             "day": "Saturday", "time": "10 am", "text": "chess aadudaam"}).json()["id"]
    box = client.get("/api/inbox", headers=sneha).json()
    assert box["unread"] == 1 and box["items"][0]["kind"] == "new_request" and box["items"][0]["params"]["who"] == "Sharada"
    client.post(f"/api/requests/{rid}/approve", json={"volunteer_limit": 1}, headers=sneha)
    client.post(f"/api/requests/{rid}/join", headers=karthik)
    assert client.get("/api/inbox", headers=sneha).json()["items"][0]["kind"] == "volunteer_joined"
    mine = client.get("/api/inbox", headers=karthik).json()["items"][0]
    assert mine["kind"] == "you_joined" and mine["params"]["status"] == "confirmed" and mine["params"]["day"] == "Saturday"
    res = client.get("/api/inbox", headers=phone).json()
    assert res["unread"] >= 1 and "Karthik" in res["items"][0]["message"] and res["items"][0]["created_at"]
    client.post("/api/inbox/read", headers=phone)
    assert client.get("/api/inbox", headers=phone).json()["unread"] == 0
    assert client.get("/api/inbox").status_code == 401
