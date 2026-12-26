#!/usr/bin/env python3
"""Auto-order truly-free ($0) offers using the installer's own profile.

The repo ships NO personal information. Whoever installs it copies
profile.example.json to profile.json (gitignored, stays on their
machine) and fills in their own details.

Hard rules, no exceptions:
- Only offers check_offer.py verdicts TRULY FREE: Canada confirmed,
  item $0, shipping $0, no purchase, no card, guaranteed.
- Any charge, shipping fee, card field, password field, captcha,
  login wall, or unmapped required field stops that claim. Nothing
  is submitted. The reason is reported.
- Dry-run by default. Real submission needs --execute AND
  "auto_claim": true in the installer's profile.
- Never invents facts. A field the profile cannot answer stops
  the claim for a human.
- One claim per company per offer, logged locally in
  claims-log.json (gitignored). Already-claimed offers are skipped.
- Simple HTML forms only. JavaScript checkouts, captchas, and
  account creation are handed back to the human with the link.

Usage:
    python3 auto_claim.py                 # dry-run plan
    python3 auto_claim.py --execute       # submit $0 claims
    python3 auto_claim.py --offers data/offers.json --profile profile.json
"""
import argparse
import json
import re
import sys
import time
import urllib.robotparser
import urllib.parse
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from check_offer import evaluate, load_offers

BLOCKED_FIELD = re.compile(
    r"card|cc[-_ ]?num|credit|debit|cvv|cvc|expir|password|passwd|"
    r"bank|sin|social|passport|licen[cs]e", re.I)
CAPTCHA = re.compile(r"captcha|recaptcha|hcaptcha|turnstile", re.I)
CHARGE = re.compile(
    r"(total|shipping|subtotal|amount due|delivery fee|handling)"
    r"[^0-9$]{0,20}(?:\$|CAD|USD)?\s*(?!0(?:\.00)?\b)[0-9]+(?:\.[0-9]{2})?",
    re.I)
PAGE_BLOCK = re.compile(
    r"credit card required|card required|purchase required|"
    r"must purchase|with (?:any )?purchase|pay now|checkout", re.I)
CANADA_OK = re.compile(r"canada|canadian", re.I)

# Exact form field names only. Substring matching invents answers:
# baby_name is not the installer's name, mailing_address is not email.
FIELD_MAP = {
    "first_name": {"first_name", "firstname", "first-name", "given_name",
                   "givenname", "fname"},
    "last_name": {"last_name", "lastname", "last-name", "surname",
                  "family_name", "lname"},
    "full_name": {"full_name", "fullname", "full-name", "your_name",
                  "name", "contact_name"},
    "email": {"email", "e_mail", "email_address", "e-mail", "your_email"},
    "phone": {"phone", "telephone", "mobile", "cell", "phone_number",
              "telephone_number"},
    "address1": {"address1", "address_1", "street", "street_address",
                 "address", "address_line_1", "mailing_address"},
    "address2": {"address2", "address_2", "apt", "unit", "suite",
                 "address_line_2"},
    "city": {"city", "town"},
    "province": {"province", "state", "region"},
    "postal_code": {"postal_code", "postalcode", "zip", "zip_code",
                    "postcode"},
    "country": {"country"},
    "company": {"company", "organization", "organisation", "business_name"},
}

# Fields about someone/something else, or facts a profile cannot answer.
# Never auto-filled, even if the name looks close.
DENY_FIELD = re.compile(
    r"baby|child|pet|spouse|partner|employer|due|birth|age|gender|"
    r"income|salary|health|medical|doctor|vet|breed|weight|height", re.I)


class FormParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self._form = None
        self._select = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self._form = {"action": a.get("action", ""),
                          "method": a.get("method", "get").lower(),
                          "fields": []}
            self.forms.append(self._form)
        elif self._form is not None and tag in ("input", "select", "textarea"):
            if a.get("name"):
                self._form["fields"].append({
                    "name": a["name"],
                    "type": a.get("type", "text").lower(),
                    "required": "required" in a,
                    "value": a.get("value", ""),
                    "options": [],
                })
                if tag == "select":
                    self._select = self._form["fields"][-1]
        elif tag == "option" and getattr(self, "_select", None) is not None:
            self._select["options"].append(a.get("value", ""))

    def handle_endtag(self, tag):
        if tag == "form":
            self._form = None
        if tag == "select":
            self._select = None


def profile_value(profile, field_name):
    name = field_name.lower().strip()
    if DENY_FIELD.search(name):
        return None
    for key, names in FIELD_MAP.items():
        if name in names:
            value = profile.get(key, "")
            if key == "full_name" and not value:
                value = " ".join(x for x in (profile.get("first_name", ""),
                                             profile.get("last_name", "")) if x)
            return value
    return None


def plan_form(form, profile, page_text=""):
    """Return (payload, problems). Payload only when problems is empty."""
    problems = []
    if CAPTCHA.search(page_text):
        problems.append("captcha on page: human must claim")
    payload = {}
    for field in form["fields"]:
        name, ftype = field["name"], field["type"]
        if BLOCKED_FIELD.search(name) or ftype == "password":
            problems.append(f"blocked field '{name}': never auto-filled")
            continue
        if ftype in ("hidden", "submit", "button", "image"):
            if field["value"]:
                payload[name] = field["value"]
            continue
        if ftype in ("checkbox", "radio"):
            if field["required"]:
                problems.append(f"required {ftype} '{name}': human must choose")
            continue
        if not field["required"]:
            continue  # required fields only: share the minimum
        value = profile_value(profile, name)
        if not value:
            problems.append(f"required field '{name}' not in profile")
            continue
        options = [o for o in field.get("options", []) if o]
        if options and value not in options:
            match = [o for o in options if o.lower() == value.lower()]
            if match:
                value = match[0]
            else:
                problems.append(
                    f"required field '{name}' value not an allowed option")
                continue
        payload[name] = value
    return payload, problems


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "loonie-saver-canada auto-claim"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.geturl(), resp.read(2_000_000).decode("utf-8", "replace")


def claim_one(offer, profile, execute):
    verdict, reasons, _ = evaluate(offer)
    if verdict != "TRULY FREE":
        return {"status": "skipped", "why": f"verdict {verdict}: {reasons}"}
    url = offer.get("url") or offer.get("link") or ""
    if not url.startswith("http"):
        return {"status": "blocked", "why": "no company claim URL recorded"}
    robots = urllib.robotparser.RobotFileParser()
    robots.set_url(urllib.parse.urljoin(url, "/robots.txt"))
    try:
        robots.read()
        if not robots.can_fetch("loonie-saver-canada", url):
            return {"status": "blocked",
                    "why": "robots.txt disallows automated access"}
    except Exception:
        return {"status": "blocked",
                "why": "robots.txt unreadable: fail closed"}
    try:
        final_url, page = fetch(url)
    except Exception as exc:  # network, TLS, HTTP errors
        return {"status": "blocked", "why": f"page fetch failed: {exc}"}
    if CHARGE.search(page):
        return {"status": "blocked",
                "why": "page shows a non-zero charge: human decides"}
    if PAGE_BLOCK.search(page):
        return {"status": "blocked",
                "why": "page mentions card/purchase/checkout: human decides"}
    if not CANADA_OK.search(page):
        return {"status": "blocked",
                "why": "Canada not confirmed on claim page"}
    parser = FormParser()
    parser.feed(page)
    if not parser.forms:
        return {"status": "manual",
                "why": "no simple form (likely JavaScript checkout)",
                "url": final_url}
    def claim_score(form):
        names = " ".join(f["name"].lower() for f in form["fields"])
        action = form["action"].lower()
        if re.search(r"newsletter|subscribe|search|login|sign[-_ ]?in|"
                     r"account|password", names + " " + action):
            return -1
        score = 0
        for word in ("claim", "sample", "free", "request", "order",
                     "mail", "address", "postal"):
            if word in names + " " + action:
                score += 1
        return score
    ranked = sorted(parser.forms, key=claim_score, reverse=True)
    if claim_score(ranked[0]) <= 0:
        return {"status": "manual",
                "why": "no clear claim form found", "url": final_url}
    form = ranked[0]
    if form["method"] != "post":
        return {"status": "blocked",
                "why": "GET form would put profile in URL logs: POST only",
                "url": final_url}
    payload, problems = plan_form(form, profile, page)
    if problems:
        return {"status": "blocked", "why": "; ".join(problems),
                "url": final_url}
    if not execute:
        return {"status": "dry-run", "fields": sorted(payload),
                "url": final_url}
    action = urllib.parse.urljoin(final_url, form["action"] or final_url)
    data = urllib.parse.urlencode(payload).encode()
    req = urllib.request.Request(action, data=data, headers={
        "User-Agent": "loonie-saver-canada auto-claim"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read(500_000).decode("utf-8", "replace")
            status = resp.status
    except Exception as exc:
        return {"status": "blocked", "why": f"submit failed: {exc}"}
    confirmed = bool(re.search(
        r"thank|confirm|success|received|on its way|order #", body, re.I))
    return {"status": "submitted" if confirmed else "submitted-unconfirmed",
            "http": status, "url": final_url}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--offers", default="data/offers.json")
    ap.add_argument("--profile", default="profile.json")
    ap.add_argument("--log", default="claims-log.json")
    ap.add_argument("--max", type=int, default=5,
                    help="max submissions per run (default 5)")
    ap.add_argument("--execute", action="store_true",
                    help="really submit $0 claims (default: dry-run)")
    args = ap.parse_args(argv)

    profile_path = Path(args.profile)
    if not profile_path.exists():
        print("No profile.json. Copy profile.example.json to profile.json "
              "and fill in YOUR details. It stays on your machine and is "
              "gitignored. The repo ships no one's information.")
        return 2
    profile = json.loads(profile_path.read_text())
    if args.execute and not profile.get("auto_claim"):
        print('Refusing: set "auto_claim": true in your profile.json '
              "to allow real $0 submissions.")
        return 2

    log_path = Path(args.log)
    claimed = set()
    if log_path.exists():
        claimed = {e.get("key") for e in json.loads(log_path.read_text())}

    results = []
    submitted = 0
    for offer in load_offers(args.offers):
        if args.execute and submitted >= args.max:
            print(f"Per-run cap {args.max} reached. Stopping.")
            break
        time.sleep(2)  # human pace between companies
        key = f"{offer.get('company','')}|{offer.get('url','')}"
        if key in claimed:
            continue
        result = claim_one(offer, profile, args.execute)
        result.update({"company": offer.get("company"),
                       "offer": offer.get("name") or offer.get("title"),
                       "key": key, "date": date.today().isoformat()})
        results.append(result)
        if result["status"] in ("submitted", "submitted-unconfirmed"):
            submitted += 1
        print(f"{result['status']:>22}  {result['company']}: "
              f"{result.get('why', result.get('url', ''))}")

    done = [r for r in results if r["status"] == "submitted"]
    if done:
        entries = []
        if log_path.exists():
            entries = json.loads(log_path.read_text())
        entries.extend({k: r[k] for k in
                        ("key", "company", "offer", "date", "status")}
                       for r in done)
        log_path.write_text(json.dumps(entries, indent=2))
    print(f"\n{len(done)} submitted, "
          f"{sum(1 for r in results if r['status'] == 'dry-run')} dry-run "
          f"ready, {sum(1 for r in results if r['status'] in ('blocked', 'manual'))} "
          f"need a human, rest skipped as not truly free.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
