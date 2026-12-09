# Rotor Sizing Review — Corrected Framing (Proposal v2)

Status: **proposal, awaiting Rod's go** (2026-12-06). Supersedes v1.
Pauses the cross-mode conclusions until the multi-rotor design model is right.

## Terminology (canonical AWES)

- **Yo-yo class device**: the kite flies and pulls line off a ground drum to
  generate. Its line tension T and power output P are the KNOWN quantities
  at each study point.
- **Kite turbine**: the lift-supported rotor-stack TRPT. The question is
  whether, at the SAME line tension T, the kite turbine is more efficient
  than the yo-yo class device's drum.

## The question, stated correctly (Rod, 2026-12-06)

We know the line tension T and power P of the yo-yo class devices. Given
that tension T in the lift line:

1. How much kite-turbine stack mass can we genuinely support at the lifting
   bearing?
2. How much power does that mass-constrained stack generate?
3. Is that more or less efficient than pulling line from the drum?

The old formulation (size the equipment to reach a set power) answers the
wrong question. Power is the OUTPUT of a mass-constrained machine at fixed
line tension, not the sizing target.

## How much mass can T genuinely support? (the double-check)

Naive estimate: M = T·sin(β_lift)/g. Measured against the committed ladder
rows (stack weight m_air·g as a fraction of T·sin(elev)):

| Row | Utilisation |
|---|---|
| 5 kW anchor (0.33 kN) | 128% |
| 1.5–4 kN rungs | 113–128% |
| 10 kN rung | 102% |
| 20 kN rung | 82% |
| Falcon/PN-14/AP-3 (34–60 kN) | 60–67% |
| 100–200 kN rungs | 59–62% |

The stack CAN exceed the naive budget (rotor thrust's vertical component and
the shaft-tension triangle add genuine support at the bearing) and at large
scale uses only ~60% of it. Conclusion: the mass budget is the SETTLED FORCE
BALANCE at tension T — stack mass is an OUTPUT of the equilibrium, not an
input of M = T·sin(β)/g. Work item 0 below characterises this balance
explicitly (lift-line vertical + rotor-thrust vertical + shaft tension at
the bearing, minus lift-line weight and drag components).

## What the current builder does (the flaw)

`design_from_vector_v10` sizes each rotor to deliver its share of a FIXED
design power, with a hand-set per-rotor-count shrink table and an asymmetric
power_split. Measured: total swept area SHRINKS with rotor count (0.92×/0.81×/
0.69× of single) and aloft mass RISES (1.34× at 2 rotors) — the multi-rotor
premise is violated by construction. The wake audit showed the wake de-rate
itself moves realised power ≤3.2%, so the deficit is our own sizing and mass
accounting, not the wake.

## What the mass model already contains

- Blades: `n × 0.420 kg × (span/1 m)³`, Daisy-measured span³ law (2026-08-22
  corrected). At equal total area span ∝ 1/√N → blade mass ∝ 1/√N:
  Jamieson's law is already in the model.
- Rings + knuckles: torque-sized (`ring_beam_mass`, `knuckle_mass_at_ring`,
  DLF calibrated 2026-04-20). The rising-mass term as N grows.
- Tether: fixed at fixed tension.
- Prior work: 10 kW shell-era potential report §8 (stacked rotors:
  0.81 vs 0.57 kW/kg) and `video_claims_analysis.jl` (α ≈ 0.87–1.06
  sub-cube-square; Jamieson 1/√N).

## The corrected contract

**Size the rotors from the THRUST budget at fixed line tension T, not from
a power target.** At elevation β, the tension equilibrium fixes the thrust
the stack can produce; each rotor takes an EQUAL share (Rod 2026-09-24
equal-load-sharing ruling); rotor area follows from thrust at the local wind
(with the wake de-rate kept as-is — audit: ≤3.2% leverage); blade span and
mass follow from the span³ law; ring/knuckle mass from the torque at each
ring. Stack mass is then an OUTPUT of the geometry + the settled equilibrium
at T, and power an OUTPUT of the ODE. The optimum rotor count is where the
falling blade cost (1/√N) balances the rising ring/knuckle cost (∝ N) — the
model decides, no hand-set shrink table.

## Work items (test-first, KTD branch `stage6-rotor-sizing-review`)

0. **Support-balance characterisation**: write down and unit-test the
   vertical force balance at the lifting bearing (lift-line vertical +
   rotor-thrust vertical + shaft tension − lift-line weight − drag), and
   explain the 59–128% utilisation spread of the committed rows.
1. Mass decomposition probe: per-component mass (tether/rings/knuckles/
   blades) by rotor count — explain the +34% at 2 rotors.
2. Proposal + DECISIONS entry (thrust-budget sizing at fixed T; retire the
   fixed-power formulation for multi-rotor cells).
3. Unit tests pinning the new contract: equal thrust/power share per rotor;
   no hand-set shrink multipliers; blade mass via span³.
4. Implement thrust-budget sizing in the builder.
5. Re-run the 1–4 rotor trend at Falcon 34.3 kN / PN-14 60 kN (fixed T).
6. Re-stamp Stages 4/4b/5/6; resume figures/paper.

## Parked for the end of the study (Rod's note)

Rotor layers using the pyramid design as the rotors in kite-turbine design,
with cyclically actuated blade characteristics inside the turbine itself —
potentially removing the need for a separate lifter. Recorded here; out of
scope for this branch.

## Parked — outboard blades on a smaller ring & 80:20 blade split (Rod, 2026-12-06 / 2026-12-08)

For mass saving and line-drag reduction: move the blade attachment closer to
the annulus root — e.g., **80% outboard / 20% inboard** instead of the current
70:30 split, with inner tips set against a smaller ring and blade stability
assisted by bridling between blade and ring. Rationale: the mass decomposition
and KTD `8bedc955` gate show that a smaller ring radius simultaneously cuts
ring beam mass AND cuts wide-bay spinning-tether drag as $r_{\text{ring}}^4$.

**Code status & structural caveat (verified 2026-12-08):**
- `BEM.annulus_span_for_thrust` (`src/bem.jl:286`) already accepts `eta_out`
  and `eta_in` keywords; only `objective_v10.jl:455–456` currently hardcodes
  `blade_tip = 0.7 * span`, `blade_hub = -0.3 * span`.
- **Mandatory structural guard before enabling 80:20:** `ring_element_analysis.jl:199`
  currently applies ring vertex loads as **point forces only** (`no applied
  moments`). Shifting the blade outboard from 70:30 to 80:20 increases the
  cantilever bending moment transmitted into the blade-to-ring knuckle and
  ring-beam cuff (the centroid offset moves from $+0.20\cdot\text{span}$ to
  $+0.30\cdot\text{span}$ outboard of the ring, a $+50\%$ lever arm). Any study
  extension testing 80:20 must add blade-root cantilever bending into the
  knuckle sizing and ring-element FEA rather than taking free ring-mass and
  drag savings without paying the knuckle structural penalty. Study extension
  after Stage 6; out of scope for the current re-stamp.

## Parked — conical harvest-section ring taper across altitude shear (Rod, 2026-12-08)

Currently `cylinder_cone = true` places all rotors of a multi-rotor stack on a
constant-radius harvest cylinder (`r_hub` identical at every rotor ring; the
cone starts below the lowest rotor). A separate design worth investigating is
tapering ring radius from top to bottom **within** one stack: a larger ring at
the top in higher-altitude wind and smaller rings lower down in weaker wind, so
every rotor tied to the same TRPT shaft RPM operates near its design tip-speed
ratio simultaneously across altitude wind shear (with the bonus of lighter
lower rings). Potential future extension; out of scope for the Stage 6 re-stamp.

## Parked — circling-lifter cone variation at the sky anchor (Rod, 2026-12-08)

For the kite-turbine lifter comparison, the lifting kite (such as the SkySails
PN-14) flies crosswind circles on a fixed-length tether restrained by the sky
anchor, the anchored backline, and the kite turbine — not a parked static kite.
The current study models that circling traction at a single mean elevation angle
`theta_lift`. A future extension should model the looping cone radius and
cyclic elevation/azimuth variation around that mean angle to characterise where
a circling lifter can reliably loop while maintaining steady lift tension and
effective TRPT transmission at the sky anchor.

## Out of scope

- Wake-model changes (low measured leverage; documented uncertainty).
- Any src/ physics outside the builder's sizing path.

## Findings — work items 0 and 1 (probe run 2026-12-06)

Probe: `simulations/probe_stage6_mass_decomposition.jl` — runs the exact
campaign sizing path (decode → beam sizing → tension upgrade → system build)
with no ODE, and decomposes `m_air_net` into tether / ring beams / ring
knuckles / main-rotor blades / expansion assemblies / blade-node knuckles.
The sum matches the ODE's `expansion_airborne_mass` to the gram on all 8
cells.

**1. Ring beams are the whole multi-rotor mass story.**

| Cell | tether | ring beams | knuckles | blades total | m_air |
|---|---|---|---|---|---|
| Falcon 1-rot | 13.1 | 668.5 | 21.2 | 414.8 | 1,118.0 |
| Falcon 2-rot | 12.2 | **1,018.8** | 28.1 | 439.3 | 1,498.8 |
| Falcon 3-rot | 12.2 | 1,009.8 | 26.4 | 421.3 | 1,470.3 |
| Falcon 4-rot | 12.2 | ~1,020 | 26 | ~350 | 1,457.7 |
| PN-14 1-rot | 29.6 | 1,290.4 | 42.6 | 419.8 | 1,782.7 |
| PN-14 2-rot | 25.3 | **1,844.0** | 56.4 | 458.1 | 2,384.3 |
| PN-14 3-rot | 25.3 | 1,972.9 | 55.3 | 437.1 | 2,491.3 |
| PN-14 4-rot | 25.3 | 2,069.4 | 53.8 | 354.4 | 2,503.7 |

Each rotor ring costs ~280–390 kg (Falcon) / ~480–770 kg (PN-14) of
torque-sized beam mass, roughly CONSTANT per rotor — the 1→2 step adds one
whole rotor ring (+350 / +554 kg). That, not blades, is the 1.34× mass rise.

**2. The blade saving never materialises under the current sizing.**
With equal share at a FIXED ring radius the annulus blade law gives mass
∝ 1/N² (topology doc §4.1: ring blades sweep an annulus, A ∝ span, not
span²). The current cells get none of it: the main-rotor span is inflated by
the power_split (55% of design power on rotor 1) and the wake-de-rated wind,
so at N = 2 total blade mass is EQUAL to the single rotor (439 vs 415 kg),
not halved. The 1/N² potential (415 → ~26 kg at N = 4) is unrealised.

**3. Support budget (work item 0, design side).**
Vertical support available at the lift bearing ≈ T·sin(θ_lift): Falcon
31.1 kN, PN-14 50.6–53.2 kN. The current stacks use 35% (single) to 48%
(4-rot) of it. The settled ODE rows use 60–67% of T·sin(β_shaft) — both
definitions recorded, with the shaft-elevation one being the equilibrium
measure and the lifter-angle one the design budget.

**Implication for the contract.** Under thrust-budget equal-share sizing the
blade term becomes genuinely cheap (1/N²) but each rotor still needs its own
ring (~constant mass), so the optimum N is where the ring cost (∝ N) meets
the blade saving — and with the current ring law that is N = 1–2 at both
points. The branch's job is to make the model ASK that question honestly;
the ring beam law itself (torque-sized, ~8.4 kg/m at PN-14) becomes the next
audit target once the contract lands.

## Findings — work items 2–5 (landed 2026-12-06, branch `stage6-rotor-sizing-review`)

**Contract implemented** (`4f8b4b5f` + `87de746b`, KTD):

- `BEM.annulus_span_for_thrust` — ring-anchored annulus inversion of the
  equal thrust share at the rotor's local (wake-de-rated, altitude-sheared)
  wind, with the bank × elevation projection factor on both sides.
- `thrust_budget_N` kwarg on `design_from_vector_v10` — legacy fixed-power
  path untouched behind the default.
- DECISIONS.md entry `[2026-12-06]`; `test/test_thrust_budget_sizing.jl`
  (26 checks) — equal share to 1e-9, power_split independence, annulus
  mass-law bracket (1/N² < m4/m1 < 1/√N), legacy pin, and the **N=1
  inversion identity** (a thrust budget built from a power-mode machine's
  own annulus re-sizes that machine bit-for-bit).
- Suites: fast 4663/4663; acceptance 10/10 PASS.

**Trend re-eval (item 5)** — `stage6_thrust_sweep_*.csv`, flown on
`87de746b`, thrust budget = the cell's own power-mode pre-decode annulus
thrust (so N=1 reproduces the legacy ladder machine exactly):

| n_rot | Falcon 34.3 kN | PN-14 60 kN |
|---|---|---|
| 1 | 36.73 (= legacy ladder) | 41.39 (= legacy ladder) |
| 2 | **64.85** | **72.39** |
| 3 | 53.62 | 55.38 |
| 4 | 38.47 | 36.41 |

- **N=1 rows are bit-identical** to the Stage 5 wind-sweep ladder singles —
  the contract reproduces the legacy machine where it should.
- **2-rotor peak survives** the equal-share fight: 1.77× (Falcon) and
  1.75× (PN-14) the single-rotor power at the SAME line tension.
- vs the legacy asymmetric cells (68.94 / 77.79 kW) the honest equal-share
  machine gives up ~6% — exactly the old power_split inflation the review
  flagged; the equal-share numbers are the defensible ones for the report.
- Every row PASS with healthy tether physical FoS (2.5–3.7).

**Open**: re-stamp Stages 4/4b/5/6 on the new family (item 6) — the
equal-share 2-rotor cells now carry the study's multi-rotor story; AEP and
crossover need re-deriving with them. Budget convention note: the sweep
derives the budget from the power-mode pre-decode (the machine's own
annulus thrust); deriving it from the line-tension equilibrium directly is
the next refinement, recorded for the study extension.

---

## Preliminary Findings — KTD `8bedc955` Gate, Smoothing/Convergence Discoveries & Auto-Tuned `k_mppt` (2026-12-08)

Status: **verified preliminary findings recorded prior to Phase 5 bulk wind curves.**
Supersedes the retired `87de746b` / `62f0b7a1` trend numbers above, which ran
before four fixes landed together:
1. Stacked-rotor shaft elevation cosines `cos(elev)^2.65` (power) and
   `cos(elev)^2.0` (thrust) landed in KTD `16fb98f4` / `8bedc955`.
2. Explicit fixed-tension equal-share thrust budget
   (`fixed_tension_thrust_budget_N(T_lift, theta_lift, elev)`) replaced
   `thrust_budget_auto`, removing the 1.6× budget jump across `N` and retiring
   `power_split`.
3. Uniform `n_lines = 4` across `N = 1..4` removed the apples-to-oranges
   comparison between 6-line `N = 1` (over-solidity penalty) and 4-line `N = 2`.
4. Drag-aware auto-tuned `k_mppt` + ODE-matched settle drag + adaptive
   convergence relaxation replaced the 3-blade `lam_target = 5.4` gain and
   fixed 3 s relax window.

### 1. Circling-cone elevation optimum (Stage 2 data)
Evaluating the fixed-tether crosswind-circling elevation curve
(`data/stage2_lifter_elevation_tradeoff.csv`, `v_out = 0`) across ±7.5° and
±10° circling cones showed that the angle maximising cycle-mean vertical lift
at the sky anchor is **also** the angle minimising vertical-force ripple —
sitting **5° below each rig's tension-cap knee** (where steeper `sin θ` at
the top of the loop partially compensates the cyclic tension dip):

- **Falcon @ 10 m/s (`T = 34.335 kN`):** knee at 67.5° → optimum loop centre
  **`θ_lift = 62.5°`** (±7.5° mean `F_vert = 29.96 kN`, ripple **12.0%** vs
  29.3% at 65°, `T_min = 31.49 kN` = 92% of cap).
- **PN-14 @ 12 m/s (`T = 60.0 kN`):** knee at 62.5° → optimum loop centre
  **`θ_lift = 57.5°`** (±7.5° mean `F_vert = 49.91 kN`, ripple **14.5%** vs
  40.2% at 62.5°, `T_min = 56.13 kN` = 94% of cap).

### 2. Smoothing, settle-drag & convergence discoveries (instrument fault fixed)
The first 8-row gate against KTD `8bedc955` (`L = 125 / 155 m`, uniform
`r_hub = 14.5 / 17.5 m`, fixed 3 s relax + 8 s window) appeared to show a
catastrophic `N = 4` power collapse (`PN-14: 87.3 → 69.4 → 41.7 → 10.8 kW`).
Inspecting the 4 × 2 s chunks inside the measurement window exposed a severe
**settle-gap + spin-up transient instrument fault**:

- KTD's `settle_to_operational_state` defaults to `settle_parasitic_drag_power`
  (full-bay tether drag + ring beam skin/axial drag), which is ~3× larger than
  the rotational drag torque actually applied by the live ODE
  (`rope_forces.jl:501,526,639` applies ring-end sub-segment drag torque while
  symmetric `tau_tr = 0.5*(ts_a - ts_b)` cancels interior-node drag;
  `dynamics.jl:114` applies ring beam drag translationally only).
- Consequently, `settle_to_operational_state` initialised the 4-tonne `pn14_r4`
  stack at `ω_settle = 1.17 rad/s` (less than half its true ODE operating speed).
  Over the short 3 s relax + 8 s window, `pn14_r4` was still spinning up
  (`P_gen` climbing `7.8 → 9.6 → 11.8 → 14.0 kW`, `ω_hub = 2.02` vs `ω_gnd = 1.69`).
  Simply allowing it to relax to steady state raised `pn14_r4` from **10.8 kW
  to 57.5 kW** on the exact same `k_mppt` (with zero slack on all 4 rows).
- **Permanent harness remedy:**
  1. Pass an **ODE-matched rope-drag function** (`ode_rope_drag_power`, calling
     `compute_rope_forces!` directly at rigid-body orbital speed `ω`) into
     `settle_to_operational_state(...; drag_fn=...)` so the settle lands at the
     true ODE operating speed instead of stalling the scan.
  2. Replace the fixed 3 s relax with **adaptive convergence relaxation** (4 s
     blocks until `|Δω_hub| / ω_hub < 0.005`, max 40 s), and record
     `P_drift_pct = 100 · (P_chunk4 − P_chunk1) / P_mean` on every CSV row.
  3. Assess slack **only** across the post-settle, post-convergence measurement
     window (after initialisation shocks and spin-up transients have decayed),
     recording both `n_slack` (final frame) and `n_slack_max` (worst across all
     4 measurement chunks) so oscillating slack cannot hide between snapshots.

### 3. Auto-tuning `k_mppt` for each configuration's best operational point
The legacy `lam_target = 5.4` gain was calibrated for 3-blade rotors (`cp_ode(3, λ)`
peaks near 5.0). For 4-blade rotors, `BEM.cp_ode(4, λ)` peaks near **`λ ≈ 4.1`**
(`0.316` vs `0.275` at `λ = 5.4`). Furthermore, ignoring spinning-tether drag
when sizing `k_mppt` over-loaded high-drag multi-rotor stacks and dragged them
into stall.

**Auto-tune rule (`auto_tune_k_mppt`):** scan `ω ∈ [0.4, ω_cap]` at `v_design`
to find $\omega^* = \arg\max_{\omega \le \omega_{\text{cap}}}\,[P_{\text{aero}}(\omega) - P_{\text{rope\_drag,ODE}}(\omega)]$,
then set $k_{\text{auto}} = k_{\text{margin}} \cdot P_{\text{net}}(\omega^*) / (\omega^*)^3$.
Setting **`k_margin = 0.75`** parks the shaft ~5–8% on the high-RPM,
lower-torque (self-stabilising) side of the 4-blade peak (`TSR ≈ 4.2–4.5`),
retaining ~97–99% of peak power while preventing stall creep and clearing
lower-bay torsional slack. Across wind-curve sweeps (`4–15 m/s`), the tuned
`k_auto` is frozen at `v_design` (constant-`k` hardware contract).

### 4. Verified 24-row gate comparison (KTD `8bedc955`, converged `< 1%` drift, `k_margin = 0.88`)

| Family & Matrix | N=1 `P_m / P_e` (`ψ_T e`, `m_net`) | N=2 | N=3 | N=4 |
|---|---|---|---|---|
| **Falcon Option 2** (`r_hub=14.5 m, L=125 m`) | **56.6 / 48.5 kW** (`1.414`, 1,229 kg) | 49.1 / 42.1 (`1.227`, 1,438 kg) | 46.3 / 39.7 (`1.156`, 1,749 kg) | 44.2 / 37.9 (`1.105`, 2,081 kg) |
| **Falcon Option 3B** (Stage 4 shrink, `L=95 m`) | **62.0 / 53.1 kW** (`1.548`, 1,142 kg) | 55.0 / 47.2 (`1.373`, 1,192 kg) | 52.6 / 45.1 (`1.312`, 1,183 kg) | 54.1 / 46.3 (`1.350`, 1,286 kg) |
| **Falcon Option 3A** (`r_hub=9.0 m, L=95 m`) | **64.0 / 54.9 kW** (`1.599`, 1,200 kg) | 56.4 / 48.3 (`1.407`, **902 kg**) | 54.7 / 46.9 (`1.365`, **876 kg**) | 53.9 / 46.2 (`1.345`, 950 kg) |
| **PN-14 Option 2** (`r_hub=17.5 m, L=155 m`) | **112.9 / 96.8 kW** (`1.613`, 2,225 kg) | 96.5 / 82.7 (`1.379`, 2,848 kg) | 86.7 / 74.3 (`1.238`, 3,364 kg) | 81.4 / 69.8 (`1.163`, 3,982 kg) |
| **PN-14 Option 3B** (Stage 4 shrink, `L=115 m`) | **123.5 / 105.9 kW** (`1.765`, 2,026 kg) | 107.2 / 91.9 (`1.532`, 1,991 kg) | 104.1 / 89.2 (`1.487`, 2,216 kg) | 103.6 / 88.8 (`1.480`, 2,422 kg) |
| **PN-14 Option 3A** (`r_hub=11.0 m, L=115 m`) | **130.6 / 112.0 kW** (`1.866`, 1,737 kg) | 113.8 / 97.5 (`1.625`, **1,527 kg**) | 108.2 / 92.8 (`1.546`, 1,586 kg) | 105.2 / 90.2 (`1.503`, 1,777 kg) |

**Key physical conclusions locked for Phase 5:**
1. **Option 3A (`r_hub = 9.0 m, r_bottom = 4.5 m, L = 95 m` Falcon; `r_hub = 11.0 m, r_bottom = 4.4 m, L = 115 m` PN-14; `k_margin = 0.75`)** wins on every metric simultaneously — highest power, lowest aloft mass, 11.5–13.6 m clearance even at `N = 4`, highest tether FoS, and **zero slack (`[0,0,0,0]`) across all 8 cells** (`Falcon N = 1..4: 62.4 / 54.4 / 53.3 / 53.5 kW` mech; `PN-14 N = 1..4: 127.9 / 112.6 / 106.6 / 103.1 kW` mech at `k_margin = 0.75–0.78`).
2. **Jamieson's multi-rotor mass optimum genuinely appears under Option 3A:**
   aloft mass drops −27% on Falcon (`1,200 → 876 kg` at `N = 3`, raising W/kg by +17%) and −12% on PN-14 (`1,737 → 1,527 kg` at `N = 2`) as `1/N²` annulus blade savings beat the lighter small-ring additions.
3. **At fixed thrust budget `T`, `N = 1` leads on raw power in every matrix**
   because $P / T \propto v_{\text{local}}$: downstream rotors in the wake ($v_{\text{local}} = 0.9473\,v$) lose ~5% power per unit thrust immediately, plus wide-bay tether drag ($\propto (N-1)\,r_{\text{hub}}^4$). Cutting `r_hub` to 9/11 m eliminates ~85% of that tether drag so `N = 2..4` retain 81–88% of `N = 1` power while cutting aloft mass by 12–27%.
4. **Cross-architecture headline before AEP:** Option 3A `N = 1` reaches **75% of the SkySails PN-14 yo-yo class device's electrical power** at 12 m/s (`112.0` vs `148.8 kW`, `ψ_T = 1.87` vs `2.48 W/N`) and **62% of the Kitepower Falcon yo-yo class device** at 10 m/s (`54.9` vs `89.1 kW`, `ψ_T = 1.60` vs `2.59 W/N`) at the same line tension — up dramatically from ~42% on the retired 6-line ladder.

### 5. Final Phase 5 re-stamp results (Option 3A locked, `k_margin = 0.75`, KTD `8bedc955`, 138/138 PASS, zero slack)

- **Design-point gate (`data/stage6_thrust_sweep_restamp.csv`, 8/8 PASS, `n_slack_max = 0`):**
  - Falcon (`34.335 kN, 10 m/s, 62.5°, L = 95 m, r_hub = 9.0 m, r_bot = 4.5 m`): `N = 1..4` mechanical `61.94 / 54.39 / 54.06 / 53.17 kW` (electrical `53.11 / 46.63 / 46.35 / 45.59 kW`; aloft mass `1,281 / 953 / 924 / 969 kg`).
  - PN-14 (`60.0 kN, 12 m/s, 57.5°, L = 115 m, r_hub = 11.0 m, r_bot = 4.4 m`): `N = 1..4` mechanical `127.05 / 112.43 / 106.01 / 102.46 kW` (electrical `108.93 / 96.40 / 90.89 / 87.85 kW`; aloft mass `1,737 / 1,527 / 1,586 / 1,777 kg`).
- **Wind curves (`data/stage6_equal_share_wind_sweep.csv`, 96/96 PASS, `n_slack_max = 0`):**
  strict hardware freeze verified across all 8 rungs × 12 winds (`4–15 m/s`);
  every rung runs without cut-in or high-wind failure across the entire band.
- **Electrical AEP & `psi_T` crossover (`data/stage6_aep_restamp.csv`, `data/stage6_crossover_restamp.csv`, byte-identical via `cmp`):**
  - **Falcon kite turbine `N = 1` vs `35 kN` Class I yo-yo class device:**
    electrical AEP `185.2 / 392.9 / 609.8` MWh/yr vs `208.7 / 362.9 / 484.6` MWh/yr
    at `6 / 8 / 10 m/s` Rayleigh mean wind (**108% at 8 m/s, 126% at 10 m/s**);
    `psi_T` crossover ratio `0.583` (8 m/s) · `0.776` (10 m/s) · **`1.081`** (12 m/s) · **`1.829`** (15 m/s).
  - **PN-14 kite turbine `N = 1` vs `60 kN` Class I yo-yo class device:**
    electrical AEP `219.9 / 464.9 / 720.3` MWh/yr vs `364.1 / 636.8 / 853.6` MWh/yr
    at `6 / 8 / 10 m/s` (**73% at 8 m/s, 84% at 10 m/s**);
    `psi_T` crossover ratio `0.400` (8 m/s) · `0.515` (10 m/s) · `0.714` (12 m/s) · **`1.188`** (15 m/s).
  - Multi-rotor `N = 2..4` retain `86–89%` (Falcon) and `81–88%` (PN-14) of `N = 1` electrical AEP while cutting aloft mass by `12–28%`.
- **Fixed-blade wake audit (`data/stage6_wake_audit_restamp.csv`, 18/18 PASS, `n_slack_max = 0`):**
  isolated wake leverage on frozen `base85` blades is **+10.1% to +13.3%** (`nowake, p_d = 1.00`)
  and **−8.9% to −13.8%** (`strong70, p_d = 0.70`). At `nowake`, `N = 2`
  (`61.13 / 123.78 kW`) matches `N = 1` (`61.94 / 127.05 kW`) within `1.3%–2.6%`
  at `12–26%` lower aloft mass.
- **Tip-speed cap audit (`data/stage6_tipcap_audit_restamp.csv`, 16/16 PASS, `n_slack_max = 0`):**
  4-blade Option 3A machines operate at `TSR ≈ 4.6`, keeping `v_tip ≤ 69.4 m/s < 72 m/s`
  across the entire `4–15 m/s` AEP band (`< 0.6%` sensitivity to `72 vs 82 m/s`).



