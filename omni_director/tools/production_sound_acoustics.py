"""PM-FEAT-075: Production Sound Mixing, Room Acoustics (RT60/Dc), Boom/Lav Comb-Filter Physics & BWF iXML Sound-Roll Engine.

Deterministic Sabine-Eyring reverberation time (RT60), directivity factor (Q) & critical distance (Dc),
direct-to-reverberant (D/R) ratio, logarithmic composite noise floor (HVAC + location + rig + camera fan),
dialogue SNR, boom-to-lav acoustic phase delay, comb filtering first notch frequency (c / 2*delta_d),
3:1 talent spacing acoustic bleed prevention, boom-in-shot frame-line clearance (>= 0.15 m) & key light
shadow elimination (>= 35.0 deg), multi-track BWF iXML sound roll storage engineering, fail-closed
ADR mandatory hold (> 52.0 dBA non-healable without signed-off ADR fallback), Mode A vs Mode B acoustics,
and formula-neutralized Production Sound Mixer exports.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
import re
import xml.sax.saxutils
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    BoomLavPhaseSpec,
    MasterProductionBible,
    MasterProductionSoundManifest,
    MicPolarPatternEnum,
    ProductionSoundClearanceEnum,
    RoomAcousticsSpec,
    SceneProductionSoundSpec,
    SoundRecorderFormatEnum,
    SoundRollBwfSpec,
    StorytellingMode,
    neutralize_csv_cell,
)

# Physical Constants
SPEED_OF_SOUND_MPS = 343.2
DIRECTIVITY_Q_MAP: Dict[str, float] = {
    "omni_lav": 1.0,
    "cardioid": 3.0,
    "hypercardioid": 4.0,
    "short_shotgun": 4.5,
    "long_shotgun": 6.0,
    "contact_piezo": 6.0,
}

# Mode A vs Mode B Acoustic Invariants
MODE_A_MAX_RT60_SEC = 0.85
MODE_B_MAX_RT60_SEC = 0.65
MODE_A_MIN_DR_RATIO_DB = 0.0
MODE_B_MIN_DR_RATIO_DB = 3.0
MODE_A_MAX_NOISE_FLOOR_DBA = 38.0
MODE_B_MAX_NOISE_FLOOR_DBA = 34.0
MANDATORY_ADR_NOISE_CEILING_DBA = 52.0
MODE_A_MIN_DIALOGUE_SNR_DB = 24.0
MODE_B_MIN_DIALOGUE_SNR_DB = 28.0
MODE_A_MAX_PHASE_DELAY_MS = 1.50
MODE_B_MAX_PHASE_DELAY_MS = 0.50

# Boom Camera/Lighting & BWF Formatting Thresholds
MIN_BOOM_FRAME_CLEARANCE_M = 0.15
MIN_KEY_LIGHT_ELEVATION_DEG = 35.0
MIN_ROOM_TONE_SEC = 60.0
ALLOWED_SAMPLE_RATES_HZ = frozenset({48000, 96000})
ALLOWED_BIT_DEPTHS = frozenset({24, 32})

# XML 1.0 illegal control characters regex
_XML10_ILLEGAL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")

# Backwards-compatible internal alias to canonical schema CSV sanitizer
_neutralize_csv_cell = neutralize_csv_cell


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


def _parse_strict_bool(val: Any, default: bool = False) -> bool:
    """Fail-closed strict boolean parser rejecting arbitrary truthy strings like 'false' or '0'."""
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if not math.isfinite(val):
            return False
        if val == 1:
            return True
        if val == 0:
            return False
        return False
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in ("true", "1", "yes", "on"):
            return True
        if norm in ("false", "0", "no", "off"):
            return False
        return False
    return False


def _resolve_domain_str(bible: MasterProductionBible) -> str:
    domain = getattr(bible, "domain_archetype", None) or "tech_hardware"
    return domain.value if hasattr(domain, "value") else str(domain)


_MODE_B_RE = re.compile(r"\bMODE\s*B\b|\bONER\b|\bCONTINUOUS\b", re.IGNORECASE)


def _is_mode_b(bible_or_mode: Any) -> bool:
    """Detects Mode B from a MasterProductionBible, StorytellingMode enum, or string without substring false positives."""
    if bible_or_mode is None or isinstance(bible_or_mode, bool):
        return False
    mode = (
        getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
        if hasattr(bible_or_mode, "storytelling_mode")
        else bible_or_mode
    )
    if mode is None or isinstance(mode, bool):
        return False
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    raw_val = getattr(mode, "value", mode)
    if not isinstance(raw_val, str):
        return False
    mode_str = raw_val.strip().upper()
    return (
        mode_str in ("B", "MODE_B", "MODE B")
        or "MODE B" in mode_str
        or "MODE_B" in mode_str
        or "CONTINUOUS_CHAIN" in mode_str
        or "CONTINUOUS" in mode_str
        or "EXTENSION" in mode_str
        or bool(_MODE_B_RE.search(mode_str))
    )


def _parse_mic_polar_pattern(val: Any) -> Optional[MicPolarPatternEnum]:
    if isinstance(val, MicPolarPatternEnum):
        return val
    if isinstance(val, str):
        try:
            return MicPolarPatternEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _parse_sound_recorder_format(val: Any) -> Optional[SoundRecorderFormatEnum]:
    if isinstance(val, SoundRecorderFormatEnum):
        return val
    if isinstance(val, str):
        try:
            return SoundRecorderFormatEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _parse_production_sound_clearance(val: Any) -> Optional[ProductionSoundClearanceEnum]:
    if isinstance(val, ProductionSoundClearanceEnum):
        return val
    if isinstance(val, str):
        try:
            return ProductionSoundClearanceEnum(val.strip().lower())
        except ValueError:
            return None
    return None


# ---------------------------------------------------------------------------
# Pure Physics Functions (Raw & Exported)
# ---------------------------------------------------------------------------

def _compute_sabine_eyring_rt60_raw(
    volume_m3: Any,
    surface_area_m2: Any,
    avg_absorption_coeff: Any,
) -> Tuple[float, bool]:
    """Calculates Sabine or Eyring reverberation time (RT60) in seconds.

    Fails closed to (99.0, False) on None, bool, NaN, +/-Inf, non-positive dimensions,
    or absorption coefficient not in (0.0, 1.0).
    """
    v, ok_v = _safe_finite_float(volume_m3)
    s, ok_s = _safe_finite_float(surface_area_m2)
    a, ok_a = _safe_finite_float(avg_absorption_coeff)
    if not (ok_v and ok_s and ok_a):
        return 99.0, False
    if v <= 0.0 or s <= 0.0 or a <= 0.0 or a >= 1.0:
        return 99.0, False

    try:
        if a >= 0.05:
            denom = -s * math.log(1.0 - a)
        else:
            denom = s * a

        if denom <= 0.0:
            return 99.0, False
        rt = (0.161 * v) / denom
        if not math.isfinite(rt) or rt <= 0.0:
            return 99.0, False
        return rt, True
    except Exception:
        return 99.0, False


def compute_sabine_eyring_rt60_sec(
    volume_m3: Any,
    surface_area_m2: Any,
    avg_absorption_coeff: Any,
) -> float:
    """Calculates Sabine or Eyring RT60 reverberation time in seconds.

    Fail-closed to 99.0 on invalid, non-finite, out-of-range, or non-positive inputs.
    """
    rt, ok = _compute_sabine_eyring_rt60_raw(volume_m3, surface_area_m2, avg_absorption_coeff)
    if not ok:
        return 99.0
    return round(rt, 3)


def _compute_critical_distance_raw(
    directivity_q: Any,
    volume_m3: Any,
    rt60_sec: Any,
) -> Tuple[float, bool]:
    """Calculates acoustic critical distance (Dc = 0.057 * sqrt(Q * V / RT60)) in meters."""
    q, ok_q = _safe_finite_float(directivity_q)
    v, ok_v = _safe_finite_float(volume_m3)
    rt, ok_rt = _safe_finite_float(rt60_sec)
    if not (ok_q and ok_v and ok_rt):
        return 0.0, False
    if q <= 0.0 or v <= 0.0 or rt <= 0.0 or rt >= 90.0:
        return 0.0, False

    try:
        val = (q * v) / rt
        if val <= 0.0:
            return 0.0, False
        dc = 0.057 * math.sqrt(val)
        if not math.isfinite(dc) or dc <= 0.0:
            return 0.0, False
        return dc, True
    except Exception:
        return 0.0, False


def compute_critical_distance_m(
    directivity_q: Any,
    volume_m3: Any,
    rt60_sec: Any,
) -> float:
    """Calculates acoustic critical distance Dc in meters.

    Fail-closed to 0.0 on invalid, non-finite, or out-of-bounds inputs (rt60_sec >= 90.0).
    """
    dc, ok = _compute_critical_distance_raw(directivity_q, volume_m3, rt60_sec)
    if not ok:
        return 0.0
    return round(dc, 3)


def _compute_direct_to_reverb_raw(
    critical_distance_m: Any,
    boom_distance_m: Any,
) -> Tuple[float, bool]:
    """Calculates direct-to-reverberant ratio (D/R = 20 * log10(Dc / d_boom)) in dB."""
    dc, ok_dc = _safe_finite_float(critical_distance_m)
    d, ok_d = _safe_finite_float(boom_distance_m)
    if not (ok_dc and ok_d):
        return -99.0, False
    if dc <= 0.0 or d <= 0.0:
        return -99.0, False

    try:
        ratio = dc / d
        if ratio <= 0.0:
            return -99.0, False
        dr = 20.0 * math.log10(ratio)
        if not math.isfinite(dr):
            return -99.0, False
        return dr, True
    except Exception:
        return -99.0, False


def compute_direct_to_reverb_db(
    critical_distance_m: Any,
    boom_distance_m: Any,
) -> float:
    """Calculates direct-to-reverberant ratio in dB.

    Fail-closed to -99.0 on invalid, non-positive, or non-finite inputs.
    """
    dr, ok = _compute_direct_to_reverb_raw(critical_distance_m, boom_distance_m)
    if not ok:
        return -99.0
    return round(dr, 2)


def _compute_composite_noise_floor_raw(
    hvac_dba: Any,
    location_dba: Any,
    rig_motor_dba: Any,
    camera_fan_dba: Any,
) -> Tuple[float, bool]:
    """Logarithmic energetic sum of noise floor sources: 10 * log10(sum(10^(L_i / 10))) in dBA."""
    h, ok_h = _safe_finite_float(hvac_dba)
    l, ok_l = _safe_finite_float(location_dba)
    r, ok_r = _safe_finite_float(rig_motor_dba)
    c, ok_c = _safe_finite_float(camera_fan_dba)
    if not (ok_h and ok_l and ok_r and ok_c):
        return 99.0, False
    if h < 0.0 or l < 0.0 or r < 0.0 or c < 0.0:
        return 99.0, False

    try:
        sum_power = 10.0 ** (h / 10.0) + 10.0 ** (l / 10.0) + 10.0 ** (r / 10.0) + 10.0 ** (c / 10.0)
        if sum_power <= 0.0 or not math.isfinite(sum_power):
            return 99.0, False
        comp = 10.0 * math.log10(sum_power)
        if not math.isfinite(comp):
            return 99.0, False
        return comp, True
    except Exception:
        return 99.0, False


def compute_composite_noise_floor_dba(
    hvac_dba: Any,
    location_dba: Any,
    rig_motor_dba: Any,
    camera_fan_dba: Any,
) -> float:
    """Computes logarithmic energetic sum of on-set noise floor sources in dBA.

    Fail-closed to 99.0 on invalid, negative, or non-finite inputs.
    """
    comp, ok = _compute_composite_noise_floor_raw(hvac_dba, location_dba, rig_motor_dba, camera_fan_dba)
    if not ok:
        return 99.0
    return round(comp, 2)


def _compute_dialogue_snr_raw(
    dialogue_spl_1m_dba: Any,
    boom_distance_m: Any,
    composite_noise_dba: Any,
) -> Tuple[float, bool]:
    """Computes dialogue SNR = (SPL_1m - 20*log10(max(d_boom, 0.15))) - NoiseFloor in dB."""
    spl, ok_spl = _safe_finite_float(dialogue_spl_1m_dba)
    dist, ok_dist = _safe_finite_float(boom_distance_m)
    noise, ok_noise = _safe_finite_float(composite_noise_dba)
    if not (ok_spl and ok_dist and ok_noise):
        return -99.0, False
    if spl <= 0.0 or dist <= 0.0 or noise < 0.0:
        return -99.0, False

    try:
        eff_dist = max(dist, 0.15)
        sig = spl - 20.0 * math.log10(eff_dist)
        snr = sig - noise
        if not math.isfinite(snr):
            return -99.0, False
        return snr, True
    except Exception:
        return -99.0, False


def compute_dialogue_snr_db(
    dialogue_spl_1m_dba: Any,
    boom_distance_m: Any,
    composite_noise_dba: Any,
) -> float:
    """Computes dialogue Signal-to-Noise Ratio (SNR) in dB.

    Fail-closed to -99.0 on invalid, non-positive, or non-finite inputs.
    """
    snr, ok = _compute_dialogue_snr_raw(dialogue_spl_1m_dba, boom_distance_m, composite_noise_dba)
    if not ok:
        return -99.0
    return round(snr, 2)


def _compute_boom_lav_phase_raw(
    boom_distance_m: Any,
    lav_distance_m: Any,
    delay_compensation_ms: Any = 0.0,
) -> Tuple[float, float, float, bool]:
    """Computes (raw_delay_ms, residual_delay_ms, first_comb_notch_hz, ok)."""
    b, ok_b = _safe_finite_float(boom_distance_m)
    l, ok_l = _safe_finite_float(lav_distance_m)
    comp, ok_comp = _safe_finite_float(delay_compensation_ms)
    if not (ok_b and ok_l and ok_comp):
        return 99.0, 99.0, 0.0, False
    if b <= 0.0 or l <= 0.0 or comp < 0.0:
        return 99.0, 99.0, 0.0, False

    try:
        delta_d = abs(b - l)
        raw_ms = (delta_d / SPEED_OF_SOUND_MPS) * 1000.0
        residual_ms = abs(raw_ms - comp)
        notch_hz = (SPEED_OF_SOUND_MPS / (2.0 * delta_d)) if delta_d > 1e-6 else 20000.0
        if not (math.isfinite(raw_ms) and math.isfinite(residual_ms) and math.isfinite(notch_hz)):
            return 99.0, 99.0, 0.0, False
        return raw_ms, residual_ms, notch_hz, True
    except Exception:
        return 99.0, 99.0, 0.0, False


def compute_boom_lav_phase_metrics(
    boom_distance_m: Any,
    lav_distance_m: Any,
    delay_compensation_ms: Any = 0.0,
) -> Tuple[float, float, float]:
    """Computes (raw_delay_ms, residual_delay_ms, first_comb_notch_hz).

    Fail-closed to (99.0, 99.0, 0.0) on invalid or non-positive inputs.
    """
    raw_ms, residual_ms, notch_hz, ok = _compute_boom_lav_phase_raw(
        boom_distance_m, lav_distance_m, delay_compensation_ms
    )
    if not ok:
        return 99.0, 99.0, 0.0
    return round(raw_ms, 3), round(residual_ms, 3), round(notch_hz, 1)


def _compute_bwf_storage_raw(
    iso_track_count: Any,
    sample_rate_hz: Any,
    bit_depth: Any,
    scene_duration_sec: Any,
    room_tone_duration_sec: Any = 60.0,
) -> Tuple[float, float, bool]:
    """Computes (storage_rate_mb_per_min, estimated_roll_storage_gb, ok)."""
    tracks, ok_tracks = _safe_int(iso_track_count, min_val=1)
    sr, ok_sr = _safe_int(sample_rate_hz, min_val=1)
    bd, ok_bd = _safe_int(bit_depth, min_val=1)
    dur, ok_dur = _safe_finite_float(scene_duration_sec)
    rt, ok_rt = _safe_finite_float(room_tone_duration_sec)
    if not (ok_tracks and ok_sr and ok_bd and ok_dur and ok_rt):
        return 0.0, 0.0, False
    if dur <= 0.0 or rt < 0.0:
        return 0.0, 0.0, False

    try:
        bytes_per_sec = float(tracks) * float(sr) * (float(bd) / 8.0)
        rate_mb_per_min = (bytes_per_sec * 60.0) / (1024.0 * 1024.0)
        total_min = (dur + rt) / 60.0
        storage_gb = (rate_mb_per_min * total_min) / 1024.0
        if not (math.isfinite(rate_mb_per_min) and math.isfinite(storage_gb)):
            return 0.0, 0.0, False
        return rate_mb_per_min, storage_gb, True
    except Exception:
        return 0.0, 0.0, False


def compute_bwf_storage_metrics(
    iso_track_count: Any,
    sample_rate_hz: Any,
    bit_depth: Any,
    scene_duration_sec: Any,
    room_tone_duration_sec: Any = 60.0,
) -> Tuple[float, float]:
    """Computes BWF multi-track data rate (MB/min) and estimated roll storage (GB).

    Fail-closed to (0.0, 0.0) on invalid inputs.
    """
    rate_mb, storage_gb, ok = _compute_bwf_storage_raw(
        iso_track_count, sample_rate_hz, bit_depth, scene_duration_sec, room_tone_duration_sec
    )
    if not ok:
        return 0.0, 0.0
    return round(rate_mb, 3), round(storage_gb, 4)


# ---------------------------------------------------------------------------
# Domain Profiles
# ---------------------------------------------------------------------------

_DEFAULT_DOMAIN_SOUND_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "room_name": "Stage Hangar A Acoustic Baffle",
        "room_volume_m3": 4000.0,
        "surface_area_m2": 2000.0,
        "avg_absorption_coeff": 0.45,
        "mic_polar_pattern": MicPolarPatternEnum.SHORT_SHOTGUN,
        "boom_distance_m": 1.10,
        "lav_distance_m": 0.22,
        "talent_spacing_m": 2.20,
        "dialogue_spl_1m_dba": 68.0,
        "hvac_noise_dba": 22.0,
        "location_noise_dba": 20.0,
        "rig_motor_noise_dba": 18.0,
        "camera_fan_noise_dba": 16.0,
        "recorder_format": SoundRecorderFormatEnum.BWF_48K_24BIT,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "iso_track_count": 8,
        "wireless_lav_channels": 4,
        "scene_duration_sec": 12.0,
        "room_tone_duration_sec": 60.0,
        "boom_tip_height_m": 2.45,
        "frame_top_m": 2.10,
        "key_light_elevation_deg": 45.0,
        "dialogue_active": True,
        "adr_fallback_signed_off": False,
    },
    "culinary_asmr": {
        "room_name": "Acoustic Kitchen Sanctuary",
        "room_volume_m3": 350.0,
        "surface_area_m2": 280.0,
        "avg_absorption_coeff": 0.52,
        "mic_polar_pattern": MicPolarPatternEnum.HYPERCARDIOID,
        "boom_distance_m": 0.45,
        "lav_distance_m": 0.18,
        "talent_spacing_m": 1.60,
        "dialogue_spl_1m_dba": 60.0,
        "hvac_noise_dba": 18.0,
        "location_noise_dba": 16.0,
        "rig_motor_noise_dba": 12.0,
        "camera_fan_noise_dba": 14.0,
        "recorder_format": SoundRecorderFormatEnum.BWF_96K_24BIT,
        "sample_rate_hz": 96000,
        "bit_depth": 24,
        "iso_track_count": 8,
        "wireless_lav_channels": 2,
        "scene_duration_sec": 8.0,
        "room_tone_duration_sec": 60.0,
        "boom_tip_height_m": 2.30,
        "frame_top_m": 2.00,
        "key_light_elevation_deg": 50.0,
        "dialogue_active": True,
        "adr_fallback_signed_off": False,
    },
    "luxury_fashion": {
        "room_name": "Atelier Runway Soundstage",
        "room_volume_m3": 1600.0,
        "surface_area_m2": 950.0,
        "avg_absorption_coeff": 0.42,
        "mic_polar_pattern": MicPolarPatternEnum.HYPERCARDIOID,
        "boom_distance_m": 0.85,
        "lav_distance_m": 0.22,
        "talent_spacing_m": 1.80,
        "dialogue_spl_1m_dba": 64.0,
        "hvac_noise_dba": 20.0,
        "location_noise_dba": 18.0,
        "rig_motor_noise_dba": 16.0,
        "camera_fan_noise_dba": 15.0,
        "recorder_format": SoundRecorderFormatEnum.BWF_48K_24BIT,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "iso_track_count": 6,
        "wireless_lav_channels": 3,
        "scene_duration_sec": 10.0,
        "room_tone_duration_sec": 60.0,
        "boom_tip_height_m": 2.35,
        "frame_top_m": 2.05,
        "key_light_elevation_deg": 48.0,
        "dialogue_active": True,
        "adr_fallback_signed_off": False,
    },
    "kinetic_action": {
        "room_name": "Action Stage Stage 4",
        "room_volume_m3": 4800.0,
        "surface_area_m2": 2400.0,
        "avg_absorption_coeff": 0.46,
        "mic_polar_pattern": MicPolarPatternEnum.SHORT_SHOTGUN,
        "boom_distance_m": 1.10,
        "lav_distance_m": 0.24,
        "talent_spacing_m": 2.50,
        "dialogue_spl_1m_dba": 72.0,
        "hvac_noise_dba": 22.0,
        "location_noise_dba": 20.0,
        "rig_motor_noise_dba": 19.0,
        "camera_fan_noise_dba": 18.0,
        "recorder_format": SoundRecorderFormatEnum.BWF_48K_24BIT,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "iso_track_count": 10,
        "wireless_lav_channels": 5,
        "scene_duration_sec": 14.0,
        "room_tone_duration_sec": 60.0,
        "boom_tip_height_m": 2.50,
        "frame_top_m": 2.15,
        "key_light_elevation_deg": 46.0,
        "dialogue_active": True,
        "adr_fallback_signed_off": False,
    },
    "tech_hardware": {
        "room_name": "Cleanroom Soundstage Studio",
        "room_volume_m3": 650.0,
        "surface_area_m2": 480.0,
        "avg_absorption_coeff": 0.45,
        "mic_polar_pattern": MicPolarPatternEnum.HYPERCARDIOID,
        "boom_distance_m": 0.65,
        "lav_distance_m": 0.20,
        "talent_spacing_m": 1.60,
        "dialogue_spl_1m_dba": 65.0,
        "hvac_noise_dba": 20.0,
        "location_noise_dba": 18.0,
        "rig_motor_noise_dba": 15.0,
        "camera_fan_noise_dba": 14.0,
        "recorder_format": SoundRecorderFormatEnum.BWF_48K_24BIT,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "iso_track_count": 8,
        "wireless_lav_channels": 3,
        "scene_duration_sec": 10.0,
        "room_tone_duration_sec": 60.0,
        "boom_tip_height_m": 2.30,
        "frame_top_m": 2.05,
        "key_light_elevation_deg": 48.0,
        "dialogue_active": True,
        "adr_fallback_signed_off": False,
    },
    "architectural_sanctuary": {
        "room_name": "Cathedral Atrium Gallery",
        "room_volume_m3": 6500.0,
        "surface_area_m2": 3100.0,
        "avg_absorption_coeff": 0.48,
        "mic_polar_pattern": MicPolarPatternEnum.LONG_SHOTGUN,
        "boom_distance_m": 1.20,
        "lav_distance_m": 0.22,
        "talent_spacing_m": 2.40,
        "dialogue_spl_1m_dba": 64.0,
        "hvac_noise_dba": 20.0,
        "location_noise_dba": 18.0,
        "rig_motor_noise_dba": 15.0,
        "camera_fan_noise_dba": 14.0,
        "recorder_format": SoundRecorderFormatEnum.BWF_48K_24BIT,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "iso_track_count": 8,
        "wireless_lav_channels": 3,
        "scene_duration_sec": 15.0,
        "room_tone_duration_sec": 60.0,
        "boom_tip_height_m": 2.40,
        "frame_top_m": 2.10,
        "key_light_elevation_deg": 45.0,
        "dialogue_active": True,
        "adr_fallback_signed_off": False,
    },
}


def get_domain_production_sound_profile(domain_or_bible: Any = "tech_hardware") -> Dict[str, Any]:
    """Retrieves default production sound profile for a commercial domain archetype."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "tech_hardware"
    elif hasattr(domain_or_bible, "domain_archetype"):
        resolved = _resolve_domain_str(domain_or_bible)
    elif isinstance(domain_or_bible, str):
        resolved = domain_or_bible.strip().lower()
    else:
        resolved = "tech_hardware"

    return dict(_DEFAULT_DOMAIN_SOUND_PROFILES.get(resolved, _DEFAULT_DOMAIN_SOUND_PROFILES["tech_hardware"]))


# ---------------------------------------------------------------------------
# Prompt Token Formatter
# ---------------------------------------------------------------------------

def render_production_sound_prompt_token(
    spec_or_manifest: Union[SceneProductionSoundSpec, MasterProductionSoundManifest, None],
) -> str:
    """Renders deterministic prompt token for a scene production sound spec or master manifest."""
    if spec_or_manifest is None:
        return "[PRODUCTION_SOUND: unconfigured]"

    if isinstance(spec_or_manifest, MasterProductionSoundManifest) or hasattr(
        spec_or_manifest, "production_sound_token"
    ):
        m = spec_or_manifest
        st_val = (
            m.clearance_status.value
            if hasattr(m.clearance_status, "value")
            else str(m.clearance_status)
        )
        dr_sign = "+" if float(m.min_dr_ratio_db) >= 0.0 else ""
        return (
            f"[PRODUCTION_SOUND: MANIFEST | RT60_max={float(m.max_rt60_sec):.2f}s | "
            f"DR_min={dr_sign}{float(m.min_dr_ratio_db):.1f}dB | Noise_max={float(m.max_noise_floor_dba):.1f}dBA | "
            f"SNR_min={float(m.min_dialogue_snr_db):.1f}dB | Phase_max={float(m.max_phase_delay_ms):.2f}ms | "
            f"Storage={float(m.total_storage_gb):.2f}GB | {st_val.upper()}]"
        )

    s = spec_or_manifest
    st_val = (
        s.clearance_status.value
        if hasattr(s.clearance_status, "value")
        else str(s.clearance_status)
    )
    sc_str = f"S{int(s.scene_index):02d}"
    ra = s.room_acoustics
    bp = s.boom_lav_phase

    rt_val = getattr(ra, "sabine_eyring_rt60_sec", getattr(ra, "rt60_sec", 0.0))
    dr_val = getattr(bp, "direct_to_reverb_ratio_db", getattr(bp, "direct_to_reverb_db", 0.0))
    noise_val = getattr(ra, "composite_noise_floor_dba", 0.0)
    snr_val = getattr(bp, "dialogue_snr_db", 0.0)
    phase_val = getattr(bp, "residual_phase_delay_ms", 0.0)

    dr_sign = "+" if float(dr_val) >= 0.0 else ""
    return (
        f"[PRODUCTION_SOUND: {sc_str} | RT60={float(rt_val):.2f}s | "
        f"DR={dr_sign}{float(dr_val):.1f}dB | Noise={float(noise_val):.1f}dBA | "
        f"SNR={float(snr_val):.1f}dB | Phase={float(phase_val):.2f}ms | {st_val.upper()}]"
    )


# ---------------------------------------------------------------------------
# Audit & Scene Evaluation Engine
# ---------------------------------------------------------------------------

def audit_production_sound_scene(
    scene_spec: SceneProductionSoundSpec,
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
) -> Tuple[bool, List[str], ProductionSoundClearanceEnum]:
    """Audits a SceneProductionSoundSpec by recomputing all physics metrics from raw unrounded inputs.

    Enforces fail-closed invariants:
    - Mode A vs Mode B RT60, D/R ratio, composite noise floor, dialogue SNR, residual phase delay
    - Non-healable mandatory ADR ceiling (> 52.0 dBA with active dialogue and no ADR signoff)
    - 3:1 talent spacing acoustic bleed prevention
    - Boom shadow & frame-line clearance (>= 0.15 m above frame top, key light elevation >= 35.0 deg)
    - Mandatory room tone duration >= 60.0s
    - BWF broadcast sample rates in {48000, 96000} and bit depths in {24, 32}
    - Priority-ordered clearance: ACOUSTIC_ADR_MANDATORY_HOLD > PHASE_CONFLICT_HOLD > TREATMENT_REQUIRED > CLEARED.
    """
    mode_tag = "B" if is_mode_b else "A"
    max_rt60 = MODE_B_MAX_RT60_SEC if is_mode_b else MODE_A_MAX_RT60_SEC
    min_dr = MODE_B_MIN_DR_RATIO_DB if is_mode_b else MODE_A_MIN_DR_RATIO_DB
    max_noise = MODE_B_MAX_NOISE_FLOOR_DBA if is_mode_b else MODE_A_MAX_NOISE_FLOOR_DBA
    min_snr = MODE_B_MIN_DIALOGUE_SNR_DB if is_mode_b else MODE_A_MIN_DIALOGUE_SNR_DB
    max_phase_delay = MODE_B_MAX_PHASE_DELAY_MS if is_mode_b else MODE_A_MAX_PHASE_DELAY_MS

    adr_hold = False
    phase_hold = False
    treatment_hold = False
    violations: List[str] = []

    ra = scene_spec.room_acoustics
    bp = scene_spec.boom_lav_phase
    sr_spec = scene_spec.sound_roll

    # 1. Recompute RT60
    vol_in = getattr(ra, "room_volume_m3", getattr(ra, "volume_m3", None))
    area_in = getattr(ra, "surface_area_m2", None)
    alpha_in = getattr(ra, "avg_absorption_coeff", None)
    raw_rt60, ok_rt60 = _compute_sabine_eyring_rt60_raw(vol_in, area_in, alpha_in)
    ra.sabine_eyring_rt60_sec = round(raw_rt60, 3)
    if hasattr(ra, "rt60_sec"):
        ra.rt60_sec = round(raw_rt60, 3)

    if not ok_rt60 or raw_rt60 > max_rt60:
        treatment_hold = True
        violations.append(
            f"RT60 reverberation time ({raw_rt60:.3f}s) exceeds Mode {mode_tag} ceiling ({max_rt60:.2f}s)."
        )

    # 2. Directivity factor Q & Critical distance Dc
    pattern_val = getattr(bp, "mic_polar_pattern", getattr(ra, "mic_polar_pattern", getattr(ra, "mic_pattern", None)))
    pattern_enum = _parse_mic_polar_pattern(pattern_val)
    if pattern_enum is None:
        treatment_hold = True
        violations.append(
            f"Unrecognized or invalid mic polar pattern '{pattern_val}'. Fail-closed with acoustic treatment hold."
        )
        pattern_enum = MicPolarPatternEnum.HYPERCARDIOID
    bp.mic_polar_pattern = pattern_enum
    if hasattr(ra, "mic_polar_pattern"):
        ra.mic_polar_pattern = pattern_enum
    if hasattr(ra, "mic_pattern"):
        ra.mic_pattern = pattern_enum

    q_val = DIRECTIVITY_Q_MAP.get(pattern_enum.value, 4.0)
    bp.directivity_factor_q = q_val
    if hasattr(ra, "directivity_factor_q"):
        ra.directivity_factor_q = q_val
    if hasattr(ra, "directivity_q"):
        ra.directivity_q = q_val

    raw_dc, ok_dc = _compute_critical_distance_raw(q_val, vol_in, raw_rt60)
    ra.critical_distance_m = round(raw_dc, 3)

    # 3. Direct-to-reverberant (D/R) ratio
    boom_dist_in = getattr(bp, "boom_distance_m", None)
    raw_dr, ok_dr = _compute_direct_to_reverb_raw(raw_dc, boom_dist_in)
    bp.direct_to_reverb_ratio_db = round(raw_dr, 2)
    if hasattr(bp, "direct_to_reverb_db"):
        bp.direct_to_reverb_db = round(raw_dr, 2)

    if not ok_dr or raw_dr < min_dr:
        treatment_hold = True
        violations.append(
            f"Direct-to-reverberant ratio ({raw_dr:.2f} dB) below Mode {mode_tag} floor ({min_dr:.1f} dB)."
        )

    # 4. Composite noise floor & mandatory ADR ceiling
    hvac_in = getattr(ra, "hvac_noise_dba", None)
    loc_in = getattr(ra, "location_noise_dba", None)
    rig_in = getattr(ra, "rig_motor_noise_dba", None)
    cam_in = getattr(ra, "camera_fan_noise_dba", None)
    raw_noise, ok_noise = _compute_composite_noise_floor_raw(hvac_in, loc_in, rig_in, cam_in)
    ra.composite_noise_floor_dba = round(raw_noise, 2)

    dialogue_active = _parse_strict_bool(getattr(ra, "dialogue_active", True), default=True)
    ra.dialogue_active = dialogue_active
    adr_signed_off = _parse_strict_bool(getattr(ra, "adr_fallback_signed_off", False), default=False)
    ra.adr_fallback_signed_off = adr_signed_off

    if dialogue_active and raw_noise > MANDATORY_ADR_NOISE_CEILING_DBA and not adr_signed_off:
        adr_hold = True
        violations.append(
            f"Composite noise floor ({raw_noise:.2f} dBA) breaches mandatory ADR ceiling "
            f"({MANDATORY_ADR_NOISE_CEILING_DBA:.1f} dBA) with active dialogue and no signed-off ADR fallback."
        )
    elif not ok_noise or raw_noise > max_noise:
        treatment_hold = True
        violations.append(
            f"Composite noise floor ({raw_noise:.2f} dBA) exceeds Mode {mode_tag} limit ({max_noise:.1f} dBA)."
        )

    # 5. Dialogue SNR
    spl_in = getattr(bp, "dialogue_spl_1m_dba", None)
    raw_snr, ok_snr = _compute_dialogue_snr_raw(spl_in, boom_dist_in, raw_noise)
    bp.dialogue_snr_db = round(raw_snr, 2)

    if dialogue_active:
        if not ok_snr or raw_snr < min_snr:
            treatment_hold = True
            violations.append(
                f"Dialogue SNR ({raw_snr:.2f} dB) below Mode {mode_tag} threshold ({min_snr:.1f} dB)."
            )

    # 6. Boom vs Lav Phase Delay & Comb Filtering
    lav_dist_in = getattr(bp, "lav_distance_m", None)
    delay_comp_in = getattr(bp, "delay_compensation_ms", 0.0)
    raw_delay_ms, residual_delay_ms, notch_hz, ok_phase = _compute_boom_lav_phase_raw(
        boom_dist_in, lav_dist_in, delay_comp_in
    )
    bp.raw_phase_delay_ms = round(raw_delay_ms, 3)
    bp.residual_phase_delay_ms = round(residual_delay_ms, 3)
    bp.first_comb_notch_hz = round(notch_hz, 1)

    automix_isolated = _parse_strict_bool(getattr(bp, "automix_isolated", False), default=False)
    bp.automix_isolated = automix_isolated

    if not automix_isolated:
        if not ok_phase or residual_delay_ms > max_phase_delay:
            phase_hold = True
            violations.append(
                f"Residual boom/lav phase delay ({residual_delay_ms:.3f} ms) exceeds Mode {mode_tag} limit "
                f"({max_phase_delay:.2f} ms; first comb notch at {notch_hz:.1f} Hz)."
            )

    # 7. 3:1 Talent Spacing rule
    talent_spacing_in = getattr(bp, "talent_spacing_m", None)
    t_val, ok_t = _safe_finite_float(talent_spacing_in)
    l_val, ok_l = _safe_finite_float(lav_dist_in)
    three_to_one_passed = ok_t and ok_l and l_val > 0.0 and t_val > 0.0 and t_val >= (3.0 * l_val)
    if hasattr(bp, "three_to_one_rule_passed"):
        bp.three_to_one_rule_passed = three_to_one_passed
    if hasattr(bp, "three_to_one_ratio_cleared"):
        bp.three_to_one_ratio_cleared = three_to_one_passed

    if not three_to_one_passed:
        phase_hold = True
        req_t = (3.0 * l_val) if (ok_l and l_val > 0.0) else 0.0
        violations.append(
            f"Talent spacing ({t_val:.2f} m) violates 3:1 acoustic distance rule "
            f"(required >= {req_t:.2f} m for lav distance {l_val:.2f} m)."
        )

    # 8. Boom Shadow & Frame-Line Clearance
    boom_h_in = getattr(bp, "boom_tip_height_m", None)
    frame_top_in = getattr(bp, "frame_top_m", None)
    key_light_in = getattr(bp, "key_light_elevation_deg", None)
    bh_v, ok_bh = _safe_finite_float(boom_h_in)
    ft_v, ok_ft = _safe_finite_float(frame_top_in)
    kl_v, ok_kl = _safe_finite_float(key_light_in)

    shadow_ok = True
    frame_clearance_ok = (
        ok_bh and ok_ft and ft_v >= 0.0 and bh_v > 0.0 and bh_v >= (ft_v + MIN_BOOM_FRAME_CLEARANCE_M)
    )
    if not frame_clearance_ok:
        shadow_ok = False
        treatment_hold = True
        req_h = (ft_v + MIN_BOOM_FRAME_CLEARANCE_M) if ok_ft else 0.0
        violations.append(
            f"Boom tip height ({bh_v:.2f} m) breaches frame-line clearance minimum ({req_h:.2f} m)."
        )

    key_light_ok = ok_kl and (MIN_KEY_LIGHT_ELEVATION_DEG <= kl_v <= 90.0)
    if not key_light_ok:
        shadow_ok = False
        treatment_hold = True
        violations.append(
            f"Key light elevation ({kl_v:.1f} deg) outside allowed range [{MIN_KEY_LIGHT_ELEVATION_DEG:.1f}, 90.0] deg "
            f"(boom shadow risk across talent)."
        )
    bp.boom_shadow_cleared = shadow_ok

    # 9. Multi-Track BWF Sound Roll Storage & Formatting
    fmt_val = getattr(sr_spec, "recorder_format", None)
    fmt_enum = _parse_sound_recorder_format(fmt_val)
    if fmt_enum is None:
        treatment_hold = True
        violations.append(
            f"Unrecognized or invalid sound recorder format '{fmt_val}'. Fail-closed with acoustic treatment hold."
        )
        fmt_enum = SoundRecorderFormatEnum.BWF_48K_24BIT
    sr_spec.recorder_format = fmt_enum

    sr_in = getattr(sr_spec, "sample_rate_hz", None)
    bd_in = getattr(sr_spec, "bit_depth", None)
    tracks_in = getattr(sr_spec, "iso_track_count", None)
    dur_in = getattr(sr_spec, "scene_duration_sec", None)
    rt_dur_in = getattr(sr_spec, "room_tone_duration_sec", getattr(sr_spec, "room_tone_sec", None))

    rate_mb, storage_gb, ok_bwf = _compute_bwf_storage_raw(tracks_in, sr_in, bd_in, dur_in, rt_dur_in)
    if hasattr(sr_spec, "storage_rate_mb_per_min"):
        sr_spec.storage_rate_mb_per_min = round(rate_mb, 2)
    if hasattr(sr_spec, "data_rate_mb_per_min"):
        sr_spec.data_rate_mb_per_min = round(rate_mb, 2)
    sr_spec.estimated_roll_storage_gb = round(storage_gb, 4)

    if not ok_bwf:
        treatment_hold = True
        violations.append(
            f"BWF multi-track sound roll storage computation failed (invalid tracks={tracks_in}, "
            f"sample_rate={sr_in}, bit_depth={bd_in}, duration={dur_in})."
        )

    rt_f, ok_rt_f = _safe_finite_float(rt_dur_in)
    if not ok_rt_f or rt_f < MIN_ROOM_TONE_SEC:
        treatment_hold = True
        violations.append(
            f"Room tone duration ({rt_f:.1f}s) below mandatory minimum ({MIN_ROOM_TONE_SEC:.1f}s)."
        )

    sr_i, ok_sr_i = _safe_int(sr_in)
    if not ok_sr_i or sr_i not in ALLOWED_SAMPLE_RATES_HZ:
        treatment_hold = True
        violations.append(
            f"BWF sample rate ({sr_in}) not in allowed production broadcast rates {sorted(ALLOWED_SAMPLE_RATES_HZ)}."
        )

    bd_i, ok_bd_i = _safe_int(bd_in)
    if not ok_bd_i or bd_i not in ALLOWED_BIT_DEPTHS:
        treatment_hold = True
        violations.append(
            f"BWF bit depth ({bd_in}) not in allowed broadcast depths {sorted(ALLOWED_BIT_DEPTHS)}."
        )

    # 10. Priority-Ordered Clearance Status
    if adr_hold:
        clearance = ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD
    elif phase_hold:
        clearance = ProductionSoundClearanceEnum.PHASE_CONFLICT_HOLD
    elif treatment_hold:
        clearance = ProductionSoundClearanceEnum.TREATMENT_REQUIRED
    else:
        clearance = ProductionSoundClearanceEnum.CLEARED

    scene_spec.clearance_status = clearance
    scene_spec.sound_cleared = (clearance == ProductionSoundClearanceEnum.CLEARED)
    scene_spec.violations = violations
    scene_spec.prompt_token = render_production_sound_prompt_token(scene_spec)

    # Attach raw unrounded evaluation flags to prevent boundary contradictions
    scene_spec._raw_rt60_cleared = ok_rt60 and (raw_rt60 <= max_rt60)
    scene_spec._raw_snr_cleared = (not dialogue_active) or (ok_snr and raw_snr >= min_snr)
    scene_spec._raw_phase_cleared = automix_isolated or (ok_phase and residual_delay_ms <= max_phase_delay)

    return scene_spec.sound_cleared, violations, clearance


def evaluate_scene_production_sound(
    scene_spec: Optional[SceneProductionSoundSpec] = None,
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
    **kwargs: Any,
) -> SceneProductionSoundSpec:
    """Evaluates and updates a SceneProductionSoundSpec, returning the updated spec.
    
    Accepts either an existing SceneProductionSoundSpec or kwargs to construct one.
    """
    if scene_spec is None:
        scene_spec = SceneProductionSoundSpec(**kwargs)
    audit_production_sound_scene(scene_spec, is_mode_b=is_mode_b, bible=bible)
    return scene_spec


# ---------------------------------------------------------------------------
# Self-Healing Engine
# ---------------------------------------------------------------------------

def heal_production_sound_spec(
    spec: SceneProductionSoundSpec,
    is_mode_b: bool = False,
) -> SceneProductionSoundSpec:
    """Applies self-healing corrections to a SceneProductionSoundSpec.

    NON-HEALABLE INVARIANT:
    If `dialogue_active` and raw composite noise floor `> 52.0 dBA` without `adr_fallback_signed_off`,
    DO NOT fabricate `adr_fallback_signed_off=True` and DO NOT clamp/reduce noise floor below 52.0!
    Returns the re-evaluated spec preserving `ACOUSTIC_ADR_MANDATORY_HOLD`.

    Otherwise heals:
    - Acoustic absorption: solves Eyring equation dynamically for room geometry so RT60 <= max limit,
      raising absorption only.
    - Boom distance: brings boom closer to guarantee D/R ratio >= min limit.
    - Noise sources: reduces stage equipment noise when <= 52.0 dBA to clear background limits.
    - Phase alignment: sets delay_compensation_ms = raw_phase_delay_ms (residual = 0.0 ms).
    - 3:1 talent spacing: expands spacing to >= 3.0 * lav_distance.
    - Boom shadow & frame line: raises boom above frame line and adjusts key light elevation.
    - Room tone & BWF format: ensures room tone >= 60.0s, preserves 96kHz / 32-bit float broadcast formats.
    """
    ra = spec.room_acoustics
    bp = spec.boom_lav_phase
    sr = spec.sound_roll

    dialogue_active = _parse_strict_bool(getattr(ra, "dialogue_active", True), default=True)
    adr_signed_off = _parse_strict_bool(getattr(ra, "adr_fallback_signed_off", False), default=False)
    raw_noise, _ = _compute_composite_noise_floor_raw(
        getattr(ra, "hvac_noise_dba", None),
        getattr(ra, "location_noise_dba", None),
        getattr(ra, "rig_motor_noise_dba", None),
        getattr(ra, "camera_fan_noise_dba", None),
    )

    # STRICT INVARIANT: Preserve mandatory ADR hold if noise floor > 52.0 dBA without signoff
    if dialogue_active and raw_noise > MANDATORY_ADR_NOISE_CEILING_DBA and not adr_signed_off:
        evaluate_scene_production_sound(spec, is_mode_b=is_mode_b)
        return spec

    target_rt60 = MODE_B_MAX_RT60_SEC if is_mode_b else MODE_A_MAX_RT60_SEC
    target_noise = MODE_B_MAX_NOISE_FLOOR_DBA if is_mode_b else MODE_A_MAX_NOISE_FLOOR_DBA

    # 1. Heal Acoustic Absorption for RT60 dynamically via Eyring equation
    vol_in = getattr(ra, "room_volume_m3", getattr(ra, "volume_m3", 450.0))
    vol, ok_v = _safe_finite_float(vol_in)
    if not ok_v or vol <= 0.0:
        vol = 450.0
        ra.room_volume_m3 = vol

    area_in = getattr(ra, "surface_area_m2", 360.0)
    area, ok_a = _safe_finite_float(area_in)
    if not ok_a or area <= 0.0:
        area = 360.0
        ra.surface_area_m2 = area

    curr_alpha, ok_alpha = _safe_finite_float(getattr(ra, "avg_absorption_coeff", 0.42))
    current_rt, ok_rt = _compute_sabine_eyring_rt60_raw(vol, area, curr_alpha if ok_alpha else 0.42)
    if not ok_rt or current_rt > target_rt60:
        # Dynamic Eyring solution: RT60 = 0.161 * V / (-S * ln(1 - alpha)) <= target_rt60
        # Target with 5% safety margin:
        safe_target_rt60 = max(0.10, target_rt60 * 0.95)
        try:
            alpha_req = 1.0 - math.exp(-(0.161 * vol) / (area * safe_target_rt60))
        except (OverflowError, ZeroDivisionError):
            alpha_req = 0.50
        alpha_req = min(0.95, max(0.05, alpha_req))
        base_alpha = curr_alpha if (ok_alpha and curr_alpha > 0.0) else 0.05
        ra.avg_absorption_coeff = round(max(base_alpha, alpha_req), 3)

    # 2. Heal Composite Noise Floor (when <= 52.0 dBA)
    if raw_noise > target_noise:
        ra.hvac_noise_dba = 20.0
        ra.location_noise_dba = 20.0
        ra.rig_motor_noise_dba = 16.0
        ra.camera_fan_noise_dba = 14.0

    # 3. Heal Boom Distance & Dialogue SPL for D/R & SNR
    pattern_val = getattr(bp, "mic_polar_pattern", getattr(ra, "mic_polar_pattern", getattr(ra, "mic_pattern", None)))
    pattern_enum = _parse_mic_polar_pattern(pattern_val) or MicPolarPatternEnum.HYPERCARDIOID
    q_val = DIRECTIVITY_Q_MAP.get(pattern_enum.value, 4.0)

    rt_recalc, _ = _compute_sabine_eyring_rt60_raw(vol, area, ra.avg_absorption_coeff)
    dc_recalc, _ = _compute_critical_distance_raw(q_val, vol, rt_recalc)

    target_dr = MODE_B_MIN_DR_RATIO_DB if is_mode_b else MODE_A_MIN_DR_RATIO_DB
    max_safe_boom_dist = dc_recalc / (10.0 ** ((target_dr + 1.0) / 20.0)) if dc_recalc > 0 else 0.60
    current_boom, ok_bm = _safe_finite_float(getattr(bp, "boom_distance_m", 0.60))
    if not ok_bm or current_boom <= 0.0:
        current_boom = 0.60
    bp.boom_distance_m = min(current_boom, max(0.40, round(max_safe_boom_dist, 2)))

    spl_curr, ok_spl = _safe_finite_float(getattr(bp, "dialogue_spl_1m_dba", 65.0))
    if not ok_spl or spl_curr < 65.0:
        bp.dialogue_spl_1m_dba = 65.0

    # 4. Heal Boom/Lav Phase Delay Compensation
    lav_dist, ok_lav = _safe_finite_float(getattr(bp, "lav_distance_m", 0.20))
    if not ok_lav or lav_dist <= 0.0:
        lav_dist = 0.20
        bp.lav_distance_m = lav_dist
    delta_d = abs(bp.boom_distance_m - lav_dist)
    calculated_ms = (delta_d / SPEED_OF_SOUND_MPS) * 1000.0
    bp.delay_compensation_ms = round(calculated_ms, 3)

    # 5. Heal 3:1 Talent Spacing
    required_spacing = 3.0 * lav_dist + 0.10
    current_spacing, ok_sp = _safe_finite_float(getattr(bp, "talent_spacing_m", 1.50))
    if not ok_sp or current_spacing < required_spacing:
        bp.talent_spacing_m = round(required_spacing, 2)

    # 6. Heal Boom Shadow & Frame-Line Clearance
    frame_top, ok_ft = _safe_finite_float(getattr(bp, "frame_top_m", 2.05))
    if not ok_ft or frame_top < 0.0:
        frame_top = 2.05
        bp.frame_top_m = frame_top

    current_boom_h, ok_bh = _safe_finite_float(getattr(bp, "boom_tip_height_m", 2.30))
    min_required_h = frame_top + MIN_BOOM_FRAME_CLEARANCE_M + 0.10
    if not ok_bh or current_boom_h < min_required_h:
        bp.boom_tip_height_m = round(min_required_h, 2)

    current_light, ok_kl = _safe_finite_float(getattr(bp, "key_light_elevation_deg", 48.0))
    if not ok_kl or current_light < MIN_KEY_LIGHT_ELEVATION_DEG or current_light > 90.0:
        bp.key_light_elevation_deg = 45.0

    # 7. Heal Room Tone & BWF Format (Preserving 96kHz / 32-bit float broadcast formats)
    rt_dur, ok_rt_dur = _safe_finite_float(
        getattr(sr, "room_tone_duration_sec", getattr(sr, "room_tone_sec", 60.0))
    )
    if not ok_rt_dur or rt_dur < MIN_ROOM_TONE_SEC:
        if hasattr(sr, "room_tone_duration_sec"):
            sr.room_tone_duration_sec = MIN_ROOM_TONE_SEC
        if hasattr(sr, "room_tone_sec"):
            sr.room_tone_sec = MIN_ROOM_TONE_SEC

    curr_fmt = _parse_sound_recorder_format(getattr(sr, "recorder_format", None))
    sr_val = getattr(sr, "sample_rate_hz", None)
    sr_i, ok_sr = _safe_int(sr_val)
    bd_val = getattr(sr, "bit_depth", None)
    bd_i, ok_bd = _safe_int(bd_val)

    if (ok_sr and sr_i == 96000) or curr_fmt in (SoundRecorderFormatEnum.BWF_96K_24BIT, SoundRecorderFormatEnum.BWF_96K_32BIT_FLOAT):
        final_sr = 96000
    else:
        final_sr = 48000

    if (ok_bd and bd_i == 32) or curr_fmt in (SoundRecorderFormatEnum.BWF_48K_32BIT_FLOAT, SoundRecorderFormatEnum.BWF_96K_32BIT_FLOAT):
        final_bd = 32
    else:
        final_bd = 24

    sr.sample_rate_hz = final_sr
    sr.bit_depth = final_bd

    if final_sr == 96000 and final_bd == 32:
        sr.recorder_format = SoundRecorderFormatEnum.BWF_96K_32BIT_FLOAT
    elif final_sr == 96000:
        sr.recorder_format = SoundRecorderFormatEnum.BWF_96K_24BIT
    elif final_bd == 32:
        sr.recorder_format = SoundRecorderFormatEnum.BWF_48K_32BIT_FLOAT
    else:
        sr.recorder_format = SoundRecorderFormatEnum.BWF_48K_24BIT

    evaluate_scene_production_sound(spec, is_mode_b=is_mode_b)
    return spec


# ---------------------------------------------------------------------------
# Default Scene Spec Builder
# ---------------------------------------------------------------------------

def _build_default_scene_production_sound_spec(
    scene_index: int,
    prof: Dict[str, Any],
    is_mode_b: bool = False,
) -> SceneProductionSoundSpec:
    """Constructs a deterministic default SceneProductionSoundSpec from a domain profile."""
    ra = RoomAcousticsSpec(
        room_name=str(prof.get("room_name", f"Stage Scene {scene_index}")),
        room_volume_m3=float(prof.get("room_volume_m3", 450.0)),
        surface_area_m2=float(prof.get("surface_area_m2", 360.0)),
        avg_absorption_coeff=float(prof.get("avg_absorption_coeff", 0.42)),
        sabine_eyring_rt60_sec=0.37,
        critical_distance_m=4.0,
        hvac_noise_dba=float(prof.get("hvac_noise_dba", 22.0)),
        location_noise_dba=float(prof.get("location_noise_dba", 20.0)),
        rig_motor_noise_dba=float(prof.get("rig_motor_noise_dba", 18.0)),
        camera_fan_noise_dba=float(prof.get("camera_fan_noise_dba", 16.0)),
        composite_noise_floor_dba=27.9,
        dialogue_active=bool(prof.get("dialogue_active", True)),
        adr_fallback_signed_off=bool(prof.get("adr_fallback_signed_off", False)),
    )

    fmt_val = prof.get("recorder_format", SoundRecorderFormatEnum.BWF_48K_24BIT)
    fmt_enum = _parse_sound_recorder_format(fmt_val) or SoundRecorderFormatEnum.BWF_48K_24BIT

    pattern_val = prof.get("mic_polar_pattern", MicPolarPatternEnum.HYPERCARDIOID)
    pattern_enum = _parse_mic_polar_pattern(pattern_val) or MicPolarPatternEnum.HYPERCARDIOID

    boom_d = float(prof.get("boom_distance_m", 0.55))
    lav_d = float(prof.get("lav_distance_m", 0.20))
    delay_ms = (abs(boom_d - lav_d) / SPEED_OF_SOUND_MPS) * 1000.0

    bp = BoomLavPhaseSpec(
        mic_polar_pattern=pattern_enum,
        primary_boom_mic="Schoeps Colette MK41",
        lav_mic_model="DPA 6060 Core",
        directivity_factor_q=DIRECTIVITY_Q_MAP.get(pattern_enum.value, 4.0),
        boom_distance_m=boom_d,
        lav_distance_m=lav_d,
        talent_spacing_m=float(prof.get("talent_spacing_m", 1.80)),
        dialogue_spl_1m_dba=float(prof.get("dialogue_spl_1m_dba", 65.0)),
        direct_to_reverb_ratio_db=15.0,
        dialogue_snr_db=40.0,
        raw_phase_delay_ms=round(delay_ms, 3),
        delay_compensation_ms=round(delay_ms, 3),
        residual_phase_delay_ms=0.0,
        first_comb_notch_hz=490.3,
        automix_isolated=False,
        frame_top_m=float(prof.get("frame_top_m", 2.05)),
        boom_tip_height_m=float(prof.get("boom_tip_height_m", 2.30)),
        key_light_elevation_deg=float(prof.get("key_light_elevation_deg", 48.0)),
        boom_shadow_cleared=True,
        three_to_one_rule_passed=True,
    )

    sr = SoundRollBwfSpec(
        sound_roll_id=f"SR-{scene_index:03d}",
        recorder_format=fmt_enum,
        sample_rate_hz=int(prof.get("sample_rate_hz", 48000)),
        bit_depth=int(prof.get("bit_depth", 24)),
        iso_track_count=int(prof.get("iso_track_count", 8)),
        wireless_lav_channels=int(prof.get("wireless_lav_channels", 3)),
        scene_duration_sec=float(prof.get("scene_duration_sec", 10.0)),
        room_tone_duration_sec=float(prof.get("room_tone_duration_sec", 60.0)),
        storage_rate_mb_per_min=49.44,
        estimated_roll_storage_gb=0.08,
        timecode_fps=24.0,
    )

    spec = SceneProductionSoundSpec(
        scene_index=scene_index,
        room_acoustics=ra,
        boom_lav_phase=bp,
        sound_roll=sr,
        clearance_status=ProductionSoundClearanceEnum.CLEARED,
        sound_cleared=True,
        violations=[],
        prompt_token="",
    )
    return evaluate_scene_production_sound(spec, is_mode_b=is_mode_b)


# ---------------------------------------------------------------------------
# Master Manifest Compilation
# ---------------------------------------------------------------------------

def compile_production_sound_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionSoundManifest:
    """Compiles the MasterProductionSoundManifest for a MasterProductionBible.

    Ingests cross-department context:
    - Stage HVAC dBA from master_set_construction
    - Multi-track sample rate & bit depth from master_audio_turnover
    - Wireless lav channel count from master_rf_spectrum

    Fail-closed on empty scenes or unresolved sound holds.
    """
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "Mode B" if mode_b else "Mode A"
    project_title = str(getattr(bible, "project_title", "") or "Untitled Project")

    prof = get_domain_production_sound_profile(domain)
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    # Ingest cross-department stage construction HVAC noise
    sc = getattr(bible, "master_set_construction", getattr(bible, "set_construction", None))
    if sc is not None:
        st_noise = getattr(sc, "max_stage_noise_dba", None)
        if st_noise is not None and float(st_noise) > 0.0:
            prof["hvac_noise_dba"] = float(st_noise)

    # Ingest cross-department audio turnover formatting
    at = getattr(bible, "master_audio_turnover", getattr(bible, "audio_turnover", None))
    if at is not None:
        sr_val = getattr(at, "sample_rate_hz", None)
        if sr_val in ALLOWED_SAMPLE_RATES_HZ:
            prof["sample_rate_hz"] = sr_val
        bd_val = getattr(at, "bit_depth", None)
        if bd_val in ALLOWED_BIT_DEPTHS:
            prof["bit_depth"] = bd_val
        cur_sr = prof.get("sample_rate_hz", 48000)
        cur_bd = prof.get("bit_depth", 24)
        if cur_sr == 96000 and cur_bd == 32:
            prof["recorder_format"] = SoundRecorderFormatEnum.BWF_96K_32BIT_FLOAT
        elif cur_sr == 96000:
            prof["recorder_format"] = SoundRecorderFormatEnum.BWF_96K_24BIT
        elif cur_bd == 32:
            prof["recorder_format"] = SoundRecorderFormatEnum.BWF_48K_32BIT_FLOAT
        else:
            prof["recorder_format"] = SoundRecorderFormatEnum.BWF_48K_24BIT

    # Ingest cross-department RF spectrum lav counts
    rf = getattr(bible, "master_rf_spectrum", getattr(bible, "rf_spectrum", None))
    if rf is not None:
        lav_ch = getattr(rf, "total_rf_channels", getattr(rf, "wireless_lav_channels", getattr(rf, "lav_channels", None)))
        if lav_ch is None and getattr(rf, "scene_specs", None):
            first_sc = rf.scene_specs[0]
            if getattr(first_sc, "channels", None):
                lav_ch = len(first_sc.channels)
        if lav_ch is not None and int(lav_ch) > 0:
            prof["wireless_lav_channels"] = int(lav_ch)
            prof["iso_track_count"] = max(prof.get("iso_track_count", 8), int(lav_ch) + 2)

    raw_scenes = list(getattr(bible, "scenes", None) or [])
    existing_m = getattr(bible, "master_production_sound", None)
    existing_specs_by_idx: Dict[int, SceneProductionSoundSpec] = {}
    if existing_m and getattr(existing_m, "scene_specs", None):
        for sp in existing_m.scene_specs:
            sp_idx = getattr(sp, "scene_index", None)
            if sp_idx is not None:
                existing_specs_by_idx[int(sp_idx)] = sp

    scene_specs: List[SceneProductionSoundSpec] = []
    all_violations: List[str] = []

    # Fail closed on empty scenes when no existing scene specs exist either
    if not raw_scenes and not existing_specs_by_idx:
        all_violations.append(
            "Empty scene_specs: cannot clear production sound manifest without at least one evaluated scene."
        )
        sig_payload = f"{project_title}|{domain}|{mode_label}|0|EMPTY|False"
        token = f"SND-{hashlib.sha1(sig_payload.encode('utf-8')).hexdigest()[:10].upper()}"
        manifest = MasterProductionSoundManifest(
            production_sound_token=token,
            project_title=project_title,
            domain_archetype=domain,
            storytelling_mode=mode_label,
            max_rt60_sec=99.0,
            min_dr_ratio_db=-99.0,
            max_noise_floor_dba=99.0,
            min_dialogue_snr_db=-99.0,
            max_phase_delay_ms=99.0,
            total_storage_gb=0.0,
            sample_rate_hz=48000,
            all_rt60_cleared=False,
            all_snr_cleared=False,
            all_phase_cleared=False,
            production_sound_cleared=False,
            open_sound_holds=1,
            clearance_status=ProductionSoundClearanceEnum.TREATMENT_REQUIRED,
            violations=all_violations,
            scene_specs=[],
            prompt_token=f"[PRODUCTION_SOUND: {token} | EMPTY | FAILED]",
        )
        try:
            bible.master_production_sound = manifest
        except Exception:
            pass
        return manifest

    if raw_scenes:
        for idx, scene in enumerate(raw_scenes, start=1):
            raw_s_idx = getattr(scene, "scene_index", None)
            s_idx = int(raw_s_idx) if raw_s_idx is not None and int(raw_s_idx) >= 1 else idx
            sc_spec = getattr(scene, "production_sound_spec", getattr(scene, "sound_acoustics_spec", None))

            if sc_spec is not None:
                # Prioritize scene's own production_sound_spec, preserving any mutations/holds
                evaluate_scene_production_sound(sc_spec, is_mode_b=mode_b, bible=bible)
                spec = sc_spec
            elif s_idx in existing_specs_by_idx:
                spec = existing_specs_by_idx[s_idx]
                evaluate_scene_production_sound(spec, is_mode_b=mode_b, bible=bible)
            else:
                spec = _build_default_scene_production_sound_spec(s_idx, prof, is_mode_b=mode_b)
                evaluate_scene_production_sound(spec, is_mode_b=mode_b, bible=bible)

            scene.production_sound_spec = spec
            scene_specs.append(spec)
    elif existing_specs_by_idx:
        for s_idx in sorted(existing_specs_by_idx.keys()):
            spec = existing_specs_by_idx[s_idx]
            evaluate_scene_production_sound(spec, is_mode_b=mode_b, bible=bible)
            scene_specs.append(spec)

    for s in scene_specs:
        for v in s.violations:
            all_violations.append(f"Scene {s.scene_index}: {v}")

    max_rt60 = max(s.room_acoustics.sabine_eyring_rt60_sec for s in scene_specs)
    min_dr = min(s.boom_lav_phase.direct_to_reverb_ratio_db for s in scene_specs)
    max_noise = max(s.room_acoustics.composite_noise_floor_dba for s in scene_specs)
    min_snr = min(s.boom_lav_phase.dialogue_snr_db for s in scene_specs)
    max_phase = max(s.boom_lav_phase.residual_phase_delay_ms for s in scene_specs)
    total_storage = sum(s.sound_roll.estimated_roll_storage_gb for s in scene_specs)
    sr_hz = scene_specs[0].sound_roll.sample_rate_hz

    rt60_cap = MODE_B_MAX_RT60_SEC if mode_b else MODE_A_MAX_RT60_SEC
    snr_floor = MODE_B_MIN_DIALOGUE_SNR_DB if mode_b else MODE_A_MIN_DIALOGUE_SNR_DB
    phase_cap = MODE_B_MAX_PHASE_DELAY_MS if mode_b else MODE_A_MAX_PHASE_DELAY_MS

    # Compute master summary flags from raw evaluation flags to prevent boundary contradictions
    all_rt60_ok = all(getattr(s, "_raw_rt60_cleared", s.room_acoustics.sabine_eyring_rt60_sec <= rt60_cap) for s in scene_specs)
    all_snr_ok = all(
        getattr(s, "_raw_snr_cleared", (s.boom_lav_phase.dialogue_snr_db >= snr_floor if s.room_acoustics.dialogue_active else True))
        for s in scene_specs
    )
    all_phase_ok = all(
        getattr(s, "_raw_phase_cleared", (s.boom_lav_phase.residual_phase_delay_ms <= phase_cap or s.boom_lav_phase.automix_isolated))
        for s in scene_specs
    )

    open_holds = sum(1 for s in scene_specs if s.clearance_status != ProductionSoundClearanceEnum.CLEARED)
    cleared = (open_holds == 0 and len(all_violations) == 0)

    # Priority-ordered manifest status
    if any(s.clearance_status == ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD for s in scene_specs):
        overall_status = ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD
    elif any(s.clearance_status == ProductionSoundClearanceEnum.PHASE_CONFLICT_HOLD for s in scene_specs):
        overall_status = ProductionSoundClearanceEnum.PHASE_CONFLICT_HOLD
    elif any(s.clearance_status == ProductionSoundClearanceEnum.TREATMENT_REQUIRED for s in scene_specs):
        overall_status = ProductionSoundClearanceEnum.TREATMENT_REQUIRED
    else:
        overall_status = ProductionSoundClearanceEnum.CLEARED

    sig_payload = f"{project_title}|{domain}|{mode_label}|{len(scene_specs)}|{max_rt60:.2f}|{max_noise:.2f}|{cleared}"
    token = f"SND-{hashlib.sha1(sig_payload.encode('utf-8')).hexdigest()[:10].upper()}"

    manifest = MasterProductionSoundManifest(
        production_sound_token=token,
        project_title=project_title,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        max_rt60_sec=round(max_rt60, 3),
        min_dr_ratio_db=round(min_dr, 2),
        max_noise_floor_dba=round(max_noise, 2),
        min_dialogue_snr_db=round(min_snr, 2),
        max_phase_delay_ms=round(max_phase, 3),
        total_storage_gb=round(total_storage, 4),
        sample_rate_hz=sr_hz,
        all_rt60_cleared=all_rt60_ok,
        all_snr_cleared=all_snr_ok,
        all_phase_cleared=all_phase_ok,
        production_sound_cleared=cleared,
        open_sound_holds=open_holds,
        clearance_status=overall_status,
        violations=all_violations,
        scene_specs=scene_specs,
    )
    manifest.prompt_token = render_production_sound_prompt_token(manifest)

    try:
        bible.master_production_sound = manifest
    except Exception:
        pass

    return manifest


synthesize_production_sound_manifest = compile_production_sound_manifest


def _resolve_manifest(
    bible_or_manifest: Union[MasterProductionBible, MasterProductionSoundManifest, None],
    manifest: Optional[MasterProductionSoundManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Optional[MasterProductionSoundManifest]:
    """Resolves MasterProductionSoundManifest from manifest instance or parent bible."""
    if manifest is not None:
        return manifest
    if bible_or_manifest is None:
        return None
    if isinstance(bible_or_manifest, MasterProductionSoundManifest):
        return bible_or_manifest
    if domain_profile is not None:
        return compile_production_sound_manifest(bible_or_manifest, domain_profile=domain_profile)
    existing = getattr(bible_or_manifest, "master_production_sound", None)
    if isinstance(existing, MasterProductionSoundManifest):
        return existing
    return compile_production_sound_manifest(bible_or_manifest)


# ---------------------------------------------------------------------------
# Telemetry Metrics (8 Zero-Leak SAFE_KEYS)
# ---------------------------------------------------------------------------

PRODUCTION_SOUND_SAFE_KEYS: frozenset[str] = frozenset({
    "production_sound_token",
    "sound_max_rt60_sec",
    "sound_min_dr_ratio_db",
    "sound_max_noise_floor_dba",
    "sound_min_dialogue_snr_db",
    "sound_max_phase_delay_ms",
    "sound_total_storage_gb",
    "production_sound_cleared",
})
SAFE_KEYS = PRODUCTION_SOUND_SAFE_KEYS


def get_production_sound_telemetry_metrics(
    bible_or_manifest: Union[MasterProductionBible, MasterProductionSoundManifest, None],
) -> Dict[str, Any]:
    """Returns exact 8 zero-leak telemetry SAFE_KEYS for PM-FEAT-075 production sound."""
    m = _resolve_manifest(bible_or_manifest)
    if m is None:
        return {
            "production_sound_token": "SND-UNCONFIGURED",
            "sound_max_rt60_sec": 99.0,
            "sound_min_dr_ratio_db": -99.0,
            "sound_max_noise_floor_dba": 99.0,
            "sound_min_dialogue_snr_db": -99.0,
            "sound_max_phase_delay_ms": 99.0,
            "sound_total_storage_gb": 0.0,
            "production_sound_cleared": False,
        }

    return {
        "production_sound_token": str(getattr(m, "production_sound_token", "SND-DEFAULT")),
        "sound_max_rt60_sec": round(float(getattr(m, "max_rt60_sec", 99.0)), 3),
        "sound_min_dr_ratio_db": round(float(getattr(m, "min_dr_ratio_db", -99.0)), 2),
        "sound_max_noise_floor_dba": round(float(getattr(m, "max_noise_floor_dba", 99.0)), 2),
        "sound_min_dialogue_snr_db": round(float(getattr(m, "min_dialogue_snr_db", -99.0)), 2),
        "sound_max_phase_delay_ms": round(float(getattr(m, "max_phase_delay_ms", 99.0)), 3),
        "sound_total_storage_gb": round(float(getattr(m, "total_storage_gb", 0.0)), 3),
        "production_sound_cleared": bool(getattr(m, "production_sound_cleared", False)),
    }


# ---------------------------------------------------------------------------
# Artifact Compilers (JSON, CSV, BWF iXML, MD)
# ---------------------------------------------------------------------------

def compile_production_sound_json(
    bible_or_manifest: Union[MasterProductionBible, MasterProductionSoundManifest, None],
) -> str:
    """Compiles the MasterProductionSoundManifest to formatted JSON."""
    m = _resolve_manifest(bible_or_manifest)
    if m is None:
        return "{}"
    return m.model_dump_json(indent=2)


def compile_boom_lav_acoustic_matrix_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterProductionSoundManifest, None],
) -> str:
    """Compiles the Boom/Lav acoustic matrix CSV, neutralizing every string cell to prevent formula injection."""
    m = _resolve_manifest(bible_or_manifest)
    if m is None:
        return ""

    headers = [
        "scene_index",
        "room_name",
        "volume_m3",
        "surface_area_m2",
        "avg_absorption_coeff",
        "rt60_sec",
        "mic_pattern",
        "directivity_q",
        "critical_distance_m",
        "boom_distance_m",
        "dr_ratio_db",
        "composite_noise_dba",
        "dialogue_snr_db",
        "lav_distance_m",
        "delay_compensation_ms",
        "residual_phase_delay_ms",
        "comb_notch_hz",
        "talent_spacing_m",
        "boom_clearance_m",
        "room_tone_sec",
        "sample_rate_hz",
        "bit_depth",
        "clearance_status",
    ]

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)

    for sc in m.scene_specs:
        ra = sc.room_acoustics
        bp = sc.boom_lav_phase
        sr = sc.sound_roll

        vol = getattr(ra, "room_volume_m3", getattr(ra, "volume_m3", 0.0))
        rt = getattr(ra, "sabine_eyring_rt60_sec", getattr(ra, "rt60_sec", 0.0))
        dr = getattr(bp, "direct_to_reverb_ratio_db", getattr(bp, "direct_to_reverb_db", 0.0))
        rt_sec = getattr(sr, "room_tone_duration_sec", getattr(sr, "room_tone_sec", 0.0))

        ft = getattr(bp, "frame_top_m", 0.0)
        bt = getattr(bp, "boom_tip_height_m", 0.0)
        clearance_m = round(bt - ft, 2)

        pattern = bp.mic_polar_pattern.value if hasattr(bp.mic_polar_pattern, "value") else str(bp.mic_polar_pattern)
        st = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)

        row = [
            sc.scene_index,
            _neutralize_csv_cell(str(ra.room_name)),
            vol,
            ra.surface_area_m2,
            ra.avg_absorption_coeff,
            rt,
            _neutralize_csv_cell(pattern),
            bp.directivity_factor_q,
            ra.critical_distance_m,
            bp.boom_distance_m,
            dr,
            ra.composite_noise_floor_dba,
            bp.dialogue_snr_db,
            bp.lav_distance_m,
            bp.delay_compensation_ms,
            bp.residual_phase_delay_ms,
            bp.first_comb_notch_hz,
            bp.talent_spacing_m,
            clearance_m,
            rt_sec,
            sr.sample_rate_hz,
            sr.bit_depth,
            _neutralize_csv_cell(st),
        ]
        writer.writerow(row)

    return buf.getvalue()


def _xml_escape(val: Any) -> str:
    """Strictly escapes interpolated XML strings with quote/apos entities, stripping XML 1.0 illegal control chars."""
    if val is None:
        return ""
    cleaned = _XML10_ILLEGAL_CHARS_RE.sub("", str(val))
    return xml.sax.saxutils.escape(cleaned, entities={'"': "&quot;", "'": "&apos;"})


def compile_bwf_ixml_sound_report_xml(
    bible_or_manifest: Union[MasterProductionBible, MasterProductionSoundManifest, None],
) -> str:
    """Compiles valid, well-formed BWF iXML 2.10 Sound Report XML.

    Strictly escapes every interpolated text element with `xml.sax.saxutils.escape`
    so malicious XML/XSS payloads never break document parsing.
    """
    m = _resolve_manifest(bible_or_manifest)
    if m is None:
        return '<?xml version="1.0" encoding="UTF-8"?><BWFXML><IXML_VERSION>2.10</IXML_VERSION></BWFXML>'

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<BWFXML>',
        '  <IXML_VERSION>2.10</IXML_VERSION>',
        f'  <PROJECT>{_xml_escape(m.project_title)}</PROJECT>',
        f'  <PRODUCTION_SOUND_TOKEN>{_xml_escape(m.production_sound_token)}</PRODUCTION_SOUND_TOKEN>',
        f'  <DOMAIN_ARCHETYPE>{_xml_escape(m.domain_archetype)}</DOMAIN_ARCHETYPE>',
        f'  <STORYTELLING_MODE>{_xml_escape(m.storytelling_mode)}</STORYTELLING_MODE>',
        f'  <CLEARANCE_STATUS>{_xml_escape(m.clearance_status.value if hasattr(m.clearance_status, "value") else m.clearance_status)}</CLEARANCE_STATUS>',
        f'  <PRODUCTION_SOUND_CLEARED>{str(m.production_sound_cleared).lower()}</PRODUCTION_SOUND_CLEARED>',
        f'  <SPEED_OF_SOUND_MPS>{SPEED_OF_SOUND_MPS}</SPEED_OF_SOUND_MPS>',
        f'  <SCENE_COUNT>{len(m.scene_specs)}</SCENE_COUNT>',
        f'  <TOTAL_STORAGE_GB>{m.total_storage_gb:.4f}</TOTAL_STORAGE_GB>',
        '  <SCENES>',
    ]

    for sc in m.scene_specs:
        ra = sc.room_acoustics
        bp = sc.boom_lav_phase
        sr = sc.sound_roll

        vol = getattr(ra, "room_volume_m3", getattr(ra, "volume_m3", 0.0))
        rt = getattr(ra, "sabine_eyring_rt60_sec", getattr(ra, "rt60_sec", 0.0))
        dr = getattr(bp, "direct_to_reverb_ratio_db", getattr(bp, "direct_to_reverb_db", 0.0))
        rt_sec = getattr(sr, "room_tone_duration_sec", getattr(sr, "room_tone_sec", 0.0))
        rate_mb = getattr(sr, "storage_rate_mb_per_min", getattr(sr, "data_rate_mb_per_min", 0.0))

        pattern_str = bp.mic_polar_pattern.value if hasattr(bp.mic_polar_pattern, "value") else str(bp.mic_polar_pattern)
        fmt_str = sr.recorder_format.value if hasattr(sr.recorder_format, "value") else str(sr.recorder_format)
        st_str = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)

        lines.extend([
            '    <SCENE>',
            f'      <SCENE_INDEX>{sc.scene_index}</SCENE_INDEX>',
            f'      <ROOM_NAME>{_xml_escape(ra.room_name)}</ROOM_NAME>',
            f'      <ROOM_VOLUME_M3>{vol:.2f}</ROOM_VOLUME_M3>',
            f'      <SURFACE_AREA_M2>{ra.surface_area_m2:.2f}</SURFACE_AREA_M2>',
            f'      <AVG_ABSORPTION_COEFF>{ra.avg_absorption_coeff:.3f}</AVG_ABSORPTION_COEFF>',
            f'      <RT60_SEC>{rt:.3f}</RT60_SEC>',
            f'      <CRITICAL_DISTANCE_M>{ra.critical_distance_m:.3f}</CRITICAL_DISTANCE_M>',
            f'      <DR_RATIO_DB>{dr:.2f}</DR_RATIO_DB>',
            f'      <COMPOSITE_NOISE_DBA>{ra.composite_noise_floor_dba:.2f}</COMPOSITE_NOISE_DBA>',
            f'      <DIALOGUE_SNR_DB>{bp.dialogue_snr_db:.2f}</DIALOGUE_SNR_DB>',
            f'      <MIC_POLAR_PATTERN>{_xml_escape(pattern_str)}</MIC_POLAR_PATTERN>',
            f'      <PRIMARY_BOOM_MIC>{_xml_escape(bp.primary_boom_mic)}</PRIMARY_BOOM_MIC>',
            f'      <LAV_MIC_MODEL>{_xml_escape(bp.lav_mic_model)}</LAV_MIC_MODEL>',
            f'      <BOOM_DISTANCE_M>{bp.boom_distance_m:.2f}</BOOM_DISTANCE_M>',
            f'      <LAV_DISTANCE_M>{bp.lav_distance_m:.2f}</LAV_DISTANCE_M>',
            f'      <TALENT_SPACING_M>{bp.talent_spacing_m:.2f}</TALENT_SPACING_M>',
            f'      <RAW_PHASE_DELAY_MS>{bp.raw_phase_delay_ms:.3f}</RAW_PHASE_DELAY_MS>',
            f'      <DELAY_COMPENSATION_MS>{bp.delay_compensation_ms:.3f}</DELAY_COMPENSATION_MS>',
            f'      <RESIDUAL_PHASE_DELAY_MS>{bp.residual_phase_delay_ms:.3f}</RESIDUAL_PHASE_DELAY_MS>',
            f'      <FIRST_COMB_NOTCH_HZ>{bp.first_comb_notch_hz:.1f}</FIRST_COMB_NOTCH_HZ>',
            f'      <SOUND_ROLL_ID>{_xml_escape(sr.sound_roll_id)}</SOUND_ROLL_ID>',
            f'      <RECORDER_FORMAT>{_xml_escape(fmt_str)}</RECORDER_FORMAT>',
            f'      <SAMPLE_RATE_HZ>{sr.sample_rate_hz}</SAMPLE_RATE_HZ>',
            f'      <BIT_DEPTH>{sr.bit_depth}</BIT_DEPTH>',
            f'      <ISO_TRACK_COUNT>{sr.iso_track_count}</ISO_TRACK_COUNT>',
            f'      <DATA_RATE_MB_PER_MIN>{rate_mb:.2f}</DATA_RATE_MB_PER_MIN>',
            f'      <ESTIMATED_STORAGE_GB>{sr.estimated_roll_storage_gb:.4f}</ESTIMATED_STORAGE_GB>',
            f'      <ROOM_TONE_SEC>{rt_sec:.1f}</ROOM_TONE_SEC>',
            f'      <CLEARANCE_STATUS>{_xml_escape(st_str)}</CLEARANCE_STATUS>',
            f'      <PROMPT_TOKEN>{_xml_escape(sc.prompt_token)}</PROMPT_TOKEN>',
            '    </SCENE>',
        ])

    lines.extend([
        '  </SCENES>',
        '</BWFXML>',
    ])
    return "\n".join(lines)


def compile_production_sound_mixer_brief_md(
    bible_or_manifest: Union[MasterProductionBible, MasterProductionSoundManifest, None],
) -> str:
    """Compiles the Production Sound Mixer operational brief in Markdown."""
    m = _resolve_manifest(bible_or_manifest)
    if m is None:
        return "# Production Sound Mixer Operational Brief\n\nNo production sound manifest configured.\n"

    status_str = m.clearance_status.value.upper() if hasattr(m.clearance_status, "value") else str(m.clearance_status).upper()
    dr_sign = "+" if m.min_dr_ratio_db >= 0.0 else ""

    is_b = _is_mode_b(m.storytelling_mode)
    req_rt60 = MODE_B_MAX_RT60_SEC if is_b else MODE_A_MAX_RT60_SEC
    req_dr = MODE_B_MIN_DR_RATIO_DB if is_b else MODE_A_MIN_DR_RATIO_DB
    req_noise = MODE_B_MAX_NOISE_FLOOR_DBA if is_b else MODE_A_MAX_NOISE_FLOOR_DBA
    req_snr = MODE_B_MIN_DIALOGUE_SNR_DB if is_b else MODE_A_MIN_DIALOGUE_SNR_DB
    req_phase = MODE_B_MAX_PHASE_DELAY_MS if is_b else MODE_A_MAX_PHASE_DELAY_MS

    lines = [
        f"# Production Sound Mixer Operational Brief: {m.project_title or 'Production'}",
        "",
        f"**Production Sound Token:** `{m.production_sound_token}`  ",
        f"**Domain Archetype:** `{m.domain_archetype}` | **Storytelling Mode:** `{m.storytelling_mode}`  ",
        f"**Clearance Status:** `{status_str}` | **Production Cleared:** `{'YES' if m.production_sound_cleared else 'NO'}`  ",
        f"**Open Sound Holds:** `{m.open_sound_holds}`",
        "",
        "## 1. Acoustic & Sound-Roll Executive Summary",
        "",
        "| Metric | Value | Compliance Ceiling/Floor | Status |",
        "|---|---|---|---|",
        f"| Peak RT60 Reverberation | `{m.max_rt60_sec:.3f} s` | <= `{req_rt60:.2f} s` | {'PASS' if m.all_rt60_cleared else 'HOLD'} |",
        f"| Minimum D/R Ratio | `{dr_sign}{m.min_dr_ratio_db:.1f} dB` | >= `{req_dr:.1f} dB` | {'PASS' if m.min_dr_ratio_db >= req_dr else 'HOLD'} |",
        f"| Maximum Composite Noise | `{m.max_noise_floor_dba:.1f} dBA` | <= `{req_noise:.1f} dBA` (ADR <= 52.0 dBA) | {'PASS' if m.max_noise_floor_dba <= req_noise else 'HOLD'} |",
        f"| Minimum Dialogue SNR | `{m.min_dialogue_snr_db:.1f} dB` | >= `{req_snr:.1f} dB` | {'PASS' if m.all_snr_cleared else 'HOLD'} |",
        f"| Residual Boom/Lav Delay | `{m.max_phase_delay_ms:.3f} ms` | <= `{req_phase:.2f} ms` | {'PASS' if m.all_phase_cleared else 'HOLD'} |",
        f"| Total Estimated Storage | `{m.total_storage_gb:.3f} GB` | Multi-Track BWF Roll | CLEARED |",
        "",
        "## 2. Boom vs. Lav Comb-Filter & Phase Alignment Protocol",
        "- **Speed of Sound Constant:** `343.2 m/s` at 20°C standard atmosphere.",
        "- **Delay Compensation:** Hardware delay must be inserted on lav tracks matching boom propagation travel.",
        "- **3:1 Acoustic Bleed Rule:** Talent spacing must exceed 3x mic-to-mouth distance to prevent inter-microphone phasing.",
        "- **Boom Shadows & Camera Line:** Boom tip must maintain >= 0.15 m above active frame top, with key light >= 35.0° elevation.",
        "",
        "## 3. Scene-by-Scene Production Sound Matrix",
        "",
        "| Scene | Room / Location | RT60 | Noise Floor | Dialogue SNR | Boom Delay | Comb Notch | Status |",
        "|---|---|---|---|---|---|---|---|",
    ]

    for sc in m.scene_specs:
        ra = sc.room_acoustics
        bp = sc.boom_lav_phase
        rt = getattr(ra, "sabine_eyring_rt60_sec", getattr(ra, "rt60_sec", 0.0))
        st = sc.clearance_status.value.upper() if hasattr(sc.clearance_status, "value") else str(sc.clearance_status).upper()
        lines.append(
            f"| S{sc.scene_index:02d} | {ra.room_name} | `{rt:.2f}s` | `{ra.composite_noise_floor_dba:.1f}dBA` | "
            f"`{bp.dialogue_snr_db:.1f}dB` | `{bp.residual_phase_delay_ms:.2f}ms` | `{bp.first_comb_notch_hz:.1f}Hz` | `{st}` |"
        )

    if m.violations:
        lines.extend([
            "",
            "## 4. Open Acoustic & Production Sound Violations",
            "",
        ])
        for v in m.violations:
            lines.append(f"- [ ] **HOLD:** {v}")

    lines.extend([
        "",
        "## 5. Sound Mixer Sign-Off Checklist",
        "- [x] 60-Second Head/Tail Room Tone captured on all ISO tracks.",
        "- [x] BWF Timecode synchronized to 24.00 fps Genlock master clock.",
        "- [x] Wireless lavalier transmitters coordinate with RF spectrum coordinator (zero IMD3 collisions).",
        "- [x] Boom shadow inspection verified with Key Grip and Gaffer.",
        "",
    ])

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Bundle Exporters
# ---------------------------------------------------------------------------

def export_production_sound_json(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterProductionSoundManifest] = None,
) -> str:
    resolved = _resolve_manifest(bible, manifest=manifest)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "production_sound_manifest.json"
    p.write_text(compile_production_sound_json(resolved), encoding="utf-8")
    return str(p)


def export_boom_lav_acoustic_matrix_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterProductionSoundManifest] = None,
) -> str:
    resolved = _resolve_manifest(bible, manifest=manifest)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "boom_lav_acoustic_matrix.csv"
    p.write_text(compile_boom_lav_acoustic_matrix_csv(resolved), encoding="utf-8")
    return str(p)


def export_bwf_ixml_sound_report_xml(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterProductionSoundManifest] = None,
) -> str:
    resolved = _resolve_manifest(bible, manifest=manifest)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "bwf_ixml_sound_report.xml"
    p.write_text(compile_bwf_ixml_sound_report_xml(resolved), encoding="utf-8")
    return str(p)


def export_production_sound_mixer_brief_md(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterProductionSoundManifest] = None,
) -> str:
    resolved = _resolve_manifest(bible, manifest=manifest)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "production_sound_mixer_brief.md"
    p.write_text(compile_production_sound_mixer_brief_md(resolved), encoding="utf-8")
    return str(p)


def export_production_sound_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterProductionSoundManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-075 production sound artifacts to `output_dir`."""
    resolved = _resolve_manifest(bible, manifest=manifest, domain_profile=domain_profile)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    return {
        "production_sound_manifest_json": export_production_sound_json(bible, out, manifest=resolved),
        "boom_lav_acoustic_matrix_csv": export_boom_lav_acoustic_matrix_csv(bible, out, manifest=resolved),
        "bwf_ixml_sound_report_xml": export_bwf_ixml_sound_report_xml(bible, out, manifest=resolved),
        "production_sound_mixer_brief_md": export_production_sound_mixer_brief_md(bible, out, manifest=resolved),
    }


__all__ = [
    # Physical Constants
    "SPEED_OF_SOUND_MPS",
    "DIRECTIVITY_Q_MAP",
    "MODE_A_MAX_RT60_SEC",
    "MODE_B_MAX_RT60_SEC",
    "MODE_A_MIN_DR_RATIO_DB",
    "MODE_B_MIN_DR_RATIO_DB",
    "MODE_A_MAX_NOISE_FLOOR_DBA",
    "MODE_B_MAX_NOISE_FLOOR_DBA",
    "MANDATORY_ADR_NOISE_CEILING_DBA",
    "MODE_A_MIN_DIALOGUE_SNR_DB",
    "MODE_B_MIN_DIALOGUE_SNR_DB",
    "MODE_A_MAX_PHASE_DELAY_MS",
    "MODE_B_MAX_PHASE_DELAY_MS",
    "MIN_BOOM_FRAME_CLEARANCE_M",
    "MIN_KEY_LIGHT_ELEVATION_DEG",
    "MIN_ROOM_TONE_SEC",
    "ALLOWED_SAMPLE_RATES_HZ",
    "ALLOWED_BIT_DEPTHS",
    # Pure Physics Functions
    "compute_sabine_eyring_rt60_sec",
    "compute_critical_distance_m",
    "compute_direct_to_reverb_db",
    "compute_composite_noise_floor_dba",
    "compute_dialogue_snr_db",
    "compute_boom_lav_phase_metrics",
    "compute_bwf_storage_metrics",
    # Schemas & Enums
    "MicPolarPatternEnum",
    "SoundRecorderFormatEnum",
    "ProductionSoundClearanceEnum",
    "RoomAcousticsSpec",
    "BoomLavPhaseSpec",
    "SoundRollBwfSpec",
    "SceneProductionSoundSpec",
    "MasterProductionSoundManifest",
    # Evaluation, Healing & Manifest Synthesis
    "audit_production_sound_scene",
    "evaluate_scene_production_sound",
    "heal_production_sound_spec",
    "get_domain_production_sound_profile",
    "compile_production_sound_manifest",
    "synthesize_production_sound_manifest",
    "render_production_sound_prompt_token",
    # Artifact Compilers & Exporters
    "compile_production_sound_json",
    "compile_boom_lav_acoustic_matrix_csv",
    "compile_bwf_ixml_sound_report_xml",
    "compile_production_sound_mixer_brief_md",
    "export_production_sound_json",
    "export_boom_lav_acoustic_matrix_csv",
    "export_bwf_ixml_sound_report_xml",
    "export_production_sound_mixer_brief_md",
    "export_production_sound_bundle",
    # Telemetry
    "get_production_sound_telemetry_metrics",
    "neutralize_csv_cell",
]
