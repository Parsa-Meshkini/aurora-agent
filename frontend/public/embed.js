/*!
 * Aurora chat widget. Add to any page on an allowed site:
 *
 *   <script src="https://aurora.parsameshkini.com/embed.js" defer></script>
 *
 * Options (attributes on the script tag):
 *   data-position="left"   put the bubble bottom-left (default: right)
 *   data-label="Ask me"    the bubble's tooltip / accessible name
 *
 * The chat runs in an iframe from Aurora's own origin; the host page's CSS and
 * JavaScript can't reach into it, and the widget's styles live in a shadow root.
 */
(function () {
  "use strict";
  var script = document.currentScript;
  if (!script || window.__auroraWidget) return;
  window.__auroraWidget = true;

  var origin = new URL(script.src).origin;
  var side = script.getAttribute("data-position") === "left" ? "left" : "right";
  var label = script.getAttribute("data-label") || "Chat with Aurora, Parsa's AI assistant";

  var host = document.createElement("div");
  host.setAttribute("data-aurora-widget", "");
  var root = host.attachShadow({ mode: "open" });

  root.innerHTML =
    "<style>" +
    ":host{all:initial}" +
    ".bubble{position:fixed;bottom:20px;" + side + ":20px;z-index:2147483646;width:60px;height:60px;" +
    "border:0;border-radius:18px;cursor:pointer;padding:0;background:#0a0d10 url('" + origin + "/aurora-mark.svg') center/72% no-repeat;" +
    "box-shadow:0 0 0 1px rgba(62,242,216,.35),0 10px 30px rgba(0,0,0,.45),0 0 28px rgba(62,242,160,.25);" +
    "transition:transform .18s ease,box-shadow .18s ease}" +
    ".bubble:hover{transform:translateY(-2px);box-shadow:0 0 0 1px rgba(62,242,216,.6),0 14px 34px rgba(0,0,0,.5),0 0 36px rgba(62,242,160,.4)}" +
    ".bubble:focus-visible{outline:2px solid #3ef2d8;outline-offset:3px}" +
    ".panel{position:fixed;bottom:92px;" + side + ":20px;z-index:2147483647;width:400px;height:min(640px,calc(100vh - 116px));" +
    "border-radius:18px;overflow:hidden;background:#0a0d10;box-shadow:0 0 0 1px rgba(34,43,52,1),0 24px 60px rgba(0,0,0,.55);" +
    "opacity:0;transform:translateY(12px) scale(.98);transform-origin:bottom " + side + ";pointer-events:none;" +
    "transition:opacity .2s ease,transform .2s ease}" +
    ".panel.open{opacity:1;transform:none;pointer-events:auto}" +
    "iframe{width:100%;height:100%;border:0;display:block;color-scheme:dark}" +
    ".close{position:absolute;top:10px;right:10px;width:32px;height:32px;border:0;border-radius:10px;cursor:pointer;" +
    "background:rgba(17,22,27,.85);color:#e7eef2;font:20px/1 system-ui,sans-serif}" +
    ".close:hover{background:#18202a}.close:focus-visible{outline:2px solid #3ef2d8}" +
    "@media (max-width:520px){.panel{inset:0;width:auto;height:auto;bottom:0;border-radius:0}.panel.open~.bubble{display:none}}" +
    "@media (prefers-reduced-motion:reduce){.panel,.bubble{transition:none}}" +
    "</style>" +
    '<div class="panel" role="dialog" aria-label="Aurora chat" aria-hidden="true">' +
    '<button class="close" type="button" aria-label="Close chat">×</button>' +
    "</div>" +
    '<button class="bubble" type="button" aria-expanded="false"></button>';

  var panel = root.querySelector(".panel");
  var bubble = root.querySelector(".bubble");
  var closeButton = root.querySelector(".close");
  bubble.setAttribute("aria-label", label);
  bubble.title = label;

  var frame = null;
  function setOpen(open) {
    // The iframe loads on first open, so the widget costs nothing until used.
    if (open && !frame) {
      frame = document.createElement("iframe");
      frame.src = origin + "/?embed=1";
      frame.title = "Aurora, Parsa Meshkini's AI assistant";
      frame.allow = "microphone; clipboard-write";
      panel.insertBefore(frame, closeButton);
    }
    panel.classList.toggle("open", open);
    panel.setAttribute("aria-hidden", String(!open));
    bubble.setAttribute("aria-expanded", String(open));
    (open ? frame : bubble).focus();
  }

  bubble.addEventListener("click", function () {
    setOpen(!panel.classList.contains("open"));
  });
  closeButton.addEventListener("click", function () {
    setOpen(false);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && panel.classList.contains("open")) setOpen(false);
  });
  // Escape pressed inside the chat (the iframe has focus) arrives as a message.
  window.addEventListener("message", function (e) {
    if (e.origin === origin && e.data && e.data.type === "aurora:close") setOpen(false);
  });

  (document.body || document.documentElement).appendChild(host);
})();
