"""PM-FEAT-077: Set Medic & Occupational Physiology (WBGT, Wind Chill, NIOSH Noise Dosimetry & EMS Trauma Readiness).

Deterministic fail-closed occupational health and emergency medical standby engine for film and commercial sets:
1. Thermal Physiology & WBGT (Stull 2011 Wet-Bulb + ISO 7243 Clothing Adjustment Factors):
   - Outdoor WBGT = 0.7 * Tw + 0.2 * Tg + 0.1 * Ta; Indoor WBGT = 0.7 * Tw + 0.3 * Tg.
   - Effective WBGT = WBGT_raw + CAF (cotton_standard=0.0, fr_nomex_stunt=2.0, cleanroom_tyvek=3.0, drysuit_marine=3.5).
   - NWS Wind Chill for Ta <= 10.0 C and wind speed >= 4.8 km/h.
   - Crew hydration provisioning (0.50 / 0.75 / 1.00 L/hr/person, capped at 1.4 L/hr/person).
   - Non-healable hard holds: HEAT_STROKE_STOP_WORK_HOLD (WBGT_eff > 32.2 C without active cooling/cover set)
     and HYPOTHERMIA_FROSTBITE_HOLD (Wind Chill < -27.0 C).
2. NIOSH 3 dB Exchange Rate Noise Dosimetry & Impulse Trauma Protection:
   - Effective NRR derating: max(0.0, (NRR - 7.0) / 2.0) + (5.0 dB if double protection active and NRR > 0).
   - Allowable duration T_allow = 8.0 / 2^((L_eff - 85.0) / 3.0); Dose% = 100 * (T_exp / T_allow).
   - Non-healable hard hold: ACOUSTIC_TRAUMA_IMPULSE_HOLD (peak impulse > 140.0 dBC).
3. EMS Trauma Readiness, Medic Staffing Ratio & AED Walk Distance:
   - Minimum 1 medic per 50 crew (ceil(crew_headcount / 50)) and AED walk distance <= 90.0 m.
   - Non-healable hard hold: EMS_TRAUMA_STANDBY_HOLD (trauma_eta_min > 20.0 without ALS ambulance on site,
     OR high_risk_activity with EMT-Basic tier).
4. Mode A vs Mode B (Continuous Oner) strict physiology invariants and formula-neutralized exports.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    ClothingThermalClassEnum,
    EmsTraumaReadinessSpec,
    MasterProductionBible,
    MasterSetMedicManifest,
    MedicTierEnum,
    NoiseDosimetrySpec,
    SceneSetMedicSpec,
    SetMedicClearanceEnum,
    StorytellingMode,
    ThermalPhysiologySpec,
    neutralize_csv_cell,
)

# ---------------------------------------------------------------------------
# Strict Occupational Physiology & EMS Governance Constants
# ---------------------------------------------------------------------------
CLOTHING_ADJUSTMENT_FACTOR_C: Dict[str, float] = {
    ClothingThermalClassEnum.COTTON_STANDARD.value: 0.0,
    ClothingThermalClassEnum.FR_NOMEX_STUNT.value: 2.0,
    ClothingThermalClassEnum.CLEANROOM_TYVEK.value: 3.0,
    ClothingThermalClassEnum.DRYSUIT_MARINE.value: 3.5,
}

# Non-healable stop-work / trauma holds
HEAT_STROKE_STOP_WORK_WBGT_C: float = 32.2
HYPOTHERMIA_FROSTBITE_WIND_CHILL_C: float = -27.0
ACOUSTIC_TRAUMA_PEAK_DBC: float = 140.0
EMS_TRAUMA_HARD_ETA_MIN: float = 20.0

# Mode A vs Mode B operational ceilings
MODE_A_MAX_WBGT_EFF_C: float = 28.0
MODE_B_MAX_WBGT_EFF_C: float = 26.0
MODE_A_MIN_WIND_CHILL_C: float = -10.0
MODE_B_MIN_WIND_CHILL_C: float = -5.0
MODE_A_MAX_NOISE_DOSE_PCT: float = 100.0
MODE_B_MAX_NOISE_DOSE_PCT: float = 80.0
MODE_A_MAX_TRAUMA_ETA_MIN: float = 15.0
MODE_B_MAX_TRAUMA_ETA_MIN: float = 12.0
MAX_AED_WALK_DISTANCE_M: float = 90.0
CREW_PER_MEDIC_RATIO: int = 50
MAX_HYDRATION_LPH_PER_PERSON: float = 1.4

_MODE_A_EXACT = frozenset({"A", "MODE_A", "MODE A", "MONTAGE", "STANDARD", "MULTI_CAMERA", "MULTI-CAMERA"})
_MODE_B_RE = re.compile(
    r"\bMODE[\s_-]*B\b|\bONER\b|\bOWNER\b|\bCONTINUOUS\b|\bHYBRID\b|\bEXTENSION\b",
    re.IGNORECASE,
)

NON_HEALABLE_HOLD_CODES = frozenset(
    {
        "HEAT_STROKE_STOP_WORK_HOLD",
        "HYPOTHERMIA_FROSTBITE_HOLD",
        "ACOUSTIC_TRAUMA_IMPULSE_HOLD",
        "EMS_TRAUMA_STANDBY_HOLD",
    }
)


# ---------------------------------------------------------------------------
# Fail-Closed Primitive Parsers & Mode Normalization
# ---------------------------------------------------------------------------
def _safe_finite_float(val: Any) -> Tuple[float, bool]:
    """Fail-closed finite float parser rejecting None, bool, NaN, and +/-Inf."""
    if val is None or isinstance(val, bool):
        return 0.0, False
    try:
        f = float(val)
    except (ValueError, TypeError):
        return 0.0, False
    if not math.isfinite(f):
        return 0.0, False
    return f, True


def _safe_int(
    val: Any,
    min_val: Optional[int] = None,
    max_val: Optional[int] = None,
) -> Tuple[int, bool]:
    """Fail-closed integer parser rejecting None, bool, NaN, +/-Inf, and fractional floats."""
    f, ok = _safe_finite_float(val)
    if not ok or abs(f - round(f)) > 1e-6:
        return 0, False
    i = int(round(f))
    if min_val is not None and i < min_val:
        return 0, False
    if max_val is not None and i > max_val:
        return 0, False
    return i, True


def _parse_strict_bool(
    val: Any,
    default: bool = False,
    default_on_invalid: Optional[bool] = None,
) -> bool:
    """Fail-closed strict boolean parser rejecting arbitrary truthy strings like 'false' or '0'."""
    invalid_ret = default if default_on_invalid is None else default_on_invalid
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if not math.isfinite(val):
            return invalid_ret
        if val == 1:
            return True
        if val == 0:
            return False
        return invalid_ret
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in ("true", "1", "yes", "on"):
            return True
        if norm in ("false", "0", "no", "off"):
            return False
        return invalid_ret
    return invalid_ret


def _resolve_domain_str(domain_or_bible: Any) -> str:
    if domain_or_bible is None:
        return "tech_hardware"
    if isinstance(domain_or_bible, str):
        s = domain_or_bible.strip().lower()
        return "tech_hardware" if s in ("", "general") else s
    domain = getattr(domain_or_bible, "domain_archetype", None) or "tech_hardware"
    s = (domain.value if hasattr(domain, "value") else str(domain)).strip().lower()
    return "tech_hardware" if s in ("", "general") else s


def normalize_storytelling_mode(bible_or_mode: Any) -> str:
    """Normalizes storytelling mode to 'A' or 'B' (fail-closed to 'B' on ambiguous/hybrid/oner modes)."""
    if bible_or_mode is None:
        return "A"
    if isinstance(bible_or_mode, bool):
        return "B"
    mode = getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
    if mode is None:
        return "A"
    if isinstance(mode, bool):
        return "B"
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return "B"
    if mode == StorytellingMode.MODE_A_PARALLEL_CUT:
        return "A"
    raw_val = getattr(mode, "value", mode)
    if not isinstance(raw_val, str):
        return "B"
    mode_str = raw_val.strip().upper()
    if not mode_str:
        return "A"
    if _MODE_B_RE.search(mode_str) or mode_str in ("B", "MODE_B", "MODE B", "HYBRID", "ONER", "OWNER", "CONTINUOUS"):
        return "B"
    if mode_str in _MODE_A_EXACT or mode_str.startswith("MODE A") or mode_str.startswith("MODE_A"):
        return "A"
    # Fail-closed to stricter Mode B on unrecognized non-empty mode labels
    return "B"


def _is_mode_b(bible_or_mode: Any) -> bool:
    return normalize_storytelling_mode(bible_or_mode) == "B"


def _parse_clothing_class(val: Any) -> Tuple[Optional[ClothingThermalClassEnum], bool]:
    if isinstance(val, ClothingThermalClassEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for item in ClothingThermalClassEnum:
            if item.value == norm or item.name.lower() == norm:
                return item, True
    return None, False


def _parse_medic_tier(val: Any) -> Tuple[Optional[MedicTierEnum], bool]:
    if isinstance(val, MedicTierEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for item in MedicTierEnum:
            if item.value == norm or item.name.lower() == norm:
                return item, True
    return None, False


# ---------------------------------------------------------------------------
# Pure Fail-Closed Occupational Physiology Physics Functions
# ---------------------------------------------------------------------------
def _compute_wbgt_effective_raw(
    ambient_temp_c: Any,
    globe_temp_c: Any,
    relative_humidity_pct: Any,
    is_outdoor: Any = True,
    clothing_class: Any = "cotton_standard",
) -> Tuple[float, float, float, bool]:
    """Computes unrounded (wbgt_raw_c, wbgt_effective_c, clothing_adjustment_c, ok)."""
    ta, ok_ta = _safe_finite_float(ambient_temp_c)
    tg, ok_tg = _safe_finite_float(globe_temp_c)
    rh, ok_rh = _safe_finite_float(relative_humidity_pct)
    if not (ok_ta and ok_tg and ok_rh):
        return 99.0, 99.0, 99.0, False
    if rh < 5.0 or rh > 100.0:
        return 99.0, 99.0, 99.0, False
    if ta < -90.0 or ta > 80.0 or tg < -90.0 or tg > 120.0:
        return 99.0, 99.0, 99.0, False

    if is_outdoor is None or not isinstance(is_outdoor, bool):
        if isinstance(is_outdoor, str) and is_outdoor.strip().lower() in ("true", "false", "1", "0", "yes", "no"):
            outdoor_flag = _parse_strict_bool(is_outdoor)
        else:
            return 99.0, 99.0, 99.0, False
    else:
        outdoor_flag = is_outdoor

    cloth_enum, ok_cloth = _parse_clothing_class(clothing_class)
    if not ok_cloth or cloth_enum is None:
        return 99.0, 99.0, 99.0, False
    caf = CLOTHING_ADJUSTMENT_FACTOR_C[cloth_enum.value]

    try:
        # Stull (2011) empirical wet-bulb temperature (deg C)
        tw = (
            ta * math.atan(0.151977 * math.sqrt(rh + 8.313659))
            + math.atan(ta + rh)
            - math.atan(rh - 1.676331)
            + 0.00391838 * (rh ** 1.5) * math.atan(0.023101 * rh)
            - 4.686035
        )
        if outdoor_flag:
            wbgt_raw = 0.7 * tw + 0.2 * tg + 0.1 * ta
        else:
            wbgt_raw = 0.7 * tw + 0.3 * tg
        wbgt_eff = wbgt_raw + caf
        if not (math.isfinite(wbgt_raw) and math.isfinite(wbgt_eff)):
            return 99.0, 99.0, 99.0, False
        return wbgt_raw, wbgt_eff, caf, True
    except Exception:
        return 99.0, 99.0, 99.0, False


def compute_wbgt_effective_c(
    ambient_temp_c: Any,
    globe_temp_c: Any,
    relative_humidity_pct: Any,
    is_outdoor: Any = True,
    clothing_class: Any = "cotton_standard",
) -> Tuple[float, float, float]:
    """Computes (wbgt_raw_c, wbgt_effective_c, clothing_adjustment_c) using Stull (2011) wet-bulb & ISO 7243 CAF.

    Fails closed to (99.0, 99.0, 99.0) on invalid, non-finite, out-of-range RH (<5 or >100), or unknown clothing class.
    """
    raw, eff, caf, ok = _compute_wbgt_effective_raw(
        ambient_temp_c, globe_temp_c, relative_humidity_pct, is_outdoor, clothing_class
    )
    if not ok:
        return 99.0, 99.0, 99.0
    return round(raw, 2), round(eff, 2), round(caf, 2)


def _compute_wind_chill_raw(ambient_temp_c: Any, wind_speed_kmh: Any) -> Tuple[float, bool]:
    ta, ok_ta = _safe_finite_float(ambient_temp_c)
    v, ok_v = _safe_finite_float(wind_speed_kmh)
    if not (ok_ta and ok_v):
        return -99.0, False
    if v < 0.0 or v > 400.0 or ta < -90.0 or ta > 80.0:
        return -99.0, False
    try:
        if ta <= 10.0 and v >= 4.8:
            v16 = v ** 0.16
            wc = 13.12 + 0.6215 * ta - 11.37 * v16 + 0.3965 * ta * v16
        else:
            wc = ta
        if not math.isfinite(wc):
            return -99.0, False
        return wc, True
    except Exception:
        return -99.0, False


def compute_wind_chill_c(ambient_temp_c: Any, wind_speed_kmh: Any) -> float:
    """Computes NWS Wind Chill temperature in deg C.

    Applies NWS formula when Ta <= 10.0 C and wind_speed_kmh >= 4.8 km/h; otherwise returns Ta.
    Fails closed to -99.0 on invalid, non-finite, or negative wind speed.
    """
    wc, ok = _compute_wind_chill_raw(ambient_temp_c, wind_speed_kmh)
    if not ok:
        return -99.0
    return round(wc, 2)


def compute_crew_hydration_lph(wbgt_effective_c: Any, crew_headcount: Any) -> float:
    """Computes total crew hydration requirement in liters/hour.

    Per-person schedule:
    - WBGT_eff < 25.0 C -> 0.50 L/hr/person
    - 25.0 <= WBGT_eff < 28.0 C -> 0.75 L/hr/person
    - 28.0 <= WBGT_eff <= 32.2 C -> 1.00 L/hr/person
    - WBGT_eff > 32.2 C or invalid/non-finite WBGT -> fail-closed MAX_HYDRATION_LPH_PER_PERSON (1.40 L/hr/person)
    Returns 0.0 if crew_headcount is invalid (None, bool, NaN, non-integer, or <= 0).
    """
    headcount, ok_hc = _safe_int(crew_headcount, min_val=1)
    if not ok_hc:
        return 0.0
    wbgt, ok_wbgt = _safe_finite_float(wbgt_effective_c)
    if not ok_wbgt or wbgt > HEAT_STROKE_STOP_WORK_WBGT_C:
        per_person = MAX_HYDRATION_LPH_PER_PERSON
    elif wbgt < 25.0:
        per_person = 0.50
    elif wbgt < 28.0:
        per_person = 0.75
    else:
        per_person = 1.00
    return round(per_person * float(headcount), 2)


def _compute_niosh_noise_dose_raw(
    ambient_spl_dba: Any,
    exposure_hours: Any,
    hearing_protection_nrr_db: Any = 0.0,
    double_protection_active: Any = False,
) -> Tuple[float, float, float, bool]:
    """Computes unrounded (effective_spl_dba, allowable_hours, dose_pct, ok)."""
    spl, ok_spl = _safe_finite_float(ambient_spl_dba)
    hrs, ok_hrs = _safe_finite_float(exposure_hours)
    nrr, ok_nrr = _safe_finite_float(hearing_protection_nrr_db)
    if not (ok_spl and ok_hrs and ok_nrr):
        return 150.0, 0.0, 999.0, False
    if spl < 0.0 or spl > 194.0 or hrs < 0.0 or nrr < 0.0 or nrr > 45.0:
        return 150.0, 0.0, 999.0, False

    if isinstance(double_protection_active, bool):
        dbl = double_protection_active
    elif isinstance(double_protection_active, str) and double_protection_active.strip().lower() in (
        "true",
        "false",
        "1",
        "0",
        "yes",
        "no",
    ):
        dbl = _parse_strict_bool(double_protection_active)
    else:
        return 150.0, 0.0, 999.0, False

    try:
        nrr_eff = max(0.0, (nrr - 7.0) / 2.0) + (5.0 if (dbl and nrr > 0.0) else 0.0)
        l_eff = spl - nrr_eff
        exponent = (l_eff - 85.0) / 3.0
        # Zero exposure hours with valid finite SPL/NRR always yields 0.0% dose before overflow checks
        if hrs == 0.0:
            if exponent > 300.0:
                return l_eff, 0.0, 0.0, True
            if exponent < -300.0:
                return l_eff, 1e9, 0.0, True
            t_allow_zero = 8.0 / (2.0 ** exponent)
            return l_eff, (t_allow_zero if math.isfinite(t_allow_zero) else 0.0), 0.0, True
        # Guard against floating overflow/underflow
        if exponent > 300.0:
            return l_eff, 0.0, 999.0, True
        if exponent < -300.0:
            return l_eff, 1e9, 0.0, True
        t_allow = 8.0 / (2.0 ** exponent)
        if not math.isfinite(t_allow) or t_allow <= 0.0:
            return 150.0, 0.0, 999.0, False
        dose_pct = 100.0 * (hrs / t_allow)
        if not math.isfinite(dose_pct):
            return 150.0, 0.0, 999.0, False
        return l_eff, t_allow, dose_pct, True
    except Exception:
        return 150.0, 0.0, 999.0, False


def compute_niosh_noise_dose_pct(
    ambient_spl_dba: Any,
    exposure_hours: Any,
    hearing_protection_nrr_db: Any = 0.0,
    double_protection_active: Any = False,
) -> Tuple[float, float, float]:
    """Computes NIOSH 3 dB exchange-rate (effective_spl_dba, allowable_hours, dose_pct).

    Fails closed to (150.0, 0.0, 999.0) on invalid, non-finite, negative hours, or out-of-range SPL/NRR.
    """
    l_eff, t_allow, dose_pct, ok = _compute_niosh_noise_dose_raw(
        ambient_spl_dba, exposure_hours, hearing_protection_nrr_db, double_protection_active
    )
    if not ok:
        return 150.0, 0.0, 999.0
    return round(l_eff, 2), round(t_allow, 3), round(dose_pct, 2)


def _derive_work_rest_label(wbgt_eff_c: float) -> str:
    if wbgt_eff_c > HEAT_STROKE_STOP_WORK_WBGT_C:
        return "STOP WORK (Mandatory Cooling / Cover Set)"
    if wbgt_eff_c > 30.0:
        return "25% work / 75% rest"
    if wbgt_eff_c > 28.0:
        return "50% work / 50% rest"
    if wbgt_eff_c >= 25.0:
        return "75% work / 25% rest"
    return "Continuous (100% work)"


# ---------------------------------------------------------------------------
# Prompt Token Builder
# ---------------------------------------------------------------------------
def build_set_medic_prompt_token(
    spec_or_manifest: Union[SceneSetMedicSpec, MasterSetMedicManifest, None],
) -> str:
    """Formats deterministic prompt token for a SceneSetMedicSpec or MasterSetMedicManifest."""
    if spec_or_manifest is None:
        return "[SET_MEDIC: unconfigured]"
    if isinstance(spec_or_manifest, MasterSetMedicManifest):
        m = spec_or_manifest
        status_str = (
            m.clearance_status.value
            if hasattr(m.clearance_status, "value")
            else str(m.clearance_status)
        )
        return (
            f"[SET_MEDIC: WBGT={float(m.max_wbgt_effective_c):.1f}C | "
            f"WC={float(m.min_wind_chill_c):.1f}C | "
            f"Dose={float(m.max_niosh_noise_dose_pct):.1f}% | "
            f"Peak={float(m.max_peak_impulse_dbc):.1f}dBC | "
            f"EMS={float(m.max_trauma_eta_min):.1f}min | "
            f"Tier=MASTER | Status={status_str.upper()}]"
        )
    s = spec_or_manifest
    tier_val = (
        s.ems.medic_tier.value
        if hasattr(s.ems.medic_tier, "value")
        else str(s.ems.medic_tier)
    )
    status_val = (
        s.clearance_status.value
        if hasattr(s.clearance_status, "value")
        else str(s.clearance_status)
    )
    return (
        f"[SET_MEDIC: WBGT={float(s.thermal.wbgt_effective_c):.1f}C | "
        f"WC={float(s.thermal.wind_chill_c):.1f}C | "
        f"Dose={float(s.noise.niosh_noise_dose_pct):.1f}% | "
        f"Peak={float(s.noise.peak_impulse_dbc):.1f}dBC | "
        f"EMS={float(s.ems.trauma_eta_min):.1f}min | "
        f"Tier={tier_val} | Status={status_val.upper()}]"
    )


render_set_medic_prompt_token = build_set_medic_prompt_token


# ---------------------------------------------------------------------------
# Domain Profiles & Cross-Department Headcount Extractor
# ---------------------------------------------------------------------------
_DEFAULT_DOMAIN_SET_MEDIC_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "ambient_temp_c": 23.0,
        "globe_temp_c": 25.5,
        "relative_humidity_pct": 45.0,
        "wind_speed_kmh": 10.0,
        "is_outdoor": True,
        "clothing_class": ClothingThermalClassEnum.FR_NOMEX_STUNT,
        "metabolic_load_w": 360.0,
        "active_cooling_or_cover_set": False,
        "ambient_spl_dba": 82.0,
        "peak_impulse_dbc": 118.0,
        "exposure_hours": 8.0,
        "hearing_protection_nrr_db": 25.0,
        "double_protection_active": False,
        "crew_headcount": 42,
        "assigned_medic_count": 2,
        "medic_tier": MedicTierEnum.ALS_AMBULANCE_UNIT,
        "als_ambulance_on_site": True,
        "high_risk_activity": True,
        "nearest_level1_trauma_center": "Metro Regional Level-1 Trauma Center",
        "trauma_eta_min": 9.0,
        "aed_walk_distance_m": 35.0,
        "trauma_kit_class": "ALS Ambulance + Burn + Cardiac AED + Extrication",
    },
    "culinary_asmr": {
        "ambient_temp_c": 22.0,
        "globe_temp_c": 24.0,
        "relative_humidity_pct": 48.0,
        "wind_speed_kmh": 2.0,
        "is_outdoor": False,
        "clothing_class": ClothingThermalClassEnum.COTTON_STANDARD,
        "metabolic_load_w": 240.0,
        "active_cooling_or_cover_set": False,
        "ambient_spl_dba": 71.0,
        "peak_impulse_dbc": 92.0,
        "exposure_hours": 8.0,
        "hearing_protection_nrr_db": 0.0,
        "double_protection_active": False,
        "crew_headcount": 22,
        "assigned_medic_count": 1,
        "medic_tier": MedicTierEnum.ALS_PARAMEDIC,
        "als_ambulance_on_site": False,
        "high_risk_activity": False,
        "nearest_level1_trauma_center": "City General Level-1 Trauma & Burn Center",
        "trauma_eta_min": 8.5,
        "aed_walk_distance_m": 30.0,
        "trauma_kit_class": "ALS Trauma + Thermal Burn Gel + AED",
    },
    "luxury_fashion": {
        "ambient_temp_c": 21.0,
        "globe_temp_c": 22.5,
        "relative_humidity_pct": 44.0,
        "wind_speed_kmh": 3.0,
        "is_outdoor": False,
        "clothing_class": ClothingThermalClassEnum.COTTON_STANDARD,
        "metabolic_load_w": 260.0,
        "active_cooling_or_cover_set": False,
        "ambient_spl_dba": 74.0,
        "peak_impulse_dbc": 96.0,
        "exposure_hours": 8.0,
        "hearing_protection_nrr_db": 0.0,
        "double_protection_active": False,
        "crew_headcount": 28,
        "assigned_medic_count": 1,
        "medic_tier": MedicTierEnum.ALS_PARAMEDIC,
        "als_ambulance_on_site": False,
        "high_risk_activity": False,
        "nearest_level1_trauma_center": "St. Mary Level-1 Trauma Center",
        "trauma_eta_min": 9.0,
        "aed_walk_distance_m": 35.0,
        "trauma_kit_class": "ALS Trauma + Anaphylaxis + AED",
    },
    "kinetic_action": {
        "ambient_temp_c": 22.5,
        "globe_temp_c": 25.0,
        "relative_humidity_pct": 46.0,
        "wind_speed_kmh": 12.0,
        "is_outdoor": True,
        "clothing_class": ClothingThermalClassEnum.FR_NOMEX_STUNT,
        "metabolic_load_w": 415.0,
        "active_cooling_or_cover_set": False,
        "ambient_spl_dba": 84.0,
        "peak_impulse_dbc": 124.0,
        "exposure_hours": 8.0,
        "hearing_protection_nrr_db": 29.0,
        "double_protection_active": False,
        "crew_headcount": 46,
        "assigned_medic_count": 2,
        "medic_tier": MedicTierEnum.ALS_AMBULANCE_UNIT,
        "als_ambulance_on_site": True,
        "high_risk_activity": True,
        "nearest_level1_trauma_center": "County Level-1 Trauma & Stunt Emergency Center",
        "trauma_eta_min": 10.0,
        "aed_walk_distance_m": 40.0,
        "trauma_kit_class": "ALS Ambulance + Spine Board + Tourniquet + Burn + AED",
    },
    "tech_hardware": {
        "ambient_temp_c": 20.5,
        "globe_temp_c": 21.5,
        "relative_humidity_pct": 42.0,
        "wind_speed_kmh": 2.0,
        "is_outdoor": False,
        "clothing_class": ClothingThermalClassEnum.CLEANROOM_TYVEK,
        "metabolic_load_w": 260.0,
        "active_cooling_or_cover_set": False,
        "ambient_spl_dba": 72.0,
        "peak_impulse_dbc": 94.0,
        "exposure_hours": 8.0,
        "hearing_protection_nrr_db": 0.0,
        "double_protection_active": False,
        "crew_headcount": 30,
        "assigned_medic_count": 1,
        "medic_tier": MedicTierEnum.ALS_PARAMEDIC,
        "als_ambulance_on_site": False,
        "high_risk_activity": False,
        "nearest_level1_trauma_center": "University Medical Level-1 Trauma Center",
        "trauma_eta_min": 9.5,
        "aed_walk_distance_m": 40.0,
        "trauma_kit_class": "ALS Trauma + Cleanroom Eyewash + AED",
    },
    "architectural_sanctuary": {
        "ambient_temp_c": 21.5,
        "globe_temp_c": 23.0,
        "relative_humidity_pct": 45.0,
        "wind_speed_kmh": 6.0,
        "is_outdoor": True,
        "clothing_class": ClothingThermalClassEnum.COTTON_STANDARD,
        "metabolic_load_w": 280.0,
        "active_cooling_or_cover_set": False,
        "ambient_spl_dba": 71.0,
        "peak_impulse_dbc": 90.0,
        "exposure_hours": 8.0,
        "hearing_protection_nrr_db": 0.0,
        "double_protection_active": False,
        "crew_headcount": 26,
        "assigned_medic_count": 1,
        "medic_tier": MedicTierEnum.ALS_PARAMEDIC,
        "als_ambulance_on_site": False,
        "high_risk_activity": False,
        "nearest_level1_trauma_center": "Central Valley Level-1 Trauma Center",
        "trauma_eta_min": 10.5,
        "aed_walk_distance_m": 45.0,
        "trauma_kit_class": "ALS Trauma + AED",
    },
}


def get_domain_set_medic_profile(domain_or_bible: Any = "tech_hardware") -> Dict[str, Any]:
    """Returns calibrated Set Medic & occupational physiology profile for a commercial domain."""
    dom = _resolve_domain_str(domain_or_bible)
    return dict(_DEFAULT_DOMAIN_SET_MEDIC_PROFILES.get(dom, _DEFAULT_DOMAIN_SET_MEDIC_PROFILES["tech_hardware"]))


def _extract_bible_crew_headcount(bible: Optional[MasterProductionBible], fallback: int = 35) -> int:
    fb, ok_fb = _safe_int(fallback, min_val=1)
    safe_fb = fb if ok_fb else 35
    if bible is None:
        return safe_fb
    cpc = (
        getattr(bible, "master_crew_payroll_comms", None)
        or getattr(bible, "crew_payroll_comms", None)
    )
    if cpc is not None:
        c, ok = _safe_int(getattr(cpc, "headcount", getattr(cpc, "total_crew_count", None)), min_val=1)
        if ok:
            return c
    sc_m = getattr(bible, "master_set_construction", None) or getattr(bible, "set_construction", None)
    if sc_m is not None:
        c, ok = _safe_int(getattr(sc_m, "max_stage_headcount", None), min_val=1)
        if ok:
            return c
    return safe_fb


# ---------------------------------------------------------------------------
# Fail-Closed Scene Evaluation, Manifest Validation & Safe Self-Healing
# ---------------------------------------------------------------------------
def evaluate_scene_set_medic(
    scene_spec: SceneSetMedicSpec,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Evaluates a SceneSetMedicSpec by recomputing ALL physiology, noise, and EMS physics from raw inputs.

    Never trusts cached derived fields. Returns a rich evaluation dict and synchronizes derived
    metrics, clearance status, holds, remediation notes, and prompt token on scene_spec.
    """
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(scene_spec, "storytelling_mode", "A")
    )
    is_b = eff_mode == "B"
    max_wbgt = MODE_B_MAX_WBGT_EFF_C if is_b else MODE_A_MAX_WBGT_EFF_C
    min_wc = MODE_B_MIN_WIND_CHILL_C if is_b else MODE_A_MIN_WIND_CHILL_C
    max_dose = MODE_B_MAX_NOISE_DOSE_PCT if is_b else MODE_A_MAX_NOISE_DOSE_PCT
    max_eta = MODE_B_MAX_TRAUMA_ETA_MIN if is_b else MODE_A_MAX_TRAUMA_ETA_MIN

    issues: List[str] = []
    non_healable_holds: List[str] = []
    remediation_notes: List[str] = []

    th = scene_spec.thermal
    ns = scene_spec.noise
    ems = scene_spec.ems

    # 1. Thermal Physiology (WBGT & Wind Chill)
    raw_wbgt, eff_wbgt, caf_c, ok_wbgt = _compute_wbgt_effective_raw(
        th.ambient_temp_c,
        th.globe_temp_c,
        th.relative_humidity_pct,
        th.is_outdoor,
        th.clothing_class,
    )
    raw_wc, ok_wc = _compute_wind_chill_raw(th.ambient_temp_c, th.wind_speed_kmh)
    active_cooling = _parse_strict_bool(th.active_cooling_or_cover_set, default=False, default_on_invalid=False)

    # Crew headcount & hydration
    hc, ok_hc = _safe_int(ems.crew_headcount, min_val=1)
    safe_hc = hc if ok_hc else 1
    hydration_lph = compute_crew_hydration_lph(eff_wbgt if ok_wbgt else 99.0, safe_hc)
    work_rest = _derive_work_rest_label(eff_wbgt)

    th.clothing_adjustment_c = round(caf_c, 2)
    th.wbgt_raw_c = round(raw_wbgt, 2)
    th.wbgt_effective_c = round(eff_wbgt, 2)
    th.wind_chill_c = round(raw_wc, 2)
    th.hydration_liters_per_hr = round(hydration_lph, 2)
    th.work_rest_ratio_label = work_rest

    if not ok_wbgt:
        non_healable_holds.append("HEAT_STROKE_STOP_WORK_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} invalid or out-of-range thermal WBGT parameters "
            f"(Ta={th.ambient_temp_c}, Tg={th.globe_temp_c}, RH={th.relative_humidity_pct}); fail-closed HEAT_STROKE_STOP_WORK_HOLD."
        )
    elif eff_wbgt > HEAT_STROKE_STOP_WORK_WBGT_C and not active_cooling:
        non_healable_holds.append("HEAT_STROKE_STOP_WORK_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} effective WBGT {eff_wbgt:.2f}C exceeds stop-work ceiling "
            f"{HEAT_STROKE_STOP_WORK_WBGT_C:.1f}C without active cooling or cover set."
        )
    elif eff_wbgt > max_wbgt:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} effective WBGT {eff_wbgt:.2f}C exceeds Mode {eff_mode} "
            f"threshold ({max_wbgt:.1f}C)."
        )
        remediation_notes.append(
            f"Enforce {work_rest} schedule, shade/misting cooling, and {hydration_lph:.2f} L/hr crew hydration."
        )

    if not ok_wc:
        non_healable_holds.append("HYPOTHERMIA_FROSTBITE_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} invalid wind chill parameters "
            f"(Ta={th.ambient_temp_c}, wind={th.wind_speed_kmh} km/h); fail-closed HYPOTHERMIA_FROSTBITE_HOLD."
        )
    elif raw_wc < HYPOTHERMIA_FROSTBITE_WIND_CHILL_C:
        non_healable_holds.append("HYPOTHERMIA_FROSTBITE_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} wind chill {raw_wc:.2f}C is below hypothermia/frostbite stop-work "
            f"floor ({HYPOTHERMIA_FROSTBITE_WIND_CHILL_C:.1f}C)."
        )
    elif raw_wc < min_wc:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} wind chill {raw_wc:.2f}C below Mode {eff_mode} floor ({min_wc:.1f}C)."
        )
        remediation_notes.append("Deploy heated warming tents, thermal outerwear, and rotated cold-exposure shifts.")

    # 2. NIOSH Noise Dosimetry & Acoustic Trauma Impulse
    l_eff, t_allow, dose_pct, ok_noise = _compute_niosh_noise_dose_raw(
        ns.ambient_spl_dba,
        ns.exposure_hours,
        ns.hearing_protection_nrr_db,
        ns.double_protection_active,
    )
    peak_dbc, ok_peak = _safe_finite_float(ns.peak_impulse_dbc)

    ns.effective_spl_dba = round(l_eff, 2)
    ns.allowable_hours = round(t_allow, 3)
    ns.niosh_noise_dose_pct = round(dose_pct, 2)

    if not ok_peak or peak_dbc < 0.0:
        non_healable_holds.append("ACOUSTIC_TRAUMA_IMPULSE_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} invalid peak impulse SPL ({ns.peak_impulse_dbc}); "
            "fail-closed ACOUSTIC_TRAUMA_IMPULSE_HOLD."
        )
    elif peak_dbc > ACOUSTIC_TRAUMA_PEAK_DBC:
        non_healable_holds.append("ACOUSTIC_TRAUMA_IMPULSE_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} peak impulse {peak_dbc:.1f} dBC exceeds "
            f"{ACOUSTIC_TRAUMA_PEAK_DBC:.1f} dBC acoustic trauma ceiling."
        )

    if not ok_noise:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} invalid NIOSH noise dosimetry parameters "
            f"(SPL={ns.ambient_spl_dba}, hours={ns.exposure_hours}, NRR={ns.hearing_protection_nrr_db})."
        )
        remediation_notes.append("Audit sound pressure meter readings and enforce calibrated hearing protection.")
    elif dose_pct > max_dose:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} NIOSH noise dose {dose_pct:.1f}% exceeds Mode {eff_mode} "
            f"ceiling ({max_dose:.1f}%)."
        )
        remediation_notes.append(
            "Issue NRR 33 dB hearing protection with double-protection earmuffs to lower effective SPL."
        )

    # 3. EMS Trauma Readiness, Medic Staffing Ratio & AED Distance
    tier_enum, ok_tier = _parse_medic_tier(ems.medic_tier)
    trauma_eta, ok_eta = _safe_finite_float(ems.trauma_eta_min)
    aed_dist, ok_aed = _safe_finite_float(ems.aed_walk_distance_m)
    assigned_medics, ok_medics = _safe_int(ems.assigned_medic_count, min_val=0)
    als_on_site = _parse_strict_bool(ems.als_ambulance_on_site, default=False, default_on_invalid=False)
    high_risk = _parse_strict_bool(ems.high_risk_activity, default=False, default_on_invalid=True)

    # als_ambulance_on_site only waives trauma ETA when paired with ALS-qualified medic tier
    als_qualified_on_site = als_on_site and tier_enum in (
        MedicTierEnum.ALS_PARAMEDIC,
        MedicTierEnum.ALS_AMBULANCE_UNIT,
    )

    req_medics = max(1, math.ceil(safe_hc / float(CREW_PER_MEDIC_RATIO)))

    ems_hard_hold = False
    if not ok_tier or tier_enum is None:
        ems_hard_hold = True
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} invalid medic tier ({ems.medic_tier}); fail-closed EMS_TRAUMA_STANDBY_HOLD."
        )
    if als_on_site and tier_enum == MedicTierEnum.EMT_BASIC:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} contradictory EMS configuration: als_ambulance_on_site=True "
            "cannot be staffed by EMT-Basic tier; ALS Paramedic or ALS Ambulance Unit required."
        )
        remediation_notes.append("Upgrade on-site ambulance staffing to ALS Paramedic or ALS Ambulance Unit.")
    if not ok_eta or trauma_eta < 0.0:
        ems_hard_hold = True
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} invalid trauma center ETA ({ems.trauma_eta_min}); fail-closed EMS_TRAUMA_STANDBY_HOLD."
        )
    elif trauma_eta > EMS_TRAUMA_HARD_ETA_MIN and not als_qualified_on_site:
        ems_hard_hold = True
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} Level-1 Trauma ETA {trauma_eta:.1f} min exceeds "
            f"{EMS_TRAUMA_HARD_ETA_MIN:.1f} min without an ALS-qualified on-site ambulance unit."
        )
    elif trauma_eta > max_eta and not als_qualified_on_site:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} Level-1 Trauma ETA {trauma_eta:.1f} min exceeds Mode {eff_mode} "
            f"threshold ({max_eta:.1f} min) without an ALS-qualified on-site ambulance."
        )
        remediation_notes.append("Stage dedicated ALS ambulance with ALS staffing on-site or confirm closer trauma routing.")

    if high_risk and tier_enum == MedicTierEnum.EMT_BASIC:
        ems_hard_hold = True
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} high-risk activity strictly prohibits EMT-Basic standby; "
            "ALS Paramedic or ALS Ambulance Unit required."
        )

    if ems_hard_hold:
        non_healable_holds.append("EMS_TRAUMA_STANDBY_HOLD")

    if not ok_hc:
        issues.append(f"Scene S{scene_spec.scene_number:02d} invalid crew headcount ({ems.crew_headcount}).")
        remediation_notes.append("Verify crew headcount from call sheet and assign >= 1 medic per 50 crew.")
    if not ok_medics or assigned_medics < req_medics:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} assigned medics ({ems.assigned_medic_count}) < required "
            f"{req_medics} for {safe_hc} crew (1:50 ratio)."
        )
        remediation_notes.append(f"Increase on-set medic staffing to at least {req_medics}.")

    if not ok_aed or aed_dist < 0.0 or aed_dist > MAX_AED_WALK_DISTANCE_M:
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} AED walk distance ({ems.aed_walk_distance_m}m) exceeds "
            f"{MAX_AED_WALK_DISTANCE_M:.1f}m ceiling (<= 3 min cardiac access)."
        )
        remediation_notes.append(f"Relocate mobile AED station within {MAX_AED_WALK_DISTANCE_M:.0f}m of active set.")

    # Deduplicate non-healable holds preserving priority order
    dedup_holds: List[str] = []
    for h in (
        "HEAT_STROKE_STOP_WORK_HOLD",
        "HYPOTHERMIA_FROSTBITE_HOLD",
        "ACOUSTIC_TRAUMA_IMPULSE_HOLD",
        "EMS_TRAUMA_STANDBY_HOLD",
    ):
        if h in non_healable_holds:
            dedup_holds.append(h)

    # Clearance status priority
    if "HEAT_STROKE_STOP_WORK_HOLD" in dedup_holds:
        clearance = SetMedicClearanceEnum.HEAT_STROKE_STOP_WORK_HOLD
    elif "HYPOTHERMIA_FROSTBITE_HOLD" in dedup_holds:
        clearance = SetMedicClearanceEnum.HYPOTHERMIA_FROSTBITE_HOLD
    elif "ACOUSTIC_TRAUMA_IMPULSE_HOLD" in dedup_holds:
        clearance = SetMedicClearanceEnum.ACOUSTIC_TRAUMA_IMPULSE_HOLD
    elif "EMS_TRAUMA_STANDBY_HOLD" in dedup_holds:
        clearance = SetMedicClearanceEnum.EMS_TRAUMA_STANDBY_HOLD
    elif issues:
        clearance = SetMedicClearanceEnum.REMEDIATION_REQUIRED
    else:
        clearance = SetMedicClearanceEnum.CLEARED

    compliant = (clearance == SetMedicClearanceEnum.CLEARED) and (len(issues) == 0) and (len(dedup_holds) == 0)

    scene_spec.storytelling_mode = eff_mode
    scene_spec.clearance_status = clearance
    scene_spec.non_healable_holds = list(dedup_holds)
    scene_spec.remediation_notes = list(remediation_notes)
    scene_spec.prompt_token = build_set_medic_prompt_token(scene_spec)

    return {
        "scene_number": scene_spec.scene_number,
        "scene_title": scene_spec.scene_title,
        "storytelling_mode": eff_mode,
        "compliant": compliant,
        "cleared": compliant,
        "clearance_status": clearance,
        "issues": list(issues),
        "non_healable_holds": list(dedup_holds),
        "remediation_notes": list(remediation_notes),
        "wbgt_raw_c": round(raw_wbgt, 2),
        "wbgt_effective_c": round(eff_wbgt, 2),
        "clothing_adjustment_c": round(caf_c, 2),
        "wind_chill_c": round(raw_wc, 2),
        "work_rest_ratio_label": work_rest,
        "hydration_liters_per_hr": round(hydration_lph, 2),
        "effective_spl_dba": round(l_eff, 2),
        "allowable_hours": round(t_allow, 3),
        "niosh_noise_dose_pct": round(dose_pct, 2),
        "peak_impulse_dbc": round(peak_dbc, 2) if ok_peak else 999.0,
        "trauma_eta_min": round(trauma_eta, 2) if ok_eta else 999.0,
        "aed_walk_distance_m": round(aed_dist, 2) if ok_aed else 999.0,
        "required_medic_count": req_medics,
        "prompt_token": scene_spec.prompt_token,
    }


def validate_set_medic_manifest(
    manifest: MasterSetMedicManifest,
    storytelling_mode: Optional[Any] = None,
) -> Dict[str, Any]:
    """Recomputes every scene from raw physics (never trusts cached fields) and returns audit report."""
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(manifest, "storytelling_mode", "A")
    )

    if not manifest.scenes:
        manifest.storytelling_mode = eff_mode
        manifest.cleared = False
        manifest.clearance_status = SetMedicClearanceEnum.REMEDIATION_REQUIRED
        manifest.non_healable_holds = []
        manifest.violations = [
            "Empty Set Medic scenes list: cannot clear occupational physiology manifest without evaluated scenes."
        ]
        manifest.summary = "Set Medic manifest FAIL-CLOSED (0 scenes evaluated)."
        return {
            "compliant": False,
            "cleared": False,
            "storytelling_mode": eff_mode,
            "clearance_status": SetMedicClearanceEnum.REMEDIATION_REQUIRED,
            "issues": list(manifest.violations),
            "non_healable_holds": [],
            "scene_reports": [],
            "max_wbgt_effective_c": 0.0,
            "min_wind_chill_c": 0.0,
            "max_niosh_noise_dose_pct": 0.0,
            "max_peak_impulse_dbc": 0.0,
            "max_trauma_eta_min": 0.0,
            "total_hydration_liters_hr": 0.0,
        }

    scene_reports: List[Dict[str, Any]] = []
    all_issues: List[str] = []
    agg_holds: List[str] = []
    statuses: set[SetMedicClearanceEnum] = set()

    for sc in manifest.scenes:
        rep = evaluate_scene_set_medic(sc, storytelling_mode=eff_mode)
        scene_reports.append(rep)
        all_issues.extend(rep["issues"])
        for h in rep["non_healable_holds"]:
            if h not in agg_holds:
                agg_holds.append(h)
        statuses.add(rep["clearance_status"])

    # Order holds by canonical severity
    ordered_holds = [
        h
        for h in (
            "HEAT_STROKE_STOP_WORK_HOLD",
            "HYPOTHERMIA_FROSTBITE_HOLD",
            "ACOUSTIC_TRAUMA_IMPULSE_HOLD",
            "EMS_TRAUMA_STANDBY_HOLD",
        )
        if h in agg_holds
    ]

    if SetMedicClearanceEnum.HEAT_STROKE_STOP_WORK_HOLD in statuses:
        overall_status = SetMedicClearanceEnum.HEAT_STROKE_STOP_WORK_HOLD
    elif SetMedicClearanceEnum.HYPOTHERMIA_FROSTBITE_HOLD in statuses:
        overall_status = SetMedicClearanceEnum.HYPOTHERMIA_FROSTBITE_HOLD
    elif SetMedicClearanceEnum.ACOUSTIC_TRAUMA_IMPULSE_HOLD in statuses:
        overall_status = SetMedicClearanceEnum.ACOUSTIC_TRAUMA_IMPULSE_HOLD
    elif SetMedicClearanceEnum.EMS_TRAUMA_STANDBY_HOLD in statuses:
        overall_status = SetMedicClearanceEnum.EMS_TRAUMA_STANDBY_HOLD
    elif all_issues:
        overall_status = SetMedicClearanceEnum.REMEDIATION_REQUIRED
    else:
        overall_status = SetMedicClearanceEnum.CLEARED

    max_wbgt = max((r["wbgt_effective_c"] for r in scene_reports), default=0.0)
    min_wc = min((r["wind_chill_c"] for r in scene_reports), default=20.0)
    max_dose = max((r["niosh_noise_dose_pct"] for r in scene_reports), default=0.0)
    max_peak = max((r["peak_impulse_dbc"] for r in scene_reports), default=0.0)
    max_eta = max((r["trauma_eta_min"] for r in scene_reports), default=0.0)
    total_hyd = max((r["hydration_liters_per_hr"] for r in scene_reports), default=0.0)
    cleared = (overall_status == SetMedicClearanceEnum.CLEARED) and (len(all_issues) == 0) and (len(ordered_holds) == 0)

    manifest.storytelling_mode = eff_mode
    manifest.max_wbgt_effective_c = round(max_wbgt, 2)
    manifest.min_wind_chill_c = round(min_wc, 2)
    manifest.max_niosh_noise_dose_pct = round(max_dose, 2)
    manifest.max_peak_impulse_dbc = round(max_peak, 2)
    manifest.max_trauma_eta_min = round(max_eta, 2)
    manifest.total_hydration_liters_hr = round(total_hyd, 2)
    manifest.cleared = cleared
    manifest.clearance_status = overall_status
    manifest.non_healable_holds = list(ordered_holds)
    manifest.violations = list(all_issues)

    if not manifest.set_medic_token:
        seed = (
            f"{manifest.project_title}|{manifest.domain_archetype}|{eff_mode}|"
            f"{len(manifest.scenes)}|{max_wbgt:.2f}|{min_wc:.2f}|{max_dose:.1f}|{max_eta:.1f}"
        )
        manifest.set_medic_token = f"MED-{hashlib.sha1(seed.encode('utf-8')).hexdigest()[:10].upper()}"

    manifest.prompt_token = build_set_medic_prompt_token(manifest)
    manifest.summary = (
        f"Set Medic ({eff_mode}): {len(manifest.scenes)} scenes | Max WBGT={max_wbgt:.1f}C | "
        f"Min WC={min_wc:.1f}C | Max Dose={max_dose:.1f}% | Max Peak={max_peak:.1f}dBC | "
        f"Max EMS ETA={max_eta:.1f}min | Hydration={total_hyd:.2f}L/hr | Status={overall_status.value.upper()}"
    )

    return {
        "compliant": cleared,
        "cleared": cleared,
        "storytelling_mode": eff_mode,
        "clearance_status": overall_status,
        "issues": list(all_issues),
        "non_healable_holds": list(ordered_holds),
        "scene_reports": scene_reports,
        "max_wbgt_effective_c": manifest.max_wbgt_effective_c,
        "min_wind_chill_c": manifest.min_wind_chill_c,
        "max_niosh_noise_dose_pct": manifest.max_niosh_noise_dose_pct,
        "max_peak_impulse_dbc": manifest.max_peak_impulse_dbc,
        "max_trauma_eta_min": manifest.max_trauma_eta_min,
        "total_hydration_liters_hr": manifest.total_hydration_liters_hr,
    }


def heal_set_medic_manifest(
    manifest: MasterSetMedicManifest,
    storytelling_mode: Optional[Any] = None,
) -> MasterSetMedicManifest:
    """Safely remediates healable Set Medic issues while STRICTLY preserving all 4 non-healable holds.

    Healable remediations:
    - Noise dose overruns (when peak_impulse_dbc <= 140.0): upgrade hearing_protection_nrr_db to 33.0
      and enable double_protection_active if still needed.
    - Medic staffing ratio shortfalls: raise assigned_medic_count to ceil(crew_headcount / 50).
    - AED walk distance > 90m: relocate AED station to 45.0 m.
    - Recalibrate work/rest ratio label and hydration provisioning.

    Non-healable holds (NEVER masked or forged):
    - HEAT_STROKE_STOP_WORK_HOLD (never flips active_cooling_or_cover_set or tampers ambient/globe temps)
    - HYPOTHERMIA_FROSTBITE_HOLD (never tampers ambient temp or wind speed)
    - ACOUSTIC_TRAUMA_IMPULSE_HOLD (never reduces peak_impulse_dbc)
    - EMS_TRAUMA_STANDBY_HOLD (never flips als_ambulance_on_site, medic_tier, or trauma_eta_min)
    """
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(manifest, "storytelling_mode", "A")
    )
    max_dose = MODE_B_MAX_NOISE_DOSE_PCT if eff_mode == "B" else MODE_A_MAX_NOISE_DOSE_PCT

    healed = manifest.model_copy(deep=True)
    # Capture initial non-healable holds keyed by positional index (never clobbered by duplicate scene_number)
    initial_holds_by_idx: Dict[int, List[str]] = {}
    for idx, sc in enumerate(healed.scenes):
        pre_rep = evaluate_scene_set_medic(sc, storytelling_mode=eff_mode)
        initial_holds_by_idx[idx] = list(pre_rep["non_healable_holds"])

        # 1. Healable noise dose remediation (ONLY if peak_impulse_dbc <= 140.0 and valid)
        peak_val, ok_peak = _safe_finite_float(sc.noise.peak_impulse_dbc)
        if ok_peak and peak_val <= ACOUSTIC_TRAUMA_PEAK_DBC and pre_rep["niosh_noise_dose_pct"] > max_dose:
            if sc.noise.hearing_protection_nrr_db < 33.0:
                sc.noise.hearing_protection_nrr_db = 33.0
            _, _, test_dose, ok_t = _compute_niosh_noise_dose_raw(
                sc.noise.ambient_spl_dba,
                sc.noise.exposure_hours,
                sc.noise.hearing_protection_nrr_db,
                _parse_strict_bool(sc.noise.double_protection_active, default=False, default_on_invalid=False),
            )
            if ok_t and test_dose > max_dose:
                sc.noise.double_protection_active = True

        # 2. Healable medic staffing ratio remediation
        hc, ok_hc = _safe_int(sc.ems.crew_headcount, min_val=1)
        if ok_hc:
            req_medics = max(1, math.ceil(hc / float(CREW_PER_MEDIC_RATIO)))
            if sc.ems.assigned_medic_count < req_medics:
                sc.ems.assigned_medic_count = req_medics

        # 3. Healable AED walk distance remediation
        aed_d, ok_aed = _safe_finite_float(sc.ems.aed_walk_distance_m)
        if not ok_aed or aed_d < 0.0 or aed_d > MAX_AED_WALK_DISTANCE_M:
            sc.ems.aed_walk_distance_m = 45.0

        # 4. Recalibrate work/rest ratio label from raw WBGT
        sc.thermal.work_rest_ratio_label = _derive_work_rest_label(pre_rep["wbgt_effective_c"])

    # Re-validate entire manifest from raw physics
    validate_set_medic_manifest(healed, storytelling_mode=eff_mode)

    # Hard invariant guarantee: if any scene originally had a non-healable hold, it MUST remain un-cleared
    for idx, sc in enumerate(healed.scenes):
        orig_holds = initial_holds_by_idx.get(idx, [])
        for h in orig_holds:
            if h not in sc.non_healable_holds:
                sc.non_healable_holds.append(h)
            if h not in healed.non_healable_holds:
                healed.non_healable_holds.append(h)
        if orig_holds and sc.clearance_status == SetMedicClearanceEnum.CLEARED:
            sc.clearance_status = SetMedicClearanceEnum(orig_holds[0].lower())
    if healed.non_healable_holds:
        healed.cleared = False
        if healed.clearance_status == SetMedicClearanceEnum.CLEARED:
            healed.clearance_status = SetMedicClearanceEnum(healed.non_healable_holds[0].lower())

    return healed


# ---------------------------------------------------------------------------
# Manifest Compilation & Telemetry Extraction
# ---------------------------------------------------------------------------
def compile_set_medic_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterSetMedicManifest:
    """Compiles and validates MasterSetMedicManifest across all scenes in MasterProductionBible."""
    dom = _resolve_domain_str(bible)
    prof = get_domain_set_medic_profile(dom)
    if domain_profile:
        prof.update(domain_profile)

    eff_mode = normalize_storytelling_mode(bible)
    proj_title = str(getattr(bible, "project_title", "") or "Commercial Production")
    existing_m = getattr(bible, "master_set_medic", None) or getattr(bible, "set_medic", None)
    raw_scenes = list(getattr(bible, "scenes", None) or [])

    scene_specs: List[SceneSetMedicSpec] = []
    if raw_scenes:
        existing_lookup: Dict[int, SceneSetMedicSpec] = {}
        if existing_m is not None and getattr(existing_m, "scenes", None):
            for s in existing_m.scenes:
                existing_lookup[int(s.scene_number)] = s

        headcount = _extract_bible_crew_headcount(bible, int(prof.get("crew_headcount", 35)))
        req_medics = max(int(prof.get("assigned_medic_count", 1)), math.ceil(headcount / float(CREW_PER_MEDIC_RATIO)))

        for idx, sc in enumerate(raw_scenes, start=1):
            _raw_idx = getattr(sc, "scene_index", None)
            s_num = int(_raw_idx) if _raw_idx is not None else idx
            s_title = str(getattr(sc, "scene_title", f"Scene {s_num}") or f"Scene {s_num}")
            sc_spec = getattr(sc, "set_medic_spec", None)

            if sc_spec is not None:
                spec_copy = sc_spec.model_copy(deep=True)
            elif s_num in existing_lookup:
                spec_copy = existing_lookup[s_num].model_copy(deep=True)
            else:
                cloth_enum, _ = _parse_clothing_class(prof.get("clothing_class", ClothingThermalClassEnum.COTTON_STANDARD))
                tier_enum, _ = _parse_medic_tier(prof.get("medic_tier", MedicTierEnum.ALS_PARAMEDIC))
                spec_copy = SceneSetMedicSpec(
                    scene_number=s_num,
                    scene_title=s_title,
                    storytelling_mode=eff_mode,
                    thermal=ThermalPhysiologySpec(
                        ambient_temp_c=float(prof["ambient_temp_c"]),
                        globe_temp_c=float(prof["globe_temp_c"]),
                        relative_humidity_pct=float(prof["relative_humidity_pct"]),
                        wind_speed_kmh=float(prof["wind_speed_kmh"]),
                        is_outdoor=_parse_strict_bool(prof["is_outdoor"], True),
                        clothing_class=cloth_enum or ClothingThermalClassEnum.COTTON_STANDARD,
                        metabolic_load_w=float(prof["metabolic_load_w"]),
                        active_cooling_or_cover_set=_parse_strict_bool(prof.get("active_cooling_or_cover_set", False), default=False, default_on_invalid=False),
                    ),
                    noise=NoiseDosimetrySpec(
                        ambient_spl_dba=float(prof["ambient_spl_dba"]),
                        peak_impulse_dbc=float(prof["peak_impulse_dbc"]),
                        exposure_hours=float(prof["exposure_hours"]),
                        hearing_protection_nrr_db=float(prof["hearing_protection_nrr_db"]),
                        double_protection_active=_parse_strict_bool(prof.get("double_protection_active", False), default=False, default_on_invalid=False),
                    ),
                    ems=EmsTraumaReadinessSpec(
                        crew_headcount=headcount,
                        assigned_medic_count=req_medics,
                        medic_tier=tier_enum or MedicTierEnum.ALS_PARAMEDIC,
                        als_ambulance_on_site=_parse_strict_bool(prof.get("als_ambulance_on_site", False), default=False, default_on_invalid=False),
                        high_risk_activity=_parse_strict_bool(prof.get("high_risk_activity", False), default=False, default_on_invalid=True),
                        nearest_level1_trauma_center=str(prof.get("nearest_level1_trauma_center", "Metro Level-1 Trauma Center")),
                        trauma_eta_min=float(prof["trauma_eta_min"]),
                        aed_walk_distance_m=float(prof["aed_walk_distance_m"]),
                        trauma_kit_class=str(prof.get("trauma_kit_class", "ALS Trauma + Burn + AED")),
                    ),
                )
            evaluate_scene_set_medic(spec_copy, storytelling_mode=eff_mode)
            try:
                sc.set_medic_spec = spec_copy
            except Exception:
                pass
            scene_specs.append(spec_copy)
    elif existing_m is not None and getattr(existing_m, "scenes", None):
        for s in existing_m.scenes:
            spec_copy = s.model_copy(deep=True)
            evaluate_scene_set_medic(spec_copy, storytelling_mode=eff_mode)
            scene_specs.append(spec_copy)

    manifest = MasterSetMedicManifest(
        project_title=proj_title,
        domain_archetype=dom,
        storytelling_mode=eff_mode,
        scenes=scene_specs,
    )
    validate_set_medic_manifest(manifest, storytelling_mode=eff_mode)

    try:
        setattr(bible, "master_set_medic", manifest)
    except Exception:
        pass
    return manifest


synthesize_set_medic_manifest = compile_set_medic_manifest


def get_set_medic_telemetry_metrics(manifest: MasterSetMedicManifest) -> Dict[str, Any]:
    """Returns exactly the 8 zero-leak SAFE_KEYS telemetry metrics for PM-FEAT-077 Set Medic."""
    return {
        "set_medic_token": str(manifest.set_medic_token or ""),
        "medic_max_wbgt_eff_c": float(manifest.max_wbgt_effective_c),
        "medic_min_wind_chill_c": float(manifest.min_wind_chill_c),
        "medic_max_noise_dose_pct": float(manifest.max_niosh_noise_dose_pct),
        "medic_max_peak_dbc": float(manifest.max_peak_impulse_dbc),
        "medic_max_ems_eta_min": float(manifest.max_trauma_eta_min),
        "medic_hydration_liters_hr": float(manifest.total_hydration_liters_hr),
        "set_medic_cleared": bool(manifest.cleared),
    }


# ---------------------------------------------------------------------------
# Artifact Compilers & Exporters (JSON, CSV, Markdown)
# ---------------------------------------------------------------------------
def _resolve_manifest(
    manifest_or_bible: Union[MasterSetMedicManifest, MasterProductionBible],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterSetMedicManifest] = None,
) -> MasterSetMedicManifest:
    if manifest is not None:
        return manifest
    if isinstance(manifest_or_bible, MasterSetMedicManifest):
        return manifest_or_bible
    existing = getattr(manifest_or_bible, "master_set_medic", None) or getattr(
        manifest_or_bible, "set_medic", None
    )
    if existing is not None and isinstance(existing, MasterSetMedicManifest):
        return existing
    return compile_set_medic_manifest(manifest_or_bible, domain_profile=domain_profile)


def _resolve_export_path(output_dir: Union[str, Path], default_filename: str) -> Path:
    p = Path(output_dir)
    if p.suffix.lower() in (".json", ".csv", ".md") and not p.is_dir():
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    p.mkdir(parents=True, exist_ok=True)
    return p / default_filename


def compile_set_medic_json(
    manifest_or_bible: Union[MasterSetMedicManifest, MasterProductionBible],
    manifest: Optional[MasterSetMedicManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles indented JSON string for set_medic_health_manifest.json."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    return json.dumps(m.model_dump(mode="json"), indent=2)


def compile_wbgt_noise_dosimetry_csv(
    manifest_or_bible: Union[MasterSetMedicManifest, MasterProductionBible],
    manifest: Optional[MasterSetMedicManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles formula-neutralized CSV ledger for WBGT thermal stress, wind chill & NIOSH noise dosimetry."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "Scene",
            "Scene Title",
            "Mode",
            "Outdoor",
            "Ambient Temp (C)",
            "Globe Temp (C)",
            "RH (%)",
            "Wind (km/h)",
            "Clothing Class",
            "CAF (C)",
            "WBGT Raw (C)",
            "WBGT Effective (C)",
            "Wind Chill (C)",
            "Work/Rest Ratio",
            "Hydration (L/hr)",
            "Ambient SPL (dBA)",
            "NRR (dB)",
            "Double Prot",
            "Effective SPL (dBA)",
            "Allowable Hrs",
            "NIOSH Dose (%)",
            "Peak Impulse (dBC)",
            "Clearance Status",
        ]
    )
    for sc in m.scenes:
        th = sc.thermal
        ns = sc.noise
        cloth_val = th.clothing_class.value if hasattr(th.clothing_class, "value") else str(th.clothing_class)
        st_val = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        writer.writerow(
            [
                sc.scene_number,
                neutralize_csv_cell(sc.scene_title),
                neutralize_csv_cell(sc.storytelling_mode),
                neutralize_csv_cell(str(th.is_outdoor)),
                f"{th.ambient_temp_c:.1f}",
                f"{th.globe_temp_c:.1f}",
                f"{th.relative_humidity_pct:.1f}",
                f"{th.wind_speed_kmh:.1f}",
                neutralize_csv_cell(cloth_val),
                f"{th.clothing_adjustment_c:.1f}",
                f"{th.wbgt_raw_c:.2f}",
                f"{th.wbgt_effective_c:.2f}",
                f"{th.wind_chill_c:.2f}",
                neutralize_csv_cell(th.work_rest_ratio_label),
                f"{th.hydration_liters_per_hr:.2f}",
                f"{ns.ambient_spl_dba:.1f}",
                f"{ns.hearing_protection_nrr_db:.1f}",
                neutralize_csv_cell(str(ns.double_protection_active)),
                f"{ns.effective_spl_dba:.2f}",
                f"{ns.allowable_hours:.3f}",
                f"{ns.niosh_noise_dose_pct:.2f}",
                f"{ns.peak_impulse_dbc:.1f}",
                neutralize_csv_cell(st_val),
            ]
        )
    return output.getvalue()


def compile_ems_trauma_response_csv(
    manifest_or_bible: Union[MasterSetMedicManifest, MasterProductionBible],
    manifest: Optional[MasterSetMedicManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles formula-neutralized CSV ledger for EMS standby tier, Level-1 trauma ETA & AED access."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "Scene",
            "Scene Title",
            "Crew Headcount",
            "Assigned Medics",
            "Required Medics",
            "Medic Tier",
            "ALS Ambulance On-Site",
            "High-Risk Activity",
            "Nearest Level-1 Trauma Center",
            "Trauma ETA (min)",
            "AED Walk Dist (m)",
            "Trauma Kit Class",
            "Non-Healable Holds",
            "Clearance Status",
        ]
    )
    for sc in m.scenes:
        ems = sc.ems
        req_m = max(1, math.ceil(max(1, ems.crew_headcount) / float(CREW_PER_MEDIC_RATIO)))
        tier_val = ems.medic_tier.value if hasattr(ems.medic_tier, "value") else str(ems.medic_tier)
        st_val = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        holds_str = ";".join(sc.non_healable_holds) if sc.non_healable_holds else "NONE"
        writer.writerow(
            [
                sc.scene_number,
                neutralize_csv_cell(sc.scene_title),
                ems.crew_headcount,
                ems.assigned_medic_count,
                req_m,
                neutralize_csv_cell(tier_val),
                neutralize_csv_cell(str(ems.als_ambulance_on_site)),
                neutralize_csv_cell(str(ems.high_risk_activity)),
                neutralize_csv_cell(ems.nearest_level1_trauma_center),
                f"{ems.trauma_eta_min:.1f}",
                f"{ems.aed_walk_distance_m:.1f}",
                neutralize_csv_cell(ems.trauma_kit_class),
                neutralize_csv_cell(holds_str),
                neutralize_csv_cell(st_val),
            ]
        )
    return output.getvalue()


def compile_set_medic_emergency_brief_md(
    manifest_or_bible: Union[MasterSetMedicManifest, MasterProductionBible],
    manifest: Optional[MasterSetMedicManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles executive Set Medic & Occupational Physiology Emergency Brief Markdown."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    status_val = m.clearance_status.value if hasattr(m.clearance_status, "value") else str(m.clearance_status)
    lines: List[str] = [
        "# Set Medic & Occupational Physiology Emergency Brief",
        f"**Project**: {m.project_title or 'Commercial Production'}",
        f"**Set Medic Token**: `{m.set_medic_token}` | **Domain**: `{m.domain_archetype}` | **Mode**: `Mode {m.storytelling_mode}`",
        "",
        "## Executive Physiology & EMS Readiness KPIs",
        f"- **Max Effective WBGT**: `{m.max_wbgt_effective_c:.2f} C` (Mode A <= `{MODE_A_MAX_WBGT_EFF_C:.1f} C`, Mode B <= `{MODE_B_MAX_WBGT_EFF_C:.1f} C`, Stop-Work > `{HEAT_STROKE_STOP_WORK_WBGT_C:.1f} C`)",
        f"- **Min Wind Chill**: `{m.min_wind_chill_c:.2f} C` (Mode A >= `{MODE_A_MIN_WIND_CHILL_C:.1f} C`, Mode B >= `{MODE_B_MIN_WIND_CHILL_C:.1f} C`, Frostbite Hold < `{HYPOTHERMIA_FROSTBITE_WIND_CHILL_C:.1f} C`)",
        f"- **Max NIOSH Noise Dose**: `{m.max_niosh_noise_dose_pct:.1f}%` (Mode A <= `{MODE_A_MAX_NOISE_DOSE_PCT:.0f}%`, Mode B <= `{MODE_B_MAX_NOISE_DOSE_PCT:.0f}%`)",
        f"- **Max Peak Acoustic Impulse**: `{m.max_peak_impulse_dbc:.1f} dBC` (Trauma Ceiling <= `{ACOUSTIC_TRAUMA_PEAK_DBC:.1f} dBC`)",
        f"- **Max Level-1 Trauma ETA**: `{m.max_trauma_eta_min:.1f} min` (Mode A <= `{MODE_A_MAX_TRAUMA_ETA_MIN:.0f} min`, Mode B <= `{MODE_B_MAX_TRAUMA_ETA_MIN:.0f} min`, Hard Hold > `{EMS_TRAUMA_HARD_ETA_MIN:.0f} min` without ALS)",
        f"- **Peak Crew Hydration Provisioning**: `{m.total_hydration_liters_hr:.2f} L/hr`",
        f"- **Overall Clearance**: `{m.cleared}` (Status: `{status_val}`, Non-Healable Holds: `{', '.join(m.non_healable_holds) or 'NONE'}`)",
        "",
        "## Scene-by-Scene Occupational Physiology & EMS Matrix",
        "| Scene | WBGT Eff (C) | Wind Chill (C) | Work/Rest | Hydration (L/hr) | NIOSH Dose (%) | Peak (dBC) | EMS Tier | Trauma ETA | AED (m) | Status |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for sc in m.scenes:
        tier_val = sc.ems.medic_tier.value if hasattr(sc.ems.medic_tier, "value") else str(sc.ems.medic_tier)
        st_val = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        lines.append(
            f"| S{sc.scene_number:02d} | `{sc.thermal.wbgt_effective_c:.2f}` | `{sc.thermal.wind_chill_c:.2f}` | "
            f"{sc.thermal.work_rest_ratio_label} | `{sc.thermal.hydration_liters_per_hr:.2f}` | "
            f"`{sc.noise.niosh_noise_dose_pct:.1f}%` | `{sc.noise.peak_impulse_dbc:.1f}` | "
            f"`{tier_val}` | `{sc.ems.trauma_eta_min:.1f}m` | `{sc.ems.aed_walk_distance_m:.1f}m` | `{st_val}` |"
        )
    if m.violations:
        lines.extend(["", "## Safety Violations & Mandatory Holds (Fail-Closed)"])
        for v in m.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_set_medic_manifest_json(
    manifest: Union[MasterSetMedicManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "set_medic_health_manifest.json")
    path.write_text(compile_set_medic_json(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_wbgt_noise_dosimetry_csv(
    manifest: Union[MasterSetMedicManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "wbgt_noise_dosimetry_ledger.csv")
    path.write_text(compile_wbgt_noise_dosimetry_csv(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_ems_trauma_response_csv(
    manifest: Union[MasterSetMedicManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "ems_trauma_response_plan.csv")
    path.write_text(compile_ems_trauma_response_csv(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_set_medic_emergency_brief_md(
    manifest: Union[MasterSetMedicManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "set_medic_emergency_brief.md")
    path.write_text(compile_set_medic_emergency_brief_md(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_all_set_medic_artifacts(
    manifest_or_bible: Union[MasterSetMedicManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    manifest: Optional[MasterSetMedicManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-077 Set Medic & Occupational Physiology artifacts to output_dir."""
    m = _resolve_manifest(manifest_or_bible, manifest=manifest, domain_profile=domain_profile)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    return {
        "set_medic_health_manifest_json": str(export_set_medic_manifest_json(m, out / "set_medic_health_manifest.json")),
        "wbgt_noise_dosimetry_ledger_csv": str(export_wbgt_noise_dosimetry_csv(m, out / "wbgt_noise_dosimetry_ledger.csv")),
        "ems_trauma_response_plan_csv": str(export_ems_trauma_response_csv(m, out / "ems_trauma_response_plan.csv")),
        "set_medic_emergency_brief_md": str(export_set_medic_emergency_brief_md(m, out / "set_medic_emergency_brief.md")),
    }


export_set_medic_bundle = export_all_set_medic_artifacts


__all__ = [
    "CLOTHING_ADJUSTMENT_FACTOR_C",
    "HEAT_STROKE_STOP_WORK_WBGT_C",
    "HYPOTHERMIA_FROSTBITE_WIND_CHILL_C",
    "ACOUSTIC_TRAUMA_PEAK_DBC",
    "EMS_TRAUMA_HARD_ETA_MIN",
    "MODE_A_MAX_WBGT_EFF_C",
    "MODE_B_MAX_WBGT_EFF_C",
    "MODE_A_MIN_WIND_CHILL_C",
    "MODE_B_MIN_WIND_CHILL_C",
    "MODE_A_MAX_NOISE_DOSE_PCT",
    "MODE_B_MAX_NOISE_DOSE_PCT",
    "MODE_A_MAX_TRAUMA_ETA_MIN",
    "MODE_B_MAX_TRAUMA_ETA_MIN",
    "MAX_AED_WALK_DISTANCE_M",
    "CREW_PER_MEDIC_RATIO",
    "NON_HEALABLE_HOLD_CODES",
    "MedicTierEnum",
    "ClothingThermalClassEnum",
    "SetMedicClearanceEnum",
    "ThermalPhysiologySpec",
    "NoiseDosimetrySpec",
    "EmsTraumaReadinessSpec",
    "SceneSetMedicSpec",
    "MasterSetMedicManifest",
    "normalize_storytelling_mode",
    "compute_wbgt_effective_c",
    "compute_wind_chill_c",
    "compute_crew_hydration_lph",
    "compute_niosh_noise_dose_pct",
    "build_set_medic_prompt_token",
    "render_set_medic_prompt_token",
    "get_domain_set_medic_profile",
    "evaluate_scene_set_medic",
    "validate_set_medic_manifest",
    "heal_set_medic_manifest",
    "compile_set_medic_manifest",
    "synthesize_set_medic_manifest",
    "get_set_medic_telemetry_metrics",
    "compile_set_medic_json",
    "compile_wbgt_noise_dosimetry_csv",
    "compile_ems_trauma_response_csv",
    "compile_set_medic_emergency_brief_md",
    "export_set_medic_manifest_json",
    "export_wbgt_noise_dosimetry_csv",
    "export_ems_trauma_response_csv",
    "export_set_medic_emergency_brief_md",
    "export_all_set_medic_artifacts",
    "export_set_medic_bundle",
]
