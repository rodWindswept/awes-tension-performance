#!/usr/bin/env python3
"""
Build a self-contained 60 fps interactive HTML5 Canvas animator
(figures/awes_live_animator.html) directly from committed Stage 2 & Stage 6 CSVs
(zero hardcoded performance arrays).

Works both inline inside the Hermes desktop app (::preview) and standalone in
any web browser (ideal for live Zoom / IEA Task 48 screen-sharing).

Run:
    python3 figures/build_interactive_animator.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUT_HTML = REPO_ROOT / "figures" / "awes_live_animator.html"


def load_csv(name: str):
    with (DATA_DIR / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def extract_payload() -> dict:
    ws = load_csv("stage6_equal_share_wind_sweep.csv")
    yoyo = load_csv("stage2_yoyo_tension_envelope.csv")
    wake = load_csv("stage6_wake_audit_restamp.csv")
    aep = load_csv("stage6_aep_restamp.csv")

    # 1. Kite turbine frozen-hardware wind sweeps (4..15 m/s) for Falcon & PN-14, N=1..4
    kt = {"falcon": {}, "pn14": {}}
    for r in ws:
        lbl = r["label"]  # s6_falcon_r1_v10
        parts = lbl.split("_")
        rig = parts[1]
        n = int(parts[2][1:])
        v = float(r["v_wind_ms"])
        kt[rig].setdefault(str(n), []).append({
            "v": v,
            "p_elec": round(float(r["P_ode_elec_kW"]), 2),
            "p_mech": round(float(r["P_ode_mech_kW"]), 2),
            "psi_e": round(float(r["psi_T_ode_elec"]), 3),
            "omega": round(float(r["omega_hub_rads"]), 3),
            "v_tip": round(float(r["v_tip_ms"]), 2),
            "tsr": round(float(r["tsr"]), 2),
            "fos_teth": round(float(r["fos_tether_phys"]), 2),
            "fos_ring": round(float(r["fos_ring"]), 2),
            "tau_rat": round(float(r["tau_cap_ratio"]), 3),
            "twist": round(float(r["delta_alpha_deg"]), 1),
            "m_net": round(float(r["m_air_net_kg"]), 1),
            "clear": round(float(r["clearance_m"]), 1),
            "winch_kN": round(float(r["winch_T_el_N"]) / 1000.0, 2),
            "t_lift_kN": round(float(r["T_lift_N"]) / 1000.0, 3),
            "theta": float(r["theta_lift_deg"]),
        })
    for rig in kt:
        for n in kt[rig]:
            kt[rig][n].sort(key=lambda d: d["v"])

    # 2. Wake scale ratios relative to base85 (from fixed-blade stage6_wake_audit_restamp.csv)
    wake_mult = {"falcon": {"1": {"nowake": 1.0, "base85": 1.0, "strong70": 1.0}},
                 "pn14": {"1": {"nowake": 1.0, "base85": 1.0, "strong70": 1.0}}}
    by_lbl = {r["label"]: float(r["P_ode_elec_kW"]) for r in wake}
    for rig in ("falcon", "pn14"):
        for n in (2, 3, 4):
            base = by_lbl[f"{rig}_r{n}_base85"]
            wake_mult[rig][str(n)] = {
                "nowake": round(by_lbl[f"{rig}_r{n}_nowake"] / base, 4),
                "base85": 1.0,
                "strong70": round(by_lbl[f"{rig}_r{n}_strong70"] / base, 4),
            }

    # 3. Yo-yo Class I envelopes (35 kN for Falcon, 60 kN for PN-14)
    yy = {"falcon": [], "pn14": []}
    for rig, t_target in (("falcon", 35000.0), ("pn14", 60000.0)):
        pts = []
        for r in yoyo:
            if r["lifter_class"] == "I" and abs(float(r["t_op_target_N"]) - t_target) < 1e-3:
                pts.append({
                    "v": float(r["wind_ms"]),
                    "p_elec": round(float(r["p_elec_avg_W"]) / 1000.0, 2),
                    "psi_e": round(float(r["psi_t_target_elec_W_per_N"]), 3),
                    "duty": round(float(r["duty_cycle"]), 3),
                    "regime": r["regime"],
                })
        pts.sort(key=lambda d: d["v"])
        # Extrapolate smooth cubic down to 4 m/s using 6 m/s cubic point (exact AEP recipe)
        p6 = pts[0]
        for v_low in (4.0, 5.0):
            scale = (v_low / p6["v"]) ** 3
            pts.insert(0 if v_low == 4.0 else 1, {
                "v": v_low,
                "p_elec": round(p6["p_elec"] * scale, 2),
                "psi_e": round(p6["psi_e"] * scale, 3),
                "duty": p6["duty"],
                "regime": "cubic_I",
            })
        yy[rig] = pts

    # 4. Electrical AEP at 6 / 8 / 10 m/s
    aep_map = {}
    for r in aep:
        aep_map.setdefault(r["point"], {})[str(int(float(r["vmean"])))] = float(r["aep_mwh"])

    return {
        "kt": kt,
        "wake_mult": wake_mult,
        "yoyo": yy,
        "aep": aep_map,
        "meta": {
            "ktd_commit": "8bedc955",
            "falcon_t_kN": 34.335,
            "pn14_t_kN": 60.0,
        },
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>AWES Live Physics Animator — Yo-Yo vs Coaxial Kite Turbine (KTD 8bedc955)</title>
<style>
  :root {
    --fg: var(--foreground, #0f172a);
    --muted: var(--muted-foreground, #475569);
    --acc: var(--accent, #0072B2);
    --bdr: var(--border, #cbd5e1);
    --surface: var(--card, rgba(248, 250, 252, 0.92));
    --orange: #D55E00;
    --blue: #0072B2;
    --green: #009E73;
    --red: #b91c1c;
  }
  * { box-sizing: border-box; }
  body {
    color: var(--fg);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "DejaVu Sans", sans-serif;
    font-size: 13px;
    line-height: 1.35;
    padding: 4px 2px 8px 2px;
  }
  body.standalone {
    background: #f8fafc;
    max-width: 1060px;
    margin: 18px auto 28px auto;
    padding: 0 16px;
  }
  .standalone-hdr {
    display: none;
    justify-content: space-between;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 2px solid var(--blue);
  }
  body.standalone .standalone-hdr { display: flex; }
  .standalone-hdr h1 { margin: 0; font-size: 18px; color: #0f172a; }
  .standalone-links { display: flex; gap: 12px; font-size: 12.5px; font-weight: 600; }
  .standalone-links a { color: var(--blue); text-decoration: none; }
  .standalone-links a:hover { text-decoration: underline; }
  .toolbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    padding: 8px 10px;
    border: 1px solid var(--bdr);
    border-radius: 8px;
    background: var(--surface);
    margin-bottom: 8px;
  }
  .grp {
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .grp-lbl {
    font-size: 11px;
    font-weight: 700;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-right: 2px;
  }
  button {
    font: inherit;
    font-size: 12px;
    font-weight: 600;
    padding: 4px 9px;
    border-radius: 6px;
    border: 1px solid var(--bdr);
    background: transparent;
    color: var(--fg);
    cursor: pointer;
    transition: all 0.12s ease;
  }
  button:hover { border-color: var(--blue); }
  button.active {
    background: var(--blue);
    border-color: var(--blue);
    color: #ffffff;
  }
  button.play-btn {
    background: var(--green);
    border-color: var(--green);
    color: #ffffff;
    min-width: 82px;
  }
  button.play-btn.paused {
    background: var(--orange);
    border-color: var(--orange);
  }
  .slider-wrap {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    flex: 1 1 190px;
    min-width: 170px;
  }
  input[type="range"] {
    flex: 1;
    accent-color: var(--blue);
    cursor: pointer;
  }
  .wind-readout {
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    min-width: 68px;
    text-align: right;
    color: var(--blue);
  }
  .grid {
    display: grid;
    grid-template-columns: 1.12fr 1fr;
    gap: 8px;
    align-items: stretch;
  }
  @media (max-width: 720px) {
    .grid { grid-template-columns: 1fr; }
  }
  .panel {
    border: 1px solid var(--bdr);
    border-radius: 8px;
    background: var(--surface);
    padding: 8px 10px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .panel-title {
    font-size: 12px;
    font-weight: 700;
    color: var(--fg);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .badge {
    font-size: 11px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
    font-variant-numeric: tabular-nums;
  }
  .badge-kt { background: rgba(0, 158, 115, 0.16); color: #047857; }
  .badge-yy { background: rgba(213, 94, 0, 0.16); color: #9a3412; }
  canvas {
    width: 100%;
    display: block;
    border-radius: 6px;
  }
  .kpis {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 6px;
  }
  @media (max-width: 560px) {
    .kpis { grid-template-columns: repeat(2, 1fr); }
  }
  .kpi {
    border: 1px solid var(--bdr);
    border-radius: 6px;
    padding: 5px 7px;
    background: rgba(127, 127, 127, 0.04);
  }
  .kpi-k { font-size: 10px; color: var(--muted); font-weight: 600; }
  .kpi-v { font-size: 13.5px; font-weight: 800; font-variant-numeric: tabular-nums; margin-top: 1px; }
  .kpi-s { font-size: 10px; color: var(--muted); }
  .bars {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px 10px;
    margin-top: 2px;
  }
  .bar-row { display: flex; flex-direction: column; gap: 2px; }
  .bar-hdr { display: flex; justify-content: space-between; font-size: 10.5px; font-variant-numeric: tabular-nums; }
  .bar-trk { height: 7px; border-radius: 999px; background: rgba(148, 163, 184, 0.25); overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 999px; transition: width 0.08s linear; }
  .foot {
    font-size: 11px;
    color: var(--muted);
    margin-top: 4px;
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
  }
</style>
</head>
<body>

<div class="standalone-hdr">
  <h1>Single-Line AWES Tension Performance — Live Physics Explorer</h1>
  <div class="standalone-links">
    <a href="../paper/manuscript.pdf">Paper (PDF)</a>
    <a href="../slides/iea_task48_wp1_deck.pdf">IEA Task 48 Slides</a>
    <a href="https://github.com/rodWindswept/awes-tension-performance">GitHub Dataset</a>
    <a href="https://windswept.energy">windswept.energy</a>
  </div>
</div>

<div class="toolbar">
  <button id="playBtn" class="play-btn">⏸ Pause</button>
  <div class="slider-wrap">
    <span class="grp-lbl">Wind</span>
    <input id="windSlider" type="range" min="4.0" max="15.0" step="0.05" value="10.0" />
    <span id="windVal" class="wind-readout">10.0 m/s</span>
  </div>
  <div class="grp" id="rigGrp">
    <span class="grp-lbl">Rig</span>
    <button data-rig="falcon" class="active">Falcon 34 kN</button>
    <button data-rig="pn14">PN-14 60 kN</button>
  </div>
  <div class="grp" id="nGrp">
    <span class="grp-lbl">Rotors</span>
    <button data-n="1" class="active">N=1</button>
    <button data-n="2">N=2</button>
    <button data-n="3">N=3</button>
    <button data-n="4">N=4</button>
  </div>
  <div class="grp" id="wakeGrp">
    <span class="grp-lbl">Wake</span>
    <button data-wake="nowake">1.00</button>
    <button data-wake="base85" class="active">0.85</button>
    <button data-wake="strong70">0.70</button>
  </div>
</div>

<div class="grid">
  <div class="panel">
    <div class="panel-title">
      <span>Live Kinematics: Pulsed Yo-Yo vs Continuous Coaxial TRPT</span>
      <span id="phaseBadge" class="badge badge-kt">Continuous shaft</span>
    </div>
    <canvas id="physCanvas" data-h="380" style="height:380px;"></canvas>
  </div>

  <div class="panel">
    <div class="panel-title">
      <span>Live Electrical Power Race (4–15 m/s, Frozen Hardware)</span>
      <span id="ratioBadge" class="badge badge-yy">ψ_T ratio: 0.78×</span>
    </div>
    <canvas id="curveCanvas" data-h="218" style="height:218px;"></canvas>

    <div class="kpis">
      <div class="kpi"><div class="kpi-k">Kite Turbine P_e</div><div id="kPe" class="kpi-v" style="color:var(--blue)">53.1 kW</div><div id="kPsi" class="kpi-s">1.55 W/N</div></div>
      <div class="kpi"><div class="kpi-k">Yo-Yo Class I P_e</div><div id="kYy" class="kpi-v" style="color:var(--orange)">69.8 kW</div><div id="kYyPsi" class="kpi-s">1.99 W/N</div></div>
      <div class="kpi"><div class="kpi-k">Aloft Mass / Twist</div><div id="kMass" class="kpi-v">1,281 kg</div><div id="kTwist" class="kpi-s">Δα = 114.6°</div></div>
      <div class="kpi"><div class="kpi-k">AEP @ 8 m/s</div><div id="kAep" class="kpi-v" style="color:var(--green)">393 MWh/yr</div><div id="kAepPct" class="kpi-s">108% of yo-yo</div></div>
    </div>

    <div class="bars">
      <div class="bar-row">
        <div class="bar-hdr"><span>Tip speed (cap 72 m/s)</span><strong id="bTipTxt">46.0 m/s</strong></div>
        <div class="bar-trk"><div id="bTip" class="bar-fill" style="background:var(--blue);width:64%"></div></div>
      </div>
      <div class="bar-row">
        <div class="bar-hdr"><span>Tether FoS (floor 1.5)</span><strong id="bFosTxt">3.09</strong></div>
        <div class="bar-trk"><div id="bFos" class="bar-fill" style="background:var(--green);width:62%"></div></div>
      </div>
      <div class="bar-row">
        <div class="bar-hdr"><span>Torque collapse τ/τ_cap</span><strong id="bTauTxt">0.122</strong></div>
        <div class="bar-trk"><div id="bTau" class="bar-fill" style="background:var(--green);width:18%"></div></div>
      </div>
      <div class="bar-row">
        <div class="bar-hdr"><span>Shaft ω / Clearance</span><strong id="bOmTxt">3.25 rad/s · 32.6 m</strong></div>
        <div class="bar-trk"><div id="bOm" class="bar-fill" style="background:#0284c7;width:54%"></div></div>
      </div>
    </div>
  </div>
</div>

<div class="foot">
  <span>Data source: <strong>KiteTurbineDynamics.jl 8bedc955</strong> (96/96 ODE wind sweep + 18/18 fixed-blade wake + Stage 2 Class I yo-yo, zero sustained slack).</span>
  <span>Click any control or drag the wind slider to scrub live.</span>
</div>

<script>
if (window.self === window.top) {
  document.body.classList.add("standalone");
}
const DATA = __PAYLOAD_JSON__;

const state = {
  rig: "falcon",
  n: 1,
  wake: "base85",
  wind: 10.0,
  playing: true,
  windDir: 1,
  t: 0,
  rotorAngle: 0,
  yoyoPhase: 0,
  waveHistYy: [],
  waveHistKt: [],
};

function interpCurve(arr, v, fields) {
  if (v <= arr[0].v) return { ...arr[0] };
  if (v >= arr[arr.length - 1].v) return { ...arr[arr.length - 1] };
  for (let i = 0; i < arr.length - 1; i++) {
    const a = arr[i], b = arr[i + 1];
    if (v >= a.v && v <= b.v) {
      const f = (v - a.v) / (b.v - a.v);
      const out = { ...a, v };
      for (const k of fields) out[k] = a[k] + f * (b[k] - a[k]);
      return out;
    }
  }
  return { ...arr[0] };
}

const KT_FIELDS = ["p_elec", "p_mech", "psi_e", "omega", "v_tip", "tsr", "fos_teth", "fos_ring", "tau_rat", "twist", "m_net", "clear", "winch_kN"];
const YY_FIELDS = ["p_elec", "psi_e", "duty"];

function currentMetrics() {
  const arrKt = DATA.kt[state.rig][String(state.n)];
  const arrYy = DATA.yoyo[state.rig];
  const wm = DATA.wake_mult[state.rig][String(state.n)][state.wake];
  const kt = interpCurve(arrKt, state.wind, KT_FIELDS);
  kt.p_elec *= wm;
  kt.p_mech *= wm;
  kt.psi_e *= wm;
  kt.omega *= Math.cbrt(wm);
  kt.v_tip *= Math.cbrt(wm);
  const yy = interpCurve(arrYy, state.wind, YY_FIELDS);
  const ratio = kt.psi_e / Math.max(yy.psi_e, 1e-6);
  const aepKeyKt = `s6_${state.rig}_r${state.n}`;
  const aepKeyYy = state.rig === "falcon" ? "classI_35000N" : "classI_60000N";
  const aep8Kt = (DATA.aep[aepKeyKt]?.["8"] || 0) * wm;
  const aep8Yy = DATA.aep[aepKeyYy]?.["8"] || 1;
  return { kt, yy, ratio, wm, aep8Kt, aep8Yy };
}

// Wire controls
const playBtn = document.getElementById("playBtn");
const windSlider = document.getElementById("windSlider");
const windVal = document.getElementById("windVal");

playBtn.addEventListener("click", () => {
  state.playing = !state.playing;
  playBtn.textContent = state.playing ? "⏸ Pause" : "▶ Play";
  playBtn.classList.toggle("paused", !state.playing);
});
windSlider.addEventListener("input", (e) => {
  state.wind = parseFloat(e.target.value);
  state.playing = false;
  playBtn.textContent = "▶ Play";
  playBtn.classList.add("paused");
});
function bindGroup(id, key, isInt = false) {
  const el = document.getElementById(id);
  el.querySelectorAll("button").forEach(btn => {
    btn.addEventListener("click", () => {
      el.querySelectorAll("button").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const raw = btn.dataset[key];
      state[key] = isInt ? parseInt(raw, 10) : raw;
    });
  });
}
bindGroup("rigGrp", "rig");
bindGroup("nGrp", "n", true);
bindGroup("wakeGrp", "wake");

// Rock-solid HiDPI canvas sizing (fixed CSS height via data-h -> zero reflow loops!)
function prepCanvas(canvas) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(260, Math.floor(canvas.clientWidth || 420));
  const h = parseInt(canvas.dataset.h, 10);
  const targetW = Math.round(w * dpr);
  const targetH = Math.round(h * dpr);
  if (canvas.width !== targetW || canvas.height !== targetH) {
    canvas.width = targetW;
    canvas.height = targetH;
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w, h };
}

function getThemeColors() {
  const cs = getComputedStyle(document.body);
  return {
    fg: cs.getPropertyValue("--fg").trim() || "#0f172a",
    muted: cs.getPropertyValue("--muted").trim() || "#475569",
    bdr: cs.getPropertyValue("--bdr").trim() || "#cbd5e1",
  };
}

function drawPhysics(m) {
  const { ctx, w, h } = prepCanvas(document.getElementById("physCanvas"));
  const th = getThemeColors();
  ctx.clearRect(0, 0, w, h);

  const midY = h * 0.43;
  // Divider between Mode A (top) & Mode B (bottom)
  ctx.strokeStyle = th.bdr;
  ctx.setLineDash([4, 4]);
  ctx.beginPath(); ctx.moveTo(8, midY); ctx.lineTo(w - 8, midY); ctx.stroke();
  ctx.setLineDash([]);

  // === TOP ZONE: YO-YO CLASS DEVICE (pulsed cycle) ===
  const gndA = midY - 22;
  ctx.strokeStyle = th.muted; ctx.lineWidth = 1.6;
  ctx.beginPath(); ctx.moveTo(14, gndA); ctx.lineTo(w - 14, gndA); ctx.stroke();

  const drumX = 46, drumY = gndA - 10;
  const duty = m.yy.duty;
  const inTraction = state.yoyoPhase < duty;
  const ph = inTraction ? (state.yoyoPhase / duty) : ((state.yoyoPhase - duty) / Math.max(1 - duty, 0.05));

  // Kite position: traction figure-8 reel-out vs smooth upper return reel-in
  let kx, ky;
  if (inTraction) {
    const rFrac = 0.35 + 0.55 * ph;
    const baseX = drumX + rFrac * (w - 115);
    const baseY = gndA - 26 - rFrac * (midY - 76);
    const ang = ph * Math.PI * 4;
    kx = baseX + Math.sin(ang) * 18;
    ky = baseY + Math.sin(2 * ang) * 11;
  } else {
    const rFrac = 0.90 - 0.55 * ph;
    kx = drumX + rFrac * (w - 115);
    ky = gndA - 48 - rFrac * (midY - 82) - Math.sin(ph * Math.PI) * 14;
  }

  // Tether line
  ctx.strokeStyle = inTraction ? "#D55E00" : "#94a3b8";
  ctx.lineWidth = inTraction ? 2.6 : 1.5;
  if (!inTraction) ctx.setLineDash([5, 4]);
  ctx.beginPath(); ctx.moveTo(drumX, drumY); ctx.lineTo(kx, ky); ctx.stroke();
  ctx.setLineDash([]);

  // Drum spinning
  ctx.fillStyle = th.fg;
  ctx.beginPath(); ctx.arc(drumX, drumY, 10, 0, Math.PI * 2); ctx.fill();
  const drumAng = inTraction ? state.t * 5.0 : -state.t * 8.0;
  ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.moveTo(drumX - Math.cos(drumAng) * 7, drumY - Math.sin(drumAng) * 7);
  ctx.lineTo(drumX + Math.cos(drumAng) * 7, drumY + Math.sin(drumAng) * 7);
  ctx.stroke();

  // Kite marker
  ctx.fillStyle = inTraction ? "#D55E00" : "#64748b";
  ctx.beginPath();
  ctx.moveTo(kx, ky - 7); ctx.lineTo(kx + 8, ky + 5); ctx.lineTo(kx - 8, ky + 5); ctx.closePath();
  ctx.fill();

  // Instantaneous yo-yo power sample (pulsed!)
  const pYyInst = inTraction ? (m.yy.p_elec / Math.max(duty, 0.25)) * 1.12 : -m.yy.p_elec * 0.18;
  state.waveHistYy.push(pYyInst);
  state.waveHistKt.push(m.kt.p_elec);
  const maxHist = 115;
  if (state.waveHistYy.length > maxHist) { state.waveHistYy.shift(); state.waveHistKt.shift(); }

  ctx.fillStyle = th.fg; ctx.font = "bold 11px sans-serif";
  ctx.fillText("Yo-Yo Class Device (pulsed reel-out / reel-in)", 14, 16);
  ctx.fillStyle = inTraction ? "#D55E00" : "#64748b";
  ctx.font = "bold 10.5px sans-serif";
  ctx.fillText(inTraction ? `REEL-OUT (+${Math.round(pYyInst)} kW inst)` : `REEL-IN (${Math.round(pYyInst)} kW motoring)`, 14, 30);

  // === BOTTOM ZONE: COAXIAL TRPT KITE TURBINE (continuous shaft!) ===
  const gndB = h - 62;
  ctx.strokeStyle = th.muted; ctx.lineWidth = 1.6;
  ctx.beginPath(); ctx.moveTo(14, gndB); ctx.lineTo(w - 14, gndB); ctx.stroke();

  const ptoX = 46, ptoY = gndB - 8;
  const skyX = w * 0.49, skyY = gndB - 66;
  const backX = w * 0.78, backY = gndB;

  // Fixed-tether circling cone (+/- 7.5 deg around theta_lift)
  const conePhase = state.t * (1.8 + 0.12 * state.wind);
  const thMean = (m.kt.theta * Math.PI) / 180;
  const thNow = thMean + ((7.5 * Math.PI) / 180) * Math.sin(conePhase);
  const Lcone = Math.min(w * 0.28, (skyY - midY - 14) / Math.sin(thMean + 0.14));
  const k2x = skyX + Lcone * Math.cos(thNow) + 10 * Math.cos(conePhase);
  const k2y = skyY - Lcone * Math.sin(thNow);

  // Cone wedge tint
  const thHi = thMean + (7.5 * Math.PI) / 180;
  const thLo = thMean - (7.5 * Math.PI) / 180;
  ctx.fillStyle = "rgba(86, 180, 233, 0.15)";
  ctx.beginPath();
  ctx.moveTo(skyX, skyY);
  ctx.lineTo(skyX + Lcone * Math.cos(thLo), skyY - Lcone * Math.sin(thLo));
  ctx.lineTo(skyX + Lcone * Math.cos(thHi), skyY - Lcone * Math.sin(thHi));
  ctx.closePath(); ctx.fill();

  // Active-winch backline (taut!)
  ctx.strokeStyle = "#64748b"; ctx.lineWidth = 1.6; ctx.setLineDash([4, 3]);
  ctx.beginPath(); ctx.moveTo(skyX, skyY); ctx.lineTo(backX, backY); ctx.stroke();
  ctx.setLineDash([]);

  // Lifting line to circling kite
  ctx.strokeStyle = "#D55E00"; ctx.lineWidth = 2.5;
  ctx.beginPath(); ctx.moveTo(skyX, skyY); ctx.lineTo(k2x, k2y); ctx.stroke();
  ctx.fillStyle = "#D55E00";
  ctx.beginPath();
  ctx.moveTo(k2x, k2y - 6); ctx.lineTo(k2x + 7, k2y + 5); ctx.lineTo(k2x - 7, k2y + 5); ctx.closePath();
  ctx.fill();

  // Helical TRPT tether lines twisting visibly with exact ODE delta_alpha_deg!
  const dx = skyX - ptoX, dy = skyY - ptoY;
  const len = Math.hypot(dx, dy);
  const ux = dx / len, uy = dy / len;
  const nx = -uy, ny = ux;
  const twistRad = (m.kt.twist * Math.PI) / 180;

  for (let line = 0; line < 4; line++) {
    const phi0 = state.rotorAngle + (line * Math.PI) / 2;
    ctx.strokeStyle = line % 2 === 0 ? "#0f172a" : "#475569";
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    const segs = 24;
    for (let s = 0; s <= segs; s++) {
      const f = s / segs;
      const rShaft = 6 + 11 * Math.min(1, f / 0.55);
      const phi = phi0 - (1 - f) * twistRad * 0.65;
      const off = rShaft * Math.sin(phi);
      const px = ptoX + f * dx + off * nx;
      const py = ptoY + f * dy + off * ny;
      if (s === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();
  }

  // Draw N active spinning rotors (inboard knuckle rings + outboard blue blades!)
  const N = state.n;
  for (let r = 0; r < N; r++) {
    const f = 0.90 - r * 0.145;
    const cx = ptoX + f * dx, cy = ptoY + f * dy;
    const rTip = N === 1 ? 30 : N === 2 ? 25 : N === 3 ? 22 : 19.5;
    const bladeProj = rTip * Math.cos(state.rotorAngle + r * 0.35);
    const bladeProj2 = rTip * Math.cos(state.rotorAngle + r * 0.35 + Math.PI / 2);
    // Blade pair 1 & 2
    ctx.strokeStyle = "#0072B2"; ctx.lineWidth = 3.2; ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(cx - bladeProj * nx, cy - bladeProj * ny);
    ctx.lineTo(cx + bladeProj * nx, cy + bladeProj * ny);
    ctx.stroke();
    ctx.strokeStyle = "#56B4E9"; ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.moveTo(cx - bladeProj2 * nx, cy - bladeProj2 * ny);
    ctx.lineTo(cx + bladeProj2 * nx, cy + bladeProj2 * ny);
    ctx.stroke();
    // Hub ring core
    ctx.fillStyle = "#ffffff"; ctx.strokeStyle = "#0f172a"; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.arc(cx, cy, 4, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  }

  // PTO & Sky Anchor markers
  ctx.fillStyle = "#0072B2";
  ctx.fillRect(ptoX - 11, gndB - 14, 22, 14);
  ctx.fillStyle = "#ffffff"; ctx.strokeStyle = "#0f172a"; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(skyX, skyY, 5, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

  ctx.fillStyle = th.fg; ctx.font = "bold 11px sans-serif";
  ctx.fillText(`Kite Turbine (N=${N} coaxial TRPT, ω=${m.kt.omega.toFixed(2)} rad/s)`, 14, midY + 16);
  ctx.fillStyle = "#047857"; ctx.font = "bold 10.5px sans-serif";
  ctx.fillText(`CONTINUOUS (+${m.kt.p_elec.toFixed(1)} kW steady, Δα=${m.kt.twist.toFixed(0)}°)`, 14, midY + 30);

  // === BOTTOM LIVE POWER WAVEFORM STRIP (pulsed orange vs steady blue!) ===
  const wfY0 = h - 48, wfH = 40;
  ctx.fillStyle = "rgba(148, 163, 184, 0.08)";
  ctx.fillRect(14, wfY0, w - 28, wfH);
  ctx.strokeStyle = th.bdr; ctx.lineWidth = 1;
  ctx.strokeRect(14, wfY0, w - 28, wfH);

  const pScale = state.rig === "falcon" ? 230 : 320;
  const zeroY = wfY0 + wfH * 0.80;
  ctx.strokeStyle = th.muted; ctx.setLineDash([2, 3]);
  ctx.beginPath(); ctx.moveTo(14, zeroY); ctx.lineTo(w - 14, zeroY); ctx.stroke();
  ctx.setLineDash([]);

  function plotWave(arr, color, lw) {
    if (arr.length < 2) return;
    ctx.strokeStyle = color; ctx.lineWidth = lw;
    ctx.beginPath();
    for (let i = 0; i < arr.length; i++) {
      const px = 16 + (i / (maxHist - 1)) * (w - 32);
      const py = zeroY - (arr[i] / pScale) * (wfH * 0.72);
      if (i === 0) ctx.moveTo(px, Math.max(wfY0 + 2, Math.min(wfY0 + wfH - 2, py)));
      else ctx.lineTo(px, Math.max(wfY0 + 2, Math.min(wfY0 + wfH - 2, py)));
    }
    ctx.stroke();
  }
  plotWave(state.waveHistYy, "#D55E00", 1.8);
  plotWave(state.waveHistKt, "#0072B2", 2.3);
  ctx.fillStyle = th.muted; ctx.font = "9.5px sans-serif";
  ctx.fillText("Live output trace: pulsed yo-yo (orange) vs continuous kite turbine (blue)", 18, wfY0 + 10);
}

function drawCurves(m) {
  const { ctx, w, h } = prepCanvas(document.getElementById("curveCanvas"));
  const th = getThemeColors();
  ctx.clearRect(0, 0, w, h);

  const pad = { l: 42, r: 16, t: 14, b: 28 };
  const pw = w - pad.l - pad.r;
  const ph = h - pad.t - pad.b;
  const maxP = state.rig === "falcon" ? 205 : 245;

  const xOf = v => pad.l + ((v - 4) / 11) * pw;
  const yOf = p => pad.t + ph - (Math.min(p, maxP) / maxP) * ph;

  // Grid & ticks
  ctx.strokeStyle = th.bdr; ctx.lineWidth = 0.7;
  ctx.fillStyle = th.muted; ctx.font = "10px sans-serif";
  for (let p = 0; p <= maxP; p += 50) {
    const y = yOf(p);
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(w - pad.r, y); ctx.stroke();
    ctx.textAlign = "right";
    ctx.fillText(`${p}`, pad.l - 5, y + 3.5);
  }
  for (let v = 4; v <= 15; v += 2) {
    const x = xOf(v);
    ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
    ctx.textAlign = "center";
    ctx.fillText(`${v}`, x, h - 10);
  }
  ctx.textAlign = "center";
  ctx.fillText("Wind speed V [m/s]", pad.l + pw / 2, h - 1);
  ctx.save(); ctx.translate(11, pad.t + ph / 2); ctx.rotate(-Math.PI / 2);
  ctx.fillText("P_elec [kW]", 0, 0); ctx.restore();

  // Current wind vertical tracker line
  const xv = xOf(state.wind);
  ctx.strokeStyle = m.ratio >= 1.0 ? "rgba(0,158,115,0.45)" : "rgba(0,114,178,0.35)";
  ctx.lineWidth = 1.8; ctx.setLineDash([4, 3]);
  ctx.beginPath(); ctx.moveTo(xv, pad.t); ctx.lineTo(xv, pad.t + ph); ctx.stroke();
  ctx.setLineDash([]);

  // Yo-yo curve
  const arrYy = DATA.yoyo[state.rig];
  ctx.strokeStyle = "#D55E00"; ctx.lineWidth = 2.2; ctx.setLineDash([6, 3]);
  ctx.beginPath();
  arrYy.forEach((pt, i) => {
    const x = xOf(pt.v), y = yOf(pt.p_elec);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke(); ctx.setLineDash([]);

  // Kite turbine curve (scaled by selected wake factor)
  const arrKt = DATA.kt[state.rig][String(state.n)];
  const wm = m.wm;
  ctx.strokeStyle = "#0072B2"; ctx.lineWidth = 2.6;
  ctx.beginPath();
  arrKt.forEach((pt, i) => {
    const x = xOf(pt.v), y = yOf(pt.p_elec * wm);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // Glowing live cursors
  function drawDot(x, y, col) {
    ctx.fillStyle = col; ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(x, y, 5.5, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  }
  drawDot(xv, yOf(m.yy.p_elec), "#D55E00");
  drawDot(xv, yOf(m.kt.p_elec), m.ratio >= 1.0 ? "#009E73" : "#0072B2");

  // Legend
  ctx.textAlign = "left"; ctx.font = "bold 10px sans-serif";
  ctx.fillStyle = "#0072B2"; ctx.fillText(`— Kite turbine N=${state.n}`, pad.l + 8, pad.t + 14);
  ctx.fillStyle = "#D55E00"; ctx.fillText("- - Yo-yo Class I", pad.l + 8, pad.t + 27);
}

function updateDom(m) {
  windVal.textContent = `${state.wind.toFixed(1)} m/s`;
  windSlider.value = state.wind.toFixed(2);

  document.getElementById("kPe").textContent = `${m.kt.p_elec.toFixed(1)} kW`;
  document.getElementById("kPsi").textContent = `${m.kt.psi_e.toFixed(2)} W/N`;
  document.getElementById("kYy").textContent = `${m.yy.p_elec.toFixed(1)} kW`;
  document.getElementById("kYyPsi").textContent = `${m.yy.psi_e.toFixed(2)} W/N`;
  document.getElementById("kMass").textContent = `${Math.round(m.kt.m_net).toLocaleString()} kg`;
  document.getElementById("kTwist").textContent = `Δα = ${m.kt.twist.toFixed(1)}°`;
  document.getElementById("kAep").textContent = `${Math.round(m.aep8Kt)} MWh/yr`;
  document.getElementById("kAepPct").textContent = `${Math.round(100 * m.aep8Kt / m.aep8Yy)}% of yo-yo`;

  const rb = document.getElementById("ratioBadge");
  rb.textContent = `ψ_T ratio: ${m.ratio.toFixed(2)}×` + (m.ratio >= 1.0 ? " (KT leads)" : " (Yo-yo leads)");
  rb.className = "badge " + (m.ratio >= 1.0 ? "badge-kt" : "badge-yy");

  const pb = document.getElementById("phaseBadge");
  pb.textContent = `FoS_teth ${m.kt.fos_teth.toFixed(2)} · 0 slack`;

  // Live bars
  document.getElementById("bTipTxt").textContent = `${m.kt.v_tip.toFixed(1)} m/s`;
  document.getElementById("bTip").style.width = `${Math.min(100, (m.kt.v_tip / 72) * 100)}%`;
  document.getElementById("bTip").style.background = m.kt.v_tip > 68 ? "#E69F00" : "#0072B2";

  document.getElementById("bFosTxt").textContent = `${m.kt.fos_teth.toFixed(2)}`;
  document.getElementById("bFos").style.width = `${Math.min(100, (m.kt.fos_teth / 5.5) * 100)}%`;
  document.getElementById("bFos").style.background = m.kt.fos_teth < 2.2 ? "#D55E00" : "#009E73";

  document.getElementById("bTauTxt").textContent = `${m.kt.tau_rat.toFixed(3)}`;
  document.getElementById("bTau").style.width = `${Math.min(100, (m.kt.tau_rat / 0.67) * 100)}%`;

  document.getElementById("bOmTxt").textContent = `${m.kt.omega.toFixed(2)} rad/s · ${m.kt.clear.toFixed(1)} m`;
  document.getElementById("bOm").style.width = `${Math.min(100, (m.kt.omega / 6.5) * 100)}%`;
}

let lastTs = performance.now();
function tick(ts) {
  const dt = Math.min(0.05, (ts - lastTs) / 1000);
  lastTs = ts;
  state.t += dt;

  if (state.playing) {
    state.wind += state.windDir * dt * 0.55;
    if (state.wind >= 15.0) { state.wind = 15.0; state.windDir = -1; }
    if (state.wind <= 4.0)  { state.wind = 4.0;  state.windDir = 1; }
  }

  const m = currentMetrics();
  state.rotorAngle += m.kt.omega * dt * 1.35;
  state.yoyoPhase = (state.yoyoPhase + dt * 0.16) % 1.0;

  updateDom(m);
  drawPhysics(m);
  drawCurves(m);
  requestAnimationFrame(tick);
}
window.addEventListener("resize", () => {
  const m = currentMetrics();
  drawPhysics(m);
  drawCurves(m);
});
requestAnimationFrame(tick);
</script>
</body>
</html>
"""


def main() -> None:
    payload = extract_payload()
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", json.dumps(payload, separators=(",", ":")))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({len(html):,} bytes, zero hardcoded telemetry).")


if __name__ == "__main__":
    main()
