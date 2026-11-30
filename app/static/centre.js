// Care centre dashboard: emergencies, approvals with volunteer limits, check-in and feedback.
const $ = (id) => document.getElementById(id);
let centre = null;
let lastEmergencies = 0;

function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.style.display = "block";
  setTimeout(() => (t.style.display = "none"), 3500);
}

function renderProfile() {
  const c = centre;
  $("profile").innerHTML = `
    <div>
      <div class="name">${esc(c.name)} ${c.verified ? `<span class="badge ok">${esc(tr("verified"))}</span>` : `<span class="badge warn">${esc(tr("verification_pending"))}</span>`}</div>
      <div class="muted">${esc(tr(c.kind))}, ${esc(c.address)}, ${esc(placeName(c.city_id))}, ${esc(placeName(c.state))}</div>
    </div>
    <div class="muted">${esc(tr("manager"))}: ${esc(c.manager)}, ${esc(c.phone)}<br>${esc(tr("reg_no"))} ${esc(c.registration_no)}</div>`;
  $("child-rule").classList.toggle("hidden", c.kind !== "childrens_home");
}

function requestCard(q) {
  const who = q.suggested_by_name ? tr("suggested_by", { who: q.suggested_by_name }) : tr("from", { who: q.resident || tr("staff") });
  return el(`<div class="card status-${esc(q.status)}">
    <div class="card-top">
      <div>
        <div class="title">${esc(q.title)} <span class="badge">${esc(tr(q.kind === "need" ? "need" : "event"))}</span>
          ${q.urgency !== "low" ? `<span class="badge warn">${esc(tr(`urgency_${q.urgency}`))}</span>` : ""}</div>
        <div class="meta"><span>${esc(who)}</span><span>${esc(trWhen(q.day, q.time, q.created_at))}</span>
          <span>${esc(tr("asked_on", { when: fmtWhen(q.created_at, uiLang) }))}</span>${q.people ? `<span>${esc(tr("people_n", { n: q.people }))}</span>` : ""}
          <span>${esc(tr("spoken_in", { lang: tr(`lang_${q.language}`) }))}</span></div>
        <div class="quote">“${esc(q.original_text)}”</div>
      </div>
      <div class="actions"></div>
    </div>
    <div class="extra"></div></div>`);
}

async function act(path, body) {
  try { return await api(path, { method: "POST", body }); } catch (e) { toast(e.message); throw e; }
}

async function load() {
  const list = await api(`/api/requests?centre_id=${centre.id}`);

  const emergencies = list.filter((q) => q.status === "emergency");
  $("emergencies").innerHTML = "";
  for (const q of emergencies) {
    const card = el(`<div class="alert"><strong>${esc(tr("emergency", { who: q.resident }))}</strong>
      <div class="quote">“${esc(q.original_text)}”</div>
      <div class="row" style="margin-top:10px"><button class="bad">${esc(tr("attending"))}</button></div></div>`);
    card.querySelector("button").onclick = async () => { await act(`/api/requests/${q.id}/complete`); load(); };
    $("emergencies").appendChild(card);
  }
  if (emergencies.length > lastEmergencies) toast(tr("new_emergency"));
  lastEmergencies = emergencies.length;

  const pending = $("pending");
  pending.innerHTML = "";
  const queue = list.filter((q) => q.status === "pending");
  $("pending-count").textContent = queue.length || "";
  if (!queue.length) pending.innerHTML = `<p class="empty">${esc(tr("empty_pending"))}</p>`;
  for (const q of queue) {
    const card = requestCard(q);
    const limit = el(`<label class="hint">${esc(tr("volunteers_allowed"))} <input type="number" min="1" max="50" value="${q.people || 2}" style="width:72px"></label>`);
    const ok = el(`<button class="ok">${esc(tr("approve"))}</button>`);
    const no = el(`<button class="bad">${esc(tr("reject"))}</button>`);
    ok.onclick = async () => {
      await act(`/api/requests/${q.id}/approve`, { volunteer_limit: Number(limit.querySelector("input").value) });
      toast(tr("approved_toast"));
      load();
    };
    no.onclick = async () => { await act(`/api/requests/${q.id}/reject`); load(); };
    card.querySelector(".actions").append(limit, ok, no);
    pending.appendChild(card);
  }

  await renderApproved(list.filter((q) => q.status === "approved"));

  const done = $("completed");
  done.innerHTML = "";
  for (const q of list.filter((q) => q.status === "completed" && q.resident)) {
    const card = requestCard(q);
    if (q.rating || q.feedback) card.querySelector(".extra").innerHTML = `<div class="rating-line">${q.rating ? `<b>${esc(tr("resident_rated"))} ${esc(ratingText(q.rating))}</b> ` : ""}${q.feedback ? `${esc(tr("resident_said"))} <em>“${esc(q.feedback)}”</em>` : ""}</div>`;
    done.appendChild(card);
  }
  if (!done.children.length) done.innerHTML = `<p class="empty">${esc(tr("empty_completed"))}</p>`;
}

async function renderApproved(items) {
  const box = $("approved");
  const cards = [];
  for (const q of items) {
    const card = requestCard(q);
    card.querySelector(".actions").innerHTML = `<span class="badge ok">${esc(tr("joined_n", { n: q.joined, limit: q.volunteer_limit }))}</span>
      ${q.waitlisted ? `<span class="badge warn">${esc(tr("waitlisted_n", { n: q.waitlisted }))}</span>` : ""}`;
    const finish = el(`<button class="secondary">${esc(tr("mark_completed"))}</button>`);
    finish.onclick = async () => { await act(`/api/requests/${q.id}/complete`); load(); };
    card.querySelector(".actions").appendChild(finish);

    const vols = await api(`/api/requests/${q.id}/volunteers`);
    const extra = card.querySelector(".extra");
    for (const v of vols) {
      const phone = (v.phone || "").replace(/\D/g, "");
      const line = el(`<div class="volunteer-line"><span><b>${esc(v.name)}</b>
        ${v.verified ? `<span class="badge ok">${esc(tr("id_verified"))}</span>` : `<span class="badge warn">${esc(tr("id_pending"))}</span>`}
        <span class="muted">${esc(v.college === "Not a student" ? tr("not_student") : v.college)}${v.city_id ? `, ${esc(placeName(v.city_id))}` : ""}${v.ngo && v.ngo !== "Not applicable" ? ` · ${esc(tr("via", { ngo: v.ngo }))}` : ""}</span>
        ${phone ? `<a class="call-link" href="tel:+91${esc(phone)}">📞 ${esc(phone.replace(/(\d{5})(\d{5})/, "$1 $2"))}</a>` : ""}</span></div>`);
      if (v.status === "confirmed") {
        const hours = el(`<input type="number" min="0.5" max="12" step="0.5" value="2" style="width:72px" aria-label="${esc(tr("hours"))}">`);
        const btn = el(`<button class="ok">${esc(tr("check_in"))}</button>`);
        btn.onclick = async () => {
          const r = await act(`/api/participations/${v.id}/checkin`, { hours: Number(hours.value) });
          toast(tr("checked_in_toast", { name: v.name, points: r.points }));
          load();
        };
        if (q.kind === "event") line.append(el(`<span class="muted">${esc(tr("hours"))}</span>`), hours);
        line.append(btn);
      } else {
        line.appendChild(el(`<span class="badge ${v.status === "waitlist" ? "warn" : "ok"}">${esc(v.status === "waitlist" ? tr("waitlist") : tr("checked_in_h", { h: v.hours }))}</span>`));
      }
      extra.appendChild(line);
    }
    if (q.rating || q.feedback) extra.appendChild(el(`<div class="rating-line">${q.rating ? `<b>${esc(tr("resident_rated"))} ${esc(ratingText(q.rating))}</b> ` : ""}${q.feedback ? `${esc(tr("resident_said"))} <em>“${esc(q.feedback)}”</em>` : ""}</div>`));
    cards.push(card);
  }
  // Swap in all at once so the list never flickers empty while volunteers load.
  $("approved-count").textContent = items.length || "";
  box.innerHTML = items.length ? "" : `<p class="empty">${esc(tr("empty_approved"))}</p>`;
  box.append(...cards);
}

async function init() {
  const me = await requireSignIn("centre");
  showAccount(me);
  showMode($("mode"));
  await loadPlaces();
  centre = (await api("/api/centres")).find((c) => c.id === me.centre_id);
  renderProfile();
  load();
  document.addEventListener("awaaz-lang", () => { renderProfile(); load(); });
  setInterval(() => { if (document.activeElement.tagName !== "INPUT") load(); }, 7000);
}

init();
