# Stage 4 Plan — Mode B optimisation sweep at Falcon 34.3 kN and PN-14 60 kN

Status: **planned, approved by Rod 2026-12-05.** Runs on the corrected engine
(KiteTurbineDynamics.jl `master` after the three active-winch fixes —
see `DECISIONS.md [2026-12-05]` and the handover in `handovers/`).

## Why

Cubic mass scaling handicaps large single-rotor Mode B machines against
optimised Yo-Yo benchmarks: one big rotor means heavy rings and heavy blades
per unit swept area. Before the Stage 4–6 cross-mode comparison
(`METHODOLOGY.md`), Mode B gets the same courtesy Yo-Yo receives: a targeted
optimisation pass at the two large-scale comparison points, exploring
**higher rotor counts, smaller blades, and higher blade counts** on stacks
with more rotors.

## The two target points

| Point | Tension | Tether | Wind | Source |
|---|---|---|---|---|
| Falcon 34.3 kN | `T_lift = 34,335 N` | 95 m | 10 m/s | Suite B `hw_falcon_34.3kN_v10` |
| PN-14 60 kN | `T_lift = 60,000 N` | 125 m | 10 m/s | Suite B PN-14 row |

## Sweep axes (per point)

Starting genome: the Suite B Falcon seed `X_FALCON = [14.5, 3.6, 2.0, 6.0,
-0.3, 1.0, 8.0, 12.0, 0.72, 0.5]` (and the PN-14 analogue), then:

1. **Rotor count** 1, 2, 3, 4 stacked rotors (the Suite D coaxial path),
   holding total swept area near constant as the count rises.
2. **Blade radius** scaled 0.5×–1.0× of the single-rotor seed (smaller blades,
   more of them).
3. **Blade count per rotor** 6–12 (x[6] genome slot) and **line count** 4, 6, 8
   (x[4] genome slot) — the k_mppt sizing stays on `safe_cp_bem(n, λ)`, the
   ODE flies `BEM.cp_ode`; never double-apply the blade-count surface.
4. Ring sizing: `upgrade_beam_sizing_for_tension` at `fos_design = 3.25`
   (script-side, unchanged from the v4 campaign).
5. Lift device: `StackedLifterParams` at constant tension per point, elevation
   per the Suite B convention (Falcon 65°, PN-14 65°).

Grid: 4 rotor counts × 3 blade-radius scales × 3 line counts = 36 rows per
point, plus the 3 blade-count variations on the best cell of each rotor count
(+9). ~45 rows/point, ~90 rows total. Each row = one ODE case (~2–4 min) —
run in parallel over cores, overnight-class job. If the early rows show a
degenerate attractor, kill the sweep (Rod: never burn compute on garbage).

## Metrics and gates (same as Stage 3 v4)

- `P_ground` (mechanical, generator shaft) and `P_ground / T_op` (specific
  power per unit operating tension — the paper's headline metric).
- `n_slack == 0` at the operating point (tension-only law).
- Ring factor of safety `FoS_ring ≥ 2.5`; tether physical FoS ≥ 1.0 at peak.
- CSV provenance per row: `ktd_git` hash + physics-era + geometry fingerprint
  (the standing rule — bit-identical reproduction).

## Runner mechanics

- Script: `simulations/run_stage4_mode_b_sweep.jl` (to write; reuse the
  `run_stage3_ktd_campaign.jl` build helpers — `design_from_vector_v10`,
  `build_case`, `upgrade_beam_sizing_for_tension`, `safe_cp_bem`).
- Launch: `DISPLAY=:77` + `scripts/ktd-julia` on the desktop,
  `terminal(background=true, notify=true)`; **dry-run pass first** (build all
  rows, write fingerprint headers, exit) — never a live sweep without it.
- Output: `data/stage4_mode_b_sweep_falcon.csv`, `..._pn14.csv`, committed on
  `main` when green.
- Winner selection: per point, best `P_ground/T_op` among rows with all gates
  green; that winner becomes the Mode B representative for Stages 5–6.

## Run 1 results (2026-12-05, engine `0350790c`)

All 30 rows PASS, zero slack at the operating point, all gates green.
Headline: **the 2-rotor / 4-line family wins both points**, confirming the
cubic-scaling hypothesis. Specific power (P_ground per unit operating
tension) rises by 85 to 89 per cent over the single-rotor baseline at fixed
tension.

| Point | Baseline single-rotor | Best cell (2 rotors, 4 lines) | Gain |
|---|---|---|---|
| Falcon 34.3 kN | 37.22 kW, 1.08 W/N | **70.34 kW, 2.05 W/N** | +89 % |
| PN-14 60 kN | 42.52 kW, 0.71 W/N | **78.52 kW, 1.31 W/N** | +85 % |

The 3-rotor / 4-line cell also beats the baseline at both points (63.95 kW
and 67.42 kW). Lines/blades = 8 hurts everywhere (over-solidity). The
smaller-blade variants trade power down as expected.

Two engine facts recorded for the next pass:

- The fix alone recovers the Falcon baseline: the same single-rotor genome
  reads 37.22 kW on the corrected engine against 32.63 kW in campaign v4
  (oversized rotating bridles) and 36.87 kW in v3 (passive). The winch with
  strength-sized lines now beats the passive v3 operating point.
- The builder caps concurrent rotors at 3 (`objective_v10.jl`: the
  2026-08-25 clamp). The rows labelled `r4_*` flew 3-rotor machines with
  smaller blades, not 4-rotor machines. Lifting the clamp is an engine
  decision for Rod before a true 4-rotor cell exists.

CSVs: `data/stage4_mode_b_sweep_falcon.csv` and
`data/stage4_mode_b_sweep_pn14.csv` (15 rows each, `ktd_git=0350790c` per row).

## Trend curve (2026-12-05, engine `49633643` — the 4-rotor clamp lift)

The rotor-count clamp was lifted to 4 (test-first, wind-blocking decode pinned
at `[BF, BF, BF, 1.0]`), and the true 4-rotor rows re-ran. The specific-power
trend at 4 lines/blades per rotor:

| Point | 1 rotor | 2 rotors | 3 rotors | 4 rotors |
|---|---|---|---|---|
| Falcon 34.3 kN | 52.73 kW · 1.54 W/N | **70.34 kW · 2.05 W/N** | 63.95 kW · 1.86 W/N | 52.73 kW · 1.54 W/N |
| PN-14 60 kN | 61.28 kW · 1.02 W/N | **78.52 kW · 1.31 W/N** | 67.42 kW · 1.12 W/N | 54.04 kW · 0.90 W/N |

**Two rotors is the peak** at both points; three and four rotors give the
wake-blocked upper rotors less and less to work with, and the ring structure
eats the rest. The 4-rotor machine lands back at single-rotor power with a
lower ring factor of safety. The `power_split` sizing knob was NOT swept in
this pass (fixed per rotor count: 0.60/0.55/0.40/0.35) — it is the obvious
next optimisation axis if a 3- or 4-rotor revival matters.

## Daisy mast-test point (Rod, 2026-12-05)

The 2020-04-29 mast-mount trial logs a **PTO tension channel on the ground
station** (`Ten-g`, 2,938–108,118 g, mean ≈ 720 N) in
`~/Documents/kites/Test Data/2020 April 29 Mast Mount 6 rotor test/29April all
data.csv` — extend `parse_april29.py` (KTD.jl `scripts/report/`) to carry it
with the correct PTO label. Per Rod (2026-12-05): this is PTO tension only; the
lifter-side tension was fixed by the weight in the bucket hung over the pulley
at the top of the mast (a rough field measurement, still useful — more detail
in the test-data folder, Oliver's PhD, or Rod's records). Placement in the
100–500 N low-tension anchor table: the mean sits above the bracket — Rod
decides whether it fits as the mast-test row.

## Then Stages 5–6 (per METHODOLOGY.md)

1. Cross-mode sweep (Mode A Yo-Yo vs Mode B TRPT) across the full 100 N–200 kN
   ladder and four hardware lineages.
2. Sensitivity audit + Weibull annual energy production.
3. `figures/` (8 planned figures, METHODOLOGY.md §figures) and `paper/`.
