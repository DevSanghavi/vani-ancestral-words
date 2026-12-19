/* ---------- VANI · router & boot ---------- */
import { api, state, refreshMe } from "./api.js";
import {
    viewAuth,
    viewFeed,
    viewExplore,
    viewWord,
    viewSubmit,
    viewProfile,
    viewCollections,
    viewAbout,
    viewSettings,
    viewAdmin,
} from "./views.js";
import { $, topbar } from "./ui.js";

export function boot() {
    refreshMe().then((me) => {
        state.me = me;
        route();
    });
}

function route() {
    const hash = location.hash || "#/feed";
    const [path, query] = hash.substring(1).split("?");
    const params = new URLSearchParams(query || "");
    const parts = path.split("/").filter(Boolean);
    const view = parts[0] || "feed";

    // Auth gate — protected views require a logged-in user
    const protectedViews = [
        "feed",
        "explore",
        "submit",
        "word",
        "collections",
        "settings",
        "admin",
    ];
    if (!state.me && protectedViews.includes(view)) {
        viewAuth();
        return;
    }
    if (state.me && (view === "auth" || view === "login")) {
        location.hash = "#/feed";
        return;
    }

    // topbar
    if (view === "auth" || view === "login") {
        $("#topbar").innerHTML = "";
    } else {
        $("#topbar").innerHTML = topbar(viewTitle(view));
    }

    // tabbar (only on main views)
    if (!["auth", "login"].includes(view)) {
        $("#tabbar").innerHTML = tabbarHtml(view);
    } else {
        $("#tabbar").innerHTML = "";
    }

    switch (view) {
        case "feed":
            viewFeed();
            break;
        case "explore":
            viewExplore(params);
            break;
        case "submit":
            viewSubmit();
            break;
        case "word":
            viewWord(params);
            break;
        case "collections":
            viewCollections();
            break;
        case "about":
            viewAbout();
            break;
        case "settings":
            viewSettings();
            break;
        case "admin":
            viewAdmin();
            break;
        case "auth":
        case "login":
            viewAuth();
            break;
        default:
            if (view.startsWith("@")) {
                viewProfile(params);
            } else {
                location.hash = "#/feed";
            }
    }
}

function viewTitle(view) {
    const titles = {
        feed: "Your loom",
        explore: "Explore",
        submit: "Add a word",
        collections: "Collections",
        about: "About VANI",
        settings: "Settings",
        admin: "Moderator panel",
    };
    return titles[view] || "VANI";
}

function tabbarHtml(active) {
    const items = [
        ["feed", "#/feed", "🧵", "Loom"],
        ["explore", "#/explore", "🔍", "Search"],
    ];
    if (state.me) {
        items.push(["submit", "#/submit", "✚", "Add"]);
        items.push(["collections", "#/collections", "🗀", "Saved"]);
        items.push(["settings", "#/settings", "⚙", "Settings"]);
    }
    items.push(["about", "#/about", "°", "About"]);

    return `
    <nav class="tabbar" aria-label="Primary">
        ${items
            .map(
                ([name, href, glyph, label]) =>
                    `<a href="${href}" aria-current="${active === name ? "page" : "false"}">
                <span>${glyph}</span>${label}
            </a>`,
            )
            .join("")}
    </nav>`;
}

window.addEventListener("hashchange", route);
window.addEventListener("vani:refresh", route);
boot();
