"""Tests for scripts/uncertainty.py and the paper build.

Small made-up designs where the right answer is known by hand, then checks on the
real outputs (skipped if the analysis has not been run).
"""
import itertools
import os
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
from scripts import uncertainty as u

ROOT = Path(__file__).resolve().parents[1]


def design(life_fn, spread=(0.9, 1.0, 1.1)):
    """72 fake cells on the real 3 x 2 x 4 grid; each condition's 3 cells are life x spread."""
    rows = []
    for t, r, c in itertools.product(u.DESIGN["temp"], u.DESIGN["rate"], u.DESIGN["cap"]):
        for k, m in enumerate(spread):
            rows.append(dict(cell=f"{t}_{r}_{c}_{k}", temp=t, rate=r, cap=c, life_cycles=life_fn(t, r, c) * m,
                             reached_80=True, stopped_by_error=False))
    return pd.DataFrame(rows)


class PooledSpread(unittest.TestCase):
    def test_pooled_sd_is_the_shared_spread_of_log_life(self):
        lives = design(lambda t, r, c: 1000, spread=(np.exp(-0.1), 1.0, np.exp(0.1)))
        s, df = u.pooled_sd(u.condition_stats(lives))
        self.assertEqual(df, 48)                      # 72 cells - 24 conditions
        self.assertAlmostEqual(s, 0.1)                # sd of (-0.1, 0, 0.1)

    def test_typical_life_is_the_geometric_mean(self):
        lives = design(lambda t, r, c: 1000, spread=(0.5, 1.0, 2.0))
        cond = u.with_ci(u.condition_stats(lives), *u.pooled_sd(u.condition_stats(lives)))
        self.assertTrue(np.allclose(cond.typical_life, 1000))
        self.assertTrue((cond.ci_low < 1000).all() and (cond.ci_high > 1000).all())


class Comparisons(unittest.TestCase):
    def setUp(self):
        # Cap doubles life everywhere; nothing else matters.
        self.lives = design(lambda t, r, c: 2000 if c == 90 else 1000, spread=(np.exp(-0.05), 1.0, np.exp(0.05)))
        self.cond = u.condition_stats(self.lives)
        self.s, self.df = u.pooled_sd(self.cond)

    def test_cap_ratio_and_its_interval(self):
        e = u.effects(self.cond, self.s, self.df).set_index("comparison")
        overall = e.loc["90% cap vs no cap (all conditions)"]
        self.assertAlmostEqual(overall.ratio, 2.0)
        self.assertLess(overall.ci_low, 2.0); self.assertGreater(overall.ci_high, 2.0)
        self.assertLess(overall.p, 1e-6)
        # Charge rate does nothing here, so its ratio is 1 and it is not significant.
        self.assertAlmostEqual(e.loc["fast vs slow charging"].ratio, 1.0)
        self.assertGreater(e.loc["fast vs slow charging"].p, 0.5)

    def test_every_pair_is_compared(self):
        pairs = u.cap_pairs(self.cond, self.s, self.df)
        self.assertEqual(len(pairs), 12)
        self.assertTrue(np.allclose(pairs.ratio, 2.0))

    def test_missing_condition_is_not_averaged_silently(self):
        cond = self.cond[~((self.cond.temp == 25) & (self.cond.rate == 1) & (self.cond.cap == 90))]
        e = u.effects(cond, self.s, self.df)
        self.assertNotIn("90% cap vs no cap (all conditions)", set(e.comparison))

    def test_anova_shares_add_up_and_find_the_only_effect(self):
        a = u.anova(self.lives).set_index("term")
        self.assertAlmostEqual(a.share_of_variation.sum(), 1.0)
        # By hand: cap SS = 72 x (ln 2 / 2)^2; cell-to-cell SS = 24 conditions x 2 x 0.05^2.
        ss_cap, ss_res = 72 * (np.log(2) / 2) ** 2, 24 * 2 * 0.05 ** 2
        self.assertAlmostEqual(a.loc["Charge limit (cap)"].share_of_variation, ss_cap / (ss_cap + ss_res))
        self.assertGreater(a.loc["Charge rate"].p, 0.5)

    def test_holm(self):
        self.assertTrue(np.allclose(u.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06]))


class Cost(unittest.TestCase):
    def test_cost_formula_and_range(self):
        cond = pd.DataFrame([dict(temp=25, rate=3, cap=100, typical_life=1000, ci_low=800, ci_high=1250, se_log=.1, censored=0),
                             dict(temp=25, rate=3, cap=90, typical_life=2000, ci_low=1600, ci_high=2500, se_log=.1, censored=0)])
        c = u.cost_ci(cond, 0.1, 48, price=100, usage=[1.0]).set_index("cap")
        self.assertAlmostEqual(c.loc[100].cost, 100 * 365 / 1000)            # C = P x 365u / L
        self.assertAlmostEqual(c.loc[100].cost_high, 100 * 365 / 800)       # shorter life, higher cost
        self.assertAlmostEqual(c.loc[90].saving, 36.5 - 18.25)
        self.assertLess(c.loc[90].saving_low, c.loc[90].saving)


@unittest.skipUnless((ROOT / "outputs" / "tables" / "condition_life_ci.csv").exists(), "run the analysis first")
class RealOutputs(unittest.TestCase):
    def test_every_condition_has_an_interval(self):
        cond = pd.read_csv(ROOT / "outputs" / "tables" / "condition_life_ci.csv")
        self.assertEqual(len(cond), 24)
        self.assertTrue(((cond.ci_low < cond.typical_life) & (cond.typical_life < cond.ci_high)).all())

    def test_paper_builds_with_checks(self):
        from scripts import paper
        doc, nums = paper.number_blocks(paper.blocks)    # raises if a figure is misplaced or unmentioned
        text = paper.all_text(doc)
        self.assertNotIn("—", text)
        self.assertNotIn("[[", text)
        self.assertEqual(sum(v[0] == "Figure" for v in nums.values()), 11)


if __name__ == "__main__":
    unittest.main()
