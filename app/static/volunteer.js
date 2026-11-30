// Volunteer app: approved feed by state and city, join with limits and waitlist, suggestions, impact profile.
const $ = (id) => document.getElementById(id);
const ICON = { games: "🎲", music: "🎵", storytelling: "📖", reading: "📰", workshop: "🎨", celebration: "🎉",
  conversation: "🗣️", medicines: "💊", clothing: "🧥", books: "📚", repairs: "🔧", food: "🍚" };
let me = null;

function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.style.display = "block";
  setTimeout(() => (t.style.display = "none"), 3500);
}

async function loadProfile() {
  const p = await api(`/api/volunteers/${me.volunteer_id}`);
  $("profile").innerHTML = `
    <div>
      <div class="name">${esc(p.name)} ${p.verified ? `<span class="badge ok">${esc(tr("id_verified"))}</span>` : `<span class="badge warn">${esc(tr("id_pending"))}</span>`}</div>
      <div class="muted">${esc(p.college === "Not a student" ? tr("not_student") : p.college)}${p.city_id ? `, ${esc(placeName(p.city_id))}` : ""}</div>
      ${p.ngo && p.ngo !== "Not applicable" ? `<div class="muted">${esc(tr("via", { ngo: p.ngo }))}</div>` : ""}
    </div>
    <div class="row" style="gap:28px">
      <div class="stat"><b>${p.points}</b><span class="muted">${esc(tr("impact_points"))}</span></div>
      <div class="stat"><b>${p.hours}</b><span class="muted">${esc(tr("verified_hours"))}</span></div>
      <div class="stat"><b class="faces-stat">${[3, 2, 1].filter((n) => p.ratings[n]).map((n) => `${FACES[n]}${p.ratings[n]}`).join(" ") || "–"}</b>
        <span class="muted">${esc(tr(Object.keys(p.ratings).length ? "happy_visits" : "no_ratings"))}</span></div>
    </div>`;
  const label = { waitlist: ["warn", "waitlist"], checked_in: ["ok", "attended"], confirmed: ["ok", "confirmed"] };
  $("joined").innerHTML = p.joined.length ? p.joined.map((j) => `<div style="margin-top:8px">${esc(j.title)}
      <span class="muted">${esc(tr("at", { centre: j.centre }))}</span> <span class="badge ${label[j.status][0]}">${esc(tr(label[j.status][1]))}</span>${j.rating ? ` <span class="badge">${esc(ratingText(j.rating))}</span>` : ""}</div>`).join("")
    : `<p class="hint">${esc(tr("nothing_joined"))}</p>`;
  $("history").innerHTML = p.history.length ? p.history.map((h) => `<div style="margin-top:8px"><b>+${h.amount}</b> ${esc(h.reason)}</div>`).join("")
    : `<p class="hint">${esc(tr("points_appear"))}</p>`;
}

// State and city pickers; the volunteer's own city is chosen first.
function fillPlaces() {
  const st = $("state-filter"), ct = $("city-filter");
  const keepState = st.value || store(`awaaz-feed-state-${me.volunteer_id}`) || PLACES.find((s) => s.cities.some((c) => c.id === me.city_id))?.id || "AP";
  st.innerHTML = PLACES.map((s) => `<option value="${s.id}">${esc(s.name[uiLang] || s.name.en)}</option>`).join("");
  st.value = keepState;
  const s = PLACES.find((x) => x.id === st.value) || PLACES[0];
  const keepCity = ct.dataset.value ?? store(`awaaz-feed-city-${me.volunteer_id}`) ?? me.city_id;
  ct.innerHTML = `<option value="">${esc(tr("all_cities_in", { state: s.name[uiLang] || s.name.en }))}</option>` +
    s.cities.map((c) => `<option value="${c.id}">${esc(c.name[uiLang] || c.name.en)}</option>`).join("");
  ct.value = s.cities.some((c) => c.id === keepCity) ? keepCity : "";
  ct.dataset.value = ct.value;
  $("near-title").textContent = tr("near_you", { place: ct.value ? placeName(ct.value) : placeName(st.value) });
}

async function loadFeed() {
  const kind = $("filter").value;
  const where = $("city-filter").value ? `&city=${$("city-filter").value}` : `&state=${$("state-filter").value}`;
  const items = (await api(`/api/feed?volunteer_id=${me.volunteer_id}${where}`)).filter((q) => !kind || q.kind === kind);
  const box = $("feed");
  box.innerHTML = items.length ? "" : `<p class="empty">${esc(tr("empty_feed"))}</p>`;
  for (const q of items) {
    const spots = Math.max(0, (q.volunteer_limit || 1) - q.joined);
    const action = q.my_status
      ? `<span class="badge ok">${esc(tr(q.my_status === "waitlist" ? "on_waitlist" : "youre_in"))}</span>`
      : `<button>${esc(tr(spots ? "join" : "join_waitlist"))}</button>`;
    const card = el(`<div class="tile">
      <div class="icon">${ICON[q.category] || "🤝"}</div>
      <div class="title">${esc(q.title)}</div>
      <div><b>${esc(trWhen(q.day, q.time, q.created_at))}</b></div>
      <div class="hint posted">${esc(tr("posted_on", { when: fmtWhen(q.created_at, uiLang) }))}</div>
      <div class="muted">${esc(q.centre)}${q.centre_verified ? ` <span class="verified">${esc(tr("verified_centre"))}</span>` : ""}<br>${esc(q.address)}</div>
      <div class="quote">“${esc(q.original_text)}”</div>
      ${q.centre_kind === "childrens_home" ? `<div class="hint">${esc(tr("with_staff"))}</div>` : ""}
      <div class="foot">
        <span class="badge ${spots ? "ok" : "warn"}">${esc(spots ? tr("spots_left", { n: spots, limit: q.volunteer_limit }) : tr(q.my_status ? "full" : "full_waitlist"))}</span>
        ${action}</div></div>`);
    if (!q.my_status) {
      card.querySelector("button").onclick = async () => {
        try {
          const r = await api(`/api/requests/${q.id}/join`, { method: "POST" });
          toast(r.status === "confirmed" ? tr("toast_in", { centre: q.centre }) : tr("toast_waitlist"));
        } catch (e) { toast(e.message); }
        loadFeed();
        loadProfile();
      };
    }
    box.appendChild(card);
  }
}

async function fillSuggestCentres() {
  const centres = await api(`/api/centres?state=${$("state-filter").value}`);
  $("suggest-centre").innerHTML = centres.map((c) => `<option value="${c.id}">${esc(c.name)}, ${esc(placeName(c.city_id))}</option>`).join("");
}

async function init() {
  me = await requireSignIn("volunteer");
  showAccount(me);
  showMode($("mode"));
  await loadPlaces();
  fillPlaces();
  $("state-filter").onchange = () => { $("city-filter").dataset.value = ""; store(`awaaz-feed-state-${me.volunteer_id}`, $("state-filter").value); store(`awaaz-feed-city-${me.volunteer_id}`, ""); fillPlaces(); loadFeed(); fillSuggestCentres(); };
  $("city-filter").onchange = () => { $("city-filter").dataset.value = $("city-filter").value; store(`awaaz-feed-city-${me.volunteer_id}`, $("city-filter").value); fillPlaces(); loadFeed(); };
  $("filter").onchange = loadFeed;
  document.addEventListener("awaaz-lang", () => { fillPlaces(); loadFeed(); loadProfile(); fillSuggestCentres(); });
  fillSuggestCentres();

  $("suggest").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await api("/api/suggestions", { method: "POST", body: { centre_id: Number($("suggest-centre").value), text: $("suggest-text").value } });
      $("suggest-text").value = "";
      toast(tr("toast_suggested"));
    } catch (err) { toast(err.message); }
  };
  $("suggest-mic").onclick = async () => {
    $("suggest-mic").textContent = tr("listening");
    const r = await listen(uiLang);
    $("suggest-mic").textContent = tr("speak");
    if (r.text) $("suggest-text").value = r.text;
    else toast(r.reason === "unsupported" ? tr("voice_needs") : tr("didnt_catch"));
  };
  loadProfile();
  loadFeed();
  setInterval(loadFeed, 8000);
}

init();
