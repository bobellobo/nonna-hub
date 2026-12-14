// Preview only (frame.html): shows a page in a frame of an exact device size, scaled to fit.
(function () {
  "use strict";
  const SIZES = {
    tablet: [1280, 800, "Tablet, landscape (10\")"],
    "tablet-portrait": [800, 1280, "Tablet, portrait"],
    "small-tablet": [1024, 600, "Small tablet, landscape (7\")"],
    phone: [390, 844, "Phone"],
    "small-phone": [360, 640, "Small phone"],
    laptop: [1366, 768, "Laptop"],
    desktop: [1920, 1080, "Desktop"],
  };
  const $ = (id) => document.getElementById(id);
  const q = new URLSearchParams(location.search);

  Object.keys(SIZES).forEach((k) => {
    const o = document.createElement("option");
    o.value = k;
    o.textContent = SIZES[k][2] + " " + SIZES[k][0] + "×" + SIZES[k][1];
    $("size").append(o);
  });
  $("size").value = SIZES[q.get("size")] ? q.get("size") : "tablet";
  $("src").value = q.get("src") || "/?s=default";

  function fit() {
    const [w, h] = SIZES[$("size").value];
    const availW = window.innerWidth - 24;
    const availH = window.innerHeight - $("bar").offsetHeight - 24;
    const scale = Math.min(1, availW / w, availH / h);
    const f = $("frame");
    f.style.width = w + "px";
    f.style.height = h + "px";
    f.style.transform = "scale(" + scale + ")";
    $("device").style.width = w * scale + "px";
    $("device").style.height = h * scale + "px";
    $("info").textContent = Math.round(scale * 100) + "%";
  }

  function show(ev) {
    if (ev) ev.preventDefault();
    const next = new URLSearchParams({ size: $("size").value, src: $("src").value });
    history.replaceState(null, "", "?" + next.toString());
    $("frame").src = $("src").value;
    fit();
  }

  $("bar").addEventListener("submit", show);
  $("size").addEventListener("change", show);
  window.addEventListener("resize", fit);
  show();
})();
