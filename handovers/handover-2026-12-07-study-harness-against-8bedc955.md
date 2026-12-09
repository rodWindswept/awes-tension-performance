# Handover Plan: Finishing the `awes-tension-performance` Study Harness Against KTD `8bedc955`

- **Date:** 2026-12-07
- **Target repository:** `/home/rod/Documents/GitHub/awes-tension-performance` (branch `main`, HEAD `b7a60f9`, ahead 3 of `origin/main`, **PRIVATE** repo)
- **Pinned physics engine:** `/home/rod/Documents/GitHub/KiteTurbineDynamics.jl` (`master` pushed to `origin/master` at `8bedc955`; parent physics commit `16fb98f4`)
- **Scope:** Finish Items 2 and 3 on the study side, verify against `KiteTurbineDynamics.jl` `8bedc955`, re-stamp Stage 6 equal-share multi-rotor trends, wind curves, sensitivity audits, and AEP/crossover tables via `models/compute_stage5_aep_crossover.py`.

---

## 1. Operating Rules & Environment Constraints

1. **Strictly sequential execution (Rod directive, 2026-12-07):** Run **one** bounded task at a time. Do **not** launch parallel subagents (repeatedly blew model quota and hit `[Errno 32] Broken pipe`). Run Julia/Python commands directly in the terminal rather than wrapping test/sweep waits inside subagents.
2. **Julia launch command:** Xvfb `:77` is not running on this machine. Launch all Julia study scripts from the `KiteTurbineDynamics.jl` root using:
   ```bash
   cd /home/rod/Documents/GitHub/KiteTurbineDynamics.jl
   xvfb-run -a scripts/ktd-julia /home/rod/Documents/GitHub/awes-tension-performance/simulations/<script>.jl ...
   ```
3. **Python environment:** System `python3` has **no `numpy`**. Keep all Python scripts pure stdlib (`csv`, `math`, `argparse`, `pathlib`).
4. **Canonical AWES terminology (Rod's law):** Use **yo-yo class device** and **kite turbine** in all human-readable prose, tables, plans, and reports. Never use internal shorthand (`Mode A` / `Mode B`) except when quoting literal existing filenames or CSV field values in code spans.
5. **Pre-sweep discipline:** Always run `--dry-run` before multi-row ODE sweeps, verify zero orphan `julia` processes (`pgrep -af julia || true`), and inspect cheap 8-row design-point results before launching 72-row wind curves. Do **not** modify `KiteTurbineDynamics.jl/src/` during this study pass.
6. **Provenance requirement:** Every newly generated CSV row must stamp `ktd_git = 8bedc955` and `backline_model = active_winch`.

---

## 2. Exact Current State on Disk

### A. Upstream Engine (`KiteTurbineDynamics.jl` at `8bedc955` — DONE & PUSHED)
- `16fb98f4`: `disc_rotor_forces` (`src/expansion_rotor.jl`) now applies `cos(elev_angle)^2.0` to axial thrust and `cos(elev_angle)^2.65` to power (alongside existing `cosd(bank)^2.65` on power), with live `elev_angle` passed from `src/ring_forces.jl` and `p.elevation_angle` from `settle_aero_power` in `src/initialization.jl`. `BEM.annulus_span_for_thrust` (`src/bem.jl`) solves the raw 70/30 annulus quadratic without `/ cosd(bank_deg)`, and `_decode_v10_14` (`src/objective_v10.jl`) passes `f = cos(p.elevation_angle)^2.0` in the thrust-budget branch.
- `8bedc955`: re-anchored `test/test_active_winch_static.jl` placed-hub `T_set` pin for the re-sized 5 kW seed.
- Fast unit suite and all 10 slow acceptance tests pass; `master` matches `origin/master`.

### B. Completed & Verified in `awes-tension-performance` (Uncommitted)
- **`models/compute_stage5_aep_crossover.py`** (untracked, 586 lines, pure Python stdlib):
  - Verified against legacy Stage 5 CSVs under `--power-col P_ode_mech_W` (`dv = 0.05`, `v_cutout = 30.0`, `hours = 8760.0`):
    - `data/stage5_aep.csv`: **66/66 PASS** (`max_abs = 0`, `max_rel = 0.0000%`).
    - `data/stage5_crossover.csv`: **44/44 PASS** (`max_abs = 0`, `max_rel = 0.0000%`).
  - Proved legacy Stage 5 tables integrated **mechanical** power (`P_ode_mech_kW` vs `p_mech_avg_W`) rather than electrical grid power (`P_ode_elec_kW` vs `p_elec_avg_W`, which differs by up to `31.84%` in AEP and `29.55%` in crossover) and ratioed unnormalized power rather than tension-normalized specific power (`psi_T`).
  - Supports `--power-col P_ode_elec_W` (default, physically consistent electrical grid basis), `--power-col P_ode_mech_W` (legacy check), and `--crossover-metric {power,psi_t}`. Automatically groups curves by `n_active` (`<= 1` single-rotor ladder vs `> 1` multi-rotor). Byte-identical idempotent.

### C. Partially Updated in `awes-tension-performance` (Uncommitted — Needs Review & Fixes)
- **`simulations/run_stage3_ktd_campaign.jl`** (`+236 / -88` lines modified by prior subagent `deleg_69759e3f/task-1`):
  - Already added:
    1. `fixed_tension_thrust_budget_N(T_lift_N, theta_lift_deg, elev_deg; lam_op=5.4, ct_sizing_tsr=4.1)` (L176–185): computes `T_lift_ax = T_lift_N * cosd(theta_lift_deg - elev_deg)` scaled by `ct_at_tsr(4.1) / ct_at_tsr(lam_op)`, independent of `N`, `n_lines`, `power_split`, `KW`, and genome radii.
    2. `compute_stack_k_mppt(dec, p, n_lines_int, v_wind, elev_deg; lam_target=5.4, v_tip_cap=82.0)` (L205–241): sums power across all rotors in `dec.rotors` using raw annulus area, per-rotor `wind_factor`, `cosd(elev_deg)^2.65`, `cosd(rot.bank_angle_deg)^2.65`, and stack-wide `R_tip_max` tip-speed cap.
    3. `decode_and_size_hardware(x; L, KW, v_design, ...)` (L250–367): separates hardware sizing strictly at `v_design` (accepts no `v_wind` argument) and aligns legacy `thrust_budget_auto` with raw-annulus `cos(elev)^2.0`.
    4. `beam_sizing` and `freeze_hardware_offdesign::Bool=true` kwargs on `run_ktd_case` (L379, L394, L449–451).
  - **Five concrete bugs/gaps verified in `simulations/run_stage3_ktd_campaign.jl` that MUST be fixed in Phase 1** (detailed below).

### D. Untouched Downstream Files
- `simulations/run_stage6_thrust_sweep.jl` (still uses `thrust_budget_auto=true` and `power_split=ps`)
- `simulations/run_stage5_mode_b_wind_sweep.jl` (still sizes hardware/MPPT per wind call, mixes PN-14 `theta = 62.5 deg` on `rung_60kN` vs `57.5 deg` on `s4_pn14_2r4l`, and runs Stage 4 `power_split` cells)
- `simulations/run_stage6_tipcap_audit.jl` (still uses `power_split` without `thrust_budget_N`, only flies `72 m/s` on 2 cells)
- `simulations/run_stage6_wake_audit.jl` (still uses `power_split` without `thrust_budget_N`)
- `simulations/probe_stage6_mass_decomposition.jl` (still duplicates old `max(v_des, v_wind)` and `T_hub_est` decode code inline at L46–99 instead of calling `decode_and_size_hardware`)
- `STAGE6_PLAN.md`, `ROTOR_SIZING_REVIEW.md`, `data/*.csv`

---

## 3. Pre-Computed Reference Numbers (From `deleg_69759e3f/task-1.log` — Do Not Re-Derive)

From `data/stage2_lifter_parity_summary.csv` and exact sky-anchor 2x2 balance (`KiteTurbineDynamics.jl/src/initialization.jl`):

| Case | `T_lift_N` (N) | `theta_lift` (deg) | `elev` (deg) | `T_back` (N) | `T_cyan` (N) | `T_norm = T*sin(th-el)` (N) | `T_ax = T*cos(th-el)` (N) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Falcon (`v = 10 m/s`) | 34,335 | 65.0 | 30.0 | 20,890 | 35,094 | 19,694 | 28,125.6 |
| PN-14 (`v = 10 m/s` opt) | 60,000 | 57.5 | 30.0 | 29,388 | 63,023 | 27,705 | 53,221.0 |
| PN-14 (`v = 12 m/s` opt) | 60,000 | 62.5 | 30.0 | 34,196 | 62,010 | 32,238 | 50,603.0 |

---

## 4. Detailed Step-by-Step Plan

### Phase 1 — Repair the 5 Bugs Found in `simulations/run_stage3_ktd_campaign.jl`

Fix all five items before touching downstream runners:

1. **Freeze `k_auto` at `v_design` (`L431–437`):**
   - *Bug:* `compute_stack_k_mppt` currently receives `v_wind` instead of `v_des`. Below the tip-speed cap `k_auto` cancels `v_wind^3 / v_wind^3`, **but above the tip-speed cap (`w_target = w_cap`) `k_auto` mutates with `v_wind`**, breaking the fixed-machine wind-curve contract.
   - *Fix:* Pass `v_des` into `compute_stack_k_mppt(dec, p, n_lines_int, v_des, elev_deg; ...)` when `freeze_hardware_offdesign && is_offdesign` (or always pass `v_des` for `k_auto`, and rely on the generator's quadratic torque law `k_mp * omega^2` at off-design winds; confirm whether intentional tip-speed capping above `v_design` should instead be handled explicitly in the ODE controller or kept at constant `k_mp`).
2. **Prevent off-design ring-beam regression (`L449–458`):**
   - *Bug:* When a machine needs `pass == 2` or `pass == 3` live-FoS ring resize at `v_design`, independent off-design wind calls (`v_wind != v_design`) skip live resizing (`allow_live_resize = false`) and silently drop back to `pass == 1` (`scale_mult = 1.0`) unless `beam_sizing` was explicitly passed in.
   - *Fix:* Add a small exported-in-file helper `size_design_point_machine(suite, label, x; ...)` (or return `beam_sizing` / `k_mppt` from a dedicated wrapper around `run_ktd_case` without polluting `CSV_COLS`) that runs the `v_design` case first, captures the final converged `sizing` (`beam_sizing`), `d_use` (`tether_d`), and `k_mp` (`k_mppt_override`), and feeds those frozen objects into every off-design `v_wind` call for that rung.
3. **Fix multi-rotor stack diagnostics (`L583–595`):**
   - *Bug 3a (`L583`):* `T_hub_ode` currently computes thrust for `dec.rotors[1]` only (`A_main`), understating total stack axial thrust fed into `compute_trpt_torque_capacity` for `N > 1`. Sum axial thrust across all `rot in dec.rotors` using raw annulus area `pi * (r_out^2 - r_in^2)`, per-rotor `wind_factor`, per-rotor TSR (`r_out` for main rotor, un-banked mean radius for stacked rotors), and `cosd(elev_ode_deg)^2.0`.
   - *Bug 3b (`L594`):* `v_tip = abs(fr.omega_hub) * R_main` ignores `R_tip_max` (computed on `L436` and unused). Use `R_tip_max` (or verify and log `abs(fr.omega_hub) * R_tip_max`) so tip-speed reporting reflects the fastest blade tip in the stack.
   - *Note:* Keep `CSV_COLS` backwards-compatible with `models/compute_stage5_aep_crossover.py` (which reads by column name via `csv.DictReader`). If adding diagnostic columns (e.g., `thrust_budget_N`, `A_total_swept_m2`), append them at the end of `CSV_COLS` and include them in the `SETTLE_ERR` return tuple (`L500–519`) as well.
4. **Implement `--only` and `--dry-run` in `main()` (`L806–820`):**
   - *Bug:* The file header (`L15`) documents `[--only all|designs|elevation|multirotor] [--active|--passive] [--dry-run]`, but `main()` (`L809–820`) throws `Unknown argument` on `--only` and `--dry-run`.
   - *Fix:* Parse `--only <mode>` (alongside bare positional `<mode>` for backwards compatibility) and `--dry-run` cleanly in `main()`.
5. **Quick Phase 1 smoke verification (no bulk sweep yet):**
   - Run a 5-second no-ODE Julia check verifying:
     - `fixed_tension_thrust_budget_N(34335.0, 65.0, 30.0)` is invariant across `N = 1..4` and independent of `power_split` (`0.40` vs `0.60` vs `1.00`).
     - `decode_and_size_hardware` at `v_design = 10.0` produces bit-identical `dec`, `d_use`, `sizing` regardless of what `v_wind` a caller later flies.
     - `run_stage3_ktd_campaign.jl --dry-run` exits `0`.

---

### Phase 2 — Confirm Two Design-Matrix Decisions Before Updating Downstream Runners

Check both items (and confirm with Rod if either changes an earlier study convention):

1. **PN-14 `theta_lift` uniformity (5 deg discrepancy in current repo):**
   - From `data/stage2_lifter_parity_summary.csv`: PN-14 peaks at `theta_lift = 57.5 deg` at `v = 10 m/s` (`F_vert = 50.60 kN`) and `theta_lift = 62.5 deg` at `v = 12 m/s` (`F_vert = 53.22 kN`).
   - Currently `run_stage5_mode_b_wind_sweep.jl` flies `rung_60kN` (`v_design = 12 m/s`) at `62.5 deg`, while `s4_pn14_2r4l` (`v_design = 12 m/s`) and all Stage 6 scripts fly PN-14 at `57.5 deg`.
   - **Required rule:** Every apples-to-apples comparison across `N = 1, 2, 3, 4` for PN-14 MUST share the same `theta_lift` and `v_design`. Recommended default: `theta_lift = 62.5 deg` for the `v_design = 12.0 m/s` PN-14 wind-curve/equal-share machine (matching `rung_60kN` and Stage 2 `v = 12 m/s` parity), or `57.5 deg` across all `N = 1..4` if explicitly anchoring the `v = 10 m/s` operating point — confirm choice with Rod before running the 72-row sweep.
2. **Genome fairness across `N = 1..4` (`n_lines` and `r_hub`):**
   - In `run_stage6_thrust_sweep.jl` (L29–36), `N = 1` uses `n_lines = 6` (`r_hub = 14.5 / 17.5 m`), whereas `N = 2, 3, 4` use `n_lines = 4` and a hand-shrunk `r_hub` (`13.05, 12.04, 11.46` / `15.75, 14.52, 13.83`) inherited from Stage 4 `power_split` runs.
   - `power_split` MUST be retired in fixed-tension thrust-budget mode (`design_from_vector_v10` ignores `power_split` when `thrust_budget_N !== nothing`, so stop storing fake per-row `ps` tables in Stage 6 scripts).
   - Before locking the `CELLS` genomes for `N = 1..4`, run the updated no-ODE `probe_stage6_mass_decomposition.jl` comparing (a) fixed `n_lines` and fixed `r_hub` across `N = 1..4` vs (b) the legacy tapered `r_hub` / `n_lines = 4` genomes, checking lowest-rotor ground clearance (`> 0 m`), lift margin (`> 1.5`), `m_air_net`, and `Do_max`. Pick the physically clean, apples-to-apples matrix (per Rod's equal-share ruling to retire arbitrary per-`N` hand-shrink tables) and document it.

---

### Phase 3 — Update All 5 Downstream Study Scripts

1. **`simulations/probe_stage6_mass_decomposition.jl`:**
   - Remove duplicated inline decode/tether/beam-sizing code (`L46–99`) and call `decode_and_size_hardware(...)` + `fixed_tension_thrust_budget_N(...)` + `compute_stack_k_mppt(...)` from `run_stage3_ktd_campaign.jl`.
   - Run it (no ODE, ~10 s) to verify geometry, clearance, `m_air_net`, `Do_max`, and component mass shares under KTD `8bedc955` before any ODE spend.
2. **`simulations/run_stage6_thrust_sweep.jl`:**
   - Replace `thrust_budget_auto=true` and `power_split=ps` with explicit `thrust_budget_N = fixed_tension_thrust_budget_N(spec.T_lift_N, spec.theta, spec.elev)`.
   - Remove the `ps` column from `CELLS`.
   - Optionally add a `--wind-sweep` flag (or keep a clean companion `simulations/run_stage6_wind_sweep.jl`) that freezes design-point `beam_sizing`, `tether_d`, and `k_mppt_override` once per cell at `v_design` and sweeps `v_wind = 4.0:1.0:15.0` with `--slice k n` and `--dry-run`.
   - Verify `--dry-run` exits `0`.
3. **`simulations/run_stage5_mode_b_wind_sweep.jl`:**
   - Use the Phase 1 design-point freeze helper so each rung runs/sizes ONCE at `v_design` (capturing converged `beam_sizing`, `tether_d`, and `k_mppt_override`) and passes those frozen values into every `v_wind = 4..15 m/s` row.
   - Note: with `--slice k n`, slicing by rung (or caching the `v_design` hardware snapshot per rung inside each slice before iterating winds) guarantees every `v_wind` row of a rung uses the exact same physical machine even across slices!
   - Reconcile PN-14 `theta_lift` (`rung_60kN` vs multi-rotor cells) per Phase 2.
   - Update multi-rotor rungs from Stage 4 `power_split` cells (`s4_*`) to the Stage 6 fixed-tension equal-share frontier cells (or support `--family stage6_equal_share` writing to `data/stage6_mode_b_wind_sweep_s$(k)of$(n).csv` so legacy `data/stage5_mode_b_wind_sweep.csv` stays untouched as the retired baseline).
   - Verify `--dry-run` exits `0`.
4. **`simulations/run_stage6_tipcap_audit.jl`:**
   - Switch from `power_split=ps` to explicit `thrust_budget_N = fixed_tension_thrust_budget_N(...)`.
   - Fly both `v_tip_cap = 82.0` and `72.0` (4 rows: 2 points x 2 caps) on the winning equal-share cell(s) writing to `data/stage6_tipcap_audit_restamp.csv` (keep legacy `data/stage6_tipcap_audit.csv` untouched).
   - Verify `--dry-run` exits `0`.
5. **`simulations/run_stage6_wake_audit.jl`:**
   - Switch from `power_split=r.ps` to explicit `thrust_budget_N = fixed_tension_thrust_budget_N(...)`.
   - Sweep `p_d in {1.00, 0.85, 0.70}` on the equal-share multi-rotor cells (`N = 2` minimum per `STAGE6_PLAN.md` item 3 = 6 rows, or `N = 2, 3, 4` = 18 rows), writing to `data/stage6_wake_audit_restamp_s$(k)of$(n).csv`.
   - Verify `--dry-run` exits `0`.

---

### Phase 4 — Cheap Verification Gate (Before Bulk Sweeps)

1. Run `probe_stage6_mass_decomposition.jl` (no ODE) and inspect all 8 `N = 1..4` cells (Falcon + PN-14): confirm positive ground clearance, sane `m_air_net`, `tether_d_mm`, `Do_max_mm`, and `N`-independent `thrust_budget_N`.
2. Run the **8-row** `run_stage6_thrust_sweep.jl` (`--slice 1 1` or `--slice 1 2` + `--slice 2 2`):
   ```bash
   cd /home/rod/Documents/GitHub/KiteTurbineDynamics.jl
   xvfb-run -a scripts/ktd-julia /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage6_thrust_sweep.jl --slice 1 1
   ```
3. **Stop-and-check gate before launching wind curves:**
   - Confirm `ktd_git == 8bedc955` and `backline_model == active_winch` on all 8 rows.
   - Inspect `status`, `P_ode_mech_kW`, `P_ode_elec_kW`, `psi_T_ode_elec`, `fos_ring`, `fos_tether_phys`, `n_slack`, `clearance_m`, `v_tip_ms`, `resize_passes`.
   - Confirm which rotor count (`N = 1, 2, 3, or 4`) now leads under honest stacked-rotor `cos(elev)^2.65` + fixed-tension equal-share thrust sizing + multi-rotor `k_auto` (recall the old `N = 2` peak was inflated by the missing `cos(elev)^2.65` on rotor 2, the 1.6x `thrust_budget_auto` jump, and the 1-rotor `k_auto` bug).
   - Report the 8-row table to Rod before burning compute on the full 4–15 m/s wind curves.

---

### Phase 5 — Full Re-Stamp Sweeps & AEP / Crossover Regeneration

Only after Phase 4 passes cleanly:

1. **Equal-share wind curves (`v_w = 4..15 m/s`):**
   - Fly the equal-share `N = 1, 2, 3, 4` cells (or `N = 1` + winning multi-rotor cells; note `N = 1` under fixed-tension `thrust_budget_N` is NOT identical to the old power-mode ladder, so fly `N = 1` too under the same fixed-tension contract!) across `4..15 m/s` in slices, merge with header preservation, verify exact row count and `ktd_git == 8bedc955` on every row.
   - Save merged CSV as `data/stage6_equal_share_wind_sweep.csv` (leaving legacy `data/stage5_mode_b_wind_sweep.csv` untouched).
2. **Sensitivity re-checks on equal-share cells:**
   - Run `run_stage6_wake_audit.jl` -> `data/stage6_wake_audit_restamp.csv`.
   - Run `run_stage6_tipcap_audit.jl` -> `data/stage6_tipcap_audit_restamp.csv`.
3. **Regenerate AEP & crossover tables (no ODE, pure stdlib Python):**
   - Primary electrical grid-output basis (both power ratio and tension-normalized `psi_T` ratio):
     ```bash
     cd /home/rod/Documents/GitHub/awes-tension-performance
     python3 models/compute_stage5_aep_crossover.py \
       --wind-sweep data/stage6_equal_share_wind_sweep.csv \
       --power-col P_ode_elec_W \
       --crossover-metric psi_t \
       --write \
       --aep-out data/stage6_aep_restamp.csv \
       --crossover-out data/stage6_crossover_restamp.csv
     ```
   - Verify idempotency by writing to `/home/rod/.hermes/cache/scratch/aep_check.csv` + `cross_check.csv` and confirming `cmp` exits `0`.
   - Also verify legacy reproduction stays intact (`python3 models/compute_stage5_aep_crossover.py --power-col P_ode_mech_W --verify` -> 66/66 AEP + 44/44 crossover PASS).

---

### Phase 6 — Documentation, Provenance Audit & Commit

1. Verify every new CSV in `data/` has:
   - exact expected row count (no truncated slices),
   - `ktd_git == 8bedc955` on 100% of rows,
   - `backline_model == active_winch` on 100% of rows,
   - no unexplained `SETTLE_ERR` or sustained operating-point slack.
2. Update `STAGE6_PLAN.md` and `ROTOR_SIZING_REVIEW.md` using canonical AWES terminology (**yo-yo class device** / **kite turbine**):
   - record the `8bedc955` physics baseline and fixed-tension thrust-budget contract,
   - record the verified electrical-basis AEP and `psi_T` crossover results alongside a brief note retiring the `62f0b7a1` / Stage 4b / mechanical-power Stage 5 baselines.
3. Commit the study harness, `models/compute_stage5_aep_crossover.py`, re-stamped CSVs, and updated Stage 6 docs in `awes-tension-performance` (ask Rod before pushing; note `main` is already `ahead 3` of `origin/main` and repo is PRIVATE).

---

## 5. Quick-Reference File Index

- Shared eval harness (partially updated): `simulations/run_stage3_ktd_campaign.jl`
- Mass decomposition probe (no ODE): `simulations/probe_stage6_mass_decomposition.jl`
- Stage 6 design-point thrust sweep: `simulations/run_stage6_thrust_sweep.jl`
- Stage 5/6 wind-curve sweep: `simulations/run_stage5_mode_b_wind_sweep.jl`
- Stage 6 tip-speed cap audit: `simulations/run_stage6_tipcap_audit.jl`
- Stage 6 wake-model audit: `simulations/run_stage6_wake_audit.jl`
- Verified AEP & crossover script (DONE): `models/compute_stage5_aep_crossover.py`
- Lifter parity reference table: `data/stage2_lifter_parity_summary.csv`
- Active plans to update after re-stamp: `STAGE6_PLAN.md`, `ROTOR_SIZING_REVIEW.md`
- Prior subagent trace with pre-computed sky-anchor tables: `/home/rod/.hermes/cache/delegation/live/deleg_69759e3f/task-1.log` (lines 313–364)
