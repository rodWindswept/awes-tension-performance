#!/usr/bin/env julia
# Stage 6 Axis A — tip-speed cap sensitivity audit (2026-12-08, KTD 8bedc955).
#
# Evaluates v_tip_cap in {82.0, 72.0} m/s across the high-wind AEP range
# v_wind in [10, 12, 14, 15] m/s (where the 72 m/s cap actually binds —
# at 10 m/s alone neither cap binds!). Physical hardware (blades, tether_d,
# beam_sizing) is frozen ONCE at v_design via size_design_point_machine; only
# the tip-speed-limited generator gain k_mppt_override changes with (v_wind,
# v_tip_cap) to enforce omega * R_tip_max <= v_tip_cap.
#
# Writes to fresh CSV `data/stage6_tipcap_audit_restamp_s<k>of<n>.csv`
# (leaves retired `data/stage6_tipcap_audit.csv` untouched).
#
# Usage (KTD.jl root):
#   xvfb-run -a scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage6_tipcap_audit.jl \
#     [--nrot 2] [--dry-run] [--slice k n]

using KiteTurbineDynamics, Printf, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")
include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const POINTS = Dict(
    :falcon => (
        L=95.0, KW=130.0, v_design=10.0, T_lift_N=34335.0,
        theta=62.5, elev=30.0,
        base=[9.0, 4.5, 2.0, 4.0, -0.2, 1.0, 8.0, 10.0, 0.72, 0.65],
    ),
    :pn14 => (
        L=115.0, KW=260.0, v_design=12.0, T_lift_N=60000.0,
        theta=57.5, elev=30.0,
        base=[11.0, 4.4, 2.0, 4.0, -0.2, 1.0, 8.0, 10.0, 0.70, 0.65],
    ),
)

const AUDIT_WINDS = [12.0, 14.0, 15.0, 17.0]
const CAPS_MS = [82.0, 72.0]

function main()
    dry = "--dry-run" in ARGS
    slice_k = 1
    slice_n = 1
    nrot = 1
    for (i, a) in enumerate(ARGS)
        if a == "--slice" && i + 2 <= length(ARGS)
            slice_k = parse(Int, ARGS[i + 1])
            slice_n = parse(Int, ARGS[i + 2])
        elseif a == "--nrot" && i + 1 <= length(ARGS)
            nrot = parse(Int, ARGS[i + 1])
        end
    end
    (1 <= slice_k <= slice_n) || error("--slice k n with 1 <= k <= n required")
    (1 <= nrot <= 4) || error("--nrot must be in 1..4")

    pts = [:falcon, :pn14]
    sel_pts = [p for (i, p) in enumerate(pts) if mod(i - 1, slice_n) == slice_k - 1]
    out_path = joinpath(DATA_DIR, "stage6_tipcap_audit_restamp_s$(slice_k)of$(slice_n).csv")
    n_rows = length(sel_pts) * length(AUDIT_WINDS) * length(CAPS_MS)
    println("Stage 6 Axis A tip-cap audit | KTD HEAD = $KTD_GIT_REV | nrot=$nrot | dry=$dry | slice=$slice_k/$slice_n | rows=$n_rows | UTC = $(Dates.now(Dates.UTC))")

    if dry
        for pt in sel_pts
            spec = POINTS[pt]
            budget = fixed_tension_thrust_budget_N(spec.T_lift_N, spec.theta, spec.elev)
            x = copy(spec.base); x[6] = Float64(nrot)
            for vw in AUDIT_WINDS, cap in CAPS_MS
                lbl = "$(pt)_r$(nrot)_v$(round(Int, vw))_tip$(round(Int, cap))"
                @printf("  %-26s L=%.0f vd=%.1f vw=%.1f th=%.1f budget=%.0f cap=%.0f\n",
                    lbl, spec.L, spec.v_design, vw, spec.theta, budget, cap)
            end
        end
        println("=== Stage 6 tip-cap audit DRY RUN complete (no CSV written) ===")
        return
    end

    open(out_path, "w") do io
        write_csv_header(io)
        for pt in sel_pts
            spec = POINTS[pt]
            budget = fixed_tension_thrust_budget_N(spec.T_lift_N, spec.theta, spec.elev)
            x = copy(spec.base); x[6] = Float64(nrot)

            # Freeze physical hardware (blades, tether_d, beam_sizing) ONCE at v_design
            hw_dec = decode_and_size_hardware(
                x; L=spec.L, KW=spec.KW, v_design=spec.v_design,
                T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                thrust_budget_N=budget, auto_resize_rings=true,
            )
            des = size_design_point_machine(
                "S6_tipcap_init", "$(pt)_r$(nrot)_des", x;
                L=spec.L, KW=spec.KW, v_design=spec.v_design,
                T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                thrust_budget_N=budget, auto_resize_rings=true, backline_mode=:active,
            )
            frozen = des.frozen

            for vw in AUDIT_WINDS, cap in CAPS_MS
                lbl = "$(pt)_r$(nrot)_v$(round(Int, vw))_tip$(round(Int, cap))"
                # Compute tip-speed-limited drag-aware generator gain for this
                # (v_wind, v_tip_cap) on the FROZEN blade geometry and ring sizing.
                mp = auto_tune_k_mppt(
                    hw_dec.dec, hw_dec.p, frozen.tether_d, frozen.beam_sizing,
                    hw_dec.n_lines_int, vw, spec.elev;
                    v_tip_cap=cap, k_margin=0.75,
                )
                res = run_ktd_case(
                    "S6_tipcap_restamp", lbl, x;
                    L=spec.L, KW=spec.KW, v_wind=vw, v_design=spec.v_design,
                    tether_d=frozen.tether_d,
                    beam_sizing=frozen.beam_sizing,
                    k_mppt_override=mp.k_auto,
                    T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                    thrust_budget_N=budget, v_tip_cap=cap,
                    auto_resize_rings=false, freeze_hardware_offdesign=true,
                    backline_mode=:active,
                )
                write_csv_row(io, res)
            end
        end
    end
    println("=== Stage 6 tip-cap audit complete ===")
end

main()
