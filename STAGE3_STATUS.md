# Stage 3 Status — KTD.jl ODE Campaign v1

- **Date:** 2026-12-03
- **Engine:** KiteTurbineDynamics.jl at `eb2dbd5c` (unmodified; every CSV row stamps `ktd_git=eb2dbd5c`)
- **Campaign script:** `simulations/run_stage3_ktd_campaign.jl` (all suites run to completion)
- **Probe script:** `simulations/probe_ktd_scaling.jl`

## What ran and what it returned

41 ODE rows in total: **12 PASS, 29 failed** (ROPE_BROKEN / TETHER_LOW_FOS).

| Suite | Scope | Result |
|---|---|---|
| A | 5 kW bankderate2 anchor, flat 11 m/s, shear 11 m/s, flat 8 m/s | **3/3 PASS** |
| B | Tension ladder 1.5 kN → 200 kN + 6 matched hardware lifters (Falcon 34.3 kN, Alphanemo 35 kN, AP-3 37.8 kN, PN-14 60 kN) | **1/12 PASS** — only `ladder_1.5kN_v11`; every case at 4 kN and above is ROPE_BROKEN |
| C1 | Falcon-matched TRPT, v=8 m/s, coupled θ_lift 40°–75° | **2/11 PASS** — θ=40° and 45° only; 50° and above ROPE_BROKEN |
| C2 | Falcon constant 34.335 kN, v=10 m/s, θ_lift 40°–75° | **0/6 PASS** — all ROPE_BROKEN |
| C3 | 5 kW anchor elevation sweep, θ_lift 45°–75° | **6/6 PASS** |
| D | Coaxial stack, 1/2/3 rotors, Falcon 34.335 kN | **0/3 PASS** — 1 rotor TETHER_LOW_FOS, 2 and 3 rotors ROPE_BROKEN |

The machine KTD.jl was built for (5 kW, ~330 N lift tension) verifies cleanly at every
elevation tested. **Everything at lifter scale fails**, and that is the substance of
Stage 3: the paper's specific-power-per-tension ladder, the Falcon-class comparison,
and the Mode B stacked-rotor case all lack ODE numbers at v1.

## What the failures are not

The v1 script already carries every script-side workaround that is reasonable to bolt on
without editing `src/`:

- tether diameter sized to HMPE SK78 physical FoS 3.5 (`size_tether_diameter`), bypassing
  the fixed `TETHER_SWL` in `sim_frame.jl`;
- ring-beam sizing upgraded against external lift tension with up to 3 live FoS
  refinement passes (`upgrade_beam_sizing_for_tension`);
- physical (diameter-scaled) tether FoS reported alongside KTD.jl's internal FoS;
- MPPT constant matched to optimal-TSR operation with tip-speed capping.

Those workarounds are exhausted. The failures come from inside KTD.jl `src/`:

1. fixed tether strength (`TETHER_SWL` in `sim_frame.jl`) instead of a breaking load that
   scales with tether diameter;
2. hardcoded 30° / 70° angles inside `size_beams_closed_form` (`trpt_optimization.jl`)
   that ignore elevation overrides;
3. bridle, lift-line and back-line stiffness plus back-anchor placement that do not scale
   with lift tension — the main cause of ROPE_BROKEN at 4–200 kN;
4. sizing-vs-ODE rotor-model mismatch (`cp_bem` with line-count scaling in sizing, 3-blade
   `cp_at_tsr` in the ODE);
5. stacked multi-rotor support (the 2-rotor and 3-rotor rows brake or break in unmodified
   KTD.jl).

## Decision

This v1 data is committed as the **instrument-floor record**: honest, provenance-stamped,
and usable for the 5 kW anchor rows (Suites A and C3). The lifter-scale rows require the
KTD.jl fixes above; the campaign will be re-run against the fixed engine and the CSVs
re-stamped with the new git hash. See the refactor-session handoff at
`/mnt/Windswept Energy/_hermes_brain/SESSIONS/2026-12-03-ktd-stage3-refactor-handoff.md`.
