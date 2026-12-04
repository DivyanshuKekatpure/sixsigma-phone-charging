"""Battery charging study: simple empirical analysis of the KIT dataset.

Everything here is read from the KIT v2 result data in data/ (Luh & Blank, 2024,
DOI 10.35097/1969). The only number that does not come from the data is the
replacement price in PRICE_USD, which is used in the financial section.

Run:  .venv/bin/python -m scripts.analysis
"""
import csv
import hashlib
import io
import itertools
import json
import math
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
BAG = ROOT / "data"
DATA = BAG / "data" / "dataset"
OUT = ROOT / "outputs"
TABLES, FIGURES = OUT / "tables", OUT / "figures"

# ---------------------------------------------------------------- settings
NOMINAL_AH = 3.0          # nominal cell capacity, stated in KIT "Readme v2"
END_OF_LIFE = 0.80        # industry convention: battery is "worn out" below 80% of its starting capacity
CHECK_THRESHOLD = 0.70    # robustness check: does the conclusion change if "worn out" means 70%?
PRICE_USD = 99.0          # EXTERNAL: phone battery replacement fee (Burkhardt, 2024, 9to5Mac)
USAGE_PER_DAY = [0.5, 1.0, 1.5]   # SCENARIOS, not data: full charge cycles a phone owner uses per day
# KIT readme: temperature control failed on 27 May 2024; the last (manual) check-up ran without it.
MANUAL_CHECKUP_START = datetime(2024, 5, 29, tzinfo=timezone.utc).timestamp()

CELL_FILE = re.compile(r"_P(\d{3})_(\d)_S(\d{2})_C(\d{2})\.csv$")
RATE_LABEL = {1: "slow (1/3C)", 3: "medium (1C)", 5: "fast (5/3C)"}
RATE_SHORT = {1: "slow", 3: "medium", 5: "fast"}
CAP_LABEL = {90: "90% cap", 100: "100% (no cap)"}
FACTORS = ("temp", "rate", "cap")
DESIGN = {"temp": (0, 10, 25, 40), "rate": (1, 3, 5), "cap": (90, 100)}
CONFIDENCE = 0.95


# ---------------------------------------------------------------- 1. load
def verify_download():
    """Check every file against the MD5 checksums shipped with the download."""
    bad = []
    for line in (BAG / "manifest-md5.txt").read_text().splitlines():
        expected, rel = line.split(maxsplit=1)
        h = hashlib.md5()
        with (BAG / rel).open("rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        if h.hexdigest() != expected:
            bad.append(rel)
    if bad:
        raise SystemExit(f"Download is corrupted, re-download these files: {bad}")


def rows(z, name):
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f), delimiter=";")


def load_conditions():
    """Test conditions for every cell, from cfg.zip."""
    out = []
    with zipfile.ZipFile(DATA / "cfg.zip") as z:
        for name in z.namelist():
            m = CELL_FILE.search(name)
            if not m or int(m[1]) == 0:      # S20 = short side experiment, not extra cells
                continue
            p, rep, slave, channel = map(int, m.groups())
            c = next(rows(z, name))
            out.append(dict(
                cell=f"P{p:03}_{rep}", slave=slave, channel=channel,
                test_type={1: "calendar", 2: "cycling", 3: "profile"}[int(c["age_type"])],
                temp=int(float(c["age_temp"])),
                charge_C=float(c["I_chg_max_cyc_A"]) / NOMINAL_AH,
                discharge_C=abs(float(c["I_dischg_max_cyc_A"])) / NOMINAL_AH,
                v_min=float(c["V_min_cyc_V"]), v_max=float(c["V_max_cyc_V"]),
                storage_charge=float(c["age_soc"])))       # % charge level, used by storage-only cells
    return pd.DataFrame(out)


def load_stop_reasons():
    """Why each cell's test ended, from the KIT cell overview spreadsheet."""
    path = next(DATA.glob("Cycling*.xlsx"))
    sheet = load_workbook(path, read_only=True, data_only=True).worksheets[0]
    reasons = {}
    for row in sheet.values:      # the sheet lists cells in three side-by-side blocks
        for ident, reason in [(0, 2), (7, 10), (15, 19)]:
            v = row[ident]
            if isinstance(v, str) and (m := re.fullmatch(r"(\d{2}) - (\d{2})", v.strip())):
                reasons[tuple(map(int, m.groups()))] = str(row[reason] or "unknown")
    return reasons


def load_capacity_checks():
    """Standard capacity check-ups (full 1A discharge, 4.2V to 2.5V) for every cell."""
    def num(r, k):
        return float(r[k])
    out = []
    with zipfile.ZipFile(DATA / "cell_eocv2.zip") as z:
        for name in z.namelist():
            m = CELL_FILE.search(name)
            if not m or int(m[1]) == 0:
                continue
            cell = f"P{int(m[1]):03}_{int(m[2])}"
            for r in rows(z, name):
                is_reference = (math.isclose(num(r, "cyc_condition"), 2) and math.isclose(num(r, "cyc_charged"), 0)
                                and math.isclose(num(r, "v_min_target_V"), 2.5) and math.isclose(num(r, "v_max_target_V"), 4.2)
                                and math.isclose(num(r, "i_dischg_min_A"), -1) and math.isclose(num(r, "i_dischg_cutoff_A"), -0.15))
                if not is_reference:
                    continue
                out.append(dict(cell=cell, time_s=num(r, "timestamp_s"),
                                capacity_Ah=abs(num(r, "delta_q_dischg_Ah")),
                                # one equivalent full cycle = 3 Ah charged + 3 Ah discharged
                                cycles=(num(r, "total_q_chg_sum_Ah") + num(r, "total_q_dischg_sum_Ah")) / (2 * NOMINAL_AH),
                                temp_end=num(r, "t_end_degC")))
    return pd.DataFrame(out)


# ---------------------------------------------------------------- 2. prepare
def prepare():
    cond = load_conditions()
    reasons = load_stop_reasons()
    cond["stop_reason"] = [reasons[(s, c)] for s, c in zip(cond.slave, cond.channel)]
    # The study: cycling cells, fixed 1C discharge and fixed lower voltage, varying
    # charge rate x charge limit x temperature.
    study = cond[(cond.test_type == "cycling") & np.isclose(cond.discharge_C, 1) & np.isclose(cond.v_min, 3.249)].copy()
    study["rate"] = np.round(study.charge_C * 3).astype(int)            # 1, 3, 5 = 1/3C, 1C, 5/3C
    study["cap"] = np.where(study.v_max < 4.19, 90, 100)                # 4.092 V ~ 90% charge, 4.2 V = 100%
    assert len(study) == 72 and study.groupby(["temp", "rate", "cap"]).size().eq(3).all()

    checks = load_capacity_checks()
    checks = checks[checks.cell.isin(study.cell)].sort_values(["cell", "time_s"])
    checks["dropped"] = ""
    checks.loc[~checks.temp_end.between(20, 30), "dropped"] = "check-up not at room temperature"
    checks.loc[checks.time_s >= MANUAL_CHECKUP_START, "dropped"] = "final check-up after temperature-control failure"
    used = checks[checks.dropped == ""].copy()
    first = used.groupby("cell").first()
    used["cycles"] -= used.cell.map(first.cycles)                        # count from the first check-up
    used["retention"] = used.capacity_Ah / used.cell.map(first.capacity_Ah)
    used = used.merge(study[["cell", "temp", "rate", "cap", "stop_reason"]], on="cell")
    return study, checks, used


def cell_lives(study, used, threshold=END_OF_LIFE):
    """Cycles until each cell's capacity fell below the threshold (default 80%) of its starting capacity.

    Check-ups are periodic, so the crossing happens somewhere between the last check above
    the threshold and the first check below it. We estimate it by drawing a straight line
    between those two measurements."""
    out = []
    for cell, g in used.groupby("cell"):
        g = g.sort_values("cycles")
        below = np.flatnonzero(g.retention.to_numpy() < threshold)
        if len(below):
            i = below[0]
            lo, hi = g.cycles.iloc[i - 1], g.cycles.iloc[i]
            r_lo, r_hi = g.retention.iloc[i - 1], g.retention.iloc[i]
            life, reached = lo + (r_lo - threshold) / (r_lo - r_hi) * (hi - lo), True
            days = (np.interp(life, g.cycles, g.time_s) - g.time_s.iloc[0]) / 86400 if "time_s" in g else np.nan
        else:
            lo, hi, life, reached = g.cycles.iloc[-1], np.nan, g.cycles.iloc[-1], False
            days = (g.time_s.iloc[-1] - g.time_s.iloc[0]) / 86400 if "time_s" in g else np.nan
        out.append(dict(cell=cell, last_check_before=lo, first_check_below=hi, life_cycles=life, lab_days=days,
                        reached_80=reached, checkups=len(g), final_retention=g.retention.iloc[-1]))
    lives = study[["cell", "temp", "rate", "cap", "stop_reason"]].merge(pd.DataFrame(out), on="cell")
    lives["stopped_by_error"] = lives.stop_reason.str.contains("err", case=False)
    return lives


def condition_summary(lives):
    """Median of the 3 cells per condition. If a cell never reached 80% its life is
    'at least' its last check, so a median that depends on it is a lower bound."""
    out = []
    for (t, r, c), g in lives.groupby(["temp", "rate", "cap"]):
        g = g.sort_values("life_cycles")
        mid = g.iloc[1]
        out.append(dict(temp=t, rate=r, cap=c, median_life=mid.life_cycles, at_least=not mid.reached_80,
                        lowest=g.life_cycles.min(), highest=g.life_cycles.max(),
                        cells_reached_80=int(g.reached_80.sum()), cells_stopped_by_error=int(g.stopped_by_error.sum())))
    return pd.DataFrame(out)


def cap_comparison(summary):
    s = summary.set_index(["temp", "rate", "cap"])
    out = []
    for t in sorted(summary.temp.unique()):
        for r in sorted(summary[summary.temp == t].rate.unique()):
            a, b = s.loc[(t, r, 90)], s.loc[(t, r, 100)]
            out.append(dict(temp=t, rate=r, life_90=a.median_life, life_90_at_least=a.at_least,
                            life_100=b.median_life, life_100_at_least=b.at_least,
                            extra_cycles=a.median_life - b.median_life,
                            times_longer=a.median_life / b.median_life,
                            clear=(not b.at_least) and a.lowest > b.highest,
                            # If the uncapped median is only a lower bound we cannot confirm which lasted longer.
                            confirmed=(not b.at_least) and a.median_life > b.median_life,
                            undecided=bool(b.at_least) and not (a.median_life < b.median_life and not a.at_least)))
    return pd.DataFrame(out)


STORAGE_DAYS = [90, 180, 365, 540]


def storage_aging():
    """Capacity lost by KIT's storage-only cells (no cycling, only periodic check-ups).

    48 cells were held at 10/50/90/100% charge x 0/10/25/40 C, three cells each. This
    shows how much capacity a battery loses from time alone. Measured up to about 18 months.
    """
    cond = load_conditions()
    store = cond[cond.test_type == "calendar"][["cell", "temp", "storage_charge"]]
    assert len(store) == 48 and store.groupby(["temp", "storage_charge"]).size().eq(3).all()
    checks = load_capacity_checks()
    checks = checks[checks.cell.isin(store.cell) & checks.temp_end.between(20, 30)
                    & (checks.time_s < MANUAL_CHECKUP_START)].sort_values(["cell", "time_s"])
    first = checks.groupby("cell").first()
    checks["days"] = (checks.time_s - checks.cell.map(first.time_s)) / 86400
    checks["retention"] = checks.capacity_Ah / checks.cell.map(first.capacity_Ah)
    checks = checks.merge(store, on="cell")
    out = []
    for (t, q, cell), g in checks.groupby(["temp", "storage_charge", "cell"]):
        for d in STORAGE_DAYS:
            if g.days.max() >= d:      # no extrapolation past the last check-up
                out.append(dict(temp=t, storage_charge=q, cell=cell, days=d,
                                capacity_lost_pct=100 * (1 - np.interp(d, g.days, g.retention))))
    per_cell = pd.DataFrame(out)
    loss = (per_cell.groupby(["temp", "storage_charge", "days"])
            .agg(capacity_lost_pct=("capacity_lost_pct", "median"), cells=("cell", "size")).reset_index())
    return checks, loss, per_cell


def storage_ci(per_cell, days=365):
    """Mean capacity lost after `days` in storage, with a 95% range from that condition's own 3 cells.

    Unlike cycle life, the spread here differs a lot between conditions (cells stored full
    vary far more), so one pooled spread would understate it; each condition uses its own."""
    d = per_cell[per_cell.days == days]
    m = d.groupby(["temp", "storage_charge"]).capacity_lost_pct.agg(["mean", "std", "size"]).reset_index()
    half = stats.t.ppf(.975, m["size"] - 1) * m["std"] / np.sqrt(m["size"])
    m["ci_low"], m["ci_high"] = m["mean"] - half, m["mean"] + half
    return m


# ---------------------------------------------------------------- 3. uncertainty
def confidence_t(df):
    return stats.t.ppf(0.5 + CONFIDENCE / 2, df)


def condition_stats(lives, drop=None):
    """Per condition: number of cells, mean and spread of log(cycles)."""
    d = lives[~drop] if drop is not None else lives
    d = d.assign(y=np.log(d.life_cycles))
    grouped = d.groupby(list(FACTORS))
    out = grouped.agg(n=("y", "size"), ybar=("y", "mean"), sd=("y", "std"),
                      censored=("reached_80", lambda x: int((~x).sum()))).reset_index()
    out["sd"] = out.sd.fillna(0.0)
    return out


def pooled_sd(cond):
    """One shared log-scale standard deviation from repeats in every condition."""
    df = int((cond.n - 1).sum())
    return float(np.sqrt(((cond.n - 1) * cond.sd ** 2).sum() / df)), df


def with_ci(cond, pooled_spread, df):
    """Geometric mean of each condition with its confidence interval."""
    se = pooled_spread / np.sqrt(cond.n)
    critical = confidence_t(df)
    return cond.assign(typical_life=np.exp(cond.ybar),
                       ci_low=np.exp(cond.ybar - critical * se),
                       ci_high=np.exp(cond.ybar + critical * se), se_log=se)


def contrast(cond, weights, pooled_spread, df):
    """Estimate a contrast of mean log life as a ratio, CI and two-sided p-value."""
    indexed = cond.set_index(list(FACTORS))
    keys = [key for key in weights if key in indexed.index]
    if len(keys) != len(weights):
        return None
    weight = np.array([weights[key] for key in keys])
    estimate = float((weight * indexed.loc[keys, "ybar"].to_numpy()).sum())
    se = float(pooled_spread * np.sqrt((weight ** 2 / indexed.loc[keys, "n"].to_numpy()).sum()))
    critical = confidence_t(df)
    t_stat = estimate / se
    return dict(ratio=np.exp(estimate), ci_low=np.exp(estimate - critical * se),
                ci_high=np.exp(estimate + critical * se), t=t_stat, df=df,
                p=float(2 * stats.t.sf(abs(t_stat), df)))


def average_weights(level, minus):
    """Weights for average conditions matching `level` minus those matching `minus`."""
    grid = list(itertools.product(*(DESIGN[factor] for factor in FACTORS)))
    weights = {}
    for selection, sign in ((level, 1), (minus, -1)):
        keys = [key for key in grid
                if all(dict(zip(FACTORS, key))[factor] == value for factor, value in selection.items())]
        for key in keys:
            weights[key] = weights.get(key, 0) + sign / len(keys)
    return weights


def holm(p_values):
    """Holm-adjusted p-values for a family of tests."""
    p_values = np.asarray(p_values, float)
    order = np.argsort(p_values)
    adjusted = np.empty(len(p_values))
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(p_values) - rank) * p_values[index])
        adjusted[index] = min(1.0, running)
    return adjusted


def cap_pairs(cond, pooled_spread, df):
    """Compare the 90% cap with no cap at every charge rate and temperature."""
    out = []
    for temp in sorted(cond.temp.unique()):
        for rate in sorted(cond.rate.unique()):
            result = contrast(cond, {(temp, rate, 90): 1, (temp, rate, 100): -1}, pooled_spread, df)
            if result:
                out.append(dict(temp=temp, rate=rate, **result))
    out = pd.DataFrame(out)
    out["p_holm"] = holm(out.p)
    return out


def factorial_effects(cond, pooled_spread, df):
    """Main effects and interactions as life ratios with confidence intervals."""
    rows = []

    def add(question, term, label, weights):
        result = contrast(cond, weights, pooled_spread, df)
        if result:
            rows.append(dict(question=question, term=term, comparison=label, **result))

    add("Q1a", "cap", "90% cap vs no cap (all conditions)", average_weights({"cap": 90}, {"cap": 100}))
    for rate, name in ((1, "slow"), (3, "medium"), (5, "fast")):
        add("Q1b", "cap x rate", f"90% cap vs no cap, {name} charging",
            average_weights({"cap": 90, "rate": rate}, {"cap": 100, "rate": rate}))
    for temp in (0, 10, 25, 40):
        add("Q1b", "cap x temp", f"90% cap vs no cap, {temp}°C",
            average_weights({"cap": 90, "temp": temp}, {"cap": 100, "temp": temp}))
    add("Q2a", "rate", "medium vs slow charging", average_weights({"rate": 3}, {"rate": 1}))
    add("Q2a", "rate", "fast vs slow charging", average_weights({"rate": 5}, {"rate": 1}))
    for temp in (0, 10, 25, 40):
        add("Q2b", "rate x temp", f"fast vs slow charging, {temp}°C",
            average_weights({"rate": 5, "temp": temp}, {"rate": 1, "temp": temp}))
    for temp in (0, 10, 40):
        add("Q3a", "temp", f"{temp}°C vs 25°C", average_weights({"temp": temp}, {"temp": 25}))
    return pd.DataFrame(rows)


def level_means(cond, pooled_spread, df):
    """Geometric mean life at each factor level, averaged over other factors."""
    out = []
    critical = confidence_t(df)
    for factor in FACTORS:
        for level, group in cond.groupby(factor):
            estimate = group.ybar.mean()
            se = pooled_spread * np.sqrt((1 / group.n).sum()) / len(group)
            out.append(dict(factor=factor, level=level, typical_life=np.exp(estimate),
                            ci_low=np.exp(estimate - critical * se),
                            ci_high=np.exp(estimate + critical * se)))
    return pd.DataFrame(out)


def factorial_anova(lives):
    """Balanced full-factorial analysis of variance on log(cycles)."""
    data = lives.assign(y=np.log(lives.life_cycles))
    assert data.groupby(list(FACTORS)).size().nunique() == 1, "needs the balanced design"
    grand = data.y.mean()

    def ss_table(columns):
        marginal = data.groupby(list(columns)).y.agg(["mean", "size"])
        return float((marginal["size"] * (marginal["mean"] - grand) ** 2).sum())

    terms = [("cap",), ("rate",), ("temp",), ("rate", "cap"),
             ("temp", "cap"), ("temp", "rate"), ("temp", "rate", "cap")]
    sums = {}
    for term in terms:
        lower = [existing for existing in sums if set(existing) < set(term)]
        sums[term] = ss_table(term) - sum(sums[existing] for existing in lower)
    levels = {factor: data[factor].nunique() for factor in FACTORS}
    cell_mean = data.groupby(list(FACTORS)).y.transform("mean")
    residual_ss = float(((data.y - cell_mean) ** 2).sum())
    residual_df = len(data) - data.groupby(list(FACTORS)).ngroups
    total_ss = float(((data.y - grand) ** 2).sum())
    names = {"cap": "Charge limit (cap)", "rate": "Charge rate", "temp": "Temperature"}
    rows = []
    for term in terms:
        term_df = int(np.prod([levels[factor] - 1 for factor in term]))
        f_value = (sums[term] / term_df) / (residual_ss / residual_df)
        rows.append(dict(term=" x ".join(names[factor] for factor in term), df=term_df,
                         sum_sq=sums[term], F=f_value,
                         p=float(stats.f.sf(f_value, term_df, residual_df)),
                         share_of_variation=sums[term] / total_ss))
    rows.append(dict(term="Cell-to-cell (residual)", df=residual_df, sum_sq=residual_ss,
                     F=np.nan, p=np.nan, share_of_variation=residual_ss / total_ss))
    out = pd.DataFrame(rows)
    assert np.isclose(out.sum_sq.sum(), total_ss)
    return out


def cost_ci(cond_ci, df, price, usage, temp=25):
    """Yearly wear cost and savings with confidence intervals propagated from life."""
    conditions = cond_ci[cond_ci.temp == temp].set_index(["rate", "cap"])
    critical = confidence_t(df)
    out = []
    for daily_usage in usage:
        annual_price_cycles = price * 365 * daily_usage
        for rate in sorted(conditions.index.get_level_values(0).unique()):
            no_cap, capped = conditions.loc[(rate, 100)], conditions.loc[(rate, 90)]
            cost_no_cap = annual_price_cycles / no_cap.typical_life
            cost_capped = annual_price_cycles / capped.typical_life
            saving_se = np.sqrt((cost_no_cap * no_cap.se_log) ** 2 +
                                (cost_capped * capped.se_log) ** 2)
            for cap, row, cost in ((100, no_cap, cost_no_cap), (90, capped, cost_capped)):
                out.append(dict(
                    usage_per_day=daily_usage, rate=rate, cap=cap, life=row.typical_life,
                    life_low=row.ci_low, life_high=row.ci_high, lower_bound=bool(row.censored),
                    years=row.typical_life / (365 * daily_usage),
                    years_low=row.ci_low / (365 * daily_usage),
                    years_high=row.ci_high / (365 * daily_usage), cost=cost,
                    cost_low=annual_price_cycles / row.ci_high,
                    cost_high=annual_price_cycles / row.ci_low,
                    saving=cost_no_cap - cost_capped if cap == 90 else np.nan,
                    saving_low=cost_no_cap - cost_capped - critical * saving_se if cap == 90 else np.nan,
                    saving_high=cost_no_cap - cost_capped + critical * saving_se if cap == 90 else np.nan))
    return pd.DataFrame(out)


def sensitivity(lives):
    """Repeat comparisons without cells stopped by error before reaching 80%."""
    cond = condition_stats(lives, drop=(~lives.reached_80) & lives.stopped_by_error)
    pooled_spread, df = pooled_sd(cond)
    return pooled_spread, df, cap_pairs(cond, pooled_spread, df), factorial_effects(cond, pooled_spread, df)


def uncertainty_analysis(lives, price, usage):
    """Build all log-scale uncertainty tables for life, effects and costs."""
    cond = condition_stats(lives)
    pooled_spread, df = pooled_sd(cond)
    cond_ci = with_ci(cond, pooled_spread, df)
    out = dict(cond=cond_ci, s=pooled_spread, df=df,
               pairs=cap_pairs(cond, pooled_spread, df),
               effects=factorial_effects(cond, pooled_spread, df),
               levels=level_means(cond, pooled_spread, df), anova=factorial_anova(lives),
               cost=cost_ci(cond_ci, df, price, usage))
    sensitivity_spread, sensitivity_df, sensitivity_pairs, sensitivity_effects = sensitivity(lives)
    out.update(sens_s=sensitivity_spread, sens_df=sensitivity_df,
               sens_pairs=sensitivity_pairs, sens_effects=sensitivity_effects)
    return out


# ---------------------------------------------------------------- 4. figures
def figures(used, condition_ci):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    col = {90: "#1f77b4", 100: "#d62728"}
    FIGURES.mkdir(parents=True, exist_ok=True)

    # Fade curves, every condition
    fig, axes = plt.subplots(4, 3, figsize=(10, 10), sharey=True)
    for i, t in enumerate(sorted(used.temp.unique())):
        for j, r in enumerate((1, 3, 5)):
            ax = axes[i, j]
            for cell, g in used[(used.temp == t) & (used.rate == r)].groupby("cell"):
                c = int(g.cap.iloc[0])
                ax.plot(g.cycles, g.retention * 100, "-o", ms=2.5, lw=1, color=col[c],
                        label=CAP_LABEL[c] if cell.endswith("_1") else None)
                if "err" in g.stop_reason.iloc[0].lower():
                    ax.plot(g.cycles.iloc[-1], g.retention.iloc[-1] * 100, "x", color="k", ms=6)
            ax.axhline(80, color="grey", ls="--", lw=.8)
            ax.set_title(f"{t}°C, {RATE_LABEL[r]}")
            ax.set_ylim(50, 102)
            if j == 0: ax.set_ylabel("Capacity left (%)")
            if i == 3: ax.set_xlabel("Equivalent full cycles")
    axes[0, 0].legend(frameon=False)
    fig.suptitle("Measured capacity fade (dashed line = 80% end of life; x = test stopped by equipment error)")
    fig.tight_layout(); fig.savefig(FIGURES / "fade_all_conditions.png", dpi=150); plt.close(fig)

    # Fade curves at 25 C only (summary figure)
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    for j, r in enumerate((1, 3, 5)):
        ax = axes[j]
        for cell, g in used[(used.temp == 25) & (used.rate == r)].groupby("cell"):
            c = int(g.cap.iloc[0])
            ax.plot(g.cycles, g.retention * 100, "-o", ms=2.5, lw=1, color=col[c], label=CAP_LABEL[c] if cell.endswith("_1") else None)
            if "err" in g.stop_reason.iloc[0].lower():
                ax.plot(g.cycles.iloc[-1], g.retention.iloc[-1] * 100, "x", color="k", ms=6)
        ax.axhline(80, color="grey", ls="--", lw=.8); ax.set_title(f"25°C, {RATE_LABEL[r]}"); ax.set_xlabel("Equivalent full cycles")
    axes[0].set_ylabel("Capacity left (%)"); axes[0].legend(frameon=False)
    fig.tight_layout(); fig.savefig(FIGURES / "fade_25C.png", dpi=150); plt.close(fig)

    # Cycles to 80%: typical condition life with 95% confidence intervals.
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.4), sharey=False)
    for i, t in enumerate(sorted(condition_ci.temp.unique())):
        ax = axes[i]
        for k, r in enumerate((1, 3, 5)):
            for c, dx in ((100, -.15), (90, .15)):
                row = condition_ci[(condition_ci.temp == t) & (condition_ci.rate == r)
                                   & (condition_ci.cap == c)].iloc[0]
                life = row.typical_life
                ax.bar(k + dx, life, width=.3, color=col[c], alpha=.45,
                       yerr=[[life - row.ci_low], [row.ci_high - life]], capsize=3,
                       ecolor=col[c], label=CAP_LABEL[c] if (i, k) == (0, 0) else None)
        ax.set_xticks([0, 1, 2], ["slow", "medium", "fast"]); ax.set_title(f"{t}°C"); ax.set_xlabel("Charge rate")
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("Cycles until 80% capacity"); axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Battery life by condition (bar = typical life; whisker = 95% confidence interval)")
    fig.tight_layout(); fig.savefig(FIGURES / "life_cap_vs_no_cap.png", dpi=150); plt.close(fig)

    # Fishbone (cause-and-effect) diagram for the Analyze phase
    fig, ax = plt.subplots(figsize=(10, 4.2)); ax.axis("off")
    ax.annotate("", xy=(8.6, 2), xytext=(0.3, 2), arrowprops=dict(arrowstyle="-|>", lw=2))
    ax.text(8.7, 2, "Battery loses\ncapacity early", va="center", fontsize=10, weight="bold")
    bones = [("Charging", ["Charge rate (tested)", "Charge limit 90/100% (tested)"], 1.5, 1),
             ("Environment", ["Temperature 0-40°C (tested)", "Shared temperature bath"], 4.5, 1),
             ("Use pattern", ["Discharge rate (fixed 1C)", "Depth of each cycle"], 7.0, 1),
             ("Cell", ["Cell-to-cell variation", "Cell chemistry NMC/SiO"], 1.5, -1),
             ("Measurement", ["Capacity check every few weeks", "Equipment errors stop tests"], 4.5, -1),
             ("Time", ["Calendar aging between cycles", "Test length limits"], 7.0, -1)]
    for name, causes, x, side in bones:
        ax.plot([x - 1, x], [2 + side * 1.6, 2], color="k", lw=1.2)
        ax.text(x - 1, 2 + side * 1.75, name, ha="center", va="center", weight="bold")
        for n, cause in enumerate(causes):
            h = 1.15 - .5 * n                      # height above/below the spine
            bone_x = x - h / 1.6                   # where the bone is at that height
            ax.plot([bone_x, bone_x + .25], [2 + side * h] * 2, color="k", lw=.8)
            ax.text(bone_x + .3, 2 + side * h, cause, va="center", fontsize=8)
    ax.set_xlim(0, 10); ax.set_ylim(0, 4)
    fig.tight_layout(); fig.savefig(FIGURES / "fishbone.png", dpi=150); plt.close(fig)


def storage_figure(checks):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {10: "#2c7bb6", 50: "#7fbf7b", 90: "#fdae61", 100: "#d7191c"}
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.2), sharey=True)
    for ax, t in zip(axes, sorted(checks.temp.unique())):
        for (q, cell), g in checks[checks.temp == t].groupby(["storage_charge", "cell"]):
            ax.plot(g.days, g.retention * 100, "-", lw=1, color=col[int(q)],
                    label=f"stored at {int(q)}%" if cell.endswith("_1") else None)
        ax.set_title(f"{t}°C"); ax.set_xlabel("Days in storage")
    axes[0].set_ylabel("Capacity left (%)"); axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Storage only (no cycling): capacity lost to time alone, by charge level")
    fig.tight_layout(); fig.savefig(FIGURES / "storage_aging.png", dpi=150); plt.close(fig)


def uncertainty_figures(u):
    """Figures showing every value with its 95% range."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, LogLocator
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    col = {90: "#1f77b4", 100: "#d62728"}
    cycles_fmt = FuncFormatter(lambda v, _: f"{v:,.0f}")

    # Cap gain at every rate and temperature (forest plot)
    p, e = u["pairs"], u["effects"]
    overall = e[e.term == "cap"].iloc[0]
    rows = [(f"{t}°C, {RATE_SHORT[r]}", rr) for (t, r), rr in p.set_index(["temp", "rate"]).iterrows()]
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    for i, (lab, rr) in enumerate(rows):
        y = len(rows) - i
        ax.errorbar(rr.ratio, y, xerr=[[rr.ratio - rr.ci_low], [rr.ci_high - rr.ratio]], fmt="o", color=col[90], capsize=3)
    ax.errorbar(overall.ratio, 0, xerr=[[overall.ratio - overall.ci_low], [overall.ci_high - overall.ratio]],
                fmt="D", color="k", capsize=3)
    ax.set_yticks([len(rows) - i for i in range(len(rows))] + [0], [r[0] for r in rows] + ["All conditions"])
    ax.axvline(1, color="grey", ls="--", lw=.8)
    ax.set_xscale("log"); ax.set_xticks([1, 1.5, 2, 3, 4, 6], ["1×", "1.5×", "2×", "3×", "4×", "6×"])
    ax.minorticks_off()
    ax.set_xlabel("Battery life with 90% cap ÷ without cap (95% range)")
    ax.set_title("Cap gain: right of the dashed line means the cap gave more cycles")
    fig.tight_layout(); fig.savefig(FIGURES / "cap_gain_ci.png", dpi=150); plt.close(fig)

    # Main effects with 95% ranges
    lv = u["levels"]
    names = {"rate": ("Charge rate", lambda v: RATE_SHORT[v]), "cap": ("Charge limit", lambda v: "90% cap" if v == 90 else "no cap"),
             "temp": ("Temperature", lambda v: f"{v}°C")}
    fig, axes = plt.subplots(1, 3, figsize=(9, 3), sharey=True)
    for ax, f in zip(axes, ("rate", "cap", "temp")):
        g = lv[lv.factor == f].sort_values("level", ascending=(f != "cap"))
        x = np.arange(len(g))
        ax.errorbar(x, g.typical_life, yerr=[g.typical_life - g.ci_low, g.ci_high - g.typical_life], fmt="-o", color="#333", capsize=3)
        ax.set_xticks(x, [names[f][1](v) for v in g.level]); ax.set_title(names[f][0])
    axes[0].set_ylabel("Typical cycles until 80%"); axes[0].yaxis.set_major_formatter(cycles_fmt)
    fig.suptitle("Main effects: typical battery life at each level, averaged over the other factors (bars = 95% range)")
    fig.tight_layout(); fig.savefig(FIGURES / "main_effects_ci.png", dpi=150); plt.close(fig)

    # Interaction with 95% ranges (log scale so short and long lives are both readable)
    c = u["cond"]
    tcol = {0: "#2c7bb6", 10: "#5aa9cf", 25: "#fdae61", 40: "#d7191c"}
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, cap in zip(axes, (100, 90)):
        for k, t in enumerate(sorted(c.temp.unique())):
            g = c[(c.temp == t) & (c.cap == cap)].sort_values("rate")
            x = np.arange(3) + (k - 1.5) * .05
            ax.errorbar(x, g.typical_life, yerr=[g.typical_life - g.ci_low, g.ci_high - g.typical_life],
                        fmt="-o", color=tcol[t], capsize=2, label=f"{t}°C")
        ax.set_xticks([0, 1, 2], ["slow", "medium", "fast"]); ax.set_xlabel("Charge rate")
        ax.set_title("No cap (100%)" if cap == 100 else "90% cap"); ax.set_yscale("log")
        ax.yaxis.set_major_locator(LogLocator(subs=(1, 2, 5))); ax.yaxis.set_major_formatter(cycles_fmt)
        ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    axes[0].set_ylabel("Typical cycles until 80% (log scale)"); axes[0].legend(frameon=False, title="Temperature", fontsize=8)
    pv = u["anova"].set_index("term").p
    fig.suptitle("Charge rate matters less when warm (rate × temperature interaction, p "
                 + ("< 0.001" if pv["Temperature x Charge rate"] < .001 else f"= {pv['Temperature x Charge rate']:.3f}")
                 + "; bars = 95% range)")
    fig.tight_layout(); fig.savefig(FIGURES / "interaction_ci.png", dpi=150); plt.close(fig)

    # Yearly wear cost with 95% ranges, 25 C, one cycle per day
    cc = u["cost"][u["cost"].usage_per_day == 1.0]
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    for k, r in enumerate((1, 3, 5)):
        for cap, dx in ((100, -.18), (90, .18)):
            row = cc[(cc.rate == r) & (cc.cap == cap)].iloc[0]
            ax.bar(k + dx, row.cost, width=.34, color=col[cap], alpha=.85, label=("no cap (100%)" if cap == 100 else "90% cap") if k == 0 else None)
            ax.errorbar(k + dx, row.cost, yerr=[[row.cost - row.cost_low], [row.cost_high - row.cost]], color="k", capsize=3)
            ax.text(k + dx, row.cost_high + 1.5, ("≤" if row.lower_bound and cap == 90 else "") + f"${row.cost:.0f}",
                    ha="center", fontsize=8)
    ax.set_xticks([0, 1, 2], [RATE_LABEL[r] for r in (1, 3, 5)])
    ax.set_ylabel("Battery wear cost per year (USD)"); ax.legend(frameon=False)
    ax.set_title(f"25°C, one full charge per day, ${PRICE_USD:.0f} replacement (bars = 95% range)")
    fig.tight_layout(); fig.savefig(FIGURES / "cost_ci.png", dpi=150); plt.close(fig)


# ---------------------------------------------------------------- 5. run
def main():
    verify_download()
    study, checks, used = prepare()
    lives = cell_lives(study, used)
    summary = condition_summary(lives)
    compare = cap_comparison(summary)
    # Same comparison with 70% as the end-of-life point (robustness check only).
    compare70 = cap_comparison(condition_summary(cell_lives(study, used, CHECK_THRESHOLD)))
    compare = compare.merge(compare70[["temp", "rate", "times_longer", "life_90_at_least", "life_100_at_least", "clear", "confirmed", "undecided"]]
                            .rename(columns=lambda c: c if c in ("temp", "rate") else c + "_70"), on=["temp", "rate"])
    storage_checks, storage, storage_cells = storage_aging()
    u = uncertainty_analysis(lives, PRICE_USD, USAGE_PER_DAY)

    TABLES.mkdir(parents=True, exist_ok=True)
    used.to_csv(TABLES / "capacity_checkups.csv", index=False)
    checks[checks.dropped != ""].to_csv(TABLES / "dropped_checkups.csv", index=False)
    lives.to_csv(TABLES / "cell_life.csv", index=False)
    summary.to_csv(TABLES / "condition_life.csv", index=False)
    compare.to_csv(TABLES / "cap_vs_no_cap.csv", index=False)
    storage.to_csv(TABLES / "storage_aging.csv", index=False)
    figures(used, u["cond"])
    storage_figure(storage_checks)

    # How much each number could wobble, and which differences are real.
    u["cond"].to_csv(TABLES / "condition_life_ci.csv", index=False)
    u["pairs"].to_csv(TABLES / "cap_gain_ci.csv", index=False)
    u["effects"].to_csv(TABLES / "effects_ci.csv", index=False)
    u["levels"].to_csv(TABLES / "level_means_ci.csv", index=False)
    u["anova"].to_csv(TABLES / "anova.csv", index=False)
    u["cost"].to_csv(TABLES / "cost_ci.csv", index=False)
    u["sens_pairs"].to_csv(TABLES / "sensitivity_cap_gain_ci.csv", index=False)
    u["sens_effects"].to_csv(TABLES / "sensitivity_effects_ci.csv", index=False)
    store_ci = storage_ci(storage_cells)
    store_ci.to_csv(TABLES / "storage_365d_ci.csv", index=False)
    uncertainty_figures(u)
    # Check-ups are periodic, so each crossing of 80% is only known to lie between two check-ups.
    reached = lives[lives.reached_80]
    gap_share = (reached.first_check_below - reached.last_check_before) / reached.life_cycles

    facts = dict(
        cells=len(study), conditions=int(summary.shape[0]), checkups_used=len(used),
        checkups_dropped_cold=int((checks.dropped == "check-up not at room temperature").sum()),
        checkups_dropped_final=int((checks.dropped == "final check-up after temperature-control failure").sum()),
        cells_reached_80=int(lives.reached_80.sum()), cells_not_reached_80=int((~lives.reached_80).sum()),
        cells_stopped_by_error=int(lives.stopped_by_error.sum()),
        error_stops_uncapped=int((lives.stopped_by_error & (lives.cap == 100)).sum()),
        error_stops_fast=int((lives.stopped_by_error & (lives.rate > 1)).sum()),
        error_stops_before_80=int((lives.stopped_by_error & ~lives.reached_80).sum()),
        error_stops_before_80_uncapped=int((lives.stopped_by_error & ~lives.reached_80 & (lives.cap == 100)).sum()),
        cap_longer_pairs=int(compare.confirmed.sum()), cap_undecided_pairs=int(compare.undecided.sum()),
        cap_shorter_pairs=int((compare.times_longer < 1).sum()), pairs=len(compare),
        cap_clear_pairs=int(compare.clear.sum()),
        cap_times_longer_median=float(compare.times_longer.median()),
        check70_cap_longer_pairs=int(compare.confirmed_70.sum()), check70_cap_undecided_pairs=int(compare.undecided_70.sum()),
        check70_cap_shorter_pairs=int((compare.times_longer_70 < 1).sum()),
        check70_cap_clear_pairs=int(compare.clear_70.sum()),
        check70_cap_times_longer_median=float(compare.times_longer_70.median()),
        check70_cells_reached=int(cell_lives(study, used, CHECK_THRESHOLD).reached_80.sum()),
        initial_capacity_median_Ah=float(used.groupby("cell").capacity_Ah.first().median()),
        lab_months_to_80_1C_25C=[round(float(x) / 30.4, 1) for x in
                                 lives[(lives.temp == 25) & (lives.rate == 3) & lives.reached_80].lab_days.agg(["min", "max"])],
        storage_loss_25C={f"{int(q)}%": {int(d): round(float(v), 1) for d, v in g.set_index("days").capacity_lost_pct.items()}
                          for q, g in storage[storage.temp == 25].groupby("storage_charge")},
        price_usd=PRICE_USD, usage_per_day=USAGE_PER_DAY,
        pooled_sd_log=u["s"], pooled_df=u["df"], sensitivity_pooled_sd_log=u["sens_s"], sensitivity_df=u["sens_df"],
        cells_lower_bound=int((~lives.reached_80).sum()),
        checkup_gap_share_median=float(gap_share.median()))
    (OUT / "results.json").write_text(json.dumps(facts, indent=2) + "\n")
    print(json.dumps(facts, indent=2))
    print(compare.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
