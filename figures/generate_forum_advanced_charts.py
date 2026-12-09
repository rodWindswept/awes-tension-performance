#!/usr/bin/env python3
"""
Generate 6 advanced multi-dimensional / multi-vectored example charts for forum
discussion and debate (300 dpi PNG + vector PDF), reading 100% of plotted data
verbatim from committed CSVs in data/ and KTD 8bedc955 BEM tables.

Zero hardcoded result arrays; absolute physical values shown on every axis;
explicit zorder layering (grid/fill <= 1, lines/contours = 2, scatter = 3,
quiver = 4, labels = 5) and automated artist bounding-box overlap checking.

Run:
    python3 figures/generate_forum_advanced_charts.py
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path as MplPath
from matplotlib.colors import TwoSlopeNorm
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUT_DIR = REPO_ROOT / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.8,
    "axes.titlesize": 11.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.0,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "xtick.labelsize": 9.0,
    "ytick.labelsize": 9.0,
    "legend.fontsize": 8.1,
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.edgecolor": "#cbd5e1",
    "legend.framealpha": 0.96,
    "grid.color": "#e2e8f0",
    "grid.linewidth": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 300,
    "pdf.fonttype": 42,
})

# Unified Okabe-Ito palette
C_BLUE = "#0072B2"
C_SKY = "#56B4E9"
C_ORANGE = "#D55E00"
C_AMBER = "#E69F00"
C_GREEN = "#009E73"
C_PURPLE = "#CC79A7"
C_SLATE = "#334155"
C_RED = "#b91c1c"
C_MUTED = "#64748b"

# Verbatim KTD 8bedc955 BEM tables (src/aerodynamics.jl & src/bem.jl)
BEM_TSR = np.array([
    0.0, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0,
    2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 2.9, 3.0, 3.1, 3.2,
    3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 4.0, 4.1, 4.2, 4.3, 4.4,
    4.5, 4.6, 4.7, 4.8, 4.9, 5.0, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6,
    5.7, 5.8, 5.9, 6.0, 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8,
    6.9, 7.0, 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8, 7.9, 8.0,
])
BEM_CP = np.array([
    0.0, 0.012948, 0.020703, 0.028457, 0.036211, 0.043965, 0.051719, 0.059474,
    0.067228, 0.074982, 0.082736, 0.090491, 0.098342, 0.110160, 0.121978, 0.133796,
    0.145614, 0.157432, 0.169250, 0.181067, 0.192885, 0.204703, 0.216521, 0.225895,
    0.233633, 0.241371, 0.249108, 0.256846, 0.264584, 0.272322, 0.280060, 0.287798,
    0.295535, 0.303001, 0.303570, 0.304140, 0.304710, 0.305279, 0.305849, 0.306418,
    0.306988, 0.307557, 0.308127, 0.308697, 0.306513, 0.301947, 0.297381, 0.292815,
    0.288249, 0.283683, 0.279116, 0.274550, 0.269984, 0.265418, 0.260489, 0.254080,
    0.247671, 0.241262, 0.234854, 0.228445, 0.222036, 0.215627, 0.209219, 0.202810,
    0.196401, 0.188836, 0.180295, 0.171753, 0.163211, 0.154669, 0.146127, 0.137585,
])
RATIO_TSR = np.array([1.0488, 2.0976, 3.1465, 4.1953, 5.2441, 6.2929, 7.3417, 8.3905])
RATIO_CP_4 = np.array([1.333313, 1.310608, 1.216376, 1.068703, 0.933973, 0.821704, 0.625450, -0.240667])


def cp_ode_4(lam: np.ndarray) -> np.ndarray:
    base = np.interp(lam, BEM_TSR, BEM_CP, left=0.0, right=BEM_CP[-1])
    ratio = np.interp(lam, RATIO_TSR, RATIO_CP_4, left=RATIO_CP_4[0], right=RATIO_CP_4[-1])
    return np.where(base <= 0.0, base, base * ratio)


def load_csv(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check_text_overlaps(fig: plt.Figure, stem: str) -> int:
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = []
    for ax in fig.axes:
        if getattr(ax, "name", "") == "3d":
            continue
        for t in (ax.title, ax._left_title, ax._right_title):
            if t.get_visible() and t.get_text().strip():
                boxes.append((f"title:{t.get_text()[:24]}", t.get_window_extent(renderer)))
        for lbl in (ax.xaxis.label, ax.yaxis.label):
            if lbl.get_visible() and lbl.get_text().strip():
                boxes.append((f"axis:{lbl.get_text()[:24]}", lbl.get_window_extent(renderer)))
        for txt in ax.texts:
            if txt.get_visible() and txt.get_text().strip():
                boxes.append((f"text:{txt.get_text().splitlines()[0][:24]}", txt.get_window_extent(renderer)))
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            boxes.append(("legend", leg.get_window_extent(renderer)))
    for txt in fig.texts:
        if txt.get_visible() and txt.get_text().strip():
            boxes.append((f"figtext:{txt.get_text().splitlines()[0][:24]}", txt.get_window_extent(renderer)))

    overlaps = 0
    for i in range(len(boxes)):
        n1, b1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            n2, b2 = boxes[j]
            ix0 = max(b1.x0 + 1, b2.x0 + 1)
            iy0 = max(b1.y0 + 1, b2.y0 + 1)
            ix1 = min(b1.x1 - 1, b2.x1 - 1)
            iy1 = min(b1.y1 - 1, b2.y1 - 1)
            if ix1 > ix0 and iy1 > iy0:
                overlaps += 1
                print(f"  [OVERLAP in {stem}] {n1!r} <-> {n2!r} ({ix1 - ix0:.0f}x{iy1 - iy0:.0f} px)")
    if overlaps == 0:
        print(f"  [BBOX CHECK {stem}] 0 text/legend overlaps")
    return overlaps


def save_fig(fig: plt.Figure, stem: str) -> None:
    check_text_overlaps(fig, stem)
    png_path = OUT_DIR / f"{stem}.png"
    pdf_path = OUT_DIR / f"{stem}.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight", pad_inches=0.22, facecolor="white")
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.22, facecolor="white")
    plt.close(fig)
    print(f"Wrote {png_path.name} and {pdf_path.name}")


# =============================================================================
# ADV 1: 2D Regime & Crossover Contour Map (log T_op x V_wind)
# =============================================================================
def build_adv01_contour() -> None:
    yoyo_rows = load_csv(DATA_DIR / "stage2_yoyo_tension_envelope.csv")
    s5_rows = load_csv(DATA_DIR / "stage5_mode_b_wind_sweep.csv")
    s6_rows = load_csv(DATA_DIR / "stage6_equal_share_wind_sweep.csv")

    # Build Yo-yo Class I electrical psi_T(T, V) table
    yoyo_tensions = sorted(set(float(r["t_op_target_N"]) for r in yoyo_rows if r["lifter_class"] == "I"))
    yoyo_winds = sorted(set(float(r["wind_ms"]) for r in yoyo_rows if r["lifter_class"] == "I"))
    yoyo_psi = {}
    yoyo_reg = {}
    for r in yoyo_rows:
        if r["lifter_class"] == "I":
            key = (float(r["t_op_target_N"]), float(r["wind_ms"]))
            yoyo_psi[key] = float(r["psi_t_target_elec_W_per_N"])
            yoyo_reg[key] = r["regime"]

    # Build Mode B electrical psi_T(T, V) from Stage 5 ladder + Stage 6 Option 3A at 34.3 & 60 kN
    # Rung map: prefix -> nominal tension
    kt_by_t: Dict[float, Dict[float, float]] = {}
    s5_prefixes = ["anchor_5kw", "rung_1.5kN", "rung_4kN", "rung_10kN",
                   "rung_20kN", "rung_100kN", "rung_200kN"]
    for r in s5_rows:
        if r["status"] != "PASS":
            continue
        pref = "_".join(r["label"].split("_")[:-1])
        if pref in s5_prefixes:
            t_op = float(r["T_lift_N"])
            w = float(r["v_wind_ms"])
            kt_by_t.setdefault(t_op, {})[w] = float(r["psi_T_ode_elec"])
    # Inject locked Stage 6 Option 3A N=1 rows at 34.335 kN & 60.0 kN
    for r in s6_rows:
        if r["label"].startswith("s6_falcon_r1_v") or r["label"].startswith("s6_pn14_r1_v"):
            t_op = float(r["T_lift_N"])
            w = float(r["v_wind_ms"])
            kt_by_t.setdefault(t_op, {})[w] = float(r["psi_T_ode_elec"])

    kt_tensions = sorted(kt_by_t.keys())
    log_kt_t = np.log10(kt_tensions)
    log_yy_t = np.log10(yoyo_tensions)

    # Evaluate smooth 2D grid on log10(T_op) in [324 N, 200 kN] x V in [6, 15] m/s
    T_grid = np.geomspace(min(kt_tensions), max(kt_tensions), 120)
    V_grid = np.linspace(6.0, 15.0, 90)
    TT, VV = np.meshgrid(T_grid, V_grid)
    log2_ratio = np.zeros_like(TT)

    for iv, v in enumerate(V_grid):
        # Interpolate Mode B across wind v at each rung, then in log10(T)
        kt_vals_at_v = []
        for t in kt_tensions:
            ws = sorted(kt_by_t[t].keys())
            ps = [kt_by_t[t][w] for w in ws]
            kt_vals_at_v.append(np.interp(v, ws, ps))
        psi_kt_row = np.interp(np.log10(T_grid), log_kt_t, kt_vals_at_v)

        # Interpolate Yo-yo Class I across wind v at each tension, then in log10(T)
        yy_vals_at_v = []
        for t in yoyo_tensions:
            ps = [yoyo_psi[(t, w)] for w in yoyo_winds]
            yy_vals_at_v.append(np.interp(v, yoyo_winds, ps))
        psi_yy_row = np.interp(np.log10(T_grid), log_yy_t, yy_vals_at_v)

        ratio = np.clip(psi_kt_row / np.maximum(psi_yy_row, 1e-6), 0.125, 16.0)
        log2_ratio[iv, :] = np.log2(ratio)

    fig, ax = plt.subplots(figsize=(11.8, 6.5))
    plt.subplots_adjust(left=0.09, right=0.88, top=0.88, bottom=0.19)

    levels = np.linspace(-2.5, 3.5, 25)
    norm = TwoSlopeNorm(vmin=-2.5, vcenter=0.0, vmax=3.5)
    cf = ax.contourf(TT, VV, log2_ratio, levels=levels, cmap="RdBu", norm=norm, alpha=0.88, zorder=1)

    # Bold iso-ratio contours (real ratios: 0.25x, 0.5x, 1.0x parity, 2x, 4x, 8x)
    c_lvls = [-2.0, -1.0, 0.0, 1.0, 2.0, 3.0]
    cs = ax.contour(TT, VV, log2_ratio, levels=c_lvls, colors="#0f172a",
                    linewidths=[0.9, 1.1, 2.6, 1.1, 1.0, 0.9],
                    linestyles=["--", "--", "-", "-", "-", "-"], zorder=2)
    fmt_map = {-2.0: "0.25×", -1.0: "0.5×", 0.0: "1.0× PARITY", 1.0: "2×", 2.0: "4×", 3.0: "8×"}
    # Explicit clean manual contour-label anchor coordinates well away from boxes
    manual_pos = [
        (165000, 9.2),   # 0.25x
        (60000, 8.4),    # 0.5x
        (45000, 11.8),   # 1.0x PARITY
        (16500, 13.8),   # 2x
        (4800, 12.6),    # 4x
        (780, 7.6),      # 8x
    ]
    ax.clabel(cs, fmt=fmt_map, fontsize=8.3, inline=True, inline_spacing=5, manual=manual_pos)

    # Yo-yo tension-cap knee boundary from stage2_yoyo_tension_envelope.csv (cubic_I -> tension_cap_II)
    knee_t, knee_v = [], []
    for t in yoyo_tensions:
        if t < min(kt_tensions):
            continue
        reg_at_6 = yoyo_reg[(t, 6.0)]
        # Find first wind where regime != cubic_I
        v_cap = None
        for w in yoyo_winds:
            if yoyo_reg[(t, w)] != "cubic_I":
                v_cap = w
                break
        if v_cap is not None:
            knee_t.append(t)
            knee_v.append(v_cap)
    ax.plot(knee_t, knee_v, color="#7c2d12", lw=2.0, ls="-.", zorder=3,
            label="Yo-yo tension-cap boundary (cubic → capped)")

    # Overlay verified ODE rungs as vertical marker lines + landmarks (zorder=3, labels=5)
    landmarks = [
        (324.1, 11.0, "KTD 5 kW\n(324 N)", (720, 13.7)),
        (34335.0, 10.0, "Falcon Opt 3A\n(34.3 kN, 10 m/s)", (11500, 8.6)),
        (60000.0, 12.0, "PN-14 Opt 3A\n(60 kN, 12 m/s)", (95000, 13.6)),
    ]
    for tx, vx, lbl, xy_t in landmarks:
        ax.scatter([tx], [vx], s=85, marker="*", facecolor="#fef08a",
                   edgecolor="#0f172a", lw=1.2, zorder=4)
        ax.annotate(lbl, xy=(tx, vx), xytext=xy_t, fontsize=8.1, fontweight="bold",
                    color="#0f172a", ha="center",
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#334155", alpha=0.95),
                    arrowprops=dict(arrowstyle="-|>", color="#0f172a", lw=1.1), zorder=5)

    # Region labels
    ax.text(1400, 10.4, "KITE TURBINE ADVANTAGE\n($\\psi_{T,\\mathrm{KT}} > \\psi_{T,\\mathrm{yo\\text{-}yo}}$)",
            ha="center", va="center", fontsize=9.2, fontweight="bold", color="#0c4a6e",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=C_BLUE, alpha=0.90), zorder=5)
    ax.text(85000, 7.3, "YO-YO ADVANTAGE\n($\\psi_{T,\\mathrm{yo\\text{-}yo}} > \\psi_{T,\\mathrm{KT}}$)",
            ha="center", va="center", fontsize=9.2, fontweight="bold", color="#7f1d1d",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=C_RED, alpha=0.90), zorder=5)

    cbar = fig.colorbar(cf, ax=ax, pad=0.02, aspect=26)
    cbar.set_ticks([-2, -1, 0, 1, 2, 3])
    cbar.set_ticklabels(["0.25× (Yo-yo 4×)", "0.5× (Yo-yo 2×)", "1.0× (Parity)",
                         "2× (KT 2×)", "4× (KT 4×)", "8× (KT 8×)"])
    cbar.set_label("Electrical specific-power ratio $\\psi_T(\\mathrm{KT}) / \\psi_T(\\mathrm{Yo\\text{-}yo})$",
                   fontsize=9.5)

    ax.set_xscale("log")
    ax.set_xlim(324.1, 200000)
    ax.set_ylim(6.0, 15.0)
    ax.set_xlabel("Operating lifting-line tension $T_{\\mathrm{op}}$ [N]  (log scale)")
    ax.set_ylabel("Wind speed $V$ [m/s]")
    ax.set_title("Chart 1 (2D Phase Contour): Cross-Architecture Territory Map across Tension & Wind",
                 loc="left", pad=10)
    ax.legend(loc="lower left", fontsize=8.3)
    ax.grid(True, linestyle=":", alpha=0.45, zorder=1)

    caption = (
        "IMPLICATIONS: Blue territory = kite turbine exceeds Class I yo-yo per unit tension; red territory = yo-yo leads. "
        "Below ~10 kN, kite turbines win across every wind speed (2×–8×). At utility scale (34–60 kN), the 1.0× parity cliff "
        "cuts diagonally across high wind (11.6 m/s Falcon, 14.0 m/s PN-14) once yo-yo output hits its tension/drum cap. "
        "Data: Stage 2 envelope + Stage 5/6 ODE wind sweeps (34.3 & 60 kN use Option 3A, KTD 8bedc955)."
    )
    cap = fig.text(0.09, 0.015, caption, fontsize=8.0, color="#444444",
                   ha="left", va="bottom", style="italic", wrap=True)
    save_fig(fig, "forum_adv01_regime_contour_map")


# =============================================================================
# ADV 2: Sky-Anchor Vector Quiver + Collapse-Margin Field (theta_lift x V_wind)
# =============================================================================
def build_adv02_quiver() -> None:
    rows = load_csv(DATA_DIR / "stage2_lifter_elevation_tradeoff.csv")

    fig, axes = plt.subplots(1, 2, figsize=(14.0, 6.4), gridspec_kw={"wspace": 0.25})
    plt.subplots_adjust(left=0.07, right=0.89, top=0.79, bottom=0.19)

    specs = [
        ("kitepower_falcon", "(a) Kitepower Falcon ($T_{\\mathrm{cap}} = 34.3$ kN)", 34.335),
        ("skysails_pn14", "(b) SkySails PN-14 ($T_{\\mathrm{cap}} = 60.0$ kN)", 60.0),
    ]

    im_ref = None
    for idx, (skey, title, t_cap) in enumerate(specs):
        ax = axes[idx]
        sub = [r for r in rows if r["spec_key"] == skey]
        winds = sorted(set(float(r["wind_input_ms"]) for r in sub))
        thetas = sorted(set(float(r["theta_lift_deg"]) for r in sub))

        lookup = {(float(r["wind_input_ms"]), float(r["theta_lift_deg"])): r for r in sub}
        Z_margin = np.zeros((len(winds), len(thetas)))
        for iw, w in enumerate(winds):
            for it, th in enumerate(thetas):
                Z_margin[iw, it] = float(lookup[(w, th)]["trpt_collapse_margin_est"])

        # Background heatmap: TRPT collapse margin estimate (origin='lower', explicit range)
        im = ax.imshow(Z_margin, origin="lower", aspect="auto", cmap="YlGnBu",
                       vmin=0.5, vmax=5.5,
                       extent=[min(thetas) - 1.25, max(thetas) + 1.25, -0.5, len(winds) - 0.5],
                       alpha=0.80, zorder=1)
        im_ref = im

        # Subsampled quiver vectors showing exact (F_horiz, F_vert) sky-anchor force vectors
        q_thetas = [t for t in thetas if int(round(t)) % 5 == 0]  # every 5 deg for crisp arrows
        qx, qy, qu, qv = [], [], [], []
        for iw, w in enumerate(winds):
            for th in q_thetas:
                r = lookup[(w, th)]
                fh = float(r["f_horiz_kN"])
                fv = float(r["f_vert_kN"])
                # Normalize vector arrow display length against rig T_cap (so full cap = ~3.6 deg x-width)
                qx.append(th)
                qy.append(iw)
                qu.append(fh / t_cap)
                qv.append(fv / t_cap)

        ax.quiver(qx, qy, qu, qv, color="#0f172a", alpha=0.85,
                  scale=12.5, width=0.0045, headwidth=4.5, headlength=5.5,
                  pivot="tail", zorder=4)

        # Trace minimum-ripple +/-7.5 deg circling optimum across each wind speed!
        opt_th, opt_y, opt_txt = [], [], []
        for iw, w in enumerate(winds):
            best_th, best_rip, best_fv = None, 999.0, 0.0
            for th in thetas:
                band = [t for t in thetas if th - 7.5 - 1e-6 <= t <= th + 7.5 + 1e-6]
                if len(band) == 7:
                    fvs = [float(lookup[(w, t)]["f_vert_kN"]) for t in band]
                    m = float(np.mean(fvs))
                    rip = 100.0 * (max(fvs) - min(fvs)) / m
                    if rip < best_rip:
                        best_rip, best_th, best_fv = rip, th, m
            if best_th is not None:
                opt_th.append(best_th)
                opt_y.append(iw)
                opt_txt.append(f"{best_th:.0f}° ({best_fv:.0f} kN)")

        ax.plot(opt_th, opt_y, color=C_ORANGE, lw=2.6, ls="-", zorder=4,
                label="Min-ripple $\\pm 7.5^\\circ$ circling optimum")
        ax.scatter(opt_th, opt_y, s=95, marker="*", facecolor="#fef08a",
                   edgecolor=C_ORANGE, lw=1.3, zorder=5)
        for tx, ty, txt in zip(opt_th, opt_y, opt_txt):
            off_x = -6.8 if tx > 55 else 6.8
            ax.text(tx + off_x, ty - 0.28, txt, ha="center", va="top",
                    fontsize=7.6, fontweight="bold", color="#7c2d12",
                    bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor=C_ORANGE, alpha=0.92),
                    zorder=5)

        ax.set_yticks(range(len(winds)))
        ax.set_yticklabels([f"{w:.0f} m/s" for w in winds])
        ax.set_xlabel("Lifting-line elevation angle $\\theta_{\\mathrm{lift}}$ [deg]")
        if idx == 0:
            ax.set_ylabel("Reference wind speed $V$ [m/s]")
        ax.set_title(title, loc="left", pad=28)
        ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.015), fontsize=7.9, borderaxespad=0.0)

    cax = fig.add_axes([0.91, 0.19, 0.018, 0.60])
    cbar = fig.colorbar(im_ref, cax=cax)
    cbar.set_label("TRPT torsional collapse margin index ($\\tau_{\\mathrm{cap}}/\\tau_{\\mathrm{op}}$)", fontsize=9.2)

    fig.suptitle("Chart 2 (Vector Quiver + Heatmap): Sky-Anchor Force Vectors & Torsional Margin Across Elevation and Wind",
                 fontsize=12.4, fontweight="bold", y=0.96)
    caption = (
        "IMPLICATIONS: Arrow direction & length show exact sky-anchor force vectors (F_horiz, F_vert) normalised to T_cap; "
        "shading shows TRPT torsional collapse margin (darker = stronger shaft preload). As wind strengthens, the tension-cap "
        "knee shifts right, pulling the minimum-ripple circling optimum steeper (orange stars) while preserving full margin. "
        "Data: data/stage2_lifter_elevation_tradeoff.csv (fixed-tether circling, v_out = 0)."
    )
    fig.text(0.07, 0.018, caption, fontsize=8.0, color="#444444",
             ha="left", va="bottom", style="italic", wrap=True)
    save_fig(fig, "forum_adv02_skyanchor_quiver_field")


# =============================================================================
# ADV 3: Parallel-Coordinates Multi-Objective Plot (Real Absolute Axis Ticks!)
# =============================================================================
def build_adv03_parallel_coords() -> None:
    gate_rows = load_csv(DATA_DIR / "stage6_thrust_sweep_restamp.csv")
    aep_rows = load_csv(DATA_DIR / "stage6_aep_restamp.csv")

    aep8 = {}
    for r in aep_rows:
        if abs(float(r["vmean"]) - 8.0) < 1e-6:
            aep8[r["point"]] = float(r["aep_mwh"])

    # Extract 8 real physical dimensions directly from committed CSVs
    records = []
    for r in gate_rows:
        lbl = r["label"]  # e.g. falcon_r1_eq -> s6_falcon_r1
        rig = "Falcon" if lbl.startswith("falcon") else "PN-14"
        n = int(r["n_active"])
        pt_key = f"s6_{rig.lower().replace('-', '')}_r{n}"
        p_elec = float(r["P_ode_elec_kW"])
        m_net = float(r["m_air_net_kg"])
        records.append({
            "rig": rig,
            "N": n,
            "P_elec": p_elec,
            "AEP8": aep8[pt_key],
            "m_net": m_net,
            "W_per_kg": 1000.0 * p_elec / m_net,
            "clear": float(r["clearance_m"]),
            "FoS_teth": float(r["fos_tether_phys"]),
            "FoS_ring": float(r["fos_ring"]),
            "twist_deg": float(r["delta_alpha_deg"]),
        })

    axes_spec = [
        ("N", "Rotors\n$N$", 1.0, 4.0, [1, 2, 3, 4], "{:.0f}"),
        ("P_elec", "Elec Power\n[kW]", 40.0, 115.0, [45, 60, 80, 100, 110], "{:.0f}"),
        ("AEP8", "AEP @ 8 m/s\n[MWh/yr]", 320.0, 480.0, [330, 360, 400, 440, 470], "{:.0f}"),
        ("m_net", "Aloft Mass\n[kg]", 850.0, 1850.0, [900, 1100, 1300, 1500, 1750], "{:.0f}"),
        ("W_per_kg", "Specific Power\n[W / kg aloft]", 38.0, 68.0, [40, 48, 56, 64], "{:.0f}"),
        ("clear", "Clearance\n[m]", 8.0, 45.0, [10, 20, 30, 40], "{:.0f}"),
        ("FoS_ring", "Ring Buckling\nFoS", 9.0, 19.5, [10, 12, 15, 18], "{:.0f}"),
        ("twist_deg", "Shaft Twist\n$\\Delta\\alpha$ [deg]", 20.0, 160.0, [30, 60, 90, 120, 150], "{:.0f}°"),
    ]

    fig, ax = plt.subplots(figsize=(14.2, 6.4))
    plt.subplots_adjust(left=0.05, right=0.96, top=0.80, bottom=0.22)
    n_ax = len(axes_spec)
    xs = np.arange(n_ax)

    # Vertical spines + absolute physical tick marks on EVERY axis
    for i, (key, label, lo, hi, ticks, fmt) in enumerate(axes_spec):
        ax.plot([i, i], [0.0, 1.0], color="#475569", lw=1.3, zorder=1)
        ax.text(i, 1.055, label, ha="center", va="bottom", fontsize=8.8,
                fontweight="bold", color="#0f172a", zorder=5)
        for tv in ticks:
            yn = (tv - lo) / (hi - lo)
            ax.plot([i - 0.045, i + 0.045], [yn, yn], color="#475569", lw=1.0, zorder=2)
            ax.text(i - 0.065, yn, fmt.format(tv), ha="right", va="center",
                    fontsize=7.6, color="#334155",
                    bbox=dict(boxstyle="square,pad=0.05", facecolor="white", edgecolor="none", alpha=0.85),
                    zorder=5)

    # Plot each configuration polyline (solid thick = N=1, dashed = N=2, dash-dot = N=3, dotted = N=4)
    ls_map = {1: "-", 2: "--", 3: "-.", 4: ":"}
    lw_map = {1: 2.6, 2: 2.3, 3: 2.1, 4: 1.9}
    mk_map = {1: "o", 2: "s", 3: "^", 4: "D"}

    for rec in records:
        col = C_BLUE if rec["rig"] == "Falcon" else C_ORANGE
        n = rec["N"]
        ys = [(rec[k] - lo) / (hi - lo) for (k, _, lo, hi, _, _) in axes_spec]
        lbl = f"{rec['rig']} $N={n}$ ({rec['P_elec']:.0f} kW, {rec['m_net']:.0f} kg, $\\Delta\\alpha={rec['twist_deg']:.0f}^\\circ$)"
        ax.plot(xs, ys, color=col, ls=ls_map[n], lw=lw_map[n], alpha=0.90,
                marker=mk_map[n], ms=5.8, mec="white", mew=0.6, label=lbl, zorder=3)

    # Highlight the big hidden discovery cleanly to the RIGHT of Axis 7 (zero tick collision)
    ax.annotate("Hidden trade-off:\n$N=1 \\rightarrow 4$ slashes\nshaft twist by 76%\n(149° → 34° PN-14;\n115° → 27° Falcon)",
                xy=(7.02, (33.7 - 20.0) / 140.0), xytext=(7.45, 0.30),
                ha="left", va="center", fontsize=8.0, fontweight="bold", color="#065f46",
                bbox=dict(boxstyle="round,pad=0.28", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=0.95),
                arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=1.2), zorder=5)

    ax.set_xlim(-0.45, n_ax + 1.15)
    ax.set_ylim(-0.06, 1.18)
    ax.axis("off")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=4, fontsize=7.6,
              columnspacing=1.0, frameon=True)

    fig.suptitle("Chart 3 (8-Axis Parallel Coordinates): Multi-Objective Trade-Offs Across All Option 3A Stacks (Absolute Units)",
                 fontsize=12.4, fontweight="bold", y=0.95)
    caption = (
        "IMPLICATIONS: Plotting all 8 coupled metrics simultaneously in absolute units exposes a hidden structural benefit of multi-rotor "
        "stacking: moving from N = 1 to N = 3–4 sacrifices 13–19% electrical power and ~20 m ground clearance, but cuts aloft mass by "
        "12–28%, boosts ring buckling FoS by +57–64%, and slashes total TRPT helical twist Δα by 4×. Data: stage6_thrust_sweep_restamp.csv + stage6_aep_restamp.csv."
    )
    fig.text(0.05, 0.015, caption, fontsize=7.9, color="#444444",
             ha="left", va="bottom", style="italic", wrap=True)
    save_fig(fig, "forum_adv03_parallel_coordinates")


# =============================================================================
# ADV 4: Paired Sankey / Alluvial Energy-Loss Flow (Yo-Yo vs Kite Turbine)
# =============================================================================
def draw_sankey_ribbon(ax, x0, y0_bot, y0_top, x1, y1_bot, y1_top, color, alpha=0.45, zorder=2):
    xm = 0.5 * (x0 + x1)
    verts = [
        (x0, y0_top), (xm, y0_top), (xm, y1_top), (x1, y1_top),
        (x1, y1_bot), (xm, y1_bot), (xm, y0_bot), (x0, y0_bot),
        (x0, y0_top),
    ]
    codes = [
        MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    ax.add_patch(patches.PathPatch(MplPath(verts, codes), facecolor=color, edgecolor="none",
                                   alpha=alpha, zorder=zorder))


def build_adv04_sankey() -> None:
    yoyo_bm = load_csv(DATA_DIR / "stage2_yoyo_benchmarks.csv")
    gate_rows = {r["label"]: r for r in load_csv(DATA_DIR / "stage6_thrust_sweep_restamp.csv")}
    wake_rows = {r["label"]: r for r in load_csv(DATA_DIR / "stage6_wake_audit_restamp.csv")}

    def get_bm(spec_key: str, wind: float) -> Dict[str, str]:
        for r in yoyo_bm:
            if r["spec_key"] == spec_key and abs(float(r["wind_input_ms"]) - wind) < 1e-6:
                return r
        raise KeyError((spec_key, wind))

    # Compute exact Falcon @ 10 m/s and PN-14 @ 12 m/s energy budgets from CSVs (zero hardcoding!)
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 6.5), gridspec_kw={"wspace": 0.14})
    plt.subplots_adjust(left=0.04, right=0.96, top=0.84, bottom=0.18)

    cases = [
        ("kitepower_falcon", 10.0, "falcon_r2_eq", "falcon_r2_nowake",
         "(a) Falcon Scale ($T = 34.3$ kN, $V = 10$ m/s): Yo-Yo vs Kite Turbine $N = 2$"),
        ("skysails_pn14", 12.0, "pn14_r2_eq", "pn14_r2_nowake",
         "(b) PN-14 Scale ($T = 60.0$ kN, $V = 12$ m/s): Yo-Yo vs Kite Turbine $N = 2$"),
    ]

    for idx, (skey, wind, g_key, nw_key, title) in enumerate(cases):
        ax = axes[idx]
        bm = get_bm(skey, wind)
        g = gate_rows[g_key]
        nw = wake_rows[nw_key]

        # --- Yo-Yo exact loss cascade from stage2_yoyo_benchmarks.csv ---
        p_yy_elec = float(bm["p_elec_avg_kW"])
        p_yy_mech = float(bm["p_mech_avg_kW"])
        eta_cyc = float(bm["eta_cycle"])         # duty_cycle * eta_pumping
        duty = float(bm["duty_cycle"])
        eta_p = float(bm["eta_pumping"])
        # Peak reel-out mechanical traction power = T_out * v_out
        p_yy_reelout = float(bm["t_out_kN"]) * float(bm["v_out_ms"])  # kW!
        loss_yy_duty = p_yy_reelout * (1.0 - duty)
        loss_yy_retract = p_yy_reelout * duty * (1.0 - eta_p)
        loss_yy_dt = p_yy_mech - p_yy_elec

        # --- Kite Turbine (N=2) exact loss cascade from stage6 CSVs ---
        p_kt_elec = float(g["P_ode_elec_kW"])
        p_kt_mech = float(g["P_ode_mech_kW"])
        p_kt_nowake = float(nw["P_ode_mech_kW"])
        cos_e265 = float(g["cos_elev_265"])
        cos_b265 = math.cos(math.radians(float(g["bank_deg"]))) ** 2.65
        proj_tot = cos_e265 * cos_b265
        # Gross un-tilted BEM swept harvest for the 2 rotors (A_swept * 2, cp_bem, V)
        p_kt_gross_flat = (0.5 * 1.225 * (2.0 * float(g["A_swept_m2"])) * (wind ** 3) * float(g["cp_bem"])) / 1000.0
        p_kt_after_proj = p_kt_gross_flat * proj_tot
        loss_kt_proj = max(0.0, p_kt_gross_flat - p_kt_after_proj)
        loss_kt_wake = max(0.0, p_kt_nowake - p_kt_mech)
        loss_kt_drag = max(0.0, p_kt_after_proj - p_kt_nowake)
        loss_kt_dt = p_kt_mech - p_kt_elec

        # Normalize visual height against the larger gross top bar so both sides share exact kW scale!
        scale_max = max(p_yy_reelout, p_kt_gross_flat)
        s = 3.8 / scale_max  # data height units per kW

        ax.set_xlim(-0.3, 10.7)
        ax.set_ylim(-0.9, 11.8)
        ax.axis("off")
        ax.set_title(title, loc="left", pad=8)

        # ---- TOP BAND (y_base = 6.5): Yo-Yo Class Device ----
        yb = 6.5
        xs = [0.2, 2.8, 5.4, 8.0]
        bw = 0.55
        stages_yy = [
            (p_yy_reelout, f"Reel-out\n{p_yy_reelout:.0f} kW", C_SLATE),
            (p_yy_reelout - loss_yy_duty, f"After duty\n({duty*100:.0f}%)\n{p_yy_reelout - loss_yy_duty:.0f} kW", "#475569"),
            (p_yy_mech, f"Cycle mech\n{p_yy_mech:.0f} kW", "#64748b"),
            (p_yy_elec, f"Grid elec\n{p_yy_elec:.1f} kW", C_ORANGE),
        ]
        losses_yy = [
            (loss_yy_duty, f"Reel-in idle\n−{loss_yy_duty:.0f} kW"),
            (loss_yy_retract, f"Retract E\n−{loss_yy_retract:.0f} kW"),
            (loss_yy_dt, f"Buffer+DT\n−{loss_yy_dt:.0f} kW"),
        ]
        ax.text(0.2, yb + p_yy_reelout * s + 0.72, "Mode A: Yo-Yo Class Device (pulsed)",
                fontsize=9.0, fontweight="bold", color=C_ORANGE)
        for j, (val, lbl, col) in enumerate(stages_yy):
            h = val * s
            ax.add_patch(patches.Rectangle((xs[j], yb), bw, h, facecolor=col, edgecolor="#0f172a", lw=0.8, zorder=3))
            ax.text(xs[j] + bw / 2, yb - 0.16, lbl, ha="center", va="top", fontsize=7.5, color="#1e293b", zorder=5)
            if j < len(stages_yy) - 1:
                h_next = stages_yy[j + 1][0] * s
                draw_sankey_ribbon(ax, xs[j] + bw, yb, yb + h_next, xs[j + 1], yb, yb + h_next, col, alpha=0.35)
                l_val, l_lbl = losses_yy[j]
                lh = l_val * s
                if lh > 0.04:
                    y_drop = yb + h + 0.20
                    draw_sankey_ribbon(ax, xs[j] + bw, yb + h_next, yb + h,
                                       xs[j] + bw + 0.90, y_drop - lh * 0.45, y_drop, C_RED, alpha=0.38)
                    ax.text(xs[j] + bw + 0.98, y_drop - lh * 0.22, l_lbl,
                            ha="left", va="center", fontsize=7.2, fontweight="bold", color=C_RED, zorder=5)

        # ---- BOTTOM BAND (y_base = 0.7): Kite Turbine N=2 ----
        yb2 = 0.7
        xs2 = [0.2, 2.35, 4.50, 6.65, 8.80]
        stages_kt = [
            (p_kt_gross_flat, f"Flat BEM\n{p_kt_gross_flat:.0f} kW", C_BLUE),
            (p_kt_after_proj, f"After tilt/bank\n{p_kt_after_proj:.0f} kW", "#0284c7"),
            (p_kt_nowake, f"After drag\n{p_kt_nowake:.0f} kW", C_SKY),
            (p_kt_mech, f"Shaft mech\n{p_kt_mech:.0f} kW", "#0d9488"),
            (p_kt_elec, f"Grid elec\n{p_kt_elec:.1f} kW", C_GREEN),
        ]
        losses_kt = [
            (loss_kt_proj, f"cos^2.65\n−{loss_kt_proj:.0f} kW"),
            (loss_kt_drag, f"Rope drag\n−{loss_kt_drag:.0f} kW"),
            (loss_kt_wake, f"Wake\n−{loss_kt_wake:.0f} kW"),
            (loss_kt_dt, f"1-pass DT\n−{loss_kt_dt:.0f} kW"),
        ]
        ax.text(0.2, yb2 + p_kt_gross_flat * s + 0.72, "Mode B: Kite Turbine N = 2 (continuous)",
                fontsize=9.0, fontweight="bold", color=C_BLUE)
        for j, (val, lbl, col) in enumerate(stages_kt):
            h = val * s
            ax.add_patch(patches.Rectangle((xs2[j], yb2), bw, h, facecolor=col, edgecolor="#0f172a", lw=0.8, zorder=3))
            ax.text(xs2[j] + bw / 2, yb2 - 0.16, lbl, ha="center", va="top", fontsize=7.3, color="#1e293b", zorder=5)
            if j < len(stages_kt) - 1:
                h_next = stages_kt[j + 1][0] * s
                draw_sankey_ribbon(ax, xs2[j] + bw, yb2, yb2 + h_next, xs2[j + 1], yb2, yb2 + h_next, col, alpha=0.35)
                l_val, l_lbl = losses_kt[j]
                lh = l_val * s
                if lh > 0.03:
                    y_drop = yb2 + h + 0.20
                    draw_sankey_ribbon(ax, xs2[j] + bw, yb2 + h_next, yb2 + h,
                                       xs2[j] + bw + 0.62, y_drop - lh * 0.45, y_drop, C_RED, alpha=0.38)
                    ax.text(xs2[j] + bw + 0.68, y_drop - lh * 0.22, l_lbl,
                            ha="left", va="center", fontsize=7.0, fontweight="bold", color=C_RED, zorder=5)

    fig.suptitle("Chart 4 (Paired Energy-Flow Sankey): Where Every Kilowatt Goes in Both Architectures (Absolute kW)",
                 fontsize=12.4, fontweight="bold", y=0.95)
    caption = (
        "IMPLICATIONS: Both ribbons share an identical vertical kW scale per panel. Yo-yo devices lose most power to cycle duty dead-time "
        "(37–49% off-reel) and double-conversion storage buffering (23–25% of mech). Kite turbines lose most to shaft-tilt/bank cosine "
        "projection (~31%), followed by spinning-tether drag and inter-rotor wake, then convert continuously at 85.7%. Data: Stage 2 + Stage 6 CSVs."
    )
    fig.text(0.04, 0.018, caption, fontsize=7.9, color="#444444",
             ha="left", va="bottom", style="italic", wrap=True)
    save_fig(fig, "forum_adv04_energy_sankey_waterfall")


# =============================================================================
# ADV 5: Off-Design Safety-Envelope Multi-Track Telemetry (4 -> 17 m/s, Absolute!)
# =============================================================================
def build_adv05_safety_telemetry() -> None:
    ws_rows = load_csv(DATA_DIR / "stage6_equal_share_wind_sweep.csv")
    tc_rows = load_csv(DATA_DIR / "stage6_tipcap_audit_restamp.csv")

    def collect_series(prefix: str, tc_prefix: str | None = None):
        by_v = {}
        for r in ws_rows:
            if r["label"].startswith(prefix + "_v"):
                by_v[float(r["v_wind_ms"])] = r
        # Append 17 m/s point from tipcap_audit (tip82) where available
        if tc_prefix:
            for r in tc_rows:
                if r["label"] == f"{tc_prefix}_v17_tip82":
                    by_v[17.0] = r
        vs = sorted(by_v.keys())
        return vs, [by_v[v] for v in vs]

    series_cfg = [
        ("s6_falcon_r1", "falcon_r1", "Falcon $N=1$", C_BLUE, "-", "o"),
        ("s6_falcon_r3", None, "Falcon $N=3$ (min mass)", C_SKY, "--", "s"),
        ("s6_pn14_r1", "pn14_r1", "PN-14 $N=1$", C_ORANGE, "-", "o"),
        ("s6_pn14_r2", None, "PN-14 $N=2$ (min mass)", C_AMBER, "--", "s"),
    ]

    metrics = [
        ("fos_tether_phys", "Tether Physical FoS  [—]", 1.5, "below", "Hard floor 1.5 (FIRST TO BIND)", (0.8, 6.2)),
        ("v_tip_ms", "Blade Tip Speed $v_{\\mathrm{tip}}$  [m/s]", 72.0, "above", "72 m/s acoustic cap (120 m/s structural)", (12, 86)),
        ("tau_cap_ratio", "Torque Collapse Ratio $\\tau / \\tau_{\\mathrm{cap}}$", 0.67, "above", "Collapse margin floor (1 / 1.5)", (0.0, 0.78)),
        ("fos_ring", "Spacer-Ring Buckling FoS  [—]", 2.5, "below", "Campaign target floor 2.5", (0.0, 22.0)),
        ("delta_alpha_deg", "Total TRPT Shaft Twist $\\Delta\\alpha$  [deg]", None, None, None, (0.0, 240.0)),
        ("winch_T_el_N", "Active-Winch Backline Tension  [kN]", 0.0, "below", "Zero-slack tension-only floor", (0.0, 42.0)),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(14.4, 7.6), gridspec_kw={"wspace": 0.25, "hspace": 0.34})
    plt.subplots_adjust(left=0.06, right=0.98, top=0.84, bottom=0.15)

    for mi, (col_name, ylabel, redline, danger_side, rl_lbl, ylim) in enumerate(metrics):
        ax = axes[mi // 3, mi % 3]
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(True, linestyle="--", alpha=0.6, zorder=1)

        for pref, tc_pref, lbl, col, ls, mk in series_cfg:
            vs, rs = collect_series(pref, tc_pref)
            ys = [float(r[col_name]) / (1000.0 if col_name == "winch_T_el_N" else 1.0) for r in rs]
            ax.plot(vs, ys, color=col, ls=ls, lw=2.1, marker=mk, ms=4.2, label=lbl, zorder=3)

        if redline is not None:
            ax.axhline(redline, color=C_RED, lw=1.6, ls=":", zorder=2)
            if danger_side == "below":
                ax.axhspan(ylim[0], redline, color="#fee2e2", alpha=0.45, zorder=0)
                ytxt = redline + 0.04 * (ylim[1] - ylim[0])
                va = "bottom"
            else:
                ax.axhspan(redline, ylim[1], color="#fee2e2", alpha=0.45, zorder=0)
                ytxt = redline - 0.04 * (ylim[1] - ylim[0])
                va = "top"
            ax.text(4.3, ytxt, rl_lbl, fontsize=7.4, fontweight="bold", color=C_RED, va=va, zorder=5)

        ax.set_xlim(3.6, 17.5)
        ax.set_ylim(*ylim)
        ax.set_ylabel(ylabel, fontsize=9.2)
        if mi >= 3:
            ax.set_xlabel("Wind speed $V$ [m/s]")
        ax.set_title(f"({chr(97 + mi)}) {ylabel.split('  [')[0]}", loc="left", pad=6, fontsize=10.0)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.915),
               ncol=4, fontsize=8.8, frameon=True)
    fig.suptitle("Chart 5 (6-Track Off-Design Safety Telemetry): Which Physical Limit Actually Binds First (4 → 17 m/s)?",
                 fontsize=12.6, fontweight="bold", y=0.97)
    caption = (
        "IMPLICATIONS: Tracking all 6 structural & dynamic limits in absolute units across 4–17 m/s reveals the true binding sequence: "
        "tether physical FoS drops steadily toward 1.5 (reaching 2.01 on Falcon N=1 at 17 m/s) LONG before torsional collapse (τ/τ_cap < 0.20) "
        "or ring buckling (FoS > 8). Active-winch backline tension stays cleanly taut (13–36 kN, zero slack) across the entire band. "
        "Data: stage6_equal_share_wind_sweep.csv (4–15 m/s) + stage6_tipcap_audit_restamp.csv (17 m/s)."
    )
    fig.text(0.06, 0.015, caption, fontsize=8.0, color="#444444",
             ha="left", va="bottom", style="italic", wrap=True)
    save_fig(fig, "forum_adv05_safety_telemetry_envelope")


# =============================================================================
# ADV 6: 3D Parametric Operating Surface P_net(V, omega) + 12-Wind ODE Ribbon
# =============================================================================
def build_adv06_3d_surface() -> None:
    ws_rows = load_csv(DATA_DIR / "stage6_equal_share_wind_sweep.csv")
    f_rows = sorted(
        [r for r in ws_rows if r["label"].startswith("s6_falcon_r1_v")],
        key=lambda r: float(r["v_wind_ms"]),
    )

    # Exact Falcon N=1 geometry from CSV (zero hardcoding!)
    r0 = f_rows[0]
    A_sw = float(r0["A_swept_m2"])
    R_tip = float(r0["R_tip_max_m"])
    cos_b265 = math.cos(math.radians(float(r0["bank_deg"]))) ** 2.65
    cos_e265 = float(np.mean([float(r["cos_elev_265"]) for r in f_rows]))
    proj = cos_b265 * cos_e265

    # Exact 12-wind ODE trajectory
    v_ode = np.array([float(r["v_wind_ms"]) for r in f_rows])
    w_ode = np.array([float(r["omega_hub_rads"]) for r in f_rows])
    p_ode = np.array([float(r["P_ode_mech_kW"]) for r in f_rows])

    # Calibrate cubic rope-drag coefficient directly against the 10 m/s ODE point
    i10 = int(np.argmin(np.abs(v_ode - 10.0)))
    lam10 = w_ode[i10] * R_tip / v_ode[i10]
    p_aero10 = (0.5 * 1.225 * A_sw * (v_ode[i10] ** 3) * proj * float(cp_ode_4(np.array([lam10]))[0])) / 1000.0
    c_drag = max(0.0, (p_aero10 - p_ode[i10]) / (w_ode[i10] ** 3))

    V_arr = np.linspace(4.0, 15.0, 60)
    W_arr = np.linspace(0.6, 5.6, 70)
    VV, WW = np.meshgrid(V_arr, W_arr)
    LAM = WW * R_tip / VV
    P_aero = (0.5 * 1.225 * A_sw * (VV ** 3) * proj * cp_ode_4(LAM)) / 1000.0
    P_net = np.clip(P_aero - c_drag * (WW ** 3), 0.0, 250.0)

    fig = plt.figure(figsize=(13.6, 6.8))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.12)
    plt.subplots_adjust(left=0.03, right=0.96, top=0.88, bottom=0.17)

    # Panel (a): 3D Surface + actual 12-wind ODE trajectory spine
    ax3 = fig.add_subplot(gs[0, 0], projection="3d")
    surf = ax3.plot_surface(VV, WW, P_net, cmap="viridis", alpha=0.76,
                            edgecolor="none", antialiased=True, rstride=2, cstride=2)

    # 72 m/s acoustic tip-speed boundary curve on the surface (omega_72 = 72 / R_tip = 5.076 rad/s)
    w_cap72 = 72.0 / R_tip
    lam_cap = w_cap72 * R_tip / V_arr
    p_cap = np.clip((0.5 * 1.225 * A_sw * (V_arr ** 3) * proj * cp_ode_4(lam_cap)) / 1000.0 - c_drag * (w_cap72 ** 3), 0.0, 250.0)
    ax3.plot(V_arr, np.full_like(V_arr, w_cap72), p_cap + 2.5,
             color=C_RED, lw=2.2, ls="--", label="72 m/s acoustic tip-speed fence ($\\omega = 5.08$ rad/s)")

    # Actual 12-wind frozen-hardware ODE trajectory ribbon climbing the ridge!
    ax3.plot(v_ode, w_ode, p_ode + 3.0, color="#fef08a", lw=4.5, zorder=9)
    ax3.plot(v_ode, w_ode, p_ode + 3.0, color=C_ORANGE, lw=2.6, marker="o", ms=5.0,
             mec="white", mew=0.6, label="Verified 12-wind ODE trajectory (frozen $k_{\\mathrm{mppt}}$)", zorder=10)
    # Shadow projection onto the floor (z = 0)
    ax3.plot(v_ode, w_ode, np.zeros_like(p_ode), color=C_ORANGE, lw=1.6, ls=":", alpha=0.85)

    ax3.view_init(elev=25, azim=-128)
    ax3.set_xlabel("Wind speed $V$ [m/s]", labelpad=8)
    ax3.set_ylabel("Shaft speed $\\omega$ [rad/s]", labelpad=8)
    ax3.set_zlabel("Net shaft power $P_{\\mathrm{net}}$ [kW]", labelpad=8)
    ax3.set_xlim(4, 15)
    ax3.set_ylim(0.6, 5.6)
    ax3.set_zlim(0, 240)
    ax3.set_title("(a) 3D Operating Surface $P_{\\mathrm{net}}(V, \\omega)$ & ODE Trajectory", loc="left", pad=6)
    ax3.legend(loc="upper left", fontsize=7.8)

    # Panel (b): Top-down (V, omega) Contour Projection showing constant-TSR ridge tracking!
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    cf2 = ax2.contourf(VV, WW, P_net, levels=np.linspace(0, 230, 24), cmap="viridis", alpha=0.80, zorder=1)
    cs2 = ax2.contour(VV, WW, P_net, levels=[10, 25, 50, 100, 150, 200], colors="white", linewidths=0.9, zorder=2)
    ax2.clabel(cs2, fmt="%d kW", fontsize=7.8, inline=True)

    # Peak-power ridge omega*(V) vs actual frozen-k ODE spine
    w_ridge = [W_arr[int(np.argmax(P_net[:, j]))] for j in range(len(V_arr))]
    ax2.plot(V_arr, w_ridge, color="white", lw=1.8, ls=":", zorder=3, label="Peak-power ridge $\\omega^*(V)$")
    ax2.axhline(w_cap72, color=C_RED, lw=2.0, ls="--", zorder=3, label="72 m/s tip-speed fence (5.08 rad/s)")
    ax2.plot(v_ode, w_ode, color=C_ORANGE, lw=2.6, marker="o", ms=5.5, mec="white", mew=0.7,
             zorder=4, label="ODE trajectory ($k_{\\mathrm{margin}} = 0.75$)")

    ax2.annotate("Self-stabilising high-$\\omega$ side\nof ridge ($\\lambda \\approx 4.60$ constant;\n$v_{\\mathrm{tip}} = 69.1$ m/s @ 15 m/s)",
                 xy=(12.0, float(w_ode[np.argmin(np.abs(v_ode - 12.0))])),
                 xytext=(5.2, 4.15), fontsize=7.9, fontweight="bold", color="#7c2d12",
                 bbox=dict(boxstyle="round,pad=0.24", facecolor="white", edgecolor=C_ORANGE, alpha=0.95),
                 arrowprops=dict(arrowstyle="-|>", color=C_ORANGE, lw=1.1), zorder=5)

    ax2.set_xlabel("Wind speed $V$ [m/s]")
    ax2.set_ylabel("Shaft angular speed $\\omega$ [rad/s]")
    ax2.set_xlim(4.0, 15.0)
    ax2.set_ylim(0.6, 5.6)
    ax2.set_title("(b) Top-Down $(V, \\omega)$ Projection & Ridge Tracking", loc="left", pad=8)
    ax2.legend(loc="lower right", fontsize=7.6)

    fig.suptitle("Chart 6 (3D Operating Mountain + Projection): How Frozen-$k_{\\mathrm{mppt}}$ Rides the Self-Stabilising Ridge (Falcon $N=1$)",
                 fontsize=12.4, fontweight="bold", y=0.96)
    caption = (
        "IMPLICATIONS: With a single fixed quadratic generator gain k_mppt = 1,825 N·m/(rad/s)², the kite turbine climbs straight up the "
        "high-RPM, low-torque side of the P_net(V, ω) mountain from 4 to 15 m/s (λ locked at 4.57–4.60), staying clear of both the stall "
        "drop-off (left of dotted ridge) and the 72 m/s acoustic tip-speed fence (red dashed). Data: KTD 8bedc955 BEM + stage6_equal_share_wind_sweep.csv."
    )
    fig.text(0.04, 0.018, caption, fontsize=7.9, color="#444444",
             ha="left", va="bottom", style="italic", wrap=True)
    save_fig(fig, "forum_adv06_3d_operating_surface")


if __name__ == "__main__":
    build_adv01_contour()
    build_adv02_quiver()
    build_adv03_parallel_coords()
    build_adv04_sankey()
    build_adv05_safety_telemetry()
    build_adv06_3d_surface()
    print("All 6 advanced forum charts built successfully.")
