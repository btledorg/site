#!/usr/bin/env python3
"""
ARTcher patch V8 - Duel moment review (laptop/tablet layout) + Meet-style reactions.

Usage:
    python update_wall.py freedomwall.html
    python update_wall.py freedom.js

Safe to run more than once: an older V8 block is replaced. A .bak copy is written first.
"""
import re
import shutil
import sys

START = "/* ARTCHER_PATCH_V8_START"
END = "ARTCHER_PATCH_V8_END */"
ANCHOR = "/* ARTCHER_PATCH_V7_END */"

PATCH = r"""/* ARTCHER_PATCH_V8_START
   Duel moment review on laptop / tablet:
   - canvas on the left, "Duel moment" card on the right with the team chat open below it
   - phones keep the existing bottom-card layout
   - reactions: spammable, Google-Meet-style floating emojis (with name chips)
   ====================================================================== */
(function () {
    if (window.__artcherV8) return;
    window.__artcherV8 = true;
    var guard = function (fn) { try { return fn(); } catch (e) { console.error("ARTcher patch v8:", e); } };

    /* a few more reactions (shared by the review tray and the in-duel tray) */
    guard(function () {
        Object.assign(__duelReactionNames, {
            "\u2764\uFE0F": "Love",
            "\uD83D\uDC4F": "Clap",
            "\uD83C\uDF89": "Party"
        });
    });

    /* ---------- layout helpers ---------- */
    function isWide() {
        return !!(window.matchMedia && window.matchMedia("(min-width: 700px) and (min-height: 520px)").matches);
    }
    function panelW() { return Math.min(400, Math.max(320, window.innerWidth * 0.30)); }

    function injectStyle() {
        if (document.getElementById("v8-style")) return;
        var s = document.createElement("style");
        s.id = "v8-style";
        s.textContent = [
            /* ---- side-by-side review (laptop / tablet) ---- */
            "body.dr-side-on{--dr-w:clamp(320px,30vw,400px)}",
            "body.dr-pad #view-draw{box-sizing:border-box;padding-right:calc(var(--dr-w) + 28px)}",
            "#duel-review-overlay.dr-side{left:auto;right:16px;top:calc(env(safe-area-inset-top,0px) + 76px);bottom:16px;transform:none;width:var(--dr-w);gap:12px}",
            "#duel-review-overlay.dr-side .dr-card{flex:none}",
            "#duel-review-overlay.dr-side #dr-chat-slot{order:2;flex:1 1 0;min-height:0;display:flex;flex-direction:column}",
            "#duel-review-overlay.dr-side.dr-solo #dr-chat-slot{display:none}",
            "#duel-review-overlay.dr-side #collab-chat-overlay{flex:1 1 0;min-height:0;animation:none;box-shadow:0 12px 32px rgba(15,23,42,.16)}",
            "#duel-review-overlay.dr-side #collab-chat-list{flex:1 1 0;height:auto;min-height:0}",
            "#duel-review-overlay.dr-side #collab-chat-close{display:none}",
            "#duel-review-overlay.dr-side .dr-tools{grid-template-columns:1fr;order:1}",
            "#duel-review-overlay.dr-side .dr-chat-btn,#duel-review-overlay.dr-side .dr-react-btn{display:none}",
            "#duel-review-overlay.dr-side .dr-tray,#duel-review-overlay.dr-side .dr-tray[hidden]{display:flex!important;order:2;gap:2px}",
            "#duel-review-overlay.dr-side .dr-tray button{font-size:24px;height:46px;border-radius:12px;transition:transform .1s,background .1s;touch-action:manipulation}",
            "#duel-review-overlay.dr-side .dr-tray button:hover{background:var(--surface,#fff);transform:translateY(-2px)}",
            "#duel-review-overlay.dr-side .dr-tray button:active{transform:scale(.88)}",
            "#duel-review-overlay.dr-side .dr-next-btn{order:3}",
            /* ---- Meet-style floating reactions ---- */
            "#duel-reaction-float.v8-react-layer{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:1400}",
            ".v8-react{position:absolute;bottom:calc(14px + env(safe-area-inset-bottom,0px));display:flex;flex-direction:column;align-items:center;gap:3px;will-change:transform,opacity;filter:drop-shadow(0 4px 8px rgba(15,23,42,.28))}",
            ".v8-react i{font-style:normal;font-size:var(--v8-s,38px);line-height:1}",
            ".v8-react b{font:700 11px/1 system-ui,sans-serif;color:#fff;background:rgba(15,23,42,.78);padding:3px 8px;border-radius:999px;white-space:nowrap;max-width:120px;overflow:hidden;text-overflow:ellipsis}"
        ].join("\n");
        document.head.appendChild(s);
    }

    /* ---------- canvas + panel are centred together; panel hugs the canvas (not a floating overlay) ---------- */
    var placing = false;
    function resetCanvas() {
        var f = document.getElementById("canvas-frame");
        if (f) f.style.removeProperty("translate");
        document.body.classList.remove("dr-pad");
    }
    function placePanel(o) {
        if (placing) return true;
        placing = true;
        try {
            var props = ["left", "top", "height", "bottom", "right", "width"];
            var clear = function () { props.forEach(function (p) { o.style.removeProperty(p); }); };
            if (!o.classList.contains("dr-side")) { clear(); resetCanvas(); return true; }
            var f = document.getElementById("canvas-frame");
            if (!f) { clear(); return false; }
            var vw = window.innerWidth, vh = window.innerHeight;
            f.style.removeProperty("translate");
            document.body.classList.remove("dr-pad");
            var r = f.getBoundingClientRect();
            if (!r.width) { clear(); return false; }
            var pw = panelW();
            if (r.right + 16 + pw > vw - 12) {              // not enough room beside the canvas: make room
                document.body.classList.add("dr-pad");
                r = f.getBoundingClientRect();
            }
            if (r.right + 16 + pw > vw - 12) pw = vw - 12 - r.right - 16;
            if (pw < 260) { clear(); resetCanvas(); return false; }
            var L = Math.max(12, (vw - (r.width + 16 + pw)) / 2);   // centre the canvas + panel group
            var dx = Math.round(L - r.left);
            f.style.setProperty("translate", dx + "px 0px");
            var top = Math.max(r.top, 70);
            o.style.setProperty("left", Math.round(r.left + dx + r.width + 16) + "px");
            o.style.setProperty("right", "auto");
            o.style.setProperty("width", Math.round(pw) + "px");
            o.style.setProperty("top", Math.round(top) + "px");
            o.style.setProperty("bottom", "auto");
            o.style.setProperty("height", Math.round(Math.max(320, vh - top - 16)) + "px");
            return true;
        } finally { placing = false; }
    }
    var frameWatch = null;
    function watchFrame() {
        var f = document.getElementById("canvas-frame");
        if (!f || frameWatch === f || !window.ResizeObserver) return;
        frameWatch = f;
        new ResizeObserver(function () {
            var o = document.getElementById("duel-review-overlay");
            if (o) guard(function () { placePanel(o); });
        }).observe(f);
    }

    /* ---------- keep the review overlay in the right mode ---------- */
    function syncReview() {
        var o = document.getElementById("duel-review-overlay");
        if (!o) { document.body.classList.remove("dr-side-on"); return; }
        var wide = isWide();
        var solo = typeof __duelIsSoloRemaining === "function" && __duelIsSoloRemaining();
        o.classList.toggle("dr-side", wide);
        o.classList.toggle("dr-solo", solo);
        document.body.classList.toggle("dr-side-on", wide);
        if (!wide) resetCanvas();
        watchFrame();
        if (wide && placePanel(o) === false) {          // canvas + panel cannot fit side by side: use the phone layout
            wide = false;
            o.classList.remove("dr-side");
            document.body.classList.remove("dr-side-on");
            resetCanvas();
        }
        setTimeout(function () { var q = document.getElementById("duel-review-overlay"); if (q && q.classList.contains("dr-side")) guard(function () { placePanel(q); }); }, 250);
        var tray = o.querySelector(".dr-tray");
        if (tray) {
            if (wide) {                                   // emoji bar is always visible beside the canvas
                tray.hidden = false;
                if (!tray.__v8) {
                    tray.__v8 = 1;
                    new MutationObserver(function () {
                        if (o.classList.contains("dr-side") && tray.hidden) tray.hidden = false;
                    }).observe(tray, { attributes: true, attributeFilter: ["hidden"] });
                }
            } else { tray.hidden = (typeof V7 === "undefined" || V7.panel !== "react"); }
        }
        if (!wide || typeof collabChatIsOpen !== "function") return;
        var busy = document.body.classList.contains("duel-replaying") || (typeof __duelReplayBusy !== "undefined" && __duelReplayBusy);
        if (solo) { if (collabChatIsOpen()) guard(collabChatClose); return; }
        if (!busy && typeof collabChannel !== "undefined" && collabChannel && !collabChatIsOpen()) guard(collabChatOpen);
    }

    if (typeof __duelShowReviewOverlay === "function") {
        var prevShow = __duelShowReviewOverlay;
        __duelShowReviewOverlay = function () {
            injectStyle();
            document.body.classList.toggle("dr-side-on", isWide());
            var r = prevShow.apply(this, arguments);
            guard(syncReview);
            return r;
        };
    }
    if (typeof __duelUpdateReviewUI === "function") {
        var prevUpd = __duelUpdateReviewUI;
        __duelUpdateReviewUI = function () {
            var r = prevUpd.apply(this, arguments);
            guard(syncReview);
            return r;
        };
    }
    if (typeof __duelCloseReviewOverlay === "function") {
        var prevClose = __duelCloseReviewOverlay;
        __duelCloseReviewOverlay = function () {
            var r = prevClose.apply(this, arguments);
            document.body.classList.remove("dr-side-on");
            resetCanvas();
            return r;
        };
    }
    /* safety net: whenever the review overlay appears, apply the layout (works even if the wrappers above could not bind) */
    guard(function () {
        new MutationObserver(function () {
            var o = document.getElementById("duel-review-overlay");
            if (o && !o.__v8) { o.__v8 = 1; injectStyle(); guard(syncReview); }
            if (!o && document.body.classList.contains("dr-side-on")) { document.body.classList.remove("dr-side-on"); resetCanvas(); }
        }).observe(document.body, { childList: true });
    });
    console.log("ARTcher patch v8 active");
    var rz = 0;
    window.addEventListener("resize", function () {
        cancelAnimationFrame(rz);
        rz = requestAnimationFrame(function () { guard(syncReview); });
    });
    /* chat stays open next to the canvas: Esc must not close it */
    window.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && document.querySelector("#duel-review-overlay.dr-side")) e.stopImmediatePropagation();
    }, true);

    /* ---------- Meet-style floating reactions ---------- */
    var reduceMotion = function () {
        return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    };

    function floatOne(emoji, name) {
        injectStyle();
        var layer = document.getElementById("duel-reaction-float");
        if (layer && !layer.classList.contains("v8-react-layer")) { layer.remove(); layer = null; }
        if (!layer) {
            layer = document.createElement("div");
            layer.id = "duel-reaction-float";
            layer.className = "v8-react-layer";
            document.body.appendChild(layer);
        }
        while (layer.childElementCount > 60) layer.firstElementChild.remove();

        var vw = window.innerWidth, vh = window.innerHeight;
        var xMin = vw * 0.06, xMax = vw * 0.94;
        if (document.body.classList.contains("dr-side-on")) {   // stay over the canvas, not the side panel
            var cf = document.getElementById("canvas-frame"), cr = cf && cf.getBoundingClientRect();
            if (cr && cr.width > 120) { xMin = cr.left + 24; xMax = cr.right - 24; }
            else { xMin = 36; xMax = Math.max(xMin + 40, vw - panelW() - 70); }
        }
        var calm = reduceMotion();
        var x = xMin + Math.random() * (xMax - xMin);
        var rise = Math.min(vh - 140, vh * (0.5 + Math.random() * 0.28)) * (calm ? 0.4 : 1);
        var sway = calm ? 0 : (Math.random() * 2 - 1) * 70;
        var rot = calm ? 0 : (Math.random() * 30 - 15);
        var dur = (2400 + Math.random() * 1400) * (calm ? 0.6 : 1);

        var el = document.createElement("div");
        el.className = "v8-react";
        el.style.left = x + "px";
        el.style.setProperty("--v8-s", (30 + Math.random() * 16) + "px");
        var ic = document.createElement("i");
        ic.textContent = emoji;
        el.appendChild(ic);
        if (name) {
            var chip = document.createElement("b");
            chip.textContent = name;
            el.appendChild(chip);
        }
        layer.appendChild(el);

        if (!el.animate) { setTimeout(function () { el.remove(); }, 1200); return; }
        var t = function (px, py, r, s) {
            return "translateX(-50%) translate(" + px + "px," + (-py) + "px) rotate(" + r + "deg) scale(" + s + ")";
        };
        var a = el.animate([
            { transform: t(0, 0, 0, 0.4), opacity: 0 },
            { transform: t(sway * 0.3, rise * 0.12, rot * 0.4, 1.2), opacity: 1, offset: 0.12 },
            { transform: t(-sway * 0.5, rise * 0.55, rot * -0.3, 1), opacity: 1, offset: 0.6 },
            { transform: t(sway, rise, rot, 0.9), opacity: 0 }
        ], { duration: dur, easing: "cubic-bezier(.22,.61,.36,1)", fill: "forwards" });
        a.onfinish = a.oncancel = function () { el.remove(); };
    }

    __duelFloatReaction = function (emoji, label, name) { floatOne(emoji, name); };

    /* sending: every tap floats instantly; network sends are batched so spamming never floods the channel */
    var pend = {}, flushTimer = 0;
    function flush() {
        flushTimer = 0;
        Object.keys(pend).forEach(function (e) {
            var n = Math.min(pend[e], 8);
            delete pend[e];
            if (!collabChannel || !__duelReactionNames[e]) return;
            collabSend("duel-reaction", {
                peerId: collabSelfKey, name: collabArtistName(), emoji: e,
                label: __duelReactionNames[e], id: compId, count: n
            });
        });
    }
    __duelSendReaction = function (emoji) {
        if (!collabChannel || (compPhase !== "running" && compPhase !== "ending") || !__duelReactionNames[emoji]) return;
        floatOne(emoji, "You");
        guard(function () { haptic(8); });
        pend[emoji] = (pend[emoji] || 0) + 1;
        if (!flushTimer) flushTimer = setTimeout(flush, 140);   // tray stays open so you can keep tapping
    };
    window.duelSendReaction = __duelSendReaction;

    var lastPing = 0;
    __duelReceiveReaction = function (p) {
        if (!p || p.peerId === collabSelfKey || p.id !== compId || !__duelReactionNames[p.emoji]) return;
        var n = Math.max(1, Math.min(8, parseInt(p.count, 10) || 1));
        var name = String(p.name || "Teammate").slice(0, 24);
        for (var i = 0; i < n; i++) {
            (function (d) { setTimeout(function () { floatOne(p.emoji, name); }, d); })(i * 90);
        }
        var now = Date.now();
        if (now - lastPing > 700) { lastPing = now; guard(function () { __duelSound("notify"); }); }
    };
})();
/* ARTCHER_PATCH_V8_END */
"""


def main():
    if len(sys.argv) < 2:
        print("Usage: python update_wall.py <freedomwall.html | freedom.js>")
        sys.exit(1)
    path = sys.argv[1]
    raw = open(path, "rb").read().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    is_html = path.lower().endswith((".html", ".htm"))
    block = PATCH.strip().replace("\r\n", "\n").replace("\n", nl)

    # remove an older copy of this patch (script wrapper for html, bare block for js)
    raw = re.sub(r"<script id=\"artcher-patch-v8\">.*?</script>[\r\n]*", "", raw, flags=re.S)
    raw = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"[\r\n]*", "", raw, flags=re.S)

    shutil.copyfile(path, path + ".bak")
    # Best: insert INSIDE the duel patch scope (right after the V7 end marker) so the patch
    # sees the same functions/variables as the rest of the app.
    k = raw.rfind(ANCHOR)
    if k != -1:
        k += len(ANCHOR)
        out = raw[:k] + nl + nl + block + nl + raw[k:]
    elif is_html:
        wrapped = '<script id="artcher-patch-v8">' + nl + block + nl + "</script>" + nl
        i = raw.lower().rfind("</body>")
        out = raw[:i] + wrapped + raw[i:] if i != -1 else raw + nl + wrapped
    else:
        out = raw.rstrip() + nl + nl + block + nl

    open(path, "wb").write(out.encode("utf-8"))
    print("Patched " + path + " (backup: " + path + ".bak)")


if __name__ == "__main__":
    main()