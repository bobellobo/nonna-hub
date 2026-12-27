"""Ringing the tablet, and the alerts on the family's phones, through Web Push (push.py): the tablet
is calling, it answered, or nobody answered a ring (this one only for the person who rang;
"it answered" too if the dashboard says so), or its message was seen (only for who wrote it).

The ring is in memory: a restart stops it. It stops when the tablet opens the call, when someone
stops it, or after the ring duration (settings.py)."""

import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import accounts
import push
import tablet

TEXTS = {  # {time}: filled in by the phone (sw.js), so a late notification says when it was
    "en": {
        "call": ("📞 {senior} is calling you", "Video call at {time}. Tap to join."),
        "call_all": ("📞 {senior} is calling the family", "Video call at {time}. Tap to join."),
        "answered": ("✅ {senior} answered", "In the video call since {time}. Tap to join."),
        "no_answer": ("📵 No answer from {senior}", "The tablet rang for {min} min. Tap to ring again."),
        "note_seen": ("👀 {senior} has seen your message", "At {time}: “{note}”"),
    },
    "fr": {
        "call": ("📞 {senior} vous appelle", "Appel vidéo à {time}. Touchez pour rejoindre."),
        "call_all": ("📞 {senior} appelle la famille", "Appel vidéo à {time}. Touchez pour rejoindre."),
        "answered": ("✅ {senior} a répondu", "Dans l'appel vidéo depuis {time}. Touchez pour rejoindre."),
        "no_answer": ("📵 {senior} n'a pas répondu", "La tablette a sonné {min} min. Touchez pour refaire sonner."),
        "note_seen": ("👀 {senior} a vu votre message", "À {time} : « {note} »"),
    },
}
TTL = {"note_seen": 86400}  # seconds a phone that is off can still get it; an hour for the calls
KEEP = 200  # sent alerts whose arrival is awaited (for the log only)
AGAIN = 30   # seconds: the same call pressed again so soon doesn't alert the phones twice


class Alerts:
    def __init__(self, log, senior, ring_minutes, answered_to, contact, late=7):
        """senior, ring_minutes, answered_to, contact: functions giving the current value. late: seconds after a
        ring during which the tablet may still answer it (it looks every 5 seconds)."""
        self.log, self.senior, self.ring_minutes, self.contact, self.late = log, senior, ring_minutes, contact, late
        self.answered_to = answered_to  # settings.ANSWERED_TO
        self.lock = threading.Lock()
        self.sent = {}       # id -> (kind, device, user, time)
        self.ring_no = 0     # the current ring; an older one is no longer watched
        self.ring_id = 0     # the same, for the tablet: still different after a restart
        self.until = 0.0     # ringing until then (monotonic)
        self.ring_by = ""    # the name of who rings, for the tablet's screen
        self.ring_person = None  # who rang last (account ID; None after a restart)
        self.calls = {}      # who was called -> when (monotonic)

    # -- what happens
    def ringing(self):
        return time.monotonic() < self.until

    def incoming(self):
        """What the tablet asks every few seconds: is it ringing, which ring, who is calling."""
        with self.lock:
            on = self.ringing()
            return {"ringing": on, "id": self.ring_id, "by": self.ring_by if on else ""}

    def call(self, person, answered):
        """The tablet opened the video call: to answer a ring, or to call someone (an account ID;
        everyone: None)."""
        now = time.monotonic()
        with self.lock:
            if answered or self.ringing():
                answered, self.until = True, 0.0
                self.ring_no += 1
            ringer = self.ring_person
        account = accounts.get(person) if not answered and isinstance(person, str) else None
        if answered:
            self._record("answered")
            if ringer and self.answered_to() == "ringer":
                return self._background(self._alert, "answered", ringer, 0, True)
            return self._background(self._alert, "answered", None)
        who = account["id"] if account else None
        with self.lock:
            again = now - self.calls.get(who, -AGAIN) < AGAIN
            if not again:
                self.calls[who] = now
        if again:
            return self.log("alert 'call' skipped: the same call less than 30 seconds ago")
        self._record("call", to=account["name"] if account else "")
        self._background(self._alert, "call", who)

    def ring(self, on, person, by):
        """Make the tablet ring, or stop it. person, by: the account ID and the name of who does it."""
        minutes = self.ring_minutes()
        with self.lock:
            before = self.ringing()
            self.ring_no += 1
            number = self.ring_no
            self.ring_id = int(time.time() * 1000)
            self.until = time.monotonic() + minutes * 60 if on else 0.0
            self.ring_by = by if on else ""
            if on:
                self.ring_person = person  # kept once it stops: the tablet may still answer it
        if on != before:
            self._record("ring" if on else "ring_stopped", by=by)
        if on:
            self._background(self._watch, number, minutes, person)

    def note_seen(self, person, note):
        """The senior pressed OK on this person's message (None: written before accounts were kept)."""
        self._background(self._alert, "note_seen", person, 0, True, note)

    def received(self, user_id, alert_id):
        """The phone says an alert arrived. False: not an alert of ours."""
        with self.lock:
            a = self.sent.get(alert_id) if isinstance(alert_id, str) else None
            if not a or a[2] != user_id:
                return False
            del self.sent[alert_id]
        self.log(f"alert '{a[0]}' received by a phone ({a[1]}) after {time.time() - a[3]:.0f} s")
        return True

    # -- how
    def _background(self, what, *args):
        def run():
            try:
                what(*args)
            except Exception as e:
                self.log(f"alert failed: {type(e).__name__}: {e}"[:300])
        threading.Thread(target=run, daemon=True).start()

    def _record(self, kind, **who):
        try:
            tablet.record(kind, **who)
        except OSError as e:  # a full disk must not stop an alert
            self.log(f"activity not saved: {type(e).__name__}")

    def _watch(self, number, minutes, person):
        """The ring duration is over and this ring is still the current one: nobody answered. Only
        the person who rang is told; the others see it in the recent activity."""
        time.sleep(minutes * 60 + self.late)
        with self.lock:
            if number != self.ring_no:
                return  # answered, stopped or rung again meanwhile
        self._record("no_answer")
        self._alert("no_answer", person, minutes, True)

    def _phones(self, person):
        """Which phones to alert, and whether that is everyone. Phones of people who left are
        skipped. A person without any phone: everyone, so the call isn't lost."""
        known = {a["id"] for a in accounts.listing()}
        phones = [p for p in push.phones() if p["user"] in known]
        mine = [p for p in phones if person and p["user"] == person]
        return (mine, False) if mine else (phones, True)

    def _alert(self, kind, person, minutes=0, only=False, note=""):
        """only: this person or nobody, not everyone when they have no phone."""
        at = int(time.time())
        phones, everyone = self._phones(person)
        if only and everyone:
            return self.log(f"alert '{kind}' not sent: this person has no phone with notifications on")
        if not phones:
            return self.log(f"alert '{kind}': no phone with the family app's notifications on")
        key = "call_all" if kind == "call" and everyone else kind
        values = {"senior": self.senior() or "Nonna", "min": minutes, "note": note}  # note last: its text is left as it is
        with ThreadPoolExecutor(max_workers=8) as pool:
            done = sum(pool.map(lambda p: self._send(p, kind, key, values, at), phones))
        self.log(f"alert '{kind}' sent to {done} of {len(phones)} phone(s)")

    def _send(self, p, kind, key, values, at):
        title, body = TEXTS.get(p.get("lang"), TEXTS["en"])[key]
        for k, v in values.items():  # not format(): {time} stays for the phone
            title, body = title.replace("{%s}" % k, str(v)), body.replace("{%s}" % k, str(v))
        alert_id = secrets.token_urlsafe(12)
        with self.lock:
            self.sent[alert_id] = (kind, p.get("device") or "?", p["user"], time.time())
            while len(self.sent) > KEEP:
                del self.sent[next(iter(self.sent))]
        message = {"title": title, "body": body, "id": alert_id, "at": at, "kind": kind}
        for attempt in (1, 2):
            try:
                push.send(p, message, self.contact(), TTL.get(kind, 3600))
                return True
            except push.PushError as e:
                self.log(f"alert '{kind}' not sent: {e}")
                if e.code != "unreachable" or attempt == 2:
                    return False
            except Exception as e:  # one phone's problem must not stop the others
                self.log(f"alert '{kind}' not sent: {type(e).__name__}: {e}"[:300])
                return False
            time.sleep(2)
        return False
