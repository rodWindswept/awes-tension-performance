"""Hardware-for-hardware lifter parity and elevation-angle / TRPT tight-line trade-off model.

Evaluates the EXACT same airborne lifting kite (Classes I, II, III) operated in:
  - Mode A: Pumping-cycle (yo-yo) traction + retraction at optimal elevation beta_yy
  - Mode B: Stationary zero-reel-out (f = 0) lifting across elevation theta_lift in [25, 75] deg

Explicitly couples the crosswind lifter's (1 - f)^2 cos^2(theta) tension law to:
  1. Vertical lift delivered at the airborne support point: F_vert = T_lift * sin(theta_lift)
  2. Maximum supported net kite-turbine mass: m_net,max = F_vert / (lift_fos * g)
  3. TRPT torque-transmission capacity and torsional stiffness scaling (tau_cap, GJ ~ T_lift)
  4. Altitude & wind-shear trade-off between lifter ceiling and turbine rotor elevation

All quantities are in SI units (m, kg, s, N, W); angles in degrees where suffixed _deg.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
import numpy as np

from .tether_and_wind import GRAVITY, wind_speed_power_law
from .yoyo_pumping import (
    KiteSystemSpec,
    PumpingCycleResult,
    crosswind_tension_N,
    optimize_pumping_cycle,
)

# Reference KTD.jl 5 kW signed anchor baseline elevation (NR-026)
KTD_REF_ELEVATION_DEG: float = 70.0
KTD_REF_TORQUE_MARGIN: float = 2.029   # NR-023 / NR-040 minimum segment torque margin
KTD_REF_LIFT_SAFETY_FACTOR: float = 1.5  # NR-026 F_vert >= 1.5 * m_net * g


@dataclass(frozen=True)
class ElevationSweepPoint:
    """One elevation angle point for a stationary (f = 0) crosswind/rotary lifter."""
    spec_key: str
    wind_input_ms: float
    theta_lift_deg: float
    wind_lifter_ms: float
    altitude_lifter_m: float
    t_lift_uncapped_N: float          # Aerodynamic tension at cl_out_max, f = 0
    t_lift_N: float                   # Capped at spec.t_op_allow_N via depower if exceeded
    tension_capped: bool
    t_ratio_vs_yoyo: float            # t_lift_N / yoyo.t_out_N
    f_vert_N: float                   # T_lift * sin(theta_lift)
    f_horiz_N: float                  # T_lift * cos(theta_lift)
    m_net_supported_kg: float         # F_vert / (1.5 * g)
    # TRPT coupling indices (normalized to theta_lift = 70 deg reference at same wind)
    trpt_torque_cap_index: float      # T_lift(theta) / T_lift(70 deg)  [proportional to tau_cap & GJ]
    trpt_collapse_margin_est: float   # Scaled segment torque margin relative to KTD.jl 70 deg ref
    # Combined support score: vertical capacity vs axial tension tightness
    cos2_sin_factor: float            # cos^2(theta) * sin(theta) analytical shape


@dataclass(frozen=True)
class LifterParitySummary:
    """Hardware-for-hardware parity comparison for one lifting kite at one wind speed."""
    spec_key: str
    spec_name: str
    lifter_class: str
    wind_input_ms: float
    yoyo_result: PumpingCycleResult
    sweep: list[ElevationSweepPoint]
    theta_max_fvert_deg: float        # Elevation maximising vertical lift F_vert
    max_fvert_N: float
    t_lift_at_max_fvert_N: float
    theta_max_tension_deg: float      # Steepest elevation still achieving full T_op_allow (or max T)
    t_lift_at_70deg_N: float
    fvert_at_70deg_N: float
    tight_line_gain_vs_70deg: float   # T_lift(theta_max_fvert) / T_lift(70 deg)


def sweep_lifter_elevation_tradeoff(
    spec: KiteSystemSpec,
    wind_input_ms: float,
    theta_grid_deg: np.ndarray | None = None,
    t_yoyo_ref_N: float | None = None,
    include_gravity: bool = True,
    lift_safety_factor: float = KTD_REF_LIFT_SAFETY_FACTOR,
    tether_length_m: float | None = None,
) -> list[ElevationSweepPoint]:
    """Sweep stationary (f = 0) lifting elevation angle theta_lift for an identical kite.

    Computes lifting-line tension, vertical lift, horizontal pull, supported turbine mass,
    and coupled TRPT torque-capacity / collapse-margin index across elevation angles.
    """
    thetas = (
        np.linspace(25.0, 75.0, 26)
        if theta_grid_deg is None
        else np.asarray(theta_grid_deg, dtype=float)
    )
    L = spec.tether_length_mean_m if tether_length_m is None else tether_length_m

    # Evaluate reference tension at 70 deg first so TRPT torque-capacity index is anchored cleanly
    z_70 = max(10.0, L * math.sin(math.radians(KTD_REF_ELEVATION_DEG)))
    w_70 = (
        wind_speed_power_law(wind_input_ms, z_70, spec.z_ref_m, spec.alpha_shear)
        if spec.alpha_shear > 0.0
        else wind_input_ms
    )
    t_70_raw, _, _ = crosswind_tension_N(
        spec, w_70, v_out_ms=0.0, beta_deg=KTD_REF_ELEVATION_DEG,
        cl=spec.cl_out_max, include_gravity=include_gravity, length_m=L,
    )
    t_70_cap = min(t_70_raw, spec.t_op_allow_N)

    pts: list[ElevationSweepPoint] = []
    for th in thetas:
        th_f = float(th)
        th_rad = math.radians(th_f)
        z_lifter = max(10.0, L * math.sin(th_rad))
        w_lifter = (
            wind_speed_power_law(wind_input_ms, z_lifter, spec.z_ref_m, spec.alpha_shear)
            if spec.alpha_shear > 0.0
            else wind_input_ms
        )
        t_raw, _, _ = crosswind_tension_N(
            spec, w_lifter, v_out_ms=0.0, beta_deg=th_f,
            cl=spec.cl_out_max, include_gravity=include_gravity, length_m=L,
        )
        capped = t_raw > spec.t_op_allow_N
        t_eff = min(t_raw, spec.t_op_allow_N)
        f_vert = t_eff * math.sin(th_rad)
        f_horiz = t_eff * math.cos(th_rad)
        m_net = f_vert / (lift_safety_factor * GRAVITY)

        t_ratio_yy = t_eff / t_yoyo_ref_N if (t_yoyo_ref_N is not None and t_yoyo_ref_N > 0.0) else 0.0
        torque_idx = t_eff / t_70_cap if t_70_cap > 0.0 else (float("inf") if t_eff > 0.0 else 0.0)
        margin_est = KTD_REF_TORQUE_MARGIN * torque_idx if math.isfinite(torque_idx) else 0.0
        shape = (math.cos(th_rad) ** 2) * math.sin(th_rad)

        pts.append(
            ElevationSweepPoint(
                spec_key=spec.key,
                wind_input_ms=wind_input_ms,
                theta_lift_deg=th_f,
                wind_lifter_ms=w_lifter,
                altitude_lifter_m=z_lifter,
                t_lift_uncapped_N=t_raw,
                t_lift_N=t_eff,
                tension_capped=capped,
                t_ratio_vs_yoyo=t_ratio_yy,
                f_vert_N=f_vert,
                f_horiz_N=f_horiz,
                m_net_supported_kg=m_net,
                trpt_torque_cap_index=torque_idx,
                trpt_collapse_margin_est=margin_est,
                cos2_sin_factor=shape,
            )
        )
    return pts


def compare_lifter_parity(
    spec: KiteSystemSpec,
    wind_input_ms: float,
    theta_grid_deg: np.ndarray | None = None,
    include_gravity: bool = True,
) -> LifterParitySummary:
    """Run matched-hardware Mode A pumping vs. Mode B stationary elevation sweep."""
    yy = optimize_pumping_cycle(spec, wind_input_ms, include_gravity=include_gravity)
    sweep = sweep_lifter_elevation_tradeoff(
        spec, wind_input_ms, theta_grid_deg=theta_grid_deg,
        t_yoyo_ref_N=yy.t_out_N, include_gravity=include_gravity,
    )

    best_fv = max(sweep, key=lambda p: p.f_vert_N)
    # Steepest elevation that still achieves >= 99% of peak achievable tension
    max_t = max(p.t_lift_N for p in sweep)
    steep_max_t_pts = [p for p in sweep if p.t_lift_N >= 0.99 * max_t]
    steep_max_t = max(steep_max_t_pts, key=lambda p: p.theta_lift_deg) if steep_max_t_pts else sweep[0]

    pt_70 = min(sweep, key=lambda p: abs(p.theta_lift_deg - KTD_REF_ELEVATION_DEG))
    gain_vs_70 = (
        best_fv.t_lift_N / pt_70.t_lift_N
        if pt_70.t_lift_N > 0.0
        else float("inf")
    )

    return LifterParitySummary(
        spec_key=spec.key,
        spec_name=spec.name,
        lifter_class=spec.lifter_class,
        wind_input_ms=wind_input_ms,
        yoyo_result=yy,
        sweep=sweep,
        theta_max_fvert_deg=best_fv.theta_lift_deg,
        max_fvert_N=best_fv.f_vert_N,
        t_lift_at_max_fvert_N=best_fv.t_lift_N,
        theta_max_tension_deg=steep_max_t.theta_lift_deg,
        t_lift_at_70deg_N=pt_70.t_lift_N,
        fvert_at_70deg_N=pt_70.f_vert_N,
        tight_line_gain_vs_70deg=gain_vs_70,
    )
