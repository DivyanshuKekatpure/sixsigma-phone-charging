"""Draw the paper's non-data diagrams: project charter, Voice of the Customer tree,
SIPOC, process map and study design. Content only restates the paper and the KIT
design; numbers come from outputs/results.json and outputs/tables so they never drift.

Run after scripts.analysis:  .venv/bin/python -m scripts.diagrams
"""
import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
FIG = OUT / "figures"
BLUE, DARK, LIGHT, GREY, RED = "#1f4e79", "#2e75b6", "#deebf7", "#595959", "#c00000"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})


def box(ax, x, y, w, h, text, fc=LIGHT, ec=DARK, size=9, weight="normal", color="black", wrap=None, round_=True, align="center"):
    style = "round,pad=0.01,rounding_size=0.08" if round_ else "square,pad=0.01"
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fc, ec=ec, lw=1.2))
    if wrap:
        text = "\n".join(textwrap.fill(t, wrap) if t else "" for t in text.split("\n"))
    tx = x + w / 2 if align == "center" else x + 0.08
    ax.text(tx, y + h / 2, text, ha=align, va="center", fontsize=size, weight=weight, color=color, linespacing=1.25)


def arrow(ax, x0, y0, x1, y1, text=None, color=GREY):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.3))
    if text:
        ax.text((x0 + x1) / 2 + .05, (y0 + y1) / 2 + .05, text, fontsize=8, color=color)


def canvas(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, xmax); ax.set_ylim(0, ymax); ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def facts():
    f = json.loads((OUT / "results.json").read_text())
    cond = pd.read_csv(OUT / "tables" / "condition_life_ci.csv").set_index(["temp", "rate", "cap"])
    return f, cond


# ------------------------------------------------------------------ charter
def charter(goal_from, goal_to):
    fig, ax = canvas(8.5, 10.6, 10, 12.6)
    ax.add_patch(Rectangle((0, 11.75), 10, .85, fc=BLUE, ec=BLUE))
    ax.text(.2, 12.17, "Project Charter: How Fast Charging Affects Smartphone Battery Degradation",
            color="white", weight="bold", fontsize=10.5, va="center")
    cells = [
        ((0, 10.35, 10, 1.3), "Team",
         "Divyanshu Kekatpure (project leader) · Jonathan Ma (modeller) · Daniel Distor (analyst) · Duc Bui (data researcher). "
         "SYSEN 5300 Six Sigma, Team F."),
        ((0, 7.2, 4.95, 3.05), "Problem statement",
         "Phone makers advertise charging speed in watts, not its cost in battery health. Fast charging, cold and charging to 100% "
         "all wear batteries out sooner, and owners have no independent numbers to judge the trade-off. Most owners charge "
         "on a daily routine, so the wear builds up over the roughly 2.5 years Americans keep a phone."),
        ((5.05, 7.2, 4.95, 3.05), "Business case (owner's view)",
         "1.24 billion smartphones shipped in 2024 (IDC, 2025). A worn battery costs about $99 to replace versus $829 for a new "
         "iPhone 16. 18% of US owners name battery problems as a reason to upgrade (Reviews.org, 2026). Small IT and phone "
         "e-waste reached 4.6 Mt in 2022, with only 22% documented as recycled (ITU, 2024)."),
        ((0, 4.75, 4.95, 2.35), "Goal statement",
         f"Increase battery life (full cycles until capacity falls below 80%) for medium-speed charging at 25°C from a baseline "
         f"of {goal_from:,.0f} cycles to at least {goal_to:,.0f} cycles by applying a 90% charge cap, and identify the "
         "charging conditions that maximize battery life, by December 2026."),
        ((5.05, 4.75, 4.95, 2.35), "Scope",
         "In: the 72 cycled lithium-ion cells of the KIT aging dataset (3 charge rates × 2 charge limits × 4 temperatures), "
         "their measured capacity, and a consumer cost estimate. Out: other chemistries, wireless and multistage charging, "
         "laptops and EVs, and testing real phones."),
    ]
    for (x, y, w, h), head, body in cells:
        ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=DARK, lw=1.2))
        ax.add_patch(Rectangle((x, y + h - .42), w, .42, fc=LIGHT, ec=DARK, lw=1.2))
        ax.text(x + .12, y + h - .21, head, weight="bold", va="center", color=BLUE)
        width = int(w * 9.4)
        ax.text(x + .12, y + h - .55, textwrap.fill(body, width), va="top", fontsize=8.6, linespacing=1.3)
    # timeline
    ax.add_patch(Rectangle((0, 0), 10, 4.65, fc="white", ec=DARK, lw=1.2))
    ax.add_patch(Rectangle((0, 4.23), 10, .42, fc=LIGHT, ec=DARK, lw=1.2))
    ax.text(.12, 4.44, "Timeline (DMAIC)", weight="bold", va="center", color=BLUE)
    phases = [("Define", "Scope, goal, customer needs (VoC, SIPOC)", "Sep 25, 2026"),
              ("Measure", "Choose and verify the KIT dataset; read every capacity check-up", "Oct 2, 2026"),
              ("Analyze", "Battery life per cell; effects with 95% ranges and p-values", "Oct 9, 2026"),
              ("Improve", "Test a 90% cap and slower charging; cost to the owner", "Oct 16, 2026"),
              ("Control", "Default-cap policy and field tracking plan", "Oct 23, 2026")]
    ax.text(.2, 3.9, "Phase", weight="bold"); ax.text(1.6, 3.9, "Tasks", weight="bold"); ax.text(8.1, 3.9, "Planned date", weight="bold")
    for i, (p, task, date) in enumerate(phases):
        y = 3.35 - i * .7
        ax.add_patch(FancyBboxPatch((.15, y - .22), 1.25, .44, boxstyle="round,pad=0.01,rounding_size=0.08", fc=DARK, ec=DARK))
        ax.text(.775, y, p, color="white", ha="center", va="center", weight="bold", fontsize=8.6)
        ax.text(1.6, y, task, va="center", fontsize=8.6); ax.text(8.1, y, date, va="center", fontsize=8.6)
    save(fig, "charter.png")


# ------------------------------------------------------------------ Voice of the Customer
def voc(goal_to):
    fig, ax = canvas(10.5, 6.4, 14, 8.3)
    for x, w, t in ((0, 2.6, "Customer need"), (3.1, 3.2, "Customer requirement"), (6.8, 7.2, "Performance standard (measure and target)")):
        ax.text(x + w / 2, 8.05, t, ha="center", weight="bold", color=BLUE, fontsize=10)
    needs = [("Fast charging", 6.1), ("Least battery\ndegradation", 2.3)]
    reqs = [("Charges fast", 7.3, 0), ("Enough charge\neach day", 5.4, 0),
            ("Battery health stays\nhigh for years", 3.6, 1), ("Copes with cold\nand heat", 2.1, 1), ("Low cost of\nownership", .6, 1)]
    stds = [("Time to full: slow ≈ 3 h, medium ≈ 1 h, fast ≈ 36 min (KIT charge rates)", 7.3),
            ("Charge available each day: a 90% cap gives about 10% less", 5.4),
            (f"Cycles until capacity falls below 80%. Target: at least {goal_to:,.0f} cycles at 25°C, medium charging, with the cap", 4.05),
            ("Benchmark: 80% capacity after 1,000 full cycles (Apple's iPhone 15 rating)", 3.15),
            ("Cycles until 80% measured at 0, 10, 25 and 40°C, compared with the same 1,000-cycle benchmark", 2.1),
            ("Battery wear cost to the owner, USD per year, with a 95% range", .6)]
    links = {0: [0], 1: [1], 2: [2, 3], 3: [4], 4: [5]}
    for t, y in needs:
        box(ax, 0, y - .55, 2.6, 1.1, t, fc=DARK, ec=DARK, color="white", weight="bold", size=10)
    for i, (t, y, n) in enumerate(reqs):
        box(ax, 3.1, y - .38, 3.2, .76, t, size=9)
        ax.plot([2.6, 3.1], [needs[n][1], y], color=GREY, lw=1)
        for j in links[i]:
            ax.plot([6.3, 6.8], [y, stds[j][1]], color=GREY, lw=1)
    for t, y in stds:
        box(ax, 6.8, y - .38, 7.2, .76, t, fc="white", size=8.4, wrap=66, align="left")
    save(fig, "voc_tree.png")


# ------------------------------------------------------------------ SIPOC
def sipoc():
    cols = [("Suppliers", ["Karlsruhe Institute of Technology (KIT): Luh & Blank (2024) aging dataset",
                           "9to5Mac (battery price)", "IDC, ITU, Reviews.org (market facts)"]),
            ("Inputs", ["72 cycled cells: 3 charge rates × 2 charge limits × 4 temperatures",
                        "Capacity check-ups", "Charge throughput", "Stop reasons", "48 storage-only cells"]),
            ("Process", ["Verify data", "Find each cell's life", "Compare conditions with 95% ranges", "Cost to the owner"]),
            ("Outputs", ["Cycles until 80% for every cell", "Cap gain with 95% range and p-value",
                         "Main effects and interactions", "Yearly wear cost with 95% range"]),
            ("Customers", ["Smartphone owners choosing charging habits", "Phone makers setting default charge limits"])]
    fig, ax = canvas(11, 4.6, 15, 6.2)
    w, gap = 2.8, .25
    for i, (head, items) in enumerate(cols):
        x = i * (w + gap)
        box(ax, x, 5.2, w, .75, head, fc=DARK, ec=DARK, color="white", weight="bold", size=11)
        body = "\n".join(textwrap.fill("• " + it, 27, subsequent_indent="   ") for it in items)
        ax.add_patch(FancyBboxPatch((x, 1.55), w, 3.45, boxstyle="round,pad=0.01,rounding_size=0.08", fc=LIGHT, ec=DARK, lw=1.2))
        ax.text(x + .12, 4.85, body, va="top", fontsize=8, linespacing=1.3)
        if i < len(cols) - 1:
            arrow(ax, x + w + .02, 3.3, x + w + gap - .02, 3.3, color=DARK)
    steps = ["Download and\nverify data", "Select the\n72 test cells", "Read capacity\ncheck-ups", "Find cycles\nto 80%",
             "Compare with\n95% ranges", "Calculate\nwear cost", "Report"]
    sw = 15 / len(steps)
    for k, s in enumerate(steps):
        x = k * sw
        ax.add_patch(Polygon([(x, .1), (x + sw - .3, .1), (x + sw - .05, .7), (x + sw - .3, 1.3), (x, 1.3), (x + .25, .7)],
                             closed=True, fc="white" if k % 2 else LIGHT, ec=DARK, lw=1.2))
        ax.text(x + sw / 2, .7, s, ha="center", va="center", fontsize=8.2)
    ax.text(0, 1.38, "Process steps", fontsize=8.5, color=BLUE, weight="bold")
    save(fig, "sipoc.png")


# ------------------------------------------------------------------ process map
def process_map(f):
    fig, ax = canvas(12, 4.4, 17, 6.4)

    def diamond(x, y, text):
        ax.add_patch(Polygon([(x, y + .75), (x + 1.3, y), (x, y - .75), (x - 1.3, y)], closed=True, fc="#fff2cc", ec="#bf9000", lw=1.2))
        ax.text(x, y, text, ha="center", va="center", fontsize=8)

    top, bot = 4.9, 1.6
    box(ax, 0, top - .5, 2.2, 1.0, "Download KIT\nresult data", fc=DARK, color="white", weight="bold", size=8)
    arrow(ax, 2.2, top, 2.9, top); diamond(4.2, top, "Checksums\nmatch?")
    ax.text(4.2, top + 1.0, "no: download again", ha="center", fontsize=7.5, color=RED)
    arrow(ax, 5.5, top, 6.1, top, "yes"); box(ax, 6.1, top - .5, 2.3, 1.0, "Select 72 cycled cells\n(3 × 2 × 4 design,\n3 cells each)", size=8)
    arrow(ax, 8.4, top, 9.0, top); diamond(10.3, top, "Check-up at room\ntemperature, before\ncontrol failure?")
    ax.text(10.3, top + 1.0, f"no: drop and log it ({f['checkups_dropped_cold'] + f['checkups_dropped_final']} dropped)", ha="center", fontsize=7.5, color=RED)
    arrow(ax, 11.6, top, 12.2, top, "yes"); box(ax, 12.2, top - .5, 2.4, 1.0, "Capacity relative to\nfirst check-up", size=8)
    arrow(ax, 13.4, top - .5, 13.4, bot + .75)
    diamond(13.4, bot, "Fell below\n80%?")
    ax.text(14.75, bot - .35, f"no: life is a\nlower bound ({f['cells_lower_bound']})", fontsize=7.5, color=RED)
    arrow(ax, 12.1, bot, 11.2, bot, "yes"); box(ax, 8.7, bot - .5, 2.5, 1.0, "Life = straight line\nbetween the checks\neither side of 80%", size=8)
    arrow(ax, 8.7, bot, 8.1, bot); box(ax, 5.6, bot - .5, 2.5, 1.0, "Typical life per condition\nand 95% range\n(pooled spread)", size=8)
    arrow(ax, 5.6, bot, 5.0, bot); box(ax, 2.5, bot - .5, 2.5, 1.0, "Compare: cap gain,\nmain effects, ANOVA,\nsensitivity check", size=8)
    arrow(ax, 2.5, bot, 1.9, bot); box(ax, 0, bot - .5, 1.9, 1.0, "Cost to owner\nwith 95% range\n→ report", fc=DARK, color="white", weight="bold", size=8)
    save(fig, "process_map.png")


# ------------------------------------------------------------------ study design
def study_design(f):
    fig, ax = canvas(10, 5.6, 14, 7.6)
    temps, rates = (0, 10, 25, 40), [(1, "slow\n1/3C ≈ 3 h to full"), (3, "medium\n1C ≈ 1 h"), (5, "fast\n5/3C ≈ 36 min")]
    x0, y0, cw, ch = 2.2, .4, 3.2, 1.45
    ax.text(x0 + 1.5 * cw, 7.3, "Charge rate", ha="center", weight="bold", color=BLUE, fontsize=10)
    ax.text(.3, y0 + 2 * ch, "Temperature", rotation=90, va="center", weight="bold", color=BLUE, fontsize=10)
    for j, (_, lab) in enumerate(rates):
        ax.text(x0 + j * cw + cw / 2, 6.6, lab, ha="center", va="center", fontsize=8.6)
    for i, t in enumerate(temps[::-1]):
        y = y0 + i * ch
        ax.text(x0 - .25, y + ch / 2, f"{t}°C", ha="right", va="center", fontsize=9)
        for j in range(3):
            x = x0 + j * cw
            ax.add_patch(Rectangle((x, y), cw, ch, fc="white", ec=GREY, lw=.8))
            for k, (cap, colr) in enumerate(((100, "#d62728"), (90, "#1f77b4"))):
                for n in range(3):
                    cx = x + .25 + k * 1.55 + n * .42
                    ax.add_patch(FancyBboxPatch((cx, y + .35), .28, .75, boxstyle="round,pad=0.0,rounding_size=0.05", fc=colr, ec=colr, alpha=.85))
                    ax.add_patch(Rectangle((cx + .09, y + 1.1), .1, .07, fc=colr, ec=colr))
                ax.text(x + .25 + k * 1.55 + .63, y + .15, "no cap" if cap == 100 else "90% cap", ha="center", fontsize=6.8)
    notes = ["72 cells (LG INR18650HG2,", "3.0 Ah cylindrical)", "", "24 conditions,", "3 repeat cells each", "",
             "Same for every cell:", "discharge at 1C,", "capacity check-up", "about every 3 weeks", "at 25°C", "",
             "Outcome: full cycles until", "capacity < 80% of start", "",
             f"{f['cells_lower_bound']} cells did not reach 80%:", "their life is a lower bound"]
    ax.text(12.0, 6.6, "\n".join(notes), va="top", fontsize=8.2, linespacing=1.3)
    save(fig, "study_design.png")


def main(goal_to=2000):
    FIG.mkdir(parents=True, exist_ok=True)
    f, cond = facts()
    baseline = cond.loc[(25, 3, 100)].typical_life
    charter(baseline, goal_to)
    voc(goal_to)
    sipoc()
    process_map(f)
    study_design(f)


if __name__ == "__main__":
    main()
