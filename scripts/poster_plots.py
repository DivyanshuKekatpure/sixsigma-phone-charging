"""Draw the two poster/app figures with plotnine (ggplot for Python).

Reads the uncertainty tables made by scripts/analysis.py and writes:
  outputs/figures/poster_cap_gain.png       life ratio with 90% cap, per condition, 95% CI
  outputs/figures/poster_life_by_rate.png   typical cycles to 80% by charge rate and temperature, 95% CI

Run: python scripts/poster_plots.py   (needs plotnine, see requirements.txt)
"""
from pathlib import Path

import pandas as pd
from plotnine import (
    aes, element_blank, element_text, facet_wrap, geom_errorbar, geom_errorbarh,
    geom_line, geom_point, geom_vline, ggplot, labs, position_dodge,
    scale_color_manual, scale_x_log10, scale_y_log10, theme, theme_minimal,
)

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
FIGS = ROOT / "outputs" / "figures"

RATE = {1: "Slow (~3 h)", 3: "Medium (~1 h)", 5: "Fast (~36 min)"}
TEMP_COLORS = {"0°C": "#257de0", "10°C": "#00a888", "25°C": "#d28e05", "40°C": "#e0393a"}

BASE = theme_minimal(base_size=18) + theme(
    figure_size=(11, 6.8),
    plot_title=element_text(weight="bold", size=22),
    plot_subtitle=element_text(size=16, color="#4a5670"),
    plot_caption=element_text(size=13, color="#6b7591"),
    legend_position="top",
    legend_title=element_text(weight="bold"),
    panel_grid_minor=element_blank(),
    strip_text=element_text(weight="bold", size=17),
)


def cap_gain():
    d = pd.read_csv(TABLES / "cap_gain_ci.csv")
    eff = pd.read_csv(TABLES / "effects_ci.csv")
    overall = eff.loc[eff.question == "Q1a"].iloc[0]
    d["Temperature"] = d.temp.astype(str) + "°C"
    d["label"] = d.rate.map(RATE) + ", " + d["Temperature"]
    order = [f"{RATE[r]}, {t}°C" for r in (5, 3, 1) for t in (40, 25, 10, 0)]
    d["label"] = pd.Categorical(d.label, categories=order[::-1])
    d["Temperature"] = pd.Categorical(d.Temperature, categories=list(TEMP_COLORS))
    p = (
        ggplot(d, aes(x="ratio", y="label", color="Temperature"))
        + geom_vline(xintercept=1, linetype="dashed", color="#888888")
        + geom_vline(xintercept=overall.ratio, color="#2f6bff", size=1, alpha=0.6)
        + geom_errorbarh(aes(xmin="ci_low", xmax="ci_high"), height=0.3, size=1.1)
        + geom_point(size=4)
        + scale_x_log10(breaks=[1, 1.5, 2, 3, 4, 6], labels=["1×", "1.5×", "2×", "3×", "4×", "6×"])
        + scale_color_manual(values=TEMP_COLORS)
        + labs(
            title="90% cap vs charging to 100%: more cycles every time",
            subtitle=f"Each dot: how many times more cycles the 90% battery lasted than the 100% one.\nRight of the dashed 1× line = the cap helped. Overall {overall.ratio:.2f}× (95% CI {overall.ci_low:.2f} to {overall.ci_high:.2f}, blue line)",
            x="Cycles with 90% cap ÷ cycles charging to 100% (log scale, 95% CI)",
            y="", color="Temperature",
            caption="Cycles = full charges before the battery drops to 80% capacity. KIT data, 72 cells.",
        )
        + BASE
    )
    p.save(FIGS / "poster_cap_gain.png", dpi=200, verbose=False)


def life_by_rate():
    d = pd.read_csv(TABLES / "condition_life_ci.csv")
    d["Temperature"] = pd.Categorical(d.temp.astype(str) + "°C", categories=list(TEMP_COLORS))
    d["Charge rate"] = pd.Categorical(d.rate.map(RATE), categories=list(RATE.values()))
    d["limit"] = pd.Categorical(d.cap.map({100: "No cap (100%)", 90: "90% cap"}),
                                       categories=["No cap (100%)", "90% cap"])
    dodge = position_dodge(width=0.25)
    p = (
        ggplot(d, aes(x="Charge rate", y="typical_life", color="Temperature", group="Temperature"))
        + geom_line(position=dodge, size=1.1)
        + geom_errorbar(aes(ymin="ci_low", ymax="ci_high"), width=0.15, position=dodge, size=0.9)
        + geom_point(position=dodge, size=3.5)
        + facet_wrap("limit")
        + scale_y_log10(breaks=[50, 100, 200, 500, 1000, 2000, 4000],
                        labels=["50", "100", "200", "500", "1,000", "2,000", "4,000"])
        + scale_color_manual(values=TEMP_COLORS)
        + labs(
            title="Cold plus fast charging wears batteries out fastest",
            subtitle="Fast vs slow charging: 0.13× the cycles at 0°C, but 0.69× at 40°C",
            x="Charging speed (time for a full charge)", y="Cycles until worn out (log scale)", color="Temperature",
            caption="Points: geometric mean of 3 cells. Bars: 95% CI.",
        )
        + BASE
    )
    p.save(FIGS / "poster_life_by_rate.png", dpi=200, verbose=False)


if __name__ == "__main__":
    cap_gain()
    life_by_rate()
    print("wrote poster_cap_gain.png and poster_life_by_rate.png")
