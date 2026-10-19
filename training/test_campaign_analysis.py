"""Release-gate checks: paired identity, mode weighting, regressions and setup mismatch."""

import copy
import unittest
from unittest.mock import patch

from analyze_v3 import compare, selection_order


def reports(std=(1, 0), expert=(1, 0), team=(1, 0)):
    data = {}
    for suite, wins, games in [
        ("standard", std, 8),
        ("expert", expert, 4),
        ("team", team, 4),
    ]:
        for name, win in zip(["candidate", "release"], wins):
            rows = [
                {
                    "game": i,
                    "seed": 100 + i,
                    "players": 2 if suite == "team" else 3 + i % 2,
                    "seat": 0,
                    "opponents": ["fixed"],
                    "win": win,
                }
                for i in range(games)
            ]
            data[(name, suite)] = {
                "config": {"opponents": ["fixed"]},
                "records": rows,
                "overall": {"score": 2000, "wastedPerGame": 1},
            }
    return data


class ReleaseGate(unittest.TestCase):
    def evaluate(self, data, phase="holdout"):
        with patch(
            "analyze_v3.read_report",
            side_effect=lambda _, name, suite: data[(name, suite)],
        ):
            return compare(phase, "candidate")

    def test_identical_paired_results_cannot_pass(self):
        r = self.evaluate(reports((0.5, 0.5), (0.5, 0.5), (0.5, 0.5)))
        self.assertEqual(
            r["primary_standard_expert"]["paired_difference"]["ci95"], [0, 0]
        )
        self.assertFalse(r["promotion_eligible"])

    def test_consistent_improvement_passes_only_on_holdout(self):
        self.assertTrue(self.evaluate(reports())["promotion_eligible"])
        self.assertFalse(self.evaluate(reports(), "development")["promotion_eligible"])

    def test_modes_receive_equal_weight_despite_unequal_game_counts(self):
        r = self.evaluate(reports((1, 0), (0, 0.5)))
        self.assertEqual(
            r["primary_standard_expert"]["paired_difference"]["mean"], 0.25
        )
        self.assertEqual(
            r["primary_standard_expert"]["paired_difference"]["ci95"], [0.25, 0.25]
        )
        self.assertFalse(r["promotion_eligible"])

    def test_team_regression_blocks_otherwise_positive_result(self):
        r = self.evaluate(reports(team=(0, 1)))
        self.assertGreater(
            r["primary_standard_expert"]["paired_difference"]["ci95"][0], 0
        )
        self.assertFalse(r["mode_guardrails_passed"])
        self.assertFalse(r["promotion_eligible"])

    def test_selection_skips_higher_average_with_mode_regression(self):
        unsafe = self.evaluate(reports(team=(0, 1)))
        safe = self.evaluate(reports((0.5, 0), (0.5, 0)))
        unsafe["candidate"], safe["candidate"] = "unsafe", "safe"
        self.assertGreater(
            unsafe["primary_standard_expert"]["candidate"],
            safe["primary_standard_expert"]["candidate"],
        )
        self.assertEqual(selection_order([unsafe, safe])[0]["candidate"], "safe")

    def test_selection_keeps_release_on_an_exact_tie(self):
        candidate = self.evaluate(reports((0.5, 0.5), (0.5, 0.5), (0.5, 0.5)))
        release = copy.deepcopy(candidate)
        release["candidate"] = "release"
        self.assertEqual(
            selection_order([candidate, release])[0]["candidate"], "release"
        )

    def test_mismatched_game_seed_is_rejected(self):
        data = copy.deepcopy(reports())
        data[("candidate", "standard")]["records"][0]["seed"] += 1
        with self.assertRaises(AssertionError):
            self.evaluate(data)


if __name__ == "__main__":
    unittest.main()
