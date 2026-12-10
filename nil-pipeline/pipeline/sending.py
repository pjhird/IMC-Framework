"""Phase 3: send approved pitches and log them to the CRM.

Only pitches a reviewer approved are ever sent, each at most once:

1. Claim: under the queue lock, an `approved` pitch becomes `sending`.
2. Send: through the chosen mailer (Gmail or Outlook), outside the lock.
3. Record: under the lock, the pitch becomes `sent` (final), with the time,
   mailer and message id; the contact goes into data/contact_log.csv so the
   90-day filter skips the pair.
4. CRM: the sent email is logged (HubSpot, or a local CSV). A CRM failure
   never un-sends anything: the pitch keeps `crm_error` and
   `send.py --retry-crm` tries again later.

If a send fails cleanly, the pitch goes back to `approved` with `last_error`.
If the program stops between 1 and 3, the pitch stays `sending` and is never
retried automatically, because the email may have gone out. Check the
mailbox's Sent folder, then settle it with `send.py --resolve KEY sent` or
`--resolve KEY approved`.
"""
from __future__ import annotations

import base64
import csv
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path
from typing import Callable, Optional, Protocol

from .models import Brand
from .review import load_queue, queue_lock, save_queue

KEY_HEADER = "X-NIL-Outreach-Key"


class SendError(RuntimeError):
    """A mailer or CRM call failed. The message never contains a token."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- building the email ----------
def build_message(entry: dict, to_addr: str, from_addr: str,
                  to_name: str = "") -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = f'"{to_name}" <{to_addr}>' if to_name and not to_name.startswith("[") else to_addr
    msg["Subject"] = entry["subject"]
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=from_addr.split("@")[-1] or None)
    msg[KEY_HEADER] = entry["key"]          # traces the email back to the queue
    msg.set_content(entry["body"])
    return msg


# ---------- HTTP (stdlib) ----------
Http = Callable[[str, str, dict, Optional[dict]], tuple[int, Optional[dict]]]


def urllib_http(method: str, url: str, headers: dict,
                body: Optional[dict]) -> tuple[int, Optional[dict]]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={**headers, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw) if raw else None
        except ValueError:
            return e.code, {"message": raw[:300].decode(errors="replace")}
    except urllib.error.URLError as e:
        raise SendError(f"Could not reach {url.split('/')[2]}: {e.reason}") from e


def _call(http: Http, service: str, method: str, url: str, token: str,
          body: Optional[dict] = None) -> Optional[dict]:
    status, data = http(method, url, {"Authorization": f"Bearer {token}"}, body)
    if status >= 400:
        detail = ""
        if isinstance(data, dict):
            err = data.get("error")
            detail = (err.get("message") if isinstance(err, dict) else err) or data.get("message") or ""
        raise SendError(f"{service} returned {status}" + (f": {detail}" if detail else ""))
    return data


def _token(env: str, service: str) -> str:
    token = os.getenv(env, "").strip()
    if not token:
        raise SendError(f"{service} needs {env} in .env (see .env.example).")
    return token


# ---------- mailers ----------
class Mailer(Protocol):
    name: str
    from_addr: str

    def send(self, msg: EmailMessage) -> Optional[str]:
        """Send; return the provider's message id where it gives one."""


class GmailMailer:
    """Gmail API users.messages.send. Needs an OAuth access token with the
    gmail.send scope in GMAIL_ACCESS_TOKEN, and SENDER_EMAIL."""
    name = "gmail"
    URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"

    def __init__(self, from_addr: str, token: Optional[str] = None, http: Http = urllib_http):
        self.from_addr, self.http = from_addr, http
        self.token = token or _token("GMAIL_ACCESS_TOKEN", "Gmail")

    def send(self, msg: EmailMessage) -> Optional[str]:
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        data = _call(self.http, "Gmail", "POST", self.URL, self.token, {"raw": raw})
        return (data or {}).get("id")


class OutlookMailer:
    """Microsoft Graph /me/sendMail. Needs an access token with Mail.Send in
    OUTLOOK_ACCESS_TOKEN, and SENDER_EMAIL. Graph returns no message id; the
    X-NIL-Outreach-Key header finds the email in Sent Items."""
    name = "outlook"
    URL = "https://graph.microsoft.com/v1.0/me/sendMail"

    def __init__(self, from_addr: str, token: Optional[str] = None, http: Http = urllib_http):
        self.from_addr, self.http = from_addr, http
        self.token = token or _token("OUTLOOK_ACCESS_TOKEN", "Outlook")

    def send(self, msg: EmailMessage) -> Optional[str]:
        to = msg["To"]
        addr = to[to.find("<") + 1: to.rfind(">")] if "<" in to else to
        body = {"message": {
            "subject": msg["Subject"],
            "body": {"contentType": "Text", "content": msg.get_content()},
            "toRecipients": [{"emailAddress": {"address": addr}}],
            "internetMessageHeaders": [{"name": KEY_HEADER, "value": msg[KEY_HEADER]}],
        }, "saveToSentItems": True}
        _call(self.http, "Outlook", "POST", self.URL, self.token, body)
        return None


# ---------- CRM ----------
@dataclass
class CrmRecord:
    entry: dict
    to_addr: str
    brand_name: str
    sent_at: str


class Crm(Protocol):
    name: str

    def log(self, rec: CrmRecord) -> Optional[str]:
        """Log a sent pitch; return the CRM's record id where there is one."""


class LocalCsvCrm:
    """Appends to a CSV: the default until HubSpot is connected."""
    name = "local"
    FIELDS = ["sent_at", "key", "athlete", "brand", "to", "subject"]

    def __init__(self, path: Path):
        self.path = path

    def log(self, rec: CrmRecord) -> Optional[str]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        new = not self.path.exists()
        with open(self.path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=self.FIELDS)
            if new:
                w.writeheader()
            w.writerow({"sent_at": rec.sent_at, "key": rec.entry["key"],
                        "athlete": rec.entry.get("athlete", ""), "brand": rec.brand_name,
                        "to": rec.to_addr, "subject": rec.entry["subject"]})
        return None


class HubSpotCrm:
    """Logs each sent pitch as an email activity on the brand contact,
    creating the contact if needed. Needs a private app token in HUBSPOT_TOKEN."""
    name = "hubspot"
    BASE = "https://api.hubapi.com"
    EMAIL_TO_CONTACT = 198      # HubSpot-defined association type: email -> contact

    def __init__(self, token: Optional[str] = None, http: Http = urllib_http):
        self.http = http
        self.token = token or _token("HUBSPOT_TOKEN", "HubSpot")

    def _contact_id(self, email: str, company: str) -> str:
        found = _call(self.http, "HubSpot", "POST", f"{self.BASE}/crm/v3/objects/contacts/search",
                      self.token, {"filterGroups": [{"filters": [
                          {"propertyName": "email", "operator": "EQ", "value": email}]}],
                       "properties": ["email"], "limit": 1})
        if found and found.get("results"):
            return found["results"][0]["id"]
        made = _call(self.http, "HubSpot", "POST", f"{self.BASE}/crm/v3/objects/contacts",
                     self.token, {"properties": {"email": email, "company": company}})
        return made["id"]

    def log(self, rec: CrmRecord) -> Optional[str]:
        contact = self._contact_id(rec.to_addr, rec.brand_name)
        made = _call(self.http, "HubSpot", "POST", f"{self.BASE}/crm/v3/objects/emails",
                     self.token, {
                         "properties": {
                             "hs_timestamp": rec.sent_at,
                             "hs_email_direction": "EMAIL",
                             "hs_email_status": "SENT",
                             "hs_email_subject": rec.entry["subject"],
                             "hs_email_text": rec.entry["body"],
                         },
                         "associations": [{"to": {"id": contact}, "types": [{
                             "associationCategory": "HUBSPOT_DEFINED",
                             "associationTypeId": self.EMAIL_TO_CONTACT}]}],
                     })
        return made["id"]


# ---------- the send run ----------
@dataclass
class SendReport:
    sent: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    skipped: dict[str, str] = field(default_factory=dict)
    stuck: list[str] = field(default_factory=list)
    crm_failed: dict[str, str] = field(default_factory=dict)


def recipient(entry: dict, brands: dict[str, Brand]) -> tuple[Optional[Brand], str]:
    """The brand and a reason it can't be sent to ('' if it can)."""
    b = brands.get(entry.get("brand_id", ""))
    if b is None:
        return None, "brand not found in brands.csv"
    if "@" not in b.contact_email:
        return b, f"no contact_email for {b.name} in brands.csv"
    return b, ""


def plan(queue_path: Path, brands: dict[str, Brand]) -> tuple[list[tuple[dict, Brand]], SendReport]:
    """What a send run would do, changing nothing."""
    report = SendReport()
    ready = []
    for e in load_queue(queue_path):
        status = e.get("status")
        if status == "sending":
            report.stuck.append(e["key"])
        elif status == "approved":
            b, why = recipient(e, brands)
            if why:
                report.skipped[e["key"]] = why
            else:
                ready.append((e, b))
    return ready, report


def _update(queue_path: Path, key: str, fn: Callable[[dict], None]) -> dict:
    with queue_lock(queue_path):
        queue = load_queue(queue_path)
        entry = next(q for q in queue if q["key"] == key)
        fn(entry)
        save_queue(queue_path, queue)
        return entry


def _claim(queue_path: Path, key: str, by: str, mailer: str) -> Optional[dict]:
    """approved -> sending, only if still approved right now."""
    with queue_lock(queue_path):
        queue = load_queue(queue_path)
        entry = next((q for q in queue if q["key"] == key), None)
        if entry is None or entry.get("status") != "approved":
            return None
        entry["status"] = "sending"
        entry.setdefault("history", []).append(
            {"at": _now(), "by": by, "action": "send_started", "mailer": mailer})
        save_queue(queue_path, queue)
        return dict(entry)


def append_contact(path: Path, athlete_id: str, brand_id: str, on: date) -> None:
    new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["athlete_id", "brand_id", "contacted_on"])
        w.writerow([athlete_id, brand_id, on.isoformat()])


def log_to_crm(queue_path: Path, entry: dict, brand: Brand, crm: Crm,
               report: SendReport) -> None:
    rec = CrmRecord(entry, brand.contact_email, brand.name, entry["sent_at"])
    try:
        crm_id = crm.log(rec)
    except Exception as e:  # noqa: BLE001 - any CRM failure is recorded, never fatal
        msg = str(e) if isinstance(e, SendError) else f"{type(e).__name__}: {e}"
        _update(queue_path, entry["key"], lambda q: q.update(crm_error=msg))
        report.crm_failed[entry["key"]] = msg
        return

    def done(q):
        q.update(crm=crm.name, crm_logged_at=_now(), crm_id=crm_id)
        q.pop("crm_error", None)
    _update(queue_path, entry["key"], done)


def send_approved(queue_path: Path, brands: dict[str, Brand], mailer: Mailer, crm: Crm,
                  by: str, contact_log: Path, today: Optional[date] = None) -> SendReport:
    ready, report = plan(queue_path, brands)
    for entry, brand in ready:
        key = entry["key"]
        claimed = _claim(queue_path, key, by, mailer.name)
        if claimed is None:        # reopened or sent by someone else meanwhile
            report.skipped[key] = "no longer approved"
            continue
        msg = build_message(claimed, brand.contact_email, mailer.from_addr, brand.contact_name)
        try:
            message_id = mailer.send(msg)
        except Exception as e:  # noqa: BLE001 - a clean failure goes back to approved
            err = str(e) if isinstance(e, SendError) else f"{type(e).__name__}: {e}"

            def failed(q, err=err):
                q["status"] = "approved"
                q["last_error"] = err
                q["history"].append({"at": _now(), "by": by, "action": "send_failed",
                                     "error": err})
            _update(queue_path, key, failed)
            report.failed[key] = err
            continue

        sent_at = _now()

        def sent(q, message_id=message_id, sent_at=sent_at):
            q.update(status="sent", sent_at=sent_at, sent_by=by, mailer=mailer.name,
                     message_id=message_id, sent_to=brand.contact_email)
            q.pop("last_error", None)
            q["history"].append({"at": sent_at, "by": by, "action": "sent",
                                 "mailer": mailer.name, "to": brand.contact_email})
        done = _update(queue_path, key, sent)
        append_contact(contact_log, claimed["athlete_id"], claimed["brand_id"],
                       today or date.today())
        report.sent.append(key)
        log_to_crm(queue_path, done, brand, crm, report)
    return report


def retry_crm(queue_path: Path, brands: dict[str, Brand], crm: Crm) -> SendReport:
    report = SendReport()
    for e in load_queue(queue_path):
        if e.get("status") == "sent" and e.get("crm_error"):
            b = brands.get(e["brand_id"])
            if b is None:
                report.skipped[e["key"]] = "brand not found in brands.csv"
                continue
            log_to_crm(queue_path, e, b, crm, report)
            if e["key"] not in report.crm_failed:
                report.sent.append(e["key"])
    return report


def resolve_stuck(queue_path: Path, key: str, outcome: str, by: str) -> dict:
    """Settle a pitch left `sending`: 'sent' if it is in the Sent folder,
    'approved' if it is not (it will then be sent on the next run)."""
    if outcome not in ("sent", "approved"):
        raise SendError("Outcome must be 'sent' or 'approved'.")

    def fix(q):
        if q.get("status") != "sending":
            raise SendError(f"{key} is {q.get('status')}, not sending.")
        q["status"] = outcome
        if outcome == "sent":
            q.update(sent_at=_now(), sent_by=by, crm_error="Marked sent by hand; not logged to CRM yet.")
        q["history"].append({"at": _now(), "by": by, "action": f"resolved_{outcome}"})
    try:
        return _update(queue_path, key, fix)
    except StopIteration:
        raise SendError(f"No pitch with key {key}") from None


def write_previews(ready: list[tuple[dict, Brand]], outbox: Path, from_addr: str) -> list[Path]:
    """Write each email that would be sent as an .eml file to open and check."""
    outbox.mkdir(parents=True, exist_ok=True)
    paths = []
    for entry, brand in ready:
        msg = build_message(entry, brand.contact_email, from_addr, brand.contact_name)
        p = outbox / (entry["key"].replace(":", "_") + ".eml")
        p.write_bytes(msg.as_bytes())
        paths.append(p)
    return paths
