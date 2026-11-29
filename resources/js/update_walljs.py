#!/usr/bin/env python3
"""
ARTcher deep-link patch  ->  python update_deeplinks_v1.py freedomwall.html

Targeted patch:
  * removes the old one-shot deep-link call from the v5 patch (it ran with the
    old, limited handler and could double-join events)
  * adds a new deep-link router that is called by the Android app
    (window.__handleArtcherDeepLink) and by the page itself on startup
    (Android.consumePendingDeepLink + the page URL)

Supported link parameters (artcher://open?... or https://.../freedomwall.html?...)
  quickdraw=1                  open the studio, Style tab, brush selected
  wall=1                       open the Wall
  leaderboard=1 | more=1       open Leaderboard / More
  view=home|draw|wall|leaderboard|more
  tab=style|ref|text|layers|shapes|post|team|compete   (opens Draw + that tab)
  room=<32 hex>  (or #collab=<32 hex>)                 join a Team room
  event=CODE [&focus=1]        join an event (opens the Wall unless view/tab given)
  tutorial=1                   start the guided tour

Examples
  artcher://open?tab=compete
  artcher://open?view=wall&event=AB12CD
  https://btledorg.github.io/site/events/freedomwall.html?tab=team

Safe to run more than once. A .bak backup is written the first time.
"""
import re
import shutil
import sys
from pathlib import Path

START = "<!-- ARTCHER_DEEPLINK_V1_START -->"
END = "<!-- ARTCHER_DEEPLINK_V1_END -->"

JS = r'''
(function () {
"use strict";
if (window.__artDeepLinkV1) return;
window.__artDeepLinkV1 = true;

const TABS = ["style", "ref", "text", "layers", "shapes", "post", "team", "compete"];
const VIEWS = { home: "home", draw: "draw", studio: "draw", wall: "wall", leaderboard: "leaderboard", lb: "leaderboard", more: "more", settings: "more" };
const KNOWN = ["quickdraw", "wall", "leaderboard", "more", "view", "screen", "tab", "pane", "room", "collab", "event", "tutorial"];

let lastRaw = "", lastAt = 0, tries = 0;

function toast(m) { try { showToast(m); } catch (e) {} }

function parse(raw) {
    const out = new URLSearchParams();
    let s = String(raw || "").trim();
    if (!s) return out;
    let query = "", hash = "";
    const h = s.indexOf("#");
    if (h >= 0) { hash = s.slice(h + 1); s = s.slice(0, h); }
    const q = s.indexOf("?");
    if (q >= 0) query = s.slice(q + 1);
    else if (s.indexOf("=") >= 0 && s.indexOf("://") < 0) query = s;      // bare "tab=team"
    [query, hash].forEach(part => {
        if (!part) return;
        try { new URLSearchParams(part).forEach((v, k) => { if (!out.has(k)) out.set(k, v); }); } catch (e) {}
    });
    return out;
}

function ready() {
    return typeof switchView === "function" && typeof setDrawTab === "function" && !!document.getElementById("view-draw");
}

function go(view, tab) {
    if (view) switchView(view);
    if (view === "draw" && tab) setDrawTab(tab);
}

async function run(p, opts) {
    let view = null, tab = null, quick = false;

    if (p.get("quickdraw") === "1") { view = "draw"; tab = "style"; quick = true; }
    if (p.get("wall") === "1") view = "wall";
    if (p.get("leaderboard") === "1") view = "leaderboard";
    if (p.get("more") === "1") view = "more";

    const v = String(p.get("view") || p.get("screen") || "").toLowerCase();
    if (VIEWS[v]) view = VIEWS[v];

    const t = String(p.get("tab") || p.get("pane") || "").toLowerCase();
    if (TABS.indexOf(t) !== -1) { tab = t; if (!view || view !== "draw") view = "draw"; }

    const room = String(p.get("room") || p.get("collab") || "").toLowerCase();
    const code = String(p.get("event") || "");

    // events and rooms are handled once by the page itself on a normal page load
    if (!opts.boot && code) {
        focusLinkRequested = p.get("focus") === "1";
        const ok = await joinEventByCode(code);
        if (ok && !view && !room) view = "wall";
    }

    if (!opts.boot && room) {
        if (/^[a-f0-9]{32}$/.test(room)) {
            try { setCollabRoomInUrl(room); initializeCollaborationFromInvite(); } catch (e) { console.error(e); }
            return;                                  // the invite flow opens Draw > Team itself
        }
        toast("This collaboration invite link is invalid");
    }

    go(view, tab);
    if (quick) { try { setTool("brush"); } catch (e) {} }
    if (p.get("tutorial") === "1" && typeof startTutorial === "function") startTutorial();
}

function handle(raw, opts) {
    opts = opts || {};
    raw = String(raw || "").trim();
    if (!raw) return false;

    const now = Date.now();
    if (raw === lastRaw && now - lastAt < 1500) return true;     // Android may send the same link twice
    lastRaw = raw; lastAt = now;

    if (!ready()) {                                              // cold start: wait for the app to boot
        if (tries++ < 40) setTimeout(() => { lastRaw = ""; handle(raw, opts); }, 250);
        return false;
    }
    tries = 0;

    const p = parse(raw);
    run(p, opts).catch(e => console.error("Deep link failed.", e));
    return true;
}

window.__handleArtcherDeepLink = raw => handle(raw);
window.handleArtcherDeepLink = window.__handleArtcherDeepLink;

/* build links for sharing / widgets / QR codes: artcherLink({tab:"team"}, true) */
window.artcherLink = function (params, nativeScheme) {
    const q = new URLSearchParams(params || {}).toString();
    return nativeScheme ? "artcher://open?" + q : location.origin + location.pathname + (q ? "?" + q : "");
};

function consumeNative() {
    try {
        if (window.Android && typeof window.Android.consumePendingDeepLink === "function") {
            const link = window.Android.consumePendingDeepLink();
            if (link) handle(link);
        }
    } catch (e) { console.error("consumePendingDeepLink failed.", e); }
}

document.addEventListener("visibilitychange", () => { if (!document.hidden) consumeNative(); });

/* startup: pending link from the Android widget first, then the page URL */
consumeNative();
const here = parse(location.href);
if (KNOWN.some(k => here.has(k))) handle(location.href, { boot: true });
})();
'''

HTML_BLOCK = "\n" + START + "\n<script id=\"artcher-deeplink-v1\">" + JS + "</script>\n" + END + "\n"

OLD_CALL = re.compile(
    r"if\s*\(\s*window\.location\.search\s*\)\s*\{\s*window\.__handleArtcherDeepLink\(\s*window\.location\.href\s*\)\s*;\s*\}"
)


def main():
    if len(sys.argv) < 2:
        print("usage: python update_deeplinks_v1.py freedomwall.html")
        sys.exit(1)
    path = Path(sys.argv[1])
    html = path.read_text(encoding="utf-8")

    backup = path.with_suffix(path.suffix + ".bak")
    if not backup.exists():
        shutil.copyfile(path, backup)

    html = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", html, flags=re.S)

    html, n = OLD_CALL.subn("/* deep link boot call moved to ARTCHER_DEEPLINK_V1 */", html)
    print("Old startup deep-link call removed:" , "yes" if n else "not found (already removed)")

    idx = html.lower().rfind("</body>")
    if idx == -1:
        html += HTML_BLOCK
    else:
        html = html[:idx] + HTML_BLOCK.lstrip("\n") + html[idx:]

    path.write_text(html, encoding="utf-8")
    print("Patched", path, "(backup:", backup.name + ")")


if __name__ == "__main__":
    main()