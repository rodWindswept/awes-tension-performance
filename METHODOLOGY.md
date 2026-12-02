# Methodology: Single-Line Tension Performance of Yo-Yo vs. Kite Turbine AWES

**Status:** Stage 1 Revised Draft (2026-12-02) — incorporates founder review feedback.
**Units:** SI throughout (`m`, `kg`, `s`, `N`, `W`, `rad/s`); angles reported in degrees at human interfaces.

---

## 1. Research Question & Common-Component Framing

Both pumping-cycle (yo-yo) airborne wind energy systems and tensile rotary power transmission (TRPT) kite turbines rely on a **single airborne main lifting line operating at tension $T_{\text{op}}$** terminating at a single airborne support point.

Treating that single tensioned lifting line—and the airborne kite hardware that produces it—as the **common component**, this study asks:

> Given a single lifting line operating at tension $T_{\text{op}}$ in wind speed $v_w$, how much net power $P_{\text{ground}}$ (and annual energy yield) is delivered at the ground station when that component is used to:
> **(A)** pull a tether off a ground winch drum in a repeating yo-yo pumping cycle, versus
> **(B)** suspend a **single** TRPT kite turbine (single-rotor or coaxially stacked multi-rotor column) from that single support point so its rotating blades continuously drive a ground-based generator?

The primary performance statistic is **ground-station specific power per unit operating tension**:

$$\psi_T \equiv \frac{P_{\text{ground}}}{T_{\text{op}}} \quad \left[\frac{\text{W}}{\text{N}} = \frac{\text{m}}{\text{s}}\right]$$

Dimensionally, $\psi_T$ is an **effective power-extraction velocity** along the main line. Comparing $\psi_T(T_{\text{op}}, v_w)$ across tensions, wind speeds, lifter types, tether alignment angles, and operational constraints exposes where each architecture outperforms the other and which physical limit governs the boundary.

### Key Geometric Trade-Off in the Common-Component Framing

Using the same lifting kite in Mode A vs. Mode B introduces a coupled **elevation-angle, trajectory-alignment, and line-tension trade-off** that this study will assess explicitly rather than fixing a single elevation angle:

- **Yo-yo pumping (Mode A)** favours a **flatter, more horizontal pull-out path** (typical elevation angle $\beta \approx 25^\circ\text{--}35^\circ$) because crosswind traction power scales with $\cos^3\beta$ and tether tension scales with $\cos^2\beta$.
- **Kite turbine support (Mode B)** balances two opposing geometric pulls:
  1. A **steeper tether alignment** ($\theta_{\text{lift}}$ higher, near the upper-altitude boundary of the yo-yo flight envelope) maximises vertical support per unit tension ($F_{\text{vert}} = T_{\text{lift}}\sin\theta_{\text{lift}}$), eliminates downwind excursion, and holds the turbine column cleanly aloft.
  2. A **tighter lifting line** (higher axial tension $T_{\text{lift}}$, achievable by letting a crosswind or rotating lifter operate at a somewhat flatter elevation where $\cos^2\beta$ is larger) directly increases axial tension through the TRPT column, which **improves torque transmission capacity and torsional collapse margin** ($\tau_{\text{cap}} \propto T_{\text{axial}} R^2 / L$ and $GJ \propto T_{\text{axial}}$).
- Consequently, we explicitly sweep and optimise the **elevation-angle & trajectory alignment trade-off** for kite-turbine lift support—coupling the crosswind lifter's $(1-f)^2\cos^2\beta$ tension law directly to the TRPT column's vertical lift balance, torque capacity, and torsional collapse margin—in both the matched-tension and matched-hardware comparisons.

---

## 2. Lifter Hardware Parity: Four Benchmark Lineages

To avoid an unfair comparison between a high-speed crosswind yo-yo wing and a low-lift static kite, we evaluate **four airborne lifter classes**, including direct hardware-for-hardware comparisons where the **exact same airborne dynamics** serve either mode:

| Class | Hardware / Literature Lineage | Mode A: Yo-Yo Pumping | Mode B: Kite Turbine Lifter |
|---|---|---|---|
| **I. Soft-Wing Single Kite** | **Kitepower** (TU Delft V3 / Hydra-20 / Hawk 30 kW / Falcon 100 kW; Enevate B.V., bankrupt Oct 2026) and **SkySails Power** (30 m² prototype / PN-14 Venyo; insolvent Dec 2025) | Crosswind figure-8 reel-out + depowered reel-in on winch drum | Same soft kite held at fixed tether length (orbiting or trimmed lifter) supporting a single-column TRPT turbine — evaluating a practical second life for existing hardware |
| **II. Rigid-Wing Single Aircraft** | **Ampyx Power → Mozaero / Reinhart Paelinck** lineage (AP-2 20 kW, AP-3 150–200 kW / 42 kN, AP-4 2 MW roadmap) | Crosswind pumping cycles with aerodynamic retraction glide | Same rigid aircraft flying stationary crosswind loops ($\dot{r}=0$) at steeper elevation to generate continuous main-line tension for a kite turbine |
| **III. Twinned / Rotating-Blade Crosswind Lifter** | **University of Freiburg (Syscop / De Schutter, Leuthold, Paelinck, Diehl)** dual/multi-kite & rotary-kite pumping models + **AlphAnemo (ETH Zürich, Brouillon & Waibel)** rotating kite-carousel | Twinned pair / carousel of rotating wings cycling repeatedly through reel-out and reel-in phases | **Identical** rotating pair / carousel spinning in place ($\dot{r}=0$) near the upper-altitude envelope without downwind excursion, delivering continuous high-tension lift to the sky anchor of a kite turbine |
| **IV. Static Pilot / Lifter Kite (Baseline)** | Conventional single-line static lifter kite (baseline used in `KiteTurbineDynamics.jl` and Daisy field trials) | Not viable for crosswind yo-yo (included only as static reference) | Baseline passive lifter (no airborne actuators or control pod) |

### Key Physics Note on Stationary Spinning Lifters ($\dot{r} = 0$ vs. $\dot{r} > 0$, Coupled with Elevation Angle $\beta$)

In crosswind flight (Loyd 1980; Schmehl et al. 2013), apparent wind speed scales with reel-out factor $f = \dot{r} / (v_w \cos\beta)$ and elevation angle $\beta$ as $v_a \propto (1 - f) v_w \cos\beta \sqrt{1 + (L/D)^2}$, so main-line tension scales as:

$$T(f, \beta) \propto (1 - f)^2 \cos^2\beta$$

Holding the kite hardware fixed, switching from Loyd-optimal yo-yo reel-out ($f = 1/3$, flatter $\beta_{\text{yy}} \approx 30^\circ$) to a stationary spinning lifter ($f = 0$, steeper $\beta_{\text{kt}} \approx 55^\circ\text{--}70^\circ$) trades a **$9/4 = 2.25\times$ gain** from stopping reel-out against a **$(\cos\beta_{\text{kt}}/\cos\beta_{\text{yy}})^2$ elevation-angle reduction** (e.g., $0.44\times$ at $\beta_{\text{kt}}=60^\circ$ vs. $30^\circ$, or $0.16\times$ at $70^\circ$ vs. $30^\circ$). Both the **matched-tension** ($T_{\text{op}}$ fixed) and **matched-hardware** (same wing area $A$ operated at each mode's natural elevation angle) cuts will be reported.

---

## 3. Exact Tension Definitions & Mandatory Fairness Checks

### 3.1 Primary Matched Variable ($T_{\text{op}}$)
- **Yo-Yo (Mode A):** Rated/peak working traction tension $T_{\text{op}} = T_{\text{trac,max}}$ on the single main tether (the load that sizes the tether diameter, safety factor, winch drum, and ground anchor). We also record mean traction tension $T_{\text{trac,mean}} = T_{\text{trac,max}} / CF_f$ (using Fechner 2016 force crest factor $CF_f \approx 1.10\text{--}1.26$) and full-cycle mean tension.
- **Kite Turbine (Mode B):** Steady operating **lift-line tension** $T_{\text{op}} = T_{\text{lift}}$ between the lifter kite (or rotating-pair sky hub) and the sky anchor (`SkyAnchorNode`).

### 3.2 Mandatory Companion System-Level Metrics (No Apples-to-Oranges Omissions)
Every main result table and sensitivity check will explicitly report:
1. **Total ground-anchor load footprint:** In the kite turbine (`docs/agents/physics-topology.md`), only two points touch the ground: the **ground ring / PTO** (carrying TRPT axial tension = lift-chain component + rotor autogyro thrust) and the **backline ground anchor** (altitude limiter, light tension under normal operation). Reporting both $P_{\text{ground}} / T_{\text{lift}}$ and $P_{\text{ground}} / T_{\text{ground,total}}$ prevents any hidden-load criticism.
2. **Airborne mass & aerodynamic area:** Total flying mass (lifter + KCU + turbine rings/blades/tethers) and wing/blade planform and swept area.
3. **Operating altitude & wind shear (illustrated explicitly in Figure 2):** Yo-yo systems sweep a wide altitude band at lower average elevation angles (e.g., 150–450 m), whereas a kite turbine column operates below its steeper-angle lifter (whose height is set by the TRPT stack length and backline geometry). We will compare **both** at matched hub-height wind speed $v_w$ (pure physics comparison) **and** at realistic altitude-adjusted wind speeds using standard onshore ($p = 1/7$, $z_0 = 0.1\text{ m}$) and offshore ($p = 0.11$, $z_0 = 0.0002\text{ m}$) shear profiles.
4. **Tether fatigue, wear & replacement schedule (honest two-sided ledger):**
   - *Yo-yo wear drivers:* Continuous high-tension cyclic bending-over-sheave (CBOS) and drum-spooling cycles every 60–120 s (tether replacement accounts for ~48% of OPEX in Ampyx's roadmap, Kruijff & Ruiterkamp 2018), plus winch brake/clutch load and active energy-buffer cycling.
   - *Kite-turbine wear & replacement expectations:* Prior Windswept costings and cost-of-energy calculations explicitly budget for **annual (once-per-year) swap-out of the kite turbine rotor set and line set**. Key physical wear mechanisms are sustained axial/torsional line load (Dyneema SK78 creep/retensioning and multi-tether bending at ring guides) and continuous-RPM bearing duty at the airborne lift-bearing swivel and ground PTO head.
5. **Operational complexity (honest two-sided matrix):**
   - *Yo-yo complexity:* High-power reversible winch/drum/level-wind, active energy buffer (ultracapacitor/battery) to smooth pulsed power, high-bandwidth crosswind flight control, and autonomous launch/land of a single wing.
   - *Kite-turbine complexity:* Rigging, launch, and recovery of a multi-ring bladed tensile column beneath a lifting kite; maintaining positive lift-line preload during gusts and pitch-depower so the TRPT remains taut and coupled to ground generator damping; and ground PTO / backline management.

---

## 4. Parameter Sweep & Operating Space

- **Operating tension sweep ($T_{\text{op}}$):** Logarithmic grid from **$100\text{ N}$ to $200\text{ kN}$**, explicitly bracketing all reference systems:
  - Micro / Daisy field scale: $100\text{--}500\text{ N}$
  - `KiteTurbineDynamics.jl` validated 5 kW (`bankderate2`): $T_{\text{lift}} = 324.1\text{ N}$
  - TU Delft / Fechner Hydra-20 (20 kW): $F_{\max} = 8\text{ kN}$
  - SkySails prototype / PN-14 Venyo: $20\text{--}60+\text{ kN}$
  - Kitepower Falcon (100 kW): $T_{\text{op}} \approx 34.3\text{ kN}$ (3.5 t)
  - Ampyx / Mozaero AP-3 (150–200 kW): $T_{\text{op}} = 42\text{ kN}$
  - Utility scale (AP-4 / heavy single-line lifter class): $100\text{--}200\text{ kN}$
- **Wind speed sweep ($v_w$):** $4\text{ to }15\text{ m/s}$ (in $1\text{ m/s}$ steps).
- **Site wind distributions (for Annual Energy Production, AEP):** Three Rayleigh/Weibull ($k=2$) reference sites with mean wind speeds $6\text{ m/s}$ (low-wind inland), $8\text{ m/s}$ (good onshore / coastal), and $10\text{ m/s}$ (offshore / exposed island such as Isle of Lewis).

---

## 5. Mathematical Models & Ground-Station Boundary

### 5.1 Common Ground-Station Boundary
Both systems are evaluated at two identical checkpoints:
1. **Cycle-averaged mechanical shaft power** $P_{\text{mech}}$ at the ground PTO/winch shaft.
2. **Net continuous electrical power** $P_{\text{elec}}$ delivered to the grid/load terminals (after generator, power electronics, retraction motoring losses, and smoothing buffer losses where applicable).

### 5.2 Mode A — Yo-Yo Pumping Cycle Model
Built in three transparent fidelity tiers (so upper bounds and real-machine losses are never conflated):
1. **Ideal Loyd / Luchsinger analytical upper bound:** Crosswind traction at $v_{\text{out}} = \frac{1}{3}v_w\cos\beta$ with two-phase retraction factor (Loyd 1980; Luchsinger 2013).
2. **Quasi-steady physical pumping model (Fechner 2016; van der Vlugt et al. 2017; Schmehl et al. 2013):**
   - Elevation angle $\beta$, azimuth $\phi$, gravity $mg$, effective tether drag $C_{D,\text{eff}}^t \approx 0.31\, l\, (d / A_p)\, C_D^t$, and three-regime power curve (cubic below nominal wind → tension-limited linear regime → generator/winch-speed flat ceiling).
   - Full cycle efficiency decomposition (Fechner 2016, Ch. 3):
     - Duty cycle $D = \Delta t_{\text{out}} / (\Delta t_{\text{out}} + \Delta t_{\text{in}})$
     - Mechanical pumping efficiency $\eta_p = (E_{m,\text{out}} - E_{m,\text{in}}) / E_{m,\text{out}}$
     - Mechanical cycle efficiency $\eta_{\text{cyc}} = D \cdot \eta_p$
     - Coupled gross electrical efficiency (Fechner Eq. 3.26):
       $$\eta_{e,\text{gro}} = \frac{\eta_{e,\text{out}}\eta_{e,\text{in}}\eta_{\text{buf}} - 1 + \eta_p}{\eta_{e,\text{in}}\eta_{\text{buf}}\eta_p}$$
     - System auxiliaries $\eta_{\text{sys}}$ (brakes, spindle, cooling, KCU charging) and force crest factor $CF_f$.
   - **Twinned / rotating-pair extension (Freiburg / De Schutter et al. 2018, 2019; AlphAnemo):** Accounts for reduced main-tether sweep drag (main tether stationary/low-sweep while outer wings orbit), secondary bridle drag, and actuator-disk induction across the annular flight path.
3. **Empirical / published prototype validation points:** Every model curve is plotted directly against published system specs (Fechner Hydra-20, Kitepower Falcon 100 kW, SkySails 55 kW & PN-14, Ampyx AP-2/AP-3, De Schutter stacked OCP).

### 5.3 Mode B — Kite Turbine (TRPT) Model Anchored to `KiteTurbineDynamics.jl`
The kite-turbine load path follows `KiteTurbineDynamics.jl/docs/agents/physics-topology.md` exactly:

```text
Lifter (static or spinning pair) -> Lift Line (T_lift) -> Sky Anchor
  ├─ Backline -> Backline Ground Anchor (altitude limiter)
  └─ Cyan Line -> Lift Bearing (swivel) -> Lifting Bridles -> Main Rotor -> TRPT (single or stacked rotors) -> Ground Station (PTO)
```

**Governing physical constraints (Windswept Ontology Core v0.4.0):**
- **Lifter sizing & elevation-angle alignment (signed NR-026 baseline + coupled sweep):** Minimum vertical lift delivered at the lift bearing $F_{\text{vert}} \ge 1.5 \cdot m_{\text{airborne,net}} \cdot g$ (where $m_{\text{airborne,net}}$ excludes the self-supporting lifter kite), with $F_{\text{vert}} = T_{\text{lift}}\sin\theta_{\text{lift}}$. Rather than fixing $\theta_{\text{lift}} = 70^\circ$ (the KTD.jl 5 kW baseline), Stage 3–4 sweeps $\theta_{\text{lift}}$ explicitly to quantify the coupled trade-off: a tighter lifting line at lower $\theta_{\text{lift}}$ increases TRPT axial tension, torque transmission capacity, and torsional collapse margin, while higher $\theta_{\text{lift}}$ increases vertical support per unit tension.
- **Banked-rotor aerodynamics:** Disc model with $\cos(\text{bank})^{2.65}$ power derate (never bare disc, never expansion model).
- **Physical ceilings:**
  - Betz wind-normal ceiling: $P \le \frac{16}{27}\frac{1}{2}\rho A_{\text{swept}}\cos\gamma\, V^3$.
  - Glauert tilted-disc ceiling: $C_{p,\text{disc}} \le C_{p,\text{Glauert,max}}(\gamma)$.
  - Torsional stability: operating twist $\delta_{\text{op}} < \delta_{\text{peak}}$ and torque collapse margin $> 1.5$.
  - Structural ring buckling FoS $\ge 1.5$ (hard floor; campaign target $2.5$).
  - Taut-chain positive tension on all lines above the ground ring.
  - Blade tip speed $\le 120\text{ m/s}$.
- **Ground-station electrical conversion:** Continuous generator + inverter efficiency $\eta_{\text{elec,cont}} \approx 0.88\text{--}0.92$ (no retraction motoring round-trip penalty, no cycle-smoothing battery round-trip loss).

#### Kite Turbine Operating Regimes (Explicit Physics Note)
Because kite-turbine operating regimes have not been clearly documented as a unified map in previous Windswept publications, the paper will include a dedicated explanation of the five regimes governing a TRPT kite turbine under generator load law $\tau_{\text{gen}} = k_{\text{mppt}}\omega^2$:

1. **Cut-in / self-start & spin-up regime:** Below cut-in wind speed, aerodynamic starting torque on fixed-pitch blades cannot overcome generator preload, bearing friction, and TRPT drag; excessive initial $k_{\text{mppt}}$ causes a cold-start stall. Clean entry into generation requires either light initial generator load (soft-ramp engagement) or brief motoring spin-up.
2. **Low-torque, high-speed operating regime (primary design regime; low $k_{\text{mppt}}$, high $\omega$, $dP/dk > 0$):** On the hump-shaped $P(k_{\text{mppt}})$ curve, a target power below peak crosses at two points. The low-torque, high-speed crossing runs fast with low shaft torque and small helical twist, matching the TRPT's physical strength as a low-torque, high-speed transmission. **Binding constraints:** blade tip speed ($\le 120\text{ m/s}$), thrust-driven spacer-ring Euler buckling (FoS), and maintaining positive torsional collapse margin as load rises toward the torque peak. Blades must be sized so minimum power on this side stays at or below rated power without overspeeding.
3. **Peak-power / torsional-collapse cliff ($k \to k_{\text{peak}}$):** Increasing generator braking toward peak torque winds up the helical tether shaft. If shaft torque reaches the tension-dependent peak capacity $\tau_{\text{cap}}$ at critical twist $\delta_{\text{peak}}$, the TRPT crosses the torsional collapse cliff and winds up destructively (line crossing and structural failure).
4. **High-torque, low-speed operating regime (high $k_{\text{mppt}}$, low $\omega$, $dP/dk < 0$):** The second crossing of $P(k_{\text{mppt}})$ uses heavy generator braking and slow rotation, reducing rotor thrust at the cost of high shaft torque and large twist. While theoretically attractive for lower thrust, in tested TRPT ODE configurations this regime suffers severe ring-buckling/torsional-collapse coupling and has proven dynamically unreachable without stalling or collapsing.
5. **High-wind regulation, pitch-depower & survival regime:** Above rated wind speed (without active blade pitch), torque-only regulation risks either overspeed (low-torque, high-speed side) or collapse/stall (high-torque, low-speed side). Power spilling therefore uses **turbine rotor pitch depower**—paying out the backline to tilt the rotor plane out of the wind—under active tension gating so lift-line tension stays high and bridle decoupling cannot occur, followed by aerodynamic furling or landing of the lifter in storm winds.

**Current KTD.jl Anchors (Baseline Starting Point Only):**
1. **Validated 5 kW design (`bankderate2` island-3 winner, signed NR-008/010/018/026/037):** $P_{\text{mean}} = 5.309\text{ kW}$ mechanical, $m_{\text{airborne}} = 25.70\text{ kg}$ ($20.70\text{ kg}$ net of lifter), $T_{\text{lift}} = 324.1\text{ N}$, $\text{FoS} = 14.972$, collapse margin $2.03$, $L = 18.8\text{ m}$.
2. **Validated `ladder_v13_rerun_2026-10-20.csv`:** 5 kW passing across $L = 12\text{--}40\text{ m}$ ($5.57\text{--}6.42\text{ kW}$) and 7 kW passing at $L = 18.0\text{ m}$ ($8.33\text{ kW}$), while unoptimised single-column seeds at 10–50 kW stall or hit the torsional cliff.
3. **Field calibration anchor:** Daisy experimental measurements (Tulloch 2021 PhD; April-29 anchor in `KiteTurbineDynamics.jl`).

### 5.4 Scaling Single Kite Turbines to Large Single-Line Lifter Tensions ($1\text{ kN}$ to $200\text{ kN}$)
Because reference lifters such as the Kitepower Falcon ($34.3\text{ kN}$), SkySails PN-14, and Ampyx/Mozaero AP-3 ($42\text{ kN}$) are **single-line systems**, Mode B in this study is restricted strictly to a **single kite turbine column suspended from the single support point at the end of that single lifting line**.

To match the $1\text{ kN}$ to $200\text{ kN}$ lift-tension range without fabricating unverified extrapolations from the 5 kW point, Stage 3 requires **substantive upstream modelling and ODE validation work inside `KiteTurbineDynamics.jl`** across two single-column configurations:

1. **Single-rotor scaled TRPT column ($>10\text{ kW}$):** Optimise and ODE-verify larger single-rotor columns (ring radii, line counts, strut sizing, blade span) to identify honestly where torsional collapse, ring buckling FoS, and tip-speed limits bound a single rotor.
2. **Coaxial stacked multi-rotor kite turbine ($>10\text{ kW}$ per rotor, single lifting line):** Model and ODE-verify **stacked multi-rotor single-column configurations** (multiple $>10\text{ kW}$ rotors mounted along one shared TRPT tensile shaft suspended from the single sky anchor), explicitly accounting for cumulative shaft torque, progressive downward line-gauge/ring scaling, inter-rotor axial spacing and wake/induction interaction, torsional collapse margin at the bottommost (highest-torque) segment, and total airborne mass against the available $F_{\text{vert}} = T_{\text{lift}}\sin\theta_{\text{lift}}$.

Every high-tension Mode B operating point reported in the paper will be tagged explicitly by validation tier (`ODE-verified in KTD.jl` vs. `analytical upper bound / pending ODE convergence`) so limits found during KTD.jl development are reported transparently.

### 5.5 Out of Scope & Noted Future Extensions
- **Out of scope — Network-of-Networks architectures:** Multi-anchor / multi-column networked arrays suspending multiple independent kite turbines are explicitly excluded from this paper so the comparison stays strictly on a single lifting line and single airborne support point.
- **Future extension (out of scope for this paper) — Live variable rotor flight diameter:** Extending the single or stacked kite turbine so each rotor can **actively scale its flying diameter live during flight** (analogous to how the AlphAnemo system modulates its flight diameter in operation) could substantially reshape the power curve, torque-speed operating regime, and high-wind load shedding. This mechanism is noted as a dedicated follow-on investigation and is not modelled in the present study.

---

## 6. Sensitivity Audit & Paper Deliverables

Before drafting the manuscript (`paper/manuscript.md`), every crossover conclusion will undergo an adversarial sensitivity sweep over:
- Yo-yo $L/D$, retraction drag ratio, duty cycle, and winch speed limits;
- Lifter elevation angle $\beta$ / $\theta_{\text{lift}}$ (explicitly solving the coupled trade-off between flatter crosswind tension $\cos^2\beta$, vertical support $\sin\theta_{\text{lift}}$, and TRPT torque transmission / torsional collapse margin from a tighter lifting line) and lift-to-weight safety margin ($1.2\times$ vs. $1.5\times$ vs. $2.0\times$);
- Altitude-adjusted wind shear (same hub height vs. realistic operating altitudes for each system, onshore $p=1/7$ and offshore $p=0.11$);
- TRPT structural mass scaling, stacked-rotor wake derating, and generator efficiency;
- Tether fatigue life, creep/retensioning interval, and airborne turbine replacement interval.

### Planned Figures (`figures/`)
1. **Figure 1 — System Topology & Load-Path Comparison:** Side-by-side schematic of Mode A (Yo-Yo single-line winch) vs. Mode B (Stationary Spinning Lifter + single-support-point stacked TRPT Kite Turbine), showing the common tensioned lifting line and ground-anchor load paths.
2. **Figure 2 — Elevation-Angle Alignment & Altitude-Adjusted Wind Shear Diagram:** Dedicated explanatory diagram making visually explicit (a) the flatter yo-yo pull-out path vs. steeper kite-turbine tether alignment at the yo-yo's upper altitude boundary, and (b) the exact difference between the *matched hub-height wind* basis and the *realistic operating-altitude shear-adjusted* basis for each architecture.
3. **Figure 3 — Kite Turbine Operating Regimes Map:** Explanatory $P(k_{\text{mppt}})$ and torque-twist schematic illustrating cut-in/spin-up, the low-torque high-speed operating regime, the torsional collapse cliff, the high-torque low-speed operating regime, and pitch-depower regulation.
4. **Figure 4 — Ground-Station Net Power $P_{\text{ground}}$ vs. Operating Tension $T_{\text{op}}$:** Log-log curves across $100\text{ N}\text{--}200\text{ kN}$ at $v_w = 6, 8, 10, 12\text{ m/s}$ with published yo-yo hardware points (Hydra-20, SkySails, Kitepower Falcon, Ampyx/Mozaero AP-2/AP-3, Freiburg stacked) and ODE-verified KTD.jl single/stacked-rotor points overlaid.
5. **Figure 5 — Specific Power per Unit Tension $\psi_T = P_{\text{ground}} / T_{\text{op}}$ [W/N]:** Comparison across all four lifter classes (both matched-tension and matched-hardware cuts).
6. **Figure 6 — 2D Regime & Crossover Map ($T_{\text{op}}$ vs. $v_w$):** Contours of $P_{\text{TRPT}} / P_{\text{yo-yo}}$ showing the crossover boundary and governing bottlenecks (tether drag, winch limit, elevation cosine loss, tip speed, torsional collapse, ring buckling FoS).
7. **Figure 7 — Matched-Hardware Retrofit Case Studies:** Loss waterfalls for re-purposing (a) Kitepower Falcon ($34.3\text{ kN}$), (b) SkySails PN-14, (c) Ampyx/Mozaero AP-3 ($42\text{ kN}$), and (d) Freiburg/AlphAnemo rotating pair from yo-yo pumping to stationary single-line kite-turbine lifting.
8. **Figure 8 — System Footprint, AEP & Lifecycle Burden:** $P_{\text{ground}}$ vs. *total* ground-anchor tension and airborne mass, site-Weibull AEP (6, 8, 10 m/s mean), paired with the two-sided tether fatigue, creep, operational complexity, and maintenance table.
