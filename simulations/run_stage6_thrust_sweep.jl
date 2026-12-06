#!/usr/bin/env julia
# Stage 6 item 5 — thrust-budget equal-share trend re-eval (2026-12-06).
# Flies the 1-4 rotor cells at Falcon 34.3 kN / PN-14 60 kN on the NEW
# contract: each cell's thrust budget comes from its power-mode pre-decode
# (thrust_budget_auto), rotors re-sized to equal thrust share.  The N=1 cell
# is an internal consistency check: its budget equals its own power-mode
# thrust, so it must reproduce the legacy row bit-for-bit.
#
# Usage (KTD.jl root):
#   DISPLAY=:77 scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage6_thrust_sweep.jl \
#     [--dry-run] --slice k n

using KiteTurbineDynamics, Printf, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")

include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const POINTS = Dict(
    :falcon => (L=95.0, KW=130.0, v_wind=10.0, v_design=10.0,
        T_lift_N=34335.0, theta=65.0, elev=30.0),
    :pn14 => (L=115.0, KW=260.0, v_wind=10.0, v_design=12.0,
        T_lift_N=60000.0, theta=57.5, elev=30.0),
)

const CELLS = [
    (:falcon, 1, "falcon_r1_thrust", [14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5], 0.60),
    (:falcon, 2, "falcon_r2_thrust", [13.05, 3.6, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65], 0.55),
    (:falcon, 3, "falcon_r3_thrust", [12.04, 3.6, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.72, 0.65], 0.50),
    (:falcon, 4, "falcon_r4_thrust", [11.46, 3.6, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.68, 0.60], 0.45),
    (:pn14, 1, "pn14_r1_thrust", [17.5, 4.4, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.70, 0.5], 0.60),
    (:pn14, 2, "pn14_r2_thrust", [15.75, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65], 0.55),
    (:pn14, 3, "pn14_r3_thrust", [14.52, 4.4, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.70, 0.65], 0.50),
    (:pn14, 4, "pn14_r4_thrust", [13.83, 4.4, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.66, 0.60], 0.45),
]

function main()
    dry = "--dry-run" in ARGS
    slice_k = 0
    slice_n = 1
    for (i, a) in enumerate(ARGS)
        if a == "--slice" && i + 2 <= length(ARGS)
            slice_k = parse(Int, ARGS[i + 1])
            slice_n = parse(Int, ARGS[i + 2])
        end
    end
    (1 <= slice_k <= slice_n) || error("--slice k n with 1 <= k <= n required")
    println("Stage 6 thrust-budget sweep | KTD HEAD = $KTD_GIT_REV | dry=$dry | slice=$slice_k/$slice_n | UTC = $(Dates.now(Dates.UTC))")

    sel = [c for (i, c) in enumerate(CELLS) if mod(i - 1, slice_n) == slice_k - 1]
    out_path = joinpath(DATA_DIR, "stage6_thrust_sweep_s$(slice_k)of$(slice_n).csv")
    println("\n=== $(length(sel))/$(length(CELLS)) rows -> $out_path ===")
    open(out_path, "w") do io
        write_csv_header(io)
        for (point, nrot, label, x, ps) in sel
            spec = POINTS[point]
            @printf("  %-18s n_rot=%d\n", label, nrot)
            dry && continue
            res = run_ktd_case("S6_thrust", label, x;
                L=spec.L, KW=spec.KW, v_wind=spec.v_wind, v_design=spec.v_design,
                T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                power_split=ps, thrust_budget_auto=true,
                auto_resize_rings=true, backline_mode=:active)
            write_csv_row(io, res)
        end
    end
    println("\n=== Stage 6 thrust sweep $(dry ? "DRY RUN" : "complete") ===")
end

main()
