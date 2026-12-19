"""
Tests for the calculation engine. These don't touch Django at all, which is
the point of keeping the maths in its own package.

The hand-checked numbers come from the official sources named in
engine/sources.py (for example, UK tax on £100,000 is £27,432 and on £125,140
is £42,516).
"""
from datetime import date
from unittest import TestCase

from estimator.engine import swiss, uk
from estimator.engine.estimate import build_estimate
from estimator.engine.sources import SOURCES
from estimator.validation import parse_inputs

TEST_CASE = {
    "home_country": "Switzerland", "host_country": "United Kingdom", "home_city": "Zurich",
    "assignment_start": "2026-04-06", "assignment_years": 2,
    "base_salary_chf": 150000, "bonus_chf": 20000, "housing_monthly_gbp": 3000,
    "relocation_allowance_chf": 5000, "moving_costs_gbp": 6000, "temporary_housing_gbp": 4000,
    "fx_chf_per_gbp": 1.10,
}


class UkTaxTests(TestCase):
    def test_known_tax_amounts(self):
        self.assertEqual(uk.income_tax(12_570), 0)
        self.assertAlmostEqual(uk.income_tax(50_270), 7_540)       # top of the basic band
        self.assertAlmostEqual(uk.income_tax(100_000), 27_432)     # last pound before the taper
        self.assertAlmostEqual(uk.income_tax(125_140), 42_516)     # allowance fully gone
        self.assertAlmostEqual(uk.income_tax(150_000), 42_516 + 0.45 * (150_000 - 125_140))

    def test_allowance_taper(self):
        self.assertEqual(uk.personal_allowance(100_000), 12_570)
        self.assertEqual(uk.personal_allowance(110_000), 7_570)
        self.assertEqual(uk.personal_allowance(125_140), 0)
        self.assertEqual(uk.personal_allowance(200_000), 0)

    def test_gross_up_solves_the_fixed_point(self):
        for pay in (30_000, 90_000, 158_868.5, 152_323.5, 400_000):
            tax, trace = uk.gross_up(pay)
            self.assertAlmostEqual(tax, uk.income_tax(pay + tax), delta=0.01)
            self.assertGreater(len(trace), 1)

    def test_gross_up_is_bigger_than_a_single_multiplication(self):
        # The brief warns a single pass gives the wrong answer; make sure we're not doing one.
        pay = 158_868.5
        tax, _ = uk.gross_up(pay)
        self.assertGreater(tax, uk.income_tax(pay) * 1.5)


class SwissTests(TestCase):
    def test_social_security_on_170k(self):
        ss = swiss.employee_social_security(170_000)
        self.assertAlmostEqual(ss["ahv_iv_eo"], 9_010.00)
        self.assertAlmostEqual(ss["alv"], 1_630.20)       # capped at CHF 148,200 x 1.1%

    def test_federal_tariff_anchor_points(self):
        # Values printed in the ESTV circular's 2026 tariff.
        self.assertEqual(swiss.federal_tax(15_200), 0)
        self.assertAlmostEqual(swiss.federal_tax(33_200), 138.60)
        self.assertAlmostEqual(swiss.federal_tax(141_500), 6_140.55)
        self.assertAlmostEqual(swiss.federal_tax(794_000), 91_310.00)

    def test_zurich_simple_tax(self):
        # 100 + 144 + 320 + 485 + 672 + 917 + 1,408 + 3,060 + 3,370 + 759
        self.assertAlmostEqual(swiss.zurich_simple_tax(151_000), 11_235)

    def test_hypothetical_tax_for_the_test_case(self):
        result = swiss.hypothetical_tax_and_social_security(170_000)
        self.assertEqual(result["zurich_taxable_income"], 151_000)
        self.assertEqual(result["federal_taxable_income"], 152_600)
        self.assertAlmostEqual(result["canton_tax"], 11_235 * 0.95)
        self.assertAlmostEqual(result["city_tax"], 11_235 * 1.19)
        self.assertAlmostEqual(result["federal_tax"], 7_361.55)
        self.assertAlmostEqual(result["income_tax"], 31_404.45)

    def test_override_replaces_the_calculated_tax(self):
        result = swiss.hypothetical_tax_and_social_security(170_000, tax_override_chf=30_000)
        self.assertEqual(result["income_tax"], 30_000)
        self.assertTrue(result["used_override"])


class TestCaseEndToEnd(TestCase):
    def setUp(self):
        self.result = build_estimate(parse_inputs(TEST_CASE))

    def test_two_years_with_a_cost_table(self):
        self.assertEqual(self.result["years"], ["2026/27", "2027/28"])
        titles = [s["title"] for s in self.result["sections"]]
        self.assertEqual(len(titles), 4)
        self.assertTrue(titles[0].startswith("1.") and titles[3].startswith("4."))

    def test_removal_cap_splits_the_year_one_costs(self):
        rows = {r["key"]: r for s in self.result["sections"] for r in s["rows"]}
        self.assertEqual(rows["moving_exempt"]["amounts_gbp"], [6000.0, 0.0])
        self.assertEqual(rows["temp_exempt"]["amounts_gbp"], [2000.0, 0.0])      # £8,000 cap less £6,000 used
        self.assertEqual(rows["temp_taxable"]["amounts_gbp"], [2000.0, 0.0])
        self.assertEqual(rows["moving_exempt"]["tag"], "Not taxable in the UK")
        self.assertEqual(rows["housing"]["tag"], "Taxable benefit in kind")
        self.assertEqual(rows["relocation_cash"]["tag"], "Taxable cash")

    def test_uk_tax_is_the_gross_up_fixed_point(self):
        for year in self.result["working"]["gross_up"]:
            i, t = year["pay_before_tax"], year["uk_tax_paid_by_employer"]
            self.assertAlmostEqual(t, uk.income_tax(i + t), delta=0.02)

    def test_totals_add_up_and_multiple_is_consistent(self):
        totals = self.result["totals"]
        for index in range(2):
            expected = sum(s["subtotal_gbp"][index] for s in self.result["sections"])
            self.assertAlmostEqual(totals["employer_cost_by_year_gbp"][index], expected, places=2)
        self.assertAlmostEqual(sum(totals["employer_cost_by_year_gbp"]), totals["employer_cost_total_gbp"], places=2)
        self.assertAlmostEqual(
            totals["multiple_total"], totals["employer_cost_total_gbp"] / totals["home_pay_total_gbp"], places=2)

    def test_deductions_reduce_the_cost(self):
        deductions = self.result["sections"][3]
        self.assertTrue(all(v < 0 for v in deductions["subtotal_gbp"]))

    def test_every_row_that_needs_a_source_has_an_official_link(self):
        for section in self.result["sections"][1:]:
            for row in section["rows"]:
                self.assertTrue(row["sources"], row["label"])
                for src in row["sources"]:
                    self.assertTrue(src["url"].startswith("https://"))

    def test_social_security_decision_is_explained_and_sourced(self):
        ss = self.result["social_security"]
        self.assertEqual(ss["country"], "Switzerland")
        self.assertIn("PDA1", ss["rule"])
        self.assertTrue(ss["sources"])

    def test_one_year_assignment_has_one_year_column(self):
        result = build_estimate(parse_inputs({**TEST_CASE, "assignment_years": 1}))
        self.assertEqual(len(result["years"]), 1)
        self.assertEqual(len(result["totals"]["employer_cost_by_year_gbp"]), 1)


class SourceRegistryTests(TestCase):
    def test_all_sources_are_official_https_pages(self):
        official_hosts = ("gov.uk", "admin.ch", "zh.ch", "stadt-zuerich.ch", "ahv-iv.ch")  # ahv-iv.ch is the federal AHV/IV information centre
        for key, source in SOURCES.items():
            host = source["url"].split("/")[2]
            self.assertTrue(source["url"].startswith("https://"), key)
            self.assertTrue(host.endswith(official_hosts), f"{key} points at {host}")
