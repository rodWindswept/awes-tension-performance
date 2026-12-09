#!/usr/bin/env julia
# Stage 6 Axis W — wake-model strength audit (2026-12-08, KTD 8bedc955).
#
# Sweeps downstream wake power de-rate p_d in {1.00 (freestream), 0.85 (baseline),
# 0.70 (strong)} on FIXED baseline (p_d = 0.85) physical hardware (blades,
# tether_d, beam_sizing, k_mppt) so wake sensitivity is strictly isolated from
# sizer compensation — never letting the sizer enlarge blades at stronger wake.
#
# Uses the locked fixed-tension equal-share matrix (uniform r_hub, n_lines = 4,
# L = 125 m Falcon / 155 m PN-14, circling-cone optimum theta_lift = 62.5 / 57.5,
# explicit fixed_tension_thrust_budget_N, no power_split).
#
# Writes to fresh CSVs `data/stage6_wake_audit_restamp_s<k>of<n>.csv`
# (leaves retired `data/stage6_wake_audit.csv` untouched).
#
# Usage (KTD.jl root):
#   xvfb-run -a scripts/ktd-julia \
#     /home/rod/Documents/GitHub/awes-tension-performance/simulations/run_stage6_wake_audit.jl \
#     [--nrot all|2|3|4] [--dry-run] --slice k n

using KiteTurbineDynamics, Printf, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")

include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const POINTS = Dict(
    :falcon => (
        L=95.0, KW=130.0, v_wind=10.0, v_design=10.0,
        T_lift_N=34335.0, theta=62.5, elev=30.0,
        base=[9.0, 4.5, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65],
    ),
    :pn14 => (
        L=115.0, KW=260.0, v_wind=12.0, v_design=12.0,
        T_lift_N=60000.0, theta=57.5, elev=30.0,
        base=[11.0, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65],
    ),
)

const P_D_VARIANTS = [
    ("nowake",   1.00),
    ("base85",   0.85),
    ("strong70", 0.70),
]

function main()
    dry = "--dry-run" in ARGS
    slice_k = 1
    slice_n = 1
    nrot_arg = "all"
    for (i, a) in enumerate(ARGS)
        if a == "--slice" && i + 2 <= length(ARGS)
            slice_k = parse(Int, ARGS[i + 1])
            slice_n = parse(Int, ARGS[i + 2])
        elseif a == "--nrot" && i + 1 <= length(ARGS)
            nrot_arg = lowercase(ARGS[i + 1])
        end
    end
    (1 <= slice_k <= slice_n) || error("--slice k n with 1 <= k <= n required")
    nrots = nrot_arg == "all" ? [2, 3, 4] : [parse(Int, nrot_arg)]
    all(n -> 2 <= n <= 4, nrots) || error("--nrot must be 'all' or in 2..4")

    # Slice by (point, nrot) cell so the fixed baseline hardware snapshot is reused
    # verbatim across all three p_d variants (nowake / base85 / strong70).
    cells = [(pt, nr) for pt in (:falcon, :pn14) for nr in nrots]
    sel_cells = [c for (i, c) in enumerate(cells) if mod(i - 1, slice_n) == slice_k - 1]
    out_path = joinpath(DATA_DIR, "stage6_wake_audit_restamp_s$(slice_k)of$(slice_n).csv")
    n_rows = length(sel_cells) * length(P_D_VARIANTS)
    println("Stage 6 Axis W wake audit (fixed-blade isolation) | KTD HEAD = $KTD_GIT_REV | nrots=$nrots | dry=$dry | slice=$slice_k/$slice_n | rows=$n_rows | UTC = $(Dates.now(Dates.UTC))")

    if dry
        for (pt, nr) in sel_cells
            spec = POINTS[pt]
            budget = fixed_tension_thrust_budget_N(spec.T_lift_N, spec.theta, spec.elev)
            for (pname, pd) in P_D_VARIANTS
                @printf("  %-22s N=%d L=%.0f v=%.1f th=%.1f budget=%.0f pd=%.2f (eval_wf=%.4f on fixed base85 blades)\n",
                    "$(pt)_r$(nr)_$(pname)", nr, spec.L, spec.v_wind, spec.theta, budget, pd, pd^(1/3))
            end
        end
        println("\n=== Stage 6 wake audit DRY RUN complete (no CSV written) ===")
        return
    end

    open(out_path, "w") do io
        write_csv_header(io)
        for (pt, nr) in sel_cells
            spec = POINTS[pt]
            budget = fixed_tension_thrust_budget_N(spec.T_lift_N, spec.theta, spec.elev)
            x = copy(spec.base); x[6] = Float64(nr)

            # Size & fly baseline p_d = 0.85 ONCE to freeze blades, tether, ring beams, and k_mppt.
            base_lbl = "$(pt)_r$(nr)_base85"
            base_res = size_design_point_machine(
                "S6_wakeaudit_restamp", base_lbl, x;
                L=spec.L, KW=spec.KW, v_design=spec.v_design,
                T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                blocking_factor=BLOCKING_WIND_FACTOR_5KW,
                thrust_budget_N=budget, auto_resize_rings=true, backline_mode=:active,
            )
            frozen = base_res.frozen

            for (pname, pd) in P_D_VARIANTS
                if pname == "base85"
                    write_csv_row(io, base_res.row)
                    continue
                end
                lbl = "$(pt)_r$(nr)_$(pname)"
                res = run_ktd_case(
                    "S6_wakeaudit_restamp", lbl, x;
                    L=spec.L, KW=spec.KW, v_wind=spec.v_wind, v_design=spec.v_design,
                    tether_d=frozen.tether_d,
                    beam_sizing=frozen.beam_sizing,
                    k_mppt_override=frozen.k_mppt,
                    T_lift_N=spec.T_lift_N, theta_lift_deg=spec.theta, elev_deg=spec.elev,
                    blocking_factor=BLOCKING_WIND_FACTOR_5KW,
                    eval_blocking_factor=pd^(1 / 3),
                    thrust_budget_N=budget,
                    auto_resize_rings=false,
                    backline_mode=:active,
                )
                write_csv_row(io, res)
            end
        end
    end
    println("\n=== Stage 6 wake audit complete ===")
end

main()
