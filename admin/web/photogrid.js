// The photos on the tablet, a page at a time. A touch on one shows it large, to change its note or
// delete it; Select deletes several. Used by the family's app (only your own can be changed or
// deleted) and by the dashboard (all of them can be deleted).
//
// photoGrid(box, options) fills box and returns {load(page), draw(), reset()}. options:
//   fetch(page)   -> {photos: [{id, name, at, note, mine}], page, pages, total, mine}, or null (it says why itself).
//                    mine: how many of them all this person may delete (missing: all)
//   remove(ids)   -> true once they are deleted (it says why not itself)
//   note(ids, text) -> why it wasn't saved, "" when it was, null when logged out. Missing: notes
//                    are shown but can't be changed. Only one's own photos can have theirs changed.
//   lang(), senior(), ago(at)
(function () {
  "use strict";
  const TEXTS = {
    en: {
      count: { one: "{n} photo", other: "{n} photos" }, from: "From {name}", from_you: "From you",
      select: "Select", hint: "Tap the photos to delete", hint_mine: "Tap the photos to delete (only yours)",
      picked: { one: "{n} selected", other: "{n} selected" }, all: "Select this page", none: "Clear this page",
      photo: "Photo", close: "Close", remove_one: "Delete this photo", not_removed: "The photo wasn't deleted. Try again.",
      open_hint: "Tap one of your photos to edit its note or delete it", open_hint_admin: "Click a photo to see it larger or delete it",
      note_label: "Note shown with this photo", note_save: "Save",
      remove: "Delete", cancel: "Cancel", prev: "Previous", next: "Next", page: "Page {p} of {n}", pages: "Pages of photos",
      confirm: { one: "Delete this photo from {senior}'s tablet? This can't be undone.",
        other: "Delete these {n} photos from {senior}'s tablet? This can't be undone." }
    },
    fr: {
      count: { one: "{n} photo", other: "{n} photos" }, from: "De {name}", from_you: "De vous",
      select: "Sélectionner", hint: "Touchez les photos à supprimer", hint_mine: "Touchez les photos à supprimer (seulement les vôtres)",
      picked: { one: "{n} sélectionnée", other: "{n} sélectionnées" }, all: "Toute la page", none: "Aucune de la page",
      photo: "Photo", close: "Fermer", remove_one: "Supprimer cette photo", not_removed: "La photo n'a pas été supprimée. Réessayez.",
      open_hint: "Touchez une de vos photos pour modifier son mot ou la supprimer", open_hint_admin: "Cliquez sur une photo pour la voir en grand ou la supprimer",
      note_label: "Mot affiché avec cette photo", note_save: "Enregistrer",
      remove: "Supprimer", cancel: "Annuler", prev: "Précédent", next: "Suivant", page: "Page {p} sur {n}", pages: "Pages de photos",
      confirm: { one: "Supprimer cette photo de la tablette de {senior} ? C'est définitif.",
        other: "Supprimer ces {n} photos de la tablette de {senior} ? C'est définitif." }
    }
  };

  function el(tag, cls) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    return e;
  }

  window.photoGrid = function (box, options) {
    let data = null;           // the page shown
    let picking = false;
    const picked = new Set();  // photo ids, kept from one page to another
    let turn = 0;              // an answer to an older question is ignored
    let busy = false;
    let opened = null;         // the photo shown large: {back, app, id}

    const bar = el("div", "shots-bar"), text = el("span", "shots-text"), grid = el("ul", "shots"), pager = el("nav", "pager");
    const where = el("span");
    const make = (cls, onclick) => {
      const b = el("button", "btn small " + cls);
      b.type = "button";
      b.onclick = onclick;
      return b;
    };
    const select = make("ghost", () => { picking = true; draw(); });
    const all = make("ghost", pickPage), remove = make("danger", removePicked);
    const cancel = make("ghost", () => { stop(); draw(); });
    const prev = make("ghost", () => turnTo(-1)), next = make("ghost", () => turnTo(1));
    text.setAttribute("role", "status");
    const hint = el("p", "help shots-hint");
    bar.append(text, select, all, remove, cancel);
    pager.append(prev, where, next);
    box.replaceChildren(bar, hint, grid, pager);
    window.addEventListener("hashchange", close); // another page of the app

    const t = () => TEXTS[options.lang()] || TEXTS.en;
    function say(s, vals) {
      let str = s;
      if (typeof s !== "string") {
        let form = vals.n === 1 ? "one" : "other";
        try { form = new Intl.PluralRules(options.lang()).select(vals.n); } catch (e) { /* old browser */ }
        str = s[form] || s.other;
      }
      const v = Object.assign({ senior: options.senior() }, vals);
      return str.replace(/\{(\w+)\}/g, (m, k) => (k in v ? v[k] : m));
    }

    const mayPick = (p) => p.mine !== false;
    const pickable = () => data.photos.filter(mayPick);

    function stop() {
      picking = false;
      picked.clear();
    }

    const author = (p) => (p.mine ? t().from_you : p.name ? say(t().from, { name: p.name }) : "—");

    function card(p) {
      const li = el("li"), img = el("img"), meta = el("span", "meta"), who = el("strong"), when = el("span", "muted");
      img.alt = "";
      img.loading = "lazy";
      img.src = "api/photos/" + encodeURIComponent(p.id) + "/thumb";
      who.textContent = author(p);
      when.textContent = options.ago(p.at);
      meta.append(who, when);
      if (p.note) {
        const note = el("span", "shot-note");
        note.textContent = p.note;
        meta.prepend(note);
      }
      if (!picking) { // a touch opens it
        const show = el("button", "shot-open");
        show.type = "button";
        show.dataset.id = p.id;
        show.onclick = () => open(p);
        show.append(img, meta);
        li.append(show);
        return li;
      }
      if (!mayPick(p)) {
        li.append(img, meta);
        li.classList.add("faded");
        return li;
      }
      const label = el("label"), check = el("input");
      check.type = "checkbox";
      check.checked = picked.has(p.id);
      check.onchange = () => {
        if (check.checked) picked.add(p.id);
        else picked.delete(p.id);
        drawBar();
      };
      label.append(check, img, meta);
      li.append(label);
      return li;
    }

    // One photo, large, with what can be done with it: its note (one's own), Delete.
    // It sits in the page's .app, so a call from the tablet still comes over it.
    function open(p) {
      close();
      const s = t(), app = box.closest(".app") || document.body;
      const back = el("div", "viewer"), sheet = el("form", "viewer-box card"), head = el("div", "viewer-head");
      const title = el("div"), who = el("strong"), when = el("span", "muted"), shut = make("ghost square", close), img = el("img");
      const error = el("p", "form-error"), buttons = el("div", "buttons");
      sheet.setAttribute("role", "dialog");
      sheet.setAttribute("aria-modal", "true");
      sheet.setAttribute("aria-label", s.photo);
      who.textContent = author(p);
      when.textContent = options.ago(p.at);
      title.append(who, when);
      shut.textContent = "✕";
      shut.title = shut.ariaLabel = s.close;
      head.append(title, shut);
      // The thumbnail at once, then the photo itself.
      const url = "api/photos/" + encodeURIComponent(p.id);
      img.alt = "";
      img.src = url + "/thumb";
      const full = new Image();
      full.onload = () => { img.src = full.src; };
      full.src = url + "/full";
      sheet.append(head, img);

      let input = null, save = null;
      const changed = () => !!input && input.value.trim() !== (p.note || "");
      if (p.mine && options.note) {
        const label = el("label", "note-label");
        input = el("textarea", "photo-note");
        input.rows = 2;
        input.maxLength = data.note_max || 140;
        input.value = p.note || "";
        label.textContent = s.note_label;
        label.append(input);
        save = make("", null);
        save.type = "submit";
        save.textContent = s.note_save;
        save.disabled = true;
        input.oninput = () => { save.disabled = !changed(); };
        buttons.append(save);
        sheet.append(label);
      } else if (p.note) {
        const note = el("p", "shot-note");
        note.textContent = p.note;
        sheet.append(note);
      }
      const remove = make("danger", null);
      if (mayPick(p)) {
        remove.textContent = s.remove_one;
        buttons.append(remove);
      }
      error.setAttribute("role", "alert");
      sheet.append(error);
      if (buttons.children.length) sheet.append(buttons);

      const view = opened = { back, app, id: p.id };
      const work = async (job) => { // job: true once done
        [input, save, remove, shut].forEach((x) => { if (x) x.disabled = true; });
        error.textContent = "";
        const done = await job();
        if (opened !== view || !data) return; // logged out meanwhile
        [input, remove, shut].forEach((x) => { if (x) x.disabled = false; });
        if (save) save.disabled = !changed();
        if (!done) return;
        picked.delete(p.id);
        close();
        await load();
      };
      sheet.onsubmit = (ev) => {
        ev.preventDefault();
        if (!changed()) return;
        work(async () => {
          const why = await options.note([p.id], input.value);
          if (why) error.textContent = why;
          return why === "";
        });
      };
      remove.onclick = () => {
        if (!confirm(say(s.confirm, { n: 1 }))) return;
        work(async () => {
          const done = await options.remove([p.id]);
          if (!done) error.textContent = s.not_removed;
          return done;
        });
      };
      // Beside the box, or Escape: closes it, unless a note is being written.
      back.onclick = (ev) => { if (ev.target === back && !shut.disabled && !changed()) close(); };
      back.onkeydown = (ev) => { if (ev.key === "Escape" && !shut.disabled && !changed()) close(); };
      back.append(sheet);
      Array.from(app.children).forEach((x) => { x.inert = true; });
      app.append(back);
      document.documentElement.classList.add("viewing");
      shut.focus();
    }

    function close() {
      if (!opened) return;
      const { back, app, id } = opened;
      opened = null;
      back.remove();
      Array.from(app.children).forEach((x) => { x.inert = false; });
      document.documentElement.classList.remove("viewing");
      const from = grid.querySelector('.shot-open[data-id="' + id + '"]');
      if (from) from.focus({ preventScroll: true });
    }

    function drawBar() {
      const s = t(), some = data.mine === undefined ? data.total : data.mine;
      bar.hidden = !data.total;
      bar.classList.toggle("picking", picking);
      text.textContent = !picking ? say(s.count, { n: data.total })
        : picked.size ? say(s.picked, { n: picked.size }) : some < data.total ? s.hint_mine : s.hint;
      hint.textContent = options.note ? s.open_hint : s.open_hint_admin;
      hint.hidden = picking || !some;
      select.textContent = s.select;
      select.hidden = picking || !some;
      const here = pickable();
      all.textContent = here.length && here.every((p) => picked.has(p.id)) ? s.none : s.all;
      all.hidden = !picking || !here.length;
      remove.textContent = s.remove;
      remove.hidden = !picking;
      remove.disabled = busy || !picked.size;
      cancel.textContent = s.cancel;
      cancel.hidden = !picking;
    }

    function draw() {
      box.hidden = !data;
      if (!data) return;
      drawBar();
      grid.replaceChildren(...data.photos.map(card));
      pager.hidden = data.pages < 2;
      pager.setAttribute("aria-label", t().pages);
      prev.textContent = t().prev;
      next.textContent = t().next;
      prev.disabled = data.page <= 1;
      next.disabled = data.page >= data.pages;
      where.textContent = say(t().page, { p: data.page, n: data.pages });
    }

    async function load(page) {
      const mine = ++turn;
      const answer = await options.fetch(page || (data ? data.page : 1));
      if (mine !== turn || !answer) return;
      data = answer;
      draw();
    }

    async function turnTo(step) {
      prev.disabled = next.disabled = true;
      await load(data.page + step);
      draw(); // also when it failed: the buttons work again
      box.scrollIntoView({ block: "start" });
    }

    function pickPage() {
      const here = pickable(), clear = here.every((p) => picked.has(p.id));
      here.forEach((p) => (clear ? picked.delete(p.id) : picked.add(p.id)));
      draw();
    }

    async function removePicked() {
      if (!confirm(say(t().confirm, { n: picked.size }))) return;
      busy = true;
      drawBar();
      const done = await options.remove(Array.from(picked));
      busy = false;
      if (done) stop();
      if (!data) return; // logged out meanwhile
      draw();
      if (done) await load();
    }

    box.hidden = true;
    return { load, draw, reset: () => { turn++; data = null; close(); stop(); draw(); } };
  };
})();
