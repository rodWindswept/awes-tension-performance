#!/usr/bin/env julia
# Stage 6 design-point thrust-budget equal-share verification sweep (2026-12-08).
#
# Flies the locked 8-row matrix (N = 1..4 x Falcon & PN-14) against KTD 8bedc955:
#   - Explicit fixed-tension thrust budget: fixed_tension_thrust_budget_N(T, theta, elev)
#     (N-independent, power_split-independent; zero hand-tuned shrink tables).
#   - Uniform r_hub (14.5 m Falcon / 17.5 m PN-14), uniform n_lines = 4, and
#     uniform tether length L = 125 m (Falcon) / 155 m (PN-14) so N = 4 clears
#     the ground cleanly without shrinking r_hub.
#   - Circling-lifter mean elevation 5 deg below each rig's Stage 2 tension-cap
#     knee (global peak cycle-mean vertical lift & minimum sky-anchor ripple on
#     a ±7.5 deg circling cone):
#       Falcon: v_design = v_wind = 10.0 m/s, theta_lift = 62.5 deg (T = 34,335 N)
#       PN-14:  v_design = v_wind = 12.0 m/s, theta_lift = 57.5 deg (T = 60,000 N)
#
# Writes to fresh CSVs (data/stage6_thrust_sweep_restamp_s<k>of<n>.csv) so the
# retired 2026-12-06 CSVs remain untouched.
#
# Usage (KTD.jl root):
#   xvfb-run -a scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage6_thrust_sweep.jl \
#     [--dry-run] [--point falcon|pn14|both] --slice k n

using KiteTurbineDynamics, Printf, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")

include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const POINTS = Dict(
    :falcon => (
        L=95.0, KW=130.0, v_wind=10.0, v_design=10.0,
        T_lift_N=34335.0, theta=62.5, elev=30.0,
    ),
    :pn14 => (
        L=115.0, KW=260.0, v_wind=12.0, v_design=12.0,
        T_lift_N=60000.0, theta=57.5, elev=30.0,
    ),
)

# Locked Option 3A uniform r_hub and n_lines = 4 across N = 1..4 (only x[6] = N varies).
# Falcon: r_hub = 9.0 m, r_bot = 4.5 m, L = 95 m; PN-14: r_hub = 11.0 m, r_bot = 4.4 m, L = 115 m.
const CELLS = [
    (:falcon, 1, "falcon_r1_eq", [ 9.0, 4.5, 2.0, 4.0, -0.2, 1.0, 8.0, 10.0, 0.72, 0.65]),
    (:falcon, 2, "falcon_r2_eq", [ 9.0, 4.5, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65]),
    (:falcon, 3, "falcon_r3_eq", [ 9.0, 4.5, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.72, 0.65]),
    (:falcon, 4, "falcon_r4_eq", [ 9.0, 4.5, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.72, 0.65]),
    (:pn14,   1, "pn14_r1_eq",   [11.0, 4.4, 2.0, 4.0, -0.2, 1.0, 8.0, 10.0, 0.70, 0.65]),
    (:pn14,   2, "pn14_r2_eq",   [11.0, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65]),
    (:pn14,   3, "pn14_r3_eq",   [11.0, 4.4, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.70, 0.65]),
    (:pn14,   4, "pn14_r4_eq",   [11.0, 4.4, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.70, 0.65]),
]

function main()
    dry = "--dry-run" in ARGS
    slice_k = 1
    slice_n = 1
    point_arg = "both"
    for (i, a) in enumerate(ARGS)
        if a == "--slice" && i + 2 <= length(ARGS)
            slice_k = parse(Int, ARGS[i + 1])
            slice_n = parse(Int, ARGS[i + 2])
        elseif a == "--point" && i + 1 <= length(ARGS)
            point_arg = lowercase(ARGS[i + 1])
        end
    end
    (1 <= slice_k <= slice_n) || error("--slice k n with 1 <= k <= n required")
    point_arg in ("both", "falcon", "pn14") || error("Unknown --point: $point_arg")
    println("Stage 6 thrust-budget design-point sweep | KTD HEAD = $KTD_GIT_REV | dry=$dry | point=$point_arg | slice=$slice_k/$slice_n | UTC = $(Dates.now(Dates.UTC))")

    filtered = [c for c in CELLS if point_arg == "both" || string(c[1]) == point_arg]
    sel = [c for (i, c) in enumerate(filtered) if mod(i - 1, slice_n) == slice_k - 1]
    out_path = joinpath(DATA_DIR, "stage6_thrust_sweep_restamp_s$(slice_k)of$(slice_n).csv")
    println("\n=== $(length(sel))/$(length(filtered)) rows -> $out_path ===")
    if dry
        for (point, nrot, label, x) in sel
            spec = POINTS[point]
            budget = fixed_tension_thrust_budget_N(spec.T_lift_N, spec.theta, spec.elev)
            @printf("  %-14s N=%d L=%.0f v=%.1f T=%.0f th=%.1f budget=%.0f N  x=[%s]\n",
                label, nrot, spec.L, spec.v_wind, spec.T_lift_N, spec.theta, budget, join(x, ", "))
        end
        println("\n=== Stage 6 thrust sweep DRY RUN complete (no CSV written) ===")
        return
    end
    open(out_path, "w") do io
        write_csv_header(io)
        for (point, nrot, label, x) in sel
            spec = POINTS[point]
            budget = fixed_tension_thrust_budget_N(spec.T_lift_N, spec.theta, spec.elev)
            @printf("  %-14s N=%d L=%.0f v=%.1f T=%.0f th=%.1f budget=%.0f N\n",
                label, nrot, spec.L, spec.v_wind, spec.T_lift_N, spec.theta, budget)
            res = run_ktd_case("S6_thrust_restamp", label, x;
                L=spec.L, KW=spec.KW, v_wind=spec.v_wind, v_design=spec.v_design,
                T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                thrust_budget_N=budget, auto_resize_rings=true, backline_mode=:active)
            write_csv_row(io, res)
        end
    end
    println("\n=== Stage 6 thrust sweep complete ===")
end

main()
