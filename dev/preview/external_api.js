// Preview only: a stand-in for Jitsi's IFrame API (external_api.js), enough for client/app.js.
// It puts a placeholder call in the frame, says "joined" after a moment (never, for s=callslow),
// and "left" on hang-up, from our Hang up button or the placeholder's own red button.
(function () {
  "use strict";
  const JOIN_MS = __JOIN_MS__;

  window.JitsiMeetExternalAPI = function (domain, opts) {
    const listeners = {};
    const fire = (name) => (listeners[name] || []).forEach((f) => { try { f({}); } catch (e) { console.error(e); } });
    const frame = document.createElement("iframe");
    frame.src = "/__preview/meet.html?room=" + encodeURIComponent(opts.roomName || "") +
      "&name=" + encodeURIComponent((opts.userInfo || {}).displayName || "") + "&lang=" + encodeURIComponent(opts.lang || "en");
    frame.allow = "camera; microphone";
    frame.style.width = opts.width || "100%";
    frame.style.height = opts.height || "100%";
    frame.style.border = "0";
    opts.parentNode.appendChild(frame);

    const onMessage = (ev) => {
      if (ev.source === frame.contentWindow && ev.data === "preview-hangup") fire("readyToClose");
    };
    window.addEventListener("message", onMessage);
    if (JOIN_MS >= 0) setTimeout(() => fire("videoConferenceJoined"), JOIN_MS);

    this.addListener = (name, f) => { (listeners[name] = listeners[name] || []).push(f); };
    this.executeCommand = (cmd) => { if (cmd === "hangup") setTimeout(() => fire("videoConferenceLeft"), 300); };
    this.dispose = () => { window.removeEventListener("message", onMessage); frame.remove(); };
  };
})();
