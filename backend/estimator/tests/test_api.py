"""Tests of the HTTP layer: what the browser actually sees, including bad input."""
import json

from django.test import SimpleTestCase

from .test_engine import TEST_CASE


class EstimateApiTests(SimpleTestCase):
    def post(self, body, raw=False):
        data = body if raw else json.dumps(body)
        return self.client.post("/api/estimate/", data=data, content_type="application/json")

    def test_test_case_inputs_are_accepted_as_given(self):
        response = self.post(TEST_CASE)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body["years"]), 2)
        self.assertGreater(body["totals"]["employer_cost_total_gbp"], 0)

    def test_missing_field_gives_a_readable_message(self):
        broken = {k: v for k, v in TEST_CASE.items() if k != "base_salary_chf"}
        response = self.post(broken)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["errors"]["base_salary_chf"], "Base salary is required.")

    def test_malformed_number_gives_a_readable_message(self):
        response = self.post({**TEST_CASE, "base_salary_chf": "a lot"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("must be a number", response.json()["errors"]["base_salary_chf"])

    def test_negative_zero_and_huge_values_are_rejected(self):
        self.assertIn("cannot be negative", self.post({**TEST_CASE, "bonus_chf": -1}).json()["errors"]["bonus_chf"])
        self.assertIn("greater than zero", self.post({**TEST_CASE, "base_salary_chf": 0}).json()["errors"]["base_salary_chf"])
        self.assertIn("too large", self.post({**TEST_CASE, "base_salary_chf": 1e12}).json()["errors"]["base_salary_chf"])
        self.assertIn("finite", self.post({**TEST_CASE, "bonus_chf": "nan"}).json()["errors"]["bonus_chf"])

    def test_several_problems_are_reported_together(self):
        errors = self.post({**TEST_CASE, "bonus_chf": "x", "fx_chf_per_gbp": 0}).json()["errors"]
        self.assertIn("bonus_chf", errors)
        self.assertIn("fx_chf_per_gbp", errors)

    def test_bad_dropdown_values_and_dates(self):
        self.assertIn("home_country", self.post({**TEST_CASE, "home_country": "France"}).json()["errors"])
        self.assertIn("assignment_years", self.post({**TEST_CASE, "assignment_years": 3}).json()["errors"])
        self.assertIn("assignment_years", self.post({**TEST_CASE, "assignment_years": 1.5}).json()["errors"])
        self.assertIn("assignment_start", self.post({**TEST_CASE, "assignment_start": "6th April"}).json()["errors"])

    def test_invalid_json_and_wrong_shape_do_not_crash(self):
        response = self.post("{not json", raw=True)
        self.assertEqual(response.status_code, 400)
        self.assertIn("not valid JSON", response.json()["errors"]["_form"])
        self.assertEqual(self.post([1, 2, 3]).status_code, 400)
        self.assertEqual(self.post("null", raw=True).status_code, 400)

    def test_empty_body_lists_every_required_field(self):
        errors = self.post("", raw=True).json()["errors"]
        self.assertIn("base_salary_chf", errors)
        self.assertIn("assignment_years", errors)

    def test_get_is_not_allowed_on_the_estimate_endpoint(self):
        self.assertEqual(self.client.get("/api/estimate/").status_code, 405)


class OtherEndpointTests(SimpleTestCase):
    def test_home_page_and_defaults_load(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        defaults = self.client.get("/api/defaults/").json()
        self.assertEqual(defaults["values"]["base_salary_chf"], 150000)
        self.assertEqual(defaults["options"]["assignment_years"], [1, 2])

    def test_defaults_are_a_valid_estimate_request(self):
        defaults = self.client.get("/api/defaults/").json()["values"]
        response = self.client.post("/api/estimate/", data=json.dumps(defaults), content_type="application/json")
        self.assertEqual(response.status_code, 200)

    def test_immigration_covers_permit_visit_and_passport_with_sources(self):
        body = self.client.get("/api/immigration/?years=2&sponsor_size=medium_large&start=2026-04-06").json()
        for key in ("work_permit", "business_visit", "passport", "company_must_do", "timeline"):
            self.assertTrue(body[key].get("requirements") or body[key].get("steps"), key)
            for item in body[key].get("requirements", []) + body[key].get("steps", []):
                self.assertTrue(item["sources"], item["text"][:40])
        self.assertFalse(body["business_visit"]["needs_visa"])
        self.assertEqual(body["costs"]["total_gbp"], 819 + 2 * 1035 + 525 + 1320 + 2 * 660)

    def test_immigration_bad_parameters_give_a_clear_error(self):
        response = self.client.get("/api/immigration/?years=9&sponsor_size=huge&start=tomorrow")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["errors"]), {"years", "sponsor_size", "start"})
