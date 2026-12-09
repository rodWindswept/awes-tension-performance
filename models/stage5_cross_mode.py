#!/usr/bin/env python3
# stage5_cross_mode.py — assemble the Stage 5 cross-mode comparison table.
# Mode A (yo-yo): Stage 2 Fechner envelope (committed). Mode B (TRPT): Stage 3
# v6 ODE ladder + Stage 4 optimised cells (committed). Both on the SAME
# psi_T definition: P_ground / T_op.
# Output: data/stage5_cross_mode.csv (idempotent).
import csv, json, os, subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "stage5_cross_mode.csv")

COLS = [
    "mode", "point_key", "lifter_class", "t_op_N", "wind_ms", "regime",
    "p_mech_kW", "p_elec_kW", "psi_t_mech_W_per_N", "psi_t_elec_W_per_N",
    "validation_tier", "source",
]

rows = []

# ── Mode A: the Stage 2 tension envelope (Fechner quasi-steady pumping) ────
with open(os.path.join(DATA, "stage2_yoyo_tension_envelope.csv")) as f:
    for r in csv.DictReader(f):
        rows.append({
            "mode": "A_yoyo",
            "point_key": f"yoyo_{r['lifter_class']}_{r['t_op_target_N']}N_{r['wind_ms']}ms",
            "lifter_class": r["lifter_class"],
            "t_op_N": round(float(r["t_op_target_N"]), 2),
            "wind_ms": float(r["wind_ms"]),
            "regime": r["regime"],
            "p_mech_kW": round(float(r["p_mech_avg_W"]) / 1000.0, 4),
            "p_elec_kW": round(float(r["p_elec_avg_W"]) / 1000.0, 4),
            "psi_t_mech_W_per_N": round(float(r["psi_t_mech_W_per_N"]), 4),
            "psi_t_elec_W_per_N": round(float(r["psi_t_elec_W_per_N"]), 4),
            "validation_tier": "analytical (Fechner 2016 quasi-steady)",
            "source": "stage2_yoyo_tension_envelope.csv",
        })

# ── Mode B: the Stage 3 v6 ODE ladder (single-rotor rungs) ─────────────────
def mode_b_rows(fname, prefix, tier, source):
    out = []
    with open(os.path.join(DATA, fname)) as f:
        for r in csv.DictReader(f):
            if r["status"] != "PASS":
                continue
            T = float(r["T_lift_N"])
            if T < 300.0:          # the ladder proper (anchor rows are C3)
                continue
            P = float(r["P_ode_mech_kW"])
            P_elec = float(r["P_ode_elec_kW"])
            out.append({
                "mode": "B_trpt",
                "point_key": f"{prefix}_{r['label']}",
                "lifter_class": "stationary_lifter",
                "t_op_N": T,
                "wind_ms": float(r["v_wind_ms"]),
                "regime": r["suite"],
                "p_mech_kW": round(P, 4),
                "p_elec_kW": round(P_elec, 4),
                "psi_t_mech_W_per_N": round(P * 1000.0 / T, 4),
                "psi_t_elec_W_per_N": round(P_elec * 1000.0 / T, 4),
                "validation_tier": tier,
                "source": source,
            })
    return out

# ladder rungs from the v6 designs CSV (Suites A/B)
rows += mode_b_rows("stage3_ktd_ode_designs.csv", "ladder",
                    "ODE-verified (KTD.jl v6, c236ba3b)", "stage3_ktd_ode_designs.csv")
# the optimised Falcon / PN-14 cells from Stage 4
rows += mode_b_rows("stage4_mode_b_sweep_falcon.csv", "s4_falcon",
                    "ODE-verified (KTD.jl, 49633643)", "stage4_mode_b_sweep_falcon.csv")
rows += mode_b_rows("stage4_mode_b_sweep_pn14.csv", "s4_pn14",
                    "ODE-verified (KTD.jl, 49633643)", "stage4_mode_b_sweep_pn14.csv")

rows.sort(key=lambda d: (d["mode"], d["t_op_N"], d["wind_ms"]))

with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    w.writerows(rows)

nA = sum(1 for r in rows if r["mode"] == "A_yoyo")
nB = sum(1 for r in rows if r["mode"] == "B_trpt")
print(f"stage5_cross_mode.csv written: {len(rows)} rows (A: {nA}, B: {nB})")

# quick sanity: the ψ_T ladder both modes at 8 m/s
print("\nψ_T mech [W/N] at wind 8 m/s (Mode A class I vs Mode B ladder):")
a8 = {r["t_op_N"]: r["psi_t_mech_W_per_N"] for r in rows
      if r["mode"] == "A_yoyo" and abs(r["wind_ms"] - 8.0) < 0.01}
b8 = sorted({(r["t_op_N"], r["psi_t_mech_W_per_N"]) for r in rows
             if r["mode"] == "B_trpt" and abs(r["wind_ms"] - 8.0) < 0.01})
print(f"  Mode A points: {len(a8)}  Mode B (8 m/s): {b8[:6]}")
