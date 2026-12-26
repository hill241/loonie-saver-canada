#!/usr/bin/env python3
"""Check an offer record against the truly-free rules.

Usage:
    python3 check_offer.py data/offers.example.json
    python3 check_offer.py --interactive

Verdicts:
    TRULY FREE        $0 item, $0 shipping, no purchase, no card,
                      Canada confirmed on the company page.
    NOT TRULY FREE    A cost or condition was found. The reason is named.
    NEEDS CHECKING    Proof is missing. Do not claim yet.

A passing record is not a promise. Offers expire and pages change.
Open the company page and confirm the total before you claim.

Standard library only. No API key needed.
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

NOT_FREE_TAGS = {
    "shipping-fee": "shipping is charged",
    "postage-required": "stamps or a return envelope are needed",
    "purchase-required": "a purchase is needed",
    "card-required": "a credit card is asked for",
    "rebate": "you pay first and claim money back",
}


def parse_shipping(value):
    """Return the shipping amount as a float, or None if unknown.

    Accepts numbers (0, 4.99) and text ("$0", "free shipping",
    "$4.99 CAD", "unknown"). "Free shipping over $50" is a purchase
    condition, not $0 shipping, so it returns None. "$0.99" is 0.99.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().lower()
    if not text or "unknown" in text or "unconfirmed" in text:
        return None
    if any(
        word in text
        for word in ("over $", "minimum", "spend", "plus shipping",
                     "shipping extra", "with purchase")
    ):
        return None  # a condition hides behind the $0; unknown, not free
    match = re.search(r"\$\s*(\d+(?:\.\d+)?)", text)
    if match:
        return float(match.group(1))
    if "free shipping" in text or text in ("0", "0.00", "free"):
        return 0.0
    match = re.search(r"\d+(?:\.\d+)?", text)
    return float(match.group()) if match else None


def is_true(value):
    """Read a yes/no field that may be a bool or text like 'true - ...'."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower().startswith(("true", "yes"))


def evaluate(offer, today=None):
    """Return (verdict, reasons, warnings) for one offer record."""
    today = today or date.today()
    reasons = []
    warnings = []
    tags = [str(tag).lower() for tag in offer.get("tags", [])]

    for tag, reason in NOT_FREE_TAGS.items():
        if tag in tags:
            reasons.append(reason)

    shipping = parse_shipping(offer.get("shipping_cost"))
    if shipping is None:
        warnings.append("missing: shipping_cost (unknown is not $0)")
    elif shipping > 0:
        reasons.append(f"shipping costs {shipping:.2f}")

    if offer.get("purchase_required") is None:
        warnings.append("missing: purchase_required (unknown is not no)")
    elif is_true(offer.get("purchase_required")):
        reasons.append("a purchase is needed")
    if offer.get("card_required") is None:
        warnings.append("missing: card_required (unknown is not no card)")
    elif is_true(offer.get("card_required")):
        reasons.append("a credit card is asked for")

    canada = offer.get("canada_eligible")
    if isinstance(canada, dict):  # older records: {"status": ..., "evidence": ...}
        canada = canada.get("status")
    canada_text = str(canada or "").strip().lower()
    if canada is False or canada_text.startswith(
        ("false", "no", "us only", "us-only", "not canada")
    ):
        reasons.append("not eligible in Canada")
    elif not is_true(canada):
        warnings.append("missing: canada_eligible proof")
    if not is_true(offer.get("verified_on_company_page")):
        warnings.append(
            "missing: verified_on_company_page (check the company page)"
        )

    # Lookalike-domain guard: when a record names the company's domain,
    # the offer link must sit on it or on a named partner domain.
    company_domain = str(offer.get("company_domain") or "").lower()
    if company_domain:
        from urllib.parse import urlparse

        host = urlparse(str(offer.get("url") or "")).netloc.lower()
        host = host.removeprefix("www.")
        partners = [
            str(p).lower().removeprefix("www.")
            for p in offer.get("partner_domains", [])
        ]
        allowed = [company_domain.removeprefix("www.")] + partners
        if host and not any(
            host == domain or host.endswith("." + domain)
            for domain in allowed
        ):
            warnings.append(
                f"link domain {host} does not match company domain "
                f"{company_domain}; check for a lookalike site"
            )

    expiry = str(offer.get("expiry") or "").strip()
    match = re.search(r"\d{4}-\d{2}-\d{2}", expiry)
    if match:
        if date.fromisoformat(match.group()) < today:
            reasons.append(f"expired on {match.group()}")
    elif expiry.lower() in ("", "unknown", "none"):
        warnings.append("missing: expiry")

    if "apply-maybe" in tags or "maybe" in str(
        offer.get("guaranteed_or_maybe", "")
    ).lower():
        # $0 if picked is still not a guaranteed free grab.
        reasons.append("apply-maybe: not everyone is picked")
    if "data-flag" in tags:
        warnings.append("data-flag: check what personal data it asks for")
    if "may-be-closed" in tags:
        warnings.append("may be closed already")

    # De-duplicate while keeping order.
    reasons = list(dict.fromkeys(reasons))
    warnings = list(dict.fromkeys(warnings))

    if reasons:
        return "NOT TRULY FREE", reasons, warnings
    if warnings:
        return "NEEDS CHECKING", reasons, warnings
    return "TRULY FREE", reasons, warnings


def load_offers(path):
    """Load one offer record or a list of them from a JSON file."""
    data = json.loads(Path(path).read_text())
    return data if isinstance(data, list) else [data]


def ask(prompt):
    return input(prompt).strip().lower()


def ask_yes_no(prompt):
    """True, False, or None when the answer is blank or unclear."""
    answer = ask(prompt)
    if answer.startswith("y"):
        return True
    if answer.startswith("n"):
        return False
    return None


def interactive():
    """Ask a few questions and print a verdict. Nothing is saved."""
    print("Answer for the offer you found. Blank means do not know, "
          "and unknown never counts as free.")
    offer = {
        "name": input("Offer name: ").strip() or "Unnamed offer",
        "canada_eligible": ask_yes_no(
            "Does the company page say Canada, or accept a Canadian "
            "address? (yes/no, blank = do not know) "
        ),
        "verified_on_company_page": ask_yes_no(
            "Did you check the company's own page, not only an "
            "aggregator? (yes/no, blank = do not know) "
        ),
        "shipping_cost": input(
            "Shipping cost (0, 4.99, or blank if unknown): "
        ).strip() or None,
        "purchase_required": ask_yes_no(
            "Do you have to buy anything? (yes/no, blank = do not know) "
        ),
        "card_required": ask_yes_no(
            "Does it ask for a credit card? (yes/no, blank = do not know) "
        ),
        "expiry": input("Expiry date (YYYY-MM-DD, or blank): ").strip(),
        "tags": [],
    }
    if ask("Is it apply-and-maybe, not guaranteed? (yes/no) ").startswith("y"):
        offer["tags"].append("apply-maybe")
    if ask("Does it ask for a phone number or heavy profile data? "
           "(yes/no) ").startswith("y"):
        offer["tags"].append("data-flag")
    print()
    print_report([offer])
    return 0


def print_report(offers):
    counts = {"TRULY FREE": 0, "NOT TRULY FREE": 0, "NEEDS CHECKING": 0}
    for offer in offers:
        verdict, reasons, warnings = evaluate(offer)
        counts[verdict] += 1
        print(f"{verdict}: {offer.get('name', 'Unnamed offer')}")
        for reason in reasons:
            print(f"  - {reason}")
        for warning in warnings:
            print(f"  ? {warning}")
    print()
    print(
        f"{counts['TRULY FREE']} truly free, "
        f"{counts['NOT TRULY FREE']} not truly free, "
        f"{counts['NEEDS CHECKING']} need checking, "
        f"out of {len(offers)} offers."
    )
    print("Confirm the total on the company page before claiming.")
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check offer records against the truly-free rules."
    )
    parser.add_argument("file", nargs="?", help="JSON file of offer records")
    parser.add_argument(
        "--interactive", action="store_true",
        help="answer questions about one offer instead",
    )
    args = parser.parse_args(argv)

    if args.interactive:
        return interactive()
    if not args.file:
        parser.error("give a JSON file, or use --interactive")
    try:
        offers = load_offers(args.file)
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read {args.file}: {error}", file=sys.stderr)
        return 1
    counts = print_report(offers)
    # Exit 2 when something needs a human decision, so scripts can tell.
    return 0 if counts["NOT TRULY FREE"] == counts["NEEDS CHECKING"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
