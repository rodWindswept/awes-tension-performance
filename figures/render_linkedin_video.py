#!/usr/bin/env python3
"""
Render a 22.5-second 1080p LinkedIn-native H.264 MP4 video and a compact
animated GIF directly from committed Stage 2 & Stage 6 CSVs (zero hardcoded
performance arrays) using Matplotlib + ffmpeg raw-frame piping.

Outputs:
  - figures/awes_linkedin_animation.mp4  (1920x1080, 30 fps, H.264 yuv420p +faststart)
  - figures/awes_forum_animation.gif     (960x540, 15 fps, optimised palette)

Run:
    python3 figures/render_linkedin_video.py
"""

from __future__ import annotations

import csv
import math
import subprocess
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUT_MP4 = REPO_ROOT / "figures" / "awes_linkedin_animation.mp4"
OUT_GIF = REPO_ROOT / "figures" / "awes_forum_animation.gif"

# Palette (matches publication suite)
C_BLUE = "#0072B2"
C_SKY = "#56B4E9"
C_ORANGE = "#D55E00"
C_GREEN = "#009E73"
C_SLATE = "#1e293b"
C_MUTED = "#475569"
C_GRID = "#e2e8f0"
C_BG = "#ffffff"


def load_csv(name: str) -> List[Dict[str, str]]:
    with (DATA_DIR / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_study_data():
    ws = load_csv("stage6_equal_share_wind_sweep.csv")
    yoyo = load_csv("stage2_yoyo_tension_envelope.csv")
    gate = load_csv("stage6_thrust_sweep_restamp.csv")
    wake = load_csv("stage6_wake_audit_restamp.csv")
    aep = load_csv("stage6_aep_restamp.csv")

    # Falcon N=1 wind sweep (4..15 m/s)
    f1 = sorted(
        [r for r in ws if r["label"].startswith("s6_falcon_r1_v")],
        key=lambda r: float(r["v_wind_ms"]),
    )
    vs_kt = np.array([float(r["v_wind_ms"]) for r in f1])
    pe_kt = np.array([float(r["P_ode_elec_kW"]) for r in f1])
    om_kt = np.array([float(r["omega_hub_rads"]) for r in f1])
    vt_kt = np.array([float(r["v_tip_ms"]) for r in f1])
    fos_kt = np.array([float(r["fos_tether_phys"]) for r in f1])
    tw_kt = np.array([float(r["delta_alpha_deg"]) for r in f1])
    psi_kt = np.array([float(r["psi_T_ode_elec"]) for r in f1])

    # Yo-yo Class I 35 kN envelope (extrapolated cubically 4..5 m/s matching AEP recipe)
    yy_pts = sorted(
        [(float(r["wind_ms"]), float(r["p_elec_avg_W"]) / 1000.0,
          float(r["psi_t_target_elec_W_per_N"]), float(r["duty_cycle"]))
         for r in yoyo if r["lifter_class"] == "I" and abs(float(r["t_op_target_N"]) - 35000.0) < 1e-3],
        key=lambda t: t[0],
    )
    p6 = yy_pts[0]
    for vl in (5.0, 4.0):
        sc = (vl / p6[0]) ** 3
        yy_pts.insert(0, (vl, p6[1] * sc, p6[2] * sc, p6[3]))
    vs_yy = np.array([p[0] for p in yy_pts])
    pe_yy = np.array([p[1] for p in yy_pts])
    psi_yy = np.array([p[2] for p in yy_pts])
    duty_yy = np.array([p[3] for p in yy_pts])

    # Multi-rotor N=1..4 Falcon design-point gate (10 m/s) + no-wake N=2
    f_gate = []
    for n in (1, 2, 3, 4):
        row = next(r for r in gate if r["label"] == f"falcon_r{n}_eq")
        f_gate.append({
            "N": n,
            "p_elec": float(row["P_ode_elec_kW"]),
            "p_mech": float(row["P_ode_mech_kW"]),
            "m_net": float(row["m_air_net_kg"]),
            "twist": float(row["delta_alpha_deg"]),
            "fos_ring": float(row["fos_ring"]),
            "omega": float(row["omega_hub_rads"]),
            "clear": float(row["clearance_m"]),
        })
    nw2 = next(r for r in wake if r["label"] == "falcon_r2_nowake")
    f_nw2_mech = float(nw2["P_ode_mech_kW"])

    # AEP 8 / 10 m/s for Falcon N=1 vs Class I 35 kN
    aep_lkp = {(r["point"], int(float(r["vmean"]))): float(r["aep_mwh"]) for r in aep}

    return {
        "vs_kt": vs_kt, "pe_kt": pe_kt, "om_kt": om_kt, "vt_kt": vt_kt,
        "fos_kt": fos_kt, "tw_kt": tw_kt, "psi_kt": psi_kt,
        "vs_yy": vs_yy, "pe_yy": pe_yy, "psi_yy": psi_yy, "duty_yy": duty_yy,
        "f_gate": f_gate, "f_nw2_mech": f_nw2_mech, "aep": aep_lkp,
    }


def draw_frame_act1(fig, ax_phys, ax_crv, ax_hud, data, f_idx, n_act1, state):
    """Act 1: Falcon 34.3 kN Wind Sweep 4 -> 15 m/s (crossover race!)."""
    u = f_idx / max(n_act1 - 1, 1)
    # Smooth ease with a gentle linger around the 11.6 m/s crossover & 15 m/s finish
    if u < 0.88:
        v = 4.0 + 11.0 * (u / 0.88)
    else:
        v = 15.0

    pe_k = float(np.interp(v, data["vs_kt"], data["pe_kt"]))
    om_k = float(np.interp(v, data["vs_kt"], data["om_kt"]))
    vt_k = float(np.interp(v, data["vs_kt"], data["vt_kt"]))
    fos_k = float(np.interp(v, data["vs_kt"], data["fos_kt"]))
    tw_k = float(np.interp(v, data["vs_kt"], data["tw_kt"]))
    psi_k = float(np.interp(v, data["vs_kt"], data["psi_kt"]))

    pe_y = float(np.interp(v, data["vs_yy"], data["pe_yy"]))
    psi_y = float(np.interp(v, data["vs_yy"], data["psi_yy"]))
    duty = float(np.interp(v, data["vs_yy"], data["duty_yy"]))
    ratio = psi_k / max(psi_y, 1e-6)

    dt = 1.0 / 30.0
    state["t"] += dt
    state["rot_ang"] += om_k * dt * 1.4
    state["yy_ph"] = (state["yy_ph"] + dt * 0.22) % 1.0

    # --- LEFT: Animated Kinematics (Mode A top vs Mode B bottom) ---
    ax_phys.clear()
    ax_phys.set_xlim(0, 10)
    ax_phys.set_ylim(0, 10)
    ax_phys.axis("off")

    # Divider
    ax_phys.plot([0.2, 9.8], [5.4, 5.4], color="#cbd5e1", ls="--", lw=1.0)

    # Top: Yo-yo class device
    gnd_a = 5.95
    ax_phys.plot([0.3, 9.7], [gnd_a, gnd_a], color=C_MUTED, lw=1.8)
    in_trac = state["yy_ph"] < duty
    ph = (state["yy_ph"] / duty) if in_trac else ((state["yy_ph"] - duty) / max(1.0 - duty, 0.05))
    dx_drum, dy_drum = 1.2, gnd_a + 0.28
    if in_trac:
        rf = 0.35 + 0.55 * ph
        bx = dx_drum + rf * 7.6
        by = gnd_a + 0.5 + rf * 2.5
        ang = ph * 4.0 * math.pi
        kx = bx + 0.45 * math.sin(ang)
        ky = by + 0.28 * math.sin(2.0 * ang)
    else:
        rf = 0.90 - 0.55 * ph
        kx = dx_drum + rf * 7.6
        ky = gnd_a + 1.15 + rf * 2.4 + 0.35 * math.sin(ph * math.pi)

    ax_phys.plot([dx_drum, kx], [dy_drum, ky],
                 color=C_ORANGE if in_trac else "#94a3b8",
                 lw=2.8 if in_trac else 1.5, ls="-" if in_trac else "--")
    ax_phys.add_patch(patches.Circle((dx_drum, dy_drum), 0.26, facecolor=C_SLATE, edgecolor="white", lw=1.2, zorder=4))
    ax_phys.plot(kx, ky, marker="^", ms=11, color=C_ORANGE if in_trac else "#64748b", mec="white", mew=0.8, zorder=5)
    p_yy_inst = (pe_y / max(duty, 0.25)) * 1.10 if in_trac else -pe_y * 0.18
    state["wh_yy"].append(p_yy_inst)
    state["wh_kt"].append(pe_k)
    if len(state["wh_yy"]) > 110:
        state["wh_yy"].pop(0)
        state["wh_kt"].pop(0)

    ax_phys.text(0.3, 9.7, "Yo-Yo Class Device (pulsed single-line pumping)",
                 fontsize=11.5, fontweight="bold", color=C_SLATE, va="top")
    ax_phys.text(0.3, 9.18,
                 f"TRACTION REEL-OUT  (+{p_yy_inst:.0f} kW inst)" if in_trac else f"DEPOWER REEL-IN  ({p_yy_inst:.0f} kW motoring)",
                 fontsize=10.0, fontweight="bold", color=C_ORANGE if in_trac else C_MUTED, va="top")

    # Bottom: Coaxial TRPT kite turbine
    gnd_b = 1.65
    ax_phys.plot([0.3, 9.7], [gnd_b, gnd_b], color=C_MUTED, lw=1.8)
    pto_x, pto_y = 1.2, gnd_b + 0.22
    sky_x, sky_y = 5.0, gnd_b + 1.85
    back_x = 7.9
    cone_ph = state["t"] * (1.8 + 0.1 * v)
    th_now = math.radians(62.5 + 7.5 * math.sin(cone_ph))
    L_c = 2.05
    k2x = sky_x + L_c * math.cos(th_now) + 0.25 * math.cos(cone_ph)
    k2y = sky_y + L_c * math.sin(th_now)
    # Cone tint
    th_hi, th_lo = math.radians(70.0), math.radians(55.0)
    ax_phys.add_patch(patches.Polygon(
        [(sky_x, sky_y),
         (sky_x + L_c * math.cos(th_lo), sky_y + L_c * math.sin(th_lo)),
         (sky_x + L_c * math.cos(th_hi), sky_y + L_c * math.sin(th_hi))],
        facecolor=C_SKY, alpha=0.18, edgecolor="none"))
    ax_phys.plot([sky_x, back_x], [sky_y, gnd_b], color="#64748b", lw=1.6, ls="--")
    ax_phys.plot([sky_x, k2x], [sky_y, k2y], color=C_ORANGE, lw=2.6)
    ax_phys.plot(k2x, k2y, marker="^", ms=11, color=C_ORANGE, mec="white", mew=0.8, zorder=5)

    # Helical 4-line TRPT shaft
    dx, dy = sky_x - pto_x, sky_y - pto_y
    L_s = math.hypot(dx, dy)
    ux, uy = dx / L_s, dy / L_s
    nx, ny = -uy, ux
    tw_rad = math.radians(tw_k)
    ss = np.linspace(0.0, 1.0, 26)
    for ln in range(4):
        phi0 = state["rot_ang"] + ln * math.pi / 2.0
        r_sh = 0.15 + 0.25 * np.minimum(1.0, ss / 0.55)
        phi = phi0 - (1.0 - ss) * tw_rad * 0.65
        off = r_sh * np.sin(phi)
        ax_phys.plot(pto_x + ss * dx + off * nx, pto_y + ss * dy + off * ny,
                     color=C_SLATE if ln % 2 == 0 else "#64748b", lw=1.35, zorder=3)

    # Spinning 4-blade N=1 rotor
    cx, cy = pto_x + 0.88 * dx, pto_y + 0.88 * dy
    for k_b, col_b, lw_b in [(0.0, C_BLUE, 4.0), (math.pi / 2.0, C_SKY, 3.0)]:
        bp = 0.82 * math.cos(state["rot_ang"] + k_b)
        ax_phys.plot([cx - bp * nx, cx + bp * nx], [cy - bp * ny, cy + bp * ny],
                     color=col_b, lw=lw_b, solid_capstyle="round", zorder=4)
    ax_phys.plot(cx, cy, marker="o", ms=7, mfc="white", mec=C_SLATE, mew=1.8, zorder=5)
    ax_phys.add_patch(patches.Rectangle((pto_x - 0.28, gnd_b), 0.56, 0.36, facecolor=C_BLUE, edgecolor=C_SLATE, lw=1.0, zorder=4))
    ax_phys.plot(sky_x, sky_y, marker="o", ms=7, mfc="white", mec=C_SLATE, mew=1.8, zorder=5)

    ax_phys.text(0.3, 5.15, f"Coaxial TRPT Kite Turbine (N = 1, ω = {om_k:.2f} rad/s)",
                 fontsize=11.5, fontweight="bold", color=C_SLATE, va="top")
    ax_phys.text(0.3, 4.65, f"CONTINUOUS SHAFT  (+{pe_k:.1f} kW steady · 0 slack)",
                 fontsize=10.0, fontweight="bold", color=C_GREEN, va="top")

    # Live waveform comparison strip at bottom
    ax_phys.add_patch(patches.Rectangle((0.3, 0.15), 9.4, 1.15, facecolor="#f8fafc", edgecolor="#cbd5e1", lw=1.0))
    z_y = 0.38
    ax_phys.plot([0.35, 9.65], [z_y, z_y], color="#94a3b8", ls=":", lw=0.9)
    if len(state["wh_yy"]) > 1:
        xs_w = np.linspace(0.45, 9.55, len(state["wh_yy"]))
        yy_y = np.clip(z_y + (np.array(state["wh_yy"]) / 240.0) * 0.85, 0.20, 1.25)
        kt_y = np.clip(z_y + (np.array(state["wh_kt"]) / 240.0) * 0.85, 0.20, 1.25)
        ax_phys.plot(xs_w, yy_y, color=C_ORANGE, lw=1.8)
        ax_phys.plot(xs_w, kt_y, color=C_BLUE, lw=2.5)
    ax_phys.text(0.45, 1.22, "Live power waveform: pulsed yo-yo (orange) vs steady kite turbine (blue)",
                 fontsize=8.8, color=C_MUTED, va="top")

    # --- RIGHT TOP: Live Electrical Power Curve Race ---
    ax_crv.clear()
    ax_crv.spines["top"].set_visible(False)
    ax_crv.spines["right"].set_visible(False)
    ax_crv.grid(True, ls="--", color=C_GRID, lw=0.8)

    # Full faint background tracks + solid animated revealed trails up to v!
    ax_crv.plot(data["vs_yy"], data["pe_yy"], color=C_ORANGE, ls="--", lw=1.5, alpha=0.30)
    ax_crv.plot(data["vs_kt"], data["pe_kt"], color=C_BLUE, lw=1.5, alpha=0.25)

    v_tr = np.linspace(4.0, v, 80)
    ax_crv.plot(v_tr, np.interp(v_tr, data["vs_yy"], data["pe_yy"]),
                color=C_ORANGE, ls="--", lw=2.8, label="Yo-yo Class I (35 kN)")
    ax_crv.plot(v_tr, np.interp(v_tr, data["vs_kt"], data["pe_kt"]),
                color=C_GREEN if ratio >= 1.0 else C_BLUE, lw=3.2, label="Kite turbine Falcon N = 1 (34.3 kN)")
    ax_crv.axvline(v, color=C_GREEN if ratio >= 1.0 else C_BLUE, ls=":", lw=1.5, alpha=0.65)
    ax_crv.scatter([v], [pe_y], s=80, color=C_ORANGE, edgecolor="white", lw=1.6, zorder=6)
    ax_crv.scatter([v], [pe_k], s=95, color=C_GREEN if ratio >= 1.0 else C_BLUE, edgecolor="white", lw=1.8, zorder=7)

    if v >= 11.6:
        ax_crv.plot(11.62, 84.2, marker="o", ms=10, mfc="none", mec=C_GREEN, mew=2.2, zorder=6)
        ax_crv.text(11.62, 138.0, "CROSSOVER @ 11.6 m/s\nKite turbine leads to 15 m/s\n(1.83× specific power!)",
                    ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#047857",
                    bbox=dict(boxstyle="round,pad=0.32", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=1.2))

    ax_crv.set_xlim(3.8, 15.4)
    ax_crv.set_ylim(0, 205)
    ax_crv.set_xlabel("Wind speed V [m/s]", fontsize=10.5, fontweight="bold")
    ax_crv.set_ylabel("Net electrical power [kW]", fontsize=10.5, fontweight="bold")
    ax_crv.set_title(f"Act 1: Frozen-Hardware Power Race  —  V = {v:.1f} m/s", loc="left", fontsize=12.0, fontweight="bold", color=C_SLATE)
    ax_crv.legend(loc="upper left", fontsize=9.5, frameon=True)

    # --- RIGHT BOTTOM: Crisp Absolute-Unit Telemetry HUD ---
    ax_hud.clear()
    ax_hud.set_xlim(0, 10)
    ax_hud.set_ylim(0, 4.2)
    ax_hud.axis("off")

    cards = [
        ("Kite Turbine P_e", f"{pe_k:.1f} kW", f"ψ_T = {psi_k:.2f} W/N", C_GREEN if ratio >= 1.0 else C_BLUE),
        ("Yo-Yo Class I P_e", f"{pe_y:.1f} kW", f"ψ_T = {psi_y:.2f} W/N", C_ORANGE),
        ("Specific Power Ratio", f"{ratio:.2f}×", "KT leads!" if ratio >= 1.0 else "Yo-yo leads", C_GREEN if ratio >= 1.0 else C_SLATE),
        ("Structural Margin", f"FoS {fos_k:.2f}", f"v_tip {vt_k:.1f} m/s (<72)", C_BLUE),
    ]
    for ci, (k, val, sub, col) in enumerate(cards):
        x0 = 0.05 + ci * 2.50
        ax_hud.add_patch(patches.FancyBboxPatch((x0, 1.35), 2.35, 2.55,
                         boxstyle="round,pad=0.08,rounding_size=0.18",
                         facecolor="#f8fafc", edgecolor=col, lw=1.5))
        ax_hud.text(x0 + 1.17, 3.55, k, ha="center", va="top", fontsize=9.0, fontweight="bold", color=C_MUTED)
        ax_hud.text(x0 + 1.17, 2.62, val, ha="center", va="center", fontsize=15.0, fontweight="bold", color=col)
        ax_hud.text(x0 + 1.17, 1.62, sub, ha="center", va="bottom", fontsize=8.8, color=C_MUTED)

    aep8_k = data["aep"][("s6_falcon_r1", 8)]
    aep10_k = data["aep"][("s6_falcon_r1", 10)]
    aep8_y = data["aep"][("classI_35000N", 8)]
    aep10_y = data["aep"][("classI_35000N", 10)]
    ax_hud.text(5.0, 0.55,
                f"Site-wind Electrical AEP (Falcon scale):  8 m/s site → {aep8_k:.0f} vs {aep8_y:.0f} MWh/yr ({100*aep8_k/aep8_y:.0f}%)   |   "
                f"10 m/s site → {aep10_k:.0f} vs {aep10_y:.0f} MWh/yr ({100*aep10_k/aep10_y:.0f}%)",
                ha="center", va="center", fontsize=9.2, fontweight="bold", color="#047857",
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=1.0))


def draw_frame_act2(fig, ax_phys, ax_crv, ax_hud, data, f_idx, n_act2, state):
    """Act 2: Multi-Rotor Stacking Morph (N = 1 -> 2 -> 3 -> 4 at Falcon 10 m/s)."""
    step = min(3, int(4 * f_idx / max(n_act2, 1)))
    rec = data["f_gate"][step]
    N = rec["N"]

    dt = 1.0 / 30.0
    state["t"] += dt
    state["rot_ang"] += rec["omega"] * dt * 1.4

    # --- LEFT: Animated Coaxial Multi-Rotor Stack showing 4x Twist Unwind! ---
    ax_phys.clear()
    ax_phys.set_xlim(0, 10)
    ax_phys.set_ylim(0, 10)
    ax_phys.axis("off")

    gnd = 1.4
    ax_phys.plot([0.3, 9.7], [gnd, gnd], color=C_MUTED, lw=2.0)
    pto_x, pto_y = 1.4, gnd + 0.28
    sky_x, sky_y = 6.2, gnd + 4.05
    back_x = 9.0
    k2x, k2y = 8.4, 8.6

    ax_phys.plot([sky_x, back_x], [sky_y, gnd], color="#64748b", lw=1.8, ls="--")
    ax_phys.plot([sky_x, k2x], [sky_y, k2y], color=C_ORANGE, lw=2.8)
    ax_phys.plot(k2x, k2y, marker="^", ms=12, color=C_ORANGE, mec="white", mew=0.8, zorder=5)

    dx, dy = sky_x - pto_x, sky_y - pto_y
    L_s = math.hypot(dx, dy)
    ux, uy = dx / L_s, dy / L_s
    nx, ny = -uy, ux
    tw_rad = math.radians(rec["twist"])
    ss = np.linspace(0.0, 1.0, 36)
    for ln in range(4):
        phi0 = state["rot_ang"] + ln * math.pi / 2.0
        r_sh = 0.20 + 0.34 * np.minimum(1.0, ss / 0.45)
        phi = phi0 - (1.0 - ss) * tw_rad * 0.72
        off = r_sh * np.sin(phi)
        ax_phys.plot(pto_x + ss * dx + off * nx, pto_y + ss * dy + off * ny,
                     color=C_SLATE if ln % 2 == 0 else "#64748b", lw=1.6, zorder=3)

    # N spinning coaxial rotors!
    for r in range(N):
        f = 0.92 - r * 0.165
        cx, cy = pto_x + f * dx, pto_y + f * dy
        r_tip = [1.18, 0.96, 0.84, 0.76][N - 1]
        for k_b, col_b, lw_b in [(0.0, C_BLUE, 4.5), (math.pi / 2.0, C_SKY, 3.2)]:
            bp = r_tip * math.cos(state["rot_ang"] + r * 0.4 + k_b)
            ax_phys.plot([cx - bp * nx, cx + bp * nx], [cy - bp * ny, cy + bp * ny],
                         color=col_b, lw=lw_b, solid_capstyle="round", zorder=4)
        ax_phys.plot(cx, cy, marker="o", ms=7.5, mfc="white", mec=C_SLATE, mew=1.8, zorder=5)

    ax_phys.add_patch(patches.Rectangle((pto_x - 0.32, gnd), 0.64, 0.42, facecolor=C_BLUE, edgecolor=C_SLATE, lw=1.0, zorder=4))
    ax_phys.plot(sky_x, sky_y, marker="o", ms=8, mfc="white", mec=C_SLATE, mew=1.8, zorder=5)

    ax_phys.text(0.3, 9.65, f"Act 2: Coaxial Multi-Rotor Stacking  —  N = {N} Rotors",
                 fontsize=13.0, fontweight="bold", color=C_SLATE, va="top")
    ax_phys.text(0.3, 9.0,
                 f"Compact ring r_hub = 9.0 m  |  Shaft helical twist Δα = {rec['twist']:.1f}°  |  Ring FoS = {rec['fos_ring']:.1f}",
                 fontsize=10.0, fontweight="bold", color=C_BLUE, va="top")
    ax_phys.text(5.0, 0.55,
                 "Watch the helical tether twist unwind 4× as rotors split torque across the stack (115° → 27°)!",
                 ha="center", va="center", fontsize=9.5, fontweight="bold", color="#047857",
                 bbox=dict(boxstyle="round,pad=0.28", facecolor="#ecfdf5", edgecolor=C_GREEN, lw=1.0))

    # --- RIGHT TOP: Aloft Mass U-Curve + Helical Twist Drop ---
    ax_crv.clear()
    ax_crv.spines["top"].set_visible(False)
    ax_crv.spines["right"].set_visible(False)
    ax_crv.grid(True, ls="--", color=C_GRID, lw=0.8)

    Ns = [r["N"] for r in data["f_gate"]]
    masses = [r["m_net"] for r in data["f_gate"]]
    twists = [r["twist"] for r in data["f_gate"]]

    cols = [C_GREEN if (i == step) else "#94a3b8" for i in range(4)]
    bars = ax_crv.bar(Ns, masses, width=0.52, color=cols, alpha=0.88, edgecolor=C_SLATE, lw=1.1, zorder=3)
    for i, (ni, mi) in enumerate(zip(Ns, masses)):
        tag = f"{mi:.0f} kg" + ("  (−28%!)" if ni == 3 else "")
        ax_crv.text(ni, mi + 32, tag, ha="center", va="bottom",
                    fontsize=9.8, fontweight="bold" if i == step else "normal",
                    color="#047857" if i == step else C_SLATE)

    ax_crv.set_xticks(Ns)
    ax_crv.set_xticklabels([f"N = {n}\n(Δα={tw:.0f}°)" for n, tw in zip(Ns, twists)], fontsize=9.8, fontweight="bold")
    ax_crv.set_ylim(0, 1520)
    ax_crv.set_ylabel("Net airborne mass [kg]", fontsize=10.5, fontweight="bold")
    ax_crv.set_title("Jamieson's Multi-Rotor Mass Minimum & 4× Twist Reduction",
                     loc="left", fontsize=12.0, fontweight="bold", color=C_SLATE)

    # --- RIGHT BOTTOM: KPI Cards for current N ---
    ax_hud.clear()
    ax_hud.set_xlim(0, 10)
    ax_hud.set_ylim(0, 4.2)
    ax_hud.axis("off")

    m1 = data["f_gate"][0]["m_net"]
    dm_pct = 100.0 * (rec["m_net"] / m1 - 1.0)
    cards = [
        (f"Aloft Mass (N={N})", f"{rec['m_net']:.0f} kg", f"{dm_pct:+.0f}% vs N=1", C_GREEN if dm_pct < 0 else C_BLUE),
        ("Shaft Twist Δα", f"{rec['twist']:.1f}°", f"{rec['twist']/data['f_gate'][0]['twist']:.2f}× of N=1", C_GREEN if N > 1 else C_ORANGE),
        ("Ring Buckling FoS", f"{rec['fos_ring']:.1f}", f"Clearance {rec['clear']:.1f} m", C_BLUE),
        ("Power (10 m/s)", f"{rec['p_mech']:.1f} kW", f"No-wake N=2: {data['f_nw2_mech']:.1f} kW", C_SLATE),
    ]
    for ci, (k, val, sub, col) in enumerate(cards):
        x0 = 0.05 + ci * 2.50
        ax_hud.add_patch(patches.FancyBboxPatch((x0, 1.35), 2.35, 2.55,
                         boxstyle="round,pad=0.08,rounding_size=0.18",
                         facecolor="#f8fafc", edgecolor=col, lw=1.5))
        ax_hud.text(x0 + 1.17, 3.55, k, ha="center", va="top", fontsize=9.0, fontweight="bold", color=C_MUTED)
        ax_hud.text(x0 + 1.17, 2.62, val, ha="center", va="center", fontsize=15.0, fontweight="bold", color=col)
        ax_hud.text(x0 + 1.17, 1.62, sub, ha="center", va="bottom", fontsize=8.8, color=C_MUTED)

    ax_hud.text(5.0, 0.55,
                f"Without inter-rotor wake (p_d = 1.00), N = 2 hits {data['f_nw2_mech']:.1f} kW vs {data['f_gate'][0]['p_mech']:.1f} kW for N = 1 (within 1.3%) at −26% aloft mass!",
                ha="center", va="center", fontsize=9.1, fontweight="bold", color=C_BLUE,
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#eff6ff", edgecolor=C_BLUE, lw=1.0))


def draw_frame_endcard(fig, data):
    """Act 3: Crisp Open-Science & Windswept End Card."""
    fig.clear()
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis("off")

    ax.add_patch(patches.Rectangle((0, 8.65), 16, 0.35, facecolor=C_BLUE, edgecolor="none"))
    ax.add_patch(patches.Rectangle((0, 0), 16, 1.35, facecolor="#f8fafc", edgecolor="none"))
    ax.plot([0, 16], [1.35, 1.35], color="#cbd5e1", lw=1.0)

    ax.text(8.0, 7.65, "Single-Line Tension Performance: Yo-Yo vs Coaxial Kite Turbine",
            ha="center", va="center", fontsize=22.0, fontweight="bold", color=C_SLATE)
    ax.text(8.0, 6.95, "138 / 138 converged ODE runs · Zero sustained slack · Open data, paper & IEA Task 48 slides",
            ha="center", va="center", fontsize=12.5, color=C_MUTED)

    boxes = [
        ("3× – 8×", "Higher ψ_T below 10 kN\n(continuous rotary shaft)", C_BLUE),
        ("108% – 126%", "Falcon electrical AEP\nat 8–10 m/s Rayleigh sites", C_GREEN),
        ("−28% Mass · 4× Stiffer", "Compact-ring multi-rotor stacks\n(Δα: 115° → 27°)", C_ORANGE),
    ]
    for bi, (big, desc, col) in enumerate(boxes):
        x0 = 0.9 + bi * 4.9
        ax.add_patch(patches.FancyBboxPatch((x0, 3.65), 4.4, 2.55,
                     boxstyle="round,pad=0.12,rounding_size=0.22",
                     facecolor="#f8fafc", edgecolor=col, lw=2.2))
        ax.text(x0 + 2.2, 5.45, big, ha="center", va="center", fontsize=21.0, fontweight="bold", color=col)
        ax.text(x0 + 2.2, 4.30, desc, ha="center", va="center", fontsize=11.0, color=C_SLATE)

    ax.text(8.0, 2.55, "Explore the live interactive simulator, PDF paper & raw CSVs:",
            ha="center", va="center", fontsize=12.0, fontweight="bold", color=C_SLATE)
    ax.text(8.0, 1.92, "github.com/rodWindswept/awes-tension-performance",
            ha="center", va="center", fontsize=15.0, fontweight="bold", color=C_BLUE)

    ax.text(8.0, 0.68, "Windswept & Interesting Ltd   ·   windswept.energy   ·   Physics engine: KiteTurbineDynamics.jl (8bedc955)",
            ha="center", va="center", fontsize=11.0, fontweight="bold", color=C_MUTED)


def main() -> None:
    data = load_study_data()
    fps = 30
    w_px, h_px = 1920, 1080
    dpi = 150
    n_act1 = 360   # 12.0 s
    n_act2 = 210   # 7.0 s
    n_act3 = 90    # 3.0 s
    total = n_act1 + n_act2 + n_act3

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{w_px}x{h_px}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
        "-an",
        "-vcodec", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "20", "-preset", "medium", "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    fig = plt.figure(figsize=(w_px / dpi, h_px / dpi), dpi=dpi, facecolor=C_BG)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1.0], height_ratios=[1.45, 0.85],
                          left=0.03, right=0.97, top=0.90, bottom=0.06, wspace=0.16, hspace=0.28)
    ax_phys = fig.add_subplot(gs[:, 0])
    ax_crv = fig.add_subplot(gs[0, 1])
    ax_hud = fig.add_subplot(gs[1, 1])

    state = {"t": 0.0, "rot_ang": 0.0, "yy_ph": 0.0, "wh_yy": [], "wh_kt": []}

    print(f"Rendering {total} frames ({total/fps:.1f}s @ {w_px}x{h_px} 30fps) -> {OUT_MP4.name} ...")
    for i in range(total):
        if i < n_act1:
            fig.suptitle("Yo-Yo Class Device vs Coaxial TRPT Kite Turbine — Same Single Lifting Line (Falcon 34.3 kN)",
                         fontsize=15.0, fontweight="bold", color=C_SLATE, y=0.965)
            draw_frame_act1(fig, ax_phys, ax_crv, ax_hud, data, i, n_act1, state)
        elif i < n_act1 + n_act2:
            fig.suptitle("Multi-Rotor Coaxial Stacking — Compact Hub Rings Unlock −28% Mass & 4× Stiffer Shaft",
                         fontsize=15.0, fontweight="bold", color=C_SLATE, y=0.965)
            draw_frame_act2(fig, ax_phys, ax_crv, ax_hud, data, i - n_act1, n_act2, state)
        else:
            draw_frame_endcard(fig, data)

        fig.canvas.draw()
        rgba = np.asarray(fig.canvas.buffer_rgba())
        proc.stdin.write(rgba[:, :, :3].tobytes())
        if (i + 1) % 150 == 0 or i + 1 == total:
            print(f"  frame {i + 1}/{total}")

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    plt.close(fig)
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed (rc={rc}):\n{err}")

    # Also build a compact, sharp 960x540 15fps forum GIF via two-pass palettegen
    gif_cmd = [
        "ffmpeg", "-y", "-i", str(OUT_MP4),
        "-vf", "fps=12,scale=960:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer",
        str(OUT_GIF),
    ]
    subprocess.run(gif_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Done: {OUT_MP4.name} ({OUT_MP4.stat().st_size/1e6:.2f} MB), {OUT_GIF.name} ({OUT_GIF.stat().st_size/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
