#!/usr/bin/env python3
"""Find new free-offer links from a list of source pages.

Reads sources.json, fetches each source page, pulls out links whose title
contains "free", removes repeats, and prints only offers not seen before.
Seen offers are stored in data/seen.json so the next run shows only new
ones.

This tool only reads public pages. It does not fill forms, create
accounts, solve captchas, or claim offers. Check each lead on the
company's own page before claiming it (see CHECKLIST.md).

Standard library only. No API key needed.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).parent
USER_AGENT = {"User-Agent": "loonie-saver-canada/1.0 (personal freebie check)"}
STOPWORDS = {
    "free", "the", "a", "an", "in", "of", "for", "to", "and",
    "canada", "canadian", "2025", "2026", "2027",
}


def robots_allow(url, timeout=10):
    """True when the site's robots.txt allows reading this page.

    No robots.txt (404) means allowed, the web standard. Any other
    failure means skip the source: fail closed, not open. Never use
    this tool on pages behind a login.
    """
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    parser = urllib.robotparser.RobotFileParser()
    try:
        request = urllib.request.Request(robots_url, headers=USER_AGENT)
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = response.read(500_000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as error:
        return error.code == 404
    except Exception:
        return False
    parser.parse(text.splitlines())
    return parser.can_fetch("loonie-saver-canada", url)


def fetch(url, timeout=30):
    """Return the page text for a URL."""
    request = urllib.request.Request(url, headers=USER_AGENT)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(2_000_000).decode("utf-8", "ignore")


def normalize_title(title):
    """Lowercase a title and drop punctuation, stopwords, and years."""
    words = re.findall(r"[a-z0-9]+", title.lower())
    return " ".join(word for word in words if word not in STOPWORDS)


def dedupe_key(url, title):
    """Key an offer by registrable domain plus cleaned title.

    The same offer under a different URL, a tracking link, or a retitled
    aggregator post collapses to one record.
    """
    host = urlparse(url).netloc.lower().removeprefix("www.")
    parts = host.split(".")
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in {
        "co", "com", "org", "net", "ac", "gov", "edu",
    }:
        domain = ".".join(parts[-3:])  # example.co.uk, not co.uk
    else:
        domain = ".".join(parts[-2:]) if len(parts) > 1 else host
    return f"{domain}|{normalize_title(title)}"


def extract_offers(html, base_url):
    """Pull (title, link) pairs for links with 'free' in the title."""
    found = {}
    for href, text in re.findall(
        r'''<a[^>]+href=["']([^"']+)["'][^>]*>(.*?)</a>''', html, re.S | re.I
    ):
        title = re.sub(r"<[^>]+>", " ", text)
        title = re.sub(r"\s+", " ", title).strip()
        if len(title) < 12 or "free" not in title.lower():
            continue
        link = urljoin(base_url, href)
        if link.startswith("http"):
            found[dedupe_key(link, title)] = (title, link)
    return found


def hunt(sources, seen, timeout=30, fetcher=fetch, delay=2.0,
         robot_checker=robots_allow):
    """Check each source and return (new_offers, updated_seen).

    new_offers is a list of (source_name, title, link). seen is updated
    in place and also returned.
    """
    new = []
    for index, source in enumerate(sources):
        if index and delay:
            time.sleep(delay)  # human pace; one page per source
        if robot_checker is not None and not robot_checker(source["url"]):
            print(f"SKIP {source['name']}: robots.txt disallows it",
                  file=sys.stderr)
            continue
        try:
            html = fetcher(source["url"], timeout=timeout)
        except Exception as error:  # one dead source must not stop the run
            print(f"SKIP {source['name']}: {error}", file=sys.stderr)
            continue
        for key, (title, link) in extract_offers(html, source["url"]).items():
            if key in seen:
                urls = seen[key].setdefault("source_urls", [])
                if link not in urls:
                    urls.append(link)
                continue
            seen[key] = {
                "name": title,
                "title": title,
                "url": link,
                "source": source["name"],
                "source_urls": [link],
                "tags": ["lead"],
                "canada_eligible": None,
                "verified_on_company_page": False,
                "shipping_cost": None,
                "purchase_required": None,
                "card_required": None,
                "expiry": "unknown",
            }
            new.append((source["name"], title, link))
    return new, seen


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Print new free-offer links from sources.json."
    )
    parser.add_argument(
        "--sources", default=str(ROOT / "sources.json"),
        help="path to the sources file (default: sources.json)",
    )
    parser.add_argument(
        "--seen", default=str(ROOT / "data" / "seen.json"),
        help="path to the seen-offers file (default: data/seen.json)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="print new offers without saving the seen list",
    )
    parser.add_argument(
        "--json", action="store_true",
        help="print new offers as JSON instead of text",
    )
    parser.add_argument(
        "--cadence", default="all",
        choices=["all", "daily", "twice-weekly", "weekly"],
        help="only check sources on this cadence (default: all)",
    )
    parser.add_argument(
        "--delay", type=float, default=2.0,
        help="seconds to wait between sources (default: 2)",
    )
    parser.add_argument(
        "--timeout", type=int, default=30,
        help="seconds to wait for each source page (default: 30)",
    )
    args = parser.parse_args(argv)

    sources = json.loads(Path(args.sources).read_text())
    if args.cadence != "all":
        sources = [s for s in sources if s.get("cadence") == args.cadence]
    seen_path = Path(args.seen)
    seen = json.loads(seen_path.read_text()) if seen_path.exists() else {}

    new, seen = hunt(sources, seen, timeout=args.timeout,
                     delay=args.delay)

    if not args.dry_run:
        seen_path.parent.mkdir(parents=True, exist_ok=True)
        seen_path.write_text(json.dumps(seen, indent=2) + "\n")

    if args.json:
        print(json.dumps(
            [{"source": name, "title": title, "url": link}
             for name, title, link in new],
            indent=2,
        ))
    elif not new:
        print("No new offers.")
    else:
        for name, title, link in new:
            print(f"[{name}] {title}\n  {link}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
