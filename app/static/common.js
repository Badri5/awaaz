// Shared helpers: API calls, speaking, listening.
const LANG_CODES = { te: "te-IN", hi: "hi-IN", en: "en-IN" };

async function api(path, options = {}) {
  const token = typeof tokenFor === "function" ? tokenFor() : null; // set by i18n.js on signed-in pages
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Something went wrong");
  return data;
}

function el(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function store(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch (e) { return null; }
}

// Speak text aloud in the given language. Resolves when finished (or straight away if no voice exists).
// Works around two browser bugs: voices load late, and speak() right after cancel() is silently dropped.
function loadVoices() {
  return new Promise((resolve) => {
    const voices = speechSynthesis.getVoices();
    if (voices.length) return resolve(voices);
    speechSynthesis.onvoiceschanged = () => resolve(speechSynthesis.getVoices());
    setTimeout(() => resolve(speechSynthesis.getVoices()), 1500);
  });
}

// Speak a reply. First choice: a natural voice generated on the server and played as a normal audio file
// (reliable even while the microphone is in use). Fallback: the browser's own speech engine.
let currentAudio = null;
function stopSpeaking() {
  if (currentAudio) { currentAudio.pause(); currentAudio = null; }
  if ("speechSynthesis" in window) speechSynthesis.cancel();
}

async function speak(text, lang = "en") {
  if (!text) return false;
  const served = await playServerVoice(text, lang);
  voiceNote(`Voice: server (${lang}) · ${served}`);
  if (served === "spoke" || served === "stopped") return served === "spoke";
  return speakWithBrowser(text, lang);
}

function playServerVoice(text, lang) {
  // The audio streams from the server, so playback starts as soon as the first words are ready.
  return new Promise((resolve) => {
    const voice = store("awaaz-voice") || "female";
    const audio = new Audio(`/api/tts?lang=${lang}&voice=${voice}&text=${encodeURIComponent(text)}`);
    currentAudio = audio;
    let started = false;
    const done = (outcome) => {
      clearTimeout(guard);
      if (!["spoke", "stopped"].includes(outcome)) { audio.onpause = null; audio.pause(); } // never talk over the fallback voice
      if (currentAudio === audio) currentAudio = null;
      resolve(outcome);
    };
    const guard = setTimeout(() => done(started ? "spoke" : "too slow"), 8000 + text.length * 200);
    audio.onplaying = () => { started = true; };
    audio.onended = () => done("spoke");
    audio.onpause = () => { if (!audio.ended && started) done("stopped"); };
    audio.onerror = () => done("server voice unavailable");
    audio.play().catch((e) => { if (e.name !== "AbortError") done(`blocked: ${e.name}`); });
  });
}

async function speakWithBrowser(text, lang = "en") {
  if (!("speechSynthesis" in window)) return false;
  const code = LANG_CODES[lang] || "en-IN";
  const voices = await loadVoices();
  const exact = voices.filter((v) => v.lang.replace("_", "-") === code);
  const sameLang = [...exact, ...voices.filter((v) => !exact.includes(v) && v.lang.toLowerCase().startsWith(lang))];
  // Prefer natural online voices, but keep an offline voice ready in case the online one fails silently.
  const candidates = [...sameLang.filter((v) => /natural|online/i.test(v.name)), ...sameLang.filter((v) => !/natural|online/i.test(v.name))];
  if (!candidates.length && lang === "en") candidates.push(...voices.filter((v) => v.lang.startsWith("en")));
  if (!candidates.length) {
    voiceNote(`No ${{ te: "Telugu", hi: "Hindi", en: "English" }[lang]} voice on this device, so replies are shown as text.`);
    return false;
  }
  for (const voice of candidates.slice(0, 2)) {
    const outcome = await speakOnce(text, voice);
    voiceNote(`Voice: ${voice.name} · ${outcome}`);
    if (outcome === "spoke") return true;
  }
  return false;
}

async function speakOnce(text, voice) {
  if (speechSynthesis.speaking || speechSynthesis.pending) {
    speechSynthesis.cancel();
    await new Promise((r) => setTimeout(r, 150)); // let cancel() finish, or the next speak() can be dropped
  }
  return new Promise((resolve) => {
    const u = new SpeechSynthesisUtterance(text);
    window._awaazUtterance = u; // keep a reference so the browser doesn't drop it mid-sentence
    u.lang = voice.lang;
    u.voice = voice;
    u.rate = 0.9; // a little slower for elderly listeners
    let started = false;
    const done = (outcome) => { clearTimeout(startGuard); clearTimeout(endGuard); resolve(outcome); };
    const startGuard = setTimeout(() => { if (!started) { speechSynthesis.cancel(); done("did not start"); } }, 4000);
    const endGuard = setTimeout(() => done("spoke"), 4000 + text.length * 150);
    u.onstart = () => { started = true; };
    u.onend = () => done(started ? "spoke" : "did not start");
    u.onerror = (e) => done(`error: ${e.error}`);
    speechSynthesis.speak(u);
  });
}

function voiceNote(text) {
  const box = document.getElementById("voice-status");
  if (box) box.textContent = text;
}
if ("speechSynthesis" in window) speechSynthesis.getVoices();

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const speechSupported = !!Recognition;

// Listen once. Resolves with { text, confidence, reason }.
// - Slow speakers are not cut off: we only give up after `silenceMs` with no sound at all.
// - Interim results are kept, so if the browser ends without a final result we still use what it heard.
// - The last outcome is shown under Staff settings to help diagnose microphone problems.
let activeRecognition = null;
const statusPromise = fetch("/api/status").then((r) => r.json()).catch(() => ({}));

async function listen(lang = "en", silenceMs = 8000, maxMs = 25000) {
  const status = await statusPromise;
  if (status.whisper && !window.awaazRecorderDead && navigator.mediaDevices && window.MediaRecorder) {
    const result = await listenWithWhisper(lang, silenceMs, maxMs);
    if (result.reason === "dead-input") {
      // The recorder got pure digital silence (often a virtual or wrong microphone). Edge's own listener
      // can still hear the person, so use it for the rest of this visit.
      window.awaazRecorderDead = true;
      return listenWithBrowser(lang, silenceMs, maxMs);
    }
    if (!["start-failed", "transcribe-failed"].includes(result.reason)) {
      if (result.reason.startsWith("silence")) result.reason = "silence";
      return result;
    }
    // Whisper unavailable right now: fall back to the browser's own recognizer.
  }
  return listenWithBrowser(lang, silenceMs, maxMs);
}

// Record with the microphone, detect when the person stops talking, and send it to Whisper.
// The threshold adapts to the room's background noise, and a 1.8 s pause ends the sentence,
// so slow speakers are not cut off.
function listenWithWhisper(lang, silenceMs, maxMs) {
  return new Promise(async (resolve) => {
    let stream;
    try {
      const chosen = store("awaaz-mic"); // the microphone picked under Staff settings, if any
      stream = await navigator.mediaDevices.getUserMedia({ audio: {
        echoCancellation: true, noiseSuppression: true, ...(chosen ? { deviceId: { exact: chosen } } : {}) } });
    } catch (e) {
      if (e.name === "OverconstrainedError" && store("awaaz-mic")) { // the chosen microphone is gone: use the default
        store("awaaz-mic", "");
        return resolve(listenWithWhisper(lang, silenceMs, maxMs));
      }
      return resolve(report({ text: "", reason: e.name === "NotAllowedError" ? "not-allowed" : "audio-capture" }));
    }
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === "suspended") { try { await ctx.resume(); } catch (e) { /* keep going */ } }
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    ctx.createMediaStreamSource(stream).connect(analyser);
    const samples = new Float32Array(analyser.fftSize);
    const type = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg", "audio/mp4"].find((t) => MediaRecorder.isTypeSupported(t)) || "";
    const recorder = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
    const chunks = [];
    recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data);

    const started = Date.now();
    let noiseFloor = 1, calibrated = 0, speechMs = 0, lastVoice = 0, aborted = false, timer, peak = 0, threshold = 0.006;
    let peakAny = 0, deadInput = false;
    const finish = (r) => {
      clearInterval(timer);
      stream.getTracks().forEach((t) => t.stop());
      ctx.close();
      activeRecognition = null;
      if (window.onMicLevel) window.onMicLevel(0);
      if (r.reason === "silence") r.reason = `silence (loudest ${peak.toFixed(3)}, needed ${threshold.toFixed(3)})`;
      resolve(report(r));
    };
    activeRecognition = { abort() { aborted = true; if (recorder.state !== "inactive") recorder.stop(); } };

    recorder.onstop = async () => {
      if (deadInput) return finish({ text: "", reason: "dead-input" });
      if (aborted) return finish({ text: "", reason: "aborted" });
      if (speechMs >= 250 && window.onListenPhase) window.onListenPhase("thinking");
      if (speechMs < 250) return finish({ text: "", reason: "silence" });
      try {
        const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
        const res = await fetch(`/api/transcribe?lang=${lang}`, { method: "POST", headers: { "Content-Type": blob.type }, body: blob });
        if (!res.ok) return finish({ text: "", reason: "transcribe-failed" });
        const { text, language } = await res.json();
        finish(text ? { text, language, reason: `ok (whisper, ${language})` } : { text: "", reason: "unclear" });
      } catch (e) { finish({ text: "", reason: "transcribe-failed" }); }
    };

    recorder.start(250);
    timer = setInterval(() => {
      analyser.getFloatTimeDomainData(samples);
      const rms = Math.sqrt(samples.reduce((sum, x) => sum + x * x, 0) / samples.length);
      const now = Date.now();
      // First 0.4 s: measure the quietest level as room noise. Using the minimum (not the maximum) means
      // someone who starts talking straight away is not mistaken for background noise.
      if (window.onMicLevel) window.onMicLevel(Math.min(1, rms / 0.12)); // live ring around the mic
      peakAny = Math.max(peakAny, rms);
      if (now - started > 1500 && peakAny < 0.0005) {                          // no signal at all: dead input
        aborted = true; deadInput = true;
        if (recorder.state !== "inactive") recorder.stop();
        return;
      }
      if (calibrated < 3) { noiseFloor = Math.min(noiseFloor, rms); calibrated++; return; }
      threshold = Math.min(0.04, Math.max(0.004, noiseFloor * 2.5)); // soft laptop mics can be very quiet
      peak = Math.max(peak, rms);
      const loud = rms > threshold;
      if (loud) { speechMs += 100; lastVoice = now; }
      const talking = speechMs >= 250;
      if (!talking && now - started > silenceMs) return recorder.stop();         // nothing said
      if (talking && now - lastVoice > 1300) return recorder.stop();             // finished speaking (1.3 s pause)
      if (now - started > maxMs) return recorder.stop();                         // safety limit
    }, 100);
  });
}

function listenWithBrowser(lang = "en", silenceMs = 8000, maxMs = 25000) {
  return new Promise((resolve) => {
    if (!speechSupported) return resolve(report({ text: "", reason: "unsupported" }));
    if (activeRecognition) { try { activeRecognition.abort(); } catch (e) { /* already stopped */ } }
    const rec = new Recognition();
    activeRecognition = rec;
    rec.lang = LANG_CODES[lang] || "en-IN";
    rec.interimResults = true;
    rec.continuous = false;
    rec.maxAlternatives = 1;
    let done = false, heard = false, interim = "";
    const finish = (r) => {
      if (done) return;
      done = true;
      clearTimeout(silenceTimer);
      clearTimeout(maxTimer);
      activeRecognition = null;
      resolve(report(r));
    };
    const markHeard = () => { heard = true; };
    const silenceTimer = setTimeout(() => { if (!heard) { try { rec.abort(); } catch (e) {} finish({ text: "", reason: "silence" }); } }, silenceMs);
    const maxTimer = setTimeout(() => { try { rec.stop(); } catch (e) {} }, maxMs);
    rec.onsoundstart = markHeard;
    rec.onspeechstart = markHeard;
    rec.onresult = (e) => {
      markHeard();
      let finalText = "", partial = "", confidence = 0;
      for (const result of e.results) {
        if (result.isFinal) { finalText += result[0].transcript; confidence = result[0].confidence; }
        else partial += result[0].transcript;
      }
      if (partial) interim = partial;
      if (finalText.trim()) finish({ text: finalText.trim(), confidence, reason: "ok" });
    };
    rec.onerror = (e) => {
      if (e.error === "no-speech") return finish({ text: "", reason: "silence" });
      if (e.error === "aborted" && interim.trim()) return finish({ text: interim.trim(), reason: "ok (partial)" });
      finish({ text: "", reason: e.error });
    };
    rec.onend = () => {
      if (interim.trim()) return finish({ text: interim.trim(), reason: "ok (partial)" });
      finish({ text: "", reason: heard ? "unclear" : "silence" });
    };
    try { rec.start(); } catch (e) { finish({ text: "", reason: "start-failed" }); }
  });
}

function report(result) {
  const box = document.getElementById("mic-status");
  if (box) box.textContent = `Last microphone result: ${result.reason}${result.text ? `: “${result.text}”` : ""}`;
  return { ...result };
}

async function showMode(target) {
  try {
    const s = await api("/api/status");
    const label = () => (typeof tr === "function" ? tr(s.live ? "mode_live" : s.ai_enabled ? "mode_ai" : "mode_basic") : s.mode);
    target.textContent = label() + (s.ai_last_error ? ` · ${s.ai_last_error}` : "");
    target.title = s.mode; // the exact engine, for staff who hover
    if (!target.dataset.langHooked) {
      target.dataset.langHooked = "1";
      document.addEventListener("awaaz-lang", () => (target.textContent = label() + (s.ai_last_error ? ` · ${s.ai_last_error}` : "")));
    }
    target.classList.toggle("ai", s.ai_enabled);
  } catch (e) { target.textContent = ""; }
}

// ---------- Dates and times, in each reader's language ----------
const LOCALES = { en: "en-IN", te: "te-IN", hi: "hi-IN" };
const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
// The database keeps UTC times like "2026-11-30 14:11:05"; show them in the device's own time zone.
function parseUtc(s) {
  if (!s) return null;
  const d = new Date(String(s).replace(" ", "T") + (/[zZ]|[+-]\d\d:?\d\d$/.test(s) ? "" : "Z"));
  return isNaN(d) ? null : d;
}
function fmt(d, lang, options) { return new Intl.DateTimeFormat(LOCALES[lang] || "en-IN", options).format(d); }
// "30 Nov, 7:41 pm"
function fmtWhen(s, lang) {
  const d = parseUtc(s);
  return d ? fmt(d, lang, { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }) : "";
}
// A request for "Saturday" made on Monday 30 Nov means Saturday 5 Dec: "Sat, 5 Dec".
function dayDate(day, createdAt, lang) {
  if (!day) return "";
  const base = parseUtc(createdAt) || new Date();
  const i = WEEKDAYS.indexOf(day);
  let d = null;
  if (i >= 0) { d = new Date(base); d.setDate(d.getDate() + ((i - d.getDay() + 7) % 7)); }
  else if (day === "Today" || day === "Daily") d = day === "Today" ? base : null;
  else if (day === "Tomorrow") { d = new Date(base); d.setDate(d.getDate() + 1); }
  return d ? fmt(d, lang, { weekday: "short", day: "numeric", month: "short" }) : "";
}
// "5 min ago", "2 hours ago", "yesterday", in the reader's language.
function ago(s, lang) {
  const d = parseUtc(s);
  if (!d) return "";
  const secs = Math.round((d - Date.now()) / 1000), rtf = new Intl.RelativeTimeFormat(LOCALES[lang] || "en-IN", { numeric: "auto" });
  for (const [unit, size] of [["day", 86400], ["hour", 3600], ["minute", 60]]) if (Math.abs(secs) >= size) return rtf.format(Math.round(secs / size), unit);
  return rtf.format(0, "minute");
}
// "Monday, 30 November, 7:41 pm"
function clockText(lang) { return fmt(new Date(), lang, { weekday: "long", day: "numeric", month: "long", hour: "numeric", minute: "2-digit" }); }
