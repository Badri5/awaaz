"""Understands spoken requests in Telugu, Hindi, English and mixed speech.

This built-in parser needs no API key. If an AI key is configured, ai.py is tried
first and this parser is the fallback, so the app always works.
"""
import re

TELUGU = re.compile(r"[ఀ-౿]")
DEVANAGARI = re.compile(r"[ऀ-ॿ]")

# Romanised words that strongly suggest a language when no native script is used.
TE_HINTS = ["kavali", "evaraina", "vastara", "randi", "cheppu", "aadadaniki", "aata", "mandulu", "naaku",
            "maaku", "ivvala", "repu", "saayantram", "udayam", "paatalu", "kathalu", "dupatlu", "sare", "avunu"]
HI_HINTS = ["chahiye", "koi", "aaiye", "bolo", "khelne", "dawai", "mujhe", "hume", "aaj", "kal", "shaam",
            "subah", "gaana", "kahani", "kambal", "haan", "nahi", "ke liye"]

EN_HINTS = ["the", "we", "need", "can", "someone", "please", "i", "my", "would", "like", "want", "for", "with", "us"]

# (words, category, kind, title shown to volunteers)
KEYWORDS = [
    (["carrom", "caram", "క్యారమ్", "క్యారం", "కేరమ్", "कैरम"], "games", "event", "Play carrom"),
    (["chess", "చెస్", "शतरंज"], "games", "event", "Play chess"),
    (["cards", "ludo", "game", "play", "aadadaniki", "aata", "ఆట", "ఆడ", "khel", "खेल"], "games", "event", "Play games together"),
    (["veena", "వీణ", "वीणा"], "music", "event", "Learn the veena"),
    (["song", "sing", "music", "paata", "paatalu", "పాట", "సంగీత", "bhajan", "భజన", "gaana", "गाना", "संगीत", "भजन"], "music", "event", "Music and songs"),
    (["story", "stories", "katha", "kathalu", "కథ", "kahani", "कहानी"], "storytelling", "event", "Storytelling session"),
    (["newspaper", "read", "chadav", "చదవ", "paper", "अखबार", "padh", "पढ़"], "reading", "event", "Read aloud together"),
    (["drawing", "painting", "craft", "class", "workshop", "teach", "learn", "nerchuko", "నేర్చ", "sikha", "सिखा"], "workshop", "event", "Workshop"),
    (["birthday", "festival", "celebrat", "party", "pandaga", "పండగ", "పుట్టినరోజు", "tyohar", "त्योहार", "जन्मदिन"], "celebration", "event", "Celebration"),
    (["talk", "chat", "company", "lonely", "maatlada", "మాట్లాడ", "ఒంటరి", "baat", "बात", "अकेल"], "conversation", "event", "Conversation and company"),
    (["medicine", "tablet", "mandulu", "మందు", "maatra", "మాత్ర", "dawai", "dawa", "दवा"], "medicines", "need", "Medicines"),
    (["blanket", "dupati", "dupatlu", "దుప్పట", "kambal", "कंबल"], "clothing", "need", "Winter blankets"),
    (["clothes", "sweater", "battalu", "బట్టల", "kapde", "कपड़े"], "clothing", "need", "Clothes"),
    (["book", "pustakam", "పుస్తక", "kitab", "किताब"], "books", "need", "Books"),
    (["wheelchair", "repair", "broken", "fix", "baagu", "బాగు", "मरम्मत", "theek karna"], "repairs", "need", "Repair help"),
    (["food", "fruit", "groceries", "bhojanam", "భోజన", "annam", "khana", "खाना", "ration"], "food", "need", "Food and groceries"),
]

EMERGENCY = ["chest pain", "fell down", "i fell", "fallen", "bleeding", "can't breathe", "cannot breathe",
             "heart attack", "unconscious", "ambulance", "emergency", "ఛాతీ నొప్పి", "chaathi noppi",
             "padipoy", "పడిపోయ", "raktam", "రక్తం", "ఊపిరి", "oopiri", "అత్యవసర", "seene mein dard",
             "सीने में दर्द", "gir gaya", "gir gayi", "गिर गया", "गिर गई", "khoon", "खून", "saans nahi", "सांस", "आपातकाल"]

DAYS = {
    "Sunday": ["sunday", "aadivaram", "ఆదివారం", "సండే", "ravivar", "रविवार", "संडे"],
    "Monday": ["monday", "somavaram", "సోమవారం", "మండే", "somvar", "सोमवार", "मंडे"],
    "Tuesday": ["tuesday", "mangalavaram", "మంగళవారం", "ట్యూస్డే", "mangalvar", "मंगलवार"],
    "Wednesday": ["wednesday", "budhavaram", "బుధవారం", "వెడ్నెస్డే", "budhvar", "बुधवार"],
    "Thursday": ["thursday", "guruvaram", "గురువారం", "థర్స్డే", "guruvar", "गुरुवार"],
    "Friday": ["friday", "sukravaram", "శుక్రవారం", "ఫ్రైడే", "shukravar", "शुक्रवार"],
    "Saturday": ["saturday", "sanivaram", "శనివారం", "సాటర్డే", "shanivar", "शनिवार", "सैटरडे"],
    "Today": ["today", "ivvala", "ఈరోజు", "ఇవాళ", "aaj", "आज"],
    "Tomorrow": ["tomorrow", "repu", "రేపు", "kal ", "कल"],
    "Daily": ["daily", "every day", "roju", "రోజూ", "roz", "रोज़"],
}
PARTS_OF_DAY = {
    "morning": ["morning", "udayam", "ఉదయం", "మార్నింగ్", "subah", "सुबह"],
    "afternoon": ["afternoon", "madhyaahnam", "మధ్యాహ్నం", "dopahar", "दोपहर"],
    "evening": ["evening", "saayantram", "sayantram", "సాయంత్రం", "ఈవెనింగ్", "shaam", "शाम", "इवनिंग"],
    "night": ["night", "raatri", "రాత్రి", "raat", "रात"],
}
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "okaru": 1, "iddaru": 2, "mugguru": 3, "naluguru": 4, "ayiduguru": 5, "padi": 10,
    "ఒకరు": 1, "ఇద్దరు": 2, "ముగ్గురు": 3, "నలుగురు": 4, "ఐదుగురు": 5, "పది": 10,
    "chaar": 4, "paanch": 5,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "दस": 10,
}
YES = ["yes", "yeah", "ok", "okay", "correct", "right", "avunu", "అవును", "ఔను", "sare", "సరే", "ఓకే", "haan", "हाँ", "हां", "ji", "जी", "theek", "ओके"]
NO = ["no", "wrong", "not", "kaadu", "కాదు", "vaddu", "వద్దు", "nahi", "नहीं", "galat", "गलत"]

MESSAGES = {
    "en": {
        "greet": "Namaskaram. What would you like today? Company, an activity, or something you need?",
        "not_heard": "Sorry, I couldn't hear clearly. Please come closer and speak again.",
        "listening": "I'm listening. Take your time.",
        "buttons": "You can also tap one of the pictures below.",
        "ask_day": "Which day?",
        "ask_time": "What time?",
        "ask_choice": "Did you say {a} or {b}?",
        "what_change": "What should I change? Say the day, the time, or the whole request again.",
        "sent": "Thank you. Your centre will check it, and we'll tell you when someone joins.",
        "emergency": "This sounds like an emergency. Please call centre staff or 108 now. We have alerted your centre.",
        "readback_event": "{title}, {when}, {people} people. Is that right?",
        "readback_need": "You need: {title}{qty}. Is that right?",
        "feedback_prompt": "How did it feel?",
        "feedback_thanks": "Thank you for telling us.",
        "joined": "{name} will come {when}.",
    },
    "te": {
        "greet": "నమస్కారం. ఈ రోజు మీకు ఏమి కావాలి? తోడు, ఏదైనా కార్యక్రమం, లేదా ఏదైనా అవసరం?",
        "not_heard": "క్షమించండి, సరిగ్గా వినపడలేదు. దయచేసి దగ్గరగా వచ్చి మళ్ళీ చెప్పండి.",
        "listening": "నేను వింటున్నాను. నెమ్మదిగా చెప్పండి.",
        "buttons": "క్రింద ఉన్న బొమ్మలను కూడా నొక్కవచ్చు.",
        "ask_day": "ఏ రోజు?",
        "ask_time": "ఏ సమయానికి?",
        "ask_choice": "మీరు {a} అన్నారా, {b} అన్నారా?",
        "what_change": "ఏమి మార్చాలి? రోజు, సమయం, లేదా మొత్తం మళ్ళీ చెప్పండి.",
        "sent": "ధన్యవాదాలు. మీ సెంటర్ దీన్ని చూస్తుంది. ఎవరైనా వచ్చినప్పుడు మీకు చెబుతాము.",
        "emergency": "ఇది అత్యవసరంలా ఉంది. వెంటనే సిబ్బందికి లేదా 108 కి కాల్ చేయండి. మీ సెంటర్‌కి సమాచారం పంపాము.",
        "readback_event": "{when}, {title} కోసం {people} మంది కావాలి. ఇది సరేనా?",
        "readback_need": "మీకు కావాల్సింది: {title}{qty}. ఇది సరేనా?",
        "feedback_prompt": "కార్యక్రమం ఎలా అనిపించింది?",
        "feedback_thanks": "చెప్పినందుకు ధన్యవాదాలు.",
        "joined": "{name} {when} వస్తారు.",
    },
    "hi": {
        "greet": "नमस्ते। आज आपको क्या चाहिए? साथ, कोई गतिविधि, या कोई ज़रूरत?",
        "not_heard": "माफ़ कीजिए, ठीक से सुनाई नहीं दिया। कृपया पास आकर फिर से बोलिए।",
        "listening": "मैं सुन रहा हूँ। आराम से बोलिए।",
        "buttons": "आप नीचे दी गई तस्वीरें भी दबा सकते हैं।",
        "ask_day": "किस दिन?",
        "ask_time": "किस समय?",
        "ask_choice": "आपने {a} कहा या {b}?",
        "what_change": "क्या बदलना है? दिन, समय, या पूरी बात फिर से बोलिए।",
        "sent": "धन्यवाद। आपका सेंटर इसे देखेगा। कोई जुड़ेगा तो हम आपको बताएँगे।",
        "emergency": "यह आपातकाल लगता है। तुरंत स्टाफ़ को या 108 पर कॉल करें। आपके सेंटर को सूचना भेज दी गई है।",
        "readback_event": "{when}, {title} के लिए {people} लोग चाहिए। क्या यह सही है?",
        "readback_need": "आपको चाहिए: {title}{qty}। क्या यह सही है?",
        "feedback_prompt": "कार्यक्रम कैसा लगा?",
        "feedback_thanks": "बताने के लिए धन्यवाद।",
        "joined": "{name} {when} आएँगे।",
    },
}


def msg(lang, key, **kw):
    table = MESSAGES.get(lang, MESSAGES["en"])
    return table.get(key, MESSAGES["en"][key]).format(**kw)


def has_any(text, words):
    return any(w in text for w in words)


def detect_language(text, fallback="en"):
    if TELUGU.search(text):
        return "te"
    if DEVANAGARI.search(text):
        return "hi"
    low = f" {text.lower()} "
    te = sum(1 for w in TE_HINTS if w in low)
    hi = sum(1 for w in HI_HINTS if f" {w} " in low or f" {w}" in low)
    if te > hi and te > 0:
        return "te"
    if hi > te and hi > 0:
        return "hi"
    en = sum(1 for w in EN_HINTS if f" {w} " in low)
    return "en" if en >= 2 else fallback


def is_yes(text):
    low = f" {text.lower().strip(' .!?।')} "
    return any(f" {w} " in low or text.strip().startswith(w) for w in YES) and not is_no(text)


def is_no(text):
    low = f" {text.lower().strip(' .!?।')} "
    return any(f" {w} " in low or text.strip().startswith(w) for w in NO)


def find_days(low):
    found = []
    for day, words in DAYS.items():
        if has_any(low, words) and day not in found:
            found.append(day)
    return found


CLOCK_WORDS = {
    "ఒంటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5, "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9,
    "పది": 10, "పదకొండు": 11, "పన్నెండు": 12, "రెండింటికి": 2, "మూడింటికి": 3, "నాలుగింటికి": 4, "ఐదింటికి": 5,
    "ఆరింటికి": 6, "ఏడింటికి": 7, "ఎనిమిదింటికి": 8, "పదింటికి": 10,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "ग्यारह": 11, "बारह": 12, "five": 5, "four": 4, "six": 6, "seven": 7, "three": 3, "ten": 10, "eleven": 11,
}
CLOCK_SUFFIX = ["గంటలకు", "గంటకు", "gantalaku", "gantalaki", "gantaki", "baje", "बजे", "o'clock", "oclock", "ki"]


def find_time(low):
    # "ఐదు గంటలకు" / "पाँच बजे" / "ఐదింటికి" -> "5 ..." so the digit pattern below can read it
    for word, value in CLOCK_WORDS.items():
        if word.endswith("ంటికి") and word in low:
            low = low.replace(word, f"{value} గంటలకు")
        for suffix in CLOCK_SUFFIX:
            low = low.replace(f"{word} {suffix}", f"{value} {suffix}")
    pattern = r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.|o'?clock|ki|గంటలకు|గంటకు|gantalaku|gantalaki|gantaki|baje|बजे)"
    m = next((x for x in re.finditer(pattern, low) if 1 <= int(x.group(1)) <= 12), None)
    part = next((p for p, words in PARTS_OF_DAY.items() if has_any(low, words)), None)
    if m:
        hour, minute, suffix = int(m.group(1)), m.group(2), m.group(3)
        if suffix.startswith("a") or suffix.startswith("p"):
            ampm = "am" if suffix.startswith("a") else "pm"
        else:
            ampm = "am" if part == "morning" else "pm"
        return f"{hour}{':' + minute if minute else ''} {ampm}"
    return part


def find_people(low):
    m = re.search(r"\b(\d{1,3})\s*(people|persons|members|residents|volunteers|students|mandi|మంది|log|लोग|kids|children)", low)
    if m:
        return int(m.group(1))
    for word, value in NUMBER_WORDS.items():
        if re.search(rf"(^|\s){re.escape(word)}(\s|$)", low):
            return value
    return None


def parse(text, selected_lang="en"):
    """Turn one spoken sentence into a structured request, plus what to say back."""
    text = (text or "").strip()
    low = text.lower()
    lang = detect_language(text, selected_lang)
    result = {"text": text, "language": lang, "emergency": False, "kind": None, "category": None,
              "title": None, "day": None, "time": None, "people": None, "urgency": "low",
              "missing": [], "question": None, "choices": None, "source": "basic"}

    if has_any(low, EMERGENCY):
        result.update(emergency=True, urgency="high", say=msg(lang, "emergency"))
        return result

    match = next((k for k in KEYWORDS if has_any(low, k[0])), None)
    if match:
        _, result["category"], result["kind"], result["title"] = match
    else:
        result.update(kind="event", category="conversation", title="Conversation and company")

    days = find_days(low)
    if len(days) > 1:
        result["choices"] = days[:2]
    elif days:
        result["day"] = days[0]
    result["time"] = find_time(low)
    result["people"] = find_people(low)
    if result["kind"] == "need" and has_any(low, ["urgent", "finished", "ayipoyayi", "అయిపోయ", "khatam", "ख़त्म", "खत्म"]):
        result["urgency"] = "high" if result["category"] == "medicines" else "medium"
    return finish(result)


def finish(result):
    """Decide the next thing to ask, or build the read-back sentence."""
    lang = result["language"]
    result["missing"] = []
    if result.get("choices"):
        a, b = result["choices"]
        result["question"] = msg(lang, "ask_choice", a=a, b=b)
        result["say"] = result["question"]
        return result
    if result["kind"] == "event":
        if result.get("asked", 0) >= 2:
            # Asked twice already: don't keep pressing an elderly person; let the centre fix the details.
            result["day"] = result["day"] or "Any day"
            result["time"] = result["time"] or "any time"
        if not result["day"]:
            result["missing"].append("day")
        if not result["time"]:
            result["missing"].append("time")
        if result["missing"]:
            result["question"] = msg(lang, "ask_" + result["missing"][0])
            result["say"] = result["question"]
            return result
        result["people"] = result["people"] or 2
        result["say"] = msg(lang, "readback_event", people=result["people"], title=result["title"],
                            when=when(result))
    else:
        qty = f" ({result['people']})" if result["people"] else ""
        result["say"] = msg(lang, "readback_need", title=result["title"], qty=qty)
    result["question"] = None
    return result


def when(r):
    return " ".join(x for x in [r.get("day"), r.get("time")] if x) or "soon"


def merge(previous, answer_text):
    """Apply a follow-up answer ("Sunday", "5 pm", "Monday") to the request being built."""
    low = answer_text.lower()
    for key, default in [("people", None), ("day", None), ("time", None), ("choices", None), ("emergency", False),
                         ("urgency", "low"), ("language", "en"), ("kind", "event"), ("missing", []), ("text", answer_text)]:
        previous.setdefault(key, default)
    previous["asked"] = previous.get("asked", 0) + 1
    days = find_days(low)
    if previous.get("choices"):
        previous["day"] = days[0] if days else previous["choices"][0]
        previous["choices"] = None
    elif days:
        previous["day"] = days[0]
    time = find_time(low)
    if time:
        previous["time"] = time
    people = find_people(low)
    if people:
        previous["people"] = people
    match = next((k for k in KEYWORDS if has_any(low, k[0])), None)
    if match and not days and not time:
        _, previous["category"], previous["kind"], previous["title"] = match
    if has_any(low, EMERGENCY):
        previous.update(emergency=True, urgency="high", say=msg(previous["language"], "emergency"))
        return previous
    return finish(previous)
