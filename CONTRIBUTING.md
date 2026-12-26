# Contributing

Thanks for helping keep this list honest. A short, checked list beats a
long, stale one.

## Add an offer

1. Open the company's own page. Aggregator posts are leads, not proof.
2. Run the check in [CHECKLIST.md](CHECKLIST.md).
3. Add a record using the fields in `data/offers.example.json`.
4. Link the company page. No affiliate links, no referral links, no
   shortened links.
5. Record the exact shipping amount, purchase need, card need, data asked
   for, expiry, and the date you checked.
6. Run the checker before you open a pull request:

```bash
python3 check_offer.py data/offers.example.json
python3 -m unittest discover -s tests -v
```

## Add a source

Add it to `sources.json` with a name, URL, type, country, and how often it
is worth checking. Say in your pull request what it produced: real claims,
dead leads, or US-only offers.

## Never commit

- Home addresses, phone numbers, or personal email addresses
- Passwords, API keys, tokens, or `.env` files
- Order confirmations or claims logs with personal details
- Screenshots that show personal details

If a key or personal detail lands in a commit, tell the maintainer at
once. Removing it from the latest file is not enough; the history has to
be cleaned and the key changed.

## Mark offers dead

Offers expire. If a company page is gone or the form is closed, update the
record: add the `may-be-closed` tag or remove it from the dated snapshot,
and say what you saw and when.
