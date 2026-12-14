// Preview only: cycles a few coloured "photos" in slideshow.html.
(function () {
  "use strict";
  const looks = ["slide-a", "slide-b", "slide-c"];
  let i = 0;
  const slide = document.getElementById("slide");
  const next = () => { slide.className = "slide " + looks[i++ % looks.length]; };
  next();
  setInterval(next, 4000);
})();
