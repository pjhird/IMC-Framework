"""Review queue: the human gate between drafting and sending.

The queue is output/review_queue.json, written by run.py. This module is the
only place that changes a pitch's review status, and it records who did what,
when, in each entry's `history` (the audit trail).

Status moves:
    pending_review -> approved | rejected     (approve / reject)
    approved | rejected -> pending_review     (reopen)
    approved -> sending -> sent               (pipeline/sending.py; sent is final)

`sending` means a send was started; it never changes back by itself (see
pipeline/sending.py). While a pitch is sending or sent, review refuses it.

Subject and body can be edited only while a pitch is pending review, so an
approved pitch is always exactly what the reviewer saw.
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

ACTIONS = {"approve": "approved", "reject": "rejected", "reopen": "pending_review",
           "edit": None}
FINAL_STATUSES = {"sent", "sending"}
_thread_lock = threading.RLock()


@contextmanager
def queue_lock(path: Path):
    """Hold the queue while reading, changing and saving it.

    Locks across threads and across programs (run.py, review_server.py and
    send.py can run at the same time), using a lock file beside the queue.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with _thread_lock, open(path.with_name(path.name + ".lock"), "a+") as f:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)


class ReviewError(ValueError):
    """A review action that is not allowed (bad key, status or input)."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_queue(path: Path) -> list[dict]:
    return json.loads(path.read_text()) if path.exists() else []


def save_queue(path: Path, queue: list[dict]) -> None:
    """Write atomically, so a crash never leaves a half-written queue."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".queue-", suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump(queue, f, indent=2)
    os.replace(tmp, path)


def review(path: Path, key: str, action: str, reviewer: str,
           subject: Optional[str] = None, body: Optional[str] = None,
           note: str = "") -> dict:
    """Apply one review action to the pitch with this key and save the queue.

    `action` is approve, reject, reopen or edit. approve and reject may carry
    edits to subject/body, applied before the status changes. Returns the
    updated entry.
    """
    reviewer = (reviewer or "").strip()
    if not reviewer:
        raise ReviewError("Reviewer name is required.")
    if action not in ACTIONS:
        raise ReviewError(f"Unknown action: {action}")

    with queue_lock(path):
        queue = load_queue(path)
        entry = next((q for q in queue if q.get("key") == key), None)
        if entry is None:
            raise ReviewError(f"No pitch with key {key}")
        status = entry.get("status", "pending_review")
        if status in FINAL_STATUSES:
            raise ReviewError(f"Pitch is {status} and can no longer change here.")

        changes = {}
        for field, value in (("subject", subject), ("body", body)):
            if value is not None and value != entry.get(field):
                if not value.strip():
                    raise ReviewError(f"{field.capitalize()} cannot be empty.")
                changes[field] = value
        if changes and status != "pending_review":
            raise ReviewError("Reopen the pitch before editing it.")
        if action == "edit" and not changes:
            raise ReviewError("Nothing changed.")
        if action in ("approve", "reject") and status != "pending_review":
            raise ReviewError(f"Pitch is already {status}.")
        if action == "reopen" and status == "pending_review":
            raise ReviewError("Pitch is already pending review.")

        entry.update(changes)
        new_status = ACTIONS[action]
        if new_status:
            entry["status"] = new_status
        at = _now()
        if action in ("approve", "reject"):
            entry["reviewed_by"], entry["reviewed_at"] = reviewer, at
        elif action == "reopen":
            entry.pop("reviewed_by", None)
            entry.pop("reviewed_at", None)
        record = {"at": at, "by": reviewer, "action": action}
        if changes:
            record["edited"] = sorted(changes)
        if note.strip():
            record["note"] = note.strip()
        entry.setdefault("history", []).append(record)

        save_queue(path, queue)
        return entry
