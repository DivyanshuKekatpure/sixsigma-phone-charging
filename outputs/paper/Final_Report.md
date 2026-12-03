# How Fast Charging Affects Smartphone Battery Degradation

SYSEN 5300 Six Sigma Course Project

Daniel Distor, Jonathan Ma, Duc Bui, Divyanshu Kekatpure

![Figure 1. Project charter: problem, business case, goal, scope and DMAIC timeline on one page. Its content is repeated in more detail in the paper.](../figures/charter.png)

*Figure 1. Project charter: problem, business case, goal, scope and DMAIC timeline on one page. Its content is repeated in more detail in the paper.*

## 1. Introduction

### 1.1 Background and Motivation

Figure 1 summarizes the project on one page. Smartphone users want the fastest charging with the least battery wear, but phone makers advertise charging speed in watts, not its cost in battery health. Fast charging can cause lithium plating that permanently reduces capacity, and consumers have no independent data to judge this trade-off when choosing a phone or a charging habit.

The wear builds up one charge at a time. Most owners charge on a fixed routine, often overnight (Woody et al., 2020). At about one full charge a day, a phone goes through about 365 full cycles a year, or about 900 over the 2.5 years Americans typically keep a phone (Wheelwright, 2026). Wear is bad when charging fast in the cold, when the phone is already hot, when charging from empty and when charging to 100%. Without data on this trade-off, owners get less battery life each day and pay for a new battery or a new phone sooner than expected.

### 1.2 Business Case

Battery wear has a price for owners. Replacing a worn iPhone battery costs about $99 (Burkhardt, 2024), against $829 for a new iPhone 16 bought from Apple (Apple Inc., 2026). Battery problems are the second most common reason Americans give for wanting a new phone (18% of respondents, after faster performance at 22%; Wheelwright, 2026). The market is large: 1.24 billion smartphones were shipped in 2024 (IDC, 2025).

Early replacement also has an environmental cost. Small IT and telecommunication equipment, which includes phones, made up 4.6 million tonnes of e-waste in 2022, and only 22% of it was documented as collected and recycled (International Telecommunication Union, 2024). Manufacturing dominates a phone's carbon footprint, and keeping a phone one more year has been estimated to cut its lifetime emissions by about a third (Woody et al., 2020). For phone makers, battery life is part of the product promise: Apple rates iPhone 15 batteries to keep 80% of their capacity after 1,000 full cycles under ideal conditions (Apple Inc., n.d.).

As an illustration of scale, not a forecast: if a default charge cap let just 1% of the phones shipped in one year (about 12.4 million) skip a $99 battery replacement, owners would save about $1.2 billion. Section 6.2 estimates the saving per owner from measured data.

### 1.3 Objectives and Scope

Our goal is to identify the charging conditions that maximize battery life, measured as full charge cycles until capacity falls below 80% of its starting value. Specifically, we aim to increase battery life for medium-speed charging (1C, a full charge in about an hour) at 25°C from a measured baseline of 1,362 cycles to at least 2,000 cycles by capping each charge at 90%. Throughout the paper we call the three tested charge rates slow, medium and fast: a full charge in about 3 hours, 1 hour and 36 minutes.

In scope is published, measured aging data for lithium-ion cells charged under controlled, repeatable conditions: the 72 cycled cells of the Karlsruhe Institute of Technology (KIT) aging dataset (Luh & Blank, 2024a), which vary charge rate, charge limit and ambient temperature in every combination. From these we take measured capacity over time, and we translate the results into a yearly cost for a phone owner. These cells use a nickel-manganese-cobalt (NMC) cathode. The smartphone cells in several studies we review use lithium cobalt oxide (Besli et al., 2021; Saxena et al., 2016), so applying our results to phones is an assumption we state openly.

Out of scope are studies that do not report the charging protocol or test temperature, wireless and multistage charging, and devices such as laptops and electric vehicles, which see different charging and heat conditions. We do not test phones ourselves; all data come from published sources.

## 2. Literature Review

### 2.1 Background and Known Problems

Lithium-ion batteries power nearly every smartphone, making charging speed an important selling point. However, increasing the charging current can also accelerate battery degradation. Battery aging is usually observed as a loss of capacity or power, but those outcomes begin with physical and chemical changes inside the cell. Edge et al. (2021) separate this process into three levels: internal degradation mechanisms, the changes those mechanisms produce within the cell, and the capacity or power loss eventually experienced by the user. This framework connects charging conditions to measurable battery life.

One of the most important fast-charging mechanisms is lithium plating. During charging, lithium ions must move into the graphite anode. If they arrive faster than the anode can absorb them, some lithium deposits as metal on the anode surface instead. This removes active lithium and can cause permanent capacity loss. High current and low temperature make plating more likely because cold slows the movement of lithium through the cell (Tomaszewska et al., 2019; Waldmann et al., 2014). Fast charging therefore cannot be judged by charging speed alone: temperature and state of charge also affect whether a given current is damaging.

Evidence from smartphone-type cells supports this mechanism. Besli et al. (2021) compared fast-charging approaches in commercial lithium cobalt oxide smartphone pouch cells. Cells charged without a protective physics-based algorithm developed lithium deposits that became a major cause of capacity loss. Areas of the cathode opposite those deposits also became less able to absorb lithium. Some activity returned during slow charging, but little recovery occurred at rates closer to normal fast charging. The study shows that charging controls can reduce damage, but also that damage from poorly controlled fast charging may be difficult to reverse.

### 2.2 Customer Needs and Project Process

![Figure 2. Voice of the Customer tree. Each customer need (left) breaks into requirements (middle) and a measurable performance standard with its target (right).](../figures/voc_tree.png)

*Figure 2. Voice of the Customer tree. Each customer need (left) breaks into requirements (middle) and a measurable performance standard with its target (right).*

Figure 2 turns what phone owners want into things we can measure. Owners have two separate needs that pull against each other: fast charging, and the least battery degradation. Fast charging breaks into two requirements, a short time to full and enough charge each day; we measure them by the KIT charge rates and by the roughly 10% of daily charge a 90% cap gives up. Least degradation breaks into three requirements. Battery health should stay high for years, measured as cycles until capacity falls below 80%, with our 2,000-cycle target and Apple's 1,000-cycle rating as a benchmark. The battery should cope with cold and heat, measured as cycles until 80% at each of four temperatures. And ownership should be cheap, measured as the yearly cost of battery wear in dollars.

![Figure 3. SIPOC diagram: suppliers, inputs, process, outputs and customers of the project, with the process steps along the bottom.](../figures/sipoc.png)

*Figure 3. SIPOC diagram: suppliers, inputs, process, outputs and customers of the project, with the process steps along the bottom.*

Figure 3 shows the project as a process. KIT supplies the measured battery data, and three outside sources supply the replacement price and market facts. The inputs are the 72 test cells and their capacity check-ups. The process verifies the data, finds each cell's battery life, compares conditions with confidence intervals and converts battery life into a cost. The outputs serve two customers: phone owners choosing charging habits, and phone makers choosing default charge limits.

![Figure 4. Process map of the analysis, including the decision points where data are checked, dropped or marked as lower bounds.](../figures/process_map.png)

*Figure 4. Process map of the analysis, including the decision points where data are checked, dropped or marked as lower bounds.*

Figure 4 details the analysis steps and the decisions inside them. The download is checked against the dataset's own checksums. Check-ups not measured at room temperature, or made after the lab's temperature control failed, are dropped and logged (14 in total). For each cell, battery life is the point where capacity crosses 80%; cells that never crossed get a lower bound instead (9 cells). Results are then summarized per condition with 95% confidence intervals, compared, checked for sensitivity and converted into a cost.

### 2.3 Charging Rate, Limit, and Temperature

Which factors explain and predict how fast a battery wears out? The studies below point to three that a phone owner or maker can control: charging rate, charge limit and temperature. Identifying them, and how each can be measured, is the Measure step of our DMAIC project: it decides which variables we read from the data and which we hold fixed.

Charging speed is commonly expressed as a C-rate, which relates charging current to battery capacity. A rate of 1C would theoretically charge a battery in about one hour, while higher C-rates shorten that time. Most lithium-ion devices use constant current, constant voltage charging: the battery first receives a fixed current, and the current then tapers after the cell reaches its voltage limit. Keil and Jossen (2016) found that increasing charging current shortened the cycle life of some commercial cells substantially, although the size of the effect depended on cell design. Charging current generally mattered more than discharging current. High current was especially harmful when applied to a fully depleted cell, while reducing current as the battery approached full charge helped limit plating.

The shape of the charging profile also matters. Schindler et al. (2018) used a designed experiment to compare multistep fast-charging profiles. Their best profile lasted about 850 cycles, compared with about 370 cycles for the worst. Profiles that reduced current during the second half of charging performed best, although Keil and Jossen's (2016) findings show that very high current at the start of an empty battery also requires care. Together, these studies suggest that a single advertised charging wattage does not fully describe battery stress: when the current is applied also matters.

The charge limit is a separate source of degradation. A battery held near 100% remains at high voltage, which accelerates side reactions that consume active lithium. Saxena et al. (2016) tested commercial lithium cobalt oxide pouch cells across several state-of-charge ranges. After about 800 equivalent full cycles, cells cycled between 20% and 80% retained roughly 8% more capacity than cells cycled from 0% to 100%. Their study used a slow charging rate and only two cells per condition, so it did not establish how charging rate and charge limit interact. Still, manufacturers apply the same principle in practice. Apple's charge-limit and Optimized Battery Charging features reduce the time an iPhone remains fully charged (Apple Inc., 2025). These features address high-voltage exposure rather than fast charging itself.

Temperature can either intensify or change the dominant aging mechanism. Waldmann et al. (2014) found the slowest aging near 25°C. At high temperatures, cathode breakdown and growth of the solid electrolyte interphase accelerated, while low temperatures increased lithium plating. Cells charged at −20°C degraded much faster than cells charged at 25°C and discharged in the cold, showing that cold charging was the main source of damage. Diao et al. (2019) similarly found that ambient temperature had the largest effect in a factorial study of lithium cobalt oxide pouch cells. Cells reached 10% capacity loss after about 600 cycles at 25°C but after only about 100 cycles at 60°C. Charging more fully caused substantially greater damage at high temperature.

Fast charging creates a trade-off between cold- and heat-related damage. Rodrigues et al. (2020) mapped combinations of charging rate and temperature that avoided lithium plating. Warmer cells could accept higher currents without plating because lithium moved into the anode more easily, but continued exposure to heat accelerated other chemical reactions. Zeng et al. (2021) reached the same general conclusion in a review of battery thermal physics: the best operating temperature for fast charging may be above room temperature, but the cell must not remain hot enough to accelerate long-term chemical aging. Both studies also illustrate a limitation of applying laboratory findings to phones, which contain tightly packed components and have fewer cooling options than isolated test cells.

### 2.4 Prior Approaches to Measurement

Prior studies also provide methods for separating the effects of charging conditions. Su et al. (2016) used an orthogonal design to screen seven operating factors. Charging current explained about 27% of the observed variation in aging rate, followed by charge cutoff voltage at about 25% and ambient temperature at about 11%. The design efficiently ranked the factors, although its highest charging rate was only 1C and it was not built to estimate interactions. Liu and Luo (2010) used a Taguchi design to optimize a multistage charging pattern, while Tahir et al. (2024) applied a similar approach to balance charging time, efficiency and temperature rise. These studies show the value of designed experiments, but their goal was to optimize a sequence of charging currents. The present project instead compares fixed charge rates, charge limits and temperatures in a balanced factorial dataset.

Lifetime testing is difficult because a cell may need hundreds or thousands of cycles before meaningful wear becomes visible. Severson et al. (2019) predicted total cycle life from data collected during the first 100 cycles, and Attia et al. (2020) combined early-life prediction with Bayesian optimization to identify promising charging protocols much faster than exhaustive testing. These approaches show how experiments can be accelerated, but both used controlled cell tests at a single ambient temperature. Attia et al. (2022) further showed that degradation is often nonlinear: capacity can decline gradually before reaching a knee at which loss accelerates. This makes it important to follow cells to a consistent end-of-life threshold rather than compare only early-cycle capacity loss.

Measurement practices create another distinction between laboratory cells and consumer phones. USB Power Delivery allows a charger and device to negotiate power, so a charger's rated wattage is a maximum rather than the power the phone necessarily draws (USB Implementers Forum, n.d.). DXOMARK (2021) therefore measures actual voltage, current, charge time and temperature instead of relying only on charger labels or displayed battery percentage. Phone-reported battery health can also accumulate estimation error when it depends on voltage measurements or Coulomb counting (Li et al., 2019). The present study avoids that problem by using standardized capacity check-ups, although its cells are not complete smartphones.

### 2.5 **Research Gap and Contribution**

Prior research consistently shows that charge rate, charge limit and temperature affect lithium-ion battery life, but the size of each effect changes with cell chemistry, charging profile and test conditions. Many studies vary one main factor, use a single controlled temperature or optimize a charging algorithm. Others use bare cylindrical or pouch cells rather than finished smartphones. As a result, the literature explains the major mechanisms well but gives less consistent evidence about how user-controllable charging conditions interact within one experimental design.

*Table 1. Research gaps in the studies reviewed, and what this project adds for each.*

| Gap in prior work | Where we see it | What this project adds |
| --- | --- | --- |
| Factors varied one at a time, or at a single temperature | Keil & Jossen (2016); Saxena et al. (2016); Severson et al. (2019); Attia et al. (2020) | Charge rate, charge limit and temperature crossed in one balanced design (24 conditions) |
| Interactions between factors not estimated | Su et al. (2016); Liu & Luo (2010); Tahir et al. (2024) | Tests of cap × rate, cap × temperature and rate × temperature, with p-values |
| Charge limit tested only at slow charging | Saxena et al. (2016) | The 90% cap tested at slow, medium and fast charging, at four temperatures |
| Cold and heat damage described by mechanism, not as cycle life | Waldmann et al. (2014); Rodrigues et al. (2020); Zeng et al. (2021) | Measured cycles until 80% capacity at 0, 10, 25 and 40°C |
| Few repeat cells and little reported uncertainty | Saxena et al. (2016) (two cells per condition) | Three cells per condition, a pooled standard error and 95% confidence intervals on every result |
| Lab results not translated into a cost to the owner | None of the studies reviewed | Yearly battery wear cost in dollars, with 95% confidence intervals |

Table 1 lists each gap against the studies where it appears and what this project adds. In short, we measure all three user-controllable factors together, test how they interact, report uncertainty on every result and translate battery life into a cost for the owner.

## 3. Theory: Why Charging Conditions Wear Out a Battery

Three mechanisms explain most capacity loss in batteries. First, holding a cell completely full near 4.2 V speeds side reactions that permanently use up lithium, so a 90% charging cap should help. Second, fast charging pushes lithium into the negative electrode faster than it can be absorbed, so some is deposited as metallic lithium and lost (lithium plating). Cold slows absorption and makes plating worse. Third, heat speeds up the slow chemical aging that happens in every cycle. Our three factors, charge limit, charge rate and temperature, each test one of these mechanisms.

![Figure 5. Fishbone (cause-and-effect) diagram of possible causes of early capacity loss, including those held fixed or not tested.](../figures/fishbone.png)

*Figure 5. Fishbone (cause-and-effect) diagram of possible causes of early capacity loss, including those held fixed or not tested.*

Figure 5 places these mechanisms among all the possible causes of early capacity loss. Charging (rate and limit) and environment (temperature) are the causes we test. Use pattern (discharge rate, depth of each cycle) is held fixed by the experiment. Cell-to-cell variation and measurement timing are sources of noise that we quantify. Time (calendar aging) acts on every cell and is discussed in Section 6.3.

## *4. Methods*

### 4.1 Research Questions and Hypotheses

Our overall question is how much capping charging at 90% improves battery life, and how that depends on charge rate and ambient temperature. We break it into four numbered questions, which organize the rest of the paper:

- **Q1. Charge cap.** Q1a: Does a 90% cap extend battery life compared with charging to 100%, and by how much? Q1b: Does the cap's benefit depend on charge rate or temperature? Q1c: Does the answer hold if a battery counts as worn out at 70% instead of 80%, and does a high charge level also wear out batteries that are only stored?
- **Q2. Charge rate.** Q2a: How much does faster charging shorten battery life? Q2b: Does the effect of charge rate depend on temperature?
- **Q3. Temperature.** Q3a: How does ambient temperature affect battery life? Q3b: Which combination of conditions is most damaging?
- **Q4. Cost to the owner.** Q4a: What does battery wear cost a phone owner each year, with and without the cap? Q4b: How does the saving change with how much the phone is used?

From the mechanisms in Section 3 we expect: (H1) the cap extends life at every charge rate and temperature, because it avoids the most stressful high-voltage part of every cycle; (H2) faster charging shortens life, and more so in the cold, where lithium plating is worst; (H3) life is longest near 25°C and shorter in both the cold and the heat.

*Table 2. Research questions and where each is answered: text section, figures, tables and the statistic reported.*

| Question | What it asks | Section | Figures | Tables | Statistic reported |
| --- | --- | --- | --- | --- | --- |
| Q1a | Does a 90% cap extend battery life, and by how much? | 5.2 | Figure 8, Figure 9 | Table 5, Table 6 | Life ratio, cap ÷ no cap, 95% CI, p-value |
| Q1b | Does the cap's benefit depend on charge rate or temperature? | 5.2 | Figure 9 | Table 4, Table 5 | Interaction F-test p-values; cap ratio at each rate and temperature with 95% CI |
| Q1c | Does the answer hold at a 70% end of life, and for stored batteries? | 5.2 |  |  | Count of pairs; storage loss with 95% CI |
| Q2a | How much does faster charging shorten battery life? | 5.3 | Figure 7 | Table 5 | Life ratio vs slow charging, 95% CI, p-value |
| Q2b | Does the effect of charge rate depend on temperature? | 5.3 | Figure 10 | Table 4, Table 5 | Interaction p-value; fast ÷ slow ratio at each temperature |
| Q3a | How does ambient temperature affect battery life? | 5.4 | Figure 7 | Table 5 | Life ratio vs 25°C, 95% CI, p-value |
| Q3b | Which combination of conditions is most damaging? | 5.4 | Figure 10 | Table 4 | Typical life by condition with 95% CI |
| Q4a | What does battery wear cost an owner each year, with and without the cap? | 6.2 | Figure 11 | Table 7 | Dollars per year with 95% CI |
| Q4b | How does the saving change with how much the phone is used? | 6.2 |  | Table 7 | Saving at 0.5, 1 and 1.5 cycles per day, 95% CI |

Table 2 maps each question to the section, figures and tables that answer it, and to the statistic we report. Each Results subsection restates its question before answering it.

### 4.2 Data

All battery data come from one public source:

- **Source.** Version 2 of the KIT battery aging dataset (Luh & Blank, 2024a), described in a peer-reviewed data paper in Scientific Data (Luh & Blank, 2024b). It was produced by the Karlsruhe Institute of Technology in Germany and is free to use under a CC BY 4.0 license.
- **Dates.** Cycling started on October 12, 2022 and ran until late May 2024, when the lab's temperature control failed and testing stopped.
- **Cells.** 228 commercial LG INR18650HG2 cells: cylindrical 18650 cells with 3.0 Ah nominal capacity, an NMC cathode and a graphite-silicon oxide anode. KIT chose this cell to represent cells used in electric vehicles. Of the 228 cells, 144 were cycled, 48 were only stored and 36 ran driving profiles.
- **What we use.** The 72 cycled cells that were all discharged the same way (1C, down to 3.249 V) and differ only in charge rate, charge limit and temperature. We also use the 48 storage-only cells to measure aging from time alone (Q1c).
- **Why we trust it.** The data paper documents its equipment and checks: voltage accuracy better than 0.05%, current accuracy typically better than 0.1%, scripted plausibility checks on the result data, and openly reported faults with dates. The three cells of each condition were run on different cycler boards controlled by different computers, so one equipment fault cannot affect a whole condition. We also verified every file against the dataset's checksums before use.
- **Use case.** These are not phone batteries. A phone uses a single flat pouch cell, often with a cobalt-oxide cathode, inside a warm, tightly packed case. We use the KIT cells because, of the public datasets we considered, this is the only one that crosses all three factors with repeat cells. Our results describe how charging conditions wear out a lithium-ion cell; applying the numbers to phones is an assumption (Section 4.6).

**What is new compared with the KIT authors.** Luh and Blank (2024b) published the data with a short descriptive summary: for example, that a 90% limit helped at 25°C and especially at 40°C, and that fast charging was harmful at 25°C and below. They did not estimate each factor's effect, test interactions, attach uncertainty or study cost. We are not rehashing their study: we (1) define a battery life for every one of the 72 cells; (2) estimate every main effect and interaction with 95% confidence intervals and p-values; (3) test the cap separately at all 12 rate and temperature pairs; (4) check how sensitive the results are to cells that stopped early; and (5) translate battery life into a cost for a phone owner.

### 4.3 Outcomes and Measurements

*Table 3. Variables used from the KIT dataset: the three predictors we test, what is held fixed, what is measured, and the outcome.*

| Variable | Role | Unit | Levels or values | Where it comes from |
| --- | --- | --- | --- | --- |
| Charge rate | Predictor (tested) | C-rate | slow = 1/3C, medium = 1C, fast = 5/3C | KIT test settings: charging current ÷ 3.0 Ah. At constant current a 1C charge fills the cell in about 60 min, so 1/3C takes about 180 min and 5/3C about 36 min; the real time is slightly longer because current tapers near full |
| Charge limit (cap) | Predictor (tested) | V (% full) | 4.09 V (about 90%), 4.2 V (100%, no cap) | KIT test settings: upper charging voltage |
| Ambient temperature | Predictor (tested) | °C | 0, 10, 25, 40 | KIT temperature-controlled baths |
| Discharge rate | Held fixed | C-rate | 1C (about one hour) | KIT test settings |
| Capacity | Measurement | Ah; % of first check-up | Every check-up, about every three weeks | KIT standard check-up: full discharge at 1 A (1/3C) from 4.2 V to 2.5 V, at room temperature |
| Charge throughput | Measurement | Equivalent full cycles | Running total | KIT check-up records: (Ah charged + Ah discharged) ÷ (2 × 3.0 Ah) |
| Battery life | Outcome | Equivalent full cycles | One value per cell | Calculated by us: cycles until capacity first falls below 80% of its starting value |
| Stop reason | Data quality | Category | Reached end of life; still running at end; equipment error code | KIT cell overview spreadsheet |

Table 3 lists every variable. The outcome is **battery life**: the number of equivalent full cycles until a cell's capacity first falls below 80% of its starting value. One equivalent full cycle means 3.0 Ah charged and 3.0 Ah discharged. Capacity comes from KIT's standard check-up, a full slow discharge done about every three weeks at room temperature. Because checks are periodic, we estimate when each cell crossed 80% with a straight line between the last check above 80% and the first check below it. Cells still above 80% when their test ended get an "at least" value (a lower bound). We use 859 check-ups from 72 cells. The three predictors are the **charge rate** (slow, medium, fast), the **charge limit** (90% cap or no cap) and the **ambient temperature** (0, 10, 25 or 40°C). Throughout the paper, slow, medium and fast always mean 1/3C, 1C and 5/3C: a full charge in about 3 hours, 1 hour and 36 minutes.

### 4.4 Experimental Design

![Figure 6. Study design: 3 charge rates × 2 charge limits × 4 temperatures = 24 conditions, with 3 repeat cells in each (72 cells).](../figures/study_design.png)

*Figure 6. Study design: 3 charge rates × 2 charge limits × 4 temperatures = 24 conditions, with 3 repeat cells in each (72 cells).*

Figure 6 shows the experiment. KIT tested every combination of 3 charge rates, 2 charge limits and 4 temperatures, a full 3 × 2 × 4 factorial design with 24 conditions. Each condition has 3 repeat cells, 72 cells in all. Everything else is held the same: all cells are the same model, discharged at 1C and measured with the same check-up. Because the design is balanced and every condition is repeated, we can separate the effect of each factor, test whether factors interact, and estimate how much identical cells differ from each other.

### 4.5 Analysis Approach

We follow the Six Sigma DMAIC steps.

**Define.** Batteries lose capacity too fast. The quality characteristic is the number of cycles until capacity falls below 80%.

**Measure.** We read every capacity check-up for the 72 KIT cells in the full 3 × 2 × 4 design, three cells per condition, with discharge fixed at 1C.

**Analyze.** We find each cell's battery life and summarize each condition. We then estimate the effect of each factor and of each combination of factors, with confidence intervals and p-values, and use the fishbone diagram to list causes we did not test.

**Improve.** We test whether a 90% cap and slower charging extend battery life, and what that is worth to an owner.

**Control.** To hold the gain we propose a default 90% charge limit for frequent fast-chargers, slower charging when the phone is cold, and field tracking of the share of phones below 80% battery health, comparing users with the cap on and off.

**How we measure uncertainty.** Identical cells in the same condition do not last exactly as long, so every number has some wobble, and we report it rather than hiding it. We use the standard arithmetic of a balanced factorial experiment (Montgomery, 2017). We work with the logarithm of battery life, because the spread between repeat cells grows with life: cells lasting about 2,000 cycles differ by hundreds of cycles, cells lasting about 50 differ by a few. On a log scale the spread is about the same in every condition, so all 24 conditions can share one standard error. The typical life of a condition is then the geometric mean of its 3 cells, and comparisons are ratios, such as "the cap gave 1.5 times as many cycles". The pooled spread between repeat cells is 0.162 on the log scale, meaning cells in the same condition typically differ by about 18%, with 48 degrees of freedom. From it we compute a 95% confidence interval (CI) for every typical life and every comparison, and a p-value from a t-test for whether a difference is real or could be noise. An analysis of variance (ANOVA) splits the total variation into the share due to each factor, each interaction and cell-to-cell noise. Because we make 12 separate cap comparisons, we also check them with a Holm correction for multiple tests. Finally, we repeat the analysis without the cells that stopped early (Section 5.5), and we carry the confidence intervals through to every cost (Section 6.2).

### 4.6 Assumptions

- An 80% capacity threshold defines a worn-out battery. This is an industry convention, not a value from the data; we repeat the main comparison at 70%.
- We drop 3 check-ups measured outside room temperature and the 11 measurements from the final check-up, which KIT ran after its temperature control failed. Missing measurements are left missing.
- The three cells in each condition are fair repeats. They shared one temperature bath, but each ran on a different cycler board.
- 24 of 72 cells stopped early on an equipment error code. We keep their measurements up to the error. 6 of them had not yet reached 80%, so their lives are lower bounds.
- Capacity changes in a straight line between two check-ups, so the 80% crossing can be found by drawing a line between them.
- The test cells are 3.0 Ah cylindrical cells; applying the results to phone pouch cells is an assumption.
- Cells were discharged at 1C (about one hour), while phones usually drain over a day. Slower discharge is gentler, so lab lives are likely shorter than a phone's.
- Every few weeks KIT's check-up charged all cells to 100%, including capped ones, so the measured cap benefit may be slightly understated.
- A capped battery only fills to about 90% each day. At 80% health, a capped phone holds about 72% of its original full charge, so users may notice wear somewhat sooner than the cycle count suggests.

## 5. Results

### 5.1 Overview: What Drives Battery Life

![Figure 7. Main effects: typical battery life at each level of each factor, averaged over the other two factors. Bars are 95% confidence intervals.](../figures/main_effects_ci.png)

*Figure 7. Main effects: typical battery life at each level of each factor, averaged over the other two factors. Bars are 95% confidence intervals.*

Figure 7 shows the overall effect of each factor. Averaged over everything else, typical life was 1,102 (95% CI 1,031 to 1,177) cycles with slow charging, 642 (95% CI 600 to 686) with medium and 289 (95% CI 270 to 308) with fast charging. It was 396 (95% CI 375 to 418) cycles without a cap and 875 (95% CI 828 to 923) with the 90% cap. By temperature it was 194 (95% CI 179 to 209) at 0°C, 403 (95% CI 373 to 435) at 10°C, 1,343 (95% CI 1,244 to 1,450) at 25°C and 1,147 (95% CI 1,062 to 1,238) at 40°C. The confidence intervals are narrow compared with the differences between levels, so all three factors clearly matter.

*Table 4. Analysis of variance of log battery life (72 cells, full 3 × 2 × 4 design). Share of total variation shows how much of the differences between cells each source explains.*

| Source of variation | df | Share of total variation | F | p-value |
| --- | --- | --- | --- | --- |
| Charge limit (cap) | 1 | 13.0% | 431.7 | < 0.001 |
| Charge rate | 2 | 25.1% | 417.1 | < 0.001 |
| Temperature | 3 | 51.9% | 575.5 | < 0.001 |
| Charge rate × Charge limit (cap) | 2 | 0.6% | 10.2 | < 0.001 |
| Temperature × Charge limit (cap) | 3 | 0.7% | 7.6 | < 0.001 |
| Temperature × Charge rate | 6 | 6.2% | 34.6 | < 0.001 |
| Temperature × Charge rate × Charge limit (cap) | 6 | 1.2% | 6.4 | < 0.001 |
| Cell-to-cell (residual) | 48 | 1.4% |  |  |

Table 4 splits the differences in battery life between the 72 cells into their sources. **Temperature explains the most (52%), then charge rate (25%) and the charge cap (13%).** Interactions between factors explain another 9%, and every one of them is statistically significant (all p < 0.001), meaning the effect of one factor depends on the others. Only 1.4% is unexplained cell-to-cell noise, which is why the effects can be measured precisely with three cells per condition.

*Table 5. Main effects and interactions as ratios of typical battery life, with 95% confidence intervals and p-values. A ratio above 1 means longer life; below 1, shorter.*

| Question | Comparison (ratio of typical lives) | Ratio | 95% CI | p-value |
| --- | --- | --- | --- | --- |
| Q1a | 90% cap vs no cap (all conditions) | 2.21× | 2.04 to 2.38 | < 0.001 |
| Q1b | 90% cap vs no cap, slow charging | 1.78× | 1.56 to 2.03 | < 0.001 |
| Q1b | 90% cap vs no cap, medium charging | 2.24× | 1.96 to 2.56 | < 0.001 |
| Q1b | 90% cap vs no cap, fast charging | 2.70× | 2.37 to 3.09 | < 0.001 |
| Q1b | 90% cap vs no cap, 0°C | 2.61× | 2.24 to 3.05 | < 0.001 |
| Q1b | 90% cap vs no cap, 10°C | 2.33× | 2.00 to 2.72 | < 0.001 |
| Q1b | 90% cap vs no cap, 25°C | 1.63× | 1.39 to 1.89 | < 0.001 |
| Q1b | 90% cap vs no cap, 40°C | 2.40× | 2.06 to 2.80 | < 0.001 |
| Q2a | medium vs slow charging | 0.58× | 0.53 to 0.64 | < 0.001 |
| Q2a | fast vs slow charging | 0.26× | 0.24 to 0.29 | < 0.001 |
| Q2b | fast vs slow charging, 0°C | 0.13× | 0.11 to 0.15 | < 0.001 |
| Q2b | fast vs slow charging, 10°C | 0.18× | 0.15 to 0.22 | < 0.001 |
| Q2b | fast vs slow charging, 25°C | 0.29× | 0.24 to 0.35 | < 0.001 |
| Q2b | fast vs slow charging, 40°C | 0.69× | 0.58 to 0.84 | < 0.001 |
| Q3a | 0°C vs 25°C | 0.14× | 0.13 to 0.16 | < 0.001 |
| Q3a | 10°C vs 25°C | 0.30× | 0.27 to 0.33 | < 0.001 |
| Q3a | 40°C vs 25°C | 0.85× | 0.77 to 0.95 | 0.005 |

Table 5 gives the size of each effect, labelled by the question it answers. The following subsections take the questions one at a time.

### 5.2 Q1: Does a 90% Charge Cap Extend Battery Life?

**Q1a asks whether a 90% cap extends battery life compared with charging to 100%, and by how much.**

*Table 6. Q1a and Q1b: typical battery life (geometric mean of 3 cells, cycles until 80% capacity) without and with the 90% cap, and the cap gain, for every charge rate and temperature. ≥ means all 3 cells were still above 80% (a lower bound); * means 1 or 2 of the 3 lives are lower bounds.*

| Temp | Charge rate | No cap: typical life (95% CI) | 90% cap: typical life (95% CI) | Cap gain | 95% CI | p-value |
| --- | --- | --- | --- | --- | --- | --- |
| 0°C | slow | 437 (363 to 528) | 754 (625 to 910) | 1.72× | 1.32 to 2.25 | < 0.001 |
| 0°C | medium | 92 (76 to 110) | 320 (265 to 386) | 3.50× | 2.68 to 4.56 | < 0.001 |
| 0°C | fast | 43* (36 to 52) | 127 (105 to 153) | 2.96× | 2.27 to 3.86 | < 0.001 |
| 10°C | slow | 678 (562 to 818) | 1,073 (889 to 1,294) | 1.58× | 1.21 to 2.06 | 0.001 |
| 10°C | medium | 367* (305 to 443) | 656 (544 to 792) | 1.79× | 1.37 to 2.33 | < 0.001 |
| 10°C | fast | 74 (61 to 89) | 330 (273 to 398) | 4.47× | 3.43 to 5.83 | < 0.001 |
| 25°C | slow | 1,850 (1,534 to 2,232) | ≥ 2,758 (2,286 to 3,328) | 1.49× | 1.14 to 1.94 | 0.004 |
| 25°C | medium | 1,362 (1,129 to 1,643) | 1,986 (1,646 to 2,396) | 1.46× | 1.12 to 1.90 | 0.006 |
| 25°C | fast | 464* (385 to 560) | 917 (760 to 1,107) | 1.98× | 1.52 to 2.58 | < 0.001 |
| 40°C | slow | 852 (706 to 1,028) | 2,082 (1,726 to 2,512) | 2.44× | 1.87 to 3.19 | < 0.001 |
| 40°C | medium | 737 (611 to 889) | 2,038 (1,689 to 2,458) | 2.76× | 2.12 to 3.60 | < 0.001 |
| 40°C | fast | 647* (537 to 781) | 1,321 (1,095 to 1,594) | 2.04× | 1.57 to 2.66 | < 0.001 |

**Yes. Averaged over all conditions, the cap gave 2.21× (95% CI 2.04 to 2.38, p < 0.001) as many cycles** (Table 5). Table 6 shows the same result in each of the 12 rate and temperature pairs: the cap gave more cycles in all 12, and the confidence interval for the gain stays above 1 in every pair. After a Holm correction for making 12 comparisons, the largest p-value is 0.008. The gain ranged from 1.46× at 25°C with medium charging to 4.47× at 10°C with fast charging. This supports hypothesis H1.

![Figure 8. Measured capacity at 25°C for slow, medium and fast charging; red = no cap, blue = 90% cap. × marks a test stopped by an equipment error; the dashed line is the 80% end of life.](../figures/fade_25C.png)

*Figure 8. Measured capacity at 25°C for slow, medium and fast charging; red = no cap, blue = 90% cap. × marks a test stopped by an equipment error; the dashed line is the 80% end of life.*

Figure 8 shows why at 25°C. Capacity first fades slowly and then drops quickly, the "knee" described by Attia et al. (2022), and capped cells reach that knee much later. This matches the high-voltage mechanism in Section 3: stopping at 4.09 V avoids the most stressful part of every cycle. At 25°C with medium charging, the case named in our goal, the cap raised typical life from 1,362 cycles (95% CI 1,129 to 1,643) to 1,986 cycles (95% CI 1,646 to 2,396), a gain of 1.46× (95% CI 1.12 to 1.90, p = 0.006). Our target of 2,000 cycles was essentially reached, but not proven: the typical value is 1,986 cycles and the confidence interval spans the target. With slow charging at 25°C, all three capped cells were still above 80% when testing ended, so their life of at least 2,758 cycles (95% CI 2,286 to 3,328) is a lower bound and the true gain may be larger.

![Figure 9. Q1a and Q1b: cap gain (life with the 90% cap ÷ life without) for every charge rate and temperature, with 95% confidence intervals. The diamond is the average over all conditions.](../figures/cap_gain_ci.png)

*Figure 9. Q1a and Q1b: cap gain (life with the 90% cap ÷ life without) for every charge rate and temperature, with 95% confidence intervals. The diamond is the average over all conditions.*

**Q1b asks whether the cap's benefit depends on charge rate or temperature. It does.** Figure 9 shows that the gain grows with charging speed: 1.78× (95% CI 1.56 to 2.03, p < 0.001) with slow charging, 2.24× (95% CI 1.96 to 2.56, p < 0.001) with medium and 2.70× (95% CI 2.37 to 3.09, p < 0.001) with fast charging (cap × rate interaction, p < 0.001; Table 4). The gain also depends on temperature (cap × temperature, p < 0.001): it was smallest at 25°C (1.63×) and 2.33× to 2.61× at 0, 10 and 40°C. So the cap helps most exactly where batteries wear out fastest: fast charging, cold and heat.

**Q1c asks whether the answer holds at a 70% end of life, and for stored batteries.** Using 70% instead of 80% as the end-of-life point gives the same direction: the cap gave more cycles in 9 pairs and fewer in 0, with a typical gain of 2.7×. The other 3 pairs cannot be decided, because fewer cells reached 70% before testing ended (49 of 72). For storage, KIT's unused cells also lost capacity with time alone. After one year at 25°C, cells stored at 90% charge lost 8.7% (95% CI 7.8% to 9.7%) of their capacity and cells stored at 100% lost 9.8% (95% CI 7.0% to 12.6%); the intervals overlap, so the data do not show a clear storage benefit from 90% versus 100%. At 40°C, high-charge storage lost 14.5% to 15.7% in a year. The cap's proven benefit is therefore during charging, not storage.

### 5.3 Q2: How Much Does Faster Charging Shorten Battery Life?

**Q2a asks how much faster charging shortens battery life.** Averaged over all conditions, medium charging gave 0.58× (95% CI 0.53 to 0.64, p < 0.001) the life of slow charging, about 42% fewer cycles, and fast charging gave 0.26× (95% CI 0.24 to 0.29, p < 0.001), about 74% fewer (Figure 7, Table 5). This supports the first half of hypothesis H2.

![Figure 10. Q2b and Q3b: typical battery life by charge rate at each temperature, without (left) and with (right) the 90% cap, on a log scale. Bars are 95% confidence intervals. Values that include lower-bound lives: 0°C fast, no cap; 10°C medium, no cap; 25°C slow, 90% cap; 25°C fast, no cap; 40°C fast, no cap.](../figures/interaction_ci.png)

*Figure 10. Q2b and Q3b: typical battery life by charge rate at each temperature, without (left) and with (right) the 90% cap, on a log scale. Bars are 95% confidence intervals. Values that include lower-bound lives: 0°C fast, no cap; 10°C medium, no cap; 25°C slow, 90% cap; 25°C fast, no cap; 40°C fast, no cap.*

**Q2b asks whether the effect of charge rate depends on temperature. It does, strongly** (rate × temperature interaction, p < 0.001; Table 4). In Figure 10 the lines fall steeply in the cold and are almost flat at 40°C. Going from slow to fast charging cut typical life to 0.13× (95% CI 0.11 to 0.15, p < 0.001) at 0°C, 0.18× (95% CI 0.15 to 0.22, p < 0.001) at 10°C and 0.29× (95% CI 0.24 to 0.35, p < 0.001) at 25°C, but only to 0.69× (95% CI 0.58 to 0.84, p < 0.001) at 40°C. This supports the second half of H2: warmth helps lithium enter the electrode, while in the cold fast charging plates metallic lithium instead.

### 5.4 Q3: How Does Temperature Affect Battery Life?

**Q3a asks how ambient temperature affects battery life.** Life was longest at 25°C. Compared with 25°C, typical life was 0.14× (95% CI 0.13 to 0.16, p < 0.001) at 0°C, 0.30× (95% CI 0.27 to 0.33, p < 0.001) at 10°C and 0.85× (95% CI 0.77 to 0.95, p = 0.005) at 40°C (Table 5). Both cold and heat shortened life, as hypothesis H3 predicted, but cold was far worse. Heat hurt slow-charged cells but helped fast-charged ones. Without the cap, slow-charged cells lasted 852 cycles at 40°C against 1,850 at 25°C, because warmth speeds the slow chemical aging of every cycle; fast-charged cells lasted 647 at 40°C against 464 at 25°C, because warmth also lets lithium enter the electrode without plating.

**Q3b asks which combination of conditions is most damaging.** Cold plus fast charging without a cap was by far the worst. Uncapped fast-charged cells at 0°C lasted only 43 cycles (95% CI 36 to 52), and two of the three stopped on errors before reaching 80%, so the true value is somewhat higher but still very short. At 10°C the same charging gave 74 cycles (95% CI 61 to 89) (Figure 10). Adding the cap at 0°C with fast charging raised life to 127 cycles (95% CI 105 to 153). The best combination was slow charging with the cap at 25°C, which lasted at least 2,758 cycles (95% CI 2,286 to 3,328).

### 5.5 Data Quality and Sensitivity Check

24 cells stopped on equipment error codes, marked × in the capacity figures. Errors were uneven: 19 were uncapped cells and 23 were charged at medium or fast rates. Most stopped after falling below 80%, which does not affect their measured life. The 6 that stopped earlier were all uncapped, so we count their lives only as lower bounds, never as failures. Because a lower bound on an uncapped cell could make the cap look better than it is, we repeated every comparison without these 6 cells. Every cap comparison stayed significant (largest p-value 0.002, smallest gain 1.46×), and the overall cap gain was 2.19× (95% CI 2.03 to 2.36) instead of 2.21×. No conclusion changed. The other 3 lower bounds are capped cells still running when testing ended; they can only make the cap look worse, so we keep them.

A second, smaller source of uncertainty is timing. Check-ups are a few weeks apart, so each cell's 80% crossing is only known to lie between two check-ups; the median gap is 19% of the cell's life. Our straight-line estimate sits inside that gap, and because the same method is used for every cell, it adds noise to individual lives rather than bias between conditions. That noise is already part of the cell-to-cell spread behind every confidence interval.

## 6. Discussion

### 6.1 Summary of Findings

We answer each research question in turn:

- **Q1a.** A 90% charge cap gave 2.21× as many cycles on average (95% CI 2.04 to 2.38), and more cycles in all 12 rate and temperature pairs, each statistically significant.
- **Q1b.** The cap helped most with fast charging (2.70×) and least with slow charging (1.78×), and less at 25°C than in the cold or heat.
- **Q1c.** The result is the same with a 70% end of life. In storage, the data show no clear difference between 90% and 100% charge, so the cap's benefit comes during charging.
- **Q2a and Q2b.** Fast charging cut typical life to 0.26× of slow charging overall, but the damage depends on temperature: severe in the cold (0.13× at 0°C), mild at 40°C (0.69×).
- **Q3a and Q3b.** Temperature explained the most variation (52%). Life was longest at 25°C; cold plus fast charging without a cap was the worst combination, consistent with lithium plating.
- **Q4a and Q4b.** For an owner charging once a day at medium speed, the cap saves about $8 a year; with fast charging, about $38 (Section 6.2).

### 6.2 Q4: Financial Impacts for the Phone Owner

**Q4a asks what battery wear costs a phone owner each year, with and without the cap. Q4b asks how the saving changes with use.** We take the owner's point of view: the money a consumer spends replacing a worn battery. Phone makers bear related costs through warranties and brand reputation, but we do not estimate those.

Battery wear costs money because a battery that wears out sooner must be replaced sooner. We spread the replacement price over the time the battery lasts:

$$ C = P × 365 × u ÷ L \qquad (1) $$

where C is the yearly wear cost in dollars, P is the replacement price ($99; Burkhardt, 2024), u is the number of full charge cycles the owner uses per day and L is the battery life in cycles from our results. The years a battery lasts are L ÷ (365 × u). For example, a battery that lasts 1,000 cycles, used once a day, is used up at 365/1,000 of a battery per year, which costs about $36 a year. The price is the only input from outside the data. Uncertainty comes from L: we use the low and high ends of its 95% confidence interval to give a range for the years and the cost. The saving is the difference between two costs, and its standard error combines the errors of both conditions.

We do not know exactly how many full cycles a typical owner uses. Most owners charge on a fixed daily routine, often overnight; one study found 45% of users charge overnight and only 10% use partial charges (Woody et al., 2020). We therefore use one full cycle per day as the main estimate, and show 0.5 cycles per day (lighter users and top-ups) and 1.5 cycles per day (heavy users who also charge during the day) as scenarios.

*Table 7. Q4a: how long the battery lasts and its yearly wear cost at 25°C, one full cycle per day, $99 replacement, with 95% confidence intervals. ≥ and ≤ mark values based on lower-bound lives (slow charging with the cap).*

| Charge rate | Years lasted, no cap | Years lasted, 90% cap | Wear cost per year, no cap | Wear cost per year, 90% cap | Saving per year |
| --- | --- | --- | --- | --- | --- |
| slow (1/3C) | 5.1 (4.2 to 6.1) | ≥ 7.6 (6.3 to 9.1) | $20 ($16 to $24) | ≤ $13 ($11 to $16) | ≥ $6 ($2 to $11) |
| medium (1C) | 3.7 (3.1 to 4.5) | 5.4 (4.5 to 6.6) | $27 ($22 to $32) | $18 ($15 to $22) | $8 ($2 to $14) |
| fast (5/3C) | 1.3 (1.1 to 1.5) | 2.5 (2.1 to 3.0) | $78 ($65 to $94) | $39 ($33 to $48) | $38 ($22 to $55) |

Our main estimate uses medium (1C) charging, for two reasons. All six cells at 25°C with medium charging wore past 80% before testing ended, so both lives are measured values, not lower bounds. And a full charge in about an hour sits between overnight slow charging and the fastest chargers. At one full charge a day, the battery lasts 3.7 years (95% CI 3.1 to 4.5) without a cap and 5.4 years (95% CI 4.5 to 6.6) with one, so the wear cost falls from $27 (95% CI $22 to $32) to $18 (95% CI $15 to $22) a year, a saving of $8 (95% CI $2 to $14) (Table 7).

![Figure 11. Q4a: yearly battery wear cost at 25°C, one full cycle per day, without and with the 90% cap. Bars are 95% confidence intervals.](../figures/cost_ci.png)

*Figure 11. Q4a: yearly battery wear cost at 25°C, one full cycle per day, without and with the 90% cap. Bars are 95% confidence intervals.*

Figure 11 compares all three charge rates. Fast charging shows how large the benefit can be: capping cuts the wear cost from $78 (95% CI $65 to $94) to $39 (95% CI $33 to $48) a year, a saving of $38 (95% CI $22 to $55). For slow charging the saving is at least $6 (95% CI $2 to $11), because the capped cells never wore out during testing. For Q4b, the saving scales with use: at medium charging it is $4 (95% CI $1 to $7) at 0.5 cycles per day and $13 (95% CI $3 to $22) at 1.5 cycles per day; at fast charging it is $19 (95% CI $11 to $27) and $58 (95% CI $33 to $82). In every case the confidence interval for the saving stays above zero. The cap costs nothing to implement as a software setting; its only trade-off is about 10% less charge available each day.

### 6.3 Uncertainty and Limitations

Every result in this paper carries a 95% confidence interval, and the main ones are precise: identical cells differed by about 18%, while most effects we report are differences of 1.5 times or more. The sensitivity check in Section 5.5 shows that cells which stopped early do not drive any conclusion. The larger uncertainties are about how far lab results carry over to phones, and those are not captured by the confidence intervals:

- **Cell type.** The KIT cells are 3.0 Ah cylindrical cells with an NMC cathode, designed with electric vehicles in mind. Phone batteries are flat pouch cells, often with a different cathode, packed into a warm case.
- **Speed of testing.** The lab cycled cells quickly: medium-charged cells at 25°C reached 80% in 5 to 9 months, while a phone needs years for the same number of cycles.
- **Time-based aging.** Batteries also age with time. In one year, KIT cells stored unused at 25°C lost 8.7% (95% CI 7.8% to 9.7%) of their capacity at 90% charge and 9.8% (95% CI 7.0% to 12.6%) at 100% charge. The years in Table 7 count cycling wear only, so they are upper limits; real batteries will need replacing sooner.
- **Repeat cells.** Each condition's three cells shared one temperature bath, so a bath-level problem would affect all three together. Their separate cycler boards limit, but do not remove, this risk.
- **Discharge and check-ups.** Discharge was fixed at 1C, and check-ups charged every cell to 100% every few weeks. The first likely shortens lab lives; the second likely understates the cap's benefit.

### 6.4 Recommendations and Control

We recommend offering a 90% charge cap as a default, especially for owners who fast-charge, and slowing charging when the phone is cold. To hold the gain (the DMAIC Control step), phone makers could track the share of phones below 80% battery health by age, comparing users with the cap on and off, and confirm the savings on real phone batteries before promising a dollar figure.

## 7. Code and Data Availability

All analysis code, tables and figures, and the script that writes this paper, are in our public repository (https://github.com/DivyanshuKekatpure/sixsigma-phone-charging). Running one command checks the KIT data against its checksums, rebuilds every number, table and figure in this paper from the raw check-up files, then runs automated tests. The KIT data are available at https://doi.org/10.35097/1969 under a CC BY 4.0 license.

## References

Apple Inc. (2025, December 8). About Charge Limit and Optimized Battery Charging on iPhone. Apple Support. https://support.apple.com/108055

Apple Inc. (2026). Buy iPhone 16. Retrieved October 28, 2026, from https://www.apple.com/shop/buy-iphone/iphone-16

Apple Inc. (n.d.). Batteries: Service and recycling. Retrieved October 28, 2026, from https://www.apple.com/batteries/service-and-recycling/

Attia, P. M., Bills, A., Brosa Planella, F., Dechent, P., dos Reis, G., Dubarry, M., Gasper, P., Gilchrist, R., Greenbank, S., Howey, D., Liu, O., Khoo, E., Preger, Y., Soni, A., Sripad, S., Stefanopoulou, A. G., & Sulzer, V. (2022). Review: “Knees” in lithium-ion battery aging trajectories. Journal of The Electrochemical Society, 169(6), Article 060517. https://doi.org/10.1149/1945-7111/ac6d13

Attia, P. M., Grover, A., Jin, N., Severson, K. A., Markov, T. M., Liao, Y.-H., Chen, M. H., Cheong, B., Perkins, N., Yang, Z., Herring, P. K., Aykol, M., Harris, S. J., Braatz, R. D., Ermon, S., & Chueh, W. C. (2020). Closed-loop optimization of fast-charging protocols for batteries with machine learning. Nature, 578(7795), 397–402. https://doi.org/10.1038/s41586-020-1994-5

Besli, M. M., Subbaraman, A., Safaei, F. R. P., Johnston, C., Schneider, G., Ravi, N., Christensen, J., Liu, Y., Doeff, M. M., Metzger, M., & Kuppan, S. (2021). A study of model-based protective fast-charging and associated degradation in commercial smartphone cells: Insights on cathode degradation as a result of lithium depositions on the anode. Advanced Energy Materials, 11(12), Article 2003019. https://doi.org/10.1002/aenm.202003019

Burkhardt, M. (2024, September 15). iPhone 16 Pro battery replacements will cost even more than last year. 9to5Mac. https://9to5mac.com/2024/09/15/iphone-16-pro-battery-replacement/

Diao, W., Saxena, S., & Pecht, M. (2019). Accelerated cycle life testing and capacity degradation modeling of LiCoO2-graphite cells. Journal of Power Sources, 435, Article 226830. https://doi.org/10.1016/j.jpowsour.2019.226830

DXOMARK. (2021). How DXOMARK tests the smartphone battery experience. https://www.dxomark.com/how-dxomark-tests-the-smartphone-battery-experience

Edge, J. S., O’Kane, S., Prosser, R., Kirkaldy, N. D., Patel, A. N., Hales, A., Ghosh, A., Ai, W., Chen, J., Yang, J., Li, S., Pang, M.-C., Bravo Diaz, L., Tomaszewska, A., Marzook, M. W., Radhakrishnan, K. N., Wang, H., Patel, Y., Wu, B., & Offer, G. J. (2021). Lithium ion battery degradation: What you need to know. Physical Chemistry Chemical Physics, 23(14), 8200–8221. https://doi.org/10.1039/D1CP00359C

IDC. (2025, January 13). Worldwide smartphone shipments grew 6.4% in 2024, despite macro challenges according to IDC [Press release]. https://www.idc.com/resource-center/press-releases/worldwide-smartphone-shipments-grew-6-4-in-2024-despite-macro-challenges-according-to-idc/

International Telecommunication Union. (2024, March 20). Electronic waste rising five times faster than documented e-waste recycling: UN [Press release]. https://www.itu.int/en/mediacentre/pages/pr-2024-03-20-e-waste-recycling.aspx

Keil, P., & Jossen, A. (2016). Charging protocols for lithium-ion batteries and their impact on cycle life: An experimental study with different 18650 high-power cells. Journal of Energy Storage, 6, 125–141. https://doi.org/10.1016/j.est.2016.02.005

Li, Y., Liu, K., Foley, A. M., Zülke, A., Berecibar, M., Nanini-Maury, E., Van Mierlo, J., & Hoster, H. E. (2019). Data-driven health estimation and lifetime prediction of lithium-ion batteries: A review. Renewable and Sustainable Energy Reviews, 113, Article 109254. https://doi.org/10.1016/j.rser.2019.109254

Liu, Y.-H., & Luo, Y.-F. (2010). Search for an optimal rapid-charging pattern for Li-ion batteries using the Taguchi approach. IEEE Transactions on Industrial Electronics, 57(12), 3963–3971. https://doi.org/10.1109/TIE.2009.2036020

Luh, M., & Blank, T. (2024a). Comprehensive battery aging dataset: Capacity and impedance fade measurements of a lithium-ion NMC/C-SiO cell [Dataset, version 2: result data]. Karlsruhe Institute of Technology. https://doi.org/10.35097/1969

Luh, M., & Blank, T. (2024b). Comprehensive battery aging dataset: Capacity and impedance fade measurements of a lithium-ion NMC/C-SiO cell. Scientific Data, 11, Article 1004. https://doi.org/10.1038/s41597-024-03831-x

Montgomery, D. C. (2017). Design and analysis of experiments (9th ed.). Wiley.

Rodrigues, M.-T. F., Shkrob, I. A., & Colclasure, A. M. (2020). Fast charging of Li-ion cells: Part IV. Temperature effects and “safe lines” to avoid lithium plating. Journal of The Electrochemical Society, 167(12), Article 120538. https://doi.org/10.1149/1945-7111/abb70d

Saxena, S., Hendricks, C., & Pecht, M. (2016). Cycle life testing and modeling of graphite/LiCoO2 cells under different state of charge ranges. Journal of Power Sources, 327, 394–400. https://doi.org/10.1016/j.jpowsour.2016.07.057

Schindler, S., Bauer, M., Cheetamun, H., & Danzer, M. A. (2018). Fast charging of lithium-ion cells: Identification of aging-minimal current profiles using a design of experiment approach and a mechanistic degradation analysis. Journal of Energy Storage, 19, 364–378. https://doi.org/10.1016/j.est.2018.08.002

Severson, K. A., Attia, P. M., Jin, N., Perkins, N., Jiang, B., Yang, Z., Chen, M. H., Aykol, M., Herring, P. K., Fraggedakis, D., Bazant, M. Z., Harris, S. J., Chueh, W. C., & Braatz, R. D. (2019). Data-driven prediction of battery cycle life before capacity degradation. Nature Energy, 4(5), 383–391. https://doi.org/10.1038/s41560-019-0356-8

Su, L., Zhang, J., Wang, C., Zhang, Y., Li, Z., Song, Y., Jin, T., & Ma, Z. (2016). Identifying main factors of capacity fading in lithium ion cells using orthogonal design of experiments. Applied Energy, 163, 201–210. https://doi.org/10.1016/j.apenergy.2015.11.014

Tahir, M. U., Sangwongwanich, A., Stroe, D.-I., & Blaabjerg, F. (2024). Multi-objective optimization for multi-stage constant current charging for Li-ion batteries. Journal of Energy Storage, 86, Article 111313. https://doi.org/10.1016/j.est.2024.111313

Tomaszewska, A., Chu, Z., Feng, X., O’Kane, S., Liu, X., Chen, J., Ji, C., Endler, E., Li, R., Liu, L., Li, Y., Zheng, S., Vetterlein, S., Gao, M., Du, J., Parkes, M., Ouyang, M., Marinescu, M., Offer, G., & Wu, B. (2019). Lithium-ion battery fast charging: A review. eTransportation, 1, Article 100011. https://doi.org/10.1016/j.etran.2019.100011

USB Implementers Forum. (n.d.). USB charger (USB Power Delivery). https://www.usb.org/usb-charger-pd

Waldmann, T., Wilka, M., Kasper, M., Fleischhammer, M., & Wohlfahrt-Mehrens, M. (2014). Temperature dependent ageing mechanisms in lithium-ion batteries: A post-mortem study. Journal of Power Sources, 262, 129–135. https://doi.org/10.1016/j.jpowsour.2014.03.112

Wheelwright, T. (2026, January 1). 2026 cell phone usage stats: Americans check phones 186 times daily. Reviews.org. https://www.reviews.org/mobile/cell-phone-addiction/

Woody, M., Arbabzadeh, M., Lewis, G. M., Keoleian, G. A., & Stefanopoulou, A. (2020). Strategies to limit degradation and maximize Li-ion battery service lifetime: Critical review and guidance for stakeholders. Journal of Energy Storage, 28, Article 101231. https://doi.org/10.1016/j.est.2020.101231

Zeng, Y., Chalise, D., Lubner, S. D., Kaur, S., & Prasher, R. S. (2021). A review of thermal physics and management inside lithium-ion batteries for high energy density and fast charging. Energy Storage Materials, 41, 264–288. https://doi.org/10.1016/j.ensm.2021.06.008
