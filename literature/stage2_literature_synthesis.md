# Stage 2 Literature Synthesis: Pumping-Cycle AWES & Lifter Parity Benchmarks

**Date:** 2026-12-02
**Machine-readable dataset:** `literature/hardware_benchmarks.json`
**Units:** SI (`m`, `kg`, `s`, `N`, `W`, `rad/s`); angles in degrees.

---

## 1. Summary of Published Ground-Station Tension Performance ($\psi_T = P_{\text{ground}} / T_{\text{op}}$)

Across all published pumping-cycle (yo-yo) airborne wind energy demonstrators and commercial reference designs—spanning soft-wing kites ($3\text{--}60\text{ kN}$), rigid-wing aircraft ($1.8\text{--}200\text{ kN}$), and rotary/multi-kite systems—cycle-averaged electrical specific power per unit operating line tension clusters tightly around **$1.8\text{--}4.0\text{ W/N}$** (equivalent to an effective net reel-out speed of $1.8\text{--}4.0\text{ m/s}$ averaged over the full cycle after retraction, transition, and drivetrain losses):

| System | Class | $T_{\text{op}}$ (kN) | $P_{\text{ground}}$ (kW) | Basis | $\psi_T = P/T_{\text{op}}$ (W/N) | Provenance & Status |
|---|---|---:|---:|---|---:|---|
| **TU Delft V3 (20 kW)** | I (Soft LEI) | 3.14 | 5.7 | Mech avg at 7 m/s | **1.82** | Published — van der Vlugt et al. (2013/2014 Ch. 23) |
| **SkySails 55 kW Proto** | I (Ram-air) | 20.0 | 55.0 | Rated nominal | **2.75** | Published — Erhard & Strauch (2015); Soukka (2018) |
| **Kitepower Falcon** | I (Soft LEI) | 34.34 | 100.0 | Elec avg (80/20 cycle) | **2.91** | Published — Kitepower Falcon Product Summary PDF (Enevate B.V., bankrupt Oct 2026) |
| **SkySails PN-14 Venyo** | I (Ram-air) | *60.0* | 200.0 | Elec rated cycle | ***3.33*** | Power published (SkySails Windenergietage 2025); $T_{\text{op}}$ **inferred** (14 mm HMPE / Soukka 2018 60 kN pod) |
| **Ampyx AP-2 (OCP)** | II (Rigid) | 1.80 | 4.6 | Elec/mech avg OCP | **2.56** | Published — Licitra et al. (2019, *Energy*) |
| **Ampyx/Mozaero AP-3** | II (Rigid) | 42.0 (37.8 gust) | 150.0 | Elec rated at 15 m/s | **3.57** (3.97) | Published — Joshi, Schmehl & Kruijff (2024, *WES* 9:2195–2215) |
| **Ampyx AP-4 Roadmap** | II (Rigid) | *200.0* | 2000.0 | Elec rated (2 MW) | ***10.0*** | Power published (Kruijff & Ruiterkamp 2018); $T_{\text{op}}$ **inferred** high-wind ceiling |
| **Freiburg RAWES (3-wing)** | III (Rotary) | small demo | $\bar{\zeta}=4.6$ | Mech avg | see model | Published — De Schutter, Leuthold & Diehl (ECC 2018) |
| **Freiburg 2-Kite MAWES** | III (Rotary pair) | AP-2 pair | 51.7 | Mech Region II | see model | Published — Leuthold et al. (ECC 2018), $\zeta=16.5$, $\bar{f}_{\text{out}}=0.39$ |
| **AlphAnemo Dual-Kite** | III (Carousel) | small demo | 0.437 | Mech avg at 5.8 m/s | $\eta_p=81\%, \eta_{\text{cyc}}=45\%$ | Published — Waibel, Brouillon & Jones (IFAC WC 2026) |
| **KTD.jl 5 kW Anchor** | IV (TRPT + Static) | **0.3241** | **5.309** | Mech steady at 10.92 m/s | **16.38** | Signed — KTD.jl NR-008/NR-010 (commit `dd3cc6a`, 2026-10-08) |

### Why Yo-Yo $\psi_T$ Has a Fundamental Kinematic Ceiling
For any pumping-cycle AWES operating at line tension $T_{\text{out}} = T_{\text{op}}$ during reel-out, the **instantaneous mechanical reel-out power per unit tension** is identically the reel-out speed itself:
$$\frac{P_{\text{mech,out}}}{T_{\text{op}}} = v_{\text{out}} = f_{\text{out}}\, v_w \cos\beta_{\text{out}} \quad [\text{m/s} = \text{W/N}].$$
At the Loyd aerodynamic optimum ($f_{\text{out}} \approx 1/3$, $\beta_{\text{out}} \approx 30^\circ$), instantaneous reel-out $\psi_{T,\text{inst}} \approx 0.29\,v_w$ (e.g., $2.9\text{ W/N}$ at $10\text{ m/s}$). Once retraction time ($20\text{--}35\%$ of cycle), retraction energy ($\sim 10\text{--}25\%$ of traction energy), transition dead-time, and drivetrain + buffer losses ($\eta_{\text{DT}} \approx 0.75\text{--}0.80$) are deducted, **cycle-averaged electrical $\psi_T$ in cubic Region I is strictly bounded near $0.14\text{--}0.22\,v_w$**.

In **tension-capped Region II** (above the wind speed where $T_{\text{out}}$ hits $T_{\text{op}}$), the yo-yo winch raises reel-out factor $f_{\text{out}}$ above $1/3$ (up to $f_{\text{out}} \approx 0.50\text{--}0.68$, or $v_{\text{out}} \to v_{d,\max}$), allowing $\psi_T$ to climb linearly with $v_w$ up to $3.5\text{--}6.0\text{ W/N}$ at $12\text{--}15\text{ m/s}$ before hitting generator power or drum speed limits. This single identity ($P_{\text{out}}/T_{\text{op}} = v_{\text{out}}$) explains why every real yo-yo prototype—regardless of soft vs. rigid wing—lands between $1.8$ and $4.0\text{ W/N}$ at typical operating winds, whereas a continuous TRPT kite turbine decouples rotor tip speed from tether speed and achieves $16.38\text{ W/N}$ mechanical at 5 kW scale ($10.92\text{ m/s}$). Whether that advantage survives scale-up ($>10\text{ kW}$/rotor stacked columns) under realistic blade-mass and torsional-collapse limits is the central question Stage 3 will answer.

---

## 2. Class-by-Class Literature Grounding

### Class I — Soft-Wing Single Kite (Second-Life Commercial Case)
- **TU Delft / Kitepower V3 (25 m² flat / 19.75 m² projected):** Empirically measured across 87 consecutive cycles at Valkenburg (Schelbergen & Schmehl, TORQUE 2020): powered $C_L = 0.71, C_D = 0.14$ ($L/D_{\text{kite}} = 5.07$); depowered $C_L = 0.39, C_D = 0.07$; tether $C_{D,t} = 1.1$. Earlier 2011–2012 measurements (van der Vlugt et al. 2013/2014 Ch. 23) gave 320 kgf (3.14 kN) traction vs. 60 kgf (0.59 kN) retraction at 7 m/s with 4.0–5.7 kW mean mechanical power. Notably, Schelbergen & Schmehl (2020) showed that naive quasi-steady models require tuned drag ($C_{D,\text{out}} = 0.18, C_{D,\text{in}} = 0.12$) to absorb unmodelled turn/swing losses, and still exhibited $-26.4\%$ mean cycle power error driven largely by duty-cycle sensitivity.
- **Kitepower Falcon 100 kW:** Official product summary (Enevate B.V.) specifies 60–80 m² flat (47–62 m² projected) hybrid inflatable/fibreglass wing, 23 kg KCU V9, 3.5 t (34.34 kN) nominal tether pull, 350 m default Dyneema tether, 100 s cycle (+130 kW electrical for 80% reel-out, −20 kW electrical for 20% reel-in → 100 kW net), 450 MWh/yr output, 4000 h wing life. Commercial insolvency of Enevate B.V. (27 Oct 2026) makes repurposing existing Falcon hardware as a Mode B lifting kite a concrete second-life engineering question.
- **SkySails Power (55 kW prototype & SKS PN-14 Venyo):** Erhard & Strauch (2013, 2015) and Soukka (2018) document 20 kN traction on the 30–55 m² prototype (55 kW) and a 60 kN next-generation control pod. SkySails Power's October 2025 Windenergietage deck specifies the SKS PN-14 Venyo at up to 180 m² kite area, 800 m tether (14 mm), 200 m reference altitude, up to 200 kW rated cycle power, and up to 760 MWh/yr at 9 m/s Rayleigh wind (with pre-series field flights demonstrating 42 h uninterrupted at 62 kW avg across 4–23 m/s). SkySails Power GmbH filed preliminary insolvency on 9 Dec 2025.

### Class II — Rigid-Wing Single Aircraft (Ampyx Power → Mozaero)
- **AP-2 (3 m², 36.8 kg):** Licitra et al. (2019, *Energy*) validated a 6-DOF DAE optimal-control model ($T_{\max} = 1.8\text{ kN}$, $d_t = 2\text{ mm}$, $C_{D,t} = 1.2$), yielding 4.6 kW cycle-average power in 50 s cycles (closed-loop controller ~10% below optimal).
- **AP-3 (12 m², 475 kg prototype / 437 kg mass-model):** Continued by Mozaero since 2023 (Reinhart Paelinck; untethered flight Nov 2023). Joshi, Schmehl & Kruijff (2024, *WES* 9:2195–2215, Table 4) provide the complete open benchmark: $AR = 12$, $C_{L,\max} = 2.0$, $C_{L,C_{D,\min}} = 0.65$, $C_{D,\min} = 0.056$, $e = 0.60$, $F_{t,\max} = 42\text{ kN}$ ($\eta_{t,\text{gust}} = 0.90$), $\sigma_t = 0.7\text{ GPa}$ ($d_t = 8.74\text{ mm}$), $C_{D,t} = 1.2$, $P_{\text{rated}} = 150\text{ kW}$ electrical ($375\text{ kW}$ mechanical peak), $v_{d,\max} = 20\text{ m/s}$, $a_{d,\max} = 5\text{ m/s}^2$. Cut-in at 6 m/s (100 m ref), tether-force cap reached at 10 m/s, rated 150 kW reached at 15 m/s.
- **AP-4 Roadmap & Scaling Economics:** Kruijff & Ruiterkamp (2018) and Joshi, von Terzi & Schmehl (2025, *WES* 10:695–718) show that gravity penalises low-wind performance (raising cut-in and rated speeds as wings scale up) while assisting dive/glide retraction, and that **tether replacement accounts for 48% of total OPEX** in AP-4 (with lifetime OPEX equal to or exceeding CAPEX in Joshi et al. 2025).

### Class III — Twinned / Rotating-Blade Crosswind Lifter (Freiburg Syscop & AlphAnemo)
- **Freiburg Syscop Pumping RAWES & Stacked Multi-Kite:** De Schutter, Leuthold & Diehl (ECC 2018) modelled a 3-wing rigid pumping rotary kite ($S_{\text{tot}} = 0.5625\text{ m}^2$, cut-in 5.4 m/s, mean harvesting factor $\bar{\zeta} = 4.6$). Leuthold et al. (ECC 2018) and De Schutter et al. (CDC 2019) showed that orbiting 2–3 wings on secondary tethers eliminates main-tether crosswind sweep drag, achieving $\zeta = 16.5$ and $P = 51.7\text{ kW}$ (Region II, $\bar{f}_{\text{out}} = 0.39$) for a dual AP-2 pair ($6\text{ m}^2$).
- **AlphAnemo / EPFL-ETH Centrifugally-Stiffened Carousel:** Waibel, Brouillon & Jones (IFAC WC 2026) simulated a cross-tethered dual-kite rotor ($S_{\text{tot}} = 0.72\text{ m}^2$, $m = 2.8\text{ kg}$) in pumping mode at ~60 m altitude ($\sim 5.8\text{ m/s}$ wind, $\beta_{\text{out}} = 55^\circ$, $\beta_{\text{in}} = 40^\circ$), achieving $\eta_p = 81\%$, $\eta_{\text{cyc}} = 45\%$, and $P_m = 0.437\text{ kW}$.
- **Stationary Lifter Parity ($f = 0$):** Operating the exact same rotating pair / carousel at zero reel-out ($f = 0$) removes main-tether sweep drag and reel-in dead time while exposing the fundamental elevation-angle trade-off: $T(0, \theta) \propto \cos^2\theta$ vs. $F_{\text{vert}} = T\sin\theta \propto \cos^2\theta\sin\theta$, which reaches maximum vertical lift at $\theta^* = \arctan(1/\sqrt{2}) \approx 35.26^\circ$ in the massless limit—directly linking flatter lifter trajectories to tighter lifting lines and stronger TRPT torsional collapse margins.

---

## 3. Tether Mechanics, Drivetrain Efficiency & Retraction Bounds

- **HMPE (Dyneema SK75/SK78) properties (Bosman et al. 2013/2014 Ch. 33):** $\rho_t = 970\text{ kg/m}^3$, braided engineering UTS $\approx 1.4\text{ GPa}$, recommended CBOS sheave ratio $D/d \ge 25$, sustained static load $<30\%$ UTS ($\text{FoS} \ge 3.3$) for creep control. Yo-yo tethers fail primarily by CBOS/drum-spooling fatigue; kite-turbine TRPT lines experience sustained axial-torsional creep and ring-guide bending, budgeted in Windswept's prior costings as an **annual (once-per-year) rotor-set and line-set replacement**.
- **Drivetrain & energy-buffer boundary (Joshi et al. 2024 Eqs. 31–35):** Yo-yo pumping requires double power-converter + energy-storage passage ($\eta_{\text{DT,yo-yo}} = \eta_{\text{gb}}\eta_{\text{gen}}(v/v_{\text{rated}})\eta_{\text{pc}}^2\eta_{\text{sto}} \approx 0.774$ at rated, applied inversely during motoring retraction: $P_{e,i} = P_{m,i}/\eta_{\text{DT}}$). Continuous shaft generation in Mode B avoids pulsed-power storage round-trip cycling ($\eta_{\text{DT,cont}} = \eta_{\text{gb}}\eta_{\text{gen}}\eta_{\text{pc}} \approx 0.857$ at rated).
- **Retraction strategy bounds (Skypull comparison; Luchsinger 2013):** Taut-tether climb-and-descend achieves ~43% cycle efficiency, taut full-rotation ~55%, and free-flight gliding reentry up to ~79% (with slack-to-taut coordination risk).
