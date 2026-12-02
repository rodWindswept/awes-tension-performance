# AWES Tension Performance Investigation

**Central question:** Given a single airborne lifting line operating at tension $T_{\text{op}}$, which energy-harvesting use delivers greater net power at the ground station—and under what wind, scale, fatigue, and maintenance conditions?

1. **Yo-Yo (Pumping-Cycle) AWES:** Using the main line to pull a tether off a ground winch drum during crosswind traction, then reeling back in under depower.
2. **Kite Turbine (TRPT) AWES:** Using the same single-line tension (including stationary crosswind-orbiting or rotating-pair lifters) to hold a lightweight tensile rotary power transmission (TRPT) kite turbine aloft while its rotors drive a continuous ground-based generator.

This repository is an open, reproducible scientific investigation intended to produce a publication-ready technical paper with explicit calculation methods, provenance-stamped datasets, charts, and honest conclusions on where each architecture wins or hits physical limits.

## Repository Layout

```text
awes-tension-performance/
├── README.md              # Scope, provenance rules, reproduction guide
├── METHODOLOGY.md         # Locked definitions, physics equations, fairness checks
├── literature/            # Published yo-yo, rotary-lifter, and TRPT benchmarks
├── models/                # Reproducible simulation scripts & KTD.jl bridge
├── data/                  # Provenance-stamped sweep and benchmark CSVs
├── figures/               # Publication charts generated directly from data/
└── paper/                 # Scientific paper manuscript and bibliography
```

## Workflow Status

- [x] **Stage 1 — Scope, Definitions & Repo Setup:** Repository created; `METHODOLOGY.md` revised with founder review feedback (elevation-angle trade-off, operating regimes, single-support-point stacked $>10\text{ kW}$ rotors, wear/complexity ledger, out-of-scope/extension boundaries, and dedicated wind-shear diagram).
- [x] **Stage 2 — Literature & Benchmark Compilation:** Grounded yo-yo and rotary-lifter datasets (TU Delft V3, Kitepower Falcon/Hawk, SkySails PN-14, Ampyx/Mozaero AP-3, Freiburg MAWES/RAWES, AlphAnemo) compiled in `literature/hardware_benchmarks.json` and `literature/stage2_literature_synthesis.md`; Mode A pumping-cycle and lifter-parity/elevation-angle trade-off models implemented and validated (`10/10` unit tests passing via `/usr/bin/python3 -m pytest -v models/test_stage2.py`, provenance-stamped outputs in `data/stage2_*.csv`).
- [ ] **Stage 3 — Kite Turbine (TRPT) Modelling & KTD.jl Upstream Work:** Build, optimise, and ODE-verify single-support-point kite turbine configurations in `KiteTurbineDynamics.jl` (including stacked multi-rotor columns at $>10\text{ kW}$ per rotor) alongside the validated 5 kW anchor and Daisy field data.
- [ ] **Stage 4 — Parameter Sweep & Regime Mapping:** Sweep over $T_{\text{op}} \in [100\text{ N}, 200\text{ kN}]$ and $v_w \in [4, 15]\text{ m/s}$ plus site Weibull AEP.
- [ ] **Stage 5 — Sensitivity, Fatigue, Maintenance & Figures:** Adversarial audit, tether fatigue, anchor footprint, maintenance comparison, and chart generation.
- [ ] **Stage 6 — Scientific Paper Draft:** Complete paper in `paper/` with full traceability from every figure and table back to `models/` and `data/`.

## Provenance & Integrity Rules

- **No fabricated numbers.** Every literature parameter cites its primary paper/datasheet; every TRPT operating point cites its `KiteTurbineDynamics.jl` commit, dataset, or signed register row.
- **SI units** everywhere (`m`, `kg`, `s`, `N`, `W`); angles in degrees at human/API boundaries.
- **Ontology compliance:** All kite-turbine physics obey the Windswept Ontology Core v0.4.0 axioms (Betz wind-normal ceiling, Glauert tilted-disc ceiling, torsional collapse stability before torque peak, taut-chain positive tension, banked-rotor $\cos(\text{bank})^{2.65}$ power derate) and canonical scientific terminology (Ruling R62).
