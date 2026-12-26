// Prepares a photo on the phone before it is sent (family.js): a 1920 px JPEG and a 320 px
// thumbnail, so uploads are small and the server needs no image library. Re-encoding also drops
// the photo's metadata (GPS location included).
(function () {
  "use strict";
  const PHOTO_SIDE = 1920, THUMB_SIDE = 320;

  async function decode(file) {
    if (window.createImageBitmap) {
      try { return await createImageBitmap(file, { imageOrientation: "from-image" }); } catch (e) { /* try <img> */ }
    }
    const url = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      return img;
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  function encode(src, side, quality) {
    const w = src.naturalWidth || src.width, h = src.naturalHeight || src.height;
    const scale = Math.min(1, side / Math.max(w, h));
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(w * scale));
    c.height = Math.max(1, Math.round(h * scale));
    const g = c.getContext("2d");
    g.fillStyle = "#fff"; // transparent PNGs: white, not black
    g.fillRect(0, 0, c.width, c.height);
    g.drawImage(src, 0, 0, c.width, c.height);
    return new Promise((ok, fail) => c.toBlob((b) => (b ? ok(b) : fail(new Error("encode"))), "image/jpeg", quality));
  }

  function base64(blob) {
    return new Promise((ok, fail) => {
      const r = new FileReader();
      r.onload = () => ok(String(r.result).split(",", 2)[1]);
      r.onerror = () => fail(r.error);
      r.readAsDataURL(blob);
    });
  }

  // {photo, thumb} in base64 as the server wants them, and a preview address for an <img>.
  // Throws when this phone can't read the photo.
  window.preparePhoto = async function (file) {
    const src = await decode(file);
    const photo = await encode(src, PHOTO_SIDE, 0.85);
    const thumb = await encode(src, THUMB_SIDE, 0.8);
    if (src.close) src.close();
    return { photo: await base64(photo), thumb: await base64(thumb), preview: URL.createObjectURL(thumb) };
  };
})();
