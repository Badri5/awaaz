"""Spoken replies as audio files, using natural Indian voices through the open-source edge-tts library.

Playing a normal audio file is more reliable than the browser's speech engine, which some browsers
interrupt while the microphone is in use. If this fails (for example, no internet), the browser's own
voice is used instead.
"""
import asyncio
import time
from collections import OrderedDict

# Conversational voices first; each language also has a plain fallback voice in case one is unavailable.
VOICES = {
    "te": {"female": ["te-IN-ShrutiNeural"], "male": ["te-IN-MohanNeural"]},
    "hi": {"female": ["hi-IN-SwaraNeural"], "male": ["hi-IN-MadhurNeural"]},
    "en": {"female": ["en-IN-NeerjaExpressiveNeural", "en-IN-NeerjaNeural"], "male": ["en-IN-PrabhatNeural"]},
}
RATE = "+0%"  # normal speaking speed; slowing it down made replies sound like station announcements
_cache = OrderedDict()  # recent phrases, so repeated prompts play instantly
last_error = None
_down_until = 0  # after a failure, skip straight to the browser voice for a minute instead of waiting each time


def _voices(lang, gender):
    lang = lang if lang in VOICES else "en"
    gender = gender if gender in ("female", "male") else "female"
    return VOICES[lang][gender] + [v for g in ("female", "male") if g != gender for v in VOICES[lang][g]]


async def stream(text, lang="en", gender="female"):
    """Yield MP3 chunks as soon as they are generated, so playback starts before the whole reply is ready."""
    global last_error, _down_until
    key = (lang, gender, text)
    if key in _cache:
        yield _cache[key]
        return
    if time.time() < _down_until:
        raise RuntimeError(last_error or "Voice service unavailable")
    import edge_tts  # imported here so the app still starts if the package is missing

    for voice in _voices(lang, gender):
        audio = bytearray()
        try:
            communicate = edge_tts.Communicate(text, voice, rate=RATE, connect_timeout=5, receive_timeout=15)
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio.extend(chunk["data"])
                    yield chunk["data"]
        except Exception as e:
            last_error = f"Voice ({voice}): {type(e).__name__}: {e}"[:160]
            if audio:
                return  # already playing: keep what was said
            continue  # try the next voice for this language
        if audio:
            last_error = None
            _cache[key] = bytes(audio)
            if len(_cache) > 200:
                _cache.popitem(last=False)
            return
    _down_until = time.time() + 60
    raise RuntimeError(last_error or "Voice service unavailable")


async def synthesize(text, lang="en", gender="female"):
    """The whole reply as one MP3 (used by the system check)."""
    audio = bytearray()
    async with asyncio.timeout(20):
        async for chunk in stream(text, lang, gender):
            audio.extend(chunk)
    return bytes(audio)
