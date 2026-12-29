"""Forms: what each setup step asks, declared once.

A step (installer/steps.py) describes its questions with form(v, values) -> Form; checks one
answer with validate(v, values, name); and does its work with apply(v, values, ui). The terminal
asks the visible fields one by one (fill_terminal, same prompts as the old wizard).

These forms were also shown by a setup web page, removed since. What only served it is marked "page"
below; the terminal ignores it.
"""

import re

import wizard

KINDS = ("text", "password", "email", "select", "choice", "yesno", "info")


class Field:
    """One question.

    kind       text, password, email, select (drop-down), choice (radio cards), yesno, info
    default    value, or callable(values) -> value
    options    [(value, label)] or [(value, label, why_not_available)] for select/choice
    show_if    {other field: [values]} ("*" = any non-empty value); hidden fields are not asked
    valid      callable(value) -> bool: the format check (the terminal asks again)
    normalize  callable(value) -> value, applied before checking and storing (e.g. str.lower)
    live       page: check it with the server while typing (e.g. the DNS lookup)
    term_check the terminal also runs the step's validate() after the answer (prints ✔ or !)
    confirm    terminal: question asked after a warning (default no; "no" asks the field again,
               with retry_default as the new default)
    reload     changing it rebuilds the form (e.g. the language changes every label)
    derive     page: follow this other field as a username (lowercase, dots) until edited
    term_label terminal label when it differs (e.g. "Language / Langue (fr/en)")
    term_text  info fields: exact terminal text (None: the field is not shown in the terminal)
    terminal   "text": ask a select as typed text; "skip": page only; "only": terminal only
    suggestions, help, placeholder   page
    before     terminal: callable(values, ui) -> {field: value}, run just before the field is
               asked (e.g. getting Tailscale ready); what it returns becomes the new defaults
    """

    def __init__(self, name, label, kind="text", default="", options=(), show_if=None, valid=None,
                 invalid="", normalize=None, optional=False, live=False, term_check=False,
                 confirm="", retry_default="", reload=False, derive="", min_length=0, match="",
                 suggestions=(), help="", placeholder="", term_label="", term_text=None, terminal="",
                 before=None):
        assert kind in KINDS, kind
        self.name, self.label, self.kind = name, label, kind
        self.default, self.options, self.show_if = default, list(options), show_if or {}
        self.valid, self.invalid, self.normalize = valid, invalid, normalize
        self.optional, self.live, self.term_check = optional, live, term_check
        self.confirm, self.retry_default, self.reload = confirm, retry_default, reload
        self.derive, self.min_length, self.match = derive, min_length, match
        self.suggestions, self.help, self.placeholder = list(suggestions), help, placeholder
        self.term_label, self.term_text, self.terminal = term_label, term_text, terminal
        self.before = before

    def default_for(self, values):
        d = self.default(values) if callable(self.default) else self.default
        return "" if d is None else str(d)

    def option_values(self):
        return [o[0] for o in self.options]

    def unavailable(self, value):
        """Why an option can't be picked, or ''."""
        for o in self.options:
            if o[0] == value and len(o) > 2:
                return o[2] or ""
        return ""

    def to_json(self, values):
        """For the former setup page. Secrets are never sent back."""
        value = values.get(self.name)
        if value is None or self.kind == "password":
            value = "" if self.kind == "password" else self.default_for(values)
        return {
            "name": self.name, "label": web_label(self.label), "kind": self.kind, "value": value,
            "options": [{"value": o[0], "label": o[1], "unavailable": o[2] if len(o) > 2 else ""}
                        for o in self.options],
            "show_if": self.show_if, "optional": self.optional, "live": self.live,
            "reload": self.reload, "derive": self.derive, "min_length": self.min_length,
            "match": self.match, "suggestions": self.suggestions, "help": self.help,
            "placeholder": self.placeholder, "invalid": self.invalid,
        }


class Form:
    """A step's questions and an introduction. submit (the label of a button) and note were for the
    former setup page; without fields, the terminal applies the step straight away."""

    def __init__(self, fields=(), intro="", submit="", note=""):
        self.fields, self.intro, self.submit, self.note = list(fields), intro, submit, note

    def field(self, name):
        return next((f for f in self.fields if f.name == name), None)

    def to_json(self, values):
        return {"intro": self.intro, "submit": self.submit, "note": self.note,
                "fields": [f.to_json(values) for f in self.fields if f.terminal != "only"]}


def web_label(label):
    """Terminal labels end with hints such as "(y/n)" or "(fr/en)": the former setup page had buttons instead."""
    return re.sub(r"\s*\((y/n|o/n|fr/en)\)\s*$", "", label).strip()


def visible(field, values):
    for other, allowed in field.show_if.items():
        val = values.get(other, "")
        if allowed == "*":
            if not str(val).strip():
                return False
        elif val not in allowed:
            return False
    return True


def check_field(step, v, values, field):
    """(state, message, fill) for one answer: state is ok, warn, bad or '' (nothing to say).
    fill: {other field: suggested value} (e.g. the public IP found for a domain)."""
    if field.kind == "info" or not visible(field, values):
        return "", "", {}
    value = values.get(field.name, "")
    value = "" if value is None else str(value)
    if field.normalize:
        value = field.normalize(value)
    invalid = field.invalid or wizard.T["invalid"]
    if not value.strip() and field.kind != "yesno":
        return ("", "", {}) if field.optional else ("bad", required_text(), {})
    if field.kind in ("select", "choice"):
        if value not in field.option_values():
            return "bad", invalid, {}
        why = field.unavailable(value)
        if why:
            return "bad", why, {}
    if field.kind == "yesno" and value not in ("1", "0"):
        return "bad", invalid, {}
    if field.min_length and len(value) < field.min_length:
        return "bad", invalid, {}
    if field.match and value != values.get(field.match, ""):
        return "bad", invalid, {}
    if field.valid and not field.valid(value):
        return "bad", invalid, {}
    res = step.validate(v, {**values, field.name: value}, field.name) or ("ok", "", {})
    state, message = res[0], res[1]
    fill = res[2] if len(res) > 2 else {}
    return state, message, fill


def check_all(step, v, values, form):
    """{field: message} for every visible field that is refused (warnings don't block)."""
    errors = {}
    for f in form.fields:
        state, message, _ = check_field(step, v, values, f)
        if state == "bad":
            errors[f.name] = message
    return errors


def normalized(form, values):
    out = dict(values)
    for f in form.fields:
        if f.normalize and isinstance(out.get(f.name), str):
            out[f.name] = f.normalize(out[f.name])
    return out


def required_text():
    return wizard.T.get("required", "Required.")


# --------------------------------------------------------------------------- terminal
def fill_terminal(step, v, ui, values=None, again=()):
    """Ask the visible fields one by one, like the old wizard did. `values` are kept as the
    defaults (secrets excepted); fields named in `again` are asked even if already answered."""
    values = dict(values or {})
    form = step.form(v, values)
    i = 0
    while i < len(form.fields):
        f = form.fields[i]
        i += 1
        if f.terminal == "skip" or not visible(f, values):
            continue
        if f.kind == "info":
            if f.term_text is not None:
                ui.say(f.term_text)
            continue
        if f.before:
            values.update(f.before(values, ui) or {})
        default = values.get(f.name)
        if default is None or f.kind == "password":
            default = f.default_for(values)
        while True:
            values[f.name] = ask_one(f, default, ui)
            if f.normalize:
                values[f.name] = f.normalize(values[f.name])
            if f.kind == "password":
                state, message, _ = check_field(step, v, values, f)
                if state == "bad":
                    ui.warn(message)
                    continue
                break
            if not f.term_check:
                break
            state, message, _ = check_field(step, v, values, f)
            if state == "ok" and message:
                ui.ok(message)
            if state == "warn":
                ui.warn(message)
                if f.confirm and not ui.ask_yes(f.confirm, False):
                    default = f.retry_default
                    continue
            if state == "bad":
                ui.warn(message)
                continue
            break
        if f.reload:  # e.g. the language: the rest is asked in the new one
            form = step.form(v, values)
            names = [x.name for x in form.fields]
            i = names.index(f.name) + 1 if f.name in names else i
    return values


def ask_one(f, default, ui):
    label = f.term_label or f.label
    invalid_ok = (lambda x: True)
    if f.kind in ("select", "choice") and f.terminal != "text":
        labels = [o[1] for o in f.options]
        values = f.option_values()
        current = values.index(default) + 1 if default in values else 1
        while True:
            n = ui.choose(label, labels, current)
            why = f.unavailable(values[n - 1])
            if not why:
                return values[n - 1]
            ui.say("  " + why)
    if f.kind in ("select", "choice"):
        return ui.ask(label, default, lambda x: x in f.option_values())
    if f.kind == "yesno":
        return "1" if ui.ask_yes(label, default == "1") else "0"
    if f.kind == "password":
        return ui.secret(label)

    def valid(x):
        x = f.normalize(x) if f.normalize else x
        if not x.strip():
            return f.optional or bool(default)
        return f.valid(x) if f.valid else True
    return ui.ask(label, default, valid if (f.valid or not f.optional) else invalid_ok)
