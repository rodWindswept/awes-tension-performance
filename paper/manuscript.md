# Single-Line Tension Performance of Yo-Yo Class Devices and Coaxial Kite Turbines

**Author:** Rod Read (Windswept & Interesting Ltd)  
**Study Repository:** `awes-tension-performance` (physics engine `KiteTurbineDynamics.jl`, commit `8bedc955`)  
**Date:** December 2026  
**Units:** SI throughout (`m`, `kg`, `s`, `N`, `W`, `rad/s`); angles in degrees.

---

## Abstract

Pumping-cycle airborne wind energy systems (yo-yo class devices) and tensile rotary power transmission (TRPT) kite turbines share one structural bottleneck: a single main lifting line operating at tension $T_{\mathrm{op}}$ terminating at a single airborne support point. Treating that tensioned lifting line and its airborne kite as the common component, this study compares ground-station electrical power $P_{\mathrm{elec}}$, tension-normalised specific power $\psi_T \equiv P_{\mathrm{elec}} / T_{\mathrm{op}}$ $[\mathrm{W/N} = \mathrm{m/s}]$, and Rayleigh ($k = 2$) annual energy production (AEP) across tensions from $100\ \mathrm{N}$ to $200\ \mathrm{kN}$ and wind speeds from $4$ to $15\ \mathrm{m/s}$. We anchor the yo-yo baseline to published soft-wing, rigid-wing, and rotary demonstrators, and evaluate single- and multi-rotor ($N = 1\text{–}4$) coaxial kite turbines at two commercial second-life hardware points: the Kitepower Falcon ($T_{\mathrm{op}} = 34.335\ \mathrm{kN}$, $10\ \mathrm{m/s}$) and the SkySails PN-14 Venyo ($T_{\mathrm{op}} = 60.0\ \mathrm{kN}$, $12\ \mathrm{m/s}$). Every kite turbine result comes from converged dynamic ordinary differential equation (ODE) simulations (`138 / 138` runs passing with zero sustained line slack, frozen off-design hardware, and an active-winch backline).

Five quantitative findings govern the architectural trade-off:

1. **Cross-scale inversion:** At small tensions ($324\ \mathrm{N}$ to $10\ \mathrm{kN}$), continuous kite turbines deliver $\psi_T = 3.5\text{–}11.3\ \mathrm{W/N}$ ($3\times\text{–}8\times$ Class I yo-yo systems), because high shaft speed decouples aerodynamic harvest from tether reeling velocity. At utility scale ($34.3\text{–}60.0\ \mathrm{kN}$), yo-yo class devices lead at low and moderate winds ($6\text{–}10\ \mathrm{m/s}$), whereas the continuous cubic kite-turbine power curve crosses above the tension- and drum-capped yo-yo envelope near $11.6\ \mathrm{m/s}$ on the Falcon ($1.08\times$ at $12\ \mathrm{m/s}$, $1.83\times$ at $15\ \mathrm{m/s}$) and near $14.0\ \mathrm{m/s}$ on the PN-14 ($1.19\times$ at $15\ \mathrm{m/s}$).
2. **Site-wind AEP:** Under matched electrical grid-output accounting ($4\text{–}15\ \mathrm{m/s}$ linear interpolation, flat clamp above $15\ \mathrm{m/s}$), the Falcon $N = 1$ kite turbine generates $185.2$, $392.9$, and $609.8\ \mathrm{MWh/yr}$ at $6$, $8$, and $10\ \mathrm{m/s}$ Rayleigh mean wind, reaching $89\%$, $108\%$, and $126\%$ of a matched $35\ \mathrm{kN}$ Class I yo-yo device ($208.7 / 362.9 / 484.6\ \mathrm{MWh/yr}$). On the $60\ \mathrm{kN}$ PN-14, the $N = 1$ kite turbine delivers $219.9 / 464.9 / 720.3\ \mathrm{MWh/yr}$ ($60\% / 73\% / 84\%$ of the $60\ \mathrm{kN}$ Class I yo-yo).
3. **Circling-lifter sky-anchor optimum:** Operating the same crosswind kite on a fixed-length tether ($\pm 7.5^\circ$ circling cone) yields a simultaneous maximum in cycle-mean vertical lift and minimum in vertical force ripple exactly $5^\circ$ below each rig's tension-cap knee: $\theta_{\mathrm{ctr}} = 62.5^\circ$ for the Falcon ($30.0\ \mathrm{kN}$, $12.0\%$ ripple) and $57.5^\circ$ for the PN-14 ($49.9\ \mathrm{kN}$, $14.5\%$ ripple).
4. **Ring-radius scaling and Jamieson's mass optimum:** Large hub rings ($r_{\mathrm{hub}} = 14.5\text{–}17.5\ \mathrm{m}$) cause $r_{\mathrm{hub}}^4$ spinning-tether drag and monotonic aloft mass growth ($2.08\text{–}3.98\ \mathrm{t}$ at $N = 4$). Shrinking the uniform hub ring to $9.0\ \mathrm{m}$ (Falcon) and $11.0\ \mathrm{m}$ (PN-14) eliminates $\approx 85\%$ of wide-bay tether drag and unlocks a genuine U-shaped aloft mass minimum: $-28\%$ at $N = 3$ on the Falcon ($1,281 \to 924\ \mathrm{kg}$) and $-12\%$ at $N = 2$ on the PN-14 ($1,737 \to 1,527\ \mathrm{kg}$).
5. **Fixed-blade wake leverage and tip-speed margin:** Isolating wake inflow on frozen $p_d = 0.85$ blades bounds multi-rotor wake leverage to $\pm 10\text{–}13\%$. Without wake deficit ($p_d = 1.00$), $N = 2$ ($61.1\ \mathrm{kW}$ Falcon / $123.8\ \mathrm{kW}$ PN-14 mechanical) matches $N = 1$ ($61.9 / 127.1\ \mathrm{kW}$) within $1.3\%\text{–}2.6\%$ while cutting aloft mass by $12\%\text{–}26\%$. Across the entire $4\text{–}15\ \mathrm{m/s}$ AEP band, 4-blade Option 3A turbines run at tip speed ratio $\lambda \approx 4.6$ ($v_{\mathrm{tip}} \le 69.4\ \mathrm{m/s}$), leaving a $72\text{–}82\ \mathrm{m/s}$ acoustic tip-speed cap non-binding ($< 0.6\%$ power sensitivity).

---

## 1. Introduction & Common-Component Framing

Airborne wind energy (AWE) literature compares ground-generation pumping systems (yo-yo class devices) and airborne-generation drag-mode aircraft at length, yet direct engineering comparisons between yo-yo class devices and tensile rotary power transmission (TRPT) kite turbines remain sparse. The two ground-generation concepts share an identical structural nucleus: a single tensioned lifting line operating at working tension $T_{\mathrm{op}}$, driven by a lifting kite flying crosswind paths aloft.

This study treats that single lifting line and its airborne kite as the **common component** and poses a direct question:

> Given a single lifting line operating at tension $T_{\mathrm{op}}$ in wind speed $V$, how much continuous ground-station electrical power $P_{\mathrm{elec}}$ and annual energy yield does it deliver when used to (A) pull a tether off a reversing ground winch drum in a repeating yo-yo cycle, versus (B) suspend a single coaxial TRPT kite turbine column ($N = 1\text{–}4$ rotors) from a sky anchor so its rotating blades drive a continuous ground-based generator?

The governing cross-architecture performance metric is **electrical specific power per unit operating tension**:

$$\psi_T \equiv \frac{P_{\mathrm{elec}}}{T_{\mathrm{op}}} \quad \left[\frac{\mathrm{W}}{\mathrm{N}} = \frac{\mathrm{m}}{\mathrm{s}}\right].$$

Dimensionally, $\psi_T$ is an effective power-extraction velocity along the main line. For any yo-yo class device reeling out at $T_{\mathrm{out}} = T_{\mathrm{op}}$, instantaneous mechanical specific power equals the reel-out speed itself ($P_{\mathrm{mech,out}} / T_{\mathrm{op}} = v_{\mathrm{out}}$). Continuous TRPT kite turbines break that kinematic tie: the main lifting line stays at fixed length ($v_{\mathrm{out}} = 0$) while the suspended rotor blades sweep the wind at tip speeds several times faster than $V$, transmitting torque continuously down a tensioned multi-tether shaft to a stationary ground power take-off (PTO).

![Figure 1: Matched-tension architecture comparison between a yo-yo class device and a coaxial TRPT kite turbine.](../figures/fig01_topology_loadpath.png)

**Figure 1** contrasts both load paths and power chains. Evaluating the same lifting kite in both roles also answers a practical industrial question following the recent insolvencies of SkySails Power GmbH (December 2025) and Enevate B.V. / Kitepower (October 2026): how effectively can existing soft-wing utility kites (such as the $34.3\ \mathrm{kN}$ Kitepower Falcon and $60\ \mathrm{kN}$ SkySails PN-14) serve a second life as stationary circling lifters supporting a TRPT kite turbine?

Multi-anchor networked arrays ("Network of Networks") are excluded so the comparison stays strictly on one lifting line and one airborne support point.

---

## 2. Methodology & Physics Models

### 2.1 Four Lifter Lineages and Published Hardware Benchmarks

We organise airborne lifters into four benchmark classes grounded in `literature/hardware_benchmarks.json`:

| Class | Hardware / Literature Lineage | Yo-Yo Class Device (Mode A) | Kite Turbine Lifter (Mode B) |
|---|---|---|---|
| **I. Soft-Wing Single Kite** | TU Delft V3 ($3.14\ \mathrm{kN}$), SkySails $55\ \mathrm{kW}$ ($20\ \mathrm{kN}$), Kitepower Falcon ($34.34\ \mathrm{kN}$), SkySails PN-14 Venyo ($60\ \mathrm{kN}$ inferred) | Crosswind figure-8 reel-out plus depowered reel-in on drum | Same kite flying fixed-length crosswind circles at sky anchor |
| **II. Rigid-Wing Aircraft** | Ampyx AP-2 ($1.8\ \mathrm{kN}$), Ampyx/Mozaero AP-3 ($42\ \mathrm{kN}$, $150\ \mathrm{kW}$), AP-4 roadmap ($200\ \mathrm{kN}$, $2\ \mathrm{MW}$) | Crosswind traction with aerodynamic glide retraction | Same aircraft orbiting at zero reel-out speed |
| **III. Twinned / Rotary Lifter** | Freiburg Syscop RAWES & dual AP-2 MAWES; AlphAnemo dual-kite carousel | Orbiting wings cycling reel-out and reel-in | Identical rotating pair spinning in place ($\dot{r} = 0$) |
| **IV. Static Lifter Kite** | Passive single-line lifter (`KiteTurbineDynamics.jl` $5\ \mathrm{kW}$ anchor, $324.1\ \mathrm{N}$) | Not viable for crosswind pumping | Passive lifter baseline with zero airborne actuators |

Both architectures share identical ground-station checkpoints: cycle-averaged mechanical shaft power $P_{\mathrm{mech}}$ and net continuous electrical grid power $P_{\mathrm{elec}}$. Following Joshi, Schmehl, and Kruijff (2024), the pulsed yo-yo drivetrain passes through a gearbox, generator, double power-converter stage, and energy-smoothing buffer ($\eta_{\mathrm{dt,rated}} = 0.95^4 \times 0.95 = 0.774$, applied inversely during motoring retraction). The continuous kite-turbine shaft eliminates pulsed-power buffer cycling and passes once through gearbox, generator, and grid-tie converter ($\eta_{\mathrm{dt,cont}} = 0.95^3 = 0.857$).

### 2.2 Yo-Yo Pumping Model and Kinematic Ceiling

The Stage 2 pumping model implements three fidelity tiers: (i) Loyd/Luchsinger upper bounds, (ii) a quasi-steady physical pumping cycle (Fechner 2016; Schelbergen & Schmehl 2020; Joshi et al. 2024) tracking elevation $\beta$, effective tether drag $C_{D,\mathrm{eff}}^t$, three power regimes (cubic Region I, tension-capped Region II, rated-power/drum-speed Region III), duty cycle $D$, pumping efficiency $\eta_p$, and drivetrain efficiency $\eta_{\mathrm{dt}}$, and (iii) direct empirical validation points from published hardware (`data/stage2_yoyo_benchmarks.csv`, `data/stage2_yoyo_tension_envelope.csv`).

Across all published yo-yo demonstrators spanning soft and rigid wings, cycle-averaged electrical $\psi_T$ clusters tightly between $1.8$ and $4.0\ \mathrm{W/N}$. In cubic Region I ($f_{\mathrm{out}} \approx 1/3$, $\beta_{\mathrm{out}} \approx 25\text{–}35^\circ$), deducting retraction duration ($20\text{–}35\%$ of cycle), retraction energy ($10\text{–}25\%$), and pulsed drivetrain losses bounds cycle-average electrical $\psi_T$ to $0.14\text{–}0.22\,V$. In tension-capped Region II, raising $f_{\mathrm{out}}$ toward $0.50\text{–}0.68$ lifts $\psi_T$ linearly with $V$ until drum speed or generator power caps the output flat in Region III.

### 2.3 Coaxial TRPT Kite Turbine Model and Verification Contract

All Stage 6 kite turbine results run in `KiteTurbineDynamics.jl` at commit `8bedc955` through one shared simulation harness (`simulations/run_stage3_ktd_campaign.jl`), guarded by a 112-assertion unit contract suite (`simulations/check_stage6_harness.jl`, 112/112 passing). Key physical and numerical rules enforced on every row:

1. **Load path and tension-only validity:** Lifter $\to$ Lifting Line ($T_{\mathrm{lift}}$) $\to$ Sky Anchor (restrained by an active-winch backline) $\to$ Swivel Lift Bearing $\to$ Lifting Bridles $\to$ Coaxial TRPT Stack ($N = 1\text{–}4$ rotors) $\to$ Ground PTO. Sustained line slack is a hard defect; every reported run verifies $n_{\mathrm{slack,max}} = 0$ across all four post-settle measurement chunks.
2. **Banked and tilted rotor aerodynamics:** All active rotors (topmost and stacked) use the measured fixed-chord BEM disc model multiplied by $\cos(\text{bank})^{2.65}\cos(\text{elev})^{2.65}$ for power and $\cos(\text{elev})^{2.0}$ for thrust (commit `16fb98f4` / `8bedc955`).
3. **Explicit fixed-tension equal-share thrust sizing:** At fixed lifting-line tension $T_{\mathrm{lift}}$, loop-centre elevation $\theta_{\mathrm{lift}}$, and shaft inclination $\gamma = 30^\circ$, the total axial rotor thrust budget is fixed identically across $N = 1\text{–}4$ by `fixed_tension_thrust_budget_N`, and divided equally ($T_{\mathrm{budget}} / N$) among the $N$ rotors via exact ring-anchored annulus inversion (`BEM.annulus_span_for_thrust`). No asymmetric `power_split` tuning is permitted, and line count is held uniform at $n_{\mathrm{lines}} = 4$ across $N = 1\text{–}4$.
4. **Strict off-design hardware freeze:** For every wind-curve sweep ($4\text{–}15\ \mathrm{m/s}$), rotor geometry, tether gauge (`tether_d`), spacer ring tube outer diameters (`Do_per_ring`), and generator load gain (`k_mppt`) are sized once at $V_{\mathrm{design}}$ and frozen identically across all 12 wind speeds.

### 2.4 Circling-Lifter Elevation Cone and Sky-Anchor Steadiness

Flying a soft-wing crosswind kite on a fixed-length tether ($v_{\mathrm{out}} = 0$) traces an elevation cone $\theta_{\mathrm{ctr}} \pm 7.5^\circ$ above the sky anchor. At the top of each loop, steeper elevation increases $\sin\theta$ while aerodynamic tension dips slightly below the structural cap ($T \propto \cos^2\theta$). At the bottom of the loop, tether tension hits $T_{\mathrm{cap}}$ while shallower $\sin\theta$ limits vertical support.

![Figure 2: Fixed-tether circling-lifter geometry and Stage 2 vertical-lift / force-ripple optimisation.](../figures/fig02_circling_cone_elevation.png)

Evaluating `data/stage2_lifter_elevation_tradeoff.csv` across $\pm 7.5^\circ$ and $\pm 10^\circ$ circling cones (**Figure 2**) reveals a clean design rule: the loop-centre angle maximising cycle-mean vertical lift $F_{\mathrm{vert}} = T(\theta)\sin\theta$ is **also** the angle minimising sky-anchor vertical force ripple, sitting exactly **$5^\circ$ below each rig's tension-cap knee**:

- **Kitepower Falcon at $10\ \mathrm{m/s}$ ($T_{\mathrm{cap}} = 34.335\ \mathrm{kN}$):** knee at $67.5^\circ$ $\to$ locked optimum **$\theta_{\mathrm{ctr}} = 62.5^\circ$** (mean $F_{\mathrm{vert}} = 29.96\ \mathrm{kN}$, ripple **$12.0\%$** versus $29.3\%$ at $65^\circ$, $T_{\min} = 31.49\ \mathrm{kN}$).
- **SkySails PN-14 at $12\ \mathrm{m/s}$ ($T_{\mathrm{cap}} = 60.0\ \mathrm{kN}$):** knee at $62.5^\circ$ $\to$ locked optimum **$\theta_{\mathrm{ctr}} = 57.5^\circ$** (mean $F_{\mathrm{vert}} = 49.91\ \mathrm{kN}$, ripple **$14.5\%$** versus $40.2\%$ at $62.5^\circ$, $T_{\min} = 56.13\ \mathrm{kN}$).

### 2.5 Operating Regimes, Blade-Count Surface, Auto-Tuned MPPT, and Settle Convergence

A kite turbine coupled to a quadratic generator load law $\tau_{\mathrm{gen}} = k_{\mathrm{mppt}}\omega^2$ ($P_{\mathrm{gen}} = k_{\mathrm{mppt}}\omega^3$) operates across five distinct physical regimes (**Figure 3b**): (1) cut-in and spin-up, (2) the primary **low-torque, high-speed operating regime** ($dP/dk > 0$, self-stabilising high shaft speed and low helical twist), (3) the net-power crest $\omega^*$, (4) the **high-torque, low-speed operating regime** and torsional collapse cliff (unreachable in dynamic ODE tests without stall or line crossing), and (5) high-wind pitch-depower via active backline payout.

![Figure 3: Measured KTD 8bedc955 blade-count Cp surface and five operating regimes with drag-aware auto-tuned MPPT.](../figures/fig03_operating_regimes_mppt.png)

Stage 6 uncovered two coupled numerical and physical effects illustrated in **Figure 3**:

1. **Blade-count $C_p$ surface and drag-aware `auto_tune_k_mppt`:** KTD's measured fixed-chord BEM surface (`src/bem.jl`, **Figure 3a**) shows 3-blade rotors peaking at $C_p = 0.309$ near $\lambda = 5.2$, whereas 4-blade rotors peak higher at **$C_p = 0.324$ near $\lambda = 4.2$**, and 6-blade rotors suffer severe over-solidity braking at high $\lambda$. Legacy sizing targeted $\lambda = 5.4$ without deducting spinning-tether drag, over-braking multi-rotor stacks toward stall. The Stage 6 harness auto-tunes $k_{\mathrm{auto}}$ by scanning $\omega \le \omega_{\mathrm{cap}}$ to maximise $P_{\mathrm{aero}}(\omega) - P_{\mathrm{drag,ODE}}(\omega)$ and setting $k_{\mathrm{auto}} = 0.75\, P_{\mathrm{net}}(\omega^*)/(\omega^*)^3$. Parking at $k_{\mathrm{margin}} = 0.75$ places every configuration cleanly in the low-torque, high-speed operating regime ($\lambda \approx 4.2\text{–}4.6$), retaining $97\text{–}99\%$ of net peak power while eliminating stall creep and lower-bay slack.
2. **Settle-drag gap and spin-up convergence:** KTD's default `settle_parasitic_drag_power` overstates rotational drag relative to the live ODE by $\approx 3\times$, initialising heavy 4-tonne multi-rotor stacks below half their true operating speed. Under a short $3\ \mathrm{s}$ relaxation window, an initial PN-14 $N = 4$ gate read $10.8\ \mathrm{kW}$ while still spinning up; allowing full convergence raised the exact same configuration to $57.5\ \mathrm{kW}$. Passing the live ODE rope-drag evaluator (`ode_rope_drag_power`) directly into `settle_to_operational_state` and replacing the fixed $3\ \mathrm{s}$ relax with adaptive $4\ \mathrm{s}$ convergence relaxation ($|\Delta\omega_{\mathrm{hub}}| / \omega_{\mathrm{hub}} < 0.005$, max $40\ \mathrm{s}$) drove measurement drift below $0.8\%$ across every design point and below $2.9\%$ across all 96 off-design wind rows.

---

## 3. Results

### 3.1 Cross-Scale Tension Ladder ($100\ \mathrm{N}$ to $200\ \mathrm{kN}$)

**Figure 5** maps electrical power $P_{\mathrm{elec}}$ and specific power $\psi_T$ across four decades of operating tension, combining Stage 2 yo-yo envelopes (Classes I–III at $10\ \mathrm{m/s}$), published rated hardware benchmarks, the Stage 3 ODE-verified KTD ladder ($324\ \mathrm{N}$ to $10\ \mathrm{kN}$ at $11\ \mathrm{m/s}$), and the locked Stage 6 Option 3A designs at $34.3\ \mathrm{kN}$ and $60.0\ \mathrm{kN}$.

![Figure 5: Cross-scale electrical power and tension-normalised specific power from 100 N to 200 kN.](../figures/fig05_tension_ladder_benchmarks.png)

A sharp scale transition separates the two architectures:

- **Small to medium tensions ($324\ \mathrm{N}\text{–}10\ \mathrm{kN}$):** Kite turbines dominate $\psi_T$ by **$3\times\text{–}8\times$** ($11.26\ \mathrm{W/N}$ at the $324\ \mathrm{N}$ validated $5\ \mathrm{kW}$ anchor; $8.39$, $5.82$, and $3.53\ \mathrm{W/N}$ at $1.5$, $4$, and $10\ \mathrm{kN}$). Small rings spin rapidly with low structural mass, extracting high swept-disc power per unit tether pull.
- **Utility tensions ($34.3\text{–}60.0\ \mathrm{kN}$):** Larger rotors rotate slower at fixed tip speed while spacer rings carry rising bending loads. At moderate design winds ($10\text{–}12\ \mathrm{m/s}$), kite turbine electrical $\psi_T$ settles at $1.55\ \mathrm{W/N}$ (Falcon $10\ \mathrm{m/s}$) and $1.82\ \mathrm{W/N}$ (PN-14 $12\ \mathrm{m/s}$), below Class I–II yo-yo systems ($2.0\text{–}3.6\ \mathrm{W/N}$). In strong wind ($15\ \mathrm{m/s}$), the continuous cubic kite-turbine harvest rebounds to **$5.28\ \mathrm{W/N}$** (Falcon) and **$3.56\ \mathrm{W/N}$** (PN-14), overtaking the tension- and drum-capped Class I yo-yo envelope.

### 3.2 Multi-Rotor Stacking: Ring Radius, Jamieson's Aloft Mass Optimum, and Wake Isolation

Under the uniform large hub rings initially tested ($r_{\mathrm{hub}} = 14.5\ \mathrm{m}, L = 125\ \mathrm{m}$ Falcon; $r_{\mathrm{hub}} = 17.5\ \mathrm{m}, L = 155\ \mathrm{m}$ PN-14), multi-rotor stacking suffered two severe penalties: wide-bay rotational tether drag ($\propto (N - 1)\,r_{\mathrm{hub}}^4$) depressed net shaft power, and heavy spacer rings caused net airborne mass to climb monotonically from $1,229$ to $2,081\ \mathrm{kg}$ (Falcon) and from $2,225$ to $3,982\ \mathrm{kg}$ (PN-14).

Shrinking the uniform hub ring to **Option 3A** ($r_{\mathrm{hub}} = 9.0\ \mathrm{m}, r_{\mathrm{bot}} = 4.5\ \mathrm{m}, L = 95\ \mathrm{m}$ Falcon; $r_{\mathrm{hub}} = 11.0\ \mathrm{m}, r_{\mathrm{bot}} = 4.4\ \mathrm{m}, L = 115\ \mathrm{m}$ PN-14; uniform $n_{\mathrm{lines}} = 4$) cuts harvest-cylinder tether drag by $\approx 85\%$ and transforms the mass curve (**Table 1**, **Figure 4**).

**Table 1: Verified Stage 6 Option 3A Design-Point Gate (`data/stage6_thrust_sweep_restamp.csv`, KTD `8bedc955`, 8/8 PASS, $n_{\mathrm{slack,max}} = 0$)**

| Rig & $N$ | $P_{\mathrm{mech}}$ [kW] | $P_{\mathrm{elec}}$ [kW] | $\psi_{T,\mathrm{elec}}$ [W/N] | $m_{\mathrm{air,net}}$ [kg] | Rings [kg] | Blades [kg] | Clear [m] | $\mathrm{FoS}_{\mathrm{teth}}$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Falcon $N = 1$ | **61.94** | **53.10** | 1.547 | 1,280.7 | 585.6 | 682.9 | 32.6 | 3.09 |
| Falcon $N = 2$ | 54.39 | 46.63 | 1.358 | 952.9 | 673.6 | 265.1 | 28.2 | 4.17 |
| Falcon $N = 3$ | 54.06 | 46.35 | 1.350 | **924.3** (−28%) | 760.8 | 149.3 | 19.9 | 2.57 |
| Falcon $N = 4$ | 53.17 | 45.58 | 1.328 | 968.6 | 850.8 | 103.7 | 11.5 | 2.95 |
| PN-14 $N = 1$ | **127.05** | **108.93** | 1.815 | 1,736.9 | 998.2 | 710.4 | 41.2 | 3.11 |
| PN-14 $N = 2$ | 112.43 | 96.40 | 1.607 | **1,527.4** (−12%) | 1,230.2 | 268.8 | 33.5 | 2.57 |
| PN-14 $N = 3$ | 106.01 | 90.89 | 1.515 | 1,586.0 | 1,407.8 | 149.8 | 24.0 | 2.61 |
| PN-14 $N = 4$ | 102.46 | 87.85 | 1.464 | 1,777.2 | 1,645.2 | 103.7 | 13.6 | 2.53 |

![Figure 4: Fixed-tension multi-rotor stacking: isolated wake leverage vs Jamieson's aloft mass optimum.](../figures/fig04_mass_optimum_and_wake_isolation.png)

**Jamieson's multi-rotor mass optimum genuinely emerges under compact rings.** Annulus blade mass falls steeply with rotor count ($683 \to 265 \to 149 \to 104\ \mathrm{kg}$ on the Falcon; $710 \to 269 \to 150 \to 104\ \mathrm{kg}$ on the PN-14) while lighter compact rings add modest increments per stage. Total net airborne mass drops by **$28\%$ at Falcon $N = 3$** ($924\ \mathrm{kg}$, raising specific power-to-mass by $+21\%$ over $N = 1$) and by **$12\%$ at PN-14 $N = 2$** ($1,527\ \mathrm{kg}$), while preserving $11.5\text{–}33.5\ \mathrm{m}$ ground clearance and $\mathrm{FoS}_{\mathrm{teth}} \ge 2.53$.

**Fixed-blade wake sensitivity (`data/stage6_wake_audit_restamp.csv`, 18/18 PASS, $n_{\mathrm{slack,max}} = 0$):** To measure wake leverage without allowing the rotor sizer to enlarge blades in compensation, we froze each $N = 2\text{–}4$ configuration's baseline ($p_d = 0.85$) physical blade geometry, ring beams, tether gauge, and $k_{\mathrm{mppt}}$, varying only the ODE wake blocking factor across `nowake` ($p_d = 1.00$), `base85` ($p_d = 0.85$), and `strong70` ($p_d = 0.70$).

**Table 2: Fixed-Blade Wake Isolation Sensitivity (`P_ode_mech_kW`, frozen baseline `p_d = 0.85` hardware)**

| Cell | `nowake` ($p_d = 1.00$) | `base85` ($p_d = 0.85$) | `strong70` ($p_d = 0.70$) | Leverage vs `base85` |
|---|---:|---:|---:|---|
| Falcon $N = 2$ | **61.13 kW** | 54.39 kW | 49.54 kW | $+12.4\%$ / $-8.9\%$ |
| Falcon $N = 3$ | 59.67 kW | 54.06 kW | 46.62 kW | $+10.4\%$ / $-13.8\%$ |
| Falcon $N = 4$ | 60.21 kW | 53.17 kW | 46.26 kW | $+13.3\%$ / $-13.0\%$ |
| PN-14 $N = 2$ | **123.78 kW** | 112.43 kW | 100.29 kW | $+10.1\%$ / $-10.8\%$ |
| PN-14 $N = 3$ | 118.74 kW | 106.01 kW | 93.04 kW | $+12.0\%$ / $-12.2\%$ |
| PN-14 $N = 4$ | 115.91 kW | 102.47 kW | 88.72 kW | $+13.1\%$ / $-13.4\%$ |

Two physical insights stand out in **Table 2** and **Figure 4**:

1. **Exact wake leverage is $\pm 10\%\text{–}13\%$** once blade geometry is held fixed, showing that inter-rotor induction modelling is the dominant aerodynamic uncertainty for coaxial multi-rotor columns.
2. **Without wake deficit ($p_d = 1.00$), $N = 2$ matches $N = 1$ almost identically** ($61.13$ vs $61.94\ \mathrm{kW}$ on the Falcon, $-1.3\%$; $123.78$ vs $127.05\ \mathrm{kW}$ on the PN-14, $-2.6\%$) while eliminating $26\%$ (Falcon) and $12\%$ (PN-14) of airborne mass. Under equal-share thrust sizing, $N = 1$ leads raw power solely because downstream wake deficit ($v_{\mathrm{local}} < V$) lowers power per unit thrust ($P / T \propto v_{\mathrm{local}}$), supplemented by modest residual wide-bay tether drag.

### 3.3 Frozen-Hardware Wind Curves ($4\text{–}15\ \mathrm{m/s}$), Tip-Speed Audit, and $\psi_T$ Crossover

All 8 Option 3A rungs ($N = 1\text{–}4$ on both Falcon and PN-14) flew the full $4\text{–}15\ \mathrm{m/s}$ wind sweep with frozen design-point hardware (`data/stage6_equal_share_wind_sweep.csv`, **96/96 PASS**, $n_{\mathrm{slack,max}} = 0$, max power drift $2.89\%$). Every rung operated smoothly across the entire band without cut-in stall or high-wind structural failure.

![Figure 6: Frozen-hardware electrical power curves (4–15 m/s) and tension-normalised psi_T crossover ratios.](../figures/fig06_power_curves_and_crossover.png)

**Figure 6a** compares electrical grid power against the Stage 2 Class I yo-yo envelopes ($35\ \mathrm{kN}$ and $60\ \mathrm{kN}$). Because the kite turbine retains cubic scaling $P \propto V^3$ across $4\text{–}15\ \mathrm{m/s}$ whereas the yo-yo class device transitions into tension-capped linear Region II and drum/power-capped Region III, the kite turbine crosses above the yo-yo curve near **$11.6\ \mathrm{m/s}$ on the Falcon** and **$14.0\ \mathrm{m/s}$ on the PN-14**.

**Table 3: Electrical Specific-Power Crossover Ratio $\psi_T(\text{kite turbine}) / \psi_T(\text{yo-yo class device})$ (`data/stage6_crossover_restamp.csv`)**

| Kite Turbine Rung | Matched Yo-Yo Class I | $8\ \mathrm{m/s}$ | $10\ \mathrm{m/s}$ | $12\ \mathrm{m/s}$ | $15\ \mathrm{m/s}$ |
|---|---|---:|---:|---:|---:|
| Falcon $N = 1$ ($34.3\ \mathrm{kN}$) | $35.0\ \mathrm{kN}$ | 0.583 | 0.776 | **1.081** | **1.829** |
| Falcon $N = 2$ (−26% mass) | $35.0\ \mathrm{kN}$ | 0.533 | 0.681 | 0.969 | **1.630** |
| Falcon $N = 3$ (−28% mass) | $35.0\ \mathrm{kN}$ | 0.522 | 0.677 | 0.940 | **1.594** |
| Falcon $N = 4$ (−24% mass) | $35.0\ \mathrm{kN}$ | 0.507 | 0.666 | 0.914 | **1.569** |
| PN-14 $N = 1$ ($60.0\ \mathrm{kN}$) | $60.0\ \mathrm{kN}$ | 0.400 | 0.515 | 0.714 | **1.188** |
| PN-14 $N = 2$ (−12% mass) | $60.0\ \mathrm{kN}$ | 0.354 | 0.455 | 0.632 | **1.047** |
| PN-14 $N = 3$ (−9% mass) | $60.0\ \mathrm{kN}$ | 0.336 | 0.431 | 0.595 | 0.990 |
| PN-14 $N = 4$ | $60.0\ \mathrm{kN}$ | 0.323 | 0.412 | 0.576 | 0.958 |

**Acoustic tip-speed cap audit (`data/stage6_tipcap_audit_restamp.csv`, 16/16 PASS, $n_{\mathrm{slack,max}} = 0$):** Testing $v_{\mathrm{tip,cap}} = 72$ versus $82\ \mathrm{m/s}$ at $12, 14, 15,$ and $17\ \mathrm{m/s}$ confirms that 4-blade Option 3A turbines track $\lambda \approx 4.6$, keeping peak blade tip speed at $v_{\mathrm{tip}} \le 69.4\ \mathrm{m/s}$ throughout $4\text{–}15\ \mathrm{m/s}$. Neither cap binds inside the AEP wind band ($< 0.3\%$ variance). Even at $17\ \mathrm{m/s}$, Falcon $N = 1$ ($265\ \mathrm{kW}$ elec, $\mathrm{FoS}_{\mathrm{teth}} = 2.10$) and PN-14 $N = 1$ ($312\ \mathrm{kW}$ elec, $\mathrm{FoS}_{\mathrm{teth}} = 2.69$) settle at $v_{\mathrm{tip}} = 77.5\text{–}78.8\ \mathrm{m/s}$ with $< 0.6\%$ sensitivity between the two cap settings.

### 3.4 Site-Wind Electrical Annual Energy Production (AEP)

We integrate electrical power curves over three Rayleigh ($k = 2$) reference wind sites ($6$, $8$, and $10\ \mathrm{m/s}$ annual mean wind) via `models/compute_stage5_aep_crossover.py` (linear interpolation across $4\text{–}15\ \mathrm{m/s}$, $P = 0$ below cut-in, flat clamp at $P(15)$, $8,760\ \mathrm{h/yr}$, identical for both architectures; verified byte-identical on re-run).

![Figure 7: Site-wind electrical AEP comparison at Falcon and PN-14 tension scales.](../figures/fig07_electrical_aep_comparison.png)

**Table 4: Electrical Annual Energy Production (`data/stage6_aep_restamp.csv`, Rayleigh $k = 2$, MWh/yr)**

| Architecture & Configuration | $T_{\mathrm{op}}$ [kN] | $6\ \mathrm{m/s}$ | $8\ \mathrm{m/s}$ | $10\ \mathrm{m/s}$ | Share of Yo-Yo ($6 / 8 / 10\ \mathrm{m/s}$) |
|---|---:|---:|---:|---:|---|
| **Yo-yo class device (`classI_35000N`)** | 35.0 | **208.7** | 362.9 | 484.6 | 100% / 100% / 100% |
| **Kite turbine, Falcon $N = 1$** ($1,281\ \mathrm{kg}$) | 34.3 | 185.2 | **392.9** | **609.8** | 89% / **108%** / **126%** |
| Kite turbine, Falcon $N = 2$ ($953\ \mathrm{kg}$) | 34.3 | 165.5 | 350.3 | **543.3** | 79% / 97% / **112%** |
| Kite turbine, Falcon $N = 3$ ($924\ \mathrm{kg}$) | 34.3 | 162.2 | 342.9 | **531.6** | 78% / 94% / **110%** |
| Kite turbine, Falcon $N = 4$ ($969\ \mathrm{kg}$) | 34.3 | 159.0 | 336.5 | **522.2** | 76% / 93% / **108%** |
| **Yo-yo class device (`classI_60000N`)** | 60.0 | **364.1** | **636.8** | **853.6** | 100% / 100% / 100% |
| **Kite turbine, PN-14 $N = 1$** ($1,737\ \mathrm{kg}$) | 60.0 | 219.9 | 464.9 | 720.3 | 60% / 73% / 84% |
| Kite turbine, PN-14 $N = 2$ ($1,527\ \mathrm{kg}$) | 60.0 | 194.3 | 410.4 | 635.6 | 53% / 64% / 74% |
| Kite turbine, PN-14 $N = 3$ ($1,586\ \mathrm{kg}$) | 60.0 | 184.0 | 388.2 | 601.0 | 51% / 61% / 70% |
| Kite turbine, PN-14 $N = 4$ ($1,777\ \mathrm{kg}$) | 60.0 | 177.6 | 375.1 | 581.0 | 49% / 59% / 68% |

**Transparent high-wind rating note:** At Falcon scale, the kite turbine overtakes the $35\ \mathrm{kN}$ Class I yo-yo class device at moderate ($8\ \mathrm{m/s}$, $+8.3\%$) and strong ($10\ \mathrm{m/s}$, $+25.8\%$) sites, and even the $-26\%$ lighter $N = 2$ stack outperforms it at $10\ \mathrm{m/s}$ ($+12.1\%$). This high-wind AEP advantage arises directly from continuous cubic harvest up to $15\ \mathrm{m/s}$ ($181.2\ \mathrm{kW}$ electrical on Falcon $N = 1$ vs $99.3\ \mathrm{kW}$ rated ceiling on the $35\ \mathrm{kN}$ Class I yo-yo), with no artificial generator power cap imposed above $V_{\mathrm{design}}$ because tether FoS ($\ge 2.27$), ring buckling FoS ($\ge 9.8$), and blade tip speed ($69.1\ \mathrm{m/s}$) all remain inside structural limits. If a smaller ground generator capped Falcon $N = 1$ electrical output at $100\ \mathrm{kW}$, its high-wind tail would flatten toward the yo-yo ceiling; sizing the stationary ground generator for $180\text{–}220\ \mathrm{kW}$ continuous shaft torque is inexpensive relative to reversing drum-winch and pulsed-buffer hardware.

---

## 4. System-Level Trade-Offs, Lifecycle Burden & Superseded Baselines

Evaluating $\psi_T$ and AEP alone omits four practical engineering differences that must sit alongside the power curves:

| Dimension | Yo-Yo Class Device (Mode A) | Coaxial TRPT Kite Turbine (Mode B) |
|---|---|---|
| **Ground-anchor footprint** | Single high-load reversing winch foundation ($T_{\mathrm{op}}$) | Two ground points: continuous PTO carrying TRPT axial tension + backline anchor (`13–25 kN` active winch load at design wind) |
| **Airborne mass (at $34\text{–}60\ \mathrm{kN}$)** | Very light: $65\text{–}95\ \mathrm{kg}$ (soft kite + control pod) | Heavy: $924\text{–}1,281\ \mathrm{kg}$ (Falcon) and $1,527\text{–}1,777\ \mathrm{kg}$ (PN-14), consuming $29\text{–}41\%$ of sky-anchor vertical lift $T_{\mathrm{lift}}\sin\theta_{\mathrm{lift}}$ |
| **Tether wear & replacement** | Continuous cyclic bending-over-sheave (CBOS) and drum spooling every $60\text{–}120\ \mathrm{s}$ (tether replacement $\approx 48\%$ of OPEX in Ampyx AP-4 roadmap, Kruijff & Ruiterkamp 2018) | Zero reeling on main lifting line; sustained axial/torsional creep on HMPE TRPT lines, ring-guide bending, and continuous-RPM swivel/PTO bearings (Windswept costings budget annual swap-out of rotor set and line set) |
| **Operational complexity** | Reversible winch/level-wind, active energy buffer for pulsed power, high-bandwidth flight control, autonomous single-wing launch/land | Rigging, launch, and recovery of multi-ring bladed tensile stack; active tension gating during pitch-depower so lift-line preload never drops to zero |

**Documentation of retired study baselines:** Early Stage 4b (`power_split`-optimised) and Stage 5 (`62f0b7a1` / `c236ba3b`) multi-rotor curves are explicitly retired (preserved intact in `data/` for auditability). Those earlier baselines compared 6-blade over-solidity $N = 1$ ladders against 4-blade multi-rotor stacks under asymmetric `power_split` and pre-`16fb98f4` stacked-rotor elevation cosines, inflating an apparent $1.75\times$ power jump at $N = 2$. Under KTD `8bedc955` with uniform $n_{\mathrm{lines}} = 4$, explicit equal-share thrust budgeting, and converged auto-tuned $k_{\mathrm{mppt}}$, the honest result is cleaner and stronger: $N = 1$ leads raw power at fixed thrust, while $N = 2\text{–}3$ wins on aloft mass ($-12\%$ to $-28\%$) and nearly matches $N = 1$ power whenever wake losses are small.

---

## 5. Discussion: Parked Physical Levers for Follow-On Optimisation

Stage 6 exposed three concrete physical levers (**Figure 8**) that lie outside the uniform equal-share contract tested here and warrant dedicated follow-on investigation:

![Figure 8: Three parked physical design levers discovered in Stage 6.](../figures/fig08_future_design_levers.png)

1. **80:20 outboard blade split on a compact ring (Figure 8a):** Shifting the current 70% outboard / 30% inboard blade mounting split to 80:20 allows a $\approx 20\%$ smaller hub ring ($r_{\mathrm{hub}} \approx 7.2\ \mathrm{m}$ on Falcon) at the same swept annulus area. Because wide-bay tether drag scales with $r_{\mathrm{hub}}^4$, that single geometry change cuts harvest-cylinder tether drag by $\approx 59\%$ and ring perimeter mass by $\approx 20\%$. The structural trade-off is a $\approx 30\%$ higher cantilever root bending moment at the fuselage knuckle, requiring an explicit knuckle mass-and-stiffness model before claiming net mass savings.
2. **Conical harvest-section ring taper for altitude wind shear (Figure 8b):** Under onshore wind shear ($V(z) \propto z^{1/7}$), uniform-radius rotors tied to one TRPT shaft experience different local tip speed ratios ($\lambda_i = \omega R_i / V(z_i)$). Tapering ring radii downward along the harvest section ($r_1 > r_2 > r_3$, keeping $R_i \propto V(z_i)$) lets every rotor sit simultaneously at its optimal 4-blade $\lambda \approx 4.3$ while reducing tether radius on lower stages.
3. **Far-anchored active backline and circling sky-anchor dynamics (Figure 8c):** Moving the backline ground anchor further downwind flattens the backline angle, cutting parasitic vertical pull-down at the sky anchor and leaving more of $F_{\mathrm{vert}} = T_{\mathrm{lift}}\sin\theta_{\mathrm{lift}}$ available to support aloft mass while damping elevation swings across the $\pm 7.5^\circ$ circling cone.
4. **Live variable rotor flight diameter:** Actively modulating flying diameter during operation (analogous to centrifugally stiffened rotary systems such as AlphAnemo) offers a fourth lever to reshape torque-speed curves and high-wind load shedding without passive pitch stall.

---

## 6. Conclusions & Data Provenance

Treating the single tensioned lifting line as the common component resolves the comparison between yo-yo class devices and coaxial TRPT kite turbines into a clean two-regime map:

- **Small-to-medium tensions ($324\ \mathrm{N}\text{–}10\ \mathrm{kN}$) and high-wind utility sites ($V \ge 12\ \mathrm{m/s}$, $\bar{V} \ge 8\ \mathrm{m/s}$ at $35\ \mathrm{kN}$):** Continuous kite turbines deliver superior electrical specific power $\psi_T$ and competitive or superior electrical AEP ($108\%\text{–}126\%$ of a $35\ \mathrm{kN}$ Class I yo-yo on the Falcon), with zero reeling CBOS wear on the main lifting line and single-pass continuous ground generation ($\eta_{\mathrm{dt}} = 85.7\%$).
- **Low-to-moderate wind utility sites ($\bar{V} = 6\ \mathrm{m/s}$, or $60\ \mathrm{kN}$ at $6\text{–}10\ \mathrm{m/s}$):** Yo-yo class devices maintain higher electrical AEP ($1.19\times\text{–}1.66\times$ at $60\ \mathrm{kN}$) with roughly $20\times$ lower airborne mass ($65\text{–}95\ \mathrm{kg}$ vs $0.9\text{–}1.8\ \mathrm{t}$).
- **Multi-rotor stacking ($N = 2\text{–}3$):** With compact hub rings ($9.0 / 11.0\ \mathrm{m}$), multi-rotor TRPT stacks realise Jamieson's mass optimum ($-12\%$ to $-28\%$ net airborne mass) while keeping $86\%\text{–}89\%$ of $N = 1$ AEP under baseline wake ($p_d = 0.85$) and matching $N = 1$ within $1.3\%\text{–}2.6\%$ if inter-rotor wake deficit is small ($p_d \to 1.0$).

**Reproducibility & Provenance:** Every number and figure in this manuscript reproduces directly from committed artifacts in `awes-tension-performance` stamped against `KiteTurbineDynamics.jl` commit `8bedc955`:

- Design-point gate (8 rows): `data/stage6_thrust_sweep_restamp.csv`
- Frozen-hardware $4\text{–}15\ \mathrm{m/s}$ wind curves (96 rows): `data/stage6_equal_share_wind_sweep.csv`
- Fixed-blade wake audit (18 rows): `data/stage6_wake_audit_restamp.csv`
- Tip-speed cap audit (16 rows): `data/stage6_tipcap_audit_restamp.csv`
- Electrical AEP & $\psi_T$ crossover (57 / 32 rows): `data/stage6_aep_restamp.csv`, `data/stage6_crossover_restamp.csv` (via `models/compute_stage5_aep_crossover.py`)
- Harness contract verification (112/112 checks): `simulations/check_stage6_harness.jl`
- Figure generators (all 8 PNG + vector PDF figures): `figures/generate_stage6_figures.py`, `figures/generate_stage6_explainers.py`

---

## References

- Bosman, R., Reid, V., Vlasblom, M., & Smeets, P. (2013/2014). Airborne wind energy tethers with high-modulus polyethylene fibers. In *Airborne Wind Energy*, Ch. 33, Springer.
- De Schutter, J., Leuthold, R., & Diehl, M. (2018). Optimal control of a rigid-wing rotary kite system for airborne wind energy. *European Control Conference (ECC 2018)*, DOI: `10.23919/ECC.2018.8550383`.
- Erhard, M., & Strauch, H. (2015). Flight control of tethered kites in autonomous pumping cycles for airborne wind energy. *Control Engineering Practice*, 40, 13–26.
- Fechner, U. (2016). *A Methodology for the Design of Kite-Power Control Systems*. PhD thesis, Delft University of Technology.
- Joshi, R., Schmehl, R., & Kruijff, M. (2024). Power-generation modeling and scaling of rigid-wing pumping airborne wind energy systems. *Wind Energy Science*, 9, 2195–2215.
- Joshi, R., von Terzi, D., & Schmehl, R. (2025). Scaling economics and operational expenditure of pumping airborne wind energy systems. *Wind Energy Science*, 10, 695–718.
- Kitepower / Enevate B.V. *Kitepower Falcon 100 kW Product Summary* (specification datasheet).
- Kruijff, M., & Ruiterkamp, R. (2018). A roadmap towards airborne wind energy in the utility sector. In *Airborne Wind Energy: Advances in Technology Development and Research*, Ch. 26, Springer.
- Leuthold, R., De Schutter, J., Malz, E., Licitra, G., Gros, S., & Diehl, M. (2018). Operational regions of a multi-kite AWE system. *European Control Conference (ECC 2018)*, DOI: `10.23919/ECC.2018.8550199`.
- Licitra, G., Koenemann, J., Bürger, A., Williams, P., Ruiterkamp, R., & Diehl, M. (2019). Performance assessment of a rigid wing airborne wind energy pumping system. *Energy*, 173, 569–585, DOI: `10.1016/j.energy.2019.02.064`.
- Loyd, M. L. (1980). Crosswind kite power. *Journal of Energy*, 4(3), 106–111.
- Luchsinger, R. H. (2013). Pumping cycle kite power. In *Airborne Wind Energy*, Ch. 3, Springer.
- Schelbergen, M., & Schmehl, R. (2020). Validation of the quasi-steady performance model for pumping airborne wind energy systems. *Journal of Physics: Conference Series (TORQUE 2020)*.
- SkySails Power GmbH / Hamel, M. (2025). *SkySails Power SKS PN-14 Venyo*, Windenergietage 2025 presentation.
- Soukka, R. (2018). SkySails kite control pod and high-tension pumping hardware overview.
- Tulloch, O. (2021). *Rotary Airborne Wind Energy Systems (Daisy Field Trials & TRPT Dynamics)*. PhD thesis, University of Strathclyde.
- van der Vlugt, R., Peschel, J., & Schmehl, R. (2013/2014). Design and experimental characterization of a pumping kite power system. In *Airborne Wind Energy*, Ch. 23, Springer.
- Waibel, C., Brouillon, J., & Jones, C. N. (2026). Centrifugally-stiffened dual-kite rotor (AlphAnemo) pumping dynamics. *IFAC World Congress 2026* (preprint).
