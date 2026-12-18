"""PM-FEAT-080: Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder Engine.

Deterministic fail-closed cinema camera photometry, sensor noise, diffraction, and temporal motion engine:
1. Incident Photometry & Highlight Headroom:
   - t = shutter_angle_deg / (360.0 * fps); E_req = (250.0 * t_stop^2) / (ei * t).
   - OD_total = nd_od + pola_od; E_eff = incident_lux * 10^(-OD_total).
   - delta_ev = log2(E_eff / E_req); ideal_nd_od = max(0.0, log10(incident_lux / E_req)).
   - H_eff = sensor_highlight_stops - delta_ev; highlight_clip_stops = max(0.0, peak_specular_stops_above_mid - H_eff).
   - Mode A: |delta_ev| <= 0.50, clip <= 0.50; Mode B: |delta_ev| <= 0.25, clip <= 0.20, inter-scene jump <= 0.33 stops.
   - Non-healable hard hold: SENSOR_HIGHLIGHT_CLIP_HOLD (clip > 1.50 OR (|delta_ev| > 2.50 and aperture_locked and not nd_slot_available)).
2. IR Pollution Contamination & Airy Disk Diffraction:
   - d_airy_um = 1.342 * t_stop; airy_to_pitch_ratio = d_airy_um / pixel_pitch_um.
   - Mode A <= 1.80; Mode B <= 1.50.
   - Non-healable hard holds:
     - DIFFRACTION_SOFTENING_HOLD (airy_to_pitch_ratio > 2.50 with aperture_locked == True)
     - IR_POLLUTION_CONTAMINATION_HOLD (nd_optical_density >= 1.20 AND ir_cut_filter_present == False)
3. EMVA 1288 Sensor SNR & Dynamic Range:
   - G = ei / native_base_ei; mu_e = min(fwc, (0.18 * fwc * qe / G) * 2^delta_ev).
   - sigma_r_eff = read_noise_e * sqrt(1.0 + 0.15 * max(0.0, G - 1.0)).
   - snr_18_db = 20 * log10(mu_e / sqrt(mu_e + sigma_r_eff^2)); dr_stops = log2(fwc / sigma_r_eff) - 0.35 * max(0.0, log2(G)).
   - Mode A: SNR >= 32.0 dB, DR >= 12.0 stops; Mode B: SNR >= 35.0 dB, DR >= 13.5 stops.
   - Non-healable hard hold: LOW_LIGHT_SNR_COLLAPSE_HOLD (SNR < 24.0 dB OR DR < 9.5 stops).
4. ASC Critical Pan Speed (Pan-Judder) & Motion Blur:
   - T_crit = 7.0 s (Mode A) / 9.0 s (Mode B); omega_max = (hfov_deg / T_crit) * (fps / 24.0).
   - pan_judder_ratio = pan_deg_per_sec / omega_max (Mode A <= 1.00, Mode B <= 0.85).
   - blur_px = (pan_deg_per_sec / hfov_deg) * sensor_width_px * (shutter_angle_deg / (360.0 * fps)).
   - Non-healable hard hold: PAN_JUDDER_STROBING_HOLD (pan_judder_ratio > 2.00 with camera_move_locked == True).
5. Formula-neutralized CSV ledgers (SNR & mattebox filter pack), JSON manifest & DP Exposure Photometry brief.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    CinemaSensorProfileEnum,
    ExposureClearanceEnum,
    IncidentPhotometrySpec,
    MasterCameraExposureManifest,
    MasterProductionBible,
    NdFiltrationTypeEnum,
    OpticalNdStackSpec,
    PanJudderMotionSpec,
    SceneCameraExposureSpec,
    SensorEmvaSnrSpec,
    StorytellingMode,
    is_mode_b,
    neutralize_csv_cell,
)

# ---------------------------------------------------------------------------
# Strict Photometry, Diffraction, EMVA 1288 & Pan-Judder Governance Constants
# ---------------------------------------------------------------------------
PHOTOMETRIC_CALIBRATION_C: float = 250.0  # ISO 2720 incident flat-diffuser constant
AIRY_DISK_COEFF_UM: float = 1.342  # 2.44 * 0.55 um green reference wavelength

MODE_A_MAX_ABS_DELTA_EV: float = 0.50
MODE_B_MAX_ABS_DELTA_EV: float = 0.25
MODE_A_MAX_CLIP_STOPS: float = 0.50
MODE_B_MAX_CLIP_STOPS: float = 0.20
MODE_B_MAX_INTER_SCENE_EV_JUMP: float = 0.33

HARD_MAX_CLIP_STOPS: float = 1.50
HARD_MAX_LOCKED_DELTA_EV: float = 2.50

MODE_A_MAX_AIRY_RATIO: float = 1.80
MODE_B_MAX_AIRY_RATIO: float = 1.50
HARD_MAX_LOCKED_AIRY_RATIO: float = 2.50
HARD_IR_POLLUTION_ND_OD: float = 1.20

MODE_A_MIN_SNR_DB: float = 32.0
MODE_B_MIN_SNR_DB: float = 35.0
MODE_A_MIN_DR_STOPS: float = 12.0
MODE_B_MIN_DR_STOPS: float = 13.5
HARD_MIN_SNR_DB: float = 24.0
HARD_MIN_DR_STOPS: float = 9.5

MODE_A_CRITICAL_PAN_PERIOD_S: float = 7.0
MODE_B_CRITICAL_PAN_PERIOD_S: float = 9.0
MODE_A_MAX_PAN_JUDDER_RATIO: float = 1.00
MODE_B_MAX_PAN_JUDDER_RATIO: float = 0.85
HARD_MAX_LOCKED_PAN_JUDDER_RATIO: float = 2.00

_MODE_A_EXACT = frozenset({"A", "MODE_A", "MODE A", "MONTAGE", "STANDARD", "MULTI_CAMERA", "MULTI-CAMERA"})

HOLD_PRIORITY_ORDER: Tuple[str, ...] = (
    "SENSOR_HIGHLIGHT_CLIP_HOLD",
    "IR_POLLUTION_CONTAMINATION_HOLD",
    "DIFFRACTION_SOFTENING_HOLD",
    "LOW_LIGHT_SNR_COLLAPSE_HOLD",
    "PAN_JUDDER_STROBING_HOLD",
)

NON_HEALABLE_HOLD_CODES = frozenset(HOLD_PRIORITY_ORDER)

CINEMA_SENSOR_PROFILES: Dict[str, Dict[str, Any]] = {
    CinemaSensorProfileEnum.ARRI_ALEXA_35_S35.value: {
        "native_base_ei": 800.0,
        "pixel_pitch_um": 6.07,
        "sensor_width_px": 4608,
        "full_well_capacity_e": 48000.0,
        "quantum_efficiency": 0.65,
        "read_noise_e": 2.1,
        "sensor_highlight_stops": 8.0,
    },
    CinemaSensorProfileEnum.SONY_VENICE_2_8K_FF.value: {
        "native_base_ei": 800.0,
        "pixel_pitch_um": 4.16,
        "sensor_width_px": 8640,
        "full_well_capacity_e": 38000.0,
        "quantum_efficiency": 0.68,
        "read_noise_e": 1.9,
        "sensor_highlight_stops": 7.5,
    },
    CinemaSensorProfileEnum.RED_VRAPTOR_VV_8K.value: {
        "native_base_ei": 800.0,
        "pixel_pitch_um": 5.00,
        "sensor_width_px": 8192,
        "full_well_capacity_e": 42000.0,
        "quantum_efficiency": 0.64,
        "read_noise_e": 2.2,
        "sensor_highlight_stops": 7.5,
    },
    CinemaSensorProfileEnum.ARRI_ALEXA_MINI_LF.value: {
        "native_base_ei": 800.0,
        "pixel_pitch_um": 8.25,
        "sensor_width_px": 4448,
        "full_well_capacity_e": 56000.0,
        "quantum_efficiency": 0.62,
        "read_noise_e": 2.3,
        "sensor_highlight_stops": 7.5,
    },
}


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
    """Normalizes storytelling mode to 'A' or 'B' using canonical is_mode_b."""
    if bible_or_mode is None:
        return "A"
    if isinstance(bible_or_mode, bool):
        return "B"
    mode = getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
    if mode is None:
        return "A"
    if isinstance(mode, bool):
        return "B"
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN or is_mode_b(mode):
        return "B"
    if mode == StorytellingMode.MODE_A_PARALLEL_CUT:
        return "A"
    raw_val = getattr(mode, "value", mode)
    if not isinstance(raw_val, str):
        return "B"
    mode_str = raw_val.strip().upper()
    if not mode_str:
        return "A"
    if mode_str in _MODE_A_EXACT or mode_str.startswith("MODE A") or mode_str.startswith("MODE_A"):
        return "A"
    return "B"


def _is_mode_b(raw_mode: Any) -> bool:
    return is_mode_b(getattr(raw_mode, "storytelling_mode", raw_mode) if hasattr(raw_mode, "storytelling_mode") else raw_mode)


def _parse_sensor_profile(val: Any) -> Tuple[Optional[CinemaSensorProfileEnum], bool]:
    if isinstance(val, CinemaSensorProfileEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for item in CinemaSensorProfileEnum:
            if item.value == norm or item.name.lower() == norm:
                return item, True
    return None, False


def _parse_nd_filtration_type(val: Any) -> Tuple[Optional[NdFiltrationTypeEnum], bool]:
    if isinstance(val, NdFiltrationTypeEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for item in NdFiltrationTypeEnum:
            if item.value == norm or item.name.lower() == norm:
                return item, True
    return None, False


# ---------------------------------------------------------------------------
# Pure Fail-Closed Photometry, Diffraction, EMVA 1288 & Pan-Judder Functions
# ---------------------------------------------------------------------------
def compute_photometric_exposure_metrics(
    incident_lux: Any,
    t_stop: Any,
    ei_iso: Any,
    fps: Any = 24.0,
    shutter_angle_deg: Any = 180.0,
    nd_od: Any = 0.0,
    pola_od: Any = 0.0,
    sensor_highlight_stops: Any = 8.0,
    peak_specular_stops_above_mid: Any = 6.5,
    aperture_locked: Any = False,
    nd_slot_available: Any = True,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Computes incident photometry, effective EV error, ideal ND density, and highlight clip stops.

    t = shutter_angle_deg / (360.0 * fps)
    E_req = (250.0 * t_stop^2) / (ei * t)
    OD_total = nd_od + pola_od
    E_eff = incident_lux * 10^(-OD_total)
    delta_ev = log2(E_eff / E_req)
    ideal_nd_od = max(0.0, log10(incident_lux / E_req))
    H_eff = sensor_highlight_stops - delta_ev
    highlight_clip_stops = max(0.0, peak_specular_stops_above_mid - H_eff)

    Non-healable SENSOR_HIGHLIGHT_CLIP_HOLD triggers if:
    highlight_clip_stops > 1.50 OR (|delta_ev| > 2.50 and aperture_locked and not nd_slot_available)
    or when any photometric input is invalid/non-finite.
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    is_b = eff_mode == "B"
    max_ev = MODE_B_MAX_ABS_DELTA_EV if is_b else MODE_A_MAX_ABS_DELTA_EV
    max_clip = MODE_B_MAX_CLIP_STOPS if is_b else MODE_A_MAX_CLIP_STOPS

    lux, ok_lux = _safe_finite_float(incident_lux)
    t_num, ok_t = _safe_finite_float(t_stop)
    ei, ok_ei = _safe_finite_float(ei_iso)
    fr, ok_fps = _safe_finite_float(fps)
    shutter, ok_sh = _safe_finite_float(shutter_angle_deg)
    nd, ok_nd = _safe_finite_float(nd_od)
    pola, ok_po = _safe_finite_float(pola_od)
    h_stops, ok_hs = _safe_finite_float(sensor_highlight_stops)
    peak_spec, ok_ps = _safe_finite_float(peak_specular_stops_above_mid)
    ap_locked = _parse_strict_bool(aperture_locked, default=False, default_on_invalid=True)
    nd_avail = _parse_strict_bool(nd_slot_available, default=True, default_on_invalid=False)

    if (
        not (ok_lux and ok_t and ok_ei and ok_fps and ok_sh and ok_nd and ok_po and ok_hs and ok_ps)
        or lux <= 0.0
        or t_num <= 0.0
        or ei <= 0.0
        or fr <= 0.0
        or shutter <= 0.0
        or shutter > 360.0
        or nd < 0.0
        or nd > 10.0
        or pola < 0.0
        or pola > 5.0
        or h_stops <= 0.0
        or peak_spec < 0.0
    ):
        return {
            "valid": False,
            "shutter_time_s": 0.0,
            "required_lux": 0.0,
            "total_optical_density": 0.0,
            "effective_lux": 0.0,
            "delta_ev_stops": 99.0,
            "ideal_nd_od": 0.0,
            "effective_highlight_headroom_stops": -99.0,
            "highlight_clip_stops": 99.0,
            "aperture_locked": ap_locked,
            "nd_slot_available": nd_avail,
            "hard_hold": True,
            "hold_code": "SENSOR_HIGHLIGHT_CLIP_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Invalid or out-of-range incident photometry parameters; fail-closed SENSOR_HIGHLIGHT_CLIP_HOLD."],
        }

    t_sec = shutter / (360.0 * fr)
    e_req = (PHOTOMETRIC_CALIBRATION_C * (t_num ** 2)) / (ei * t_sec)
    od_total = nd + pola
    e_eff = lux * (10.0 ** (-od_total))
    if e_eff <= 0.0 or e_req <= 0.0 or not (math.isfinite(e_eff) and math.isfinite(e_req)):
        return {
            "valid": False,
            "shutter_time_s": round(t_sec, 6),
            "required_lux": 0.0,
            "total_optical_density": round(od_total, 3),
            "effective_lux": 0.0,
            "delta_ev_stops": 99.0,
            "ideal_nd_od": 0.0,
            "effective_highlight_headroom_stops": -99.0,
            "highlight_clip_stops": 99.0,
            "aperture_locked": ap_locked,
            "nd_slot_available": nd_avail,
            "hard_hold": True,
            "hold_code": "SENSOR_HIGHLIGHT_CLIP_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Photometric exposure underflow/overflow; fail-closed SENSOR_HIGHLIGHT_CLIP_HOLD."],
        }

    delta_ev = math.log2(e_eff / e_req)
    ideal_nd = max(0.0, math.log10(lux / e_req))
    h_eff = h_stops - delta_ev
    clip_stops = max(0.0, peak_spec - h_eff)

    issues: List[str] = []
    hard_hold = False
    advisory = False

    if clip_stops > HARD_MAX_CLIP_STOPS:
        hard_hold = True
        issues.append(
            f"Highlight clip {clip_stops:.2f} stops exceeds non-recoverable ceiling ({HARD_MAX_CLIP_STOPS:.2f} stops)."
        )
    if abs(delta_ev) > HARD_MAX_LOCKED_DELTA_EV and ap_locked and (not nd_avail):
        hard_hold = True
        issues.append(
            f"Exposure error {delta_ev:+.2f} EV exceeds {HARD_MAX_LOCKED_DELTA_EV:.2f} EV with aperture locked and no ND slot."
        )

    if not hard_hold:
        if abs(delta_ev) > max_ev:
            advisory = True
            issues.append(
                f"Exposure offset {delta_ev:+.2f} EV exceeds Mode {eff_mode} tolerance (+/-{max_ev:.2f} EV)."
            )
        if clip_stops > max_clip:
            advisory = True
            issues.append(
                f"Specular highlight clip {clip_stops:.2f} stops exceeds Mode {eff_mode} tolerance ({max_clip:.2f} stops)."
            )

    return {
        "valid": True,
        "shutter_time_s": round(t_sec, 6),
        "required_lux": round(e_req, 2),
        "total_optical_density": round(od_total, 3),
        "effective_lux": round(e_eff, 2),
        "delta_ev_stops": round(delta_ev, 3),
        "ideal_nd_od": round(ideal_nd, 3),
        "effective_highlight_headroom_stops": round(h_eff, 3),
        "highlight_clip_stops": round(clip_stops, 3),
        "aperture_locked": ap_locked,
        "nd_slot_available": nd_avail,
        "hard_hold": hard_hold,
        "hold_code": "SENSOR_HIGHLIGHT_CLIP_HOLD" if hard_hold else None,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


def compute_ir_pollution_and_diffraction(
    t_stop: Any,
    pixel_pitch_um: Any,
    nd_optical_density: Any = 0.0,
    ir_cut_filter_present: Any = True,
    nd_filtration_type: Any = "fsnd_full_spectrum",
    aperture_locked: Any = False,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Computes Airy disk diffraction ratio and far-red/NIR pollution risk across the mattebox ND stack.

    d_airy_um = 1.342 * t_stop; airy_to_pitch_ratio = d_airy_um / pixel_pitch_um.
    Mode A <= 1.80; Mode B <= 1.50.
    Non-healable DIFFRACTION_SOFTENING_HOLD if airy_to_pitch_ratio > 2.50 with aperture_locked == True.
    Non-healable IR_POLLUTION_CONTAMINATION_HOLD if nd_optical_density >= 1.20 AND ir_cut_filter_present == False.
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    max_airy = MODE_B_MAX_AIRY_RATIO if eff_mode == "B" else MODE_A_MAX_AIRY_RATIO

    t_num, ok_t = _safe_finite_float(t_stop)
    pitch, ok_p = _safe_finite_float(pixel_pitch_um)
    nd_od, ok_nd = _safe_finite_float(nd_optical_density)
    ir_cut = _parse_strict_bool(ir_cut_filter_present, default=False, default_on_invalid=False)
    ap_locked = _parse_strict_bool(aperture_locked, default=False, default_on_invalid=True)
    nd_enum, ok_nd_enum = _parse_nd_filtration_type(nd_filtration_type)

    if not (ok_t and ok_p and ok_nd) or t_num <= 0.0 or pitch <= 0.0 or nd_od < 0.0:
        return {
            "valid": False,
            "airy_disk_um": 99.0,
            "airy_to_pitch_ratio": 99.0,
            "ir_pollution_risk": True,
            "ir_cut_filter_present": ir_cut,
            "hard_hold": True,
            "hold_code": "DIFFRACTION_SOFTENING_HOLD",
            "hold_codes": ["DIFFRACTION_SOFTENING_HOLD"],
            "advisory": False,
            "compliant": False,
            "issues": ["Invalid or non-positive optical diffraction / ND parameters; fail-closed DIFFRACTION_SOFTENING_HOLD."],
        }

    d_airy = AIRY_DISK_COEFF_UM * t_num
    airy_ratio = d_airy / pitch
    ir_hold = (nd_od >= HARD_IR_POLLUTION_ND_OD) and (not ir_cut)
    diff_hold = (airy_ratio > HARD_MAX_LOCKED_AIRY_RATIO) and ap_locked
    ir_risk = ir_hold or (nd_od >= 0.90 and (not ir_cut))

    issues: List[str] = []
    hold_codes: List[str] = []
    advisory = False

    if not ok_nd_enum or nd_enum is None:
        advisory = True
        issues.append(f"Unrecognized ND filtration type ({nd_filtration_type}).")

    if ir_hold:
        hold_codes.append("IR_POLLUTION_CONTAMINATION_HOLD")
        issues.append(
            f"Heavy ND density (OD {nd_od:.2f} >= 1.20) without IR-cut filtration triggers far-red contamination."
        )
    elif ir_risk:
        advisory = True
        issues.append(
            f"Moderate ND density (OD {nd_od:.2f}) without IR-cut filter risks black-level IR contamination."
        )

    if diff_hold:
        hold_codes.append("DIFFRACTION_SOFTENING_HOLD")
        issues.append(
            f"Airy disk to pixel pitch ratio {airy_ratio:.3f} exceeds 2.50 with aperture locked (T/{t_num:.1f})."
        )
    elif airy_ratio > max_airy:
        advisory = True
        issues.append(
            f"Airy disk to pixel pitch ratio {airy_ratio:.3f} exceeds Mode {eff_mode} ceiling ({max_airy:.2f})."
        )

    hard_hold = len(hold_codes) > 0
    return {
        "valid": True,
        "airy_disk_um": round(d_airy, 3),
        "airy_to_pitch_ratio": round(airy_ratio, 3),
        "ir_pollution_risk": bool(ir_risk),
        "ir_cut_filter_present": ir_cut,
        "hard_hold": hard_hold,
        "hold_code": hold_codes[0] if hold_codes else None,
        "hold_codes": hold_codes,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


def compute_emva1288_sensor_snr(
    ei_iso: Any,
    native_base_ei: Any,
    full_well_capacity_e: Any,
    quantum_efficiency: Any,
    read_noise_e: Any,
    delta_ev: Any = 0.0,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Computes EMVA 1288 mid-gray 18% SNR (dB) and sensor dynamic range (stops).

    G = ei / native_base_ei
    mu_e = min(fwc, (0.18 * fwc * qe / G) * 2^delta_ev)
    sigma_r_eff = read_noise_e * sqrt(1.0 + 0.15 * max(0.0, G - 1.0))
    snr_18_db = 20 * log10(mu_e / sqrt(mu_e + sigma_r_eff^2))
    dr_stops = log2(fwc / sigma_r_eff) - 0.35 * max(0.0, log2(G))

    Mode A: SNR >= 32.0 dB, DR >= 12.0 stops; Mode B: SNR >= 35.0 dB, DR >= 13.5 stops.
    Non-healable LOW_LIGHT_SNR_COLLAPSE_HOLD if SNR < 24.0 dB OR DR < 9.5 stops.
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    is_b = eff_mode == "B"
    min_snr = MODE_B_MIN_SNR_DB if is_b else MODE_A_MIN_SNR_DB
    min_dr = MODE_B_MIN_DR_STOPS if is_b else MODE_A_MIN_DR_STOPS

    ei, ok_ei = _safe_finite_float(ei_iso)
    base_ei, ok_b = _safe_finite_float(native_base_ei)
    fwc, ok_fwc = _safe_finite_float(full_well_capacity_e)
    qe, ok_qe = _safe_finite_float(quantum_efficiency)
    rn, ok_rn = _safe_finite_float(read_noise_e)
    dev, ok_dev = _safe_finite_float(delta_ev)

    if (
        not (ok_ei and ok_b and ok_fwc and ok_qe and ok_rn and ok_dev)
        or ei <= 0.0
        or base_ei <= 0.0
        or fwc <= 0.0
        or qe <= 0.0
        or qe > 1.0
        or rn <= 0.0
        or dev < -30.0
        or dev > 30.0
    ):
        return {
            "valid": False,
            "effective_gain": 99.0,
            "mid_gray_electrons": 0.0,
            "effective_read_noise_e": 999.0,
            "snr_18_db": 0.0,
            "dynamic_range_stops": 0.0,
            "hard_hold": True,
            "hold_code": "LOW_LIGHT_SNR_COLLAPSE_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Invalid or out-of-range EMVA 1288 sensor parameters; fail-closed LOW_LIGHT_SNR_COLLAPSE_HOLD."],
        }

    gain = ei / base_ei
    mu_e = min(fwc, (0.18 * fwc * qe / gain) * (2.0 ** dev))
    sigma_r_eff = rn * math.sqrt(1.0 + 0.15 * max(0.0, gain - 1.0))
    denom = math.sqrt(mu_e + (sigma_r_eff ** 2))
    if mu_e <= 0.0 or denom <= 0.0 or sigma_r_eff <= 0.0 or fwc <= sigma_r_eff:
        return {
            "valid": False,
            "effective_gain": round(gain, 4),
            "mid_gray_electrons": 0.0,
            "effective_read_noise_e": round(sigma_r_eff, 4),
            "snr_18_db": 0.0,
            "dynamic_range_stops": 0.0,
            "hard_hold": True,
            "hold_code": "LOW_LIGHT_SNR_COLLAPSE_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Sensor signal collapsed below noise floor; fail-closed LOW_LIGHT_SNR_COLLAPSE_HOLD."],
        }

    snr_db = 20.0 * math.log10(mu_e / denom)
    dr_stops = math.log2(fwc / sigma_r_eff) - 0.35 * max(0.0, math.log2(gain))

    issues: List[str] = []
    hard_hold = False
    advisory = False

    if snr_db < HARD_MIN_SNR_DB:
        hard_hold = True
        issues.append(f"EMVA 1288 mid-gray SNR {snr_db:.2f} dB collapsed below hard floor ({HARD_MIN_SNR_DB:.1f} dB).")
    if dr_stops < HARD_MIN_DR_STOPS:
        hard_hold = True
        issues.append(f"Sensor dynamic range {dr_stops:.2f} stops collapsed below hard floor ({HARD_MIN_DR_STOPS:.1f} stops).")

    if not hard_hold:
        if snr_db < min_snr:
            advisory = True
            issues.append(f"Mid-gray SNR {snr_db:.2f} dB below Mode {eff_mode} target ({min_snr:.1f} dB).")
        if dr_stops < min_dr:
            advisory = True
            issues.append(f"Sensor dynamic range {dr_stops:.2f} stops below Mode {eff_mode} target ({min_dr:.1f} stops).")

    return {
        "valid": True,
        "effective_gain": round(gain, 4),
        "mid_gray_electrons": round(mu_e, 2),
        "effective_read_noise_e": round(sigma_r_eff, 4),
        "snr_18_db": round(snr_db, 2),
        "dynamic_range_stops": round(dr_stops, 2),
        "hard_hold": hard_hold,
        "hold_code": "LOW_LIGHT_SNR_COLLAPSE_HOLD" if hard_hold else None,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


def compute_pan_judder_and_blur(
    pan_deg_per_sec: Any,
    hfov_deg: Any,
    fps: Any = 24.0,
    shutter_angle_deg: Any = 180.0,
    sensor_width_px: Any = 4608,
    camera_move_locked: Any = False,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Computes ASC critical pan speed, pan-judder strobing ratio, and frame motion blur in pixels.

    T_crit = 7.0 s (Mode A) / 9.0 s (Mode B)
    omega_max = (hfov_deg / T_crit) * (fps / 24.0)
    pan_judder_ratio = pan_deg_per_sec / omega_max (Mode A <= 1.00, Mode B <= 0.85)
    blur_px = (pan_deg_per_sec / hfov_deg) * sensor_width_px * (shutter_angle_deg / (360.0 * fps))
    Non-healable PAN_JUDDER_STROBING_HOLD if pan_judder_ratio > 2.00 with camera_move_locked == True.
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    is_b = eff_mode == "B"
    t_crit = MODE_B_CRITICAL_PAN_PERIOD_S if is_b else MODE_A_CRITICAL_PAN_PERIOD_S
    max_ratio = MODE_B_MAX_PAN_JUDDER_RATIO if is_b else MODE_A_MAX_PAN_JUDDER_RATIO

    pan, ok_pan = _safe_finite_float(pan_deg_per_sec)
    hfov, ok_fov = _safe_finite_float(hfov_deg)
    fr, ok_fps = _safe_finite_float(fps)
    shutter, ok_sh = _safe_finite_float(shutter_angle_deg)
    width_px, ok_w = _safe_int(sensor_width_px, min_val=1, max_val=100000)
    move_locked = _parse_strict_bool(camera_move_locked, default=False, default_on_invalid=True)

    if (
        not (ok_pan and ok_fov and ok_fps and ok_sh and ok_w)
        or pan < 0.0
        or hfov <= 0.0
        or hfov > 180.0
        or fr <= 0.0
        or shutter <= 0.0
        or shutter > 360.0
    ):
        return {
            "valid": False,
            "critical_pan_period_s": t_crit,
            "max_safe_pan_deg_per_sec": 0.0,
            "pan_judder_ratio": 99.0,
            "motion_blur_px": 9999.0,
            "camera_move_locked": move_locked,
            "hard_hold": True,
            "hold_code": "PAN_JUDDER_STROBING_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Invalid or out-of-range pan-judder parameters; fail-closed PAN_JUDDER_STROBING_HOLD."],
        }

    omega_max = (hfov / t_crit) * (fr / 24.0)
    judder_ratio = pan / omega_max
    blur_px = (pan / hfov) * float(width_px) * (shutter / (360.0 * fr))

    issues: List[str] = []
    hard_hold = (judder_ratio > HARD_MAX_LOCKED_PAN_JUDDER_RATIO) and move_locked
    advisory = False

    if hard_hold:
        issues.append(
            f"Pan judder ratio {judder_ratio:.3f} exceeds 2.00x ASC critical speed with camera move locked."
        )
    elif judder_ratio > max_ratio:
        advisory = True
        issues.append(
            f"Pan judder ratio {judder_ratio:.3f} exceeds Mode {eff_mode} ceiling ({max_ratio:.2f})."
        )

    return {
        "valid": True,
        "critical_pan_period_s": t_crit,
        "max_safe_pan_deg_per_sec": round(omega_max, 3),
        "pan_judder_ratio": round(judder_ratio, 3),
        "motion_blur_px": round(blur_px, 2),
        "camera_move_locked": move_locked,
        "hard_hold": hard_hold,
        "hold_code": "PAN_JUDDER_STROBING_HOLD" if hard_hold else None,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


# ---------------------------------------------------------------------------
# Prompt Token Formatter
# ---------------------------------------------------------------------------
def format_camera_exposure_prompt_block(
    spec_or_manifest: Union[SceneCameraExposureSpec, MasterCameraExposureManifest, None],
) -> str:
    """Formats deterministic prompt block [CAMERA_EXPOSURE: ...] for a scene spec or master manifest."""
    if spec_or_manifest is None:
        return "[CAMERA_EXPOSURE: unconfigured]"
    if isinstance(spec_or_manifest, MasterCameraExposureManifest):
        m = spec_or_manifest
        st_val = m.clearance_status.value if hasattr(m.clearance_status, "value") else str(m.clearance_status)
        return (
            f"[CAMERA_EXPOSURE: MaxEV={float(m.max_abs_delta_ev):.2f} | "
            f"Clip={float(m.max_highlight_clip_stops):.2f}st | "
            f"Airy={float(m.max_airy_to_pitch_ratio):.2f}x | "
            f"MinSNR={float(m.min_snr_18_db):.1f}dB | "
            f"MinDR={float(m.min_dynamic_range_stops):.1f}st | "
            f"PanJudder={float(m.max_pan_judder_ratio):.2f}x | "
            f"Status={st_val.upper()}]"
        )
    s = spec_or_manifest
    st_val = s.clearance_status.value if hasattr(s.clearance_status, "value") else str(s.clearance_status)
    nd_val = s.nd_stack.nd_filtration_type.value if hasattr(s.nd_stack.nd_filtration_type, "value") else str(s.nd_stack.nd_filtration_type)
    return (
        f"[CAMERA_EXPOSURE: T/{float(s.photometry.t_stop):.1f} EI{int(round(s.photometry.ei_iso))} | "
        f"ND={float(s.nd_stack.nd_optical_density):.2f}({nd_val}) | "
        f"dEV={float(s.photometry.delta_ev_stops):+.2f} | "
        f"Airy={float(s.nd_stack.airy_to_pitch_ratio):.2f}x | "
        f"SNR={float(s.sensor_snr.snr_18_db):.1f}dB | "
        f"Pan={float(s.pan_motion.pan_judder_ratio):.2f}x | "
        f"Status={st_val.upper()}]"
    )


build_camera_exposure_prompt_token = format_camera_exposure_prompt_block
render_camera_exposure_prompt_token = format_camera_exposure_prompt_block


# ---------------------------------------------------------------------------
# Commercial Domain Exposure & Photometry Profiles
# ---------------------------------------------------------------------------
_DEFAULT_DOMAIN_EXPOSURE_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "sensor_profile": CinemaSensorProfileEnum.ARRI_ALEXA_35_S35,
        "incident_lux": 7600.0,
        "t_stop": 4.0,
        "ei_iso": 800.0,
        "fps": 24.0,
        "shutter_angle_deg": 180.0,
        "nd_filtration_type": NdFiltrationTypeEnum.ROTAPOLA_IRND,
        "nd_optical_density": 1.2,
        "polarizer_optical_density": 0.3,
        "ir_cut_filter_present": True,
        "peak_specular_stops_above_mid": 6.8,
        "hfov_deg": 48.0,
        "pan_deg_per_sec": 3.8,
    },
    "culinary_asmr": {
        "sensor_profile": CinemaSensorProfileEnum.RED_VRAPTOR_VV_8K,
        "incident_lux": 960.0,
        "t_stop": 2.8,
        "ei_iso": 800.0,
        "fps": 24.0,
        "shutter_angle_deg": 180.0,
        "nd_filtration_type": NdFiltrationTypeEnum.FSND_FULL_SPECTRUM,
        "nd_optical_density": 0.9,
        "polarizer_optical_density": 0.0,
        "ir_cut_filter_present": True,
        "peak_specular_stops_above_mid": 6.2,
        "hfov_deg": 42.0,
        "pan_deg_per_sec": 2.8,
    },
    "luxury_fashion": {
        "sensor_profile": CinemaSensorProfileEnum.ARRI_ALEXA_MINI_LF,
        "incident_lux": 480.0,
        "t_stop": 2.0,
        "ei_iso": 800.0,
        "fps": 24.0,
        "shutter_angle_deg": 180.0,
        "nd_filtration_type": NdFiltrationTypeEnum.IRND_TRUE_COLOR,
        "nd_optical_density": 0.9,
        "polarizer_optical_density": 0.0,
        "ir_cut_filter_present": True,
        "peak_specular_stops_above_mid": 6.0,
        "hfov_deg": 44.0,
        "pan_deg_per_sec": 3.1,
    },
    "kinetic_action": {
        "sensor_profile": CinemaSensorProfileEnum.SONY_VENICE_2_8K_FF,
        "incident_lux": 3800.0,
        "t_stop": 2.8,
        "ei_iso": 800.0,
        "fps": 24.0,
        "shutter_angle_deg": 180.0,
        "nd_filtration_type": NdFiltrationTypeEnum.FSND_FULL_SPECTRUM,
        "nd_optical_density": 1.5,
        "polarizer_optical_density": 0.0,
        "ir_cut_filter_present": True,
        "peak_specular_stops_above_mid": 6.4,
        "hfov_deg": 52.0,
        "pan_deg_per_sec": 4.2,
    },
    "tech_hardware": {
        "sensor_profile": CinemaSensorProfileEnum.ARRI_ALEXA_35_S35,
        "incident_lux": 950.0,
        "t_stop": 2.8,
        "ei_iso": 800.0,
        "fps": 24.0,
        "shutter_angle_deg": 180.0,
        "nd_filtration_type": NdFiltrationTypeEnum.FSND_FULL_SPECTRUM,
        "nd_optical_density": 0.9,
        "polarizer_optical_density": 0.0,
        "ir_cut_filter_present": True,
        "peak_specular_stops_above_mid": 6.3,
        "hfov_deg": 44.0,
        "pan_deg_per_sec": 3.2,
    },
    "architectural_sanctuary": {
        "sensor_profile": CinemaSensorProfileEnum.ARRI_ALEXA_MINI_LF,
        "incident_lux": 1900.0,
        "t_stop": 4.0,
        "ei_iso": 800.0,
        "fps": 24.0,
        "shutter_angle_deg": 180.0,
        "nd_filtration_type": NdFiltrationTypeEnum.IRND_TRUE_COLOR,
        "nd_optical_density": 0.9,
        "polarizer_optical_density": 0.0,
        "ir_cut_filter_present": True,
        "peak_specular_stops_above_mid": 6.4,
        "hfov_deg": 56.0,
        "pan_deg_per_sec": 3.0,
    },
}


def get_domain_camera_exposure_profile(domain_or_bible: Any = "tech_hardware") -> Dict[str, Any]:
    """Returns calibrated camera exposure & sensor photometry profile for a commercial domain archetype."""
    dom = _resolve_domain_str(domain_or_bible)
    prof = dict(_DEFAULT_DOMAIN_EXPOSURE_PROFILES.get(dom, _DEFAULT_DOMAIN_EXPOSURE_PROFILES["tech_hardware"]))
    s_enum = prof["sensor_profile"]
    s_key = s_enum.value if hasattr(s_enum, "value") else str(s_enum)
    prof.update(CINEMA_SENSOR_PROFILES.get(s_key, CINEMA_SENSOR_PROFILES["arri_alexa_35_s35"]))
    return prof


# ---------------------------------------------------------------------------
# Fail-Closed Scene Evaluation, Manifest Validation & Safe Self-Healing
# ---------------------------------------------------------------------------
def evaluate_scene_camera_exposure(
    scene_spec: SceneCameraExposureSpec,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Evaluates a SceneCameraExposureSpec by recomputing all photometry, ND/IR, EMVA SNR & pan-judder math."""
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(scene_spec, "storytelling_mode", "A")
    )
    issues: List[str] = []
    non_healable_holds: List[str] = []
    remediation_notes: List[str] = []

    ph = scene_spec.photometry
    nd = scene_spec.nd_stack
    snr = scene_spec.sensor_snr
    pm = scene_spec.pan_motion

    # 1. Incident Photometry & Highlight Headroom
    ph_rep = compute_photometric_exposure_metrics(
        incident_lux=ph.incident_lux,
        t_stop=ph.t_stop,
        ei_iso=ph.ei_iso,
        fps=ph.fps,
        shutter_angle_deg=ph.shutter_angle_deg,
        nd_od=nd.nd_optical_density,
        pola_od=nd.polarizer_optical_density,
        sensor_highlight_stops=ph.sensor_highlight_stops,
        peak_specular_stops_above_mid=ph.peak_specular_stops_above_mid,
        aperture_locked=ph.aperture_locked,
        nd_slot_available=ph.nd_slot_available,
        storytelling_mode=eff_mode,
    )
    ph.shutter_time_s = ph_rep["shutter_time_s"]
    ph.required_lux = ph_rep["required_lux"]
    ph.effective_lux = ph_rep["effective_lux"]
    ph.delta_ev_stops = ph_rep["delta_ev_stops"]
    ph.ideal_nd_od = ph_rep["ideal_nd_od"]
    ph.effective_highlight_headroom_stops = ph_rep["effective_highlight_headroom_stops"]
    ph.highlight_clip_stops = ph_rep["highlight_clip_stops"]
    nd.total_optical_density = ph_rep["total_optical_density"]

    if ph_rep["hard_hold"]:
        non_healable_holds.append("SENSOR_HIGHLIGHT_CLIP_HOLD")
    for msg in ph_rep["issues"]:
        issues.append(f"Scene S{scene_spec.scene_number:02d} {msg}")
    if ph_rep["advisory"] and not ph_rep["hard_hold"]:
        remediation_notes.append(
            f"Dial mattebox ND toward OD {ph_rep['ideal_nd_od']:.2f} or trim T-stop to recenter exposure."
        )

    # 2. IR Pollution Contamination & Airy Disk Diffraction
    ir_rep = compute_ir_pollution_and_diffraction(
        t_stop=ph.t_stop,
        pixel_pitch_um=nd.pixel_pitch_um,
        nd_optical_density=nd.nd_optical_density,
        ir_cut_filter_present=nd.ir_cut_filter_present,
        nd_filtration_type=nd.nd_filtration_type,
        aperture_locked=ph.aperture_locked,
        storytelling_mode=eff_mode,
    )
    nd.airy_disk_um = ir_rep["airy_disk_um"]
    nd.airy_to_pitch_ratio = ir_rep["airy_to_pitch_ratio"]
    nd.ir_pollution_risk = ir_rep["ir_pollution_risk"]

    for hc in ir_rep["hold_codes"]:
        non_healable_holds.append(hc)
    for msg in ir_rep["issues"]:
        issues.append(f"Scene S{scene_spec.scene_number:02d} {msg}")
    if ir_rep["advisory"] and not ir_rep["hard_hold"]:
        remediation_notes.append(
            "Open working T-stop below diffraction limit and deploy FSND/IRND filtration."
        )

    # 3. EMVA 1288 Sensor SNR & Dynamic Range
    _, ok_sp = _parse_sensor_profile(snr.sensor_profile)
    if not ok_sp:
        issues.append(f"Scene S{scene_spec.scene_number:02d} unrecognized cinema sensor profile ({snr.sensor_profile}).")

    snr_rep = compute_emva1288_sensor_snr(
        ei_iso=ph.ei_iso,
        native_base_ei=snr.native_base_ei,
        full_well_capacity_e=snr.full_well_capacity_e,
        quantum_efficiency=snr.quantum_efficiency,
        read_noise_e=snr.read_noise_e,
        delta_ev=ph_rep["delta_ev_stops"] if ph_rep["valid"] else 0.0,
        storytelling_mode=eff_mode,
    )
    snr.effective_gain = snr_rep["effective_gain"]
    snr.mid_gray_electrons = snr_rep["mid_gray_electrons"]
    snr.effective_read_noise_e = snr_rep["effective_read_noise_e"]
    snr.snr_18_db = snr_rep["snr_18_db"]
    snr.dynamic_range_stops = snr_rep["dynamic_range_stops"]

    if snr_rep["hard_hold"]:
        non_healable_holds.append("LOW_LIGHT_SNR_COLLAPSE_HOLD")
    for msg in snr_rep["issues"]:
        issues.append(f"Scene S{scene_spec.scene_number:02d} {msg}")
    if snr_rep["advisory"] and not snr_rep["hard_hold"]:
        remediation_notes.append(
            "Return camera EI closer to native base ISO or increase key incident illumination."
        )

    # 4. ASC Pan-Judder & Motion Blur
    pan_rep = compute_pan_judder_and_blur(
        pan_deg_per_sec=pm.pan_deg_per_sec,
        hfov_deg=pm.hfov_deg,
        fps=ph.fps,
        shutter_angle_deg=ph.shutter_angle_deg,
        sensor_width_px=pm.sensor_width_px,
        camera_move_locked=pm.camera_move_locked,
        storytelling_mode=eff_mode,
    )
    pm.critical_pan_period_s = pan_rep["critical_pan_period_s"]
    pm.max_safe_pan_deg_per_sec = pan_rep["max_safe_pan_deg_per_sec"]
    pm.pan_judder_ratio = pan_rep["pan_judder_ratio"]
    pm.motion_blur_px = pan_rep["motion_blur_px"]

    if pan_rep["hard_hold"]:
        non_healable_holds.append("PAN_JUDDER_STROBING_HOLD")
    for msg in pan_rep["issues"]:
        issues.append(f"Scene S{scene_spec.scene_number:02d} {msg}")
    if pan_rep["advisory"] and not pan_rep["hard_hold"]:
        remediation_notes.append(
            f"Slow pan angular velocity <= {pan_rep['max_safe_pan_deg_per_sec']:.2f} deg/s or widen HFOV."
        )

    # Priority-ordered non-healable holds
    dedup_holds = [h for h in HOLD_PRIORITY_ORDER if h in non_healable_holds]

    if "SENSOR_HIGHLIGHT_CLIP_HOLD" in dedup_holds:
        clearance = ExposureClearanceEnum.SENSOR_HIGHLIGHT_CLIP_HOLD
    elif "IR_POLLUTION_CONTAMINATION_HOLD" in dedup_holds:
        clearance = ExposureClearanceEnum.IR_POLLUTION_CONTAMINATION_HOLD
    elif "DIFFRACTION_SOFTENING_HOLD" in dedup_holds:
        clearance = ExposureClearanceEnum.DIFFRACTION_SOFTENING_HOLD
    elif "LOW_LIGHT_SNR_COLLAPSE_HOLD" in dedup_holds:
        clearance = ExposureClearanceEnum.LOW_LIGHT_SNR_COLLAPSE_HOLD
    elif "PAN_JUDDER_STROBING_HOLD" in dedup_holds:
        clearance = ExposureClearanceEnum.PAN_JUDDER_STROBING_HOLD
    elif issues:
        clearance = ExposureClearanceEnum.ADVISORY_HOLD
    else:
        clearance = ExposureClearanceEnum.CLEARED

    compliant = (clearance == ExposureClearanceEnum.CLEARED) and (len(issues) == 0) and (len(dedup_holds) == 0)

    scene_spec.storytelling_mode = eff_mode
    scene_spec.clearance_status = clearance
    scene_spec.non_healable_holds = list(dedup_holds)
    scene_spec.remediation_notes = list(remediation_notes)
    scene_spec.prompt_token = format_camera_exposure_prompt_block(scene_spec)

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
        "delta_ev_stops": ph.delta_ev_stops,
        "abs_delta_ev": round(abs(ph.delta_ev_stops), 3),
        "highlight_clip_stops": ph.highlight_clip_stops,
        "nd_optical_density": float(nd.nd_optical_density),
        "airy_to_pitch_ratio": nd.airy_to_pitch_ratio,
        "snr_18_db": snr.snr_18_db,
        "dynamic_range_stops": snr.dynamic_range_stops,
        "pan_judder_ratio": pm.pan_judder_ratio,
        "motion_blur_px": pm.motion_blur_px,
        "prompt_token": scene_spec.prompt_token,
    }


def evaluate_camera_exposure_compliance(
    manifest: MasterCameraExposureManifest,
    storytelling_mode: Optional[Any] = None,
) -> Dict[str, Any]:
    """Recomputes every scene from raw photometry/EMVA/Airy/pan-judder physics + Mode B inter-scene EV jumps."""
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(manifest, "storytelling_mode", "A")
    )
    is_b = eff_mode == "B"

    if not manifest.scenes:
        manifest.storytelling_mode = eff_mode
        manifest.cleared = False
        manifest.clearance_status = ExposureClearanceEnum.ADVISORY_HOLD
        manifest.non_healable_holds = []
        manifest.violations = [
            "Empty camera exposure scenes list: cannot clear photometry manifest without evaluated scenes."
        ]
        manifest.summary = "Camera Exposure Photometry manifest FAIL-CLOSED (0 scenes evaluated)."
        return {
            "compliant": False,
            "cleared": False,
            "storytelling_mode": eff_mode,
            "clearance_status": ExposureClearanceEnum.ADVISORY_HOLD,
            "issues": list(manifest.violations),
            "non_healable_holds": [],
            "scene_reports": [],
        }

    scene_reports: List[Dict[str, Any]] = []
    all_issues: List[str] = []
    agg_holds: List[str] = []
    statuses: set[ExposureClearanceEnum] = set()
    max_jump = 0.0

    prev_ev: Optional[float] = None
    for idx, sc in enumerate(manifest.scenes):
        rep = evaluate_scene_camera_exposure(sc, storytelling_mode=eff_mode)
        if prev_ev is None:
            jump = 0.0
        else:
            jump = abs(sc.photometry.delta_ev_stops - prev_ev)
        sc.inter_scene_ev_jump_stops = round(jump, 3)
        rep["inter_scene_ev_jump_stops"] = sc.inter_scene_ev_jump_stops
        max_jump = max(max_jump, jump)
        prev_ev = sc.photometry.delta_ev_stops

        if is_b and idx > 0 and jump > MODE_B_MAX_INTER_SCENE_EV_JUMP:
            msg = (
                f"Scene S{sc.scene_number:02d} Mode B inter-scene EV jump {jump:.3f} stops exceeds "
                f"continuous continuity ceiling ({MODE_B_MAX_INTER_SCENE_EV_JUMP:.2f} stops)."
            )
            rep["issues"].append(msg)
            rep["compliant"] = False
            rep["cleared"] = False
            if sc.clearance_status == ExposureClearanceEnum.CLEARED:
                sc.clearance_status = ExposureClearanceEnum.ADVISORY_HOLD
                rep["clearance_status"] = ExposureClearanceEnum.ADVISORY_HOLD
                sc.prompt_token = format_camera_exposure_prompt_block(sc)
                rep["prompt_token"] = sc.prompt_token
            sc.remediation_notes.append(
                "Match ND/T-stop exposure across adjacent Mode B continuous extension scenes within 0.33 EV."
            )

        scene_reports.append(rep)
        all_issues.extend(rep["issues"])
        for h in rep["non_healable_holds"]:
            if h not in agg_holds:
                agg_holds.append(h)
        statuses.add(rep["clearance_status"])

    ordered_holds = [h for h in HOLD_PRIORITY_ORDER if h in agg_holds]

    if ExposureClearanceEnum.SENSOR_HIGHLIGHT_CLIP_HOLD in statuses:
        overall_status = ExposureClearanceEnum.SENSOR_HIGHLIGHT_CLIP_HOLD
    elif ExposureClearanceEnum.IR_POLLUTION_CONTAMINATION_HOLD in statuses:
        overall_status = ExposureClearanceEnum.IR_POLLUTION_CONTAMINATION_HOLD
    elif ExposureClearanceEnum.DIFFRACTION_SOFTENING_HOLD in statuses:
        overall_status = ExposureClearanceEnum.DIFFRACTION_SOFTENING_HOLD
    elif ExposureClearanceEnum.LOW_LIGHT_SNR_COLLAPSE_HOLD in statuses:
        overall_status = ExposureClearanceEnum.LOW_LIGHT_SNR_COLLAPSE_HOLD
    elif ExposureClearanceEnum.PAN_JUDDER_STROBING_HOLD in statuses:
        overall_status = ExposureClearanceEnum.PAN_JUDDER_STROBING_HOLD
    elif all_issues:
        overall_status = ExposureClearanceEnum.ADVISORY_HOLD
    else:
        overall_status = ExposureClearanceEnum.CLEARED

    max_abs_ev = max((r["abs_delta_ev"] for r in scene_reports), default=0.0)
    max_clip = max((r["highlight_clip_stops"] for r in scene_reports), default=0.0)
    max_airy = max((r["airy_to_pitch_ratio"] for r in scene_reports), default=0.0)
    min_snr = min((r["snr_18_db"] for r in scene_reports), default=0.0)
    min_dr = min((r["dynamic_range_stops"] for r in scene_reports), default=0.0)
    max_pan = max((r["pan_judder_ratio"] for r in scene_reports), default=0.0)
    max_nd = max((r["nd_optical_density"] for r in scene_reports), default=0.0)

    cleared = (overall_status == ExposureClearanceEnum.CLEARED) and (len(all_issues) == 0) and (len(ordered_holds) == 0)

    manifest.storytelling_mode = eff_mode
    manifest.max_abs_delta_ev = round(max_abs_ev, 3)
    manifest.max_highlight_clip_stops = round(max_clip, 3)
    manifest.max_inter_scene_ev_jump = round(max_jump, 3)
    manifest.max_airy_to_pitch_ratio = round(max_airy, 3)
    manifest.min_snr_18_db = round(min_snr, 2)
    manifest.min_dynamic_range_stops = round(min_dr, 2)
    manifest.max_pan_judder_ratio = round(max_pan, 3)
    manifest.max_nd_optical_density = round(max_nd, 2)
    manifest.cleared = cleared
    manifest.clearance_status = overall_status
    manifest.non_healable_holds = list(ordered_holds)
    manifest.violations = list(all_issues)

    if not manifest.camera_exposure_token:
        seed = (
            f"{manifest.project_title}|{manifest.domain_archetype}|{eff_mode}|"
            f"{len(manifest.scenes)}|{max_abs_ev:.3f}|{min_snr:.2f}|{max_pan:.3f}"
        )
        manifest.camera_exposure_token = f"EXP-{hashlib.sha1(seed.encode('utf-8')).hexdigest()[:10].upper()}"

    manifest.prompt_token = format_camera_exposure_prompt_block(manifest)
    manifest.summary = (
        f"Camera Exposure ({eff_mode}): {len(manifest.scenes)} scenes | Max |dEV|={max_abs_ev:.2f} | "
        f"Clip={max_clip:.2f}st | Jump={max_jump:.2f}st | Airy={max_airy:.2f}x | "
        f"Min SNR={min_snr:.1f}dB | Min DR={min_dr:.1f}st | Pan={max_pan:.2f}x | "
        f"Status={overall_status.value.upper()}"
    )

    return {
        "compliant": cleared,
        "cleared": cleared,
        "storytelling_mode": eff_mode,
        "clearance_status": overall_status,
        "issues": list(all_issues),
        "non_healable_holds": list(ordered_holds),
        "scene_reports": scene_reports,
        "max_abs_delta_ev": manifest.max_abs_delta_ev,
        "max_highlight_clip_stops": manifest.max_highlight_clip_stops,
        "max_inter_scene_ev_jump": manifest.max_inter_scene_ev_jump,
        "max_airy_to_pitch_ratio": manifest.max_airy_to_pitch_ratio,
        "min_snr_18_db": manifest.min_snr_18_db,
        "min_dynamic_range_stops": manifest.min_dynamic_range_stops,
        "max_pan_judder_ratio": manifest.max_pan_judder_ratio,
        "max_nd_optical_density": manifest.max_nd_optical_density,
    }


validate_camera_exposure_manifest = evaluate_camera_exposure_compliance


def heal_camera_exposure_manifest(
    manifest: MasterCameraExposureManifest,
    storytelling_mode: Optional[Any] = None,
) -> MasterCameraExposureManifest:
    """Safely remediates advisory exposure/ND/diffraction/pan issues & Mode B EV jumps while STRICTLY preserving all 5 non-healable holds.

    Positional index-keyed hold tracking guarantees duplicate scene_number entries never clobber holds.
    Non-healable holds (NEVER masked, waived, or forged):
    - SENSOR_HIGHLIGHT_CLIP_HOLD
    - IR_POLLUTION_CONTAMINATION_HOLD
    - DIFFRACTION_SOFTENING_HOLD
    - LOW_LIGHT_SNR_COLLAPSE_HOLD
    - PAN_JUDDER_STROBING_HOLD
    """
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(manifest, "storytelling_mode", "A")
    )
    is_b = eff_mode == "B"
    max_ev = MODE_B_MAX_ABS_DELTA_EV if is_b else MODE_A_MAX_ABS_DELTA_EV
    max_clip = MODE_B_MAX_CLIP_STOPS if is_b else MODE_A_MAX_CLIP_STOPS
    max_airy = MODE_B_MAX_AIRY_RATIO if is_b else MODE_A_MAX_AIRY_RATIO
    max_judder = MODE_B_MAX_PAN_JUDDER_RATIO if is_b else MODE_A_MAX_PAN_JUDDER_RATIO

    healed = manifest.model_copy(deep=True)
    # Initial full evaluation (including inter-scene EV jumps)
    evaluate_camera_exposure_compliance(healed, storytelling_mode=eff_mode)
    initial_holds_by_idx: Dict[int, List[str]] = {
        idx: list(sc.non_healable_holds) for idx, sc in enumerate(healed.scenes)
    }

    for idx, sc in enumerate(healed.scenes):
        orig_holds = initial_holds_by_idx[idx]
        ph = sc.photometry
        nd = sc.nd_stack
        snr = sc.sensor_snr
        pm = sc.pan_motion

        ap_locked = _parse_strict_bool(ph.aperture_locked, default=False, default_on_invalid=True)
        nd_avail = _parse_strict_bool(ph.nd_slot_available, default=True, default_on_invalid=False)
        move_locked = _parse_strict_bool(pm.camera_move_locked, default=False, default_on_invalid=True)

        # 1. Healable diffraction advisory (ONLY when DIFFRACTION_SOFTENING_HOLD not present and aperture unlocked)
        if (
            "DIFFRACTION_SOFTENING_HOLD" not in orig_holds
            and "SENSOR_HIGHLIGHT_CLIP_HOLD" not in orig_holds
            and "LOW_LIGHT_SNR_COLLAPSE_HOLD" not in orig_holds
            and nd.airy_to_pitch_ratio > max_airy
            and not ap_locked
        ):
            safe_t = max(1.4, round((max_airy * 0.90 * nd.pixel_pitch_um) / AIRY_DISK_COEFF_UM, 2))
            if safe_t < ph.t_stop:
                ph.t_stop = safe_t

        # 2. Healable photometry / ND / Mode B inter-scene continuity (ONLY when no photometry/IR/SNR hard hold)
        if (
            "SENSOR_HIGHLIGHT_CLIP_HOLD" not in orig_holds
            and "IR_POLLUTION_CONTAMINATION_HOLD" not in orig_holds
            and "LOW_LIGHT_SNR_COLLAPSE_HOLD" not in orig_holds
        ):
            # Recompute required lux after any T-stop change
            ph_now = compute_photometric_exposure_metrics(
                ph.incident_lux, ph.t_stop, ph.ei_iso, ph.fps, ph.shutter_angle_deg,
                nd.nd_optical_density, nd.polarizer_optical_density,
                ph.sensor_highlight_stops, ph.peak_specular_stops_above_mid,
                ap_locked, nd_avail, eff_mode,
            )
            needs_ev_heal = (
                abs(ph_now["delta_ev_stops"]) > max_ev
                or ph_now["highlight_clip_stops"] > max_clip
                or (is_b and sc.inter_scene_ev_jump_stops > MODE_B_MAX_INTER_SCENE_EV_JUMP)
            )
            if needs_ev_heal and ph_now["valid"]:
                if nd_avail:
                    target_nd = max(0.0, round(ph_now["ideal_nd_od"] - nd.polarizer_optical_density, 2))
                    nd.nd_optical_density = target_nd
                    if target_nd >= HARD_IR_POLLUTION_ND_OD:
                        nd.ir_cut_filter_present = True
                        if nd.nd_filtration_type in (
                            NdFiltrationTypeEnum.NONE,
                            NdFiltrationTypeEnum.CLEAR_OPTICAL_FLAT,
                            NdFiltrationTypeEnum.STANDARD_ND,
                        ):
                            nd.nd_filtration_type = NdFiltrationTypeEnum.FSND_FULL_SPECTRUM
                    elif target_nd >= 0.90 and not nd.ir_cut_filter_present:
                        nd.ir_cut_filter_present = True
                        nd.nd_filtration_type = NdFiltrationTypeEnum.FSND_FULL_SPECTRUM
                elif not ap_locked:
                    # Adjust T-stop if no ND slot available
                    t_sec = ph.shutter_angle_deg / (360.0 * ph.fps)
                    e_eff = ph.incident_lux * (10.0 ** (-(nd.nd_optical_density + nd.polarizer_optical_density)))
                    ideal_t = math.sqrt(max(1.0, (e_eff * ph.ei_iso * t_sec) / PHOTOMETRIC_CALIBRATION_C))
                    max_t_diff = (max_airy * 0.95 * nd.pixel_pitch_um) / AIRY_DISK_COEFF_UM
                    ph.t_stop = round(max(1.4, min(max_t_diff, ideal_t)), 2)

            # Healable moderate IR advisory (0.90 <= OD < 1.20 without IR cut)
            if nd.nd_optical_density >= 0.90 and nd.nd_optical_density < HARD_IR_POLLUTION_ND_OD and not nd.ir_cut_filter_present:
                nd.ir_cut_filter_present = True
                nd.nd_filtration_type = NdFiltrationTypeEnum.FSND_FULL_SPECTRUM

            # Recompute post-exposure delta_ev_stops before evaluating SNR healing (never use stale pre-heal delta_ev)
            ph_recheck = compute_photometric_exposure_metrics(
                ph.incident_lux, ph.t_stop, ph.ei_iso, ph.fps, ph.shutter_angle_deg,
                nd.nd_optical_density, nd.polarizer_optical_density,
                ph.sensor_highlight_stops, ph.peak_specular_stops_above_mid,
                ap_locked, nd_avail, eff_mode,
            )
            eff_delta_ev = ph_recheck["delta_ev_stops"] if ph_recheck["valid"] else ph.delta_ev_stops
            if ph_recheck["valid"]:
                ph.delta_ev_stops = eff_delta_ev

            # Healable SNR/DR advisory (return EI toward native_base_ei when no hard SNR collapse)
            snr_now = compute_emva1288_sensor_snr(
                ph.ei_iso, snr.native_base_ei, snr.full_well_capacity_e,
                snr.quantum_efficiency, snr.read_noise_e, eff_delta_ev, eff_mode,
            )
            if snr_now["advisory"] and not snr_now["hard_hold"] and ph.ei_iso > snr.native_base_ei:
                ph.ei_iso = snr.native_base_ei
                if nd_avail:
                    ph_re = compute_photometric_exposure_metrics(
                        ph.incident_lux, ph.t_stop, ph.ei_iso, ph.fps, ph.shutter_angle_deg,
                        nd.nd_optical_density, nd.polarizer_optical_density,
                        ph.sensor_highlight_stops, ph.peak_specular_stops_above_mid,
                        ap_locked, nd_avail, eff_mode,
                    )
                    if ph_re["valid"]:
                        nd.nd_optical_density = max(0.0, round(ph_re["ideal_nd_od"] - nd.polarizer_optical_density, 2))
                        if nd.nd_optical_density >= 0.90:
                            nd.ir_cut_filter_present = True

        # 3. Healable pan-judder advisory (ONLY when PAN_JUDDER_STROBING_HOLD not present and move unlocked)
        if "PAN_JUDDER_STROBING_HOLD" not in orig_holds and pm.pan_judder_ratio > max_judder and not move_locked:
            t_crit = MODE_B_CRITICAL_PAN_PERIOD_S if is_b else MODE_A_CRITICAL_PAN_PERIOD_S
            omega_max = (pm.hfov_deg / t_crit) * (ph.fps / 24.0)
            pm.pan_deg_per_sec = round(max_judder * 0.92 * omega_max, 2)

    # Re-evaluate entire manifest from raw physics
    evaluate_camera_exposure_compliance(healed, storytelling_mode=eff_mode)

    # Mode B second-pass inter-scene continuity alignment (for non-held scenes only)
    if is_b and healed.max_inter_scene_ev_jump > MODE_B_MAX_INTER_SCENE_EV_JUMP:
        for idx, sc in enumerate(healed.scenes):
            orig_holds = initial_holds_by_idx[idx]
            if orig_holds:
                continue
            nd_avail = _parse_strict_bool(sc.photometry.nd_slot_available, default=True, default_on_invalid=False)
            if nd_avail:
                ph = sc.photometry
                nd = sc.nd_stack
                ph_now = compute_photometric_exposure_metrics(
                    ph.incident_lux, ph.t_stop, ph.ei_iso, ph.fps, ph.shutter_angle_deg,
                    nd.nd_optical_density, nd.polarizer_optical_density,
                    ph.sensor_highlight_stops, ph.peak_specular_stops_above_mid,
                    ph.aperture_locked, nd_avail, eff_mode,
                )
                if ph_now["valid"]:
                    target_nd = max(0.0, round(ph_now["ideal_nd_od"] - nd.polarizer_optical_density, 2))
                    nd.nd_optical_density = target_nd
                    if target_nd >= 0.90:
                        nd.ir_cut_filter_present = True
                        nd.nd_filtration_type = NdFiltrationTypeEnum.FSND_FULL_SPECTRUM
        evaluate_camera_exposure_compliance(healed, storytelling_mode=eff_mode)

    # Hard invariant guarantee: preserve all original non-healable holds keyed by positional index
    for idx, sc in enumerate(healed.scenes):
        orig_holds = initial_holds_by_idx.get(idx, [])
        for h in orig_holds:
            if h not in sc.non_healable_holds:
                sc.non_healable_holds.append(h)
            if h not in healed.non_healable_holds:
                healed.non_healable_holds.append(h)
        sc.non_healable_holds = [h for h in HOLD_PRIORITY_ORDER if h in sc.non_healable_holds]
        if sc.non_healable_holds and sc.clearance_status in (
            ExposureClearanceEnum.CLEARED,
            ExposureClearanceEnum.ADVISORY_HOLD,
        ):
            sc.clearance_status = ExposureClearanceEnum(sc.non_healable_holds[0].lower())
            sc.prompt_token = format_camera_exposure_prompt_block(sc)
    if healed.non_healable_holds:
        healed.non_healable_holds = [h for h in HOLD_PRIORITY_ORDER if h in healed.non_healable_holds]
        healed.cleared = False
        healed.clearance_status = ExposureClearanceEnum(healed.non_healable_holds[0].lower())
        healed.prompt_token = format_camera_exposure_prompt_block(healed)

    return healed


# ---------------------------------------------------------------------------
# Manifest Compilation & Telemetry Extraction
# ---------------------------------------------------------------------------
def compile_camera_exposure_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterCameraExposureManifest:
    """Compiles and validates MasterCameraExposureManifest across all scenes in MasterProductionBible."""
    dom = _resolve_domain_str(bible)
    prof = get_domain_camera_exposure_profile(dom)
    if domain_profile:
        prof.update(domain_profile)

    eff_mode = normalize_storytelling_mode(bible)
    proj_title = str(getattr(bible, "project_title", "") or "Commercial Production")
    existing_m = (
        getattr(bible, "master_camera_exposure", None)
        or getattr(bible, "camera_exposure_manifest", None)
        or getattr(bible, "master_exposure_photometry", None)
        or getattr(bible, "camera_exposure", None)
    )
    raw_scenes = list(getattr(bible, "scenes", None) or [])

    scene_specs: List[SceneCameraExposureSpec] = []
    if raw_scenes:
        existing_scenes_list: List[SceneCameraExposureSpec] = (
            list(getattr(existing_m, "scenes", None) or []) if existing_m is not None else []
        )
        existing_by_num: Dict[int, List[SceneCameraExposureSpec]] = {}
        existing_holds_by_id: Dict[int, List[str]] = {}
        for s in existing_scenes_list:
            if s is None:
                continue
            s_key = int(getattr(s, "scene_number", 0) or 0)
            existing_by_num.setdefault(s_key, []).append(s)
            rep_ex = evaluate_scene_camera_exposure(s.model_copy(deep=True), storytelling_mode=eff_mode)
            ex_holds = list(rep_ex.get("non_healable_holds") or [])
            for ch in list(getattr(s, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in NON_HEALABLE_HOLD_CODES and ch_u not in ex_holds:
                    ex_holds.append(ch_u)
            existing_holds_by_id[id(s)] = ex_holds

        consumed_existing_ids: set[int] = set()
        raw_scene_nums: set[int] = set()

        s_enum, _ = _parse_sensor_profile(prof.get("sensor_profile", CinemaSensorProfileEnum.ARRI_ALEXA_35_S35))
        nd_enum, _ = _parse_nd_filtration_type(prof.get("nd_filtration_type", NdFiltrationTypeEnum.FSND_FULL_SPECTRUM))

        for idx, sc in enumerate(raw_scenes, start=1):
            _raw_idx = getattr(sc, "scene_index", None)
            s_num = int(_raw_idx) if _raw_idx is not None else idx
            raw_scene_nums.add(s_num)
            s_title = str(getattr(sc, "scene_title", f"Scene {s_num}") or f"Scene {s_num}")
            sc_spec = getattr(sc, "camera_exposure_spec", None)
            candidates = [c for c in existing_by_num.get(s_num, []) if id(c) not in consumed_existing_ids]

            if sc_spec is not None:
                spec_copy = sc_spec.model_copy(deep=True)
                for c in candidates:
                    if not existing_holds_by_id.get(id(c)):
                        consumed_existing_ids.add(id(c))
                        break
            elif candidates:
                held_candidates = [c for c in candidates if existing_holds_by_id.get(id(c))]
                chosen = held_candidates[0] if held_candidates else candidates[0]
                consumed_existing_ids.add(id(chosen))
                spec_copy = chosen.model_copy(deep=True)
                for c in candidates:
                    if id(c) != id(chosen) and not existing_holds_by_id.get(id(c)):
                        consumed_existing_ids.add(id(c))
            else:
                spec_copy = SceneCameraExposureSpec(
                    scene_number=s_num,
                    scene_title=s_title,
                    storytelling_mode=eff_mode,
                    photometry=IncidentPhotometrySpec(
                        incident_lux=float(prof["incident_lux"]),
                        t_stop=float(prof["t_stop"]),
                        ei_iso=float(prof["ei_iso"]),
                        fps=float(prof["fps"]),
                        shutter_angle_deg=float(prof["shutter_angle_deg"]),
                        sensor_highlight_stops=float(prof["sensor_highlight_stops"]),
                        peak_specular_stops_above_mid=float(prof["peak_specular_stops_above_mid"]),
                        aperture_locked=False,
                        nd_slot_available=True,
                    ),
                    nd_stack=OpticalNdStackSpec(
                        nd_filtration_type=nd_enum or NdFiltrationTypeEnum.FSND_FULL_SPECTRUM,
                        nd_optical_density=float(prof["nd_optical_density"]),
                        polarizer_optical_density=float(prof["polarizer_optical_density"]),
                        ir_cut_filter_present=_parse_strict_bool(prof.get("ir_cut_filter_present", True), True, False),
                        pixel_pitch_um=float(prof["pixel_pitch_um"]),
                    ),
                    sensor_snr=SensorEmvaSnrSpec(
                        sensor_profile=s_enum or CinemaSensorProfileEnum.ARRI_ALEXA_35_S35,
                        native_base_ei=float(prof["native_base_ei"]),
                        full_well_capacity_e=float(prof["full_well_capacity_e"]),
                        quantum_efficiency=float(prof["quantum_efficiency"]),
                        read_noise_e=float(prof["read_noise_e"]),
                    ),
                    pan_motion=PanJudderMotionSpec(
                        hfov_deg=float(prof["hfov_deg"]),
                        sensor_width_px=int(prof["sensor_width_px"]),
                        pan_deg_per_sec=float(prof["pan_deg_per_sec"]),
                        camera_move_locked=False,
                    ),
                )
            evaluate_scene_camera_exposure(spec_copy, storytelling_mode=eff_mode)
            try:
                sc.camera_exposure_spec = spec_copy
            except Exception:
                pass
            scene_specs.append(spec_copy)

        # Preserve any unconsumed master-only orphan scenes AND any extra unconsumed held duplicate scenes
        for s in existing_scenes_list:
            if s is None or id(s) in consumed_existing_ids:
                continue
            s_key = int(getattr(s, "scene_number", 0) or 0)
            if (s_key not in raw_scene_nums) or bool(existing_holds_by_id.get(id(s))):
                orphan_copy = s.model_copy(deep=True)
                evaluate_scene_camera_exposure(orphan_copy, storytelling_mode=eff_mode)
                scene_specs.append(orphan_copy)
    elif existing_m is not None and getattr(existing_m, "scenes", None):
        for s in existing_m.scenes:
            spec_copy = s.model_copy(deep=True)
            evaluate_scene_camera_exposure(spec_copy, storytelling_mode=eff_mode)
            scene_specs.append(spec_copy)

    manifest = MasterCameraExposureManifest(
        project_title=proj_title,
        domain_archetype=dom,
        storytelling_mode=eff_mode,
        scenes=scene_specs,
    )
    evaluate_camera_exposure_compliance(manifest, storytelling_mode=eff_mode)

    try:
        setattr(bible, "master_camera_exposure", manifest)
    except Exception:
        pass
    return manifest


synthesize_camera_exposure_manifest = compile_camera_exposure_manifest


def get_camera_exposure_telemetry_metrics(manifest: MasterCameraExposureManifest) -> Dict[str, Any]:
    """Returns exactly the 8 zero-leak SAFE_KEYS telemetry metrics for PM-FEAT-080 Camera Exposure & Photometry."""
    return {
        "camera_exposure_token": str(manifest.camera_exposure_token or ""),
        "exposure_max_ev_error": float(manifest.max_abs_delta_ev),
        "exposure_min_snr_18_db": float(manifest.min_snr_18_db),
        "exposure_min_dr_stops": float(manifest.min_dynamic_range_stops),
        "exposure_max_nd_od": float(manifest.max_nd_optical_density),
        "exposure_max_airy_ratio": float(manifest.max_airy_to_pitch_ratio),
        "exposure_max_pan_judder": float(manifest.max_pan_judder_ratio),
        "camera_exposure_cleared": bool(manifest.cleared),
    }


# ---------------------------------------------------------------------------
# Artifact Compilers & Exporters (JSON, 2x CSV, Markdown)
# ---------------------------------------------------------------------------
def _resolve_manifest(
    manifest_or_bible: Union[MasterCameraExposureManifest, MasterProductionBible],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterCameraExposureManifest] = None,
) -> MasterCameraExposureManifest:
    if manifest is not None:
        return manifest
    if isinstance(manifest_or_bible, MasterCameraExposureManifest):
        return manifest_or_bible
    existing = (
        getattr(manifest_or_bible, "master_camera_exposure", None)
        or getattr(manifest_or_bible, "camera_exposure_manifest", None)
        or getattr(manifest_or_bible, "master_exposure_photometry", None)
        or getattr(manifest_or_bible, "camera_exposure", None)
    )
    if existing is not None and isinstance(existing, MasterCameraExposureManifest):
        return existing
    return compile_camera_exposure_manifest(manifest_or_bible, domain_profile=domain_profile)


def _resolve_export_path(output_dir: Union[str, Path], default_filename: str) -> Path:
    p = Path(output_dir)
    if p.suffix.lower() in (".json", ".csv", ".md") and not p.is_dir():
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    p.mkdir(parents=True, exist_ok=True)
    return p / default_filename


def compile_camera_exposure_json(
    manifest_or_bible: Union[MasterCameraExposureManifest, MasterProductionBible],
    manifest: Optional[MasterCameraExposureManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles indented JSON string for camera_exposure_manifest.json."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    return json.dumps(m.model_dump(mode="json"), indent=2, allow_nan=False)


def compile_sensor_exposure_snr_csv(
    manifest_or_bible: Union[MasterCameraExposureManifest, MasterProductionBible],
    manifest: Optional[MasterCameraExposureManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles formula-neutralized CSV ledger for incident photometry, EMVA 1288 SNR & pan-judder."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "Scene",
            "Scene Title",
            "Mode",
            "Sensor Profile",
            "Incident Lux",
            "T-Stop",
            "EI (ISO)",
            "FPS",
            "Shutter (deg)",
            "Required Lux",
            "Effective Lux",
            "Delta EV (stops)",
            "EV Jump (stops)",
            "Clip (stops)",
            "Airy/Pitch Ratio",
            "SNR 18% (dB)",
            "DR (stops)",
            "Pan (deg/s)",
            "Pan Judder Ratio",
            "Blur (px)",
            "Non-Healable Holds",
            "Clearance Status",
        ]
    )
    for sc in m.scenes:
        sp_val = (
            sc.sensor_snr.sensor_profile.value
            if hasattr(sc.sensor_snr.sensor_profile, "value")
            else str(sc.sensor_snr.sensor_profile)
        )
        st_val = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        holds_str = ";".join(sc.non_healable_holds) if sc.non_healable_holds else "NONE"
        writer.writerow(
            [
                sc.scene_number,
                neutralize_csv_cell(sc.scene_title),
                neutralize_csv_cell(sc.storytelling_mode),
                neutralize_csv_cell(sp_val),
                f"{sc.photometry.incident_lux:.1f}",
                f"{sc.photometry.t_stop:.2f}",
                f"{sc.photometry.ei_iso:.0f}",
                f"{sc.photometry.fps:.2f}",
                f"{sc.photometry.shutter_angle_deg:.1f}",
                f"{sc.photometry.required_lux:.2f}",
                f"{sc.photometry.effective_lux:.2f}",
                f"{sc.photometry.delta_ev_stops:+.3f}",
                f"{sc.inter_scene_ev_jump_stops:.3f}",
                f"{sc.photometry.highlight_clip_stops:.3f}",
                f"{sc.nd_stack.airy_to_pitch_ratio:.3f}",
                f"{sc.sensor_snr.snr_18_db:.2f}",
                f"{sc.sensor_snr.dynamic_range_stops:.2f}",
                f"{sc.pan_motion.pan_deg_per_sec:.2f}",
                f"{sc.pan_motion.pan_judder_ratio:.3f}",
                f"{sc.pan_motion.motion_blur_px:.2f}",
                neutralize_csv_cell(holds_str),
                neutralize_csv_cell(st_val),
            ]
        )
    return output.getvalue()


def compile_mattebox_filter_pack_csv(
    manifest_or_bible: Union[MasterCameraExposureManifest, MasterProductionBible],
    manifest: Optional[MasterCameraExposureManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles formula-neutralized CSV mattebox optical filtration & IR-cut order sheet."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "Scene",
            "Scene Title",
            "Filter Tray Size",
            "ND Filtration Type",
            "ND Optical Density",
            "Polarizer OD",
            "Total OD",
            "Ideal ND OD",
            "IR-Cut Present",
            "IR Pollution Risk",
            "ND Slot Available",
            "Aperture Locked",
            "Pixel Pitch (um)",
            "Airy Disk (um)",
            "Airy/Pitch Ratio",
            "Clearance Status",
        ]
    )
    for sc in m.scenes:
        nd = sc.nd_stack
        nd_val = nd.nd_filtration_type.value if hasattr(nd.nd_filtration_type, "value") else str(nd.nd_filtration_type)
        st_val = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        writer.writerow(
            [
                sc.scene_number,
                neutralize_csv_cell(sc.scene_title),
                neutralize_csv_cell(nd.filter_tray_size),
                neutralize_csv_cell(nd_val),
                f"{nd.nd_optical_density:.2f}",
                f"{nd.polarizer_optical_density:.2f}",
                f"{nd.total_optical_density:.2f}",
                f"{sc.photometry.ideal_nd_od:.2f}",
                neutralize_csv_cell(str(nd.ir_cut_filter_present)),
                neutralize_csv_cell(str(nd.ir_pollution_risk)),
                neutralize_csv_cell(str(sc.photometry.nd_slot_available)),
                neutralize_csv_cell(str(sc.photometry.aperture_locked)),
                f"{nd.pixel_pitch_um:.2f}",
                f"{nd.airy_disk_um:.3f}",
                f"{nd.airy_to_pitch_ratio:.3f}",
                neutralize_csv_cell(st_val),
            ]
        )
    return output.getvalue()


def compile_dp_exposure_brief_md(
    manifest_or_bible: Union[MasterCameraExposureManifest, MasterProductionBible],
    manifest: Optional[MasterCameraExposureManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles executive Director of Photography Exposure, ND Stack, EMVA 1288 SNR & Pan-Judder Brief."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    st_val = m.clearance_status.value if hasattr(m.clearance_status, "value") else str(m.clearance_status)
    lines: List[str] = [
        "# Director of Photography Exposure, Photometry & Sensor SNR Brief",
        f"**Project**: {m.project_title or 'Commercial Production'}",
        f"**Exposure Token**: `{m.camera_exposure_token}` | **Domain**: `{m.domain_archetype}` | **Mode**: `Mode {m.storytelling_mode}`",
        "",
        "## Executive Photometry, Diffraction, EMVA 1288 & Pan-Judder KPIs",
        f"- **Max |Delta EV|**: `{m.max_abs_delta_ev:.3f} stops` (Mode A <= `{MODE_A_MAX_ABS_DELTA_EV:.2f}`, Mode B <= `{MODE_B_MAX_ABS_DELTA_EV:.2f}`)",
        f"- **Max Specular Clip / Inter-Scene EV Jump**: `{m.max_highlight_clip_stops:.2f} st` / `{m.max_inter_scene_ev_jump:.3f} st` (Mode B Jump <= `{MODE_B_MAX_INTER_SCENE_EV_JUMP:.2f}`)",
        f"- **Max Airy/Pitch Diffraction Ratio**: `{m.max_airy_to_pitch_ratio:.3f}x` (Mode A <= `{MODE_A_MAX_AIRY_RATIO:.2f}`, Mode B <= `{MODE_B_MAX_AIRY_RATIO:.2f}`, Hold > `2.50x` locked)",
        f"- **Min Mid-Gray 18% SNR / Dynamic Range**: `{m.min_snr_18_db:.2f} dB` / `{m.min_dynamic_range_stops:.2f} stops` (Hard Floors: `24.0 dB` / `9.5 stops`)",
        f"- **Max ASC Pan-Judder Ratio**: `{m.max_pan_judder_ratio:.3f}x` (Mode A <= `{MODE_A_MAX_PAN_JUDDER_RATIO:.2f}`, Mode B <= `{MODE_B_MAX_PAN_JUDDER_RATIO:.2f}`)",
        f"- **Max ND Optical Density**: `OD {m.max_nd_optical_density:.2f}` (IR-Cut Mandatory >= `OD 1.20`)",
        f"- **Overall Clearance**: `{m.cleared}` (Status: `{st_val}`, Non-Healable Holds: `{', '.join(m.non_healable_holds) or 'NONE'}`)",
        "",
        "## Scene-by-Scene Photometry, ND Stack & EMVA 1288 Matrix",
        "| Scene | Sensor | Lux | T-Stop | EI | ND (IR) | dEV | Clip | Airy | SNR (dB) | DR (st) | Pan | Status |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for sc in m.scenes:
        sp_val = (
            sc.sensor_snr.sensor_profile.value
            if hasattr(sc.sensor_snr.sensor_profile, "value")
            else str(sc.sensor_snr.sensor_profile)
        )
        sc_st = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        ir_tag = "IR+" if sc.nd_stack.ir_cut_filter_present else "NO-IR"
        lines.append(
            f"| S{sc.scene_number:02d} | `{sp_val}` | `{sc.photometry.incident_lux:.0f}` | "
            f"`T/{sc.photometry.t_stop:.1f}` | `{sc.photometry.ei_iso:.0f}` | "
            f"`{sc.nd_stack.nd_optical_density:.2f} ({ir_tag})` | `{sc.photometry.delta_ev_stops:+.2f}` | "
            f"`{sc.photometry.highlight_clip_stops:.2f}` | `{sc.nd_stack.airy_to_pitch_ratio:.2f}x` | "
            f"`{sc.sensor_snr.snr_18_db:.1f}` | `{sc.sensor_snr.dynamic_range_stops:.1f}` | "
            f"`{sc.pan_motion.pan_judder_ratio:.2f}x` | `{sc_st}` |"
        )
    if m.violations:
        lines.extend(["", "## Optical & Photometric Violations / Non-Healable Holds (Fail-Closed)"])
        for v in m.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_camera_exposure_json(
    manifest: Union[MasterCameraExposureManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "camera_exposure_manifest.json")
    path.write_text(compile_camera_exposure_json(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_sensor_exposure_snr_csv(
    manifest: Union[MasterCameraExposureManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "sensor_exposure_snr_ledger.csv")
    path.write_text(compile_sensor_exposure_snr_csv(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_mattebox_filter_pack_csv(
    manifest: Union[MasterCameraExposureManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "mattebox_filter_pack_order.csv")
    path.write_text(compile_mattebox_filter_pack_csv(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_dp_exposure_brief_md(
    manifest: Union[MasterCameraExposureManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "dp_exposure_photometry_brief.md")
    path.write_text(compile_dp_exposure_brief_md(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_camera_exposure_bundle(
    manifest_or_bible: Union[MasterCameraExposureManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    manifest: Optional[MasterCameraExposureManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-080 Camera Exposure & Photometry artifacts to output_dir."""
    m = _resolve_manifest(manifest_or_bible, manifest=manifest, domain_profile=domain_profile)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    return {
        "camera_exposure_manifest_json": str(
            export_camera_exposure_json(m, out / "camera_exposure_manifest.json")
        ),
        "sensor_exposure_snr_ledger_csv": str(
            export_sensor_exposure_snr_csv(m, out / "sensor_exposure_snr_ledger.csv")
        ),
        "mattebox_filter_pack_order_csv": str(
            export_mattebox_filter_pack_csv(m, out / "mattebox_filter_pack_order.csv")
        ),
        "dp_exposure_photometry_brief_md": str(
            export_dp_exposure_brief_md(m, out / "dp_exposure_photometry_brief.md")
        ),
    }


export_all_camera_exposure_artifacts = export_camera_exposure_bundle


__all__ = [
    "PHOTOMETRIC_CALIBRATION_C",
    "AIRY_DISK_COEFF_UM",
    "MODE_A_MAX_ABS_DELTA_EV",
    "MODE_B_MAX_ABS_DELTA_EV",
    "MODE_A_MAX_CLIP_STOPS",
    "MODE_B_MAX_CLIP_STOPS",
    "MODE_B_MAX_INTER_SCENE_EV_JUMP",
    "HARD_MAX_CLIP_STOPS",
    "HARD_MAX_LOCKED_DELTA_EV",
    "MODE_A_MAX_AIRY_RATIO",
    "MODE_B_MAX_AIRY_RATIO",
    "HARD_MAX_LOCKED_AIRY_RATIO",
    "HARD_IR_POLLUTION_ND_OD",
    "MODE_A_MIN_SNR_DB",
    "MODE_B_MIN_SNR_DB",
    "MODE_A_MIN_DR_STOPS",
    "MODE_B_MIN_DR_STOPS",
    "HARD_MIN_SNR_DB",
    "HARD_MIN_DR_STOPS",
    "MODE_A_CRITICAL_PAN_PERIOD_S",
    "MODE_B_CRITICAL_PAN_PERIOD_S",
    "MODE_A_MAX_PAN_JUDDER_RATIO",
    "MODE_B_MAX_PAN_JUDDER_RATIO",
    "HARD_MAX_LOCKED_PAN_JUDDER_RATIO",
    "HOLD_PRIORITY_ORDER",
    "NON_HEALABLE_HOLD_CODES",
    "CINEMA_SENSOR_PROFILES",
    "CinemaSensorProfileEnum",
    "NdFiltrationTypeEnum",
    "ExposureClearanceEnum",
    "IncidentPhotometrySpec",
    "OpticalNdStackSpec",
    "SensorEmvaSnrSpec",
    "PanJudderMotionSpec",
    "SceneCameraExposureSpec",
    "MasterCameraExposureManifest",
    "normalize_storytelling_mode",
    "compute_photometric_exposure_metrics",
    "compute_ir_pollution_and_diffraction",
    "compute_emva1288_sensor_snr",
    "compute_pan_judder_and_blur",
    "format_camera_exposure_prompt_block",
    "build_camera_exposure_prompt_token",
    "render_camera_exposure_prompt_token",
    "get_domain_camera_exposure_profile",
    "evaluate_scene_camera_exposure",
    "evaluate_camera_exposure_compliance",
    "validate_camera_exposure_manifest",
    "heal_camera_exposure_manifest",
    "compile_camera_exposure_manifest",
    "synthesize_camera_exposure_manifest",
    "get_camera_exposure_telemetry_metrics",
    "compile_camera_exposure_json",
    "compile_sensor_exposure_snr_csv",
    "compile_mattebox_filter_pack_csv",
    "compile_dp_exposure_brief_md",
    "export_camera_exposure_json",
    "export_sensor_exposure_snr_csv",
    "export_mattebox_filter_pack_csv",
    "export_dp_exposure_brief_md",
    "export_camera_exposure_bundle",
    "export_all_camera_exposure_artifacts",
]
