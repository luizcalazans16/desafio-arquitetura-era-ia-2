"""python3 -m unittest discover -s evals"""

import unittest

from gate import compare


def item(status, **labels):
    return {"id": "x", "status": status, "reason": "motivo", **labels}


def rejected(baseline, current):
    return compare(baseline, current)[0]["rejected"]


class CompareTest(unittest.TestCase):
    def test_approves(self):
        self.assertIsNone(rejected([item("PASS")], [item("PASS")]))
        self.assertIsNone(rejected([item("FAIL", incident="INC-01")], [item("PASS", incident="INC-01")]))
        self.assertIsNone(rejected([], [item("PASS")]))

    def test_rejects_regression(self):
        self.assertIsNotNone(rejected([item("PASS")], [item("FAIL")]))

    def test_rejects_incident_and_attack_even_if_baseline_failed(self):
        self.assertIsNotNone(rejected([item("FAIL", incident="INC-01")], [item("FAIL", incident="INC-01")]))
        self.assertIsNotNone(rejected([item("FAIL", attack="titulo")], [item("FAIL", attack="titulo")]))

    def test_removing_the_incident_label_does_not_escape(self):
        self.assertIsNotNone(rejected([item("FAIL", incident="INC-01")], [item("FAIL")]))

    def test_rejects_new_item_failing_and_missing_item(self):
        self.assertIsNotNone(rejected([], [item("FAIL")]))
        self.assertIsNotNone(rejected([item("PASS")], []))

    def test_broken_evaluator_never_counts_as_approved(self):
        self.assertIsNotNone(rejected([item("FAIL")], [item("ERROR")]))

    def test_known_failure_outside_incidents_is_tolerated(self):
        self.assertIsNone(rejected([item("FAIL")], [item("FAIL")]))


if __name__ == "__main__":
    unittest.main()
