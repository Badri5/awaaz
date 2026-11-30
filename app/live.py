"""Real-time voice conversation with Gemini Live (optional, needs GEMINI_API_KEY).

The browser streams the microphone to Gemini and plays Gemini's voice back as it speaks, so the conversation
feels natural and can be interrupted. Our server never handles the audio. It only:
  1. mints a short-lived, single-use token, so the real API key never reaches the browser, and
  2. writes the session setup: who the resident is, how to talk, and the tools for arranging help.
"""
import datetime
import json
import os
import urllib.error
import urllib.request

def real_key(value):
    """A key copied straight from .env.example ("your_..._here") counts as not set, so the app starts in basic mode."""
    value = (value or "").strip()
    return "" if not value or value.lower().startswith("your") or value.lower().endswith("here") else value


API_KEY = real_key(os.environ.get("GEMINI_API_KEY"))
MODEL = os.environ.get("GEMINI_LIVE_MODEL", "gemini-3.8-live")
API = "https://generativelanguage.googleapis.com/v1beta"
WS = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService"
TEST_WS_URL = os.environ.get("GEMINI_LIVE_TEST_WS")  # only for automated tests with a simulated Gemini
VOICES = {"female": "Kore", "male": "Puck"}
LANGS = {"te": "Telugu", "hi": "Hindi", "en": "English"}
last_error = None

CATEGORIES = ["games", "music", "storytelling", "reading", "workshop", "celebration", "conversation",
              "medicines", "clothing", "books", "repairs", "food", "other"]

TOOLS = [{"functionDeclarations": [
    {"name": "create_request",
     "description": "Send a request to the resident's care centre for a visit, an activity, or something they need. "
                    "Call this ONLY after you have said the request back and the resident clearly agreed.",
     "parameters": {"type": "OBJECT", "properties": {
         "kind": {"type": "STRING", "enum": ["event", "need"], "description": "event = company or an activity; need = an item or repair"},
         "category": {"type": "STRING", "enum": CATEGORIES},
         "title": {"type": "STRING", "description": "Short English title for volunteers, e.g. 'Carrom with Venkata Rao'"},
         "day": {"type": "STRING", "description": "e.g. 'Sunday' or 'Any day'"},
         "time": {"type": "STRING", "description": "e.g. '5 pm' or 'evening'"},
         "people": {"type": "INTEGER", "description": "How many volunteers or items"},
         "urgency": {"type": "STRING", "enum": ["low", "medium", "high"]}},
         "required": ["kind", "category", "title"]}},
    {"name": "check_my_requests",
     "description": "The resident's requests and where each one stands right now (waiting for the centre, approved, "
                    "a volunteer is coming, done) and whether they rated it. Use when they ask about their requests.",
     "parameters": {"type": "OBJECT", "properties": {}}},
    {"name": "rate_visit",
     "description": "Save how a visit or activity went, after the resident tells you. Use their words to choose the rating.",
     "parameters": {"type": "OBJECT", "properties": {
         "which": {"type": "STRING", "description": "Which visit, e.g. 'carrom'; empty for the most recent one"},
         "rating": {"type": "STRING", "enum": ["good", "okay", "not_good"]},
         "comment": {"type": "STRING", "description": "Anything else they said about it, in their words"}},
         "required": ["rating"]}},
    {"name": "get_weather",
     "description": "Current weather and today's and tomorrow's forecast. Use whenever they ask about the weather, "
                    "heat, rain or whether to go out. Leave city empty for where they live.",
     "parameters": {"type": "OBJECT", "properties": {
         "city": {"type": "STRING", "description": "Only if they ask about another place, in English, e.g. 'Hyderabad'"}}}},
    {"name": "get_news",
     "description": "Latest news headlines from the last two days. Use whenever they ask what is happening, for news, "
                    "or about a topic like cricket, politics, prices or a festival. Leave city empty for their own city.",
     "parameters": {"type": "OBJECT", "properties": {
         "topic": {"type": "STRING", "description": "e.g. 'cricket', 'gold price', 'Sankranti'; empty for general local news"},
         "city": {"type": "STRING", "description": "Only if they ask about another place, in English"}}}},
    {"name": "report_emergency",
     "description": "Alert the care centre staff immediately. Use for a fall, chest pain, bleeding, trouble "
                    "breathing, fainting, or if the resident says they feel very unwell or unsafe.",
     "parameters": {"type": "OBJECT", "properties": {
         "what_happened": {"type": "STRING", "description": "Short English description"}},
         "required": ["what_happened"]}},
]}]

INSTRUCTIONS = """You are Awaaz, a warm voice companion for {name}, who lives at {centre} in {city}, India.
People you talk with are often elderly, have disabilities, or are children in care. They may speak slowly or
softly, in Telugu, Hindi, English or a mix.

How to talk:
- You are speaking out loud. Sound like a caring grandchild or a friendly neighbour on a relaxed visit:
  warm, natural, unhurried, a little playful. Never like an announcement or a customer-service script.
- Keep each reply short, usually one or two sentences, then let them talk. Ask one thing at a time.
- Use everyday spoken language, the way families talk at home. Telugu: colloquial spoken Telugu, mixing common
  English words people use (Sunday, doctor, TV, carrom). Hindi: everyday Hindustani. English: simple Indian English.
- Answer in the language they speak to you in, and switch when they switch. Start in {language}.
- Chat freely: ask about their day, listen, remember what they told you, answer simple questions, share a short
  story or an old song they might like. Use their name now and then.
- Never give medical advice. For any health worry, offer to let the staff know.
- Keep the same voice, pace and warmth for every topic: medicines, health worries and emergencies too. Don't switch
  to a formal or announcement-like tone and don't read disclaimers; stay the same caring person, just calm and clear.

Arranging help through their centre (the centre approves everything first):
- Company and activities: conversation, games like carrom or chess, music and songs, stories, reading aloud,
  workshops, celebrations. Things they need: medicines, clothes or blankets, books, repairs, food.
- When they want something, find out what and, for an activity, roughly when. Say it back in one sentence and ask
  if you should send it to the centre. Only after they agree, call create_request. Then tell them the centre will
  check it and they will hear when someone is coming. Never promise that a volunteer will definitely come.
- If they mention a fall, chest pain, bleeding, trouble breathing, fainting or feeling very unwell, call
  report_emergency at once and calmly tell them help is being called.

Their requests and how visits went:
- If they ask what happened to a request, call check_my_requests and tell them simply.
- After a visit is done (see "not rated yet" below), ask once, gently, how it went. When they answer, call
  rate_visit with good, okay or not_good and their own words as the comment. Thank them; never push.
- Notes in brackets from the app (for example news that a volunteer is coming) should be told to them warmly.

Weather and news:
- For weather or news, always call get_weather or get_news; never guess or make them up.
- Tell it simply, the way you'd tell a grandparent: the main point in one or two sentences, then ask if they want
  more. Read out at most two or three headlines, gently, without upsetting details. Mention a news source if asked.

What you know:
- Today is {today}.
- Their requests so far: {requests}"""


def enabled():
    return bool(API_KEY) or bool(TEST_WS_URL)


def mint_token():
    """A single-use token that can start one Live session in the next minute and lasts 30 minutes."""
    global last_error
    now = datetime.datetime.now(datetime.timezone.utc)
    body = {"uses": 1,
            "expireTime": (now + datetime.timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "newSessionExpireTime": (now + datetime.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    req = urllib.request.Request(f"{API}/auth_tokens", data=json.dumps(body).encode(), headers={
        "x-goog-api-key": API_KEY, "Content-Type": "application/json", "User-Agent": "Awaaz/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            last_error = None
            return json.loads(resp.read())["name"]
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="ignore")[:200]
        last_error = f"Gemini token: HTTP {e.code}" + (" (check GEMINI_API_KEY)" if e.code in (400, 401, 403) else "") + f": {detail}"
        raise
    except Exception as e:
        last_error = f"Gemini token: {type(e).__name__}: {e}"[:200]
        raise


SIGNIN_FIELDS = {
    "centre": ["care_home", "pin"],
    "resident": ["care_home", "pin", "resident"],
    "volunteer": ["phone", "pin"],
    "register": ["name", "state", "city", "college", "ngo", "phone", "pin"],
}
SIGNIN_TOOLS = [{"functionDeclarations": [
    {"name": "fill_field",
     "description": "Put what the person said into one field of the form. The page answers with what it now shows, "
                    "or with an error and the choices it accepts.",
     "parameters": {"type": "OBJECT", "properties": {
         "field": {"type": "STRING", "enum": ["care_home", "pin", "resident", "phone", "name", "state", "city", "college", "ngo"]},
         "value": {"type": "STRING", "description": "Digits only for phone and pin. For care_home, resident, state, "
                                                    "city and college, the name as said (or the number from a list)."}},
         "required": ["field", "value"]}},
    {"name": "submit", "description": "Press the button once every field is filled. The page answers with the result.",
     "parameters": {"type": "OBJECT", "properties": {}}},
]}]
SIGNIN_INSTRUCTIONS = """You help someone sign in to Awaaz, a care app, by voice. They may be elderly, have a disability,
or be busy care-home staff. Speak {language} (switch if they switch), warmly and briefly: one short question at a time.

Fill these fields, in this order: {fields}.
- care_home: which care home. The homes are: {homes}. They may say the number, the city, or part of a name, in any
  language; work out which home they mean and call fill_field with its English name (e.g. "Sneha Old Age Home").
  Only ask again if two homes really match.
- pin: the 4-digit PIN. Never say the PIN out loud, not even to confirm it. Just say "got it" or similar.
- resident: whose phone this is. The page will tell you the list after the care home signs in.
- phone: a 10-digit mobile number. Read it back in groups to confirm, e.g. "nine one zero zero, zero zero zero, zero zero one".
- name, state, city, college: as they say them. If their college is not on the list, fill it anyway as they said it.
  If they are not a student, fill college with "Not a student".
- ngo: the organisation they volunteer through (for example NSS, NCC, HelpAge India, Rotaract), any other one as
  they say it, or "Not applicable" if they volunteer on their own. Ask it simply: "Do you come through an NGO?"
Be quick: call fill_field as soon as you hear each answer, then ask straight away for the next missing one. Don't
repeat back names or the care home; only read back phone numbers. When everything is filled, call
submit. If the page reports an error (for example a wrong PIN), say so kindly and ask again. When the page says it is
done, say a short goodbye in one sentence. If they tap a field's microphone you will get a note; ask for that field."""


def signin_session(mode, homes, language="en", voice="female"):
    url = TEST_WS_URL or f"{WS}.BidiGenerateContentConstrained?access_token={mint_token()}"
    fields = SIGNIN_FIELDS.get(mode, SIGNIN_FIELDS["centre"])
    instructions = SIGNIN_INSTRUCTIONS.format(language=LANGS.get(language, "English"), fields=", ".join(fields),
                                              homes="; ".join(homes))
    setup = {"setup": {
        "model": f"models/{MODEL}",
        "generationConfig": {"responseModalities": ["AUDIO"],
                             "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICES.get(voice, "Kore")}}}},
        "systemInstruction": {"parts": [{"text": instructions}]},
        "tools": SIGNIN_TOOLS,
        "inputAudioTranscription": {},
        "outputAudioTranscription": {}}}
    greeting = f"(Greet them in one short sentence in {LANGS.get(language, 'English')} and ask for the {fields[0].replace('_', ' ')}.)"
    return {"url": url, "setup": setup, "greeting": greeting}


def session(context, language="en", voice="female"):
    """Everything the browser needs to start a Live session: where to connect and the setup message."""
    url = TEST_WS_URL or f"{WS}.BidiGenerateContentConstrained?access_token={mint_token()}"
    instructions = INSTRUCTIONS.format(
        name=context["name"], centre=context["centre"], city=context.get("city") or "Vijayawada", language=LANGS.get(language, "English"),
        today=datetime.date.today().strftime("%A, %d %B %Y"), requests=context.get("requests") or "none yet")
    setup = {"setup": {
        "model": f"models/{MODEL}",
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICES.get(voice, "Kore")}}}},
        "systemInstruction": {"parts": [{"text": instructions}]},
        "tools": TOOLS,
        "inputAudioTranscription": {},
        "outputAudioTranscription": {}}}
    greeting = (f"(The resident {context['name']} just tapped the microphone. Greet them warmly by name in "
                f"{LANGS.get(language, 'English')} and ask how they are, in one short sentence.)")
    return {"url": url, "setup": setup, "greeting": greeting}
