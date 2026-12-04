// Preview only: the placeholder call frame (meet.html).
(function () {
  "use strict";
  const q = new URLSearchParams(location.search);
  document.getElementById("meet-room").textContent = q.get("room") || "";
  document.getElementById("meet-who").textContent = q.get("lang") === "fr" ? "La famille" : "Family";
  document.getElementById("meet-end").onclick = () => parent.postMessage("preview-hangup", "*");
})();
