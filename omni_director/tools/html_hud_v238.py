"""Modular Dark-Room Cinema HUD Components for PM-FEAT-075 (Production Sound Mixing, Room Acoustics, Boom/Lav Phase & BWF)
and PM-FEAT-076 (MPA TPN Content Security, Forensic Watermarking & Optical Sightline Perimeter).
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, Iterable, List, Optional

from omni_director.schemas import MasterProductionBible, __version__, neutralize_csv_cell
from omni_director.tools.content_security_tpn import (
    HIGH_EMBARGO_TIERS,
    HOARDING_SAFETY_MARGIN_M,
    MAX_WM_EXTRACT_WINDOW_SEC,
    MODE_A_MAX_VMAF_DELTA,
    MODE_A_MIN_SIGHTLINE_GSD_MM,
    MODE_A_MIN_TPN_SCORE,
    MODE_B_MAX_VMAF_DELTA,
    MODE_B_MIN_SIGHTLINE_GSD_MM,
    MODE_B_MIN_TPN_SCORE,
    synthesize_content_security_manifest,
)
from omni_director.tools.production_sound_acoustics import (
    ALLOWED_BIT_DEPTHS,
    ALLOWED_SAMPLE_RATES_HZ,
    DIRECTIVITY_Q_MAP,
    MANDATORY_ADR_NOISE_CEILING_DBA,
    MIN_BOOM_FRAME_CLEARANCE_M,
    MIN_KEY_LIGHT_ELEVATION_DEG,
    MIN_ROOM_TONE_SEC,
    MODE_A_MAX_NOISE_FLOOR_DBA,
    MODE_A_MAX_PHASE_DELAY_MS,
    MODE_A_MAX_RT60_SEC,
    MODE_A_MIN_DIALOGUE_SNR_DB,
    MODE_A_MIN_DR_RATIO_DB,
    MODE_B_MAX_NOISE_FLOOR_DBA,
    MODE_B_MAX_PHASE_DELAY_MS,
    MODE_B_MAX_RT60_SEC,
    MODE_B_MIN_DIALOGUE_SNR_DB,
    MODE_B_MIN_DR_RATIO_DB,
    SPEED_OF_SOUND_MPS,
    synthesize_production_sound_manifest,
)

__version__ = __version__

_MISSING = object()
_MODE_B_RE = re.compile(
    r"^(?:MODE[\s_-]*B(?=[^a-zA-Z0-9]|$)|B(?=[^a-zA-Z0-9]|$))|(?:\b|_)(?:CONTINUOUS|EXTENSION|ONER)(?:\b|_)",
    re.IGNORECASE,
)


def _strict_bool(val: Any, default: bool = False) -> bool:
    """Strictly parses boolean values, treating 'false', '0', 'no', 'off', '' as False."""
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        if not math.isfinite(val):
            return default
        return bool(val != 0)
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in ("false", "0", "no", "off", "", "none", "null"):
            return False
        if norm in ("true", "1", "yes", "on"):
            return True
        return default
    return bool(val)


def _sanitize_csv_cell(value: Any) -> str:
    """Delegates to canonical schemas.neutralize_csv_cell for CSV formula neutralization."""
    return neutralize_csv_cell(value)


def _safe_float(value: Any, default: float = 0.0) -> float:
    """Preserves exact 0.0 values while replacing None/bool/NaN/Inf with finite default."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return f if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


def _finite_int(value: Any, default: int = 0) -> int:
    """Converts value safely to int, preserving 0 while falling back on None/bool/non-finite."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return int(round(f)) if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


def _first_present(obj: Any, keys: Iterable[str], default: Any = None) -> Any:
    """Returns the first non-None attribute/key present on obj, strictly preserving 0, 0.0, and False."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        for k in keys:
            if k in obj and obj[k] is not None:
                return obj[k]
        return default
    for k in keys:
        val = getattr(obj, k, _MISSING)
        if val is not _MISSING and val is not None:
            return val
    return default


def _enum_val(val: Any, default: str = "") -> str:
    """Normalizes Enum or scalar values to string."""
    if val is None:
        return default
    return str(getattr(val, "value", val))


def _is_mode_b(mode: Any) -> bool:
    """Returns True when storytelling mode is Mode B (Continuous Extension / Oner)."""
    s = _enum_val(mode, default="A").strip()
    return bool(_MODE_B_RE.search(s))


def _sanitize_json_value(obj: Any) -> Any:
    """Recursively replaces non-finite floats (NaN/Inf) with finite 0.0."""
    if isinstance(obj, float):
        return 0.0 if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {str(k): _sanitize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json_value(v) for v in obj]
    return obj


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> blocks using single-pass regex."""
    serialized = json.dumps(_sanitize_json_value(payload), allow_nan=False)
    subs = {
        "</": r"<\/",
        "<!--": r"<\!--",
        "-->": r"--\>",
        "\u2028": r"\u2028",
        "\u2029": r"\u2029",
    }
    return re.sub(r"</|<!--|-->|\u2028|\u2029", lambda m: subs[m.group(0)], serialized)


def _normalize_room_acoustics(room: Any) -> Dict[str, Any]:
    """Normalizes RoomAcousticsSpec or dict, strictly preserving finite 0.0 values."""
    if room is None:
        return {
            "room_name": "Soundstage Stage A",
            "room_volume_m3": 4500.0,
            "surface_area_m2": 2200.0,
            "avg_absorption_coeff": 0.35,
            "sabine_eyring_rt60_sec": 0.52,
            "critical_distance_m": 8.4,
            "hvac_noise_dba": 22.0,
            "location_noise_dba": 18.0,
            "rig_motor_noise_dba": 14.0,
            "camera_fan_noise_dba": 12.0,
            "composite_noise_floor_dba": 24.5,
            "dialogue_active": True,
            "adr_fallback_signed_off": False,
        }
    return {
        "room_name": str(_first_present(room, ("room_name", "name"), "Soundstage Stage A")),
        "room_volume_m3": round(_safe_float(_first_present(room, ("room_volume_m3",), 4500.0), 4500.0), 1),
        "surface_area_m2": round(_safe_float(_first_present(room, ("surface_area_m2",), 2200.0), 2200.0), 1),
        "avg_absorption_coeff": round(_safe_float(_first_present(room, ("avg_absorption_coeff",), 0.35), 0.35), 3),
        "sabine_eyring_rt60_sec": round(_safe_float(_first_present(room, ("sabine_eyring_rt60_sec",), 0.52), 0.52), 3),
        "critical_distance_m": round(_safe_float(_first_present(room, ("critical_distance_m",), 8.4), 8.4), 2),
        "hvac_noise_dba": round(_safe_float(_first_present(room, ("hvac_noise_dba",), 22.0), 22.0), 1),
        "location_noise_dba": round(_safe_float(_first_present(room, ("location_noise_dba",), 18.0), 18.0), 1),
        "rig_motor_noise_dba": round(_safe_float(_first_present(room, ("rig_motor_noise_dba",), 14.0), 14.0), 1),
        "camera_fan_noise_dba": round(_safe_float(_first_present(room, ("camera_fan_noise_dba",), 12.0), 12.0), 1),
        "composite_noise_floor_dba": round(_safe_float(_first_present(room, ("composite_noise_floor_dba",), 24.5), 24.5), 2),
        "dialogue_active": _strict_bool(_first_present(room, ("dialogue_active",), True), default=True),
        "adr_fallback_signed_off": _strict_bool(_first_present(room, ("adr_fallback_signed_off",), False), default=False),
    }


def _normalize_boom_lav_phase(phase: Any) -> Dict[str, Any]:
    """Normalizes BoomLavPhaseSpec or dict, strictly preserving finite 0.0 values."""
    if phase is None:
        return {
            "mic_polar_pattern": "short_shotgun",
            "primary_boom_mic": "Schoeps CMIT 5U",
            "lav_mic_model": "DPA 6060 Core",
            "directivity_factor_q": 4.5,
            "boom_distance_m": 0.95,
            "lav_distance_m": 0.20,
            "talent_spacing_m": 2.2,
            "dialogue_spl_1m_dba": 65.0,
            "direct_to_reverb_ratio_db": 12.5,
            "dialogue_snr_db": 40.5,
            "raw_phase_delay_ms": 2.19,
            "delay_compensation_ms": 2.19,
            "residual_phase_delay_ms": 0.0,
            "first_comb_notch_hz": 228.8,
            "automix_isolated": False,
            "frame_top_m": 2.1,
            "boom_tip_height_m": 2.35,
            "key_light_elevation_deg": 48.0,
            "boom_shadow_cleared": True,
            "three_to_one_rule_passed": True,
        }
    return {
        "mic_polar_pattern": _enum_val(_first_present(phase, ("mic_polar_pattern",), "short_shotgun"), "short_shotgun"),
        "primary_boom_mic": str(_first_present(phase, ("primary_boom_mic",), "Schoeps CMIT 5U")),
        "lav_mic_model": str(_first_present(phase, ("lav_mic_model",), "DPA 6060 Core")),
        "directivity_factor_q": round(_safe_float(_first_present(phase, ("directivity_factor_q",), 4.5), 4.5), 2),
        "boom_distance_m": round(_safe_float(_first_present(phase, ("boom_distance_m",), 0.95), 0.95), 2),
        "lav_distance_m": round(_safe_float(_first_present(phase, ("lav_distance_m",), 0.20), 0.20), 2),
        "talent_spacing_m": round(_safe_float(_first_present(phase, ("talent_spacing_m",), 2.2), 2.2), 2),
        "dialogue_spl_1m_dba": round(_safe_float(_first_present(phase, ("dialogue_spl_1m_dba",), 65.0), 65.0), 1),
        "direct_to_reverb_ratio_db": round(_safe_float(_first_present(phase, ("direct_to_reverb_ratio_db",), 12.5), 12.5), 2),
        "dialogue_snr_db": round(_safe_float(_first_present(phase, ("dialogue_snr_db",), 40.5), 40.5), 2),
        "raw_phase_delay_ms": round(_safe_float(_first_present(phase, ("raw_phase_delay_ms",), 2.19), 2.19), 3),
        "delay_compensation_ms": round(_safe_float(_first_present(phase, ("delay_compensation_ms",), 2.19), 2.19), 3),
        "residual_phase_delay_ms": round(_safe_float(_first_present(phase, ("residual_phase_delay_ms",), 0.0), 0.0), 3),
        "first_comb_notch_hz": round(_safe_float(_first_present(phase, ("first_comb_notch_hz",), 228.8), 228.8), 1),
        "automix_isolated": _strict_bool(_first_present(phase, ("automix_isolated",), False), default=False),
        "frame_top_m": round(_safe_float(_first_present(phase, ("frame_top_m",), 2.1), 2.1), 2),
        "boom_tip_height_m": round(_safe_float(_first_present(phase, ("boom_tip_height_m",), 2.35), 2.35), 2),
        "key_light_elevation_deg": round(_safe_float(_first_present(phase, ("key_light_elevation_deg",), 48.0), 48.0), 1),
        "boom_shadow_cleared": _strict_bool(_first_present(phase, ("boom_shadow_cleared",), True), default=True),
        "three_to_one_rule_passed": _strict_bool(_first_present(phase, ("three_to_one_rule_passed",), True), default=True),
    }


def _normalize_sound_roll(roll: Any, idx: int = 1) -> Dict[str, Any]:
    """Normalizes SoundRollBwfSpec or dict, strictly preserving finite 0.0 values."""
    if roll is None:
        return {
            "sound_roll_id": f"SR-{idx:03d}",
            "recorder_format": "bwf_96k_24bit",
            "sample_rate_hz": 48000,
            "bit_depth": 24,
            "iso_track_count": 8,
            "wireless_lav_channels": 3,
            "scene_duration_sec": 15.0,
            "room_tone_duration_sec": 60.0,
            "storage_rate_mb_per_min": 65.92,
            "estimated_roll_storage_gb": 0.082,
            "timecode_fps": 24.0,
        }
    return {
        "sound_roll_id": str(_first_present(roll, ("sound_roll_id", "id"), f"SR-{idx:03d}")),
        "recorder_format": _enum_val(_first_present(roll, ("recorder_format",), "bwf_96k_24bit"), "bwf_96k_24bit"),
        "sample_rate_hz": _finite_int(_first_present(roll, ("sample_rate_hz",), 48000), 48000),
        "bit_depth": _finite_int(_first_present(roll, ("bit_depth",), 24), 24),
        "iso_track_count": _finite_int(_first_present(roll, ("iso_track_count",), 8), 8),
        "wireless_lav_channels": _finite_int(_first_present(roll, ("wireless_lav_channels",), 3), 3),
        "scene_duration_sec": round(_safe_float(_first_present(roll, ("scene_duration_sec",), 15.0), 15.0), 2),
        "room_tone_duration_sec": round(_safe_float(_first_present(roll, ("room_tone_duration_sec",), 60.0), 60.0), 2),
        "storage_rate_mb_per_min": round(_safe_float(_first_present(roll, ("storage_rate_mb_per_min",), 65.92), 65.92), 2),
        "estimated_roll_storage_gb": round(_safe_float(_first_present(roll, ("estimated_roll_storage_gb",), 0.082), 0.082), 4),
        "timecode_fps": round(_safe_float(_first_present(roll, ("timecode_fps",), 24.0), 24.0), 2),
    }


def synthesize_v238_production_sound_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes PM-FEAT-075 Production Sound, Room Acoustics & BWF iXML state from MasterProductionBible."""
    manifest = getattr(bible, "master_production_sound", None)
    if manifest is None and hasattr(bible, "production_sound"):
        manifest = getattr(bible, "production_sound", None)
    if manifest is None and hasattr(bible, "production_sound_manifest"):
        manifest = getattr(bible, "production_sound_manifest", None)
    if manifest is None:
        try:
            manifest = synthesize_production_sound_manifest(bible)
        except Exception:
            manifest = None

    storytelling_mode = _enum_val(
        _first_present(manifest, ("storytelling_mode",), getattr(bible, "storytelling_mode", "A"))
        if manifest is not None
        else getattr(bible, "storytelling_mode", "A"),
        "A",
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"

    max_rt60_gate = MODE_B_MAX_RT60_SEC if mode_b else MODE_A_MAX_RT60_SEC
    min_dr_gate = MODE_B_MIN_DR_RATIO_DB if mode_b else MODE_A_MIN_DR_RATIO_DB
    max_noise_gate = MODE_B_MAX_NOISE_FLOOR_DBA if mode_b else MODE_A_MAX_NOISE_FLOOR_DBA
    min_snr_gate = MODE_B_MIN_DIALOGUE_SNR_DB if mode_b else MODE_A_MIN_DIALOGUE_SNR_DB
    max_phase_gate = MODE_B_MAX_PHASE_DELAY_MS if mode_b else MODE_A_MAX_PHASE_DELAY_MS

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(_first_present(manifest, ("scene_specs",), []) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "production_sound_spec", None) or getattr(sc, "sound_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for i, sp in enumerate(raw_specs, start=1):
            room = _normalize_room_acoustics(_first_present(sp, ("room_acoustics",), None))
            phase = _normalize_boom_lav_phase(_first_present(sp, ("boom_lav_phase",), None))
            roll = _normalize_sound_roll(_first_present(sp, ("sound_roll",), None), i)
            scenes_payload.append({
                "scene_index": _finite_int(_first_present(sp, ("scene_index",), i), i),
                "room_acoustics": room,
                "boom_lav_phase": phase,
                "sound_roll": roll,
                "clearance_status": _enum_val(_first_present(sp, ("clearance_status",), "cleared"), "cleared"),
                "sound_cleared": _strict_bool(_first_present(sp, ("sound_cleared",), True), default=True),
                "prompt_token": str(_first_present(sp, ("prompt_token",), "")),
                "violations": [str(v) for v in list(_first_present(sp, ("violations",), []) or [])],
            })
    else:
        default_room = _normalize_room_acoustics(None)
        default_phase = _normalize_boom_lav_phase(None)
        default_roll = _normalize_sound_roll(None, 1)
        scenes_payload.append({
            "scene_index": 1,
            "room_acoustics": default_room,
            "boom_lav_phase": default_phase,
            "sound_roll": default_roll,
            "clearance_status": "cleared",
            "sound_cleared": True,
            "prompt_token": "",
            "violations": [],
        })

    max_rt60 = max((s["room_acoustics"]["sabine_eyring_rt60_sec"] for s in scenes_payload), default=0.0)
    min_dr = min((s["boom_lav_phase"]["direct_to_reverb_ratio_db"] for s in scenes_payload), default=0.0)
    max_noise = max((s["room_acoustics"]["composite_noise_floor_dba"] for s in scenes_payload), default=0.0)
    min_snr = min((s["boom_lav_phase"]["dialogue_snr_db"] for s in scenes_payload), default=0.0)
    max_phase = max((s["boom_lav_phase"]["residual_phase_delay_ms"] for s in scenes_payload), default=0.0)
    total_gb = round(sum(s["sound_roll"]["estimated_roll_storage_gb"] for s in scenes_payload), 4)

    all_rt60_ok = bool(scenes_payload) and all(
        s["room_acoustics"]["sabine_eyring_rt60_sec"] <= max_rt60_gate + 1e-9 for s in scenes_payload
    )
    all_snr_ok = bool(scenes_payload) and all(
        s["boom_lav_phase"]["dialogue_snr_db"] >= min_snr_gate - 1e-9 for s in scenes_payload
    )
    all_phase_ok = bool(scenes_payload) and all(
        s["boom_lav_phase"]["residual_phase_delay_ms"] <= max_phase_gate + 1e-9 for s in scenes_payload
    )
    manifest_violations = (
        [str(v) for v in list(_first_present(manifest, ("violations",), []) or [])]
        if manifest is not None
        else []
    )
    default_cleared = (
        bool(scenes_payload)
        and all_rt60_ok
        and all_snr_ok
        and all_phase_ok
        and max_noise <= max_noise_gate + 1e-9
        and min_dr >= min_dr_gate - 1e-9
        and not manifest_violations
    )

    return {
        "production_sound_token": str(
            _first_present(manifest, ("production_sound_token",), "PS-DEFAULT")
            if manifest is not None
            else "PS-DEFAULT"
        ),
        "project_title": str(
            _first_present(manifest, ("project_title",), getattr(bible, "project_title", "Omni Production"))
            if manifest is not None
            else getattr(bible, "project_title", "Omni Production")
        ),
        "domain_archetype": _enum_val(
            _first_present(manifest, ("domain_archetype",), getattr(bible, "domain_archetype", "culinary_asmr"))
            if manifest is not None
            else getattr(bible, "domain_archetype", "culinary_asmr"),
            "culinary_asmr",
        ),
        "storytelling_mode": mode_label,
        "mode_a_max_rt60_sec": MODE_A_MAX_RT60_SEC,
        "mode_b_max_rt60_sec": MODE_B_MAX_RT60_SEC,
        "max_rt60_sec_threshold": max_rt60_gate,
        "mode_a_min_dr_ratio_db": MODE_A_MIN_DR_RATIO_DB,
        "mode_b_min_dr_ratio_db": MODE_B_MIN_DR_RATIO_DB,
        "min_dr_ratio_db_threshold": min_dr_gate,
        "mode_a_max_noise_floor_dba": MODE_A_MAX_NOISE_FLOOR_DBA,
        "mode_b_max_noise_floor_dba": MODE_B_MAX_NOISE_FLOOR_DBA,
        "max_noise_floor_threshold_dba": max_noise_gate,
        "mandatory_adr_noise_ceiling_dba": MANDATORY_ADR_NOISE_CEILING_DBA,
        "mode_a_min_dialogue_snr_db": MODE_A_MIN_DIALOGUE_SNR_DB,
        "mode_b_min_dialogue_snr_db": MODE_B_MIN_DIALOGUE_SNR_DB,
        "min_dialogue_snr_threshold_db": min_snr_gate,
        "mode_a_max_phase_delay_ms": MODE_A_MAX_PHASE_DELAY_MS,
        "mode_b_max_phase_delay_ms": MODE_B_MAX_PHASE_DELAY_MS,
        "max_phase_delay_threshold_ms": max_phase_gate,
        "min_boom_frame_clearance_m": MIN_BOOM_FRAME_CLEARANCE_M,
        "min_key_light_elevation_deg": MIN_KEY_LIGHT_ELEVATION_DEG,
        "min_room_tone_sec": MIN_ROOM_TONE_SEC,
        "speed_of_sound_mps": SPEED_OF_SOUND_MPS,
        "sample_rate_hz": _finite_int(_first_present(manifest, ("sample_rate_hz",), 48000), 48000),
        "total_storage_gb": round(
            _safe_float(_first_present(manifest, ("total_storage_gb",), total_gb), total_gb), 4
        ),
        "max_rt60_sec": round(_safe_float(_first_present(manifest, ("max_rt60_sec",), max_rt60), max_rt60), 3),
        "min_dr_ratio_db": round(_safe_float(_first_present(manifest, ("min_dr_ratio_db",), min_dr), min_dr), 2),
        "max_noise_floor_dba": round(_safe_float(_first_present(manifest, ("max_noise_floor_dba",), max_noise), max_noise), 2),
        "min_dialogue_snr_db": round(_safe_float(_first_present(manifest, ("min_dialogue_snr_db",), min_snr), min_snr), 2),
        "max_phase_delay_ms": round(_safe_float(_first_present(manifest, ("max_phase_delay_ms",), max_phase), max_phase), 3),
        "all_rt60_cleared": _strict_bool(
            _first_present(manifest, ("all_rt60_cleared",), all_rt60_ok) if manifest is not None else all_rt60_ok,
            default=all_rt60_ok,
        ),
        "all_snr_cleared": _strict_bool(
            _first_present(manifest, ("all_snr_cleared",), all_snr_ok) if manifest is not None else all_snr_ok,
            default=all_snr_ok,
        ),
        "all_phase_cleared": _strict_bool(
            _first_present(manifest, ("all_phase_cleared",), all_phase_ok) if manifest is not None else all_phase_ok,
            default=all_phase_ok,
        ),
        "production_sound_cleared": _strict_bool(
            _first_present(manifest, ("production_sound_cleared",), default_cleared)
            if manifest is not None
            else default_cleared,
            default=default_cleared,
        ),
        "open_sound_holds": _finite_int(
            _first_present(manifest, ("open_sound_holds",), len(manifest_violations))
            if manifest is not None
            else len(manifest_violations),
            len(manifest_violations),
        ),
        "clearance_status": _enum_val(
            _first_present(
                manifest,
                ("clearance_status",),
                "cleared" if default_cleared else "acoustic_reverberation_hold",
            )
            if manifest is not None
            else ("cleared" if default_cleared else "acoustic_reverberation_hold"),
            "cleared",
        ),
        "violations": manifest_violations,
        "scenes": scenes_payload,
    }


def _normalize_sightline_spec(sl: Any) -> Dict[str, Any]:
    """Normalizes OpticalSightlineSpec or dict, strictly preserving finite 0.0 values."""
    if sl is None:
        return {
            "indoor_blackout_stage": False,
            "standoff_distance_m": 350.0,
            "threat_focal_length_mm": 400.0,
            "sensor_pixel_pitch_um": 4.0,
            "hostile_gsd_mm_per_px": 3.5,
            "vantage_height_m": 7.0,
            "hero_asset_height_m": 2.4,
            "barrier_offset_m": 20.0,
            "required_hoarding_height_m": 3.0,
            "provided_hoarding_height_m": 4.0,
            "sightline_cleared": True,
        }
    return {
        "indoor_blackout_stage": _strict_bool(_first_present(sl, ("indoor_blackout_stage",), False), default=False),
        "standoff_distance_m": round(_safe_float(_first_present(sl, ("standoff_distance_m",), 350.0), 350.0), 1),
        "threat_focal_length_mm": round(_safe_float(_first_present(sl, ("threat_focal_length_mm",), 400.0), 400.0), 1),
        "sensor_pixel_pitch_um": round(_safe_float(_first_present(sl, ("sensor_pixel_pitch_um",), 4.0), 4.0), 2),
        "hostile_gsd_mm_per_px": round(_safe_float(_first_present(sl, ("hostile_gsd_mm_per_px",), 3.5), 3.5), 3),
        "vantage_height_m": round(_safe_float(_first_present(sl, ("vantage_height_m",), 7.0), 7.0), 2),
        "hero_asset_height_m": round(_safe_float(_first_present(sl, ("hero_asset_height_m",), 2.4), 2.4), 2),
        "barrier_offset_m": round(_safe_float(_first_present(sl, ("barrier_offset_m",), 20.0), 20.0), 2),
        "required_hoarding_height_m": round(_safe_float(_first_present(sl, ("required_hoarding_height_m",), 3.0), 3.0), 3),
        "provided_hoarding_height_m": round(_safe_float(_first_present(sl, ("provided_hoarding_height_m",), 4.0), 4.0), 2),
        "sightline_cleared": _strict_bool(_first_present(sl, ("sightline_cleared",), True), default=True),
    }


def _normalize_watermark_spec(wm: Any) -> Dict[str, Any]:
    """Normalizes ForensicWatermarkSpec or dict, strictly preserving finite 0.0 values."""
    if wm is None:
        return {
            "watermark_method": "session_ab_forensic",
            "payload_bits": 64,
            "spread_factor": 1.0,
            "frame_rate_fps": 24.0,
            "bits_per_frame": 2.0,
            "extraction_window_sec": 1.33,
            "scene_duration_sec": 8.0,
            "perceptual_vmaf_delta": 0.15,
            "watermark_cleared": True,
        }
    return {
        "watermark_method": _enum_val(_first_present(wm, ("watermark_method",), "session_ab_forensic"), "session_ab_forensic"),
        "payload_bits": _finite_int(_first_present(wm, ("payload_bits",), 64), 64),
        "spread_factor": round(_safe_float(_first_present(wm, ("spread_factor",), 1.0), 1.0), 2),
        "frame_rate_fps": round(_safe_float(_first_present(wm, ("frame_rate_fps",), 24.0), 24.0), 2),
        "bits_per_frame": round(_safe_float(_first_present(wm, ("bits_per_frame",), 2.0), 2.0), 2),
        "extraction_window_sec": round(_safe_float(_first_present(wm, ("extraction_window_sec",), 1.33), 1.33), 3),
        "scene_duration_sec": round(_safe_float(_first_present(wm, ("scene_duration_sec",), 8.0), 8.0), 2),
        "perceptual_vmaf_delta": round(_safe_float(_first_present(wm, ("perceptual_vmaf_delta",), 0.15), 0.15), 3),
        "watermark_cleared": _strict_bool(_first_present(wm, ("watermark_cleared",), True), default=True),
    }


def _normalize_access_control(ac: Any, sl_ok: bool = True, wm_ok: bool = True) -> Dict[str, Any]:
    """Normalizes TpnAccessControlSpec or dict with 5-pillar breakdown, preserving 0.0."""
    if ac is None:
        p1 = 20.0 if sl_ok else 0.0
        p2 = 20.0
        p3 = 20.0
        p4 = 20.0 if wm_ok else 0.0
        p5 = 20.0
        tot = p1 + p2 + p3 + p4 + p5
        return {
            "embargo_tier": "tier_2_crew_nda",
            "asset_codename": "PROTOTYPE-ALPHA",
            "prototype_custody_tag": "CUSTODY-TAG-001",
            "air_gapped_vlan": True,
            "aes256_gcm_enabled": True,
            "fips_140_3_validated": True,
            "unauthenticated_public_link": False,
            "total_onset_headcount": 24,
            "nda_signed_count": 24,
            "faraday_sealed_count": 24,
            "nda_seal_coverage_pct": 100.0,
            "tpn_compliance_score": tot,
            "five_pillar_breakdown": {
                "physical_perimeter": p1,
                "digital_vlan": p2,
                "encryption": p3,
                "watermark": p4,
                "nda_faraday": p5,
                "total": tot,
            },
        }

    tier = _enum_val(_first_present(ac, ("embargo_tier",), "tier_2_crew_nda"), "tier_2_crew_nda")
    codename = str(_first_present(ac, ("asset_codename",), "PROTOTYPE-ALPHA"))
    tag = str(_first_present(ac, ("prototype_custody_tag",), "CUSTODY-TAG-001"))
    vlan = _strict_bool(_first_present(ac, ("air_gapped_vlan",), True), default=True)
    aes = _strict_bool(_first_present(ac, ("aes256_gcm_enabled",), True), default=True)
    fips = _strict_bool(_first_present(ac, ("fips_140_3_validated",), True), default=True)
    unauth = _strict_bool(_first_present(ac, ("unauthenticated_public_link",), False), default=False)
    headcount = _finite_int(_first_present(ac, ("total_onset_headcount",), 24), 24)
    nda_count = _finite_int(_first_present(ac, ("nda_signed_count",), 24), 24)
    faraday_count = _finite_int(_first_present(ac, ("faraday_sealed_count",), 24), 24)
    coverage = round(_safe_float(_first_present(ac, ("nda_seal_coverage_pct",), 100.0), 100.0), 1)

    p1 = 20.0 if sl_ok else 0.0
    if unauth:
        p2 = 0.0
    elif vlan:
        p2 = 20.0
    else:
        p2 = 10.0

    if aes and fips:
        p3 = 20.0
    elif aes:
        p3 = 12.0
    else:
        p3 = 0.0

    p4 = 20.0 if wm_ok else 0.0
    tag_ok = bool(tag.strip())
    p5 = (max(0.0, min(100.0, coverage)) / 100.0) * (20.0 if tag_ok else 10.0)
    score = round(_safe_float(_first_present(ac, ("tpn_compliance_score",), p1 + p2 + p3 + p4 + p5), p1 + p2 + p3 + p4 + p5), 1)

    return {
        "embargo_tier": tier,
        "asset_codename": codename,
        "prototype_custody_tag": tag,
        "air_gapped_vlan": vlan,
        "aes256_gcm_enabled": aes,
        "fips_140_3_validated": fips,
        "unauthenticated_public_link": unauth,
        "total_onset_headcount": headcount,
        "nda_signed_count": nda_count,
        "faraday_sealed_count": faraday_count,
        "nda_seal_coverage_pct": coverage,
        "tpn_compliance_score": score,
        "five_pillar_breakdown": {
            "physical_perimeter": p1,
            "digital_vlan": p2,
            "encryption": p3,
            "watermark": p4,
            "nda_faraday": p5,
            "total": score,
        },
    }


def synthesize_v238_content_security_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes PM-FEAT-076 MPA TPN Content Security & Optical Sightline state from MasterProductionBible."""
    manifest = getattr(bible, "master_content_security", None)
    if manifest is None and hasattr(bible, "content_security"):
        manifest = getattr(bible, "content_security", None)
    if manifest is None and hasattr(bible, "content_security_manifest"):
        manifest = getattr(bible, "content_security_manifest", None)
    if manifest is None:
        try:
            manifest = synthesize_content_security_manifest(bible)
        except Exception:
            manifest = None

    storytelling_mode = _enum_val(
        _first_present(manifest, ("storytelling_mode",), getattr(bible, "storytelling_mode", "A"))
        if manifest is not None
        else getattr(bible, "storytelling_mode", "A"),
        "A",
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"

    min_gsd_gate = MODE_B_MIN_SIGHTLINE_GSD_MM if mode_b else MODE_A_MIN_SIGHTLINE_GSD_MM
    max_vmaf_gate = MODE_B_MAX_VMAF_DELTA if mode_b else MODE_A_MAX_VMAF_DELTA
    min_tpn_gate = MODE_B_MIN_TPN_SCORE if mode_b else MODE_A_MIN_TPN_SCORE

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(_first_present(manifest, ("scene_specs",), []) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "content_security_spec", None) or getattr(sc, "security_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for i, sp in enumerate(raw_specs, start=1):
            sl = _normalize_sightline_spec(_first_present(sp, ("sightline_spec",), None))
            wm = _normalize_watermark_spec(_first_present(sp, ("watermark_spec",), None))
            ac = _normalize_access_control(
                _first_present(sp, ("access_control",), None),
                sl_ok=sl["sightline_cleared"],
                wm_ok=wm["watermark_cleared"],
            )
            scenes_payload.append({
                "scene_index": _finite_int(_first_present(sp, ("scene_index",), i), i),
                "sightline_spec": sl,
                "watermark_spec": wm,
                "access_control": ac,
                "clearance_status": _enum_val(_first_present(sp, ("clearance_status",), "cleared"), "cleared"),
                "security_cleared": _strict_bool(_first_present(sp, ("security_cleared",), True), default=True),
                "prompt_token": str(_first_present(sp, ("prompt_token",), "")),
                "violations": [str(v) for v in list(_first_present(sp, ("violations",), []) or [])],
            })
    else:
        default_sl = _normalize_sightline_spec(None)
        default_wm = _normalize_watermark_spec(None)
        default_ac = _normalize_access_control(None, True, True)
        scenes_payload.append({
            "scene_index": 1,
            "sightline_spec": default_sl,
            "watermark_spec": default_wm,
            "access_control": default_ac,
            "clearance_status": "cleared",
            "security_cleared": True,
            "prompt_token": "",
            "violations": [],
        })

    min_gsd = min((s["sightline_spec"]["hostile_gsd_mm_per_px"] for s in scenes_payload), default=0.0)
    max_wm_sec = max((s["watermark_spec"]["extraction_window_sec"] for s in scenes_payload), default=0.0)
    max_vmaf = max((s["watermark_spec"]["perceptual_vmaf_delta"] for s in scenes_payload), default=0.0)
    min_score = min((s["access_control"]["tpn_compliance_score"] for s in scenes_payload), default=0.0)
    min_cov = min((s["access_control"]["nda_seal_coverage_pct"] for s in scenes_payload), default=0.0)

    all_sl_ok = bool(scenes_payload) and all(s["sightline_spec"]["sightline_cleared"] for s in scenes_payload)
    all_wm_ok = bool(scenes_payload) and all(s["watermark_spec"]["watermark_cleared"] for s in scenes_payload)
    all_ac_ok = bool(scenes_payload) and all(
        s["access_control"]["tpn_compliance_score"] >= min_tpn_gate - 1e-9 for s in scenes_payload
    )
    manifest_violations = (
        [str(v) for v in list(_first_present(manifest, ("violations",), []) or [])]
        if manifest is not None
        else []
    )
    default_cleared = (
        bool(scenes_payload)
        and all_sl_ok
        and all_wm_ok
        and all_ac_ok
        and min_gsd >= min_gsd_gate - 1e-9
        and max_wm_sec <= MAX_WM_EXTRACT_WINDOW_SEC + 1e-9
        and max_vmaf <= max_vmaf_gate + 1e-9
        and not manifest_violations
    )

    return {
        "content_security_token": str(
            _first_present(manifest, ("content_security_token",), "CS-DEFAULT")
            if manifest is not None
            else "CS-DEFAULT"
        ),
        "project_title": str(
            _first_present(manifest, ("project_title",), getattr(bible, "project_title", "Omni Production"))
            if manifest is not None
            else getattr(bible, "project_title", "Omni Production")
        ),
        "domain_archetype": _enum_val(
            _first_present(manifest, ("domain_archetype",), getattr(bible, "domain_archetype", "automotive_robotics"))
            if manifest is not None
            else getattr(bible, "domain_archetype", "automotive_robotics"),
            "automotive_robotics",
        ),
        "storytelling_mode": mode_label,
        "embargo_tier": _enum_val(
            _first_present(manifest, ("embargo_tier",), scenes_payload[0]["access_control"]["embargo_tier"]),
            "tier_2_crew_nda",
        ),
        "mode_a_min_sightline_gsd_mm": MODE_A_MIN_SIGHTLINE_GSD_MM,
        "mode_b_min_sightline_gsd_mm": MODE_B_MIN_SIGHTLINE_GSD_MM,
        "min_sightline_gsd_threshold_mm": min_gsd_gate,
        "hoarding_safety_margin_m": HOARDING_SAFETY_MARGIN_M,
        "max_wm_extract_window_sec": MAX_WM_EXTRACT_WINDOW_SEC,
        "mode_a_max_vmaf_delta": MODE_A_MAX_VMAF_DELTA,
        "mode_b_max_vmaf_delta": MODE_B_MAX_VMAF_DELTA,
        "max_vmaf_delta_threshold": max_vmaf_gate,
        "mode_a_min_tpn_score": MODE_A_MIN_TPN_SCORE,
        "mode_b_min_tpn_score": MODE_B_MIN_TPN_SCORE,
        "min_tpn_score_threshold": min_tpn_gate,
        "min_sightline_gsd_mm": round(_safe_float(_first_present(manifest, ("min_sightline_gsd_mm",), min_gsd), min_gsd), 3),
        "max_wm_extract_sec": round(_safe_float(_first_present(manifest, ("max_wm_extract_sec",), max_wm_sec), max_wm_sec), 3),
        "max_vmaf_delta": round(_safe_float(_first_present(manifest, ("max_vmaf_delta",), max_vmaf), max_vmaf), 3),
        "min_tpn_compliance_score": round(_safe_float(_first_present(manifest, ("min_tpn_compliance_score",), min_score), min_score), 1),
        "min_nda_seal_coverage_pct": round(_safe_float(_first_present(manifest, ("min_nda_seal_coverage_pct",), min_cov), min_cov), 1),
        "all_sightlines_cleared": _strict_bool(
            _first_present(manifest, ("all_sightlines_cleared",), all_sl_ok) if manifest is not None else all_sl_ok,
            default=all_sl_ok,
        ),
        "all_watermarks_cleared": _strict_bool(
            _first_present(manifest, ("all_watermarks_cleared",), all_wm_ok) if manifest is not None else all_wm_ok,
            default=all_wm_ok,
        ),
        "all_access_controls_cleared": _strict_bool(
            _first_present(manifest, ("all_access_controls_cleared",), all_ac_ok) if manifest is not None else all_ac_ok,
            default=all_ac_ok,
        ),
        "content_security_cleared": _strict_bool(
            _first_present(manifest, ("content_security_cleared",), default_cleared)
            if manifest is not None
            else default_cleared,
            default=default_cleared,
        ),
        "open_security_holds": _finite_int(
            _first_present(manifest, ("open_security_holds",), len(manifest_violations))
            if manifest is not None
            else len(manifest_violations),
            len(manifest_violations),
        ),
        "clearance_status": _enum_val(
            _first_present(
                manifest,
                ("clearance_status",),
                "cleared" if default_cleared else "sightline_exposure_hold",
            )
            if manifest is not None
            else ("cleared" if default_cleared else "sightline_exposure_hold"),
            "cleared",
        ),
        "violations": manifest_violations,
        "scenes": scenes_payload,
    }


def build_v238_hud_css() -> str:
    """Returns CSS styles for Production Sound HUD and Content Security TPN HUD."""
    return """
    /* V238 Production Sound & Content Security TPN HUD CSS */
    #modal-production-sound, #modal-content-security-tpn {
      display: none; position: fixed; z-index: 10058; left: 0; top: 0; width: 100%; height: 100%;
      background-color: rgba(8, 10, 16, 0.88); backdrop-filter: blur(10px);
    }
    #modal-production-sound.open, #modal-content-security-tpn.open {
      display: flex; align-items: center; justify-content: center;
    }
    .v238-dialog {
      background: #12151f; color: #f1f5f9; padding: 22px 24px; border-radius: 10px;
      border: 1px solid #2a3347; width: min(960px, 92vw); max-height: 88vh; overflow: auto;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65);
    }
    .v238-dialog:focus-visible, .v238-btn:focus-visible, .v238-scene-select:focus-visible {
      outline: 2px solid #38bdf8; outline-offset: 2px;
    }
    .v238-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      border-bottom: 1px solid #243045; padding-bottom: 12px; margin-bottom: 14px;
    }
    .v238-title { margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.03em; color: #f8fafc; }
    .v238-meta-row {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; font-size: 12px;
      font-family: var(--font-mono, monospace);
    }
    .v238-pill {
      padding: 4px 10px; border-radius: 999px; background: #1e293b; border: 1px solid #334155;
      color: #e2e8f0;
    }
    .v238-pill.ok { border-color: #10b981; color: #6ee7b7; }
    .v238-pill.warn { border-color: #ef4444; color: #fca5a5; }
    .v238-svg-wrap {
      background: #0b0e15; border: 1px solid #1f2937; border-radius: 8px; padding: 12px;
      margin-bottom: 14px; overflow-x: auto;
    }
    .v238-actions {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    }
    .v238-btn {
      background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 6px 12px; font-size: 12px; cursor: pointer; font-family: var(--font-mono, monospace);
    }
    .v238-btn:hover { background: #334155; border-color: #38bdf8; }
    .v238-scene-select {
      background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 5px 10px; font-size: 12px; font-family: var(--font-mono, monospace);
    }
    .v238-live-status {
      margin-top: 8px; font-size: 11px; color: #94a3b8; font-family: var(--font-mono, monospace);
      min-height: 16px;
    }
    """


def build_v238_hud_html(
    bible_or_ps: Any,
    cs_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds WCAG 2.2 AA HTML markup for Production Sound HUD and Content Security TPN HUD modals."""
    if isinstance(bible_or_ps, dict) and cs_state is not None:
        ps_state = bible_or_ps
        sec_state = cs_state
    else:
        ps_state = synthesize_v238_production_sound_state(bible_or_ps)
        sec_state = synthesize_v238_content_security_state(bible_or_ps)

    # Production sound interpolation
    ps_tok = html_escape(str(ps_state.get("production_sound_token", "")), quote=True)
    ps_status = html_escape(str(ps_state.get("clearance_status", "unverified")), quote=True)
    ps_ok = _strict_bool(ps_state.get("production_sound_cleared", False), default=False) and not (ps_state.get("violations") or [])
    ps_cls = "ok" if ps_ok else "warn"
    ps_rt60 = _safe_float(ps_state.get("max_rt60_sec", 0.0), 0.0)
    ps_rt60_cls = "ok" if ps_state.get("all_rt60_cleared", False) else "warn"
    ps_dr = _safe_float(ps_state.get("min_dr_ratio_db", 0.0), 0.0)
    ps_noise = _safe_float(ps_state.get("max_noise_floor_dba", 0.0), 0.0)
    ps_snr = _safe_float(ps_state.get("min_dialogue_snr_db", 0.0), 0.0)
    ps_snr_cls = "ok" if ps_state.get("all_snr_cleared", False) else "warn"
    ps_phase = _safe_float(ps_state.get("max_phase_delay_ms", 0.0), 0.0)
    ps_phase_cls = "ok" if ps_state.get("all_phase_cleared", False) else "warn"
    ps_gb = _safe_float(ps_state.get("total_storage_gb", 0.0), 0.0)
    ps_mode = html_escape(str(ps_state.get("storytelling_mode", "A")), quote=True)

    # Content security interpolation
    cs_tok = html_escape(str(sec_state.get("content_security_token", "")), quote=True)
    cs_status = html_escape(str(sec_state.get("clearance_status", "unverified")), quote=True)
    cs_ok = _strict_bool(sec_state.get("content_security_cleared", False), default=False) and not (sec_state.get("violations") or [])
    cs_cls = "ok" if cs_ok else "warn"
    cs_tier = html_escape(str(sec_state.get("embargo_tier", "tier_2_crew_nda")), quote=True)
    cs_gsd = _safe_float(sec_state.get("min_sightline_gsd_mm", 0.0), 0.0)
    cs_sl_cls = "ok" if sec_state.get("all_sightlines_cleared", False) else "warn"
    cs_wm_sec = _safe_float(sec_state.get("max_wm_extract_sec", 0.0), 0.0)
    cs_vmaf = _safe_float(sec_state.get("max_vmaf_delta", 0.0), 0.0)
    cs_wm_cls = "ok" if sec_state.get("all_watermarks_cleared", False) else "warn"
    cs_score = _safe_float(sec_state.get("min_tpn_compliance_score", 0.0), 0.0)
    cs_ac_cls = "ok" if sec_state.get("all_access_controls_cleared", False) else "warn"
    cs_cov = _safe_float(sec_state.get("min_nda_seal_coverage_pct", 0.0), 0.0)
    cs_mode = html_escape(str(sec_state.get("storytelling_mode", "A")), quote=True)

    ps_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_index", i), i)}">Scene {_finite_int(sc.get("scene_index", i), i)} '
        f'({html_escape(str((sc.get("room_acoustics") or {}).get("room_name", "")), quote=True)} · RT60 {_safe_float((sc.get("room_acoustics") or {}).get("sabine_eyring_rt60_sec", 0.0), 0.0):.2f}s)</option>'
        for i, sc in enumerate(ps_state.get("scenes", []) or [], start=1)
    )
    cs_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_index", i), i)}">Scene {_finite_int(sc.get("scene_index", i), i)} '
        f'({html_escape(str((sc.get("access_control") or {}).get("asset_codename", "")), quote=True)} · GSD {_safe_float((sc.get("sightline_spec") or {}).get("hostile_gsd_mm_per_px", 0.0), 0.0):.2f} mm/px)</option>'
        for i, sc in enumerate(sec_state.get("scenes", []) or [], start=1)
    )

    return f"""
    <!-- Production Sound Mixing, Room Acoustics & BWF Sound-Roll HUD (PM-FEAT-075) -->
    <div id="modal-production-sound" role="dialog" aria-modal="true" aria-labelledby="v238-ps-title" aria-hidden="true" tabindex="-1">
      <div class="v238-dialog" role="document" tabindex="0">
        <div class="v238-header">
          <h2 id="v238-ps-title" class="v238-title">Production Sound Mixing &amp; Room Acoustics HUD [Alt+Shift+F1]</h2>
          <button type="button" class="v238-btn" onclick="closeAllV238HUDs(true)" aria-label="Close Production Sound HUD">Close</button>
        </div>
        <div class="v238-meta-row">
          <span class="v238-pill {ps_cls}">Status: {ps_status}</span>
          <span class="v238-pill">Token: {ps_tok}</span>
          <span class="v238-pill">Mode: {ps_mode}</span>
          <span class="v238-pill {ps_rt60_cls}">Max RT60: {ps_rt60:.3f} s</span>
          <span class="v238-pill">Min D/R: {ps_dr:.1f} dB</span>
          <span class="v238-pill">Max Noise: {ps_noise:.1f} dBA</span>
          <span class="v238-pill {ps_snr_cls}">Min SNR: {ps_snr:.1f} dB</span>
          <span class="v238-pill {ps_phase_cls}">Max Phase: {ps_phase:.3f} ms</span>
          <span class="v238-pill">Storage: {ps_gb:.3f} GB</span>
        </div>
        <div class="v238-svg-wrap">
          <svg id="production-sound-acoustics-svg" viewBox="0 0 760 260" width="100%" height="260" role="img" aria-label="Sabine-Eyring RT60 Ceiling Bar, Critical Distance and D/R Ratio Indicator, Composite Noise Floor dBA vs Dialogue SNR Gauge, and Boom/Lav Phase Delay with Comb-Filter Notch Readout"></svg>
        </div>
        <div class="v238-actions">
          <label for="v238-ps-scene-select">Scene:
            <select id="v238-ps-scene-select" class="v238-scene-select" onchange="renderV238ProductionSoundSVG(parseInt(this.value, 10))">{ps_opts}</select>
          </label>
          <div>
            <button type="button" class="v238-btn" onclick="window.downloadV238ProductionSoundCSV()">Download Sound CSV</button>
            <button type="button" class="v238-btn" onclick="window.downloadV238ProductionSoundJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v238-ps-live-status" class="v238-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>

    <!-- MPA TPN Content Security & Sightline Perimeter HUD (PM-FEAT-076) -->
    <div id="modal-content-security-tpn" role="dialog" aria-modal="true" aria-labelledby="v238-cs-title" aria-hidden="true" tabindex="-1">
      <div class="v238-dialog" role="document" tabindex="0">
        <div class="v238-header">
          <h2 id="v238-cs-title" class="v238-title">MPA TPN Content Security &amp; Sightline Perimeter HUD [Alt+Shift+F2]</h2>
          <button type="button" class="v238-btn" onclick="closeAllV238HUDs(true)" aria-label="Close Content Security HUD">Close</button>
        </div>
        <div class="v238-meta-row">
          <span class="v238-pill {cs_cls}">Status: {cs_status}</span>
          <span class="v238-pill">Token: {cs_tok}</span>
          <span class="v238-pill">Tier: {cs_tier}</span>
          <span class="v238-pill">Mode: {cs_mode}</span>
          <span class="v238-pill {cs_sl_cls}">Min GSD: {cs_gsd:.2f} mm/px</span>
          <span class="v238-pill {cs_wm_cls}">Extraction: {cs_wm_sec:.2f} s</span>
          <span class="v238-pill {cs_wm_cls}">&Delta;VMAF: {cs_vmaf:.3f}</span>
          <span class="v238-pill {cs_ac_cls}">TPN Score: {cs_score:.1f} / 100</span>
          <span class="v238-pill">NDA Seal: {cs_cov:.0f}%</span>
        </div>
        <div class="v238-svg-wrap">
          <svg id="content-security-tpn-svg" viewBox="0 0 760 260" width="100%" height="260" role="img" aria-label="Telephoto Sightline Elevation and Hoarding Barrier Ray Geometry, Hostile GSD mm/px, Forensic Watermark Extraction Window and Delta-VMAF Gauge, and 5-Pillar MPA TPN Compliance Score Chart"></svg>
        </div>
        <div class="v238-actions">
          <label for="v238-cs-scene-select">Scene:
            <select id="v238-cs-scene-select" class="v238-scene-select" onchange="renderV238ContentSecuritySVG(parseInt(this.value, 10))">{cs_opts}</select>
          </label>
          <div>
            <button type="button" class="v238-btn" onclick="window.downloadV238ContentSecurityCSV()">Download Security CSV</button>
            <button type="button" class="v238-btn" onclick="window.downloadV238ContentSecurityJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v238-cs-live-status" class="v238-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>
    """


def build_v238_hud_js(ps_state: Dict[str, Any], sec_state: Dict[str, Any]) -> str:
    """Builds interactive JavaScript logic for Production Sound HUD and Content Security TPN HUD."""
    js_template = r"""
    // V238 Production Sound & Content Security TPN Interactive HUD Engine
    window.v238ProductionSoundData = __PRODUCTION_SOUND_JSON__;
    window.v238ContentSecurityData = __CONTENT_SECURITY_JSON__;
    window.v238AppVersion = __APP_VERSION__;
    window.v238ActiveScene = 1;
    window.v238ProductionSoundOpen = false;
    window.v238ContentSecurityOpen = false;
    window.v238LastFocus = null;

    function _v238Num(val, fallback) {
      const fb = typeof fallback === 'number' && Number.isFinite(fallback) ? fallback : 0.0;
      return typeof val === 'number' && Number.isFinite(val) ? val : fb;
    }

    function _v238Esc(str) {
      return String(str == null ? '' : str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function _v238IsModeB(modeStr) {
      const s = String(modeStr || 'A').trim().toUpperCase();
      return /^(?:MODE[\s_-]*B(?=[^a-zA-Z0-9]|$)|B(?=[^a-zA-Z0-9]|$))|(?:\b|_)(?:CONTINUOUS|EXTENSION|ONER)(?:\b|_)/.test(s);
    }

    function _v238IsInsideV238Modal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(el.closest('#modal-production-sound') || el.closest('#modal-content-security-tpn'));
    }

    function _v238IsInsideAnyModal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(_v238IsInsideV238Modal(el) || el.closest('[role="dialog"]'));
    }

    function _v238IsUsableFocusTarget(el) {
      return Boolean(
        el &&
        el !== document.body &&
        el !== document.documentElement &&
        typeof el.focus === 'function' &&
        document.contains(el) &&
        !_v238IsInsideAnyModal(el)
      );
    }

    function _v238CaptureOpenerFocus(fallbackBtnId) {
      const active = document.activeElement;
      if (_v238IsUsableFocusTarget(active)) {
        window.v238LastFocus = active;
        return;
      }
      if (_v238IsUsableFocusTarget(window.v238LastFocus)) {
        return;
      }
      if (fallbackBtnId) {
        const fb = document.getElementById(fallbackBtnId);
        if (_v238IsUsableFocusTarget(fb)) {
          window.v238LastFocus = fb;
        }
      }
    }

    function _v238RestoreOpenerFocus(fallbackBtnId) {
      let target = window.v238LastFocus;
      window.v238LastFocus = null;
      if (!_v238IsUsableFocusTarget(target) && fallbackBtnId) {
        const fb = document.getElementById(fallbackBtnId);
        if (_v238IsUsableFocusTarget(fb)) {
          target = fb;
        }
      }
      if (_v238IsUsableFocusTarget(target)) {
        try { target.focus(); } catch (_) {}
      }
    }

    function _v238SyncLauncherBtn(btnId, isOpen) {
      const btn = document.getElementById(btnId);
      if (!btn) return;
      btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      if (isOpen) btn.classList.add('active');
      else btn.classList.remove('active');
    }

    function _v238Announce(elId, msg) {
      const el = document.getElementById(elId);
      if (el) el.textContent = msg;
    }

    function _v238Notify(msg, liveElId) {
      if (liveElId) _v238Announce(liveElId, msg);
      if (typeof window.showToast === 'function') {
        window.showToast(msg);
      } else {
        const toast = document.createElement('div');
        toast.className = 'cinema-toast';
        toast.textContent = msg;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 2200);
      }
    }

    function renderV238ProductionSoundSVG(sceneIdx) {
      const svg = document.getElementById('production-sound-acoustics-svg');
      if (!svg) return;
      const manifest = window.v238ProductionSoundData || {};
      const scenes = manifest.scenes || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="130" fill="#94a3b8" font-size="13">No production sound scenes configured</text>';
        return;
      }

      const modeStr = String(manifest.storytelling_mode || 'A').trim().toUpperCase();
      const isModeB = _v238IsModeB(modeStr);
      const modeARt60 = _v238Num(manifest.mode_a_max_rt60_sec, 0.85);
      const modeBRt60 = _v238Num(manifest.mode_b_max_rt60_sec, 0.65);
      const activeRt60Gate = _v238Num(manifest.max_rt60_sec_threshold, isModeB ? modeBRt60 : modeARt60);

      const modeADr = _v238Num(manifest.mode_a_min_dr_ratio_db, 0.0);
      const modeBDr = _v238Num(manifest.mode_b_min_dr_ratio_db, 3.0);
      const activeDrGate = _v238Num(manifest.min_dr_ratio_db_threshold, isModeB ? modeBDr : modeADr);

      const modeANoise = _v238Num(manifest.mode_a_max_noise_floor_dba, 38.0);
      const modeBNoise = _v238Num(manifest.mode_b_max_noise_floor_dba, 34.0);
      const activeNoiseGate = _v238Num(manifest.max_noise_floor_threshold_dba, isModeB ? modeBNoise : modeANoise);
      const adrCeiling = _v238Num(manifest.mandatory_adr_noise_ceiling_dba, 52.0);

      const modeASnr = _v238Num(manifest.mode_a_min_dialogue_snr_db, 24.0);
      const modeBSnr = _v238Num(manifest.mode_b_min_dialogue_snr_db, 28.0);
      const activeSnrGate = _v238Num(manifest.min_dialogue_snr_threshold_db, isModeB ? modeBSnr : modeASnr);

      const modeAPhase = _v238Num(manifest.mode_a_max_phase_delay_ms, 1.50);
      const modeBPhase = _v238Num(manifest.mode_b_max_phase_delay_ms, 0.50);
      const activePhaseGate = _v238Num(manifest.max_phase_delay_threshold_ms, isModeB ? modeBPhase : modeAPhase);

      const room = sc.room_acoustics || {};
      const phase = sc.boom_lav_phase || {};
      const roll = sc.sound_roll || {};
      const violations = Array.isArray(sc.violations) ? sc.violations : [];

      const rt60 = _v238Num(room.sabine_eyring_rt60_sec, 0.52);
      const volM3 = _v238Num(room.room_volume_m3, 4500.0);
      const absCoeff = _v238Num(room.avg_absorption_coeff, 0.35);
      const dcM = _v238Num(room.critical_distance_m, 8.4);
      const noiseDba = _v238Num(room.composite_noise_floor_dba, 24.5);
      const drDb = _v238Num(phase.direct_to_reverb_ratio_db, 12.5);
      const snrDb = _v238Num(phase.dialogue_snr_db, 40.5);
      const rawDelay = _v238Num(phase.raw_phase_delay_ms, 2.19);
      const compDelay = _v238Num(phase.delay_compensation_ms, 2.19);
      const resDelay = _v238Num(phase.residual_phase_delay_ms, 0.0);
      const combHz = _v238Num(phase.first_comb_notch_hz, 228.8);
      const boomDist = _v238Num(phase.boom_distance_m, 0.95);
      const lavDist = _v238Num(phase.lav_distance_m, 0.20);
      const qFactor = _v238Num(phase.directivity_factor_q, 4.5);
      const polar = String(phase.mic_polar_pattern || 'short_shotgun');

      const rt60Ok = rt60 <= activeRt60Gate + 1e-9;
      const drOk = drDb >= activeDrGate - 1e-9;
      const noiseOk = noiseDba <= activeNoiseGate + 1e-9;
      const snrOk = snrDb >= activeSnrGate - 1e-9;
      const phaseOk = Boolean(phase.automix_isolated) || (resDelay <= activePhaseGate + 1e-9);
      const cleared = String(sc.clearance_status || '').toLowerCase() === 'cleared' && rt60Ok && drOk && noiseOk && snrOk && phaseOk && violations.length === 0;
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Panel 1: RT60 Sabine-Eyring vs Ceiling Bar (x=24..190, w=166)
      const p1X = 24;
      const p1W = 166;
      const rtMax = Math.max(1.4, rt60 * 1.25);
      const rtBarW = Math.min(p1W, Math.max(4, Math.round((Math.max(0, rt60) / rtMax) * p1W)));
      const rtGateX = p1X + Math.min(p1W, Math.round((activeRt60Gate / rtMax) * p1W));
      const rtCol = rt60Ok ? '#10b981' : '#ef4444';

      // Panel 2: Critical Distance Dc & D/R Ratio (x=206..372, w=166)
      const p2X = 206;
      const p2W = 166;
      const drClamped = Math.min(30.0, Math.max(-10.0, drDb));
      const drBarW = Math.min(p2W, Math.max(4, Math.round(((drClamped + 10.0) / 40.0) * p2W)));
      const drGateX = p2X + Math.min(p2W, Math.round(((activeDrGate + 10.0) / 40.0) * p2W));
      const drCol = drOk ? '#38bdf8' : '#ef4444';

      // Panel 3: Composite Noise Floor dBA & Dialogue SNR (x=388..554, w=166)
      const p3X = 388;
      const p3W = 166;
      const nMax = 60.0;
      const nBarW = Math.min(p3W, Math.max(4, Math.round((Math.max(0, noiseDba) / nMax) * p3W)));
      const isAdrHold = Boolean(room.dialogue_active) && noiseDba > 52.0 && !Boolean(room.adr_fallback_signed_off);
      const nGateX = p3X + Math.min(p3W, Math.round((activeNoiseGate / nMax) * p3W));
      const nAdrX = p3X + Math.min(p3W, Math.round((adrCeiling / nMax) * p3W));
      const nCol = noiseOk ? '#10b981' : (isAdrHold ? '#ef4444' : '#f59e0b');

      // Panel 4: Boom/Lav Phase Delay & Comb Notch (x=570..736, w=166)
      const p4X = 570;
      const p4W = 166;
      const phMax = Math.max(3.0, rawDelay * 1.1);
      const resBarW = Math.min(p4W, Math.max(4, Math.round((Math.max(0, resDelay) / phMax) * p4W)));
      const phGateX = p4X + Math.min(p4W, Math.round((activePhaseGate / phMax) * p4W));
      const phCol = phaseOk ? '#10b981' : '#ef4444';

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="260" fill="#0b0e15"/>' +
        '<text x="24" y="24" fill="#38bdf8" font-size="12" font-family="monospace">SCENE ' + _v238Esc(sc.scene_index) + ' | MODE ' + _v238Esc(modeStr) + ' | ROOM: ' + _v238Esc(room.room_name).toUpperCase() + ' (' + volM3.toFixed(0) + 'm&sup3;) | BWF ' + _v238Esc(roll.recorder_format) + '</text>' +
        '<rect x="598" y="8" width="138" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="667" y="24" text-anchor="middle" fill="' + badgeColor + '" font-size="10.5" font-family="monospace">' + _v238Esc(sc.clearance_status) + '</text>' +

        // Panel 1: RT60 vs Ceiling Bar
        '<text x="' + p1X + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">RT60: ' + rt60.toFixed(3) + ' s</text>' +
        '<rect x="' + p1X + '" y="58" width="' + p1W + '" height="18" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + p1X + '" y="58" width="' + rtBarW + '" height="18" rx="3" fill="' + rtCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + rtGateX + '" y1="54" x2="' + rtGateX + '" y2="80" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +
        '<text x="' + p1X + '" y="94" fill="#94a3b8" font-size="9" font-family="monospace">Ceil: &le;' + activeRt60Gate.toFixed(2) + 's | &alpha;=' + absCoeff.toFixed(2) + '</text>' +
        '<rect x="' + p1X + '" y="104" width="' + p1W + '" height="142" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p1X + 8) + '" y="124" fill="#38bdf8" font-size="9.5" font-family="monospace">ROOM ACOUSTICS</text>' +
        '<text x="' + (p1X + 8) + '" y="146" fill="#cbd5e1" font-size="9" font-family="monospace">Volume: ' + volM3.toFixed(0) + ' m&sup3;</text>' +
        '<text x="' + (p1X + 8) + '" y="164" fill="#cbd5e1" font-size="9" font-family="monospace">Area: ' + _v238Num(room.surface_area_m2, 2200).toFixed(0) + ' m&sup2;</text>' +
        '<text x="' + (p1X + 8) + '" y="182" fill="#cbd5e1" font-size="9" font-family="monospace">Sabine: ' + rt60.toFixed(3) + ' s</text>' +
        '<text x="' + (p1X + 8) + '" y="200" fill="#cbd5e1" font-size="9" font-family="monospace">Dialogue: ' + (room.dialogue_active ? 'ACTIVE' : 'MUTE') + '</text>' +
        '<text x="' + (p1X + 8) + '" y="218" fill="' + (room.adr_fallback_signed_off ? '#f59e0b' : '#94a3b8') + '" font-size="9" font-family="monospace">ADR Fallback: ' + (room.adr_fallback_signed_off ? 'SIGNED' : 'NONE') + '</text>' +
        '<text x="' + (p1X + 8) + '" y="236" fill="' + (rt60Ok ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">RT60 Status: ' + (rt60Ok ? 'PASS' : 'HOLD') + '</text>' +

        // Panel 2: Critical Distance & D/R Ratio
        '<text x="' + p2X + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">D/R: ' + drDb.toFixed(1) + ' dB | Dc: ' + dcM.toFixed(1) + 'm</text>' +
        '<rect x="' + p2X + '" y="58" width="' + p2W + '" height="18" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + p2X + '" y="58" width="' + drBarW + '" height="18" rx="3" fill="' + drCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + drGateX + '" y1="54" x2="' + drGateX + '" y2="80" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +
        '<text x="' + p2X + '" y="94" fill="#94a3b8" font-size="9" font-family="monospace">Gate: &ge;' + activeDrGate.toFixed(0) + 'dB | Q=' + qFactor.toFixed(1) + ' (' + _v238Esc(polar) + ')</text>' +
        '<rect x="' + p2X + '" y="104" width="' + p2W + '" height="142" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p2X + 8) + '" y="124" fill="#38bdf8" font-size="9.5" font-family="monospace">MIC DIRECTIVITY</text>' +
        '<text x="' + (p2X + 8) + '" y="146" fill="#cbd5e1" font-size="9" font-family="monospace">Boom Mic: ' + _v238Esc(String(phase.primary_boom_mic || '').slice(0, 18)) + '</text>' +
        '<text x="' + (p2X + 8) + '" y="164" fill="#cbd5e1" font-size="9" font-family="monospace">Boom Dist: ' + boomDist.toFixed(2) + ' m</text>' +
        '<text x="' + (p2X + 8) + '" y="182" fill="#cbd5e1" font-size="9" font-family="monospace">Lav Mic: ' + _v238Esc(String(phase.lav_mic_model || '').slice(0, 18)) + '</text>' +
        '<text x="' + (p2X + 8) + '" y="200" fill="#cbd5e1" font-size="9" font-family="monospace">Lav Dist: ' + lavDist.toFixed(2) + ' m</text>' +
        '<text x="' + (p2X + 8) + '" y="218" fill="' + (boomDist <= dcM ? '#10b981' : '#f59e0b') + '" font-size="9" font-family="monospace">In Direct Field: ' + (boomDist <= dcM ? 'YES' : 'REVERBERANT') + '</text>' +
        '<text x="' + (p2X + 8) + '" y="236" fill="' + (drOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">D/R Ratio: ' + (drOk ? 'PASS' : 'WARN') + '</text>' +

        // Panel 3: Composite Noise Floor & Dialogue SNR
        '<text x="' + p3X + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">Noise: ' + noiseDba.toFixed(1) + ' dBA | SNR: ' + snrDb.toFixed(1) + ' dB</text>' +
        '<rect x="' + p3X + '" y="58" width="' + p3W + '" height="18" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + p3X + '" y="58" width="' + nBarW + '" height="18" rx="3" fill="' + nCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + nGateX + '" y1="54" x2="' + nGateX + '" y2="80" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +
        '<line x1="' + nAdrX + '" y1="54" x2="' + nAdrX + '" y2="80" stroke="#ef4444" stroke-width="2"/>' +
        '<text x="' + p3X + '" y="94" fill="#94a3b8" font-size="9" font-family="monospace">Gate &le;' + activeNoiseGate.toFixed(0) + 'dBA | ADR Ceil: ' + adrCeiling.toFixed(0) + 'dBA</text>' +
        '<rect x="' + p3X + '" y="104" width="' + p3W + '" height="142" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p3X + 8) + '" y="124" fill="#38bdf8" font-size="9.5" font-family="monospace">NOISE &amp; ACOUSTIC SNR</text>' +
        '<text x="' + (p3X + 8) + '" y="146" fill="#cbd5e1" font-size="9" font-family="monospace">HVAC Noise: ' + _v238Num(room.hvac_noise_dba, 22).toFixed(1) + ' dBA</text>' +
        '<text x="' + (p3X + 8) + '" y="164" fill="#cbd5e1" font-size="9" font-family="monospace">Location / Rig: ' + _v238Num(room.location_noise_dba, 18).toFixed(0) + ' / ' + _v238Num(room.rig_motor_noise_dba, 14).toFixed(0) + ' dBA</text>' +
        '<text x="' + (p3X + 8) + '" y="182" fill="#cbd5e1" font-size="9" font-family="monospace">Camera Fan: ' + _v238Num(room.camera_fan_noise_dba, 12).toFixed(1) + ' dBA</text>' +
        '<text x="' + (p3X + 8) + '" y="200" fill="#cbd5e1" font-size="9" font-family="monospace">Dialogue SPL: ' + _v238Num(phase.dialogue_spl_1m_dba, 65).toFixed(0) + ' dBA</text>' +
        '<text x="' + (p3X + 8) + '" y="218" fill="' + (snrOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">Dialogue SNR: ' + snrDb.toFixed(1) + ' dB (&ge;' + activeSnrGate.toFixed(0) + 'dB)</text>' +
        '<text x="' + (p3X + 8) + '" y="236" fill="' + (noiseOk ? '#10b981' : (isAdrHold ? '#ef4444' : '#f59e0b')) + '" font-size="9" font-family="monospace">Noise Status: ' + (noiseOk ? 'PASS' : (isAdrHold ? 'ADR HOLD' : 'WARN')) + '</text>' +

        // Panel 4: Boom/Lav Phase Delay & Comb Notch
        '<text x="' + p4X + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">Phase: &Delta;t=' + resDelay.toFixed(3) + 'ms | Notch: ' + combHz.toFixed(0) + 'Hz</text>' +
        '<rect x="' + p4X + '" y="58" width="' + p4W + '" height="18" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + p4X + '" y="58" width="' + resBarW + '" height="18" rx="3" fill="' + phCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + phGateX + '" y1="54" x2="' + phGateX + '" y2="80" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +
        '<text x="' + p4X + '" y="94" fill="#94a3b8" font-size="9" font-family="monospace">Gate &le;' + activePhaseGate.toFixed(2) + 'ms | Raw: ' + rawDelay.toFixed(2) + 'ms</text>' +
        '<rect x="' + p4X + '" y="104" width="' + p4W + '" height="142" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p4X + 8) + '" y="124" fill="#38bdf8" font-size="9.5" font-family="monospace">PHASE &amp; BWF ROLL</text>' +
        '<text x="' + (p4X + 8) + '" y="146" fill="#cbd5e1" font-size="9" font-family="monospace">Delay Comp: ' + compDelay.toFixed(3) + ' ms</text>' +
        '<text x="' + (p4X + 8) + '" y="164" fill="#cbd5e1" font-size="9" font-family="monospace">Comb Notch: ' + combHz.toFixed(0) + ' Hz</text>' +
        '<text x="' + (p4X + 8) + '" y="182" fill="' + (phase.three_to_one_rule_passed ? '#10b981' : '#f59e0b') + '" font-size="9" font-family="monospace">3:1 Spacing: ' + (phase.three_to_one_rule_passed ? 'PASS' : 'WARN') + '</text>' +
        '<text x="' + (p4X + 8) + '" y="200" fill="' + (phase.boom_shadow_cleared ? '#10b981' : '#f59e0b') + '" font-size="9" font-family="monospace">Boom Shadow: ' + (phase.boom_shadow_cleared ? 'CLEARED' : 'WARN') + ' (&ge;35&deg;)</text>' +
        '<text x="' + (p4X + 8) + '" y="218" fill="#cbd5e1" font-size="9" font-family="monospace">BWF Tracks: ' + _v238Num(roll.iso_track_count, 8) + ' iso (' + _v238Num(roll.sample_rate_hz, 48000) / 1000 + 'k/' + _v238Num(roll.bit_depth, 24) + 'b)</text>' +
        '<text x="' + (p4X + 8) + '" y="236" fill="' + (phaseOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">Phase Status: ' + (phaseOk ? 'PASS' : 'HOLD') + '</text>';
    }

    function renderV238ContentSecuritySVG(sceneIdx) {
      const svg = document.getElementById('content-security-tpn-svg');
      if (!svg) return;
      const manifest = window.v238ContentSecurityData || {};
      const scenes = manifest.scenes || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="130" fill="#94a3b8" font-size="13">No content security scenes configured</text>';
        return;
      }

      const modeStr = String(manifest.storytelling_mode || 'A').trim().toUpperCase();
      const isModeB = _v238IsModeB(modeStr);
      const modeAGsd = _v238Num(manifest.mode_a_min_sightline_gsd_mm, 2.0);
      const modeBGsd = _v238Num(manifest.mode_b_min_sightline_gsd_mm, 3.5);
      const activeGsdGate = _v238Num(manifest.min_sightline_gsd_threshold_mm, isModeB ? modeBGsd : modeAGsd);

      const maxWmSecGate = _v238Num(manifest.max_wm_extract_window_sec, 6.0);
      const modeAVmaf = _v238Num(manifest.mode_a_max_vmaf_delta, 0.50);
      const modeBVmaf = _v238Num(manifest.mode_b_max_vmaf_delta, 0.25);
      const activeVmafGate = _v238Num(manifest.max_vmaf_delta_threshold, isModeB ? modeBVmaf : modeAVmaf);

      const modeAScore = _v238Num(manifest.mode_a_min_tpn_score, 88.0);
      const modeBScore = _v238Num(manifest.mode_b_min_tpn_score, 92.0);
      const activeScoreGate = _v238Num(manifest.min_tpn_score_threshold, isModeB ? modeBScore : modeAScore);

      const sl = sc.sightline_spec || {};
      const wm = sc.watermark_spec || {};
      const ac = sc.access_control || {};
      const violations = Array.isArray(sc.violations) ? sc.violations : [];

      const standoffM = _v238Num(sl.standoff_distance_m, 350.0);
      const focalMm = _v238Num(sl.threat_focal_length_mm, 400.0);
      const gsdMm = _v238Num(sl.hostile_gsd_mm_per_px, 3.5);
      const vantageH = _v238Num(sl.vantage_height_m, 7.0);
      const assetH = _v238Num(sl.hero_asset_height_m, 2.4);
      const barrierOffset = _v238Num(sl.barrier_offset_m, 20.0);
      const reqHoarding = _v238Num(sl.required_hoarding_height_m, 3.0);
      const provHoarding = _v238Num(sl.provided_hoarding_height_m, 4.0);

      const wmSec = _v238Num(wm.extraction_window_sec, 1.33);
      const vmafDelta = _v238Num(wm.perceptual_vmaf_delta, 0.15);
      const wmMethod = String(wm.watermark_method || 'session_ab_forensic');

      const tpnScore = _v238Num(ac.tpn_compliance_score, 100.0);
      const ndaCov = _v238Num(ac.nda_seal_coverage_pct, 100.0);
      const breakdown = ac.five_pillar_breakdown || {
        physical_perimeter: sl.sightline_cleared ? 20.0 : 0.0,
        digital_vlan: ac.air_gapped_vlan && !ac.unauthenticated_public_link ? 20.0 : 10.0,
        encryption: ac.aes256_gcm_enabled && ac.fips_140_3_validated ? 20.0 : 12.0,
        watermark: wm.watermark_cleared ? 20.0 : 0.0,
        nda_faraday: 20.0,
        total: tpnScore
      };

      const gsdOk = gsdMm >= activeGsdGate - 1e-9;
      const hoardingOk = provHoarding >= reqHoarding - 1e-9;
      const slOk = Boolean(sl.indoor_blackout_stage) || (Boolean(sl.sightline_cleared) && gsdOk && hoardingOk);
      const wmExtractOk = wmSec <= maxWmSecGate + 1e-9;
      const wmVmafOk = vmafDelta <= activeVmafGate + 1e-9;
      const wmOk = Boolean(wm.watermark_cleared) && wmExtractOk && wmVmafOk;
      const scoreOk = tpnScore >= activeScoreGate - 1e-9;
      const cleared = String(sc.clearance_status || '').toLowerCase() === 'cleared' && slOk && wmOk && scoreOk && violations.length === 0;
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Panel 1: Sightline Ray Geometry & Hoarding (x=24..260, w=236)
      const p1X = 24;
      const p1W = 236;
      const gsdMax = Math.max(8.0, gsdMm * 1.3);
      const gsdBarW = Math.min(p1W, Math.max(4, Math.round((Math.max(0, gsdMm) / gsdMax) * p1W)));
      const gsdGateX = p1X + Math.min(p1W, Math.round((activeGsdGate / gsdMax) * p1W));
      const gsdCol = gsdOk ? '#10b981' : '#ef4444';

      // Panel 2: Watermark Extraction & Delta-VMAF (x=280..496, w=216)
      const p2X = 280;
      const p2W = 216;
      const wmBarW = Math.min(p2W, Math.max(4, Math.round((Math.max(0, wmSec) / maxWmSecGate) * p2W)));
      const vmafBarW = Math.min(p2W, Math.max(4, Math.round((Math.max(0, vmafDelta) / 0.8) * p2W)));
      const vmafGateX = p2X + Math.min(p2W, Math.round((activeVmafGate / 0.8) * p2W));
      const wmCol = wmExtractOk ? '#10b981' : '#ef4444';
      const vmafCol = wmVmafOk ? '#38bdf8' : '#ef4444';

      // Panel 3: 5-Pillar MPA TPN Compliance Score (x=516..736, w=220)
      const p3X = 516;
      const p3W = 220;
      const pillars = [
        { label: 'Perimeter', val: _v238Num(breakdown.physical_perimeter, 20.0), max: 20.0 },
        { label: 'AirGap VLAN', val: _v238Num(breakdown.digital_vlan, 20.0), max: 20.0 },
        { label: 'AES/FIPS Enc', val: _v238Num(breakdown.encryption, 20.0), max: 20.0 },
        { label: 'Forensic WM', val: _v238Num(breakdown.watermark, 20.0), max: 20.0 },
        { label: 'NDA/Faraday', val: _v238Num(breakdown.nda_faraday, 20.0), max: 20.0 }
      ];

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="260" fill="#0b0e15"/>' +
        '<text x="24" y="24" fill="#38bdf8" font-size="12" font-family="monospace">SCENE ' + _v238Esc(sc.scene_index) + ' | MODE ' + _v238Esc(modeStr) + ' | EMBARGO: ' + _v238Esc(ac.embargo_tier).toUpperCase() + ' | ASSET: ' + _v238Esc(ac.asset_codename) + '</text>' +
        '<rect x="598" y="8" width="138" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="667" y="24" text-anchor="middle" fill="' + badgeColor + '" font-size="10.5" font-family="monospace">' + _v238Esc(sc.clearance_status) + '</text>' +

        // Panel 1: Sightline Ray Geometry & Hoarding
        '<text x="' + p1X + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">Telephoto GSD: ' + gsdMm.toFixed(2) + ' mm/px</text>' +
        '<rect x="' + p1X + '" y="58" width="' + p1W + '" height="18" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + p1X + '" y="58" width="' + gsdBarW + '" height="18" rx="3" fill="' + gsdCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + gsdGateX + '" y1="54" x2="' + gsdGateX + '" y2="80" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +
        '<text x="' + p1X + '" y="94" fill="#94a3b8" font-size="9" font-family="monospace">Gate &ge;' + activeGsdGate.toFixed(1) + ' mm/px | Standoff: ' + standoffM.toFixed(0) + 'm</text>' +
        '<rect x="' + p1X + '" y="104" width="' + p1W + '" height="142" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p1X + 8) + '" y="124" fill="#38bdf8" font-size="9.5" font-family="monospace">RAY TRACE &amp; HOARDING</text>' +
        '<text x="' + (p1X + 8) + '" y="146" fill="#cbd5e1" font-size="9" font-family="monospace">Threat Focal: ' + focalMm.toFixed(0) + ' mm lens</text>' +
        '<text x="' + (p1X + 8) + '" y="164" fill="#cbd5e1" font-size="9" font-family="monospace">Vantage / Asset: ' + vantageH.toFixed(1) + 'm / ' + assetH.toFixed(1) + 'm</text>' +
        '<text x="' + (p1X + 8) + '" y="182" fill="#cbd5e1" font-size="9" font-family="monospace">Barrier Offset: ' + barrierOffset.toFixed(1) + ' m</text>' +
        '<text x="' + (p1X + 8) + '" y="200" fill="#cbd5e1" font-size="9" font-family="monospace">Req Hoarding: ' + reqHoarding.toFixed(2) + ' m</text>' +
        '<text x="' + (p1X + 8) + '" y="218" fill="' + (provHoarding >= reqHoarding ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">Provided: ' + provHoarding.toFixed(2) + ' m (' + (provHoarding >= reqHoarding ? 'SAFE' : 'EXPOSED') + ')</text>' +
        '<text x="' + (p1X + 8) + '" y="236" fill="' + (slOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">Perimeter: ' + (slOk ? 'CLEARED' : 'SIGHTLINE HOLD') + '</text>' +

        // Panel 2: Watermark Extraction & Delta-VMAF
        '<text x="' + p2X + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">Extract Window: ' + wmSec.toFixed(2) + 's / 6.0s</text>' +
        '<rect x="' + p2X + '" y="58" width="' + p2W + '" height="18" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + p2X + '" y="58" width="' + wmBarW + '" height="18" rx="3" fill="' + wmCol + '" fill-opacity="0.88"/>' +
        '<text x="' + p2X + '" y="94" fill="#94a3b8" font-size="9" font-family="monospace">Method: ' + _v238Esc(String(wmMethod || '').slice(0, 24)) + '</text>' +
        '<rect x="' + p2X + '" y="104" width="' + p2W + '" height="142" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p2X + 8) + '" y="124" fill="#38bdf8" font-size="9.5" font-family="monospace">FORENSIC WATERMARK</text>' +
        '<text x="' + (p2X + 8) + '" y="146" fill="#cbd5e1" font-size="9" font-family="monospace">Payload: ' + _v238Num(wm.payload_bits, 64) + ' bits (SF ' + _v238Num(wm.spread_factor, 1).toFixed(1) + ')</text>' +
        '<text x="' + (p2X + 8) + '" y="164" fill="#cbd5e1" font-size="9" font-family="monospace">Bitrate: ' + _v238Num(wm.bits_per_frame, 2).toFixed(1) + ' bpf @ ' + _v238Num(wm.frame_rate_fps, 24).toFixed(0) + 'fps</text>' +
        '<text x="' + (p2X + 8) + '" y="182" fill="#cbd5e1" font-size="9" font-family="monospace">&Delta;VMAF: ' + vmafDelta.toFixed(3) + ' (Gate &le;' + activeVmafGate.toFixed(2) + ')</text>' +
        '<rect x="' + (p2X + 8) + '" y="190" width="' + (p2W - 16) + '" height="10" rx="2" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + (p2X + 8) + '" y="190" width="' + Math.min(p2W - 16, Math.max(2, Math.round((vmafDelta / 0.8) * (p2W - 16)))) + '" height="10" rx="2" fill="' + vmafCol + '"/>' +
        '<line x1="' + (p2X + 8 + Math.round((activeVmafGate / 0.8) * (p2W - 16))) + '" y1="187" x2="' + (p2X + 8 + Math.round((activeVmafGate / 0.8) * (p2W - 16))) + '" y2="203" stroke="#f59e0b" stroke-width="1.6"/>' +
        '<text x="' + (p2X + 8) + '" y="218" fill="' + (wmExtractOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">Extract Window: ' + (wmExtractOk ? 'PASS (&le;6.0s)' : 'HOLD') + '</text>' +
        '<text x="' + (p2X + 8) + '" y="236" fill="' + (wmOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">Watermark Status: ' + (wmOk ? 'CLEARED' : 'VMAF HOLD') + '</text>' +

        // Panel 3: 5-Pillar MPA TPN Compliance Score
        '<text x="' + p3X + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">TPN Score: ' + tpnScore.toFixed(1) + ' / 100</text>' +
        '<rect x="' + p3X + '" y="58" width="' + p3W + '" height="18" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + p3X + '" y="58" width="' + Math.min(p3W, Math.max(4, Math.round((tpnScore / 100.0) * p3W))) + '" height="18" rx="3" fill="' + (scoreOk ? '#10b981' : '#ef4444') + '" fill-opacity="0.88"/>' +
        '<line x1="' + (p3X + Math.round((activeScoreGate / 100.0) * p3W)) + '" y1="54" x2="' + (p3X + Math.round((activeScoreGate / 100.0) * p3W)) + '" y2="80" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +
        '<text x="' + p3X + '" y="94" fill="#94a3b8" font-size="9" font-family="monospace">Gate &ge;' + activeScoreGate.toFixed(0) + ' pts | NDA Seal: ' + ndaCov.toFixed(0) + '%</text>' +
        '<rect x="' + p3X + '" y="104" width="' + p3W + '" height="142" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p3X + 8) + '" y="122" fill="#38bdf8" font-size="9.5" font-family="monospace">TPN 5-PILLAR BREAKDOWN</text>' +
        pillars.map((pil, pi) => {
          const py = 138 + pi * 20;
          const bw = Math.min(84, Math.max(2, Math.round((pil.val / pil.max) * 84)));
          const bCol = pil.val >= pil.max - 1e-9 ? '#10b981' : (pil.val > 0 ? '#f59e0b' : '#ef4444');
          return (
            '<text x="' + (p3X + 8) + '" y="' + (py + 9) + '" fill="#cbd5e1" font-size="8.5" font-family="monospace">' + pil.label + '</text>' +
            '<rect x="' + (p3X + 96) + '" y="' + py + '" width="84" height="11" rx="2" fill="#1e293b" stroke="#334155"/>' +
            '<rect x="' + (p3X + 96) + '" y="' + py + '" width="' + bw + '" height="11" rx="2" fill="' + bCol + '"/>' +
            '<text x="' + (p3X + 186) + '" y="' + (py + 9) + '" fill="#94a3b8" font-size="8.5" font-family="monospace">' + pil.val.toFixed(0) + '/20</text>'
          );
        }).join('') +
        '<text x="' + (p3X + 8) + '" y="240" fill="' + (scoreOk ? '#10b981' : '#ef4444') + '" font-size="8.5" font-family="monospace">TPN Status: ' + (scoreOk ? 'COMPLIANT' : 'FAIL') + ' | ' + _v238Esc(ac.prototype_custody_tag) + '</text>';
    }

    function toggleV238ProductionSoundHUD(forceOpen, restoreFocus) {
      const modal = document.getElementById('modal-production-sound');
      if (!modal) return;
      const willOpen = typeof forceOpen === 'boolean' ? forceOpen : !window.v238ProductionSoundOpen;
      if (willOpen && !window.v238ProductionSoundOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') {
          closeSecondaryOpenHUDs('modal-production-sound');
        }
        closeAllV238HUDs('modal-production-sound', false);
        _v238CaptureOpenerFocus('btn-production-sound-animatic');
        window.v238ProductionSoundOpen = true;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        _v238SyncLauncherBtn('btn-production-sound-animatic', true);
        renderV238ProductionSoundSVG(window.v238ActiveScene || 1);
        const dlg = modal.querySelector('.v238-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v238ProductionSoundOpen) {
        window.v238ProductionSoundOpen = false;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        _v238SyncLauncherBtn('btn-production-sound-animatic', false);
        if (restoreFocus !== false && !isV238HUDOpen()) {
          _v238RestoreOpenerFocus('btn-production-sound-animatic');
        }
      }
    }

    function toggleV238ContentSecurityHUD(forceOpen, restoreFocus) {
      const modal = document.getElementById('modal-content-security-tpn');
      if (!modal) return;
      const willOpen = typeof forceOpen === 'boolean' ? forceOpen : !window.v238ContentSecurityOpen;
      if (willOpen && !window.v238ContentSecurityOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') {
          closeSecondaryOpenHUDs('modal-content-security-tpn');
        }
        closeAllV238HUDs('modal-content-security-tpn', false);
        _v238CaptureOpenerFocus('btn-content-security-animatic');
        window.v238ContentSecurityOpen = true;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        _v238SyncLauncherBtn('btn-content-security-animatic', true);
        renderV238ContentSecuritySVG(window.v238ActiveScene || 1);
        const dlg = modal.querySelector('.v238-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v238ContentSecurityOpen) {
        window.v238ContentSecurityOpen = false;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        _v238SyncLauncherBtn('btn-content-security-animatic', false);
        if (restoreFocus !== false && !isV238HUDOpen()) {
          _v238RestoreOpenerFocus('btn-content-security-animatic');
        }
      }
    }

    function isV238HUDOpen() {
      return Boolean(window.v238ProductionSoundOpen || window.v238ContentSecurityOpen);
    }

    function closeAllV238HUDs(exceptOrRestore, restoreFocus) {
      let except = '';
      let shouldRestore = true;
      if (typeof exceptOrRestore === 'boolean') {
        shouldRestore = exceptOrRestore;
      } else {
        except = exceptOrRestore || '';
        shouldRestore = restoreFocus !== false;
      }
      let closedFallbackBtn = '';
      if (except !== 'productionsound' && except !== 'modal-production-sound' && window.v238ProductionSoundOpen) {
        closedFallbackBtn = 'btn-production-sound-animatic';
        toggleV238ProductionSoundHUD(false, false);
      }
      if (except !== 'contentsecuritytpn' && except !== 'modal-content-security-tpn' && window.v238ContentSecurityOpen) {
        closedFallbackBtn = 'btn-content-security-animatic';
        toggleV238ContentSecurityHUD(false, false);
      }
      if (shouldRestore && !isV238HUDOpen()) {
        _v238RestoreOpenerFocus(closedFallbackBtn);
      }
    }

    function sanitizeCsvV238(val) {
      const raw = String(val == null ? '' : val);
      const trimmed = raw.replace(/^[\s\x00-\x20\u00a0\u2000-\u200f\u2028\u2029\u3000\ufeff]+/, '');
      const needsPrefix =
        (trimmed.length > 0 && (trimmed[0] === '=' || trimmed[0] === '+' || trimmed[0] === '-' || trimmed[0] === '@')) ||
        raw.startsWith('\t') ||
        raw.startsWith('\r') ||
        raw.startsWith('\n');
      const safe = needsPrefix ? ("'" + raw) : raw;
      if (/[",\r\n]/.test(safe)) {
        return '"' + safe.replace(/"/g, '""') + '"';
      }
      return safe;
    }

    function _v238DownloadBlob(filename, content, mimeType) {
      try {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (_) {}
    }

    window.toggleV238ProductionSoundHUD = toggleV238ProductionSoundHUD;
    window.openV238ProductionSoundHUD = function() { toggleV238ProductionSoundHUD(true); };
    window.closeV238ProductionSoundHUD = function() { toggleV238ProductionSoundHUD(false); };

    window.toggleV238ContentSecurityHUD = toggleV238ContentSecurityHUD;
    window.openV238ContentSecurityHUD = function() { toggleV238ContentSecurityHUD(true); };
    window.closeV238ContentSecurityHUD = function() { toggleV238ContentSecurityHUD(false); };

    window.isV238HUDOpen = isV238HUDOpen;
    window.isV238HudOpen = isV238HUDOpen;
    window.closeAllV238HUDs = closeAllV238HUDs;
    window.renderV238ProductionSoundSVG = renderV238ProductionSoundSVG;
    window.renderV238ContentSecuritySVG = renderV238ContentSecuritySVG;
    window.sanitizeCsvV238 = sanitizeCsvV238;

    window.downloadV238ProductionSoundCSV = function() {
      const scenes = (window.v238ProductionSoundData && window.v238ProductionSoundData.scenes) || [];
      const header = [
        'Scene', 'RoomName', 'VolumeM3', 'AbsorptionCoeff', 'RT60Sec', 'CriticalDistM',
        'NoiseFloorDba', 'DRRatioDb', 'DialogueSnrDb', 'RawPhaseMs', 'CompDelayMs',
        'ResidualPhaseMs', 'CombNotchHz', 'PolarPattern', 'BoomMic', 'LavMic',
        'SampleRateHz', 'BitDepth', 'IsoTracks', 'Status'
      ];
      const rows = [header.map(sanitizeCsvV238).join(',')];
      scenes.forEach((s) => {
        const r = s.room_acoustics || {};
        const p = s.boom_lav_phase || {};
        const rl = s.sound_roll || {};
        rows.push([
          s.scene_index, r.room_name, r.room_volume_m3, r.avg_absorption_coeff,
          r.sabine_eyring_rt60_sec, r.critical_distance_m, r.composite_noise_floor_dba,
          p.direct_to_reverb_ratio_db, p.dialogue_snr_db, p.raw_phase_delay_ms,
          p.delay_compensation_ms, p.residual_phase_delay_ms, p.first_comb_notch_hz,
          p.mic_polar_pattern, p.primary_boom_mic, p.lav_mic_model,
          rl.sample_rate_hz, rl.bit_depth, rl.iso_track_count, s.clearance_status
        ].map(sanitizeCsvV238).join(','));
      });
      _v238DownloadBlob('production_sound_acoustics.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v238Notify('Exported production_sound_acoustics.csv', 'v238-ps-live-status');
    };

    window.downloadV238ProductionSoundJSON = function() {
      _v238DownloadBlob('production_sound_manifest.json', JSON.stringify(window.v238ProductionSoundData || {}, null, 2), 'application/json;charset=utf-8');
      _v238Notify('Exported production_sound_manifest.json', 'v238-ps-live-status');
    };

    window.downloadV238ContentSecurityCSV = function() {
      const scenes = (window.v238ContentSecurityData && window.v238ContentSecurityData.scenes) || [];
      const header = [
        'Scene', 'StandoffM', 'ThreatFocalMm', 'HostileGsdMmPx', 'VantageM', 'AssetHeightM',
        'ReqHoardingM', 'ProvHoardingM', 'SightlineCleared', 'WatermarkMethod', 'ExtractionSec',
        'VmafDelta', 'WatermarkCleared', 'EmbargoTier', 'AssetCodename', 'AirGappedVlan',
        'AesGcmFips', 'NdaSigned', 'FaradaySealed', 'NdaCoveragePct', 'TpnScore', 'Status'
      ];
      const rows = [header.map(sanitizeCsvV238).join(',')];
      scenes.forEach((s) => {
        const sl = s.sightline_spec || {};
        const wm = s.watermark_spec || {};
        const ac = s.access_control || {};
        rows.push([
          s.scene_index, sl.standoff_distance_m, sl.threat_focal_length_mm, sl.hostile_gsd_mm_per_px,
          sl.vantage_height_m, sl.hero_asset_height_m, sl.required_hoarding_height_m,
          sl.provided_hoarding_height_m, sl.sightline_cleared, wm.watermark_method,
          wm.extraction_window_sec, wm.perceptual_vmaf_delta, wm.watermark_cleared,
          ac.embargo_tier, ac.asset_codename, ac.air_gapped_vlan,
          Boolean(ac.aes256_gcm_enabled && ac.fips_140_3_validated), ac.nda_signed_count,
          ac.faraday_sealed_count, ac.nda_seal_coverage_pct, ac.tpn_compliance_score,
          s.clearance_status
        ].map(sanitizeCsvV238).join(','));
      });
      _v238DownloadBlob('content_security_tpn.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v238Notify('Exported content_security_tpn.csv', 'v238-cs-live-status');
    };

    window.downloadV238ContentSecurityJSON = function() {
      _v238DownloadBlob('content_security_manifest.json', JSON.stringify(window.v238ContentSecurityData || {}, null, 2), 'application/json;charset=utf-8');
      _v238Notify('Exported content_security_manifest.json', 'v238-cs-live-status');
    };

    function initV238HUDs() {
      if (window._v238Initialized) return;
      window._v238Initialized = true;

      renderV238ProductionSoundSVG(1);
      renderV238ContentSecuritySVG(1);

      const psModal = document.getElementById('modal-production-sound');
      if (psModal) {
        psModal.addEventListener('click', (e) => {
          if (e.target === psModal) toggleV238ProductionSoundHUD(false, true);
        });
      }
      const csModal = document.getElementById('modal-content-security-tpn');
      if (csModal) {
        csModal.addEventListener('click', (e) => {
          if (e.target === csModal) toggleV238ContentSecurityHUD(false, true);
        });
      }

      const modalEntries = [
        {
          id: 'modal-production-sound',
          open: () => toggleV238ProductionSoundHUD(true),
          close: (restoreFocus) => toggleV238ProductionSoundHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v238ProductionSoundOpen),
          toggleFn: toggleV238ProductionSoundHUD,
          closeFn: (restoreFocus) => toggleV238ProductionSoundHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v238ProductionSoundOpen)
        },
        {
          id: 'modal-content-security-tpn',
          open: () => toggleV238ContentSecurityHUD(true),
          close: (restoreFocus) => toggleV238ContentSecurityHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v238ContentSecurityOpen),
          toggleFn: toggleV238ContentSecurityHUD,
          closeFn: (restoreFocus) => toggleV238ContentSecurityHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v238ContentSecurityOpen)
        }
      ];

      if (typeof window.registerHudModal === 'function') {
        modalEntries.forEach((m) => window.registerHudModal(m));
      } else {
        window.__omniHudModals = window.__omniHudModals || [];
        modalEntries.forEach((m) => {
          const idx = window.__omniHudModals.findIndex((e) => e && e.id === m.id);
          if (idx >= 0) window.__omniHudModals[idx] = m;
          else window.__omniHudModals.push(m);
        });
      }

      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand({
          id: 'productionsound',
          name: 'Production Sound & Room Acoustics HUD',
          label: 'Production Sound & Room Acoustics HUD',
          key: 'Alt+Shift+F1',
          shortcut: 'Alt+Shift+F1',
          hotkey: 'Alt+Shift+F1',
          category: 'Audio',
          dept: 'Audio',
          fn: 'toggleV238ProductionSoundHUD',
          action: () => toggleV238ProductionSoundHUD()
        });
        window.registerHudCommand({
          id: 'contentsecuritytpn',
          name: 'MPA TPN Content Security & Sightline HUD',
          label: 'MPA TPN Content Security & Sightline HUD',
          key: 'Alt+Shift+F2',
          shortcut: 'Alt+Shift+F2',
          hotkey: 'Alt+Shift+F2',
          category: 'Delivery, QC & Review',
          dept: 'Delivery',
          fn: 'toggleV238ContentSecurityHUD',
          action: () => toggleV238ContentSecurityHUD()
        });
      }

      if (typeof window.registerHudHotkey === 'function') {
        window.registerHudHotkey({
          key: 'F1',
          shiftKey: true,
          altKey: true,
          label: 'Production Sound & Room Acoustics HUD',
          fn: 'toggleV238ProductionSoundHUD'
        });
        window.registerHudHotkey({
          key: 'F2',
          shiftKey: true,
          altKey: true,
          label: 'MPA TPN Content Security & Sightline HUD',
          fn: 'toggleV238ContentSecurityHUD'
        });
      }

      // Playhead sync hook
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? (evt.sceneIndex != null ? evt.sceneIndex : evt.scene) : evt);
        if (Number.isFinite(sIdx) && sIdx > 0) {
          window.v238ActiveScene = sIdx;
          if (window.v238ProductionSoundOpen) {
            const sel = document.getElementById('v238-ps-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV238ProductionSoundSVG(sIdx);
          }
          if (window.v238ContentSecurityOpen) {
            const sel = document.getElementById('v238-cs-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV238ContentSecuritySVG(sIdx);
          }
        }
      });

      // Escape key listener only
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isV238HUDOpen()) {
          closeAllV238HUDs(true);
          e.stopPropagation();
          return;
        }
      });
    }

    window.initV238HUDs = initV238HUDs;
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initV238HUDs);
    } else {
      initV238HUDs();
    }
    """

    subs = {
        "__PRODUCTION_SOUND_JSON__": _escape_json_for_script(ps_state),
        "__CONTENT_SECURITY_JSON__": _escape_json_for_script(sec_state),
        "__APP_VERSION__": _escape_json_for_script(__version__),
    }
    return re.sub(
        r"__(?:PRODUCTION_SOUND_JSON|CONTENT_SECURITY_JSON|APP_VERSION)__",
        lambda m: subs[m.group(0)],
        js_template,
    )


def build_v238_hud_assets(bible: MasterProductionBible) -> Dict[str, str]:
    """Builds complete dictionary of CSS, HTML, JS, and launcher toolbar buttons for v238 HUDs."""
    ps_state = synthesize_v238_production_sound_state(bible)
    sec_state = synthesize_v238_content_security_state(bible)

    btn_ps = (
        '<button type="button" class="btn-animatic" id="btn-production-sound-animatic" '
        'data-dept="audio" onclick="toggleV238ProductionSoundHUD()" '
        'aria-expanded="false" aria-controls="modal-production-sound" '
        'title="Production Sound Mixing &amp; Room Acoustics HUD (Alt+Shift+F1)">'
        "Production Sound [Alt+Shift+F1]</button>"
    )
    btn_cs = (
        '<button type="button" class="btn-animatic" id="btn-content-security-animatic" '
        'data-dept="delivery" onclick="toggleV238ContentSecurityHUD()" '
        'aria-expanded="false" aria-controls="modal-content-security-tpn" '
        'title="MPA TPN Content Security &amp; Sightline HUD (Alt+Shift+F2)">'
        "Content Security [Alt+Shift+F2]</button>"
    )

    css_content = build_v238_hud_css()
    html_content = build_v238_hud_html(ps_state, sec_state)
    js_content = build_v238_hud_js(ps_state, sec_state)

    return {
        "css": css_content,
        "html": html_content,
        "modals_html": html_content,
        "js": js_content,
        "scripts_html": js_content,
        "launcher_production_sound": btn_ps,
        "launcher_content_security": btn_cs,
        "btn_production_sound": btn_ps,
        "btn_content_security": btn_cs,
        "toolbar_buttons": btn_ps + "\n" + btn_cs,
    }


compile_v238_hud_styles = build_v238_hud_css
compile_v238_hud_markup = build_v238_hud_html
compile_v238_hud_html = build_v238_hud_html
compile_v238_hud_script = build_v238_hud_js
compile_v238_hud_bundle = build_v238_hud_assets
build_v238_hud_bundle = build_v238_hud_assets

__all__ = [
    "synthesize_v238_production_sound_state",
    "synthesize_v238_content_security_state",
    "build_v238_hud_css",
    "build_v238_hud_html",
    "build_v238_hud_js",
    "build_v238_hud_assets",
    "build_v238_hud_bundle",
    "compile_v238_hud_styles",
    "compile_v238_hud_markup",
    "compile_v238_hud_html",
    "compile_v238_hud_script",
    "compile_v238_hud_bundle",
]
