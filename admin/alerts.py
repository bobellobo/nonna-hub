"""The real alerts on the family's phones, through Web Push (push.py): the tablet is calling, it
answered, or nobody answered a ring.

They are sent as well as Home Assistant's (its automations, homeassistant/packages/nonnahub.yaml),
not instead: the tablet tells both, each on its own, so a problem with one never stops the other.
Home Assistant being down doesn't stop these either: everyone is then alerted."""

import re
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import family
import ha
import push

TEXTS = {  # {time}: filled in by the phone (sw.js), so a late notification says when it was
    "en": {
        "call": ("📞 {senior} is calling you", "Video call at {time}. Tap to join."),
        "call_all": ("📞 {senior} is calling the family", "Video call at {time}. Tap to join."),
        "answered": ("✅ {senior} answered", "In the video call since {time}. Tap to join."),
        "no_answer": ("📵 No answer from {senior}", "The tablet rang for {min} min. Tap to ring again."),
    },
    "fr": {
        "call": ("📞 {senior} vous appelle", "Appel vidéo à {time}. Touchez pour rejoindre."),
        "call_all": ("📞 {senior} appelle la famille", "Appel vidéo à {time}. Touchez pour rejoindre."),
        "answered": ("✅ {senior} a répondu", "Dans l'appel vidéo depuis {time}. Touchez pour rejoindre."),
        "no_answer": ("📵 {senior} n'a pas répondu", "La tablette a sonné {min} min. Touchez pour refaire sonner."),
    },
}
PERSON_RE = re.compile(r"person\.[a-z0-9_]{1,100}")
KEEP = 200  # sent alerts whose arrival is awaited (for the log only)


class Alerts:
    def __init__(self, log, senior, ring_minutes, contact, every=5):
        """senior, ring_minutes, contact: functions giving the current value. every: seconds
        between two looks at a ring."""
        self.log, self.senior, self.ring_minutes, self.contact, self.every = log, senior, ring_minutes, contact, every
        self.lock = threading.Lock()
        self.sent = {}       # id -> (kind, device, user, time)
        self.ring_no = 0     # the current ring; an older one is no longer watched
        self.answered = 0.0  # when the tablet last answered

    # -- what happens
    def call(self, person, answered):
        """The tablet opened the video call: to answer a ring, or to call someone (everyone: None)."""
        if answered:
            with self.lock:
                self.answered = time.time()
                self.ring_no += 1
        kind = "answered" if answered else "call"
        person = person if not answered and isinstance(person, str) and PERSON_RE.fullmatch(person) else None
        self._background(self._alert, kind, person)

    def ring(self, on):
        """The tablet was made to ring, or stopped, from one of NonnaHub's pages."""
        with self.lock:
            self.ring_no += 1
            number = self.ring_no
        if on:
            self._background(self._watch, number)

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

    def _watch(self, number):
        """Home Assistant stops the ring after the ring duration: then nobody answered. Stopped
        earlier, someone answered or stopped it."""
        start, minutes = time.time(), self.ring_minutes()
        while time.time() - start < minutes * 60 + 60:
            time.sleep(self.every)
            with self.lock:
                if number != self.ring_no:
                    return  # answered, stopped or rung again meanwhile
            try:
                ringing = family.ringing()
            except (OSError, ha.HaError, ha.TokenRefused):
                continue
            if ringing is False:
                time.sleep(min(self.every, 2))  # an answer at the last second is told by the tablet
                with self.lock:
                    current = number == self.ring_no
                if current and time.time() - start >= minutes * 60 - 10:
                    self._alert("no_answer", None, minutes)
                return

    def _phones(self, person):
        """Which phones to alert, and whether that is everyone. Phones of people who left are
        skipped. A person without any phone: everyone, as Home Assistant does."""
        phones = push.phones()
        if not phones:
            return [], True
        try:
            users, people = family.accounts()
        except (OSError, ha.HaError, ha.TokenRefused) as e:
            self.log(f"alert: Home Assistant doesn't say who is who ({type(e).__name__}), alerting everyone")
            return phones, True
        phones = [p for p in phones if p["user"] in users]
        if person in people:
            user, has_ha_phone = people[person]
            mine = [p for p in phones if p["user"] == user]
            if mine or has_ha_phone:  # none here, but Home Assistant reaches them
                return mine, False
        return phones, True

    def _alert(self, kind, person, minutes=0):
        at = int(time.time())
        phones, everyone = self._phones(person)
        if not phones:
            return self.log(f"alert '{kind}': no phone with the family app's notifications on")
        key = "call_all" if kind == "call" and everyone else kind
        values = {"senior": self.senior() or "Nonna", "min": minutes}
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
                push.send(p, message, self.contact())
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
