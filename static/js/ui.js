/* ---------- VANI · UI components ---------- */
import { esc, scriptFont, state } from "./api.js";

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

/* ── Vitality stages ─────────────────────────────────────────────────────── */
export const VITALITY = [
    { max: -9, key: "dormant", label: "Dormant — no one alive remembers it" },
    { max: -4, key: "fading", label: "Fading — spoken by one or two elders" },
    { max: 2, key: "remembered", label: "Remembered — quoted, not used" },
    { max: 8, key: "kept", label: "Kept — a few families still say it" },
    { max: Infinity, key: "alive", label: "Alive — used in our homes today" },
];

export function vitalityOf(v) {
    return VITALITY.find((l) => v <= l.max) || VITALITY[VITALITY.length - 1];
}

/* ── Avatar HTML ─────────────────────────────────────────────────────────── */
export function avatar(user, cls = "") {
    if (!user || !user.avatar) return "";
    return `<img class="avatar ${cls}" src="/avatars/${esc(user.avatar)}" alt="" loading="lazy">`;
}

/* ── Kind badge ──────────────────────────────────────────────────────────── */
export function kindBadge(user) {
    if (!user) return "";
    const map = {
        elder: "Elder",
        institution: "Institution",
        researcher: "Researcher",
        moderator: "Moderator",
        supporter: "Supporter",
    };
    const tag = map[user.kind] || map[user.supporter];
    return tag
        ? `<span class="badge badge--${user.kind || "supporter"}">${esc(tag)}</span>`
        : "";
}

/* ── Date format ─────────────────────────────────────────────────────────── */
export function fmtDate(iso) {
    try {
        return new Date(iso.replace(" ", "T") + " local").toLocaleDateString(
            undefined, { day: "numeric", month: "short" }
        );
    } catch { return ""; }
}

/* ── Vitality bar ────────────────────────────────────────────────────────── */
export function vitalityBar(w) {
    const v = Math.max(-30, Math.min(30, w.vitality || 0));
    const pct = (Math.abs(v) / 30) * 50 + 20;
    const tone = v > 8 ? "alive" : v > 3 ? "kept" : v > -3 ? "remembered"
        : v > -12 ? "fading" : "dormant";
    return `
    <div class="wvit" role="img" aria-label="Vitality ${v}">
      <div class="wvit__bar"><i class="wvit__fill wvit__fill--${tone}" style="width:${pct.toFixed(0)}%"></i></div>
    </div>`;
}

/* ── One word card ───────────────────────────────────────────────────────── */
export function wordCard(w) {
    const tone = vitalityOf(w.vitality || 0).key;
    const voted = w.my_vote || 0;
    const owner = w.owner || {};
    const chips = [
        w.language ? `<span class="chip chip--lang">${esc(w.language)}</span>` : "",
        w.region ? `<span class="chip chip--region">${esc(w.region)}</span>` : "",
        w.usage_context ? `<span class="chip chip--ctx">${esc(w.usage_context)}</span>` : "",
    ].join("");

    return `
  <article class="wcard wcard--${tone}" data-id="${w.id}">
    <header class="wcard__head">
      ${avatar(owner)}
      <div class="wcard__who">
        <b>@${esc(owner.username || "")}</b> ${kindBadge(owner)}
        <small>${esc(owner.display_name || "known only by this name")} · ${fmtDate(w.created_at)}</small>
      </div>
      <span class="wcard__date">${w.featured ? "★ Featured" : ""}</span>
    </header>

    <h2 class="wcard__word">${esc(w.native_word)}</h2>
    <div class="wcard__script script-${esc(w.script_code)}">${esc(w.native_script || "")}</div>
    <p class="wcard__trans">/${esc(w.transliteration)}/</p>

    <dl class="wcard__meaning">
      <dt>English</dt><dd>${esc(w.meaning_english)}</dd>
      ${w.meaning_native ? `<dt>In their own words</dt><dd>${esc(w.meaning_native)}</dd>` : ""}
    </dl>
    ${w.origin_note ? `<p class="wcard__origin">${esc(w.origin_note)}</p>` : ""}
    ${chips ? `<div class="wcard__chips">${chips}</div>` : ""}

    ${vitalityBar(w)}

    <div class="wvit__row">
      <span class="wvit__label">${esc(vitalityOf(w.vitality).label)}</span>
      <span class="wvit__score">${w.vitality || 0}</span>
    </div>

    <div class="wcard__actions">
      <button class="btn btn--small btn--ghost" data-vote="-1" aria-pressed="${voted === -1}">
        👋 Never heard of it</button>
      <button class="btn btn--small btn--primary" data-vote="1" aria-pressed="${voted === 1}">
        ✊ Still using it</button>
    </div>

    <footer class="wcard__foot">
      <button class="btn btn--small btn--ghost" data-like>
        ${w.liked ? "♡" : "♥"} ${w.likes || 0}</button>
      <button class="btn btn--small btn--ghost" data-collect>＋ Collection</button>
      <button class="btn btn--small btn--ghost" data-goto="/@${esc(owner.username)}">Profile</button>
      <span class="wcard__meta">${w.memories || 0} memory ${w.memories === 1 ? "" : "ies"} ·
        ${esc(w.region || "region unknown")} · added by @${esc(owner.username || "")}</span>
    </footer>
  </article>`;
}

/* ── User row ────────────────────────────────────────────────────────────── */
export function userRow(u) {
    const following = u.is_following;
    return `
  <div class="card urow" data-user="${esc(u.username)}">
    ${avatar(u)}
    <div class="urow__text">
      <b>@${esc(u.username)}</b> ${kindBadge(u)}
      <small>${esc(u.bio || "")}</small>
    </div>
    <button class="btn btn--small ${following ? "btn--following" : "btn--primary"}"
            data-follow="${esc(u.username)}">${following ? "Following" : "Follow"}</button>
  </div>`;
}

/* ── Sheet / modal ───────────────────────────────────────────────────────── */
let sheetEl = null;

export function sheet(html, label = "Dialog") {
    closeSheet();
    const wrap = document.createElement("div");
    wrap.className = "sheet";
    wrap.setAttribute("role", "dialog");
    wrap.setAttribute("aria-label", label);
    wrap.innerHTML = `<div class="sheet__box">${html}</div>`;
    wrap.addEventListener("click", (e) => { if (e.target === wrap) closeSheet(); });
    document.getElementById("sheet-root").appendChild(wrap);
    sheetEl = wrap;
    const first = wrap.querySelector("input, textarea, select, button");
    if (first) first.focus();
    return wrap;
}

export function closeSheet() {
    if (sheetEl) sheetEl.remove();
    sheetEl = null;
}

/* ── Top bar ─────────────────────────────────────────────────────────────── */
export function topbar(title) {
    return `
  <div class="topbar__inner">
    <button class="brand" data-goto="/feed">
      <svg class="brand__mark" viewBox="0 0 32 32" aria-hidden="true">
        <rect x="2" y="2" width="28" height="28" rx="8" fill="var(--earth)"/>
        <path d="M9 21 L13 11 L16 19 L19 11 L23 21" stroke="var(--gold)" stroke-width="2.4"
              fill="none" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      <span>VANI<b>.</b></span>
    </button>
    <span class="topbar__title">${esc(title || "")}</span>
    <span class="topbar__actions">
      <a class="btn btn--small btn--ghost" href="#/explore">Explore</a>
      <a class="btn btn--small btn--primary" href="#/submit">+ Add a word</a>
    </span>
  </div>`;
}

/* ── Bind all card event listeners ───────────────────────────────────────── */
export function bindCards(root) {
    $$("[data-vote]", root).forEach((btn) =>
        btn.addEventListener("click", async (e) => {
            e.preventDefault();
            const card = btn.closest("[data-id]");
            const value = Number(btn.dataset.vote);
            const cur = Number(btn.getAttribute("aria-pressed")) || 0;
            const next = cur === value ? 0 : value;
            try {
                await api(`/api/words/${card.dataset.id}/vote`, { method: "POST", body: { value: next } });
                const w = await api(`/api/words/${card.dataset.id}`);
                const fresh = wordCard(w);
                const tmp = document.createElement("div");
                tmp.innerHTML = fresh;
                card.replaceWith(tmp.firstElementChild);
                toast(next === 1 ? "Thread added — the cloth gets stronger"
                    : next === -1 ? "Thread removed" : "Vote withdrawn");
            } catch (err) { toast(err.message, "error"); }
        })
    );

    $$("[data-like]", root).forEach((btn) =>
        btn.addEventListener("click", async (e) => {
            e.preventDefault();
            const card = btn.closest("[data-id]");
            try {
                await api(`/api/words/${card.dataset.id}/like`, { method: "POST" });
                const w = await api(`/api/words/${card.dataset.id}`);
                const tmp = document.createElement("div");
                tmp.innerHTML = wordCard(w);
                card.replaceWith(tmp.firstElementChild);
            } catch (err) { toast(err.message, "error"); }
        })
    );

    $$("[data-follow]", root).forEach((btn) =>
        btn.addEventListener("click", async (e) => {
            e.preventDefault();
            const user = btn.dataset.follow;
            const following = btn.textContent.trim() === "Following";
            await api(
                `/api/users/${encodeURIComponent(user)}/${following ? "unfollow" : "follow"}`,
                { method: "POST" }
            );
            boot();
        })
    );

    $$("[data-goto]", root).forEach((el) =>
        el.addEventListener("click", () => { location.hash = el.dataset.goto; })
    );

    $$("[data-collect]", root).forEach((btn) =>
        btn.addEventListener("click", async (e) => {
            e.preventDefault();
            const id = btn.closest("[data-id]").dataset.id;
            const cols = await api("/api/collections");
            const names = cols.map((c) => c.name).join(", ");
            const pick = prompt(`Add to which collection?${names ? "\n\nExisting: " + names : "\n\nCreate a new name:"}`, "");
            if (!pick) return;
            let col = cols.find((c) => c.name.toLowerCase() === pick.trim().toLowerCase());
            if (!col)
                col = await api("/api/collections", { method: "POST", body: { name: pick.trim() } });
            await api(`/api/collections/${col.id}/words`, { method: "POST", body: { word_id: Number(id) } });
            toast(`Added to "${col.name}"`);
        })
    );
}