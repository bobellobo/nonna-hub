"""Forms: what each setup step asks, declared once.

A step (installer/steps.py) describes its questions with form(v, values) -> Form; checks one
answer with validate(v, values, name); and does its work with apply(v, values, ui). The terminal
asks the visible fields one by one (fill_terminal, same prompts as the old wizard).
"""

import wizard

KINDS = ("text", "password", "choice", "yesno", "info")


class Field:
    """One question.

    kind       text, password, choice (a numbered list), yesno, info (label is only printed)
    default    value, or callable(values) -> value
    options    [(value, label)] or [(value, label, why_not_available)] for choice
    show_if    {other field: [values]} ("*" = any non-empty value); hidden fields are not asked
    valid      callable(value) -> bool: the format check (the terminal asks again)
    normalize  callable(value) -> value, applied before checking and storing (e.g. str.lower)
    typed      a choice whose value is typed (e.g. fr or en) instead of picked by number
    term_check also runs the step's validate() after the answer (prints ✔ or !)
    confirm    question asked after a warning (default no; "no" asks the field again,
               with retry_default as the new default)
    reload     changing it rebuilds the form (e.g. the language changes every label)
    min_length, match   passwords: the shortest allowed, and the field it must be equal to
    before     callable(values, ui) -> {field: value}, run just before the field is
               asked (e.g. getting Tailscale ready); what it returns becomes the new defaults
    """

    def __init__(self, name, label, kind="text", default="", options=(), show_if=None, valid=None,
                 invalid="", normalize=None, optional=False, typed=False, term_check=False,
                 confirm="", retry_default="", reload=False, min_length=0, match="", before=None):
        assert kind in KINDS, kind
        self.name, self.label, self.kind = name, label, kind
        self.default, self.options, self.show_if = default, list(options), show_if or {}
        self.valid, self.invalid, self.normalize = valid, invalid, normalize
        self.optional, self.typed, self.term_check = optional, typed, term_check
        self.confirm, self.retry_default, self.reload = confirm, retry_default, reload
        self.min_length, self.match = min_length, match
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


class Form:
    """A step's questions, and the introduction printed before them."""

    def __init__(self, fields=(), intro=""):
        self.fields, self.intro = list(fields), intro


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
    """(state, message) for one answer: state is ok, warn, bad or '' (nothing to say)."""
    value = values.get(field.name, "")
    value = "" if value is None else str(value)
    if field.normalize:
        value = field.normalize(value)
    invalid = field.invalid or wizard.T["invalid"]
    if not value.strip() and field.kind != "yesno":
        return ("", "") if field.optional else ("bad", required_text())
    if field.kind == "choice":
        if value not in field.option_values():
            return "bad", invalid
        why = field.unavailable(value)
        if why:
            return "bad", why
    if field.kind == "yesno" and value not in ("1", "0"):
        return "bad", invalid
    if field.min_length and len(value) < field.min_length:
        return "bad", invalid
    if field.match and value != values.get(field.match, ""):
        return "bad", invalid
    if field.valid and not field.valid(value):
        return "bad", invalid
    return step.validate(v, {**values, field.name: value}, field.name) or ("ok", "")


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
        if not visible(f, values):
            continue
        if f.kind == "info":
            ui.say(f.label)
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
                state, message = check_field(step, v, values, f)
                if state == "bad":
                    ui.warn(message)
                    continue
                break
            if not f.term_check:
                break
            state, message = check_field(step, v, values, f)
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
    label = f.label
    invalid_ok = (lambda x: True)
    if f.kind == "choice" and not f.typed:
        labels = [o[1] for o in f.options]
        values = f.option_values()
        current = values.index(default) + 1 if default in values else 1
        while True:
            n = ui.choose(label, labels, current)
            why = f.unavailable(values[n - 1])
            if not why:
                return values[n - 1]
            ui.say("  " + why)
    if f.kind == "choice":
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
