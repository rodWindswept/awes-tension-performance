# Rotor Sizing Review — Equal-Mass Design Basis (Branch Proposal)

Status: **proposal, awaiting Rod's go** (2026-12-06). This pauses the
cross-mode conclusions (Stage 6 figures/paper) until the multi-rotor design
model is right.

## The ruling (Rod, 2026-12-06)

- **Design basis: equal mass at equal line tension.** The study asks what a
  yo-yo design kite of a given aloft mass can support and produce; the TRPT
  comparison must be posed the same way: same mass budget, same lift-line
  tension, power is the OUTPUT.
- The current formulation (size the equipment to reach a set power) is the
  legacy "ideal equipment for a set power" question. Wrong direction.
- Before returning to the yo-yo vs TRPT lift-line question, get the
  multi-rotor design model right.

## What the current builder does (the flaw)

`design_from_vector_v10` sizes each rotor to deliver its share of a FIXED
design power (`power_W`), with a hand-set per-rotor-count shrink table
(`r_hub ×0.79`, blade scales 0.68/0.60 at 4 rotors) and an asymmetric
`power_split`. Measured on the committed cells:

| Cell | Total swept area | Aloft mass |
|---|---|---|
| Falcon single | 537 m² | 1,118 kg |
| Falcon 2-rot | 493 m² (0.92×) | 1,499 kg (1.34×) |
| Falcon 3-rot | 435 m² (0.81×) | 1,470 kg (1.32×) |
| Falcon 4-rot | 369 m² (0.69×) | 1,458 kg (1.30×) |

Area SHRINKS with rotor count (violating the equal-area premise) and mass
RISES (violating the multi-rotor value proposition). The Stage 6 wake audit
then showed the wake de-rate itself moves realised power ≤3.2% — so the
multi-rotor deficit is our own sizing + mass accounting, not the wake.

## What the mass model actually contains (the building blocks)

- **Blades:** `n × 0.420 kg × (span/1 m)³` — span³ volume law, Daisy-measured
  (`expansion_blade_mass`, 2026-08-22 corrected). At equal total area,
  span ∝ 1/√N, so blade mass ∝ 1/√N: **Jamieson's law is already in the
  model**; the builder just never poses equal area.
- **Rings + knuckles:** torque-sized beam mass + per-vertex knuckles per ring
  (`ring_beam_mass`, `knuckle_mass_at_ring`, DLF calibrated 2026-04-20).
  Each extra rotor adds a ring: this is the rising-mass term.
- **Tether:** fixed at fixed tension.
- **Prior work:** the 10 kW shell-era potential report (§8) already stated
  the stacked-rotor premise (overhead + N×rotor-only, 0.81 kW/kg at 5 rotors
  vs 0.57 single); `scripts/video_claims_analysis.jl` recorded the TRPT
  sub-cube-square finding (α ≈ 0.87–1.06) and Jamieson's 1/√N law.

## The proposed contract

Given the aloft mass budget M (from the yo-yo machine at the same line
tension T) and a rotor count N, the builder solves for the geometry that
uses the budget: allocate tether + rings + knuckles, then size rotor
radii/blade spans so the blade mass takes the remainder — equal power and
torque share per rotor (Rod 2026-09-24 equal-load-sharing ruling). Power
then falls out of the ODE. The optimum N is where the falling blade cost
(1/√N) balances the rising ring/knuckle cost (∝ N): the model decides, no
hand-set shrink table.

## Work items (test-first, KTD branch `stage6-rotor-sizing-review`)

1. Mass decomposition probe: per-component mass (tether/rings/knuckles/
   blades) by rotor count for the committed cells — explain the +34% at
   2 rotors before changing anything.
2. Proposal + DECISIONS entry (equal-mass basis; retire the fixed-power
   formulation for multi-rotor cells).
3. Unit tests pinning the new contract: same M_budget at N = 1, 2, 3, 4 →
   total swept area preserved; per-rotor equal power share; no hand-set
   shrink multipliers.
4. Implement the mass-budget sizing mode in the builder.
5. Re-run the 1–4 rotor trend at Falcon 34.3 kN / PN-14 60 kN (fixed T,
   fixed M). The wake de-rate stays as-is (audit: ≤3.2% leverage).
6. Re-stamp the affected Stage 4/4b/5/6 tables (cross-mode, AEP, crossover)
   on the new engine; then resume Stage 6 figures/paper.

## Explicitly out of scope (for now)

- Changing the wake model (the audit showed low leverage; report as
  documented uncertainty).
- Equal-AREA variant runs — the mass basis is the ruling; equal area is a
  diagnostic, not the contract.
- Any src/ physics outside the builder's sizing path.
