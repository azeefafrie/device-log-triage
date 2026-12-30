import unittest

from triage import HERE, load_events, percent, reasons, score


class TriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = load_events(HERE / "events.csv")

    def test_backup(self):
        self.assertTrue(reasons(self.groups["backup"], False))
        self.assertFalse(reasons(self.groups["backup"], True))

    def test_boundary(self):
        self.assertTrue(reasons([("transfer", "ward", 1500)], True))
        self.assertFalse(reasons([("transfer", "ward", 1499)], True))

    def test_unknown_small_transfer(self):
        self.assertEqual(reasons(self.groups["unknown"], True), {"unknown destination"})

    def test_login_success_resets_count(self):
        self.assertFalse(reasons(self.groups["retry"], True))
        self.assertTrue(reasons(self.groups["burst"], True))

    def test_two_reasons_one_incident(self):
        flags = reasons(self.groups["export"], True)
        self.assertEqual(len(flags), 2)
        counts, _ = score({"x": flags}, {"x": True})
        self.assertEqual(counts["TP"], 1)

    def test_split_transfer_is_a_known_miss(self):
        self.assertFalse(reasons(self.groups["split"], True))

    def test_missing_labels(self):
        with self.assertRaises(ValueError):
            score({"unlabelled": set()}, {})

    def test_zero_denominator(self):
        self.assertEqual(percent(0, 0), "N/A")

    def test_expected_totals(self):
        truth = {k: k not in {"backup", "routine", "retry"} for k in self.groups}
        for mode, expected in [(False, (2, 1, 2, 3)), (True, (4, 0, 3, 1))]:
            predictions = {k: reasons(v, mode) for k, v in self.groups.items()}
            counts, _ = score(predictions, truth)
            self.assertEqual(tuple(counts.values()), expected)
