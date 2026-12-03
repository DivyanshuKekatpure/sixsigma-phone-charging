"""Write the final paper (Markdown + Word) from the analysis outputs.

Every number in the text is read from outputs/tables or outputs/results.json, so the
paper never drifts from the analysis. Figures and tables are numbered automatically in
the order they appear, and the build checks that each one appears just before the
paragraph that first mentions it, and that the text contains no em dashes.

Run after scripts.analysis and scripts.diagrams:
    .venv/bin/python -m scripts.paper
"""
import json
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
T = OUT / "tables"
PAPER = OUT / "paper"
TITLE = "How Fast Charging Affects Smartphone Battery Degradation"
AUTHORS = "Daniel Distor, Jonathan Ma, Duc Bui, Divyanshu Kekatpure"
REPO = "https://github.com/DivyanshuKekatpure/sixsigma-phone-charging"
GOAL_CYCLES = 2000
FONT = "Calibri"

f = json.loads((OUT / "results.json").read_text())
cond = pd.read_csv(T / "condition_life_ci.csv").set_index(["temp", "rate", "cap"])
pairs = pd.read_csv(T / "cap_gain_ci.csv").set_index(["temp", "rate"])
eff = pd.read_csv(T / "effects_ci.csv").set_index("comparison")
anova = pd.read_csv(T / "anova.csv").set_index("term")
levels = pd.read_csv(T / "level_means_ci.csv").set_index(["factor", "level"])
cost = pd.read_csv(T / "cost_ci.csv").set_index(["usage_per_day", "rate", "cap"])
sens_pairs = pd.read_csv(T / "sensitivity_cap_gain_ci.csv")
sens_eff = pd.read_csv(T / "sensitivity_effects_ci.csv").set_index("comparison")
store = pd.read_csv(T / "storage_365d_ci.csv").set_index(["temp", "storage_charge"])
cells = pd.read_csv(T / "cell_life.csv")
RATE = {1: "slow", 3: "medium", 5: "fast"}
RATE_C = {1: "1/3C", 3: "1C", 5: "5/3C"}


# ------------------------------------------------------------------ number formatting
def n(x):
    return f"{x:,.0f}"


def pv(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def pcell(p):
    """p-value for a table cell."""
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def x(r):
    return f"{r:.2f}×"


def ci(lo, hi, fmt=n, unit=""):
    return f"95% CI {fmt(lo)}{unit} to {fmt(hi)}{unit}"


def life(t, r, c):
    row = cond.loc[(t, r, c)]
    pre = "at least " if row.censored == 3 else ""
    return f"{pre}{n(row.typical_life)} cycles ({ci(row.ci_low, row.ci_high)})"


def L(t, r, c):
    return cond.loc[(t, r, c)].typical_life


def gain(t, r):
    p = pairs.loc[(t, r)]
    return f"{x(p.ratio)} ({ci(p.ci_low, p.ci_high, lambda v: f'{v:.2f}')}, {pv(p.p)})"


def E(label, field=None):
    e = eff.loc[label]
    if field:
        return e[field]
    return f"{x(e.ratio)} ({ci(e.ci_low, e.ci_high, lambda v: f'{v:.2f}')}, {pv(e.p)})"


def pct_change(r):
    """Ratio as a percent change in words, e.g. 0.58 -> '42% fewer'."""
    return f"{abs(r - 1) * 100:.0f}% {'more' if r > 1 else 'fewer'}"


def level(fct, lv):
    row = levels.loc[(fct, lv)]
    return f"{n(row.typical_life)} ({ci(row.ci_low, row.ci_high)})"


def A(term, field):
    return anova.loc[term][field]


def money(v):
    return f"${v:,.0f}"


def C(u, r, cap, field):
    return cost.loc[(u, r, cap)][field]


def cost_txt(u, r, cap):
    return f"{money(C(u, r, cap, 'cost'))} ({ci(C(u, r, cap, 'cost_low'), C(u, r, cap, 'cost_high'), money)})"


def saving_txt(u, r):
    lo, hi = C(u, r, 90, "saving_low"), C(u, r, 90, "saving_high")
    return f"{money(C(u, r, 90, 'saving'))} ({ci(lo, hi, money)})"


def years_txt(u, r, cap):
    return (f"{C(u, r, cap, 'years'):.1f} years ({ci(C(u, r, cap, 'years_low'), C(u, r, cap, 'years_high'), lambda v: f'{v:.1f}')})")


def st(t, q):
    row = store.loc[(t, q)]
    return f"{row['mean']:.1f}% ({ci(row.ci_low, row.ci_high, lambda v: f'{v:.1f}', '%')})"


# ------------------------------------------------------------------ derived facts used in the text
pooled = f["pooled_sd_log"]
spread_pct = (pow(2.718281828, pooled) - 1) * 100
holm_max = pairs.p_holm.max()
low_pair = pairs.ratio.idxmin()
high_pair = pairs.ratio.idxmax()
sens_max_p = sens_pairs.p.max()
sens_min_ratio = sens_pairs.ratio.min()
inter_share = sum(A(t, "share_of_variation") for t in anova.index if " x " in t) * 100
res_share = A("Cell-to-cell (residual)", "share_of_variation") * 100
base, capped = cond.loc[(25, 3, 100)], cond.loc[(25, 3, 90)]
early = cells[(~cells.reached_80) & cells.stopped_by_error]
survivors = cells[(~cells.reached_80) & ~cells.stopped_by_error]
goal_met = "met" if capped.ci_low >= GOAL_CYCLES else ("reached on average" if capped.typical_life >= GOAL_CYCLES else
                                                        "essentially reached, but not proven")
months = f["lab_months_to_80_1C_25C"]
_ap = [A(t, "p") for t in anova.index if " x " in t]
inter_p_txt = "all p < 0.001" if max(_ap) < 0.001 else f"all p ≤ {max(_ap):.3f}"
_tg = [E(f"90% cap vs no cap, {t}°C", "ratio") for t in (0, 10, 40)]
other_temp_gain = (min(_tg), max(_tg))
lower_bound_list = "; ".join(f"{t}°C {RATE[r]}, {'90% cap' if c == 90 else 'no cap'}"
                             for (t, r, c), row in cond.iterrows() if row.censored > 0)

# Claims the text makes in words; fail the build if the data stop supporting them.
assert (pairs.ratio > 1).all() and (pairs.ci_low > 1).all(), "text says the cap helped in every pair"
assert holm_max < 0.05 and (sens_pairs.p < 0.05).all(), "text says every cap comparison is significant"
assert len(sens_pairs) == len(pairs) and (sens_eff.p < 0.05).sum() >= len(sens_eff) - 1
assert (cost.saving_low.dropna() > 0).all(), "text says every saving interval stays above zero"
assert E("90% cap vs no cap, 25°C", "ratio") < min(_tg), "text says the cap gain was smallest at 25°C"
assert E("90% cap vs no cap, slow charging", "ratio") < E("90% cap vs no cap, medium charging", "ratio") < E("90% cap vs no cap, fast charging", "ratio")
assert L(40, 1, 100) < L(25, 1, 100) and L(40, 5, 100) > L(25, 5, 100), "heat hurt slow, helped fast"
assert store.loc[(25, 90)].ci_high > store.loc[(25, 100)].ci_low, "text says the storage intervals overlap"
assert levels.loc[("temp", 25)].typical_life == levels.xs("temp").typical_life.max(), "text says life was longest at 25°C"
assert f["check70_cap_shorter_pairs"] == 0
assert cond.loc[(0, 5, 100)].censored == 2, "text says two of the three 0°C fast uncapped cells stopped early"


# ------------------------------------------------------------------ references (APA, alphabetical)
REFS = sorted([
    "Apple Inc. (n.d.). Batteries: Service and recycling. Retrieved October 28, 2026, from https://www.apple.com/batteries/service-and-recycling/",
    "Apple Inc. (2025, December 8). About Charge Limit and Optimized Battery Charging on iPhone. Apple Support. https://support.apple.com/108055",
    "Apple Inc. (2026). Buy iPhone 16. Retrieved October 28, 2026, from https://www.apple.com/shop/buy-iphone/iphone-16",
    "Attia, P. M., Bills, A., Brosa Planella, F., Dechent, P., dos Reis, G., Dubarry, M., Gasper, P., Gilchrist, R., Greenbank, S., Howey, D., Liu, O., Khoo, E., Preger, Y., Soni, A., Sripad, S., Stefanopoulou, A. G., & Sulzer, V. (2022). Review: “Knees” in lithium-ion battery aging trajectories. Journal of The Electrochemical Society, 169(6), Article 060517. https://doi.org/10.1149/1945-7111/ac6d13",
    "Attia, P. M., Grover, A., Jin, N., Severson, K. A., Markov, T. M., Liao, Y.-H., Chen, M. H., Cheong, B., Perkins, N., Yang, Z., Herring, P. K., Aykol, M., Harris, S. J., Braatz, R. D., Ermon, S., & Chueh, W. C. (2020). Closed-loop optimization of fast-charging protocols for batteries with machine learning. Nature, 578(7795), 397–402. https://doi.org/10.1038/s41586-020-1994-5",
    "Besli, M. M., Subbaraman, A., Safaei, F. R. P., Johnston, C., Schneider, G., Ravi, N., Christensen, J., Liu, Y., Doeff, M. M., Metzger, M., & Kuppan, S. (2021). A study of model-based protective fast-charging and associated degradation in commercial smartphone cells: Insights on cathode degradation as a result of lithium depositions on the anode. Advanced Energy Materials, 11(12), Article 2003019. https://doi.org/10.1002/aenm.202003019",
    "Burkhardt, M. (2024, September 15). iPhone 16 Pro battery replacements will cost even more than last year. 9to5Mac. https://9to5mac.com/2024/09/15/iphone-16-pro-battery-replacement/",
    "Diao, W., Saxena, S., & Pecht, M. (2019). Accelerated cycle life testing and capacity degradation modeling of LiCoO2-graphite cells. Journal of Power Sources, 435, Article 226830. https://doi.org/10.1016/j.jpowsour.2019.226830",
    "DXOMARK. (2021). How DXOMARK tests the smartphone battery experience. https://www.dxomark.com/how-dxomark-tests-the-smartphone-battery-experience",
    "Edge, J. S., O’Kane, S., Prosser, R., Kirkaldy, N. D., Patel, A. N., Hales, A., Ghosh, A., Ai, W., Chen, J., Yang, J., Li, S., Pang, M.-C., Bravo Diaz, L., Tomaszewska, A., Marzook, M. W., Radhakrishnan, K. N., Wang, H., Patel, Y., Wu, B., & Offer, G. J. (2021). Lithium ion battery degradation: What you need to know. Physical Chemistry Chemical Physics, 23(14), 8200–8221. https://doi.org/10.1039/D1CP00359C",
    "IDC. (2025, January 13). Worldwide smartphone shipments grew 6.4% in 2024, despite macro challenges according to IDC [Press release]. https://www.idc.com/resource-center/press-releases/worldwide-smartphone-shipments-grew-6-4-in-2024-despite-macro-challenges-according-to-idc/",
    "International Telecommunication Union. (2024, March 20). Electronic waste rising five times faster than documented e-waste recycling: UN [Press release]. https://www.itu.int/en/mediacentre/pages/pr-2024-03-20-e-waste-recycling.aspx",
    "Keil, P., & Jossen, A. (2016). Charging protocols for lithium-ion batteries and their impact on cycle life: An experimental study with different 18650 high-power cells. Journal of Energy Storage, 6, 125–141. https://doi.org/10.1016/j.est.2016.02.005",
    "Li, Y., Liu, K., Foley, A. M., Zülke, A., Berecibar, M., Nanini-Maury, E., Van Mierlo, J., & Hoster, H. E. (2019). Data-driven health estimation and lifetime prediction of lithium-ion batteries: A review. Renewable and Sustainable Energy Reviews, 113, Article 109254. https://doi.org/10.1016/j.rser.2019.109254",
    "Liu, Y.-H., & Luo, Y.-F. (2010). Search for an optimal rapid-charging pattern for Li-ion batteries using the Taguchi approach. IEEE Transactions on Industrial Electronics, 57(12), 3963–3971. https://doi.org/10.1109/TIE.2009.2036020",
    "Luh, M., & Blank, T. (2024a). Comprehensive battery aging dataset: Capacity and impedance fade measurements of a lithium-ion NMC/C-SiO cell [Dataset, version 2: result data]. Karlsruhe Institute of Technology. https://doi.org/10.35097/1969",
    "Luh, M., & Blank, T. (2024b). Comprehensive battery aging dataset: Capacity and impedance fade measurements of a lithium-ion NMC/C-SiO cell. Scientific Data, 11, Article 1004. https://doi.org/10.1038/s41597-024-03831-x",
    "Montgomery, D. C. (2017). Design and analysis of experiments (9th ed.). Wiley.",
    "Rodrigues, M.-T. F., Shkrob, I. A., & Colclasure, A. M. (2020). Fast charging of Li-ion cells: Part IV. Temperature effects and “safe lines” to avoid lithium plating. Journal of The Electrochemical Society, 167(12), Article 120538. https://doi.org/10.1149/1945-7111/abb70d",
    "Saxena, S., Hendricks, C., & Pecht, M. (2016). Cycle life testing and modeling of graphite/LiCoO2 cells under different state of charge ranges. Journal of Power Sources, 327, 394–400. https://doi.org/10.1016/j.jpowsour.2016.07.057",
    "Schindler, S., Bauer, M., Cheetamun, H., & Danzer, M. A. (2018). Fast charging of lithium-ion cells: Identification of aging-minimal current profiles using a design of experiment approach and a mechanistic degradation analysis. Journal of Energy Storage, 19, 364–378. https://doi.org/10.1016/j.est.2018.08.002",
    "Severson, K. A., Attia, P. M., Jin, N., Perkins, N., Jiang, B., Yang, Z., Chen, M. H., Aykol, M., Herring, P. K., Fraggedakis, D., Bazant, M. Z., Harris, S. J., Chueh, W. C., & Braatz, R. D. (2019). Data-driven prediction of battery cycle life before capacity degradation. Nature Energy, 4(5), 383–391. https://doi.org/10.1038/s41560-019-0356-8",
    "Su, L., Zhang, J., Wang, C., Zhang, Y., Li, Z., Song, Y., Jin, T., & Ma, Z. (2016). Identifying main factors of capacity fading in lithium ion cells using orthogonal design of experiments. Applied Energy, 163, 201–210. https://doi.org/10.1016/j.apenergy.2015.11.014",
    "Tahir, M. U., Sangwongwanich, A., Stroe, D.-I., & Blaabjerg, F. (2024). Multi-objective optimization for multi-stage constant current charging for Li-ion batteries. Journal of Energy Storage, 86, Article 111313. https://doi.org/10.1016/j.est.2024.111313",
    "Tomaszewska, A., Chu, Z., Feng, X., O’Kane, S., Liu, X., Chen, J., Ji, C., Endler, E., Li, R., Liu, L., Li, Y., Zheng, S., Vetterlein, S., Gao, M., Du, J., Parkes, M., Ouyang, M., Marinescu, M., Offer, G., & Wu, B. (2019). Lithium-ion battery fast charging: A review. eTransportation, 1, Article 100011. https://doi.org/10.1016/j.etran.2019.100011",
    "USB Implementers Forum. (n.d.). USB charger (USB Power Delivery). https://www.usb.org/usb-charger-pd",
    "Waldmann, T., Wilka, M., Kasper, M., Fleischhammer, M., & Wohlfahrt-Mehrens, M. (2014). Temperature dependent ageing mechanisms in lithium-ion batteries: A post-mortem study. Journal of Power Sources, 262, 129–135. https://doi.org/10.1016/j.jpowsour.2014.03.112",
    "Wheelwright, T. (2026, January 1). 2026 cell phone usage stats: Americans check phones 186 times daily. Reviews.org. https://www.reviews.org/mobile/cell-phone-addiction/",
    "Woody, M., Arbabzadeh, M., Lewis, G. M., Keoleian, G. A., & Stefanopoulou, A. (2020). Strategies to limit degradation and maximize Li-ion battery service lifetime: Critical review and guidance for stakeholders. Journal of Energy Storage, 28, Article 101231. https://doi.org/10.1016/j.est.2020.101231",
    "Zeng, Y., Chalise, D., Lubner, S. D., Kaur, S., & Prasher, R. S. (2021). A review of thermal physics and management inside lithium-ion batteries for high energy density and fast charging. Energy Storage Materials, 41, 264–288. https://doi.org/10.1016/j.ensm.2021.06.008",
], key=str.lower)


# ------------------------------------------------------------------ tables built from data
def gap_table():
    return (["Gap in prior work", "Where we see it", "What this project adds"], [
        ["Factors varied one at a time, or at a single temperature", "Keil & Jossen (2016); Saxena et al. (2016); Severson et al. (2019); Attia et al. (2020)",
         "Charge rate, charge limit and temperature crossed in one balanced design (24 conditions)"],
        ["Interactions between factors not estimated", "Su et al. (2016); Liu & Luo (2010); Tahir et al. (2024)",
         "Tests of cap × rate, cap × temperature and rate × temperature, with p-values"],
        ["Charge limit tested only at slow charging", "Saxena et al. (2016)", "The 90% cap tested at slow, medium and fast charging, at four temperatures"],
        ["Cold and heat damage described by mechanism, not as cycle life", "Waldmann et al. (2014); Rodrigues et al. (2020); Zeng et al. (2021)",
         "Measured cycles until 80% capacity at 0, 10, 25 and 40°C"],
        ["Few repeat cells and little reported uncertainty", "Saxena et al. (2016) (two cells per condition)",
         "Three cells per condition, a pooled standard error and 95% confidence intervals on every result"],
        ["Lab results not translated into a cost to the owner", "None of the studies reviewed", "Yearly battery wear cost in dollars, with 95% confidence intervals"],
    ])


def question_table():
    return (["Question", "What it asks", "Section", "Figures", "Tables", "Statistic reported"], [
        ["Q1a", "Does a 90% cap extend battery life, and by how much?", "5.2", "[[F:fade]], [[F:forest]]", "[[T:effects]], [[T:cap]]", "Life ratio, cap ÷ no cap, 95% CI, p-value"],
        ["Q1b", "Does the cap's benefit depend on charge rate or temperature?", "5.2", "[[F:forest]]", "[[T:anova]], [[T:effects]]", "Interaction F-test p-values; cap ratio at each rate and temperature with 95% CI"],
        ["Q1c", "Does the answer hold at a 70% end of life, and for stored batteries?", "5.2", "", "", "Count of pairs; storage loss with 95% CI"],
        ["Q2a", "How much does faster charging shorten battery life?", "5.3", "[[F:main]]", "[[T:effects]]", "Life ratio vs slow charging, 95% CI, p-value"],
        ["Q2b", "Does the effect of charge rate depend on temperature?", "5.3", "[[F:interaction]]", "[[T:anova]], [[T:effects]]", "Interaction p-value; fast ÷ slow ratio at each temperature"],
        ["Q3a", "How does ambient temperature affect battery life?", "5.4", "[[F:main]]", "[[T:effects]]", "Life ratio vs 25°C, 95% CI, p-value"],
        ["Q3b", "Which combination of conditions is most damaging?", "5.4", "[[F:interaction]]", "[[T:anova]]", "Typical life by condition with 95% CI"],
        ["Q4a", "What does battery wear cost an owner each year, with and without the cap?", "6.2", "[[F:costfig]]", "[[T:cost]]", "Dollars per year with 95% CI"],
        ["Q4b", "How does the saving change with how much the phone is used?", "6.2", "", "[[T:cost]]", "Saving at 0.5, 1 and 1.5 cycles per day, 95% CI"],
    ])


def measures_table():
    return (["Variable", "Role", "Unit", "Levels or values", "Where it comes from"], [
        ["Charge rate", "Predictor (tested)", "C-rate", "slow = 1/3C, medium = 1C, fast = 5/3C",
         "KIT test settings: charging current ÷ 3.0 Ah. At constant current a 1C charge fills the cell in about 60 min, so 1/3C takes about 180 min and 5/3C about 36 min; the real time is slightly longer because current tapers near full"],
        ["Charge limit (cap)", "Predictor (tested)", "V (% full)", "4.09 V (about 90%), 4.2 V (100%, no cap)", "KIT test settings: upper charging voltage"],
        ["Ambient temperature", "Predictor (tested)", "°C", "0, 10, 25, 40", "KIT temperature-controlled baths"],
        ["Discharge rate", "Held fixed", "C-rate", "1C (about one hour)", "KIT test settings"],
        ["Capacity", "Measurement", "Ah; % of first check-up", "Every check-up, about every three weeks", "KIT standard check-up: full discharge at 1 A (1/3C) from 4.2 V to 2.5 V, at room temperature"],
        ["Charge throughput", "Measurement", "Equivalent full cycles", "Running total", "KIT check-up records: (Ah charged + Ah discharged) ÷ (2 × 3.0 Ah)"],
        ["Battery life", "Outcome", "Equivalent full cycles", "One value per cell", "Calculated by us: cycles until capacity first falls below 80% of its starting value"],
        ["Stop reason", "Data quality", "Category", "Reached end of life; still running at end; equipment error code", "KIT cell overview spreadsheet"],
    ])


def anova_table():
    rows = []
    for term, r in anova.iterrows():
        label = term.replace(" x ", " × ")
        rows.append([label, f"{int(r.df)}", f"{r.share_of_variation * 100:.1f}%",
                     "" if pd.isna(r.F) else f"{r.F:.1f}", "" if pd.isna(r.p) else pcell(r.p)])
    return (["Source of variation", "df", "Share of total variation", "F", "p-value"], rows)


def effects_table():
    rows = []
    for label, e in eff.iterrows():
        rows.append([e.question, label, x(e.ratio), f"{e.ci_low:.2f} to {e.ci_high:.2f}", pcell(e.p)])
    return (["Question", "Comparison (ratio of typical lives)", "Ratio", "95% CI", "p-value"], rows)


def cap_table():
    rows = []
    for (t, r), p in pairs.iterrows():
        a, b = cond.loc[(t, r, 100)], cond.loc[(t, r, 90)]
        mark = lambda row: ("≥ " if row.censored == 3 else "") + n(row.typical_life) + ("*" if 0 < row.censored < 3 else "")
        rows.append([f"{t}°C", RATE[r], f"{mark(a)} ({n(a.ci_low)} to {n(a.ci_high)})", f"{mark(b)} ({n(b.ci_low)} to {n(b.ci_high)})",
                     x(p.ratio), f"{p.ci_low:.2f} to {p.ci_high:.2f}", pcell(p.p)])
    return (["Temp", "Charge rate", "No cap: typical life (95% CI)", "90% cap: typical life (95% CI)", "Cap gain", "95% CI", "p-value"], rows)


def cost_table():
    rows = []
    for r in (1, 3, 5):
        a, b = cost.loc[(1.0, r, 100)], cost.loc[(1.0, r, 90)]
        rows.append([f"{RATE[r]} ({RATE_C[r]})",
                     f"{a.years:.1f} ({a.years_low:.1f} to {a.years_high:.1f})",
                     ("≥ " if b.lower_bound else "") + f"{b.years:.1f} ({b.years_low:.1f} to {b.years_high:.1f})",
                     f"{money(a.cost)} ({money(a.cost_low)} to {money(a.cost_high)})",
                     ("≤ " if b.lower_bound else "") + f"{money(b.cost)} ({money(b.cost_low)} to {money(b.cost_high)})",
                     ("≥ " if b.lower_bound else "") + f"{money(b.saving)} ({money(b.saving_low)} to {money(b.saving_high)})"])
    return (["Charge rate", "Years lasted, no cap", "Years lasted, 90% cap", "Wear cost per year, no cap", "Wear cost per year, 90% cap", "Saving per year"], rows)


# ------------------------------------------------------------------ the paper, block by block
def H1(t): return ("h1", t)
def H2(t): return ("h2", t)
def P(t): return ("p", t)
def B(*items): return ("bullets", list(items))
def FIG(key, file, cap): return ("fig", key, file, cap)
def TAB(key, cap, spec): return ("table", key, cap, *spec)
def EQ(t, num): return ("eq", t, num)


blocks = [
    ("title", TITLE), ("subtitle", "SYSEN 5300 Six Sigma Course Project"), ("subtitle", AUTHORS),
    FIG("charter", "charter.png", "Project charter: problem, business case, goal, scope and DMAIC timeline on one page. Its content is repeated in more detail in the paper."),

    H1("1. Introduction"),
    H2("1.1 Background and Motivation"),
    P("[[F:charter]] summarizes the project on one page. Smartphone users want the fastest charging with the least battery wear, but phone makers advertise charging speed in watts, not its cost in battery health. Fast charging can cause lithium plating that permanently reduces capacity, and consumers have no independent data to judge this trade-off when choosing a phone or a charging habit."),
    P("The wear builds up one charge at a time. Most owners charge on a fixed routine, often overnight (Woody et al., 2020). At about one full charge a day, a phone goes through about 365 full cycles a year, or about 900 over the 2.5 years Americans typically keep a phone (Wheelwright, 2026). Wear is bad when charging fast in the cold, when the phone is already hot, when charging from empty and when charging to 100%. Without data on this trade-off, owners get less battery life each day and pay for a new battery or a new phone sooner than expected."),
    H2("1.2 Business Case"),
    P("Battery wear has a price for owners. Replacing a worn iPhone battery costs about $99 (Burkhardt, 2024), against $829 for a new iPhone 16 bought from Apple (Apple Inc., 2026). Battery problems are the second most common reason Americans give for wanting a new phone (18% of respondents, after faster performance at 22%; Wheelwright, 2026). The market is large: 1.24 billion smartphones were shipped in 2024 (IDC, 2025)."),
    P("Early replacement also has an environmental cost. Small IT and telecommunication equipment, which includes phones, made up 4.6 million tonnes of e-waste in 2022, and only 22% of it was documented as collected and recycled (International Telecommunication Union, 2024). Manufacturing dominates a phone's carbon footprint, and keeping a phone one more year has been estimated to cut its lifetime emissions by about a third (Woody et al., 2020). For phone makers, battery life is part of the product promise: Apple rates iPhone 15 batteries to keep 80% of their capacity after 1,000 full cycles under ideal conditions (Apple Inc., n.d.)."),
    P("As an illustration of scale, not a forecast: if a default charge cap let just 1% of the phones shipped in one year (about 12.4 million) skip a $99 battery replacement, owners would save about $1.2 billion. Section 6.2 estimates the saving per owner from measured data."),
    H2("1.3 Objectives and Scope"),
    P(f"Our goal is to identify the charging conditions that maximize battery life, measured as full charge cycles until capacity falls below 80% of its starting value. Specifically, we aim to increase battery life for medium-speed charging (1C, a full charge in about an hour) at 25°C from a measured baseline of {n(base.typical_life)} cycles to at least {n(GOAL_CYCLES)} cycles by capping each charge at 90%. Throughout the paper we call the three tested charge rates slow, medium and fast: a full charge in about 3 hours, 1 hour and 36 minutes."),
    P("In scope is published, measured aging data for lithium-ion cells charged under controlled, repeatable conditions: the 72 cycled cells of the Karlsruhe Institute of Technology (KIT) aging dataset (Luh & Blank, 2024a), which vary charge rate, charge limit and ambient temperature in every combination. From these we take measured capacity over time, and we translate the results into a yearly cost for a phone owner. These cells use a nickel-manganese-cobalt (NMC) cathode. The smartphone cells in several studies we review use lithium cobalt oxide (Besli et al., 2021; Saxena et al., 2016), so applying our results to phones is an assumption we state openly."),
    P("Out of scope are studies that do not report the charging protocol or test temperature, wireless and multistage charging, and devices such as laptops and electric vehicles, which see different charging and heat conditions. We do not test phones ourselves; all data come from published sources."),

    H1("2. Literature Review"),
    H2("2.1 Background and Known Problems"),
    P("Lithium-ion batteries power nearly every smartphone, making charging speed an important selling point. However, increasing the charging current can also accelerate battery degradation. Battery aging is usually observed as a loss of capacity or power, but those outcomes begin with physical and chemical changes inside the cell. Edge et al. (2021) separate this process into three levels: internal degradation mechanisms, the changes those mechanisms produce within the cell, and the capacity or power loss eventually experienced by the user. This framework connects charging conditions to measurable battery life."),
    P("One of the most important fast-charging mechanisms is lithium plating. During charging, lithium ions must move into the graphite anode. If they arrive faster than the anode can absorb them, some lithium deposits as metal on the anode surface instead. This removes active lithium and can cause permanent capacity loss. High current and low temperature make plating more likely because cold slows the movement of lithium through the cell (Tomaszewska et al., 2019; Waldmann et al., 2014). Fast charging therefore cannot be judged by charging speed alone: temperature and state of charge also affect whether a given current is damaging."),
    P("Evidence from smartphone-type cells supports this mechanism. Besli et al. (2021) compared fast-charging approaches in commercial lithium cobalt oxide smartphone pouch cells. Cells charged without a protective physics-based algorithm developed lithium deposits that became a major cause of capacity loss. Areas of the cathode opposite those deposits also became less able to absorb lithium. Some activity returned during slow charging, but little recovery occurred at rates closer to normal fast charging. The study shows that charging controls can reduce damage, but also that damage from poorly controlled fast charging may be difficult to reverse."),
    H2("2.2 Customer Needs and Project Process"),
    FIG("voc", "voc_tree.png", "Voice of the Customer tree. Each customer need (left) breaks into requirements (middle) and a measurable performance standard with its target (right)."),
    P("[[F:voc]] turns what phone owners want into things we can measure. Owners have two separate needs that pull against each other: fast charging, and the least battery degradation. Fast charging breaks into two requirements, a short time to full and enough charge each day; we measure them by the KIT charge rates and by the roughly 10% of daily charge a 90% cap gives up. Least degradation breaks into three requirements. Battery health should stay high for years, measured as cycles until capacity falls below 80%, with our 2,000-cycle target and Apple's 1,000-cycle rating as a benchmark. The battery should cope with cold and heat, measured as cycles until 80% at each of four temperatures. And ownership should be cheap, measured as the yearly cost of battery wear in dollars."),
    FIG("sipoc", "sipoc.png", "SIPOC diagram: suppliers, inputs, process, outputs and customers of the project, with the process steps along the bottom."),
    P("[[F:sipoc]] shows the project as a process. KIT supplies the measured battery data, and three outside sources supply the replacement price and market facts. The inputs are the 72 test cells and their capacity check-ups. The process verifies the data, finds each cell's battery life, compares conditions with confidence intervals and converts battery life into a cost. The outputs serve two customers: phone owners choosing charging habits, and phone makers choosing default charge limits."),
    FIG("process", "process_map.png", "Process map of the analysis, including the decision points where data are checked, dropped or marked as lower bounds."),
    P(f"[[F:process]] details the analysis steps and the decisions inside them. The download is checked against the dataset's own checksums. Check-ups not measured at room temperature, or made after the lab's temperature control failed, are dropped and logged ({f['checkups_dropped_cold'] + f['checkups_dropped_final']} in total). For each cell, battery life is the point where capacity crosses 80%; cells that never crossed get a lower bound instead ({f['cells_lower_bound']} cells). Results are then summarized per condition with 95% confidence intervals, compared, checked for sensitivity and converted into a cost."),
    H2("2.3 Charging Rate, Limit, and Temperature"),
    P("Which factors explain and predict how fast a battery wears out? The studies below point to three that a phone owner or maker can control: charging rate, charge limit and temperature. Identifying them, and how each can be measured, is the Measure step of our DMAIC project: it decides which variables we read from the data and which we hold fixed."),
    P("Charging speed is commonly expressed as a C-rate, which relates charging current to battery capacity. A rate of 1C would theoretically charge a battery in about one hour, while higher C-rates shorten that time. Most lithium-ion devices use constant current, constant voltage charging: the battery first receives a fixed current, and the current then tapers after the cell reaches its voltage limit. Keil and Jossen (2016) found that increasing charging current shortened the cycle life of some commercial cells substantially, although the size of the effect depended on cell design. Charging current generally mattered more than discharging current. High current was especially harmful when applied to a fully depleted cell, while reducing current as the battery approached full charge helped limit plating."),
    P("The shape of the charging profile also matters. Schindler et al. (2018) used a designed experiment to compare multistep fast-charging profiles. Their best profile lasted about 850 cycles, compared with about 370 cycles for the worst. Profiles that reduced current during the second half of charging performed best, although Keil and Jossen's (2016) findings show that very high current at the start of an empty battery also requires care. Together, these studies suggest that a single advertised charging wattage does not fully describe battery stress: when the current is applied also matters."),
    P("The charge limit is a separate source of degradation. A battery held near 100% remains at high voltage, which accelerates side reactions that consume active lithium. Saxena et al. (2016) tested commercial lithium cobalt oxide pouch cells across several state-of-charge ranges. After about 800 equivalent full cycles, cells cycled between 20% and 80% retained roughly 8% more capacity than cells cycled from 0% to 100%. Their study used a slow charging rate and only two cells per condition, so it did not establish how charging rate and charge limit interact. Still, manufacturers apply the same principle in practice. Apple's charge-limit and Optimized Battery Charging features reduce the time an iPhone remains fully charged (Apple Inc., 2025). These features address high-voltage exposure rather than fast charging itself."),
    P("Temperature can either intensify or change the dominant aging mechanism. Waldmann et al. (2014) found the slowest aging near 25°C. At high temperatures, cathode breakdown and growth of the solid electrolyte interphase accelerated, while low temperatures increased lithium plating. Cells charged at −20°C degraded much faster than cells charged at 25°C and discharged in the cold, showing that cold charging was the main source of damage. Diao et al. (2019) similarly found that ambient temperature had the largest effect in a factorial study of lithium cobalt oxide pouch cells. Cells reached 10% capacity loss after about 600 cycles at 25°C but after only about 100 cycles at 60°C. Charging more fully caused substantially greater damage at high temperature."),
    P("Fast charging creates a trade-off between cold- and heat-related damage. Rodrigues et al. (2020) mapped combinations of charging rate and temperature that avoided lithium plating. Warmer cells could accept higher currents without plating because lithium moved into the anode more easily, but continued exposure to heat accelerated other chemical reactions. Zeng et al. (2021) reached the same general conclusion in a review of battery thermal physics: the best operating temperature for fast charging may be above room temperature, but the cell must not remain hot enough to accelerate long-term chemical aging. Both studies also illustrate a limitation of applying laboratory findings to phones, which contain tightly packed components and have fewer cooling options than isolated test cells."),
    H2("2.4 Prior Approaches to Measurement"),
    P("Prior studies also provide methods for separating the effects of charging conditions. Su et al. (2016) used an orthogonal design to screen seven operating factors. Charging current explained about 27% of the observed variation in aging rate, followed by charge cutoff voltage at about 25% and ambient temperature at about 11%. The design efficiently ranked the factors, although its highest charging rate was only 1C and it was not built to estimate interactions. Liu and Luo (2010) used a Taguchi design to optimize a multistage charging pattern, while Tahir et al. (2024) applied a similar approach to balance charging time, efficiency and temperature rise. These studies show the value of designed experiments, but their goal was to optimize a sequence of charging currents. The present project instead compares fixed charge rates, charge limits and temperatures in a balanced factorial dataset."),
    P("Lifetime testing is difficult because a cell may need hundreds or thousands of cycles before meaningful wear becomes visible. Severson et al. (2019) predicted total cycle life from data collected during the first 100 cycles, and Attia et al. (2020) combined early-life prediction with Bayesian optimization to identify promising charging protocols much faster than exhaustive testing. These approaches show how experiments can be accelerated, but both used controlled cell tests at a single ambient temperature. Attia et al. (2022) further showed that degradation is often nonlinear: capacity can decline gradually before reaching a knee at which loss accelerates. This makes it important to follow cells to a consistent end-of-life threshold rather than compare only early-cycle capacity loss."),
    P("Measurement practices create another distinction between laboratory cells and consumer phones. USB Power Delivery allows a charger and device to negotiate power, so a charger's rated wattage is a maximum rather than the power the phone necessarily draws (USB Implementers Forum, n.d.). DXOMARK (2021) therefore measures actual voltage, current, charge time and temperature instead of relying only on charger labels or displayed battery percentage. Phone-reported battery health can also accumulate estimation error when it depends on voltage measurements or Coulomb counting (Li et al., 2019). The present study avoids that problem by using standardized capacity check-ups, although its cells are not complete smartphones."),
    H2("2.5 **Research Gap and Contribution**"),
    P("Prior research consistently shows that charge rate, charge limit and temperature affect lithium-ion battery life, but the size of each effect changes with cell chemistry, charging profile and test conditions. Many studies vary one main factor, use a single controlled temperature or optimize a charging algorithm. Others use bare cylindrical or pouch cells rather than finished smartphones. As a result, the literature explains the major mechanisms well but gives less consistent evidence about how user-controllable charging conditions interact within one experimental design."),
    TAB("gap", "Research gaps in the studies reviewed, and what this project adds for each.", gap_table()),
    P("[[T:gap]] lists each gap against the studies where it appears and what this project adds. In short, we measure all three user-controllable factors together, test how they interact, report uncertainty on every result and translate battery life into a cost for the owner."),

    H1("3. Theory: Why Charging Conditions Wear Out a Battery"),
    P("Three mechanisms explain most capacity loss in batteries. First, holding a cell completely full near 4.2 V speeds side reactions that permanently use up lithium, so a 90% charging cap should help. Second, fast charging pushes lithium into the negative electrode faster than it can be absorbed, so some is deposited as metallic lithium and lost (lithium plating). Cold slows absorption and makes plating worse. Third, heat speeds up the slow chemical aging that happens in every cycle. Our three factors, charge limit, charge rate and temperature, each test one of these mechanisms."),
    FIG("fishbone", "fishbone.png", "Fishbone (cause-and-effect) diagram of possible causes of early capacity loss, including those held fixed or not tested."),
    P("[[F:fishbone]] places these mechanisms among all the possible causes of early capacity loss. Charging (rate and limit) and environment (temperature) are the causes we test. Use pattern (discharge rate, depth of each cycle) is held fixed by the experiment. Cell-to-cell variation and measurement timing are sources of noise that we quantify. Time (calendar aging) acts on every cell and is discussed in Section 6.3."),

    H1("*4. Methods*"),
    H2("4.1 Research Questions and Hypotheses"),
    P("Our overall question is how much capping charging at 90% improves battery life, and how that depends on charge rate and ambient temperature. We break it into four numbered questions, which organize the rest of the paper:"),
    B("**Q1. Charge cap.** Q1a: Does a 90% cap extend battery life compared with charging to 100%, and by how much? Q1b: Does the cap's benefit depend on charge rate or temperature? Q1c: Does the answer hold if a battery counts as worn out at 70% instead of 80%, and does a high charge level also wear out batteries that are only stored?",
      "**Q2. Charge rate.** Q2a: How much does faster charging shorten battery life? Q2b: Does the effect of charge rate depend on temperature?",
      "**Q3. Temperature.** Q3a: How does ambient temperature affect battery life? Q3b: Which combination of conditions is most damaging?",
      "**Q4. Cost to the owner.** Q4a: What does battery wear cost a phone owner each year, with and without the cap? Q4b: How does the saving change with how much the phone is used?"),
    P("From the mechanisms in Section 3 we expect: (H1) the cap extends life at every charge rate and temperature, because it avoids the most stressful high-voltage part of every cycle; (H2) faster charging shortens life, and more so in the cold, where lithium plating is worst; (H3) life is longest near 25°C and shorter in both the cold and the heat."),
    TAB("questions", "Research questions and where each is answered: text section, figures, tables and the statistic reported.", question_table()),
    P("[[T:questions]] maps each question to the section, figures and tables that answer it, and to the statistic we report. Each Results subsection restates its question before answering it."),
    H2("4.2 Data"),
    P("All battery data come from one public source:"),
    B("**Source.** Version 2 of the KIT battery aging dataset (Luh & Blank, 2024a), described in a peer-reviewed data paper in Scientific Data (Luh & Blank, 2024b). It was produced by the Karlsruhe Institute of Technology in Germany and is free to use under a CC BY 4.0 license.",
      "**Dates.** Cycling started on October 12, 2022 and ran until late May 2024, when the lab's temperature control failed and testing stopped.",
      "**Cells.** 228 commercial LG INR18650HG2 cells: cylindrical 18650 cells with 3.0 Ah nominal capacity, an NMC cathode and a graphite-silicon oxide anode. KIT chose this cell to represent cells used in electric vehicles. Of the 228 cells, 144 were cycled, 48 were only stored and 36 ran driving profiles.",
      f"**What we use.** The {f['cells']} cycled cells that were all discharged the same way (1C, down to 3.249 V) and differ only in charge rate, charge limit and temperature. We also use the 48 storage-only cells to measure aging from time alone (Q1c).",
      "**Why we trust it.** The data paper documents its equipment and checks: voltage accuracy better than 0.05%, current accuracy typically better than 0.1%, scripted plausibility checks on the result data, and openly reported faults with dates. The three cells of each condition were run on different cycler boards controlled by different computers, so one equipment fault cannot affect a whole condition. We also verified every file against the dataset's checksums before use.",
      f"**Use case.** These are not phone batteries. A phone uses a single flat pouch cell, often with a cobalt-oxide cathode, inside a warm, tightly packed case. We use the KIT cells because, of the public datasets we considered, this is the only one that crosses all three factors with repeat cells. Our results describe how charging conditions wear out a lithium-ion cell; applying the numbers to phones is an assumption (Section 4.6)."),
    P("**What is new compared with the KIT authors.** Luh and Blank (2024b) published the data with a short descriptive summary: for example, that a 90% limit helped at 25°C and especially at 40°C, and that fast charging was harmful at 25°C and below. They did not estimate each factor's effect, test interactions, attach uncertainty or study cost. We are not rehashing their study: we (1) define a battery life for every one of the 72 cells; (2) estimate every main effect and interaction with 95% confidence intervals and p-values; (3) test the cap separately at all 12 rate and temperature pairs; (4) check how sensitive the results are to cells that stopped early; and (5) translate battery life into a cost for a phone owner."),
    H2("4.3 Outcomes and Measurements"),
    TAB("measures", "Variables used from the KIT dataset: the three predictors we test, what is held fixed, what is measured, and the outcome.", measures_table()),
    P(f"[[T:measures]] lists every variable. The outcome is **battery life**: the number of equivalent full cycles until a cell's capacity first falls below 80% of its starting value. One equivalent full cycle means 3.0 Ah charged and 3.0 Ah discharged. Capacity comes from KIT's standard check-up, a full slow discharge done about every three weeks at room temperature. Because checks are periodic, we estimate when each cell crossed 80% with a straight line between the last check above 80% and the first check below it. Cells still above 80% when their test ended get an \"at least\" value (a lower bound). We use {f['checkups_used']} check-ups from {f['cells']} cells. The three predictors are the **charge rate** (slow, medium, fast), the **charge limit** (90% cap or no cap) and the **ambient temperature** (0, 10, 25 or 40°C). Throughout the paper, slow, medium and fast always mean 1/3C, 1C and 5/3C: a full charge in about 3 hours, 1 hour and 36 minutes."),
    H2("4.4 Experimental Design"),
    FIG("design", "study_design.png", "Study design: 3 charge rates × 2 charge limits × 4 temperatures = 24 conditions, with 3 repeat cells in each (72 cells)."),
    P("[[F:design]] shows the experiment. KIT tested every combination of 3 charge rates, 2 charge limits and 4 temperatures, a full 3 × 2 × 4 factorial design with 24 conditions. Each condition has 3 repeat cells, 72 cells in all. Everything else is held the same: all cells are the same model, discharged at 1C and measured with the same check-up. Because the design is balanced and every condition is repeated, we can separate the effect of each factor, test whether factors interact, and estimate how much identical cells differ from each other."),
    H2("4.5 Analysis Approach"),
    P("We follow the Six Sigma DMAIC steps."),
    P("**Define.** Batteries lose capacity too fast. The quality characteristic is the number of cycles until capacity falls below 80%."),
    P(f"**Measure.** We read every capacity check-up for the {f['cells']} KIT cells in the full 3 × 2 × 4 design, three cells per condition, with discharge fixed at 1C."),
    P("**Analyze.** We find each cell's battery life and summarize each condition. We then estimate the effect of each factor and of each combination of factors, with confidence intervals and p-values, and use the fishbone diagram to list causes we did not test."),
    P("**Improve.** We test whether a 90% cap and slower charging extend battery life, and what that is worth to an owner."),
    P("**Control.** To hold the gain we propose a default 90% charge limit for frequent fast-chargers, slower charging when the phone is cold, and field tracking of the share of phones below 80% battery health, comparing users with the cap on and off."),
    P(f"**How we measure uncertainty.** Identical cells in the same condition do not last exactly as long, so every number has some wobble, and we report it rather than hiding it. We use the standard arithmetic of a balanced factorial experiment (Montgomery, 2017). We work with the logarithm of battery life, because the spread between repeat cells grows with life: cells lasting about 2,000 cycles differ by hundreds of cycles, cells lasting about 50 differ by a few. On a log scale the spread is about the same in every condition, so all 24 conditions can share one standard error. The typical life of a condition is then the geometric mean of its 3 cells, and comparisons are ratios, such as \"the cap gave 1.5 times as many cycles\". The pooled spread between repeat cells is {pooled:.3f} on the log scale, meaning cells in the same condition typically differ by about {spread_pct:.0f}%, with {f['pooled_df']} degrees of freedom. From it we compute a 95% confidence interval (CI) for every typical life and every comparison, and a p-value from a t-test for whether a difference is real or could be noise. An analysis of variance (ANOVA) splits the total variation into the share due to each factor, each interaction and cell-to-cell noise. Because we make 12 separate cap comparisons, we also check them with a Holm correction for multiple tests. Finally, we repeat the analysis without the cells that stopped early (Section 5.5), and we carry the confidence intervals through to every cost (Section 6.2)."),
    H2("4.6 Assumptions"),
    B("An 80% capacity threshold defines a worn-out battery. This is an industry convention, not a value from the data; we repeat the main comparison at 70%.",
      f"We drop {f['checkups_dropped_cold']} check-ups measured outside room temperature and the {f['checkups_dropped_final']} measurements from the final check-up, which KIT ran after its temperature control failed. Missing measurements are left missing.",
      "The three cells in each condition are fair repeats. They shared one temperature bath, but each ran on a different cycler board.",
      f"{f['cells_stopped_by_error']} of {f['cells']} cells stopped early on an equipment error code. We keep their measurements up to the error. {f['error_stops_before_80']} of them had not yet reached 80%, so their lives are lower bounds.",
      "Capacity changes in a straight line between two check-ups, so the 80% crossing can be found by drawing a line between them.",
      "The test cells are 3.0 Ah cylindrical cells; applying the results to phone pouch cells is an assumption.",
      "Cells were discharged at 1C (about one hour), while phones usually drain over a day. Slower discharge is gentler, so lab lives are likely shorter than a phone's.",
      "Every few weeks KIT's check-up charged all cells to 100%, including capped ones, so the measured cap benefit may be slightly understated.",
      "A capped battery only fills to about 90% each day. At 80% health, a capped phone holds about 72% of its original full charge, so users may notice wear somewhat sooner than the cycle count suggests."),

    H1("5. Results"),
    H2("5.1 Overview: What Drives Battery Life"),
    FIG("main", "main_effects_ci.png", "Main effects: typical battery life at each level of each factor, averaged over the other two factors. Bars are 95% confidence intervals."),
    P(f"[[F:main]] shows the overall effect of each factor. Averaged over everything else, typical life was {level('rate', 1)} cycles with slow charging, {level('rate', 3)} with medium and {level('rate', 5)} with fast charging. It was {level('cap', 100)} cycles without a cap and {level('cap', 90)} with the 90% cap. By temperature it was {level('temp', 0)} at 0°C, {level('temp', 10)} at 10°C, {level('temp', 25)} at 25°C and {level('temp', 40)} at 40°C. The confidence intervals are narrow compared with the differences between levels, so all three factors clearly matter."),
    TAB("anova", f"Analysis of variance of log battery life ({f['cells']} cells, full 3 × 2 × 4 design). Share of total variation shows how much of the differences between cells each source explains.", anova_table()),
    P(f"[[T:anova]] splits the differences in battery life between the {f['cells']} cells into their sources. **Temperature explains the most ({A('Temperature', 'share_of_variation') * 100:.0f}%), then charge rate ({A('Charge rate', 'share_of_variation') * 100:.0f}%) and the charge cap ({A('Charge limit (cap)', 'share_of_variation') * 100:.0f}%).** Interactions between factors explain another {inter_share:.0f}%, and every one of them is statistically significant ({inter_p_txt}), meaning the effect of one factor depends on the others. Only {res_share:.1f}% is unexplained cell-to-cell noise, which is why the effects can be measured precisely with three cells per condition."),
    TAB("effects", "Main effects and interactions as ratios of typical battery life, with 95% confidence intervals and p-values. A ratio above 1 means longer life; below 1, shorter.", effects_table()),
    P("[[T:effects]] gives the size of each effect, labelled by the question it answers. The following subsections take the questions one at a time."),

    H2("5.2 Q1: Does a 90% Charge Cap Extend Battery Life?"),
    P("**Q1a asks whether a 90% cap extends battery life compared with charging to 100%, and by how much.**"),
    TAB("cap", "Q1a and Q1b: typical battery life (geometric mean of 3 cells, cycles until 80% capacity) without and with the 90% cap, and the cap gain, for every charge rate and temperature. ≥ means all 3 cells were still above 80% (a lower bound); * means 1 or 2 of the 3 lives are lower bounds.", cap_table()),
    P(f"**Yes. Averaged over all conditions, the cap gave {E('90% cap vs no cap (all conditions)')} as many cycles** ([[T:effects]]). [[T:cap]] shows the same result in each of the 12 rate and temperature pairs: the cap gave more cycles in all 12, and the confidence interval for the gain stays above 1 in every pair. After a Holm correction for making 12 comparisons, the largest p-value is {holm_max:.3f}. The gain ranged from {x(pairs.ratio.min())} at {low_pair[0]}°C with {RATE[low_pair[1]]} charging to {x(pairs.ratio.max())} at {high_pair[0]}°C with {RATE[high_pair[1]]} charging. This supports hypothesis H1."),
    FIG("fade", "fade_25C.png", "Measured capacity at 25°C for slow, medium and fast charging; red = no cap, blue = 90% cap. × marks a test stopped by an equipment error; the dashed line is the 80% end of life."),
    P(f"[[F:fade]] shows why at 25°C. Capacity first fades slowly and then drops quickly, the \"knee\" described by Attia et al. (2022), and capped cells reach that knee much later. This matches the high-voltage mechanism in Section 3: stopping at 4.09 V avoids the most stressful part of every cycle. At 25°C with medium charging, the case named in our goal, the cap raised typical life from {life(25, 3, 100)} to {life(25, 3, 90)}, a gain of {gain(25, 3)}. Our target of {n(GOAL_CYCLES)} cycles was {goal_met}: the typical value is {n(capped.typical_life)} cycles and the confidence interval spans the target. With slow charging at 25°C, all three capped cells were still above 80% when testing ended, so their life of {life(25, 1, 90)} is a lower bound and the true gain may be larger."),
    FIG("forest", "cap_gain_ci.png", "Q1a and Q1b: cap gain (life with the 90% cap ÷ life without) for every charge rate and temperature, with 95% confidence intervals. The diamond is the average over all conditions."),
    P(f"**Q1b asks whether the cap's benefit depends on charge rate or temperature. It does.** [[F:forest]] shows that the gain grows with charging speed: {E('90% cap vs no cap, slow charging')} with slow charging, {E('90% cap vs no cap, medium charging')} with medium and {E('90% cap vs no cap, fast charging')} with fast charging (cap × rate interaction, {pv(A('Charge rate x Charge limit (cap)', 'p'))}; [[T:anova]]). The gain also depends on temperature (cap × temperature, {pv(A('Temperature x Charge limit (cap)', 'p'))}): it was smallest at 25°C ({x(E('90% cap vs no cap, 25°C', 'ratio'))}) and {x(other_temp_gain[0])} to {x(other_temp_gain[1])} at 0, 10 and 40°C. So the cap helps most exactly where batteries wear out fastest: fast charging, cold and heat."),
    P(f"**Q1c asks whether the answer holds at a 70% end of life, and for stored batteries.** Using 70% instead of 80% as the end-of-life point gives the same direction: the cap gave more cycles in {f['check70_cap_longer_pairs']} pairs and fewer in {f['check70_cap_shorter_pairs']}, with a typical gain of {f['check70_cap_times_longer_median']:.1f}×. The other {f['check70_cap_undecided_pairs']} pairs cannot be decided, because fewer cells reached 70% before testing ended ({f['check70_cells_reached']} of {f['cells']}). For storage, KIT's unused cells also lost capacity with time alone. After one year at 25°C, cells stored at 90% charge lost {st(25, 90)} of their capacity and cells stored at 100% lost {st(25, 100)}; the intervals overlap, so the data do not show a clear storage benefit from 90% versus 100%. At 40°C, high-charge storage lost {store.loc[(40, 100)]['mean']:.1f}% to {store.loc[(40, 90)]['mean']:.1f}% in a year. The cap's proven benefit is therefore during charging, not storage."),

    H2("5.3 Q2: How Much Does Faster Charging Shorten Battery Life?"),
    P(f"**Q2a asks how much faster charging shortens battery life.** Averaged over all conditions, medium charging gave {E('medium vs slow charging')} the life of slow charging, about {pct_change(E('medium vs slow charging', 'ratio'))} cycles, and fast charging gave {E('fast vs slow charging')}, about {pct_change(E('fast vs slow charging', 'ratio'))} ([[F:main]], [[T:effects]]). This supports the first half of hypothesis H2."),
    FIG("interaction", "interaction_ci.png", "Q2b and Q3b: typical battery life by charge rate at each temperature, without (left) and with (right) the 90% cap, on a log scale. Bars are 95% confidence intervals. Values that include lower-bound lives: " + lower_bound_list + "."),
    P(f"**Q2b asks whether the effect of charge rate depends on temperature. It does, strongly** (rate × temperature interaction, {pv(A('Temperature x Charge rate', 'p'))}; [[T:anova]]). In [[F:interaction]] the lines fall steeply in the cold and are almost flat at 40°C. Going from slow to fast charging cut typical life to {E('fast vs slow charging, 0°C')} at 0°C, {E('fast vs slow charging, 10°C')} at 10°C and {E('fast vs slow charging, 25°C')} at 25°C, but only to {E('fast vs slow charging, 40°C')} at 40°C. This supports the second half of H2: warmth helps lithium enter the electrode, while in the cold fast charging plates metallic lithium instead."),

    H2("5.4 Q3: How Does Temperature Affect Battery Life?"),
    P(f"**Q3a asks how ambient temperature affects battery life.** Life was longest at 25°C. Compared with 25°C, typical life was {E('0°C vs 25°C')} at 0°C, {E('10°C vs 25°C')} at 10°C and {E('40°C vs 25°C')} at 40°C ([[T:effects]]). Both cold and heat shortened life, as hypothesis H3 predicted, but cold was far worse. Heat hurt slow-charged cells but helped fast-charged ones. Without the cap, slow-charged cells lasted {n(L(40, 1, 100))} cycles at 40°C against {n(L(25, 1, 100))} at 25°C, because warmth speeds the slow chemical aging of every cycle; fast-charged cells lasted {n(L(40, 5, 100))} at 40°C against {n(L(25, 5, 100))} at 25°C, because warmth also lets lithium enter the electrode without plating."),
    P(f"**Q3b asks which combination of conditions is most damaging.** Cold plus fast charging without a cap was by far the worst. Uncapped fast-charged cells at 0°C lasted only {life(0, 5, 100)}, and two of the three stopped on errors before reaching 80%, so the true value is somewhat higher but still very short. At 10°C the same charging gave {life(10, 5, 100)} ([[F:interaction]]). Adding the cap at 0°C with fast charging raised life to {life(0, 5, 90)}. The best combination was slow charging with the cap at 25°C, which lasted {life(25, 1, 90)}."),

    H2("5.5 Data Quality and Sensitivity Check"),
    P(f"{f['cells_stopped_by_error']} cells stopped on equipment error codes, marked × in the capacity figures. Errors were uneven: {f['error_stops_uncapped']} were uncapped cells and {f['error_stops_fast']} were charged at medium or fast rates. Most stopped after falling below 80%, which does not affect their measured life. The {f['error_stops_before_80']} that stopped earlier were all uncapped, so we count their lives only as lower bounds, never as failures. Because a lower bound on an uncapped cell could make the cap look better than it is, we repeated every comparison without these {f['error_stops_before_80']} cells. Every cap comparison stayed significant (largest p-value {sens_max_p:.3f}, smallest gain {x(sens_min_ratio)}), and the overall cap gain was {x(sens_eff.loc['90% cap vs no cap (all conditions)'].ratio)} ({ci(sens_eff.loc['90% cap vs no cap (all conditions)'].ci_low, sens_eff.loc['90% cap vs no cap (all conditions)'].ci_high, lambda v: f'{v:.2f}')}) instead of {x(E('90% cap vs no cap (all conditions)', 'ratio'))}. No conclusion changed. The other {len(survivors)} lower bounds are capped cells still running when testing ended; they can only make the cap look worse, so we keep them."),
    P(f"A second, smaller source of uncertainty is timing. Check-ups are a few weeks apart, so each cell's 80% crossing is only known to lie between two check-ups; the median gap is {f['checkup_gap_share_median'] * 100:.0f}% of the cell's life. Our straight-line estimate sits inside that gap, and because the same method is used for every cell, it adds noise to individual lives rather than bias between conditions. That noise is already part of the cell-to-cell spread behind every confidence interval."),

    H1("6. Discussion"),
    H2("6.1 Summary of Findings"),
    P("We answer each research question in turn:"),
    B(f"**Q1a.** A 90% charge cap gave {x(E('90% cap vs no cap (all conditions)', 'ratio'))} as many cycles on average (95% CI {E('90% cap vs no cap (all conditions)', 'ci_low'):.2f} to {E('90% cap vs no cap (all conditions)', 'ci_high'):.2f}), and more cycles in all 12 rate and temperature pairs, each statistically significant.",
      f"**Q1b.** The cap helped most with fast charging ({x(E('90% cap vs no cap, fast charging', 'ratio'))}) and least with slow charging ({x(E('90% cap vs no cap, slow charging', 'ratio'))}), and less at 25°C than in the cold or heat.",
      "**Q1c.** The result is the same with a 70% end of life. In storage, the data show no clear difference between 90% and 100% charge, so the cap's benefit comes during charging.",
      f"**Q2a and Q2b.** Fast charging cut typical life to {x(E('fast vs slow charging', 'ratio'))} of slow charging overall, but the damage depends on temperature: severe in the cold ({x(E('fast vs slow charging, 0°C', 'ratio'))} at 0°C), mild at 40°C ({x(E('fast vs slow charging, 40°C', 'ratio'))}).",
      f"**Q3a and Q3b.** Temperature explained the most variation ({A('Temperature', 'share_of_variation') * 100:.0f}%). Life was longest at 25°C; cold plus fast charging without a cap was the worst combination, consistent with lithium plating.",
      f"**Q4a and Q4b.** For an owner charging once a day at medium speed, the cap saves about {money(C(1.0, 3, 90, 'saving'))} a year; with fast charging, about {money(C(1.0, 5, 90, 'saving'))} (Section 6.2)."),
    H2("6.2 Q4: Financial Impacts for the Phone Owner"),
    P("**Q4a asks what battery wear costs a phone owner each year, with and without the cap. Q4b asks how the saving changes with use.** We take the owner's point of view: the money a consumer spends replacing a worn battery. Phone makers bear related costs through warranties and brand reputation, but we do not estimate those."),
    P("Battery wear costs money because a battery that wears out sooner must be replaced sooner. We spread the replacement price over the time the battery lasts:"),
    EQ("C = P × 365 × u ÷ L", 1),
    P("where C is the yearly wear cost in dollars, P is the replacement price ($99; Burkhardt, 2024), u is the number of full charge cycles the owner uses per day and L is the battery life in cycles from our results. The years a battery lasts are L ÷ (365 × u). For example, a battery that lasts 1,000 cycles, used once a day, is used up at 365/1,000 of a battery per year, which costs about $36 a year. The price is the only input from outside the data. Uncertainty comes from L: we use the low and high ends of its 95% confidence interval to give a range for the years and the cost. The saving is the difference between two costs, and its standard error combines the errors of both conditions."),
    P("We do not know exactly how many full cycles a typical owner uses. Most owners charge on a fixed daily routine, often overnight; one study found 45% of users charge overnight and only 10% use partial charges (Woody et al., 2020). We therefore use one full cycle per day as the main estimate, and show 0.5 cycles per day (lighter users and top-ups) and 1.5 cycles per day (heavy users who also charge during the day) as scenarios."),
    TAB("cost", "Q4a: how long the battery lasts and its yearly wear cost at 25°C, one full cycle per day, $99 replacement, with 95% confidence intervals. ≥ and ≤ mark values based on lower-bound lives (slow charging with the cap).", cost_table()),
    P(f"Our main estimate uses medium (1C) charging, for two reasons. All six cells at 25°C with medium charging wore past 80% before testing ended, so both lives are measured values, not lower bounds. And a full charge in about an hour sits between overnight slow charging and the fastest chargers. At one full charge a day, the battery lasts {years_txt(1.0, 3, 100)} without a cap and {years_txt(1.0, 3, 90)} with one, so the wear cost falls from {cost_txt(1.0, 3, 100)} to {cost_txt(1.0, 3, 90)} a year, a saving of {saving_txt(1.0, 3)} ([[T:cost]])."),
    FIG("costfig", "cost_ci.png", "Q4a: yearly battery wear cost at 25°C, one full cycle per day, without and with the 90% cap. Bars are 95% confidence intervals."),
    P(f"[[F:costfig]] compares all three charge rates. Fast charging shows how large the benefit can be: capping cuts the wear cost from {cost_txt(1.0, 5, 100)} to {cost_txt(1.0, 5, 90)} a year, a saving of {saving_txt(1.0, 5)}. For slow charging the saving is at least {saving_txt(1.0, 1)}, because the capped cells never wore out during testing. For Q4b, the saving scales with use: at medium charging it is {saving_txt(0.5, 3)} at 0.5 cycles per day and {saving_txt(1.5, 3)} at 1.5 cycles per day; at fast charging it is {saving_txt(0.5, 5)} and {saving_txt(1.5, 5)}. In every case the confidence interval for the saving stays above zero. The cap costs nothing to implement as a software setting; its only trade-off is about 10% less charge available each day."),
    H2("6.3 Uncertainty and Limitations"),
    P(f"Every result in this paper carries a 95% confidence interval, and the main ones are precise: identical cells differed by about {spread_pct:.0f}%, while most effects we report are differences of 1.5 times or more. The sensitivity check in Section 5.5 shows that cells which stopped early do not drive any conclusion. The larger uncertainties are about how far lab results carry over to phones, and those are not captured by the confidence intervals:"),
    B(f"**Cell type.** The KIT cells are 3.0 Ah cylindrical cells with an NMC cathode, designed with electric vehicles in mind. Phone batteries are flat pouch cells, often with a different cathode, packed into a warm case.",
      f"**Speed of testing.** The lab cycled cells quickly: medium-charged cells at 25°C reached 80% in {months[0]:.0f} to {months[1]:.0f} months, while a phone needs years for the same number of cycles.",
      f"**Time-based aging.** Batteries also age with time. In one year, KIT cells stored unused at 25°C lost {st(25, 90)} of their capacity at 90% charge and {st(25, 100)} at 100% charge. The years in [[T:cost]] count cycling wear only, so they are upper limits; real batteries will need replacing sooner.",
      "**Repeat cells.** Each condition's three cells shared one temperature bath, so a bath-level problem would affect all three together. Their separate cycler boards limit, but do not remove, this risk.",
      "**Discharge and check-ups.** Discharge was fixed at 1C, and check-ups charged every cell to 100% every few weeks. The first likely shortens lab lives; the second likely understates the cap's benefit."),
    H2("6.4 Recommendations and Control"),
    P("We recommend offering a 90% charge cap as a default, especially for owners who fast-charge, and slowing charging when the phone is cold. To hold the gain (the DMAIC Control step), phone makers could track the share of phones below 80% battery health by age, comparing users with the cap on and off, and confirm the savings on real phone batteries before promising a dollar figure."),

    H1("7. Code and Data Availability"),
    P(f"All analysis code, tables and figures, and the script that writes this paper, are in our public repository ({REPO}). Running one command checks the KIT data against its checksums, rebuilds every number, table and figure in this paper from the raw check-up files, then runs automated tests. The KIT data are available at https://doi.org/10.35097/1969 under a CC BY 4.0 license."),
]


# ------------------------------------------------------------------ numbering and checks
def number_blocks(blocks):
    """Assign Figure/Table numbers in order of appearance and check placement."""
    nums, counters, where = {}, {"fig": 0, "table": 0}, {}
    for i, b in enumerate(blocks):
        if b[0] in ("fig", "table"):
            assert b[1] not in nums, f"duplicate figure/table key '{b[1]}'"
            counters[b[0]] += 1
            nums[b[1]] = ("Figure" if b[0] == "fig" else "Table", counters[b[0]])
            where[b[1]] = i

    def text_of(b):
        if b[0] in ("p", "h1", "h2", "title", "subtitle"):
            return b[1]
        if b[0] == "bullets":
            return " ".join(b[1])
        return ""          # cross-references inside tables (the question map) do not count as a first mention

    first = {}
    for i, b in enumerate(blocks):
        for kind, key in re.findall(r"\[\[([FT]):(\w+)\]\]", text_of(b)):
            first.setdefault(key, i)
    for key, i in where.items():
        assert key in first, f"{nums[key][0]} '{key}' is never mentioned in the text"
        assert first[key] > i, f"{nums[key][0]} '{key}' must come before its first mention"
        between = [b for b in blocks[i + 1:first[key]] if b[0] in ("p", "bullets")]
        assert not between, f"{nums[key][0]} '{key}' is not immediately before its first mention"

    def resolve(s):
        return re.sub(r"\[\[([FT]):(\w+)\]\]", lambda m: f"{nums[m[2]][0]} {nums[m[2]][1]}", s)

    out = []
    for b in blocks:
        if b[0] in ("p", "h1", "h2", "title", "subtitle"):
            out.append((b[0], resolve(b[1])))
        elif b[0] == "bullets":
            out.append(("bullets", [resolve(t) for t in b[1]]))
        elif b[0] == "fig":
            kind, k = nums[b[1]]
            out.append(("fig", b[2], f"{kind} {k}. {resolve(b[3])}"))
        elif b[0] == "table":
            kind, k = nums[b[1]]
            out.append(("table", f"{kind} {k}. {resolve(b[2])}", b[3], [[resolve(c) for c in r] for r in b[4]]))
        else:
            out.append(b)
    return out, nums


# ------------------------------------------------------------------ writers
def md_text(s):
    return s


def write_md(doc, path):
    lines = []
    for b in doc:
        if b[0] == "title":
            lines += [f"# {b[1]}", ""]
        elif b[0] == "subtitle":
            lines += [b[1], ""]
        elif b[0] == "h1":
            lines += [f"## {b[1]}", ""]
        elif b[0] == "h2":
            lines += [f"### {b[1]}", ""]
        elif b[0] == "p":
            lines += [b[1], ""]
        elif b[0] == "bullets":
            lines += [f"- {t}" for t in b[1]] + [""]
        elif b[0] == "eq":
            lines += [f"$$ {b[1]} \\qquad ({b[2]}) $$", ""]
        elif b[0] == "fig":
            lines += [f"![{b[2]}](../figures/{b[1]})", "", f"*{b[2]}*", ""]
        elif b[0] == "table":
            caption, header, rows = b[1:]
            lines += [f"*{caption}*", "", "| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
            lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + [""]
    lines += ["## References", ""] + [r + "\n" for r in REFS]
    path.write_text("\n".join(lines))


def add_rich(par, text, size=None, italic=False):
    """Add text with **bold** and *italic* spans."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part:
            continue
        bold = part.startswith("**")
        it = part.startswith("*") and not bold
        run = par.add_run(part.strip("*") if (bold or it) else part)
        run.bold = bold or None
        run.italic = (it or italic) or None
        run.font.name = FONT
        if size:
            run.font.size = Pt(size)


def set_cell_font(cell, size):
    for par in cell.paragraphs:
        for run in par.runs:
            run.font.name = FONT
            run.font.size = Pt(size)


def keep_table_together(table):
    for i, row in enumerate(table.rows):
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
        if i == 0:
            tr_pr.append(OxmlElement("w:tblHeader"))
        if i < len(table.rows) - 1:
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.keep_with_next = True


def style_document(d):
    for name in ("Normal", "Heading 1", "Heading 2", "Title", "Subtitle", "List Bullet", "Caption"):
        st_ = d.styles[name]
        st_.font.name = FONT
        rpr = st_.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts"); rpr.append(fonts)
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            fonts.set(qn(attr), FONT)
    d.styles["Normal"].font.size = Pt(11)
    for name, size in (("Heading 1", 14), ("Heading 2", 12), ("Title", 20)):
        d.styles[name].font.size = Pt(size)
        d.styles[name].font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)


def write_docx(doc, path):
    d = Document()
    style_document(d)
    for b in doc:
        if b[0] == "title":
            d.add_heading(b[1], 0)
        elif b[0] == "subtitle":
            add_rich(d.add_paragraph(), b[1])
        elif b[0] in ("h1", "h2"):
            h = d.add_heading(level=1 if b[0] == "h1" else 2)
            add_rich(h, b[1])
        elif b[0] == "p":
            add_rich(d.add_paragraph(), b[1])
        elif b[0] == "bullets":
            for t in b[1]:
                add_rich(d.add_paragraph(style="List Bullet"), t)
        elif b[0] == "eq":
            par = d.add_paragraph(); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for part in re.split(r"(\b[CPuL]\b)", b[1]):
                run = par.add_run(part); run.font.name = FONT; run.font.size = Pt(12)
                run.italic = bool(re.fullmatch(r"[CPuL]", part)) or None
            r = par.add_run(f"\t\t({b[2]})"); r.font.name = FONT
        elif b[0] == "fig":
            d.add_picture(str(OUT / "figures" / b[1]), width=Inches(6.3 if b[1] != "charter.png" else 6.0))
            d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            d.paragraphs[-1].paragraph_format.keep_with_next = True
            add_rich(d.add_paragraph(), b[2], size=10, italic=True)
        elif b[0] == "table":
            caption, header, rows = b[1:]
            cap_par = d.add_paragraph(); add_rich(cap_par, caption, size=10, italic=True)
            cap_par.paragraph_format.keep_with_next = True
            t = d.add_table(rows=1, cols=len(header)); t.style = "Light Grid Accent 1"
            for c, h in zip(t.rows[0].cells, header):
                c.text = h; set_cell_font(c, 9)
            for r in rows:
                for c, v in zip(t.add_row().cells, r):
                    c.text = str(v); set_cell_font(c, 9)
            keep_table_together(t)
            d.add_paragraph()
    d.add_heading("References", 1)
    for r in REFS:
        par = d.add_paragraph(); add_rich(par, r)
        par.paragraph_format.left_indent = Inches(0.5); par.paragraph_format.first_line_indent = Inches(-0.5)
    d.save(path)


def all_text(doc):
    parts = []
    for b in doc:
        if b[0] in ("p", "h1", "h2", "title", "subtitle", "eq"):
            parts.append(str(b[1]))
        elif b[0] == "bullets":
            parts += b[1]
        elif b[0] == "fig":
            parts.append(b[2])
        elif b[0] == "table":
            parts.append(b[1]); parts += b[2]; parts += [str(c) for r in b[3] for c in r]
    return "\n".join(parts + REFS)


def main():
    PAPER.mkdir(parents=True, exist_ok=True)
    doc, nums = number_blocks(blocks)
    text = all_text(doc)
    assert "\u2014" not in text, "em dash found in the paper"
    assert "[[" not in text, "unresolved figure/table reference"
    write_md(doc, PAPER / "Final_Report.md")
    write_docx(doc, PAPER / "Final_Report.docx")
    words = len(re.findall(r"\w+", "\n".join(b[1] for b in doc if b[0] == "p")))
    write_changes(PAPER / "number_changes.md")
    print(f"Wrote {PAPER / 'Final_Report.docx'}: {sum(1 for v in nums.values() if v[0] == 'Figure')} figures, "
          f"{sum(1 for v in nums.values() if v[0] == 'Table')} tables, about {words:,} words of body text")


def write_changes(path):
    """Every number that changed from the submitted paper (medians, no uncertainty) to this
    version (geometric means with 95% CIs), generated from the same data so nothing is typed by hand."""
    old = pd.read_csv(T / "condition_life.csv").set_index(["temp", "rate", "cap"])
    old_eff = pd.read_csv(T / "main_effects.csv").set_index(["factor", "level"])
    old_cost = pd.read_csv(T / "cost_per_year.csv").set_index(["usage_per_day", "rate", "cap"])
    old_cmp = pd.read_csv(T / "cap_vs_no_cap.csv")
    L_ = ["# Numbers that changed from the submitted Final Report", "",
          "The submitted paper reported the **median** of the 3 cells in each condition, with no uncertainty. "
          "This version reports the **typical life** (geometric mean of the 3 cells, the average on a log scale) with a "
          "95% confidence interval, as the uncertainty analysis needs. Both are computed from the same 72 cells; "
          "this file is generated by `scripts/paper.py`, so it always matches the data.", "",
          "## Headline numbers in the text", "",
          "| Where | Submitted | Now |", "| --- | --- | --- |"]
    sub = [
        ("Goal baseline (25°C, medium, no cap)", f"{n(old.loc[(25, 3, 100)].median_life)} cycles", life(25, 3, 100)),
        ("25°C, medium, 90% cap (submitted text said \"1088\", a typo for 2,088)", f"{n(old.loc[(25, 3, 90)].median_life)} cycles", life(25, 3, 90)),
        ("Cap gain, typical", f"{old_cmp.times_longer.median():.1f}× (median of 12 ratios)", E("90% cap vs no cap (all conditions)")),
        ("Pairs where the cap gave more cycles", f"{f['cap_longer_pairs']} of 12 (0°C fast undecided)",
         "12 of 12, each with a 95% CI above 1 (0°C fast: two uncapped lives are lower bounds; without them the gain is "
         f"{x(sens_pairs.set_index(['temp', 'rate']).loc[(0, 5)].ratio)}, still significant)"),
    ]
    for fct, lv, label in [("rate", 1, "slow"), ("rate", 3, "medium"), ("rate", 5, "fast"), ("temp", 0, "0°C"), ("temp", 10, "10°C"),
                           ("temp", 25, "25°C"), ("temp", 40, "40°C")]:
        sub.append((f"Main effect, {label}", f"{n(old_eff.loc[(fct, lv)].median_life)} cycles (median of all cells)",
                    f"{level(fct, lv)} cycles (typical life, averaged over the other factors)"))
    for r in (1, 3, 5):
        for cap in (100, 90):
            o = old_cost.loc[(1.0, r, cap)]
            sub.append((f"Wear cost per year, {RATE[r]}, {'90% cap' if cap == 90 else 'no cap'}", money(o.cost_per_year), cost_txt(1.0, r, cap)))
            sub.append((f"Years lasted, {RATE[r]}, {'90% cap' if cap == 90 else 'no cap'}", f"{o.battery_years:.1f}", years_txt(1.0, r, cap)))
        sub.append((f"Saving per year, {RATE[r]}", money(old_cost.loc[(1.0, r, 90)].saving_per_year_vs_no_cap), saving_txt(1.0, r)))
    sub.append(("Storage loss, 1 year at 25°C, 90% / 100% charge", "8.5% / 9.6% (median)", f"{st(25, 90)} / {st(25, 100)} (mean)"))
    L_ += [f"| {a} | {b} | {c} |" for a, b, c in sub]
    L_ += ["", "## Every condition (cycles until 80%)", "", "| Temp | Rate | Cap | Submitted median | Now: typical life (95% CI) |", "| --- | --- | --- | --- | --- |"]
    for (t, r, c), row in cond.iterrows():
        o = old.loc[(t, r, c)]
        L_.append(f"| {t}°C | {RATE[r]} | {'90%' if c == 90 else 'none'} | {'≥ ' if o.at_least else ''}{n(o.median_life)} | "
                  f"{n(row.typical_life)} ({n(row.ci_low)} to {n(row.ci_high)}){' *' if row.censored else ''} |")
    L_ += ["", "\\* includes lower-bound lives.", "",
           "Unchanged: counts of cells, check-ups and error stops, the 70% robustness counts, the $99 price, and the usage scenarios."]
    path.write_text("\n".join(L_) + "\n")


if __name__ == "__main__":
    main()
