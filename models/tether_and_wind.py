"""Wind profiles, HMPE tether mechanics, and ground-station drivetrain efficiencies.

All quantities are in SI units (m, kg, s, N, W, rad/s).
References:
- Bosman et al., AWE Book (2013/2014), Ch. 33 (DSM Dyneema HMPE properties)
- Joshi, Schmehl & Kruijff (2024), Wind Energy Science 9:2195-2215 (Eqs. 31-35, Table 4)
- Schelbergen & Schmehl (2020), J. Phys.: Conf. Ser. 1618 (TORQUE 2020)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
import numpy as np

AIR_DENSITY: float = 1.225  # kg/m^3, ISA sea-level standard
GRAVITY: float = 9.81       # m/s^2


@dataclass(frozen=True)
class TetherMaterial:
    """Structural and aerodynamic properties of an HMPE tether."""
    name: str
    density_kg_m3: float
    braided_uts_pa: float
    allowable_stress_pa: float
    cd_cylinder: float


HMPE_SK78 = TetherMaterial(
    name="Dyneema SK78 (Bosman 2013/2014; Joshi 2024)",
    density_kg_m3=970.0,
    braided_uts_pa=1.4e9,
    allowable_stress_pa=7.0e8,  # Joshi et al. (2024) Table 4 design stress (FoS=2 on braided UTS / ~3.5 on fiber)
    cd_cylinder=1.15,
)


@dataclass(frozen=True)
class DrivetrainParams:
    """Ground-station drivetrain efficiencies per Joshi et al. (2024) Sect. 2.6.1."""
    eta_gearbox: float = 0.95
    eta_power_converter: float = 0.95
    eta_storage_buffer: float = 0.95
    eta_gen_min: float = 0.72
    eta_gen_max: float = 0.95


def generator_efficiency_joshi2024(speed_ratio: float, params: DrivetrainParams | None = None) -> float:
    """Generator efficiency curve vs. operating-to-rated speed ratio (Joshi et al. 2024, Eq. 35).

    eta_gen(x) = 0.671 x^3 - 1.4141 x^2 + 0.9747 x + 0.7233, clamped to [eta_gen_min, eta_gen_max].
    """
    p = params or DrivetrainParams()
    x = max(0.05, min(1.0, float(speed_ratio)))
    eta = 0.671 * (x ** 3) - 1.4141 * (x ** 2) + 0.9747 * x + 0.7233
    return max(p.eta_gen_min, min(p.eta_gen_max, eta))


def drivetrain_efficiency_yoyo(speed_ratio: float = 0.85, params: DrivetrainParams | None = None) -> float:
    """Composite yo-yo drivetrain efficiency: gearbox * generator * converter * storage * converter.

    Matches Joshi et al. (2024) Eq. (34): eta_DT = eta_gb * eta_gen * eta_pc * eta_sto * eta_pc.
    At rated speed (eta_gen = 0.95), eta_DT = 0.95^5 = 0.7738.
    """
    p = params or DrivetrainParams()
    eta_gen = generator_efficiency_joshi2024(speed_ratio, p)
    return p.eta_gearbox * eta_gen * (p.eta_power_converter ** 2) * p.eta_storage_buffer


def drivetrain_efficiency_mode_b(speed_ratio: float = 0.85, params: DrivetrainParams | None = None) -> float:
    """Continuous shaft-to-grid drivetrain efficiency for Mode B (no pulsed-power storage buffer).

    eta_DT,cont = eta_gb * eta_gen * eta_pc. At rated speed (eta_gen = 0.95), eta_DT,cont = 0.8574.
    """
    p = params or DrivetrainParams()
    eta_gen = generator_efficiency_joshi2024(speed_ratio, p)
    return p.eta_gearbox * eta_gen * p.eta_power_converter


def tether_diameter_for_tension(
    max_tension_N: float,
    fos: float | None = None,
    material: TetherMaterial = HMPE_SK78,
) -> float:
    """Minimum HMPE tether diameter (m) to carry max_tension_N.

    If fos is provided, uses braided_uts_pa / fos; otherwise uses material.allowable_stress_pa.
    """
    if max_tension_N <= 0.0:
        raise ValueError("max_tension_N must be positive")
    if fos is not None:
        if fos <= 0.0:
            raise ValueError("fos must be positive")
        sigma_allow = material.braided_uts_pa / fos
    else:
        sigma_allow = material.allowable_stress_pa
    area = max_tension_N / sigma_allow
    return math.sqrt(4.0 * area / math.pi)


def tether_mass_kg(
    diameter_m: float,
    length_m: float,
    material: TetherMaterial = HMPE_SK78,
    fill_factor: float = 0.85,
) -> float:
    """Total tether mass (kg) for circular braided HMPE rope."""
    area = 0.25 * math.pi * (diameter_m ** 2) * fill_factor
    return material.density_kg_m3 * area * length_m


def lumped_tether_cd(
    diameter_m: float,
    length_m: float,
    wing_area_m2: float,
    cd_tether: float = 1.15,
    sweeping_factor: float = 0.25,
) -> float:
    """Lumped tether aerodynamic drag coefficient referenced to wing area S.

    Standard single-wing crosswind assumption: sweeping_factor = 1/4 (Argatov 2011;
    Loyd 1980; Joshi et al. 2024). For Class III multi-kite/rotary systems with a
    stationary main tether, pass length_m = secondary tether length * n_wings.
    """
    if wing_area_m2 <= 0.0:
        raise ValueError("wing_area_m2 must be positive")
    return sweeping_factor * cd_tether * diameter_m * length_m / wing_area_m2


def wind_speed_power_law(
    v_ref_ms: float,
    z_m: float,
    z_ref_m: float = 100.0,
    alpha_shear: float = 0.143,
) -> float:
    """Power-law vertical wind profile v(z) = v_ref * (z / z_ref)^alpha_shear."""
    if z_m <= 0.0 or z_ref_m <= 0.0:
        raise ValueError("Altitudes z_m and z_ref_m must be positive")
    return float(v_ref_ms) * ((float(z_m) / float(z_ref_m)) ** float(alpha_shear))


def rayleigh_pdf(v_ms: np.ndarray | float, v_mean_ms: float) -> np.ndarray | float:
    """Rayleigh (Weibull k=2) probability density function for mean wind speed v_mean_ms."""
    v_arr = np.asarray(v_ms, dtype=float)
    scale_c = 2.0 * v_mean_ms / math.sqrt(math.pi)
    pdf = (2.0 * v_arr / (scale_c ** 2)) * np.exp(-((v_arr / scale_c) ** 2))
    pdf = np.where(v_arr >= 0.0, pdf, 0.0)
    return float(pdf) if np.ndim(v_ms) == 0 else pdf


def integrate_aep_mwh(
    wind_speeds_ms: np.ndarray,
    power_W: np.ndarray,
    v_mean_ms: float,
    hours_per_year: float = 8760.0,
) -> float:
    """Integrate Annual Energy Production (MWh/yr) over a Rayleigh (k=2) wind distribution."""
    v = np.asarray(wind_speeds_ms, dtype=float)
    p = np.maximum(0.0, np.asarray(power_W, dtype=float))
    pdf = rayleigh_pdf(v, v_mean_ms)
    p_avg_W = float(np.trapezoid(p * pdf, v))
    return p_avg_W * hours_per_year / 1e6
