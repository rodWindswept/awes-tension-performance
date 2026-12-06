#!/usr/bin/env julia
# Stage 6 work item 1 — mass decomposition probe (2026-12-06).
# Why does aloft mass RISE with rotor count (1.34× at 2 rotors) when the
# blade span³ law should make equal-area splits CHEAPER?  This probe runs the
# EXACT campaign sizing path (design_from_vector_v10 -> size_beams_closed_form
# -> upgrade_beam_sizing_for_tension -> build_system_from_v10) and prints the
# per-component mass: tether / ring beams / knuckles / main-rotor blades /
# expansion assemblies / blade-node knuckles, plus per-rotor geometry and the
# vertical-support terms (work item 0).
#
# No ODE. Read-only probe — no src changes.
#
# Usage (KTD.jl root):
#   DISPLAY=:77 scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/probe_stage6_mass_decomposition.jl

using KiteTurbineDynamics, Printf

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const BF = BLOCKING_WIND_FACTOR_5KW
const T_OVER_D = 0.055
const MIN_WALL = 2e-3

const CELLS = [
    # (label, point, x, L, KW, v_wind, v_design, T_lift_N, theta, elev, power_split)
    ("falcon_r1_ladder", :falcon, [14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5],
        95.0, 130.0, 10.0, 10.0, 34335.0, 65.0, 30.0, 0.60),
    ("falcon_r2_base85", :falcon, [13.05, 3.6, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65],
        95.0, 130.0, 10.0, 10.0, 34335.0, 65.0, 30.0, 0.55),
    ("falcon_r3_base85", :falcon, [12.04, 3.6, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.72, 0.65],
        95.0, 130.0, 10.0, 10.0, 34335.0, 65.0, 30.0, 0.50),
    ("falcon_r4_base85", :falcon, [11.46, 3.6, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.68, 0.60],
        95.0, 130.0, 10.0, 10.0, 34335.0, 65.0, 30.0, 0.45),
    ("pn14_r1_ladder", :pn14, [17.5, 4.4, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.70, 0.5],
        115.0, 260.0, 10.0, 12.0, 60000.0, 62.5, 30.0, 0.60),
    ("pn14_r2_base85", :pn14, [15.75, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65],
        115.0, 260.0, 10.0, 12.0, 60000.0, 57.5, 30.0, 0.55),
    ("pn14_r3_base85", :pn14, [14.52, 4.4, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.70, 0.65],
        115.0, 260.0, 10.0, 12.0, 60000.0, 57.5, 30.0, 0.50),
    ("pn14_r4_base85", :pn14, [13.83, 4.4, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.66, 0.60],
        115.0, 260.0, 10.0, 12.0, 60000.0, 57.5, 30.0, 0.45),
]

function decompose(label, point, x, L, KW, v_wind, v_des, T_lift_N, theta, elev, ps)
    p_base = params_daisy()
    p_scaled = params_at_length(p_base, L, KW)
    xv = copy(x)
    xv[4] = Float64(round(Int, clamp(xv[4], 3, 16)))
    xv[6] = Float64(round(Int, clamp(xv[6], 1, 4)))
    n_lines = Int(xv[4])

    p_tmp = override_params(p_scaled;
        v_wind_ref=v_des, h_ref=10.0,
        elevation_angle=deg2rad(elev), lifter_elevation=deg2rad(theta))
    dec_pre = design_from_vector_v10(xv, PROFILE_ELLIPTICAL, p_tmp;
        power_W=KW * 1000.0, v_rated=v_des, cylinder_cone=true, rotor_count_mode=true,
        power_split=ps, cone_slope_deg=22.0, rotor_spacing_frac=0.8, blocking_factor=BF)
    hub_pre = dec_pre.rotors[1]
    R_main_pre = dec_pre.design.r_hub + hub_pre.blade_tip_radius
    r_in_pre = max(dec_pre.design.r_hub + hub_pre.blade_hub_radius, 0.0)
    A_main_pre = π * (R_main_pre^2 - r_in_pre^2)
    v_eff_pre = max(v_des, v_wind) * hub_pre.wind_factor
    T_hub_est = 0.5 * p_tmp.rho * v_eff_pre^2 * A_main_pre * ct_at_tsr(5.4) * cosd(elev)^2.0

    d_use = size_tether_diameter(T_lift_N + T_hub_est, n_lines; fos_target=3.5, d_min_m=0.003)
    p = override_params(p_scaled;
        v_wind_ref=v_des, h_ref=10.0, tether_diameter=d_use,
        elevation_angle=deg2rad(elev), lifter_elevation=deg2rad(theta))

    dec = design_from_vector_v10(xv, PROFILE_ELLIPTICAL, p;
        power_W=KW * 1000.0, v_rated=v_des, cylinder_cone=true, rotor_count_mode=true,
        power_split=ps, cone_slope_deg=22.0, rotor_spacing_frac=0.8, blocking_factor=BF)

    cfg = KiteTurbineDynamics.ObjectiveConfig(;
        power_W=KW * 1000.0, v_rated=v_des, p_floor_kw=0.5 * KW,
        fos_target=2.5, fos_hard=2.5, min_wall_m=MIN_WALL, t_over_D=T_OVER_D,
        rotor_count_mode=true, power_split=ps, blocking_factor=BF)
    base_sizing = KiteTurbineDynamics.size_beams_closed_form(dec, p, cfg)
    sizing = upgrade_beam_sizing_for_tension(
        base_sizing, dec, T_lift_N, T_hub_est, cfg; scale_mult=1.0, fos_design=3.25)

    # k_mppt (same path as the campaign; not used in mass, but build needs it)
    hub = dec.rotors[1]
    R_main = dec.design.r_hub + hub.blade_tip_radius
    v_eff = v_wind * hub.wind_factor
    w_tsr = 5.4 * v_eff / max(R_main, 0.5)
    w_cap = 82.0 / max(R_main, 0.5)
    w_target = min(w_tsr, w_cap)
    lam_op = w_target * R_main / max(v_eff, 0.5)
    cp_est = safe_cp_bem(n_lines, lam_op) * cosd(elev)^2.65 * cosd(hub.bank_angle_deg)^2.65
    P_est = 0.5 * p.rho * v_eff^3 * (π * (R_main^2 - r_in_pre^2)) * cp_est
    k_mp = (0.88 * P_est) / max(w_target^3, 1e-6)

    sys, u0, pc = KiteTurbineDynamics.build_system_from_v10(
        dec, 1.0, k_mp; tether_diameter=d_use, base_params=p,
        min_wall_m=MIN_WALL, beam_sizing=sizing)
    m_net = KiteTurbineDynamics.expansion_airborne_mass(sys, pc; include_lifter=false)

    # ── decomposition (mirrors _closed_form_airborne_mass) ──
    design = dec.design
    radii = dec.radii
    n_l = design.n_lines
    m_tether = n_l * design.tether_length * (KiteTurbineDynamics.DYNEEMA_DENSITY * π * (d_use / 2)^2)
    m_rings = 0.0
    m_knuckle = 0.0
    ring_rows = Tuple{Float64, Float64}[]
    for i in 2:length(radii)
        L_poly = 2.0 * radii[i] * sin(π / n_l)
        rb = KiteTurbineDynamics.ring_beam_mass(sizing.Do_per_ring[i], T_OVER_D, n_l, L_poly; min_wall_m=MIN_WALL)
        kn = n_l * KiteTurbineDynamics.knuckle_mass_at_ring(sizing.Do_per_ring[i], T_OVER_D, n_l)
        m_rings += rb
        m_knuckle += kn
        push!(ring_rows, (radii[i], rb + kn))
    end
    exp_params = KiteTurbineDynamics.expansion_params_from_rotors(dec.rotors, length(radii), n_l)
    m_expansion = sum(er -> er.mass, exp_params; init=0.0)
    m_main_blades = 0.0
    for rot in dec.rotors
        if rot.ring_idx == length(radii)
            span = rot.blade_tip_radius - rot.blade_hub_radius
            m_main_blades += n_l * KiteTurbineDynamics.M_BLADE_REF_KG * span^3
        end
    end
    n_blade_nodes = n_l + sum(er -> er.n_blades, exp_params; init=0)
    m_node_knuckles = n_blade_nodes * KiteTurbineDynamics.OPT_KNUCKLE_MASS_KG
    m_parts = m_tether + m_rings + m_knuckle + m_expansion + m_main_blades + m_node_knuckles

    # per-rotor geometry + thrust estimate
    rot_rows = Tuple{Float64, Float64, Float64, Float64, Float64, Float64, Float64}[]
    th_sum = 0.0
    for (ri, rot) in enumerate(dec.rotors)
        r_ring = radii[rot.ring_idx]
        A_i = π * ((r_ring + rot.blade_tip_radius)^2 - max(r_ring + rot.blade_hub_radius, 0.0)^2)
        span_i = rot.blade_tip_radius - rot.blade_hub_radius
        v_i = v_des * rot.wind_factor
        T_i = 0.5 * p.rho * v_i^2 * A_i * ct_at_tsr(5.4) * cosd(elev)^2.0
        th_sum += T_i
        push!(rot_rows, (ri, r_ring, span_i, A_i, rot.wind_factor, rot.bank_angle_deg, T_i))
    end

    return (; label, m_net, m_parts, m_tether, m_rings, m_knuckle, m_expansion,
            m_main_blades, m_node_knuckles, ring_rows, rot_rows, th_sum,
            T_lift_N, theta, elev, n_lines, n_active=dec.n_active, n_rings=dec.n_rings)
end

function main()
    println("=== Stage 6 mass decomposition probe ===")
    for (label, point, x, L, KW, vw, vd, T_N, th, el, ps) in CELLS
        d = decompose(label, point, x, L, KW, vw, vd, T_N, th, el, ps)
        @printf("\n%s  (T=%.0f N, θ=%.1f°, elev=%.0f°, N=%d, rings=%d)\n",
            d.label, d.T_lift_N, d.theta, d.elev, d.n_active, d.n_rings)
        @printf("  m_net (ODE)      = %8.1f kg\n", d.m_net)
        @printf("  m_parts (sum)    = %8.1f kg\n", d.m_parts)
        @printf("    tether         = %8.1f kg\n", d.m_tether)
        @printf("    ring beams     = %8.1f kg\n", d.m_rings)
        @printf("    ring knuckles  = %8.1f kg\n", d.m_knuckle)
        @printf("    main blades    = %8.1f kg\n", d.m_main_blades)
        @printf("    expansion asms = %8.1f kg\n", d.m_expansion)
        @printf("    blade knuckles = %8.1f kg\n", d.m_node_knuckles)
        @printf("  vertical support: T·sin(θ_lift)=%8.0f N,  m_net·g=%8.0f N,  ratio=%.1f%%\n",
            d.T_lift_N * sind(d.theta), d.m_net * 9.81, 100 * d.m_net * 9.81 / (d.T_lift_N * sind(d.theta)))
        @printf("  rotor thrust Σ (design est) = %8.0f N\n", d.th_sum)
        for (ri, r_ring, span, A, wf, bank, Ti) in d.rot_rows
            @printf("    rotor %d: ring=%.2f m  span=%.3f m  A=%.1f m²  wind_f=%.3f  bank=%.0f°  T_est=%.0f N\n",
                ri, r_ring, span, A, wf, bank, Ti)
        end
        for (rr, rm) in d.ring_rows
            @printf("      ring @ r=%.2f m: beam+knuckle mass = %.1f kg\n", rr, rm)
        end
    end
end

main()
