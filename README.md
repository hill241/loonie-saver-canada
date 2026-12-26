# Loonie Saver Canada

Find free samples, stickers, catalogues, seed packets, swatches, product
tests, and other free things in Canada. Check each offer before you claim
it. Keep truly free offers apart from offers that charge shipping, need a
purchase, or ask for a card.

No account is needed to use this repo. No API key is needed. The code uses
only the Python standard library.

## The one rule

"Free" is a claim to check, not a label to trust.

An offer counts as **truly free** only when all of these are true:

- The company page says Canada is eligible, or the form accepts a Canadian
  address.
- The item costs $0.
- Shipping costs $0.
- No purchase is needed.
- No credit card is asked for.
- No stamps or return envelope are needed.

Anything else gets its own tag. It is never mixed in with truly free.

## Tags

| Tag | Meaning |
| --- | --- |
| `truly-free` | $0 item, $0 shipping, no purchase, no card, Canada confirmed |
| `shipping-fee` | Item is free, shipping is charged. Record the exact amount. |
| `postage-required` | You send stamps or a return envelope. |
| `purchase-required` | Free only with a buy, a BOGO, or a birthday purchase. |
| `apply-maybe` | Product test or sample draw. Not everyone is picked. |
| `no-card-trial` | Trial with no card asked for. |
| `card-required` | Trial or offer that asks for a card. Rank it last. |
| `rebate` | You pay first and claim money back. Record amount and deadline. |
| `data-flag` | Phone needed, social login pushed, or heavy profile questions. |

Add flags when they fit: `canada-confirmed`, `canada-unconfirmed`,
`expiry:<date>`, `may-be-closed`, `blocked:<reason>`.

## Auto-order $0 offers (your info, your machine)

The repo ships no one's information. Whoever installs it adds
their own:

```bash
cp profile.example.json profile.json   # fill in YOUR details
python3 auto_claim.py                  # dry-run plan, submits nothing
```

Set `"auto_claim": true` in your `profile.json`, then
`python3 auto_claim.py --execute` submits claims by itself, but
only when every guard passes: checker verdict TRULY FREE, Canada
confirmed, item $0, shipping $0, no purchase, no card. Any charge,
card or password field, captcha, login wall, JavaScript checkout,
or required field your profile cannot answer stops that claim and
hands it back to you with the reason and link. It never invents
facts, never enters payment details, claims each offer once, and
logs claims locally in `claims-log.json`. `profile.json` and
`claims-log.json` are gitignored and never leave your machine.

## Use with any AI

This repo is not tied to one AI. One set of rules,
[AI-INSTRUCTIONS.md](AI-INSTRUCTIONS.md), with a ready wrapper for
each platform. Every wrapper carries the full rules, so it works
even when the AI cannot read the repo.

| AI | Use this |
| --- | --- |
| Any chatbot | Paste [PROMPT.md](PROMPT.md) as the first message |
| ChatGPT | [prompts/chatgpt.md](prompts/chatgpt.md) in a Custom GPT or Project |
| Claude | [CLAUDE.md](CLAUDE.md), or [prompts/claude.md](prompts/claude.md) in a Project |
| Gemini | [GEMINI.md](GEMINI.md), or [prompts/gemini.md](prompts/gemini.md) in a Gem |
| Meta AI | [prompts/meta-ai.md](prompts/meta-ai.md) as the first message |
| Muse | [.github/muse-instructions.md](.github/muse-instructions.md) |
| Cursor | [.cursor/rules/loonie-saver-canada.mdc](.cursor/rules/loonie-saver-canada.mdc) |
| Codex and other coding agents | [AGENTS.md](AGENTS.md) |
| Grok, DeepSeek, Mistral, local models | [prompts/any-ai.md](prompts/any-ai.md) |

Then ask: "Run today's free-stuff hunt for Canada." With web search,
the AI hunts live. Without it, the same file still works as a
checking method for offers you paste in.

## Quick start

You need Python 3.10 or newer. There is nothing to install.
On Windows, use `py` instead of `python3` in every command below.
On Mac and Linux, `python3` is right.

First run: preview, saving nothing. `hunt.py` checks each source's
robots.txt, waits 2 seconds between sources, reads public pages only,
and never logs in or claims anything.

```bash
python3 hunt.py --dry-run
```

Daily sources only: `python3 hunt.py --cadence daily --dry-run`.

When the preview looks right, run it for real. New offers print like
this, and the seen list saves so the next run shows only newer ones:

```bash
python3 hunt.py
```

```text
[Canadian Free Stuff] Free seed catalogue by mail
  https://example.com/free-seeds
```

Check one offer, or a list of offers, against the rules:

```bash
python3 check_offer.py data/offers.example.json
```

Expected output for the examples:

```text
TRULY FREE: Example seed catalogue
NOT TRULY FREE: Example fabric swatches
  - shipping is charged
  - shipping costs 4.99
  ? missing: expiry
NOT TRULY FREE: Example product test
  - apply-maybe: not everyone is picked
  ? missing: expiry
  ? data-flag: check what personal data it asks for

1 truly free, 2 not truly free, 0 need checking, out of 3 offers.
Confirm the total on the company page before claiming.
```

Shipping, a card, a purchase, stamps, apply-and-maybe, and US-only can
never come back as truly free. Missing proof comes back as
`NEEDS CHECKING` and names the missing field. Unknown shipping is not
$0.

Answer a few questions and get a verdict for an offer you just found:

```bash
python3 check_offer.py --interactive
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## How to use it, step by step

1. Run `hunt.py`. It reads each source page, pulls out links with "free" in
   the title, removes repeats, and prints only offers you have not seen.
2. Open the company's own page for each new lead. An aggregator post is a
   lead, not proof.
3. Run the 2-minute check in [CHECKLIST.md](CHECKLIST.md).
4. Record the offer using the fields in `data/offers.example.json`.
5. Run `check_offer.py` on your record. Fix any missing proof.
6. Claim it yourself on the company page if it passes and you want it.
7. Write down what happened: claimed, blocked, expired, or not worth it.
   Keep that log private. It can hold your address and order details.

This repo does not claim offers for you. It does not fill forms, solve
captchas, create accounts, or enter payment details. You stay in control of
your own name, address, email, and phone number.

## What is in here

- `hunt.py` — finds new offer links and removes repeats.
- `check_offer.py` — checks an offer record against the rules.
- `update_offers.py` — merges new offers into the rolling list,
  expires dead ones, retags all, and rewrites `OFFERS.md`.
- `DAILY.md` — the daily whole-internet hunt, category rotation,
  and report shape. Start here for daily use.
- `queries.json` — search patterns for each category.
- `OFFERS.md` — the live human-readable list, updated daily.
- `data/offers.json` — the live rolling records behind `OFFERS.md`.
- `sources.json` — source pages to sweep, with how often to check each one.
- `STRATEGY.md` — where to look, search patterns, traps, and the full
  checking method.
- `CHECKLIST.md` — the short check to run before any claim.
- `data/offers.example.json` — example records you can copy.
- `data/offers-2026-12-25.json` — the first dated snapshot, kept as
  an archive. The live list is `data/offers.json` plus `OFFERS.md`,
  updated by the daily hunt in `DAILY.md`.
- `CONTRIBUTING.md` — how to add an offer or a source.
- `tests/` — tests for the two tools.

## Stay safe

- Stop if a checkout shows any charge you did not agree to.
- Stop if a form asks for a card for a "free" item.
- Be careful with forms on a random domain that is not the brand and not a
  known sample partner. A free gift card for typing an address is a data
  harvest, not a freebie.
- Do not invent facts to pass a form. If it needs a baby due date, a pet, or
  a health answer that is not true for you, skip it.
- Use an email address you are happy to get marketing mail on.
- Read what data a form asks for. Phone, birth date, income, and household
  details are a cost, even when the item is $0.
- Respect each site's terms and rate limits. Check pages at a human pace.

## Privacy

Never commit personal details to a public repo. That means no home address,
phone number, email password, API key, order confirmation, or claims log
with your details in it. The `.gitignore` file blocks the common ones, but
check `git status` before every push.

Upload only this clean folder. Never upload a working folder that holds
your claims list, seen list, notes, or screenshots.

## Licence

MIT. See [LICENSE](LICENSE).
