# Stage 5 Plan — Cross-Mode Sweep (Mode A Yo-Yo vs Mode B TRPT)

Status: **active, 2026-12-06.** Follows `METHODOLOGY.md` §4–§5. Stage 3 (Mode B
ODE ladder) and Stage 4 (Mode B optimisation) are closed; Stage 5 assembles the
cross-mode comparison, produces the Mode B wind-speed power curves, and
computes both AEPs. Stage 6 (sensitivity audit, figures, paper) follows.

## Inputs (all committed)

- **Mode A (yo-yo):** `data/stage2_yoyo_tension_envelope.csv` — Fechner
  quasi-steady pumping model, T_op from 100 N upward, v_w 4–15 m/s, ψ_T mech
  and elec per row. `data/stage2_yoyo_benchmarks.csv` — hardware validation
  points (Kitepower V3/Falcon, SkySails PN-14, Ampyx AP-3, AlphAnemo).
  `models/yoyo_pumping.py` — the model authority.
- **Mode B (TRPT):** `data/stage3_ktd_ode_designs.csv` (v6, engine `c236ba3b`) —
  the tension ladder 324 N → 200 kN, ODE-verified. `data/stage4_mode_b_sweep_*.csv`
  — optimised Falcon 34.3 kN / PN-14 60 kN cells (engine `49633643`).
- **Sites:** Rayleigh k=2 at 6/8/10 m/s mean (METHODOLOGY §4).

## Deliverables

1. `data/stage5_cross_mode.csv` — one row per (mode, tension, wind): P_ground
   mech/elec, ψ_T, regime, validation tier. Mode A rows come from the Stage 2
   envelope; Mode B rows come from the ODE ladder, tagged `ODE-verified`.
2. `data/stage5_mode_b_wind_sweep.csv` — NEW ODE runs: the Mode B power curve
   P(v_w) for v_w = 4–15 m/s at each ladder tension point (the v6 campaign
   flew each rung at one design wind; AEP needs the curve). Runner:
   `simulations/run_stage5_mode_b_wind_sweep.jl` (reuses the Stage 3 campaign
   helpers; slices, same gates, k_mppt held at the rung's design value).
3. `data/stage5_aep.csv` — AEP (MWh/yr) for both modes per site (6/8/10 m/s):
   Mode A from the Stage 2 manifest numbers; Mode B from the wind sweep power
   curves integrated over the Rayleigh distribution.
4. `data/stage5_crossover.csv` — P_TRPT/P_yoyo on the (T_op, v_w) grid, with
   the governing bottleneck per cell (tether drag / winch limit / elevation
   cosine loss / tip speed / torsional collapse / ring FoS).

## Fairness rules (METHODOLOGY §3)

- Same ψ_T definition both modes: P_ground / T_op with T_op = peak traction
  tension (A) vs steady lift-line tension (B).
- Report P/T_ground,total for Mode B (lift + backline anchors) next to
  P/T_lift.
- Matched wind at hub height is the primary basis; altitude-adjusted shear
  goes in the sensitivity audit (Stage 6).
- Every Mode B point carries its validation tier; no analytical extrapolation
  masquerades as ODE data.

## Order of execution

1. Cross-mode assembly script (this stage, first) — merges the committed
   inputs, writes `stage5_cross_mode.csv`.
2. Wind-sweep runner + dry-run + 8-slice launch (~100 ODE rows).
3. AEP + crossover tables from the wind sweep.
4. Stage 6: sensitivity audit, 8 figures (`figures/`), `paper/manuscript.md`.
