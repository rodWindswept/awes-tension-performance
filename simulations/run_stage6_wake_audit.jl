#!/usr/bin/env julia
# Stage 6 Axis W — wake-model strength audit (Rod, 2026-12-06).
# The multi-rotor cells fly on the 2026-08-26 rule: every rotor except the
# lowest sees wind_factor = p_d^(1/3), p_d = 0.85 (15% power de-rate),
# spacing-independent.  This sweep moves p_d over {1.00 (no wake), 0.85
# (baseline), 0.70 (strong)} at the BEST 2/3/4-rotor cells (Stage 4/4b
# winners) at both points, so the report can state exactly how much the wake
# model moves the trend curve and the crossover.
#
# Usage (KTD.jl root):
#   DISPLAY=:77 scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage6_wake_audit.jl \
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

# best cells per (point, n_rot) — Stage 4 (2-rot) / Stage 4b (3, 4-rot) winners
const CELLS = Dict(
    (:falcon, 2) => ([13.05, 3.6, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65], 0.55),
    (:falcon, 3) => ([12.04, 3.6, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.72, 0.65], 0.50),
    (:falcon, 4) => ([11.46, 3.6, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.68, 0.60], 0.45),
    (:pn14, 2) => ([15.75, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65], 0.55),
    (:pn14, 3) => ([14.52, 4.4, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.70, 0.65], 0.50),
    (:pn14, 4) => ([13.83, 4.4, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.66, 0.60], 0.45),
)
const P_D_VARIANTS = Dict("nowake" => 1.00, "base85" => 0.85, "strong70" => 0.70)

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
    println("Stage 6 Axis W wake audit | KTD HEAD = $KTD_GIT_REV | dry=$dry | slice=$slice_k/$slice_n | UTC = $(Dates.now(Dates.UTC))")

    rows = NamedTuple[]
    for (key, (x, ps)) in CELLS, (pname, pd) in P_D_VARIANTS
        push!(rows, (point=key[1], n_rot=key[2], pd_name=pname, pd=pd,
            label="$(key[1])_r$(key[2])_$(pname)", x=x, ps=ps))
    end
    sel = [r for (i, r) in enumerate(rows) if mod(i - 1, slice_n) == slice_k - 1]
    out_path = joinpath(DATA_DIR, "stage6_wake_audit_s$(slice_k)of$(slice_n).csv")
    println("\n=== $(length(sel))/$(length(rows)) rows -> $out_path ===")
    open(out_path, "w") do io
        write_csv_header(io)
        for r in sel
            spec = POINTS[r.point]
            @printf("  %-22s pd=%.2f\n", r.label, r.pd)
            dry && continue
            res = run_ktd_case("S6_wakeaudit", r.label, r.x;
                L=spec.L, KW=spec.KW, v_wind=spec.v_wind, v_design=spec.v_design,
                T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                power_split=r.ps, blocking_factor=r.pd^(1 / 3),
                auto_resize_rings=true, backline_mode=:active)
            write_csv_row(io, res)
        end
    end
    println("\n=== Stage 6 wake audit $(dry ? "DRY RUN" : "complete") ===")
end

main()
