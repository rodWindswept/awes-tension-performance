# Stage 6 Plan — Sensitivity Audit, Figures, Paper

Status: **active, 2026-12-06.** Follows `METHODOLOGY.md` §6. Stage 5 is
closed (cross-mode tables, wind curves, AEP, crossover committed); Stage 4b
(power_split-optimised 3/4-rotor families) is closed. The audit answers one
question per axis: how far can a plausible modelling choice move the
cross-mode conclusion?

**Interrupt landed 2026-12-06:** the rotor-sizing contract re-baselined the
Mode B multi-rotor family — see `ROTOR_SIZING_REVIEW.md` (items 2–5 landed,
KTD master `62f0b7a1`). The Stage 4b power_split numbers are RETIRED
(equal-share thrust sizing ignores power_split). Figures and paper stay
paused until the re-stamp below lands.

## Item 6 re-stamp — work order (the "re-stamp plan")

The verified equal-share trend (fixed line tension, `stage6_thrust_sweep_*.csv`):
Falcon 1/2/3/4-rot 36.7 / **64.9** / 53.6 / 38.5 kW; PN-14 41.4 / **72.4** /
55.4 / 36.4 kW. N=1 rows bit-identical to the Stage 5 ladder singles.

1. **Wind curves for the equal-share family** (the only fresh ODE spend).
   Extend the thrust-sweep runner with a 4–15 m/s wind loop (12 winds) for
   the thrust-mode **2/3/4-rotor** cells × both points = 72 rows, 6 slices.
   The 1-rotor curves are the committed ladder rows (bit-identical — reuse,
   do not re-fly). Runner passes `thrust_budget_auto=true` through
   `run_ktd_case`; FAIL rows at the envelope edges are recorded as honest
   limits (P = 0 in AEP), same as Stage 5.
2. **AEP + crossover re-derivation** (no ODE). Same Stage 5 recipe
   (Rayleigh k=2, 6/8/10 m/s, linear interp 4–15 m/s, P = 0 below cut-in,
   clamp at P(15), 8760 h/yr, identical both modes) with the equal-share
   2-rotor cells as the Mode B multi-rotor frontier. New files
   `data/stage6_aep_restamp.csv` / `data/stage6_crossover_restamp.csv`; the
   old files stay untouched as the retired baseline.
3. **Sensitivity re-checks on the new sizing.** Wake: 1 thrust-mode 2-rotor
   cell × 3 strengths × 2 points = 6 rows (leverage was ≤3.2% on the legacy
   cells — re-measure on the new sizing, do not re-attribute). Tip-cap:
   1 cell × 72/82 m/s × 2 points = 4 rows (was bit-identical). All other
   axes re-rank the new CSVs analytically.
4. **Figures + paper** resume from the re-stamped CSVs; the paper's Mode B
   section quotes the verified trend above and documents the retired
   fixed-power baseline as superseded.

Acceptance: N=1 wind rows bit-identical to the ladder rows (column diff);
slices merge with exact row counts; per-row `ktd_git` = `62f0b7a1`; AEP
script idempotent. No further KTD src changes expected — if any, fast suite
+ acceptance on the final code again.

## Axes

- **W — wake model (FIRST-CLASS, Rod 2026-12-06).** The multi-rotor cells fly
  on the 2026-08-26 viewer-review rule: every rotor except the lowest sees
  `wind_factor = 0.85^(1/3) ≈ 0.9473` (15% power de-rate), spacing-independent,
  one de-rate per rotor regardless of how many rotors are upwind. Provenance:
  Rod's judgment call, not a literature model. Audit: sweep the de-rate
  strength (no wake / 0.85 / 0.70 power) at the best 2/3/4-rotor cells × both
  points, and report the model's leverage on the trend curve + crossover.
  Documented variants (cumulative de-rate per upwind rotor, spacing-dependent
  recovery) go in the report as model uncertainty with a literature
  cross-check (coaxial tandem-rotor wakes).
- **A — aero.** Mode A envelope L/D (class-I 5.69 vs a 4.3 low case); tip-speed
  cap 82 m/s (72–82); elevation cosine exponent 2.65 (2.0–3.0, analytic from
  the committed CSVs where the ODE would be idle spend).
- **S — structure.** Ring FoS target 2.5 vs 3.5 (analytic re-rank of committed
  rows); tether drag coefficient ±25% (re-rank); bank derate exponent ±0.25.
- **O — operational.** Rayleigh k=2 vs Weibull k=2.4; duty cycle 70–90%;
  site means 6/8/10 m/s; shear on/off (the ladder already flies shear-off —
  shear ON is the variant).
- **E — electrical.** Drivetrain efficiency 0.95³ vs 0.93³ vs 0.97³ (analytic
  on both modes).

## ODE spend

Only two axes are worth fresh ODE rows: **W** (18 rows: 2 points × 3 rotor
counts × 3 wake strengths) and **A tip-cap** (6 rows: best 2-rotor cells at
72/82 m/s). Everything else re-ranks the committed CSVs analytically.

## Deliverables

1. `data/stage6_wake_audit.csv` — the W sweep (this turn).
2. `data/stage6_sensitivity.csv` — one row per axis×variant: the resulting
   crossover/AEP delta for each mode and the axis' leverage rank.
3. `figures/` — the 8 planned figures (METHODOLOGY §6), rebuilt from the
   committed stage CSVs.
4. `paper/manuscript.md` — with the wake-model section carrying the full
   provenance, the sensitivity table, and the uncertainty statement.
5. `STAGE6_PLAN.md` (this file) updates as each axis lands.
