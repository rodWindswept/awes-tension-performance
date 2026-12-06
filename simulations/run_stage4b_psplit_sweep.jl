#!/usr/bin/env julia
# Stage 4b — multi-rotor power_split optimisation pass (Rod, 2026-12-06).
# The Stage 4 trend curve flew the 3/4-rotor cells with HAND-SET power_split
# (0.40 / 0.35); the 2-rotor cell won on a tilted field.  This pass sweeps
# power_split per rotor count so every family is optimised before Stage 6.
#
# Grid per point: n_rot in (3, 4) x n_lines in (4, 6) x power_split in
# (0.30, 0.40, 0.50 | 0.25, 0.35, 0.45) x blade variant (bs0, bs1).
# 24 rows per point, 48 total.
#
# Usage (KTD.jl root):
#   DISPLAY=:77 scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage4b_psplit_sweep.jl \
#     [--dry-run] --slice k n

using KiteTurbineDynamics, Printf, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")

include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const POINTS = Dict(
    :falcon => (
        L=95.0, KW=130.0, v_wind=10.0, v_design=10.0,
        T_lift_N=34335.0, theta=65.0, elev=30.0,
        base=[14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5],
    ),
    :pn14 => (
        L=115.0, KW=260.0, v_wind=10.0, v_design=12.0,
        T_lift_N=60000.0, theta=57.5, elev=30.0,
        base=[17.5, 4.4, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.70, 0.5],
    ),
)

# n_rot => (r_hub_mult, dens_prof, bank_t, bank_b, bscale_t_mult, bscale_b_mult)
const NROT_TABLE = (
    (0.83, -0.2, 8.0, 10.0, 1.00, 1.30),
    (0.79, -0.2, 8.0, 10.0, 0.94, 1.20),
)
const P_SPLIT = Dict(3 => (0.30, 0.40, 0.50), 4 => (0.25, 0.35, 0.45))
const SMALL_BLADE_VARIANT = (0.85, 0.80)

function genome_for(base, n_rot::Int, n_lines::Int, small::Bool)
    rm, dens, bt, bb, btm, bbm = NROT_TABLE[n_rot - 2]
    x = copy(base)
    x[1] = base[1] * rm
    x[4] = Float64(n_lines)
    x[5] = dens
    x[6] = Float64(n_rot)
    x[7] = bt
    x[8] = bb
    x[9] = base[9] * btm
    x[10] = base[10] * bbm
    if small
        x[9] *= SMALL_BLADE_VARIANT[1]
        x[10] *= SMALL_BLADE_VARIANT[2]
    end
    return x
end

function sweep_rows(point::Symbol)
    spec = POINTS[point]
    rows = NamedTuple[]
    for n_rot in (3, 4)
        for n_lines in (4, 6)
            for psplit in P_SPLIT[n_rot]
                for small in (false, true)
                    x = genome_for(spec.base, n_rot, n_lines, small)
                    push!(rows, (label="r$(n_rot)_nl$(n_lines)_ps$(round(Int, 100 * psplit))_bs$(small ? 1 : 0)",
                        x=x, psplit=psplit))
                end
            end
        end
    end
    return rows
end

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
    only_point = nothing
    for (i, a) in enumerate(ARGS)
        if a == "--point" && i + 1 <= length(ARGS)
            only_point = Symbol(ARGS[i + 1])
        end
    end
    points = only_point === nothing ? (:falcon, :pn14) : (only_point,)
    println("Stage 4b power_split sweep | KTD HEAD = $KTD_GIT_REV | dry=$dry | slice=$slice_k/$slice_n | point=$(only_point) | UTC = $(Dates.now(Dates.UTC))")

    for point in points
        spec = POINTS[point]
        rows = sweep_rows(point)
        sel = [r for (i, r) in enumerate(rows) if mod(i - 1, slice_n) == slice_k - 1]
        out_path = joinpath(DATA_DIR, "stage4b_psplit_sweep_$(point)_s$(slice_k)of$(slice_n).csv")
        println("\n=== $point: $(length(sel))/$(length(rows)) rows -> $out_path ===")
        open(out_path, "w") do io
            write_csv_header(io)
            for r in sel
                @printf("  %-22s x=[%.2f,%.2f,%.2f,%.0f,%.1f,%.0f,%.0f,%.0f,%.2f,%.2f] ps=%.2f\n",
                    r.label, r.x..., r.psplit)
                dry && continue
                res = run_ktd_case("S4b_psplit", r.label, r.x;
                    L=spec.L, KW=spec.KW, v_wind=spec.v_wind, v_design=spec.v_design,
                    T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                    power_split=r.psplit, auto_resize_rings=true, backline_mode=:active)
                write_csv_row(io, res)
            end
        end
    end
    println("\n=== Stage 4b sweep $(dry ? "DRY RUN" : "complete") ===")
end

main()
