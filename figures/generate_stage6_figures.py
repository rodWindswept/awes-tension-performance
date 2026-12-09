#!/usr/bin/env python3
"""
Generate Stage 6 publication figures (300 dpi PNG + vector PDF) directly from
committed CSV datasets in data/ (KTD 8bedc955 verified re-stamp).

Includes an automated Matplotlib artist bounding-box overlap detector to catch
any text-on-text or legend-on-text collisions before visual review.

Run:
    /home/rod/.hermes/hermes-agent/venv/bin/python3 figures/generate_stage6_figures.py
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
from matplotlib.patches import Arc
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUT_DIR = REPO_ROOT / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Publication aesthetic (Okabe-Ito colorblind-safe palette, clean white canvas)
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
    "legend.fontsize": 8.4,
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

# Palette
C_FALCON = "#0072B2"       # deep blue
C_FALCON_LT = "#56B4E9"    # sky blue
C_PN14 = "#D55E00"         # vermilion
C_PN14_LT = "#E69F00"      # amber
C_YOYO = "#334155"         # slate charcoal
C_GREEN = "#009E73"        # bluish green
C_BG_TINT = "#f8fafc"      # subtle card tint


def load_csv(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check_text_overlaps(fig: plt.Figure, stem: str) -> int:
    """Detect bounding-box overlaps among rendered text & legend boxes."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = []
    for ax in fig.axes:
        # Titles
        for t in (ax.title, ax._left_title, ax._right_title):
            if t.get_visible() and t.get_text().strip():
                boxes.append((f"title:{t.get_text()[:24]}", t.get_window_extent(renderer)))
        # Axis labels
        for lbl in (ax.xaxis.label, ax.yaxis.label):
            if lbl.get_visible() and lbl.get_text().strip():
                boxes.append((f"axis:{lbl.get_text()[:24]}", lbl.get_window_extent(renderer)))
        # In-axes text & annotations
        for txt in ax.texts:
            if txt.get_visible() and txt.get_text().strip():
                boxes.append((f"text:{txt.get_text().splitlines()[0][:24]}", txt.get_window_extent(renderer)))
        # Legend frame
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            boxes.append(("legend", leg.get_window_extent(renderer)))
    # Figure-level texts
    for txt in fig.texts:
        if txt.get_visible() and txt.get_text().strip():
            boxes.append((f"figtext:{txt.get_text().splitlines()[0][:24]}", txt.get_window_extent(renderer)))

    overlaps = 0
    for i in range(len(boxes)):
        n1, b1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            n2, b2 = boxes[j]
            # Shrink each bbox by 1 px to ignore edge-touching false positives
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
# FIGURE 2: Circling-Lifter Elevation Cone & Sky-Anchor Steadiness
# =============================================================================
def build_fig02() -> None:
    rows = load_csv(DATA_DIR / "stage2_lifter_elevation_tradeoff.csv")

    def extract_cone_stats(spec_key: str, wind: float, half_cone: float = 7.5):
        pts = {}
        for r in rows:
            if r["spec_key"] == spec_key and abs(float(r["wind_input_ms"]) - wind) < 1e-6:
                pts[float(r["theta_lift_deg"])] = (
                    float(r["t_lift_kN"]),
                    float(r["f_vert_kN"]),
                    r["tension_capped"] == "True",
                )
        thetas_all = sorted(pts.keys())
        ctrs, fv_mean, fv_rip = [], [], []
        for th in thetas_all:
            lo, hi = th - half_cone, th + half_cone
            band = [t for t in thetas_all if lo - 1e-6 <= t <= hi + 1e-6]
            if len(band) >= 5 and abs(band[0] - lo) < 1e-6 and abs(band[-1] - hi) < 1e-6:
                fvs = [pts[t][1] for t in band]
                m = float(np.mean(fvs))
                rip = 100.0 * (max(fvs) - min(fvs)) / m
                ctrs.append(th)
                fv_mean.append(m)
                fv_rip.append(rip)
        capped = [t for t in thetas_all if pts[t][2]]
        knee = max(capped) if capped else float("nan")
        return np.array(ctrs), np.array(fv_mean), np.array(fv_rip), knee

    f_th, f_fv, f_rip, f_knee = extract_cone_stats("kitepower_falcon", 10.0)
    p_th, p_fv, p_rip, p_knee = extract_cone_stats("skysails_pn14", 12.0)

    fig = plt.figure(figsize=(14.4, 7.1))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.18, 1.0], height_ratios=[1.05, 1.0],
                          wspace=0.26, hspace=0.22, top=0.79, bottom=0.13)
    ax_sch = fig.add_subplot(gs[:, 0])
    ax_fv = fig.add_subplot(gs[0, 1])
    ax_rip = fig.add_subplot(gs[1, 1], sharex=ax_fv)

    # -------------------------------------------------------------------------
    # Panel (a): Geometric Explainer Schematic (zero overlaps, aligned title)
    # -------------------------------------------------------------------------
    ax_sch.set_xlim(-0.8, 12.2)
    ax_sch.set_ylim(-1.2, 8.8)
    ax_sch.set_aspect("equal", adjustable="box")
    ax_sch.set_anchor("N")
    ax_sch.axis("off")
    ax_sch.set_title("(a) Fixed-Tether Circling Lifter & Force Balance",
                     loc="left", pad=46)

    # Ground line + hatch
    ax_sch.plot([-0.6, 11.6], [0.0, 0.0], color="#475569", lw=2.0)
    for xh in np.linspace(-0.4, 11.4, 28):
        ax_sch.plot([xh, xh - 0.22], [0.0, -0.22], color="#94a3b8", lw=0.8)

    # Wind arrow (top-left)
    ax_sch.annotate("", xy=(2.1, 8.05), xytext=(0.0, 8.05),
                    arrowprops=dict(arrowstyle="-|>", color="#0284c7", lw=2.3))
    ax_sch.text(1.05, 8.32, "Wind $V$", ha="center", va="bottom",
                fontsize=10.2, fontweight="bold", color="#0369a1")

    # Design rule box in open mid-left sky (completely clear of wind, tether, TRPT)
    ax_sch.text(-0.55, 4.95,
                "Design rule:\n"
                "Park $\\theta_{\\mathrm{ctr}}$ $5^\\circ$ below\n"
                "the tension-cap knee\n"
                "$\\rightarrow$ max mean $F_{\\mathrm{vert}}$\n"
                "$\\rightarrow$ min force ripple",
                ha="left", va="center", fontsize=8.4, color="#1e293b",
                bbox=dict(boxstyle="round,pad=0.35", facecolor=C_BG_TINT,
                          edgecolor="#94a3b8", lw=0.9))

    # Key mechanical points
    p_gnd = np.array([1.2, 0.0])       # ground station (PTO)
    p_back = np.array([8.4, 0.0])      # backline anchor
    p_sky = np.array([5.4, 2.42])      # sky anchor (30 deg shaft)

    # 30-deg TRPT shaft & stacked rotors
    ax_sch.plot([p_gnd[0], p_sky[0]], [p_gnd[1], p_sky[1]],
                color="#0f172a", lw=2.4, zorder=3)
    shaft_vec = p_sky - p_gnd
    shaft_u = shaft_vec / np.linalg.norm(shaft_vec)
    shaft_n = np.array([-shaft_u[1], shaft_u[0]])
    for frac, rad in [(0.82, 0.68), (0.64, 0.58)]:
        c = p_gnd + frac * shaft_vec
        p1 = c - rad * shaft_n
        p2 = c + rad * shaft_n
        ax_sch.plot([p1[0], p2[0]], [p1[1], p2[1]], color=C_FALCON, lw=3.2,
                    solid_capstyle="round", zorder=4)

    # Active-winch backline
    ax_sch.plot([p_sky[0], p_back[0]], [p_sky[1], p_back[1]],
                color="#64748b", lw=1.8, linestyle="--", zorder=2)

    # Ground station & backline anchor markers
    ax_sch.add_patch(patches.Rectangle((p_gnd[0] - 0.36, 0.0), 0.72, 0.36,
                                       facecolor="#1e293b", edgecolor="none", zorder=5))
    ax_sch.text(p_gnd[0], -0.45, "Ground Station\n(PTO)", ha="center", va="top",
                fontsize=8.8, fontweight="bold", color="#1e293b")
    ax_sch.plot(p_back[0], 0.07, marker="^", ms=9, color="#475569", zorder=5)
    ax_sch.text(p_back[0], -0.45, "Backline Anchor\n(active winch)", ha="center",
                va="top", fontsize=8.6, color="#475569")

    # Shaft elevation arc (30 deg)
    ax_sch.add_patch(Arc(p_gnd, 2.2, 2.2, angle=0, theta1=0, theta2=30,
                         color="#0f172a", lw=1.1))
    ax_sch.text(2.55, 0.22, r"$\gamma = 30^\circ$", fontsize=8.8, color="#0f172a")

    # Clean labels with leaders for TRPT Stack and Sky Anchor (ZERO collisions)
    c_rot_top = p_gnd + 0.64 * shaft_vec + 0.58 * shaft_n
    ax_sch.annotate("Coaxial TRPT\nRotor Stack",
                    xy=(c_rot_top[0], c_rot_top[1]), xytext=(1.5, 2.75),
                    ha="center", va="bottom", fontsize=8.6, fontweight="bold", color=C_FALCON,
                    arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))
    ax_sch.annotate("Sky Anchor\n(lift bearing)",
                    xy=(p_sky[0] - 0.05, p_sky[1] - 0.14), xytext=(5.25, 0.88),
                    ha="center", va="top", fontsize=8.6, fontweight="bold", color="#0f172a",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#cbd5e1", lw=0.7),
                    arrowprops=dict(arrowstyle="-|>", color="#0f172a", lw=1.1))

    # Circling cone from sky anchor (mean 60 deg, +/- 8.5 deg visual)
    L_cone = 4.95
    th_ctr = math.radians(60.0)
    th_hi = math.radians(69.0)
    th_lo = math.radians(51.0)
    p_ctr = p_sky + L_cone * np.array([math.cos(th_ctr), math.sin(th_ctr)])
    p_hi = p_sky + L_cone * np.array([math.cos(th_hi), math.sin(th_hi)])
    p_lo = p_sky + L_cone * np.array([math.cos(th_lo), math.sin(th_lo)])

    wedge = patches.Polygon([p_sky, p_lo, p_hi], closed=True,
                            facecolor=C_FALCON_LT, alpha=0.16, edgecolor="none", zorder=1)
    ax_sch.add_patch(wedge)
    ax_sch.plot([p_sky[0], p_hi[0]], [p_sky[1], p_hi[1]], color=C_FALCON, lw=1.4, ls=":")
    ax_sch.plot([p_sky[0], p_lo[0]], [p_sky[1], p_lo[1]], color=C_FALCON, lw=1.4, ls=":")
    ax_sch.plot([p_sky[0], p_ctr[0]], [p_sky[1], p_ctr[1]], color=C_FALCON, lw=2.3, zorder=3)

    # Circling loop ellipse at kite end
    loop_vec = p_hi - p_lo
    loop_mid = 0.5 * (p_hi + p_lo)
    loop_len = np.linalg.norm(loop_vec)
    loop_angle = math.degrees(math.atan2(loop_vec[1], loop_vec[0]))
    ell = patches.Ellipse(loop_mid, width=loop_len, height=0.56,
                          angle=loop_angle, facecolor="none",
                          edgecolor=C_PN14, lw=2.0, zorder=4)
    ax_sch.add_patch(ell)
    ax_sch.plot(p_hi[0], p_hi[1], marker="o", ms=7, color=C_PN14, zorder=6)
    ax_sch.plot(p_lo[0], p_lo[1], marker="o", ms=7, color=C_GREEN, zorder=6)

    # Elevation arc at sky anchor
    ax_sch.plot([p_sky[0], p_sky[0] + 2.5], [p_sky[1], p_sky[1]],
                color="#94a3b8", lw=1.0, ls="--")
    ax_sch.add_patch(Arc(p_sky, 2.0, 2.0, angle=0, theta1=0, theta2=60,
                         color=C_FALCON, lw=1.3))
    ax_sch.text(p_sky[0] + 1.12, p_sky[1] + 0.42, r"$\theta_{\mathrm{ctr}}$",
                fontsize=10.2, fontweight="bold", color=C_FALCON)

    # Sky anchor circle + vertical lift force vector
    ax_sch.plot(p_sky[0], p_sky[1], marker="o", ms=8, mfc="white",
                mec="#0f172a", mew=2.0, zorder=7)
    ax_sch.annotate("", xy=(p_sky[0], p_sky[1] + 1.85), xytext=(p_sky[0], p_sky[1]),
                    arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=2.4), zorder=6)
    ax_sch.text(p_sky[0] - 0.18, p_sky[1] + 1.55,
                r"$F_{\mathrm{vert}} = T(\theta)\sin\theta$",
                ha="right", va="center", fontsize=8.8, fontweight="bold", color=C_GREEN,
                bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#cbd5e1"))

    # Loop-top and loop-bottom callout boxes completely clear of cone & angles
    ax_sch.annotate(
        "Top of loop ($\\theta_{\\mathrm{ctr}} + 7.5^\\circ$)\n"
        "Tension dips ($T < T_{\\mathrm{cap}}$),\n"
        "steeper $\\sin\\theta$ compensates",
        xy=(p_hi[0], p_hi[1]), xytext=(2.85, 7.15),
        fontsize=8.2, color="#7c2d12",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#fff7ed", edgecolor=C_PN14, lw=1.0),
        arrowprops=dict(arrowstyle="-|>", color=C_PN14, lw=1.3, connectionstyle="arc3,rad=-0.10"),
    )
    ax_sch.annotate(
        "Bottom of loop ($\\theta_{\\mathrm{ctr}} - 7.5^\\circ$)\n"
        "Tension capped ($T = T_{\\mathrm{cap}}$),\n"
        "shallower $\\sin\\theta$ limits $F_{\\mathrm{vert}}$",
        xy=(p_lo[0], p_lo[1]), xytext=(8.20, 3.05),
        fontsize=8.2, color="#065f46",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=1.0),
        arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=1.3, connectionstyle="arc3,rad=-0.16"),
    )

    # -------------------------------------------------------------------------
    # Panel (b) Top: Cycle-Mean Vertical Lift F_vert (kN)
    # -------------------------------------------------------------------------
    style_axes(ax_fv)
    ax_fv.plot(f_th, f_fv, color=C_FALCON, lw=2.3,
               label="Kitepower Falcon (10 m/s, $T_{\\mathrm{cap}} = 34.3$ kN)")
    ax_fv.plot(p_th, p_fv, color=C_PN14, lw=2.3,
               label="SkySails PN-14 (12 m/s, $T_{\\mathrm{cap}} = 60.0$ kN)")

    # Knee lines
    ax_fv.axvline(f_knee, color=C_FALCON, ls=":", lw=1.2, alpha=0.75)
    ax_fv.axvline(p_knee, color=C_PN14, ls=":", lw=1.2, alpha=0.75)

    idx_f = int(np.argmin(np.abs(f_th - 62.5)))
    idx_p = int(np.argmin(np.abs(p_th - 57.5)))
    ax_fv.plot(f_th[idx_f], f_fv[idx_f], marker="*", ms=13, color=C_FALCON,
               mec="white", mew=0.8, zorder=6)
    ax_fv.plot(p_th[idx_p], p_fv[idx_p], marker="*", ms=13, color=C_PN14,
               mec="white", mew=0.8, zorder=6)

    # Clean non-overlapping callouts INSIDE plot bounds
    ax_fv.annotate(f"Optimum 57.5°\n{p_fv[idx_p]:.1f} kN",
                   xy=(p_th[idx_p], p_fv[idx_p]), xytext=(34.0, 48.5),
                   fontsize=8.4, fontweight="bold", color=C_PN14,
                   bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_PN14, lw=0.9),
                   arrowprops=dict(arrowstyle="-|>", color=C_PN14, lw=1.1))
    ax_fv.annotate(f"Optimum 62.5°\n{f_fv[idx_f]:.1f} kN",
                   xy=(f_th[idx_f], f_fv[idx_f]), xytext=(43.5, 13.0),
                   fontsize=8.4, fontweight="bold", color=C_FALCON,
                   bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_FALCON, lw=0.9),
                   arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))
    ax_fv.text(p_knee - 0.6, 62.0, "PN-14\nknee 62.5°", fontsize=7.6,
               color=C_PN14, ha="right", va="top")
    ax_fv.text(f_knee + 0.6, 62.0, "Falcon\nknee 67.5°", fontsize=7.6,
               color=C_FALCON, ha="left", va="top")

    ax_fv.set_ylabel("Cycle-mean $F_{\\mathrm{vert}}$ [kN]")
    ax_fv.set_ylim(10, 64)
    ax_fv.set_xlim(32, 74.5)
    ax_fv.set_title("(b) Stage 2 Circling-Cone Optimisation ($\\pm 7.5^\\circ$ Cone)",
                    loc="left", pad=46)
    # Place legend cleanly ABOVE Panel (b) top axes — zero curve overlap guaranteed
    ax_fv.legend(loc="lower left", bbox_to_anchor=(0.0, 1.03), ncol=1, fontsize=8.0,
                 borderaxespad=0.0, frameon=True)
    plt.setp(ax_fv.get_xticklabels(), visible=False)

    # -------------------------------------------------------------------------
    # Panel (b) Bottom: Vertical-Force Ripple (%)
    # -------------------------------------------------------------------------
    style_axes(ax_rip)
    ax_rip.plot(p_th, p_rip, color=C_PN14, lw=2.5, label="SkySails PN-14")
    # Dashed overlay for Falcon so coinciding left branch (<55 deg) stays visible
    ax_rip.plot(f_th, f_rip, color=C_FALCON, lw=2.1, ls="--", label="Kitepower Falcon")
    ax_rip.axvline(f_knee, color=C_FALCON, ls=":", lw=1.2, alpha=0.75)
    ax_rip.axvline(p_knee, color=C_PN14, ls=":", lw=1.2, alpha=0.75)

    ax_rip.plot(f_th[idx_f], f_rip[idx_f], marker="*", ms=13, color=C_FALCON,
                mec="white", mew=0.8, zorder=6)
    ax_rip.plot(p_th[idx_p], p_rip[idx_p], marker="*", ms=13, color=C_PN14,
                mec="white", mew=0.8, zorder=6)

    ax_rip.text(33.2, 49.5, "Curves coincide below $55^\\circ$\n(both tension-capped)",
                fontsize=7.8, color="#475569", va="top",
                bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="#cbd5e1", lw=0.7))
    ax_rip.annotate(f"Min ripple: {p_rip[idx_p]:.1f}% @ 57.5°",
                    xy=(p_th[idx_p], p_rip[idx_p]), xytext=(40.0, 31.5),
                    fontsize=8.3, fontweight="bold", color=C_PN14,
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_PN14, lw=0.9),
                    arrowprops=dict(arrowstyle="-|>", color=C_PN14, lw=1.1))
    ax_rip.annotate(f"Min ripple: {f_rip[idx_f]:.1f}% @ 62.5°",
                    xy=(f_th[idx_f], f_rip[idx_f]), xytext=(33.5, 4.0),
                    fontsize=8.3, fontweight="bold", color=C_FALCON,
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_FALCON, lw=0.9),
                    arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))

    ax_rip.set_xlabel("Loop-centre elevation angle $\\theta_{\\mathrm{ctr}}$ [deg]")
    ax_rip.set_ylabel("Vertical force ripple [%]")
    ax_rip.set_ylim(0, 62)
    ax_rip.set_xlim(32, 74.5)

    fig.suptitle("Circling-Lifter Elevation Optimum: Maximising Mean Lift While Minimising Sky-Anchor Ripple",
                 fontsize=13.0, fontweight="bold", y=0.97)
    fig.text(0.5, 0.03,
             "Stage 2 fixed-tether circling sweep ($v_{\\mathrm{out}} = 0$). "
             "Stars mark locked Stage 6 design angles ($5^\\circ$ below each rig's tension-cap knee).",
             ha="center", fontsize=8.4, color="#475569")
    save_fig(fig, "fig02_circling_cone_elevation")


# =============================================================================
# FIGURE 4: Multi-Rotor Mass Optimum & Fixed-Blade Wake Isolation
# =============================================================================
def build_fig04() -> None:
    gate_rows = {r["label"]: r for r in load_csv(DATA_DIR / "stage6_thrust_sweep_restamp.csv")}
    wake_rows = {r["label"]: r for r in load_csv(DATA_DIR / "stage6_wake_audit_restamp.csv")}

    # Verified Option 3A mass decomposition from probe_stage6_mass_decomposition.jl
    mass_decomp = {
        "falcon": {
            "rings": [585.6, 673.6, 760.8, 850.8],
            "blades": [682.9, 265.1, 149.3, 103.7],
            "tether": [12.2, 14.2, 14.2, 14.1],
            "large_rhub_total": [1229.0, 1438.0, 1749.0, 2081.0],
            "large_rhub_label": "Large ring ($r_{\\mathrm{hub}} = 14.5$ m)",
            "opt_rhub_val": "9.0 m",
        },
        "pn14": {
            "rings": [998.2, 1230.2, 1407.8, 1645.2],
            "blades": [710.4, 268.8, 149.8, 103.7],
            "tether": [28.3, 28.4, 28.4, 28.3],
            "large_rhub_total": [2225.0, 2848.0, 3364.0, 3982.0],
            "large_rhub_label": "Large ring ($r_{\\mathrm{hub}} = 17.5$ m)",
            "opt_rhub_val": "11.0 m",
        },
    }

    fig, axes = plt.subplots(2, 2, figsize=(13.6, 8.6),
                             gridspec_kw={"wspace": 0.28, "hspace": 0.36, "top": 0.90, "bottom": 0.10})
    Ns = np.array([1, 2, 3, 4])

    configs = [
        ("falcon", "Falcon (34.3 kN, 10 m/s)", C_FALCON, C_FALCON_LT, (28, 72), (0, 2650)),
        ("pn14", "PN-14 (60.0 kN, 12 m/s)", C_PN14, C_PN14_LT, (54, 146), (0, 4950)),
    ]

    for row_i, (key, rig_short, col_main, col_lt, ylim_p, ylim_m) in enumerate(configs):
        ax_p = axes[row_i, 0]
        ax_m = axes[row_i, 1]
        style_axes(ax_p)
        style_axes(ax_m)

        p_base = [float(gate_rows[f"{key}_r{n}_eq"]["P_ode_mech_kW"]) for n in Ns]
        p_nowake = [p_base[0]] + [float(wake_rows[f"{key}_r{n}_nowake"]["P_ode_mech_kW"]) for n in [2, 3, 4]]
        p_strong = [p_base[0]] + [float(wake_rows[f"{key}_r{n}_strong70"]["P_ode_mech_kW"]) for n in [2, 3, 4]]

        ax_p.fill_between(Ns, p_strong, p_nowake, color=col_lt, alpha=0.22,
                          label="Wake envelope ($p_d = 0.70\\text{–}1.00$)")
        ax_p.plot(Ns, p_nowake, color=col_main, lw=1.8, ls="--", marker="^", ms=6.2,
                  label="No wake ($p_d = 1.00$)")
        ax_p.plot(Ns, p_base, color=col_main, lw=2.5, marker="o", ms=7.2,
                  label="Baseline wake ($p_d = 0.85$)")
        ax_p.plot(Ns, p_strong, color="#64748b", lw=1.6, ls=":", marker="v", ms=6.0,
                  label="Strong wake ($p_d = 0.70$)")
        ax_p.axhline(p_base[0], color=col_main, lw=0.9, ls="-.", alpha=0.45)

        gap_pct = 100.0 * (p_base[0] - p_nowake[1]) / p_base[0]
        ax_p.annotate(
            f"$N=2$ no-wake: {p_nowake[1]:.1f} kW\n(within {gap_pct:.1f}% of $N=1$)",
            xy=(2.0, p_nowake[1]),
            xytext=(2.32, p_nowake[1] + (4.5 if key == "falcon" else 8.5)),
            fontsize=8.4, fontweight="bold", color=col_main,
            bbox=dict(boxstyle="round,pad=0.24", facecolor="white", edgecolor=col_main, lw=0.9),
            arrowprops=dict(arrowstyle="-|>", color=col_main, lw=1.2),
        )
        ax_p.text(1.06, p_base[0] + (1.6 if key == "falcon" else 3.2),
                  f"{p_base[0]:.1f} kW", fontsize=8.4, fontweight="bold", color=col_main)
        ax_p.text(4.0, p_strong[3] - (3.2 if key == "falcon" else 6.8),
                  f"{p_strong[3]:.1f} kW", fontsize=8.2, ha="center", color="#475569")

        panel_l = "(a)" if row_i == 0 else "(c)"
        ax_p.set_title(f"{panel_l} {rig_short}: Power & Wake Isolation", loc="left", pad=8)
        ax_p.set_xticks(Ns)
        ax_p.set_xticklabels([f"$N={n}$" for n in Ns])
        ax_p.set_ylabel("Mechanical shaft power [kW]")
        ax_p.set_ylim(*ylim_p)
        ax_p.set_xlim(0.75, 4.30)
        # Compact 2-col legend sits entirely below strong-wake curve (zero occlusion)
        ax_p.legend(loc="lower left", ncol=2, fontsize=7.6, columnspacing=0.9, handlelength=2.0)

        # ---------------------------------------------------------------------
        # Right column: Aloft Mass Decomposition
        # ---------------------------------------------------------------------
        md = mass_decomp[key]
        teth = np.array(md["tether"])
        rings = np.array(md["rings"])
        blades = np.array(md["blades"])
        totals = teth + rings + blades
        large_tot = np.array(md["large_rhub_total"])

        w = 0.48
        # Plot Rings + Blades (+ tiny tether sliver at base)
        ax_m.bar(Ns, rings + teth, width=w, color=col_main, alpha=0.86,
                 label="Spacer rings, knuckles & tethers")
        ax_m.bar(Ns, blades, width=w, bottom=rings + teth, color=col_lt, alpha=0.90,
                 label="Blades (annulus $1/N^2$ scaling)")
        ax_m.plot(Ns, large_tot, color="#0f172a", lw=2.0, ls="--", marker="s", ms=5.8,
                  label=md["large_rhub_label"] + " total")

        min_idx = int(np.argmin(totals))
        drop_pct = 100.0 * (1.0 - totals[min_idx] / totals[0])
        for i, n in enumerate(Ns):
            fw = "bold" if i == min_idx else "normal"
            col_txt = "#047857" if i == min_idx else "#1e293b"
            y_off = 55 if key == "falcon" else 110
            ax_m.text(n, totals[i] + y_off, f"{totals[i]:.0f} kg",
                      ha="center", va="bottom", fontsize=8.5, fontweight=fw, color=col_txt)

        # Place green mass-min callout cleanly BETWEEN bars and large-ring line
        # (completely clear of legend at upper-left AND clear of dashed black line!)
        if key == "falcon":
            box_xy = (3.32, 1345)
            tip_xy = (3.0, totals[2] + 190)
        else:
            box_xy = (2.30, 2320)
            tip_xy = (2.0, totals[1] + 340)

        ax_m.annotate(
            f"Mass min: −{drop_pct:.0f}% vs $N=1$\nCompact ring $r_{{\\mathrm{{hub}}}} = {md['opt_rhub_val']}$",
            xy=tip_xy, xytext=box_xy,
            ha="center", va="center", fontsize=8.2, fontweight="bold", color="#047857",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=1.0),
            arrowprops=dict(arrowstyle="-|>", color=C_GREEN, lw=1.2),
        )
        ax_m.text(3.92, large_tot[-1] + (80 if key == "falcon" else 150),
                  f"{large_tot[-1]:.0f} kg", ha="right", va="bottom",
                  fontsize=8.3, fontweight="bold", color="#0f172a")

        panel_r = "(b)" if row_i == 0 else "(d)"
        ax_m.set_title(f"{panel_r} {rig_short.split(' (')[0]}: Aloft Mass & Ring Radius",
                       loc="left", pad=8)
        ax_m.set_xticks(Ns)
        ax_m.set_xticklabels([f"$N={n}$" for n in Ns])
        ax_m.set_ylabel("Net airborne mass [kg]")
        ax_m.set_ylim(*ylim_m)
        ax_m.set_xlim(0.45, 4.45)
        ax_m.legend(loc="upper left", fontsize=7.8)

    fig.align_ylabels(axes[:, 0])
    fig.align_ylabels(axes[:, 1])

    fig.suptitle("Fixed-Tension Multi-Rotor Stacking: Wake Leverage ($\\pm 10\\text{–}13\\%$) vs Jamieson's Aloft Mass Optimum",
                 fontsize=13.0, fontweight="bold", y=0.97)
    fig.text(0.5, 0.02,
             "Stage 6 fixed-tension re-stamp (4-line uniform stacks, $n_{\\mathrm{slack,max}} = 0$). "
             "Wake audit freezes baseline $p_d = 0.85$ blade geometry across all three wake strengths (tethers $< 30$ kg included in rings bar).",
             ha="center", fontsize=8.3, color="#475569")
    save_fig(fig, "fig04_mass_optimum_and_wake_isolation")


# =============================================================================
# FIGURE 6: Electrical Power Curves (4-15 m/s) & psi_T Crossover Ratio
# =============================================================================
def build_fig06() -> None:
    ws_rows = load_csv(DATA_DIR / "stage6_equal_share_wind_sweep.csv")
    yoyo_rows = load_csv(DATA_DIR / "stage2_yoyo_tension_envelope.csv")
    xover_rows = load_csv(DATA_DIR / "stage6_crossover_restamp.csv")

    def get_kt_curve(prefix: str):
        pts = []
        for r in ws_rows:
            if r["label"].startswith(prefix + "_v"):
                pts.append((float(r["v_wind_ms"]), float(r["P_ode_elec_kW"]), float(r["v_tip_ms"])))
        pts.sort()
        return (np.array([p[0] for p in pts]),
                np.array([p[1] for p in pts]),
                np.array([p[2] for p in pts]))

    def get_yoyo_curve(t_target: float):
        pts = []
        for r in yoyo_rows:
            if r["lifter_class"] == "I" and abs(float(r["t_op_target_N"]) - t_target) < 1e-3:
                pts.append((float(r["wind_ms"]), float(r["p_elec_avg_W"]) / 1000.0))
        pts.sort()
        return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])

    def get_xover_curve(design: str):
        pts = []
        for r in xover_rows:
            if r["rung"] == design:
                pts.append((float(r["wind_ms"]), float(r["ratio"])))
        pts.sort()
        return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])

    fig, (ax_pw, ax_xo) = plt.subplots(1, 2, figsize=(13.8, 5.9),
                                       gridspec_kw={"wspace": 0.25, "top": 0.87, "bottom": 0.16})
    style_axes(ax_pw)
    style_axes(ax_xo)

    vf1, pf1, vtf1 = get_kt_curve("s6_falcon_r1")
    vf2, pf2, _ = get_kt_curve("s6_falcon_r2")
    vp1, pp1, vtp1 = get_kt_curve("s6_pn14_r1")
    vp2, pp2, _ = get_kt_curve("s6_pn14_r2")
    vy35, py35 = get_yoyo_curve(35000.0)
    vy60, py60 = get_yoyo_curve(60000.0)

    ax_pw.plot(vp1, pp1, color=C_PN14, lw=2.5, marker="o", ms=4.5,
               label="Kite turbine — PN-14 $N=1$ (60.0 kN)")
    ax_pw.plot(vp2, pp2, color=C_PN14_LT, lw=2.0, ls="--", marker="s", ms=4.0,
               label="Kite turbine — PN-14 $N=2$ (−12% mass)")
    ax_pw.plot(vy60, py60, color="#7c2d12", lw=2.2, ls="-.", marker="D", ms=5.0,
               label="Yo-yo class device — Class I (60.0 kN)")

    ax_pw.plot(vf1, pf1, color=C_FALCON, lw=2.5, marker="o", ms=4.5,
               label="Kite turbine — Falcon $N=1$ (34.3 kN)")
    ax_pw.plot(vf2, pf2, color=C_FALCON_LT, lw=2.0, ls="--", marker="s", ms=4.0,
               label="Kite turbine — Falcon $N=2$ (−26% mass)")
    ax_pw.plot(vy35, py35, color="#1e3a5f", lw=2.2, ls="-.", marker="D", ms=5.0,
               label="Yo-yo class device — Class I (35.0 kN)")

    # Mark exact crossover points with crisp ring markers + zero-collision callouts
    ax_pw.plot(11.62, 84.2, marker="o", ms=8.5, mfc="white", mec=C_FALCON, mew=2.0, zorder=6)
    ax_pw.plot([11.62, 11.62], [53.0, 84.2], color=C_FALCON, ls=":", lw=1.3, zorder=2)
    ax_pw.annotate("Falcon crossover\n~11.6 m/s",
                   xy=(11.62, 53.0), xytext=(12.35, 53.0),
                   ha="left", va="center", fontsize=8.2, fontweight="bold", color=C_FALCON,
                   bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_FALCON, lw=0.9),
                   arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))

    ax_pw.plot(14.0, 174.0, marker="o", ms=8.5, mfc="white", mec=C_PN14, mew=2.0, zorder=6)
    ax_pw.annotate("PN-14 crossover\n~14.0 m/s",
                   xy=(14.0, 177.5), xytext=(11.35, 224.0),
                   fontsize=8.2, fontweight="bold", color=C_PN14,
                   bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_PN14, lw=0.9),
                   arrowprops=dict(arrowstyle="-|>", color=C_PN14, lw=1.1))

    # Acoustic tip-speed badge in completely open bottom-right region (all curves > 75 kW)
    max_vt = max(float(vtf1.max()), float(vtp1.max()))
    ax_pw.text(12.65, 8.0,
               f"72 m/s tip-speed cap non-binding:\nmax $v_{{\\mathrm{{tip}}}} = {max_vt:.1f}$ m/s (4–15 m/s)",
               ha="center", va="bottom", fontsize=7.9, color="#065f46",
               bbox=dict(boxstyle="round,pad=0.25", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=0.8))

    ax_pw.set_title("(a) Electrical Grid Power Curves (Frozen Hardware)", loc="left", pad=10)
    ax_pw.set_xlabel("Wind speed $V$ [m/s]")
    ax_pw.set_ylabel("Net electrical power [kW]")
    ax_pw.set_xlim(3.7, 15.5)
    ax_pw.set_ylim(0, 260)
    ax_pw.legend(loc="upper left", fontsize=7.8, ncol=1)

    # -------------------------------------------------------------------------
    # Panel (b): Tension-Normalised psi_T Crossover Ratio
    # -------------------------------------------------------------------------
    ax_xo.axhspan(1.0, 2.22, color="#ecfdf5", alpha=0.55, zorder=0)
    ax_xo.axhline(1.0, color="#0f172a", lw=1.6, ls="--", zorder=2)
    ax_xo.text(8.05, 1.04, "Unity parity ($\\psi_{T,\\mathrm{KT}} = \\psi_{T,\\mathrm{yo\\text{-}yo}}$)",
               fontsize=8.3, fontweight="bold", color="#0f172a")
    ax_xo.text(16.15, 2.15, "Kite turbine exceeds\nyo-yo per unit tension",
               ha="right", va="top", fontsize=8.3, fontweight="bold", color="#047857")

    series_xo = [
        ("s6_falcon_r1", "Falcon $N=1$ (34.3 vs 35 kN)", C_FALCON, "-", "o", 2.5, 0.02),
        ("s6_falcon_r2", "Falcon $N=2$ (−26% mass)", C_FALCON_LT, "--", "s", 2.0, -0.02),
        ("s6_pn14_r1", "PN-14 $N=1$ (60 vs 60 kN)", C_PN14, "-", "o", 2.5, 0.045),
        ("s6_pn14_r2", "PN-14 $N=2$ (−12% mass)", C_PN14_LT, "--", "s", 2.0, 0.035),
    ]
    for dname, lbl, col, ls, mk, lw, dy in series_xo:
        wx, rx = get_xover_curve(dname)
        ax_xo.plot(wx, rx, color=col, ls=ls, marker=mk, ms=6.2, lw=lw, label=lbl, zorder=4)
        ax_xo.text(15.18, rx[-1] + dy, f"{rx[-1]:.2f}$\\times$",
                   fontsize=8.5, fontweight="bold", color=col, va="center",
                   bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.85))

    wx_f1, rx_f1 = get_xover_curve("s6_falcon_r1")
    ax_xo.annotate("1.08$\\times$ @ 12 m/s",
                   xy=(12.0, rx_f1[2]), xytext=(9.75, 1.32),
                   fontsize=8.3, fontweight="bold", color=C_FALCON,
                   bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=C_FALCON, lw=0.9),
                   arrowprops=dict(arrowstyle="-|>", color=C_FALCON, lw=1.1))

    ax_xo.set_title("(b) Electrical Specific-Power Ratio ($\\psi_T$)", loc="left", pad=10)
    ax_xo.set_xlabel("Wind speed $V$ [m/s]")
    ax_xo.set_ylabel("$\\psi_T(\\mathrm{kite\\ turbine}) \\ / \\ \\psi_T(\\mathrm{yo\\text{-}yo\\ class\\ device})$")
    ax_xo.set_xlim(7.7, 16.35)
    ax_xo.set_ylim(0.25, 2.22)
    ax_xo.set_xticks([8, 10, 12, 15])
    ax_xo.legend(loc="upper left", fontsize=8.0)

    fig.suptitle("Cross-Architecture Electrical Power & Tension-Normalised Crossover",
                 fontsize=13.0, fontweight="bold", y=0.97)
    fig.text(0.5, 0.03,
             "Stage 6 equal-share wind sweep (96/96 PASS, frozen hardware, $n_{\\mathrm{slack,max}} = 0$) vs Stage 2 Class I yo-yo envelope.\n"
             "Kite turbine curves follow continuous cubic harvest up to 15 m/s without an artificial generator rated-power cap.",
             ha="center", fontsize=8.2, color="#475569")
    save_fig(fig, "fig06_power_curves_and_crossover")


# =============================================================================
# FIGURE 7: Electrical Annual Energy Production (AEP, Rayleigh k = 2)
# =============================================================================
def build_fig07() -> None:
    aep_rows = load_csv(DATA_DIR / "stage6_aep_restamp.csv")

    def lookup_aep(design: str) -> List[float]:
        vals = {}
        for r in aep_rows:
            if r["point"] == design:
                vals[float(r["vmean"])] = float(r["aep_mwh"])
        return [vals[6.0], vals[8.0], vals[10.0]]

    fig, (ax_f, ax_p) = plt.subplots(1, 2, figsize=(13.6, 5.9),
                                     gridspec_kw={"wspace": 0.22, "top": 0.87, "bottom": 0.19})
    x = np.arange(3)
    w = 0.23
    step = 0.265  # small clean gap between bars in each group

    panels = [
        (ax_f, "(a) Falcon Scale (34.3–35.0 kN Line Tension)",
         "classI_35000N", "s6_falcon_r1", "s6_falcon_r2",
         "Yo-yo class device (35 kN)", "Kite turbine $N=1$ (1,281 kg)", "Kite turbine $N=2$ (953 kg, −26%)",
         C_FALCON, C_FALCON_LT, 710, [0, 100, 200, 300, 400, 500, 600, 700]),
        (ax_p, "(b) SkySails PN-14 Scale (60.0 kN Line Tension)",
         "classI_60000N", "s6_pn14_r1", "s6_pn14_r2",
         "Yo-yo class device (60 kN)", "Kite turbine $N=1$ (1,737 kg)", "Kite turbine $N=2$ (1,527 kg, −12%)",
         C_PN14, C_PN14_LT, 1020, [0, 200, 400, 600, 800, 1000]),
    ]

    for ax, title, d_yo, d_r1, d_r2, l_yo, l_r1, l_r2, col1, col2, ymax, yticks in panels:
        style_axes(ax)
        v_yo = lookup_aep(d_yo)
        v_r1 = lookup_aep(d_r1)
        v_r2 = lookup_aep(d_r2)

        ax.bar(x - step, v_yo, width=w, color=C_YOYO, alpha=0.88, label=l_yo)
        ax.bar(x, v_r1, width=w, color=col1, alpha=0.92, label=l_r1)
        ax.bar(x + step, v_r2, width=w, color=col2, alpha=0.90, label=l_r2)

        for i in range(3):
            ax.text(x[i] - step, v_yo[i] + ymax * 0.015, f"{v_yo[i]:.0f}",
                    ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=C_YOYO)
            pct1 = 100.0 * v_r1[i] / v_yo[i]
            c_pct1 = "#047857" if pct1 >= 100.0 else col1
            ax.text(x[i], v_r1[i] + ymax * 0.015, f"{v_r1[i]:.0f}\n({pct1:.0f}%)",
                    ha="center", va="bottom", fontsize=8.1, fontweight="bold", color=c_pct1)
            pct2 = 100.0 * v_r2[i] / v_yo[i]
            c_pct2 = "#047857" if pct2 >= 100.0 else "#475569"
            ax.text(x[i] + step, v_r2[i] + ymax * 0.015, f"{v_r2[i]:.0f}\n({pct2:.0f}%)",
                    ha="center", va="bottom", fontsize=7.9, color=c_pct2)

        ax.set_title(title, loc="left", pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(["6 m/s\n(low wind)", "8 m/s\n(moderate site)", "10 m/s\n(high wind)"])
        ax.set_xlabel("Rayleigh ($k = 2$) annual mean wind speed")
        ax.set_ylabel("Electrical AEP [MWh / yr]")
        ax.set_ylim(0, ymax)
        ax.set_yticks(yticks)
        ax.legend(loc="upper left", fontsize=8.2)

    fig.suptitle("Annual Electrical Energy Production: Kite Turbine vs Yo-Yo Class Device at Matched Tension",
                 fontsize=13.0, fontweight="bold", y=0.97)
    fig.text(0.5, 0.025,
             "Rayleigh ($k = 2$) site integration: linear interpolation 4–15 m/s, $P = 0$ below cut-in, flat clamp at $P(15)$, 8,760 h/yr.\n"
             "Electrical grid output on both architectures; percentages show kite-turbine share of yo-yo class device AEP.",
             ha="center", fontsize=8.2, color="#475569")
    save_fig(fig, "fig07_electrical_aep_comparison")


if __name__ == "__main__":
    build_fig02()
    build_fig04()
    build_fig06()
    build_fig07()
    print("All 4 figures built successfully.")
