# The 2-minute check

Run this before you claim any offer. One "no" can change the tag.

## 1. Proof

- [ ] I opened the company's own page, not only an aggregator post.
- [ ] The page is live today, not an old post with no date.

If only an aggregator says it exists, tag it `canada-unconfirmed` and keep
looking for the company page.

## 2. Canada

- [ ] The page says Canada, or the form accepts a Canadian postal code.
- [ ] My province or territory is not excluded. Watch for Quebec, Yukon,
      Northwest Territories, and Nunavut exclusions.

US-only means drop it. Write it in your seen list so it does not come back.

## 3. Cost

- [ ] Item: $0
- [ ] Shipping: $0, shown on the page or at checkout
- [ ] No purchase needed
- [ ] No card asked for
- [ ] No stamps or return envelope needed

If shipping is charged, tag `shipping-fee` and write the exact amount and
currency. If you pay first and claim money back, tag `rebate`. If a trial
asks for a card, tag `card-required` and check what it charges when the
trial ends.

## 4. Data

- [ ] I know what fields the form asks for.
- [ ] Phone number: needed, optional, or not asked. Note which.
- [ ] Marketing and data-sharing boxes: I unticked what I do not want.
- [ ] The form sits on the brand's domain or a known sample partner.

Heavy questions are a cost. A $0 item is not worth your phone number, birth
date, and household income unless you decide it is.

## 5. Chance and expiry

- [ ] Guaranteed while supplies last, or apply-and-maybe? Say which.
- [ ] Expiry date, supply limit, or posted date recorded.
- [ ] One per household, one per email, or another limit recorded.

## 6. Verdict

Pick one:

- **Truly free** — every cost check passed and Canada is confirmed.
- **Not truly free** — name the reason: shipping, purchase, card, stamps,
  or rebate.
- **Needs checking** — proof is missing. Do not claim yet.
- **Skip** — US-only, expired, fake-looking, or asks for facts that are not
  true for you.

Then record it, run `check_offer.py` on the record, and claim it yourself
only if you still want it.
