#!/usr/bin/env julia
# No-ODE contract tests for the Stage 6 fixed-tension thrust-budget harness
# (simulations/run_stage3_ktd_campaign.jl).
#
# Run from the KTD repo root:
#   xvfb-run -a scripts/ktd-julia /home/rod/Documents/GitHub/awes-tension-performance/simulations/check_stage6_harness.jl
#
# Every testset below exercises real physical/structural contracts and will fail
# if the underlying harness or KTD sizing convention regresses:
#   1. Fixed-tension thrust budget: decoded rotor geometries across N = 1..4
#      deliver equal thrust shares summing to the exact budget, are independent
#      of power_split and KW (with a power-mode negative control), and show the
#      annulus blade-mass drop with N.
#   2. Hardware freeze & N = 1 inversion identity: decode_and_size_hardware
#      structurally rejects a v_wind kwarg, and feeding a legacy N = 1 machine's
#      own sizing-point thrust back into thrust-budget mode reproduces that
#      machine bit-for-bit.
#   3. Tip-speed-cap binding & k_mppt freeze: uses wind/cap pairs that genuinely
#      hit the cap (no skipped guards), proves k_auto mutates with flown wind
#      without the freeze, proves k_mppt_wind freezes k_auto at v_design, and
#      verifies multi-rotor k_auto sums all rotors.
#   4. Per-ring stack ODE thrust diagnostic: verifies compute_stack_ode_thrust
#      matches main-rotor + disc_rotor_forces under both flat wind and 1/7
#      altitude wind shear, reads each ring's local wind (lower than hub wind
#      under shear), and reads each ring's own angular velocity omega[ring_ri].

include("/home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage3_ktd_campaign.jl")
using Test

const FALCON_T = 34335.0   # N
const FALCON_TH = 65.0     # deg
const FALCON_EL = 30.0     # deg

# Independent sizing-point thrust computed directly from a decoded rotor's
# geometry and local decode wind (KTD BEM raw-annulus cos(elev)^2.0 convention).
function decoded_rotor_sizing_thrust(dec, rot, elev_deg::Float64; tsr::Float64=4.1)
    r_ring = dec.radii[rot.ring_idx]
    r_out = r_ring + rot.blade_tip_radius
    r_in = max(r_ring + rot.blade_hub_radius, 0.0)
    A_i = π * (r_out^2 - r_in^2)
    return cosd(elev_deg)^2.0 * 0.5 * BEM.ρ_AIR * rot.v_wind^2 * A_i * ct_at_tsr(tsr)
end

@testset "fixed-tension thrust budget: decoded geometry & power_split independence" begin
    b = fixed_tension_thrust_budget_N(FALCON_T, FALCON_TH, FALCON_EL)
    T_ax_expected = FALCON_T * cosd(FALCON_TH - FALCON_EL)
    @test isapprox(T_ax_expected, 28125.6; atol=0.05)  # handover §3 sky-anchor axial component
    @test isapprox(b, T_ax_expected * (ct_at_tsr(4.1) / ct_at_tsr(5.4)); rtol=1e-12)

    blade_masses = Float64[]
    for n_rot in 1:4
        xv = copy(X_FALCON)
        xv[4] = 4.0
        xv[6] = Float64(n_rot)

        ref_hw = nothing
        for ps in (0.40, 0.60, 1.00)
            hw = decode_and_size_hardware(
                xv; L=95.0, KW=130.0, v_design=10.0,
                T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
                power_split=ps, thrust_budget_N=b,
            )
            @test length(hw.dec.rotors) == n_rot
            # Check ACTUAL decoded rotor thrust shares, not echoed inputs:
            T_shares = [decoded_rotor_sizing_thrust(hw.dec, r, FALCON_EL) for r in hw.dec.rotors]
            @test all(Ti -> isapprox(Ti, b / n_rot; rtol=1e-9), T_shares)
            @test isapprox(sum(T_shares), b; rtol=1e-9)

            if ref_hw === nothing
                ref_hw = hw
            else
                # Decoded geometry, tether, and rings must be invariant to power_split
                @test [r.blade_tip_radius for r in hw.dec.rotors] == [r.blade_tip_radius for r in ref_hw.dec.rotors]
                @test [r.blade_hub_radius for r in hw.dec.rotors] == [r.blade_hub_radius for r in ref_hw.dec.rotors]
                @test hw.d_use == ref_hw.d_use
                @test hw.sizing.Do_per_ring == ref_hw.sizing.Do_per_ring
            end
        end

        # Blade geometry must also be independent of KW in explicit fixed-tension mode
        hw_kw300 = decode_and_size_hardware(
            xv; L=95.0, KW=300.0, v_design=10.0,
            T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
            power_split=0.50, thrust_budget_N=b,
        )
        @test [r.blade_tip_radius for r in hw_kw300.dec.rotors] == [r.blade_tip_radius for r in ref_hw.dec.rotors]
        @test [r.blade_hub_radius for r in hw_kw300.dec.rotors] == [r.blade_hub_radius for r in ref_hw.dec.rotors]

        # Track total blade mass (span^3 law) across N = 1..4
        m_blades = sum(
            ref_hw.n_lines_int * KiteTurbineDynamics.M_BLADE_REF_KG * (r.blade_tip_radius - r.blade_hub_radius)^3
            for r in ref_hw.dec.rotors
        )
        push!(blade_masses, m_blades)
    end

    # Annulus equal-share sizing drops total blade mass sharply from N=1..3;
    # at N=4 on L=95 m with unshrunk r_hub=14.5 m, rotor 4 drops to alt=4 m
    # (ground strike + low sheared v_i), so verify strict N=1..4 monotonicity
    # on a tall tether (L=180 m) where all 4 rotors stay clear of ground shear.
    @test blade_masses[1] > blade_masses[2] > blade_masses[3]
    @test blade_masses[4] < 0.30 * blade_masses[1]

    tall_blade_masses = Float64[]
    for n_rot in 1:4
        xv = copy(X_FALCON); xv[4] = 4.0; xv[6] = Float64(n_rot)
        hw = decode_and_size_hardware(
            xv; L=180.0, KW=130.0, v_design=10.0,
            T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
            thrust_budget_N=b,
        )
        push!(tall_blade_masses, sum(
            hw.n_lines_int * KiteTurbineDynamics.M_BLADE_REF_KG * (r.blade_tip_radius - r.blade_hub_radius)^3
            for r in hw.dec.rotors
        ))
    end
    @test tall_blade_masses[1] > tall_blade_masses[2] > tall_blade_masses[3] > tall_blade_masses[4]
    @test tall_blade_masses[4] < 0.15 * tall_blade_masses[1]

    # Negative control: in legacy power mode (thrust_budget_N=nothing), power_split MUST move blade spans
    xv2 = copy(X_FALCON)
    xv2[4] = 4.0
    xv2[6] = 2.0
    hw_p40 = decode_and_size_hardware(
        xv2; L=95.0, KW=130.0, v_design=10.0,
        T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
        power_split=0.40, thrust_budget_N=nothing,
    )
    hw_p80 = decode_and_size_hardware(
        xv2; L=95.0, KW=130.0, v_design=10.0,
        T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
        power_split=0.80, thrust_budget_N=nothing,
    )
    @test hw_p80.dec.rotors[1].blade_tip_radius > 1.15 * hw_p40.dec.rotors[1].blade_tip_radius
    println("  decoded equal-share thrust = $(round(b; digits=1)) N across N=1..4; blade mass $(round.(blade_masses; digits=1)) kg")
end

@testset "hardware freeze & N=1 inversion identity" begin
    b = fixed_tension_thrust_budget_N(FALCON_T, FALCON_TH, FALCON_EL)

    # Structural contract: decode_and_size_hardware must NOT accept v_wind
    @test_throws MethodError decode_and_size_hardware(
        copy(X_FALCON); L=95.0, KW=130.0, v_design=10.0, v_wind=15.0,
        T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
        thrust_budget_N=b,
    )

    # N=1 degenerate inversion identity: legacy power-mode N=1 machine's own
    # sizing-point annulus thrust fed into thrust-budget mode must reproduce it.
    hw_pow = decode_and_size_hardware(
        copy(X_FALCON); L=95.0, KW=130.0, v_design=10.0,
        T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
        thrust_budget_N=nothing,
    )
    @test hw_pow.dec.rotors[1].wind_factor == 1.0
    T_self = decoded_rotor_sizing_thrust(hw_pow.dec, hw_pow.dec.rotors[1], FALCON_EL)
    hw_inv = decode_and_size_hardware(
        copy(X_FALCON); L=95.0, KW=130.0, v_design=10.0,
        T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
        thrust_budget_N=T_self,
    )
    @test isapprox(hw_inv.dec.rotors[1].blade_tip_radius, hw_pow.dec.rotors[1].blade_tip_radius; rtol=1e-9)
    @test isapprox(hw_inv.dec.rotors[1].blade_hub_radius, hw_pow.dec.rotors[1].blade_hub_radius; rtol=1e-9)
    @test hw_inv.d_use == hw_pow.d_use
    @test all(isapprox.(hw_inv.sizing.Do_per_ring, hw_pow.sizing.Do_per_ring; rtol=1e-9))
    println("  v_wind kwarg rejected; N=1 power->thrust self-inversion exact (T_self=$(round(T_self; digits=1)) N)")
end

@testset "tip-speed-cap binding & k_mppt freeze contract" begin
    @test k_mppt_wind(15.0, 10.0, true) == 10.0
    @test k_mppt_wind(10.0, 10.0, true) == 10.0
    @test k_mppt_wind(15.0, 10.0, false) == 15.0
    @test k_mppt_wind(15.0, 15.0, true) == 15.0

    b = fixed_tension_thrust_budget_N(FALCON_T, FALCON_TH, FALCON_EL)
    xv2 = copy(X_FALCON)
    xv2[4] = 4.0
    xv2[6] = 2.0
    hw2 = decode_and_size_hardware(
        xv2; L=95.0, KW=130.0, v_design=10.0,
        T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
        thrust_budget_N=b,
    )

    # Case A: Stage 6 tip-cap audit point (v_wind=15 m/s, v_tip_cap=72 m/s) — cap MUST bind
    m_des_72 = compute_stack_k_mppt(hw2.dec, hw2.p, hw2.n_lines_int, 10.0, FALCON_EL; v_tip_cap=72.0)
    m_hi_72  = compute_stack_k_mppt(hw2.dec, hw2.p, hw2.n_lines_int, 15.0, FALCON_EL; v_tip_cap=72.0)
    @test m_hi_72.w_cap < m_hi_72.w_tsr                 # unconditional: fails if cap does not bind
    @test m_hi_72.w_target == m_hi_72.w_cap
    @test m_hi_72.k_auto > 1.05 * m_des_72.k_auto       # proves raw v_wind mutates k_auto above cap

    # With freeze enabled, k_mppt_wind feeds v_design=10 so k_auto stays bit-identical
    m_frz_72 = compute_stack_k_mppt(
        hw2.dec, hw2.p, hw2.n_lines_int, k_mppt_wind(15.0, 10.0, true), FALCON_EL; v_tip_cap=72.0
    )
    @test m_frz_72.k_auto == m_des_72.k_auto

    # Case B: default 82 m/s cap at high wind (v_wind=17 m/s on N=2; v_wind=16 m/s on N=1) — cap MUST bind
    m_des_82 = compute_stack_k_mppt(hw2.dec, hw2.p, hw2.n_lines_int, 10.0, FALCON_EL; v_tip_cap=82.0)
    m_hi_82  = compute_stack_k_mppt(hw2.dec, hw2.p, hw2.n_lines_int, 17.0, FALCON_EL; v_tip_cap=82.0)
    @test m_hi_82.w_cap < m_hi_82.w_tsr
    @test m_hi_82.k_auto > 1.05 * m_des_82.k_auto
    m_frz_82 = compute_stack_k_mppt(
        hw2.dec, hw2.p, hw2.n_lines_int, k_mppt_wind(17.0, 10.0, true), FALCON_EL; v_tip_cap=82.0
    )
    @test m_frz_82.k_auto == m_des_82.k_auto

    # Multi-rotor k_auto must sum ALL rotors, not hub rotor alone
    hub_rot = hw2.dec.rotors[1]
    r_out1 = hw2.dec.radii[hub_rot.ring_idx] + hub_rot.blade_tip_radius
    r_in1 = max(hw2.dec.radii[hub_rot.ring_idx] + hub_rot.blade_hub_radius, 0.0)
    v1 = 10.0 * hub_rot.wind_factor
    lam1 = m_des_82.w_target * r_out1 / v1
    P1_only = 0.5 * hw2.p.rho * v1^3 * π * (r_out1^2 - r_in1^2) *
        safe_cp_bem(hw2.n_lines_int, lam1) * cosd(FALCON_EL)^2.65 * cosd(hub_rot.bank_angle_deg)^2.65
    k1_only = (0.88 * P1_only) / m_des_82.w_target^3
    @test m_des_82.k_auto > 1.7 * k1_only
    println("  cap binds at v=15/cap72 (k_auto $(round(m_des_72.k_auto; digits=1)) -> $(round(m_hi_72.k_auto; digits=1))) and v=17/cap82 ($(round(m_des_82.k_auto; digits=1)) -> $(round(m_hi_82.k_auto; digits=1))); frozen k_auto exact")
end

@testset "compute_stack_ode_thrust: flat wind, altitude wind shear, per-ring omega" begin
    b = fixed_tension_thrust_budget_N(FALCON_T, FALCON_TH, FALCON_EL)
    xv3 = copy(X_FALCON)
    xv3[4] = 4.0
    xv3[6] = 3.0
    hw3 = decode_and_size_hardware(
        xv3; L=95.0, KW=130.0, v_design=10.0,
        T_lift_N=FALCON_T, theta_lift_deg=FALCON_TH, elev_deg=FALCON_EL,
        thrust_budget_N=b,
    )
    mp3 = compute_stack_k_mppt(hw3.dec, hw3.p, hw3.n_lines_int, 10.0, FALCON_EL)
    sys, u0, pc = KiteTurbineDynamics.build_system_from_v10(
        hw3.dec, 1.0, mp3.k_auto;
        tether_diameter=hw3.d_use, base_params=hw3.p,
        min_wall_m=2e-3, beam_sizing=hw3.sizing,
    )
    u = copy(u0)
    N = sys.n_total
    Nr = sys.n_ring
    # Set steady spinning speed across all rings
    for ri in 1:Nr
        u[6N + Nr + ri] = mp3.w_target
    end

    # 1. Flat wind: must match hub + all expansion rotors and exceed hub-only thrust by > 2x
    wf_flat = (pos, t) -> [10.0, 0.0, 0.0]
    T_flat = compute_stack_ode_thrust(u, sys, pc, wf_flat, 0.0)

    hub_gid = sys.rotor.node_id
    hub_pos = @view u[(3 * (hub_gid - 1) + 1):(3 * hub_gid)]
    elev_live = atan(hub_pos[3], sqrt(hub_pos[1]^2 + hub_pos[2]^2))
    v_hub = 10.0 * sys.rotor.wind_factor
    T_hub_only = 0.5 * pc.rho * v_hub^2 * KiteTurbineDynamics.main_rotor_swept_area(sys) *
        ct_at_tsr(mp3.w_target * sys.rotor.radius / v_hub) * cos(elev_live)^2.0
    @test T_flat > 2.0 * T_hub_only

    # 2. Altitude wind shear (Hellmann 1/7): lower rings are lower -> lower local wind -> strictly
    #    less total thrust than replicating hub wind at every ring.
    α_h = SITE_DAISY.shear_exp
    wf_shear = (pos, t) -> [wind_at_altitude(10.0, 10.0, max(pos[3], 1.0); hellmann_exponent=α_h), 0.0, 0.0]
    v_at_hub_shear = norm(wf_shear(hub_pos, 0.0))
    wf_hub_const = (pos, t) -> [v_at_hub_shear, 0.0, 0.0]

    T_shear = compute_stack_ode_thrust(u, sys, pc, wf_shear, 0.0)
    T_hub_replicated = compute_stack_ode_thrust(u, sys, pc, wf_hub_const, 0.0)
    @test T_shear < 0.98 * T_hub_replicated

    # 3. Differential ring spin rate: perturbing a lower rotor ring's omega must change T_stack
    u_diff = copy(u)
    er1_ri = (sys.nodes[sys.ring_ids[sys.expansion_rotors[1].ring_idx]]::RingNode).ring_idx
    u_diff[6N + Nr + er1_ri] = 0.5 * mp3.w_target
    T_diff = compute_stack_ode_thrust(u_diff, sys, pc, wf_flat, 0.0)
    @test !isapprox(T_diff, T_flat; rtol=1e-3)
    println("  N=3 stack ODE thrust: flat=$(round(T_flat; digits=0)) N (hub-only=$(round(T_hub_only; digits=0)) N), shear=$(round(T_shear; digits=0)) N vs hub-wind-replicated=$(round(T_hub_replicated; digits=0)) N")
end

@testset "auto_tune_k_mppt & ode_rope_drag_power contract" begin
    b = fixed_tension_thrust_budget_N(FALCON_T, 62.5, 30.0)
    x_small = [9.0, 4.5, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65]
    x_large = [14.5, 3.6, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65]

    hw_s = decode_and_size_hardware(x_small; L=95.0, KW=130.0, v_design=10.0,
        T_lift_N=FALCON_T, theta_lift_deg=62.5, elev_deg=30.0, thrust_budget_N=b)
    hw_l = decode_and_size_hardware(x_large; L=125.0, KW=130.0, v_design=10.0,
        T_lift_N=FALCON_T, theta_lift_deg=62.5, elev_deg=30.0, thrust_budget_N=b)

    at_s = auto_tune_k_mppt(hw_s.dec, hw_s.p, hw_s.d_use, hw_s.sizing, hw_s.n_lines_int, 10.0, 30.0; k_margin=0.75)
    at_l = auto_tune_k_mppt(hw_l.dec, hw_l.p, hw_l.d_use, hw_l.sizing, hw_l.n_lines_int, 10.0, 30.0; k_margin=0.75)

    # 1. 4-blade auto-tuned optimum TSR sits near the 4-blade peak (3.5..4.6), not 3-blade 5.4
    tsr_opt_s = at_s.w_opt * at_s.R_main / 10.0
    @test 3.5 <= tsr_opt_s <= 4.6
    @test isapprox(at_s.k_auto, 0.75 * at_s.k_opt; rtol=1e-12)
    @test at_s.P_net > 0.0 && at_s.P_drag > 0.0

    # 2. Shrinking r_hub from 14.5 m to 9.0 m cuts wide-bay rope drag sharply:
    #    - at respective optimal w* (9 m runs ~45% faster yet still has ~48% less drag)
    #    - at matched shaft speed w = 3.0 rad/s (> 65% less drag via r^4 scaling)
    @test at_s.P_drag < 0.65 * at_l.P_drag
    @test at_s.P_net > at_l.P_net
    sys_s, u0_s, pc_s = KiteTurbineDynamics.build_system_from_v10(
        hw_s.dec, 1.0, 100.0; tether_diameter=hw_s.d_use, base_params=hw_s.p, min_wall_m=2e-3, beam_sizing=hw_s.sizing)
    sys_l, u0_l, pc_l = KiteTurbineDynamics.build_system_from_v10(
        hw_l.dec, 1.0, 100.0; tether_diameter=hw_l.d_use, base_params=hw_l.p, min_wall_m=2e-3, beam_sizing=hw_l.sizing)
    wf10 = (pos, t) -> [10.0, 0.0, 0.0]
    @test ode_rope_drag_power(sys_s, u0_s, pc_s, wf10, 3.0) < 0.35 * ode_rope_drag_power(sys_l, u0_l, pc_l, wf10, 3.0)

    # 3. Tip-speed cap must bind in auto_tune_k_mppt at high wind (v=18 m/s, cap=72 m/s)
    at_cap = auto_tune_k_mppt(hw_s.dec, hw_s.p, hw_s.d_use, hw_s.sizing, hw_s.n_lines_int, 18.0, 30.0;
        v_tip_cap=72.0, k_margin=0.75)
    @test at_cap.w_opt <= at_cap.w_cap + 1e-9
    @test at_cap.w_opt * at_cap.R_tip_max <= 72.0 + 1e-6
    println("  auto_tune_k_mppt: small(9m) TSR*=$(round(tsr_opt_s; digits=2)) P_drag=$(round(at_s.P_drag/1e3; digits=1))kW vs large(14.5m) P_drag=$(round(at_l.P_drag/1e3; digits=1))kW; cap72 @ 18m/s v_tip=$(round(at_cap.w_opt*at_cap.R_tip_max; digits=1)) m/s")
end
