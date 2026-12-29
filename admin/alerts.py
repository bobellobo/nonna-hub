"""Ringing the tablet, ringing the family's phones, and the other alerts on them, through Web Push
(push.py): the tablet answered, or nobody answered a ring (this one only for the person who rang;
"it answered" too if the dashboard says so), or its message was seen (only for who wrote it).

The tablet calls (place): the phones are alerted again every REPEAT seconds until someone answers or
declines, the tablet gives up, or the ring duration is over (settings.py). The tablet asks how it
goes (call_state) and opens the video call only once someone answered. Then each phone's
notification is replaced, silently, by how the call ended.

The family rings the tablet (ring): it stops when the tablet opens the call, when someone stops it,
or after the same duration. Both are in memory: a restart stops them."""

import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import accounts
import push
import tablet

TEXTS = {  # {time}: filled in by the phone (sw.js), so a late notification says when it was
    "en": {
        "call": ("📞 {senior} is calling you", "Video call. Tap to answer."),
        "call_all": ("📞 {senior} is calling the family", "Video call. Tap to answer."),
        "call_answered": ("✅ {by} answered {senior}", "In the video call since {time}. Tap to join."),
        "call_missed": ("📵 Missed call from {senior}", "At {time}. Tap to call back."),
        "answered": ("✅ {senior} answered", "In the video call since {time}. Tap to join."),
        "no_answer": ("📵 No answer from {senior}", "The tablet rang for {min} min. Tap to ring again."),
        "note_seen": ("👀 {senior} has seen your message", "At {time}: “{note}”"),
    },
    "fr": {
        "call": ("📞 {senior} vous appelle", "Appel vidéo. Touchez pour répondre."),
        "call_all": ("📞 {senior} appelle la famille", "Appel vidéo. Touchez pour répondre."),
        "call_answered": ("✅ {by} a répondu à {senior}", "Dans l'appel vidéo depuis {time}. Touchez pour rejoindre."),
        "call_missed": ("📵 Appel manqué de {senior}", "À {time}. Touchez pour rappeler."),
        "answered": ("✅ {senior} a répondu", "Dans l'appel vidéo depuis {time}. Touchez pour rejoindre."),
        "no_answer": ("📵 {senior} n'a pas répondu", "La tablette a sonné {min} min. Touchez pour refaire sonner."),
        "note_seen": ("👀 {senior} a vu votre message", "À {time} : « {note} »"),
    },
}
BUTTONS = {"en": {"answer": "Answer", "decline": "Decline"}, "fr": {"answer": "Répondre", "decline": "Refuser"}}
REPEAT = 20  # seconds between two alerts of the same call
LOST = 25    # seconds without news from the tablet that calls: it was closed, stop ringing the phones
# Seconds a phone that is off can still get it; an hour for the others. A call: until the next alert.
TTL = {"note_seen": 86400, "call_missed": 86400, "call": REPEAT}
KEEP = 200  # sent alerts whose arrival is awaited (for the log only)


class Alerts:
    def __init__(self, log, senior, ring_minutes, answered_to, contact, meet_url, late=7):
        """senior, ring_minutes, answered_to, contact, meet_url: functions giving the current value. late: seconds after a
        ring during which the tablet may still answer it (it looks every 5 seconds)."""
        self.log, self.senior, self.ring_minutes, self.contact, self.late = log, senior, ring_minutes, contact, late
        self.meet_url = meet_url
        self.answered_to = answered_to  # settings.ANSWERED_TO
        self.lock = threading.Lock()
        self.sent = {}       # id -> (kind, device, user, time)
        self.ring_no = 0     # the current ring; an older one is no longer watched
        self.ring_id = 0     # the same, for the tablet: still different after a restart
        self.until = 0.0     # ringing until then (monotonic)
        self.ring_by = ""    # the name of who rings, for the tablet's screen
        self.ring_person = None  # who rang last (account ID; None after a restart)
        self.out = None      # the tablet's last call (place)

    # -- what happens
    def ringing(self):
        return time.monotonic() < self.until

    def incoming(self):
        """What the tablet asks every few seconds: is it ringing, which ring, who is calling."""
        with self.lock:
            on = self.ringing()
            return {"ringing": on, "id": self.ring_id, "by": self.ring_by if on else ""}

    def ring_answered(self):
        """The tablet opened the video call to answer a ring."""
        with self.lock:
            self.until = 0.0
            self.ring_no += 1
            ringer = self.ring_person
        self._record("answered")
        only = bool(ringer) and self.answered_to() == "ringer"
        self._background(self._alert, "answered", ringer if only else None, 0, only, "", ringer)

    # -- the tablet calls
    def place(self, person, polled=True):
        """The tablet calls someone (an account ID; everyone: None, or someone without any phone).
        What call_state says, with who is called ("": everyone). polled: the tablet will ask for the
        state; a page from before that doesn't, and is already in the video call."""
        account = accounts.get(person) if isinstance(person, str) else None
        with self.lock:
            ringing, by = self.ringing(), self.ring_by
        if ringing:  # they are calling each other
            self.ring_answered()
            return {"id": "", "state": "answered", "by": by, "to": by}
        phones, everyone = self._phones(account["id"] if account else None)
        now = time.monotonic()
        c = {"id": secrets.token_urlsafe(9), "who": None if everyone else account["id"], "at": int(time.time()),
             "until": now + self.ring_minutes() * 60, "seen": now, "polled": polled, "state": "calling" if phones else "no_phone",
             "by": "", "declined": set(), "quiet": set(), "ids": {}, "wake": threading.Event()}
        with self.lock:
            old, self.out = self.out, c
            dropped = bool(old) and self._end(old, "cancelled")
        if dropped:
            self._record("call_missed")
        self._record("call", to=account["name"] if account else "")
        if phones:
            self._background(self._ring_phones, c)
        else:
            self._record("call_missed")
            self.log("call from the tablet: no phone with the family app's notifications on")
        return {"id": c["id"], "state": c["state"], "by": "", "to": "" if everyone else account["name"]}

    def call_state(self, call_id):
        """calling, answered (by), declined (by), no_answer, cancelled or no_phone; gone: not known (a restart)."""
        with self.lock:
            c = self.out
            if not c or c["id"] != call_id:
                return {"state": "gone", "by": ""}
            c["seen"] = time.monotonic()
            return {"state": c["state"], "by": c["by"]}

    def cancel(self, call_id):
        """The senior gave up."""
        with self.lock:
            done = bool(self.out) and self.out["id"] == call_id and self._end(self.out, "cancelled")
        if done:
            self._record("call_missed")

    def calling(self, user):
        """The call ringing this person's phones, for the family's page, or None."""
        with self.lock:
            c = self.out
            if not self._rings(c, user):
                return None
            return {"id": c["id"], "everyone": c["who"] is None}

    def answer(self, user, name, call_id=None, endpoint=None):
        """Someone answers the tablet's call (None: whichever is ringing them). endpoint: the phone it
        is done on, not told about it. False: there is no such call any more."""
        with self.lock:
            c = self.out
            if not c or call_id not in (None, c["id"]) or c["who"] not in (None, user):
                return False
            if c["state"] == "answered":
                return call_id is not None  # someone else was faster: they join
            if not self._end(c, "answered", name):
                return False
            c["quiet"].add(endpoint)
        self._record("call_answered", by=name)
        return True

    def decline(self, user, name, call_id, endpoint=None):
        """This person's phones stop ringing; the call is over once nobody is left to answer."""
        known = {p["user"] for p in self._phones(None)[0]}
        with self.lock:
            c = self.out
            if not c or c["id"] != call_id or not self._rings(c, user):
                return
            c["declined"].add(user)
            c["quiet"].add(endpoint)
            over = (c["who"] == user or known <= c["declined"]) and self._end(c, "declined", name if c["who"] else "")
        if over:
            self._record("call_declined", by=name if c["who"] else "")

    @staticmethod
    def _rings(c, user):
        return bool(c) and c["state"] == "calling" and c["who"] in (None, user) and user not in c["declined"]

    @staticmethod
    def _end(c, state, by=""):
        """(with the lock) True: it was still ringing."""
        if c["state"] != "calling":
            return False
        c["state"], c["by"] = state, by
        c["wake"].set()
        return True

    def _ring_phones(self, c):
        """Alerts the phones again and again, then once more, silently, to say how the call ended: from
        this one thread, so that no alert of the call is sent after the one that ends it."""
        following = 0.0
        while True:
            now, missed = time.monotonic(), False
            with self.lock:
                if now >= c["until"]:
                    missed = self._end(c, "no_answer")
                elif c["polled"] and now - c["seen"] >= LOST:
                    missed = self._end(c, "cancelled")
                if c["state"] != "calling":
                    break
                wake = min(c["until"], c["seen"] + LOST if c["polled"] else c["until"])
            if now >= following:
                self._tell(c, "call")
                following = now + REPEAT
            c["wake"].wait(max(0.0, min(wake, following) - time.monotonic()))
        if missed:
            self._record("call_missed")
        self._tell(c, "call_answered" if c["state"] == "answered" else "call_missed")

    def _tell(self, c, kind):
        """The call, or its end, on every phone it is for."""
        phones = [p for p in self._phones(None)[0] if c["who"] in (None, p["user"])]
        with self.lock:
            out = c["quiet"] if kind != "call" else {p["endpoint"] for p in phones if p["user"] in c["declined"]}
            phones = [p for p in phones if p["endpoint"] not in out]
            first = not c["ids"]
            for p in phones:  # the same ID each time: the phone replaces the notification
                c["ids"].setdefault(p["endpoint"], secrets.token_urlsafe(12))
        if not phones:
            return
        key = "call_all" if kind == "call" and c["who"] is None else kind
        values = {"senior": self.senior() or "Nonna", "by": c["by"]}

        def one(p):
            more = {"call": c["id"], "silent": kind != "call"}
            if kind == "call":
                # meet: for phones whose sw.js is from before the call opened in the app
                more.update(meet=self.meet_url(), **BUTTONS.get(p.get("lang"), BUTTONS["en"]))
            # one try for a call: the next alert comes soon
            return self._send(p, kind, key, values, c["at"], c["ids"][p["endpoint"]], more, 1 if kind == "call" else 2)
        with ThreadPoolExecutor(max_workers=8) as pool:
            done = sum(pool.map(one, phones))
        if first or kind != "call":
            self.log(f"alert '{kind}' sent to {done} of {len(phones)} phone(s)")

    # -- the family rings the tablet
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

    def _alert(self, kind, person, minutes=0, only=False, note="", loud=None):
        """only: this person or nobody, not everyone when they have no phone. loud: whose phones make a
        sound (it may be a ringtone, chosen for the calls), for the tablet's answer."""
        at = int(time.time())
        phones, everyone = self._phones(person)
        if only and everyone:
            return self.log(f"alert '{kind}' not sent: this person has no phone with notifications on")
        if not phones:
            return self.log(f"alert '{kind}': no phone with the family app's notifications on")
        values = {"senior": self.senior() or "Nonna", "min": minutes, "note": note}  # note last: its text is left as it is
        with ThreadPoolExecutor(max_workers=8) as pool:
            done = sum(pool.map(lambda p: self._send(p, kind, kind, values, at, secrets.token_urlsafe(12),
                                             {"silent": kind != "answered" or p["user"] != loud}), phones))
        self.log(f"alert '{kind}' sent to {done} of {len(phones)} phone(s)")

    def _send(self, p, kind, key, values, at, alert_id, more, tries=2):
        title, body = TEXTS.get(p.get("lang"), TEXTS["en"])[key]
        for k, v in values.items():  # not format(): {time} stays for the phone
            title, body = title.replace("{%s}" % k, str(v)), body.replace("{%s}" % k, str(v))
        with self.lock:
            self.sent[alert_id] = (kind, p.get("device") or "?", p["user"], time.time())
            while len(self.sent) > KEEP:
                del self.sent[next(iter(self.sent))]
        message = {"title": title, "body": body, "id": alert_id, "at": at, "kind": kind, **more}
        for attempt in range(1, tries + 1):
            try:
                push.send(p, message, self.contact(), TTL.get(kind, 3600))
                return True
            except push.PushError as e:
                self.log(f"alert '{kind}' not sent: {e}")
                if e.code != "unreachable" or attempt == tries:
                    return False
            except Exception as e:  # one phone's problem must not stop the others
                self.log(f"alert '{kind}' not sent: {type(e).__name__}: {e}"[:300])
                return False
            time.sleep(2)
        return False
