"""Modular Dark-Room Cinema HUD Components for PM-FEAT-073 (Precision Grip, Telescoping Crane & Stabilized Remote Head)
and PM-FEAT-074 (Scenic Construction, Structural Platform/Flat Engineering, NFPA 701 Fire-Marshal & Stage HVAC).
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, Iterable, List, Optional

from omni_director.schemas import MasterProductionBible, __version__, neutralize_csv_cell
from omni_director.tools.grip_crane_rigging import (
    MAX_SAFE_WIND_GUST_MPS,
    MODE_A_MAX_BOOM_SAG_MM,
    MODE_A_MAX_FLOOR_UTIL_PCT,
    MODE_A_MAX_HEAD_DBA,
    MODE_A_MAX_HEAD_UTIL_PCT,
    MODE_A_MAX_TRACK_LEVEL_MM_M,
    MODE_A_MAX_TRANSMISSIBILITY,
    MODE_A_MIN_TIP_OVER_SF,
    MODE_B_MAX_BOOM_SAG_MM,
    MODE_B_MAX_FLOOR_UTIL_PCT,
    MODE_B_MAX_HEAD_DBA,
    MODE_B_MAX_HEAD_UTIL_PCT,
    MODE_B_MAX_TRACK_LEVEL_MM_M,
    MODE_B_MAX_TRANSMISSIBILITY,
    MODE_B_MIN_TIP_OVER_SF,
    RESONANCE_BAND_MAX,
    RESONANCE_BAND_MIN,
)
from omni_director.tools.set_construction_scenic import (
    MAX_NFPA701_CERT_AGE_DAYS,
    MAX_NFPA701_FSI,
    MAX_NFPA701_SDI,
    MIN_FIRE_LANE_CLEARANCE_M,
    MIN_HVAC_TR_MARGIN_RATIO,
    MODE_A_MAX_STAGE_NOISE_DBA,
    MODE_A_MAX_STAGE_TEMP_RISE_C,
    MODE_A_MIN_BALLAST_SF,
    MODE_A_MIN_DEFLECTION_L_OVER,
    MODE_A_MIN_STRUCT_SF,
    MODE_B_MAX_STAGE_NOISE_DBA,
    MODE_B_MAX_STAGE_TEMP_RISE_C,
    MODE_B_MIN_BALLAST_SF,
    MODE_B_MIN_DEFLECTION_L_OVER,
    MODE_B_MIN_HVAC_HOLD_SEC,
    MODE_B_MIN_STRUCT_SF,
)

_MISSING = object()

_MODE_B_RE = re.compile(r"^(?:MODE[\s_-]*B\b|B\b)|\b(?:CONTINUOUS|EXTENSION|ONER)\b", re.IGNORECASE)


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


def _normalize_boom_stability(boom: Any) -> Dict[str, Any]:
    """Normalizes CraneBoomStabilitySpec or dict, strictly preserving finite 0.0 values."""
    if boom is None:
        return {
            "support_system": "technocrane_30ft",
            "boom_extension_m": 7.5,
            "rear_lever_arm_m": 2.4,
            "camera_head_mass_kg": 32.0,
            "boom_mass_kg": 185.0,
            "counterweight_kg": 620.0,
            "chassis_mass_kg": 480.0,
            "outrigger_span_m": 2.8,
            "outrigger_pad_count": 4,
            "outrigger_pad_area_m2": 0.36,
            "floor_surface": "soundstage_steel_grid_250kpa",
            "floor_allowable_kpa": 250.0,
            "wind_gust_mps": 3.0,
            "lateral_slew_accel_mps2": 1.5,
            "boom_ei_nm2": 8.5e6,
            "overturning_moment_nm": 9180.0,
            "restoring_moment_nm": 25700.0,
            "tip_over_safety_factor": 2.8,
            "ground_bearing_kpa": 11.2,
            "floor_utilization_pct": 4.5,
            "boom_tip_sag_mm": 5.2,
            "stability_cleared": True,
        }
    return {
        "support_system": _enum_val(_first_present(boom, ("support_system",), "technocrane_30ft"), "technocrane_30ft"),
        "boom_extension_m": round(_safe_float(_first_present(boom, ("boom_extension_m",), 7.5), 7.5), 2),
        "rear_lever_arm_m": round(_safe_float(_first_present(boom, ("rear_lever_arm_m",), 2.4), 2.4), 2),
        "camera_head_mass_kg": round(_safe_float(_first_present(boom, ("camera_head_mass_kg",), 32.0), 32.0), 2),
        "boom_mass_kg": round(_safe_float(_first_present(boom, ("boom_mass_kg",), 185.0), 185.0), 2),
        "counterweight_kg": round(_safe_float(_first_present(boom, ("counterweight_kg",), 620.0), 620.0), 1),
        "chassis_mass_kg": round(_safe_float(_first_present(boom, ("chassis_mass_kg",), 480.0), 480.0), 1),
        "outrigger_span_m": round(_safe_float(_first_present(boom, ("outrigger_span_m",), 2.8), 2.8), 2),
        "outrigger_pad_count": _finite_int(_first_present(boom, ("outrigger_pad_count",), 4), 4),
        "outrigger_pad_area_m2": round(_safe_float(_first_present(boom, ("outrigger_pad_area_m2",), 0.36), 0.36), 3),
        "floor_surface": _enum_val(
            _first_present(boom, ("floor_surface",), "soundstage_steel_grid_250kpa"),
            "soundstage_steel_grid_250kpa",
        ),
        "floor_allowable_kpa": round(_safe_float(_first_present(boom, ("floor_allowable_kpa",), 250.0), 250.0), 1),
        "wind_gust_mps": round(_safe_float(_first_present(boom, ("wind_gust_mps",), 3.0), 3.0), 2),
        "lateral_slew_accel_mps2": round(_safe_float(_first_present(boom, ("lateral_slew_accel_mps2",), 1.5), 1.5), 2),
        "boom_ei_nm2": round(_safe_float(_first_present(boom, ("boom_ei_nm2",), 8.5e6), 8.5e6), 1),
        "overturning_moment_nm": round(_safe_float(_first_present(boom, ("overturning_moment_nm",), 0.0), 0.0), 1),
        "restoring_moment_nm": round(_safe_float(_first_present(boom, ("restoring_moment_nm",), 0.0), 0.0), 1),
        "tip_over_safety_factor": round(_safe_float(_first_present(boom, ("tip_over_safety_factor",), 2.8), 2.8), 3),
        "ground_bearing_kpa": round(_safe_float(_first_present(boom, ("ground_bearing_kpa",), 11.2), 11.2), 2),
        "floor_utilization_pct": round(_safe_float(_first_present(boom, ("floor_utilization_pct",), 4.5), 4.5), 2),
        "boom_tip_sag_mm": round(_safe_float(_first_present(boom, ("boom_tip_sag_mm",), 5.2), 5.2), 2),
        "stability_cleared": bool(_first_present(boom, ("stability_cleared",), True)),
    }


def _normalize_dolly_head(head: Any) -> Dict[str, Any]:
    """Normalizes DollyStabilizedHeadSpec or dict, strictly preserving finite 0.0 values."""
    if head is None:
        return {
            "head_type": "libra_3axis_stabilized",
            "head_max_payload_kg": 45.0,
            "camera_package_mass_kg": 22.0,
            "head_payload_util_pct": 48.9,
            "track_length_m": 12.0,
            "track_level_error_mm_per_m": 0.35,
            "isolator_natural_freq_hz": 3.0,
            "excitation_freq_hz": 12.0,
            "damping_ratio_zeta": 0.18,
            "vibration_transmissibility": 0.11,
            "in_resonance_band": False,
            "head_acoustic_dba": 24.0,
            "head_cleared": True,
        }
    return {
        "head_type": _enum_val(_first_present(head, ("head_type",), "libra_3axis_stabilized"), "libra_3axis_stabilized"),
        "head_max_payload_kg": round(_safe_float(_first_present(head, ("head_max_payload_kg",), 45.0), 45.0), 2),
        "camera_package_mass_kg": round(_safe_float(_first_present(head, ("camera_package_mass_kg",), 22.0), 22.0), 2),
        "head_payload_util_pct": round(_safe_float(_first_present(head, ("head_payload_util_pct",), 48.9), 48.9), 2),
        "track_length_m": round(_safe_float(_first_present(head, ("track_length_m",), 12.0), 12.0), 2),
        "track_level_error_mm_per_m": round(_safe_float(_first_present(head, ("track_level_error_mm_per_m",), 0.35), 0.35), 3),
        "isolator_natural_freq_hz": round(_safe_float(_first_present(head, ("isolator_natural_freq_hz",), 3.0), 3.0), 3),
        "excitation_freq_hz": round(_safe_float(_first_present(head, ("excitation_freq_hz",), 12.0), 12.0), 3),
        "damping_ratio_zeta": round(_safe_float(_first_present(head, ("damping_ratio_zeta",), 0.18), 0.18), 3),
        "vibration_transmissibility": round(_safe_float(_first_present(head, ("vibration_transmissibility",), 0.11), 0.11), 4),
        "in_resonance_band": bool(_first_present(head, ("in_resonance_band",), False)),
        "head_acoustic_dba": round(_safe_float(_first_present(head, ("head_acoustic_dba",), 24.0), 24.0), 2),
        "head_cleared": bool(_first_present(head, ("head_cleared",), True)),
    }


def synthesize_v237_grip_crane_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes PM-FEAT-073 Grip Rigging, Camera Crane & Stabilized Head state from MasterProductionBible."""
    manifest = getattr(bible, "master_grip_crane", None)
    if manifest is None and hasattr(bible, "grip_crane"):
        manifest = getattr(bible, "grip_crane", None)
    if manifest is None and hasattr(bible, "grip_crane_manifest"):
        manifest = getattr(bible, "grip_crane_manifest", None)

    storytelling_mode = _enum_val(
        _first_present(manifest, ("storytelling_mode",), getattr(bible, "storytelling_mode", "A"))
        if manifest is not None
        else getattr(bible, "storytelling_mode", "A"),
        "A",
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"
    min_sf_gate = MODE_B_MIN_TIP_OVER_SF if mode_b else MODE_A_MIN_TIP_OVER_SF
    max_floor_util_gate = MODE_B_MAX_FLOOR_UTIL_PCT if mode_b else MODE_A_MAX_FLOOR_UTIL_PCT
    max_sag_gate = MODE_B_MAX_BOOM_SAG_MM if mode_b else MODE_A_MAX_BOOM_SAG_MM
    max_payload_gate = MODE_B_MAX_HEAD_UTIL_PCT if mode_b else MODE_A_MAX_HEAD_UTIL_PCT
    max_trans_gate = MODE_B_MAX_TRANSMISSIBILITY if mode_b else MODE_A_MAX_TRANSMISSIBILITY
    max_track_level_gate = MODE_B_MAX_TRACK_LEVEL_MM_M if mode_b else MODE_A_MAX_TRACK_LEVEL_MM_M
    max_head_dba_gate = MODE_B_MAX_HEAD_DBA if mode_b else MODE_A_MAX_HEAD_DBA

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(_first_present(manifest, ("scene_specs",), []) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "grip_crane_spec", None) or getattr(sc, "crane_rigging_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for i, sp in enumerate(raw_specs, start=1):
            boom = _normalize_boom_stability(_first_present(sp, ("boom_stability",), None))
            dolly = _normalize_dolly_head(_first_present(sp, ("dolly_head",), None))
            sup_sys = _enum_val(_first_present(sp, ("support_system",), boom["support_system"]), boom["support_system"])
            boom["support_system"] = sup_sys
            scenes_payload.append({
                "scene_index": _finite_int(_first_present(sp, ("scene_index",), i), i),
                "support_system": sup_sys,
                "boom_stability": boom,
                "dolly_head": dolly,
                "clearance_status": _enum_val(_first_present(sp, ("clearance_status",), "cleared"), "cleared"),
                "prompt_token": str(_first_present(sp, ("prompt_token",), "")),
                "violations": [str(v) for v in list(_first_present(sp, ("violations",), []) or [])],
            })
    else:
        default_boom = _normalize_boom_stability(None)
        default_dolly = _normalize_dolly_head(None)
        scenes_payload.append({
            "scene_index": 1,
            "support_system": default_boom["support_system"],
            "boom_stability": default_boom,
            "dolly_head": default_dolly,
            "clearance_status": "cleared",
            "prompt_token": "",
            "violations": [],
        })

    min_sf = min((s["boom_stability"]["tip_over_safety_factor"] for s in scenes_payload), default=0.0)
    max_kpa = max((s["boom_stability"]["ground_bearing_kpa"] for s in scenes_payload), default=0.0)
    max_floor_util = max((s["boom_stability"]["floor_utilization_pct"] for s in scenes_payload), default=0.0)
    max_wind = max((s["boom_stability"]["wind_gust_mps"] for s in scenes_payload), default=0.0)
    max_sag = max((s["boom_stability"]["boom_tip_sag_mm"] for s in scenes_payload), default=0.0)
    max_pay = max((s["dolly_head"]["head_payload_util_pct"] for s in scenes_payload), default=0.0)
    max_trans = max((s["dolly_head"]["vibration_transmissibility"] for s in scenes_payload), default=0.0)
    max_head_dba = max((s["dolly_head"]["head_acoustic_dba"] for s in scenes_payload), default=0.0)
    max_track_lvl = max((s["dolly_head"]["track_level_error_mm_per_m"] for s in scenes_payload), default=0.0)
    any_resonance = any(s["dolly_head"]["in_resonance_band"] for s in scenes_payload)
    all_stab_ok = bool(scenes_payload) and all(s["boom_stability"]["stability_cleared"] for s in scenes_payload)
    all_heads_ok = bool(scenes_payload) and all(s["dolly_head"]["head_cleared"] for s in scenes_payload)
    manifest_violations = (
        [str(v) for v in list(_first_present(manifest, ("violations",), []) or [])]
        if manifest is not None
        else []
    )
    default_cleared = (
        bool(scenes_payload)
        and all_stab_ok
        and all_heads_ok
        and min_sf >= min_sf_gate
        and max_floor_util <= max_floor_util_gate
        and max_sag <= max_sag_gate
        and max_wind <= MAX_SAFE_WIND_GUST_MPS
        and max_pay <= max_payload_gate
        and max_trans <= max_trans_gate
        and not any_resonance
        and max_head_dba <= max_head_dba_gate
        and max_track_lvl <= max_track_level_gate
        and not manifest_violations
    )

    return {
        "grip_crane_token": str(
            _first_present(manifest, ("grip_crane_token",), "GC-DEFAULT")
            if manifest is not None
            else "GC-DEFAULT"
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
        "mode_a_min_tip_over_sf": MODE_A_MIN_TIP_OVER_SF,
        "mode_b_min_tip_over_sf": MODE_B_MIN_TIP_OVER_SF,
        "min_tip_over_sf_threshold": min_sf_gate,
        "mode_a_max_floor_util_pct": MODE_A_MAX_FLOOR_UTIL_PCT,
        "mode_b_max_floor_util_pct": MODE_B_MAX_FLOOR_UTIL_PCT,
        "max_floor_util_threshold_pct": max_floor_util_gate,
        "mode_a_max_boom_sag_mm": MODE_A_MAX_BOOM_SAG_MM,
        "mode_b_max_boom_sag_mm": MODE_B_MAX_BOOM_SAG_MM,
        "max_boom_sag_threshold_mm": max_sag_gate,
        "mode_a_max_head_util_pct": MODE_A_MAX_HEAD_UTIL_PCT,
        "mode_b_max_head_util_pct": MODE_B_MAX_HEAD_UTIL_PCT,
        "max_head_payload_threshold_pct": max_payload_gate,
        "mode_a_max_transmissibility": MODE_A_MAX_TRANSMISSIBILITY,
        "mode_b_max_transmissibility": MODE_B_MAX_TRANSMISSIBILITY,
        "max_transmissibility_threshold": max_trans_gate,
        "mode_a_max_track_level_mm_m": MODE_A_MAX_TRACK_LEVEL_MM_M,
        "mode_b_max_track_level_mm_m": MODE_B_MAX_TRACK_LEVEL_MM_M,
        "max_track_level_threshold_mm_m": max_track_level_gate,
        "mode_a_max_head_dba": MODE_A_MAX_HEAD_DBA,
        "mode_b_max_head_dba": MODE_B_MAX_HEAD_DBA,
        "max_head_dba_threshold": max_head_dba_gate,
        "resonance_ratio_low": RESONANCE_BAND_MIN,
        "resonance_ratio_high": RESONANCE_BAND_MAX,
        "max_safe_wind_gust_mps": MAX_SAFE_WIND_GUST_MPS,
        "primary_support_system": _enum_val(
            _first_present(manifest, ("primary_support_system",), scenes_payload[0]["support_system"])
            if manifest is not None
            else scenes_payload[0]["support_system"],
            "technocrane_30ft",
        ),
        "min_tip_over_safety_factor": round(
            _safe_float(
                _first_present(manifest, ("min_tip_over_safety_factor",), min_sf) if manifest is not None else min_sf,
                min_sf,
            ),
            3,
        ),
        "max_ground_bearing_kpa": round(
            _safe_float(
                _first_present(manifest, ("max_ground_bearing_kpa",), max_kpa) if manifest is not None else max_kpa,
                max_kpa,
            ),
            2,
        ),
        "max_boom_tip_sag_mm": round(
            _safe_float(
                _first_present(manifest, ("max_boom_tip_sag_mm",), max_sag) if manifest is not None else max_sag,
                max_sag,
            ),
            2,
        ),
        "max_head_payload_util_pct": round(
            _safe_float(
                _first_present(manifest, ("max_head_payload_util_pct",), max_pay) if manifest is not None else max_pay,
                max_pay,
            ),
            2,
        ),
        "max_vibration_transmissibility": round(
            _safe_float(
                _first_present(manifest, ("max_vibration_transmissibility",), max_trans)
                if manifest is not None
                else max_trans,
                max_trans,
            ),
            4,
        ),
        "all_stability_cleared": bool(
            _first_present(manifest, ("all_stability_cleared",), all_stab_ok) if manifest is not None else all_stab_ok
        ),
        "all_heads_cleared": bool(
            _first_present(manifest, ("all_heads_cleared",), all_heads_ok) if manifest is not None else all_heads_ok
        ),
        "grip_crane_cleared": bool(
            _first_present(manifest, ("grip_crane_cleared",), default_cleared)
            if manifest is not None
            else default_cleared
        ),
        "open_grip_holds": _finite_int(
            _first_present(manifest, ("open_grip_holds",), len(manifest_violations))
            if manifest is not None
            else len(manifest_violations),
            len(manifest_violations),
        ),
        "clearance_status": _enum_val(
            _first_present(
                manifest,
                ("clearance_status",),
                "cleared" if default_cleared else "tip_over_stability_hold",
            )
            if manifest is not None
            else ("cleared" if default_cleared else "tip_over_stability_hold"),
            "cleared",
        ),
        "violations": manifest_violations,
        "scenes": scenes_payload,
    }


def _normalize_scenic_platform(plat: Any) -> Dict[str, Any]:
    """Normalizes ScenicPlatformLoadSpec or dict, strictly preserving finite 0.0 values."""
    if plat is None:
        return {
            "platform_id": "PLAT-01",
            "span_m": 3.6,
            "bay_area_m2": 12.0,
            "dead_load_kpa": 0.8,
            "live_load_kpa": 4.0,
            "concentrated_equip_kg": 250.0,
            "beam_ei_nm2": 8.5e6,
            "beam_yield_moment_nm": 38000.0,
            "total_load_kpa": 5.0,
            "bending_deflection_mm": 1.29,
            "deflection_ratio_l_over": 2790.0,
            "structural_safety_factor": 4.69,
            "platform_cleared": True,
        }
    return {
        "platform_id": str(_first_present(plat, ("platform_id", "id"), "PLAT-01")),
        "span_m": round(_safe_float(_first_present(plat, ("span_m",), 3.6), 3.6), 2),
        "bay_area_m2": round(_safe_float(_first_present(plat, ("bay_area_m2",), 12.0), 12.0), 2),
        "dead_load_kpa": round(_safe_float(_first_present(plat, ("dead_load_kpa",), 0.8), 0.8), 2),
        "live_load_kpa": round(_safe_float(_first_present(plat, ("live_load_kpa",), 4.0), 4.0), 2),
        "concentrated_equip_kg": round(_safe_float(_first_present(plat, ("concentrated_equip_kg",), 250.0), 250.0), 1),
        "beam_ei_nm2": round(_safe_float(_first_present(plat, ("beam_ei_nm2",), 8.5e6), 8.5e6), 1),
        "beam_yield_moment_nm": round(_safe_float(_first_present(plat, ("beam_yield_moment_nm",), 38000.0), 38000.0), 1),
        "total_load_kpa": round(_safe_float(_first_present(plat, ("total_load_kpa",), 5.0), 5.0), 2),
        "bending_deflection_mm": round(_safe_float(_first_present(plat, ("bending_deflection_mm",), 1.29), 1.29), 3),
        "deflection_ratio_l_over": round(_safe_float(_first_present(plat, ("deflection_ratio_l_over",), 2790.0), 2790.0), 1),
        "structural_safety_factor": round(_safe_float(_first_present(plat, ("structural_safety_factor",), 4.69), 4.69), 3),
        "platform_cleared": bool(_first_present(plat, ("platform_cleared",), True)),
    }


def _normalize_scenic_flat(fl: Any, idx: int) -> Dict[str, Any]:
    """Normalizes ScenicFlatFireSpec or dict, strictly preserving finite 0.0 values."""
    return {
        "flat_id": str(_first_present(fl, ("flat_id", "id"), f"FLAT-{idx:02d}")),
        "material_class": _enum_val(
            _first_present(fl, ("material_class",), "class_a_treated_lauan_steel"),
            "class_a_treated_lauan_steel",
        ),
        "height_m": round(_safe_float(_first_present(fl, ("height_m",), 4.8), 4.8), 2),
        "width_m": round(_safe_float(_first_present(fl, ("width_m",), 3.6), 3.6), 2),
        "brace_lever_m": round(_safe_float(_first_present(fl, ("brace_lever_m",), 2.0), 2.0), 2),
        "draft_velocity_mps": round(_safe_float(_first_present(fl, ("draft_velocity_mps",), 3.5), 3.5), 2),
        "provided_ballast_kg": round(_safe_float(_first_present(fl, ("provided_ballast_kg",), 45.0), 45.0), 2),
        "required_ballast_kg": round(_safe_float(_first_present(fl, ("required_ballast_kg",), 22.0), 22.0), 2),
        "brace_safety_factor": round(_safe_float(_first_present(fl, ("brace_safety_factor",), 4.1), 4.1), 3),
        "nfpa701_certified": bool(_first_present(fl, ("nfpa701_certified",), True)),
        "flame_spread_index": _finite_int(_first_present(fl, ("flame_spread_index",), 12), 12),
        "smoke_developed_index": _finite_int(_first_present(fl, ("smoke_developed_index",), 95), 95),
        "cert_age_days": _finite_int(_first_present(fl, ("cert_age_days",), 45), 45),
        "fire_lane_clearance_m": round(_safe_float(_first_present(fl, ("fire_lane_clearance_m",), 1.50), 1.50), 2),
        "flat_fire_cleared": bool(_first_present(fl, ("flat_fire_cleared",), True)),
    }


def _normalize_stage_hvac(hvac: Any) -> Dict[str, Any]:
    """Normalizes StageHvacThermalSpec or dict, strictly preserving finite 0.0 values."""
    if hvac is None:
        return {
            "hvac_mode": "prechill_silent_flywheel_nc20",
            "stage_volume_m3": 9000.0,
            "lighting_heat_kw": 35.0,
            "led_wall_heat_kw": 25.0,
            "crew_headcount": 28,
            "total_heat_load_kw": 63.36,
            "required_cooling_tons": 18.02,
            "installed_cooling_tons": 35.0,
            "hvac_off_hold_sec": 45.0,
            "projected_stage_temp_rise_c": 0.26,
            "stage_noise_dba": 23.5,
            "hvac_cleared": True,
        }
    return {
        "hvac_mode": _enum_val(
            _first_present(hvac, ("hvac_mode",), "prechill_silent_flywheel_nc20"),
            "prechill_silent_flywheel_nc20",
        ),
        "stage_volume_m3": round(_safe_float(_first_present(hvac, ("stage_volume_m3",), 9000.0), 9000.0), 1),
        "lighting_heat_kw": round(_safe_float(_first_present(hvac, ("lighting_heat_kw",), 35.0), 35.0), 2),
        "led_wall_heat_kw": round(_safe_float(_first_present(hvac, ("led_wall_heat_kw",), 25.0), 25.0), 2),
        "crew_headcount": _finite_int(_first_present(hvac, ("crew_headcount",), 28), 28),
        "total_heat_load_kw": round(_safe_float(_first_present(hvac, ("total_heat_load_kw",), 63.36), 63.36), 2),
        "required_cooling_tons": round(_safe_float(_first_present(hvac, ("required_cooling_tons",), 18.02), 18.02), 2),
        "installed_cooling_tons": round(_safe_float(_first_present(hvac, ("installed_cooling_tons",), 35.0), 35.0), 2),
        "hvac_off_hold_sec": round(_safe_float(_first_present(hvac, ("hvac_off_hold_sec",), 45.0), 45.0), 1),
        "projected_stage_temp_rise_c": round(_safe_float(_first_present(hvac, ("projected_stage_temp_rise_c",), 0.26), 0.26), 3),
        "stage_noise_dba": round(_safe_float(_first_present(hvac, ("stage_noise_dba",), 23.5), 23.5), 2),
        "hvac_cleared": bool(_first_present(hvac, ("hvac_cleared",), True)),
    }


def synthesize_v237_set_construction_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes PM-FEAT-074 Set Construction, NFPA 701 Fire-Marshal & Stage HVAC state from MasterProductionBible."""
    manifest = getattr(bible, "master_set_construction", None)
    if manifest is None and hasattr(bible, "set_construction"):
        manifest = getattr(bible, "set_construction", None)
    if manifest is None and hasattr(bible, "scenic_construction_manifest"):
        manifest = getattr(bible, "scenic_construction_manifest", None)

    storytelling_mode = _enum_val(
        _first_present(manifest, ("storytelling_mode",), getattr(bible, "storytelling_mode", "A"))
        if manifest is not None
        else getattr(bible, "storytelling_mode", "A"),
        "A",
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"
    min_l_over_gate = MODE_B_MIN_DEFLECTION_L_OVER if mode_b else MODE_A_MIN_DEFLECTION_L_OVER
    min_struct_sf_gate = MODE_B_MIN_STRUCT_SF if mode_b else MODE_A_MIN_STRUCT_SF
    min_brace_sf_gate = MODE_B_MIN_BALLAST_SF if mode_b else MODE_A_MIN_BALLAST_SF
    max_dba_gate = MODE_B_MAX_STAGE_NOISE_DBA if mode_b else MODE_A_MAX_STAGE_NOISE_DBA
    max_temp_gate = MODE_B_MAX_STAGE_TEMP_RISE_C if mode_b else MODE_A_MAX_STAGE_TEMP_RISE_C

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(_first_present(manifest, ("scene_specs",), []) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "set_construction_spec", None) or getattr(sc, "scenic_construction_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for i, sp in enumerate(raw_specs, start=1):
            platform = _normalize_scenic_platform(_first_present(sp, ("platform",), None))
            raw_flats = list(_first_present(sp, ("flats",), []) or [])
            flats = [_normalize_scenic_flat(fl, fi) for fi, fl in enumerate(raw_flats, start=1)]
            hvac = _normalize_stage_hvac(_first_present(sp, ("hvac_thermal",), None))
            scenes_payload.append({
                "scene_index": _finite_int(_first_present(sp, ("scene_index",), i), i),
                "platform": platform,
                "flats": flats,
                "hvac_thermal": hvac,
                "clearance_status": _enum_val(_first_present(sp, ("clearance_status",), "cleared"), "cleared"),
                "prompt_token": str(_first_present(sp, ("prompt_token",), "")),
                "violations": [str(v) for v in list(_first_present(sp, ("violations",), []) or [])],
            })
    else:
        default_flats = [
            _normalize_scenic_flat({"flat_id": "FLAT-S01-HERO-01"}, 1),
            _normalize_scenic_flat(
                {
                    "flat_id": "FLAT-S01-CYC-02",
                    "material_class": "flame_retardant_cyclorama_muslin",
                    "height_m": 5.4,
                    "width_m": 4.2,
                    "provided_ballast_kg": 45.0,
                    "required_ballast_kg": 24.5,
                    "brace_safety_factor": 3.67,
                    "flame_spread_index": 14,
                    "smoke_developed_index": 110,
                    "fire_lane_clearance_m": 1.60,
                },
                2,
            ),
        ]
        scenes_payload.append({
            "scene_index": 1,
            "platform": _normalize_scenic_platform(None),
            "flats": default_flats,
            "hvac_thermal": _normalize_stage_hvac(None),
            "clearance_status": "cleared",
            "prompt_token": "",
            "violations": [],
        })

    tot_flats = sum(len(s["flats"]) for s in scenes_payload)
    min_sf = min((s["platform"]["structural_safety_factor"] for s in scenes_payload), default=0.0)
    min_l_over = min((s["platform"]["deflection_ratio_l_over"] for s in scenes_payload), default=0.0)
    tot_ballast = round(sum(fl["provided_ballast_kg"] for s in scenes_payload for fl in s["flats"]), 2)
    peak_tons = max((s["hvac_thermal"]["installed_cooling_tons"] for s in scenes_payload), default=0.0)
    max_dba = max((s["hvac_thermal"]["stage_noise_dba"] for s in scenes_payload), default=0.0)
    max_temp = max((s["hvac_thermal"]["projected_stage_temp_rise_c"] for s in scenes_payload), default=0.0)
    all_nfpa_ok = bool(scenes_payload) and all(
        bool(s["flats"])
        and all(
            fl["flat_fire_cleared"]
            and fl["nfpa701_certified"]
            and fl["flame_spread_index"] <= MAX_NFPA701_FSI
            and fl["smoke_developed_index"] <= MAX_NFPA701_SDI
            and fl["cert_age_days"] <= MAX_NFPA701_CERT_AGE_DAYS
            and fl["fire_lane_clearance_m"] >= MIN_FIRE_LANE_CLEARANCE_M - 1e-9
            for fl in s["flats"]
        )
        for s in scenes_payload
    )
    all_hvac_ok = bool(scenes_payload) and all(
        s["hvac_thermal"]["hvac_cleared"]
        and s["hvac_thermal"]["installed_cooling_tons"]
        >= s["hvac_thermal"]["required_cooling_tons"] * MIN_HVAC_TR_MARGIN_RATIO - 1e-9
        and (not mode_b or s["hvac_thermal"]["hvac_off_hold_sec"] >= MODE_B_MIN_HVAC_HOLD_SEC - 1e-9)
        for s in scenes_payload
    )
    manifest_violations = (
        [str(v) for v in list(_first_present(manifest, ("violations",), []) or [])]
        if manifest is not None
        else []
    )
    default_cleared = (
        bool(scenes_payload)
        and tot_flats > 0
        and all_nfpa_ok
        and all_hvac_ok
        and min_sf >= min_struct_sf_gate
        and min_l_over >= min_l_over_gate
        and max_dba <= max_dba_gate
        and max_temp <= max_temp_gate
        and not manifest_violations
    )

    return {
        "set_construction_token": str(
            _first_present(manifest, ("set_construction_token",), "SC-DEFAULT")
            if manifest is not None
            else "SC-DEFAULT"
        ),
        "project_title": str(
            _first_present(manifest, ("project_title",), getattr(bible, "project_title", "Omni Production"))
            if manifest is not None
            else getattr(bible, "project_title", "Omni Production")
        ),
        "domain_archetype": _enum_val(
            _first_present(manifest, ("domain_archetype",), getattr(bible, "domain_archetype", "architectural_sanctuary"))
            if manifest is not None
            else getattr(bible, "domain_archetype", "architectural_sanctuary"),
            "architectural_sanctuary",
        ),
        "storytelling_mode": mode_label,
        "mode_a_min_deflection_l_over": MODE_A_MIN_DEFLECTION_L_OVER,
        "mode_b_min_deflection_l_over": MODE_B_MIN_DEFLECTION_L_OVER,
        "min_deflection_l_over_threshold": min_l_over_gate,
        "mode_a_min_struct_sf": MODE_A_MIN_STRUCT_SF,
        "mode_b_min_struct_sf": MODE_B_MIN_STRUCT_SF,
        "min_structural_sf_threshold": min_struct_sf_gate,
        "mode_a_min_ballast_sf": MODE_A_MIN_BALLAST_SF,
        "mode_b_min_ballast_sf": MODE_B_MIN_BALLAST_SF,
        "min_brace_sf_threshold": min_brace_sf_gate,
        "nfpa701_max_flame_spread": MAX_NFPA701_FSI,
        "nfpa701_max_smoke_index": MAX_NFPA701_SDI,
        "nfpa701_max_cert_age_days": MAX_NFPA701_CERT_AGE_DAYS,
        "min_fire_lane_m": MIN_FIRE_LANE_CLEARANCE_M,
        "min_hvac_tr_margin_ratio": MIN_HVAC_TR_MARGIN_RATIO,
        "mode_a_max_stage_noise_dba": MODE_A_MAX_STAGE_NOISE_DBA,
        "mode_b_max_stage_noise_dba": MODE_B_MAX_STAGE_NOISE_DBA,
        "max_stage_dba_threshold": max_dba_gate,
        "mode_a_max_stage_temp_rise_c": MODE_A_MAX_STAGE_TEMP_RISE_C,
        "mode_b_max_stage_temp_rise_c": MODE_B_MAX_STAGE_TEMP_RISE_C,
        "max_stage_temp_rise_threshold_c": max_temp_gate,
        "mode_b_min_hvac_hold_sec": MODE_B_MIN_HVAC_HOLD_SEC,
        "total_flats_count": _finite_int(
            _first_present(manifest, ("total_flats_count",), tot_flats) if manifest is not None else tot_flats,
            tot_flats,
        ),
        "min_structural_sf": round(
            _safe_float(
                _first_present(manifest, ("min_structural_sf",), min_sf) if manifest is not None else min_sf,
                min_sf,
            ),
            3,
        ),
        "min_deflection_l_over": round(
            _safe_float(
                _first_present(manifest, ("min_deflection_l_over",), min_l_over) if manifest is not None else min_l_over,
                min_l_over,
            ),
            1,
        ),
        "total_ballast_kg": round(
            _safe_float(
                _first_present(manifest, ("total_ballast_kg",), tot_ballast) if manifest is not None else tot_ballast,
                tot_ballast,
            ),
            2,
        ),
        "peak_hvac_cooling_tons": round(
            _safe_float(
                _first_present(manifest, ("peak_hvac_cooling_tons",), peak_tons) if manifest is not None else peak_tons,
                peak_tons,
            ),
            2,
        ),
        "max_stage_noise_dba": round(
            _safe_float(
                _first_present(manifest, ("max_stage_noise_dba",), max_dba) if manifest is not None else max_dba,
                max_dba,
            ),
            2,
        ),
        "max_stage_temp_rise_c": round(
            _safe_float(
                _first_present(manifest, ("max_stage_temp_rise_c",), max_temp) if manifest is not None else max_temp,
                max_temp,
            ),
            3,
        ),
        "all_nfpa701_cleared": bool(
            _first_present(manifest, ("all_nfpa701_cleared",), all_nfpa_ok) if manifest is not None else all_nfpa_ok
        ),
        "all_hvac_cleared": bool(
            _first_present(manifest, ("all_hvac_cleared",), all_hvac_ok) if manifest is not None else all_hvac_ok
        ),
        "set_construction_cleared": bool(
            _first_present(manifest, ("set_construction_cleared",), default_cleared)
            if manifest is not None
            else default_cleared
        ),
        "open_construction_holds": _finite_int(
            _first_present(manifest, ("open_construction_holds",), len(manifest_violations))
            if manifest is not None
            else len(manifest_violations),
            len(manifest_violations),
        ),
        "clearance_status": _enum_val(
            _first_present(
                manifest,
                ("clearance_status",),
                "cleared" if default_cleared else "structural_deflection_hold",
            )
            if manifest is not None
            else ("cleared" if default_cleared else "structural_deflection_hold"),
            "cleared",
        ),
        "violations": manifest_violations,
        "scenes": scenes_payload,
    }


def build_v237_hud_css() -> str:
    """Returns CSS styles for Grip Rigging & Technocrane HUD and Set Construction & Stage HVAC HUD."""
    return """
    /* V237 Grip Rigging / Camera Crane & Set Construction / Stage HVAC HUD CSS */
    #modal-grip-crane-rigging, #modal-set-construction-scenic {
      display: none; position: fixed; z-index: 10057; left: 0; top: 0; width: 100%; height: 100%;
      background-color: rgba(8, 10, 16, 0.88); backdrop-filter: blur(10px);
    }
    #modal-grip-crane-rigging.open, #modal-set-construction-scenic.open {
      display: flex; align-items: center; justify-content: center;
    }
    .v237-dialog {
      background: #12151f; color: #f1f5f9; padding: 22px 24px; border-radius: 10px;
      border: 1px solid #2a3347; width: min(960px, 92vw); max-height: 88vh; overflow: auto;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65);
    }
    .v237-dialog:focus-visible, .v237-btn:focus-visible, .v237-scene-select:focus-visible {
      outline: 2px solid #38bdf8; outline-offset: 2px;
    }
    .v237-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      border-bottom: 1px solid #243045; padding-bottom: 12px; margin-bottom: 14px;
    }
    .v237-title { margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.03em; color: #f8fafc; }
    .v237-meta-row {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; font-size: 12px;
      font-family: var(--font-mono, monospace);
    }
    .v237-pill {
      padding: 4px 10px; border-radius: 999px; background: #1e293b; border: 1px solid #334155;
      color: #e2e8f0;
    }
    .v237-pill.ok { border-color: #10b981; color: #6ee7b7; }
    .v237-pill.warn { border-color: #ef4444; color: #fca5a5; }
    .v237-svg-wrap {
      background: #0b0e15; border: 1px solid #1f2937; border-radius: 8px; padding: 12px;
      margin-bottom: 14px; overflow-x: auto;
    }
    .v237-actions {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    }
    .v237-btn {
      background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 6px 12px; font-size: 12px; cursor: pointer; font-family: var(--font-mono, monospace);
    }
    .v237-btn:hover { background: #334155; border-color: #38bdf8; }
    .v237-scene-select {
      background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 5px 10px; font-size: 12px; font-family: var(--font-mono, monospace);
    }
    .v237-live-status {
      margin-top: 8px; font-size: 11px; color: #94a3b8; font-family: var(--font-mono, monospace);
      min-height: 16px;
    }
    """


def build_v237_hud_html(
    bible_or_gc: Any,
    sc_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds WCAG 2.2 AA HTML markup for Grip/Crane HUD and Set Construction/HVAC HUD modals."""
    if isinstance(bible_or_gc, dict) and sc_state is not None:
        gc_state = bible_or_gc
        set_state = sc_state
    else:
        gc_state = synthesize_v237_grip_crane_state(bible_or_gc)
        set_state = synthesize_v237_set_construction_state(bible_or_gc)

    # Grip & Crane state interpolation
    gc_tok = html_escape(str(gc_state.get("grip_crane_token", "")), quote=True)
    gc_status = html_escape(str(gc_state.get("clearance_status", "unverified")), quote=True)
    gc_ok = bool(gc_state.get("grip_crane_cleared", False)) and not (gc_state.get("violations") or [])
    gc_cls = "ok" if gc_ok else "warn"
    gc_sys = html_escape(str(gc_state.get("primary_support_system", "technocrane_30ft")), quote=True)
    gc_sf = _safe_float(gc_state.get("min_tip_over_safety_factor", 2.8), 2.8)
    gc_sf_cls = "ok" if gc_state.get("all_stability_cleared", False) else "warn"
    gc_kpa = _safe_float(gc_state.get("max_ground_bearing_kpa", 0.0), 0.0)
    gc_sag = _safe_float(gc_state.get("max_boom_tip_sag_mm", 0.0), 0.0)
    gc_pay = _safe_float(gc_state.get("max_head_payload_util_pct", 0.0), 0.0)
    gc_trans = _safe_float(gc_state.get("max_vibration_transmissibility", 0.0), 0.0)
    gc_head_cls = "ok" if gc_state.get("all_heads_cleared", False) else "warn"
    gc_mode = html_escape(str(gc_state.get("storytelling_mode", "A")), quote=True)

    # Set Construction & Stage HVAC state interpolation
    sc_tok = html_escape(str(set_state.get("set_construction_token", "")), quote=True)
    sc_status = html_escape(str(set_state.get("clearance_status", "unverified")), quote=True)
    sc_ok = bool(set_state.get("set_construction_cleared", False)) and not (set_state.get("violations") or [])
    sc_cls = "ok" if sc_ok else "warn"
    sc_flats = _finite_int(set_state.get("total_flats_count", 0), 0)
    sc_sf = _safe_float(set_state.get("min_structural_sf", 0.0), 0.0)
    sc_l_over = _safe_float(set_state.get("min_deflection_l_over", 0.0), 0.0)
    sc_ballast = _safe_float(set_state.get("total_ballast_kg", 0.0), 0.0)
    sc_tons = _safe_float(set_state.get("peak_hvac_cooling_tons", 0.0), 0.0)
    sc_dba = _safe_float(set_state.get("max_stage_noise_dba", 0.0), 0.0)
    sc_temp = _safe_float(set_state.get("max_stage_temp_rise_c", 0.0), 0.0)
    sc_nfpa_cls = "ok" if set_state.get("all_nfpa701_cleared", False) else "warn"
    sc_hvac_cls = "ok" if set_state.get("all_hvac_cleared", False) else "warn"
    sc_mode = html_escape(str(set_state.get("storytelling_mode", "A")), quote=True)

    gc_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_index", i), i)}">Scene {_finite_int(sc.get("scene_index", i), i)} '
        f'({html_escape(str(sc.get("support_system", "")), quote=True)} · SF {_safe_float((sc.get("boom_stability") or {}).get("tip_over_safety_factor", 0.0), 0.0):.2f}x)</option>'
        for i, sc in enumerate(gc_state.get("scenes", []) or [], start=1)
    )
    sc_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_index", i), i)}">Scene {_finite_int(sc.get("scene_index", i), i)} '
        f'({len(sc.get("flats") or [])} flats · L/{_safe_float((sc.get("platform") or {}).get("deflection_ratio_l_over", 0.0), 0.0):.0f})</option>'
        for i, sc in enumerate(set_state.get("scenes", []) or [], start=1)
    )

    return f"""
    <!-- Grip Rigging, Camera Crane & Technocrane Load HUD (PM-FEAT-073) -->
    <div id="modal-grip-crane-rigging" role="dialog" aria-modal="true" aria-labelledby="v237-gc-title" aria-hidden="true" tabindex="-1">
      <div class="v237-dialog" role="document" tabindex="0">
        <div class="v237-header">
          <h2 id="v237-gc-title" class="v237-title">Grip Rigging, Camera Crane &amp; Technocrane Load HUD [Shift+F10]</h2>
          <button type="button" class="v237-btn" onclick="closeAllV237HUDs(true)" aria-label="Close Grip Crane Rigging HUD">Close</button>
        </div>
        <div class="v237-meta-row">
          <span class="v237-pill {gc_cls}">Status: {gc_status}</span>
          <span class="v237-pill">Token: {gc_tok}</span>
          <span class="v237-pill">Mode: {gc_mode}</span>
          <span class="v237-pill">Rig: {gc_sys}</span>
          <span class="v237-pill {gc_sf_cls}">Min Tip-Over SF: {gc_sf:.2f}x</span>
          <span class="v237-pill">Max Bearing: {gc_kpa:.1f} kPa</span>
          <span class="v237-pill">Max Boom Sag: {gc_sag:.2f} mm</span>
          <span class="v237-pill {gc_head_cls}">Head Payload: {gc_pay:.1f}%</span>
          <span class="v237-pill {gc_head_cls}">Max Transmissibility: {gc_trans:.2f}</span>
        </div>
        <div class="v237-svg-wrap">
          <svg id="grip-crane-stability-svg" viewBox="0 0 760 260" width="100%" height="260" role="img" aria-label="Boom Tip-Over Safety Factor Gauge, Euler-Bernoulli Cantilever Sag Curve, Outrigger Ground-Bearing kPa Bar, and Stabilized Head Vibration Transmissibility Curve with Resonance Band"></svg>
        </div>
        <div class="v237-actions">
          <label for="v237-gc-scene-select">Scene:
            <select id="v237-gc-scene-select" class="v237-scene-select" onchange="renderV237GripCraneSVG(parseInt(this.value, 10))">{gc_opts}</select>
          </label>
          <div>
            <button type="button" class="v237-btn" onclick="window.downloadV237GripCraneCSV()">Download Grip/Crane CSV</button>
            <button type="button" class="v237-btn" onclick="window.downloadV237GripCraneJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v237-gc-live-status" class="v237-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>

    <!-- Set Construction, Stage Build & Scenic Rigging HUD (PM-FEAT-074) -->
    <div id="modal-set-construction-scenic" role="dialog" aria-modal="true" aria-labelledby="v237-sc-title" aria-hidden="true" tabindex="-1">
      <div class="v237-dialog" role="document" tabindex="0">
        <div class="v237-header">
          <h2 id="v237-sc-title" class="v237-title">Set Construction, Stage Build &amp; Scenic Rigging HUD [Shift+F1]</h2>
          <button type="button" class="v237-btn" onclick="closeAllV237HUDs(true)" aria-label="Close Set Construction Scenic HUD">Close</button>
        </div>
        <div class="v237-meta-row">
          <span class="v237-pill {sc_cls}">Status: {sc_status}</span>
          <span class="v237-pill">Token: {sc_tok}</span>
          <span class="v237-pill">Mode: {sc_mode}</span>
          <span class="v237-pill">Flats: {sc_flats}</span>
          <span class="v237-pill">Min Struct SF: {sc_sf:.2f}x</span>
          <span class="v237-pill">Min Deflection: L/{sc_l_over:.0f}</span>
          <span class="v237-pill">Total Ballast: {sc_ballast:.1f} kg</span>
          <span class="v237-pill {sc_hvac_cls}">HVAC: {sc_tons:.1f} T / {sc_dba:.1f} dBA / +{sc_temp:.2f} &deg;C</span>
          <span class="v237-pill {sc_nfpa_cls}">NFPA 701: {"CLEARED" if set_state.get("all_nfpa701_cleared", False) else "HOLD"}</span>
        </div>
        <div class="v237-svg-wrap">
          <svg id="set-construction-hvac-svg" viewBox="0 0 760 260" width="100%" height="260" role="img" aria-label="Platform Beam Deflection Curve vs L/360 and L/480, Scenic Flat Draft-Tipping and Ballast Equilibrium, Stage HVAC Cooling Tons and 40s Flywheel Delta-T / NC-20 dBA Meter, and NFPA 701 Class-A and 1.22m Fire-Lane Badge"></svg>
        </div>
        <div class="v237-actions">
          <label for="v237-sc-scene-select">Scene:
            <select id="v237-sc-scene-select" class="v237-scene-select" onchange="renderV237SetConstructionSVG(parseInt(this.value, 10))">{sc_opts}</select>
          </label>
          <div>
            <button type="button" class="v237-btn" onclick="window.downloadV237SetConstructionCSV()">Download Set Construction CSV</button>
            <button type="button" class="v237-btn" onclick="window.downloadV237SetConstructionJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v237-sc-live-status" class="v237-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>
    """


def build_v237_hud_js(
    bible_or_gc: Any,
    sc_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds JavaScript controllers and interactive 4-panel SVG visualizations for v237 HUDs."""
    if isinstance(bible_or_gc, dict) and sc_state is not None:
        gc_state = bible_or_gc
        set_state = sc_state
    else:
        gc_state = synthesize_v237_grip_crane_state(bible_or_gc)
        set_state = synthesize_v237_set_construction_state(bible_or_gc)

    js_template = r"""
    window.v237GripCraneData = __GRIP_CRANE_JSON__;
    window.v237SetConstructionData = __SET_CONSTRUCTION_JSON__;
    window.v237AppVersion = __APP_VERSION__;

    window.v237GripCraneOpen = false;
    window.v237SetConstructionOpen = false;
    window.v237LastFocus = null;
    window._v237Initialized = false;
    window.v237ActiveScene = 1;

    function _v237Num(v, fb) {
      if (v === null || v === '' || v === undefined || typeof v === 'boolean') return fb;
      const n = Number(v);
      return Number.isFinite(n) ? n : fb;
    }

    function _v237Esc(val) {
      return String(val == null ? '' : val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function _v237IsModeB(modeVal) {
      const s = String(modeVal == null ? 'A' : modeVal).trim();
      return /^(?:MODE[\s_-]*B\b|B\b)|\b(?:CONTINUOUS|EXTENSION|ONER)\b/i.test(s);
    }

    function _v237IsInsideV237Modal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(el.closest('#modal-grip-crane-rigging') || el.closest('#modal-set-construction-scenic'));
    }

    function _v237IsInsideAnyModal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(
        _v237IsInsideV237Modal(el) ||
        el.closest('[role="dialog"]')
      );
    }

    function _v237IsUsableFocusTarget(el) {
      return Boolean(
        el &&
        el !== document.body &&
        el !== document.documentElement &&
        typeof el.focus === 'function' &&
        document.contains(el) &&
        !_v237IsInsideAnyModal(el)
      );
    }

    function _v237CaptureOpenerFocus(fallbackBtnId) {
      const active = document.activeElement;
      if (_v237IsUsableFocusTarget(active)) {
        window.v237LastFocus = active;
        return;
      }
      if (_v237IsUsableFocusTarget(window.v237LastFocus)) {
        return;
      }
      if (fallbackBtnId) {
        const fb = document.getElementById(fallbackBtnId);
        if (_v237IsUsableFocusTarget(fb)) {
          window.v237LastFocus = fb;
        }
      }
    }

    function _v237RestoreOpenerFocus(fallbackBtnId) {
      let target = window.v237LastFocus;
      window.v237LastFocus = null;
      if (!_v237IsUsableFocusTarget(target) && fallbackBtnId) {
        const fb = document.getElementById(fallbackBtnId);
        if (_v237IsUsableFocusTarget(fb)) {
          target = fb;
        }
      }
      if (_v237IsUsableFocusTarget(target)) {
        try { target.focus(); } catch (_) {}
      }
    }

    function _v237SyncLauncherBtn(btnId, isOpen) {
      const btn = document.getElementById(btnId);
      if (!btn) return;
      btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      if (isOpen) btn.classList.add('active');
      else btn.classList.remove('active');
    }

    function _v237Announce(elId, msg) {
      const el = document.getElementById(elId);
      if (el) el.textContent = msg;
    }

    function _v237Notify(msg, liveElId) {
      if (liveElId) _v237Announce(liveElId, msg);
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

    function renderV237GripCraneSVG(sceneIdx) {
      const svg = document.getElementById('grip-crane-stability-svg');
      if (!svg) return;
      const manifest = window.v237GripCraneData || {};
      const scenes = manifest.scenes || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="130" fill="#94a3b8" font-size="13">No grip crane rigging scenes configured</text>';
        return;
      }

      const modeStr = String(manifest.storytelling_mode || 'A').trim().toUpperCase();
      const isModeB = _v237IsModeB(modeStr);
      const modeASf = _v237Num(manifest.mode_a_min_tip_over_sf, 2.0);
      const modeBSf = _v237Num(manifest.mode_b_min_tip_over_sf, 2.5);
      const activeSfGate = _v237Num(manifest.min_tip_over_sf_threshold, isModeB ? modeBSf : modeASf);
      const maxFloorUtilGate = _v237Num(
        manifest.max_floor_util_threshold_pct,
        isModeB ? _v237Num(manifest.mode_b_max_floor_util_pct, 80.0) : _v237Num(manifest.mode_a_max_floor_util_pct, 95.0)
      );
      const modeASag = _v237Num(manifest.mode_a_max_boom_sag_mm, 15.0);
      const modeBSag = _v237Num(manifest.mode_b_max_boom_sag_mm, 8.0);
      const activeSagGate = _v237Num(manifest.max_boom_sag_threshold_mm, isModeB ? modeBSag : modeASag);
      const maxPayloadGate = _v237Num(
        manifest.max_head_payload_threshold_pct,
        isModeB ? _v237Num(manifest.mode_b_max_head_util_pct, 80.0) : _v237Num(manifest.mode_a_max_head_util_pct, 90.0)
      );
      const maxTransGate = _v237Num(
        manifest.max_transmissibility_threshold,
        isModeB ? _v237Num(manifest.mode_b_max_transmissibility, 0.20) : _v237Num(manifest.mode_a_max_transmissibility, 0.35)
      );
      const maxTrackLevelGate = _v237Num(
        manifest.max_track_level_threshold_mm_m,
        isModeB ? _v237Num(manifest.mode_b_max_track_level_mm_m, 0.5) : _v237Num(manifest.mode_a_max_track_level_mm_m, 1.0)
      );
      const maxHeadDba = _v237Num(
        manifest.max_head_dba_threshold,
        isModeB ? _v237Num(manifest.mode_b_max_head_dba, 28.0) : _v237Num(manifest.mode_a_max_head_dba, 34.0)
      );
      const resLow = _v237Num(manifest.resonance_ratio_low, 0.75);
      const resHigh = _v237Num(manifest.resonance_ratio_high, 1.35);
      const maxSafeWind = _v237Num(manifest.max_safe_wind_gust_mps, 18.0);

      const boom = sc.boom_stability || {};
      const dolly = sc.dolly_head || {};
      const violations = Array.isArray(sc.violations) ? sc.violations : [];

      const extM = Math.max(0.1, _v237Num(boom.boom_extension_m, 7.5));
      const tipSf = _v237Num(boom.tip_over_safety_factor, 2.8);
      const cwKg = _v237Num(boom.counterweight_kg, 620.0);
      const windMps = _v237Num(boom.wind_gust_mps, 3.0);
      const sagMm = _v237Num(boom.boom_tip_sag_mm, 5.2);
      const bearKpa = _v237Num(boom.ground_bearing_kpa, 11.2);
      const allowKpa = Math.max(1.0, _v237Num(boom.floor_allowable_kpa, 250.0));
      const floorUtilPct = _v237Num(boom.floor_utilization_pct, (bearKpa / allowKpa) * 100.0);

      const headType = String(dolly.head_type || 'libra_3axis_stabilized');
      const headPayPct = _v237Num(dolly.head_payload_util_pct, 48.9);
      const trackLevelMmM = _v237Num(dolly.track_level_error_mm_per_m, 0.35);
      const fnHz = Math.max(0.1, _v237Num(dolly.isolator_natural_freq_hz, 3.0));
      const fExcHz = Math.max(0.0, _v237Num(dolly.excitation_freq_hz, 12.0));
      const zeta = Math.max(0.02, _v237Num(dolly.damping_ratio_zeta, 0.18));
      const trans = _v237Num(dolly.vibration_transmissibility, 0.11);
      const inRes = Boolean(dolly.in_resonance_band);
      const headDba = _v237Num(dolly.head_acoustic_dba, 24.0);
      const freqRatio = fExcHz / fnHz;

      const windOk = windMps <= maxSafeWind + 1e-9;
      const sfOk = tipSf >= activeSfGate - 1e-9;
      const sagOk = sagMm <= activeSagGate + 1e-9;
      const floorOk = floorUtilPct <= maxFloorUtilGate + 1e-9 && bearKpa <= allowKpa + 1e-9;
      const trackOk = trackLevelMmM <= maxTrackLevelGate + 1e-9;
      const headOk =
        Boolean(dolly.head_cleared) &&
        !inRes &&
        trans <= maxTransGate + 1e-9 &&
        headPayPct <= maxPayloadGate + 1e-9 &&
        headDba <= maxHeadDba + 1e-9 &&
        trackOk;
      const cleared =
        String(sc.clearance_status || '').toLowerCase() === 'cleared' &&
        windOk && sfOk && sagOk && floorOk && headOk && violations.length === 0;
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Panel A (Top-Left): Boom Tip-Over Safety Factor Gauge (x=24..364, y=50..112)
      const sfX = 24;
      const sfW = 340;
      const sfMax = Math.max(4.5, tipSf * 1.15);
      const sfBarW = Math.min(sfW, Math.max(4, Math.round((Math.max(0, tipSf) / sfMax) * sfW)));
      const sfModeAX = sfX + Math.min(sfW, Math.round((modeASf / sfMax) * sfW));
      const sfModeBX = sfX + Math.min(sfW, Math.round((modeBSf / sfMax) * sfW));
      const sfCol = sfOk ? '#10b981' : '#ef4444';

      // Panel B (Bottom-Left): Euler-Bernoulli Cantilever Sag Curve (x=24..364, y=140..210)
      const sgX = 24;
      const sgY = 142;
      const sgW = 340;
      const sgH = 66;
      const sagMax = Math.max(20.0, sagMm * 1.25, modeASag * 1.2);
      const yForSag = (mm) => Math.round(sgY + 6 + (Math.min(sagMax, Math.max(0, mm)) / sagMax) * (sgH - 12));
      const sagPts = [];
      for (let step = 0; step <= 20; step += 1) {
        const xi = step / 20.0;
        const px = sgX + Math.round(xi * sgW);
        const wMm = sagMm * (0.5 * (3 * xi * xi - xi * xi * xi));
        sagPts.push((step === 0 ? 'M ' : 'L ') + px + ' ' + yForSag(wMm));
      }
      const sagModeAY = yForSag(modeASag);
      const sagModeBY = yForSag(modeBSag);
      const sagCol = sagOk ? '#38bdf8' : '#ef4444';

      // Panel C (Top-Right): Outrigger Ground-Bearing kPa Bar (x=392..736, y=50..112)
      const flX = 392;
      const flW = 344;
      const flUtilClamped = Math.min(100.0, Math.max(0.0, floorUtilPct));
      const flBarW = Math.min(flW, Math.max(4, Math.round((flUtilClamped / 100.0) * flW)));
      const flGateX = flX + Math.round((maxFloorUtilGate / 100.0) * flW);
      const flCol = floorOk ? '#10b981' : '#ef4444';

      // Panel D (Bottom-Right): Stabilized Head Vibration Transmissibility Curve with Resonance Band (x=392..736, y=142..208)
      const trX = 392;
      const trY = 142;
      const trW = 344;
      const trH = 66;
      const rMax = 5.0;
      const tMax = 3.5;
      const xForR = (r) => Math.round(trX + (Math.min(rMax, Math.max(0, r)) / rMax) * trW);
      const yForT = (t) => Math.round(trY + trH - (Math.min(tMax, Math.max(0, t)) / tMax) * trH);
      const resX1 = xForR(resLow);
      const resX2 = xForR(resHigh);
      const trPts = [];
      for (let step = 0; step <= 30; step += 1) {
        const r = (step / 30.0) * rMax;
        const num = Math.sqrt(1 + Math.pow(2 * zeta * r, 2));
        const den = Math.sqrt(Math.pow(1 - r * r, 2) + Math.pow(2 * zeta * r, 2));
        const tv = den > 1e-6 ? num / den : tMax;
        trPts.push((step === 0 ? 'M ' : 'L ') + xForR(r) + ' ' + yForT(tv));
      }
      const opX = xForR(freqRatio);
      const opY = yForT(trans);
      const trCol = headOk ? '#10b981' : '#ef4444';

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="260" fill="#0b0e15"/>' +
        '<text x="24" y="24" fill="#38bdf8" font-size="12" font-family="monospace">SCENE ' + _v237Esc(sc.scene_index) + ' | MODE ' + _v237Esc(modeStr) + ' | ' + _v237Esc(sc.support_system).toUpperCase() + ' (' + extM.toFixed(1) + 'm) | WIND ' + windMps.toFixed(1) + ' m/s</text>' +
        '<rect x="598" y="8" width="138" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="667" y="24" text-anchor="middle" fill="' + badgeColor + '" font-size="10.5" font-family="monospace">' + _v237Esc(sc.clearance_status) + '</text>' +

        // Panel A: Boom Tip-Over SF Gauge
        '<text x="24" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">Boom Tip-Over SF: ' + tipSf.toFixed(2) + 'x (CW ' + cwKg.toFixed(0) + ' kg | Gate &ge;' + activeSfGate.toFixed(1) + 'x)</text>' +
        '<rect x="' + sfX + '" y="58" width="' + sfW + '" height="20" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + sfX + '" y="58" width="' + sfBarW + '" height="20" rx="4" fill="' + sfCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + sfModeAX + '" y1="53" x2="' + sfModeAX + '" y2="83" stroke="#f59e0b" stroke-width="1.6" stroke-dasharray="3 2"/>' +
        '<line x1="' + sfModeBX + '" y1="53" x2="' + sfModeBX + '" y2="83" stroke="#ef4444" stroke-width="1.6" stroke-dasharray="3 2"/>' +
        '<text x="' + sfModeAX + '" y="96" text-anchor="middle" fill="#fcd34d" font-size="8.5" font-family="monospace">Mode A 2.0x</text>' +
        '<text x="' + sfModeBX + '" y="96" text-anchor="middle" fill="#fca5a5" font-size="8.5" font-family="monospace">Mode B 2.5x</text>' +

        // Panel B: Euler-Bernoulli Sag Curve
        '<text x="24" y="134" fill="#cbd5e1" font-size="10.5" font-family="monospace">Euler-Bernoulli Tip Sag: ' + sagMm.toFixed(2) + ' mm (Limit &le;' + activeSagGate.toFixed(0) + ' mm)</text>' +
        '<rect x="' + sgX + '" y="' + sgY + '" width="' + sgW + '" height="' + sgH + '" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<line x1="' + sgX + '" y1="' + yForSag(0) + '" x2="' + (sgX + sgW) + '" y2="' + yForSag(0) + '" stroke="#334155" stroke-width="1"/>' +
        '<line x1="' + sgX + '" y1="' + sagModeBY + '" x2="' + (sgX + sgW) + '" y2="' + sagModeBY + '" stroke="#ef4444" stroke-width="1.2" stroke-dasharray="3 2"/>' +
        '<text x="' + (sgX + sgW - 4) + '" y="' + (sagModeBY - 3) + '" text-anchor="end" fill="#fca5a5" font-size="8" font-family="monospace">Mode B ' + modeBSag.toFixed(0) + 'mm</text>' +
        '<line x1="' + sgX + '" y1="' + sagModeAY + '" x2="' + (sgX + sgW) + '" y2="' + sagModeAY + '" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="4 2"/>' +
        '<text x="' + (sgX + sgW - 4) + '" y="' + (sagModeAY - 3) + '" text-anchor="end" fill="#fcd34d" font-size="8" font-family="monospace">Mode A ' + modeASag.toFixed(0) + 'mm</text>' +
        '<path d="' + sagPts.join(' ') + '" fill="none" stroke="' + sagCol + '" stroke-width="2.2"/>' +
        '<circle cx="' + (sgX + sgW) + '" cy="' + yForSag(sagMm) + '" r="3.5" fill="' + sagCol + '"/>' +

        // Panel C: Outrigger Ground-Bearing kPa Bar
        '<text x="' + flX + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">Outrigger Bearing: ' + bearKpa.toFixed(1) + ' / ' + allowKpa.toFixed(0) + ' kPa (' + floorUtilPct.toFixed(1) + '%)</text>' +
        '<rect x="' + flX + '" y="58" width="' + flW + '" height="20" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + flX + '" y="58" width="' + flBarW + '" height="20" rx="4" fill="' + flCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + flGateX + '" y1="53" x2="' + flGateX + '" y2="83" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="3 2"/>' +
        '<text x="' + flX + '" y="96" fill="#94a3b8" font-size="9" font-family="monospace">Surface: ' + _v237Esc(boom.floor_surface) + ' | Pads: ' + _v237Num(boom.outrigger_pad_count, 4) + '</text>' +

        // Panel D: Stabilized Head Vibration Transmissibility Curve
        '<text x="' + trX + '" y="134" fill="#cbd5e1" font-size="10.5" font-family="monospace">Head Transmissibility T=' + trans.toFixed(2) + ' (r=' + freqRatio.toFixed(2) + ' | ' + headPayPct.toFixed(0) + '% load | ' + headDba.toFixed(1) + ' dBA)</text>' +
        '<rect x="' + trX + '" y="' + trY + '" width="' + trW + '" height="' + trH + '" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<rect x="' + resX1 + '" y="' + trY + '" width="' + Math.max(4, resX2 - resX1) + '" height="' + trH + '" fill="#ef4444" fill-opacity="0.22"/>' +
        '<text x="' + Math.round((resX1 + resX2) / 2) + '" y="' + (trY + 12) + '" text-anchor="middle" fill="#fca5a5" font-size="8" font-family="monospace">RESONANCE</text>' +
        '<line x1="' + trX + '" y1="' + yForT(1.0) + '" x2="' + (trX + trW) + '" y2="' + yForT(1.0) + '" stroke="#475569" stroke-width="1" stroke-dasharray="3 3"/>' +
        '<path d="' + trPts.join(' ') + '" fill="none" stroke="#818cf8" stroke-width="1.8"/>' +
        '<circle cx="' + opX + '" cy="' + opY + '" r="4.2" fill="' + trCol + '" stroke="#0b0e15" stroke-width="1"/>' +

        // Footer
        '<line x1="24" y1="220" x2="736" y2="220" stroke="#1f2937" stroke-width="1"/>' +
        '<text x="24" y="238" fill="#cbd5e1" font-size="10" font-family="monospace">Head: ' + _v237Esc(headType) + ' | Track: ' + _v237Num(dolly.track_length_m, 0).toFixed(1) + 'm (lvl ' + _v237Num(dolly.track_level_error_mm_per_m, 0).toFixed(2) + ' mm/m) | Resonance: ' + (inRes ? 'LOCKOUT HOLD' : 'ISOLATED') + '</text>' +
        '<text x="24" y="253" fill="' + (violations.length ? '#fca5a5' : '#94a3b8') + '" font-size="10" font-family="monospace">Violations: ' + (violations.length ? _v237Esc(violations[0]) : 'None — Boom Tip-Over, Cantilever Sag, Floor Bearing &amp; Head Isolation Cleared') + '</text>';

      _v237Announce('v237-gc-live-status', 'Grip/Crane Scene ' + sc.scene_index + ': SF ' + tipSf.toFixed(2) + 'x, sag ' + sagMm.toFixed(2) + ' mm, bearing ' + bearKpa.toFixed(1) + ' kPa, T=' + trans.toFixed(2) + ' (' + sc.clearance_status + ')');
    }

    function renderV237SetConstructionSVG(sceneIdx) {
      const svg = document.getElementById('set-construction-hvac-svg');
      if (!svg) return;
      const manifest = window.v237SetConstructionData || {};
      const scenes = manifest.scenes || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="130" fill="#94a3b8" font-size="13">No set construction scenes configured</text>';
        return;
      }

      const modeStr = String(manifest.storytelling_mode || 'A').trim().toUpperCase();
      const isModeB = _v237IsModeB(modeStr);
      const modeALOver = _v237Num(manifest.mode_a_min_deflection_l_over, 360.0);
      const modeBLOver = _v237Num(manifest.mode_b_min_deflection_l_over, 480.0);
      const activeLOverGate = _v237Num(manifest.min_deflection_l_over_threshold, isModeB ? modeBLOver : modeALOver);
      const minStructSfGate = _v237Num(
        manifest.min_structural_sf_threshold,
        isModeB ? _v237Num(manifest.mode_b_min_struct_sf, 3.0) : _v237Num(manifest.mode_a_min_struct_sf, 2.5)
      );
      const minBraceSfGate = _v237Num(
        manifest.min_brace_sf_threshold,
        isModeB ? _v237Num(manifest.mode_b_min_ballast_sf, 2.5) : _v237Num(manifest.mode_a_min_ballast_sf, 2.0)
      );
      const maxFlameIdx = _v237Num(manifest.nfpa701_max_flame_spread, 25);
      const maxSmokeIdx = _v237Num(manifest.nfpa701_max_smoke_index, 450);
      const maxCertAgeDays = _v237Num(manifest.nfpa701_max_cert_age_days, 365);
      const minFireLaneM = _v237Num(manifest.min_fire_lane_m, 1.22);
      const minHvacMargin = _v237Num(manifest.min_hvac_tr_margin_ratio, 1.15);
      const maxDbaGate = _v237Num(
        manifest.max_stage_dba_threshold,
        isModeB ? _v237Num(manifest.mode_b_max_stage_noise_dba, 26.0) : _v237Num(manifest.mode_a_max_stage_noise_dba, 32.0)
      );
      const maxTempGate = _v237Num(
        manifest.max_stage_temp_rise_threshold_c,
        isModeB ? _v237Num(manifest.mode_b_max_stage_temp_rise_c, 1.5) : _v237Num(manifest.mode_a_max_stage_temp_rise_c, 2.5)
      );
      const modeBMinHoldSec = _v237Num(manifest.mode_b_min_hvac_hold_sec, 40.0);

      const plat = sc.platform || {};
      const flats = Array.isArray(sc.flats) ? sc.flats : [];
      const hvac = sc.hvac_thermal || {};
      const violations = Array.isArray(sc.violations) ? sc.violations : [];

      const spanM = Math.max(0.5, _v237Num(plat.span_m, 3.6));
      const totalLoadKpa = _v237Num(plat.total_load_kpa, 5.0);
      const deflMm = _v237Num(plat.bending_deflection_mm, 1.29);
      const lOver = _v237Num(plat.deflection_ratio_l_over, 2790.0);
      const structSf = _v237Num(plat.structural_safety_factor, 4.69);
      const limitModeAMm = (spanM * 1000.0) / modeALOver;
      const limitModeBMm = (spanM * 1000.0) / modeBLOver;
      const platOk = Boolean(plat.platform_cleared) && lOver >= activeLOverGate - 1e-9 && structSf >= minStructSfGate - 1e-9;

      const provBallast = flats.reduce((acc, f) => acc + _v237Num(f.provided_ballast_kg, 0.0), 0.0);
      const reqBallast = flats.reduce((acc, f) => acc + _v237Num(f.required_ballast_kg, 0.0), 0.0);
      const minBraceSf = flats.length ? Math.min.apply(null, flats.map((f) => _v237Num(f.brace_safety_factor, 0.0))) : 0.0;
      const maxDraftMps = flats.length ? Math.max.apply(null, flats.map((f) => _v237Num(f.draft_velocity_mps, 0.0))) : 0.0;
      const ballastOk =
        flats.length > 0 &&
        flats.every(
          (f) =>
            _v237Num(f.provided_ballast_kg, 0.0) >= _v237Num(f.required_ballast_kg, 0.0) - 1e-9 &&
            _v237Num(f.brace_safety_factor, 0.0) >= minBraceSfGate - 1e-9
        );

      const allNfpaCert = flats.length > 0 && flats.every((f) => Boolean(f.nfpa701_certified) && Boolean(f.flat_fire_cleared));
      const maxFsi = flats.length ? Math.max.apply(null, flats.map((f) => _v237Num(f.flame_spread_index, 0))) : 0;
      const maxSdi = flats.length ? Math.max.apply(null, flats.map((f) => _v237Num(f.smoke_developed_index, 0))) : 0;
      const maxCertAge = flats.length ? Math.max.apply(null, flats.map((f) => _v237Num(f.cert_age_days, 0))) : 9999;
      const minLaneM = flats.length ? Math.min.apply(null, flats.map((f) => _v237Num(f.fire_lane_clearance_m, 0.0))) : 0.0;
      const primaryMat = flats.length ? String(flats[0].material_class || 'class_a_treated_lauan_steel') : 'none';
      const fireOk =
        flats.length > 0 &&
        allNfpaCert &&
        maxFsi <= maxFlameIdx &&
        maxSdi <= maxSmokeIdx &&
        maxCertAge <= maxCertAgeDays &&
        minLaneM >= minFireLaneM - 1e-9;

      const heatKw = _v237Num(hvac.total_heat_load_kw, 63.36);
      const reqTons = _v237Num(hvac.required_cooling_tons, 18.02);
      const instTons = Math.max(0.1, _v237Num(hvac.installed_cooling_tons, 35.0));
      const holdSec = _v237Num(hvac.hvac_off_hold_sec, 45.0);
      const tempRise = _v237Num(hvac.projected_stage_temp_rise_c, 0.26);
      const noiseDba = _v237Num(hvac.stage_noise_dba, 23.5);
      const hvacMarginOk = instTons >= reqTons * minHvacMargin - 1e-9;
      const holdOk = !isModeB || holdSec >= modeBMinHoldSec - 1e-9;
      const hvacOk =
        Boolean(hvac.hvac_cleared) &&
        hvacMarginOk &&
        holdOk &&
        noiseDba <= maxDbaGate + 1e-9 &&
        tempRise <= maxTempGate + 1e-9;

      const cleared =
        String(sc.clearance_status || '').toLowerCase() === 'cleared' &&
        platOk && ballastOk && fireOk && hvacOk && violations.length === 0;
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Panel A (Top-Left): Platform Beam Deflection Curve vs L/360 & L/480 (x=24..364, y=54..116)
      const pX = 24;
      const pY = 56;
      const pW = 340;
      const pH = 58;
      const deflScaleMax = Math.max(limitModeAMm * 1.25, deflMm * 1.3, 4.0);
      const yForDefl = (mm) => Math.round(pY + 6 + (Math.min(deflScaleMax, Math.max(0, mm)) / deflScaleMax) * (pH - 12));
      const beamPts = [];
      for (let step = 0; step <= 24; step += 1) {
        const xi = step / 24.0;
        const px = pX + Math.round(xi * pW);
        const wMm = deflMm * Math.sin(Math.PI * xi);
        beamPts.push((step === 0 ? 'M ' : 'L ') + px + ' ' + yForDefl(wMm));
      }
      const l360Y = yForDefl(limitModeAMm);
      const l480Y = yForDefl(limitModeBMm);
      const platCol = platOk ? '#38bdf8' : '#ef4444';

      // Panel B (Bottom-Left): Scenic Flat Draft-Tipping & Ballast Equilibrium (x=24..364, y=142..208)
      const bX = 24;
      const bW = 340;
      const balScaleMax = Math.max(provBallast * 1.2, reqBallast * 1.35, 20.0);
      const provW = Math.min(bW, Math.max(4, Math.round((Math.max(0, provBallast) / balScaleMax) * bW)));
      const reqX = bX + Math.min(bW, Math.round((Math.max(0, reqBallast) / balScaleMax) * bW));
      const balCol = ballastOk ? '#10b981' : '#ef4444';

      // Panel C (Top-Right): Stage HVAC Cooling Tons & 40s Flywheel Delta-T / NC-20 dBA Meter (x=392..736, y=54..120)
      const hX = 392;
      const hW = 344;
      const tonScaleMax = Math.max(instTons * 1.15, reqTons * 1.2, 10.0);
      const reqTonW = Math.min(hW, Math.max(4, Math.round((Math.max(0, reqTons) / tonScaleMax) * hW)));
      const instTonX = hX + Math.min(hW, Math.round((instTons / tonScaleMax) * hW));
      const hvacCol = hvacOk ? '#10b981' : '#ef4444';

      // Panel D (Bottom-Right): NFPA 701 Class-A & 1.22m Fire-Lane Badge (x=392..736, y=144..206)
      const fireCol = fireOk ? '#10b981' : '#ef4444';

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="260" fill="#0b0e15"/>' +
        '<text x="24" y="24" fill="#38bdf8" font-size="12" font-family="monospace">SCENE ' + _v237Esc(sc.scene_index) + ' | MODE ' + _v237Esc(modeStr) + ' | SPAN ' + spanM.toFixed(1) + 'm (' + totalLoadKpa.toFixed(1) + ' kPa) | ' + flats.length + ' FLATS | ' + _v237Esc(hvac.hvac_mode) + '</text>' +
        '<rect x="598" y="8" width="138" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="667" y="24" text-anchor="middle" fill="' + badgeColor + '" font-size="10.5" font-family="monospace">' + _v237Esc(sc.clearance_status) + '</text>' +

        // Panel A: Platform Beam Deflection vs L/360 & L/480
        '<text x="24" y="49" fill="#cbd5e1" font-size="10.5" font-family="monospace">Platform Deflection: ' + deflMm.toFixed(2) + ' mm (L/' + lOver.toFixed(0) + ' | SF ' + structSf.toFixed(2) + 'x)</text>' +
        '<rect x="' + pX + '" y="' + pY + '" width="' + pW + '" height="' + pH + '" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<line x1="' + pX + '" y1="' + yForDefl(0) + '" x2="' + (pX + pW) + '" y2="' + yForDefl(0) + '" stroke="#334155" stroke-width="1"/>' +
        '<line x1="' + pX + '" y1="' + l480Y + '" x2="' + (pX + pW) + '" y2="' + l480Y + '" stroke="#ef4444" stroke-width="1.2" stroke-dasharray="3 2"/>' +
        '<text x="' + (pX + pW - 4) + '" y="' + (l480Y - 3) + '" text-anchor="end" fill="#fca5a5" font-size="8" font-family="monospace">L/480 (' + limitModeBMm.toFixed(1) + 'mm)</text>' +
        '<line x1="' + pX + '" y1="' + l360Y + '" x2="' + (pX + pW) + '" y2="' + l360Y + '" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="4 2"/>' +
        '<text x="' + (pX + pW - 4) + '" y="' + (l360Y - 3) + '" text-anchor="end" fill="#fcd34d" font-size="8" font-family="monospace">L/360 (' + limitModeAMm.toFixed(1) + 'mm)</text>' +
        '<path d="' + beamPts.join(' ') + '" fill="none" stroke="' + platCol + '" stroke-width="2.2"/>' +

        // Panel B: Scenic Flat Draft-Tipping & Ballast Equilibrium
        '<text x="24" y="142" fill="#cbd5e1" font-size="10.5" font-family="monospace">Scenic Flat Ballast: ' + provBallast.toFixed(1) + ' kg vs Req ' + reqBallast.toFixed(1) + ' kg (SF ' + minBraceSf.toFixed(2) + 'x)</text>' +
        '<rect x="' + bX + '" y="150" width="' + bW + '" height="20" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + bX + '" y="150" width="' + provW + '" height="20" rx="4" fill="' + balCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + reqX + '" y1="145" x2="' + reqX + '" y2="175" stroke="#f59e0b" stroke-width="2" stroke-dasharray="3 2"/>' +
        '<text x="' + bX + '" y="188" fill="#94a3b8" font-size="9.5" font-family="monospace">Draft Wind: ' + maxDraftMps.toFixed(1) + ' m/s | Gate SF &ge;' + minBraceSfGate.toFixed(1) + 'x | ' + (ballastOk ? 'EQUILIBRIUM OK' : 'TIPPING HOLD') + '</text>' +

        // Panel C: Stage HVAC Cooling Tons & 40s Flywheel Delta-T / NC-20 dBA Meter
        '<text x="' + hX + '" y="49" fill="#cbd5e1" font-size="10.5" font-family="monospace">Stage HVAC Load: ' + reqTons.toFixed(1) + ' / ' + instTons.toFixed(1) + ' Tons (' + heatKw.toFixed(1) + ' kW)</text>' +
        '<rect x="' + hX + '" y="57" width="' + hW + '" height="18" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + hX + '" y="57" width="' + reqTonW + '" height="18" rx="4" fill="' + hvacCol + '" fill-opacity="0.88"/>' +
        '<line x1="' + instTonX + '" y1="53" x2="' + instTonX + '" y2="79" stroke="#38bdf8" stroke-width="2"/>' +
        '<text x="' + hX + '" y="94" fill="#cbd5e1" font-size="9.5" font-family="monospace">Flywheel Hold: ' + holdSec.toFixed(0) + 's | &Delta;T +' + tempRise.toFixed(2) + ' &deg;C (&le;' + maxTempGate.toFixed(1) + ')</text>' +
        '<text x="' + hX + '" y="109" fill="' + (noiseDba <= maxDbaGate ? '#6ee7b7' : '#fca5a5') + '" font-size="9.5" font-family="monospace">Acoustic Floor: ' + noiseDba.toFixed(1) + ' dBA (Limit &le;' + maxDbaGate.toFixed(0) + ' dBA NC-20)</text>' +

        // Panel D: NFPA 701 Class-A & 1.22m Fire-Lane Badge
        '<rect x="392" y="142" width="344" height="58" rx="6" fill="' + fireCol + '" fill-opacity="0.14" stroke="' + fireCol + '"/>' +
        '<text x="404" y="160" fill="' + fireCol + '" font-size="10.5" font-weight="bold" font-family="monospace">NFPA 701 Class-A: ' + (allNfpaCert ? 'CERTIFIED' : 'HOLD') + ' | Fire Lane: ' + minLaneM.toFixed(2) + 'm (&ge;1.22m)</text>' +
        '<text x="404" y="177" fill="#cbd5e1" font-size="9.5" font-family="monospace">FSI: ' + maxFsi + ' (&le;' + maxFlameIdx + ') | Smoke: ' + maxSdi + ' (&le;' + maxSmokeIdx + ')</text>' +
        '<text x="404" y="192" fill="#94a3b8" font-size="9" font-family="monospace">Material: ' + _v237Esc(primaryMat) + '</text>' +

        // Footer
        '<line x1="24" y1="220" x2="736" y2="220" stroke="#1f2937" stroke-width="1"/>' +
        '<text x="24" y="238" fill="#cbd5e1" font-size="10" font-family="monospace">Platform: ' + _v237Esc(plat.platform_id) + ' | Crew: ' + _v237Num(hvac.crew_headcount, 0) + ' | Lighting ' + _v237Num(hvac.lighting_heat_kw, 0).toFixed(1) + 'kW + LED ' + _v237Num(hvac.led_wall_heat_kw, 0).toFixed(1) + 'kW</text>' +
        '<text x="24" y="253" fill="' + (violations.length ? '#fca5a5' : '#94a3b8') + '" font-size="10" font-family="monospace">Violations: ' + (violations.length ? _v237Esc(violations[0]) : 'None — Platform Deflection, Flat Ballast, NFPA 701 &amp; Stage HVAC Cleared') + '</text>';

      _v237Announce('v237-sc-live-status', 'Set Construction Scene ' + sc.scene_index + ': L/' + lOver.toFixed(0) + ', ballast ' + provBallast.toFixed(1) + ' kg, HVAC ' + noiseDba.toFixed(1) + ' dBA (' + sc.clearance_status + ')');
    }

    function toggleV237GripCraneHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-grip-crane-rigging');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v237GripCraneOpen;
      if (willOpen && !window.v237GripCraneOpen) {
        const hadUsableBeforeClose = _v237IsUsableFocusTarget(document.activeElement);
        if (hadUsableBeforeClose) {
          window.v237LastFocus = document.activeElement;
        }
        closeAllV237HUDs('gripcranerigging', false);
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('modal-grip-crane-rigging');
        if (!hadUsableBeforeClose) {
          _v237CaptureOpenerFocus('btn-grip-crane-animatic');
        }
        window.v237GripCraneOpen = true;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        _v237SyncLauncherBtn('btn-grip-crane-animatic', true);
        const sel = document.getElementById('v237-gc-scene-select');
        renderV237GripCraneSVG(sel ? parseInt(sel.value, 10) : window.v237ActiveScene || 1);
        const dlg = modal.querySelector('.v237-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v237GripCraneOpen) {
        window.v237GripCraneOpen = false;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        _v237SyncLauncherBtn('btn-grip-crane-animatic', false);
        if (restoreFocus !== false && !isV237HUDOpen()) {
          _v237RestoreOpenerFocus('btn-grip-crane-animatic');
        }
      }
    }

    function toggleV237SetConstructionHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-set-construction-scenic');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v237SetConstructionOpen;
      if (willOpen && !window.v237SetConstructionOpen) {
        const hadUsableBeforeClose = _v237IsUsableFocusTarget(document.activeElement);
        if (hadUsableBeforeClose) {
          window.v237LastFocus = document.activeElement;
        }
        closeAllV237HUDs('setconstructionscenic', false);
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('modal-set-construction-scenic');
        if (!hadUsableBeforeClose) {
          _v237CaptureOpenerFocus('btn-set-construction-animatic');
        }
        window.v237SetConstructionOpen = true;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        _v237SyncLauncherBtn('btn-set-construction-animatic', true);
        const sel = document.getElementById('v237-sc-scene-select');
        renderV237SetConstructionSVG(sel ? parseInt(sel.value, 10) : window.v237ActiveScene || 1);
        const dlg = modal.querySelector('.v237-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v237SetConstructionOpen) {
        window.v237SetConstructionOpen = false;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        _v237SyncLauncherBtn('btn-set-construction-animatic', false);
        if (restoreFocus !== false && !isV237HUDOpen()) {
          _v237RestoreOpenerFocus('btn-set-construction-animatic');
        }
      }
    }

    function isV237HUDOpen() {
      return Boolean(window.v237GripCraneOpen || window.v237SetConstructionOpen);
    }

    function closeAllV237HUDs(exceptOrRestore, restoreFocus) {
      let except = '';
      let shouldRestore = true;
      if (typeof exceptOrRestore === 'boolean') {
        shouldRestore = exceptOrRestore;
      } else {
        except = exceptOrRestore || '';
        shouldRestore = restoreFocus !== false;
      }
      let closedFallbackBtn = '';
      if (except !== 'gripcranerigging' && except !== 'modal-grip-crane-rigging' && window.v237GripCraneOpen) {
        closedFallbackBtn = 'btn-grip-crane-animatic';
        toggleV237GripCraneHUD(false, false);
      }
      if (except !== 'setconstructionscenic' && except !== 'modal-set-construction-scenic' && window.v237SetConstructionOpen) {
        closedFallbackBtn = 'btn-set-construction-animatic';
        toggleV237SetConstructionHUD(false, false);
      }
      if (shouldRestore && !isV237HUDOpen()) {
        _v237RestoreOpenerFocus(closedFallbackBtn);
      }
    }

    function sanitizeCsvV237(val) {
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

    function _v237DownloadBlob(filename, content, mimeType) {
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

    window.toggleV237GripCraneHUD = toggleV237GripCraneHUD;
    window.openV237GripCraneHUD = function() { toggleV237GripCraneHUD(true); };
    window.closeV237GripCraneHUD = function() { toggleV237GripCraneHUD(false); };

    window.toggleV237SetConstructionHUD = toggleV237SetConstructionHUD;
    window.openV237SetConstructionHUD = function() { toggleV237SetConstructionHUD(true); };
    window.closeV237SetConstructionHUD = function() { toggleV237SetConstructionHUD(false); };

    window.isV237HUDOpen = isV237HUDOpen;
    window.isV237HudOpen = isV237HUDOpen;
    window.closeAllV237HUDs = closeAllV237HUDs;
    window.renderV237GripCraneSVG = renderV237GripCraneSVG;
    window.renderV237SetConstructionSVG = renderV237SetConstructionSVG;
    window.sanitizeCsvV237 = sanitizeCsvV237;

    window.downloadV237GripCraneCSV = function() {
      const scenes = (window.v237GripCraneData && window.v237GripCraneData.scenes) || [];
      const header = ['Scene', 'SupportSystem', 'BoomExtM', 'CounterweightKg', 'TipOverSF', 'GroundBearingKPa', 'FloorUtilPct', 'BoomTipSagMm', 'WindGustMps', 'HeadType', 'HeadPayloadPct', 'Transmissibility', 'InResonance', 'HeadAcousticDba', 'Status'];
      const rows = [header.map(sanitizeCsvV237).join(',')];
      scenes.forEach((s) => {
        const b = s.boom_stability || {};
        const d = s.dolly_head || {};
        rows.push([
          s.scene_index, s.support_system, b.boom_extension_m, b.counterweight_kg,
          b.tip_over_safety_factor, b.ground_bearing_kpa, b.floor_utilization_pct,
          b.boom_tip_sag_mm, b.wind_gust_mps, d.head_type, d.head_payload_util_pct,
          d.vibration_transmissibility, d.in_resonance_band, d.head_acoustic_dba,
          s.clearance_status
        ].map(sanitizeCsvV237).join(','));
      });
      _v237DownloadBlob('grip_crane_rigging.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v237Notify('Exported grip_crane_rigging.csv', 'v237-gc-live-status');
    };

    window.downloadV237GripCraneJSON = function() {
      _v237DownloadBlob('grip_crane_manifest.json', JSON.stringify(window.v237GripCraneData || {}, null, 2), 'application/json;charset=utf-8');
      _v237Notify('Exported grip_crane_manifest.json', 'v237-gc-live-status');
    };

    window.downloadV237SetConstructionCSV = function() {
      const scenes = (window.v237SetConstructionData && window.v237SetConstructionData.scenes) || [];
      const header = ['Scene', 'PlatformID', 'SpanM', 'TotalLoadKPa', 'DeflectionMm', 'DeflectionLOver', 'StructSF', 'FlatID', 'MaterialClass', 'ProvidedBallastKg', 'RequiredBallastKg', 'BraceSF', 'NFPA701Cert', 'FlameSpreadIdx', 'FireLaneM', 'HvacMode', 'HeatLoadKW', 'ReqTons', 'InstTons', 'HoldSec', 'TempRiseC', 'StageDba', 'Status'];
      const rows = [header.map(sanitizeCsvV237).join(',')];
      scenes.forEach((s) => {
        const p = s.platform || {};
        const h = s.hvac_thermal || {};
        const fls = Array.isArray(s.flats) && s.flats.length ? s.flats : [{ flat_id: 'NONE', material_class: 'none', provided_ballast_kg: 0, required_ballast_kg: 0, brace_safety_factor: 0, nfpa701_certified: false, flame_spread_index: 0, fire_lane_clearance_m: 0 }];
        fls.forEach((f) => {
          rows.push([
            s.scene_index, p.platform_id, p.span_m, p.total_load_kpa, p.bending_deflection_mm,
            p.deflection_ratio_l_over, p.structural_safety_factor, f.flat_id, f.material_class,
            f.provided_ballast_kg, f.required_ballast_kg, f.brace_safety_factor, f.nfpa701_certified,
            f.flame_spread_index, f.fire_lane_clearance_m, h.hvac_mode, h.total_heat_load_kw,
            h.required_cooling_tons, h.installed_cooling_tons, h.hvac_off_hold_sec,
            h.projected_stage_temp_rise_c, h.stage_noise_dba, s.clearance_status
          ].map(sanitizeCsvV237).join(','));
        });
      });
      _v237DownloadBlob('set_construction_scenic.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v237Notify('Exported set_construction_scenic.csv', 'v237-sc-live-status');
    };

    window.downloadV237SetConstructionJSON = function() {
      _v237DownloadBlob('set_construction_manifest.json', JSON.stringify(window.v237SetConstructionData || {}, null, 2), 'application/json;charset=utf-8');
      _v237Notify('Exported set_construction_manifest.json', 'v237-sc-live-status');
    };

    function initV237HUDs() {
      if (window._v237Initialized) return;
      window._v237Initialized = true;

      renderV237GripCraneSVG(1);
      renderV237SetConstructionSVG(1);

      const gcModal = document.getElementById('modal-grip-crane-rigging');
      if (gcModal) {
        gcModal.addEventListener('click', (e) => {
          if (e.target === gcModal) toggleV237GripCraneHUD(false, true);
        });
      }
      const scModal = document.getElementById('modal-set-construction-scenic');
      if (scModal) {
        scModal.addEventListener('click', (e) => {
          if (e.target === scModal) toggleV237SetConstructionHUD(false, true);
        });
      }

      const modalEntries = [
        {
          id: 'modal-grip-crane-rigging',
          open: () => toggleV237GripCraneHUD(true),
          close: (restoreFocus) => toggleV237GripCraneHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v237GripCraneOpen),
          toggleFn: toggleV237GripCraneHUD,
          closeFn: (restoreFocus) => toggleV237GripCraneHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v237GripCraneOpen)
        },
        {
          id: 'modal-set-construction-scenic',
          open: () => toggleV237SetConstructionHUD(true),
          close: (restoreFocus) => toggleV237SetConstructionHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v237SetConstructionOpen),
          toggleFn: toggleV237SetConstructionHUD,
          closeFn: (restoreFocus) => toggleV237SetConstructionHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v237SetConstructionOpen)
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
          id: 'gripcranerigging',
          name: 'Grip Rigging, Camera Crane & Technocrane Load HUD',
          label: 'Grip Rigging, Camera Crane & Technocrane Load HUD',
          key: 'Shift+F10',
          shortcut: 'Shift+F10',
          hotkey: 'Shift+F10',
          category: 'Camera & Grip',
          dept: 'Camera',
          fn: 'toggleV237GripCraneHUD',
          action: () => toggleV237GripCraneHUD()
        });
        window.registerHudCommand({
          id: 'setconstructionscenic',
          name: 'Set Construction, Stage Build & Scenic Rigging HUD',
          label: 'Set Construction, Stage Build & Scenic Rigging HUD',
          key: 'Shift+F1',
          shortcut: 'Shift+F1',
          hotkey: 'Shift+F1',
          category: 'Prep & Scenic',
          dept: 'Prep',
          fn: 'toggleV237SetConstructionHUD',
          action: () => toggleV237SetConstructionHUD()
        });
      }

      if (typeof window.registerHudHotkey === 'function') {
        window.registerHudHotkey({
          key: 'F10',
          shiftKey: true,
          label: 'Grip Rigging, Camera Crane & Technocrane Load HUD',
          fn: 'toggleV237GripCraneHUD'
        });
        window.registerHudHotkey({
          key: 'F1',
          shiftKey: true,
          label: 'Set Construction, Stage Build & Scenic Rigging HUD',
          fn: 'toggleV237SetConstructionHUD'
        });
      }

      // Playhead sync hook: keep active scene synchronized with animatic playhead
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? (evt.sceneIndex != null ? evt.sceneIndex : evt.scene) : evt);
        if (Number.isFinite(sIdx) && sIdx > 0) {
          window.v237ActiveScene = sIdx;
          if (window.v237GripCraneOpen) {
            const sel = document.getElementById('v237-gc-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV237GripCraneSVG(sIdx);
          }
          if (window.v237SetConstructionOpen) {
            const sel = document.getElementById('v237-sc-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV237SetConstructionSVG(sIdx);
          }
        }
      });

      // Escape key listener only (centralized Shift+F10 / Shift+F1 dispatch lives in html_compiler.py)
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isV237HUDOpen()) {
          closeAllV237HUDs(true);
          e.stopPropagation();
          return;
        }
      });
    }

    window.initV237HUDs = initV237HUDs;
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initV237HUDs);
    } else {
      initV237HUDs();
    }
    """

    subs = {
        "__GRIP_CRANE_JSON__": _escape_json_for_script(gc_state),
        "__SET_CONSTRUCTION_JSON__": _escape_json_for_script(set_state),
        "__APP_VERSION__": _escape_json_for_script(__version__),
    }
    return re.sub(
        r"__(?:GRIP_CRANE_JSON|SET_CONSTRUCTION_JSON|APP_VERSION)__",
        lambda m: subs[m.group(0)],
        js_template,
    )


def build_v237_hud_assets(bible: MasterProductionBible) -> Dict[str, str]:
    """Builds complete dictionary of CSS, HTML, JS, and launcher toolbar buttons for v237 HUDs."""
    gc_state = synthesize_v237_grip_crane_state(bible)
    sc_state = synthesize_v237_set_construction_state(bible)

    btn_gc = (
        '<button type="button" class="btn-animatic" id="btn-grip-crane-animatic" '
        'data-dept="camera" onclick="toggleV237GripCraneHUD()" '
        'aria-expanded="false" aria-controls="modal-grip-crane-rigging" '
        'title="Grip Rigging, Camera Crane &amp; Technocrane Load HUD (Shift+F10)">'
        "Grip/Crane [Shift+F10]</button>"
    )
    btn_sc = (
        '<button type="button" class="btn-animatic" id="btn-set-construction-animatic" '
        'data-dept="prep" onclick="toggleV237SetConstructionHUD()" '
        'aria-expanded="false" aria-controls="modal-set-construction-scenic" '
        'title="Set Construction, Stage Build &amp; Scenic Rigging HUD (Shift+F1)">'
        "Set Build [Shift+F1]</button>"
    )

    css_content = build_v237_hud_css()
    html_content = build_v237_hud_html(gc_state, sc_state)
    js_content = build_v237_hud_js(gc_state, sc_state)

    return {
        "css": css_content,
        "html": html_content,
        "modals_html": html_content,
        "js": js_content,
        "scripts_html": js_content,
        "launcher_grip_crane": btn_gc,
        "launcher_set_construction": btn_sc,
        "btn_grip_crane": btn_gc,
        "btn_set_construction": btn_sc,
        "toolbar_buttons": btn_gc + "\n" + btn_sc,
    }


compile_v237_hud_styles = build_v237_hud_css
compile_v237_hud_markup = build_v237_hud_html
compile_v237_hud_html = build_v237_hud_html
compile_v237_hud_script = build_v237_hud_js
compile_v237_hud_bundle = build_v237_hud_assets
build_v237_hud_bundle = build_v237_hud_assets

__all__ = [
    "synthesize_v237_grip_crane_state",
    "synthesize_v237_set_construction_state",
    "build_v237_hud_css",
    "build_v237_hud_html",
    "build_v237_hud_js",
    "build_v237_hud_assets",
    "build_v237_hud_bundle",
    "compile_v237_hud_styles",
    "compile_v237_hud_markup",
    "compile_v237_hud_html",
    "compile_v237_hud_script",
    "compile_v237_hud_bundle",
]
