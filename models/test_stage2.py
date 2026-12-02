"""Unit and physics-conservation tests for Stage 2 AWES models."""

from __future__ import annotations

import math
import numpy as np
import pytest

from models.tether_and_wind import (
    HMPE_SK78,
    drivetrain_efficiency_mode_b,
    drivetrain_efficiency_yoyo,
    integrate_aep_mwh,
    rayleigh_pdf,
    tether_diameter_for_tension,
    wind_speed_power_law,
)
from models.yoyo_pumping import (
    KiteSystemSpec,
    build_reference_specs,
    crosswind_tension_N,
    loyd_ideal_power_W,
    optimize_pumping_cycle,
    simulate_pumping_cycle,
    tension_matched_yoyo_envelope,
)
from models.lifter_parity import (
    compare_lifter_parity,
    sweep_lifter_elevation_tradeoff,
)


def test_drivetrain_efficiency_matches_joshi2024() -> None:
    # Joshi et al. (2024) Eq. (34): 0.95^5 for yo-yo with storage buffer, 0.95^3 for continuous shaft
    assert math.isclose(drivetrain_efficiency_yoyo(1.0), 0.95 ** 5, rel_tol=1e-4)
    assert math.isclose(drivetrain_efficiency_mode_b(1.0), 0.95 ** 3, rel_tol=1e-4)
    assert drivetrain_efficiency_mode_b(0.8) > drivetrain_efficiency_yoyo(0.8)


def test_tether_diameter_matches_ampyx_ap3() -> None:
    # Joshi et al. (2024) Table 4: Ft,max = 42 kN, sigma_t = 7e8 N/m^2 -> d = 8.74 mm
    d = tether_diameter_for_tension(42000.0, material=HMPE_SK78)
    assert math.isclose(d, 0.00874, rel_tol=2e-3)


def test_rayleigh_pdf_integrates_to_unity() -> None:
    v = np.linspace(0.0, 50.0, 5001)
    for v_mean in (6.0, 8.0, 10.0):
        pdf = rayleigh_pdf(v, v_mean)
        assert math.isclose(float(np.trapezoid(pdf, v)), 1.0, rel_tol=1e-4)
        assert math.isclose(float(np.trapezoid(v * pdf, v)), v_mean, rel_tol=1e-3)
    # Constant 1 MW turbine produces 8760 MWh/yr
    aep = integrate_aep_mwh(v, np.full_like(v, 1e6), v_mean_ms=8.0)
    assert math.isclose(aep, 8760.0, rel_tol=1e-3)


def test_loyd_ideal_limit_recovered_exactly() -> None:
    """In high-E, massless, zero-tether-drag limit, P_mech_out at f=1/3 equals Loyd (1980)."""
    spec = KiteSystemSpec(
        key="ideal_loyd",
        name="Ideal High-E Kite",
        lifter_class="II",
        wing_area_m2=10.0,
        airborne_mass_kg=0.0,
        tether_max_tension_N=1e8,
        gust_margin=1.0,
        tether_diameter_m=0.0,
        tether_length_min_m=200.0,
        tether_length_max_m=400.0,
        cl_out_max=1.5,
        cl_out_min=1.5,
        cd_out_fixed=0.05,  # E = 30 -> (1 + E^-2)^1.5 = 1.00167
        azimuth_rep_deg=0.0,
    )
    v_w = 10.0
    beta_deg = 30.0
    v_out = (1.0 / 3.0) * v_w * math.cos(math.radians(beta_deg))
    res = simulate_pumping_cycle(
        spec, v_w, v_out_ms=v_out, v_in_ms=10.0, beta_out_deg=beta_deg,
        cl_out=1.5, include_gravity=False,
    )
    p_loyd = loyd_ideal_power_W(10.0, 1.5, 0.05, v_w, beta_deg=beta_deg)
    # Exact ratio is (1 + 1/E^2)^(3/2) = (1 + 1/900)^1.5 = 1.00167
    assert math.isclose(res.p_mech_out_W, p_loyd * ((1.0 + (1.0 / 30.0) ** 2) ** 1.5), rel_tol=1e-6)


def test_zero_reel_out_nine_quarters_tension_identity() -> None:
    """At fixed elevation, f=0 crosswind tension is exactly (9/4) times f=1/3 tension (massless)."""
    spec = build_reference_specs()["alphanemo_carousel_30kn"]
    v_w = 10.0
    beta_deg = 30.0
    v_eff = v_w * math.cos(math.radians(beta_deg)) * math.cos(math.radians(spec.azimuth_rep_deg))
    t_stat, _, _ = crosswind_tension_N(spec, v_w, 0.0, beta_deg, spec.cl_out_max, include_gravity=False)
    t_yoyo, _, _ = crosswind_tension_N(spec, v_w, v_eff / 3.0, beta_deg, spec.cl_out_max, include_gravity=False)
    assert math.isclose(t_stat / t_yoyo, 2.25, rel_tol=1e-9)


def test_elevation_optimum_vertical_lift_is_35_26_deg_massless() -> None:
    """Uncapped massless crosswind lifter maximises F_vert = T sin(theta) ~ cos^2(theta) sin(theta) at 35.26 deg."""
    base = build_reference_specs()["alphanemo_carousel_30kn"]
    uncapped = KiteSystemSpec(**{**base.__dict__, "tether_max_tension_N": 1e9, "alpha_shear": 0.0})
    thetas = np.linspace(20.0, 75.0, 551)  # 0.1 deg resolution
    pts = sweep_lifter_elevation_tradeoff(uncapped, wind_input_ms=10.0, theta_grid_deg=thetas, include_gravity=False)
    best = max(pts, key=lambda p: p.f_vert_N)
    expected_deg = math.degrees(math.atan(1.0 / math.sqrt(2.0)))  # 35.2644 deg
    assert abs(best.theta_lift_deg - expected_deg) <= 0.15


def test_reference_benchmarks_respect_constraints_and_published_bands() -> None:
    specs = build_reference_specs()

    # 1. TU Delft V3 at 7 m/s: van der Vlugt (2013/2014) reported 4.0-5.7 kW mech avg, ~3.14 kN traction
    v3 = optimize_pumping_cycle(specs["tu_delft_v3"], 7.0, objective="mech")
    assert v3.feasible
    assert 2000.0 <= v3.t_out_N <= 4505.0
    assert 3500.0 <= v3.p_mech_avg_W <= 8500.0

    # 2. Kitepower Falcon at 10 m/s: hits ~34.3 kN op cap, ~60-100 kW elec
    falcon = optimize_pumping_cycle(specs["kitepower_falcon"], 10.0, objective="elec")
    assert falcon.feasible
    assert falcon.t_out_N <= specs["kitepower_falcon"].t_op_allow_N * 1.005
    assert 50000.0 <= falcon.p_elec_avg_W <= 100500.0

    # 3. Ampyx / Mozaero AP-3 across 5, 10, 15 m/s (Joshi et al. 2024: cut-in ~6, cap ~10, rated 150 kW @ 15 m/s)
    ap3_spec = specs["ampyx_ap3"]
    ap3_low = optimize_pumping_cycle(ap3_spec, 5.0)
    ap3_mid = optimize_pumping_cycle(ap3_spec, 10.0)
    ap3_rated = optimize_pumping_cycle(ap3_spec, 15.0)
    assert ap3_mid.p_elec_avg_W > ap3_low.p_elec_avg_W
    assert ap3_rated.p_elec_avg_W >= ap3_mid.p_elec_avg_W
    assert ap3_rated.p_elec_avg_W <= 150500.0
    assert ap3_rated.t_out_N <= ap3_spec.t_op_allow_N * 1.005
    # Rated AP-3 should be within 15% of 150 kW at 15 m/s
    assert ap3_rated.p_elec_avg_W >= 125000.0


def test_tension_matched_envelope_spans_full_range() -> None:
    for cls in ("I", "II", "III"):
        for t_op in (100.0, 3000.0, 35000.0, 200000.0):
            res = tension_matched_yoyo_envelope(t_op, wind_ms=10.0, lifter_class=cls)
            assert res.feasible
            assert res.t_out_N <= t_op * 1.005
            # Fundamental kinematic bound: cycle-average electrical psi_T cannot exceed v_w
            assert 0.5 < res.psi_t_elec_W_per_N < 10.0


def test_lifter_parity_tight_line_gain_positive() -> None:
    """Lower elevation angle provides a tighter lifting line and higher TRPT torque capacity than 70 deg."""
    specs = build_reference_specs()
    for key in ("kitepower_falcon", "ampyx_ap3", "alphanemo_carousel_30kn"):
        s8 = compare_lifter_parity(specs[key], wind_input_ms=8.0)
        s10 = compare_lifter_parity(specs[key], wind_input_ms=10.0)
        assert s8.tight_line_gain_vs_70deg > 1.2
        assert s8.max_fvert_N > s8.fvert_at_70deg_N
        # Uncapped massless optimum is 35.26 deg; tension-capped lifters climb up to the cap-desaturation corner (< 70 deg)
        assert 35.0 <= s8.theta_max_fvert_deg <= 68.0
        # Higher wind pushes the tension-cap corner to equal or steeper elevation
        assert s10.theta_max_fvert_deg >= s8.theta_max_fvert_deg


def test_benchmark_power_curves_smooth_through_regime_ii() -> None:
    """Cycle-average electrical power should not dip anomalously when entering the generator power cap."""
    specs = build_reference_specs()
    pn14 = specs["skysails_pn14"]
    p12 = optimize_pumping_cycle(pn14, 12.0).p_elec_avg_W
    p13 = optimize_pumping_cycle(pn14, 13.0).p_elec_avg_W
    p14 = optimize_pumping_cycle(pn14, 14.0).p_elec_avg_W
    assert p13 >= p12 * 0.99
    assert p14 >= p13 * 0.98
