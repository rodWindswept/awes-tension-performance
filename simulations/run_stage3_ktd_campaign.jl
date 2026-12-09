#!/usr/bin/env julia
# Stage 3 KTD.jl Upstream Calibration, Scaling & Coupled-Elevation ODE Campaign
# Repository: awes-tension-performance (Stage 3 kite-turbine verification)
# Physics engine: KiteTurbineDynamics.jl (invoked via DISPLAY=:77 scripts/ktd-julia)
# Campaign v4 (WP3): uniform ActiveWinchBackline architecture from 5 kW to 200 kN
# (pass --passive to reproduce the legacy PassiveBungeeBackline baseline).
#
# Outputs (flushed row-by-row to awes-tension-performance/data/):
#   1. stage3_ktd_ode_designs.csv          — Suite A (5 kW anchor) + Suite B (324 N .. 200 kN ladder & matched hardware)
#   2. stage3_ktd_elevation_sweep.csv      — Suite C (coupled theta_lift vs shaft-elevation ODE trade-off)
#   3. stage3_ktd_multirotor_diagnostic.csv — Suite D (n_rot=1,2,3 KTD.jl coaxial stack diagnostic)
#
# Usage:
#   cd /home/rod/Documents/GitHub/KiteTurbineDynamics.jl
#   DISPLAY=:77 scripts/ktd-julia /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage3_ktd_campaign.jl [--only all|designs|elevation|multirotor] [--active|--passive] [--dry-run]

using KiteTurbineDynamics, Printf, LinearAlgebra, Dates

const KTD_ROOT = "/home/rod/Documents/GitHub/KiteTurbineDynamics.jl"
const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")

include(joinpath(KTD_ROOT, "scripts", "ode_gate_v13.jl"))

const HMPE_UTS_BRAIDED_PA = 1.4e9        # Dyneema SK78 braided UTS (Bosman 2013/2014; Joshi 2024)
const HMPE_ALLOWABLE_PA = 7.0e8          # Design allowable stress (FoS=2 on braided UTS)
const ETA_DT_MODE_B_RATED = 0.95^3       # 0.857375 continuous shaft-to-grid drivetrain efficiency
const KTD_GIT_REV = strip(read(`git -C $KTD_ROOT rev-parse --short HEAD`, String))
const KTD_GIT_FULL = strip(read(`git -C $KTD_ROOT rev-parse HEAD`, String))

function safe_cp_bem(n_lines::Int, tsr::Float64)
    if isdefined(KiteTurbineDynamics, :BEM) && isdefined(KiteTurbineDynamics.BEM, :cp_bem)
        return KiteTurbineDynamics.BEM.cp_bem(n_lines, tsr)
    elseif isdefined(KiteTurbineDynamics, :cp_bem)
        return KiteTurbineDynamics.cp_bem(n_lines, tsr)
    else
        return cp_at_tsr(tsr)
    end
end

"""Size HMPE SK78 tether diameter (m) per line for target physical FoS on peak line tension."""
function size_tether_diameter(T_total_peak_N::Float64, n_lines::Int; fos_target::Float64=3.5, d_min_m::Float64=0.003)
    T_line = T_total_peak_N / max(n_lines, 1)
    A_req = (fos_target * T_line) / HMPE_UTS_BRAIDED_PA
    d_raw = 2.0 * sqrt(max(A_req, 0.0) / π)
    # Round up to nearest 0.5 mm
    d_rounded = ceil(d_raw * 2000.0) / 2000.0
    return max(d_rounded, d_min_m)
end

"""Upgrade KTD.jl BeamSizing against actual external lifter tension T_lift_N and elevation angle."""
function upgrade_beam_sizing_for_tension(
    base_sizing,
    dec,
    T_lift_N::Float64,
    T_hub_est_N::Float64,
    cfg;
    scale_mult::Float64=1.0,
    fos_design::Float64=3.25,
)
    radii = dec.radii
    zs = dec.zs
    n_rings = length(radii)
    n_lines = dec.design.n_lines
    L_seg = diff(zs)
    den = 2.0 * sin(π / n_lines)
    t_over_D = base_sizing.t_over_D
    ends = KiteTurbineDynamics.FixedFixedEnds()
    helix_f = base_sizing.helix_factor

    Do_new = copy(base_sizing.Do_per_ring)
    N_new = copy(base_sizing.N_comp_per_ring)
    T_new = copy(base_sizing.T_line_per_ring)
    fos_new = copy(base_sizing.fos_per_ring)

    T_line_ext = (T_lift_N + T_hub_est_N) / max(n_lines, 1)

    for i in 1:n_rings
        L_poly = 2.0 * radii[i] * sin(π / n_lines)
        # Kink radial component from adjacent bays (conservative envelope)
        kink_below = i > 1 ? (radii[i] - radii[i - 1]) / sqrt(L_seg[i - 1]^2 + (radii[i] - radii[i - 1])^2) : 0.0
        kink_above = i < n_rings ? (radii[i] - radii[i + 1]) / sqrt(L_seg[i]^2 + (radii[i] - radii[i + 1])^2) : 0.0
        # Hub ring also sees bridle cone convergence inward toward sky anchor (~0.25-0.35 radial projection)
        kink_top = i == n_rings ? 0.35 : 0.0
        radial_frac = max(0.0, kink_below + kink_above + kink_top) + helix_f
        F_v = 1.25 * T_line_ext * radial_frac
        N_comp = max(base_sizing.N_comp_per_ring[i], F_v / den)
        Do_req = KiteTurbineDynamics.solve_ring_Do(
            N_comp, L_poly, t_over_D;
            min_wall_m=cfg.min_wall_m, fos_req=fos_design, ends=ends,
        )
        Do_new[i] = max(base_sizing.Do_per_ring[i], Do_req, 0.010) * scale_mult
        N_new[i] = N_comp
        T_new[i] = max(base_sizing.T_line_per_ring[i], T_line_ext)
    end

    # Apply structural spine floor to non-compression rings
    spine = maximum(Do_new)
    for i in 1:n_rings
        Do_new[i] = max(Do_new[i], 0.45 * spine, base_sizing.Do_per_ring[i] * scale_mult)
        L_poly = 2.0 * radii[i] * sin(π / n_lines)
        t_eff = KiteTurbineDynamics.tube_wall_thickness(Do_new[i], t_over_D; min_wall_m=cfg.min_wall_m) / Do_new[i]
        P_crit = KiteTurbineDynamics.strut_properties(KiteTurbineDynamics.CircularTube(Do_new[i], t_eff), L_poly, ends).P_crit
        fos_new[i] = N_new[i] > 0.0 ? P_crit / N_new[i] : Inf
    end

    return KiteTurbineDynamics.BeamSizing(
        Do_new, t_over_D, N_new, T_new, fos_new,
        base_sizing.fos_req, base_sizing.helix_factor, base_sizing.omega_eq,
    )
end

"""
    compute_stack_ode_thrust(u, sys, pc, wf, t) -> Float64

Sum axial aerodynamic thrust across the main (hub) rotor and all stacked
expansion rotors directly from the live ODE state `u`, using each ring's own
3D position, local wind `wf(ring_pos, t)`, wake factor, and ring angular
velocity `omega[ring_ri]`. Mirrors `src/ring_forces.jl` lines 201–301 exactly
under both uniform wind and altitude wind shear.
"""
function compute_stack_ode_thrust(u, sys, pc, wf, t::Float64)
    N = sys.n_total
    Nr = sys.n_ring
    omega = @view u[(6N + Nr + 1):(6N + 2Nr)]
    hub_gid = sys.rotor.node_id
    hub_pos = @view u[(3 * (hub_gid - 1) + 1):(3 * hub_gid)]
    hub_ri = (sys.nodes[hub_gid]::RingNode).ring_idx
    elev_angle = atan(hub_pos[3], sqrt(hub_pos[1]^2 + hub_pos[2]^2))

    T_total = 0.0
    v_hub_mag = norm(wf(hub_pos, t)) * sys.rotor.wind_factor
    if v_hub_mag > 0.1
        lambda_t = abs(omega[hub_ri]) * sys.rotor.radius / v_hub_mag
        T_total +=
            0.5 *
            pc.rho *
            v_hub_mag^2 *
            KiteTurbineDynamics.main_rotor_swept_area(sys) *
            ct_at_tsr(lambda_t) *
            cos(elev_angle)^2.0
    end
    for er in sys.expansion_rotors
        er.ring_idx == hub_ri && continue
        ring_gid = sys.ring_ids[er.ring_idx]
        ring_pos = @view u[(3 * (ring_gid - 1) + 1):(3 * ring_gid)]
        ring_ri = (sys.nodes[ring_gid]::RingNode).ring_idx
        isfinite(omega[ring_ri]) || continue
        r_nom = (sys.nodes[ring_gid]::RingNode).radius
        v_ring_mag = norm(wf(ring_pos, t)) * er.wind_factor
        v_ring_mag > 0.1 || continue
        F_axial, _ = KiteTurbineDynamics.disc_rotor_forces(
            er, pc, pc.rho, v_ring_mag, omega[ring_ri], r_nom, elev_angle
        )
        T_total += F_axial
    end
    return T_total
end

"""Compute minimum exact TRPT over-twist torque capacity across all bays from live ODE state."""
function compute_trpt_torque_capacity(u, sys, dec, T_lift_N::Float64, theta_lift_deg::Float64, elev_ode_deg::Float64, T_hub_ode_N::Float64)
    n_rings = length(sys.ring_ids)
    # Axial force along TRPT shaft from lifter + hub thrust (free-body axial projection)
    # Note: lifter pulls at theta_lift_deg while shaft sits at elev_ode_deg
    F_ax_shaft = max(T_lift_N * cosd(theta_lift_deg - elev_ode_deg) + T_hub_ode_N, 1.0)
    tau_cap_min = Inf
    crit_bay = 1
    for s in 1:(n_rings - 1)
        gid_a = sys.ring_ids[s]
        gid_b = sys.ring_ids[s + 1]
        r_a = (sys.nodes[gid_a]::RingNode).radius
        r_b = (sys.nodes[gid_b]::RingNode).radius
        dz_des = dec.zs[s + 1] - dec.zs[s]
        l_t = sqrt(dz_des^2 + (r_b - r_a)^2)
        lim = KiteTurbineDynamics.trpt_twist_limit(r_a, r_b, l_t)
        tau_cap = KiteTurbineDynamics.trpt_torque_capacity_axial(lim, F_ax_shaft)
        if tau_cap < tau_cap_min
            tau_cap_min = tau_cap
            crit_bay = s
        end
    end
    return (tau_cap_min=tau_cap_min, crit_bay=crit_bay, F_ax_shaft=F_ax_shaft)
end

"""Design back-line rest length matching src/ring_forces.jl (single authority)."""
function backline_L0_design(sys, p)
    hub_gid = sys.rotor.node_id
    hub_ri = (sys.nodes[hub_gid]::RingNode).ring_idx
    r_top = isempty(sys.expansion_rotors) ? (sys.nodes[hub_gid]::RingNode).radius : sys.effective_radii[hub_ri]
    bo = KiteTurbineDynamics.bridle_bearing_offset(r_top)
    L_axis = p.tether_length + bo + KiteTurbineDynamics.CYAN_L0_DESIGN
    back_ax = p.tether_length * cos(p.elevation_angle) + KiteTurbineDynamics.scaled_back_anchor_fwd_x(p)
    return hypot(L_axis * cos(p.elevation_angle) - back_ax, L_axis * sin(p.elevation_angle))
end

"""
    fixed_tension_thrust_budget_N(T_lift_N, theta_lift_deg, elev_deg;
                                  lam_op=5.4, ct_sizing_tsr=4.1) -> Float64

Compute a rotor-count-independent axial thrust budget (N, at KTD's canonical
sizing TSR `ct_sizing_tsr = 4.1`) directly from the fixed line-tension force
equilibrium `(T_lift_N, theta_lift_deg, elev_deg)`.

Physical derivation (cross-checked against KTD `lift_chain_design` in
`KiteTurbineDynamics.jl/src/initialization.jl`):
- Along the shaft unit vector `s_hat = [cos(elev), 0, sin(elev)]`, the lift
  line exerts axial tension `T_lift_ax = T_lift_N * cos(theta_lift - elev)`.
  In the 2x2 taut sky-anchor balance (`_sky_anchor_taut_split`), the backline
  carries the shaft-normal component `T_lift_N * sin(theta_lift - elev)` and
  adds its own up-shaft projection so `T_cyan_ax ≈ 1.02–1.05 * T_lift_N`.
- Setting total operating-point (`lam_op = 5.4`) rotor stack axial thrust equal
  to `T_lift_ax = T_lift_N * cosd(theta_lift_deg - elev_deg)` enforces 1:1
  axial load parity with the lifter's shaft-axial pull and keeps total ground
  tether load (`T_cyan_ax + T_thrust_op`) bounded near `1.85–1.95 * T_lift_N`
  regardless of rotor count `N`.
- Because `design_from_vector_v10(..., thrust_budget_N=...)` sizes each rotor
  annulus at KTD's sizing TSR (`CT_TSR = 4.1`), scaling by
  `ct_at_tsr(4.1) / ct_at_tsr(lam_op)` maps the operating-point thrust budget
  exactly to the sizing-point `thrust_budget_N` input.
- Strictly independent of rotor count `N`, `n_lines`, `power_split`, `KW`, and
  genome radii.
"""
function fixed_tension_thrust_budget_N(
    T_lift_N::Float64,
    theta_lift_deg::Float64,
    elev_deg::Float64;
    lam_op::Float64=5.4,
    ct_sizing_tsr::Float64=4.1,
)
    T_lift_ax = T_lift_N * max(cosd(theta_lift_deg - elev_deg), 0.0)
    return T_lift_ax * (ct_at_tsr(ct_sizing_tsr) / max(ct_at_tsr(lam_op), 1e-6))
end

"""
    compute_stack_k_mppt(dec, p, n_lines_int, v_wind, elev_deg;
                         lam_target=5.4, v_tip_cap=82.0) -> NamedTuple

Size the generator quadratic MPPT constant `k_auto` across ALL rotors in `dec.rotors`
while capping shaft speed so the largest rotor tip radius across the entire stack
obeys `omega * R_tip_max <= v_tip_cap`.

Matches KTD ODE rotor conventions:
- Main (hub) rotor (`ring_idx == dec.n_rings`): tip-radius TSR `omega * R_main / v_i`
  (`src/ring_forces.jl`).
- Stacked rotors (`ring_idx != dec.n_rings`): un-banked mean-radius TSR
  `omega * r_rep_i / v_i` (`disc_rotor_forces` in `src/expansion_rotor.jl`).
- Every rotor uses raw annulus area `pi * (r_out^2 - r_in^2)`, its own `wind_factor`,
  `cosd(elev_deg)^2.65`, `cosd(rot.bank_angle_deg)^2.65`, and `safe_cp_bem(n_lines_int, lam_i)`.
At `N = 1`, this reduces algebraically to the single-rotor `k_auto` formula.
"""
function compute_stack_k_mppt(
    dec,
    p,
    n_lines_int::Int,
    v_wind::Float64,
    elev_deg::Float64;
    lam_target::Float64=5.4,
    v_tip_cap::Float64=82.0,
)
    hub_rotor = dec.rotors[1]
    R_main = dec.design.r_hub + hub_rotor.blade_tip_radius
    R_tip_max = maximum(dec.radii[r.ring_idx] + r.blade_tip_radius for r in dec.rotors)
    v_hub_eff = v_wind * hub_rotor.wind_factor

    w_tsr = lam_target * v_hub_eff / max(R_main, 0.5)
    w_cap = v_tip_cap / max(R_tip_max, 0.5)
    w_target = min(w_tsr, w_cap)

    c_elev_p = cosd(elev_deg)^2.65
    P_est = 0.0
    for rot in dec.rotors
        r_ring = dec.radii[rot.ring_idx]
        r_out = r_ring + rot.blade_tip_radius
        r_in = max(r_ring + rot.blade_hub_radius, 0.0)
        A_i = π * (r_out^2 - r_in^2)
        v_i = v_wind * rot.wind_factor
        r_rep_i = (rot.ring_idx == dec.n_rings) ? r_out :
            (r_ring + 0.5 * (rot.blade_hub_radius + rot.blade_tip_radius))
        lam_i = w_target * r_rep_i / max(v_i, 0.5)
        cp_i = safe_cp_bem(n_lines_int, lam_i) * c_elev_p * cosd(rot.bank_angle_deg)^2.65
        P_est += 0.5 * p.rho * v_i^3 * A_i * cp_i
    end
    k_auto = (0.88 * P_est) / max(w_target^3, 1e-6)
    return (
        k_auto=k_auto, w_target=w_target, w_tsr=w_tsr, w_cap=w_cap,
        R_main=R_main, R_tip_max=R_tip_max, P_est=P_est,
    )
end

"""
    ode_rope_drag_power(sys, u_ref, pc, wf, w) -> Float64

Exact rotational aerodynamic drag power (W) exerted on the TRPT rings by the
spinning tethers at rigid-body orbital speed `w` (rad/s), evaluated directly
through `KiteTurbineDynamics.compute_rope_forces!`. Mirrors the live ODE's
ring-end drag torque so both `auto_tune_k_mppt` and `settle_to_operational_state`
use the exact rotational drag law that the ODE integrates (avoiding the ~3x
over-drag settle gap from `settle_parasitic_drag_power`).
"""
function ode_rope_drag_power(sys, u_ref, pc, wf, w::Float64)
    (w <= 0.0) && return 0.0
    N = sys.n_total
    Nr = sys.n_ring
    u = copy(u_ref)
    for ri in 1:Nr
        u[6N + Nr + ri] = w
    end
    KiteTurbineDynamics.set_orbital_velocities!(u, sys, pc)
    forces = [zeros(3) for _ in 1:N]
    torques = zeros(Nr)
    alpha = u[(6N + 1):(6N + Nr)]
    hub_gid = sys.rotor.node_id
    hub_ri = (sys.nodes[hub_gid]::RingNode).ring_idx
    p1, p2 = KiteTurbineDynamics._tilted_ring_basis(u, sys, hub_gid, hub_ri)
    KiteTurbineDynamics.compute_rope_forces!(forces, torques, u, alpha, sys, pc, wf, 0.0, p1, p2)
    return max(-sum(torques) * w, 0.0)
end

"""
    auto_tune_k_mppt(dec, p, d_use, sizing, n_lines_int, v_wind, elev_deg;
                     v_tip_cap=82.0, k_margin=0.75, use_shear=false, h_ref=10.0) -> NamedTuple

Auto-tune the generator quadratic MPPT gain `k_auto` for a configuration's true
net-power operational point by scanning shaft speed `w in [0.4, w_cap]` to
maximize `P_net(w) = P_aero(w) - P_ode_rope_drag(w)` on KTD's actual `BEM.cp_ode`
and `compute_rope_forces!` drag laws.

Setting `k_margin = 0.75` parks the steady-state shaft ~5-8% on the higher-RPM,
lower-torque (self-stabilising) side of the net-power crest, avoiding stall
creep and clearing lower-bay torsional slack while retaining ~97-99% of peak
power. Sizes strictly at `v_wind` passed in (`v_design` for frozen machines).
"""
function auto_tune_k_mppt(
    dec,
    p,
    d_use::Float64,
    sizing,
    n_lines_int::Int,
    v_wind::Float64,
    elev_deg::Float64;
    v_tip_cap::Float64=82.0,
    k_margin::Float64=0.75,
    use_shear::Bool=false,
    h_ref::Float64=10.0,
)
    hub_rotor = dec.rotors[1]
    R_main = dec.design.r_hub + hub_rotor.blade_tip_radius
    R_tip_max = maximum(dec.radii[r.ring_idx] + r.blade_tip_radius for r in dec.rotors)
    w_cap = v_tip_cap / max(R_tip_max, 0.5)

    # Seed build at nominal k (system geometry/drag is independent of k)
    sys, u0, pc = KiteTurbineDynamics.build_system_from_v10(
        dec, 1.0, 100.0;
        tether_diameter=d_use, base_params=p, min_wall_m=2e-3, beam_sizing=sizing,
    )
    α_h = SITE_DAISY.shear_exp
    wf_tune = if use_shear
        (pos, t) -> [wind_at_altitude(v_wind, h_ref, max(pos[3], 1.0); hellmann_exponent=α_h), 0.0, 0.0]
    else
        (pos, t) -> [v_wind, 0.0, 0.0]
    end

    w_lo = min(0.4, 0.25 * w_cap)
    best_P = -Inf
    best_w = max(w_lo, 0.5)
    best_Pa = 0.0
    best_Pd = 0.0
    for w in range(w_lo, w_cap; length=60)
        Pa = KiteTurbineDynamics.settle_aero_power(sys, pc, w, v_wind)
        Pd = ode_rope_drag_power(sys, u0, pc, wf_tune, w)
        Pn = Pa - Pd
        if Pn > best_P
            best_P = Pn
            best_w = w
            best_Pa = Pa
            best_Pd = Pd
        end
    end
    k_opt = max(best_P, 100.0) / max(best_w^3, 1e-6)
    k_auto = k_margin * k_opt
    return (
        k_auto=k_auto, k_opt=k_opt, w_opt=best_w, w_cap=w_cap,
        R_main=R_main, R_tip_max=R_tip_max,
        P_net=best_P, P_aero=best_Pa, P_drag=best_Pd,
    )
end

"""
    decode_and_size_hardware(x; L, KW, v_design, ...) -> NamedTuple

Decode rotor geometry, tether diameter, and closed-form / tension-upgraded ring
beam sizing strictly at `v_design`. Deliberately accepts NO `v_wind` argument so
off-design wind-curve evaluations cannot leak `v_wind` into hardware sizing.
"""
function decode_and_size_hardware(
    x::Vector{Float64};
    L::Float64,
    KW::Float64,
    v_design::Float64,
    tether_d::Union{Nothing,Float64}=nothing,
    beam_sizing=nothing,
    T_lift_N::Union{Nothing,Float64}=nothing,
    theta_lift_deg::Float64=70.0,
    elev_deg::Float64=30.0,
    h_ref::Float64=10.0,
    blocking_factor::Float64=BLOCKING_WIND_FACTOR_5KW,
    power_split::Float64=0.6,
    thrust_budget_N::Union{Nothing,Float64}=nothing,
    thrust_budget_auto::Bool=false,
    auto_resize_rings::Bool=true,
    target_fos_ring::Float64=2.5,
    lam_target::Float64=5.4,
)
    p_base = params_daisy()
    p_scaled = params_at_length(p_base, L, KW)

    xv = copy(x)
    xv[4] = Float64(round(Int, clamp(xv[4], 3, 16)))
    xv[6] = Float64(round(Int, clamp(xv[6], 1, 4)))
    n_lines_int = Int(xv[4])

    p_tmp = override_params(
        p_scaled;
        v_wind_ref=v_design, h_ref=h_ref,
        elevation_angle=deg2rad(elev_deg),
        lifter_elevation=deg2rad(theta_lift_deg),
    )

    thrust_budget_use = thrust_budget_N
    if thrust_budget_use === nothing && thrust_budget_auto
        # Legacy self-inversion mode aligned with KTD raw-annulus cos(elev)^2.0 thrust law
        dec_pre = design_from_vector_v10(
            xv, PROFILE_ELLIPTICAL, p_tmp;
            power_W=KW * 1000.0, v_rated=v_design,
            cylinder_cone=true, rotor_count_mode=true,
            power_split=power_split, cone_slope_deg=22.0,
            rotor_spacing_frac=0.8, blocking_factor=blocking_factor,
        )
        t_sum = 0.0
        f_elev = cos(p_tmp.elevation_angle)^2.0
        for rot in dec_pre.rotors
            r_ring = dec_pre.radii[rot.ring_idx]
            span_i = rot.blade_tip_radius - rot.blade_hub_radius
            A_i = BEM.annulus_area(r_ring, span_i; bank_deg=0.0)
            t_sum += f_elev * 0.5 * BEM.ρ_AIR * rot.v_wind^2 * A_i * ct_at_tsr(4.1)
        end
        thrust_budget_use = t_sum
    end

    # Decode rotor geometry at v_design first (independent of tether_diameter) so
    # T_axial_op always reflects the ACTUAL decoded stack's operating-point axial
    # thrust at flat v_design across ALL rotors. Using thrust_budget_use * ct(5.4)/ct(4.1)
    # here previously leaked the decoder's altitude-sheared wind (v_shear^2 / v_flat^2
    # ≈ 1.56x at Falcon), breaking N=1 bit-identity on tether_d and ring beams.
    dec_geom = design_from_vector_v10(
        xv, PROFILE_ELLIPTICAL, p_tmp;
        power_W=KW * 1000.0, v_rated=v_design,
        cylinder_cone=true, rotor_count_mode=true,
        power_split=power_split, cone_slope_deg=22.0,
        rotor_spacing_frac=0.8, blocking_factor=blocking_factor,
        thrust_budget_N=thrust_budget_use,
    )
    T_axial_op = 0.0
    for rot in dec_geom.rotors
        r_ring = dec_geom.radii[rot.ring_idx]
        r_out = r_ring + rot.blade_tip_radius
        r_in_i = max(r_ring + rot.blade_hub_radius, 0.0)
        A_i = π * (r_out^2 - r_in_i^2)
        v_eff_i = v_design * rot.wind_factor
        T_axial_op += 0.5 * p_tmp.rho * v_eff_i^2 * A_i * ct_at_tsr(lam_target) * cosd(elev_deg)^2.0
    end

    d_use = if tether_d !== nothing
        tether_d
    elseif T_lift_N !== nothing
        size_tether_diameter(T_lift_N + T_axial_op, n_lines_int; fos_target=3.5, d_min_m=0.003)
    else
        p_scaled.tether_diameter
    end

    p = override_params(
        p_scaled;
        v_wind_ref=v_design, h_ref=h_ref,
        tether_diameter=d_use,
        elevation_angle=deg2rad(elev_deg),
        lifter_elevation=deg2rad(theta_lift_deg),
    )

    dec = design_from_vector_v10(
        xv, PROFILE_ELLIPTICAL, p;
        power_W=KW * 1000.0, v_rated=v_design,
        cylinder_cone=true, rotor_count_mode=true,
        power_split=power_split, cone_slope_deg=22.0,
        rotor_spacing_frac=0.8, blocking_factor=blocking_factor,
        thrust_budget_N=thrust_budget_use,
    )

    cfg = KiteTurbineDynamics.ObjectiveConfig(;
        power_W=KW * 1000.0, v_rated=v_design, p_floor_kw=0.5 * KW,
        fos_target=target_fos_ring, fos_hard=target_fos_ring,
        min_wall_m=2e-3, t_over_D=0.055,
        rotor_count_mode=true, power_split=power_split, blocking_factor=blocking_factor,
    )
    base_sizing = KiteTurbineDynamics.size_beams_closed_form(dec, p, cfg)
    sizing = if beam_sizing !== nothing
        beam_sizing
    elseif T_lift_N !== nothing && auto_resize_rings
        upgrade_beam_sizing_for_tension(base_sizing, dec, T_lift_N, T_axial_op, cfg; scale_mult=1.0, fos_design=3.25)
    else
        base_sizing
    end

    return (
        xv=xv, n_lines_int=n_lines_int, p=p, dec=dec, cfg=cfg,
        d_use=d_use, base_sizing=base_sizing, sizing=sizing,
        thrust_budget_use=thrust_budget_use, T_axial_op=T_axial_op,
    )
end

"""
    k_mppt_wind(v_wind, v_des, freeze_offdesign) -> Float64

Wind the generator MPPT gain is sized at. A frozen machine sizes `k_auto` once
at the design wind; a per-wind machine sizes it at the flown wind. Above the
tip-speed cap `k_auto ∝ v³`, so mixing the flown wind into a frozen machine
would silently mutate its generator torque law across wind-curve rows.
"""
k_mppt_wind(v_wind::Float64, v_des::Float64, freeze_offdesign::Bool) =
    (freeze_offdesign && !isapprox(v_wind, v_des; atol=1e-9)) ? v_des : v_wind

"""
    override_decode_wake(dec, eval_blocking_factor)

Return a copy of `dec` whose upper (downstream) rotors carry
`wind_factor = eval_blocking_factor` (lowest rotor stays `1.0`), leaving blade
geometry, chords, ring positions, and radii untouched. Used by wake-sensitivity
audits so stronger/weaker wakes are tested on a FIXED physical blade geometry
instead of letting the sizer enlarge blades to compensate.
"""
function override_decode_wake(dec, eval_blocking_factor::Float64)
    n_act = dec.n_active
    new_rotors = [
        KiteTurbineDynamics.RotorSpecV10(
            r.ring_idx, r.bank_angle_deg, r.blade_scale, r.v_wind,
            r.r_rotor, r.blade_tip_radius, r.blade_hub_radius, r.blade_chord,
            i < n_act ? eval_blocking_factor : 1.0,
        )
        for (i, r) in enumerate(dec.rotors)
    ]
    return merge(dec, (rotors=new_rotors,))
end

"""Run one full KTD.jl ODE verification case and return a rich NamedTuple of metrics."""
function run_ktd_case(
    suite::String,
    label::String,
    x::Vector{Float64};
    L::Float64,
    KW::Float64,
    v_wind::Float64=11.0,
    v_design::Union{Nothing,Float64}=nothing,
    tether_d::Union{Nothing,Float64}=nothing,
    beam_sizing=nothing,
    k_mppt_override::Union{Nothing,Float64}=nothing,
    T_lift_N::Union{Nothing,Float64}=nothing,
    theta_lift_deg::Float64=70.0,
    elev_deg::Float64=30.0,
    use_shear::Bool=false,
    h_ref::Float64=10.0,
    blocking_factor::Float64=BLOCKING_WIND_FACTOR_5KW,
    eval_blocking_factor::Union{Nothing,Float64}=nothing,  # optional ODE-only wake override on fixed blades
    power_split::Float64=0.6,
    thrust_budget_N::Union{Nothing,Float64}=nothing,  # explicit fixed-tension thrust budget (Stage 6 contract)
    thrust_budget_auto::Bool=false,  # legacy self-inversion from power-mode pre-decode
    n_op::Int=8_000,
    relax_s::Float64=8.0,
    max_relax_s::Float64=40.0,
    adaptive_relax::Bool=true,
    win_s::Float64=8.0,
    auto_resize_rings::Bool=true,
    freeze_hardware_offdesign::Bool=true,
    return_hardware::Bool=false,
    target_fos_ring::Float64=2.5,
    lam_target::Float64=5.4,
    v_tip_cap::Float64=82.0,
    auto_tune_k::Bool=true,
    k_margin::Float64=0.75,
    backline_mode::Symbol=:active,
)
    t0 = time()
    v_des = v_design === nothing ? v_wind : v_design
    is_offdesign = (v_design !== nothing) && !isapprox(v_wind, v_des; atol=1e-9)

    # Hardware sizing (rotor geometry, tether diameter, ring beam tubes) is frozen strictly
    # at v_design so wind-curve evaluations never mutate the physical machine with v_wind.
    hw = decode_and_size_hardware(
        x;
        L=L, KW=KW, v_design=v_des,
        tether_d=tether_d, beam_sizing=beam_sizing,
        T_lift_N=T_lift_N, theta_lift_deg=theta_lift_deg, elev_deg=elev_deg,
        h_ref=h_ref, blocking_factor=blocking_factor, power_split=power_split,
        thrust_budget_N=thrust_budget_N, thrust_budget_auto=thrust_budget_auto,
        auto_resize_rings=auto_resize_rings, target_fos_ring=target_fos_ring,
        lam_target=lam_target,
    )
    n_lines_int = hw.n_lines_int
    p = hw.p
    dec = eval_blocking_factor === nothing ? hw.dec : override_decode_wake(hw.dec, eval_blocking_factor)
    cfg = hw.cfg
    d_use = hw.d_use
    base_sizing = hw.base_sizing
    sizing = hw.sizing
    T_axial_op = hw.T_axial_op

    hub_rotor = dec.rotors[1]
    R_main = dec.design.r_hub + hub_rotor.blade_tip_radius
    r_in = max(dec.design.r_hub + hub_rotor.blade_hub_radius, 0.0)
    A_main = π * (R_main^2 - r_in^2)
    span_m = hub_rotor.blade_tip_radius - hub_rotor.blade_hub_radius

    # Multi-rotor MPPT gain and stack-wide tip-speed cap across all dec.rotors.
    # k_auto is machine hardware: a frozen machine derives it ONCE at v_design
    # and reuses it at every off-design wind (constant-k hardware contract).
    # With auto_tune_k=true (default), auto_tune_k_mppt maximizes net ground
    # power P_aero(w) - P_ode_rope_drag(w) on KTD's actual BEM.cp_ode(n_lines, λ)
    # and compute_rope_forces! drag laws, parking at k_margin * k_opt on the
    # stable high-RPM side of the peak (avoiding stall and lower-bay slack).
    k_wind = k_mppt_wind(v_wind, v_des, freeze_hardware_offdesign)
    mppt = if auto_tune_k
        auto_tune_k_mppt(
            dec, p, d_use, sizing, n_lines_int, k_wind, elev_deg;
            v_tip_cap=v_tip_cap, k_margin=k_margin, use_shear=use_shear, h_ref=h_ref,
        )
    else
        compute_stack_k_mppt(
            dec, p, n_lines_int, k_wind, elev_deg;
            lam_target=lam_target, v_tip_cap=v_tip_cap,
        )
    end
    R_tip_max = mppt.R_tip_max
    k_mp = k_mppt_override === nothing ? mppt.k_auto : k_mppt_override

    α_h = SITE_DAISY.shear_exp
    wf = if use_shear
        (pos, t) -> [wind_at_altitude(v_wind, h_ref, max(pos[3], 1.0); hellmann_exponent=α_h), 0.0, 0.0]
    else
        (pos, t) -> [v_wind, 0.0, 0.0]
    end

    # Design-point hardware freeze: only allow live-FoS ring resize passes at v_wind == v_design
    # when the caller did not supply a pre-sized beam_sizing. Off-design wind-curve points keep
    # the exact design-point ring tubes and report honest RING_LOW_FOS if exceeded.
    allow_live_resize = auto_resize_rings && T_lift_N !== nothing &&
        beam_sizing === nothing && !(freeze_hardware_offdesign && is_offdesign)
    max_passes = allow_live_resize ? 3 : 1
    scale_mult = 1.0
    last_res = nothing

    for pass in 1:max_passes
        if pass > 1
            sizing = upgrade_beam_sizing_for_tension(base_sizing, dec, T_lift_N, T_axial_op, cfg; scale_mult=scale_mult, fos_design=3.25)
        end

        sys, u0, pc = KiteTurbineDynamics.build_system_from_v10(
            dec, 1.0, k_mp;
            tether_diameter=d_use, base_params=p, min_wall_m=2e-3,
            beam_sizing=sizing,
        )
        dt = KiteTurbineDynamics.stable_dt_for_system(sys, pc)
        m_net = KiteTurbineDynamics.expansion_airborne_mass(sys, pc; include_lifter=false)

        lift = if T_lift_N === nothing
            KiteTurbineDynamics.sized_lifter_for(
                sys, pc; margin=1.5, v_ref=v_wind, elevation_deg=theta_lift_deg, const_tension=true
            )
        else
            F_v = T_lift_N * sind(theta_lift_deg)
            marg = F_v / max(m_net * 9.81, 1e-6)
            EA_lift = max(200_000.0, 120.0 * T_lift_N)
            KiteTurbineDynamics.StackedLifterParams(
                T_lift_N, v_wind, theta_lift_deg, marg, m_net, 0.0, EA_lift, max(25.0, 0.5 * L), true
            )
        end

        backline = if backline_mode === :active
            L0_back = backline_L0_design(sys, pc)
            KiteTurbineDynamics.ActiveWinchBackline(pc, lift; L0=L0_back)
        elseif backline_mode === :passive
            KiteTurbineDynamics.PassiveBungeeBackline()
        else
            error("Unknown backline_mode: $backline_mode (expected :active or :passive)")
        end
        backline_label = backline isa KiteTurbineDynamics.ActiveWinchBackline ? "active_winch" : "passive_bungee"

        N, Nr = sys.n_total, sys.n_ring
        # ODE-matched rope-drag function for settle_to_operational_state so
        # initial omega_eq matches the live ODE equilibrium (avoids the ~3x
        # over-drag settle gap from settle_parasitic_drag_power).
        ode_drag_fn = (s, p_s, w_s, u_st) -> ode_rope_drag_power(s, u_st, p_s, wf, w_s)
        u = try
            settle_to_operational_state(
                sys, copy(u0), pc, 60.0;
                lift_device=lift, wind_fn=wf, n_op=n_op, backline=backline,
                drag_fn=ode_drag_fn,
            )
        catch e
            elapsed = time() - t0
            @printf("[%s] %-26s | SETTLE_ERR: %s (%.1fs)\n", suite, label, sprint(showerror, e), elapsed)
            err_row = (
                suite=suite, label=label, status="SETTLE_ERR", ktd_git=KTD_GIT_REV,
                wind_mode=(use_shear ? "shear_1_7" : "flat"), v_wind_ms=v_wind, h_ref_m=h_ref,
                L_m=L, r_hub_m=dec.design.r_hub, r_bot_m=dec.design.r_bottom, R_main_m=R_main,
                span_m=span_m, A_swept_m2=A_main, n_lines=n_lines_int, n_rings=dec.n_rings,
                n_active=dec.n_active, bank_deg=hub_rotor.bank_angle_deg,
                tether_d_mm=d_use * 1000.0, Do_max_mm=maximum(sizing.Do_per_ring) * 1000.0,
                T_lift_N=lift.T_ref, theta_lift_deg=theta_lift_deg, elev_design_deg=elev_deg,
                elev_ode_deg=NaN, cos_elev_265=NaN, V_hub_ms=NaN, omega_hub_rads=NaN,
                omega_gnd_rads=NaN, tsr=NaN, v_tip_ms=NaN, cp_ode=NaN, cp_bem=NaN,
                P_ode_mech_kW=NaN, P_bem_adj_mech_kW=NaN, P_ode_elec_kW=NaN, P_bem_adj_elec_kW=NaN,
                psi_T_ode_mech=NaN, psi_T_ode_elec=NaN, psi_T_bem_elec=NaN,
                tau_gnd_Nm=NaN, tau_cap_min_Nm=NaN, tau_cap_ratio=NaN, crit_bay=0,
                twist_max_ratio=NaN, twist_crossed=true, delta_alpha_deg=NaN,
                fos_ring=NaN, fos_tether_ktd=NaN, fos_tether_phys=NaN, T_max_line_N=NaN,
                n_slack=-1, max_sag_mm=NaN, any_broken=true, m_air_net_kg=m_net,
                clearance_m=NaN, lift_margin=NaN, dt_s=dt, resize_passes=pass, runtime_s=elapsed,
                backline_model=backline_label, winch_T_set0_N=NaN, winch_T_set_N=NaN,
                winch_T_el_N=NaN, winch_L_m=NaN, winch_v_ms=NaN,
                thrust_budget_N=hw.thrust_budget_use, T_hub_ode_N=NaN, R_tip_max_m=R_tip_max,
                k_mppt_used=k_mp, P_drift_pct=NaN, n_slack_max=-1, relax_s_used=0.0,
            )
            frozen_err = (beam_sizing=sizing, tether_d=d_use, k_mppt=k_mp)
            return return_hardware ? (row=err_row, frozen=frozen_err) : err_row
        end

        sys.k_mppt_ref[] = k_mp
        hub_ri = (sys.nodes[sys.rotor.node_id]::RingNode).ring_idx
        gnd_ri = (sys.nodes[sys.ring_ids[1]]::RingNode).ring_idx

        # Adaptive convergence relaxation: let initialisation shocks and ring
        # spin-up transients decay before entering the measurement window
        # (assessing slack and power only in settled steady state).
        relax_s_used = 0.0
        if adaptive_relax
            blk_s = 4.0
            min_blks = max(2, ceil(Int, relax_s / blk_s))
            max_blks = max(min_blks, ceil(Int, max_relax_s / blk_s))
            prev_w = u[6N + Nr + hub_ri]
            for blk in 1:max_blks
                run_canonical_sim!(
                    u, sys, pc, wf, max(round(Int, blk_s / dt), 1), dt;
                    lift_device=lift, lin_damp=0.05, breaks_enabled=false, backline=backline,
                )
                relax_s_used += blk_s
                cur_w = u[6N + Nr + hub_ri]
                if blk >= min_blks && abs(cur_w - prev_w) / max(abs(cur_w), 0.1) < 0.005
                    break
                end
                prev_w = cur_w
            end
        else
            run_canonical_sim!(
                u, sys, pc, wf, max(round(Int, relax_s / dt), 1), dt;
                lift_device=lift, lin_damp=0.05, breaks_enabled=false, backline=backline,
            )
            relax_s_used = relax_s
        end

        # Windowed sampling (~4 chunks over win_s, with breaks_enabled=true)
        # Slack is assessed across every post-settle measurement chunk so
        # oscillating slack cannot hide between snapshots.
        P_samples = Float64[]
        tau_samples = Float64[]
        w_samples = Float64[]
        slack_samples = Int[]
        nchunks = 4
        chunk_s = win_s / nchunks
        t_now = 0.0
        for _ in 1:nchunks
            run_canonical_sim!(
                u, sys, pc, wf, max(round(Int, chunk_s / dt), 1), dt;
                lift_device=lift, lin_damp=0.05, breaks_enabled=true, backline=backline,
            )
            t_now += chunk_s
            w_g = u[6N + Nr + gnd_ri]
            tau_g, _ = get_generator_torque(u, sys, pc, t_now, wf; brake_engaged=sys.brake_engaged[])
            _, nsl_c = get_max_rope_tension(u, sys, pc)
            push!(P_samples, tau_g * w_g / 1000.0)
            push!(tau_samples, tau_g)
            push!(w_samples, w_g)
            push!(slack_samples, nsl_c)
        end

        fr = capture_frame(u, sys, pc, t_now, wf, lift)
        tr = twist_report(u, sys, N, Nr)

        # Check if ring FoS needs a quick refinement pass
        if pass < max_passes && isfinite(fr.fos_ring) && fr.fos_ring < target_fos_ring && !sys.any_broken[]
            ratio_need = (target_fos_ring * 1.15) / max(fr.fos_ring, 0.05)
            scale_mult *= clamp(ratio_need^0.25, 1.05, 2.6)
            continue
        end

        P_ode_mech = sum(P_samples) / length(P_samples)
        P_drift_pct = 100.0 * (P_samples[end] - P_samples[1]) / max(abs(P_ode_mech), 1e-6)
        n_slack_max = maximum(slack_samples)
        tau_gnd_mean = sum(tau_samples) / length(tau_samples)
        elev_ode_deg = rad2deg(atan(fr.hub_z, hypot(fr.hub_x, fr.hub_y)))
        cos_e265 = cosd(elev_ode_deg)^2.65

        cp_ode_val = cp_at_tsr(fr.tsr)
        cp_bem_val = safe_cp_bem(n_lines_int, fr.tsr)
        # WP4 fix (2026-12-04): remove the double-counted blade-count derate.
        # P_ode_mech already flies BEM.cp_ode (the Call 7 n-surface, KTD
        # 8537a254), so scaling it by cp_bem/cp_at_tsr applied the surface a
        # SECOND time for n != 3 (e.g. the 6-line Falcon rows).  The adjusted
        # columns now mirror the ODE power exactly; cp_bem stays as a diagnostic
        # column.
        P_bem_mech = P_ode_mech

        P_ode_elec = P_ode_mech * ETA_DT_MODE_B_RATED
        P_bem_elec = P_bem_mech * ETA_DT_MODE_B_RATED

        T_lift_eff = lift.T_ref
        psi_T_ode_mech = (P_ode_mech * 1000.0) / max(T_lift_eff, 1e-6)
        psi_T_ode_elec = (P_ode_elec * 1000.0) / max(T_lift_eff, 1e-6)
        psi_T_bem_elec = (P_bem_elec * 1000.0) / max(T_lift_eff, 1e-6)

        # Total stack axial thrust fed into the TRPT torque-capacity diagnostic:
        # evaluates each rotor at its own 3D ring position, local wind wf(ring_pos, t_now),
        # wake factor, and ring angular velocity omega[ring_ri] — mirroring
        # src/ring_forces.jl lines 201–301 under both flat wind and altitude shear.
        T_hub_ode = compute_stack_ode_thrust(u, sys, pc, wf, t_now)
        cap = compute_trpt_torque_capacity(u, sys, dec, T_lift_eff, theta_lift_deg, elev_ode_deg, T_hub_ode)
        tau_cap_ratio = isfinite(cap.tau_cap_min) ? (abs(tau_gnd_mean) / max(cap.tau_cap_min, 1e-6)) : 0.0

        # Diameter-scaled physical HMPE SK78 tether FoS (bypassing fixed TETHER_SWL in sim_frame.jl)
        F_break_phys = HMPE_UTS_BRAIDED_PA * π * (d_use / 2.0)^2
        fos_tether_phys = fr.T_max > 1e-9 ? (F_break_phys / fr.T_max) : Inf

        clearance_m = KiteTurbineDynamics.lowest_rotor_clearance(
            dec; ground_offset=GROUND_OFFSET, elevation_deg=elev_ode_deg
        )
        v_tip = abs(fr.omega_hub) * R_tip_max
        lift_margin = (T_lift_eff * sind(theta_lift_deg)) / max(m_net * 9.81, 1e-6)
        elapsed = time() - t0

        status = if sys.any_broken[]
            "ROPE_BROKEN"
        elseif tr.crossed
            "TWIST_CROSSED"
        elseif fr.fos_ring < 1.5
            "RING_LOW_FOS"
        elseif fos_tether_phys < 1.5
            "TETHER_LOW_FOS"
        elseif P_ode_mech <= 0.0
            "NO_POWER"
        else
            "PASS"
        end

        w_Tset0 = backline isa KiteTurbineDynamics.ActiveWinchBackline ? backline.T_set0 : NaN
        w_Tset = backline isa KiteTurbineDynamics.ActiveWinchBackline ? backline.T_set : NaN
        w_Tel = backline isa KiteTurbineDynamics.ActiveWinchBackline ? backline.T_el : NaN
        w_L = backline isa KiteTurbineDynamics.ActiveWinchBackline ? backline.L_winch : NaN
        w_v = backline isa KiteTurbineDynamics.ActiveWinchBackline ? backline.v_winch : NaN

        @printf(
            "[%s] %-24s | %-11s | P=%7.2f kW (drift=%+4.1f%%) | T=%8.0f N | Tmax=%7.0f N | slk=%2d(max %2d) | elev=%4.1f° | FoSr=%5.2f FoStP=%5.2f | rel=%.0fs p=%d | %.1fs\n",
            suite, label, status, P_ode_mech, P_drift_pct, T_lift_eff, fr.T_max,
            fr.n_slack, n_slack_max, elev_ode_deg, fr.fos_ring, fos_tether_phys,
            relax_s_used, pass, elapsed,
        )
        flush(stdout)

        last_res = (
            suite=suite, label=label, status=status, ktd_git=KTD_GIT_REV,
            wind_mode=(use_shear ? "shear_1_7" : "flat"), v_wind_ms=v_wind, h_ref_m=h_ref,
            L_m=L, r_hub_m=dec.design.r_hub, r_bot_m=dec.design.r_bottom, R_main_m=R_main,
            span_m=span_m, A_swept_m2=A_main, n_lines=n_lines_int, n_rings=dec.n_rings,
            n_active=dec.n_active, bank_deg=hub_rotor.bank_angle_deg,
            tether_d_mm=d_use * 1000.0, Do_max_mm=maximum(sizing.Do_per_ring) * 1000.0,
            T_lift_N=T_lift_eff, theta_lift_deg=theta_lift_deg, elev_design_deg=elev_deg,
            elev_ode_deg=elev_ode_deg, cos_elev_265=cos_e265, V_hub_ms=fr.V_hub,
            omega_hub_rads=fr.omega_hub, omega_gnd_rads=fr.omega_gnd, tsr=fr.tsr,
            v_tip_ms=v_tip, cp_ode=cp_ode_val, cp_bem=cp_bem_val,
            P_ode_mech_kW=P_ode_mech, P_bem_adj_mech_kW=P_bem_mech,
            P_ode_elec_kW=P_ode_elec, P_bem_adj_elec_kW=P_bem_elec,
            psi_T_ode_mech=psi_T_ode_mech, psi_T_ode_elec=psi_T_ode_elec,
            psi_T_bem_elec=psi_T_bem_elec, tau_gnd_Nm=tau_gnd_mean,
            tau_cap_min_Nm=cap.tau_cap_min, tau_cap_ratio=tau_cap_ratio, crit_bay=cap.crit_bay,
            twist_max_ratio=tr.max_ratio, twist_crossed=tr.crossed,
            delta_alpha_deg=fr.delta_alpha_deg, fos_ring=fr.fos_ring,
            fos_tether_ktd=fr.fos_tether, fos_tether_phys=fos_tether_phys,
            T_max_line_N=fr.T_max, n_slack=fr.n_slack, max_sag_mm=fr.max_sag_mm,
            any_broken=sys.any_broken[], m_air_net_kg=m_net, clearance_m=clearance_m,
            lift_margin=lift_margin, dt_s=dt, resize_passes=pass, runtime_s=elapsed,
            backline_model=backline_label, winch_T_set0_N=w_Tset0, winch_T_set_N=w_Tset,
            winch_T_el_N=w_Tel, winch_L_m=w_L, winch_v_ms=w_v,
            thrust_budget_N=hw.thrust_budget_use, T_hub_ode_N=T_hub_ode, R_tip_max_m=R_tip_max,
            k_mppt_used=k_mp, P_drift_pct=P_drift_pct, n_slack_max=n_slack_max,
            relax_s_used=relax_s_used,
        )
        break
    end
    # Final converged hardware after any live-FoS resize passes: beam_sizing is
    # the ring-tube set actually flown, d_use the tether diameter, k_mp the
    # generator MPPT constant. Feed these verbatim into off-design wind rows.
    frozen_hw = (beam_sizing=sizing, tether_d=d_use, k_mppt=k_mp)
    return return_hardware ? (row=last_res, frozen=frozen_hw) : last_res
end

"""
    size_design_point_machine(suite, label, x; ...) -> NamedTuple

Run one full design-point case at `v_wind == v_design` (live ring-FoS resize
passes enabled) and return `(row, frozen)` where `frozen` carries the final
converged hardware — `beam_sizing`, `tether_d`, `k_mppt` — to pass verbatim
into every off-design `v_wind` row of the same rung. This guarantees wind
curves fly ONE physical machine: without it, off-design calls skip the live
resize (`allow_live_resize == false`) and silently drop back to the
`pass == 1` ring tubes of the base sizing, so a machine that needed a
pass 2/3 beam upgrade at the design point would fly different (weaker) rings
at every other wind speed.

If the design-point row does not PASS, `frozen` still carries the hardware
actually attempted (base sizing + k_auto), and the caller should abort the
rung rather than sweep winds off a failed design point.
"""
function size_design_point_machine(
    suite::String,
    label::String,
    x::Vector{Float64};
    L::Float64,
    KW::Float64,
    v_design::Float64,
    tether_d::Union{Nothing,Float64}=nothing,
    T_lift_N::Union{Nothing,Float64}=nothing,
    theta_lift_deg::Float64=70.0,
    elev_deg::Float64=30.0,
    use_shear::Bool=false,
    h_ref::Float64=10.0,
    blocking_factor::Float64=BLOCKING_WIND_FACTOR_5KW,
    power_split::Float64=0.6,
    thrust_budget_N::Union{Nothing,Float64}=nothing,
    thrust_budget_auto::Bool=false,
    n_op::Int=8_000,
    relax_s::Float64=8.0,
    max_relax_s::Float64=40.0,
    adaptive_relax::Bool=true,
    win_s::Float64=8.0,
    auto_resize_rings::Bool=true,
    target_fos_ring::Float64=2.5,
    lam_target::Float64=5.4,
    v_tip_cap::Float64=82.0,
    auto_tune_k::Bool=true,
    k_margin::Float64=0.75,
    backline_mode::Symbol=:active,
)
    res = run_ktd_case(
        suite, label, x;
        L=L, KW=KW, v_wind=v_design, v_design=v_design,
        tether_d=tether_d, T_lift_N=T_lift_N,
        theta_lift_deg=theta_lift_deg, elev_deg=elev_deg,
        use_shear=use_shear, h_ref=h_ref, blocking_factor=blocking_factor,
        power_split=power_split, thrust_budget_N=thrust_budget_N,
        thrust_budget_auto=thrust_budget_auto,
        n_op=n_op, relax_s=relax_s, max_relax_s=max_relax_s,
        adaptive_relax=adaptive_relax, win_s=win_s,
        auto_resize_rings=auto_resize_rings, target_fos_ring=target_fos_ring,
        lam_target=lam_target, v_tip_cap=v_tip_cap,
        auto_tune_k=auto_tune_k, k_margin=k_margin,
        backline_mode=backline_mode, return_hardware=true,
    )
    return (row=res.row, frozen=res.frozen)
end

const CSV_COLS = (
    :suite, :label, :status, :ktd_git, :wind_mode, :v_wind_ms, :h_ref_m,
    :L_m, :r_hub_m, :r_bot_m, :R_main_m, :span_m, :A_swept_m2, :n_lines, :n_rings,
    :n_active, :bank_deg, :tether_d_mm, :Do_max_mm, :T_lift_N, :theta_lift_deg,
    :elev_design_deg, :elev_ode_deg, :cos_elev_265, :V_hub_ms, :omega_hub_rads,
    :omega_gnd_rads, :tsr, :v_tip_ms, :cp_ode, :cp_bem, :P_ode_mech_kW,
    :P_bem_adj_mech_kW, :P_ode_elec_kW, :P_bem_adj_elec_kW, :psi_T_ode_mech,
    :psi_T_ode_elec, :psi_T_bem_elec, :tau_gnd_Nm, :tau_cap_min_Nm, :tau_cap_ratio,
    :crit_bay, :twist_max_ratio, :twist_crossed, :delta_alpha_deg, :fos_ring,
    :fos_tether_ktd, :fos_tether_phys, :T_max_line_N, :n_slack, :max_sag_mm,
    :any_broken, :m_air_net_kg, :clearance_m, :lift_margin, :dt_s, :resize_passes,
    :runtime_s, :backline_model, :winch_T_set0_N, :winch_T_set_N, :winch_T_el_N,
    :winch_L_m, :winch_v_ms,
    :thrust_budget_N, :T_hub_ode_N, :R_tip_max_m,
    :k_mppt_used, :P_drift_pct, :n_slack_max, :relax_s_used,
)

function write_csv_header(io)
    println(io, join(string.(CSV_COLS), ","))
    flush(io)
end

function fmt_val(v)
    v isa Bool && return v ? "true" : "false"
    v isa Int && return string(v)
    v isa AbstractString && return v
    v isa Float64 && return (isnan(v) ? "NaN" : isinf(v) ? "Inf" : @sprintf("%.6g", v))
    return string(v)
end

function write_csv_row(io, r)
    vals = [fmt_val(getfield(r, c)) for c in CSV_COLS]
    println(io, join(vals, ","))
    flush(io)
end

# Load signed 5 kW bankderate2 winner vector
winner_csv = joinpath(KTD_ROOT, "scripts", "results", "v13_5kw_masslift_len18.8_rotorcount_bankderate2", "best_vector.csv")
const X_5KW = [parse(Float64, s) for s in split(strip(read(winner_csv, String)), ",")]

# Genome format: [r_hub, r_bot, target_Lr, n_lines, dens_prof, n_rot, bank_t, bank_b, bscale_t, bscale_b]
# Note: keeping n_lines in 4..6 stays inside KTD.jl's exact BEM ratio surface (n=3..9) and keeps blade span^3 mass realistic.
const X_FALCON = [14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5]

# Suite A rows: (label, x_vec, kwargs) — kwargs are identical shapes so the
# NamedTuples stay splattable and the dry-run printer can show them verbatim.
function suite_a_rows()
    return [
        ("anchor_5kw_flat11", X_5KW, (v_wind=11.0, v_design=nothing, k_mppt_override=K_MPPT_5KW_HONEST, use_shear=false, h_ref=10.0, auto_resize_rings=false)),
        ("anchor_5kw_shear11", X_5KW, (v_wind=11.0, v_design=nothing, k_mppt_override=K_MPPT_5KW_HONEST, use_shear=true, h_ref=9.4, auto_resize_rings=false)),
        ("anchor_5kw_flat8", X_5KW, (v_wind=8.0, v_design=11.0, k_mppt_override=K_MPPT_5KW_HONEST, use_shear=false, h_ref=10.0, auto_resize_rings=false)),
    ]
end

# Suite B rows: (label, x_vec, L, KW, v_wind, v_design, T_lift_N, theta_lift_deg, elev_deg)
function suite_b_specs()
    return [
        ("ladder_1.5kN_v11",       [7.2,  1.8, 2.2, 4.0, -0.3, 1.0, 8.0, 12.0, 0.78, 0.5], 34.0,  18.0, 11.0, 11.0,   1500.0, 70.0, 30.0),
        ("ladder_4kN_v11",         [9.5,  2.4, 2.1, 4.0, -0.3, 1.0, 8.0, 12.0, 0.75, 0.5], 46.0,  38.0, 11.0, 11.0,   4000.0, 70.0, 30.0),
        ("ladder_10kN_v11",        [12.0, 3.0, 2.0, 4.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5], 62.0,  75.0, 11.0, 11.0,  10000.0, 70.0, 30.0),
        ("ladder_20kN_v11",        [14.0, 3.5, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5], 78.0, 115.0, 11.0, 11.0,  20000.0, 70.0, 30.0),
        # Matched-hardware Stage 2 lifters
        ("hw_falcon_34.3kN_v10",   X_FALCON,                                                  95.0, 130.0, 10.0, 10.0,  34335.0, 65.0, 30.0),
        ("hw_falcon_34.3kN_v8",    X_FALCON,                                                  95.0, 130.0,  8.0, 10.0,  34335.0, 62.5, 30.0),
        ("hw_alphanemo_35kN_v10",  [14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5], 95.0, 130.0, 10.0, 10.0,  35000.0, 62.5, 30.0),
        ("hw_ap3_37.8kN_v12",      [15.0, 3.8, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5], 100.0, 180.0, 12.0, 12.0, 37800.0, 62.5, 30.0),
        ("hw_pn14_60kN_v10",       [17.5, 4.4, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.70, 0.5], 115.0, 260.0, 10.0, 12.0, 60000.0, 57.5, 30.0),
        ("hw_pn14_60kN_v12",       [17.5, 4.4, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.70, 0.5], 115.0, 260.0, 12.0, 12.0, 60000.0, 62.5, 30.0),
        # Utility upper envelope (100 kN & 200 kN)
        ("ladder_100kN_v11",       [20.5, 5.2, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.68, 0.5], 138.0, 320.0, 11.0, 11.0, 100000.0, 65.0, 30.0),
        ("ladder_200kN_v11",       [25.0, 6.5, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.65, 0.5], 172.0, 500.0, 11.0, 11.0, 200000.0, 65.0, 30.0),
    ]
end

function run_suite_designs(; backline_mode::Symbol=:active, dry_run::Bool=false)
    out_path = joinpath(DATA_DIR, "stage3_ktd_ode_designs.csv")
    println("\n=== Suite A & B: KTD.jl ODE Anchor + Tension-Scaled Ladder [$backline_mode] -> $out_path ===")
    if dry_run
        dry_run_suite_designs()
        return
    end
    open(out_path, "w") do io
        write_csv_header(io)

        # --- Suite A: 5 kW bankderate2 anchor calibration ---
        for (lbl, xv, kw) in suite_a_rows()
            write_csv_row(io, run_ktd_case("A_anchor", lbl, xv;
                L=18.8, KW=5.0, kw..., backline_mode=backline_mode))
        end

        # --- Suite B: Tension-scaled single-support-point TRPT columns (1.5 kN .. 200 kN) ---
        # Each point sizes tether diameter to HMPE SK78 FoS>=3.5 and ring tubes to live ODE FoS>=2.5.
        for (lbl, xv, L, KW, vw, vd, T_N, th_deg, el_deg) in suite_b_specs()
            r = run_ktd_case("B_ladder", lbl, xv;
                L=L, KW=KW, v_wind=vw, v_design=vd, T_lift_N=T_N,
                theta_lift_deg=th_deg, elev_deg=el_deg, auto_resize_rings=true, backline_mode=backline_mode)
            write_csv_row(io, r)
        end
    end
end

function dry_run_suite_designs()
    println("  stage3_ktd_ode_designs.csv")
    for (lbl, xv, kw) in suite_a_rows()
        kws = join(["$k=$v" for (k, v) in pairs(kw)], " ")
        println("  A_anchor $lbl  x=[$(join(xv, ", "))]  L=18.8 KW=5.0 $kws")
    end
    for (lbl, xv, L, KW, vw, vd, T_N, th_deg, el_deg) in suite_b_specs()
        @printf("  B_ladder %-22s x=[%s]  L=%.1f KW=%.1f v_wind=%.1f v_design=%.1f T=%.0f theta=%.1f elev=%.1f\n",
            lbl, join(xv, ", "), L, KW, vw, vd, T_N, th_deg, el_deg)
    end
end

# (theta_lift_deg, T_lift_N) — Stage 2 stationary-lifter T_lift(theta) curve at v = 8 m/s
function suite_c1_curve()
    return [
        (40.0, 34335.0), (45.0, 34335.0), (50.0, 34335.0), (55.0, 34335.0),
        (60.0, 34335.0), (62.5, 34335.0), (65.0, 30453.0), (67.5, 24976.0),
        (70.0, 19900.0), (72.5, 15282.0), (75.0, 11171.0),
    ]
end

suite_c2_angles() = [40.0, 50.0, 60.0, 65.0, 70.0, 75.0]
suite_c3_angles() = [45.0, 55.0, 60.0, 65.0, 70.0, 75.0]

function run_suite_elevation(; backline_mode::Symbol=:active, dry_run::Bool=false)
    out_path = joinpath(DATA_DIR, "stage3_ktd_elevation_sweep.csv")
    println("\n=== Suite C: Coupled Elevation-Angle & Tight-Line TRPT ODE Sweep [$backline_mode] -> $out_path ===")
    if dry_run
        dry_run_suite_elevation()
        return
    end
    open(out_path, "w") do io
        write_csv_header(io)

        # C1: Falcon-matched TRPT at v=8 m/s driven by Stage 2 stationary-lifter T_lift(theta) curve
        # Exact values from data/stage2_lifter_elevation_tradeoff.csv (kitepower_falcon, v=8 m/s)
        # Use uniform 10 mm HMPE tether & ring sizing from max tension so geometry is fixed across the angle sweep
        for (th_deg, T_N) in suite_c1_curve()
            lbl = @sprintf("falcon_v8_th%.1f", th_deg)
            # Initial shaft elevation tracks ~0.55*theta_lift for smooth settling, then floats freely in ODE
            el_init = clamp(0.50 * th_deg, 20.0, 42.0)
            r = run_ktd_case("C1_falcon_v8_coupled", lbl, X_FALCON;
                L=95.0, KW=130.0, v_wind=8.0, v_design=10.0, tether_d=0.010, T_lift_N=T_N,
                theta_lift_deg=th_deg, elev_deg=el_init, auto_resize_rings=true, backline_mode=backline_mode)
            write_csv_row(io, r)
        end

        # C2: Constant T_lift = 34.335 kN at v=10 m/s across theta_lift = 40..75 deg (isolates geometric coupling)
        for th_deg in suite_c2_angles()
            lbl = @sprintf("falcon_v10_constT_th%.0f", th_deg)
            el_init = clamp(0.50 * th_deg, 20.0, 42.0)
            r = run_ktd_case("C2_falcon_v10_constT", lbl, X_FALCON;
                L=95.0, KW=130.0, v_wind=10.0, tether_d=0.010, T_lift_N=34335.0,
                theta_lift_deg=th_deg, elev_deg=el_init, auto_resize_rings=true, backline_mode=backline_mode)
            write_csv_row(io, r)
        end

        # C3: 5 kW bankderate2 anchor elevation sweep at v=11 m/s (constant T_lift = 328.6 N)
        for th_deg in suite_c3_angles()
            lbl = @sprintf("anchor_5kw_th%.0f", th_deg)
            el_init = clamp(0.45 * th_deg, 20.0, 38.0)
            r = run_ktd_case("C3_anchor_5kw_elev", lbl, X_5KW;
                L=18.8, KW=5.0, v_wind=11.0, k_mppt_override=K_MPPT_5KW_HONEST,
                T_lift_N=328.6, theta_lift_deg=th_deg, elev_deg=el_init, auto_resize_rings=false, backline_mode=backline_mode)
            write_csv_row(io, r)
        end
    end
end

function dry_run_suite_elevation()
    println("  stage3_ktd_elevation_sweep.csv")
    for (th_deg, T_N) in suite_c1_curve()
        @printf("  C1_falcon_v8_coupled falcon_v8_th%.1f  x=[%s]  L=95.0 KW=130.0 v_wind=8.0 v_design=10.0 tether_d=0.010 T=%.0f theta=%.1f elev_init=%.1f\n",
            th_deg, join(X_FALCON, ", "), T_N, th_deg, clamp(0.50 * th_deg, 20.0, 42.0))
    end
    for th_deg in suite_c2_angles()
        @printf("  C2_falcon_v10_constT falcon_v10_constT_th%.0f  x=[%s]  L=95.0 KW=130.0 v_wind=10.0 tether_d=0.010 T=34335.0 theta=%.0f elev_init=%.1f\n",
            th_deg, join(X_FALCON, ", "), th_deg, clamp(0.50 * th_deg, 20.0, 42.0))
    end
    for th_deg in suite_c3_angles()
        @printf("  C3_anchor_5kw_elev anchor_5kw_th%.0f  x=[%s]  L=18.8 KW=5.0 v_wind=11.0 T=328.6 theta=%.0f elev_init=%.1f\n",
            th_deg, join(X_5KW, ", "), th_deg, clamp(0.45 * th_deg, 20.0, 38.0))
    end
end

# (label, x_vec, L, KW, power_split)
function suite_d_specs()
    return [
        ("stack_1rot_34.3kN", [14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5], 110.0, 130.0, 1.00),
        ("stack_2rot_34.3kN", [13.0, 3.6, 2.0, 6.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65], 110.0, 130.0, 0.55),
        ("stack_3rot_34.3kN", [12.0, 3.6, 2.0, 6.0, -0.2, 3.0, 8.0, 10.0, 0.72, 0.65], 125.0, 130.0, 0.40),
    ]
end

function run_suite_multirotor(; backline_mode::Symbol=:active, dry_run::Bool=false)
    out_path = joinpath(DATA_DIR, "stage3_ktd_multirotor_diagnostic.csv")
    println("\n=== Suite D: Coaxial Multi-Rotor Stack Diagnostic [$backline_mode] -> $out_path ===")
    if dry_run
        dry_run_suite_multirotor()
        return
    end
    open(out_path, "w") do io
        write_csv_header(io)
        # Compare n_rot = 1, 2, 3 at Falcon 34.335 kN, v=10 m/s, L=110 m
        for (lbl, xv, L, KW, psplit) in suite_d_specs()
            r = run_ktd_case("D_multirotor_diag", lbl, xv;
                L=L, KW=KW, v_wind=10.0, T_lift_N=34335.0, theta_lift_deg=65.0,
                elev_deg=30.0, power_split=psplit, auto_resize_rings=true, backline_mode=backline_mode)
            write_csv_row(io, r)
        end
    end
end

function dry_run_suite_multirotor()
    println("  stage3_ktd_multirotor_diagnostic.csv")
    for (lbl, xv, L, KW, psplit) in suite_d_specs()
        println("  D_multirotor_diag $lbl  x=[$(join(xv, ", "))]  L=$L KW=$KW v_wind=10.0 T=34335.0 theta=65.0 elev=30.0 power_split=$psplit")
    end
end

function dry_run_report(mode::String)
    println("DRY RUN — no CSV will be written. Planned rows for mode=$(mode):")
    if mode in ("all", "designs")
        dry_run_suite_designs()
    end
    if mode in ("all", "elevation")
        dry_run_suite_elevation()
    end
    if mode in ("all", "multirotor")
        dry_run_suite_multirotor()
    end
end

function main()
    mode = "all"
    backline_mode = :active
    dry_run = false
    i = 1
    while i <= length(ARGS)
        a = ARGS[i]
        al = lowercase(a)
        if al in ("all", "designs", "elevation", "multirotor")
            mode = al
        elseif al == "--only"
            i += 1
            i <= length(ARGS) || error("--only requires a mode argument (all|designs|elevation|multirotor)")
            m = lowercase(ARGS[i])
            m in ("all", "designs", "elevation", "multirotor") || error("Unknown --only mode: $(ARGS[i])")
            mode = m
        elseif al == "--passive"
            backline_mode = :passive
        elseif al == "--active"
            backline_mode = :active
        elseif al == "--dry-run"
            dry_run = true
        else
            error("Unknown argument: $a")
        end
        i += 1
    end
    println("Stage 3 KTD.jl Campaign v4 | KTD HEAD = $KTD_GIT_REV ($KTD_GIT_FULL) | backline = $backline_mode | UTC = $(Dates.now(Dates.UTC)) | mode = $mode")
    if dry_run
        dry_run_report(mode)
        println("\n=== DRY RUN COMPLETE — no CSV written ===")
        return
    end
    if mode in ("all", "designs")
        run_suite_designs(; backline_mode=backline_mode)
    end
    if mode in ("all", "elevation")
        run_suite_elevation(; backline_mode=backline_mode)
    end
    if mode in ("all", "multirotor")
        run_suite_multirotor(; backline_mode=backline_mode)
    end
    println("\n=== Stage 3 KTD.jl Campaign Complete ===")
end

# Guarded so the sweep runner (run_stage4_mode_b_sweep.jl) can include this
# file for its PROVEN helpers without re-running the Stage 3 campaign.
if abspath(PROGRAM_FILE) == @__FILE__
    main()
end
