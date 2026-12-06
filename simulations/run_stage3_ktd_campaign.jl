#!/usr/bin/env julia
# Stage 3 KTD.jl Upstream Calibration, Scaling & Coupled-Elevation ODE Campaign
# Repository: awes-tension-performance (Stage 3 Mode B verification)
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
#   DISPLAY=:77 scripts/ktd-julia /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage3_ktd_campaign.jl [all|designs|elevation|multirotor] [--active|--passive]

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
    k_mppt_override::Union{Nothing,Float64}=nothing,
    T_lift_N::Union{Nothing,Float64}=nothing,
    theta_lift_deg::Float64=70.0,
    elev_deg::Float64=30.0,
    use_shear::Bool=false,
    h_ref::Float64=10.0,
    blocking_factor::Float64=BLOCKING_WIND_FACTOR_5KW,
    power_split::Float64=0.6,
    thrust_budget_N::Union{Nothing,Float64}=nothing,  # explicit thrust budget (Stage 6 contract)
    thrust_budget_auto::Bool=false,  # derive the budget from the power-mode pre-decode
    n_op::Int=8_000,
    relax_s::Float64=3.0,
    win_s::Float64=8.0,
    auto_resize_rings::Bool=true,
    target_fos_ring::Float64=2.5,
    lam_target::Float64=5.4,
    v_tip_cap::Float64=82.0,
    backline_mode::Symbol=:active,
)
    t0 = time()
    p_base = params_daisy()
    p_scaled = params_at_length(p_base, L, KW)

    xv = copy(x)
    xv[4] = Float64(round(Int, clamp(xv[4], 3, 16)))
    xv[6] = Float64(round(Int, clamp(xv[6], 1, 4)))
    n_lines_int = Int(xv[4])

    v_des = v_design === nothing ? v_wind : v_design
    # Preliminary decode to get rotor swept area and hub thrust estimate for tether & ring sizing
    p_tmp = override_params(
        p_scaled;
        v_wind_ref=v_des, h_ref=h_ref,
        elevation_angle=deg2rad(elev_deg),
        lifter_elevation=deg2rad(theta_lift_deg),
    )
    dec_pre = design_from_vector_v10(
        xv, PROFILE_ELLIPTICAL, p_tmp;
        power_W=KW * 1000.0, v_rated=v_des,
        cylinder_cone=true, rotor_count_mode=true,
        power_split=power_split, cone_slope_deg=22.0,
        rotor_spacing_frac=0.8, blocking_factor=blocking_factor,
    )
    hub_rotor_pre = dec_pre.rotors[1]
    R_main_pre = dec_pre.design.r_hub + hub_rotor_pre.blade_tip_radius
    r_in_pre = max(dec_pre.design.r_hub + hub_rotor_pre.blade_hub_radius, 0.0)
    A_main_pre = π * (R_main_pre^2 - r_in_pre^2)
    v_eff_pre = max(v_des, v_wind) * hub_rotor_pre.wind_factor
    T_hub_est = 0.5 * p_tmp.rho * v_eff_pre^2 * A_main_pre * ct_at_tsr(lam_target) * cosd(elev_deg)^2.0

    # Stage 6 thrust-budget contract: derive the budget as the total thrust
    # of the power-mode pre-decode (each rotor's local de-rated wind), then
    # re-decode with equal share per rotor.  The budget uses the SIZING TSR
    # (4.1, the inversion's design point) so the N=1 case reproduces the
    # legacy power-mode machine bit-for-bit.
    thrust_budget_use = thrust_budget_N
    if thrust_budget_use === nothing && thrust_budget_auto
        # Same conventions as the inversion: BEM annulus area (cos-bank
        # geometry), sizing TSR 4.1, per-rotor bank × elevation projection f,
        # the rotor's DECODE wind (altitude-sheared, wake-de-rated) and
        # BEM ρ_AIR.  This makes the N=1 case invert the power-mode machine
        # exactly (bit-for-bit consistency check).
        t_sum = 0.0
        for rot in dec_pre.rotors
            f_i = BEM.projection_factor(rot.bank_angle_deg, p_tmp.elevation_angle)
            r_ring = dec_pre.radii[rot.ring_idx]
            span_i = rot.blade_tip_radius - rot.blade_hub_radius
            A_i = BEM.annulus_area(r_ring, span_i; bank_deg=rot.bank_angle_deg)
            t_sum += f_i * 0.5 * BEM.ρ_AIR * rot.v_wind^2 * A_i * ct_at_tsr(4.1)
        end
        thrust_budget_use = t_sum
    end

    d_use = if tether_d !== nothing
        tether_d
    elseif T_lift_N !== nothing
        # Thrust mode sizes the tether for the line tension PLUS the thrust
        # budget the contract actually flies (not the pre-decode hub thrust).
        T_axial = thrust_budget_use === nothing ? T_hub_est : thrust_budget_use
        size_tether_diameter(T_lift_N + T_axial, n_lines_int; fos_target=3.5, d_min_m=0.003)
    else
        p_scaled.tether_diameter
    end

    p = override_params(
        p_scaled;
        v_wind_ref=v_des, h_ref=h_ref,
        tether_diameter=d_use,
        elevation_angle=deg2rad(elev_deg),
        lifter_elevation=deg2rad(theta_lift_deg),
    )

    dec = design_from_vector_v10(
        xv, PROFILE_ELLIPTICAL, p;
        power_W=KW * 1000.0, v_rated=v_des,
        cylinder_cone=true, rotor_count_mode=true,
        power_split=power_split, cone_slope_deg=22.0,
        rotor_spacing_frac=0.8, blocking_factor=blocking_factor,
        thrust_budget_N=thrust_budget_use,
    )

    hub_rotor = dec.rotors[1]
    R_main = dec.design.r_hub + hub_rotor.blade_tip_radius
    r_in = max(dec.design.r_hub + hub_rotor.blade_hub_radius, 0.0)
    A_main = π * (R_main^2 - r_in^2)
    span_m = hub_rotor.blade_tip_radius - hub_rotor.blade_hub_radius
    v_eff = v_wind * hub_rotor.wind_factor

    # Physically matched k_mppt: target optimal TSR while capping tip speed <= v_tip_cap
    w_tsr = lam_target * v_eff / max(R_main, 0.5)
    w_cap = v_tip_cap / max(R_main, 0.5)
    w_target = min(w_tsr, w_cap)
    lam_op = w_target * R_main / max(v_eff, 0.5)
    # WP4 fix (2026-12-04): size k_mppt on the SAME blade-count surface the ODE
    # flies.  The ODE reads BEM.cp_ode (Call 7 n-surface, KTD 8537a254), so the
    # bare cp_at_tsr anchor under-sizes k for n != 3 (rows n >= 6 go negative at
    # high lambda — the over-solidity brake).  cp_bem is the sizing read with the
    # clamps; at n = 3 it is cp_at_tsr exactly, so the 5 kW anchor is unchanged.
    cp_est = safe_cp_bem(n_lines_int, lam_op) * cosd(elev_deg)^2.65 * cosd(hub_rotor.bank_angle_deg)^2.65
    P_est = 0.5 * p.rho * v_eff^3 * A_main * cp_est
    k_auto = (0.88 * P_est) / max(w_target^3, 1e-6)
    k_mp = k_mppt_override === nothing ? k_auto : k_mppt_override

    cfg = KiteTurbineDynamics.ObjectiveConfig(;
        power_W=KW * 1000.0, v_rated=v_des, p_floor_kw=0.5 * KW,
        fos_target=target_fos_ring, fos_hard=target_fos_ring,
        min_wall_m=2e-3, t_over_D=0.055,
        rotor_count_mode=true, power_split=power_split, blocking_factor=blocking_factor,
    )
    base_sizing = KiteTurbineDynamics.size_beams_closed_form(dec, p, cfg)
    sizing = if T_lift_N !== nothing && auto_resize_rings
        upgrade_beam_sizing_for_tension(base_sizing, dec, T_lift_N, T_hub_est, cfg; scale_mult=1.0, fos_design=3.25)
    else
        base_sizing
    end

    α_h = SITE_DAISY.shear_exp
    wf = if use_shear
        (pos, t) -> [wind_at_altitude(v_wind, h_ref, max(pos[3], 1.0); hellmann_exponent=α_h), 0.0, 0.0]
    else
        (pos, t) -> [v_wind, 0.0, 0.0]
    end

    # Up to 3 passes (initial + up to 2 ring-beam FoS refinement passes if external tension causes live FoS < target)
    max_passes = (auto_resize_rings && T_lift_N !== nothing) ? 3 : 1
    scale_mult = 1.0
    last_res = nothing

    for pass in 1:max_passes
        if pass > 1
            sizing = upgrade_beam_sizing_for_tension(base_sizing, dec, T_lift_N, T_hub_est, cfg; scale_mult=scale_mult, fos_design=3.25)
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
        u = try
            settle_to_operational_state(
                sys, copy(u0), pc, 60.0;
                lift_device=lift, wind_fn=wf, n_op=n_op, backline=backline,
            )
        catch e
            elapsed = time() - t0
            @printf("[%s] %-26s | SETTLE_ERR: %s (%.1fs)\n", suite, label, sprint(showerror, e), elapsed)
            return (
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
            )
        end

        sys.k_mppt_ref[] = k_mp
        gnd_ri = (sys.nodes[sys.ring_ids[1]]::RingNode).ring_idx

        run_canonical_sim!(
            u, sys, pc, wf, max(round(Int, relax_s / dt), 1), dt;
            lift_device=lift, lin_damp=0.05, backline=backline,
        )

        # Windowed sampling (~4 chunks over win_s, with breaks_enabled=true)
        P_samples = Float64[]
        tau_samples = Float64[]
        w_samples = Float64[]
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
            push!(P_samples, tau_g * w_g / 1000.0)
            push!(tau_samples, tau_g)
            push!(w_samples, w_g)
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

        T_hub_ode = 0.5 * pc.rho * (fr.V_hub * hub_rotor.wind_factor)^2 * A_main * ct_at_tsr(fr.tsr) * cosd(elev_ode_deg)^2.0
        cap = compute_trpt_torque_capacity(u, sys, dec, T_lift_eff, theta_lift_deg, elev_ode_deg, T_hub_ode)
        tau_cap_ratio = isfinite(cap.tau_cap_min) ? (abs(tau_gnd_mean) / max(cap.tau_cap_min, 1e-6)) : 0.0

        # Diameter-scaled physical HMPE SK78 tether FoS (bypassing fixed TETHER_SWL in sim_frame.jl)
        F_break_phys = HMPE_UTS_BRAIDED_PA * π * (d_use / 2.0)^2
        fos_tether_phys = fr.T_max > 1e-9 ? (F_break_phys / fr.T_max) : Inf

        clearance_m = KiteTurbineDynamics.lowest_rotor_clearance(
            dec; ground_offset=GROUND_OFFSET, elevation_deg=elev_ode_deg
        )
        v_tip = abs(fr.omega_hub) * R_main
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
            "[%s] %-24s | %-11s | P=%7.2f kW | T=%8.0f N | Tmax=%7.0f N | slack=%2d | elev=%4.1f° | FoSr=%5.2f FoStP=%5.2f | Tel/Tset=%6.0f/%6.0f L=%+.2fm | p=%d | %.1fs\n",
            suite, label, status, P_ode_mech, T_lift_eff, fr.T_max, fr.n_slack,
            elev_ode_deg, fr.fos_ring, fos_tether_phys, w_Tel, w_Tset, w_L, pass, elapsed,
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
        )
        break
    end
    return last_res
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

function run_suite_designs(; backline_mode::Symbol=:active)
    out_path = joinpath(DATA_DIR, "stage3_ktd_ode_designs.csv")
    println("\n=== Suite A & B: KTD.jl ODE Anchor + Tension-Scaled Ladder [$backline_mode] -> $out_path ===")
    open(out_path, "w") do io
        write_csv_header(io)

        # --- Suite A: 5 kW bankderate2 anchor calibration ---
        write_csv_row(io, run_ktd_case("A_anchor", "anchor_5kw_flat11", X_5KW;
            L=18.8, KW=5.0, v_wind=11.0, k_mppt_override=K_MPPT_5KW_HONEST, use_shear=false, auto_resize_rings=false, backline_mode=backline_mode))
        write_csv_row(io, run_ktd_case("A_anchor", "anchor_5kw_shear11", X_5KW;
            L=18.8, KW=5.0, v_wind=11.0, k_mppt_override=K_MPPT_5KW_HONEST, use_shear=true, h_ref=9.4, auto_resize_rings=false, backline_mode=backline_mode))
        write_csv_row(io, run_ktd_case("A_anchor", "anchor_5kw_flat8", X_5KW;
            L=18.8, KW=5.0, v_wind=8.0, v_design=11.0, k_mppt_override=K_MPPT_5KW_HONEST, use_shear=false, auto_resize_rings=false, backline_mode=backline_mode))

        # --- Suite B: Tension-scaled single-support-point TRPT columns (1.5 kN .. 200 kN) ---
        # Each point sizes tether diameter to HMPE SK78 FoS>=3.5 and ring tubes to live ODE FoS>=2.5.
        suite_b_specs = [
            # (label, x_vec, L, KW, v_wind, v_design, T_lift_N, theta_lift_deg, elev_deg)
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

        for (lbl, xv, L, KW, vw, vd, T_N, th_deg, el_deg) in suite_b_specs
            r = run_ktd_case("B_ladder", lbl, xv;
                L=L, KW=KW, v_wind=vw, v_design=vd, T_lift_N=T_N,
                theta_lift_deg=th_deg, elev_deg=el_deg, auto_resize_rings=true, backline_mode=backline_mode)
            write_csv_row(io, r)
        end
    end
end

function run_suite_elevation(; backline_mode::Symbol=:active)
    out_path = joinpath(DATA_DIR, "stage3_ktd_elevation_sweep.csv")
    println("\n=== Suite C: Coupled Elevation-Angle & Tight-Line TRPT ODE Sweep [$backline_mode] -> $out_path ===")
    open(out_path, "w") do io
        write_csv_header(io)

        # C1: Falcon-matched TRPT at v=8 m/s driven by Stage 2 stationary-lifter T_lift(theta) curve
        # Exact values from data/stage2_lifter_elevation_tradeoff.csv (kitepower_falcon, v=8 m/s)
        falcon_v8_curve = [
            (40.0, 34335.0), (45.0, 34335.0), (50.0, 34335.0), (55.0, 34335.0),
            (60.0, 34335.0), (62.5, 34335.0), (65.0, 30453.0), (67.5, 24976.0),
            (70.0, 19900.0), (72.5, 15282.0), (75.0, 11171.0),
        ]
        # Use uniform 10 mm HMPE tether & ring sizing from max tension so geometry is fixed across the angle sweep
        for (th_deg, T_N) in falcon_v8_curve
            lbl = @sprintf("falcon_v8_th%.1f", th_deg)
            # Initial shaft elevation tracks ~0.55*theta_lift for smooth settling, then floats freely in ODE
            el_init = clamp(0.50 * th_deg, 20.0, 42.0)
            r = run_ktd_case("C1_falcon_v8_coupled", lbl, X_FALCON;
                L=95.0, KW=130.0, v_wind=8.0, v_design=10.0, tether_d=0.010, T_lift_N=T_N,
                theta_lift_deg=th_deg, elev_deg=el_init, auto_resize_rings=true, backline_mode=backline_mode)
            write_csv_row(io, r)
        end

        # C2: Constant T_lift = 34.335 kN at v=10 m/s across theta_lift = 40..75 deg (isolates geometric coupling)
        for th_deg in [40.0, 50.0, 60.0, 65.0, 70.0, 75.0]
            lbl = @sprintf("falcon_v10_constT_th%.0f", th_deg)
            el_init = clamp(0.50 * th_deg, 20.0, 42.0)
            r = run_ktd_case("C2_falcon_v10_constT", lbl, X_FALCON;
                L=95.0, KW=130.0, v_wind=10.0, tether_d=0.010, T_lift_N=34335.0,
                theta_lift_deg=th_deg, elev_deg=el_init, auto_resize_rings=true, backline_mode=backline_mode)
            write_csv_row(io, r)
        end

        # C3: 5 kW bankderate2 anchor elevation sweep at v=11 m/s (constant T_lift = 328.6 N)
        for th_deg in [45.0, 55.0, 60.0, 65.0, 70.0, 75.0]
            lbl = @sprintf("anchor_5kw_th%.0f", th_deg)
            el_init = clamp(0.45 * th_deg, 20.0, 38.0)
            r = run_ktd_case("C3_anchor_5kw_elev", lbl, X_5KW;
                L=18.8, KW=5.0, v_wind=11.0, k_mppt_override=K_MPPT_5KW_HONEST,
                T_lift_N=328.6, theta_lift_deg=th_deg, elev_deg=el_init, auto_resize_rings=false, backline_mode=backline_mode)
            write_csv_row(io, r)
        end
    end
end

function run_suite_multirotor(; backline_mode::Symbol=:active)
    out_path = joinpath(DATA_DIR, "stage3_ktd_multirotor_diagnostic.csv")
    println("\n=== Suite D: Coaxial Multi-Rotor Stack Diagnostic [$backline_mode] -> $out_path ===")
    open(out_path, "w") do io
        write_csv_header(io)
        # Compare n_rot = 1, 2, 3 at Falcon 34.335 kN, v=10 m/s, L=110 m
        specs = [
            ("stack_1rot_34.3kN", [14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5], 110.0, 130.0, 1.00),
            ("stack_2rot_34.3kN", [13.0, 3.6, 2.0, 6.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65], 110.0, 130.0, 0.55),
            ("stack_3rot_34.3kN", [12.0, 3.6, 2.0, 6.0, -0.2, 3.0, 8.0, 10.0, 0.72, 0.65], 125.0, 130.0, 0.40),
        ]
        for (lbl, xv, L, KW, psplit) in specs
            r = run_ktd_case("D_multirotor_diag", lbl, xv;
                L=L, KW=KW, v_wind=10.0, T_lift_N=34335.0, theta_lift_deg=65.0,
                elev_deg=30.0, power_split=psplit, auto_resize_rings=true, backline_mode=backline_mode)
            write_csv_row(io, r)
        end
    end
end

function main()
    mode = "all"
    backline_mode = :active
    for a in ARGS
        al = lowercase(a)
        if al in ("all", "designs", "elevation", "multirotor")
            mode = al
        elseif al == "--passive"
            backline_mode = :passive
        elseif al == "--active"
            backline_mode = :active
        else
            error("Unknown argument: $a")
        end
    end
    println("Stage 3 KTD.jl Campaign v4 | KTD HEAD = $KTD_GIT_REV ($KTD_GIT_FULL) | backline = $backline_mode | UTC = $(Dates.now(Dates.UTC)) | mode = $mode")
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
