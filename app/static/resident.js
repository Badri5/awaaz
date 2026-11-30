// Resident screen: the voice-first flow.
const $ = (id) => document.getElementById(id);
const state = { lang: null, residentId: null, mode: "new", draft: null, fails: 0, feedbackFor: null, msgs: {}, useMic: true, live: false, silences: 0, chatMode: false, liveMode: false, gemini: null, history: [], residentName: "" };
const MIC_ERRORS = ["not-allowed", "service-not-allowed", "audio-capture", "network"];

const STATUS = {
  en: { pending: "Waiting for approval", approved: "Approved", joined: "Volunteer joined", completed: "Completed", emergency: "Staff alerted", rejected: "Not approved" },
  te: { pending: "ఆమోదం కోసం వేచి ఉంది", approved: "ఆమోదించారు", joined: "వాలంటీర్ చేరారు", completed: "పూర్తయింది", emergency: "సిబ్బందికి తెలిపాము", rejected: "ఆమోదించలేదు" },
  hi: { pending: "मंज़ूरी का इंतज़ार", approved: "मंज़ूर", joined: "वॉलंटियर जुड़े", completed: "पूरा हुआ", emergency: "स्टाफ़ को सूचना दी", rejected: "मंज़ूर नहीं" },
};
const UI = {
  en: { mic: "Microphone", off: "Mic off", listening: "Listening… speak now", thinking: "Understanding…", speaking: "Speaking…", yes: "✔ Yes", no: "✖ No", feedback: "🎙️ Tell us how it felt",
    staff: "📞 Call centre staff", ambulance: "🚑 Call 108", pictures: "Or tap a picture", requests: "My requests", none: "No requests yet",
    company: "Company", games: "Games", music: "Music", medicines: "Medicines", clothes: "Clothes" },
  te: { mic: "మైక్", off: "మైక్ ఆఫ్", listening: "వింటున్నాను… మాట్లాడండి", thinking: "అర్థం చేసుకుంటున్నాను…", speaking: "మాట్లాడుతున్నాను…", yes: "✔ అవును", no: "✖ కాదు", feedback: "🎙️ ఎలా అనిపించిందో చెప్పండి",
    staff: "📞 సిబ్బందికి కాల్", ambulance: "🚑 108 కి కాల్", pictures: "లేదా బొమ్మను నొక్కండి", requests: "నా అభ్యర్థనలు", none: "ఇంకా ఏమీ లేవు",
    company: "తోడు", games: "ఆటలు", music: "పాటలు", medicines: "మందులు", clothes: "బట్టలు" },
  hi: { mic: "माइक", off: "माइक बंद", listening: "सुन रहा हूँ… बोलिए", thinking: "समझ रहा हूँ…", speaking: "बोल रहा हूँ…", yes: "✔ हाँ", no: "✖ नहीं", feedback: "🎙️ बताइए कैसा लगा",
    staff: "📞 स्टाफ़ को कॉल", ambulance: "🚑 108 पर कॉल", pictures: "या तस्वीर दबाइए", requests: "मेरे अनुरोध", none: "अभी कोई अनुरोध नहीं",
    company: "साथ", games: "खेल", music: "गाने", medicines: "दवाइयाँ", clothes: "कपड़े" },
};
// Where a request is, as four steps anyone can follow, and the three faces for saying how a visit went.
const TRACK = {
  en: ["Sent", "Approved", "Volunteer coming", "Done"], te: ["పంపాము", "ఆమోదించారు", "వాలంటీర్ వస్తున్నారు", "పూర్తయింది"],
  hi: ["भेजा", "मंज़ूर", "वॉलंटियर आ रहे हैं", "पूरा हुआ"] };
const RATE = {
  en: { ask: "How was it?", 3: "Good", 2: "Okay", 1: "Not good", thanks: "Thank you for telling us!", yours: "You said:" },
  te: { ask: "ఎలా జరిగింది?", 3: "బాగుంది", 2: "పరవాలేదు", 1: "బాగోలేదు", thanks: "చెప్పినందుకు ధన్యవాదాలు!", yours: "మీరు చెప్పింది:" },
  hi: { ask: "कैसा रहा?", 3: "अच्छा", 2: "ठीक-ठाक", 1: "अच्छा नहीं", thanks: "बताने के लिए धन्यवाद!", yours: "आपने कहा:" } };
const FACE = { 3: "😊", 2: "😐", 1: "😞" };
const NEWS = {
  en: { title: "My messages", read: "🔊 Read them to me", none: "No messages yet.", close: "Close", asked: "Asked", reading: "Reading your messages", button: "Messages" },
  te: { title: "నా సందేశాలు", read: "🔊 నాకు చదివి వినిపించండి", none: "ఇంకా సందేశాలు లేవు.", close: "మూసివేయి", asked: "అడిగింది", reading: "మీ సందేశాలు చదువుతున్నాను", button: "సందేశాలు" },
  hi: { title: "मेरे संदेश", read: "🔊 मुझे पढ़कर सुनाइए", none: "अभी कोई संदेश नहीं.", close: "बंद करें", asked: "माँगा", reading: "आपके संदेश पढ़ रहा हूँ", button: "संदेश" } };
const ICONS = { games: "🎲", music: "🎵", storytelling: "📖", reading: "📰", workshop: "🎨", celebration: "🎉",
  conversation: "🗣️", medicines: "💊", clothing: "🧥", books: "📚", repairs: "🔧", food: "🍚" };
const t = (key) => (UI[state.lang] || UI.en)[key];

// Put every label on the screen in the person's own language.
function applyLabels() {
  $("mic").setAttribute("aria-label", t("mic"));
  $("yes").textContent = t("yes");
  $("no").textContent = t("no");
  $("call-staff").textContent = t("staff");
  $("call-108").textContent = t("ambulance");
  $("pictures-title").textContent = t("pictures");
  $("requests-title").textContent = t("requests");
  document.querySelectorAll("#pictures button").forEach((b) => (b.querySelector("b").textContent = t(b.dataset.key)));
  document.documentElement.lang = state.lang;
  $("lang-chip").textContent = LANG_NAMES[state.lang] || "";
  $("sign-out").textContent = { te: "సైన్ అవుట్", hi: "साइन आउट", en: "Sign out" }[state.lang] || "Sign out";
  $("back-link").innerHTML = `‹<span class="back-text"> ${esc({ te: "వెనుకకు", hi: "वापस", en: "Back" }[state.lang] || "Back")}</span>`;
}

function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.style.display = "block";
  clearTimeout(t._timer);
  t._timer = setTimeout(() => (t.style.display = "none"), 4000);
}

// What the microphone is doing, shown in words and on the button so nobody has to guess.
const SVG = (path) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
const MIC_SVG = SVG('<rect x="9" y="2.5" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0"/><path d="M12 18v3.5"/>');
const MIC_ICON = {
  off: MIC_SVG,
  listening: MIC_SVG,
  thinking: SVG('<path d="M12 3a9 9 0 1 0 9 9"/>'),
  speaking: SVG('<path d="M4 9v6h4l5 4V5L8 9H4z"/><path d="M16.5 8.5a5 5 0 0 1 0 7"/><path d="M19 6a8.5 8.5 0 0 1 0 12"/>'),
};
const LANG_NAMES = { te: "తెలుగు", hi: "हिन्दी", en: "English" };
function setMicState(mode) {
  state.micState = mode;
  const mic = $("mic");
  mic.dataset.state = mode;
  mic.innerHTML = MIC_ICON[mode];
  $("mic-state").textContent = t(mode);
  $("mic-state").dataset.state = mode;
}
window.onListenPhase = (phase) => setMicState(phase);
// The ring around the mic grows with the sound it hears, so people can see they are being heard.
window.onMicLevel = (level) => $("mic").style.setProperty("--level", level.toFixed(2));

async function say(text, lang = state.lang) {
  $("bubble").textContent = text;
  window.scrollTo({ top: 0 }); // keep the message and the big buttons in view
  setMicState("speaking");
  await speak(text, lang);
  setMicState(state.live ? "thinking" : "off");
}

async function setLanguage(lang, greetAloud = true) {
  state.lang = lang;
  store("awaaz-resident-lang", lang);
  api("/api/resident-language", { method: "POST", body: { language: lang } }).catch(() => {}); // centre news in this language
  state.msgs = await api(`/api/messages/${lang}`);
  applyLabels();
  document.dispatchEvent(new Event("awaaz-resident-lang"));
  showToday();
  loadNews();
  setMicState("off");
  $("lang-step").classList.add("hidden");
  $("talk-step").classList.remove("hidden");
  resetFlow();
  loadRequests();
  if (greetAloud) await say(greeting());
  else $("bubble").textContent = greeting(); // browsers block speech until the first tap
}

// ---------- Gemini Live: a real-time spoken conversation (when a Gemini key is set) ----------

// Only one Awaaz tab may talk at a time: starting here silences any other open resident tab.
const voiceChannel = "BroadcastChannel" in window ? new BroadcastChannel("awaaz-voice") : null;
const tabId = Math.random().toString(36).slice(2);
function claimVoice() { if (voiceChannel) voiceChannel.postMessage({ tab: tabId }); }
if (voiceChannel) voiceChannel.onmessage = ({ data }) => {
  if (data.tab === tabId) return;
  if (state.gemini) state.gemini.stop();
  if (state.live) stopLive();
  stopSpeaking();
};

async function startGemini(firstText) {
  if (state.gemini) return;
  if (!firstText && pendingNews.length) firstText = `(While you were away the centre said: ${pendingNews.splice(0).join(" / ")}. Tell them after greeting.)`;
  claimVoice();
  stopSpeaking(); // never let a spoken reply overlap Gemini's voice
  state.live = true; // pauses announcements while talking
  $("mic").classList.add("live");
  $("yesno").classList.add("hidden");
  const conversation = new LiveConversation({
    residentId: state.residentId, lang: state.lang, voice: store("awaaz-voice") || "female",
    onState: (mode) => setMicState(mode),
    onLevel: (level) => window.onMicLevel(level),
    onUserText: (text) => { $("heard").textContent = `“${text}”`; },
    onModelText: (text) => { $("bubble").textContent = text; followLanguage(scriptLanguage(text)); }, // chip follows the talk
    onTool: async (name, args, heard) => {
      const r = await api("/api/live/action", { method: "POST", body: {
        resident_id: state.residentId, name, args, heard, language: state.lang } });
      if (name === "report_emergency") {
        $("emergency-text").textContent = state.msgs.emergency;
        $("emergency").classList.remove("hidden");
      }
      loadRequests();
      return r;
    },
    onProblem: (kind) => {
      if (kind === "dead-mic") {
        $("bubble").textContent = { te: "మీ మాట వినిపించడం లేదు. Staff settings లో మైక్‌ని ఎంచుకోండి.",
          hi: "आपकी आवाज़ नहीं आ रही। Staff settings में माइक चुनिए।",
          en: "I can't hear this microphone. Please choose your microphone in Staff settings." }[state.lang];
        document.querySelector(".staff-settings").open = true;
      } else toast("Connection to Gemini was interrupted.");
    },
    onClosed: (reason) => {
      const neverStarted = !conversation.ready;
      state.gemini = null;
      state.live = false;
      $("mic").classList.remove("live", "listening");
      setMicState("off");
      if (reason && reason !== "idle") $("mode").textContent = `Gemini Live ended: ${reason}`;
      if (neverStarted && reason && !conversation.failedToStart) {
        // Gemini refused the session (for example, a model not available on this key): use the standard voice.
        state.liveMode = false;
        toast("Gemini Live is not available on this key. Using the standard voice.");
        startLive(greeting());
      }
    },
  });
  state.gemini = conversation;
  try {
    await conversation.start();
    if (firstText) setTimeout(() => conversation.sendText(firstText), 1500);
  } catch (e) {
    conversation.failedToStart = true;
    conversation.stop();
    const problem = e.message === "not-allowed" ? "Microphone blocked. Allow it from the address bar."
      : e.message === "audio-capture" ? "No microphone found." : `Gemini Live unavailable (${e.message}). Using the standard voice.`;
    toast(problem);
    $("mode").textContent = problem;
    if (!["not-allowed", "audio-capture"].includes(e.message)) { state.liveMode = false; startLive(greeting()); }
  }
}

// ---------- Live microphone: one tap starts a conversation, another tap ends it ----------

async function startLive(prompt, lang = state.lang) {
  claimVoice();
  state.live = true;
  state.useMic = true;
  state.silences = 0;
  state.fails = 0;
  $("mic").classList.add("live");
  await say(prompt, lang); // spoken straight from the tap, which browsers require for audio
  if (state.live) startListening();
}

function stopLive() {
  state.live = false;
  $("mic").classList.remove("live", "listening");
  setMicState("off");
  if (activeRecognition) { try { activeRecognition.abort(); } catch (e) { /* already stopped */ } }
  stopSpeaking();
}

function resetFlow() {
  state.mode = "new";
  state.draft = null;
  state.feedbackFor = null;
  $("yesno").classList.add("hidden");
}

async function startListening() {
  stopSpeaking(); // never listen while the app is talking
  const mic = $("mic");
  mic.classList.add("listening");
  setMicState("listening");
  const res = await listen(state.lang);
  mic.classList.remove("listening");
  setMicState(state.live ? "thinking" : "off");
  if (!state.live && state.useMic) return; // the person turned the microphone off

  if (res.reason === "aborted") return; // a newer tap took over this listen
  if (res.reason === "unsupported" || MIC_ERRORS.includes(res.reason)) {
    // No usable microphone: keep the current question on screen and offer typing.
    state.useMic = false;
    stopLive();
    document.querySelector(".staff-settings").open = true;
    toast("Microphone not available. Tap a picture, or type in Staff settings.");
    return;
  }
  if (res.text) {
    state.silences = 0;
    $("heard").textContent = `“${res.text}”`;
    return handleTranscript(res.text, false, res.language);
  }
  if (res.reason === "silence") {
    state.silences += 1;
    if (state.silences === 1) {
      // Nothing said for 8 seconds: reassure and keep listening.
      await say(state.msgs.listening);
      return autoListen();
    }
    // Still nothing: turn the microphone off and point to the pictures.
    stopLive();
    $("pictures").classList.add("highlight");
    $("pictures").scrollIntoView({ behavior: "smooth", block: "center" });
    return;
  }
  return notHeard();
}

async function notHeard(sayText) {
  state.fails += 1;
  await say(sayText || state.msgs.not_heard);
  if (state.fails >= 2) {
    // After two failed tries (noise, unclear speech) point the person to the picture buttons.
    $("pictures").classList.add("highlight");
    $("pictures").scrollIntoView({ behavior: "smooth", block: "center" });
    await say(state.msgs.buttons);
  }
  if (state.fails >= 4) return stopLive(); // constant noise: stop rather than loop forever
  return autoListen();
}

function languageSwitch(text) {
  const t = text.toLowerCase();
  if (/telugu lo|తెలుగులో|telugu mein|in telugu/.test(t)) return "te";
  if (/hindi mein|हिंदी में|हिन्दी में|hindi lo|in hindi/.test(t)) return "hi";
  if (/in english|english lo|english mein|ఇంగ్లీష్‌లో|इंग्लिश में/.test(t)) return "en";
  return null;
}

// Follow the language the person actually speaks: labels, messages and voice switch with them.
// Which language a piece of speech is in, judged by its script. Romanised Telugu ("avunu") looks like English
// letters, so English is only chosen when there are clear English words.
function scriptLanguage(text) {
  const te = (text.match(/[\u0C00-\u0C7F]/g) || []).length, hi = (text.match(/[\u0900-\u097F]/g) || []).length;
  const letters = (text.match(/[A-Za-z]/g) || []).length;
  if (te > 3 && te >= hi) return "te";
  if (hi > 3) return "hi";
  if (letters > 12 && (text.match(/\b(the|you|your|is|are|what|how|would|like|today|can|will)\b/gi) || []).length >= 2) return "en";
  return null;
}

async function followLanguage(lang) {
  if (!lang || lang === state.lang || !UI[lang]) return;
  state.lang = lang;
  store("awaaz-resident-lang", lang);
  api("/api/resident-language", { method: "POST", body: { language: lang } }).catch(() => {});
  state.msgs = await api(`/api/messages/${lang}`);
  applyLabels();
  loadRequests();
  document.dispatchEvent(new Event("awaaz-resident-lang"));
  showToday();
  loadNews();
}

async function handleTranscript(text, force = false, spokenLang = null) {
  const switchTo = languageSwitch(text);
  if (switchTo) {
    await setLanguage(switchTo);
    return autoListen();
  }

  if (state.mode === "confirm") {
    const { answer } = await api("/api/yesno", { method: "POST", body: { text } });
    if (answer === "yes") return submitDraft();
    if (answer === "no") {
      state.mode = "followup";
      $("yesno").classList.add("hidden");
      await say(state.msgs.what_change, state.draft.language);
      return autoListen();
    }
    await say(state.draft.say, state.draft.language);
    return autoListen();
  }

  if (state.mode === "feedback") {
    await api(`/api/requests/${state.feedbackFor}/feedback`, { method: "POST", body: { text } });
    resetFlow();
    loadRequests();
    stopLive();
    return say(state.msgs.feedback_thanks);
  }

  if (state.chatMode) return chatTurn(text, force, spokenLang);
  return basicTurn(text, force, spokenLang);
}

// Step-by-step mode (no AI key): keyword understanding, follow-up questions, read-back and yes/no.
async function basicTurn(text, force = false, spokenLang = null) {
  const body = { text, language: spokenLang || state.lang, force_language: force };
  if (state.mode === "followup" && state.draft) body.previous = state.draft;
  const result = await api("/api/parse", { method: "POST", body });
  return handleParse(result);
}

// Conversation mode (AI on): talk freely. The AI asks before sending anything to the centre.
async function chatTurn(text, force = false, spokenLang = null) {
  setMicState("thinking");
  let r;
  try {
    r = await api("/api/chat", { method: "POST", body: {
      resident_id: state.residentId, text, language: spokenLang || state.lang,
      history: state.history.slice(-12), force_language: force } });
  } catch (e) { r = { fallback: true }; }
  if (r.fallback) return basicTurn(text, force, spokenLang); // AI unavailable right now
  if (!r.heard) return notHeard(r.reply);

  state.fails = 0;
  $("pictures").classList.remove("highlight");
  state.history.push({ role: "user", text }, { role: "assistant", text: r.reply });
  if (r.language) await followLanguage(r.language);

  if (r.emergency) {
    $("emergency-text").textContent = r.reply;
    $("emergency").classList.remove("hidden");
    loadRequests();
    stopLive();
    return say(r.reply, r.language);
  }
  $("yesno").classList.toggle("hidden", !r.awaiting_confirmation);
  if (r.created) loadRequests();
  await say(r.reply, r.language);
  return autoListen();
}

function greeting() {
  const name = state.residentName;
  if (!state.chatMode || !name || name.startsWith("Centre staff")) return state.msgs.greet;
  return { te: `నమస్కారం ${name} గారు! ఈ రోజు ఎలా ఉన్నారు?`, hi: `नमस्ते ${name} जी! आज आप कैसे हैं?`,
    en: `Hello ${name}! How are you today?` }[state.lang] || state.msgs.greet;
}

async function handleParse(r) {
  if (r.language) await followLanguage(r.language);
  if (!r.heard) return notHeard(r.say);
  state.fails = 0;
  $("pictures").classList.remove("highlight");

  if (r.emergency) {
    // Never turn an emergency into a volunteer request: alert the centre and show call buttons.
    $("emergency-text").textContent = r.say;
    $("emergency").classList.remove("hidden");
    await api("/api/requests", { method: "POST", body: { ...requestBody(r), emergency: true } });
    resetFlow();
    loadRequests();
    stopLive();
    return say(r.say, r.language);
  }

  state.draft = r;
  if (r.question) {
    state.mode = "followup";
    await say(r.question, r.language);
    return autoListen();
  }
  state.mode = "confirm";
  $("yesno").classList.remove("hidden");
  await say(r.say, r.language);
  return autoListen();
}

function autoListen() {
  if (state.live && state.useMic) return startListening();
}

function requestBody(r) {
  return {
    resident_id: state.residentId, kind: r.kind || "event", category: r.category || "conversation",
    title: r.title || "Help needed", day: r.day, time: r.time, people: r.people,
    urgency: r.urgency || "low", language: r.language || state.lang, text: r.text || "",
  };
}

async function submitDraft() {
  await api("/api/requests", { method: "POST", body: requestBody(state.draft) });
  const lang = state.draft.language;
  resetFlow();
  loadRequests();
  stopLive(); // conversation done: the microphone switches off
  await say(state.msgs.sent, lang);
}

async function loadRequests() {
  const list = (await api(`/api/requests?resident_id=${state.residentId}`)).sort((a, b) => b.id - a.id).slice(0, 6);
  const labels = STATUS[state.lang] || STATUS.en;
  const box = $("my-requests");
  box.innerHTML = list.length ? "" : `<p class="muted">${esc(t("none"))}</p>`;
  for (const q of list) {
    let key = q.status;
    if (q.status === "approved" && q.joined > 0) key = "joined";
    const cls = { pending: "warn", emergency: "bad", rejected: "bad", joined: "ok", completed: "ok" }[key] || "";
    const icon = q.status === "emergency" ? "🚨" : ICONS[q.category] || "🤝";
    const words = TRACK[state.lang] || TRACK.en;
    const step = { pending: 1, approved: 2, joined: 3, completed: 4 }[key] || 0; // emergency/rejected: no tracker
    const tracker = step ? `<ol class="tracker" aria-label="${esc(labels[key] || key)}">${words.map((w, i) =>
      `<li class="${i < step ? "done" : ""}${i === step - 1 ? " now" : ""}"><span class="dot" aria-hidden="true">${i < step ? "✓" : i + 1}</span>${esc(w)}</li>`).join("")}</ol>`
      : `<span class="badge big ${cls}">${esc(labels[key] || key)}</span>`;
    const card = el(`<div class="request-card">
      <div class="request-icon">${icon}</div>
      <div class="request-body"><strong>${esc(q.title)}</strong>
        <div class="when">${esc([dayDate(q.day, q.created_at, state.lang) || q.day, q.time].filter(Boolean).join(", "))}</div>
        <div class="when asked">${esc((NEWS[state.lang] || NEWS.en).asked)}: ${esc(fmtWhen(q.created_at, state.lang))}</div>${tracker}</div></div>`);
    const R = RATE[state.lang] || RATE.en;
    if (q.rating) {
      card.querySelector(".request-body").appendChild(el(`<div class="rated">${FACE[q.rating]} ${esc(R[q.rating])}${q.feedback ? `<br><span class="when">${esc(R.yours)} “${esc(q.feedback)}”</span>` : ""}</div>`));
    } else if (key === "joined" || key === "completed") {
      const rateBox = el(`<div class="rate"><div class="rate-ask">${esc(R.ask)}</div><div class="faces">${[3, 2, 1].map((n) =>
        `<button type="button" class="face" data-rating="${n}"><span aria-hidden="true">${FACE[n]}</span>${esc(R[n])}</button>`).join("")}</div></div>`);
      rateBox.querySelectorAll(".face").forEach((b) => (b.onclick = () => rateVisit(q, Number(b.dataset.rating))));
      const talk = el(`<button class="feedback-btn">${esc(t("feedback"))}</button>`);
      talk.onclick = () => tellHowItWent(q);
      rateBox.appendChild(talk);
      card.querySelector(".request-body").appendChild(rateBox);
    }
    box.appendChild(card);
  }
}

// ---------- Today's date, and messages from the care home ----------
function showToday() { $("today").textContent = state.lang ? clockText(state.lang) : ""; }
setInterval(showToday, 20000);

let news = [];
async function loadNews() {
  try { news = (await api("/api/inbox")).items; } catch (e) { return; }
  let unread = news.filter((n) => !n.read).length;
  if (unread && !$("news").classList.contains("hidden")) { // the panel is open: they are looking at them now
    try { await api("/api/inbox/read", { method: "POST" }); news = news.map((n) => ({ ...n, read: 1 })); unread = 0; } catch (e) { /* later */ }
  }
  $("news-count").hidden = !unread;
  $("news-count").textContent = unread;
  const N = NEWS[state.lang] || NEWS.en;
  $("news-chip").setAttribute("aria-label", `${N.button}${unread ? ` (${unread})` : ""}`);
  if (!$("news").classList.contains("hidden")) renderNews();
}
function renderNews() {
  const N = NEWS[state.lang] || NEWS.en;
  $("news-title").textContent = N.title;
  $("news-close").textContent = N.close;
  $("read-aloud").textContent = N.read;
  $("read-aloud").disabled = !news.length;
  $("news-list").innerHTML = news.length ? news.slice(0, 10).map((n) =>
    `<li class="${n.read ? "" : "unread"}"><span>${esc(n.message)}</span><time>${esc(ago(n.created_at, state.lang))}</time></li>`).join("")
    : `<li>${esc(N.none)}</li>`;
}
async function openNews() {
  $("news").classList.remove("hidden");
  await loadNews(); // fresh list, marked read because the panel is now open
  renderNews();
  $("news").scrollIntoView({ behavior: "smooth", block: "start" });
}
// Read the newest messages aloud, in the same voice as everything else on this screen.
async function readNewsAloud() {
  const latest = news.slice(0, 5).map((n) => n.message);
  if (!latest.length) return;
  if (state.liveMode) {
    const note = `(The resident asked you to read their messages from the care home. Read them warmly, newest first, one by one, then ask if they want anything: ${latest.join(" / ")})`;
    return state.gemini ? state.gemini.sendText(note) : startGemini(note);
  }
  for (const m of latest) await say(m);
}

// A face tap saves the rating straight away; the thanks comes in the same voice as everything else.
async function rateVisit(q, rating) {
  try { await api(`/api/requests/${q.id}/rating`, { method: "POST", body: { rating } }); }
  catch (e) { return toast(e.message); }
  const R = RATE[state.lang] || RATE.en;
  toast(`${FACE[rating]} ${R.thanks}`);
  loadRequests();
  if (state.gemini) state.gemini.sendText(`(The resident just tapped "${R[rating]}" for ${q.title}. Thank them in one short sentence; ask if they want to say more.)`);
  else if (!state.liveMode) say(R.thanks);
}

// "Tell us how it felt": with Gemini, Gemini asks and saves the rating; otherwise the step-by-step voice does.
function tellHowItWent(q) {
  if (state.liveMode) {
    const note = `(The resident wants to tell you how "${q.title}" went. Ask them warmly, then call rate_visit.)`;
    return state.gemini ? state.gemini.sendText(note) : startGemini(note);
  }
  state.mode = "feedback";
  state.feedbackFor = q.id;
  startLive(state.msgs.feedback_prompt);
}

// News from the centre ("Ravi is coming", "how was it?"). With Gemini on, only Gemini speaks, so the voice never
// changes: it is told during a conversation, or at the start of the next one. Otherwise the standard voice reads it.
const pendingNews = [];
async function pollNotifications() {
  if (!state.residentId || !state.lang) return;
  if (!state.liveMode && state.live) return; // standard voice: announce later, not mid-conversation
  try {
    const items = await api(`/api/notifications/${state.residentId}`);
    if (items.length) loadNews();
    for (const n of items) {
      toast(n.message);
      loadRequests();
      if (!state.liveMode) await say(n.message);
      else if (state.gemini) state.gemini.sendText(`(News from the centre to tell the resident now, warmly: ${n.message})`);
      else pendingNews.push(n.message);
    }
  } catch (e) { /* offline for a moment: try again next time */ }
}

async function init() {
  // This phone was set up by centre staff for one resident; nobody else's requests are ever shown here.
  const me = await requireSignIn("resident");
  showMode($("mode"));
  state.residentId = me.resident_id;
  state.residentName = me.name;
  const centre = (await api("/api/centres")).find((c) => c.id === me.centre_id);
  $("device-owner").textContent = `This phone is set up for ${me.name}${centre ? `, ${centre.name}` : ""}.`;
  if (centre) $("call-staff").href = `tel:${centre.phone.replace(/\s/g, "")}`;
  const leave = () => {
    const ask = { te: `${me.name} ఫోన్ నుండి సైన్ అవుట్ చేయాలా?`, hi: `${me.name} के फ़ोन से साइन आउट करें?`,
      en: `Sign out ${me.name} from this phone?` }[state.lang || "en"];
    if (!confirm(ask)) return;
    if (state.gemini) state.gemini.stop();
    if (state.live) stopLive();
    signOut("resident");
  };
  $("remove-device").onclick = leave;
  $("sign-out").onclick = leave;
  $("news-chip").onclick = () => ($("news").classList.contains("hidden") ? openNews() : $("news").classList.add("hidden"));
  $("news-close").onclick = () => $("news").classList.add("hidden");
  $("read-aloud").onclick = readNewsAloud;
  setInterval(loadNews, 15000);
  loadNews();
  const status = await statusPromise;
  state.chatMode = !!status.ai_enabled;
  state.liveMode = !!status.live;
  // Keep a Gemini session ready so the first tap connects at once.
  const rewarm = state.liveMode ? keepLiveWarm(() => state.gemini || !state.lang ? null
    : `/api/live/session?resident_id=${state.residentId}&lang=${state.lang}&voice=${store("awaaz-voice") || "female"}`) : () => {};
  document.addEventListener("awaaz-resident-lang", rewarm);

  // Choosing a language starts the conversation straight away: greet aloud, then listen.
  document.querySelectorAll("#lang-step button").forEach((b) => (b.onclick = async () => {
    await setLanguage(b.dataset.lang, false);
    if (state.liveMode) return startGemini();
    state.history.push({ role: "assistant", text: greeting() });
    startLive(greeting());
  }));
  // Let staff pick the real microphone (virtual meeting-app mics often record silence).
  const micSelect = $("mic-device");
  const fillMics = async () => {
    try {
      const devices = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audioinput");
      micSelect.innerHTML = `<option value="">${esc(tr("default_mic"))}</option>` +
        devices.map((d, i) => `<option value="${esc(d.deviceId)}">${esc(d.label || `Microphone ${i + 1}`)}</option>`).join("");
      micSelect.value = store("awaaz-mic") || "";
    } catch (e) { /* no device list in this browser */ }
  };
  micSelect.onfocus = fillMics;
  document.querySelector(".staff-settings").addEventListener("toggle", fillMics);
  micSelect.onchange = () => { store("awaaz-mic", micSelect.value); window.awaazRecorderDead = false; };
  $("voice-choice").value = store("awaaz-voice") || "female";
  $("voice-choice").onchange = () => { store("awaaz-voice", $("voice-choice").value); rewarm(); };
  // Sound check: a plain beep first (no speech engine involved), then the real voice.
  $("test-sound").onclick = async () => {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      await ctx.resume();
      const osc = ctx.createOscillator(), gain = ctx.createGain();
      osc.frequency.value = 660; gain.gain.value = 0.25;
      osc.connect(gain).connect(ctx.destination);
      osc.start(); osc.stop(ctx.currentTime + 0.4);
      await new Promise((r) => setTimeout(r, 600));
      ctx.close();
    } catch (e) { /* carry on to the voice */ }
    await speak({ te: "నమస్కారం, ఇది ఆవాజ్.", hi: "नमस्ते, यह आवाज़ है।", en: "Hello, this is Awaaz." }[state.lang || "en"], state.lang || "en");
    $("check-results").innerHTML = `<p>You should have heard a beep, then a voice.</p>
      <p>Heard nothing at all? Edge has muted this site: right-click this tab and choose <b>Unmute site</b>, or open
      <b>edge://settings/content/sound</b> and remove localhost from the muted list. Also check that Microsoft Edge is not
      muted in the Windows volume mixer.</p>`;
  };
  $("system-check").onclick = async () => {
    const box = $("check-results");
    box.innerHTML = "<p>Checking voice, listening and understanding… (about 10 seconds)</p>";
    try {
      const r = await api("/api/selftest");
      const icon = (ok) => (ok === true ? "✅" : ok === false ? "❌" : "➖");
      box.innerHTML = [["Gemini Live conversation", r.gemini], ["Spoken replies", r.voice], ["Listening (speech-to-text)", r.listening], ["Understanding", r.understanding]]
        .map(([name, x]) => `<p>${icon(x.ok)} <strong>${name}:</strong> ${esc(x.detail)}</p>`).join("");
    } catch (e) { box.innerHTML = `<p>❌ ${esc(e.message)}</p>`; }
  };
  const chooseLanguage = () => {
    if (state.gemini) state.gemini.stop();
    if (state.live) stopLive();
    $("talk-step").classList.add("hidden");
    $("lang-step").classList.remove("hidden");
  };
  $("change-lang").onclick = chooseLanguage;
  $("lang-chip").onclick = chooseLanguage;
  $("mic").onclick = () => {
    if (state.liveMode) return state.gemini ? state.gemini.stop() : startGemini();
    if (state.live) return stopLive();
    // Resume where the conversation is, or greet when starting fresh.
    const fresh = state.mode === "new" && !(state.chatMode && state.history.length);
    const prompt = fresh ? greeting() : $("bubble").textContent;
    if (fresh && state.chatMode) state.history.push({ role: "assistant", text: prompt });
    startLive(prompt, state.draft ? state.draft.language : state.lang);
  };
  const answer = (word) => {
    if (activeRecognition) { try { activeRecognition.abort(); } catch (e) { /* stopped */ } }
    handleTranscript(word);
  };
  const YES = { te: "అవును", hi: "हाँ", en: "yes" }, NO = { te: "కాదు", hi: "नहीं", en: "no" };
  $("yes").onclick = () => { $("yesno").classList.add("hidden"); answer(YES[state.lang] || "yes"); };
  $("no").onclick = () => { $("yesno").classList.add("hidden"); answer(NO[state.lang] || "no"); };
  document.querySelectorAll("#pictures button").forEach((b) => (b.onclick = () => {
    if (state.liveMode) {
      const said = `(The resident tapped the picture "${b.dataset.text}". Talk with them about it and offer to arrange it.)`;
      return state.gemini ? state.gemini.sendText(said) : startGemini(said);
    }
    if (activeRecognition) { try { activeRecognition.abort(); } catch (e) { /* stopped */ } }
    resetFlow();
    state.live = true; // reply aloud and listen for "yes"
    state.useMic = true;
    $("mic").classList.add("live");
    handleTranscript(b.dataset.text, true);
  }));
  $("type-form").onsubmit = (e) => {
    e.preventDefault();
    const text = $("typed").value.trim();
    if (!text) return;
    $("typed").value = "";
    $("heard").textContent = `“${text}”`;
    state.useMic = false;
    handleTranscript(text);
  };

  const saved = store("awaaz-resident-lang");
  if (saved) await setLanguage(saved, false);
  else $("lang-step").classList.remove("hidden");
  setInterval(pollNotifications, 6000);
}

init();
