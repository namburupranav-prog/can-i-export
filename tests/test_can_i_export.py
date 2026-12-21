"""Tests run against the shipped data files, so they also check the data is coherent."""
import datetime as dt
import unittest

from can_i_export import core, countries


def check_ids(result):
    return {c["id"] for c in result.checks}


class Codes(unittest.TestCase):
    def test_spaces_and_dots(self):
        self.assertEqual(core.normalise_code("1006 30 20"), "10063020")
        self.assertEqual(core.normalise_code("1006.30.20"), "10063020")
        self.assertEqual(core.normalise_code("07132010"), "07132010")

    def test_rejects_junk(self):
        with self.assertRaises(ValueError):
            core.normalise_code("rice")
        with self.assertRaises(ValueError):
            core.normalise_code("100")          # too short to be a heading
        with self.assertRaises(ValueError):
            core.normalise_code("100630201234")  # longer than ITC(HS) allows

    def test_prefix_match(self):
        result = core.build("1006302010", "DE")
        self.assertEqual(result.match_kind, "prefix")
        self.assertEqual(result.matched_code, "10063020")


class Destinations(unittest.TestCase):
    def test_codes_and_names(self):
        self.assertEqual(countries.resolve("de"), "DE")
        self.assertEqual(countries.resolve("Germany"), "DE")
        self.assertEqual(countries.resolve("usa"), "US")
        self.assertEqual(countries.resolve("UAE"), "AE")

    def test_unknown_destination(self):
        with self.assertRaises(ValueError):
            countries.resolve("Atlantis")

    def test_eu_group(self):
        self.assertIn("EU", countries.groups_for("DE"))
        self.assertNotIn("EU", countries.groups_for("GB"))


class Rice(unittest.TestCase):
    def test_basmati_to_germany_needs_eic_certificate(self):
        r = core.build("10063020", "DE")
        self.assertEqual(r.policy, "Free")
        self.assertEqual(r.verdict_key, "free_conditions")
        self.assertIn("rice-inspection-eu", check_ids(r))
        self.assertEqual(r.checks[0]["source"], "dgft-47-2026-27")

    def test_uk_is_inside_the_inspection_set(self):
        self.assertIn("rice-inspection-eu", check_ids(core.build("10063020", "GB")))

    def test_uae_is_outside_the_inspection_set(self):
        self.assertNotIn("rice-inspection-eu", check_ids(core.build("10063020", "AE")))

    def test_non_basmati_rules_are_conditional_not_required(self):
        r = core.build("10063090", "AE")
        row = [c for c in r.checks if c["id"] == "rice-qci-nonbasmati"][0]
        self.assertEqual(row["finding"], "conditional")

    def test_basmati_carries_the_definition_note(self):
        self.assertIn("rice-basmati-definition", check_ids(core.build("10063020", "DE")))


class Pulses(unittest.TestCase):
    def test_kabuli_chana_is_free_but_needs_an_edi_port(self):
        r = core.build("07132010", "US")
        self.assertEqual(r.policy, "Free")
        self.assertIn("pulses-edi-port", check_ids(r))
        self.assertIn("pulses-organic", check_ids(r))

    def test_the_rcmc_question_is_left_open(self):
        r = core.build("07132010", "US")
        self.assertIn("pulses-rcmc", check_ids(r))
        self.assertIn("not in APEDA", " ".join(c["statement"] for c in r.checks))


class NonAgro(unittest.TestCase):
    def test_valves_are_free_and_not_scomet(self):
        r = core.build("8481 80 30", "AE")
        self.assertEqual(r.policy, "Free")
        self.assertIn("scomet-8481", check_ids(r))
        self.assertEqual(r.verdict_key, "free")

    def test_wrapped_row_is_flagged(self):
        self.assertTrue(core.build("8481 80 30", "AE").warnings)


class Verdicts(unittest.TestCase):
    def test_prohibited_code(self):
        r = core.build("43011000", "DE")  # raw furskins of mink
        self.assertEqual(r.policy, "Prohibited")
        self.assertEqual(r.verdict_key, "prohibited")

    def test_unknown_code(self):
        r = core.build("99999999", "DE")
        self.assertEqual(r.verdict_key, "unknown")
        self.assertIsNone(r.row)

    def test_wheat_flour_amendment_is_applied(self):
        r = core.build("11010000", "AE")
        self.assertEqual(r.policy, "Free")
        self.assertEqual([a["notification"] for a in r.amendments], ["34/2026-27"])


class MinimumExportPrice(unittest.TestCase):
    def test_honey_mep_is_required_today(self):
        r = core.build("04090000", "GB", today=dt.date(2026, 12, 21))
        row = [c for c in r.checks if c["id"] == "honey-mep"][0]
        self.assertEqual(row["finding"], "required")
        self.assertEqual(row["expires"], "2026-12-31")

    def test_honey_mep_expires_into_a_check(self):
        r = core.build("04090000", "GB", today=dt.date(2027, 1, 5))
        row = [c for c in r.checks if c["id"] == "honey-mep"][0]
        self.assertEqual(row["finding"], "check")
        self.assertTrue(row["expired"])


class Data(unittest.TestCase):
    def test_every_check_names_a_source_that_exists(self):
        rows, meta, checks, sources_doc, amendments = core.load()
        for check in checks["checks"]:
            sid = check.get("source")
            if sid:
                self.assertIn(sid, sources_doc["sources"], f"{check['id']} points at a missing source")
                self.assertTrue(sources_doc["sources"][sid]["url"], f"{sid} has no url")

    def test_every_amendment_points_at_a_real_row(self):
        rows, meta, checks, sources_doc, amendments = core.load()
        for amd in amendments["amendments"]:
            for code in amd["codes"]:
                self.assertIn(code, rows, f"amendment {amd['notification']} targets a code not in the data")
                self.assertIn(amd["source"], sources_doc["sources"])

    def test_sources_carry_a_capture_date(self):
        rows, meta, checks, sources_doc, amendments = core.load()
        self.assertEqual(sources_doc["captured_on"], "2026-12-21")
        self.assertTrue(meta["document_date"])


if __name__ == "__main__":
    unittest.main()
