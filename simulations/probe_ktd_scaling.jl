#!/usr/bin/env julia
# Quick calibration & feasibility probe of KiteTurbineDynamics.jl (HEAD eb2dbd5c)
# for Stage 3 of awes-tension-performance:
#   1) Reproduce signed 5 kW bankderate2 anchor (flat 11 m/s vs 1/7 shear)
#   2) Test properly sized scaled single-rotor TRPT columns (20 kW, 50 kW, 100 kW, 200 kW)
#      matched to Stage 2 lifter tensions (T_lift = 1.5 kN .. 60 kN)
#   3) Test 2-rotor / 3-rotor coaxial stacking behavior in unmodified KTD.jl

using KiteTurbineDynamics, Printf, LinearAlgebra

const KTD_ROOT = get(ENV, "KTD_ROOT", abspath(joinpath(@__DIR__, "..", "..", "KiteTurbineDynamics.jl")))
include(joinpath(KTD_ROOT, "scripts", "ode_gate_v13.jl"))

function run_case(
    label::String,
    x::Vector{Float64};
    L::Float64,
    KW::Float64,
    v_wind::Float64=11.0,
    tether_d::Union{Nothing,Float64}=nothing,
    k_mppt_override::Union{Nothing,Float64}=nothing,
    T_lift_N::Union{Nothing,Float64}=nothing,
    theta_lift_deg::Float64=70.0,
    elev_deg::Float64=30.0,
    use_shear::Bool=false,
    h_ref::Float64=10.0,
    blocking_factor::Float64=BLOCKING_WIND_FACTOR_5KW,
    power_split::Float64=0.6,
    n_op::Int=10_000,
    relax_s::Float64=4.0,
    win_s::Float64=10.0,
)
    t0 = time()
    p_base = params_daisy()
    p_scaled = params_at_length(p_base, L, KW)
    # Override wind, elevation, tether diameter if requested
    d_use = tether_d === nothing ? p_scaled.tether_diameter : tether_d
    p = override_params(
        p_scaled;
        v_wind_ref=v_wind,
        h_ref=h_ref,
        tether_diameter=d_use,
        elevation_angle=deg2rad(elev_deg),
        lifter_elevation=deg2rad(theta_lift_deg),
    )
    xv = copy(x)
    xv[4] = Float64(round(Int, clamp(xv[4], 3, 16)))
    xv[6] = Float64(round(Int, clamp(xv[6], 1, 4)))

    dec = design_from_vector_v10(
        xv, PROFILE_ELLIPTICAL, p;
        power_W=KW * 1000.0, v_rated=v_wind,
        cylinder_cone=true, rotor_count_mode=true,
        power_split=power_split, cone_slope_deg=22.0,
        rotor_spacing_frac=0.8, blocking_factor=blocking_factor,
    )

    clearance = KiteTurbineDynamics.lowest_rotor_clearance(
        dec; ground_offset=GROUND_OFFSET, elevation_deg=elev_deg
    )

    # Compute physically matched k_mppt if not overridden:
    # Target lambda_opt ~ 5.2 (peak cp_at_tsr) at operating wind v_wind
    hub_rotor = dec.rotors[1]
    R_main = dec.design.r_hub + hub_rotor.blade_tip_radius
    r_in = max(dec.design.r_hub + hub_rotor.blade_hub_radius, 0.0)
    A_main = π * (R_main^2 - r_in^2)
    v_eff = v_wind * hub_rotor.wind_factor
    lam_target = 5.4
    w_target = lam_target * v_eff / R_main
    cp_est = cp_at_tsr(lam_target) * cosd(elev_deg)^2.65 * cosd(hub_rotor.bank_angle_deg)^2.65
    P_est = 0.5 * p.rho * v_eff^3 * A_main * cp_est
    k_auto = (0.85 * P_est) / max(w_target^3, 1e-6)
    k_mp = k_mppt_override === nothing ? k_auto : k_mppt_override

    cfg = KiteTurbineDynamics.ObjectiveConfig(;
        power_W=KW * 1000.0, v_rated=v_wind, p_floor_kw=0.5 * KW,
        fos_target=2.5, fos_hard=2.5, min_wall_m=2e-3, t_over_D=0.055,
        rotor_count_mode=true, power_split=power_split, blocking_factor=blocking_factor,
    )
    sizing = KiteTurbineDynamics.size_beams_closed_form(dec, p, cfg)
    sys, u0, pc = KiteTurbineDynamics.build_system_from_v10(
        dec, 1.0, k_mp;
        tether_diameter=d_use, base_params=p, min_wall_m=2e-3,
        beam_sizing=sizing,
    )
    dt = KiteTurbineDynamics.stable_dt_for_system(sys, pc)
    m_net = KiteTurbineDynamics.expansion_airborne_mass(sys, pc; include_lifter=false)

    # Lifter setup: either sized to 1.5*m_net*g or explicit T_lift_N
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

    α_h = SITE_DAISY.shear_exp
    wf = if use_shear
        (pos, t) -> [wind_at_altitude(v_wind, h_ref, max(pos[3], 1.0); hellmann_exponent=α_h), 0.0, 0.0]
    else
        (pos, t) -> [v_wind, 0.0, 0.0]
    end

    N, Nr = sys.n_total, sys.n_ring
    u = try
        settle_to_operational_state(sys, copy(u0), pc, 60.0; lift_device=lift, wind_fn=wf, n_op=n_op)
    catch e
        @printf("%-24s | SETTLE REFUSED: %s (%.1fs)\n", label, sprint(showerror, e), time() - t0)
        return
    end
    sys.k_mppt_ref[] = k_mp

    hub_ri = (sys.nodes[sys.rotor.node_id]::RingNode).ring_idx
    gnd_ri = (sys.nodes[sys.ring_ids[1]]::RingNode).ring_idx

    run_canonical_sim!(u, sys, pc, wf, max(round(Int, relax_s / dt), 1), dt; lift_device=lift, lin_damp=0.05)
    P_samples = Float64[]
    nchunks = 2
    chunk_s = win_s / nchunks
    t_now = 0.0
    for _ in 1:nchunks
        run_canonical_sim!(u, sys, pc, wf, max(round(Int, chunk_s / dt), 1), dt; lift_device=lift, lin_damp=0.05, breaks_enabled=true)
        t_now += chunk_s
        w_g = u[6N + Nr + gnd_ri]
        tau_g, _ = get_generator_torque(u, sys, pc, t_now, wf; brake_engaged=sys.brake_engaged[])
        push!(P_samples, tau_g * w_g / 1000.0)
    end
    fr = capture_frame(u, sys, pc, t_now, wf, lift)
    tr = twist_report(u, sys, N, Nr)
    P_mean = sum(P_samples) / length(P_samples)
    v_tip = abs(fr.omega_hub) * R_main
    psi_T = (P_mean * 1000.0) / max(lift.T_ref, 1e-6)
    @printf(
        "%-24s | P=%7.2f kW | T_lift=%8.1f N | psiT=%6.2f | w=%5.2f | tsr=%4.2f | vtip=%5.1f | FoS_r=%5.2f | FoS_t=%5.2f | tw=%.3f%s | m=%6.1f kg | R=%.2f | n=%d/%d | brk=%s | %.1fs\n",
        label, P_mean, lift.T_ref, psi_T, fr.omega_gnd, fr.tsr, v_tip,
        fr.fos_ring, fr.fos_tether, tr.max_ratio, tr.crossed ? "!" : " ",
        m_net, R_main, dec.design.n_lines, dec.n_rings,
        sys.any_broken[] ? "Y" : "N", time() - t0,
    )
end

println("=== Stage 3 KTD.jl Scaling & Stacking Probe (HEAD eb2dbd5c) ===")

# 1. Signed 5 kW bankderate2 winner
winner_csv = joinpath(KTD_ROOT, "scripts", "results", "v13_5kw_masslift_len18.8_rotorcount_bankderate2", "best_vector.csv")
x_5kw = [parse(Float64, s) for s in split(strip(read(winner_csv, String)), ",")]
run_case("5kW_anchor_flat11", x_5kw; L=18.8, KW=5.0, v_wind=11.0, k_mppt_override=K_MPPT_5KW_HONEST, use_shear=false)
run_case("5kW_anchor_shear11", x_5kw; L=18.8, KW=5.0, v_wind=11.0, k_mppt_override=K_MPPT_5KW_HONEST, use_shear=true, h_ref=9.4)

# 2. Properly sized 20 kW single-rotor (>10 kW/rotor), scaled tether & ring
# [r_hub, r_bot, target_Lr, n_lines, dens_prof, n_rot, bank_t, bank_b, bscale_t, bscale_b]
x_20kw = [7.5, 1.5, 2.2, 6.0, -0.3, 1.0, 10.0, 10.0, 0.9, 0.9]
run_case("20kW_1rot_1.5kN", x_20kw; L=32.0, KW=20.0, v_wind=11.0, tether_d=0.004, T_lift_N=1500.0)

# 3. 50 kW single-rotor matched to ~5 kN
x_50kw = [11.5, 2.2, 2.0, 8.0, -0.3, 1.0, 10.0, 10.0, 0.9, 0.9]
run_case("50kW_1rot_5kN", x_50kw; L=48.0, KW=50.0, v_wind=11.0, tether_d=0.006, T_lift_N=5000.0)

# 4. 100 kW single-rotor matched to Falcon 34.3 kN lift line
x_100kw = [15.5, 3.0, 1.8, 10.0, -0.2, 1.0, 10.0, 10.0, 0.9, 0.9]
run_case("100kW_1rot_34.3kN", x_100kw; L=65.0, KW=100.0, v_wind=10.0, tether_d=0.009, T_lift_N=34340.0)

# 5. Coaxial 2-rotor & 3-rotor stack probe at 50 kW (25 kW/rotor, 17 kW/rotor)
x_50kw_2r = [9.0, 2.2, 1.8, 8.0, -0.2, 2.0, 10.0, 10.0, 0.9, 0.9]
run_case("50kW_2rot_10kN", x_50kw_2r; L=55.0, KW=50.0, v_wind=11.0, tether_d=0.006, T_lift_N=10000.0, power_split=0.55)

x_50kw_3r = [8.0, 2.2, 1.8, 8.0, -0.2, 3.0, 10.0, 10.0, 0.9, 0.9]
run_case("50kW_3rot_10kN", x_50kw_3r; L=65.0, KW=50.0, v_wind=11.0, tether_d=0.006, T_lift_N=10000.0, power_split=0.40)
