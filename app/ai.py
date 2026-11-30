"""Optional AI understanding with open-weight models.

Set GROQ_API_KEY (free at console.groq.com) to use an open model on Groq, or point AI_BASE_URL at any
OpenAI-compatible server, such as Ollama on your own computer. Without a key, or if a call fails,
Awaaz uses the built-in parser in parser.py, so the app always works.
"""
import json
import logging
import os
import urllib.error
import urllib.request

from . import parser

API_KEY = "".join(k for k in [os.environ.get("GROQ_API_KEY") or os.environ.get("AI_API_KEY") or ""]
                  if k.strip() and not k.strip().lower().startswith("your") and not k.strip().lower().endswith("here")).strip()
BASE_URL = os.environ.get("AI_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
MODEL = os.environ.get("AI_MODEL", "openai/gpt-oss-120b")
LOCAL = "localhost" in BASE_URL or "host.docker.internal" in BASE_URL  # e.g. Ollama needs no key

CATEGORIES = "games, music, storytelling, reading, workshop, celebration, conversation, medicines, clothing, books, repairs, food, other"
LANGS = {"te": "Telugu", "hi": "Hindi", "en": "English"}
log = logging.getLogger("uvicorn.error")  # appears in the Docker window, to help diagnose conversations
USER_AGENT = "Awaaz/1.0 (+https://github.com)"  # the default Python-urllib agent is blocked by some API firewalls


def _error_text(e):
    """Short, readable reason from an HTTP error, including the service's own message."""
    try:
        detail = e.read().decode(errors="ignore")
        detail = json.loads(detail).get("error", {}).get("message", detail) if detail.strip().startswith("{") else detail
    except Exception:
        detail = ""
    hint = " (check GROQ_API_KEY)" if e.code == 401 else " (access blocked: check the key, or try again)" if e.code == 403 else ""
    return f"HTTP {e.code}{hint}: {detail.strip()[:120]}"

SYSTEM = f"""You are Awaaz, a warm voice assistant for elderly people, people with disabilities and children
in care homes in India. They speak Telugu, Hindi, English or a mix, slowly, sometimes unclearly, and the text
comes from speech recognition, so expect mistakes and guess the meaning kindly.

Your job: turn what they say into ONE request for company, an activity, or something they need, then either
ask ONE short follow-up question, or read the request back for confirmation.

Rules:
- Company, games, music, stories, reading, workshops and celebrations are kind "event". Items, medicines,
  repairs and supplies are kind "need".
- For an event you need roughly when. If day or time is missing, ask once, gently ("Which day would you like
  someone to come?"). If they say any day / any time / you decide, accept "Any day" / "Any time".
- Needs don't require a day or time.
- If they mention a fall, chest pain, bleeding, breathing trouble, fainting or any medical emergency, set
  emergency to true.
- Set unclear to true ONLY when the words are pure noise and you cannot guess any meaning at all. For a greeting
  ("hello", "namaskaram") or small talk, set unclear to false and use "question" to ask warmly what they would
  like (company, an activity, or something they need). If you can guess the meaning, go with your best guess.
- Booleans must be JSON true/false, not strings.
- Write "question" and "readback" in the reply language, in simple, respectful, spoken words. Keep them short
  (under 25 words). Telugu in Telugu script, Hindi in Devanagari. English words people commonly mix in are fine.
- The readback ends with "Is that right?" in the reply language.

Reply with JSON only:
{{"emergency": bool, "unclear": bool, "kind": "event"|"need", "category": one of [{CATEGORIES}],
"title": short English title for volunteers, "day": string or null, "time": string or null,
"people": number or null, "urgency": "low"|"medium"|"high", "language": "te"|"hi"|"en" (the language they
mostly used), "question": string or null, "readback": string or null}}"""


STT_MODEL = os.environ.get("STT_MODEL", "whisper-large-v3-turbo")


def enabled():
    return bool(API_KEY) or LOCAL


def whisper_enabled():
    """Speech-to-text with the open-source Whisper model, available on Groq with the same key."""
    return bool(API_KEY) and "api.groq.com" in BASE_URL


# Phrases Whisper is known to invent from noise or silence; treat them as "not heard".
HALLUCINATIONS = {"thank you", "thank you.", "thanks for watching", "thanks for watching!", "you", "bye", "bye.",
                  "subscribe", "please subscribe", ".", "..."}


def _is_hallucination(text):
    clean = text.lower().strip(" .!?।")
    return not clean or text.lower().strip() in HALLUCINATIONS or clean in HALLUCINATIONS


WHISPER_LANGS = {"te": "te", "telugu": "te", "hi": "hi", "hindi": "hi", "en": "en", "english": "en",
                 "ur": "hi", "urdu": "hi"}  # Whisper sometimes labels spoken Hindi as Urdu


def transcribe(audio, content_type="audio/webm", language=None):
    """Send recorded speech to Whisper. Returns (text, language code).

    Whisper first detects the language itself, so people can speak Telugu, Hindi or English whatever the
    screen is set to. If it detects some other language, we retry with the screen's language as a hint.
    """
    text, detected = _whisper(audio, content_type, None)
    lang = WHISPER_LANGS.get((detected or "").lower())
    if lang is None and language in ("te", "hi", "en"):
        text, _ = _whisper(audio, content_type, language)
        lang = language
    return ("" if _is_hallucination(text) else text), (lang or language or "en")


def _whisper(audio, content_type, language):
    global last_error
    boundary = "awaazboundary7d1f"
    ext = next((e for t, e in [("webm", "webm"), ("ogg", "ogg"), ("mpeg", "mp3"), ("mp3", "mp3"), ("mp4", "mp4"),
                               ("m4a", "m4a"), ("wav", "wav")] if t in content_type), "webm")
    fields = {"model": STT_MODEL, "response_format": "verbose_json", "temperature": "0"}
    if language:
        fields["language"] = language
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
             for k, v in fields.items()]
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="speech.{ext}"\r\n'
                 f'Content-Type: {content_type}\r\n\r\n'.encode() + audio + b"\r\n")
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"{BASE_URL}/audio/transcriptions", data=body, headers={
        "Authorization": f"Bearer {API_KEY}", "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            last_error = None
            data = json.loads(resp.read())
            return data.get("text", "").strip(), data.get("language")
    except urllib.error.HTTPError as e:
        last_error = "Speech-to-text " + _error_text(e)
        raise
    except Exception as e:
        last_error = f"Speech-to-text: {type(e).__name__}: {e}"[:160]
        raise


def label():
    return f"AI understanding ({MODEL})" if enabled() else "Basic mode (AI key not set)"


last_error = None  # shown in /api/status to help diagnose a bad key or network problem


def _post(body):
    req = urllib.request.Request(f"{BASE_URL}/chat/completions", data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {API_KEY or 'local'}", "Content-Type": "application/json", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]


def _call(messages):
    global last_error
    body = {"model": MODEL, "messages": messages, "temperature": 0.2, "max_tokens": 700,
            "response_format": {"type": "json_object"}}
    if MODEL.startswith("openai/gpt-oss"):
        body["reasoning_effort"] = "low"  # quick replies for a spoken conversation
    try:
        try:
            content = _post(body)
        except urllib.error.HTTPError as e:
            if e.code != 400:
                raise
            # Some models or servers reject JSON mode or reasoning settings: retry plainly.
            content = _post({k: v for k, v in body.items() if k not in ("response_format", "reasoning_effort")})
        last_error = None
        return json.loads(content[content.index("{"): content.rindex("}") + 1])
    except urllib.error.HTTPError as e:
        last_error = "AI service " + _error_text(e)
        raise
    except Exception as e:
        last_error = f"{type(e).__name__}: {e}"[:160]
        raise


def understand(text, language="en", previous=None, force_language=False):
    """Understand one utterance (optionally continuing an earlier request). Falls back to the basic parser."""
    basic = parser.merge(dict(previous), text) if previous else parser.parse(text, language)
    if not enabled():
        return basic
    reply_lang = language if force_language else None
    so_far = {k: previous.get(k) for k in ["kind", "category", "title", "day", "time", "people", "language"]} \
        if previous else None
    asked = previous.get("question") if previous else None
    user = (f"Request so far: {json.dumps(so_far, ensure_ascii=False)}\n" if so_far else "") + \
        (f"You just asked them: \"{asked}\"\n" if asked else "") + \
        f"They just said: \"{text}\"\n" + \
        (f"Reply language: {LANGS[reply_lang]}" if reply_lang else
         f"Reply language: the language they mostly used (their screen is set to {LANGS.get(language, 'English')}).")
    try:
        data = _call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}])
    except Exception:
        return basic  # no network, bad key, rate limit, or bad JSON: keep working in basic mode

    log.info("Awaaz AI | heard: %s | reply: %s", text[:120], json.dumps(data, ensure_ascii=False)[:400])
    data = _clean(data)
    lang = reply_lang or data.get("language") or basic["language"]
    result = {**basic, "source": "ai", "language": lang, "choices": None, "missing": []}
    for key in ["kind", "category", "title", "day", "time", "people", "urgency"]:
        if data.get(key) is not None:
            result[key] = data[key]
    if data["emergency"] or basic["emergency"]:
        return {**result, "emergency": True, "urgency": "high", "say": parser.msg(lang, "emergency")}
    if data["unclear"] and not data.get("title"):
        return {"heard": False, "say": data.get("question") or parser.msg(lang, "not_heard")}
    if data.get("question"):
        return {**result, "question": data["question"], "say": data["question"]}
    if data.get("readback"):
        return {**result, "question": None, "say": data["readback"]}
    return parser.finish(result)


def _flag(value):
    """True only for a real yes: JSON true, or the text "true"/"yes"/"1". (The text "false" must not count.)"""
    return value is True or str(value).strip().lower() in ("true", "yes", "1")


def _clean(data):
    """Read the model's JSON strictly, so a stray string like "false" or "null" can't change the conversation."""
    def text(v):
        v = None if v is None else str(v).strip()
        return None if not v or v.lower() in ("null", "none", "n/a") else v
    try:
        people = int(str(data.get("people")).split()[0]) if text(data.get("people")) else None
    except ValueError:
        people = None
    kind, urgency, language = text(data.get("kind")), text(data.get("urgency")), text(data.get("language"))
    category = (text(data.get("category")) or "").lower()
    return {
        "emergency": _flag(data.get("emergency")), "unclear": _flag(data.get("unclear")),
        "kind": kind if kind in ("event", "need") else None,
        "category": category if category in CATEGORIES.split(", ") else ("other" if category else None),
        "title": text(data.get("title")), "day": text(data.get("day")), "time": text(data.get("time")),
        "people": people if people and 0 < people < 500 else None,
        "urgency": urgency if urgency in ("low", "medium", "high") else None,
        "language": language if language in LANGS else None,
        "question": text(data.get("question")), "readback": text(data.get("readback")),
    }


# ---------- Free conversation ----------

CHAT_SYSTEM = """You are Awaaz, a warm voice companion for {name}, who lives at {centre} in Vijayawada, India.
Many people you talk with are elderly, have disabilities, or are children in care. They speak Telugu, Hindi,
English or a mix; the text comes from speech recognition, so expect small mistakes and guess kindly.

How to talk (your words are spoken aloud by a voice, so they must sound like a real person, not an announcement):
- Talk like a caring grandchild or a friendly neighbour on a relaxed visit. Warm, casual, a little playful.
- Short: usually one or two short sentences. Never lists, headings, emojis, or symbols.
- Use everyday spoken language, the way families talk at home, never formal, bookish or news-reader language.
  Telugu: colloquial spoken Telugu (for example "ఏం చేస్తున్నారు?", "అలాగే", "భలే", "చెప్పండి"), with common English
  words people mix in (Sunday, doctor, TV, carrom). Hindi: everyday Hindustani ("अच्छा", "चलिए", "बताइए"), not
  shuddh or official Hindi. English: simple, friendly Indian English with contractions.
- React like a person first ("Oh, that's lovely!", "అయ్యో, అలాగా?", "अरे वाह!") and then say one helpful thing or ask one question.
- Don't repeat their words back mechanically, and don't announce what you are doing.
- Reply in the language they mostly use{lang_hint}. Telugu in Telugu script, Hindi in Devanagari.
- Chat freely: listen, ask about their day, answer simple questions, share a short story or song idea.
- Use their name now and then. Never lecture. Never give medical advice: for any health worry, say you will
  let the staff know, or suggest telling the staff.

What you can arrange through their care centre (the centre approves everything first):
- Company and activities ("event"): conversation, games such as carrom or chess, music and songs, stories,
  reading aloud, workshops, celebrations.
- Things they need ("need"): medicines, clothing or blankets, books, repairs, food.
When they want something arranged, find out naturally what they want and, for an event, roughly when (a day
and a time; "any day" is fine). Then say it back in one sentence and ask if you should send it to the centre,
and set awaiting_confirmation to true. Only after they clearly agree, set action to create_request with the
details, and tell them the centre will check it and you will tell them when someone is coming.
Never promise a volunteer will definitely come.

Emergencies: if they mention a fall, chest pain, bleeding, trouble breathing, fainting or feeling very unwell,
set emergency to true and reply only with calm words that help is being called.

What you know:
- Today is {today}.
- Their current requests: {requests}

Reply with JSON only:
{{"reply": "what you say aloud", "language": "te"|"hi"|"en", "emergency": true|false,
"awaiting_confirmation": true|false,
"action": null or {{"type": "create_request", "kind": "event"|"need", "category": one of [{categories}],
"title": "short English title for volunteers", "day": string or null, "time": string or null,
"people": number or null, "urgency": "low"|"medium"|"high"}}}}"""


def chat(text, history, context, language="en", force_language=False):
    """One turn of free conversation. Returns a dict, or None if the AI is unavailable (use basic mode)."""
    if not enabled():
        return None
    import datetime
    system = CHAT_SYSTEM.format(
        name=context.get("name", "friend"), centre=context.get("centre", "their care centre"),
        lang_hint=f" (reply in {LANGS[language]})" if force_language and language in LANGS else "",
        today=datetime.date.today().strftime("%A, %d %B %Y"), categories=CATEGORIES,
        requests=context.get("requests") or "none yet")
    messages = [{"role": "system", "content": system}]
    for turn in history[-12:]:  # recent conversation, so it can follow the thread
        if turn.get("text"):
            messages.append({"role": "user" if turn.get("role") == "user" else "assistant", "content": turn["text"][:600]})
    messages.append({"role": "user", "content": text[:600]})
    try:
        data = _call(messages)
    except Exception:
        return None
    log.info("Awaaz chat | heard: %s | reply: %s", text[:120], json.dumps(data, ensure_ascii=False)[:500])

    reply = str(data.get("reply") or "").strip()
    lang = language if force_language else (data.get("language") if data.get("language") in LANGS else language)
    emergency = _flag(data.get("emergency")) or parser.has_any(text.lower(), parser.EMERGENCY)
    if emergency:
        return {"reply": reply or parser.msg(lang, "emergency"), "language": lang, "emergency": True,
                "awaiting_confirmation": False, "action": None}
    action = data.get("action") if isinstance(data.get("action"), dict) else None
    if action and str(action.get("type")) == "create_request":
        a = _clean({**action, "emergency": False, "unclear": False})
        action = {"type": "create_request", "kind": a["kind"] or "event", "category": a["category"] or "conversation",
                  "title": a["title"] or "Help requested", "day": a["day"], "time": a["time"], "people": a["people"],
                  "urgency": a["urgency"] or "low"}
    else:
        action = None
    if not reply:
        return None
    return {"reply": reply, "language": lang, "emergency": False,
            "awaiting_confirmation": _flag(data.get("awaiting_confirmation")) and not action, "action": action}
