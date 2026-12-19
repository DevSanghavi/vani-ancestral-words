/* ---------- VANI · API client + shared state ---------- */
const TOKEN_KEY = "vani_token";

export const state = {
    token: localStorage.getItem(TOKEN_KEY) || "",
    me: null,
    theme: localStorage.getItem("vani_theme") || "day",
    lang: localStorage.getItem("vani_lang") || "en",
    route: { name: "feed", params: {} },
};

export function esc(s = "") {
    return String(s ?? "").replace(
        /[&<>"']/g,
        (c) =>
            ({
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#39;",
            })[c],
    );
}

export function toast(msg, tone = "info") {
    const root = document.getElementById("toast-root");
    const div = document.createElement("div");
    div.className = `toast toast--${tone}`;
    div.textContent = msg;
    root.appendChild(div);
    setTimeout(() => div.remove(), 3200);
}

export async function api(path, { method = "GET", body, form } = {}) {
    const headers = {};
    const opts = { method, headers };
    if (state.token) headers.Authorization = `Bearer ${state.token}`;
    if (body !== undefined) {
        headers["Content-Type"] = "application/json";
        opts.body = JSON.stringify(body);
    }
    if (form !== undefined) opts.body = form;

    const res = await fetch(path, opts);
    let data = null;
    try {
        data = await res.json();
    } catch {
        /* empty body */
    }
    if (!res.ok) {
        const msg = (data && data.detail) || `Request failed (${res.status})`;
        throw new Error(msg);
    }
    return data;
}

export async function refreshMe() {
    if (!state.token) {
        state.me = null;
        return null;
    }
    try {
        state.me = await api("/api/me");
        return state.me;
    } catch {
        state.token = "";
        localStorage.removeItem(TOKEN_KEY);
        state.me = null;
        return null;
    }
}

export const scriptFont = (code) =>
    ({
        devanagari: "var(--f-hindi)",
        tamil: "var(--f-tamil)",
        telugu: "var(--f-telugu)",
        kannada: "var(--f-kannada)",
        bengali: "var(--f-bengali)",
        gurmukhi: "var(--f-gurmukhi)",
        odia: "var(--f-odia)",
        malayalam: "var(--f-malayalam)",
        persioarabic: "var(--f-arabic)",
        "pers-o-arabic": "var(--f-arabic)",
    })[code] || "inherit";
