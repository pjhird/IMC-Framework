import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from pipeline.review import ReviewError, load_queue, review, save_queue
from review_server import make_server


def _queue(tmp_path: Path) -> Path:
    path = tmp_path / "queue.json"
    save_queue(path, [
        {"key": "a1:b3:2026-W50", "athlete": "Marcus Reed", "brand": "Gamer Fuel",
         "score": 75, "subject": "Hello", "body": "Pitch body", "status": "pending_review",
         "week": "2026-W50", "components": {}},
        {"key": "a3:b4:2026-W50", "athlete": "Tyler Novak", "brand": "Fleet Farm",
         "score": 79, "subject": "Hi", "body": "Other body", "status": "sent",
         "week": "2026-W50", "components": {}},
    ])
    return path


def test_approve_with_edits_records_who_and_when(tmp_path):
    q = _queue(tmp_path)
    e = review(q, "a1:b3:2026-W50", "approve", "Dana", body="Edited body", note="tightened")
    saved = load_queue(q)[0]
    assert saved == e
    assert e["status"] == "approved" and e["body"] == "Edited body"
    assert e["reviewed_by"] == "Dana" and e["reviewed_at"]
    assert e["history"] == [{"at": e["reviewed_at"], "by": "Dana", "action": "approve",
                             "edited": ["body"], "note": "tightened"}]


def test_reviewer_is_required(tmp_path):
    with pytest.raises(ReviewError, match="Reviewer"):
        review(_queue(tmp_path), "a1:b3:2026-W50", "approve", "  ")


def test_approved_pitch_cannot_be_edited_until_reopened(tmp_path):
    q = _queue(tmp_path)
    review(q, "a1:b3:2026-W50", "approve", "Dana")
    with pytest.raises(ReviewError, match="Reopen"):
        review(q, "a1:b3:2026-W50", "edit", "Dana", subject="New")
    with pytest.raises(ReviewError, match="already approved"):
        review(q, "a1:b3:2026-W50", "reject", "Dana")
    e = review(q, "a1:b3:2026-W50", "reopen", "Sam")
    assert e["status"] == "pending_review" and "reviewed_by" not in e
    e = review(q, "a1:b3:2026-W50", "edit", "Sam", subject="New")
    assert e["subject"] == "New" and e["status"] == "pending_review"
    assert [h["action"] for h in e["history"]] == ["approve", "reopen", "edit"]


def test_sent_pitch_is_final(tmp_path):
    with pytest.raises(ReviewError, match="sent"):
        review(_queue(tmp_path), "a3:b4:2026-W50", "reopen", "Dana")


def test_bad_inputs_are_refused(tmp_path):
    q = _queue(tmp_path)
    with pytest.raises(ReviewError, match="No pitch"):
        review(q, "nope", "approve", "Dana")
    with pytest.raises(ReviewError, match="Unknown action"):
        review(q, "a1:b3:2026-W50", "send", "Dana")
    with pytest.raises(ReviewError, match="empty"):
        review(q, "a1:b3:2026-W50", "approve", "Dana", body="   ")
    with pytest.raises(ReviewError, match="Nothing changed"):
        review(q, "a1:b3:2026-W50", "edit", "Dana", body="Pitch body")
    assert load_queue(q)[0]["status"] == "pending_review"   # nothing saved


@pytest.fixture
def server(tmp_path):
    q = _queue(tmp_path)
    srv = make_server(q, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}", q
    srv.shutdown()
    srv.server_close()


def _req(url, data=None, ctype="application/json", host=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None)
    if data is not None:
        req.add_header("Content-Type", ctype)
    if host:
        req.add_header("Host", host)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_server_serves_page_and_queue(server):
    base, _ = server
    status, page = _req(base + "/")
    assert status == 200 and b"NIL pitch review" in page
    status, body = _req(base + "/api/queue")
    assert status == 200 and len(json.loads(body)) == 2


def test_server_approves_pitch(server):
    base, q = server
    status, body = _req(base + "/api/pitches/a1%3Ab3%3A2026-W50",
                        {"action": "approve", "reviewer": "Dana"})
    assert status == 200 and json.loads(body)["status"] == "approved"
    assert load_queue(q)[0]["reviewed_by"] == "Dana"


def test_server_reports_refused_actions(server):
    base, _ = server
    status, body = _req(base + "/api/pitches/a3:b4:2026-W50",
                        {"action": "reopen", "reviewer": "Dana"})
    assert status == 409 and "sent" in json.loads(body)["error"]


def test_server_rejects_cross_site_style_requests(server):
    base, q = server
    status, _ = _req(base + "/api/pitches/a1:b3:2026-W50",
                     {"action": "approve", "reviewer": "x"}, ctype="text/plain")
    assert status == 415
    status, _ = _req(base + "/api/queue", host="evil.example")
    assert status == 403
    assert load_queue(q)[0]["status"] == "pending_review"
