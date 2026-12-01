"""Invariants of the promotion-policy counterfactual."""
import unittest

from harvest_lab.experiment import SEEDS, run
from harvest_lab.promotion_floor import FLOORS, replay


class PromotionReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.branch = replay(SEEDS[0])

    def test_reference_replays_original_updated_improver(self):
        reference = self.branch["arms"]["1"]
        original = run((SEEDS[0],))["runs"][0]
        self.assertEqual(reference["heldout"], original["heldout"]["updated"])
        self.assertEqual(reference["trials"], original["updated"]["trials"])
        self.assertEqual((reference["added"], reference["lost"]), (0, 0))

    def test_promotion_and_delta_accounting(self):
        arms = self.branch["arms"]
        base = arms["1"]
        for floor in FLOORS:
            arm = arms[str(floor)]
            self.assertEqual(arm["start_id"], base["start_id"])
            for field in ("diagnosis_episodes", "validation_episodes"):
                self.assertEqual(arm["cost"][field], base["cost"][field])
            self.assertEqual(len(arm["trials"]), len(base["trials"]))
            self.assertEqual(arm["heldout"]["successes"] - base["heldout"]["successes"],
                             arm["added"] - arm["lost"])
            for trial in arm["trials"]:
                if trial["signal"]:
                    self.assertEqual(trial["passed_gates"], trial["repaired"] >= floor and
                                     trial["regressed"] == 0 and trial["targeted_failures_removed"] > 0)
