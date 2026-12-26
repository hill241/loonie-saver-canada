# Strategy: how to find free stuff that is really free

Most "free" offers fail on one of four things: they are US-only, they charge
shipping, they need a purchase, or they harvest data. Finding offers is the
easy part. Filtering them is the work. This method is built for that.

## Where to look

Sweep these source types. `sources.json` holds the starting list.

1. **Canada-first aggregators** (daily). Canadian Savers, Canadian Free
   Stuff, Free.ca, SaveaLoonie. Leads only. They earn from clicks, so posts
   can be stale or stretched.
2. **Global aggregators, Canada-filtered** (twice a week). TrySpree with
   country set to Canada, DollarBreak, Freebies Lovers.
3. **Forums** (daily to twice a week). RedFlagDeals Freebies and Canadian
   freebie subreddits. Other people flag dead offers and shipping charges
   fast. That saves you the check.
4. **Company sample pages** (the proof layer). Brand free-sample, catalogue,
   sticker, seed, swatch, pet-food, and baby-club pages. Brands rarely link
   these from the home page. Search patterns below find them.
5. **Product-test panels** (weekly). Butterly, Home Tester Club, Topbox
   Circle, SampleSource, Social Nature, ChickAdvisor, BzzAgent, Tryazon.
   All apply-maybe. Check Quebec exclusions.
6. **Rebate and cashback** (weekly). Checkout 51 and mail-in rebates.
   "100% cash back" can be truly $0 in the end, but you pay first. Tag it
   `rebate`, never `truly-free`.
7. **Birthday freebies** (set up once, payoff yearly). Record the signup
   lead time and whether a purchase is needed. Some need a purchase in the
   past year. Some are walk-in free in store, which saves shipping.
8. **Library, government, and community** (weekly). Library memberships and
   passes, seed libraries, free courses, park passes, newcomer programs,
   Buy Nothing and Freecycle groups near you.
9. **Software, courses, and games** (weekly). No-card trials, free tiers,
   free course drops, weekly free games.
10. **Manufacturer coupons** (weekly). Always purchase-required. Check the
    live list; launch pages go stale.
11. **GitHub lists** (weekly). Developer swag and free-tool lists. Good for
    ideas, weak on live Canadian physical offers.
12. **Brand newsletters.** Some send a welcome coupon or sample. Use an
    email you are happy to get marketing mail on, and log each account.

Quiet places that give things away: seed and catalogue companies, fabric
and paint swatches, sticker pages, tourism boards (maps and guides by
mail), incontinence and skincare sample kits, pet-food clubs, baby
registries, and industrial safety gear samples for work addresses.

## Search patterns

Rotate a few per run. Do not run them all every day.

```text
"free sample" Canada mail
"free samples by mail" Canada
<category> "free sample" Canada        (food, pet, baby, beauty, household)
"request a free catalog" Canada
"free seed catalog" Canada
"free stickers" "Canadian address"
site:<brand>.ca "free sample"
site:.ca "free sample" OR "order a sample"
inurl:/sample-request OR inurl:/request-a-sample site:.ca
"product test" Canada apply
"birthday freebie" Canada
"mail-in rebate" Canada
"no credit card" free trial
<brand> "free swatches" Canada
<brand> sample kit Canada
"order free publications" site:canada.ca
```

## Checking pipeline

Every lead goes through these steps in order. Stop early when it fails.

1. **Company page.** Open the company's own page. Aggregator-only means
   `canada-unconfirmed`.
2. **Canada.** The form accepts a Canadian address, or the page says
   Canada. Check province and territory exclusions. US-only: drop it and
   record it as seen so it never resurfaces.
3. **Cost.** Purchase? Shipping, exact amount and currency? Stamps? Card?
   Write the figures down. "Free shipping" in a headline is not proof;
   the checkout total is.
4. **Data.** Fields asked, phone needed or optional, marketing boxes to
   untick, social login pushed. Note heavy profile questions.
5. **Expiry.** End date, supply limit, posted date. No date and an old post
   means `may-be-closed`.
6. **Chance.** Guaranteed while supplies last, or apply-maybe. Say it
   plainly.
7. **Verdict.** Tag it, record it, then claim it yourself if it passes.

## Traps

- **Pay-shipping dropship.** "Free ring, just pay $9.95 shipping." The
  shipping is the profit and the item is worth less than the shipping.
  Rule: shipping over $0 is never shown as a freebie.
- **Survey funnel.** "Claim your $100 gift card" leads to a quiz, then to
  paid deals, casino deposits, or credit checks. Skip the whole chain.
- **Form on a random domain.** A free supplement or CBD sample on a form
  builder or an unknown subdomain, asking for phone, address, and birth
  date, is a lead list. Real brands host forms on their own domain or a
  known partner such as Sampler or SoPost.
- **Hidden subscription.** A card-up-front trial that charges when it ends.
  Tag `card-required`, record the charge and the cancel step, or skip it.
- **Data harvest.** A high-value gift card or gadget for typing an address,
  with no identity check, is collecting names and postal codes.
- **Affiliate lead-gen dressed as a sample.** If every button leads to
  another offer wall, there is no sample.

## Ranking what to claim first

Score each checked offer in your head:

- Start with truly free and guaranteed. Those go first.
- Apply-maybe panels are worth joining once, then they send offers to you.
- Shipping-fee offers only make sense when the item is worth well over the
  shipping and you would buy it anyway.
- Card-required trials go last, and only with a cancel reminder set.
- Drop anything that asks for facts that are not true for you.

## Removing repeats

The same offer shows up under different URLs, tracking links, and retitled
aggregator posts. `hunt.py` keys each offer by registrable domain plus a
cleaned title: lowercase, punctuation and stopwords removed, year removed.
Keep the first-seen date, the last-checked date, and every source URL that
carried it.

## Cadence

- **Daily:** Canada aggregators and RedFlagDeals Freebies. New offers only.
- **Twice a week:** global aggregators, forums, company-page searches.
- **Weekly:** panels, birthday and library programs, GitHub lists.
  Re-check kept offers and expire dead ones.
- **Monthly:** review the sources. Which ones produced real claims? Drop
  sources that only produce dead or US-only leads.

## Record keeping

One record per offer, using the fields in `data/offers.example.json`.
Keep your claims log private and out of git. It can hold your address,
phone number, and confirmation numbers.

## Rules for this repo

- No personal details, keys, or passwords in the repo. Ever.
- No affiliate links in offer records. Link the company page.
- No auto-claiming, form filling, captcha solving, or account creation.
  This repo finds and checks. People claim.
- Respect site terms and rate limits. A daily check is plenty.
- Date every snapshot. An undated freebie list rots fast.
