"""Shared methods for the sweat-colour study.

Only standard-library Python and NumPy are used. All colour numbers in this
study are computed by these functions from the spectra in the DyeDactic CSV.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from cie_tables import CMF, D65

ROOT = Path(__file__).resolve().parents[1]
STUDY_CSV = ROOT / "upstream" / "DyeDactic" / "data" / "pigment_ph_SI.csv"
PIGMENTS_CSV = ROOT / "upstream" / "DyeDactic" / "data" / "pigments.csv"
UPSTREAM_DIR = ROOT / "upstream" / "DyeDactic"
OUTPUTS = ROOT / "outputs"

# Display names. The CSV compound name is kept as the dictionary key.
DATA_NAMES = ["Emodin", "Quinalizarin", "Biliverdin", "Alpha-hydroxyorcein"]
DISPLAY_NAMES = {
    "Emodin": "Emodin",
    "Quinalizarin": "Quinalizarin",
    "Biliverdin": "Biliverdin",
    "Alpha-hydroxyorcein": "Orcein (alpha-hydroxyorcein)",
}
SWEAT_LOW = 4.5
SWEAT_HIGH = 6.5

# 5 nm grid used for the CIE integration (CIE tables cover 380-780 nm).
CIE_WL = np.arange(380.0, 781.0, 5.0)
CMF_ARRAY = np.asarray(CMF, dtype=float)
D65_ARRAY = np.asarray(D65, dtype=float)

# Standard sRGB (IEC 61966-2-1) with a D65 white point.
XYZ_TO_SRGB = np.array(
    [
        [3.2406, -1.5372, -0.4986],
        [-0.9689, 1.8758, 0.0415],
        [0.0557, -0.2040, 1.0570],
    ]
)


def read_ph_data() -> tuple[np.ndarray, dict[str, dict[float, np.ndarray]]]:
    """Return wavelength grid (nm) and {compound: {pH: absorbance array}}."""
    with STUDY_CSV.open(newline="", encoding="ascii") as handle:
        rows = [row for row in csv.DictReader(handle) if row["compound"].strip()]
    wavelength_cols = [key for key in rows[0] if key.endswith(" nm")]
    wavelengths = np.array([float(key[:-3]) for key in wavelength_cols])
    spectra: dict[str, dict[float, np.ndarray]] = {}
    for row in rows:
        compound = row["compound"].strip()
        spectra.setdefault(compound, {})[float(row["pH"])] = np.array(
            [float(row[key]) for key in wavelength_cols], dtype=float
        )
    return wavelengths, spectra


def spectrum_at(
    spectra: dict[float, np.ndarray], ph: float
) -> tuple[np.ndarray, dict[str, Any]]:
    """Get a spectrum at any pH.

    Inside the measured range, use the measured spectrum or a linear blend of
    the two nearest measured pH spectra. Outside 2-12, hold the nearest edge
    spectrum and label it as unmeasured. No hidden extrapolation is done.
    """
    measured = sorted(spectra)
    low, high = measured[0], measured[-1]
    if ph < low:
        return spectra[low], {
            "status": "outside_low",
            "ph_used": float(ph),
            "edge_ph": low,
            "interpolated": False,
        }
    if ph > high:
        return spectra[high], {
            "status": "outside_high",
            "ph_used": float(ph),
            "edge_ph": high,
            "interpolated": False,
        }
    nearest = min(measured, key=lambda value: abs(value - ph))
    if abs(nearest - ph) < 1e-9:
        return spectra[nearest], {
            "status": "measured",
            "ph_used": float(ph),
            "lower_ph": nearest,
            "upper_ph": nearest,
            "weight_upper": 0.0,
            "interpolated": False,
        }
    lower = max(value for value in measured if value < ph)
    upper = min(value for value in measured if value > ph)
    weight = (ph - lower) / (upper - lower)
    blended = (1.0 - weight) * spectra[lower] + weight * spectra[upper]
    return blended, {
        "status": "interpolated",
        "ph_used": float(ph),
        "lower_ph": lower,
        "upper_ph": upper,
        "weight_upper": float(weight),
        "interpolated": True,
    }


def _srgb_transfer(linear_rgb: np.ndarray) -> np.ndarray:
    """Encode linear sRGB with the standard piecewise transfer function."""
    rgb = np.clip(linear_rgb, 0.0, None)
    return np.where(
        rgb <= 0.0031308,
        12.92 * rgb,
        1.055 * np.power(rgb, 1.0 / 2.4) - 0.055,
    )


def _srgb_decode(display_rgb: np.ndarray) -> np.ndarray:
    rgb = np.asarray(display_rgb, dtype=float)
    return np.where(
        rgb <= 0.04045,
        rgb / 12.92,
        np.power((rgb + 0.055) / 1.055, 2.4),
    )


def srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Convert display sRGB (0-1) to CIELAB using a D65 white point."""
    linear = _srgb_decode(rgb)
    xyz = np.array(
        [
            [0.4124564, 0.3575761, 0.1804375],
            [0.2126729, 0.7151522, 0.0721750],
            [0.0193339, 0.1191920, 0.9503041],
        ]
    ) @ linear
    xyz = xyz / np.array([0.95047, 1.00000, 1.08883])

    epsilon = 216.0 / 24389.0
    kappa = 24389.0 / 27.0
    f = np.where(xyz > epsilon, np.cbrt(xyz), (kappa * xyz + 16.0) / 116.0)
    return np.array([116.0 * f[1] - 16.0, 500.0 * (f[0] - f[1]), 200.0 * (f[1] - f[2])])


def absorbance_to_colour(
    wavelengths: np.ndarray, absorbance: np.ndarray
) -> dict[str, Any]:
    """Turn one absorption spectrum into an sRGB colour.

    Steps:
      1. Clip negative absorbance values to zero (as upstream does).
      2. Absorptance = 1 - 10^(-A). This is the fraction of light removed.
      3. Normalise absorptance to its strongest visible value. This removes
         concentration and path length, which the CSV does not give.
      4. Transmittance = 1 - normalised absorptance. This is the light that
         reaches the eye.
      5. Integrate D65 * transmittance * CIE 1931 CMF over 380-780 nm.
      6. Normalise XYZ to sum 1, convert to linear sRGB, move out-of-gamut
         colours toward white, normalise the largest channel to 1, and apply
         the sRGB transfer function.
    """
    clipped = np.clip(np.asarray(absorbance, dtype=float), 0.0, None)
    absorptance = 1.0 - np.power(10.0, -clipped)
    absorptance_5nm = np.interp(CIE_WL, wavelengths, absorptance)
    peak = float(np.max(absorptance_5nm))
    if peak <= 0.0:
        raise ValueError("Spectrum has no positive absorption in the visible range.")
    transmittance = 1.0 - absorptance_5nm / peak

    xyz_raw = np.sum((D65_ARRAY * transmittance)[:, None] * CMF_ARRAY, axis=0)
    if float(np.sum(xyz_raw)) <= 0.0:
        raise ValueError("Spectrum transmits no light.")
    xyz = xyz_raw / np.sum(xyz_raw)

    linear_rgb = XYZ_TO_SRGB @ xyz
    gamut_adjusted = False
    if float(np.min(linear_rgb)) < 0.0:
        # Add equal linear RGB until no channel is negative. This desaturates
        # toward white instead of clipping one channel and shifting the hue.
        linear_rgb = linear_rgb - float(np.min(linear_rgb))
        gamut_adjusted = True
    linear_rgb = linear_rgb / float(np.max(linear_rgb))
    rgb = np.clip(_srgb_transfer(linear_rgb), 0.0, 1.0)
    hex_colour = "#" + "".join(f"{int(round(255.0 * value)):02x}" for value in rgb)
    lab = srgb_to_lab(rgb)
    return {
        "hex": hex_colour,
        "rgb": [float(value) for value in rgb],
        "lab": [float(value) for value in lab],
        "xyz_sum_normalised": [float(value) for value in xyz],
        "gamut_adjusted": gamut_adjusted,
    }


def ciede2000(lab1: np.ndarray | list[float], lab2: np.ndarray | list[float]) -> float:
    """CIEDE2000 colour difference (Sharma, Wu and Dalal 2005)."""
    l1, a1, b1 = map(float, lab1)
    l2, a2, b2 = map(float, lab2)

    c1 = math.hypot(a1, b1)
    c2 = math.hypot(a2, b2)
    c_bar = (c1 + c2) / 2.0
    g = 0.5 * (1.0 - math.sqrt(c_bar**7 / (c_bar**7 + 25.0**7)))
    a1p, a2p = (1.0 + g) * a1, (1.0 + g) * a2
    c1p, c2p = math.hypot(a1p, b1), math.hypot(a2p, b2)

    def hue_angle(b: float, ap: float, cp: float) -> float:
        if cp == 0.0:
            return 0.0
        return math.degrees(math.atan2(b, ap)) % 360.0

    h1p = hue_angle(b1, a1p, c1p)
    h2p = hue_angle(b2, a2p, c2p)

    delta_lp = l2 - l1
    delta_cp = c2p - c1p
    if c1p * c2p == 0.0:
        delta_hp = 0.0
    elif abs(h2p - h1p) <= 180.0:
        delta_hp = h2p - h1p
    elif h2p - h1p > 180.0:
        delta_hp = h2p - h1p - 360.0
    else:
        delta_hp = h2p - h1p + 360.0
    delta_big_hp = 2.0 * math.sqrt(c1p * c2p) * math.sin(math.radians(delta_hp / 2.0))

    l_bar_p = (l1 + l2) / 2.0
    c_bar_p = (c1p + c2p) / 2.0
    if c1p * c2p == 0.0:
        h_bar_p = h1p + h2p
    elif abs(h1p - h2p) <= 180.0:
        h_bar_p = (h1p + h2p) / 2.0
    elif h1p + h2p < 360.0:
        h_bar_p = (h1p + h2p + 360.0) / 2.0
    else:
        h_bar_p = (h1p + h2p - 360.0) / 2.0

    t = (
        1.0
        - 0.17 * math.cos(math.radians(h_bar_p - 30.0))
        + 0.24 * math.cos(math.radians(2.0 * h_bar_p))
        + 0.32 * math.cos(math.radians(3.0 * h_bar_p + 6.0))
        - 0.20 * math.cos(math.radians(4.0 * h_bar_p - 63.0))
    )
    delta_theta = 30.0 * math.exp(-(((h_bar_p - 275.0) / 25.0) ** 2))
    r_c = 2.0 * math.sqrt(c_bar_p**7 / (c_bar_p**7 + 25.0**7))
    s_l = 1.0 + 0.015 * (l_bar_p - 50.0) ** 2 / math.sqrt(
        20.0 + (l_bar_p - 50.0) ** 2
    )
    s_c = 1.0 + 0.045 * c_bar_p
    s_h = 1.0 + 0.015 * c_bar_p * t
    r_t = -math.sin(math.radians(2.0 * delta_theta)) * r_c
    return math.sqrt(
        (delta_lp / s_l) ** 2
        + (delta_cp / s_c) ** 2
        + (delta_big_hp / s_h) ** 2
        + r_t * (delta_cp / s_c) * (delta_big_hp / s_h)
    )


def ciede76(lab1: np.ndarray | list[float], lab2: np.ndarray | list[float]) -> float:
    """CIE76 colour difference: Euclidean distance in CIELAB."""
    return float(np.linalg.norm(np.asarray(lab1) - np.asarray(lab2)))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def round_list(values: list[float], digits: int = 3) -> list[float]:
    return [round(float(value), digits) for value in values]
