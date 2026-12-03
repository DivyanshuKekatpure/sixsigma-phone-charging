# Project guide: battery charging and degradation

This guide explains the ideas behind the project and walks through it as a Six Sigma DMAIC project. The numbers live in the reports (`outputs/reports/`) and tables (`outputs/tables/`), which are generated from the data, so this guide describes rather than repeats them.

## Key concepts

**Capacity.** How much charge a battery can hold, measured in ampere-hours (Ah). The KIT cells are rated at 3.0 Ah. As a battery ages, its capacity shrinks. That shrinking is the "degradation" we study.

**Capacity left (state of health).** Today's capacity divided by the capacity when new. A battery at 85% holds 85% of what it held at the start.

**End of life at 80%.** By common industry convention, a battery is worn out once it falls below 80% of its starting capacity. Phone makers use the same rule for battery-health warnings. It is a definition we choose; the KIT data does not set it.

**Equivalent full cycle.** One full charge plus one full discharge of the rated 3 Ah. Two half charges count as one cycle. Counting cycles this way lets us compare cells that were cycled differently.

**Charge rate (C-rate).** How fast a battery charges, relative to its capacity. 1C fills it in about an hour, 1/3C in about three hours, and 5/3C in about 36 minutes. Phone "fast charging" is in the 1C to 5/3C range.

**Charge limit (cap).** How full the battery is charged. KIT charged one group to 4.2 V, which is 100% full, and the other to 4.09 V, about 90% full. Phones offer this as "optimized" or "80%/90% limit" charging.

## Why batteries wear out: three mechanisms

1. **High voltage stress.** A cell sitting near 100% is at its highest voltage. That speeds up side reactions which permanently use up lithium and damage the electrodes. Capping at 90% avoids the most stressful part of each cycle. In our data, this is why the cap helps in every condition we could compare.
2. **Lithium plating.** When a cell is charged fast, lithium ions arrive at the negative electrode faster than they can move inside it. Some of them deposit as metallic lithium on the surface instead, and much of that lithium is lost for good. Cold makes the electrode slower to absorb lithium, so **fast charging in the cold** is the worst case. In our data, cells at 0°C charged at 5/3C wear out within tens of cycles.
3. **Heat-driven aging.** Heat speeds up all chemical reactions, including the slow ones that age a battery. That is why slow-charged cells last *less* at 40°C than at 25°C. But heat also makes lithium plating less likely, so for *fast* charging, 40°C beats 25°C. The two effects pull in opposite directions, and our results show both.

A fourth effect is **calendar aging**: batteries lose capacity with time even when unused. KIT stored 48 cells without cycling them, at 10%, 50%, 90% and 100% charge and the same four temperatures (`outputs/tables/storage_aging.csv`, `outputs/figures/storage_aging.png`). At 25°C, cells stored at 90–100% charge lost 8.5–9.6% of their capacity in one year (median of 3 cells), against about 6% for cells kept at 10%. Heat makes high-charge storage much worse: at 40°C, cells stored at 90–100% lost 14–16% in a year.

Two lessons follow. First, the lab cycled cells about 8 times a day, so they reached 80% within months and saw little calendar aging. A phone doing one cycle a day takes years, and loses capacity to time as well, so the "years" in the cost table are upper limits. Second, storing at a low charge helps, but the data do **not** show a clear storage benefit from 90% versus 100%: at 25°C the two are close for most cells (one 100% cell aged unusually fast), and at 40°C the 90% cells did slightly worse. The cap's proven benefit is during cycling.

## The project as DMAIC

### Define
- **Problem:** phone batteries lose capacity and need replacing too early.
- **Quality target (CTQ):** equivalent full cycles until the battery falls below 80% capacity. More cycles is better.
- **Scope:** charging behaviour the user or the phone can control, namely charge rate and charge limit, across operating temperatures.

### Measure
- **Data:** the KIT battery aging dataset, version 2 (Luh & Blank, 2024). It is a designed experiment with 3 charge rates × 2 charge limits × 4 temperatures, 3 cells each, so 72 cells, with discharge fixed at 1C.
- **What was measured:** a standard capacity check-up every few weeks (a full slow discharge at room temperature), plus how much charge passed through each cell.
- **Data checks:** the download is verified against its own checksums. Check-ups not done at room temperature, and the last check-up done after the lab's temperature control failed, are left out (`outputs/tables/dropped_checkups.csv`). Cells stopped by equipment errors are kept up to the point they stopped, and are marked × in plots. These errors were mostly in uncapped, faster-charged cells; the few that stopped before reaching 80% are counted only as "at least" lives, never as failures.

### Analyze
- **Capacity fade curves** for every cell (`outputs/figures/fade_all_conditions.png`).
- **Battery life per cell**: when capacity crossed 80%, estimated with a straight line between the last check above 80% and the first check below it (`outputs/tables/cell_life.csv`).
- **Interaction plot**: whether the effect of charge rate depends on temperature (`outputs/figures/interaction_rate_temp.png`). At 40°C, charge rate barely matters; in the cold, it matters a lot.
- **Median of the 3 cells** per condition, and a direct cap-versus-no-cap comparison (`outputs/tables/cap_vs_no_cap.csv`, `outputs/figures/life_cap_vs_no_cap.png`). The final paper instead uses the **typical life** (geometric mean of the 3 cells) so it can attach a 95% confidence interval.
- **Uncertainty** (`scripts/uncertainty.py`): the spread between the 3 repeat cells of every condition is pooled into one shared standard error (on a log scale, where the spread is about the same in every condition). From it come 95% confidence intervals for every typical life, cap gain and cost, t-test p-values, and an analysis of variance of main effects and interactions (`outputs/tables/*_ci.csv`, `outputs/tables/anova.csv`). The analysis is repeated without the 6 cells that stopped on errors before reaching 80%; no conclusion changes.
- **Main effects chart**: the overall influence of charge rate, charge limit and temperature (`outputs/figures/main_effects.png`).
- **Fishbone diagram** of possible causes, including the ones held fixed or not tested (`outputs/figures/fishbone.png`).

### Improve
- **Change tested:** charge to 90% instead of 100%, and charge more slowly when possible.
- **Evidence:** the cap gives 2.2 times as many cycles on average (95% CI 2.0 to 2.4) and more cycles in all 12 rate and temperature pairs, each statistically significant. The result holds with 70% instead of 80% as the end-of-life point. The biggest gains are for fast charging.
- **Value:** yearly battery wear cost, which is replacement price × cycles used per year ÷ battery life. This is shown for several daily-usage scenarios (`outputs/tables/cost_per_year.csv`). The main estimate uses 1C charging, where every cell's life was measured; fast charging is a second, less certain example.

### Control
How the gain would be held in practice:
- Make a **90% charge limit the default** for users who regularly fast-charge, with an easy override for long days.
- **Slow down charging when the phone is cold** (below about 10°C), where fast charging does the most damage.
- **Monitor** battery health in the field: track the share of phones below 80% capacity by age, and compare phones with the cap on and off.
- **Validate on phone cells** before promising savings. The KIT cells are cylindrical 3 Ah cells, not phone batteries.

## What comes from where

| Input | Source |
|---|---|
| Capacities, cycle counts, test conditions, stop reasons | KIT dataset (`data2/`) |
| 3.0 Ah rated capacity, temperature-control failure date | KIT dataset readme |
| 80% end-of-life threshold | Industry convention (a definition) |
| $99 replacement price | External: Burkhardt (2024), 9to5Mac |
| 0.5 / 1 / 1.5 cycles per day | Scenarios, justified by charging-habit studies (Woody et al., 2020) |
| Market and e-waste figures in the business case | IDC (2025), ITU (2024), Reviews.org (2026), Apple |
