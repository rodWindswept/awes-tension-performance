#!/usr/bin/env julia
# Stage 6 mass decomposition probe (2026-12-08, locked matrix against KTD 8bedc955).
#
# Uses the shared fixed-tension thrust-budget harness (run_stage3_ktd_campaign.jl):
#   fixed_tension_thrust_budget_N + decode_and_size_hardware + compute_stack_k_mppt
#
# Locked Rod rulings (2026-12-08):
#   1. Uniform r_hub (14.5 m Falcon / 17.5 m PN-14), uniform n_lines = 4, and
#      longer uniform deployment length L = 125 m (Falcon) / 155 m (PN-14)
#      across N = 1..4 — pure N-only comparison, no hand-set shrink table,
#      no power_split.
#   2. Circling-lifter mean elevation set 5 deg below each rig's Stage 2
#      tension-cap knee (global peak cycle-mean vertical lift & minimum
#      sky-anchor ripple across a ±7.5 deg circling cone):
#        - Falcon @ v_design = 10 m/s: theta_lift = 62.5 deg (knee 67.5 deg)
#        - PN-14  @ v_design = 12 m/s: theta_lift = 57.5 deg (knee 62.5 deg)
#   3. Legacy 6-line N=1 ladder cells kept only as separate cross-reference rows.
#
# No ODE. Read-only probe.
#
# Usage (KTD.jl root):
#   xvfb-run -a scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/probe_stage6_mass_decomposition.jl

using KiteTurbineDynamics, Printf

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const T_OVER_D = 0.055
const MIN_WALL = 2e-3

# (label, variant, x, L, KW, v_design, T_lift_N, theta, elev)
const CELLS = [
    # --- Falcon Option 3A: L = 95 m, r_hub = 9.0 m, r_bot = 4.5 m, n_lines = 4, v_design = 10 m/s, theta = 62.5 deg ---
    ("falcon_r1", :equal_share, [9.0, 4.5, 2.0, 4.0, -0.2, 1.0, 8.0, 10.0, 0.72, 0.65], 95.0, 130.0, 10.0, 34335.0, 62.5, 30.0),
    ("falcon_r2", :equal_share, [9.0, 4.5, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65], 95.0, 130.0, 10.0, 34335.0, 62.5, 30.0),
    ("falcon_r3", :equal_share, [9.0, 4.5, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.72, 0.65], 95.0, 130.0, 10.0, 34335.0, 62.5, 30.0),
    ("falcon_r4", :equal_share, [9.0, 4.5, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.72, 0.65], 95.0, 130.0, 10.0, 34335.0, 62.5, 30.0),
    ("falcon_ladder_r1_6l", :ladder_ref, [14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.50], 95.0, 130.0, 10.0, 34335.0, 62.5, 30.0),
    # --- PN-14 Option 3A: L = 115 m, r_hub = 11.0 m, r_bot = 4.4 m, n_lines = 4, v_design = 12 m/s, theta = 57.5 deg ---
    ("pn14_r1", :equal_share, [11.0, 4.4, 2.0, 4.0, -0.2, 1.0, 8.0, 10.0, 0.70, 0.65], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0),
    ("pn14_r2", :equal_share, [11.0, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0),
    ("pn14_r3", :equal_share, [11.0, 4.4, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.70, 0.65], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0),
    ("pn14_r4", :equal_share, [11.0, 4.4, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.70, 0.65], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0),
    ("pn14_ladder_r1_6l", :ladder_ref, [17.5, 4.4, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.70, 0.50], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0),
]

function decompose(label, variant, x, L, KW, v_des, T_lift_N, theta, elev)
    budget = fixed_tension_thrust_budget_N(T_lift_N, theta, elev)
    hw = decode_and_size_hardware(
        x; L=L, KW=KW, v_design=v_des,
        T_lift_N=T_lift_N, theta_lift_deg=theta, elev_deg=elev,
        thrust_budget_N=budget,
    )
    p = hw.p
    dec = hw.dec
    d_use = hw.d_use
    sizing = hw.sizing
    n_lines = hw.n_lines_int

    mppt = compute_stack_k_mppt(dec, p, n_lines, v_des, elev)
    k_mp = mppt.k_auto

    sys, u0, pc = KiteTurbineDynamics.build_system_from_v10(
        dec, 1.0, k_mp; tether_diameter=d_use, base_params=p,
        min_wall_m=MIN_WALL, beam_sizing=sizing)
    m_net = KiteTurbineDynamics.expansion_airborne_mass(sys, pc; include_lifter=false)

    design = dec.design
    radii = dec.radii
    n_l = design.n_lines
    m_tether = n_l * design.tether_length * (KiteTurbineDynamics.DYNEEMA_DENSITY * π * (d_use / 2)^2)
    m_rings = 0.0
    m_knuckle = 0.0
    for i in 2:length(radii)
        L_poly = 2.0 * radii[i] * sin(π / n_l)
        m_rings += KiteTurbineDynamics.ring_beam_mass(sizing.Do_per_ring[i], T_OVER_D, n_l, L_poly; min_wall_m=MIN_WALL)
        m_knuckle += n_l * KiteTurbineDynamics.knuckle_mass_at_ring(sizing.Do_per_ring[i], T_OVER_D, n_l)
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

    rot_rows = Tuple{Int,Float64,Float64,Float64,Float64,Float64,Float64}[]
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

    clearance = KiteTurbineDynamics.lowest_rotor_clearance(
        dec; ground_offset=GROUND_OFFSET, elevation_deg=elev)
    z_bot = dec.zs[dec.rotors[end].ring_idx]

    return (; label, variant, L, budget, T_axial_op=hw.T_axial_op, th_sum, m_net, m_parts,
            m_tether, m_rings, m_knuckle, m_expansion, m_main_blades, m_node_knuckles,
            rot_rows, T_lift_N, theta, elev, n_lines,
            n_active=dec.n_active, n_rings=dec.n_rings, r_hub=dec.design.r_hub,
            tether_d_mm=d_use * 1000.0, Do_max_mm=maximum(sizing.Do_per_ring) * 1000.0,
            clearance_m=clearance, alt_bot_m=z_bot * sind(elev),
            lift_ratio=m_net * 9.81 / (T_lift_N * sind(theta)),
            R_tip_max=mppt.R_tip_max, k_mp=k_mp)
end

function main()
    println("=== Stage 6 mass decomposition probe (locked uniform-r_hub matrix, KTD $(KTD_GIT_REV)) ===")
    rows = [decompose(c...) for c in CELLS]
    for d in rows
        @printf("\n%-20s [%s] L=%.0f m  T=%.0f N  θ=%.1f°  N=%d  lines=%d  r_hub=%.2f m\n",
            d.label, d.variant, d.L, d.T_lift_N, d.theta, d.n_active, d.n_lines, d.r_hub)
        @printf("  budget=%.0f N  T_ax_op=%.0f N  d=%.1f mm  Do_max=%.1f mm  k_mp=%.1f\n",
            d.budget, d.T_axial_op, d.tether_d_mm, d.Do_max_mm, d.k_mp)
        @printf("  m_net=%.1f kg (parts=%.1f): tether=%.1f  rings+kn=%.1f  blades+exp=%.1f  lift_use=%.1f%%\n",
            d.m_net, d.m_parts, d.m_tether, d.m_rings + d.m_knuckle,
            d.m_main_blades + d.m_expansion + d.m_node_knuckles, 100 * d.lift_ratio)
        @printf("  alt_bot=%.1f m  clearance=%.2f m  R_tip_max=%.2f m\n",
            d.alt_bot_m, d.clearance_m, d.R_tip_max)
        for (ri, r_ring, span, A, wf, bank, Ti) in d.rot_rows
            @printf("    rot %d: r=%.2f m  span=%.3f m  A=%.1f m²  wf=%.3f  bank=%.0f°  T_op=%.0f N\n",
                ri, r_ring, span, A, wf, bank, Ti)
        end
    end

    println("\n\n=== SUMMARY TABLE (KTD $(KTD_GIT_REV), fixed-tension equal-share contract) ===")
    @printf("%-20s | %2s | %5s | %6s | %7s | %7s | %7s | %6s | %7s | %7s | %8s\n",
        "cell", "N", "d_mm", "Do_mm", "m_net", "rings", "blades", "lift%", "clear_m", "T_ax_op", "budget_N")
    for d in rows
        @printf("%-20s | %2d | %5.1f | %6.1f | %7.1f | %7.1f | %7.1f | %5.1f%% | %7.2f | %7.0f | %8.0f\n",
            d.label, d.n_active, d.tether_d_mm, d.Do_max_mm, d.m_net,
            d.m_rings + d.m_knuckle, d.m_main_blades + d.m_expansion + d.m_node_knuckles,
            100 * d.lift_ratio, d.clearance_m, d.T_axial_op, d.budget)
    end
    println("\n=== PROBE COMPLETE ===")
end

main()
