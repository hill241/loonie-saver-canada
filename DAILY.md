# Daily hunt: the whole internet, every day

This is not a fixed list of websites. The 14 sources in `sources.json`
are starting points. Every day, search past them: aggregators, forums,
company sample pages, panels, rebates, birthday programs, library and
government programs, software, and any company giving something away in
Canada.

A static list rots. The daily run keeps `data/offers.json` alive: new
offers in, dead offers out, every record rechecked and retagged.

## Every day, core sweep

1. Run the daily sources:

   ```bash
   python3 hunt.py --cadence daily
   ```

2. Check the forums for new posts and dead-offer flags.
3. Run today's category searches from `queries.json`. Use a search
   engine, not only the source list. Open company pages, not only
   aggregator posts.
4. For each new lead, run [CHECKLIST.md](CHECKLIST.md): company page,
   Canada, exact cost, data asked, expiry, guaranteed or apply-maybe.
5. Add or update the record, then merge it into the rolling list:

   ```bash
   python3 update_offers.py new-offers.json
   ```

   This removes repeats, drops expired offers, retags every record
   with the checker, and rewrites `OFFERS.md`, the human-readable list.
6. Claim truly free offers yourself on the company page, if you want
   them. Keep your claims log private and out of git.
7. Anything with a charge, shipping fee, or card request stays out of
   truly free. Record the exact amount. Decide with open eyes.

## Category rotation

Core sweep daily, plus one deep category per day. In one week, every
category gets a deep pass, and no category waits longer than that.

| Day | Deep category |
| --- | --- |
| Monday | Food, drink, household, cleaning |
| Tuesday | Beauty, skincare, health, personal care |
| Wednesday | Pet, baby, kids, family |
| Thursday | Seeds, garden, home, paint, swatches, catalogues |
| Friday | Stickers, swag, samples by mail, tourism, work gear |
| Saturday | Product-test panels, rebates, birthday freebies |
| Sunday | Library, government, community, software, courses, games. Plus recheck kept offers and expire dead ones. |

Search patterns for each category live in `queries.json`. Add patterns
that produced real claims. Drop patterns that only produce dead or
US-only leads.

## What counts

Anything free to grab in Canada, in any category:

- Samples, sample kits, swatches, stickers, catalogues, seed packets
- Product tests and sample boxes
- Free items, free admission, free courses, free software and games
- Birthday freebies, library and government programs
- Rebates and 100% cash back, tagged as rebate, never truly free
- Shipping-fee offers, tagged with the exact amount, kept separate

## Daily report shape

Keep it short and honest:

```text
New today: <count> leads, <count> checked
Truly free: <names and links>
Needs checking: <names, missing proof named>
Not truly free: <names, reason and exact charge>
Claimed: <names, confirmation kept private>
Expired or dead, removed: <count>
Best of all: <one pick and why>
```

No new offers is a valid result. Say so in one line. Never pad the
list with stale or US-only offers to look busy.

## GitHub updates

Commit the daily change to `data/offers.json` and `OFFERS.md` with a
dated message, for example `Daily hunt 2026-12-26: 3 new, 1 expired`.
Never commit a claims log, seen list, address, phone number, or key.
