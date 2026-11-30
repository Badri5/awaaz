# Awaaz: a community that starts with a voice

**Theme:** Everyday access for all · Scaler × Wispr Flow *Build for Bharat*, Round 2

Elderly people in old age homes, people with disabilities and children in care often go weeks without
company, and small needs wait because there is no one to ask. Most of them can't read small text, type
or use apps, but they can all speak.

With Awaaz, a resident **says one sentence** in Telugu, Hindi, English or a mix, for example
*"Sunday carrom aadadaniki evaraina vastara?"*. Awaaz understands it, asks for anything missing, reads it
back, and the resident confirms by voice. The care centre approves it and sets how many volunteers can
come. Verified student volunteers join, the centre checks them in, the resident says how it felt, and the
volunteer earns impact points.

## Run it (one command, no keys needed)

```bash
docker compose up --build
```

Open **http://localhost:8000** in **Chrome or Edge** and allow the microphone.

No API keys are needed. Without them Awaaz runs in **basic mode** (the header says "Basic mode (no AI key)"):
the browser listens and speaks, and the built-in parser understands Telugu, Hindi, English and mixed speech.
Everything else works the same: sign-in, approvals, volunteers, tracking and ratings.
With a free Gemini key (below) the resident gets a real-time spoken conversation instead; the demo video shows it.

### Try it in 3 minutes (demo accounts, PIN 1234 for all)

1. Click **Sign in** → **Resident's phone** → choose **Sneha Old Age Home**, PIN **1234** → choose **Venkata Rao**.
   Pick **తెలుగు**, tap the big microphone and say *"Sunday carrom aadadaniki evaraina vastara?"*
   (no microphone? open **Staff settings** at the bottom and type it). Answer the questions and say *"avunu"*.
2. Open **Care centre** → sign in as **Sneha Old Age Home**, PIN **1234** → approve the request.
3. Open **Volunteer** → sign in as **Ravi** (`91000 00001`, PIN **1234**) → **Join**. The resident hears who is coming.
4. Back in **Care centre**, check Ravi in and **Mark completed**. The resident taps 😊 to rate the visit.

Also try: the language menu (English / తెలుగు / हिन्दी) and the ◐ **Clear view** button on any screen.
Demo data: six care homes in Vijayawada, Guntur, Visakhapatnam and Hyderabad with their residents, and
volunteers from colleges and NGOs in each city. The sign-in page lists them all.

### Best: real-time voice conversation with Gemini Live (free key)

With a Gemini key, the resident screen becomes a real-time spoken conversation, like talking to a person: Awaaz
listens and replies with a natural voice as it thinks, can be interrupted, switches between Telugu, Hindi and
English by itself, and uses tools to send requests to the centre (only after the resident agrees) or raise an
emergency alert. The key stays on the server; the browser gets a single-use token that expires in minutes.

1. Get a free key at **aistudio.google.com** (Get API key).
2. Add it to `.env` next to `docker-compose.yml`:
   ```
   GEMINI_API_KEY=your_key_here
   ```
3. Run `docker compose up --build`. The resident screen's Staff settings show **Gemini Live (gemini-3.8-live)**.

If Gemini is unavailable, Awaaz falls back to the open-model conversation below (with a Groq key), and then to
basic mode, so it always works.

### Optional: natural conversation with an open model (free)

With a key, the resident screen becomes a real conversation: residents can chat, say they feel lonely, ask
whether anyone is coming on Sunday, or ask for help in their own words. Awaaz replies in a few short spoken
sentences in their language, knows their name and their requests, and only sends a request to the centre after
asking "Shall I send this to your centre?" and hearing yes. Emergencies are still caught straight away.

#### Optional: smarter understanding with an open model (free)

Basic mode understands common requests with a built-in keyword parser. For free, natural speech
("I feel lonely, can someone come and chat?"), connect an open-weight model:

1. Get a free key at **console.groq.com** (API Keys → Create).
2. Create a file named `.env` next to `docker-compose.yml` containing:
   ```
   GROQ_API_KEY=gsk_your_key_here
   ```
3. Run `docker compose up --build` again. The header now shows **AI understanding (openai/gpt-oss-120b)**.

With the key, listening also switches to **Whisper** (open-source speech-to-text, `whisper-large-v3-turbo` on Groq), which handles Telugu, Hindi and mixed speech far better than the browser's built-in recognizer. The app records until the person pauses, then transcribes. The model asks natural follow-up questions and writes replies in Telugu, Hindi or English. If the key is
wrong, the network is down or the service is busy, Awaaz falls back to basic mode automatically, and the
header shows the last AI error. Any OpenAI-compatible server works too, including **Ollama** for fully
offline use: set `AI_BASE_URL=http://host.docker.internal:11434/v1` and `AI_MODEL=qwen2.5:7b`.

### Weather and news in the conversation

With Gemini Live on, residents can ask *"Ee roju weather ela undi?"* or *"Emi news?"* and hear the answer for
their own city (or any city they name). The server looks it up live: weather from Open-Meteo and the last two days
of headlines from Google News, in the resident's language. Neither needs a key. If the service can't be reached,
Gemini says so instead of guessing.

## Tracking requests and rating visits

Each request on the resident screen shows four steps: Sent, Approved, Volunteer coming, Done. When a visit is done,
the resident hears "How was it?" and taps one of three big faces (😊 Good, 😐 Okay, 😞 Not good) or simply tells
the assistant, which saves the rating and their words. They can also ask "what happened to my request?" at any time.
The centre sees each rating on its dashboard, and volunteers see their residents' ratings on their profile.
With Gemini on, Gemini says everything, including news from the centre, so the voice never changes.

## Messages, dates and reading aloud

Every screen shows today's date and time in the reader's language. Requests show their real date ("Saturday"
becomes "Sat, 5 Dec") and when they were asked. A 🔔 **Messages** bell on the care centre and volunteer pages
counts what is new: a request, an emergency, a volunteer joining, a check-in, a rating. The list opens inside
the page, pushing it down, so it never covers anything. Residents have their own bell, with messages in large
text and a **🔊 Read them to me** button (read by Gemini when it is on, otherwise by the standard voice).

## Clear view (low vision and colour blindness)

Every screen has a small **Clear view** button (◐). One tap switches the whole app, on this device, to pure black
and white: larger text, thick outlines, solid white buttons. Nothing depends on colour: each status carries a symbol
(✓, ◷, ⚠) and its own border style (solid, dashed, dotted, double).

## Sign in

Every page has a language button (English, తెలుగు, हिन्दी) in the top bar. It changes all the text,
including state and city names. Each role signs in differently:

| Who | How they sign in | Demo account (PIN **1234**) |
|---|---|---|
| Care centre manager | Choose the care home from the list (grouped by city) and enter its 4-digit PIN | Sneha Old Age Home |
| Volunteer | Phone number and PIN, or **Create an account** (starts as "ID pending") | Ravi: `91000 00001` (Arjun `91000 00005` is unverified) |
| Resident | Never types anything. Centre staff open **Resident's phone**, choose the care home, enter its PIN once, and choose whose phone it is | Sneha Old Age Home, then Venkata Rao |

**Sign in by voice:** with Gemini Live on, **Fill in by voice** starts a short conversation in the same voice
residents hear: it asks for the care home, the PIN (never read aloud) and the resident, fills the form and signs in.
Each field also has its own microphone. Without Gemini, the browser listens for one field at a time.

The sign-in screen lists the demo accounts with a **Use** button. PINs are stored as salted PBKDF2 hashes.
Centres can only approve, reject and check in for their own requests; only signed-in, verified volunteers
can join. Each role keeps its own sign-in, so one browser can show the centre, a volunteer and a resident
side by side for the demo.

Demo centres are in Vijayawada, Guntur, Visakhapatnam (Andhra Pradesh) and Hyderabad (Telangana), each with
residents, and there are verified volunteers in each of those cities. The sign-in page lists them all.
Volunteers see what is open in their own city first and can switch state and city.

## Try the core flow

1. **Resident** (`/resident.html`): set up the phone for Venkata Rao (see above), choose తెలుగు, tap the microphone and say
   *"Sunday carrom aadadaniki evaraina vastara?"*
   Awaaz asks *"ఏ సమయానికి?"* (What time?). Say *"saayantram 5 gantalaku"*.
   It reads the request back. Say *"avunu"* (yes) or tap ✔.
2. **Centre** (`/centre.html`): the request is in the approval queue. Set "Volunteers allowed" and approve.
3. **Volunteer** (`/volunteer.html`): sign in as Ravi and join the event. The resident screen announces who is coming.
   Sign in as Priya to see the waitlist once the limit is reached.
4. **Centre**: check Ravi in with the hours spent.
5. **Resident**: tap "Tell us how it felt" and speak. The centre sees the feedback, and Ravi's points go up.

The resident screen is built for elderly users: one large microphone, large text, every label in the
person's language, big ✔ / ✖ buttons, and picture buttons for common requests. The language chip at the
top changes the language; the resident's choice is kept separate from the staff pages. Staff controls
(set up for another resident, remove this phone, microphone and voice, typing instead of speaking) sit under
**⚙️ Staff settings** at the bottom.

## How voice problems are handled

| Situation | What Awaaz does |
|---|---|
| Noise or unclear speech | Says "Sorry, I couldn't hear clearly. Please come closer and speak again." After two failed tries, shows large picture buttons (company, games, music, medicines, clothes). |
| Slow speech | Waits for the speaker to finish and gives up only after 8 seconds of silence, then says "I'm listening. Take your time." |
| Missing details | Asks one short question at a time: "Which day?", "What time?" |
| Unsure which day | Asks a direct choice: "Did you say Sunday or Monday?" |
| Misheard request | Always reads the request back. On "no", asks "What should I change?" and fixes only that part. |
| Mixed languages | Accepts Telugu-English and Hindi-English. Replies in the language mostly used. "Telugu lo cheppu" / "Hindi mein bolo" switch language. |
| Emergency words (fall, chest pain, bleeding, in any of the three languages) | Never creates a volunteer request. Shows "Call centre staff" and "Call 108" buttons and alerts the centre dashboard. |
| No microphone or unsupported browser | Keeps the question on screen and opens the typing box. |

## Trust and safety

- Nothing reaches volunteers until the centre approves it: requests, volunteer suggestions and visits.
- Centres show their manager, phone and government registration number, with a verified badge.
- Volunteers whose ID is not yet verified cannot join (try "Arjun").
- Each event has a volunteer limit set by the centre. Extra volunteers go on a waitlist.
- Children's homes: events happen at the centre with staff present, and children's faces are never shared.

## Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -q
```

72 automated tests cover the whole flow: understanding Telugu, Hindi, English and mixed speech, follow-up
questions, corrections, yes/no in three languages, emergencies, approvals, volunteer limits and waitlists,
blocking unverified volunteers, check-in points, suggestions and feedback, sign-in for every role, volunteer
sign-up, centres acting only on their own requests, filtering by state and city, and upgrading an older database.

**Something not working on your machine?** Open **⚙️ Staff settings** on the resident screen and press
**✅ System check**. It speaks a Telugu sentence with the server voice, sends it to Whisper, and asks the AI
to understand it, then shows ✅ or ❌ with the reason for each step. **🔊 Test sound** plays a short phrase.

**Microphone trouble?** Open **⚙️ Staff settings** on the resident screen. It shows the last microphone result
(for example `not-allowed` if the browser blocked the microphone) and which voice is used to speak replies.

## How it's built

- **Backend:** Python, FastAPI, SQLite (`app/main.py`, `app/db.py`)
- **Understanding requests:** built-in multilingual parser (`app/parser.py`), with optional open-weight models via Groq or Ollama (`app/ai.py`)
- **Voice:** Whisper speech-to-text when a key is set, otherwise the browser's Web Speech API. Replies are generated as audio on the server with natural Indian voices (Shruti, Swara, Neerja) through the open-source `edge-tts` library, and fall back to the browser's own voice if that service is unreachable
- **Frontend:** plain HTML, CSS and JavaScript (`app/static/`)

```
app/
  main.py      API: parsing, requests, approvals, joining, check-in, feedback, points
  parser.py    Telugu / Hindi / English understanding, follow-up questions, read-back messages
  ai.py        Optional open-model understanding (Groq / Ollama) and Whisper, with automatic fallback
  tts.py       Spoken replies as audio files in Telugu, Hindi and English voices
  live.py      Gemini Live: single-use tokens, session setup, tools for requests, emergencies, weather and news
  info.py      Live weather (Open-Meteo) and news headlines (Google News) for the resident's city
  static/live.js  Browser side of Gemini Live: streams the mic, plays the voice, handles tools
  db.py        Database schema, upgrades for older databases, accounts, demo data
  locations.py States and cities with Telugu and Hindi names
  static/      Resident, centre, volunteer and sign-in screens; i18n.js holds every UI word in 3 languages
```

## What this prototype leaves for the finale

Photo and video uploads, real ID verification and OTP sign-in, NGO sign-up for people living alone, SMS and phone-call
access for residents without smartphones, and volunteer certificates.

Centres, people and registration numbers in the demo data are made up for the demo.
