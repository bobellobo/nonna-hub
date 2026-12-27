// The photos on the tablet, a page at a time, with a way to select several and delete them. Used by
// the family's app (only your own can be selected) and by the dashboard (all of them).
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
      note_add: "Add a note", note_edit: "Edit the note", note_label: "Note shown with this photo", note_save: "Save",
      remove: "Delete", cancel: "Cancel", prev: "Previous", next: "Next", page: "Page {p} of {n}", pages: "Pages of photos",
      confirm: { one: "Delete this photo from {senior}'s tablet? This can't be undone.",
        other: "Delete these {n} photos from {senior}'s tablet? This can't be undone." }
    },
    fr: {
      count: { one: "{n} photo", other: "{n} photos" }, from: "De {name}", from_you: "De vous",
      select: "Sélectionner", hint: "Touchez les photos à supprimer", hint_mine: "Touchez les photos à supprimer (seulement les vôtres)",
      picked: { one: "{n} sélectionnée", other: "{n} sélectionnées" }, all: "Toute la page", none: "Aucune de la page",
      note_add: "Ajouter un mot", note_edit: "Modifier le mot", note_label: "Mot affiché avec cette photo", note_save: "Enregistrer",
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
    let editing = null;        // the note being written: {id, text, error, busy}

    const bar = el("div", "shots-bar"), text = el("span", "shots-text"), grid = el("ul", "shots"), pager = el("nav", "pager");
    const where = el("span");
    const make = (cls, onclick) => {
      const b = el("button", "btn small " + cls);
      b.type = "button";
      b.onclick = onclick;
      return b;
    };
    const select = make("ghost", () => { picking = true; editing = null; draw(); });
    const all = make("ghost", pickPage), remove = make("danger", removePicked);
    const cancel = make("ghost", () => { stop(); draw(); });
    const prev = make("ghost", () => turnTo(-1)), next = make("ghost", () => turnTo(1));
    text.setAttribute("role", "status");
    bar.append(text, select, all, remove, cancel);
    pager.append(prev, where, next);
    box.replaceChildren(bar, grid, pager);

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

    function card(p) {
      const li = el("li"), img = el("img"), meta = el("div", "meta"), who = el("strong"), when = el("span", "muted");
      img.alt = "";
      img.loading = "lazy";
      img.src = "api/photos/" + encodeURIComponent(p.id) + "/thumb";
      who.textContent = p.mine ? t().from_you : p.name ? say(t().from, { name: p.name }) : "—";
      when.textContent = options.ago(p.at);
      meta.append(who, when);
      if (p.note) {
        const note = el("p", "shot-note");
        note.textContent = p.note;
        meta.prepend(note);
      }
      if (!picking && p.mine && options.note) {
        if (editing && editing.id === p.id) {
          li.className = "editing";
          li.append(img, noteForm(p));
          return li;
        }
        const edit = make("ghost note-edit", () => {
          editing = { id: p.id, text: p.note || "", error: "", busy: false };
          draw();
          grid.querySelector("textarea").focus();
        });
        edit.dataset.id = p.id;
        edit.textContent = p.note ? t().note_edit : t().note_add;
        meta.append(edit);
      }
      if (!picking || !mayPick(p)) {
        li.append(img, meta);
        li.classList.toggle("faded", picking);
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

    function noteForm(p) {
      const e = editing;
      const form = el("form", "meta"), label = el("label", "note-label"), input = el("textarea", "photo-note");
      const error = el("p", "form-error"), buttons = el("div", "note-buttons"), save = make("", null);
      const close = () => {
        editing = null;
        draw();
        const back = grid.querySelector('.note-edit[data-id="' + p.id + '"]');
        if (back) back.focus();
      };
      const drop = make("ghost", close);
      label.textContent = t().note_label;
      input.rows = 3;
      input.maxLength = data.note_max || 140;
      input.value = e.text;
      input.disabled = save.disabled = drop.disabled = e.busy;
      input.oninput = () => { e.text = input.value; };
      label.append(input);
      error.setAttribute("role", "alert");
      error.textContent = e.error;
      save.type = "submit";
      save.textContent = t().note_save;
      drop.textContent = t().cancel;
      buttons.append(save, drop);
      form.append(label, error, buttons);
      form.onsubmit = async (ev) => {
        ev.preventDefault();
        e.busy = true;
        draw();
        const why = await options.note([p.id], e.text);
        e.busy = false;
        if (editing !== e || !data) return; // closed or logged out meanwhile
        if (why === "") {
          close();
          await load();
        } else {
          e.error = why || "";
          draw();
          const again = grid.querySelector("textarea");
          if (again) again.focus();
        }
      };
      return form;
    }

    function drawBar() {
      const s = t(), some = data.mine === undefined ? data.total : data.mine;
      bar.hidden = !data.total;
      bar.classList.toggle("picking", picking);
      text.textContent = !picking ? say(s.count, { n: data.total })
        : picked.size ? say(s.picked, { n: picked.size }) : some < data.total ? s.hint_mine : s.hint;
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
      editing = null;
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
    return { load, draw, reset: () => { turn++; data = null; editing = null; stop(); draw(); } };
  };
})();
