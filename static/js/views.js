/* ---------- VANI · Views (auth, feed, explore, word detail, submit, profile, collections, about, settings, admin) ---------- */
import { api, esc, state, toast } from "./api.js";
import {
    $,
    $$,
    avatar,
    closeSheet,
    fmtDate,
    kindBadge,
    sheet,
    topbar,
    vitalityBar,
    vitalityOf,
    wordCard,
    userRow,
} from "./ui.js";

// views.js cannot import boot() from app.js (circular), so it dispatches
// an event that app.js listens to. This keeps the module graph one-directional.
export function bootRefresh() {
    window.dispatchEvent(new Event("vani:refresh"));
}

/* ================================================================ AUTH */
export function viewAuth() {
    $("#topbar").innerHTML = "";
    $("#tabbar").innerHTML = "";
    $("#view").innerHTML = `
  <div class="auth">
    <div class="auth__mark">वाणी</div>
    <h1 class="auth__title">VANI</h1>
    <p class="auth__sub">Words our grandparents spoke — that we forgot</p>
    <div class="card" style="padding:18px">
      <div class="tabs" role="tablist">
        <button role="tab" data-tab="login" aria-selected="true">Log in</button>
        <button role="tab" data-tab="register" aria-selected="false">Sign up</button>
      </div>
      <form id="authForm">
        <div class="field" id="nameField" hidden>
          <label for="fName">Display name</label>
          <input id="fName" autocomplete="name" placeholder="Optional">
        </div>
        <div class="field">
          <label for="fUser">Username</label>
          <input id="fUser" autocomplete="username" required minlength="3" maxlength="30"
                 placeholder="e.g. baiga_folk">
          <small class="mono">You are known only by this name. Never your real name.</small>
        </div>
        <div class="field">
          <label for="fPass">Password</label>
          <input id="fPass" type="password" autocomplete="current-password" required minlength="6">
        </div>
        <button class="btn btn--primary" type="submit" style="width:100%">Continue</button>
      </form>
      <p class="mono" style="margin-top:12px">Free &amp; open. Nothing is sold, nothing is tracked.</p>
    </div>
  </div>`;

    let mode = "login";
    const tabs = $$(".tabs button");
    tabs.forEach((b) =>
        b.addEventListener("click", () => {
            mode = b.dataset.tab;
            tabs.forEach((x) =>
                x.setAttribute("aria-selected", String(x === b)),
            );
            $("#nameField").hidden = mode === "login";
        }),
    );

    $("#authForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            const payload = {
                username: $("#fUser").value.trim(),
                password: $("#fPass").value,
            };
            const res =
                mode === "login"
                    ? await api("/api/login", { method: "POST", body: payload })
                    : await api("/api/register", {
                          method: "POST",
                          body: { ...payload, kind: "member" },
                      });
            state.token = res.access_token;
            localStorage.setItem("vani_token", res.access_token);
            bootRefresh();
        } catch (err) {
            toast(err.message, "error");
        }
    });
}

/* ================================================================ FEED */
export async function viewFeed() {
    $("#view").innerHTML = `
    <h1 class="page-title">Your loom</h1>
    <p class="page-sub">Words from the people you follow appear first — like reels, but for language.</p>
    <div class="tabs" id="feedTabs">
      <button data-sort="following" aria-selected="true">Following</button>
      <button data-sort="new">New</button>
      <button data-sort="top">Most loved</button>
      <button data-sort="old">Oldest</button>
    </div>
    <div id="feedList"><div class="empty">Woven…</div></div>`;

    let sort = "following";
    $$("#feedTabs button").forEach((b) =>
        b.addEventListener("click", () => {
            sort = b.dataset.sort;
            $$("#feedTabs button").forEach((x) =>
                x.setAttribute("aria-selected", String(x === b)),
            );
            load();
        }),
    );

    async function load() {
        let words;
        try {
            words = await api(`/api/feed?sort=${sort}&limit=30`);
        } catch (e) {
            viewAuth();
            return;
        }
        const list = $("#feedList");
        if (!words.length) {
            list.innerHTML = `
        <div class="card empty">
          <div class="empty__glyph">🧺</div>
          <h3>No words yet</h3>
          <p>Ask your grandmother, your auntie, or the old men under the tree —<br>
          then add the word here so the next generation does not lose it.</p>
          <a class="btn btn--primary" href="#/submit">Add the first word</a>
        </div>`;
            return;
        }
        list.innerHTML = words.map(wordCard).join("");
        bindCards(list);
    }
    await load();
}

/* ================================================================ EXPLORE */
export async function viewExplore(params) {
    const q = params.get("q") || "";
    const language = params.get("language") || "";

    $("#view").innerHTML = `
    <h1 class="page-title">Explore</h1>
    <p class="page-sub">Search by word, pronunciation, meaning, region or tag.</p>
    <form id="searchForm" class="row">
      <input id="q" value="${esc(q)}" placeholder="try: गaram, phulwari, बाळ, garam khana" autocomplete="off">
      <button class="btn btn--primary" type="submit">Find</button>
    </form>
    <div id="filterChips" class="stack" style="margin-top:14px"></div>
    <div id="exploreList" style="margin-top:16px"><div class="empty">Searching…</div></div>`;

    const { languages, regions } = await api("/api/languages");
    const chips = [
        ...languages.map((l) => ({
            key: "language",
            value: l.language,
            label: l.language,
            count: l.c,
        })),
        ...regions.map((r) => ({
            key: "region",
            value: r.region,
            label: "📍 " + r.region,
            count: r.c,
        })),
    ];
    $("#filterChips").innerHTML = chips
        .map(
            (c) => `
    <button class="pill" data-key="${esc(c.key)}" data-value="${esc(c.value)}"
            aria-pressed="${c.value === language}">${esc(c.label)} (${c.c})</button>`,
        )
        .join("");

    $$("#filterChips .pill").forEach((p) =>
        p.addEventListener("click", () => {
            const on = p.getAttribute("aria-pressed") === "true";
            $$("#filterChips .pill").forEach((x) =>
                x.setAttribute("aria-pressed", "false"),
            );
            if (!on) p.setAttribute("aria-pressed", "true");
            const next = on ? "" : p.dataset.value;
            const key = p.dataset.key;
            location.hash = `#/explore?${key}=${encodeURIComponent(next)}${q ? `&q=${encodeURIComponent(q)}` : ""}`;
        }),
    );

    $("#searchForm").addEventListener("submit", (e) => {
        e.preventDefault();
        location.hash = `#/explore?q=${encodeURIComponent($("#q").value.trim())}${language ? `&language=${encodeURIComponent(language)}` : ""}`;
    });

    const qs = new URLSearchParams();
    if (q) qs.set("q", q);
    if (language) qs.set("language", language);
    const words = await api("/api/explore?" + qs.toString());
    $("#exploreList").innerHTML = words.length
        ? words.map(wordCard).join("")
        : `<div class="card empty"><div class="empty__glyph">🔍</div>
       <h3>Nothing found</h3><p>Try a different spelling, or add the word yourself.</p>
       <a class="btn btn--primary" href="#/submit">Add it</a></div>`;
    bindCards($("#exploreList"));
}

/* ================================================================ WORD DETAIL */
export async function viewWord(params) {
    const id = params.get("id");
    const w = await api(`/api/words/${id}`);
    const tone = vitalityOf(w.vitality).key;

    $("#view").innerHTML = `
  <article class="wcard wcard--${tone}">
    <header class="wcard__head">
      ${avatar(w.owner)}
      <div class="wcard__who">
        <b>@${esc(w.owner.username)}</b> ${kindBadge(w.owner)}
        <small>${fmtDate(w.created_at)}</small>
      </div>
      <span class="spacer"></span>
      <button class="btn btn--small btn--ghost" data-goto="/@${esc(w.owner.username)}">Profile</button>
    </header>

    <h2 class="wcard__word">${esc(w.native_word)}</h2>
    <div class="wcard__script script-${esc(w.script_code)}">${esc(w.native_script || "")}</div>
    <p class="wcard__trans">/${esc(w.transliteration)}/</p>

    <dl class="wcard__meaning">
      <dt>English</dt><dd>${esc(w.meaning_english)}</dd>
      ${w.meaning_native ? `<dt>In their own words</dt><dd>${esc(w.meaning_native)}</dd>` : ""}
      ${w.origin_note ? `<dt>Where it comes from</dt><dd>${esc(w.origin_note)}</dd>` : ""}
      ${w.usage_context ? `<dt>When it is used</dt><dd>${esc(w.usage_context)}</dd>` : ""}
    </dl>

    <div class="wcard__chips">
      ${w.language ? `<span class="chip chip--lang">${esc(w.language)}</span>` : ""}
      ${w.region ? `<span class="chip chip--region">${esc(w.region)}</span>` : ""}
      ${
          w.tags
              ? w.tags
                    .split(",")
                    .map((t) => `<span class="chip">${esc(t.trim())}</span>`)
                    .join("")
              : ""
      }
    </div>

    ${vitalityBar(w)}

    <div class="wvit__row">
      <span class="wvit__label">${esc(vitalityOf(w.vitality).label)}</span>
      <span class="wvit__score">${w.vitality || 0}</span>
    </div>

    <div class="wcard__actions">
      <button class="btn btn--small btn--ghost" data-vote="-1" aria-pressed="${w.my_vote === -1}">
        👋 Never heard of it</button>
      <button class="btn btn--small btn--primary" data-vote="1" aria-pressed="${w.my_vote === 1}">
        ✊ Still using it</button>
      <button class="btn btn--small btn--ghost" data-like>
        ${w.liked ? "♡" : "♥"} ${w.likes || 0}</button>
      <button class="btn btn--small btn--ghost" data-collect>＋ Collection</button>
    </div>
  </article>

  <h2 class="section-title">Memories ${w.memories || ""}</h2>
  <div id="memoryList" class="stack"></div>

  <form id="memoryForm" class="card" style="padding:16px;margin-top:12px">
    <div class="field">
      <label for="mText">I heard this word when…</label>
      <textarea id="mText" rows="3" maxlength="600" required
        placeholder="My grandmother used to say this while grinding millet in the morning."></textarea>
    </div>
    <button class="btn btn--primary" type="submit">Add memory</button>
  </form>`;

    const memories = await api(`/api/words/${id}/memories`);
    $("#memoryList").innerHTML = memories.length
        ? memories
              .map(
                  (m) => `
        <div class="card" style="padding:14px">
          <p style="margin:0">${esc(m.text)}</p>
          <small class="mono">— @${esc(m.username)} · ${fmtDate(m.created_at)}</small>
        </div>`,
              )
              .join("")
        : `<div class="empty"><p>No memories yet. Be the first to record one.</p></div>`;

    bindCards($("#view"));
    $("#memoryForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            await api("/api/memories", {
                method: "POST",
                body: { word_id: w.id, text: $("#mText").value },
            });
            toast("Memory recorded 🕯️");
            viewWord(params);
        } catch (err) {
            toast(err.message, "error");
        }
    });
}

/* ================================================================ SUBMIT */
export function viewSubmit() {
    if (!state.me) {
        location.hash = "#/feed";
        return;
    }
    sheet(
        `
    <h2 class="sheet__title">Add an ancestral word</h2>
    <p class="sheet__sub">Write it the way it is actually spoken. Then write it the way
      outsiders would read it. Both matter equally.</p>
    <form id="wordForm">
      <div class="field"><label for="wNative">Word in its own language *</label>
        <input id="wNative" required maxlength="80" placeholder="e.g. बेलपत्त्रा"></div>
      <div class="row2">
        <div class="field"><label for="wScript">In its own script (optional)</label>
          <input id="wScript" maxlength="200" placeholder="e.g. bel-pat-tra"></div>
        <div class="field"><label for="wScriptCode">Writing system</label>
          <select id="wScriptCode">
            <option value="latin">Latin / Roman</option>
            <option value="devanagari">Devanagari</option>
            <option value="bengali">Bengali</option>
            <option value="gurmukhi">Gurmukhi</option>
            <option value="gujarati">Gujarati</option>
            <option value="kannada">Kannada</option>
            <option value="telugu">Telugu</option>
            <option value="tamil">Tamil</option>
            <option value="malayalam">Malayalam</option>
            <option value="odia">Odia</option>
            <option value="perso-arabic">Perso-Arabic</option>
          </select></div>
      </div>
      <div class="field"><label for="wTrans">How to pronounce it in English *</label>
        <input id="wTrans" required maxlength="180"
          placeholder="e.g. bel-pat-tra — leaf of the ribbon vine"></div>
      <div class="field"><label for="wMeaningEn">Meaning in English *</label>
        <input id="wMeaningEn" required maxlength="400"></div>
      <div class="field"><label for="wMeaningNa">Meaning in its own language</label>
        <textarea id="wMeaningNa" rows="2" maxlength="400"></textarea></div>
      <div class="field"><label for="wOrigin">Where it comes from / who told you</label>
        <input id="wOrigin" maxlength="400" placeholder="e.g. My grandmother, village Khiron"></div>
      <div class="row2">
        <div class="field"><label for="wLang">Language family</label>
          <input id="wLang" maxlength="60" placeholder="e.g. Gondi, Ahirani, Bhojpuri"></div>
        <div class="field"><label for="wRegion">District / region</label>
          <input id="wRegion" maxlength="80" placeholder="e.g. Mandla, MP"></div>
      </div>
      <div class="field"><label for="wCtx">When is it used?</label>
        <input id="wCtx" maxlength="200" placeholder="e.g. wedding rituals, monsoon sowing"></div>
      <div class="field"><label for="wTags">Tags (comma separated)</label>
        <input id="wTags" maxlength="240" placeholder="forest, food, farming, grandmother"></div>
      <div class="sheet__actions">
        <button type="button" class="btn btn--ghost" id="cancel">Cancel</button>
        <button type="submit" class="btn btn--primary">Post the word</button>
      </div>
    </form>`,
        "Add a word",
    );

    $("#cancel").addEventListener("click", closeSheet);
    $("#wordForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            const id = (
                await api("/api/words", {
                    method: "POST",
                    body: {
                        native_word: $("#wNative").value.trim(),
                        native_script: $("#wScript").value.trim(),
                        transliteration: $("#wTrans").value.trim(),
                        meaning_english: $("#wMeaningEn").value.trim(),
                        meaning_native: $("#wMeaningNa").value.trim(),
                        origin_note: $("#wOrigin").value.trim(),
                        usage_context: $("#wCtx").value.trim(),
                        language: $("#wLang").value.trim(),
                        region: $("#wRegion").value.trim(),
                        tags: $("#wTags").value.trim(),
                        script: $("#wScriptCode").value,
                    },
                })
            ).id;
            closeSheet();
            toast("Word posted — thank you for saving it 🕯️");
            location.hash = `#/word?id=${id}`;
        } catch (err) {
            toast(err.message, "error");
        }
    });
}

/* ================================================================ PROFILE */
export async function viewProfile(params) {
    const username = params.get("user") || (state.me && state.me.username);
    const u = await api(`/api/users/${encodeURIComponent(username)}`);

    $("#view").innerHTML = `
  <div class="card profile">
    ${avatar(u, "avatar--lg")}
    <h1>@${esc(u.username)} ${kindBadge(u)}</h1>
    <p class="mono">${esc(u.display_name || "known only by this name")}</p>
    <p class="profile__bio">${esc(u.bio || "")}</p>
    <div class="profile__stats">
      <div><b>${u.words_count}</b><span>words</span></div>
      <div><b>${u.followers}</b><span>followers</span></div>
      <div><b>${u.following}</b><span>following</span></div>
    </div>
    <button class="btn ${u.is_following ? "btn--following" : "btn--primary"}"
            data-follow="${esc(u.username)}">
      ${u.is_following ? "✓ Following" : "+ Follow"}</button>
  </div>
  <div id="wordList" style="margin-top:16px"><div class="empty">Loading…</div></div>`;

    const words = await api(`/api/users/${encodeURIComponent(username)}/words`);
    $("#wordList").innerHTML = words.length
        ? words.map(wordCard).join("")
        : `<div class="card empty"><div class="empty__glyph">🧺</div>
       <h3>No words yet</h3><p>Ask @${esc(u.username)} to record their first word.</p></div>`;
    bindCards($("#wordList"));
}

/* ================================================================ COLLECTIONS */
export async function viewCollections() {
    if (!state.me) {
        location.hash = "#/feed";
        return;
    }
    const list = await api("/api/collections");
    $("#view").innerHTML = `
    <h1 class="page-title">Your collections</h1>
    <p class="page-sub">Baskets of words, grouped the way your family grouped them.</p>
    <form id="colForm" class="card" style="padding:16px;margin-bottom:16px">
      <div class="row2">
        <div class="field"><label for="cName">Name</label>
          <input id="cName" required maxlength="60" placeholder="e.g. Gondi kitchen words"></div>
        <button class="btn btn--primary" type="submit">Create</button>
      </div>
    </form>
    <div id="colList" class="stack"></div>`;

    $("#colForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const c = await api("/api/collections", {
            method: "POST",
            body: { name: $("#cName").value },
        });
        toast("Collection created");
        viewCollections();
    });

    $("#colList").innerHTML = list.length
        ? list
              .map(
                  (c) => `
    <div class="card" data-col="${c.id}">
      <div class="row">
        <b>${esc(c.name)}</b>
        <span class="spacer"></span>
        <button class="btn btn--small btn--ghost" data-del-col="${c.id}">Delete</button>
      </div>
      <p class="mono">${esc(c.description || "")}</p>
      <div class="word-list" data-words="${c.id}"></div>
      <button class="btn btn--small btn--ghost" data-add-col="${c.id}">+ Add a word</button>
    </div>`,
              )
              .join("")
        : `<div class="card empty"><div class="empty__glyph">🗀</div>
       <h3>No collections yet</h3><p>Group words the way your family grouped them.</p></div>`;

    for (const c of list) {
        const words = await api(`/api/collections/${c.id}`);
        $(`[data-words="${c.id}"]`).innerHTML = words.words.length
            ? words.words
                  .map(
                      (w) => `
          <div class="word-row">
            <b>${esc(w.native_word)}</b>
            <span class="mono">/${esc(w.transliteration)}/</span>
            <span>${esc(w.meaning_english)}</span>
          </div>`,
                  )
                  .join("")
            : `<p class="mono">No words in this collection yet.</p>`;
    }

    $$("[data-add-col]").forEach((btn) =>
        btn.addEventListener("click", async () => {
            const id = btn.dataset.addCol;
            const q = prompt("Paste a word URL or ID:");
            if (!q) return;
            const wid = q.includes("id=")
                ? new URLSearchParams(q.split("?")[1]).get("id")
                : q;
            await api(`/api/collections/${id}/words`, {
                method: "POST",
                body: { word_id: Number(wid) },
            });
            viewCollections();
        }),
    );

    $$("[data-del-col]").forEach((btn) =>
        btn.addEventListener("click", async () => {
            if (!confirm("Remove this collection?")) return;
            await api(`/api/collections/${btn.dataset.delCol}`, {
                method: "DELETE",
            });
            viewCollections();
        }),
    );
}

/* ================================================================ ABOUT */
export async function viewAbout() {
    const stats = await api("/api/public/stats");
    $("#view").innerHTML = `
  <h1 class="page-title">Why VANI exists</h1>
  <p class="page-sub">Every fortnight, a village dialect loses a word. Nobody notices. We noticed.</p>

  <div class="card" style="padding:20px;margin-bottom:16px">
    <h2 class="section-title">What is alive right now</h2>
    <div class="stat-grid">
      <div><b>${stats.words}</b><span>words recorded</span></div>
      <div><b>${stats.languages}</b><span>languages</span></div>
      <div><b>${stats.regions}</b><span>regions</span></div>
      <div><b>${stats.contributors}</b><span>contributors</span></div>
      <div><b>${stats.memories}</b><span>memories</span></div>
    </div>
  </div>

  <div class="card" style="padding:20px;margin-bottom:16px">
    <h2 class="section-title">How VANI is kept free forever</h2>
    <p>VANI never charges the people who record words. Grandmothers, children,
      village elders and school students use it free, forever.</p>
    <ul class="list">
      <li><b>Institutions</b> pay for a licence to run their own district archive.</li>
      <li><b>Researchers</b> pay for bulk API access to a citable dataset.</li>
      <li><b>Regional-language publishers and EdTech</b> sponsor the word of the day.</li>
      <li><b>Supporters</b> give ₹499 a year to keep the servers on.</li>
    </ul>
    <p class="mono">No advertisements. No user data sold. No paywall on any word.</p>
  </div>

  <div class="card" style="padding:20px">
    <h2 class="section-title">Become a contributor</h2>
    <p>Record a word from your grandmother. It takes 30 seconds and it outlives us all.</p>
    <a class="btn btn--primary" href="#/submit">+ Add a word</a>
  </div>`;
}

/* ================================================================ SETTINGS */
export async function viewSettings() {
    const me = state.me;
    $("#view").innerHTML = `
  <h1 class="page-title">Your loom</h1>
  <form id="meForm" class="card" style="padding:20px">
    <div class="field"><label for="mName">Display name</label>
      <input id="mName" value="${esc(me.display_name || "")}" maxlength="60"></div>
    <div class="field"><label for="mBio">About you</label>
      <textarea id="mBio" rows="2" maxlength="300">${esc(me.bio || "")}</textarea></div>
    <div class="field"><label for="mScript">Preferred writing system</label>
      <select id="mScript">
        <option value="latin">Latin / Roman</option>
        <option value="devanagari">Devanagari</option>
        <option value="bengali">Bengali</option>
        <option value="gurmukhi">Gurmukhi</option>
        <option value="gujarati">Gujarati</option>
        <option value="kannada">Kannada</option>
        <option value="telugu">Telugu</option>
        <option value="tamil">Tamil</option>
        <option value="malayalam">Malayalam</option>
        <option value="odia">Odia</option>
        <option value="perso-arabic">Perso-Arabic</option>
      </select></div>
    <div class="field"><label for="mSupport">Supporter tier</label>
      <select id="mSupport">
        <option value="">Not a supporter</option>
        <option value="friend">Friend — ₹499/year</option>
        <option value="sustainer">Sustainer — ₹1,499/year</option>
        <option value="patron">Patron — ₹4,999/year</option>
      </select></div>
    <button class="btn btn--primary" type="submit">Save</button>
  </form>

  <div class="hr"></div>

  <h2 class="section-title">Your archive</h2>
  <div class="card" style="padding:16px;margin-bottom:12px">
    <p>Download everything you have contributed as JSON. Researchers cite it, schools use it.</p>
    <button class="btn btn--small btn--ghost" id="exportBtn">⇥ Export my words</button>
  </div>

  <div class="hr"></div>

  <h2 class="section-title">Sign out</h2>
  <button class="btn btn--ghost" id="logoutBtn">Log out</button>`;

    $("#mScript").value = me.script || "latin";
    $("#mSupport").value = me.supporter || "";

    $("#meForm").addEventListener("submit", async () => {
        await api("/api/me", {
            method: "PATCH",
            body: {
                display_name: $("#mName").value,
                bio: $("#mBio").value,
                script: $("#mScript").value,
                supporter: $("#mSupport").value,
            },
        });
        toast("Saved");
        bootRefresh();
    });

    $("#exportBtn").addEventListener("click", async () => {
        const blob = await (await api("/api/admin/export")).blob();
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "vani-archive.json";
        a.click();
    });

    $("#logoutBtn").addEventListener("click", async () => {
        await api("/api/logout", { method: "POST" });
        state.token = "";
        localStorage.removeItem("vani_token");
        state.me = null;
        bootRefresh();
    });
}

/* ================================================================ ADMIN */
export async function viewAdmin() {
    if (!state.me || !["moderator", "institution"].includes(state.me.kind)) {
        $("#view").innerHTML = `<div class="card empty">
      <div class="empty__glyph">📢</div>
      <h3>Moderator panel</h3><p>Log in as an elder, institution or moderator.</p></div>`;
        return;
    }
    const s = await api("/api/admin/stats");
    $("#view").innerHTML = `
  <h1 class="page-title">Moderator panel</h1>
  <div class="stat-grid card" style="padding:18px;margin-bottom:16px">
    <div><b>${s.users}</b><span>people</span></div>
    <div><b>${s.words}</b><span>words</span></div>
    <div><b>${s.languages}</b><span>languages</span></div>
    <div><b>${s.regions}</b><span>regions</span></div>
    <div><b>${s.elders}</b><span>verified contributors</span></div>
    <div><b>${s.memories}</b><span>memories</span></div>
    <div><b>${s.vitality}</b><span>total vitality</span></div>
  </div>
  <div id="adminList"></div>`;

    const rows = await api("/api/admin/words");
    $("#adminList").innerHTML = rows
        .map(
            (w) => `
    <div class="card admin-row" data-id="${w.id}">
      <b>${esc(w.native_word)}</b>
      <span class="mono">${esc(w.transliteration)}</span>
      <span>vitality ${w.vitality}</span>
      <button class="btn btn--small btn--primary" data-feature="${w.id}">★ Feature</button>
    </div>`,
        )
        .join("");

    $$("[data-feature]").forEach((b) =>
        b.addEventListener("click", async () => {
            await api(`/api/admin/words/${b.dataset.feature}/feature`, {
                method: "POST",
                body: { featured: true },
            });
            viewAdmin();
        }),
    );
}

/* ================================================================ BIND CARDS */
export function bindCards(root) {
    $$("[data-vote]", root).forEach((btn) =>
        btn.addEventListener("click", async (e) => {
            e.preventDefault();
            const card = btn.closest("[data-id]");
            const value = Number(btn.dataset.vote);
            const cur = Number(btn.getAttribute("aria-pressed")) || 0;
            const next = cur === value ? 0 : value;
            try {
                await api(`/api/words/${card.dataset.id}/vote`, {
                    method: "POST",
                    body: { value: next },
                });
                const w = await api(`/api/words/${card.dataset.id}`);
                const fresh = wordCard(w);
                const tmp = document.createElement("div");
                tmp.innerHTML = fresh;
                card.replaceWith(tmp.firstElementChild);
                toast(
                    next === 1
                        ? "Thread added — the cloth gets stronger"
                        : next === -1
                          ? "Thread removed"
                          : "Vote withdrawn",
                );
            } catch (err) {
                toast(err.message, "error");
            }
        }),
    );

    $$("[data-like]", root).forEach((btn) =>
        btn.addEventListener("click", async (e) => {
            e.preventDefault();
            const card = btn.closest("[data-id]");
            try {
                await api(`/api/words/${card.dataset.id}/like`, {
                    method: "POST",
                });
                const w = await api(`/api/words/${card.dataset.id}`);
                const tmp = document.createElement("div");
                tmp.innerHTML = wordCard(w);
                card.replaceWith(tmp.firstElementChild);
            } catch (err) {
                toast(err.message, "error");
            }
        }),
    );

    $$("[data-follow]", root).forEach((btn) =>
        btn.addEventListener("click", async (e) => {
            e.preventDefault();
            const user = btn.dataset.follow;
            const following = btn.textContent.trim() === "Following";
            await api(
                `/api/users/${encodeURIComponent(user)}/${following ? "unfollow" : "follow"}`,
                { method: "POST" },
            );
            bootRefresh();
        }),
    );

    $$("[data-goto]", root).forEach((el) =>
        el.addEventListener("click", () => {
            location.hash = el.dataset.goto;
        }),
    );

    $$("[data-collect]", root).forEach((btn) =>
        btn.addEventListener("click", async (e) => {
            e.preventDefault();
            const id = btn.closest("[data-id]").dataset.id;
            const cols = await api("/api/collections");
            const names = cols.map((c) => c.name).join(", ");
            const pick = prompt(
                `Add to which collection?${names ? "\n\nExisting: " + names : "\n\nCreate a new name:"}`,
                "",
            );
            if (!pick) return;
            let col = cols.find(
                (c) => c.name.toLowerCase() === pick.trim().toLowerCase(),
            );
            if (!col)
                col = await api("/api/collections", {
                    method: "POST",
                    body: { name: pick.trim() },
                });
            await api(`/api/collections/${col.id}/words`, {
                method: "POST",
                body: { word_id: Number(id) },
            });
            toast(`Added to "${col.name}"`);
        }),
    );
}
