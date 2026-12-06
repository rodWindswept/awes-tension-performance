#!/usr/bin/env julia
# Stage 6 Axis A — tip-speed cap sensitivity. Baseline rows fly at
# v_tip_cap=82 m/s; these two rows re-fly the best 2-rotor cells at 72 m/s.
using KiteTurbineDynamics, Printf, Dates

const STUDY_ROOT = "/home/rod/Documents/GitHub/awes-tension-performance"
const DATA_DIR = joinpath(STUDY_ROOT, "data")
include(joinpath(STUDY_ROOT, "simulations", "run_stage3_ktd_campaign.jl"))

const CELLS = [
    (:falcon, "falcon_r2_tip72", [13.05, 3.6, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.72, 0.65],
        95.0, 130.0, 10.0, 10.0, 34335.0, 65.0, 0.55),
    (:pn14, "pn14_r2_tip72", [15.75, 4.4, 2.0, 4.0, -0.2, 2.0, 8.0, 10.0, 0.70, 0.65],
        115.0, 260.0, 10.0, 12.0, 60000.0, 57.5, 0.55),
]

function main()
    dry = "--dry-run" in ARGS
    out_path = joinpath(DATA_DIR, "stage6_tipcap_audit.csv")
    println("Stage 6 Axis A tip-cap audit | KTD HEAD = $KTD_GIT_REV | dry=$dry | UTC = $(Dates.now(Dates.UTC))")
    open(out_path, "w") do io
        write_csv_header(io)
        for (point, label, x, L, KW, vw, vd, T_N, th, ps) in CELLS
            println("  $label (v_tip_cap=72)")
            dry && continue
            res = run_ktd_case("S6_tipcap", label, x;
                L=L, KW=KW, v_wind=vw, v_design=vd, T_lift_N=T_N,
                theta_lift_deg=th, elev_deg=30.0, power_split=ps,
                v_tip_cap=72.0, auto_resize_rings=true, backline_mode=:active)
            write_csv_row(io, res)
        end
    end
    println("=== Stage 6 tip-cap audit $(dry ? "DRY RUN" : "complete") ===")
end

main()
