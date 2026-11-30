"""Awaaz API: voice requests from care centres, centre approvals, and volunteer participation."""
import asyncio
import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import ai, info, live, parser, tts
from .db import DEMO_PIN, check_pin, connect, digits, hash_pin, init_db, rows
from .locations import CITY_TO_STATE, NGOS, NOT_STUDENT, STATES

STATIC = os.path.join(os.path.dirname(__file__), "static")
POINTS_PER_HOUR, POINTS_PER_NEED, POINTS_PER_SUGGESTION = 10, 20, 5

@asynccontextmanager
async def lifespan(_app):
    init_db()  # create tables and demo data on first start
    yield


app = FastAPI(title="Awaaz", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def no_cache(request, call_next):
    """Always serve the latest pages and scripts, so updates show without a hard refresh."""
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", "no-cache")
    return response


@app.get("/")
def home():
    return FileResponse(os.path.join(STATIC, "index.html"))


@app.get("/favicon.ico")
def favicon():
    return Response(status_code=204)


@app.get("/{page}.html")
def page(page: str):
    path = os.path.join(STATIC, f"{page}.html")
    if not os.path.isfile(path):
        raise HTTPException(404)
    return FileResponse(path)


# ---------- Voice understanding ----------

class ParseIn(BaseModel):
    text: str
    language: str = "en"
    previous: Optional[dict] = None
    force_language: bool = False  # picture buttons send English text but should be answered in the chosen language


class ReplyIn(BaseModel):
    text: str


@app.get("/api/status")
def status():
    mode = f"Gemini Live ({live.MODEL})" if live.enabled() else ai.label()
    return {"ai_enabled": ai.enabled(), "mode": mode, "ai_last_error": live.last_error or ai.last_error,
            "whisper": ai.whisper_enabled(), "voice_last_error": tts.last_error, "live": live.enabled()}


@app.get("/api/selftest")
async def selftest():
    """Check the whole voice chain on this machine: speak a Telugu sentence, transcribe it, understand it."""
    sample = "ఆదివారం సాయంత్రం ఐదు గంటలకు క్యారమ్ ఆడటానికి ఎవరైనా రావాలి"
    report = {}

    started = time.time()
    try:
        audio = await tts.synthesize(sample, "te")
        report["voice"] = {"ok": True, "detail": f"Telugu voice ready ({len(audio) // 1024} KB, {time.time() - started:.1f}s)"}
    except Exception:
        audio = None
        report["voice"] = {"ok": False, "detail": tts.last_error or "Voice unavailable; the browser voice will be used"}

    heard = sample
    if not ai.whisper_enabled():
        report["listening"] = {"ok": None, "detail": "Whisper off (no GROQ_API_KEY): using the browser's recognizer"}
    elif audio is None:
        report["listening"] = {"ok": None, "detail": "Skipped: needs the voice sample above"}
    else:
        started = time.time()
        try:
            heard, detected = await asyncio.to_thread(ai.transcribe, audio, "audio/mpeg", "en")
            report["listening"] = {"ok": bool(heard) and detected == "te", "detail":
                                   f"Whisper detected {ai.LANGS.get(detected, detected)} and heard: “{heard}” "
                                   f"({time.time() - started:.1f}s)"}
        except Exception:
            report["listening"] = {"ok": False, "detail": ai.last_error or "Whisper failed"}

    if live.enabled():
        started = time.time()
        try:
            await asyncio.to_thread(live.mint_token) if not live.TEST_WS_URL else None
            report["gemini"] = {"ok": True, "detail": f"Gemini Live ready with {live.MODEL} ({time.time() - started:.1f}s)"}
        except Exception:
            report["gemini"] = {"ok": False, "detail": live.last_error or "Gemini key rejected"}
    else:
        report["gemini"] = {"ok": None, "detail": "Off (no GEMINI_API_KEY): using the standard voice"}

    if not ai.enabled():
        report["understanding"] = {"ok": None, "detail": "Basic mode (no AI key): built-in parser"}
    else:
        started = time.time()
        result = await asyncio.to_thread(ai.chat, heard or sample, [], {"name": "Venkata Rao", "centre": "Sneha Old Age Home"}, "te")
        ok = result is not None
        report["understanding"] = {"ok": ok, "detail": (
            f"AI replied: “{result['reply']}” ({time.time() - started:.1f}s)") if ok
            else (ai.last_error or "AI call failed; using basic mode")}
    return report


@app.get("/api/tts")
async def speak(text: str, lang: str = "en", voice: str = "female"):
    """A spoken reply as an MP3 file, in a natural Telugu, Hindi or English voice."""
    text = text.strip()[:400]
    if not text:
        raise HTTPException(400, "Nothing to say")
    chunks = tts.stream(text, lang if lang in tts.VOICES else "en", voice)
    try:
        first = await chunks.__anext__()  # fail here (and fall back to the browser voice) if the service is down
    except Exception:
        raise HTTPException(502, tts.last_error or "Voice unavailable")

    async def body():
        yield first
        async for chunk in chunks:
            yield chunk
    return StreamingResponse(body(), media_type="audio/mpeg", headers={"Cache-Control": "max-age=86400"})


@app.post("/api/transcribe")
async def transcribe(request: Request, lang: str = "en"):
    """Speech-to-text with Whisper. The browser sends the recorded audio as the request body."""
    if not ai.whisper_enabled():
        raise HTTPException(400, "Whisper needs GROQ_API_KEY")
    audio = await request.body()
    if len(audio) < 1000:
        return {"text": ""}
    if len(audio) > 10_000_000:
        raise HTTPException(413, "Recording too long")
    try:
        text, detected = ai.transcribe(audio, request.headers.get("content-type", "audio/webm"), lang)
        return {"text": text, "language": detected}
    except Exception:
        raise HTTPException(502, ai.last_error or "Speech-to-text failed")


@app.get("/api/messages/{lang}")
def messages(lang: str):
    return parser.MESSAGES.get(lang, parser.MESSAGES["en"])


@app.post("/api/parse")
def parse_request(body: ParseIn):
    if len(body.text.strip()) < 2:
        return {"heard": False, "say": parser.msg(body.language, "not_heard")}
    result = ai.understand(body.text, body.language, body.previous, body.force_language)
    if body.force_language and result.get("language") != body.language and result.get("heard", True):
        result["language"] = body.language
        result = ({**result, "say": parser.msg(body.language, "emergency")} if result["emergency"]
                  else parser.finish(result))
    result.setdefault("heard", True)
    return result


class ChatIn(BaseModel):
    resident_id: int
    text: str
    language: str = "en"
    history: list = []
    force_language: bool = False


STATUS_WORDS = {"pending": "waiting for the centre to approve", "approved": "approved, looking for volunteers",
                "completed": "done", "rejected": "not approved", "emergency": "staff alerted"}


def resident_context(resident_id):
    """Who the resident is and how their recent requests stand, in words an assistant can use."""
    with connect() as c:
        res = c.execute("SELECT r.*, c.name AS centre, c.city AS city, c.city_id FROM residents r"
                        " JOIN centres c ON c.id = r.centre_id WHERE r.id = ?", (resident_id,)).fetchone()
        if not res:
            raise HTTPException(404, "Resident not found")
        recent = c.execute("SELECT q.*, (SELECT COUNT(*) FROM participations p WHERE p.request_id = q.id"
                           " AND p.status != 'waitlist') AS joined FROM requests q WHERE q.resident_id = ?"
                           " ORDER BY q.id DESC LIMIT 5", (resident_id,)).fetchall()
    summary = "; ".join(
        f"{q['title']} ({', '.join(x for x in [q['day'], q['time']] if x) or 'any time'}): "
        f"{'a volunteer is coming' if q['status'] == 'approved' and q['joined'] else STATUS_WORDS.get(q['status'], q['status'])}"
        f"{' (visit done, not rated yet)' if q['status'] == 'completed' and q['rating'] is None and q['resident_id'] else ''}"
        for q in recent)
    return dict(res), {"name": res["name"], "centre": res["centre"], "city": res["city"], "requests": summary}


def notify(c, kind, centre_id=None, volunteer_id=None, **params):
    """Add a message to a care centre's or a volunteer's inbox (the bell). Stored as a kind plus details, so each
    reader sees it in their own language."""
    c.execute("INSERT INTO inbox (centre_id, volunteer_id, kind, params) VALUES (?,?,?,?)",
              (centre_id, volunteer_id, kind, json.dumps(params, ensure_ascii=False)))


def save_request(res, action, text, language):
    """Create a pending request from a conversation, ignoring the same request made again within 10 minutes."""
    with connect() as c:
        duplicate = c.execute("SELECT id FROM requests WHERE resident_id = ? AND title = ? AND status = 'pending'"
                              " AND created_at > datetime('now', '-10 minutes')", (res["id"], action["title"])).fetchone()
        if duplicate:
            return {"id": duplicate["id"], "title": action["title"], "duplicate": True}
        cur = c.execute(
            "INSERT INTO requests (centre_id, resident_id, kind, category, title, day, time, people, urgency,"
            " language, original_text, status) VALUES (?,?,?,?,?,?,?,?,?,?,?, 'pending')",
            (res["centre_id"], res["id"], action["kind"], action["category"], action["title"], action.get("day"),
             action.get("time"), action.get("people"), action.get("urgency") or "low", language, text))
        notify(c, "new_request", centre_id=res["centre_id"], who=res["name"], title=action["title"])
        return {"id": cur.lastrowid, "title": action["title"]}


def save_emergency(res, text, language):
    with connect() as c:
        c.execute("INSERT INTO requests (centre_id, resident_id, kind, category, title, urgency, language,"
                  " original_text, status) VALUES (?,?,?,?,?,?,?,?, 'emergency')",
                  (res["centre_id"], res["id"], "event", "other", "Possible emergency", "high", language, text))
        notify(c, "emergency", centre_id=res["centre_id"], who=res["name"], text=text[:140])


# ---------- Gemini Live: real-time voice conversation ----------

@app.get("/api/live/session")
async def live_session(resident_id: int, lang: str = "en", voice: str = "female"):
    """A short-lived Gemini Live connection for the browser, with the resident's context and tools."""
    if not live.enabled():
        raise HTTPException(400, "Gemini Live needs GEMINI_API_KEY")
    _, context = resident_context(resident_id)
    try:
        return await asyncio.to_thread(live.session, context, lang, voice)
    except Exception:
        raise HTTPException(502, live.last_error or "Could not start Gemini Live")


class LiveActionIn(BaseModel):
    resident_id: int
    name: str
    args: dict = {}
    heard: str = ""
    language: str = "en"


@app.get("/api/live/signin")
async def live_signin(mode: str = "centre", lang: str = "en", voice: str = "female"):
    """A Gemini Live session that helps someone fill in the sign-in form by talking, in the same voice as the
    resident's assistant. It can only fill fields and press the button; the page checks everything as usual."""
    if not live.enabled():
        raise HTTPException(503, "Gemini Live is not set up")
    with connect() as c:
        homes = [f"{i}. {r['name'].replace(' (demo)', '')} in {r['city']}"
                 for i, r in enumerate(c.execute("SELECT name, city FROM centres ORDER BY id"), 1)]
    try:
        return await asyncio.to_thread(live.signin_session, mode, homes, lang, voice)
    except Exception:
        raise HTTPException(502, live.last_error or "Could not start Gemini Live")


@app.post("/api/live/action")
def live_action(body: LiveActionIn):
    """Carry out a tool call from Gemini Live: a request, an emergency alert, or weather and news."""
    res, _ = resident_context(body.resident_id)
    if body.name == "check_my_requests":
        with connect() as c:
            items = rows(c.execute(
                "SELECT q.id, q.title, q.day, q.time, q.status, q.rating, (SELECT COUNT(*) FROM participations p"
                " WHERE p.request_id = q.id AND p.status != 'waitlist') AS joined FROM requests q"
                " WHERE q.resident_id = ? ORDER BY q.id DESC LIMIT 6", (res["id"],)))
        for q in items:
            q["status"] = ("a volunteer is coming" if q["status"] == "approved" and q["joined"]
                           else STATUS_WORDS.get(q["status"], q["status"]))
            q["rated"] = {3: "good", 2: "okay", 1: "not good"}.get(q.pop("rating"), "not rated yet")
            q.pop("joined")
        return {"requests": items or "none yet"}
    if body.name == "rate_visit":
        rating = {"good": 3, "okay": 2, "not_good": 1}.get(str(body.args.get("rating")))
        which = str(body.args.get("which", "")).lower()
        with connect() as c:
            done = rows(c.execute("SELECT * FROM requests WHERE resident_id = ? AND status IN ('approved', 'completed')"
                                  " ORDER BY (rating IS NULL) DESC, id DESC", (res["id"],)))
            match = [q for q in done if which and any(w in q["title"].lower() for w in which.split() if len(w) > 3)]
            target = (match or done or [None])[0]
            if not rating or not target:
                return {"error": "Nothing to rate yet." if not target else "Rating must be good, okay or not_good."}
            save_rating(c, target["id"], res["id"], rating, body.args.get("comment"))
        return {"result": f"Saved: {target['title']} was {body.args.get('rating').replace('_', ' ')}. The centre and volunteer will see it."}
    if body.name in ("get_weather", "get_news"):
        try:
            if body.name == "get_weather":
                return info.weather(body.args.get("city"), res["city_id"])
            return info.news(body.args.get("topic"), body.args.get("city"), res["city_id"], body.language)
        except LookupError as e:
            return {"error": str(e)}
        except Exception as e:  # offline or the service is down: say so rather than guess
            return {"error": f"Couldn't reach the {body.name[4:]} service right now ({type(e).__name__}). Say so kindly."}
    if body.name == "report_emergency":
        save_emergency(res, body.heard or str(body.args.get("what_happened", "")), body.language)
        return {"result": "The care centre staff have been alerted and are coming."}
    if body.name == "create_request":
        a = ai._clean({**body.args, "emergency": False, "unclear": False})
        action = {"kind": a["kind"] or "event", "category": a["category"] or "conversation",
                  "title": a["title"] or "Help requested", "day": a["day"], "time": a["time"],
                  "people": a["people"], "urgency": a["urgency"] or "low"}
        created = save_request(res, action, body.heard or action["title"], body.language)
        return {"result": "Sent to the care centre for approval." if not created.get("duplicate")
                else "This was already sent to the centre a moment ago.", "request": created}
    raise HTTPException(400, f"Unknown action {body.name}")


@app.post("/api/chat")
async def chat_turn(body: ChatIn):
    """Free conversation with the resident. Creates a request only after they agree to it."""
    text = body.text.strip()
    if len(text) < 2:
        return {"heard": False, "reply": parser.msg(body.language, "not_heard")}
    res, context = resident_context(body.resident_id)
    result = await asyncio.to_thread(ai.chat, text, body.history, context, body.language, body.force_language)
    if result is None:
        return {"fallback": True}  # AI unavailable: the screen uses the step-by-step basic mode instead
    created = None
    if result["emergency"]:
        save_emergency(res, text, result["language"])
    elif result["action"]:
        created = save_request(res, result["action"], text, result["language"])
    return {"heard": True, "reply": result["reply"], "language": result["language"], "emergency": result["emergency"],
            "awaiting_confirmation": result["awaiting_confirmation"], "created": created}


@app.post("/api/yesno")
def yes_no(body: ReplyIn):
    if parser.is_no(body.text):
        return {"answer": "no"}
    if parser.is_yes(body.text):
        return {"answer": "yes"}
    return {"answer": "unclear"}


# ---------- Sign-in ----------
# Centre managers and volunteers sign in with their phone number and a PIN.
# A resident never signs in: centre staff set up the resident's phone once with the centre's PIN.

def session_of(authorization):
    token = (authorization or "").removeprefix("Bearer ").strip()
    if not token:
        return None
    with connect() as c:
        s = c.execute("SELECT s.*, a.centre_id, a.volunteer_id FROM sessions s JOIN accounts a ON a.id = s.account_id"
                      " WHERE s.token = ?", (token,)).fetchone()
        return dict(s) if s else None


def require(authorization, role):
    s = session_of(authorization)
    if not s:
        raise HTTPException(401, "Please sign in again.")
    if s["role"] != role:
        raise HTTPException(403, f"Sign in as a {'care centre' if role == 'centre' else role} to do this.")
    return s


def own_request(c, rid, session):
    req = c.execute("SELECT * FROM requests WHERE id = ?", (rid,)).fetchone()
    if not req:
        raise HTTPException(404)
    if req["centre_id"] != session["centre_id"]:
        raise HTTPException(403, "This request belongs to another centre.")
    return req


def new_session(c, account_id, role, resident_id=None):
    token = secrets.token_urlsafe(24)
    c.execute("INSERT INTO sessions (token, account_id, role, resident_id) VALUES (?,?,?,?)",
              (token, account_id, role, resident_id))
    return token


@app.get("/api/locations")
def locations():
    return STATES


@app.get("/api/ngos")
def ngos():
    return {"ngos": NGOS, "not_student": NOT_STUDENT}


class LoginIn(BaseModel):
    role: str                        # centre | volunteer
    pin: str
    phone: Optional[str] = None      # volunteers sign in with their phone
    centre_id: Optional[int] = None  # centres can simply choose their care home from the list


@app.post("/api/login")
def login(body: LoginIn):
    with connect() as c:
        if body.role == "centre" and body.centre_id:
            acc = c.execute("SELECT * FROM accounts WHERE role = 'centre' AND centre_id = ?", (body.centre_id,)).fetchone()
        else:
            acc = c.execute("SELECT * FROM accounts WHERE phone = ? AND role = ?", (digits(body.phone), body.role)).fetchone()
        if not acc or not check_pin(body.pin.strip(), acc["pin_hash"]):
            raise HTTPException(401, "That PIN doesn't match. Please check it and try again." if body.centre_id
                            else "That phone number and PIN don't match.")
        token = new_session(c, acc["id"], acc["role"])
    return {"token": token, **me(f"Bearer {token}")}


class RegisterIn(BaseModel):
    name: str
    college: str                # a college, or "Not a student"
    phone: str
    pin: str
    city_id: str
    ngo: str = "Not applicable"  # an organisation they volunteer through, or "Not applicable"


@app.post("/api/register")
def register(body: RegisterIn):
    name, college, phone, pin = body.name.strip(), body.college.strip(), digits(body.phone), body.pin.strip()
    ngo = body.ngo.strip()[:80] or "Not applicable"
    if len(name) < 2 or len(college) < 2:
        raise HTTPException(400, "Please enter your name and college.")
    if len(phone) != 10:
        raise HTTPException(400, "Please enter a 10-digit phone number.")
    if not (pin.isdigit() and len(pin) == 4):
        raise HTTPException(400, "Choose a 4-digit PIN.")
    if body.city_id not in CITY_TO_STATE:
        raise HTTPException(400, "Please choose your city.")
    with connect() as c:
        if c.execute("SELECT 1 FROM accounts WHERE phone = ?", (phone,)).fetchone():
            raise HTTPException(400, "This phone number already has an account. Sign in instead.")
        vid = c.execute("INSERT INTO volunteers (name, college, verified, phone, city_id, ngo) VALUES (?,?,0,?,?,?)",
                        (name, college, phone, body.city_id, ngo)).lastrowid
        aid = c.execute("INSERT INTO accounts (role, phone, pin_hash, volunteer_id) VALUES ('volunteer',?,?,?)",
                        (phone, hash_pin(pin), vid)).lastrowid
        token = new_session(c, aid, "volunteer")
    return {"token": token, **me(f"Bearer {token}")}


class DeviceIn(BaseModel):
    resident_id: int


@app.post("/api/resident-device")
def resident_device(body: DeviceIn, authorization: Optional[str] = Header(None)):
    """Centre staff, signed in, set up this phone for one of their residents."""
    s = require(authorization, "centre")
    with connect() as c:
        res = c.execute("SELECT * FROM residents WHERE id = ?", (body.resident_id,)).fetchone()
        if not res or res["centre_id"] != s["centre_id"]:
            raise HTTPException(403, "This resident lives at another centre.")
        token = new_session(c, s["account_id"], "resident", res["id"])
    return {"token": token, **me(f"Bearer {token}")}


class LanguageIn(BaseModel):
    language: str


@app.post("/api/resident-language")
def resident_language(body: LanguageIn, authorization: Optional[str] = Header(None)):
    """The resident chose a language on their screen: news from the centre is written in it from now on."""
    s = require(authorization, "resident")
    if body.language not in ("te", "hi", "en"):
        raise HTTPException(400, "Unknown language")
    with connect() as c:
        c.execute("UPDATE residents SET language = ? WHERE id = ?", (body.language, s["resident_id"]))
    return {"ok": True}


@app.get("/api/me")
def me(authorization: Optional[str] = Header(None)):
    s = session_of(authorization)
    if not s:
        raise HTTPException(401, "Not signed in")
    with connect() as c:
        if s["role"] == "volunteer":
            who = c.execute("SELECT name, city_id FROM volunteers WHERE id = ?", (s["volunteer_id"],)).fetchone()
        elif s["role"] == "resident":
            who = c.execute("SELECT r.name, c.city_id FROM residents r JOIN centres c ON c.id = r.centre_id"
                            " WHERE r.id = ?", (s["resident_id"],)).fetchone()
        else:
            who = c.execute("SELECT name, city_id FROM centres WHERE id = ?", (s["centre_id"],)).fetchone()
    return {"role": s["role"], "name": who["name"], "city_id": who["city_id"], "centre_id": s["centre_id"],
            "volunteer_id": s["volunteer_id"], "resident_id": s["resident_id"]}


@app.post("/api/logout")
def logout(authorization: Optional[str] = Header(None)):
    token = (authorization or "").removeprefix("Bearer ").strip()
    with connect() as c:
        c.execute("DELETE FROM sessions WHERE token = ?", (token,))
    return {"ok": True}


@app.get("/api/demo-accounts")
def demo_accounts():
    """Phone numbers the demo sign-in screen lists. All demo accounts use the same PIN."""
    with connect() as c:
        centres_ = rows(c.execute("SELECT id, name, phone, city FROM centres ORDER BY id"))
        for ce in centres_:
            ce["residents"] = [r[0] for r in c.execute("SELECT name FROM residents WHERE centre_id = ? ORDER BY id", (ce["id"],))]
        vols = rows(c.execute("SELECT v.name, v.phone, v.verified, v.college, v.city_id FROM volunteers v"
                              " JOIN accounts a ON a.volunteer_id = v.id ORDER BY v.id LIMIT 12"))
    return {"pin": DEMO_PIN, "centres": centres_, "volunteers": vols}


# ---------- Residents and centres ----------

@app.get("/api/centres")
def centres(state: Optional[str] = None, city: Optional[str] = None):
    sql, args = "SELECT * FROM centres WHERE 1=1", []
    if state:
        sql += " AND state = ?"
        args.append(state)
    if city:
        sql += " AND city_id = ?"
        args.append(city)
    with connect() as c:
        return rows(c.execute(sql + " ORDER BY id", args))


@app.get("/api/residents")
def residents(centre_id: Optional[int] = None):
    sql = "SELECT r.*, c.name AS centre FROM residents r JOIN centres c ON c.id = r.centre_id"
    with connect() as c:
        if centre_id:
            return rows(c.execute(sql + " WHERE r.centre_id = ? ORDER BY r.id", (centre_id,)))
        return rows(c.execute(sql + " ORDER BY r.id"))


class RequestIn(BaseModel):
    resident_id: int
    kind: str
    category: str
    title: str
    day: Optional[str] = None
    time: Optional[str] = None
    people: Optional[int] = None
    urgency: str = "low"
    language: str = "en"
    text: str
    emergency: bool = False


@app.post("/api/requests")
def create_request(body: RequestIn):
    with connect() as c:
        res = c.execute("SELECT * FROM residents WHERE id = ?", (body.resident_id,)).fetchone()
        if not res:
            raise HTTPException(404, "Resident not found")
        status = "emergency" if body.emergency else "pending"
        cur = c.execute(
            "INSERT INTO requests (centre_id, resident_id, kind, category, title, day, time, people, urgency,"
            " language, original_text, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (res["centre_id"], body.resident_id, body.kind or "event", body.category or "conversation",
             body.title or "Help needed", body.day, body.time, body.people, body.urgency, body.language,
             body.text, status))
        if status == "emergency":
            notify(c, "emergency", centre_id=res["centre_id"], who=res["name"], text=body.text[:140])
        else:
            notify(c, "new_request", centre_id=res["centre_id"], who=res["name"], title=body.title or "Help needed")
        return {"id": cur.lastrowid, "status": status}


@app.get("/api/requests")
def list_requests(centre_id: Optional[int] = None, resident_id: Optional[int] = None):
    sql = ("SELECT q.*, r.name AS resident, v.name AS suggested_by_name,"
           " (SELECT COUNT(*) FROM participations p WHERE p.request_id = q.id AND p.status != 'waitlist') AS joined,"
           " (SELECT COUNT(*) FROM participations p WHERE p.request_id = q.id AND p.status = 'waitlist') AS waitlisted"
           " FROM requests q LEFT JOIN residents r ON r.id = q.resident_id"
           " LEFT JOIN volunteers v ON v.id = q.suggested_by WHERE 1=1")
    args = []
    if centre_id:
        sql += " AND q.centre_id = ?"
        args.append(centre_id)
    if resident_id:
        sql += " AND q.resident_id = ?"
        args.append(resident_id)
    sql += " ORDER BY CASE q.status WHEN 'emergency' THEN 0 WHEN 'pending' THEN 1 ELSE 2 END, q.id DESC"
    with connect() as c:
        return rows(c.execute(sql, args))


class ApproveIn(BaseModel):
    volunteer_limit: int = 2


@app.post("/api/requests/{rid}/approve")
def approve(rid: int, body: ApproveIn, authorization: Optional[str] = Header(None)):
    s = require(authorization, "centre")
    limit = max(1, min(body.volunteer_limit, 50))
    with connect() as c:
        req = own_request(c, rid, s)
        c.execute("UPDATE requests SET status = 'approved', volunteer_limit = ? WHERE id = ?", (limit, rid))
        if req["suggested_by"]:
            c.execute("INSERT INTO points (volunteer_id, amount, reason) VALUES (?,?,?)",
                      (req["suggested_by"], POINTS_PER_SUGGESTION, f"Suggested need approved: {req['title']}"))
            notify(c, "suggestion_approved", volunteer_id=req["suggested_by"], title=req["title"], points=POINTS_PER_SUGGESTION)
    return {"ok": True}


@app.post("/api/requests/{rid}/reject")
def reject(rid: int, authorization: Optional[str] = Header(None)):
    s = require(authorization, "centre")
    with connect() as c:
        own_request(c, rid, s)
        c.execute("UPDATE requests SET status = 'rejected' WHERE id = ?", (rid,))
    return {"ok": True}


@app.get("/api/requests/{rid}/volunteers")
def request_volunteers(rid: int, authorization: Optional[str] = Header(None)):
    """Who joined a request, with their phone so the centre can call them. Only the centre that owns the
    request can see this, and only for volunteers who joined it."""
    s = require(authorization, "centre")
    with connect() as c:
        own_request(c, rid, s)
        return rows(c.execute("SELECT p.*, v.name, v.college, v.phone, v.verified, v.city_id, v.ngo FROM participations p"
                              " JOIN volunteers v ON v.id = p.volunteer_id WHERE p.request_id = ?"
                              " ORDER BY p.id", (rid,)))


class CheckInIn(BaseModel):
    hours: float = 2


@app.post("/api/participations/{pid}/checkin")
def check_in(pid: int, body: CheckInIn, authorization: Optional[str] = Header(None)):
    s = require(authorization, "centre")
    with connect() as c:
        p = c.execute("SELECT p.*, q.kind, q.title FROM participations p JOIN requests q ON q.id = p.request_id"
                      " WHERE p.id = ?", (pid,)).fetchone()
        if p:
            own_request(c, p["request_id"], s)
        if not p or p["status"] != "confirmed":
            raise HTTPException(400, "Only confirmed volunteers can be checked in")
        hours = max(0.5, min(body.hours, 12))
        c.execute("UPDATE participations SET status = 'checked_in', hours = ? WHERE id = ?", (hours, pid))
        amount = POINTS_PER_NEED if p["kind"] == "need" else int(hours * POINTS_PER_HOUR)
        c.execute("INSERT INTO points (volunteer_id, amount, reason) VALUES (?,?,?)",
                  (p["volunteer_id"], amount, f"{p['title']} ({hours:g} hours)"))
        notify(c, "checked_in", volunteer_id=p["volunteer_id"], title=p["title"], points=amount, hours=hours)
    return {"ok": True, "points": amount}


RATE_ASK = {"te": "{title} ఎలా జరిగింది? బాగుంది, పరవాలేదు, లేదా బాగోలేదు అని చెప్పండి.",
            "hi": "{title} कैसा रहा? अच्छा, ठीक-ठाक, या अच्छा नहीं, बताइए।",
            "en": "How was {title}? Tell us: good, okay, or not good."}


@app.post("/api/requests/{rid}/complete")
def complete(rid: int, authorization: Optional[str] = Header(None)):
    s = require(authorization, "centre")
    with connect() as c:
        req = own_request(c, rid, s)
        c.execute("UPDATE requests SET status = 'completed' WHERE id = ?", (rid,))
        if req["resident_id"] and req["status"] != "emergency" and req["rating"] is None:
            res = c.execute("SELECT language FROM residents WHERE id = ?", (req["resident_id"],)).fetchone()
            c.execute("INSERT INTO notifications (resident_id, message) VALUES (?,?)", (req["resident_id"],
                      RATE_ASK.get(res["language"], RATE_ASK["en"]).format(title=req["title"])))
    return {"ok": True}


class RatingIn(BaseModel):
    rating: int                 # 3 good, 2 okay, 1 not good
    text: Optional[str] = None  # anything else they said


def save_rating(c, rid, resident_id, rating, text=None):
    req = c.execute("SELECT * FROM requests WHERE id = ?", (rid,)).fetchone()
    if not req or req["resident_id"] != resident_id:
        raise HTTPException(404, "Request not found")
    if req["status"] not in ("approved", "completed"):
        raise HTTPException(400, "This can be rated after the visit")
    if rating not in (1, 2, 3):
        raise HTTPException(400, "Rating must be 1, 2 or 3")
    c.execute("UPDATE requests SET rating = ?, feedback = COALESCE(?, feedback) WHERE id = ?",
              (rating, (text or "").strip() or None, rid))
    who = c.execute("SELECT name FROM residents WHERE id = ?", (resident_id,)).fetchone()["name"]
    notify(c, "rated", centre_id=req["centre_id"], who=who, title=req["title"], rating=rating)
    for v in c.execute("SELECT volunteer_id FROM participations WHERE request_id = ? AND status = 'checked_in'", (rid,)):
        notify(c, "visit_rated", volunteer_id=v[0], title=req["title"], rating=rating)
    return dict(req)


@app.post("/api/requests/{rid}/rating")
def rate(rid: int, body: RatingIn, authorization: Optional[str] = Header(None)):
    """The resident taps a face (or tells the assistant) to say how a visit went."""
    s = require(authorization, "resident")
    with connect() as c:
        save_rating(c, rid, s["resident_id"], body.rating, body.text)
    return {"ok": True}


@app.post("/api/requests/{rid}/feedback")
def feedback(rid: int, body: ReplyIn):
    with connect() as c:
        c.execute("UPDATE requests SET feedback = ? WHERE id = ?", (body.text.strip(), rid))
    return {"ok": True}


@app.get("/api/inbox")
def inbox(authorization: Optional[str] = Header(None)):
    """The bell: the newest 30 messages for whoever is signed in, with how many are unread."""
    s = session_of(authorization)
    if not s:
        raise HTTPException(401, "Please sign in again.")
    with connect() as c:
        if s["role"] == "resident":
            items = rows(c.execute("SELECT id, message, read, created_at FROM notifications WHERE resident_id = ?"
                                   " ORDER BY id DESC LIMIT 30", (s["resident_id"],)))
        else:
            column, value = ("centre_id", s["centre_id"]) if s["role"] == "centre" else ("volunteer_id", s["volunteer_id"])
            items = rows(c.execute(f"SELECT id, kind, params, read, created_at FROM inbox WHERE {column} = ?"
                                   " ORDER BY id DESC LIMIT 30", (value,)))
            for i in items:
                i["params"] = json.loads(i["params"])
    return {"items": items, "unread": sum(1 for i in items if not i["read"])}


@app.post("/api/inbox/read")
def inbox_read(authorization: Optional[str] = Header(None)):
    s = session_of(authorization)
    if not s:
        raise HTTPException(401, "Please sign in again.")
    with connect() as c:
        if s["role"] == "resident":
            c.execute("UPDATE notifications SET read = 1 WHERE resident_id = ?", (s["resident_id"],))
        elif s["role"] == "centre":
            c.execute("UPDATE inbox SET read = 1 WHERE centre_id = ?", (s["centre_id"],))
        else:
            c.execute("UPDATE inbox SET read = 1 WHERE volunteer_id = ?", (s["volunteer_id"],))
    return {"ok": True}


@app.get("/api/notifications/{resident_id}")
def notifications(resident_id: int):
    with connect() as c:
        items = rows(c.execute("SELECT * FROM notifications WHERE resident_id = ? AND seen = 0", (resident_id,)))
        c.execute("UPDATE notifications SET seen = 1 WHERE resident_id = ?", (resident_id,))
        return items


# ---------- Volunteers ----------

@app.get("/api/volunteers")
def volunteers():
    with connect() as c:
        return rows(c.execute("SELECT v.*, COALESCE((SELECT SUM(amount) FROM points WHERE volunteer_id = v.id), 0)"
                              " AS points FROM volunteers v ORDER BY v.id"))


@app.get("/api/feed")
def feed(volunteer_id: int = 0, state: Optional[str] = None, city: Optional[str] = None):
    sql = ("SELECT q.*, c.name AS centre, c.address, c.phone, c.verified AS centre_verified, c.kind AS centre_kind,"
           " c.city_id, c.state,"
           " (SELECT COUNT(*) FROM participations p WHERE p.request_id = q.id AND p.status != 'waitlist') AS joined,"
           " (SELECT status FROM participations p WHERE p.request_id = q.id AND p.volunteer_id = ?) AS my_status"
           " FROM requests q JOIN centres c ON c.id = q.centre_id WHERE q.status = 'approved'")
    args = [volunteer_id]
    if state:
        sql += " AND c.state = ?"
        args.append(state)
    if city:
        sql += " AND c.city_id = ?"
        args.append(city)
    with connect() as c:
        return rows(c.execute(sql + " ORDER BY q.id DESC", args))


@app.post("/api/requests/{rid}/join")
def join(rid: int, authorization: Optional[str] = Header(None)):
    s = require(authorization, "volunteer")
    with connect() as c:
        vol = c.execute("SELECT * FROM volunteers WHERE id = ?", (s["volunteer_id"],)).fetchone()
        req = c.execute("SELECT * FROM requests WHERE id = ?", (rid,)).fetchone()
        if not vol or not req:
            raise HTTPException(404)
        if not vol["verified"]:
            raise HTTPException(403, "Your ID is still being verified. You can join once it is approved.")
        if req["status"] != "approved":
            raise HTTPException(400, "This request is not open")
        if c.execute("SELECT 1 FROM participations WHERE request_id = ? AND volunteer_id = ?",
                     (rid, vol["id"])).fetchone():
            raise HTTPException(400, "You have already joined this")
        joined = c.execute("SELECT COUNT(*) FROM participations WHERE request_id = ? AND status != 'waitlist'",
                           (rid,)).fetchone()[0]
        status = "confirmed" if joined < (req["volunteer_limit"] or 1) else "waitlist"
        c.execute("INSERT INTO participations (request_id, volunteer_id, status) VALUES (?,?,?)",
                  (rid, vol["id"], status))
        centre = c.execute("SELECT name FROM centres WHERE id = ?", (req["centre_id"],)).fetchone()["name"]
        notify(c, "volunteer_joined", centre_id=req["centre_id"], name=vol["name"], title=req["title"], status=status)
        notify(c, "you_joined", volunteer_id=vol["id"], title=req["title"], centre=centre, status=status,
               day=req["day"], time=req["time"])
        if status == "confirmed" and req["resident_id"]:
            res = c.execute("SELECT language FROM residents WHERE id = ?", (req["resident_id"],)).fetchone()
            message = parser.msg(res["language"], "joined", name=vol["name"], when=parser.when(dict(req)))
            c.execute("INSERT INTO notifications (resident_id, message) VALUES (?,?)", (req["resident_id"], message))
    return {"status": status}


class SuggestIn(BaseModel):
    centre_id: int
    text: str


@app.post("/api/suggestions")
def suggest(body: SuggestIn, authorization: Optional[str] = Header(None)):
    s = require(authorization, "volunteer")
    text = body.text.strip()
    if len(text) < 4:
        raise HTTPException(400, "Please describe the need")
    parsed = parser.parse(text, "en")
    # A volunteer suggestion is always a need; keep their own words as the title.
    category = parsed.get("category") if parsed.get("kind") == "need" else "other"
    title = text[0].upper() + text[1:80]
    with connect() as c:
        cur = c.execute(
            "INSERT INTO requests (centre_id, suggested_by, kind, category, title, people, urgency, language,"
            " original_text, status) VALUES (?,?,?,?,?,?,?,?,?, 'pending')",
            (body.centre_id, s["volunteer_id"], "need", category, title, parsed.get("people"),
             parsed.get("urgency", "low"), parsed["language"], text))
        who = c.execute("SELECT name FROM volunteers WHERE id = ?", (s["volunteer_id"],)).fetchone()["name"]
        notify(c, "suggestion", centre_id=body.centre_id, who=who, title=title)
        return {"id": cur.lastrowid}


@app.get("/api/volunteers/{vid}")
def profile(vid: int):
    with connect() as c:
        vol = c.execute("SELECT * FROM volunteers WHERE id = ?", (vid,)).fetchone()
        if not vol:
            raise HTTPException(404)
        history = rows(c.execute("SELECT * FROM points WHERE volunteer_id = ? ORDER BY id DESC", (vid,)))
        joined = rows(c.execute("SELECT p.status, q.title, q.day, q.time, q.rating, c.name AS centre FROM participations p"
                                " JOIN requests q ON q.id = p.request_id JOIN centres c ON c.id = q.centre_id"
                                " WHERE p.volunteer_id = ? ORDER BY p.id DESC", (vid,)))
        hours = c.execute("SELECT COALESCE(SUM(hours), 0) FROM participations WHERE volunteer_id = ?",
                          (vid,)).fetchone()[0]
        ratings = {str(r[0]): r[1] for r in c.execute(
            "SELECT q.rating, COUNT(*) FROM participations p JOIN requests q ON q.id = p.request_id"
            " WHERE p.volunteer_id = ? AND p.status = 'checked_in' AND q.rating IS NOT NULL GROUP BY q.rating", (vid,))}
        return {**dict(vol), "points": sum(h["amount"] for h in history), "hours": hours,
                "history": history, "joined": joined, "ratings": ratings}
