#!/usr/bin/env julia
# Stage 5/6 kite-turbine wind-curve sweep (v_w = 4..15 m/s in 1 m/s steps).
#
# Updated 2026-12-08 against KTD 8bedc955:
#   - Supports --family stage6_equal_share (default) writing fresh CSVs
#     `data/stage6_equal_share_wind_sweep_s<k>of<n>.csv`, leaving the retired
#     `data/stage5_mode_b_wind_sweep.csv` untouched.
#   - Hardware-freeze contract: each rung is sized ONCE at its own `v_design`
#     via `size_design_point_machine` (capturing the final converged ring-tube
#     `beam_sizing`, `tether_d`, and `k_mppt`). Those frozen hardware objects
#     are passed verbatim into every off-design `v_wind` row for that rung.
#   - Slicing is BY RUNG (`--slice k n`), so every wind speed of a rung stays
#     together inside one slice and uses the exact same converged hardware
#     snapshot with zero redundant design-point solves.
#   - FAIL rows are honest envelope limits (cut-in stall / high-wind limit)
#     and are integrated as P = 0 in AEP.
#
# Usage (from KTD.jl root):
#   xvfb-run -a scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage5_mode_b_wind_sweep.jl \
#     [--family stage6_equal_share|legacy_stage5] [--labels prefix] [--dry-run] --slice k n

using KiteTurbineDynamics, Printf, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")

include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

# Locked Stage 6 Option 3A fixed-tension equal-share family (2026-12-08 Rod rulings):
# uniform r_hub (9.0 m Falcon / 11.0 m PN-14), uniform n_lines = 4, L = 95 / 115 m,
# r_bot = 4.5 / 4.4 m, circling-cone optimum theta_lift (62.5 deg Falcon @ 10 m/s;
# 57.5 deg PN-14 @ 12 m/s), auto-tuned drag-aware k_mppt (k_margin = 0.75),
# explicit fixed_tension_thrust_budget_N (no power_split).
const STAGE6_EQUAL_SHARE_RUNGS = [
    # (rung, x, L, KW, v_design, T_lift_N, theta, elev, k_mppt_override, auto_resize, use_fixed_budget)
    ("s6_falcon_r1", [ 9.0, 4.5, 2.0, 4.0, -0.2, 1.0, 8.0, 10.0, 0.72, 0.65],  95.0, 130.0, 10.0, 34335.0, 62.5, 30.0, nothing, true, true),
    ("s6_falcon_r2", [ 9.0, 4.5, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65],  95.0, 130.0, 10.0, 34335.0, 62.5, 30.0, nothing, true, true),
    ("s6_falcon_r3", [ 9.0, 4.5, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.72, 0.65],  95.0, 130.0, 10.0, 34335.0, 62.5, 30.0, nothing, true, true),
    ("s6_falcon_r4", [ 9.0, 4.5, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.72, 0.65],  95.0, 130.0, 10.0, 34335.0, 62.5, 30.0, nothing, true, true),
    ("s6_pn14_r1",   [11.0, 4.4, 2.0, 4.0, -0.2, 1.0, 8.0, 10.0, 0.70, 0.65], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0, nothing, true, true),
    ("s6_pn14_r2",   [11.0, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0, nothing, true, true),
    ("s6_pn14_r3",   [11.0, 4.4, 2.0, 4.0, -0.2, 3.0, 8.0, 10.0, 0.70, 0.65], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0, nothing, true, true),
    ("s6_pn14_r4",   [11.0, 4.4, 2.0, 4.0, -0.2, 4.0, 8.0, 10.0, 0.70, 0.65], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0, nothing, true, true),
]

# Legacy single-rotor tension ladder (preserved for ladder-wide AEP / crossover reference,
# with PN-14 theta_lift reconciled to 57.5 deg and Falcon to 62.5 deg for parity).
const LEGACY_STAGE5_RUNGS = [
    ("anchor_5kw",  [3.95, 1.38, 1.4742, 4.0, -0.3515, 1.0, 20.0, 12.0, 0.85, 0.5], 18.8,   5.0, 11.0,    328.6, 60.0, 27.0, K_MPPT_5KW_HONEST, false, false),
    ("rung_1.5kN",  [7.2,  1.8,  2.2,    4.0, -0.3,    1.0,  8.0, 12.0, 0.78, 0.5], 34.0,  18.0, 11.0,   1500.0, 70.0, 30.0, nothing,           true,  false),
    ("rung_4kN",    [9.5,  2.4,  2.1,    4.0, -0.3,    1.0,  8.0, 12.0, 0.75, 0.5], 46.0,  38.0, 11.0,   4000.0, 70.0, 30.0, nothing,           true,  false),
    ("rung_10kN",   [12.0, 3.0,  2.0,    4.0, -0.3,    1.0,  8.0, 12.0, 0.72, 0.5], 62.0,  75.0, 11.0,  10000.0, 70.0, 30.0, nothing,           true,  false),
    ("rung_20kN",   [14.0, 3.5,  2.0,    6.0, -0.3,    1.0,  8.0, 12.0, 0.72, 0.5], 78.0, 115.0, 11.0,  20000.0, 70.0, 30.0, nothing,           true,  false),
    ("rung_34.3kN", [14.5, 3.6,  2.0,    6.0, -0.3,    1.0,  8.0, 12.0, 0.72, 0.5], 95.0, 130.0, 10.0,  34335.0, 62.5, 30.0, nothing,           true,  false),
    ("rung_60kN",   [17.5, 4.4,  2.0,    6.0, -0.3,    1.0,  8.0, 12.0, 0.70, 0.5], 115.0, 260.0, 12.0, 60000.0, 57.5, 30.0, nothing,           true,  false),
    ("rung_100kN",  [20.5, 5.2,  2.0,    6.0, -0.3,    1.0,  8.0, 12.0, 0.68, 0.5], 138.0, 320.0, 11.0, 100000.0, 65.0, 30.0, nothing,          true,  false),
    ("rung_200kN",  [25.0, 6.5,  2.0,    6.0, -0.3,    1.0,  8.0, 12.0, 0.65, 0.5], 172.0, 500.0, 11.0, 200000.0, 65.0, 30.0, nothing,          true,  false),
]

const WINDS = 4.0:1.0:15.0

function main()
    dry = "--dry-run" in ARGS
    slice_k = 1
    slice_n = 1
    family = "stage6_equal_share"
    label_prefix = ""
    for (i, a) in enumerate(ARGS)
        if a == "--slice" && i + 2 <= length(ARGS)
            slice_k = parse(Int, ARGS[i + 1])
            slice_n = parse(Int, ARGS[i + 2])
        elseif a == "--family" && i + 1 <= length(ARGS)
            family = lowercase(ARGS[i + 1])
        elseif a == "--labels" && i + 1 <= length(ARGS)
            label_prefix = ARGS[i + 1]
        end
    end
    (1 <= slice_k <= slice_n) || error("--slice k n with 1 <= k <= n required")
    family in ("stage6_equal_share", "legacy_stage5") || error("Unknown --family: $family")

    all_rungs = family == "stage6_equal_share" ? STAGE6_EQUAL_SHARE_RUNGS : LEGACY_STAGE5_RUNGS
    rungs = isempty(label_prefix) ? all_rungs : filter(r -> startswith(r[1], label_prefix), all_rungs)
    # Slice BY RUNG so every wind speed of a rung inherits the single converged design-point snapshot.
    sel_rungs = [r for (i, r) in enumerate(rungs) if mod(i - 1, slice_n) == slice_k - 1]
    suite_name = family == "stage6_equal_share" ? "S6_windsweep" : "S5_windsweep_restamp"
    out_prefix = family == "stage6_equal_share" ? "stage6_equal_share_wind_sweep" : "stage5_ladder_restamp_wind_sweep"
    out_path = joinpath(DATA_DIR, "$(out_prefix)_s$(slice_k)of$(slice_n).csv")

    println("Kite-turbine wind sweep | family=$family | KTD HEAD=$KTD_GIT_REV | dry=$dry | slice=$slice_k/$slice_n | labels='$label_prefix' | UTC=$(Dates.now(Dates.UTC))")
    println("\n=== $(length(sel_rungs))/$(length(rungs)) rungs ($(length(sel_rungs) * length(WINDS)) rows) -> $out_path ===")

    if dry
        for rung in sel_rungs
            lbl, x, L, KW, vd, T_N, th, el, kmp, arr, fixed_b = rung
            b_str = fixed_b ? @sprintf("budget=%.0fN", fixed_tension_thrust_budget_N(T_N, th, el)) : "power_mode"
            @printf("  %-14s L=%.0f vd=%.1f T=%.0f th=%.1f %s winds=%d..%d (%d rows) x=[%s]\n",
                lbl, L, vd, T_N, th, b_str, round(Int, first(WINDS)), round(Int, last(WINDS)), length(WINDS), join(x, ", "))
        end
        println("\n=== Wind sweep DRY RUN complete (no CSV written) ===")
        return
    end

    open(out_path, "w") do io
        write_csv_header(io)
        for rung in sel_rungs
            lbl, x, L, KW, vd, T_N, th, el, kmp, arr, fixed_b = rung
            budget = fixed_b ? fixed_tension_thrust_budget_N(T_N, th, el) : nothing

            # Step 1: size & fly the design point ONCE, capturing converged (beam_sizing, tether_d, k_mppt).
            des_label = "$(lbl)_v$(round(Int, vd))"
            des_res = if kmp === nothing
                size_design_point_machine(
                    suite_name, des_label, x;
                    L=L, KW=KW, v_design=vd, T_lift_N=T_N,
                    theta_lift_deg=th, elev_deg=el,
                    thrust_budget_N=budget, auto_resize_rings=arr,
                    backline_mode=:active,
                )
            else
                res0 = run_ktd_case(
                    suite_name, des_label, x;
                    L=L, KW=KW, v_wind=vd, v_design=vd,
                    k_mppt_override=kmp, T_lift_N=T_N,
                    theta_lift_deg=th, elev_deg=el,
                    thrust_budget_N=budget, auto_resize_rings=arr,
                    backline_mode=:active, return_hardware=true,
                )
                (row=res0.row, frozen=res0.frozen)
            end
            frozen = des_res.frozen
            @printf("  [FROZEN %s] status=%s  d=%.1f mm  Do_max=%.1f mm  k_mp=%.2f  passes=%d\n",
                lbl, des_res.row.status, frozen.tether_d * 1000.0,
                maximum(frozen.beam_sizing.Do_per_ring) * 1000.0,
                frozen.k_mppt, des_res.row.resize_passes)

            # Step 2: sweep all winds 4..15 m/s in order using the exact frozen hardware.
            for vw in WINDS
                if isapprox(vw, vd; atol=1e-9)
                    write_csv_row(io, des_res.row)
                    continue
                end
                label = "$(lbl)_v$(round(Int, vw))"
                r = run_ktd_case(
                    suite_name, label, x;
                    L=L, KW=KW, v_wind=vw, v_design=vd,
                    tether_d=frozen.tether_d,
                    beam_sizing=frozen.beam_sizing,
                    k_mppt_override=frozen.k_mppt,
                    T_lift_N=T_N, theta_lift_deg=th, elev_deg=el,
                    thrust_budget_N=budget,
                    auto_resize_rings=false,
                    freeze_hardware_offdesign=true,
                    backline_mode=:active,
                )
                write_csv_row(io, r)
            end
        end
    end
    println("\n=== Wind sweep complete ===")
end

main()
