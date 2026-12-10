import base64
import json
import os
import subprocess
import sys
from datetime import date
from email import message_from_bytes
from pathlib import Path

import pytest

from pipeline.models import load_brands
from pipeline.review import ReviewError, load_queue, review, save_queue
from pipeline.sending import (KEY_HEADER, GmailMailer, HubSpotCrm, LocalCsvCrm, OutlookMailer,
                              SendError, build_message, resolve_stuck, retry_crm,
                              send_approved)

ROOT = Path(__file__).parent.parent
BRANDS = {b.id: b for b in load_brands(ROOT / "data/brands.csv")}


def entry(key_suffix="b3", status="approved", **kw):
    a, b = "a1", key_suffix
    return {"key": f"{a}:{b}:2026-W50", "athlete_id": a, "brand_id": b, "athlete": "Marcus Reed",
            "brand": BRANDS[b].name if b in BRANDS else b, "subject": f"Pitch to {b}",
            "body": "Hello there", "status": status, "week": "2026-W50", "history": [], **kw}


@pytest.fixture
def files(tmp_path):
    q = tmp_path / "queue.json"
    save_queue(q, [entry("b3"), entry("b1"), entry("b5", status="pending_review"),
                   entry("b4", status="rejected")])
    return q, tmp_path / "contact_log.csv", LocalCsvCrm(tmp_path / "crm.csv")


class FakeMailer:
    name, from_addr = "fake", "agent@agency.example"

    def __init__(self, fail_on=()):
        self.sent, self.fail_on = [], set(fail_on)

    def send(self, msg):
        if msg[KEY_HEADER] in self.fail_on:
            raise SendError("Fake returned 500: boom")
        self.sent.append(msg)
        return f"id-{len(self.sent)}"


def by_key(q):
    return {e["key"]: e for e in load_queue(q)}


def test_sends_only_approved_and_records_everything(files):
    q, contacts, crm = files
    mailer = FakeMailer()
    report = send_approved(q, BRANDS, mailer, crm, "dana", contacts, today=date(2026, 12, 10))
    assert sorted(report.sent) == ["a1:b1:2026-W50", "a1:b3:2026-W50"]
    assert [m["To"] for m in mailer.sent] == ["partnerships@gamerfuel.example.com",
                                              "partnerships@kopps.example.com"]
    e = by_key(q)["a1:b3:2026-W50"]
    assert e["status"] == "sent" and e["message_id"] == "id-1" and e["sent_by"] == "dana"
    assert [h["action"] for h in e["history"]] == ["send_started", "sent"]
    assert e["crm"] == "local" and "crm_error" not in e
    assert by_key(q)["a1:b5:2026-W50"]["status"] == "pending_review"   # untouched
    assert by_key(q)["a1:b4:2026-W50"]["status"] == "rejected"         # untouched
    assert contacts.read_text().splitlines() == [
        "athlete_id,brand_id,contacted_on", "a1,b3,2026-12-10", "a1,b1,2026-12-10"]
    assert len(crm.path.read_text().splitlines()) == 3                 # header + 2


def test_second_run_sends_nothing(files):
    q, contacts, crm = files
    send_approved(q, BRANDS, FakeMailer(), crm, "dana", contacts)
    again = FakeMailer()
    report = send_approved(q, BRANDS, again, crm, "dana", contacts)
    assert report.sent == [] and again.sent == []


def test_failed_send_goes_back_to_approved_and_retries(files):
    q, contacts, crm = files
    report = send_approved(q, BRANDS, FakeMailer(fail_on={"a1:b3:2026-W50"}), crm, "dana", contacts)
    assert report.failed == {"a1:b3:2026-W50": "Fake returned 500: boom"}
    e = by_key(q)["a1:b3:2026-W50"]
    assert e["status"] == "approved" and "boom" in e["last_error"]
    report = send_approved(q, BRANDS, FakeMailer(), crm, "dana", contacts)
    assert report.sent == ["a1:b3:2026-W50"]
    assert "last_error" not in by_key(q)["a1:b3:2026-W50"]


def test_interrupted_send_is_never_retried_automatically(files):
    q, contacts, crm = files
    data = load_queue(q)
    data[0]["status"] = "sending"           # as if the program died mid-send
    save_queue(q, data)
    mailer = FakeMailer()
    report = send_approved(q, BRANDS, mailer, crm, "dana", contacts)
    assert report.stuck == ["a1:b3:2026-W50"]
    assert [m[KEY_HEADER] for m in mailer.sent] == ["a1:b1:2026-W50"]
    with pytest.raises(ReviewError):
        review(q, "a1:b3:2026-W50", "reopen", "dana")
    resolve_stuck(q, "a1:b3:2026-W50", "approved", "dana")
    assert send_approved(q, BRANDS, FakeMailer(), crm, "dana", contacts).sent == ["a1:b3:2026-W50"]


def test_resolve_as_sent_then_retry_crm(files):
    q, contacts, crm = files
    data = load_queue(q)
    data[0]["status"] = "sending"
    save_queue(q, data)
    e = resolve_stuck(q, "a1:b3:2026-W50", "sent", "dana")
    assert e["status"] == "sent" and e["crm_error"]
    with pytest.raises(SendError, match="not sending"):
        resolve_stuck(q, "a1:b3:2026-W50", "approved", "dana")
    report = retry_crm(q, BRANDS, crm)
    assert report.sent == ["a1:b3:2026-W50"] and "crm_error" not in by_key(q)["a1:b3:2026-W50"]


def test_crm_failure_never_unsends(files):
    q, contacts, _ = files

    class BrokenCrm:
        name = "broken"

        def log(self, rec):
            raise SendError("HubSpot returned 401: bad token")
    report = send_approved(q, BRANDS, FakeMailer(), BrokenCrm(), "dana", contacts)
    assert len(report.sent) == 2 and len(report.crm_failed) == 2
    e = by_key(q)["a1:b3:2026-W50"]
    assert e["status"] == "sent" and "401" in e["crm_error"]


def test_brand_without_contact_email_is_skipped(files, tmp_path):
    q, contacts, crm = files
    brands = {k: v.model_copy(update={"contact_email": ""}) if k == "b3" else v
              for k, v in BRANDS.items()}
    report = send_approved(q, brands, FakeMailer(), crm, "dana", contacts)
    assert "no contact_email" in report.skipped["a1:b3:2026-W50"]
    assert by_key(q)["a1:b3:2026-W50"]["status"] == "approved"


def test_reviewer_cannot_edit_sent_pitch(files):
    q, contacts, crm = files
    send_approved(q, BRANDS, FakeMailer(), crm, "dana", contacts)
    with pytest.raises(ReviewError, match="sent"):
        review(q, "a1:b3:2026-W50", "reopen", "dana")


# ---- provider request shapes (no network: a recording stand-in for HTTP) ----
class FakeHttp:
    def __init__(self, *responses):
        self.calls, self.responses = [], list(responses)

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, body))
        return self.responses.pop(0)


def test_gmail_request():
    http = FakeHttp((200, {"id": "abc123"}))
    msg = build_message(entry("b3"), "to@brand.example", "me@agency.example")
    assert GmailMailer("me@agency.example", token="tok", http=http).send(msg) == "abc123"
    method, url, headers, body = http.calls[0]
    assert (method, url) == ("POST", "https://gmail.googleapis.com/gmail/v1/users/me/messages/send")
    assert headers["Authorization"] == "Bearer tok"
    sent = message_from_bytes(base64.urlsafe_b64decode(body["raw"]))
    assert sent["To"] == "to@brand.example" and sent[KEY_HEADER] == "a1:b3:2026-W50"


def test_outlook_request_and_error_message_hides_token():
    http = FakeHttp((202, None), (401, {"error": {"code": "InvalidAuthenticationToken",
                                                  "message": "Access token has expired."}}))
    m = OutlookMailer("me@agency.example", token="secret-tok", http=http)
    msg = build_message(entry("b3"), "to@brand.example", "me@agency.example", "Pat Lee")
    assert m.send(msg) is None
    body = http.calls[0][3]
    assert body["message"]["toRecipients"] == [{"emailAddress": {"address": "to@brand.example"}}]
    assert body["message"]["internetMessageHeaders"][0]["value"] == "a1:b3:2026-W50"
    with pytest.raises(SendError) as err:
        m.send(msg)
    assert "401" in str(err.value) and "expired" in str(err.value)
    assert "secret-tok" not in str(err.value)


def test_hubspot_creates_contact_then_email_activity():
    from pipeline.sending import CrmRecord
    http = FakeHttp((200, {"results": []}), (201, {"id": "c1"}), (201, {"id": "e1"}))
    crm = HubSpotCrm(token="tok", http=http)
    rec = CrmRecord(entry("b3"), "to@brand.example", "Gamer Fuel Energy", "2026-12-10T03:00:00+00:00")
    assert crm.log(rec) == "e1"
    urls = [c[1].split("hubapi.com")[1] for c in http.calls]
    assert urls == ["/crm/v3/objects/contacts/search", "/crm/v3/objects/contacts",
                    "/crm/v3/objects/emails"]
    email = http.calls[2][3]
    assert email["properties"]["hs_email_subject"] == "Pitch to b3"
    assert email["associations"][0]["to"] == {"id": "c1"}
    assert email["associations"][0]["types"][0]["associationTypeId"] == 198


def test_hubspot_reuses_existing_contact():
    from pipeline.sending import CrmRecord
    http = FakeHttp((200, {"results": [{"id": "c9"}]}), (201, {"id": "e2"}))
    HubSpotCrm(token="tok", http=http).log(
        CrmRecord(entry("b3"), "to@brand.example", "X", "2026-12-10T03:00:00+00:00"))
    assert len(http.calls) == 2 and http.calls[1][3]["associations"][0]["to"] == {"id": "c9"}


def test_missing_token_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("GMAIL_ACCESS_TOKEN", raising=False)
    with pytest.raises(SendError, match="GMAIL_ACCESS_TOKEN"):
        GmailMailer("me@agency.example")


# ---- the CLI ----
def _cli(*args, env_extra=None):
    env = {**os.environ, "SENDER_EMAIL": "", "GMAIL_ACCESS_TOKEN": "", **(env_extra or {})}
    return subprocess.run([sys.executable, "send.py", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True)


def test_cli_preview_changes_nothing(files, tmp_path):
    q, contacts, _ = files
    before = q.read_text()
    r = _cli("--queue", str(q), "--contact-log", str(contacts), "--outbox", str(tmp_path / "out"))
    assert r.returncode == 0 and "PREVIEW ONLY" in r.stdout
    assert q.read_text() == before and not contacts.exists()
    emls = sorted((tmp_path / "out").glob("*.eml"))
    assert [p.name for p in emls] == ["a1_b1_2026-W50.eml", "a1_b3_2026-W50.eml"]


def test_cli_send_needs_mailer_and_sender(files):
    q, contacts, _ = files
    r = _cli("--queue", str(q), "--send")
    assert r.returncode != 0 and "--mailer" in r.stderr
    r = _cli("--queue", str(q), "--send", "--mailer", "gmail")
    assert r.returncode != 0 and "SENDER_EMAIL" in r.stderr
    r = _cli("--queue", str(q), "--send", "--mailer", "gmail",
             env_extra={"SENDER_EMAIL": "me@agency.example"})
    assert r.returncode != 0 and "GMAIL_ACCESS_TOKEN" in r.stderr
    assert all(e["status"] != "sent" for e in load_queue(q))
