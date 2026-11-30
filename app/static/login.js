// Sign-in for care homes and volunteers, volunteer sign-up, and staff setting up a resident's phone.
// Every field can be filled by talking. With Gemini Live on, a Gemini voice (the same one residents hear) asks for
// each detail and fills the form; without it, the browser's own listener fills one field at a time.
const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const HOME = { centre: "/centre.html", volunteer: "/volunteer.html", resident: "/resident.html" };
let role = HOME[params.get("role")] ? params.get("role") : "centre";
let staffToken = null;
let demo = { pin: "1234", centres: [], volunteers: [] };
let centres = [];
let status = {};

function done(asRole, token, delay = 0) {
  saveToken(asRole, token);
  const next = params.get("next");
  const target = next && next.startsWith("/") && !next.startsWith("//") ? next : HOME[asRole];
  setTimeout(() => (location.href = target), delay);
}

function visibleForm() { return ["signin", "pick-resident", "register"].find((id) => !$(id).classList.contains("hidden")); }
function show(form) { for (const id of ["signin", "pick-resident", "register"]) $(id).classList.toggle("hidden", id !== form); }
function setError(text) {
  const box = document.querySelector(`#${visibleForm()} .form-error`);
  if (box) box.textContent = text;
}

// ---------- Understanding spoken answers ----------
const NUMBER_WORDS = {
  zero: 0, oh: 0, o: 0, one: 1, two: 2, to: 2, too: 2, three: 3, four: 4, for: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9,
  "సున్నా": 0, "ఒకటి": 1, "ఒక": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5, "అయిదు": 5, "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9,
  "शून्य": 0, "जीरो": 0, "ज़ीरो": 0, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छे": 6, "सात": 7, "आठ": 8, "नौ": 9,
};
const REPEAT = { double: 2, triple: 3, "డబుల్": 2, "ట్రిపుల్": 3, "डबल": 2, "ट्रिपल": 3 };

// "nine double zero, 0 0 1" -> "900001". Handles digits in any script and number words in three languages.
function spokenDigits(text) {
  const native = String(text).replace(/[०-९]/g, (d) => d.charCodeAt(0) - 0x0966).replace(/[౦-౯]/g, (d) => d.charCodeAt(0) - 0x0C66);
  let out = "", repeat = 1;
  for (const word of native.toLowerCase().split(/[\s,.\-]+/).filter(Boolean)) {
    if (REPEAT[word]) { repeat = REPEAT[word]; continue; }
    const digits = /^\d+$/.test(word) ? word : NUMBER_WORDS[word] !== undefined ? String(NUMBER_WORDS[word]) : "";
    if (digits) { out += digits[0].repeat(repeat) + digits.slice(1); repeat = 1; }
  }
  return out;
}

// Choose a list option from what was said: its number, its name, or enough of its words.
function pickOption(select, text) {
  const options = [...select.options].filter((o) => !o.disabled);
  const n = Number(spokenDigits(text));
  if (String(text).trim().length <= 3 && n >= 1 && n <= options.length) return options[n - 1].value;
  const said = String(text).toLowerCase().replace(/[^a-z0-9ऀ-ॿఀ-౿ ]/g, " ").replace(/\s+/g, " ").trim();
  // Words shared by many names ("University", "College", "Home") say nothing about which one was meant.
  const COMMON = ["the", "and", "home", "homes", "centre", "center", "care", "demo", "old", "age", "college", "university",
    "institute", "institution", "engineering", "technology", "school", "science", "sciences", "arts", "of", "for"];
  const words = said.split(" ").filter((w) => w.length > 2 && !COMMON.includes(w));
  const name = (o) => (o.dataset.name || o.textContent).toLowerCase();
  const hit = options.find((o) => said && (said === name(o) || name(o).includes(said) || said.includes(name(o))))
    || options.find((o) => words.length && words.every((w) => name(o).includes(w)))
    || options.find((o) => words.some((w) => w.length > 3 && name(o).includes(w)));
  if (hit) return hit.value;
  if (/other|ఇతర|अन्य/.test(said)) return options.find((o) => o.value === "__other")?.value ?? null;
  if (n >= 1 && n <= options.length) return options[n - 1].value;
  return null;
}

// Fill one field from a spoken answer. Returns what the page now shows, or an error with the accepted choices.
const FIELD = { care_home: "centre-choice", pin: null, resident: "resident-choice", phone: null,
  name: "r-name", state: "r-state", city: "r-city", college: "r-college-choice", ngo: "r-ngo-choice" };
const OTHER_BOX = { college: "r-college", ngo: "r-ngo" };
function fillField(field, value) {
  const registering = visibleForm() === "register";
  const id = field === "pin" ? (registering ? "r-pin" : "pin") : field === "phone" ? (registering ? "r-phone" : "phone") : FIELD[field];
  const el_ = id && $(id);
  if (!el_ || el_.closest(".hidden")) return { error: `There is no ${field} field on this screen right now.` };
  if (el_.tagName === "SELECT") {
    let v = pickOption(el_, value);
    if (OTHER_BOX[field] && (v === null || v === "__other")) { // not on the list: keep it as they said it
      el_.value = "__other"; el_.dispatchEvent(new Event("change"));
      if (v === null) $(OTHER_BOX[field]).value = String(value).trim();
      return { ok: true, shows: $(OTHER_BOX[field]).value || "Other" };
    }
    if (v === null) return { error: `No match for "${value}".`, choices: [...el_.options].filter((o) => !o.disabled).map((o) => o.dataset.name || o.textContent) };
    el_.value = v;
    el_.dispatchEvent(new Event("change"));
    return { ok: true, shows: el_.selectedOptions[0].textContent };
  }
  if (field === "pin" || field === "phone") {
    const d = spokenDigits(value) || String(value).replace(/\D/g, "");
    const need = field === "pin" ? 4 : 10;
    if (d.length !== need) return { error: `Heard ${d.length} digits; the ${field} needs ${need}. Ask again.` };
    el_.value = d;
    return { ok: true, shows: field === "pin" ? "(PIN filled, do not say it aloud)" : d };
  }
  el_.value = String(value).trim().replace(/^./, (c) => c.toUpperCase());
  return { ok: true, shows: el_.value };
}

// ---------- The three forms ----------
async function signIn() {
  const body = role === "volunteer" ? { role, phone: $("phone").value, pin: $("pin").value }
    : { role: "centre", centre_id: Number($("centre-choice").value), pin: $("pin").value };
  if (role !== "volunteer" && !body.centre_id) return { error: tr("voice_centre") };
  const r = await api("/api/login", { method: "POST", body });
  if (role !== "resident") return { ok: true, finish: () => done(role, r.token, helper ? 2500 : 0) };
  staffToken = r.token;
  const residents = await api(`/api/residents?centre_id=${r.centre_id}`);
  $("resident-choice").innerHTML = residents.map((x, i) => `<option value="${x.id}" data-name="${esc(x.name)}">${i + 1}. ${esc(x.name)}</option>`).join("");
  show("pick-resident");
  return { ok: true, next: `Signed in to ${r.name}. Now ask whose phone this is. Residents: ` + residents.map((x, i) => `${i + 1}. ${x.name}`).join(", ") };
}

async function setUpResidentPhone() {
  const r = await api("/api/resident-device", { method: "POST", body: { resident_id: Number($("resident-choice").value) },
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${staffToken}` } });
  // The staff sign-in was only to set up the phone; end it so the resident's phone holds no staff access.
  await api("/api/logout", { method: "POST", headers: { Authorization: `Bearer ${staffToken}` } });
  return { ok: true, finish: () => done("resident", r.token, helper ? 2500 : 0) };
}

async function register() {
  const college = $("r-college-choice").value === "__other" ? $("r-college").value : $("r-college-choice").value;
  const ngo = $("r-ngo-choice").value === "__other" ? $("r-ngo").value : $("r-ngo-choice").value;
  const r = await api("/api/register", { method: "POST", body: { name: $("r-name").value, college, ngo,
    phone: $("r-phone").value, pin: $("r-pin").value, city_id: $("r-city").value } });
  return { ok: true, finish: () => done("volunteer", r.token, helper ? 2500 : 0) };
}

// Run the visible form's action; used by the buttons and by the voice helper.
async function submitVisible() {
  const form = visibleForm();
  setError("");
  try {
    const result = await ({ signin: signIn, "pick-resident": setUpResidentPhone, register }[form])();
    if (result.error) setError(result.error);
    if (result.finish) result.finish();
    return result;
  } catch (e) { setError(e.message); return { error: e.message }; }
}

// ---------- Voice with Gemini (same voice as the resident's assistant) ----------
let helper = null;
function helperMode() { return visibleForm() === "register" ? "register" : role; }
function helperUrl() { return `/api/live/signin?mode=${helperMode()}&lang=${uiLang}&voice=${store("awaaz-voice") || "female"}`; }
let rewarm = () => {};
function setGuide(state) {
  $("voice-guide").classList.toggle("guiding", state !== "off");
  $("voice-guide-label").textContent = tr(state === "off" ? "fill_by_voice" : state === "connecting" ? "voice_connecting" : "voice_stop");
}
async function startHelper(note) {
  if (helper) { if (note) helper.sendText(note); return; }
  stopVoice();
  setGuide("connecting");
  helper = new LiveConversation({
    lang: uiLang, voice: store("awaaz-voice") || "female",
    sessionUrl: helperUrl(),
    greeting: note ? `(${note} Greet them in one short sentence first.)` : undefined,
    onState: (s) => { if (helper) setGuide(s === "thinking" ? "connecting" : "on"); },
    onLevel: () => {},
    onUserText: (text) => ($("voice-line").textContent = `“${text}”`),
    onModelText: (text) => ($("voice-line").textContent = text),
    onTool: async (name, args) => {
      if (name === "fill_field") return fillField(args.field, args.value);
      if (name === "submit") {
        const r = await submitVisible();
        if (r.finish) setTimeout(stopHelper, 2400);
        return r.error ? { error: r.error } : r.next ? { ok: true, next: r.next } : { ok: true, done: "Signed in. Say goodbye in one short sentence." };
      }
      return { error: "unknown tool" };
    },
    onProblem: (kind) => { if (kind === "dead-mic") $("voice-line").textContent = tr("voice_again"); },
    onClosed: () => { helper = null; setGuide("off"); },
  });
  try { await helper.start(); }
  catch (e) { helper = null; setGuide("off"); status.live = false; $("voice-line").textContent = tr("voice_again"); }
}
function stopHelper() { if (helper) helper.stop(); helper = null; setGuide("off"); }

// ---------- Voice without Gemini: the browser listens for one field at a time ----------
let voiceRun = 0;
function stopVoice() {
  voiceRun++;
  stopSpeaking();
  if (typeof activeRecognition !== "undefined" && activeRecognition) { try { activeRecognition.abort(); } catch (e) { /* stopped */ } }
  document.querySelectorAll(".mic-mini.listening").forEach((b) => b.classList.remove("listening"));
}

async function voiceFill(id, kind, prompt) {
  const field = $(id);
  const button = document.querySelector(`.mic-mini[data-for="${id}"]`);
  const wasListening = button.classList.contains("listening");
  stopVoice();
  if (wasListening) return false; // second tap on the same mic: just stop
  const run = voiceRun;
  if (!(window.SpeechRecognition || window.webkitSpeechRecognition) && !window.MediaRecorder) { setError(tr("voice_unsupported")); return false; }
  button.classList.add("listening");
  try {
    if (prompt) await speak(prompt, uiLang);
    if (run !== voiceRun) return false;
    const heard = await listen(uiLang, 5000, 15000);
    if (run !== voiceRun) return false; // another mic was tapped meanwhile
    const text = (heard.text || "").trim();
    let value = null;
    if (kind === "digits") value = spokenDigits(text) || null;
    else if (kind === "choice") value = pickOption(field, text);
    else value = text ? text.charAt(0).toUpperCase() + text.slice(1) : null;
    if (!value) { setError(tr("voice_again")); speak(tr("voice_again"), uiLang); return false; }
    field.value = kind === "digits" && field.maxLength > 0 ? value.slice(0, field.maxLength) : value;
    field.dispatchEvent(new Event("change"));
    setError("");
    return true;
  } finally { if (run === voiceRun) button.classList.remove("listening"); }
}

const FIELD_NAMES = { "centre-choice": "care home", phone: "phone number", pin: "PIN", "resident-choice": "resident",
  "r-name": "name", "r-college-choice": "college", "r-college": "college name", "r-ngo-choice": "NGO", "r-ngo": "NGO name",
  "r-phone": "phone number", "r-pin": "new PIN" };
const PROMPTS = { "centre-choice": "voice_centre", phone: "voice_phone", pin: "voice_pin", "resident-choice": "voice_resident" };

async function guideWithoutGemini() {
  const steps = { signin: role === "volunteer" ? ["phone", "pin"] : ["centre-choice", "pin"], "pick-resident": ["resident-choice"],
    register: ["r-name", "r-phone", "r-pin"] }[visibleForm()];
  for (const id of steps) {
    const kind = document.querySelector(`.mic-mini[data-for="${id}"]`).dataset.kind;
    if (!(await voiceFill(id, kind, tr(PROMPTS[id] || "voice_field")))) return;
  }
  const r = await submitVisible();
  if (r.error) speak(r.error, "en");
  else if (r.next) guideWithoutGemini();
}

// ---------- Screen ----------
function setRole(next) {
  stopHelper();
  stopVoice();
  role = next;
  document.querySelectorAll(".role-tabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.role === role)));
  $("resident-note").classList.toggle("hidden", role !== "resident");
  $("show-register").classList.toggle("hidden", role !== "volunteer");
  $("centre-row").classList.toggle("hidden", role === "volunteer");
  $("phone-row").classList.toggle("hidden", role !== "volunteer");
  $("centre-choice").required = role !== "volunteer";
  $("phone").required = role === "volunteer";
  $("pin-label").dataset.i18n = role === "volunteer" ? "pin" : "centre_pin";
  $("signin-error").textContent = "";
  $("voice-line").textContent = "";
  show("signin");
  applyWords();
  renderDemo();
  rewarm();
}

function fillCentres() {
  const keep = $("centre-choice").value;
  const byCity = {};
  for (const c of centres) (byCity[c.city_id] = byCity[c.city_id] || []).push(c);
  $("centre-choice").innerHTML = `<option value="" disabled>${esc(tr("care_home"))}…</option>` +
    Object.entries(byCity).map(([city, list]) => `<optgroup label="${esc(placeName(city))}">` +
      list.map((c) => `<option value="${c.id}" data-name="${esc(c.name.replace(/ \(demo\)$/, ""))}">${esc(c.name)}</option>`).join("") + "</optgroup>").join("");
  $("centre-choice").value = keep || "";
}

function renderDemo() {
  $("demo-pin").textContent = tr("demo_pin", { pin: demo.pin });
  const volunteerTab = role === "volunteer";
  $("demo-list").innerHTML = "";
  for (const a of volunteerTab ? demo.volunteers : demo.centres) {
    // Volunteers: name, college, city, phone. Care homes: name, city, and (for setting up a phone) who lives there.
    const detail = volunteerTab ? `${a.college}, ${placeName(a.city_id)} · ${a.phone}`
      : role === "resident" ? `${placeName((centres.find((c) => c.id === a.id) || {}).city_id)} · ${a.residents.join(", ")}`
      : placeName((centres.find((c) => c.id === a.id) || {}).city_id);
    const line = el(`<div class="demo-line"><span><b>${esc(a.name)}</b>${a.verified === 0 ? ` <span class="badge warn">${esc(tr("pending_short"))}</span>` : ""}
      <span class="muted demo-detail">${esc(detail)}</span></span><button type="button" class="secondary">${esc(tr("use"))}</button></div>`);
    line.querySelector("button").onclick = () => {
      if (volunteerTab) $("phone").value = a.phone;
      else $("centre-choice").value = String(a.id);
      $("pin").value = demo.pin;
      $("pin").focus();
    };
    $("demo-list").appendChild(line);
  }
}

function fillStates() {
  const keep = $("r-state").value || "AP";
  $("r-state").innerHTML = PLACES.map((s) => `<option value="${s.id}" data-name="${esc(Object.values(s.name).join(" "))}">${esc(s.name[uiLang] || s.name.en)}</option>`).join("");
  $("r-state").value = keep;
  fillCities();
}
function fillCities() {
  const s = PLACES.find((x) => x.id === $("r-state").value) || PLACES[0];
  const keep = $("r-city").value;
  $("r-city").innerHTML = s.cities.map((c) => `<option value="${c.id}" data-name="${esc(Object.values(c.name).join(" "))}">${esc(c.name[uiLang] || c.name.en)}</option>`).join("");
  if (s.cities.some((c) => c.id === keep)) $("r-city").value = keep;
  fillColleges();
}
// Colleges in the chosen city, plus "Other" to type or say a college that isn't listed.
function fillColleges() {
  const city = PLACES.flatMap((s) => s.cities).find((c) => c.id === $("r-city").value);
  const keep = $("r-college-choice").value;
  const list = (city && city.colleges) || [];
  $("r-college-choice").innerHTML = `<option value="" disabled>${esc(tr("choose_college"))}</option>` +
    list.map((name) => `<option value="${esc(name)}" data-name="${esc(name)}">${esc(name)}</option>`).join("") +
    `<option value="${esc(NGO.not_student)}" data-name="not a student no student working job ${esc(tr("not_student"))}">${esc(tr("not_student"))}</option>` +
    `<option value="__other" data-name="other">${esc(tr("college_other"))}</option>`;
  $("r-college-choice").value = [...list, NGO.not_student, "__other"].includes(keep) ? keep : "";
  showOtherCollege();
}

// NGOs volunteers come through, "Other" to type one, or "Not applicable" for people volunteering on their own.
let NGO = { ngos: [], not_student: "Not a student" };
function fillNgos() {
  const keep = $("r-ngo-choice").value;
  $("r-ngo-choice").innerHTML = `<option value="" disabled>${esc(tr("choose_ngo"))}</option>` +
    NGO.ngos.map((n) => `<option value="${esc(n)}" data-name="${esc(n)}">${esc(n)}</option>`).join("") +
    `<option value="Not applicable" data-name="not applicable none no own individual myself independent ${esc(tr("ngo_none"))} లేదు नहीं">${esc(tr("ngo_none"))}</option>` +
    `<option value="__other" data-name="other">${esc(tr("ngo_other"))}</option>`;
  $("r-ngo-choice").value = [...NGO.ngos, "Not applicable", "__other"].includes(keep) ? keep : "";
  showOtherNgo();
}
function showOtherNgo() {
  const other = $("r-ngo-choice").value === "__other";
  $("r-ngo-other-row").classList.toggle("hidden", !other);
  $("r-ngo").required = other;
}
function showOtherCollege() {
  const other = $("r-college-choice").value === "__other";
  $("r-college-other-row").classList.toggle("hidden", !other);
  $("r-college").required = other;
}

// Shows who is already signed in on this browser, so people can go straight back or sign out.
async function showSignedIn() {
  const rows = [];
  for (const r of ["centre", "volunteer", "resident"]) {
    const token = tokenFor(r);
    if (!token) continue;
    try {
      const who = await api("/api/me", { headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` } });
      rows.push({ role: r, label: r === "resident" ? tr("resident_phone_of", { name: who.name }) : `${tr(r === "centre" ? "tab_centre" : "tab_volunteer")}: ${who.name}` });
    } catch (e) { saveToken(r, null); }
  }
  const box = $("signed-in");
  box.classList.toggle("hidden", !rows.length);
  box.innerHTML = rows.length ? `<div class="title">${esc(tr("signed_in_as"))}</div>` : "";
  for (const row of rows) {
    const line = el(`<div class="demo-line"><span>${esc(row.label)}</span><span class="row">
      <a class="btn" href="${HOME[row.role]}">${esc(tr("open"))}</a>
      <button type="button" class="secondary">${esc(tr("sign_out"))}</button></span></div>`);
    line.querySelector("button").onclick = async () => {
      try { await api("/api/logout", { method: "POST", headers: { Authorization: `Bearer ${tokenFor(row.role)}` } }); } catch (e) { /* gone */ }
      saveToken(row.role, null);
      showSignedIn();
    };
    box.appendChild(line);
  }
}

async function init() {
  // Back goes to the previous Awaaz page when there is one, otherwise home.
  $("page-back").onclick = (e) => {
    if (document.referrer.startsWith(location.origin) && history.length > 1) { e.preventDefault(); history.back(); }
  };
  document.querySelectorAll(".role-tabs button").forEach((b) => (b.onclick = () => setRole(b.dataset.role)));
  [status, demo, centres, NGO] = await Promise.all([statusPromise, api("/api/demo-accounts"), api("/api/centres"), api("/api/ngos"), loadPlaces()]);
  fillCentres();
  fillStates();
  fillNgos();
  $("r-ngo-choice").onchange = () => { showOtherNgo(); if ($("r-ngo-choice").value === "__other") $("r-ngo").focus(); };
  $("r-state").onchange = fillCities;
  $("r-city").onchange = fillColleges;
  $("r-college-choice").onchange = () => { showOtherCollege(); if ($("r-college-choice").value === "__other") $("r-college").focus(); };
  document.addEventListener("awaaz-lang", () => { fillCentres(); fillStates(); fillNgos(); renderDemo(); showSignedIn(); if (helper) stopHelper(); rewarm(); });
  setRole(role);
  showSignedIn();
  if (status.live) rewarm = keepLiveWarm(() => (helper ? null : helperUrl())); // voice sign-in starts at once

  // One big voice button, and a small mic beside each field.
  $("voice-guide").onclick = () => {
    if (helper || $("voice-guide").classList.contains("guiding")) { stopHelper(); stopVoice(); setGuide("off"); return; }
    if (status.live) return startHelper();
    setGuide("on");
    guideWithoutGemini().finally(() => setGuide("off"));
  };
  document.querySelectorAll(".mic-mini").forEach((b) => (b.onclick = () => {
    if (status.live) return startHelper(`The person tapped the microphone next to the ${FIELD_NAMES[b.dataset.for]} field. Ask them for it now.`);
    voiceFill(b.dataset.for, b.dataset.kind, b.dataset.for === "resident-choice" ? tr("voice_resident") : null);
  }));

  for (const id of ["signin", "pick-resident", "register"]) {
    $(id).onsubmit = async (e) => {
      e.preventDefault();
      const button = $(id).querySelector("button:not([type=button])");
      const label = button.textContent;
      button.textContent = tr("signing_in");
      await submitVisible();
      button.textContent = label;
    };
  }
  $("show-register").onclick = () => { stopHelper(); show("register"); $("r-name").focus(); rewarm(); };
  $("show-signin").onclick = () => { stopHelper(); show("signin"); rewarm(); };
}

init();
