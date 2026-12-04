// Preview only: the placeholder call frame (meet.html). The family member appears when
// external_api.js says they joined.
(function () {
  "use strict";
  const q = new URLSearchParams(location.search);
  document.getElementById("meet-room").textContent = q.get("room") || "";
  document.getElementById("meet-who").textContent = q.get("lang") === "fr" ? "La famille" : "Family";
  window.addEventListener("message", (ev) => {
    if (ev.data === "preview-peer") document.getElementById("meet-remote").hidden = false;
  });
})();
