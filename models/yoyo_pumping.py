"""Mode A: Quasi-steady pumping-cycle (yo-yo) AWES analytical & numerical model.

Grounded in:
- Loyd (1980), J. Energy 4(3):106-111
- Luchsinger (2013), AWE Book Ch. 3
- Fechner & Schmehl (2013), AWE Book Ch. 15
- van der Vlugt et al. (2013/2014 Ch. 23; 2019); Schelbergen & Schmehl (2020)
- De Schutter, Leuthold & Diehl (ECC 2018); Leuthold et al. (ECC 2018)
- Joshi, Schmehl & Kruijff (2024), Wind Energy Science 9:2195-2215
- Waibel, Brouillon & Jones (IFAC WC 2026)

All quantities are in SI units (m, kg, s, N, W); angles in degrees where suffixed _deg.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
import numpy as np
from scipy.optimize import minimize

from .tether_and_wind import (
    AIR_DENSITY,
    GRAVITY,
    HMPE_SK78,
    DrivetrainParams,
    drivetrain_efficiency_yoyo,
    lumped_tether_cd,
    tether_diameter_for_tension,
    tether_mass_kg,
    wind_speed_power_law,
)


@dataclass(frozen=True)
class KiteSystemSpec:
    """Physical specification of a pumping-cycle AWES (Classes I, II, or III)."""
    key: str
    name: str
    lifter_class: str           # 'I' (soft), 'II' (rigid), 'III' (rotary/multi-kite)
    wing_area_m2: float         # Projected or reference wing area S (m^2)
    airborne_mass_kg: float     # Wing + KCU / airframe mass (kg)
    tether_max_tension_N: float # Structural max tether force Ft,max (N)
    gust_margin: float          # Allowable operating fraction eta_gust (e.g., 0.90)
    tether_diameter_m: float    # Main tether diameter (m)
    tether_length_min_m: float  # Min tether length at cycle start (m)
    tether_length_max_m: float  # Max tether length at cycle end (m)
    cd_tether: float = 1.15
    # Aerodynamics during reel-out
    cl_out_max: float = 0.85
    cl_out_min: float = 0.35
    cd_out_fixed: float | None = None  # Soft-wing constant CD_k; None -> parabolic polar
    cd_min: float = 0.056              # Rigid-wing parabolic polar CD,min
    cl_at_cd_min: float = 0.65         # Rigid-wing CL at CD,min
    aspect_ratio: float = 12.0
    oswald_e: float = 0.60
    # Aerodynamics during reel-in
    cl_in: float = 0.35
    cd_in_kite: float = 0.10
    retraction_mode: str = "depower"   # 'depower' (soft-wing) or 'glide' (rigid-wing)
    # Kinematics & operational bounds
    beta_out_min_deg: float = 20.0
    beta_out_max_deg: float = 65.0
    beta_in_deg: float = 55.0
    azimuth_rep_deg: float = 12.0      # Representative pattern azimuth angle phi (deg)
    v_drum_max_ms: float = 20.0
    a_drum_max_ms2: float = 5.0
    t_maneuver_s: float = 6.0          # Transition dead-time between traction & retraction
    p_gen_mech_max_W: float = 1e9      # Mechanical drum peak limit
    p_elec_rated_W: float = 1e9        # Electrical cycle-average rated cap
    # Class III multi-kite / rotary tether sweep geometry
    is_rotary_multi: bool = False
    n_wings: int = 1
    secondary_tether_length_m: float = 0.0
    secondary_tether_diameter_m: float = 0.0
    # Wind reference height (if wind_speed_ms is given at hub/100m vs kite altitude)
    z_ref_m: float = 100.0
    alpha_shear: float = 0.0           # 0.0 means wind_speed_ms is local at kite altitude
    rho_air: float = AIR_DENSITY

    @property
    def tether_length_mean_m(self) -> float:
        return 0.5 * (self.tether_length_min_m + self.tether_length_max_m)

    @property
    def stroke_length_m(self) -> float:
        return self.tether_length_max_m - self.tether_length_min_m

    @property
    def t_op_allow_N(self) -> float:
        return self.gust_margin * self.tether_max_tension_N

    def kite_cd(self, cl: float) -> float:
        if self.cd_out_fixed is not None:
            return self.cd_out_fixed
        return self.cd_min + ((cl - self.cl_at_cd_min) ** 2) / (math.pi * self.oswald_e * self.aspect_ratio)

    def tether_cd_eff(self, length_m: float | None = None) -> float:
        L = self.tether_length_mean_m if length_m is None else length_m
        if self.is_rotary_multi and self.secondary_tether_length_m > 0.0:
            d_sec = self.secondary_tether_diameter_m or (self.tether_diameter_m / math.sqrt(max(1, self.n_wings)))
            # Stationary main tether does not sweep crosswind; only secondary tethers sweep
            return lumped_tether_cd(
                diameter_m=d_sec,
                length_m=self.n_wings * self.secondary_tether_length_m,
                wing_area_m2=self.wing_area_m2,
                cd_tether=self.cd_tether,
                sweeping_factor=0.25,
            )
        return lumped_tether_cd(
            diameter_m=self.tether_diameter_m,
            length_m=L,
            wing_area_m2=self.wing_area_m2,
            cd_tether=self.cd_tether,
            sweeping_factor=0.25,
        )

    def effective_mass_kg(self, length_m: float | None = None) -> float:
        L = self.tether_length_mean_m if length_m is None else length_m
        m_t = tether_mass_kg(self.tether_diameter_m, L, HMPE_SK78)
        return self.airborne_mass_kg + 0.5 * m_t


@dataclass(frozen=True)
class PumpingCycleResult:
    """Full diagnostic output for one steady-wind pumping-cycle operating point."""
    spec_key: str
    wind_input_ms: float
    wind_kite_ms: float
    altitude_mean_m: float
    feasible: bool
    regime: str                  # 'below_cut_in', 'cubic_I', 'tension_cap_II', 'rated_cap_III'
    beta_out_deg: float
    cl_out: float
    cd_eff_out: float
    glide_ratio_eff: float
    v_out_ms: float
    v_in_ms: float
    f_out: float                 # v_out / (v_w * cos(beta) * cos(phi))
    t_out_N: float
    t_in_N: float
    t_peak_anchor_N: float       # Peak anchor load including gust/turn factor
    t_out_s: float
    t_in_s: float
    t_cycle_s: float
    duty_cycle: float            # t_out_eff / t_cycle
    p_mech_out_W: float
    p_mech_in_W: float
    p_mech_avg_W: float
    p_elec_out_W: float
    p_elec_in_W: float
    p_elec_avg_W: float
    eta_pumping: float           # (E_mech_out - E_mech_in) / E_mech_out
    eta_cycle: float             # P_mech_avg / P_mech_out
    eta_dt_out: float
    psi_t_mech_W_per_N: float    # P_mech_avg / t_out_N (instantaneous operating tension)
    psi_t_elec_W_per_N: float    # P_elec_avg / t_out_N
    psi_t_rated_elec_W_per_N: float  # P_elec_avg / tether_max_tension_N
    harvesting_factor_zeta: float    # P_mech_avg / (0.5 * rho * S * v_w^3)


def loyd_ideal_power_W(
    wing_area_m2: float,
    cl: float,
    cd_eff: float,
    wind_ms: float,
    beta_deg: float = 0.0,
    rho_air: float = AIR_DENSITY,
) -> float:
    """Loyd (1980) ideal crosswind power: (4/27) * (CL^3 / CD^2) * 0.5 * rho * S * (v_w cos beta)^3."""
    e_eff = cl / cd_eff
    c_beta = math.cos(math.radians(beta_deg))
    return (4.0 / 27.0) * 0.5 * rho_air * wing_area_m2 * (wind_ms ** 3) * cl * (e_eff ** 2) * (c_beta ** 3)


def crosswind_tension_N(
    spec: KiteSystemSpec,
    wind_kite_ms: float,
    v_out_ms: float,
    beta_deg: float,
    cl: float,
    include_gravity: bool = True,
    length_m: float | None = None,
) -> tuple[float, float, float]:
    """Compute steady crosswind tether tension T (N), cd_eff, and E_eff.

    Force equilibrium follows Schmehl et al. (2013) & Joshi, Schmehl & Kruijff (2024):
      v_w,r = v_w * cos(beta) * cos(phi) - v_out
      F_a   = 0.5 * rho * S * (C_R^3 / C_D,eff^2) * v_w,r^2
      T     = sqrt(F_a^2 - (W cos beta)^2) - W sin beta  (with gravity)
    """
    beta = math.radians(beta_deg)
    phi = math.radians(spec.azimuth_rep_deg)
    cd_eff = spec.kite_cd(cl) + spec.tether_cd_eff(length_m)
    e_eff = cl / cd_eff
    c_r = math.hypot(cl, cd_eff)

    v_wr = wind_kite_ms * math.cos(beta) * math.cos(phi) - v_out_ms
    if v_wr <= 0.0:
        return 0.0, cd_eff, e_eff

    # Exact crosswind aerodynamic force magnitude (reduces to 0.5*rho*S*CL*E^2*v_wr^2 at high E)
    f_aero = 0.5 * spec.rho_air * spec.wing_area_m2 * ((c_r ** 3) / (cd_eff ** 2)) * (v_wr ** 2)

    if not include_gravity:
        return f_aero, cd_eff, e_eff

    weight = spec.effective_mass_kg(length_m) * GRAVITY
    w_tang = weight * math.cos(beta)
    w_rad = weight * math.sin(beta)
    if f_aero <= w_tang:
        return 0.0, cd_eff, e_eff
    t_net = math.sqrt(f_aero ** 2 - w_tang ** 2) - w_rad
    return max(0.0, t_net), cd_eff, e_eff


def retraction_tension_N(
    spec: KiteSystemSpec,
    wind_kite_ms: float,
    v_in_ms: float,
    beta_in_deg: float,
    include_gravity: bool = True,
    length_m: float | None = None,
) -> float:
    """Estimate tether tension during retraction phase (depower or rigid-wing glide)."""
    beta = math.radians(beta_in_deg)
    # Apparent wind speed during straight reel-in along tether at elevation beta_in
    v_a_sq = (wind_kite_ms ** 2) + 2.0 * wind_kite_ms * v_in_ms * math.cos(beta) + (v_in_ms ** 2)
    q_bar = 0.5 * spec.rho_air * v_a_sq

    cd_t_in = spec.tether_cd_eff(length_m) * (1.0 / 0.25) * 0.33  # non-crosswind tether drag factor ~1/3
    weight = spec.effective_mass_kg(length_m) * GRAVITY if include_gravity else 0.0
    t_min_taut = max(1.0, 0.015 * spec.tether_max_tension_N)

    if spec.retraction_mode == "glide":
        # Rigid-wing dive/glide retraction: lift counters weight; tether carries residual drag + stability tension
        cd_tot = spec.cd_in_kite + 0.5 * cd_t_in
        drag_in = q_bar * spec.wing_area_m2 * cd_tot
        # Gravity assists dive/reel-in along tether (Joshi et al. 2024 Sect. 2.4 & 3.1.2)
        t_glide = drag_in - 0.35 * weight * math.sin(beta)
        return max(t_min_taut, t_glide)

    # Soft-wing depowered retraction (Schelbergen & Schmehl 2020; van der Vlugt 2013/2019)
    cd_tot = spec.cd_in_kite + cd_t_in
    c_r_in = math.hypot(spec.cl_in, cd_tot)
    # Angle between apparent wind and tether during reel-in
    v_a_par = wind_kite_ms * math.cos(beta) + v_in_ms
    v_a_perp = wind_kite_ms * math.sin(beta)
    v_a = math.sqrt(v_a_sq)
    # Lift acts normal to v_a (partially along tether via sin(gamma)), drag acts along v_a (cos(gamma))
    cos_g = v_a_par / max(v_a, 1e-6)
    sin_g = v_a_perp / max(v_a, 1e-6)
    f_r_aero = q_bar * spec.wing_area_m2 * (cd_tot * cos_g + 0.35 * spec.cl_in * sin_g)
    # Ensure realistic depowered drag force floor (at least radial component of F_a minus weight)
    t_in = f_r_aero - weight * math.sin(beta)
    return max(t_min_taut, t_in)


def simulate_pumping_cycle(
    spec: KiteSystemSpec,
    wind_input_ms: float,
    v_out_ms: float,
    v_in_ms: float,
    beta_out_deg: float,
    cl_out: float,
    include_gravity: bool = True,
    drivetrain: DrivetrainParams | None = None,
) -> PumpingCycleResult:
    """Evaluate a single pumping cycle at specified operational setpoints."""
    l_mean = spec.tether_length_mean_m
    z_mean = max(10.0, l_mean * math.sin(math.radians(beta_out_deg)))
    if spec.alpha_shear > 0.0:
        wind_kite = wind_speed_power_law(wind_input_ms, z_mean, spec.z_ref_m, spec.alpha_shear)
    else:
        wind_kite = wind_input_ms

    t_out, cd_eff, e_eff = crosswind_tension_N(
        spec, wind_kite, v_out_ms, beta_out_deg, cl_out, include_gravity=include_gravity
    )
    t_in = retraction_tension_N(
        spec, wind_kite, v_in_ms, spec.beta_in_deg, include_gravity=include_gravity
    )

    stroke = spec.stroke_length_m
    t_out_eff = stroke / max(v_out_ms, 1e-4)
    t_in_eff = stroke / max(v_in_ms, 1e-4)
    t_accel = (v_out_ms + v_in_ms) / spec.a_drum_max_ms2
    t_out_tot = t_out_eff + v_out_ms / spec.a_drum_max_ms2
    t_in_tot = t_in_eff + v_in_ms / spec.a_drum_max_ms2
    t_cycle = t_out_eff + t_in_eff + t_accel + spec.t_maneuver_s

    p_mech_out = t_out * v_out_ms
    p_mech_in = t_in * v_in_ms
    e_mech_out = p_mech_out * t_out_eff
    e_mech_in = p_mech_in * t_in_eff
    p_mech_avg = (e_mech_out - e_mech_in) / t_cycle

    # Drivetrain efficiency (Joshi et al. 2024 Eqs. 31-35)
    eta_out = drivetrain_efficiency_yoyo(v_out_ms / spec.v_drum_max_ms, drivetrain)
    eta_in = drivetrain_efficiency_yoyo(v_in_ms / spec.v_drum_max_ms, drivetrain)
    p_elec_out = p_mech_out * eta_out
    p_elec_in = p_mech_in / eta_in
    p_elec_avg = (p_elec_out * t_out_eff - p_elec_in * t_in_eff) / t_cycle

    v_eff_wind = wind_kite * math.cos(math.radians(beta_out_deg)) * math.cos(math.radians(spec.azimuth_rep_deg))
    f_out = v_out_ms / max(v_eff_wind, 1e-6)
    duty = t_out_eff / t_cycle
    eta_p = (e_mech_out - e_mech_in) / e_mech_out if e_mech_out > 0.0 else 0.0
    eta_cyc = p_mech_avg / p_mech_out if p_mech_out > 0.0 else 0.0
    feasible = (t_out > 0.0) and (p_elec_avg > 0.0)

    if not feasible:
        regime = "below_cut_in"
    elif p_elec_avg >= 0.99 * spec.p_elec_rated_W or p_mech_out >= 0.99 * spec.p_gen_mech_max_W:
        regime = "rated_cap_III"
    elif t_out >= 0.98 * spec.t_op_allow_N:
        regime = "tension_cap_II"
    else:
        regime = "cubic_I"

    psi_mech = p_mech_avg / t_out if t_out > 0.0 else 0.0
    psi_elec = p_elec_avg / t_out if t_out > 0.0 else 0.0
    psi_rated = p_elec_avg / spec.tether_max_tension_N
    p_wind_ref = 0.5 * spec.rho_air * spec.wing_area_m2 * (wind_kite ** 3)
    zeta = p_mech_avg / p_wind_ref if p_wind_ref > 0.0 else 0.0

    return PumpingCycleResult(
        spec_key=spec.key,
        wind_input_ms=wind_input_ms,
        wind_kite_ms=wind_kite,
        altitude_mean_m=z_mean,
        feasible=feasible,
        regime=regime,
        beta_out_deg=beta_out_deg,
        cl_out=cl_out,
        cd_eff_out=cd_eff,
        glide_ratio_eff=e_eff,
        v_out_ms=v_out_ms,
        v_in_ms=v_in_ms,
        f_out=f_out,
        t_out_N=t_out,
        t_in_N=t_in,
        t_peak_anchor_N=t_out / max(spec.gust_margin, 0.5),
        t_out_s=t_out_tot,
        t_in_s=t_in_tot,
        t_cycle_s=t_cycle,
        duty_cycle=duty,
        p_mech_out_W=p_mech_out,
        p_mech_in_W=p_mech_in,
        p_mech_avg_W=p_mech_avg,
        p_elec_out_W=p_elec_out,
        p_elec_in_W=p_elec_in,
        p_elec_avg_W=p_elec_avg,
        eta_pumping=eta_p,
        eta_cycle=eta_cyc,
        eta_dt_out=eta_out,
        psi_t_mech_W_per_N=psi_mech,
        psi_t_elec_W_per_N=psi_elec,
        psi_t_rated_elec_W_per_N=psi_rated,
        harvesting_factor_zeta=zeta,
    )


def optimize_pumping_cycle(
    spec: KiteSystemSpec,
    wind_input_ms: float,
    include_gravity: bool = True,
    drivetrain: DrivetrainParams | None = None,
    objective: str = "elec",
) -> PumpingCycleResult:
    """Optimise (v_out, v_in, beta_out, cl_out) to maximise cycle power under hardware limits."""
    # Coarse deterministic multi-start grid to avoid local minima across regimes I/II/III
    best_res: PumpingCycleResult | None = None
    best_val = -1e18

    v_in_grid = np.linspace(max(2.0, 0.25 * spec.v_drum_max_ms), spec.v_drum_max_ms, 5)
    beta_grid = np.linspace(spec.beta_out_min_deg, min(spec.beta_out_max_deg, 55.0), 5)
    cl_grid = (
        [spec.cl_out_max]
        if spec.cd_out_fixed is not None and abs(spec.cl_out_max - spec.cl_out_min) < 1e-6
        else np.linspace(spec.cl_out_min, spec.cl_out_max, 5)
    )

    for beta_deg in beta_grid:
        z_mean = max(10.0, spec.tether_length_mean_m * math.sin(math.radians(beta_deg)))
        w_k = (
            wind_speed_power_law(wind_input_ms, z_mean, spec.z_ref_m, spec.alpha_shear)
            if spec.alpha_shear > 0.0
            else wind_input_ms
        )
        v_eff = w_k * math.cos(math.radians(beta_deg)) * math.cos(math.radians(spec.azimuth_rep_deg))
        if v_eff <= 0.5:
            continue
        for cl in cl_grid:
            # Compute exact v_out that hits tension cap (if tension at f=1/3 exceeds t_op_allow)
            v_out_candidates = list(np.linspace(0.15 * v_eff, min(0.85 * v_eff, spec.v_drum_max_ms), 9))
            # Add exact tension-cap boundary candidate via 1D bisection (accounts for gravity)
            t_zero, _, _ = crosswind_tension_N(spec, w_k, 0.0, beta_deg, cl, include_gravity=include_gravity)
            if t_zero > spec.t_op_allow_N:
                lo_v, hi_v = 0.0, min(v_eff, spec.v_drum_max_ms)
                for _ in range(28):
                    mid_v = 0.5 * (lo_v + hi_v)
                    t_mid, _, _ = crosswind_tension_N(spec, w_k, mid_v, beta_deg, cl, include_gravity=include_gravity)
                    if t_mid > spec.t_op_allow_N:
                        lo_v = mid_v
                    else:
                        hi_v = mid_v
                v_cap = hi_v
                if 0.05 < v_cap <= spec.v_drum_max_ms:
                    v_out_candidates.append(v_cap)
            # Also add exact generator-cap boundary at v_gen = min(v_drum_max, P_gen_max / T_allow)
            v_gen = min(spec.v_drum_max_ms, spec.p_gen_mech_max_W / max(spec.t_op_allow_N, 1.0))
            if 0.05 < v_gen < v_eff:
                v_out_candidates.append(v_gen)
            for v_out in v_out_candidates:
                if v_out <= 0.05 or v_out > spec.v_drum_max_ms:
                    continue
                for v_in in v_in_grid:
                    res = simulate_pumping_cycle(
                        spec, wind_input_ms, v_out, v_in, beta_deg, cl,
                        include_gravity=include_gravity, drivetrain=drivetrain
                    )
                    if res.t_out_N > spec.t_op_allow_N * 1.001:
                        continue
                    if res.p_mech_out_W > spec.p_gen_mech_max_W * 1.001:
                        continue
                    val = res.p_elec_avg_W if objective == "elec" else res.p_mech_avg_W
                    if val > spec.p_elec_rated_W and objective == "elec":
                        val = spec.p_elec_rated_W
                    if val > best_val:
                        best_val = val
                        best_res = res

    if best_res is None or best_val <= 0.0:
        return simulate_pumping_cycle(
            spec, wind_input_ms, 0.5, 4.0, spec.beta_out_min_deg, spec.cl_out_max,
            include_gravity=include_gravity, drivetrain=drivetrain
        )

    # Local continuous refinement around best grid seed using Nelder-Mead with smooth barriers
    x0 = np.array([best_res.v_out_ms, best_res.v_in_ms, best_res.beta_out_deg, best_res.cl_out], dtype=float)

    def neg_obj(x: np.ndarray) -> float:
        v_out, v_in, beta_deg, cl = x
        if not (0.05 <= v_out <= spec.v_drum_max_ms):
            return 1e12
        if not (0.5 <= v_in <= spec.v_drum_max_ms):
            return 1e12
        if not (spec.beta_out_min_deg <= beta_deg <= spec.beta_out_max_deg):
            return 1e12
        if not (spec.cl_out_min <= cl <= spec.cl_out_max):
            return 1e12
        r = simulate_pumping_cycle(
            spec, wind_input_ms, float(v_out), float(v_in), float(beta_deg), float(cl),
            include_gravity=include_gravity, drivetrain=drivetrain
        )
        pen = 0.0
        if r.t_out_N > spec.t_op_allow_N:
            pen += 1e9 * ((r.t_out_N - spec.t_op_allow_N) / spec.t_op_allow_N) ** 2
        if r.p_mech_out_W > spec.p_gen_mech_max_W:
            pen += 1e9 * ((r.p_mech_out_W - spec.p_gen_mech_max_W) / spec.p_gen_mech_max_W) ** 2
        val = r.p_elec_avg_W if objective == "elec" else r.p_mech_avg_W
        if objective == "elec" and val > spec.p_elec_rated_W:
            # Enforce rated power ceiling smoothly
            pen += 1e7 * ((val - spec.p_elec_rated_W) / spec.p_elec_rated_W) ** 2
            val = spec.p_elec_rated_W
        return -val + pen

    opt = minimize(neg_obj, x0, method="Nelder-Mead", options={"maxiter": 400, "xatol": 1e-3, "fatol": 1e-1})
    v_o, v_i, b_o, cl_o = opt.x
    cand = simulate_pumping_cycle(
        spec, wind_input_ms, float(v_o), float(v_i), float(b_o), float(cl_o),
        include_gravity=include_gravity, drivetrain=drivetrain
    )
    # Keep refined result only if strictly feasible and better than grid seed
    cand_ok = (
        spec.beta_out_min_deg - 1e-6 <= b_o <= spec.beta_out_max_deg + 1e-6
        and spec.cl_out_min - 1e-6 <= cl_o <= spec.cl_out_max + 1e-6
        and 0.05 <= v_o <= spec.v_drum_max_ms
        and 0.5 <= v_i <= spec.v_drum_max_ms
        and cand.t_out_N <= spec.t_op_allow_N * 1.002
        and cand.p_mech_out_W <= spec.p_gen_mech_max_W * 1.002
    )
    if cand_ok:
        cand_val = min(cand.p_elec_avg_W, spec.p_elec_rated_W) if objective == "elec" else cand.p_mech_avg_W
        if cand_val >= best_val:
            best_res = cand

    # Apply exact rated electrical cap in Region III reporting
    if objective == "elec" and best_res.p_elec_avg_W > spec.p_elec_rated_W:
        scale = spec.p_elec_rated_W / best_res.p_elec_avg_W
        best_res = replace(
            best_res,
            regime="rated_cap_III",
            p_elec_avg_W=spec.p_elec_rated_W,
            p_mech_avg_W=best_res.p_mech_avg_W * scale,
            psi_t_elec_W_per_N=spec.p_elec_rated_W / best_res.t_out_N,
            psi_t_mech_W_per_N=(best_res.p_mech_avg_W * scale) / best_res.t_out_N,
            psi_t_rated_elec_W_per_N=spec.p_elec_rated_W / spec.tether_max_tension_N,
        )
    return best_res


def build_reference_specs() -> dict[str, KiteSystemSpec]:
    """Construct grounded Stage 2 hardware specifications from literature/hardware_benchmarks.json."""
    return {
        "tu_delft_v3": KiteSystemSpec(
            key="tu_delft_v3",
            name="TU Delft / Kitepower V3 (20 kW)",
            lifter_class="I",
            wing_area_m2=19.75,
            airborne_mass_kg=22.8,
            tether_max_tension_N=5000.0,
            gust_margin=0.90,
            tether_diameter_m=0.004,
            tether_length_min_m=240.0,
            tether_length_max_m=340.0,
            cd_tether=1.10,
            cl_out_max=0.71,
            cl_out_min=0.50,
            cd_out_fixed=0.14,
            cl_in=0.39,
            cd_in_kite=0.07,
            retraction_mode="depower",
            beta_out_min_deg=25.0,
            beta_out_max_deg=55.0,
            beta_in_deg=55.0,
            azimuth_rep_deg=11.5,
            v_drum_max_ms=8.0,
            a_drum_max_ms2=2.0,
            t_maneuver_s=6.5,
            p_gen_mech_max_W=20000.0,
            p_elec_rated_W=18000.0,
        ),
        "kitepower_falcon": KiteSystemSpec(
            key="kitepower_falcon",
            name="Kitepower Falcon (100 kW)",
            lifter_class="I",
            wing_area_m2=54.5,          # Projected area midpoint of 47-62 m^2 (60-80 m^2 flat)
            airborne_mass_kg=65.0,      # 23 kg KCU V9 (27.6 kg instrumented) + ~42 kg kite
            tether_max_tension_N=38150.0,  # 34.335 kN op = 0.90 * 38.15 kN (3.5 t brochure)
            gust_margin=0.90,
            tether_diameter_m=0.010,    # Cayon et al. (2025) measured V9 60 m^2 SK78 10 mm tether
            tether_length_min_m=200.0,
            tether_length_max_m=450.0,
            cd_tether=1.10,
            cl_out_max=0.95,
            cl_out_min=0.45,
            cd_out_fixed=0.15,
            cl_in=0.30,
            cd_in_kite=0.07,
            retraction_mode="depower",
            beta_out_min_deg=25.0,
            beta_out_max_deg=55.0,
            beta_in_deg=60.0,
            azimuth_rep_deg=12.0,
            v_drum_max_ms=12.0,
            a_drum_max_ms2=3.0,
            t_maneuver_s=6.0,
            p_gen_mech_max_W=250000.0,
            p_elec_rated_W=100000.0,
            z_ref_m=10.0,               # Falcon datasheet specifies ground-level wind (0-25 m/s airborne)
            alpha_shear=0.143,          # Standard onshore 1/7 shear profile
        ),
        "skysails_pn14": KiteSystemSpec(
            key="skysails_pn14",
            name="SkySails SKS PN-14 Venyo (200 kW)",
            lifter_class="I",
            wing_area_m2=135.0,         # Effective projected ~75% of 180 m^2 flat ram-air
            airborne_mass_kg=95.0,      # Inferred 180 m^2 ram-air + pod
            tether_max_tension_N=66667.0,  # 60 kN op (inferred from 14 mm HMPE / Soukka 60 kN pod)
            gust_margin=0.90,
            tether_diameter_m=0.014,
            tether_length_min_m=300.0,
            tether_length_max_m=750.0,
            cd_tether=1.10,
            cl_out_max=0.90,
            cl_out_min=0.45,
            cd_out_fixed=0.15,
            cl_in=0.25,
            cd_in_kite=0.06,
            retraction_mode="depower",
            beta_out_min_deg=22.0,
            beta_out_max_deg=55.0,
            beta_in_deg=65.0,
            azimuth_rep_deg=12.0,
            v_drum_max_ms=15.0,
            a_drum_max_ms2=3.0,
            t_maneuver_s=8.0,
            p_gen_mech_max_W=400000.0,
            p_elec_rated_W=200000.0,
        ),
        "ampyx_ap3": KiteSystemSpec(
            key="ampyx_ap3",
            name="Ampyx / Mozaero AP-3 (150 kW)",
            lifter_class="II",
            wing_area_m2=12.0,
            airborne_mass_kg=437.0,     # Joshi et al. (2024) Sect. 3.1 Eq. 20 (prototype 475 kg)
            tether_max_tension_N=42000.0,
            gust_margin=0.90,           # 37.8 kN allowable operational tension
            tether_diameter_m=0.00874,  # Derived from Ft,max=42 kN and sigma_t=0.7 GPa
            tether_length_min_m=300.0,
            tether_length_max_m=750.0,
            cd_tether=1.20,
            cl_out_max=2.0,
            cl_out_min=0.65,
            cd_out_fixed=None,          # Parabolic polar from Joshi et al. (2024) Table 4
            cd_min=0.056,
            cl_at_cd_min=0.65,
            aspect_ratio=12.0,
            oswald_e=0.60,
            cl_in=0.35,
            cd_in_kite=0.060,
            retraction_mode="glide",
            beta_out_min_deg=22.0,
            beta_out_max_deg=60.0,
            beta_in_deg=40.0,
            azimuth_rep_deg=12.0,
            v_drum_max_ms=20.0,
            a_drum_max_ms2=5.0,
            t_maneuver_s=4.0,
            p_gen_mech_max_W=375000.0,
            p_elec_rated_W=150000.0,
            z_ref_m=100.0,
            alpha_shear=0.143,          # Joshi et al. (2024) Table 4 onshore shear
        ),
        "freiburg_mawes_ap2pair": KiteSystemSpec(
            key="freiburg_mawes_ap2pair",
            name="Freiburg 2-Kite Rotary MAWES (AP-2 Pair)",
            lifter_class="III",
            wing_area_m2=6.0,           # 2 x 3.0 m^2 AP-2 wings (Leuthold et al. ECC 2018)
            airborne_mass_kg=73.6,
            tether_max_tension_N=15000.0,
            gust_margin=0.90,
            tether_diameter_m=0.0052,
            tether_length_min_m=300.0,
            tether_length_max_m=600.0,
            cd_tether=1.20,
            cl_out_max=1.50,
            cl_out_min=0.50,
            cd_out_fixed=None,
            cd_min=0.056,
            cl_at_cd_min=0.55,
            aspect_ratio=10.0,
            oswald_e=0.65,
            cl_in=0.35,
            cd_in_kite=0.060,
            retraction_mode="glide",
            beta_out_min_deg=20.0,
            beta_out_max_deg=60.0,
            beta_in_deg=45.0,
            azimuth_rep_deg=5.0,        # Symmetric orbiting pair around main tether axis
            v_drum_max_ms=18.0,
            a_drum_max_ms2=5.0,
            t_maneuver_s=4.0,
            p_gen_mech_max_W=150000.0,
            p_elec_rated_W=100000.0,
            is_rotary_multi=True,
            n_wings=2,
            secondary_tether_length_m=30.0,
            secondary_tether_diameter_m=0.0037,
        ),
        "alphanemo_carousel_30kn": KiteSystemSpec(
            key="alphanemo_carousel_30kn",
            name="Class III Scaled Rotary Carousel (35 kN Parity)",
            lifter_class="III",
            wing_area_m2=14.0,          # Scaled dual/tri-wing rigid-or-hybrid carousel matching ~35 kN
            airborne_mass_kg=160.0,
            tether_max_tension_N=38889.0,  # 35.0 kN allowable op tension (matched to Falcon/AP-3 class)
            gust_margin=0.90,
            tether_diameter_m=0.0085,
            tether_length_min_m=250.0,
            tether_length_max_m=550.0,
            cd_tether=1.15,
            cl_out_max=1.40,
            cl_out_min=0.45,
            cd_out_fixed=None,
            cd_min=0.065,
            cl_at_cd_min=0.55,
            aspect_ratio=10.0,
            oswald_e=0.65,
            cl_in=0.35,
            cd_in_kite=0.070,
            retraction_mode="glide",
            beta_out_min_deg=22.0,
            beta_out_max_deg=65.0,
            beta_in_deg=45.0,
            azimuth_rep_deg=5.0,
            v_drum_max_ms=18.0,
            a_drum_max_ms2=5.0,
            t_maneuver_s=5.0,
            p_gen_mech_max_W=350000.0,
            p_elec_rated_W=160000.0,
            is_rotary_multi=True,
            n_wings=3,
            secondary_tether_length_m=35.0,
            secondary_tether_diameter_m=0.0050,
        ),
    }


def tension_matched_yoyo_envelope(
    t_op_N: float,
    wind_ms: float,
    lifter_class: str = "I",
    v_design_cap_ms: float = 9.0,
) -> PumpingCycleResult:
    """Construct a geometrically similar, tension-matched Mode A yo-yo system sized to hit
    T_op at v_design_cap_ms, then evaluate optimal cycle performance at wind_ms (local wind
    at kite altitude).

    Geometric similarity keeps tether length proportional to wingspan (L_mean / b ~ const),
    preserving scale-invariant lumped tether drag across T_op in [100 N, 200 kN] (because
    both tether diameter d and wingspan b scale as sqrt(T_op)).
    """
    t_max = t_op_N / 0.90
    d_t = tether_diameter_for_tension(t_max, material=HMPE_SK78)
    scale_frac = max(0.0, min(1.0, (math.log10(max(t_op_N, 100.0)) - 2.0) / 3.301))

    if lifter_class == "I":
        # Soft-wing LEI / ram-air representative (E_kite ~ 6.1, E_eff ~ 5.0)
        cl_max, cd_k, e_target = 0.92, 0.15, 5.0
        v_wr_des = v_design_cap_ms * math.cos(math.radians(30.0)) * (2.0 / 3.0)
        s_wing = t_op_N / (0.5 * AIR_DENSITY * cl_max * (e_target ** 2) * (v_wr_des ** 2))
        # Geometric similarity: L_mean ~ 45 * sqrt(S) (~325 m at 54 m^2, ~23 m at 0.25 m^2)
        l_mean = max(25.0, min(650.0, 45.0 * math.sqrt(s_wing)))
        l_min, l_max = 0.62 * l_mean, 1.38 * l_mean
        m_air = 0.65 * s_wing + 0.0005 * t_op_N
        spec = KiteSystemSpec(
            key=f"generic_classI_{t_op_N:.0f}N",
            name=f"Class I Soft-Wing ({t_op_N/1e3:.2f} kN)",
            lifter_class="I",
            wing_area_m2=s_wing,
            airborne_mass_kg=m_air,
            tether_max_tension_N=t_max,
            gust_margin=0.90,
            tether_diameter_m=d_t,
            tether_length_min_m=l_min,
            tether_length_max_m=l_max,
            cd_tether=1.10,
            cl_out_max=cl_max,
            cl_out_min=0.40,
            cd_out_fixed=cd_k,
            cl_in=0.30,
            cd_in_kite=0.07,
            retraction_mode="depower",
            beta_out_min_deg=25.0,
            beta_out_max_deg=55.0,
            beta_in_deg=60.0,
            azimuth_rep_deg=12.0,
            v_drum_max_ms=10.0 + 6.0 * scale_frac,
            a_drum_max_ms2=4.0,
            t_maneuver_s=2.0 + 4.5 * scale_frac,
            p_gen_mech_max_W=t_op_N * 12.0,
            p_elec_rated_W=t_op_N * 6.0,
        )
    elif lifter_class == "II":
        # Rigid-wing representative (AP-3 polar, AR=12, geometric L_mean/b = 43.8)
        cl_max, e_target = 1.9, 9.0
        v_wr_des = v_design_cap_ms * math.cos(math.radians(28.0)) * (2.0 / 3.0)
        s_wing = t_op_N / (0.5 * AIR_DENSITY * cl_max * (e_target ** 2) * (v_wr_des ** 2))
        b_span = math.sqrt(12.0 * s_wing)
        l_mean = max(25.0, min(750.0, 43.8 * b_span))
        l_min, l_max = 0.57 * l_mean, 1.43 * l_mean
        # Wing mass scaling calibrated to AP-2 (36.8 kg @ 3 m^2) -> AP-3 (437 kg @ 12 m^2)
        m_air = 7.5 * (s_wing ** 1.45) + 0.002 * t_op_N
        spec = KiteSystemSpec(
            key=f"generic_classII_{t_op_N:.0f}N",
            name=f"Class II Rigid-Wing ({t_op_N/1e3:.2f} kN)",
            lifter_class="II",
            wing_area_m2=s_wing,
            airborne_mass_kg=m_air,
            tether_max_tension_N=t_max,
            gust_margin=0.90,
            tether_diameter_m=d_t,
            tether_length_min_m=l_min,
            tether_length_max_m=l_max,
            cd_tether=1.20,
            cl_out_max=2.0,
            cl_out_min=0.65,
            cd_out_fixed=None,
            cd_min=0.056,
            cl_at_cd_min=0.65,
            aspect_ratio=12.0,
            oswald_e=0.60,
            cl_in=0.35,
            cd_in_kite=0.060,
            retraction_mode="glide",
            beta_out_min_deg=22.0,
            beta_out_max_deg=60.0,
            beta_in_deg=40.0,
            azimuth_rep_deg=12.0,
            v_drum_max_ms=12.0 + 8.0 * scale_frac,
            a_drum_max_ms2=5.0,
            t_maneuver_s=1.5 + 3.0 * scale_frac,
            p_gen_mech_max_W=t_op_N * 14.0,
            p_elec_rated_W=t_op_N * 8.0,
        )
    elif lifter_class == "III":
        # Class III rotating-pair / carousel (stationary main tether, zero main-tether sweep drag)
        cl_max, e_target = 1.45, 11.5
        v_wr_des = v_design_cap_ms * math.cos(math.radians(30.0)) * (2.0 / 3.0)
        s_wing = t_op_N / (0.5 * AIR_DENSITY * cl_max * (e_target ** 2) * (v_wr_des ** 2))
        b_each = math.sqrt(10.5 * (s_wing / 3.0))
        l_mean = max(25.0, min(650.0, 55.0 * b_each))
        l_min, l_max = 0.62 * l_mean, 1.38 * l_mean
        m_air = 5.0 * (s_wing ** 1.35) + 0.0012 * t_op_N
        l_sec = max(4.0, 0.08 * l_mean)
        spec = KiteSystemSpec(
            key=f"generic_classIII_{t_op_N:.0f}N",
            name=f"Class III Rotary Pair ({t_op_N/1e3:.2f} kN)",
            lifter_class="III",
            wing_area_m2=s_wing,
            airborne_mass_kg=m_air,
            tether_max_tension_N=t_max,
            gust_margin=0.90,
            tether_diameter_m=d_t,
            tether_length_min_m=l_min,
            tether_length_max_m=l_max,
            cd_tether=1.15,
            cl_out_max=1.50,
            cl_out_min=0.45,
            cd_out_fixed=None,
            cd_min=0.062,
            cl_at_cd_min=0.55,
            aspect_ratio=10.5,
            oswald_e=0.65,
            cl_in=0.35,
            cd_in_kite=0.068,
            retraction_mode="glide",
            beta_out_min_deg=22.0,
            beta_out_max_deg=65.0,
            beta_in_deg=45.0,
            azimuth_rep_deg=5.0,
            v_drum_max_ms=12.0 + 6.0 * scale_frac,
            a_drum_max_ms2=5.0,
            t_maneuver_s=1.5 + 3.5 * scale_frac,
            p_gen_mech_max_W=t_op_N * 14.0,
            p_elec_rated_W=t_op_N * 8.0,
            is_rotary_multi=True,
            n_wings=3,
            secondary_tether_length_m=l_sec,
            secondary_tether_diameter_m=d_t / math.sqrt(3.0),
        )
    else:
        raise ValueError(f"Unsupported lifter_class: {lifter_class}")

    return optimize_pumping_cycle(spec, wind_ms, include_gravity=True)
