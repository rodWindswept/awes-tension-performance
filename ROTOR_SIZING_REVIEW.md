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

## Parked — outboard blades on a smaller ring (Rod, 2026-12-06)

For mass saving: blades further OUTBOARD of the rings — inner tips set
against a SMALLER ring, blade stability via bridling between blade and ring.
Rationale: the mass decomposition shows the rotor ring beam is the dominant
aloft-mass term; a smaller ring radius directly reduces ring beam mass and
knuckle count. Study extension after this study; not part of the current
contract work.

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

