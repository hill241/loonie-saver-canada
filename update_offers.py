#!/usr/bin/env python3
"""Merge new offer records into the rolling offers list.

Usage:
    python3 update_offers.py new-offers.json
    python3 update_offers.py --check-only

What it does, every run:
- merges new records into data/offers.json, removing repeats
- drops offers whose expiry date has passed
- retags every record with the checker: truly-free only when the
  checker passes it, lead otherwise
- rewrites OFFERS.md, the human-readable list, grouped by verdict

The list is meant to change daily. A dated snapshot goes stale;
this file is the live one.

Standard library only. No API key needed.
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from check_offer import evaluate
from hunt import dedupe_key

ROOT = Path(__file__).parent
OFFERS = ROOT / "data" / "offers.json"
OFFERS_MD = ROOT / "OFFERS.md"


def record_key(offer):
    return dedupe_key(offer.get("url", ""), offer.get("name", ""))


def is_expired(offer, today):
    match = re.search(r"\d{4}-\d{2}-\d{2}", str(offer.get("expiry") or ""))
    return bool(match) and date.fromisoformat(match.group()) < today


def retag(offer, today):
    """Set the checker verdict and keep tags honest."""
    verdict, reasons, warnings = evaluate(offer, today=today)
    tags = [t for t in offer.get("tags", []) if t not in ("truly-free", "lead")]
    if verdict == "TRULY FREE":
        tags.insert(0, "truly-free")
    else:
        tags.append("lead")
    offer["tags"] = tags
    offer["checker_verdict"] = verdict
    offer["checker_reasons"] = reasons
    offer["checker_warnings"] = warnings
    offer["last_checked"] = today.isoformat()
    return offer


def merge(existing, new_records, today=None):
    """Return (kept_offers, stats) after merging and expiring."""
    today = today or date.today()
    by_key = {record_key(offer): offer for offer in existing}
    added = updated = 0
    for record in new_records:
        key = record_key(record)
        if key in by_key:
            by_key[key].update(record)
            updated += 1
        else:
            record.setdefault("first_seen", today.isoformat())
            by_key[key] = record
            added += 1
    kept, expired = [], 0
    for offer in by_key.values():
        if is_expired(offer, today):
            expired += 1
            continue
        kept.append(retag(offer, today))
    order = {"TRULY FREE": 0, "NEEDS CHECKING": 1, "NOT TRULY FREE": 2}
    kept.sort(key=lambda o: (order[o["checker_verdict"]],
                             o.get("name", "").lower()))
    stats = {"added": added, "updated": updated, "expired": expired,
             "total": len(kept)}
    return kept, stats


def render_markdown(offers, today=None):
    today = today or date.today()
    lines = [
        "# Free offers in Canada",
        "",
        f"Updated {today.isoformat()}. This list changes daily. "
        "Offers expire, so check the company page and the total "
        "before claiming. Truly free means $0 item, $0 shipping, "
        "no purchase, no card, Canada confirmed.",
        "",
    ]
    for verdict in ("TRULY FREE", "NEEDS CHECKING", "NOT TRULY FREE"):
        group = [o for o in offers if o["checker_verdict"] == verdict]
        lines += [f"## {verdict.title()} ({len(group)})", ""]
        if not group:
            lines += ["Nothing here today.", ""]
        for offer in group:
            name = offer.get("name", "Unnamed offer")
            url = offer.get("url", "")
            lines.append(f"- [{name}]({url})" if url else f"- {name}")
            for reason in offer.get("checker_reasons", []):
                lines.append(f"  - {reason}")
            for warning in offer.get("checker_warnings", []):
                lines.append(f"  - {warning}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Merge new offers into data/offers.json and OFFERS.md."
    )
    parser.add_argument("file", nargs="?",
                        help="JSON file with new offer records")
    parser.add_argument("--offers", default=str(OFFERS),
                        help="rolling offers file (default: data/offers.json)")
    parser.add_argument("--markdown", default=str(OFFERS_MD),
                        help="human list to write (default: OFFERS.md)")
    parser.add_argument("--check-only", action="store_true",
                        help="recheck and expire, adding nothing new")
    args = parser.parse_args(argv)

    offers_path = Path(args.offers)
    existing = (json.loads(offers_path.read_text())
                if offers_path.exists() else [])
    new_records = []
    if args.file and not args.check_only:
        try:
            data = json.loads(Path(args.file).read_text())
        except (OSError, json.JSONDecodeError) as error:
            print(f"Could not read {args.file}: {error}", file=sys.stderr)
            return 1
        new_records = data if isinstance(data, list) else [data]

    kept, stats = merge(existing, new_records)
    offers_path.parent.mkdir(parents=True, exist_ok=True)
    offers_path.write_text(json.dumps(kept, indent=2) + "\n")
    Path(args.markdown).write_text(render_markdown(kept))
    print(
        f"{stats['added']} added, {stats['updated']} updated, "
        f"{stats['expired']} expired, {stats['total']} live offers. "
        f"Wrote {offers_path} and {args.markdown}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
