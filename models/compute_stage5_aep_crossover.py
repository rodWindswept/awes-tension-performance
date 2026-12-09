#!/usr/bin/env python3
"""Compute Stage 5 AEP and cross-architecture crossover tables (pure Python stdlib).

Reads the kite turbine wind-sweep CSV (``data/stage5_mode_b_wind_sweep.csv``) and
the yo-yo class device tension-envelope CSV (``data/stage2_yoyo_tension_envelope.csv``),
then computes:

1. Annual Energy Production (AEP, MWh/yr) over Rayleigh (k = 2) wind distributions
   for both the kite turbine and the yo-yo class device.
2. Cross-architecture crossover ratios comparing kite turbine performance against
   the nearest tension-matched yo-yo class device across wind speeds.

Power-basis note (important Stage 5 audit finding)
--------------------------------------------------
The committed legacy tables ``data/stage5_aep.csv`` and ``data/stage5_crossover.csv``
(commits ``d6af4205`` and ``0df6ac92``) integrated and ratioed **mechanical** shaft/cycle
power (``P_ode_mech_kW`` vs ``p_mech_avg_W``) rather than **electrical** grid power
(``P_ode_elec_kW`` vs ``p_elec_avg_W``):

- Kite turbine continuous shaft-to-grid drivetrain efficiency is constant at ~0.8574.
- Yo-yo class device pulsed-power drivetrain efficiency (including storage buffer)
  ranges from ~0.652 to ~0.722 across the Class I tension envelope.
- Integrating mechanical power therefore overstates absolute AEP for both architectures
  and understates the kite turbine electrical advantage by ~14-29%.

In addition, ``data/stage5_crossover.csv`` computed the unnormalized power ratio
``P_kite_turbine / P_yoyo`` rather than the tension-normalized specific-power ratio
``psi_T(kite turbine) / psi_T(yo-yo)``, which inflates rungs with mismatched tensions
(e.g., 1.5 kN vs 1.0 kN by +50%, and 4 kN vs 3 kN by +33.3%).

Defaults and legacy reproduction
--------------------------------
- Default ``--power-col P_ode_elec_W`` uses electrical power on both sides (physically
  consistent grid-output basis; auto-converts ``P_ode_elec_kW`` * 1000 when input CSV
  stores kW and pairs with ``p_elec_avg_W``).
- Passing ``--power-col P_ode_mech_W`` reproduces the legacy Stage 5 CSVs
  (``data/stage5_aep.csv`` and ``data/stage5_crossover.csv``) byte-for-byte with
  0.0 max error across all 66 AEP rows and all 44 crossover rows.
- Passing ``--crossover-metric psi_t`` computes tension-normalized ``psi_T`` ratios.

Integration recipe (matching legacy Stage 5)
--------------------------------------------
- Rayleigh (Weibull k = 2) PDF: f(v) = (2 v / c^2) exp(-(v / c)^2),
  c = 2 v_mean / sqrt(pi).
- Uniform wind grid: v_i = i * dv for i = 0, ..., int(round(v_cutout / dv)) - 1
  (default dv = 0.05 m/s, v_cutout = 30.0 m/s -> 0.00..29.95 m/s).
- Piecewise-linear power curve P(v):
  * P(v) = 0 for v <= v_min (lowest sampled wind speed on the curve);
  * linear interpolation between adjacent sampled wind speeds;
  * non-PASS kite turbine ODE rows kept at their wind speed with P = 0.0;
  * flat rated clamp P(v) = P(v_max) for v_max <= v < v_cutout; cut-out at v_cutout.
- Hours per year: 8760.0 (exact conversion: sum(P(v_i) * f(v_i) * dv) * 8760 / 1e6).
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"

AEP_FIELDS = ["mode", "point", "vmean", "aep_mwh"]
CROSSOVER_FIELDS = ["family", "rung", "T_op_N", "T_op_A_N", "wind_ms", "ratio"]

POWER_COL_SPEC = {
    "P_ode_elec_W": ("P_ode_elec_W", "P_ode_elec_kW", "p_elec_avg_W", "psi_T_ode_elec", "psi_t_elec_W_per_N"),
    "P_ode_elec_kW": ("P_ode_elec_W", "P_ode_elec_kW", "p_elec_avg_W", "psi_T_ode_elec", "psi_t_elec_W_per_N"),
    "P_ode_mech_W": ("P_ode_mech_W", "P_ode_mech_kW", "p_mech_avg_W", "psi_T_ode_mech", "psi_t_mech_W_per_N"),
    "P_ode_mech_kW": ("P_ode_mech_W", "P_ode_mech_kW", "p_mech_avg_W", "psi_T_ode_mech", "psi_t_mech_W_per_N"),
}


def rayleigh_pdf(v_ms: float, v_mean_ms: float) -> float:
    """Rayleigh (Weibull k = 2) probability density at wind speed v_ms."""
    if v_ms <= 0.0:
        return 0.0
    scale_c = 2.0 * v_mean_ms / math.sqrt(math.pi)
    u = v_ms / scale_c
    return (2.0 * v_ms / (scale_c * scale_c)) * math.exp(-(u * u))


def interp_power_curve(winds: list[float], powers_w: list[float], v_ms: float) -> float:
    """Piecewise-linear power curve with zero at/below v_min and flat clamp above v_max."""
    if not winds:
        return 0.0
    if v_ms <= winds[0]:
        return 0.0
    if v_ms >= winds[-1]:
        return max(0.0, powers_w[-1])
    for i in range(len(winds) - 1):
        v0 = winds[i]
        v1 = winds[i + 1]
        if v0 <= v_ms <= v1:
            t = (v_ms - v0) / (v1 - v0)
            return max(0.0, powers_w[i] + t * (powers_w[i + 1] - powers_w[i]))
    return max(0.0, powers_w[-1])


def integrate_aep_mwh(
    winds: list[float],
    powers_w: list[float],
    v_mean_ms: float,
    v_cutout_ms: float = 30.0,
    dv_ms: float = 0.05,
    hours_per_year: float = 8760.0,
) -> float:
    """Integrate Rayleigh AEP (MWh/yr) on the uniform grid v_i = i * dv < v_cutout."""
    n_steps = int(round(v_cutout_ms / dv_ms))
    p_mean_w = 0.0
    for i in range(n_steps):
        v_ms = i * dv_ms
        p_w = interp_power_curve(winds, powers_w, v_ms)
        if p_w > 0.0:
            p_mean_w += p_w * rayleigh_pdf(v_ms, v_mean_ms) * dv_ms
    return p_mean_w * hours_per_year / 1e6


def resolve_power_watts(row: dict[str, str], col_w: str, col_kw: str) -> float:
    """Read power in watts from a kite turbine sweep row (handles W or kW column)."""
    if col_w in row and row[col_w] not in ("", "NaN", "nan"):
        return float(row[col_w])
    if col_kw in row and row[col_kw] not in ("", "NaN", "nan"):
        return float(row[col_kw]) * 1000.0
    raise KeyError(f"Neither '{col_w}' nor '{col_kw}' present with valid value in row {row.get('label')}")


def family_for_rung(n_active: int) -> tuple[int, str]:
    """Return (sort_rank, family_name) for a kite turbine configuration."""
    if n_active <= 1:
        return (0, "ladder")
    return (n_active, f"opt_{n_active}rot")


def load_kite_turbine_curves(
    wind_sweep_path: Path,
    col_w: str,
    col_kw: str,
    psi_col: str,
) -> dict[str, dict]:
    """Load kite turbine wind-sweep curves grouped by rung name."""
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    with wind_sweep_path.open("r", newline="") as fh:
        for row in csv.DictReader(fh):
            label = row["label"]
            rung, _ = label.rsplit("_v", 1)
            grouped[rung].append(row)

    curves: dict[str, dict] = {}
    for rung, rows in grouped.items():
        rows_sorted = sorted(rows, key=lambda r: float(r["v_wind_ms"]))
        winds: list[float] = []
        powers_w: list[float] = []
        by_wind: dict[float, dict[str, float]] = {}
        n_active = int(float(rows_sorted[0]["n_active"]))
        t_op_str = rows_sorted[0]["T_lift_N"]
        t_op_n = float(t_op_str)

        for r in rows_sorted:
            vw = float(r["v_wind_ms"])
            if r["status"] == "PASS":
                p_w = resolve_power_watts(r, col_w, col_kw)
                psi_val = float(r[psi_col]) if psi_col in r and r[psi_col] not in ("", "NaN", "nan") else p_w / t_op_n
            else:
                p_w = 0.0
                psi_val = 0.0
            winds.append(vw)
            powers_w.append(p_w)
            by_wind[vw] = {"power_w": p_w, "psi_t": psi_val, "pass": 1.0 if r["status"] == "PASS" else 0.0}

        curves[rung] = {
            "rung": rung,
            "n_active": n_active,
            "family_rank": family_for_rung(n_active)[0],
            "family": family_for_rung(n_active)[1],
            "t_op_str": t_op_str,
            "t_op_n": t_op_n,
            "winds": winds,
            "powers_w": powers_w,
            "by_wind": by_wind,
        }
    return curves


def load_yoyo_curves(
    yoyo_path: Path,
    lifter_class: str,
    yoyo_power_col: str,
    yoyo_psi_col: str,
) -> dict[float, dict]:
    """Load yo-yo class device tension-envelope curves for the requested lifter class."""
    grouped: dict[float, list[dict[str, str]]] = defaultdict(list)
    with yoyo_path.open("r", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["lifter_class"] != lifter_class:
                continue
            t_op = float(row["t_op_target_N"])
            grouped[t_op].append(row)

    curves: dict[float, dict] = {}
    for t_op, rows in grouped.items():
        rows_sorted = sorted(rows, key=lambda r: float(r["wind_ms"]))
        winds = [float(r["wind_ms"]) for r in rows_sorted]
        powers_w = [float(r[yoyo_power_col]) for r in rows_sorted]
        by_wind = {
            float(r["wind_ms"]): {
                "power_w": float(r[yoyo_power_col]),
                "psi_t": float(r[yoyo_psi_col]),
            }
            for r in rows_sorted
        }
        point_label = f"class{lifter_class}_{int(round(t_op))}N"
        curves[t_op] = {
            "t_op_n": t_op,
            "point": point_label,
            "winds": winds,
            "powers_w": powers_w,
            "by_wind": by_wind,
        }
    return curves


def compute_aep_rows(
    kt_curves: dict[str, dict],
    yoyo_curves: dict[float, dict],
    v_means: list[float],
    v_cutout_ms: float,
    dv_ms: float,
    hours_per_year: float,
) -> list[dict[str, object]]:
    """Compute deterministic AEP table matching the Stage 5 CSV schema and ordering."""
    rows: list[dict[str, object]] = []

    single_rotor_rungs = sorted(k for k, c in kt_curves.items() if c["n_active"] <= 1)
    multi_rotor_rungs = sorted(
        (k for k, c in kt_curves.items() if c["n_active"] > 1),
        key=lambda k: (kt_curves[k]["n_active"], k),
    )
    yoyo_tensions = sorted(yoyo_curves.keys())

    # 1. Single-rotor kite turbine ladder rungs
    for rung in single_rotor_rungs:
        c = kt_curves[rung]
        for vm in v_means:
            aep = integrate_aep_mwh(c["winds"], c["powers_w"], vm, v_cutout_ms, dv_ms, hours_per_year)
            rows.append({"mode": "B_trpt", "point": rung, "vmean": float(vm), "aep_mwh": round(aep, 1)})

    # 2. Yo-yo class device tension envelope points
    for t_op in yoyo_tensions:
        c = yoyo_curves[t_op]
        for vm in v_means:
            aep = integrate_aep_mwh(c["winds"], c["powers_w"], vm, v_cutout_ms, dv_ms, hours_per_year)
            rows.append({"mode": "A_yoyo", "point": c["point"], "vmean": float(vm), "aep_mwh": round(aep, 1)})

    # 3. Multi-rotor optimised kite turbine configurations
    for rung in multi_rotor_rungs:
        c = kt_curves[rung]
        for vm in v_means:
            aep = integrate_aep_mwh(c["winds"], c["powers_w"], vm, v_cutout_ms, dv_ms, hours_per_year)
            rows.append({"mode": "B_trpt", "point": rung, "vmean": float(vm), "aep_mwh": round(aep, 1)})

    return rows


def compute_crossover_rows(
    kt_curves: dict[str, dict],
    yoyo_curves: dict[float, dict],
    crossover_winds: list[float],
    metric: str = "power",
) -> list[dict[str, object]]:
    """Compute deterministic cross-architecture crossover table."""
    yoyo_tensions = sorted(yoyo_curves.keys())
    ordered_rungs = sorted(kt_curves.keys(), key=lambda k: (kt_curves[k]["family_rank"], k))

    rows: list[dict[str, object]] = []
    for rung in ordered_rungs:
        kt = kt_curves[rung]
        t_op_a = min(yoyo_tensions, key=lambda t: abs(t - kt["t_op_n"]))
        yy = yoyo_curves[t_op_a]
        for vw in crossover_winds:
            if vw not in kt["by_wind"] or vw not in yy["by_wind"]:
                continue
            if metric == "power":
                num = kt["by_wind"][vw]["power_w"]
                den = yy["by_wind"][vw]["power_w"]
            else:
                num = kt["by_wind"][vw]["psi_t"]
                den = yy["by_wind"][vw]["psi_t"]
            ratio = (num / den) if den > 0.0 else float("nan")
            rows.append(
                {
                    "family": kt["family"],
                    "rung": rung,
                    "T_op_N": kt["t_op_str"],
                    "T_op_A_N": float(t_op_a),
                    "wind_ms": float(vw),
                    "ratio": round(ratio, 3),
                }
            )
    return rows


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    """Write rows deterministically to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def verify_table(
    name: str,
    computed: list[dict[str, Any]],
    ref_path: Path,
    key_cols: list[str],
    numeric_cols: list[str],
    string_cols: list[str],
    tol: float,
) -> bool:
    """Compare computed rows against an existing reference CSV and print per-column errors."""
    with ref_path.open("r", newline="") as fh:
        ref_rows = list(csv.DictReader(fh))

    def make_key(row: Mapping[str, Any]) -> tuple[str, ...]:
        parts = []
        for c in key_cols:
            v = row[c]
            try:
                parts.append(f"{float(str(v)):.6g}")
            except (TypeError, ValueError):
                parts.append(str(v))
        return tuple(parts)

    comp_map = {make_key(r): r for r in computed}
    ref_map = {make_key(r): r for r in ref_rows}
    common_keys = [k for k in ref_map if k in comp_map]
    missing = [k for k in ref_map if k not in comp_map]
    extra = [k for k in comp_map if k not in ref_map]

    print(f"=== Verify {name} vs {ref_path} ===")
    print(
        f"  rows: computed={len(computed)}, ref={len(ref_rows)}, "
        f"matched={len(common_keys)}, missing={len(missing)}, extra={len(extra)}"
    )

    passed = (len(missing) == 0) and (len(extra) == 0)

    for col in string_cols:
        mismatches = 0
        for k in common_keys:
            if str(comp_map[k][col]) != str(ref_map[k][col]):
                mismatches += 1
        print(f"  col {col:12s} (str): mismatches={mismatches}/{len(common_keys)}")
        if mismatches > 0:
            passed = False

    for col in numeric_cols:
        max_abs = 0.0
        max_rel = 0.0
        n_diff = 0
        worst = None
        for k in common_keys:
            cv = float(str(comp_map[k][col]))
            rv = float(str(ref_map[k][col]))
            abs_err = abs(cv - rv)
            rel_err = abs_err / abs(rv) if abs(rv) > 0.0 else (0.0 if abs_err == 0.0 else float("inf"))
            if abs_err > tol:
                n_diff += 1
            if abs_err > max_abs or worst is None:
                max_abs = abs_err
                worst = (k, cv, rv, abs_err, rel_err)
            if rel_err > max_rel:
                max_rel = rel_err
        worst_str = ""
        if worst is not None:
            wk, wcv, wrv, wae, wre = worst
            worst_str = f" worst={wk} comp={wcv} ref={wrv} (abs={wae:.6g}, rel={wre*100:.2f}%)"
        print(
            f"  col {col:12s} (num): diffs(>{tol:g})={n_diff}/{len(common_keys)}, "
            f"max_abs={max_abs:.6g}, max_rel={max_rel*100:.4f}%{worst_str}"
        )
        if max_abs > tol:
            passed = False

    status = "PASS" if passed else "DIFF"
    print(f"  status: {status}")
    return passed


def parse_float_list(raw: str) -> list[float]:
    return [float(tok.strip()) for tok in raw.split(",") if tok.strip()]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Compute deterministic Stage 5 AEP and crossover tables (pure Python stdlib).",
    )
    p.add_argument(
        "--wind-sweep",
        type=Path,
        default=DATA_DIR / "stage5_mode_b_wind_sweep.csv",
        help="Path to kite turbine wind-sweep CSV (default: data/stage5_mode_b_wind_sweep.csv).",
    )
    p.add_argument(
        "--yoyo-envelope",
        type=Path,
        default=DATA_DIR / "stage2_yoyo_tension_envelope.csv",
        help="Path to yo-yo class device tension-envelope CSV (default: data/stage2_yoyo_tension_envelope.csv).",
    )
    p.add_argument(
        "--lifter-class",
        choices=("I", "II", "III"),
        default="I",
        help="Yo-yo class device lifter class to integrate and compare against (default: I).",
    )
    p.add_argument(
        "--power-col",
        choices=tuple(POWER_COL_SPEC.keys()),
        default="P_ode_elec_W",
        help=(
            "Kite turbine power column basis (default: P_ode_elec_W, physically consistent electrical power). "
            "Use P_ode_mech_W (or P_ode_mech_kW) to reproduce legacy Stage 5 mechanical-power CSVs."
        ),
    )
    p.add_argument(
        "--yoyo-power-col",
        default=None,
        help="Optional override for yo-yo class device power column (default: auto-matched to --power-col).",
    )
    p.add_argument(
        "--crossover-metric",
        choices=("power", "psi_t"),
        default="power",
        help=(
            "Crossover ratio definition: 'power' (P_kite_turbine / P_yoyo, legacy Stage 5 schema) or "
            "'psi_t' (tension-normalized psi_T(kite turbine) / psi_T(yo-yo)). Default: power."
        ),
    )
    p.add_argument(
        "--v-means",
        default="6.0,8.0,10.0",
        help="Comma-separated Rayleigh mean wind speeds in m/s (default: 6.0,8.0,10.0).",
    )
    p.add_argument(
        "--crossover-winds",
        default="8.0,10.0,12.0,15.0",
        help="Comma-separated wind speeds in m/s for crossover table (default: 8.0,10.0,12.0,15.0).",
    )
    p.add_argument(
        "--v-cutout",
        type=float,
        default=30.0,
        help="Upper cut-out wind speed in m/s with flat clamp above v_max (default: 30.0).",
    )
    p.add_argument(
        "--dv",
        type=float,
        default=0.05,
        help="Uniform wind-speed integration step in m/s (default: 0.05).",
    )
    p.add_argument(
        "--hours-per-year",
        type=float,
        default=8760.0,
        help="Hours per year for AEP conversion (default: 8760.0).",
    )
    p.add_argument(
        "--verify",
        action="store_true",
        help="Compare computed tables against reference CSVs without modifying any files.",
    )
    p.add_argument(
        "--aep-ref",
        type=Path,
        default=DATA_DIR / "stage5_aep.csv",
        help="Reference AEP CSV for --verify (default: data/stage5_aep.csv).",
    )
    p.add_argument(
        "--crossover-ref",
        type=Path,
        default=DATA_DIR / "stage5_crossover.csv",
        help="Reference crossover CSV for --verify (default: data/stage5_crossover.csv).",
    )
    p.add_argument(
        "--verify-tol",
        type=float,
        default=1e-9,
        help="Absolute tolerance for --verify pass/fail per numeric column (default: 1e-9).",
    )
    p.add_argument(
        "--write",
        action="store_true",
        help="Write computed AEP and crossover CSVs deterministically to --aep-out and --crossover-out.",
    )
    p.add_argument(
        "--aep-out",
        type=Path,
        default=DATA_DIR / "stage5_aep.csv",
        help="Output path for AEP CSV when --write is set (default: data/stage5_aep.csv).",
    )
    p.add_argument(
        "--crossover-out",
        type=Path,
        default=DATA_DIR / "stage5_crossover.csv",
        help="Output path for crossover CSV when --write is set (default: data/stage5_crossover.csv).",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.verify and not args.write:
        print("No action requested: pass --verify and/or --write.", file=sys.stderr)
        return 2

    col_w, col_kw, default_yoyo_col, kt_psi_col, yoyo_psi_col = POWER_COL_SPEC[args.power_col]
    yoyo_power_col = args.yoyo_power_col or default_yoyo_col

    v_means = parse_float_list(args.v_means)
    crossover_winds = parse_float_list(args.crossover_winds)

    kt_curves = load_kite_turbine_curves(args.wind_sweep, col_w, col_kw, kt_psi_col)
    yoyo_curves = load_yoyo_curves(args.yoyo_envelope, args.lifter_class, yoyo_power_col, yoyo_psi_col)

    aep_rows = compute_aep_rows(
        kt_curves,
        yoyo_curves,
        v_means=v_means,
        v_cutout_ms=args.v_cutout,
        dv_ms=args.dv,
        hours_per_year=args.hours_per_year,
    )
    crossover_rows = compute_crossover_rows(
        kt_curves,
        yoyo_curves,
        crossover_winds=crossover_winds,
        metric=args.crossover_metric,
    )

    print(
        f"Computed {len(aep_rows)} AEP rows and {len(crossover_rows)} crossover rows "
        f"(power_col={args.power_col}, yoyo_power_col={yoyo_power_col}, "
        f"metric={args.crossover_metric}, dv={args.dv}, v_cutout={args.v_cutout}, "
        f"hours={args.hours_per_year})."
    )

    exit_code = 0
    if args.verify:
        ok_aep = verify_table(
            "AEP",
            aep_rows,
            args.aep_ref,
            key_cols=["mode", "point", "vmean"],
            numeric_cols=["vmean", "aep_mwh"],
            string_cols=["mode", "point"],
            tol=args.verify_tol,
        )
        ok_cross = verify_table(
            "Crossover",
            crossover_rows,
            args.crossover_ref,
            key_cols=["family", "rung", "wind_ms"],
            numeric_cols=["T_op_N", "T_op_A_N", "wind_ms", "ratio"],
            string_cols=["family", "rung"],
            tol=args.verify_tol,
        )
        if not (ok_aep and ok_cross):
            exit_code = 1

    if args.write:
        write_csv(args.aep_out, AEP_FIELDS, aep_rows)
        write_csv(args.crossover_out, CROSSOVER_FIELDS, crossover_rows)
        print(f"Wrote {args.aep_out} ({len(aep_rows)} rows) and {args.crossover_out} ({len(crossover_rows)} rows).")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
