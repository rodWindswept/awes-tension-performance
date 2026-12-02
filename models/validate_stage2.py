"""Stage 2 validation & benchmark runner.

Benchmarks the Mode A pumping-cycle model against published Class I-III hardware,
generates the tension-matched Mode A envelope across 100 N - 200 kN, and evaluates
the stationary-lifter elevation-angle & TRPT tight-line trade-off.

Exports provenance-tagged CSV datasets into data/.
"""

from __future__ import annotations

import csv
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from models.tether_and_wind import integrate_aep_mwh
from models.yoyo_pumping import (
    build_reference_specs,
    optimize_pumping_cycle,
    tension_matched_yoyo_envelope,
)
from models.lifter_parity import compare_lifter_parity


def _git_rev() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(REPO_ROOT),
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except Exception:
        return "uncommitted"


def run_benchmarks() -> list[dict]:
    specs = build_reference_specs()
    rows: list[dict] = []
    wind_grid = [4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0]

    for key, spec in specs.items():
        for vw in wind_grid:
            res = optimize_pumping_cycle(spec, vw, include_gravity=True, objective="elec")
            rows.append(
                {
                    "spec_key": key,
                    "name": spec.name,
                    "lifter_class": spec.lifter_class,
                    "wind_input_ms": vw,
                    "wind_kite_ms": round(res.wind_kite_ms, 3),
                    "altitude_mean_m": round(res.altitude_mean_m, 1),
                    "regime": res.regime,
                    "beta_out_deg": round(res.beta_out_deg, 2),
                    "cl_out": round(res.cl_out, 3),
                    "glide_ratio_eff": round(res.glide_ratio_eff, 2),
                    "v_out_ms": round(res.v_out_ms, 3),
                    "v_in_ms": round(res.v_in_ms, 3),
                    "f_out": round(res.f_out, 3),
                    "t_out_kN": round(res.t_out_N / 1e3, 3),
                    "t_in_kN": round(res.t_in_N / 1e3, 3),
                    "t_peak_anchor_kN": round(res.t_peak_anchor_N / 1e3, 3),
                    "duty_cycle": round(res.duty_cycle, 3),
                    "eta_pumping": round(res.eta_pumping, 3),
                    "eta_cycle": round(res.eta_cycle, 3),
                    "eta_dt_out": round(res.eta_dt_out, 3),
                    "p_mech_avg_kW": round(res.p_mech_avg_W / 1e3, 3),
                    "p_elec_avg_kW": round(res.p_elec_avg_W / 1e3, 3),
                    "psi_t_mech_W_per_N": round(res.psi_t_mech_W_per_N, 3),
                    "psi_t_elec_W_per_N": round(res.psi_t_elec_W_per_N, 3),
                    "psi_t_rated_elec_W_per_N": round(res.psi_t_rated_elec_W_per_N, 3),
                    "harvesting_factor_zeta": round(res.harvesting_factor_zeta, 2),
                }
            )
    return rows


def run_tension_envelope() -> list[dict]:
    tensions = [100.0, 324.1, 1000.0, 3000.0, 10000.0, 20000.0, 35000.0, 42000.0, 60000.0, 100000.0, 200000.0]
    winds = [6.0, 8.0, 10.0, 12.0, 15.0]
    rows: list[dict] = []
    for cls in ("I", "II", "III"):
        for t_op in tensions:
            for vw in winds:
                res = tension_matched_yoyo_envelope(t_op, vw, lifter_class=cls)
                rows.append(
                    {
                        "lifter_class": cls,
                        "t_op_target_N": t_op,
                        "wind_ms": vw,
                        "regime": res.regime,
                        "glide_ratio_eff": round(res.glide_ratio_eff, 2),
                        "t_out_N": round(res.t_out_N, 1),
                        "p_mech_avg_W": round(res.p_mech_avg_W, 1),
                        "p_elec_avg_W": round(res.p_elec_avg_W, 1),
                        "psi_t_mech_W_per_N": round(res.psi_t_mech_W_per_N, 3),
                        "psi_t_elec_W_per_N": round(res.psi_t_elec_W_per_N, 3),
                        "psi_t_target_elec_W_per_N": round(res.p_elec_avg_W / t_op, 3),
                        "duty_cycle": round(res.duty_cycle, 3),
                        "eta_pumping": round(res.eta_pumping, 3),
                    }
                )
    return rows


def run_elevation_tradeoff() -> tuple[list[dict], list[dict]]:
    specs = build_reference_specs()
    keys = ["kitepower_falcon", "skysails_pn14", "ampyx_ap3", "alphanemo_carousel_30kn"]
    winds = [7.0, 8.0, 10.0, 12.0]
    thetas = np.linspace(25.0, 75.0, 21)  # 2.5 deg increments

    sweep_rows: list[dict] = []
    summary_rows: list[dict] = []
    for key in keys:
        spec = specs[key]
        for vw in winds:
            s = compare_lifter_parity(spec, vw, theta_grid_deg=thetas, include_gravity=True)
            summary_rows.append(
                {
                    "spec_key": key,
                    "lifter_class": spec.lifter_class,
                    "wind_input_ms": vw,
                    "yoyo_beta_deg": round(s.yoyo_result.beta_out_deg, 1),
                    "yoyo_t_out_kN": round(s.yoyo_result.t_out_N / 1e3, 2),
                    "yoyo_p_elec_kW": round(s.yoyo_result.p_elec_avg_W / 1e3, 2),
                    "yoyo_psi_t_elec_W_per_N": round(s.yoyo_result.psi_t_elec_W_per_N, 3),
                    "theta_max_fvert_deg": round(s.theta_max_fvert_deg, 1),
                    "t_lift_at_opt_kN": round(s.t_lift_at_max_fvert_N / 1e3, 2),
                    "fvert_max_kN": round(s.max_fvert_N / 1e3, 2),
                    "theta_steepest_maxT_deg": round(s.theta_max_tension_deg, 1),
                    "t_lift_70deg_kN": round(s.t_lift_at_70deg_N / 1e3, 2),
                    "fvert_70deg_kN": round(s.fvert_at_70deg_N / 1e3, 2),
                    "tight_line_gain_vs_70deg": round(s.tight_line_gain_vs_70deg, 2) if np.isfinite(s.tight_line_gain_vs_70deg) else "inf",
                }
            )
            for p in s.sweep:
                sweep_rows.append(
                    {
                        "spec_key": key,
                        "lifter_class": spec.lifter_class,
                        "wind_input_ms": vw,
                        "theta_lift_deg": round(p.theta_lift_deg, 2),
                        "altitude_lifter_m": round(p.altitude_lifter_m, 1),
                        "wind_lifter_ms": round(p.wind_lifter_ms, 2),
                        "t_lift_uncapped_kN": round(p.t_lift_uncapped_N / 1e3, 3),
                        "t_lift_kN": round(p.t_lift_N / 1e3, 3),
                        "tension_capped": p.tension_capped,
                        "t_ratio_vs_yoyo": round(p.t_ratio_vs_yoyo, 3),
                        "f_vert_kN": round(p.f_vert_N / 1e3, 3),
                        "f_horiz_kN": round(p.f_horiz_N / 1e3, 3),
                        "m_net_supported_kg": round(p.m_net_supported_kg, 1),
                        "trpt_torque_cap_index": round(p.trpt_torque_cap_index, 3) if np.isfinite(p.trpt_torque_cap_index) else "inf",
                        "trpt_collapse_margin_est": round(p.trpt_collapse_margin_est, 3),
                    }
                )
    return sweep_rows, summary_rows


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    data_dir = REPO_ROOT / "data"
    bench_rows = run_benchmarks()
    env_rows = run_tension_envelope()
    elev_sweep_rows, elev_summary_rows = run_elevation_tradeoff()

    _write_csv(data_dir / "stage2_yoyo_benchmarks.csv", bench_rows)
    _write_csv(data_dir / "stage2_yoyo_tension_envelope.csv", env_rows)
    _write_csv(data_dir / "stage2_lifter_elevation_tradeoff.csv", elev_sweep_rows)
    _write_csv(data_dir / "stage2_lifter_parity_summary.csv", elev_summary_rows)

    # Compute Rayleigh AEP across 6, 8, 10 m/s for reference yo-yo systems
    specs = build_reference_specs()
    aep_summary = {}
    v_grid = np.linspace(2.0, 22.0, 41)
    for key in ("kitepower_falcon", "skysails_pn14", "ampyx_ap3", "alphanemo_carousel_30kn"):
        spec = specs[key]
        p_curve = np.array([max(0.0, optimize_pumping_cycle(spec, float(v)).p_elec_avg_W) for v in v_grid])
        aep_summary[key] = {
            f"aep_vmean_{int(vm)}_MWh": round(integrate_aep_mwh(v_grid, p_curve, vm), 1)
            for vm in (6.0, 8.0, 10.0)
        }

    manifest = {
        "stage": 2,
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "git_rev": _git_rev(),
        "script": "models/validate_stage2.py",
        "outputs": [
            "data/stage2_yoyo_benchmarks.csv",
            "data/stage2_yoyo_tension_envelope.csv",
            "data/stage2_lifter_elevation_tradeoff.csv",
            "data/stage2_lifter_parity_summary.csv",
        ],
        "aep_yoyo_rayleigh_MWh": aep_summary,
    }
    with open(data_dir / "stage2_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    # Print concise human-readable verification report
    print("=== 1. REFERENCE HARDWARE VALIDATION (SELECTED WIND SPEEDS) ===")
    checks = [
        ("tu_delft_v3", 7.0, "Published: 3.14 kN, 4.0-5.7 kW mech"),
        ("kitepower_falcon", 8.0, "Published: 34.3 kN, 100 kW elec @ rated"),
        ("kitepower_falcon", 10.0, "Published: 34.3 kN, 100 kW elec (80/20)"),
        ("skysails_pn14", 9.0, "Published: up to 200 kW, 760 MWh/yr @ 9 m/s"),
        ("skysails_pn14", 12.0, "Published: up to 200 kW, ~60 kN inferred"),
        ("ampyx_ap3", 6.0, "Joshi 2024: cut-in ~6 m/s @ 100 m"),
        ("ampyx_ap3", 10.0, "Joshi 2024: hits tether cap (~34-37.8 kN) @ 10 m/s"),
        ("ampyx_ap3", 15.0, "Joshi 2024: reaches 150 kW rated @ 15 m/s"),
        ("freiburg_mawes_ap2pair", 10.0, "Leuthold 2018: 51.7 kW mech, zeta=16.5, f_out=0.39"),
        ("alphanemo_carousel_30kn", 10.0, "Class III 35 kN parity baseline"),
    ]
    idx = {(r["spec_key"], r["wind_input_ms"]): r for r in bench_rows}
    for k, vw, note in checks:
        r = idx[(k, vw)]
        print(
            f"{k:24s} @ {vw:4.1f} m/s | reg={r['regime']:14s} | T_out={r['t_out_kN']:6.2f} kN | "
            f"P_m={r['p_mech_avg_kW']:6.2f} kW | P_e={r['p_elec_avg_kW']:6.2f} kW | "
            f"psi_e={r['psi_t_elec_W_per_N']:5.2f} W/N | duty={r['duty_cycle']:.2f} | {note}"
        )

    print("\n=== 2. RAYLEIGH AEP (MWh/yr, k=2) FOR MODE A REFERENCE SYSTEMS ===")
    for k, vals in aep_summary.items():
        print(f"{k:24s} | 6 m/s: {vals['aep_vmean_6_MWh']:6.1f} | 8 m/s: {vals['aep_vmean_8_MWh']:6.1f} | 10 m/s: {vals['aep_vmean_10_MWh']:6.1f} MWh/yr")

    print("\n=== 3. ELEVATION-ANGLE & TIGHT-LINE TRADE-OFF (MODE B STATIONARY LIFTER VS. MODE A) ===")
    for r in elev_summary_rows:
        if r["wind_input_ms"] in (8.0, 10.0):
            print(
                f"{r['spec_key']:24s} @ {r['wind_input_ms']:4.1f} m/s | "
                f"YY: beta={r['yoyo_beta_deg']:4.1f}d T={r['yoyo_t_out_kN']:5.2f}kN P_e={r['yoyo_p_elec_kW']:6.1f}kW | "
                f"KT opt F_v @ {r['theta_max_fvert_deg']:4.1f}d: T={r['t_lift_at_opt_kN']:5.2f}kN F_v={r['fvert_max_kN']:5.2f}kN | "
                f"70d: T={r['t_lift_70deg_kN']:5.2f}kN F_v={r['fvert_70deg_kN']:5.2f}kN | "
                f"Tight-line gain={r['tight_line_gain_vs_70deg']}x"
            )

    print("\n=== 4. TENSION-MATCHED MODE A ENVELOPE AT 10 m/s (psi_T_elec, W/N) ===")
    env_10 = [r for r in env_rows if r["wind_ms"] == 10.0]
    for t_op in [100.0, 324.1, 3000.0, 35000.0, 200000.0]:
        line = f"T_op={t_op:8.1f} N | "
        for cls in ("I", "II", "III"):
            r = next(x for x in env_10 if x["t_op_target_N"] == t_op and x["lifter_class"] == cls)
            line += f"Class {cls}: {r['psi_t_elec_W_per_N']:5.2f} W/N ({r['p_elec_avg_W']/1e3:6.2f} kW, E={r['glide_ratio_eff']:4.1f}) | "
        print(line)


if __name__ == "__main__":
    main()
