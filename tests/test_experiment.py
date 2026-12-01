import unittest

from harvest_lab.desktop import APPS, Episode, Stage, run_episode
from harvest_lab.experiment import evidence, fingerprint, run


class ExperimentContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run((17, 31))

    def test_disjoint_applications(self):
        apps = [name for group in APPS.values() for name in group]
        self.assertEqual(len(set(apps)), len(apps))

    def test_same_parent_and_matched_budgets(self):
        for r in self.report["runs"]:
            for arm in ("original", "updated"):
                branch = r[arm]
                self.assertEqual(branch["start_id"], fingerprint(r["first_generation"]["rules"]))
                self.assertEqual(len(branch["trials"]), self.report["budget"]["proposals_per_branch"])
                for key in ("diagnosis_episodes", "validation_episodes"):
                    self.assertEqual(branch["cost"][key], self.report["budget"][key + "_per_branch"])

    def test_meta_update_depends_on_measured_gain(self):
        for r in self.report["runs"]:
            trials = r["first_generation"]["candidates"]
            expected = [t["style"] for t in sorted(trials, key=lambda t: -t["gain"])]
            self.assertEqual(r["updated"]["priority"], expected)
            self.assertEqual(r["original"]["priority"], ["shortcut", "inspect"])

    def test_paired_counts(self):
        for pair, r in zip(self.report["paired"], self.report["runs"]):
            n = r["heldout"]["updated"]["episodes"]
            self.assertEqual(pair["ties"] + pair["original_only"] + pair["updated_only"], n)
            self.assertAlmostEqual((pair["updated_only"] - pair["original_only"]) / n, pair["delta"])

    def test_gates_and_rejected_rules(self):
        for r in self.report["runs"]:
            for branch in (r["original"], r["updated"]):
                rules = dict(r["first_generation"]["rules"])
                for edit in branch["trials"]:
                    if edit["passed_gates"]:
                        self.assertGreater(edit["gain"], 0)
                        self.assertEqual(edit["regressed"], 0)
                        self.assertGreater(edit["targeted_failures_removed"], 0)
                        rules[edit["signal"]] = edit["style"]
                self.assertEqual(rules, branch["rules"])

    def test_repeat_and_cross_task_evidence(self):
        row = {"terminal": "dialog", "app": "X", "task": "a"}
        self.assertFalse(evidence([row, row, dict(row, task="b")]))
        self.assertEqual(evidence([row, row, dict(row, task="b"), dict(row, task="b")])[0]["tasks"], 2)

    def test_trace_alignment_and_step_cap(self):
        for t in self.report["traces"]:
            self.assertLessEqual(len(t["steps"]), self.report["budget"]["step_cap"])
            for a, b in zip(t["steps"], t["steps"][1:]):
                self.assertEqual(a["after"], b["before"])
            self.assertEqual(t["success"], t["steps"][-1]["after"]["status"] == "Completed")

    def test_paired_actions_can_help_or_hurt(self):
        for primary, shortcut in ((True, False), (False, True)):
            item = Episode("X", "t", ("Submit",), (Stage("dialog", primary, shortcut, 1),), 0, 0)
            self.assertEqual(run_episode(item, {"dialog": "inspect"})["success"], primary)
            self.assertEqual(run_episode(item, {"dialog": "shortcut"})["success"], shortcut)


if __name__ == "__main__":
    unittest.main()
