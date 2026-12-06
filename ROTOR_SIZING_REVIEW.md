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

## Out of scope

- Wake-model changes (low measured leverage; documented uncertainty).
- Any src/ physics outside the builder's sizing path.
