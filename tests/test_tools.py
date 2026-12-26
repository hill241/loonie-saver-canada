import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from check_offer import evaluate, parse_shipping
from hunt import dedupe_key, extract_offers, hunt, normalize_title
from update_offers import merge, render_markdown


class TestHunt(unittest.TestCase):
    def test_normalize_title_drops_stopwords_and_year(self):
        self.assertEqual(
            normalize_title("Free Seed Catalogue Canada 2027"),
            "seed catalogue",
        )

    def test_dedupe_collapses_tracking_urls(self):
        first = dedupe_key(
            "https://www.example.com/free-seeds?utm_source=a",
            "Free seed catalogue",
        )
        second = dedupe_key(
            "https://example.com/other-page",
            "Seed catalogue free in Canada",
        )
        self.assertEqual(first, second)

    def test_extract_offers_keeps_free_links_only(self):
        html = """
        <a href="/free-seeds">Free seed catalogue by mail</a>
        <a href="/about">About our company history</a>
        <a href="https://example.com/free-stickers">Free stickers</a>
        """
        offers = extract_offers(html, "https://example.com/")
        titles = [title for title, _ in offers.values()]
        self.assertIn("Free seed catalogue by mail", titles)
        self.assertNotIn("About our company history", titles)

    def test_hunt_reports_new_then_seen(self):
        sources = [{"name": "Test", "url": "https://example.com/"}]
        html = '<a href="/free-seeds">Free seed catalogue by mail</a>'

        def fake_fetch(url, timeout=30):
            return html

        new, seen = hunt(sources, {}, fetcher=fake_fetch, delay=0, robot_checker=None)
        self.assertEqual(len(new), 1)
        again, _ = hunt(sources, seen, fetcher=fake_fetch, delay=0, robot_checker=None)
        self.assertEqual(again, [])

    def test_hunt_survives_a_dead_source(self):
        sources = [{"name": "Dead", "url": "https://example.com/"}]

        def broken_fetch(url, timeout=30):
            raise OSError("no route")

        new, _ = hunt(sources, {}, fetcher=broken_fetch, delay=0, robot_checker=None)
        self.assertEqual(new, [])


class TestCheckOffer(unittest.TestCase):
    def base_offer(self, **changes):
        offer = {
            "name": "Seed catalogue",
            "canada_eligible": True,
            "verified_on_company_page": True,
            "shipping_cost": 0,
            "purchase_required": False,
            "card_required": False,
            "expiry": "2099-12-31",
            "tags": ["truly-free", "canada-confirmed"],
        }
        offer.update(changes)
        return offer

    def test_truly_free_passes(self):
        verdict, reasons, warnings = evaluate(self.base_offer())
        self.assertEqual(verdict, "TRULY FREE")
        self.assertEqual(reasons, [])
        self.assertEqual(warnings, [])

    def test_shipping_fee_is_not_truly_free(self):
        verdict, reasons, _ = evaluate(
            self.base_offer(shipping_cost=4.99, tags=["shipping-fee"])
        )
        self.assertEqual(verdict, "NOT TRULY FREE")
        self.assertTrue(any("shipping" in reason for reason in reasons))

    def test_card_is_not_truly_free(self):
        verdict, _, _ = evaluate(self.base_offer(card_required=True))
        self.assertEqual(verdict, "NOT TRULY FREE")

    def test_unverified_needs_checking(self):
        verdict, _, warnings = evaluate(
            self.base_offer(verified_on_company_page=False)
        )
        self.assertEqual(verdict, "NEEDS CHECKING")
        self.assertTrue(warnings)

    def test_expired_is_not_truly_free(self):
        verdict, reasons, _ = evaluate(
            self.base_offer(expiry="2020-01-01"), today=date(2026, 12, 25)
        )
        self.assertEqual(verdict, "NOT TRULY FREE")
        self.assertTrue(any("expired" in reason for reason in reasons))

    def test_parse_shipping(self):
        self.assertEqual(parse_shipping(0), 0.0)
        self.assertEqual(parse_shipping("$0 stated as free"), 0.0)
        self.assertEqual(parse_shipping("$4.99 CAD"), 4.99)
        self.assertIsNone(parse_shipping("unknown"))
        self.assertIsNone(parse_shipping(None))

    def test_sase_stickers_are_not_truly_free(self):
        verdict, reasons, _ = evaluate(
            self.base_offer(tags=["postage-required"])
        )
        self.assertEqual(verdict, "NOT TRULY FREE")
        self.assertTrue(any("stamps" in r for r in reasons))

    def test_shipping_unknown_needs_checking_and_names_field(self):
        verdict, _, warnings = evaluate(
            self.base_offer(shipping_cost="unknown")
        )
        self.assertEqual(verdict, "NEEDS CHECKING")
        self.assertTrue(any("shipping_cost" in w for w in warnings))

    def test_us_only_is_not_truly_free(self):
        verdict, reasons, _ = evaluate(
            self.base_offer(canada_eligible="false - US only")
        )
        self.assertEqual(verdict, "NOT TRULY FREE")
        self.assertTrue(any("Canada" in r for r in reasons))

    def test_apply_maybe_is_not_truly_free(self):
        verdict, _, _ = evaluate(
            self.base_offer(tags=["truly-free", "apply-maybe"])
        )
        self.assertEqual(verdict, "NOT TRULY FREE")

    def test_lookalike_domain_needs_checking(self):
        verdict, _, warnings = evaluate(self.base_offer(
            url="https://example-freebies.example.net/claim",
            company_domain="example.com",
        ))
        self.assertEqual(verdict, "NEEDS CHECKING")
        self.assertTrue(any("lookalike" in w for w in warnings))

    def test_robots_disallow_skips_source(self):
        sources = [{"name": "Blocked", "url": "https://example.com/"}]
        new, _ = hunt(
            sources, {}, fetcher=lambda url, timeout=30: "<a></a>",
            delay=0, robot_checker=lambda url: False,
        )
        self.assertEqual(new, [])

    def test_shipping_099_is_not_zero(self):
        self.assertEqual(parse_shipping("$0.99"), 0.99)
        verdict, _, _ = evaluate(self.base_offer(shipping_cost="$0.99"))
        self.assertEqual(verdict, "NOT TRULY FREE")

    def test_free_shipping_over_50_is_not_zero(self):
        self.assertIsNone(parse_shipping("free shipping over $50"))
        verdict, _, warnings = evaluate(
            self.base_offer(shipping_cost="free shipping over $50")
        )
        self.assertEqual(verdict, "NEEDS CHECKING")

    def test_missing_card_field_needs_checking(self):
        offer = self.base_offer()
        del offer["card_required"]
        verdict, _, warnings = evaluate(offer)
        self.assertEqual(verdict, "NEEDS CHECKING")
        self.assertTrue(any("card_required" in w for w in warnings))

    def test_canada_dict_format_is_read(self):
        verdict, _, _ = evaluate(self.base_offer(
            canada_eligible={"status": True, "evidence": "Canada page"}
        ))
        self.assertEqual(verdict, "TRULY FREE")

    def test_single_quoted_links_and_co_uk_dedupe(self):
        html = "<a href='/free-seeds'>Free seed catalogue by mail</a>"
        self.assertEqual(len(extract_offers(html, "https://example.com/")), 1)
        key = dedupe_key("https://shop.example.co.uk/free", "Free seeds")
        self.assertTrue(key.startswith("example.co.uk|"))

    def test_zero_with_later_condition_is_unknown(self):
        self.assertIsNone(parse_shipping("$0 - plus shipping"))
        self.assertEqual(parse_shipping("$0 - in-store pickup"), 0.0)
class TestUpdateOffers(unittest.TestCase):
    def offer(self, name, **changes):
        record = {
            "name": name, "url": f"https://example.com/{name}",
            "canada_eligible": True, "verified_on_company_page": True,
            "shipping_cost": 0, "purchase_required": False,
            "card_required": False, "expiry": "2099-12-31", "tags": [],
        }
        record.update(changes)
        return record

    def test_merge_adds_updates_expires_and_retags(self):
        from datetime import date
        existing = [self.offer("old", expiry="2020-01-01"),
                    self.offer("seeds")]
        new = [self.offer("seeds"), self.offer("swatches", shipping_cost=4.99)]
        kept, stats = merge(existing, new, today=date(2026, 12, 25))
        self.assertEqual(stats, {"added": 1, "updated": 1,
                                 "expired": 1, "total": 2})
        by_name = {o["name"]: o for o in kept}
        self.assertIn("truly-free", by_name["seeds"]["tags"])
        self.assertNotIn("truly-free", by_name["swatches"]["tags"])
        self.assertIn("lead", by_name["swatches"]["tags"])

    def test_render_markdown_groups_by_verdict(self):
        from datetime import date
        kept, _ = merge([], [self.offer("seeds")], today=date(2026, 12, 25))
        text = render_markdown(kept, today=date(2026, 12, 25))
        self.assertIn("## Truly Free (1)", text)
        self.assertIn("[seeds](https://example.com/seeds)", text)

class TestAiWrappers(unittest.TestCase):
    def test_every_wrapper_carries_the_core_rule(self):
        root = Path(__file__).parent.parent
        wrappers = [
            "AI-INSTRUCTIONS.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md",
            "PROMPT.md", ".github/muse-instructions.md",
            ".cursor/rules/loonie-saver-canada.mdc",
            "prompts/chatgpt.md", "prompts/claude.md",
            "prompts/gemini.md", "prompts/meta-ai.md",
            "prompts/any-ai.md",
        ]
        for name in wrappers:
            text = (root / name).read_text()
            self.assertIn("Truly free means", text, name)
            self.assertIn("whole", text, name)
            self.assertIn("Canada", text, name)

class TestAutoClaim(unittest.TestCase):
    def setUp(self):
        import auto_claim
        self.ac = auto_claim
        self.profile = {"first_name": "Test", "last_name": "User",
                        "email": "test-email-placeholder", "city": "Exampletown",
                        "province": "ON", "postal_code": "EXAMPLE-POSTAL",
                        "address1": "1 Example St", "country": "Canada"}

    def form(self, html):
        parser = self.ac.FormParser(); parser.feed(html)
        return parser.forms[0]

    def test_simple_zero_form_plans(self):
        form = self.form('<form method="post" action="/claim">'
            '<input name="first_name" required><input name="email" required>'
            '<input name="city" required></form>')
        payload, problems = self.ac.plan_form(form, self.profile)
        self.assertEqual(problems, [])
        self.assertEqual(payload["email"], "test-email-placeholder")

    def test_card_field_blocks(self):
        form = self.form('<form><input name="email" required>'
            '<input name="card_number" required></form>')
        _, problems = self.ac.plan_form(form, self.profile)
        self.assertTrue(any("blocked" in p for p in problems))

    def test_password_and_captcha_block(self):
        form = self.form('<form><input name="password" type="password"></form>')
        _, problems = self.ac.plan_form(form, self.profile, "recaptcha here")
        self.assertGreaterEqual(len(problems), 2)

    def test_unmapped_required_blocks_no_invention(self):
        form = self.form('<form><input name="baby_due_date" required></form>')
        _, problems = self.ac.plan_form(form, self.profile)
        self.assertTrue(problems)

    def test_charge_regex(self):
        self.assertTrue(self.ac.CHARGE.search("Shipping: $4.99"))
        self.assertFalse(self.ac.CHARGE.search("Total: $0.00"))

    def test_not_truly_free_never_claimed(self):
        offer = {"company": "X", "url": "https://example.com",
                 "shipping": "$5", "canada": True}
        result = self.ac.claim_one(offer, self.profile, execute=True)
        self.assertEqual(result["status"], "skipped")

    def test_lookalike_fields_never_invented(self):
        for name in ("baby_name", "pet_name", "spouse_name",
                     "child_first_name", "employer_name"):
            self.assertIsNone(self.ac.profile_value(self.profile, name), name)
        # mailing_address is a street address, never the email
        self.assertEqual(
            self.ac.profile_value(self.profile, "mailing_address"),
            self.profile["address1"])
        form = self.form('<form><input name="baby_name" required></form>')
        _, problems = self.ac.plan_form(form, self.profile)
        self.assertTrue(problems)

    def test_optional_fields_not_filled(self):
        form = self.form('<form method="post"><input name="email" required>'
            '<input name="phone"><input name="company"></form>')
        payload, problems = self.ac.plan_form(form, self.profile)
        self.assertEqual(problems, [])
        self.assertEqual(sorted(payload), ["email"])

    def test_charge_without_dollar_sign(self):
        self.assertTrue(self.ac.CHARGE.search("Shipping: 4.99 CAD"))
        self.assertFalse(self.ac.CHARGE.search("Shipping: 0.00 CAD"))

    def test_select_option_must_match(self):
        form = self.form('<form method="post"><select name="province" required>'
            '<option value="MB">Province A</option>'
            '<option value="ON">Province B</option></select></form>')
        payload, problems = self.ac.plan_form(form, self.profile)
        self.assertEqual(problems, [])
        self.assertEqual(payload["province"], "ON")
        bad = dict(self.profile, province="XX")
        _, problems = self.ac.plan_form(form, bad)
        self.assertTrue(problems)


if __name__ == "__main__":
    unittest.main()
