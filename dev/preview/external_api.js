// Preview only: a stand-in for Jitsi's IFrame API (external_api.js), enough for client/app.js.
// It puts a placeholder call in the frame, says "joined" after a moment (never, for s=callslow),
// then has one family member join a little later (never, for s=callalone), and says "left" on
// hang-up. In the family's app, the tablet only joins once it doesn't ring any more, unless nobody
// answered.
(function () {
  "use strict";
  const JOIN_MS = __JOIN_MS__;
  const PEER_MS = __PEER_MS__;

  window.JitsiMeetExternalAPI = function (domain, opts) {
    const listeners = {};
    let peers = 0;
    const timers = [];
    const fire = (name, data) => (listeners[name] || []).forEach((f) => { try { f(data || {}); } catch (e) { console.error(e); } });
    const frame = document.createElement("iframe");
    frame.src = "/__preview/meet.html?room=" + encodeURIComponent(opts.roomName || "") +
      "&name=" + encodeURIComponent((opts.userInfo || {}).displayName || "") + "&lang=" + encodeURIComponent(opts.lang || "en");
    frame.allow = "camera; microphone";
    frame.style.width = opts.width || "100%";
    frame.style.height = opts.height || "100%";
    frame.style.border = "0";
    opts.parentNode.appendChild(frame);

    if (JOIN_MS >= 0) {
      timers.push(setTimeout(() => fire("videoConferenceJoined"), JOIN_MS));
      if (PEER_MS >= 0) {
        const family = location.pathname.startsWith("/family/");
        const join = async () => {
          if (family) {
            const d = await fetch("api/tablet").then((r) => r.json());
            if (d.ringing) return timers.push(setTimeout(join, 1000));
            if (d.activity[0] && d.activity[0].kind === "no_answer") return;
          }
          peers = 1;
          frame.contentWindow.postMessage("preview-peer", "*");
          fire("participantJoined", { id: "peer", displayName: "Family" });
        };
        timers.push(setTimeout(join, JOIN_MS + PEER_MS));
      }
    }

    this.addListener = (name, f) => { (listeners[name] = listeners[name] || []).push(f); };
    this.getNumberOfParticipants = () => 1 + peers;
    this.executeCommand = (cmd) => { if (cmd === "hangup") setTimeout(() => fire("videoConferenceLeft"), 300); };
    this.dispose = () => { timers.forEach(clearTimeout); frame.remove(); };
  };
})();
