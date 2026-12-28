// The video call, for the tablet (app.js) and the family's app (/family/): Jitsi in a frame of the
// page, through its IFrame API, so nobody ever leaves NonnaHub or meets Jitsi's own pages (name,
// camera check, "get the app", goodbye). Hanging up is the page's own button.
// The page decides what to show around the frame; this file only runs the call.
(function () {
  "use strict";

  const LOAD_TIMEOUT_MS = 20 * 1000;
  const MAX_MS = 2 * 60 * 60 * 1000;  // never leave a forgotten call running (camera and microphone on)
  const ALONE_MS = 60 * 1000;         // everyone left: time to come back after a lost connection, then it ends
  const HANGUP_MS = 3000;

  const CONFIG = {
    prejoinConfig: { enabled: false },
    disableDeepLinking: true,
    enableClosePage: false,
    startWithAudioMuted: false,
    startWithVideoMuted: false,
    // The name is the account's (or the senior's), and the call is only this family's
    readOnlyName: true,
    disableProfile: true,
    disableInviteFunctions: true,
    disableThirdPartyRequests: true,
    // Nothing on the picture but the people
    hideConferenceSubject: true,
    hideConferenceTimer: true,
    conferenceInfo: { alwaysVisible: [], autoHide: [] },
    disableModeratorIndicator: true,
    connectionIndicators: { disabled: true },
    remoteVideoMenu: { disabled: true },
    disableSelfViewSettings: true,
    disablePolls: true,
    disableReactions: true,
    disableShortcuts: true,
    enableNoisyMicDetection: false,
    enableNoAudioDetection: false,
    // Of Jitsi's messages, only those about a camera or microphone that doesn't work
    notifications: [
      "deviceError.cameraError", "deviceError.cameraPermission",
      "deviceError.microphoneError", "deviceError.microphonePermission"
    ]
  };

  let script = null;

  // Also called while a call rings, so that it opens faster. meetUrl: the room's address.
  function load(meetUrl) {
    if (window.JitsiMeetExternalAPI) return Promise.resolve();
    if (!script) {
      script = new Promise((resolve, reject) => {
        const s = document.createElement("script");
        s.src = new URL(meetUrl).origin + "/external_api.js";
        s.onload = resolve;
        s.onerror = () => {
          s.remove();
          script = null; // allow a retry on the next press
          reject(new Error("load"));
        };
        document.head.appendChild(s);
      });
    }
    const timeout = new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), LOAD_TIMEOUT_MS));
    return Promise.race([script, timeout]);
  }

  // o: { url, parent (element), name, lang, buttons (Jitsi's toolbar),
  //      onJoined(), onOthers(count, left): someone joined, or left (left: everyone did), onEnd(failed) }
  // onEnd comes exactly once, unless close() is called. Returns { hangUp(), close() }.
  function open(o) {
    let api = null, over = false, aloneTimer = null, maxTimer = null;
    const others = new Set(); // by ID: after a lost connection Jitsi announces the same people again

    function close() {
      if (over) return false;
      over = true;
      clearTimeout(aloneTimer);
      clearTimeout(maxTimer);
      if (api) {
        try { api.dispose(); } catch (e) { /* frame already gone */ }
      }
      o.parent.replaceChildren();
      return true;
    }

    function end(failed) {
      if (close()) o.onEnd(!!failed);
    }

    function hangUp() {
      if (over) return;
      if (!api) return end();
      try { api.executeCommand("hangup"); } catch (e) { /* ignore */ }
      setTimeout(end, HANGUP_MS); // Jitsi normally answers with videoConferenceLeft; don't wait for it forever
    }

    (async () => {
      let meet;
      try {
        meet = new URL(o.url);
        await load(o.url);
        if (over) return; // hung up while loading
        api = new window.JitsiMeetExternalAPI(meet.host, {
          roomName: decodeURIComponent(meet.pathname.replace(/^\/+/, "")),
          parentNode: o.parent,
          width: "100%",
          height: "100%",
          lang: o.lang,
          userInfo: { displayName: o.name },
          configOverwrite: Object.assign({}, CONFIG, { toolbarButtons: o.buttons })
        });
      } catch (e) {
        return end(true);
      }
      api.addListener("videoConferenceJoined", () => o.onJoined());
      api.addListener("participantJoined", (p) => {
        others.add(p.id);
        clearTimeout(aloneTimer);
        o.onOthers(others.size, false);
      });
      api.addListener("participantLeft", (p) => {
        if (!others.delete(p.id)) return;
        if (!others.size) {
          clearTimeout(aloneTimer);
          aloneTimer = setTimeout(hangUp, ALONE_MS);
        }
        o.onOthers(others.size, !others.size);
      });
      api.addListener("videoConferenceLeft", () => end());
      api.addListener("readyToClose", () => end());
      maxTimer = setTimeout(hangUp, MAX_MS);
    })();

    return { hangUp, close };
  }

  // The same call in a tab of its own, for a browser where the frame doesn't work: also with the
  // name filled in and without the first page.
  function link(url, name) {
    return url + "#userInfo.displayName=" + encodeURIComponent(JSON.stringify(name || "")) +
      "&config.prejoinConfig.enabled=false&config.disableDeepLinking=true";
  }

  window.NonnaCall = { load, open, link };
})();
