"""How much each number could wobble, and whether differences are real or noise.

No fitted model: everything below is averages, the spread between the 3 repeat
cells in each condition, and the textbook arithmetic of a balanced factorial
experiment (pooled standard error, t-tests, analysis of variance).

Why a log scale: the spread between repeat cells grows with battery life (a
2,700-cycle condition wobbles far more in cycles than a 40-cycle one), but on a
log scale the spread is about the same in every condition, which is what pooling
one shared standard error needs. Averages on the log scale are geometric means,
and differences become ratios ("the cap gave 1.6x more cycles").

Censoring: 9 of 72 cells never fell below 80% (6 stopped on equipment errors, 3
were still above 80% when testing ended). Their lives are lower bounds. The main
analysis uses them as measured and marks them; `sensitivity()` repeats the key
comparisons without them.
"""
import numpy as np
import pandas as pd
from scipy import stats

FACTORS = ("temp", "rate", "cap")
DESIGN = {"temp": (0, 10, 25, 40), "rate": (1, 3, 5), "cap": (90, 100)}   # the full 3 x 2 x 4 grid
CONF = 0.95


def _t(df):
    return stats.t.ppf(0.5 + CONF / 2, df)


def condition_stats(lives, drop=None):
    """Per condition: number of cells, mean and spread of log(cycles). `drop`: boolean mask of cells to leave out."""
    d = lives[~drop] if drop is not None else lives
    d = d.assign(y=np.log(d.life_cycles))
    g = d.groupby(list(FACTORS))
    out = g.agg(n=("y", "size"), ybar=("y", "mean"), sd=("y", "std"),
                censored=("reached_80", lambda x: int((~x).sum()))).reset_index()
    out["sd"] = out.sd.fillna(0.0)
    return out


def pooled_sd(cond):
    """One shared standard deviation from the repeat cells of every condition."""
    df = int((cond.n - 1).sum())
    return float(np.sqrt(((cond.n - 1) * cond.sd ** 2).sum() / df)), df


def with_ci(cond, s, df):
    """Geometric mean of each condition with its 95% range."""
    se = s / np.sqrt(cond.n)
    t = _t(df)
    return cond.assign(typical_life=np.exp(cond.ybar), ci_low=np.exp(cond.ybar - t * se),
                       ci_high=np.exp(cond.ybar + t * se), se_log=se)


def contrast(cond, weights, s, df):
    """Estimate sum(w * mean log life) with its 95% range and a two-sided p-value.

    weights: dict mapping (temp, rate, cap) to a weight. Returned as a ratio
    (exp of the estimate), e.g. 1.6 = 60% more cycles."""
    c = cond.set_index(list(FACTORS))
    keys = [k for k in weights if k in c.index]
    if len(keys) != len(weights):
        return None                     # a needed condition has no data
    w = np.array([weights[k] for k in keys])
    est = float((w * c.loc[keys, "ybar"].to_numpy()).sum())
    se = float(s * np.sqrt((w ** 2 / c.loc[keys, "n"].to_numpy()).sum()))
    t = _t(df)
    tstat = est / se
    return dict(ratio=np.exp(est), ci_low=np.exp(est - t * se), ci_high=np.exp(est + t * se),
                t=tstat, df=df, p=float(2 * stats.t.sf(abs(tstat), df)))


def _avg_weights(cond, level, minus):
    """Weights for (average of conditions matching `level`) - (average matching `minus`)."""
    import itertools
    grid = list(itertools.product(*(DESIGN[f] for f in FACTORS)))     # never skip a missing condition silently
    w = {}
    for sel, sign in ((level, 1), (minus, -1)):
        keys = [k for k in grid if all(dict(zip(FACTORS, k))[f] == v for f, v in sel.items())]
        for k in keys:
            w[k] = w.get(k, 0) + sign / len(keys)
    return w


def holm(p):
    """Holm-adjusted p-values for a family of tests."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def cap_pairs(cond, s, df):
    """Cap (90%) versus no cap (100%) at each charge rate and temperature."""
    out = []
    for t in sorted(cond.temp.unique()):
        for r in sorted(cond.rate.unique()):
            res = contrast(cond, {(t, r, 90): 1, (t, r, 100): -1}, s, df)
            if res:
                out.append(dict(temp=t, rate=r, **res))
    out = pd.DataFrame(out)
    out["p_holm"] = holm(out.p)
    return out


def effects(cond, s, df):
    """Main effects and the interactions behind them, each as a ratio with a 95% range."""
    rows = []

    def add(question, term, label, w):
        res = contrast(cond, w, s, df)
        if res:
            rows.append(dict(question=question, term=term, comparison=label, **res))

    add("Q1a", "cap", "90% cap vs no cap (all conditions)", _avg_weights(cond, {"cap": 90}, {"cap": 100}))
    for r, name in ((1, "slow"), (3, "medium"), (5, "fast")):
        add("Q1b", "cap x rate", f"90% cap vs no cap, {name} charging", _avg_weights(cond, {"cap": 90, "rate": r}, {"cap": 100, "rate": r}))
    for t in (0, 10, 25, 40):
        add("Q1b", "cap x temp", f"90% cap vs no cap, {t}°C", _avg_weights(cond, {"cap": 90, "temp": t}, {"cap": 100, "temp": t}))
    add("Q2a", "rate", "medium vs slow charging", _avg_weights(cond, {"rate": 3}, {"rate": 1}))
    add("Q2a", "rate", "fast vs slow charging", _avg_weights(cond, {"rate": 5}, {"rate": 1}))
    for t in (0, 10, 25, 40):
        add("Q2b", "rate x temp", f"fast vs slow charging, {t}°C", _avg_weights(cond, {"rate": 5, "temp": t}, {"rate": 1, "temp": t}))
    for t in (0, 10, 40):
        add("Q3a", "temp", f"{t}°C vs 25°C", _avg_weights(cond, {"temp": t}, {"temp": 25}))
    return pd.DataFrame(rows)


def level_means(cond, s, df):
    """Typical life (geometric mean) at each level of each factor, averaged over the other factors."""
    out = []
    t = _t(df)
    for f in FACTORS:
        for level, g in cond.groupby(f):
            est = g.ybar.mean()
            se = s * np.sqrt((1 / g.n).sum()) / len(g)
            out.append(dict(factor=f, level=level, typical_life=np.exp(est),
                            ci_low=np.exp(est - t * se), ci_high=np.exp(est + t * se)))
    return pd.DataFrame(out)


def anova(lives):
    """Balanced full-factorial analysis of variance on log(cycles).

    Sums of squares come from marginal averages, so this is arithmetic on the data,
    not a fitted model. Also reports each term's share of the total variation."""
    d = lives.assign(y=np.log(lives.life_cycles))
    assert d.groupby(list(FACTORS)).size().nunique() == 1, "needs the balanced design"
    grand = d.y.mean()

    def ss_table(cols):
        m = d.groupby(list(cols)).y.agg(["mean", "size"])
        return float((m["size"] * (m["mean"] - grand) ** 2).sum())

    terms = [("cap",), ("rate",), ("temp",), ("rate", "cap"), ("temp", "cap"), ("temp", "rate"), ("temp", "rate", "cap")]
    ss = {}
    for term in terms:                  # inclusion-exclusion over lower-order terms
        lower = [k for k in ss if set(k) < set(term)]
        ss[term] = ss_table(term) - sum(ss[k] for k in lower)
    levels = {f: d[f].nunique() for f in FACTORS}
    cell_mean = d.groupby(list(FACTORS)).y.transform("mean")
    ss_res = float(((d.y - cell_mean) ** 2).sum())
    df_res = len(d) - d.groupby(list(FACTORS)).ngroups
    ss_tot = float(((d.y - grand) ** 2).sum())
    names = {"cap": "Charge limit (cap)", "rate": "Charge rate", "temp": "Temperature"}
    rows = []
    for term in terms:
        dfx = int(np.prod([levels[f] - 1 for f in term]))
        F = (ss[term] / dfx) / (ss_res / df_res)
        rows.append(dict(term=" x ".join(names[f] for f in term), df=dfx, sum_sq=ss[term], F=F,
                         p=float(stats.f.sf(F, dfx, df_res)), share_of_variation=ss[term] / ss_tot))
    rows.append(dict(term="Cell-to-cell (residual)", df=df_res, sum_sq=ss_res, F=np.nan, p=np.nan,
                     share_of_variation=ss_res / ss_tot))
    out = pd.DataFrame(rows)
    assert np.isclose(out.sum_sq.sum(), ss_tot)
    return out


def cost_ci(cond_ci, s, df, price, usage, temp=25):
    """Yearly wear cost C = P x 365u / L with 95% ranges.

    The ranges for L (and so for years lasted and cost) come straight from the
    condition's 95% range. The saving is a difference of two costs; its standard
    error combines both conditions' errors (on the log scale, the relative error of
    1/L equals the standard error of log L)."""
    c = cond_ci[cond_ci.temp == temp].set_index(["rate", "cap"])
    t = _t(df)
    out = []
    for u in usage:
        k = price * 365 * u
        for r in sorted(c.index.get_level_values(0).unique()):
            a, b = c.loc[(r, 100)], c.loc[(r, 90)]
            cost100, cost90 = k / a.typical_life, k / b.typical_life
            se = np.sqrt((cost100 * a.se_log) ** 2 + (cost90 * b.se_log) ** 2)
            for cap, row, cost in ((100, a, cost100), (90, b, cost90)):
                out.append(dict(usage_per_day=u, rate=r, cap=cap, life=row.typical_life,
                                life_low=row.ci_low, life_high=row.ci_high, lower_bound=bool(row.censored),
                                years=row.typical_life / (365 * u), years_low=row.ci_low / (365 * u),
                                years_high=row.ci_high / (365 * u),
                                cost=cost, cost_low=k / row.ci_high, cost_high=k / row.ci_low,
                                saving=cost100 - cost90 if cap == 90 else np.nan,
                                saving_low=cost100 - cost90 - t * se if cap == 90 else np.nan,
                                saving_high=cost100 - cost90 + t * se if cap == 90 else np.nan))
    return pd.DataFrame(out)


def sensitivity(lives):
    """Repeat every comparison without the 6 cells that stopped on an equipment error
    before reaching 80% (all uncapped). Their lives are lower bounds that could make the
    cap look better than it is. The other 3 lower bounds (capped, slow, 25°C cells still
    above 80% when testing ended) stay in: they can only make the cap look worse, and
    dropping them would leave that condition empty."""
    cond = condition_stats(lives, drop=(~lives.reached_80) & lives.stopped_by_error)
    s, df = pooled_sd(cond)
    pairs = cap_pairs(cond, s, df)
    eff = effects(cond, s, df)
    return s, df, pairs, eff, cond


def run(lives, price, usage):
    cond = condition_stats(lives)
    s, df = pooled_sd(cond)
    cond_ci = with_ci(cond, s, df)
    out = dict(cond=cond_ci, s=s, df=df, pairs=cap_pairs(cond, s, df), effects=effects(cond, s, df),
               levels=level_means(cond, s, df), anova=anova(lives),
               cost=cost_ci(cond_ci, s, df, price, usage))
    s2, df2, pairs2, eff2, cond2 = sensitivity(lives)
    out.update(sens_s=s2, sens_df=df2, sens_pairs=pairs2, sens_effects=eff2, sens_cond=cond2)
    return out
