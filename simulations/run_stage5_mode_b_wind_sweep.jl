#!/usr/bin/env julia
# Stage 5 Mode B wind sweep — the P(v_w) power curve for each ladder rung,
# v_w = 4..15 m/s in 1 m/s steps (METHODOLOGY §4).  The v6 campaign flew each
# rung at ONE design wind; AEP needs the curve.  Each (rung, wind) row keeps
# the rung's machine CONSTANT: same genome, same tether, same theta_lift,
# same k_mppt (sized at the rung's design wind), only the wind changes.
#
# FAIL rows are HONEST cut-out/cut-in limits (stall below cut-in, overspeed or
# gate failure above the envelope): the AEP integration reads them as P = 0.
#
# Usage (from KTD.jl root, engine c236ba3b or later):
#   DISPLAY=:77 scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage5_mode_b_wind_sweep.jl \
#     [--dry-run] --slice k n
#
# Slice CSVs merge with: head -1 <one> && tail -n +2 -q <all> | sort.

using KiteTurbineDynamics, Printf, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")

include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const RUNGS = [
    # (rung, x, L, KW, v_design, T_lift_N, theta, elev, k_mppt_override, auto_resize, power_split)
    ("anchor_5kw", [3.95, 1.38, 1.4742, 4.0, -0.3515, 1.0, 20.0, 12.0, 0.85, 0.5],
        18.8, 5.0, 11.0, 328.6, 60.0, 27.0, K_MPPT_5KW_HONEST, false, 0.6),
    ("rung_1.5kN", [7.2, 1.8, 2.2, 4.0, -0.3, 1.0, 8.0, 12.0, 0.78, 0.5],
        34.0, 18.0, 11.0, 1500.0, 70.0, 30.0, nothing, true, 0.6),
    ("rung_4kN", [9.5, 2.4, 2.1, 4.0, -0.3, 1.0, 8.0, 12.0, 0.75, 0.5],
        46.0, 38.0, 11.0, 4000.0, 70.0, 30.0, nothing, true, 0.6),
    ("rung_10kN", [12.0, 3.0, 2.0, 4.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5],
        62.0, 75.0, 11.0, 10000.0, 70.0, 30.0, nothing, true, 0.6),
    ("rung_20kN", [14.0, 3.5, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5],
        78.0, 115.0, 11.0, 20000.0, 70.0, 30.0, nothing, true, 0.6),
    ("rung_34.3kN", [14.5, 3.6, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.72, 0.5],
        95.0, 130.0, 10.0, 34335.0, 65.0, 30.0, nothing, true, 0.6),
    ("rung_60kN", [17.5, 4.4, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.70, 0.5],
        115.0, 260.0, 12.0, 60000.0, 62.5, 30.0, nothing, true, 0.6),
    ("rung_100kN", [20.5, 5.2, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.68, 0.5],
        138.0, 320.0, 11.0, 100000.0, 65.0, 30.0, nothing, true, 0.6),
    ("rung_200kN", [25.0, 6.5, 2.0, 6.0, -0.3, 1.0, 8.0, 12.0, 0.65, 0.5],
        172.0, 500.0, 11.0, 200000.0, 65.0, 30.0, nothing, true, 0.6),
    # Stage 4 optimised cells (the trend-curve winners: 2 rotors, 4 lines)
    ("s4_falcon_2r4l", [13.05, 3.6, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65],
        95.0, 130.0, 10.0, 34335.0, 65.0, 30.0, nothing, true, 0.55),
    ("s4_pn14_2r4l", [15.75, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65],
        115.0, 260.0, 12.0, 60000.0, 57.5, 30.0, nothing, true, 0.55),
]
const WINDS = 4.0:1.0:15.0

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
    label_prefix = ""
    for (i, a) in enumerate(ARGS)
        if a == "--labels" && i + 1 <= length(ARGS)
            label_prefix = ARGS[i + 1]
        end
    end
    println("Stage 5 Mode B wind sweep | KTD HEAD = $KTD_GIT_REV | dry=$dry | slice=$slice_k/$slice_n | labels='$label_prefix' | UTC = $(Dates.now(Dates.UTC))")

    rungs = isempty(label_prefix) ? RUNGS : filter(r -> startswith(r[1], label_prefix), RUNGS)
    rows = [(rung, vw) for rung in rungs for vw in WINDS]
    sel = [r for (i, r) in enumerate(rows) if mod(i - 1, slice_n) == slice_k - 1]
    out_path = joinpath(DATA_DIR, "stage5_mode_b_wind_sweep_s$(slice_k)of$(slice_n).csv")
    println("\n=== $(length(sel))/$(length(rows)) rows -> $out_path ===")
    open(out_path, "w") do io
        write_csv_header(io)
        for (rung, vw) in sel
            lbl, x, L, KW, vd, T_N, th, el, kmp, arr, psplit = rung
            label = "$(lbl)_v$(round(Int, vw))"
            dry && (println("  $label"); continue)
            r = run_ktd_case("S5_windsweep", label, x;
                L=L, KW=KW, v_wind=vw, v_design=vd, T_lift_N=T_N,
                theta_lift_deg=th, elev_deg=el, k_mppt_override=kmp,
                auto_resize_rings=arr, backline_mode=:active, power_split=psplit)
            write_csv_row(io, r)
        end
    end
    println("\n=== Stage 5 wind sweep $(dry ? "DRY RUN" : "complete") ===")
end

main()
