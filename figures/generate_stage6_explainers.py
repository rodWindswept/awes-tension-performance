#!/usr/bin/env python3
"""
Generate the 4 remaining Stage 6 explainer & system figures (Fig 1, Fig 3,
Fig 5, Fig 8) in crisp 300 dpi PNG + vector PDF, grounded verbatim in committed
KTD 8bedc955 source formulas and study CSV/JSON datasets.

Includes automated Matplotlib text/legend bounding-box overlap detection.

Run:
    /home/rod/.hermes/hermes-agent/venv/bin/python3 figures/generate_stage6_explainers.py
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Arc, FancyBboxPatch
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
LIT_DIR = REPO_ROOT / "literature"
OUT_DIR = REPO_ROOT / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Unified Okabe-Ito publication aesthetic (matches fig02, fig04, fig06, fig07)
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.0,
    "axes.titlesize": 11.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.2,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "xtick.labelsize": 9.3,
    "ytick.labelsize": 9.3,
    "legend.fontsize": 8.3,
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

C_FALCON = "#0072B2"
C_FALCON_LT = "#56B4E9"
C_PN14 = "#D55E00"
C_PN14_LT = "#E69F00"
C_YOYO = "#334155"
C_GREEN = "#009E73"
C_PURPLE = "#CC79A7"
C_RED = "#b91c1c"
C_BG_TINT = "#f8fafc"


def load_csv(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check_text_overlaps(fig: plt.Figure, stem: str) -> int:
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = []
    for ax in fig.axes:
        for t in (ax.title, ax._left_title, ax._right_title):
            if t.get_visible() and t.get_text().strip():
                boxes.append((f"title:{t.get_text()[:26]}", t.get_window_extent(renderer)))
        for lbl in (ax.xaxis.label, ax.yaxis.label):
            if lbl.get_visible() and lbl.get_text().strip():
                boxes.append((f"axis:{lbl.get_text()[:26]}", lbl.get_window_extent(renderer)))
        for txt in ax.texts:
            if txt.get_visible() and txt.get_text().strip():
                boxes.append((f"text:{txt.get_text().splitlines()[0][:26]}", txt.get_window_extent(renderer)))
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            boxes.append(("legend", leg.get_window_extent(renderer)))
    for txt in fig.texts:
        if txt.get_visible() and txt.get_text().strip():
            boxes.append((f"figtext:{txt.get_text().splitlines()[0][:26]}", txt.get_window_extent(renderer)))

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


def style_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle="--", alpha=0.65)
    ax.set_axisbelow(True)


# =============================================================================
# Exact KTD 8bedc955 BEM Tables (verbatim from src/aerodynamics.jl & src/bem.jl)
# =============================================================================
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
RATIO_CP = {
    3: np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]),
    4: np.array([1.333313, 1.310608, 1.216376, 1.068703, 0.933973, 0.821704, 0.625450, -0.240667]),
    6: np.array([2.000000, 1.885430, 1.418857, 0.986793, 0.705397, 0.420517, -0.386737, -3.864090]),
}


def cp_ode_exact(n_lines: int, lam: np.ndarray) -> np.ndarray:
    base = np.interp(lam, BEM_TSR, BEM_CP, left=0.0, right=BEM_CP[-1])
    ratio = np.interp(lam, RATIO_TSR, RATIO_CP[n_lines],
                      left=RATIO_CP[n_lines][0], right=RATIO_CP[n_lines][-1])
    return np.where(base <= 0.0, base, base * ratio)


# =============================================================================
# FIGURE 1: System Topology & Load-Path Comparison (Mode A vs Mode B)
# =============================================================================
def build_fig01() -> None:
    fig = plt.figure(figsize=(14.4, 7.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[3.6, 1.15], width_ratios=[1.0, 1.0],
                          wspace=0.14, hspace=0.12, top=0.88, bottom=0.07)
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_tbl = fig.add_subplot(gs[1, :])

    # -------------------------------------------------------------------------
    # Panel (a): Yo-Yo Class Device (Single-Line Pumping)
    # -------------------------------------------------------------------------
    ax_a.set_xlim(-0.5, 11.5)
    ax_a.set_ylim(-1.6, 8.2)
    ax_a.set_aspect("equal", adjustable="box")
    ax_a.axis("off")
    ax_a.set_title("(a) Yo-Yo Class Device — Pulsed Single-Line Pumping", loc="left", pad=8)

    # Ground line
    ax_a.plot([-0.2, 11.2], [0.0, 0.0], color="#475569", lw=2.0)
    for xh in np.linspace(0.0, 11.0, 26):
        ax_a.plot([xh, xh - 0.22], [0.0, -0.22], color="#94a3b8", lw=0.8)

    # Wind arrow
    ax_a.annotate("", xy=(2.2, 7.25), xytext=(0.2, 7.25),
                  arrowprops=dict(arrowstyle="-|>", color="#0284c7", lw=2.2))
    ax_a.text(1.2, 7.50, "Wind $V$", ha="center", va="bottom",
              fontsize=9.8, fontweight="bold", color="#0369a1")

    # Ground winch drum
    p_drum = np.array([1.6, 0.55])
    ax_a.add_patch(patches.Rectangle((0.65, 0.0), 1.9, 1.1,
                                     facecolor="#e2e8f0", edgecolor="#1e293b", lw=1.4, zorder=3))
    ax_a.add_patch(patches.Circle(p_drum, 0.36, facecolor="#334155", edgecolor="white", lw=1.2, zorder=4))
    ax_a.text(1.6, -0.35, "Reversing Winch Drum\n+ Pulsed Storage Buffer",
              ha="center", va="top", fontsize=8.4, fontweight="bold", color="#1e293b")

    # Traction reel-out tether (beta ~ 28 deg)
    p_kite_out = np.array([9.4, 4.75])
    ax_a.plot([p_drum[0] + 0.2, p_kite_out[0]], [p_drum[1] + 0.15, p_kite_out[1]],
              color=C_PN14, lw=2.6, zorder=3)
    # Figure-8 crosswind trajectory around kite_out
    t = np.linspace(0, 2 * np.pi, 120)
    f8_x = p_kite_out[0] + 0.85 * np.sin(t)
    f8_y = p_kite_out[1] + 0.55 * np.sin(2 * t)
    ax_a.plot(f8_x, f8_y, color=C_PN14, lw=1.7, ls="-", alpha=0.85, zorder=4)
    ax_a.plot(p_kite_out[0], p_kite_out[1], marker="^", ms=10, color=C_PN14, mec="white", mew=0.8, zorder=6)

    # Retraction path (dashed higher elevation)
    p_kite_in = np.array([7.5, 6.25])
    ax_a.plot([p_drum[0] + 0.1, p_kite_in[0]], [p_drum[1] + 0.25, p_kite_in[1]],
              color="#64748b", lw=1.6, ls="--", zorder=2)
    ax_a.plot(p_kite_in[0], p_kite_in[1], marker="^", ms=8, color="#64748b", zorder=5)

    # Elevation arc
    ax_a.add_patch(Arc((1.8, 0.7), 2.8, 2.8, angle=0, theta1=0, theta2=28, color=C_PN14, lw=1.2))
    ax_a.plot([1.8, 4.4], [0.7, 0.7], color="#94a3b8", lw=0.9, ls=":")
    ax_a.text(3.45, 0.92, r"$\beta \approx 22\text{–}35^\circ$", fontsize=8.6, color=C_PN14, fontweight="bold")

    # Bidirectional reel arrow along traction line
    ax_a.annotate("", xy=(6.5, 3.25), xytext=(4.8, 2.35),
                  arrowprops=dict(arrowstyle="-|>", color=C_PN14, lw=2.0))
    ax_a.text(6.05, 2.15, "Traction reel-out\n$T_{\\mathrm{out}} = T_{\\mathrm{op}},\\; v_{\\mathrm{out}} > 0$",
              ha="left", va="top", fontsize=8.3, fontweight="bold", color=C_PN14,
              bbox=dict(boxstyle="round,pad=0.22", facecolor="#fff7ed", edgecolor=C_PN14, lw=0.8))

    ax_a.text(7.55, 6.85, "Retraction reel-in\n($T_{\\mathrm{in}} \\ll T_{\\mathrm{out}},\\; v_{\\mathrm{in}} < 0$)",
              ha="center", va="bottom", fontsize=8.2, color="#475569",
              bbox=dict(boxstyle="round,pad=0.20", facecolor="white", edgecolor="#cbd5e1", lw=0.8))

    ax_a.text(9.35, 3.60, "Single Kite\n(crosswind\nfigure-8)",
              ha="center", va="top", fontsize=8.3, fontweight="bold", color="#7c2d12")

    # Pulsed drivetrain pill at top-center-left
    ax_a.text(0.2, 5.45,
              "Pulsed Power Chain\n"
              "Drum $\\rightarrow$ Gearbox $\\rightarrow$ Gen\n"
              "$\\rightarrow$ Conv $\\rightarrow$ Buffer $\\rightarrow$ Grid\n"
              "$\\eta_{\\mathrm{dt}} \\approx 77.4\\%$ (rated)",
              ha="left", va="top", fontsize=8.1, color="#1e293b",
              bbox=dict(boxstyle="round,pad=0.30", facecolor=C_BG_TINT, edgecolor="#94a3b8", lw=0.9))

    # -------------------------------------------------------------------------
    # Panel (b): Kite Turbine (Stationary Circling Lifter + Coaxial TRPT Stack)
    # -------------------------------------------------------------------------
    ax_b.set_xlim(-0.5, 11.5)
    ax_b.set_ylim(-1.6, 8.2)
    ax_b.set_aspect("equal", adjustable="box")
    ax_b.axis("off")
    ax_b.set_title("(b) Kite Turbine — Continuous Shaft Torque (Coaxial TRPT)", loc="left", pad=8)

    # Ground line
    ax_b.plot([-0.2, 11.2], [0.0, 0.0], color="#475569", lw=2.0)
    for xh in np.linspace(0.0, 11.0, 26):
        ax_b.plot([xh, xh - 0.22], [0.0, -0.22], color="#94a3b8", lw=0.8)

    # Wind arrow
    ax_b.annotate("", xy=(2.2, 7.25), xytext=(0.2, 7.25),
                  arrowprops=dict(arrowstyle="-|>", color="#0284c7", lw=2.2))
    ax_b.text(1.2, 7.50, "Wind $V$", ha="center", va="bottom",
              fontsize=9.8, fontweight="bold", color="#0369a1")

    p_pto = np.array([1.4, 0.35])
    p_sky = np.array([5.8, 2.90])
    p_back = np.array([8.8, 0.0])
    p_kite = np.array([8.6, 7.15])

    # Ground station PTO + backline anchor
    ax_b.add_patch(patches.Rectangle((0.65, 0.0), 1.5, 0.85,
                                     facecolor="#dbeafe", edgecolor=C_FALCON, lw=1.4, zorder=3))
    ax_b.text(1.4, -0.35, "Continuous PTO\n(No Reeling / No Buffer)",
              ha="center", va="top", fontsize=8.4, fontweight="bold", color=C_FALCON)
    ax_b.plot(p_back[0], 0.08, marker="^", ms=9.5, color="#475569", zorder=5)
    ax_b.text(p_back[0], -0.35, "Backline Anchor\n(Active Winch)",
              ha="center", va="top", fontsize=8.3, color="#475569")

    # Coaxial TRPT tensile shaft (4-line helical cage + spacer rings + N rotors)
    sv = p_sky - p_pto
    su = sv / np.linalg.norm(sv)
    sn = np.array([-su[1], su[0]])
    # Draw helical outer envelope lines tapering from r_bot to r_hub
    for sign in (-1.0, 1.0):
        pts_x = [p_pto[0] + sign * 0.22 * sn[0],
                 p_pto[0] + 0.55 * sv[0] + sign * 0.42 * sn[0],
                 p_sky[0] + sign * 0.42 * sn[0]]
        pts_y = [p_pto[1] + sign * 0.22 * sn[1],
                 p_pto[1] + 0.55 * sv[1] + sign * 0.42 * sn[1],
                 p_sky[1] + sign * 0.42 * sn[1]]
        ax_b.plot(pts_x, pts_y, color="#0f172a", lw=1.6, zorder=3)
    # Spacer rings & stacked rotors (3 active rotors shown)
    for frac, rad, is_rot in [(0.25, 0.30, False), (0.45, 0.38, False),
                              (0.62, 0.82, True), (0.76, 0.82, True), (0.90, 0.82, True)]:
        c = p_pto + frac * sv
        p1, p2 = c - rad * sn, c + rad * sn
        ax_b.plot([p1[0], p2[0]], [p1[1], p2[1]],
                  color=C_FALCON if is_rot else "#64748b",
                  lw=3.2 if is_rot else 1.6, solid_capstyle="round", zorder=4)

    # Backline + shared tensioned lifting line to circling kite
    ax_b.plot([p_sky[0], p_back[0]], [p_sky[1], p_back[1]],
              color="#64748b", lw=1.7, ls="--", zorder=2)
    ax_b.plot([p_sky[0], p_kite[0]], [p_sky[1], p_kite[1]],
              color=C_PN14, lw=2.6, zorder=3)

    # Circling loop ellipse at kite end (fixed tether length v_out = 0)
    ell = patches.Ellipse(p_kite, width=1.8, height=0.52, angle=-32,
                          facecolor="none", edgecolor=C_PN14, lw=1.9, zorder=4)
    ax_b.add_patch(ell)
    ax_b.plot(p_kite[0], p_kite[1], marker="^", ms=10, color=C_PN14, mec="white", mew=0.8, zorder=6)

    # Sky anchor swivel bearing
    ax_b.plot(p_sky[0], p_sky[1], marker="o", ms=8.5, mfc="white", mec="#0f172a", mew=2.0, zorder=7)
    ax_b.annotate("Sky Anchor\n(lift bearing)",
                  xy=(p_sky[0] + 0.15, p_sky[1] - 0.08), xytext=(7.25, 3.05),
                  ha="left", va="center", fontsize=8.3, fontweight="bold", color="#0f172a",
                  bbox=dict(boxstyle="round,pad=0.20", facecolor="white", edgecolor="#cbd5e1", lw=0.8),
                  arrowprops=dict(arrowstyle="-|>", color="#0f172a", lw=1.1))

    # Labels
    ax_b.text(8.75, 5.55, "Shared Lifting Line\n$T_{\\mathrm{lift}} = T_{\\mathrm{op}},\\; v_{\\mathrm{out}} = 0$\n($\\theta_{\\mathrm{lift}} = 57.5\\text{–}62.5^\\circ$)",
              ha="left", va="top", fontsize=8.2, fontweight="bold", color=C_PN14,
              bbox=dict(boxstyle="round,pad=0.22", facecolor="#fff7ed", edgecolor=C_PN14, lw=0.8))
    ax_b.text(9.6, 7.35, "Same Kite\n(fixed-tether\ncircling)",
              ha="left", va="center", fontsize=8.2, fontweight="bold", color="#7c2d12")
    ax_b.annotate("Stacked Coaxial\nRotors ($N = 1\\text{–}4$)",
                  xy=(4.35, 2.75), xytext=(2.85, 3.65),
                  ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=C_FALCON,
                  arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))

    # Continuous power chain pill
    ax_b.text(0.2, 5.95,
              "Continuous Power Chain\n"
              "TRPT Shaft ($\\omega, \\tau$) $\\rightarrow$ Gearbox\n"
              "$\\rightarrow$ Gen $\\rightarrow$ Converter $\\rightarrow$ Grid\n"
              "$\\eta_{\\mathrm{dt}} \\approx 85.7\\%$ (single pass)",
              ha="left", va="top", fontsize=8.1, color="#065f46",
              bbox=dict(boxstyle="round,pad=0.30", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=0.9))

    # -------------------------------------------------------------------------
    # Bottom comparison strip (4 crisp structural contrasts)
    # -------------------------------------------------------------------------
    ax_tbl.set_xlim(0, 100)
    ax_tbl.set_ylim(0, 10)
    ax_tbl.axis("off")

    cols = [
        ("Matched Basis", "Identical kite & operating\nlifting-line tension $T_{\\mathrm{op}}$\n(34.3 kN Falcon / 60 kN PN-14)", "#f1f5f9", "#64748b"),
        ("Power Delivery", "Yo-yo: pulsed reel-out/in\n(duty cycle 50–75%)\nKite turbine: 100% continuous", "#eff6ff", C_FALCON),
        ("Drivetrain & Tether", "Yo-yo: 77.4% $\\eta_{\\mathrm{dt}}$, CBOS wear\nKite turbine: 85.7% $\\eta_{\\mathrm{dt}}$,\nzero reeling on lifting line", "#ecfdf5", C_GREEN),
        ("Key Trade-Off", "Yo-yo: low aloft mass\nKite turbine: high aloft mass\n($\\approx 0.9\\text{–}1.8$ t) & sky anchor", "#fff7ed", C_PN14),
    ]
    for idx, (hdr, body, bg, ec) in enumerate(cols):
        x0 = 1.0 + idx * 24.8
        box = FancyBboxPatch((x0, 0.8), 23.4, 8.4, boxstyle="round,pad=0.3,rounding_size=0.8",
                             facecolor=bg, edgecolor=ec, lw=1.1)
        ax_tbl.add_patch(box)
        ax_tbl.text(x0 + 11.7, 7.6, hdr, ha="center", va="center",
                    fontsize=9.2, fontweight="bold", color="#0f172a")
        ax_tbl.text(x0 + 11.7, 3.9, body, ha="center", va="center",
                    fontsize=8.1, color="#334155")

    fig.suptitle("Matched-Tension Architecture Comparison: Yo-Yo Class Device vs Coaxial TRPT Kite Turbine",
                 fontsize=13.0, fontweight="bold", y=0.96)
    save_fig(fig, "fig01_topology_loadpath")


# =============================================================================
# FIGURE 3: Kite Turbine Operating Regimes & Drag-Aware Auto-Tuned MPPT
# =============================================================================
def build_fig03() -> None:
    fig, (ax_cp, ax_reg) = plt.subplots(1, 2, figsize=(14.2, 6.2),
                                        gridspec_kw={"wspace": 0.25, "top": 0.78, "bottom": 0.15})
    style_axes(ax_cp)
    style_axes(ax_reg)

    # -------------------------------------------------------------------------
    # Panel (a): Exact KTD 8bedc955 Blade-Count Cp(lambda) Surface
    # -------------------------------------------------------------------------
    lam = np.linspace(0.5, 7.8, 300)
    cp3 = cp_ode_exact(3, lam)
    cp4 = cp_ode_exact(4, lam)
    cp6 = cp_ode_exact(6, lam)

    ax_cp.axhline(0.0, color="#334155", lw=1.0, ls="-")
    ax_cp.plot(lam, cp4, color=C_FALCON, lw=2.6, label="$n = 4$ blades (Stage 6 Option 3A)")
    ax_cp.plot(lam, cp3, color=C_YOYO, lw=2.0, ls="--", label="$n = 3$ blades (AeroDyn anchor)")
    ax_cp.plot(lam, cp6, color=C_PN14, lw=2.0, ls="-.", label="$n = 6$ blades (retired ladder)")

    i4 = int(np.argmax(cp4))
    i3 = int(np.argmax(cp3))
    ax_cp.plot(lam[i4], cp4[i4], marker="*", ms=12, color=C_FALCON, mec="white", mew=0.8, zorder=6)
    ax_cp.plot(lam[i3], cp3[i3], marker="o", ms=7, color=C_YOYO, mec="white", mew=0.8, zorder=6)

    cp_op = float(cp_ode_exact(4, np.array([4.60]))[0])
    ax_cp.plot(4.60, cp_op, marker="D", ms=7.5, color=C_GREEN, mec="white", mew=0.9, zorder=7)

    # Legacy 3-blade target vertical marker at lambda = 5.4
    ax_cp.axvline(5.4, color="#94a3b8", ls=":", lw=1.2)
    ax_cp.text(5.48, 0.425, "Legacy $\\lambda_{\\mathrm{target}} = 5.4$",
               fontsize=7.8, color="#475569", va="top")

    ax_cp.annotate(f"4-blade peak\n$C_p = {cp4[i4]:.3f}$ at $\\lambda = {lam[i4]:.2f}$",
                   xy=(lam[i4], cp4[i4]), xytext=(0.85, 0.365),
                   fontsize=8.1, fontweight="bold", color=C_FALCON,
                   bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_FALCON, lw=0.9),
                   arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))
    ax_cp.annotate("Stage 6 ODE point\n($\\lambda = 4.60, k_{\\mathrm{m}} = 0.75$)",
                   xy=(4.60, cp_op), xytext=(5.55, 0.315),
                   fontsize=8.0, fontweight="bold", color="#047857",
                   bbox=dict(boxstyle="round,pad=0.22", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=0.9),
                   arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=1.1))
    ax_cp.annotate("Over-solidity brake\n($n=6$ goes negative)",
                   xy=(7.15, float(cp_ode_exact(6, np.array([7.15]))[0])),
                   xytext=(4.35, -0.072),
                   fontsize=8.0, color=C_PN14,
                   bbox=dict(boxstyle="round,pad=0.20", facecolor="#fff7ed", edgecolor=C_PN14, lw=0.8),
                   arrowprops=dict(arrowstyle="-|>", color=C_PN14, lw=1.1))

    ax_cp.set_title("(a) Measured Fixed-Chord Blade-Count $C_p(\\lambda)$ Surface", loc="left", pad=42)
    ax_cp.set_xlabel("Tip speed ratio $\\lambda = \\omega R_{\\mathrm{tip}} / V$")
    ax_cp.set_ylabel("Rotor power coefficient $C_p$")
    ax_cp.set_xlim(0.5, 7.8)
    ax_cp.set_ylim(-0.11, 0.44)
    ax_cp.legend(loc="lower left", bbox_to_anchor=(0.0, 1.03), ncol=2, fontsize=7.6,
                 columnspacing=0.9, borderaxespad=0.0)

    # -------------------------------------------------------------------------
    # Panel (b): Five Operating Regimes & Drag-Aware Auto-Tuned MPPT (Falcon N=1)
    # -------------------------------------------------------------------------
    rho = 1.225
    V = 10.0
    A_sw = 487.79
    R_tip = 14.1848
    proj = (math.cos(math.radians(8.0)) ** 2.65) * (math.cos(math.radians(27.89)) ** 2.65)
    P_wind = 0.5 * rho * A_sw * (V ** 3) * proj / 1000.0

    om = np.linspace(0.35, 5.2, 300)
    lam_om = om * R_tip / V
    P_aero = P_wind * cp_ode_exact(4, lam_om)
    c_drag = 0.195
    P_net = P_aero - c_drag * (om ** 3)

    i_pk = int(np.argmax(P_net))
    om_pk = om[i_pk]
    P_pk = P_net[i_pk]

    ax_reg.axvspan(0.35, 1.35, color="#f1f5f9", alpha=0.80, zorder=0)
    ax_reg.axvspan(1.35, om_pk, color="#fef2f2", alpha=0.65, zorder=0)
    ax_reg.axvspan(om_pk, 4.15, color="#ecfdf5", alpha=0.65, zorder=0)
    ax_reg.axvspan(4.15, 5.20, color="#fff7ed", alpha=0.65, zorder=0)

    k_auto = 1.8248
    k_over = 2.95
    P_gen_auto = k_auto * (om ** 3)
    P_gen_over = k_over * (om ** 3)

    ax_reg.plot(om, P_aero, color="#94a3b8", lw=1.6, ls=":", label="Gross $P_{\\mathrm{aero}}(\\omega)$")
    ax_reg.plot(om, P_net, color=C_FALCON, lw=2.6, label="Net $P_{\\mathrm{aero}} - P_{\\mathrm{drag,ODE}}$")
    ax_reg.plot(om[P_gen_auto <= 82], P_gen_auto[P_gen_auto <= 82],
                color=C_GREEN, lw=2.1, ls="--", label="Auto-tuned $k_{\\mathrm{auto}}\\omega^3$ ($k_m=0.75$)")
    ax_reg.plot(om[P_gen_over <= 82], P_gen_over[P_gen_over <= 82],
                color=C_RED, lw=1.6, ls="-.", label="Over-braked load (stall risk)")

    ax_reg.plot(om_pk, P_pk, marker="o", ms=7, color=C_FALCON, mec="white", mew=0.9, zorder=6)
    ax_reg.plot(3.245, 61.94, marker="*", ms=13, color=C_GREEN, mec="white", mew=0.8, zorder=7)

    # Numbered regime headers cleanly above all curves (y = 97, curves capped <= 82)
    regimes = [
        (0.85, "1. Cut-in\nspin-up", "#475569"),
        (2.12, "4. High-torque\nstall / cliff", C_RED),
        (3.52, "2. Design regime\n(high $\\omega$, low $\\tau$)", "#047857"),
        (4.68, "5. Pitch\ndepower", C_PN14),
    ]
    for rx, rtxt, rcol in regimes:
        ax_reg.text(rx, 97.5, rtxt, ha="center", va="top", fontsize=7.6,
                    fontweight="bold", color=rcol)

    ax_reg.annotate("3. Net crest $\\omega^*$",
                    xy=(om_pk, P_pk), xytext=(0.48, 60.0),
                    fontsize=8.0, fontweight="bold", color=C_FALCON,
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor=C_FALCON, lw=0.8),
                    arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.0))
    ax_reg.annotate("Settled ODE point\n3.25 rad/s, 61.9 kW\n(self-stabilising)",
                    xy=(3.245, 61.94), xytext=(3.82, 57.0),
                    fontsize=7.9, fontweight="bold", color="#047857",
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_GREEN, lw=0.9),
                    arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=1.1))

    ax_reg.set_title("(b) Five Operating Regimes & Auto-Tuned MPPT (Falcon $N=1$)", loc="left", pad=42)
    ax_reg.set_xlabel("Shaft angular speed $\\omega$ [rad/s] at $V = 10$ m/s")
    ax_reg.set_ylabel("Mechanical shaft power [kW]")
    ax_reg.set_xlim(0.35, 5.20)
    ax_reg.set_ylim(0, 100)
    ax_reg.legend(loc="lower left", bbox_to_anchor=(0.0, 1.03), ncol=2, fontsize=7.4,
                  columnspacing=0.9, borderaxespad=0.0)

    fig.suptitle("Kite Turbine Operating Regimes & Drag-Aware Auto-Tuned MPPT (KTD 8bedc955)",
                 fontsize=13.0, fontweight="bold", y=0.97)
    fig.text(0.5, 0.03,
             "Exact AeroDyn v5.0.0 + measured blade-count ratio surface (KTD src/bem.jl) and Falcon N = 1 power balance at V = 10 m/s.\n"
             "Parking k_auto at 75% of peak-net load keeps shaft speed on the high-RPM, self-stabilising branch (zero stall creep, zero lower-bay slack).",
             ha="center", fontsize=8.1, color="#475569")
    save_fig(fig, "fig03_operating_regimes_mppt")


# =============================================================================
# FIGURE 5: Full 100 N - 200 kN Tension Ladder & Published Hardware Benchmarks
# =============================================================================
def build_fig05() -> None:
    env_rows = load_csv(DATA_DIR / "stage2_yoyo_tension_envelope.csv")
    s3_rows = load_csv(DATA_DIR / "stage3_ktd_ode_designs.csv")
    s6_ws = load_csv(DATA_DIR / "stage6_equal_share_wind_sweep.csv")
    with (LIT_DIR / "hardware_benchmarks.json").open(encoding="utf-8") as fh:
        hw = json.load(fh)["systems"]

    def get_env(lclass: str, wind: float):
        pts = []
        for r in env_rows:
            if r["lifter_class"] == lclass and abs(float(r["wind_ms"]) - wind) < 1e-6:
                t = float(r["t_op_target_N"])
                pe = float(r["p_elec_avg_W"]) / 1000.0
                psi = float(r["psi_t_target_elec_W_per_N"])
                pts.append((t, pe, psi))
        pts.sort()
        return (np.array([p[0] for p in pts]),
                np.array([p[1] for p in pts]),
                np.array([p[2] for p in pts]))

    fig, (ax_p, ax_psi) = plt.subplots(1, 2, figsize=(14.2, 6.0),
                                       gridspec_kw={"wspace": 0.24, "top": 0.86, "bottom": 0.16})
    style_axes(ax_p)
    style_axes(ax_psi)

    # Yo-yo continuous curves at V = 10 m/s across 100 N - 200 kN
    t1, p1, psi1 = get_env("I", 10.0)
    t2, p2, psi2 = get_env("II", 10.0)
    t3, p3, psi3 = get_env("III", 10.0)

    for ax, y1, y2, y3 in [(ax_p, p1, p2, p3), (ax_psi, psi1, psi2, psi3)]:
        ax.plot(t1, y1, color=C_YOYO, lw=2.2, ls="-", label="Yo-yo Class I (soft wing, 10 m/s)")
        ax.plot(t2, y2, color="#64748b", lw=1.9, ls="--", label="Yo-yo Class II (rigid wing, 10 m/s)")
        ax.plot(t3, y3, color=C_PURPLE, lw=1.8, ls=":", label="Yo-yo Class III (dual/rotary, 10 m/s)")

    # Stage 3 ODE-verified lower-tension ladder (4-line / 3-line @ 11 m/s)
    s3_keep = {"anchor_5kw_flat11", "ladder_1.5kN_v11", "ladder_4kN_v11", "ladder_10kN_v11"}
    s3_t, s3_p, s3_psi = [], [], []
    for r in s3_rows:
        if r["label"] in s3_keep:
            s3_t.append(float(r["T_lift_N"]))
            s3_p.append(float(r["P_ode_elec_kW"]))
            s3_psi.append(float(r["psi_T_ode_elec"]))
    ax_p.plot(s3_t, s3_p, marker="o", ms=7.0, ls="-", lw=1.6, color=C_FALCON_LT,
              mec=C_FALCON, mew=1.0, label="Kite turbine ODE ladder (Stage 3, 11 m/s)", zorder=5)
    ax_psi.plot(s3_t, s3_psi, marker="o", ms=7.0, ls="-", lw=1.6, color=C_FALCON_LT,
                mec=C_FALCON, mew=1.0, label="Kite turbine ODE ladder (Stage 3, 11 m/s)", zorder=5)

    # Stage 6 locked Option 3A stars (N=1 at design wind 10/12 m/s and high wind 15 m/s)
    def get_s6(label: str):
        for r in s6_ws:
            if r["label"] == label:
                return float(r["T_lift_N"]), float(r["P_ode_elec_kW"]), float(r["psi_T_ode_elec"])
        raise KeyError(label)

    f10 = get_s6("s6_falcon_r1_v10")
    f15 = get_s6("s6_falcon_r1_v15")
    p12 = get_s6("s6_pn14_r1_v12")
    p15 = get_s6("s6_pn14_r1_v15")

    for ax, yi in [(ax_p, 1), (ax_psi, 2)]:
        ax.plot([f10[0], p12[0]], [f10[yi], p12[yi]], marker="*", ms=14, ls="none",
                color=C_FALCON, mec="white", mew=0.8,
                label="Kite turbine Option 3A (design wind 10/12 m/s)", zorder=8)
        ax.plot([f15[0], p15[0]], [f15[yi], p15[yi]], marker="*", ms=14, ls="none",
                color=C_GREEN, mec="white", mew=0.8,
                label="Kite turbine Option 3A (high wind 15 m/s)", zorder=8)

    # Published yo-yo hardware points (rated electrical)
    pub_pts = [
        ("TU Delft V3\n(7 m/s)", 3139.0, 5.7 * 0.774, "o"),
        ("SkySails 55 kW", 20000.0, 55.0, "s"),
        ("Falcon 100 kW", 34335.0, 100.0, "s"),
        ("AP-3 150 kW", 42000.0, 150.0, "D"),
        ("PN-14 200 kW", 60000.0, 200.0, "s"),
    ]
    ax_p.scatter([p[1] for p in pub_pts], [p[2] for p in pub_pts],
                 s=48, marker="^", facecolor="#fff7ed", edgecolor=C_PN14, lw=1.4,
                 label="Published yo-yo rated benchmarks", zorder=7)
    ax_psi.scatter([p[1] for p in pub_pts], [1000.0 * p[2] / p[1] for p in pub_pts],
                   s=48, marker="^", facecolor="#fff7ed", edgecolor=C_PN14, lw=1.4,
                   label="Published yo-yo rated benchmarks", zorder=7)

    # Clean, sparse callouts on Panel (a) — 100% open sky (zero curve occlusion)
    ax_p.annotate("5 kW KTD anchor\n(324 N, 3.7 kW$_e$)",
                  xy=(s3_t[0], s3_p[0]), xytext=(110, 85.0),
                  fontsize=7.9, color=C_FALCON,
                  bbox=dict(boxstyle="round,pad=0.20", facecolor="white", edgecolor=C_FALCON, lw=0.8),
                  arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.0))
    ax_p.annotate("Falcon / PN-14\nOption 3A (15 m/s)",
                  xy=(f15[0], f15[1]), xytext=(480, 950.0),
                  fontsize=8.0, fontweight="bold", color="#047857",
                  bbox=dict(boxstyle="round,pad=0.22", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=0.9),
                  arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=1.1))
    ax_p.annotate("PN-14 200 kW\n(rated yo-yo)",
                  xy=(60000.0, 200.0), xytext=(82000.0, 1300.0),
                  ha="center", fontsize=7.8, color=C_PN14,
                  bbox=dict(boxstyle="round,pad=0.20", facecolor="#fff7ed", edgecolor=C_PN14, lw=0.8),
                  arrowprops=dict(arrowstyle="-|>", color=C_PN14, lw=1.0))

    ax_p.set_xscale("log")
    ax_p.set_yscale("log")
    ax_p.set_xlim(80, 260000)
    ax_p.set_ylim(0.15, 3600)
    ax_p.set_title("(a) Electrical Power vs Operating Tension (Log–Log)", loc="left", pad=10)
    ax_p.set_xlabel("Operating lifting-line tension $T_{\\mathrm{op}}$ [N]")
    ax_p.set_ylabel("Net electrical power $P_{\\mathrm{elec}}$ [kW]")
    ax_p.legend(loc="lower right", fontsize=7.3)

    # Panel (b) clean annotations (zero overlap with legend or curves)
    ax_psi.annotate("Small-scale TRPT advantage:\n$3.5\\text{–}11.3$ W/N ($3\\times\\text{–}8\\times$ yo-yo)",
                    xy=(s3_t[1], s3_psi[1]), xytext=(1700, 16.5),
                    fontsize=7.9, fontweight="bold", color=C_FALCON,
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_FALCON, lw=0.9),
                    arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))
    ax_psi.annotate("Falcon 15 m/s:\n5.28 W/N",
                    xy=(f15[0], f15[2]), xytext=(92000, 8.8),
                    ha="center", fontsize=8.0, fontweight="bold", color="#047857",
                    bbox=dict(boxstyle="round,pad=0.20", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=0.9),
                    arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=1.1))
    ax_psi.annotate("Design wind (10/12 m/s):\n1.55 / 1.82 W/N",
                    xy=(p12[0], p12[2]), xytext=(85000, 0.36),
                    ha="center", fontsize=7.9, fontweight="bold", color=C_FALCON,
                    bbox=dict(boxstyle="round,pad=0.20", facecolor="white", edgecolor=C_FALCON, lw=0.9),
                    arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))

    ax_psi.set_xscale("log")
    ax_psi.set_yscale("log")
    ax_psi.set_xlim(80, 260000)
    ax_psi.set_ylim(0.20, 32.0)
    ax_psi.set_title("(b) Tension-Normalised Specific Power $\\psi_T = P_{\\mathrm{elec}} / T_{\\mathrm{op}}$",
                     loc="left", pad=10)
    ax_psi.set_xlabel("Operating lifting-line tension $T_{\\mathrm{op}}$ [N]")
    ax_psi.set_ylabel("Electrical specific power $\\psi_T$ [W / N]")
    ax_psi.legend(loc="lower left", fontsize=7.3)

    fig.suptitle("Cross-Scale Tension Ladder (100 N to 200 kN): Where Kite Turbines vs Yo-Yo Systems Excel",
                 fontsize=13.0, fontweight="bold", y=0.97)
    fig.text(0.5, 0.03,
             "Continuous curves: Stage 2 yo-yo envelopes at 10 m/s (Classes I–III). Markers: published rated hardware benchmarks, "
             "Stage 3 KTD ODE ladder (11 m/s), and locked Stage 6 Option 3A (KTD 8bedc955, design 10/12 m/s & high wind 15 m/s).",
             ha="center", fontsize=8.1, color="#475569")
    save_fig(fig, "fig05_tension_ladder_benchmarks")


# =============================================================================
# FIGURE 8: Parked Future Design Extensions (3-Panel Engineering Explainer)
# =============================================================================
def build_fig08() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(14.6, 5.4),
                             gridspec_kw={"wspace": 0.16, "top": 0.84, "bottom": 0.12})
    for ax in axes:
        ax.axis("off")

    # -------------------------------------------------------------------------
    # Panel (a): 80:20 Outboard Blade Split on Compact Ring
    # -------------------------------------------------------------------------
    ax = axes[0]
    ax.set_xlim(-1.0, 11.0)
    ax.set_ylim(-1.2, 10.5)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title("(a) 80:20 Outboard Blade Split", loc="left", pad=8)

    # Top diagram: current 70:30 split
    y_top = 7.4
    ax.plot([0.5, 10.2], [y_top, y_top], color="#cbd5e1", lw=1.0, ls=":")
    ax.plot([0.5, 0.5], [y_top - 1.2, y_top + 1.2], color="#475569", lw=1.8)  # shaft axis
    # Ring at r = 5.4, blade from 3.9 to 8.9 (30% in = 1.5, 70% out = 3.5)
    ax.plot([3.9, 8.9], [y_top, y_top], color=C_FALCON, lw=5.5, solid_capstyle="round")
    ax.plot(5.4, y_top, marker="o", ms=9, mfc="white", mec="#0f172a", mew=2.0, zorder=5)
    ax.annotate("", xy=(5.4, y_top - 0.85), xytext=(0.5, y_top - 0.85),
                arrowprops=dict(arrowstyle="<->", color="#475569", lw=1.1))
    ax.text(2.95, y_top - 1.12, "$r_{\\mathrm{hub}} = 9.0$ m", ha="center", va="top",
            fontsize=8.2, color="#334155")
    ax.text(4.65, y_top + 0.42, "30%", ha="center", va="bottom", fontsize=8.0, color=C_FALCON)
    ax.text(7.15, y_top + 0.42, "70% outboard", ha="center", va="bottom", fontsize=8.0, color=C_FALCON, fontweight="bold")
    ax.text(0.6, y_top + 1.35, "Current baseline (70:30 split)", fontsize=8.8, fontweight="bold", color="#1e293b")

    # Bottom diagram: proposed 80:20 split on smaller ring
    y_bot = 3.4
    ax.plot([0.5, 10.2], [y_bot, y_bot], color="#cbd5e1", lw=1.0, ls=":")
    ax.plot([0.5, 0.5], [y_bot - 1.2, y_bot + 1.2], color="#475569", lw=1.8)
    # Smaller ring at r = 4.2, longer outboard cantilever from 3.1 to 8.6 (20% in = 1.1, 80% out = 4.4)
    ax.plot([3.1, 8.6], [y_bot, y_bot], color=C_GREEN, lw=5.5, solid_capstyle="round")
    ax.plot(4.2, y_bot, marker="o", ms=10, mfc="#fef3c7", mec=C_PN14, mew=2.2, zorder=5)
    ax.annotate("", xy=(4.2, y_bot - 0.85), xytext=(0.5, y_bot - 0.85),
                arrowprops=dict(arrowstyle="<->", color=C_GREEN, lw=1.2))
    ax.text(2.35, y_bot - 1.12, "$r_{\\mathrm{hub}} \\approx 7.2$ m ($-20\\%$)", ha="center", va="top",
            fontsize=8.2, fontweight="bold", color="#047857")
    ax.text(3.65, y_bot + 0.42, "20%", ha="center", va="bottom", fontsize=8.0, color=C_GREEN)
    ax.text(6.40, y_bot + 0.42, "80% outboard", ha="center", va="bottom", fontsize=8.0, color="#047857", fontweight="bold")
    ax.text(0.6, y_bot + 1.35, "Proposed extension (80:20 split)", fontsize=8.8, fontweight="bold", color="#047857")

    # Summary callout box at bottom
    ax.text(5.0, -0.95,
            "Prize: $-20\\%$ ring mass, $-59\\%$ $r^4$ tether drag\n"
            "Trade-off: $+30\\%$ knuckle root bending moment",
            ha="center", va="bottom", fontsize=8.0, color="#1e293b",
            bbox=dict(boxstyle="round,pad=0.32", facecolor=C_BG_TINT, edgecolor="#94a3b8", lw=0.9))

    # -------------------------------------------------------------------------
    # Panel (b): Conical Harvest-Section Ring Taper for Wind Shear
    # -------------------------------------------------------------------------
    ax = axes[1]
    ax.set_xlim(-1.0, 11.0)
    ax.set_ylim(-1.2, 10.5)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title("(b) Conical Taper for Altitude Shear", loc="left", pad=8)

    # Wind shear profile on left (x = 0.0 .. 2.8)
    zs = np.linspace(1.2, 9.0, 40)
    vs = 0.6 + 1.8 * ((zs / 9.0) ** (1.0 / 7.0))
    ax.plot(vs, zs, color="#0284c7", lw=2.0)
    for zz in [2.2, 4.5, 6.8, 8.8]:
        vv = 0.6 + 1.8 * ((zz / 9.0) ** (1.0 / 7.0))
        ax.annotate("", xy=(vv, zz), xytext=(0.1, zz),
                    arrowprops=dict(arrowstyle="-|>", color="#0284c7", lw=1.3))
    ax.text(1.4, 9.45, "Wind shear\n$V(z) \\propto z^{1/7}$", ha="center", va="bottom",
            fontsize=8.2, fontweight="bold", color="#0369a1")

    # Ground line
    ax.plot([-0.4, 10.4], [0.8, 0.8], color="#475569", lw=1.8)

    # Tapered TRPT stack axis at 38 deg visual angle
    p0 = np.array([3.6, 0.8])
    p1 = np.array([9.4, 8.8])
    sv = p1 - p0
    su = sv / np.linalg.norm(sv)
    sn = np.array([-su[1], su[0]])
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#475569", lw=1.3, ls=":")

    # 3 tapered rotors: TRPT lines run through INBOARD knuckle ring (r_ring),
    # while blue blades extend outboard to R_tip > r_ring (matching Fig 1 & Panel a!)
    rotors = [
        (0.42, 0.62, 1.15, "$r_3$ (low $V$)"),
        (0.66, 0.84, 1.50, "$r_2$"),
        (0.90, 1.06, 1.85, "$r_1$ (high $V$)"),
    ]
    ring_top_pts, ring_bot_pts = [], []
    for frac, r_ring, r_tip, rlbl in rotors:
        c = p0 + frac * sv
        # Full rotor blade span (inboard root at 0.35*r_ring to outboard tip at r_tip)
        r_in = 0.45 * r_ring
        # Upper blade + lower blade projecting cleanly beyond the TRPT ring
        ax.plot([c[0] + r_in * sn[0], c[0] + r_tip * sn[0]],
                [c[1] + r_in * sn[1], c[1] + r_tip * sn[1]],
                color=C_FALCON, lw=4.0, solid_capstyle="round", zorder=4)
        ax.plot([c[0] - r_in * sn[0], c[0] - r_tip * sn[0]],
                [c[1] - r_in * sn[1], c[1] - r_tip * sn[1]],
                color=C_FALCON, lw=4.0, solid_capstyle="round", zorder=4)
        # Spacer ring bar connecting the two knuckle nodes across the TRPT cone
        rt = c + r_ring * sn
        rb = c - r_ring * sn
        ring_top_pts.append(rt)
        ring_bot_pts.append(rb)
        ax.plot([rb[0], rt[0]], [rb[1], rt[1]], color="#475569", lw=1.6, zorder=3)
        ax.plot([rb[0], rt[0]], [rb[1], rt[1]], marker="o", ms=5.0, ls="none",
                mfc="white", mec="#0f172a", mew=1.3, zorder=5)
        # Label cleanly outside the lower blade tip
        tip_lo = c - r_tip * sn
        ax.text(tip_lo[0] + 0.22, tip_lo[1] - 0.08, rlbl, ha="left", va="center",
                fontsize=7.9, fontweight="bold", color=C_FALCON)

    # Conical TRPT tether lines running strictly through inboard knuckle rings
    p0_t = p0 + 0.25 * sn
    p0_b = p0 - 0.25 * sn
    ax.plot([p0_t[0], ring_top_pts[0][0], ring_top_pts[-1][0]],
            [p0_t[1], ring_top_pts[0][1], ring_top_pts[-1][1]],
            color="#0f172a", lw=1.8, zorder=3)
    ax.plot([p0_b[0], ring_bot_pts[0][0], ring_bot_pts[-1][0]],
            [p0_b[1], ring_bot_pts[0][1], ring_bot_pts[-1][1]],
            color="#0f172a", lw=1.8, zorder=3)
    ax.annotate("TRPT lines\n(inboard rings)",
                xy=(0.5 * (p0_b[0] + ring_bot_pts[0][0]), 0.5 * (p0_b[1] + ring_bot_pts[0][1])),
                xytext=(8.35, 1.55), ha="center", va="bottom",
                fontsize=7.5, color="#1e293b",
                bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#94a3b8", lw=0.7),
                arrowprops=dict(arrowstyle="-|>", color="#1e293b", lw=1.0))

    ax.text(5.0, -0.95,
            "Match $R_i \\propto V(z_i)$ on shared shaft $\\omega$\n"
            "$\\rightarrow$ every rotor holds optimal $\\lambda_i \\approx 4.3$",
            ha="center", va="bottom", fontsize=8.0, color="#1e293b",
            bbox=dict(boxstyle="round,pad=0.32", facecolor="#eff6ff", edgecolor=C_FALCON, lw=0.9))

    # -------------------------------------------------------------------------
    # Panel (c): Far-Anchored Active Backline & Sky-Anchor Force Triangle
    # -------------------------------------------------------------------------
    ax = axes[2]
    ax.set_xlim(-1.0, 11.0)
    ax.set_ylim(-1.2, 10.5)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title("(c) Far-Anchored Backline Geometry", loc="left", pad=8)

    # Ground line slightly higher so anchor labels sit cleanly below ground
    ax.plot([-0.4, 10.4], [1.7, 1.7], color="#475569", lw=1.8)
    p_gnd = np.array([0.8, 1.7])
    p_sky = np.array([4.6, 5.4])
    p_near = np.array([6.4, 1.7])
    p_far = np.array([9.9, 1.7])

    # TRPT shaft + kite lifting line
    ax.plot([p_gnd[0], p_sky[0]], [p_gnd[1], p_sky[1]], color="#0f172a", lw=2.4, zorder=3)
    ax.plot([p_sky[0], 7.4], [p_sky[1], 9.8], color=C_PN14, lw=2.5, zorder=3)
    ax.text(6.15, 8.85, "Lifting line\n$T_{\\mathrm{lift}}$", ha="right", va="center",
            fontsize=8.3, fontweight="bold", color=C_PN14)

    # Near backline (steep, large vertical pull-down) vs Far backline (shallow, low pull-down)
    ax.plot([p_sky[0], p_near[0]], [p_sky[1], p_near[1]], color=C_RED, lw=1.9, ls="--", zorder=2)
    ax.plot([p_sky[0], p_far[0]], [p_sky[1], p_far[1]], color=C_GREEN, lw=2.4, ls="-", zorder=3)
    ax.plot(p_near[0], 1.78, marker="^", ms=8, color=C_RED, zorder=5)
    ax.plot(p_far[0], 1.78, marker="^", ms=9, color=C_GREEN, zorder=5)
    ax.plot(p_sky[0], p_sky[1], marker="o", ms=8.5, mfc="white", mec="#0f172a", mew=2.0, zorder=6)

    # Vertical pull-down comparison arrows at sky anchor
    ax.annotate("", xy=(p_sky[0] - 0.15, p_sky[1] - 2.0), xytext=(p_sky[0] - 0.15, p_sky[1]),
                arrowprops=dict(arrowstyle="-|>", color=C_RED, lw=1.8))
    ax.annotate("", xy=(p_sky[0] + 0.25, p_sky[1] - 0.9), xytext=(p_sky[0] + 0.25, p_sky[1]),
                arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=2.0))

    ax.text(p_near[0], 1.42, "Near anchor\n(steep)", ha="center", va="top",
            fontsize=7.7, color=C_RED, fontweight="bold")
    ax.text(p_far[0], 1.42, "Far anchor\n(shallow)", ha="center", va="top",
            fontsize=7.7, color="#047857", fontweight="bold")
    ax.text(1.35, 5.15, "Near: heavy\nvertical\npull-down", ha="center", va="center",
            fontsize=7.8, color=C_RED)
    ax.text(8.85, 5.25, "Far: horizontal\nrestraint, small\nvertical loss", ha="center", va="center",
            fontsize=7.8, fontweight="bold", color="#047857")
    ax.text(p_sky[0] - 0.35, p_sky[1] + 0.65, "Sky Anchor", ha="right", va="bottom",
            fontsize=8.2, fontweight="bold", color="#0f172a")

    ax.text(5.0, -0.95,
            "Shallower backline preserves $F_{\\mathrm{vert}}$ for aloft mass\n"
            "& damps $\\pm 7.5^\\circ$ circling-cone elevation swing",
            ha="center", va="bottom", fontsize=8.0, color="#1e293b",
            bbox=dict(boxstyle="round,pad=0.32", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=0.9))

    fig.suptitle("Stage 6 Parked Design Extensions: Three Physical Levers for Follow-On Optimisation",
                 fontsize=13.0, fontweight="bold", y=0.96)
    save_fig(fig, "fig08_future_design_levers")


if __name__ == "__main__":
    build_fig01()
    build_fig03()
    build_fig05()
    build_fig08()
    print("All 4 explainer figures built successfully.")
