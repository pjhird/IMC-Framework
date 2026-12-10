"""Phase 3: send the pitches a reviewer approved, then log them to the CRM.

    python send.py                                  # preview only: nothing sent, nothing changed
    python send.py --mailer gmail --send            # send approved pitches via Gmail
    python send.py --mailer outlook --crm hubspot --send
    python send.py --crm hubspot --retry-crm        # re-log sent pitches whose CRM step failed
    python send.py --resolve KEY sent|approved      # settle a pitch left "sending" by a crash

Sending needs BOTH --mailer and --send, and only ever sends pitches whose
status is "approved". Each pitch is sent at most once. See pipeline/sending.py.
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from pipeline.models import load_brands
from pipeline.sending import (GmailMailer, HubSpotCrm, LocalCsvCrm, OutlookMailer,
                              SendError, SendReport, plan, resolve_stuck, retry_crm,
                              send_approved, write_previews, append_contact)

ROOT = Path(__file__).parent


def show(report: SendReport) -> None:
    for key in report.sent:
        print(f"  sent      {key}")
    for key, why in report.failed.items():
        print(f"  FAILED    {key}: {why}  (still approved; will retry next run)")
    for key, why in report.crm_failed.items():
        print(f"  CRM ERROR {key}: {why}  (email was sent; run --retry-crm later)")
    for key, why in report.skipped.items():
        print(f"  skipped   {key}: {why}")
    for key in report.stuck:
        print(f"  STUCK     {key}: a previous send may or may not have gone out. Check the "
              f"Sent folder, then run: python send.py --resolve {key} sent   (or approved)")


def main() -> None:
    load_dotenv()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--mailer", choices=["gmail", "outlook"])
    ap.add_argument("--crm", choices=["local", "hubspot"], default="local")
    ap.add_argument("--send", action="store_true", help="actually send (needs --mailer)")
    ap.add_argument("--retry-crm", action="store_true")
    ap.add_argument("--resolve", nargs=2, metavar=("KEY", "OUTCOME"))
    ap.add_argument("--by", default=getpass.getuser(), help="name recorded in the history")
    ap.add_argument("--queue", type=Path, default=ROOT / "output/review_queue.json")
    ap.add_argument("--brands", type=Path, default=ROOT / "data/brands.csv")
    ap.add_argument("--contact-log", type=Path, default=ROOT / "data/contact_log.csv")
    ap.add_argument("--crm-log", type=Path, default=ROOT / "output/crm_log.csv")
    ap.add_argument("--outbox", type=Path, default=ROOT / "output/outbox")
    args = ap.parse_args()

    brands = {b.id: b for b in load_brands(args.brands)}
    from_addr = os.getenv("SENDER_EMAIL", "").strip()

    try:
        if args.resolve:
            key, outcome = args.resolve
            e = resolve_stuck(args.queue, key, outcome, args.by)
            if outcome == "sent":
                append_contact(args.contact_log, e["athlete_id"], e["brand_id"], date.today())
                print(f"{key} marked sent. Log it to the CRM with --retry-crm.")
            else:
                print(f"{key} is approved again and will be sent on the next --send run.")
            return

        crm = (HubSpotCrm() if args.crm == "hubspot" else LocalCsvCrm(args.crm_log))
        if args.retry_crm:
            report = retry_crm(args.queue, brands, crm)
            print(f"Re-logged {len(report.sent)} sent pitches to {crm.name} CRM.")
            show(SendReport(failed={}, skipped=report.skipped, crm_failed=report.crm_failed))
            return

        ready, report = plan(args.queue, brands)
        if not args.send:
            paths = write_previews(ready, args.outbox, from_addr or "you@your-agency.example")
            print(f"PREVIEW ONLY — nothing sent, nothing changed. "
                  f"{len(ready)} approved pitches ready to send:")
            for (e, b), p in zip(ready, paths):
                print(f"  {e['key']:<22} to {b.contact_email:<36} {e['subject']}")
                print(f"  {'':<22} preview: {p.relative_to(ROOT) if p.is_relative_to(ROOT) else p}")
            show(SendReport(skipped=report.skipped, stuck=report.stuck))
            if ready:
                print("\nTo send: python send.py --mailer gmail|outlook --send")
            return

        if not args.mailer:
            sys.exit("--send needs --mailer gmail or --mailer outlook.")
        if "@" not in from_addr:
            sys.exit("Set SENDER_EMAIL in .env to the address you send from.")
        mailer = (GmailMailer(from_addr) if args.mailer == "gmail" else OutlookMailer(from_addr))
        print(f"Sending {len(ready)} approved pitches via {mailer.name} from {from_addr}, "
              f"logging to {crm.name} CRM...")
        report = send_approved(args.queue, brands, mailer, crm, args.by, args.contact_log)
        show(report)
        print(f"\n{len(report.sent)} sent, {len(report.failed)} failed, "
              f"{len(report.crm_failed)} CRM errors, {len(report.stuck)} stuck.")
        if report.failed or report.stuck:
            sys.exit(1)
    except SendError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
