#!/usr/bin/env julia
# Stage 4 Mode B optimisation sweep — Falcon 34.3 kN and PN-14 60 kN
# (Rod, 2026-12-05; plan: STAGE4_PLAN.md in this repository).
#
# Multi-rotor / smaller-blade / higher-blade-count families on the CORRECTED
# engine (strength-sized lift chain, beta_target = hub, pre-settle winch
# handoff — KTD.jl DECISIONS.md [2026-12-05]).
#
# The Stage 3 campaign file is included for its PROVEN helpers
# (run_ktd_case, upgrade_beam_sizing_for_tension, safe_cp_bem, CSV schema —
# the single authority; a duplicated harness drifts).  Its main() is guarded.
#
# Grid per point: n_rot in 1..4 x n_lines in (4, 6, 8), plus a smaller-blade
# variant per multi-rotor count (n_rot >= 2) at n_lines = 6.  15 rows/point,
# 30 rows total.  Row-level provenance: ktd_git + the full geometry columns
# (same schema as the Stage 3 CSVs — mergeable).
#
# Usage:
#   cd /home/rod/Documents/GitHub/KiteTurbineDynamics.jl
#   DISPLAY=:77 scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage4_mode_b_sweep.jl \
#     --dry-run
#   ... --slice k n [--point falcon|pn14|both]
#
# Slices write separate CSVs (data/stage4_mode_b_sweep_<point>_s<k>of<n>.csv);
# merge with: head -1 <one> && tail -n +2 -q <all> | sort > merged.csv

using KiteTurbineDynamics, Printf, LinearAlgebra, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")

include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

# ── The two target points (Suite B convention) ──────────────────────────────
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

# n_rot => (r_hub_mult, dens_prof, bank_t, bank_b, bscale_t_mult, bscale_b_mult, power_split)
# n_rot = 1 reproduces the Suite B baseline geometry at the point's own sizes.
const NROT_TABLE = (
    (1.00, -0.3, 8.0, 12.0, 1.00, 1.00, 0.60),
    (0.90, -0.2, 8.0, 10.0, 1.00, 1.30, 0.55),
    (0.83, -0.2, 8.0, 10.0, 1.00, 1.30, 0.40),
    (0.79, -0.2, 8.0, 10.0, 0.94, 1.20, 0.35),
)
# Smaller-blade variant multipliers for n_rot >= 2 (applied to bscale_t/bscale_b)
const SMALL_BLADE_VARIANT = (0.85, 0.80)

function genome_for(base, n_rot::Int, n_lines::Int, small::Bool)
    rm, dens, bt, bb, btm, bbm, psplit = NROT_TABLE[n_rot]
    length(NROT_TABLE[n_rot]) == 7 || error("NROT_TABLE row $(n_rot) is not 7 elements")
    x = copy(base)
    x[1] = base[1] * rm          # r_hub
    x[4] = Float64(n_lines)      # lines (and blades) per rotor
    x[5] = dens                  # dens_prof
    x[6] = Float64(n_rot)        # rotor count
    x[7] = bt                    # bank_t
    x[8] = bb                    # bank_b
    x[9] = base[9] * btm         # bscale_t
    x[10] = base[10] * bbm       # bscale_b
    if small
        x[9] *= SMALL_BLADE_VARIANT[1]
        x[10] *= SMALL_BLADE_VARIANT[2]
    end
    return x, psplit
end

function sweep_rows(point::Symbol)
    spec = POINTS[point]
    rows = NamedTuple[]
    for n_rot in 1:4
        for n_lines in (4, 6, 8)
            x, psplit = genome_for(spec.base, n_rot, n_lines, false)
            push!(rows, (label="r$(n_rot)_nl$(n_lines)_bs0", x=x, psplit=psplit))
        end
        if n_rot >= 2
            x, psplit = genome_for(spec.base, n_rot, 6, true)
            push!(rows, (label="r$(n_rot)_nl6_bs1", x=x, psplit=psplit))
        end
    end
    return rows
end

function main()
    dry = "--dry-run" in ARGS
    slice_k = 0
    slice_n = 1
    point_arg = "both"
    label_prefix = ""          # --labels r4 : run only rows whose label starts with this
    for (i, a) in enumerate(ARGS)
        if a == "--slice" && i + 2 <= length(ARGS)
            slice_k = parse(Int, ARGS[i + 1])
            slice_n = parse(Int, ARGS[i + 2])
        elseif a == "--point" && i + 1 <= length(ARGS)
            point_arg = ARGS[i + 1]
        elseif a == "--labels" && i + 1 <= length(ARGS)
            label_prefix = ARGS[i + 1]
        end
    end
    (1 <= slice_k <= slice_n) || error("--slice k n with 1 <= k <= n required (got $slice_k $slice_n)")
    println("Stage 4 Mode B sweep | KTD HEAD = $KTD_GIT_REV | dry=$dry | slice=$slice_k/$slice_n | points=$point_arg | UTC = $(Dates.now(Dates.UTC))")

    for point in (:falcon, :pn14)
        point_arg in ("both", string(point)) || continue
        spec = POINTS[point]
        rows = sweep_rows(point)
        isempty(label_prefix) || (rows = filter(r -> startswith(r.label, label_prefix), rows))
        sel = [r for (i, r) in enumerate(rows) if mod(i - 1, slice_n) == slice_k - 1]
        out_path = joinpath(DATA_DIR, "stage4_mode_b_sweep_$(point)_s$(slice_k)of$(slice_n).csv")
        println("\n=== $point: $(length(sel))/$(length(rows)) rows -> $out_path ===")
        open(out_path, "w") do io
            write_csv_header(io)
            for r in sel
                @printf("  %-14s x=[%.2f,%.2f,%.2f,%.0f,%.1f,%.0f,%.0f,%.0f,%.2f,%.2f]\n",
                    r.label, r.x...)
                dry && continue
                res = run_ktd_case("S4_$point", r.label, r.x;
                    L=spec.L, KW=spec.KW, v_wind=spec.v_wind, v_design=spec.v_design,
                    T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                    power_split=r.psplit, auto_resize_rings=true, backline_mode=:active)
                write_csv_row(io, res)
            end
        end
    end
    println("\n=== Stage 4 Mode B sweep $(dry ? "DRY RUN" : "complete") ===")
end

main()
