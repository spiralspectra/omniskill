"""Modular Dark-Room Cinema HUD Components for PM-FEAT-071 (High-Speed Tabletop & Macro Cinematography)
and PM-FEAT-072 (DIT Live-Grade Video Village & Signal Routing Topology).
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, Iterable, List, Optional, Tuple

from omni_director.schemas import MasterProductionBible, __version__

_MISSING = object()
_MODE_A_MAX_FLICKER_PCT = 3.0
_MODE_B_MAX_FLICKER_PCT = 1.0
_RAM_BURST_HEADROOM_FACTOR = 1.25
_SDI_SAFE_LOSS_DB = 32.0
_SDI_CLIFF_LOSS_DB = 40.0
_MODE_A_MAX_LATENCY_MS = 83.3
_MODE_B_MAX_LATENCY_MS = 41.7
_MODE_A_MAX_FABRIC_UTIL_PCT = 80.0
_MODE_B_MAX_FABRIC_UTIL_PCT = 70.0
_GRADE1_MAX_DELTA_E = 1.0
_GRADE1_MAX_DUV = 0.0020


_CSV_LEADING_WS_RE = re.compile(r"^[\s\x00-\x20\u00a0\u2000-\u200f\u2028\u2029\u3000\ufeff]+")
_MODE_B_RE = re.compile(r"^(?:MODE[\s_-]*B\b|B\b)|CONTINUOUS|EXTENSION|ONER", re.IGNORECASE)


def _sanitize_csv_cell(value: Any) -> str:
    """Neutralizes CSV formula injection (including Unicode/control whitespace and leading tab/CR/LF)."""
    if value is None:
        return ""
    raw = str(value)
    stripped = _CSV_LEADING_WS_RE.sub("", raw.lstrip())
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r", "\n")):
        return "'" + raw
    return raw


def _safe_float(value: Any, default: float = 0.0) -> float:
    """Preserves exact 0.0 values while replacing None/bool/NaN/Inf with finite default."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return f if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


_finite_float = _safe_float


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
    s = str(mode or "A").strip()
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


def _normalize_hs_burst(burst: Any) -> Dict[str, Any]:
    """Normalizes HighSpeedBurstSpec or dict, strictly preserving finite 0.0 values."""
    if burst is None:
        return {
            "camera_system": "phantom_flex4k",
            "capture_fps": 1000.0,
            "editorial_fps": 24,
            "shutter_angle_deg": 180.0,
            "exposure_us": 500.0,
            "resolution_w": 4096,
            "resolution_h": 2160,
            "bit_depth": 12,
            "ram_buffer_gb": 128.0,
            "burst_duration_sec": 2.0,
            "raw_data_rate_gbps": 106.17,
            "max_ram_record_sec": 9.645,
            "playback_dilation_x": 41.667,
            "pre_trigger_pct": 50.0,
            "sustained_stream_gbps": 0.0,
        }
    cap_fps = round(_safe_float(_first_present(burst, ("capture_fps", "fps"), 1000.0), 1000.0), 2)
    ed_fps = _finite_int(_first_present(burst, ("editorial_fps",), 24), 24)
    shutter = round(_safe_float(_first_present(burst, ("shutter_angle_deg",), 180.0), 180.0), 1)
    default_exp_us = round(((shutter / 360.0) / max(cap_fps, 1e-6)) * 1e6, 2)
    default_dil = round(cap_fps / max(float(ed_fps), 1.0), 3)
    return {
        "camera_system": _enum_val(_first_present(burst, ("camera_system",), "phantom_flex4k"), "phantom_flex4k"),
        "capture_fps": cap_fps,
        "editorial_fps": ed_fps,
        "shutter_angle_deg": shutter,
        "exposure_us": round(_safe_float(_first_present(burst, ("exposure_us",), default_exp_us), default_exp_us), 2),
        "resolution_w": _finite_int(_first_present(burst, ("resolution_w",), 4096), 4096),
        "resolution_h": _finite_int(_first_present(burst, ("resolution_h",), 2160), 2160),
        "bit_depth": _finite_int(_first_present(burst, ("bit_depth",), 12), 12),
        "ram_buffer_gb": round(_safe_float(_first_present(burst, ("ram_buffer_gb",), 128.0), 128.0), 1),
        "burst_duration_sec": round(_safe_float(_first_present(burst, ("burst_duration_sec",), 2.0), 2.0), 3),
        "raw_data_rate_gbps": round(_safe_float(_first_present(burst, ("raw_data_rate_gbps",), 106.17), 106.17), 3),
        "max_ram_record_sec": round(_safe_float(_first_present(burst, ("max_ram_record_sec",), 9.645), 9.645), 3),
        "playback_dilation_x": round(_safe_float(_first_present(burst, ("playback_dilation_x",), default_dil), default_dil), 3),
        "pre_trigger_pct": round(_safe_float(_first_present(burst, ("pre_trigger_pct",), 50.0), 50.0), 1),
        "sustained_stream_gbps": round(_safe_float(_first_present(burst, ("sustained_stream_gbps",), 0.0), 0.0), 3),
    }


def _normalize_macro_optics(macro: Any) -> Dict[str, Any]:
    """Normalizes MacroOpticsBellowsSpec or dict, strictly preserving finite 0.0 values."""
    if macro is None:
        return {
            "nominal_t_stop": 2.8,
            "magnification_ratio": 0.5,
            "effective_t_stop": 4.2,
            "bellows_light_loss_stops": 1.17,
            "circle_of_confusion_mm": 0.019,
            "macro_dof_mm": 0.6384,
            "working_distance_mm": 120.0,
        }
    return {
        "nominal_t_stop": round(_safe_float(_first_present(macro, ("nominal_t_stop",), 2.8), 2.8), 3),
        "magnification_ratio": round(_safe_float(_first_present(macro, ("magnification_ratio",), 0.5), 0.5), 4),
        "effective_t_stop": round(_safe_float(_first_present(macro, ("effective_t_stop",), 4.2), 4.2), 3),
        "bellows_light_loss_stops": round(_safe_float(_first_present(macro, ("bellows_light_loss_stops",), 1.17), 1.17), 3),
        "circle_of_confusion_mm": round(_safe_float(_first_present(macro, ("circle_of_confusion_mm",), 0.019), 0.019), 4),
        "macro_dof_mm": round(_safe_float(_first_present(macro, ("macro_dof_mm",), 0.6384), 0.6384), 4),
        "working_distance_mm": round(_safe_float(_first_present(macro, ("working_distance_mm",), 120.0), 120.0), 2),
    }


def _normalize_flicker_thermal(ft: Any) -> Dict[str, Any]:
    """Normalizes FlickerThermalSafetySpec or dict, strictly preserving finite 0.0 values."""
    if ft is None:
        return {
            "ballast_type": "dc_flicker_free_led",
            "mains_hz": 60.0,
            "pwm_freq_hz": 25000.0,
            "flicker_modulation_pct": 0.13,
            "flicker_free_ok": True,
            "required_lux": 24000.0,
            "luminous_efficacy_lm_w": 110.0,
            "radiant_irradiance_w_m2": 218.18,
            "dwell_seconds": 8.0,
            "subject_temp_rise_c": 0.1247,
            "max_safe_temp_rise_c": 2.0,
            "thermal_safe_ok": True,
        }
    return {
        "ballast_type": _enum_val(_first_present(ft, ("ballast_type",), "dc_flicker_free_led"), "dc_flicker_free_led"),
        "mains_hz": round(_safe_float(_first_present(ft, ("mains_hz",), 60.0), 60.0), 1),
        "pwm_freq_hz": round(_safe_float(_first_present(ft, ("pwm_freq_hz",), 25000.0), 25000.0), 1),
        "flicker_modulation_pct": round(_safe_float(_first_present(ft, ("flicker_modulation_pct",), 0.13), 0.13), 3),
        "flicker_free_ok": bool(_first_present(ft, ("flicker_free_ok",), True)),
        "required_lux": round(_safe_float(_first_present(ft, ("required_lux",), 24000.0), 24000.0), 1),
        "luminous_efficacy_lm_w": round(_safe_float(_first_present(ft, ("luminous_efficacy_lm_w",), 110.0), 110.0), 1),
        "radiant_irradiance_w_m2": round(_safe_float(_first_present(ft, ("radiant_irradiance_w_m2",), 218.18), 218.18), 2),
        "dwell_seconds": round(_safe_float(_first_present(ft, ("dwell_seconds",), 8.0), 8.0), 2),
        "subject_temp_rise_c": round(_safe_float(_first_present(ft, ("subject_temp_rise_c",), 0.1247), 0.1247), 4),
        "max_safe_temp_rise_c": round(_safe_float(_first_present(ft, ("max_safe_temp_rise_c",), 2.0), 2.0), 2),
        "thermal_safe_ok": bool(_first_present(ft, ("thermal_safe_ok",), True)),
    }


def synthesize_v236_high_speed_tabletop_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes PM-FEAT-071 High-Speed Tabletop & Macro Cinematography state from MasterProductionBible."""
    manifest = getattr(bible, "master_high_speed_tabletop", None)
    if manifest is None and hasattr(bible, "high_speed_tabletop"):
        manifest = getattr(bible, "high_speed_tabletop", None)
    if manifest is None and hasattr(bible, "high_speed_manifest"):
        manifest = getattr(bible, "high_speed_manifest", None)

    storytelling_mode = _enum_val(
        _first_present(manifest, ("storytelling_mode",), getattr(bible, "storytelling_mode", "A"))
        if manifest is not None
        else getattr(bible, "storytelling_mode", "A"),
        "A",
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"
    max_flicker_thresh = _MODE_B_MAX_FLICKER_PCT if mode_b else _MODE_A_MAX_FLICKER_PCT

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(_first_present(manifest, ("scene_specs",), []) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "high_speed_tabletop_spec", None) or getattr(sc, "high_speed_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for i, sp in enumerate(raw_specs, start=1):
            burst = _normalize_hs_burst(_first_present(sp, ("burst",), None))
            macro = _normalize_macro_optics(_first_present(sp, ("macro_optics",), None))
            ft = _normalize_flicker_thermal(_first_present(sp, ("flicker_thermal",), None))
            cam_sys = _enum_val(_first_present(sp, ("camera_system",), burst["camera_system"]), burst["camera_system"])
            total_loss = round(_safe_float(_first_present(sp, ("total_light_loss_stops",), 6.55), 6.55), 3)
            lux_mult = round(2.0 ** max(0.0, min(total_loss, 12.0)), 2)
            scenes_payload.append({
                "scene_index": _finite_int(_first_present(sp, ("scene_index",), i), i),
                "camera_system": cam_sys,
                "burst": burst,
                "macro_optics": macro,
                "flicker_thermal": ft,
                "total_light_loss_stops": total_loss,
                "lux_multiplier": lux_mult,
                "clearance_status": _enum_val(_first_present(sp, ("clearance_status",), "cleared"), "cleared"),
                "prompt_token": str(_first_present(sp, ("prompt_token",), "")),
                "violations": [str(v) for v in list(_first_present(sp, ("violations",), []) or [])],
            })
    else:
        default_burst = _normalize_hs_burst(None)
        default_macro = _normalize_macro_optics(None)
        default_ft = _normalize_flicker_thermal(None)
        default_loss = 6.55
        scenes_payload.append({
            "scene_index": 1,
            "camera_system": default_burst["camera_system"],
            "burst": default_burst,
            "macro_optics": default_macro,
            "flicker_thermal": default_ft,
            "total_light_loss_stops": default_loss,
            "lux_multiplier": round(2.0 ** default_loss, 2),
            "clearance_status": "cleared",
            "prompt_token": "",
            "violations": [],
        })

    peak_fps = max((s["burst"]["capture_fps"] for s in scenes_payload), default=0.0)
    max_loss = max((s["total_light_loss_stops"] for s in scenes_payload), default=0.0)
    max_flicker = max((s["flicker_thermal"]["flicker_modulation_pct"] for s in scenes_payload), default=0.0)
    max_temp = (
        round(sum(s["flicker_thermal"]["subject_temp_rise_c"] for s in scenes_payload), 4)
        if mode_b
        else max((s["flicker_thermal"]["subject_temp_rise_c"] for s in scenes_payload), default=0.0)
    )
    total_offload = round(
        sum((s["burst"]["raw_data_rate_gbps"] * s["burst"]["burst_duration_sec"]) / 8.0 for s in scenes_payload),
        3,
    )
    all_flicker_ok = bool(scenes_payload) and all(s["flicker_thermal"]["flicker_free_ok"] for s in scenes_payload)
    all_thermal_ok = bool(scenes_payload) and all(s["flicker_thermal"]["thermal_safe_ok"] for s in scenes_payload)
    manifest_violations = (
        [str(v) for v in list(_first_present(manifest, ("violations",), []) or [])]
        if manifest is not None
        else []
    )
    default_cleared = (
        bool(scenes_payload)
        and all_flicker_ok
        and all_thermal_ok
        and max_flicker <= max_flicker_thresh
        and not manifest_violations
    )

    return {
        "high_speed_token": str(_first_present(manifest, ("high_speed_token",), "HS-DEFAULT") if manifest is not None else "HS-DEFAULT"),
        "domain_archetype": _enum_val(
            _first_present(manifest, ("domain_archetype",), getattr(bible, "domain_archetype", "culinary_asmr"))
            if manifest is not None
            else getattr(bible, "domain_archetype", "culinary_asmr"),
            "culinary_asmr",
        ),
        "storytelling_mode": mode_label,
        "mode_a_max_flicker_pct": _MODE_A_MAX_FLICKER_PCT,
        "mode_b_max_flicker_pct": _MODE_B_MAX_FLICKER_PCT,
        "max_flicker_threshold_pct": max_flicker_thresh,
        "ram_headroom_factor": _RAM_BURST_HEADROOM_FACTOR,
        "primary_camera_system": _enum_val(
            _first_present(manifest, ("primary_camera_system",), scenes_payload[0]["camera_system"])
            if manifest is not None
            else scenes_payload[0]["camera_system"],
            "phantom_flex4k",
        ),
        "peak_capture_fps": round(_safe_float(_first_present(manifest, ("peak_capture_fps",), peak_fps) if manifest is not None else peak_fps, peak_fps), 2),
        "max_light_loss_stops": round(_safe_float(_first_present(manifest, ("max_light_loss_stops",), max_loss) if manifest is not None else max_loss, max_loss), 3),
        "max_flicker_modulation_pct": round(_safe_float(_first_present(manifest, ("max_flicker_modulation_pct",), max_flicker) if manifest is not None else max_flicker, max_flicker), 3),
        "max_subject_temp_rise_c": round(_safe_float(_first_present(manifest, ("max_subject_temp_rise_c",), max_temp) if manifest is not None else max_temp, max_temp), 4),
        "total_burst_offload_gb": round(_safe_float(_first_present(manifest, ("total_burst_offload_gb",), total_offload) if manifest is not None else total_offload, total_offload), 3),
        "all_flicker_free": bool(_first_present(manifest, ("all_flicker_free",), all_flicker_ok) if manifest is not None else all_flicker_ok),
        "all_thermal_safe": bool(_first_present(manifest, ("all_thermal_safe",), all_thermal_ok) if manifest is not None else all_thermal_ok),
        "high_speed_cleared": bool(_first_present(manifest, ("high_speed_cleared",), default_cleared) if manifest is not None else default_cleared),
        "open_high_speed_holds": _finite_int(_first_present(manifest, ("open_high_speed_holds",), len(manifest_violations)) if manifest is not None else len(manifest_violations), len(manifest_violations)),
        "clearance_status": _enum_val(
            _first_present(manifest, ("clearance_status",), "cleared" if default_cleared else "flicker_banding_hold")
            if manifest is not None
            else ("cleared" if default_cleared else "flicker_banding_hold"),
            "cleared",
        ),
        "violations": manifest_violations,
        "scenes": scenes_payload,
    }


def _normalize_signal_link(lk: Any, idx: int) -> Dict[str, Any]:
    """Normalizes SignalLinkSpec or dict, strictly preserving finite 0.0 values."""
    return {
        "link_id": str(_first_present(lk, ("link_id", "id"), f"VV-LINK-{idx:02d}")),
        "source_device": str(_first_present(lk, ("source_device",), "A-Cam SDI Out")),
        "destination_device": str(_first_present(lk, ("destination_device",), "DIT Cart Router")),
        "protocol": _enum_val(_first_present(lk, ("protocol",), "sdi_12g_st2082"), "sdi_12g_st2082"),
        "cable_type": _enum_val(_first_present(lk, ("cable_type",), "belden_4794r_12g"), "belden_4794r_12g"),
        "cable_length_m": round(_safe_float(_first_present(lk, ("cable_length_m",), 45.0), 45.0), 1),
        "resolution_w": _finite_int(_first_present(lk, ("resolution_w",), 3840), 3840),
        "resolution_h": _finite_int(_first_present(lk, ("resolution_h",), 2160), 2160),
        "fps": round(_safe_float(_first_present(lk, ("fps",), 24.0), 24.0), 2),
        "bit_depth": _finite_int(_first_present(lk, ("bit_depth",), 10), 10),
        "chroma_subsampling": str(_first_present(lk, ("chroma_subsampling",), "4:2:2")),
        "nyquist_ghz": round(_safe_float(_first_present(lk, ("nyquist_ghz",), 6.0), 6.0), 2),
        "insertion_loss_db": round(_safe_float(_first_present(lk, ("insertion_loss_db",), 0.0), 0.0), 3),
        "max_safe_loss_db": round(_safe_float(_first_present(lk, ("max_safe_loss_db",), _SDI_SAFE_LOSS_DB), _SDI_SAFE_LOSS_DB), 1),
        "fiber_cutover_required": bool(_first_present(lk, ("fiber_cutover_required",), False)),
        "bitrate_gbps": round(_safe_float(_first_present(lk, ("bitrate_gbps",), 0.0), 0.0), 3),
        "fabric_capacity_gbps": round(_safe_float(_first_present(lk, ("fabric_capacity_gbps",), 25.0), 25.0), 1),
        "link_latency_ms": round(_safe_float(_first_present(lk, ("link_latency_ms",), 12.0), 12.0), 2),
        "link_cleared": bool(_first_present(lk, ("link_cleared",), True)),
    }


def _normalize_ref_monitor(mon: Any, idx: int) -> Dict[str, Any]:
    """Normalizes ReferenceMonitorSpec or dict, strictly preserving finite 0.0 values."""
    return {
        "monitor_id": str(_first_present(mon, ("monitor_id", "id"), f"MON-G1-{idx:02d}")),
        "role_label": str(_first_present(mon, ("role_label",), "DIT Grade-1 Reference OLED")),
        "grade": _enum_val(_first_present(mon, ("grade",), "grade1_oled_reference"), "grade1_oled_reference"),
        "panel_peak_nits": round(_safe_float(_first_present(mon, ("panel_peak_nits",), 1000.0), 1000.0), 1),
        "supports_hdr_pq": bool(_first_present(mon, ("supports_hdr_pq",), True)),
        "calibration_age_days": _finite_int(_first_present(mon, ("calibration_age_days",), 4), 4),
        "delta_e_2000": round(_safe_float(_first_present(mon, ("delta_e_2000",), 0.65), 0.65), 3),
        "whitepoint_duv": round(_safe_float(_first_present(mon, ("whitepoint_duv",), 0.0011), 0.0011), 4),
        "ambient_surround_nits": round(_safe_float(_first_present(mon, ("ambient_surround_nits",), 4.0), 4.0), 1),
        "lut_box_active": bool(_first_present(mon, ("lut_box_active",), True)),
        "calibration_cleared": bool(_first_present(mon, ("calibration_cleared",), True)),
    }


def synthesize_v236_video_village_signal_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes PM-FEAT-072 DIT Live-Grade Video Village & Signal Routing state from MasterProductionBible."""
    manifest = getattr(bible, "master_video_village", None)
    if manifest is None and hasattr(bible, "video_village"):
        manifest = getattr(bible, "video_village", None)
    if manifest is None and hasattr(bible, "signal_topology_manifest"):
        manifest = getattr(bible, "signal_topology_manifest", None)

    storytelling_mode = _enum_val(
        _first_present(manifest, ("storytelling_mode",), getattr(bible, "storytelling_mode", "A"))
        if manifest is not None
        else getattr(bible, "storytelling_mode", "A"),
        "A",
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"
    max_lat_thresh = _MODE_B_MAX_LATENCY_MS if mode_b else _MODE_A_MAX_LATENCY_MS
    max_util_thresh = _MODE_B_MAX_FABRIC_UTIL_PCT if mode_b else _MODE_A_MAX_FABRIC_UTIL_PCT

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(_first_present(manifest, ("scene_specs",), []) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "video_village_spec", None) or getattr(sc, "signal_routing_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for i, sp in enumerate(raw_specs, start=1):
            raw_links = list(_first_present(sp, ("links",), []) or [])
            links = [_normalize_signal_link(lk, li) for li, lk in enumerate(raw_links, start=1)]
            raw_mons = list(_first_present(sp, ("monitors",), []) or [])
            monitors = [_normalize_ref_monitor(m, mi) for mi, m in enumerate(raw_mons, start=1)]

            def_loss = max((lk["insertion_loss_db"] for lk in links), default=0.0)
            def_lat = max((lk["link_latency_ms"] for lk in links), default=0.0)
            def_de = max((m["delta_e_2000"] for m in monitors), default=0.0)
            max_duv = max((m["whitepoint_duv"] for m in monitors), default=0.0)
            st2110_links = [lk for lk in links if lk["protocol"] == "smpte_st2110_20_ip"]
            def_st2110_gbps = round(sum(lk["bitrate_gbps"] for lk in st2110_links), 3)
            def_util = (
                round((def_st2110_gbps / max(min((lk["fabric_capacity_gbps"] for lk in st2110_links), default=25.0), 1e-6)) * 100.0, 2)
                if st2110_links
                else 0.0
            )

            scenes_payload.append({
                "scene_index": _finite_int(_first_present(sp, ("scene_index",), i), i),
                "links": links,
                "monitors": monitors,
                "max_insertion_loss_db": round(_safe_float(_first_present(sp, ("max_insertion_loss_db",), def_loss), def_loss), 3),
                "total_st2110_bitrate_gbps": round(_safe_float(_first_present(sp, ("total_st2110_bitrate_gbps",), def_st2110_gbps), def_st2110_gbps), 3),
                "fabric_utilization_pct": round(_safe_float(_first_present(sp, ("fabric_utilization_pct",), def_util), def_util), 2),
                "max_glass_to_glass_ms": round(_safe_float(_first_present(sp, ("max_glass_to_glass_ms",), def_lat), def_lat), 2),
                "max_monitor_delta_e": round(_safe_float(_first_present(sp, ("max_monitor_delta_e",), def_de), def_de), 3),
                "max_monitor_duv": round(max_duv, 4),
                "ptp_st2059_required": bool(_first_present(sp, ("ptp_st2059_required",), bool(st2110_links))),
                "ptp_st2059_locked": bool(_first_present(sp, ("ptp_st2059_locked",), True)),
                "clearance_status": _enum_val(_first_present(sp, ("clearance_status",), "cleared"), "cleared"),
                "prompt_token": str(_first_present(sp, ("prompt_token",), "")),
                "violations": [str(v) for v in list(_first_present(sp, ("violations",), []) or [])],
            })
    else:
        default_links = [
            _normalize_signal_link({
                "link_id": "VV-S01-CAM-DIT",
                "source_device": "A-Cam Main Out",
                "destination_device": "DIT Cart 12G/IP Router",
                "protocol": "sdi_12g_st2082",
                "cable_type": "belden_4794r_12g",
                "cable_length_m": 45.0,
                "insertion_loss_db": 16.65,
                "bitrate_gbps": 4.2,
                "fabric_capacity_gbps": 25.0,
                "link_latency_ms": 8.0,
                "link_cleared": True,
            }, 1),
            _normalize_signal_link({
                "link_id": "VV-S01-DIT-VILLAGE",
                "source_device": "DIT LUT Box Output",
                "destination_device": "Client Village Grade-2 OLED",
                "protocol": "sdi_12g_st2082",
                "cable_type": "belden_4794r_12g",
                "cable_length_m": 35.0,
                "insertion_loss_db": 12.95,
                "bitrate_gbps": 4.2,
                "fabric_capacity_gbps": 25.0,
                "link_latency_ms": 12.0,
                "link_cleared": True,
            }, 2),
            _normalize_signal_link({
                "link_id": "VV-S01-WL-DIR",
                "source_device": "A-Cam Zero-Delay TX",
                "destination_device": "Director Handheld & 1st AC Focus",
                "protocol": "wireless_zero_delay_6g",
                "cable_type": "wireless_rf",
                "cable_length_m": 0.0,
                "insertion_loss_db": 0.0,
                "bitrate_gbps": 1.05,
                "fabric_capacity_gbps": 25.0,
                "link_latency_ms": 16.0,
                "link_cleared": True,
            }, 3),
        ]
        default_mons = [
            _normalize_ref_monitor({
                "monitor_id": "MON-S01-DIT-G1",
                "role_label": "DIT Cart Grade-1 Reference OLED",
                "grade": "grade1_oled_reference",
                "panel_peak_nits": 1000.0,
                "supports_hdr_pq": True,
                "calibration_age_days": 4,
                "delta_e_2000": 0.65,
                "whitepoint_duv": 0.0011,
                "ambient_surround_nits": 4.0,
                "lut_box_active": True,
                "calibration_cleared": True,
            }, 1),
            _normalize_ref_monitor({
                "monitor_id": "MON-S01-CLIENT-G2",
                "role_label": "Agency / Client Village OLED",
                "grade": "grade2_client_village",
                "panel_peak_nits": 800.0,
                "supports_hdr_pq": True,
                "calibration_age_days": 6,
                "delta_e_2000": 1.0,
                "whitepoint_duv": 0.0018,
                "ambient_surround_nits": 8.0,
                "lut_box_active": True,
                "calibration_cleared": True,
            }, 2),
        ]
        scenes_payload.append({
            "scene_index": 1,
            "links": default_links,
            "monitors": default_mons,
            "max_insertion_loss_db": 16.65,
            "total_st2110_bitrate_gbps": 0.0,
            "fabric_utilization_pct": 0.0,
            "max_glass_to_glass_ms": 16.0,
            "max_monitor_delta_e": 1.0,
            "max_monitor_duv": 0.0018,
            "ptp_st2059_required": False,
            "ptp_st2059_locked": True,
            "clearance_status": "cleared",
            "prompt_token": "",
            "violations": [],
        })

    tot_links = sum(len(s["links"]) for s in scenes_payload)
    tot_mons = sum(len(s["monitors"]) for s in scenes_payload)
    max_sdi = max((s["max_insertion_loss_db"] for s in scenes_payload), default=0.0)
    peak_util = max((s["fabric_utilization_pct"] for s in scenes_payload), default=0.0)
    max_lat = max((s["max_glass_to_glass_ms"] for s in scenes_payload), default=0.0)
    max_de = max((s["max_monitor_delta_e"] for s in scenes_payload), default=0.0)
    all_mons_cal = bool(tot_mons > 0) and all(
        bool(s["monitors"]) and all(m["calibration_cleared"] for m in s["monitors"])
        for s in scenes_payload
    )
    manifest_violations = (
        [str(v) for v in list(_first_present(manifest, ("violations",), []) or [])]
        if manifest is not None
        else []
    )
    default_cleared = (
        tot_links > 0
        and tot_mons > 0
        and all_mons_cal
        and max_sdi <= _SDI_SAFE_LOSS_DB
        and peak_util <= max_util_thresh
        and max_lat <= max_lat_thresh
        and not manifest_violations
    )

    return {
        "video_village_token": str(_first_present(manifest, ("video_village_token",), "VV-DEFAULT") if manifest is not None else "VV-DEFAULT"),
        "domain_archetype": _enum_val(
            _first_present(manifest, ("domain_archetype",), getattr(bible, "domain_archetype", "automotive_robotics"))
            if manifest is not None
            else getattr(bible, "domain_archetype", "automotive_robotics"),
            "automotive_robotics",
        ),
        "storytelling_mode": mode_label,
        "sdi_safe_loss_db": _SDI_SAFE_LOSS_DB,
        "sdi_cliff_loss_db": _SDI_CLIFF_LOSS_DB,
        "mode_a_max_latency_ms": _MODE_A_MAX_LATENCY_MS,
        "mode_b_max_latency_ms": _MODE_B_MAX_LATENCY_MS,
        "max_latency_threshold_ms": max_lat_thresh,
        "max_fabric_util_threshold_pct": max_util_thresh,
        "grade1_max_delta_e": _GRADE1_MAX_DELTA_E,
        "grade1_max_duv": _GRADE1_MAX_DUV,
        "total_signal_links": _finite_int(_first_present(manifest, ("total_signal_links",), tot_links) if manifest is not None else tot_links, tot_links),
        "total_reference_monitors": _finite_int(_first_present(manifest, ("total_reference_monitors",), tot_mons) if manifest is not None else tot_mons, tot_mons),
        "max_sdi_loss_db": round(_safe_float(_first_present(manifest, ("max_sdi_loss_db",), max_sdi) if manifest is not None else max_sdi, max_sdi), 3),
        "peak_st2110_utilization_pct": round(_safe_float(_first_present(manifest, ("peak_st2110_utilization_pct",), peak_util) if manifest is not None else peak_util, peak_util), 2),
        "max_latency_ms": round(_safe_float(_first_present(manifest, ("max_latency_ms",), max_lat) if manifest is not None else max_lat, max_lat), 2),
        "max_monitor_delta_e": round(_safe_float(_first_present(manifest, ("max_monitor_delta_e",), max_de) if manifest is not None else max_de, max_de), 3),
        "all_monitors_calibrated": bool(_first_present(manifest, ("all_monitors_calibrated",), all_mons_cal) if manifest is not None else all_mons_cal),
        "video_village_cleared": bool(_first_present(manifest, ("video_village_cleared",), default_cleared) if manifest is not None else default_cleared),
        "open_signal_holds": _finite_int(_first_present(manifest, ("open_signal_holds",), len(manifest_violations)) if manifest is not None else len(manifest_violations), len(manifest_violations)),
        "clearance_status": _enum_val(
            _first_present(manifest, ("clearance_status",), "cleared" if default_cleared else "sdi_attenuation_cliff_hold")
            if manifest is not None
            else ("cleared" if default_cleared else "sdi_attenuation_cliff_hold"),
            "cleared",
        ),
        "violations": manifest_violations,
        "scenes": scenes_payload,
    }


def build_v236_hud_css() -> str:
    """Returns CSS styles for High-Speed Tabletop & Macro HUD and DIT Video Village Signal HUD."""
    return """
    /* V236 High-Speed Tabletop Macro & DIT Live-Grade Video Village Signal Routing HUD CSS */
    #modal-high-speed-tabletop, #modal-video-village-signal {
      display: none; position: fixed; z-index: 10056; left: 0; top: 0; width: 100%; height: 100%;
      background-color: rgba(8, 10, 16, 0.88); backdrop-filter: blur(10px);
    }
    #modal-high-speed-tabletop.open, #modal-video-village-signal.open {
      display: flex; align-items: center; justify-content: center;
    }
    .v236-dialog {
      background: #12151f; color: #f1f5f9; padding: 22px 24px; border-radius: 10px;
      border: 1px solid #2a3347; width: min(960px, 92vw); max-height: 88vh; overflow: auto;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65);
    }
    .v236-dialog:focus-visible, .v236-btn:focus-visible, .v236-scene-select:focus-visible {
      outline: 2px solid #38bdf8; outline-offset: 2px;
    }
    .v236-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      border-bottom: 1px solid #243045; padding-bottom: 12px; margin-bottom: 14px;
    }
    .v236-title { margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.03em; color: #f8fafc; }
    .v236-meta-row {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; font-size: 12px;
      font-family: var(--font-mono, monospace);
    }
    .v236-pill {
      padding: 4px 10px; border-radius: 999px; background: #1e293b; border: 1px solid #334155;
      color: #e2e8f0;
    }
    .v236-pill.ok { border-color: #10b981; color: #6ee7b7; }
    .v236-pill.warn { border-color: #ef4444; color: #fca5a5; }
    .v236-svg-wrap {
      background: #0b0e15; border: 1px solid #1f2937; border-radius: 8px; padding: 12px;
      margin-bottom: 14px; overflow-x: auto;
    }
    .v236-actions {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    }
    .v236-btn {
      background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 6px 12px; font-size: 12px; cursor: pointer; font-family: var(--font-mono, monospace);
    }
    .v236-btn:hover { background: #334155; border-color: #38bdf8; }
    .v236-scene-select {
      background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 5px 10px; font-size: 12px; font-family: var(--font-mono, monospace);
    }
    .v236-live-status {
      margin-top: 8px; font-size: 11px; color: #94a3b8; font-family: var(--font-mono, monospace);
      min-height: 16px;
    }
    """


def build_v236_hud_html(
    bible_or_hs: Any,
    vv_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML markup for High-Speed Tabletop & Macro HUD and DIT Video Village Signal HUD modals."""
    if isinstance(bible_or_hs, dict) and vv_state is not None:
        hs_state = bible_or_hs
        vid_state = vv_state
    else:
        hs_state = synthesize_v236_high_speed_tabletop_state(bible_or_hs)
        vid_state = synthesize_v236_video_village_signal_state(bible_or_hs)

    # High-Speed Tabletop state interpolation
    hs_tok = html_escape(str(hs_state.get("high_speed_token", "")), quote=True)
    hs_status = html_escape(str(hs_state.get("clearance_status", "unverified")), quote=True)
    hs_ok = bool(hs_state.get("high_speed_cleared", False)) and not (hs_state.get("violations") or [])
    hs_cls = "ok" if hs_ok else "warn"
    hs_cam = html_escape(str(hs_state.get("primary_camera_system", "phantom_flex4k")), quote=True)
    hs_fps = _safe_float(hs_state.get("peak_capture_fps", 1000.0), 1000.0)
    hs_loss = _safe_float(hs_state.get("max_light_loss_stops", 0.0), 0.0)
    hs_flick = _safe_float(hs_state.get("max_flicker_modulation_pct", 0.0), 0.0)
    hs_flick_cls = "ok" if hs_state.get("all_flicker_free", False) else "warn"
    hs_temp = _safe_float(hs_state.get("max_subject_temp_rise_c", 0.0), 0.0)
    hs_temp_cls = "ok" if hs_state.get("all_thermal_safe", False) else "warn"
    hs_offload = _safe_float(hs_state.get("total_burst_offload_gb", 0.0), 0.0)
    hs_mode = html_escape(str(hs_state.get("storytelling_mode", "A")), quote=True)

    # Video Village Signal Routing state interpolation
    vv_tok = html_escape(str(vid_state.get("video_village_token", "")), quote=True)
    vv_status = html_escape(str(vid_state.get("clearance_status", "unverified")), quote=True)
    vv_ok = bool(vid_state.get("video_village_cleared", False)) and not (vid_state.get("violations") or [])
    vv_cls = "ok" if vv_ok else "warn"
    vv_links = _finite_int(vid_state.get("total_signal_links", 0), 0)
    vv_mons = _finite_int(vid_state.get("total_reference_monitors", 0), 0)
    vv_sdi = _safe_float(vid_state.get("max_sdi_loss_db", 0.0), 0.0)
    vv_sdi_cls = "ok" if vv_sdi <= _SDI_SAFE_LOSS_DB else "warn"
    vv_util = _safe_float(vid_state.get("peak_st2110_utilization_pct", 0.0), 0.0)
    vv_lat = _safe_float(vid_state.get("max_latency_ms", 0.0), 0.0)
    vv_de = _safe_float(vid_state.get("max_monitor_delta_e", 0.0), 0.0)
    vv_cal_ok = bool(vid_state.get("all_monitors_calibrated", False))
    vv_cal_cls = "ok" if vv_cal_ok else "warn"
    vv_mode = html_escape(str(vid_state.get("storytelling_mode", "A")), quote=True)

    hs_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_index", i), i)}">Scene {_finite_int(sc.get("scene_index", i), i)} '
        f'({html_escape(str(sc.get("camera_system", "")), quote=True)} @ {_safe_float((sc.get("burst") or {}).get("capture_fps", 0.0), 0.0):.0f} fps)</option>'
        for i, sc in enumerate(hs_state.get("scenes", []) or [], start=1)
    )
    vv_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_index", i), i)}">Scene {_finite_int(sc.get("scene_index", i), i)} '
        f'({len(sc.get("links") or [])} links, {len(sc.get("monitors") or [])} monitors)</option>'
        for i, sc in enumerate(vid_state.get("scenes", []) or [], start=1)
    )

    return f"""
    <!-- High-Speed Tabletop & Macro Cinematography HUD (PM-FEAT-071) -->
    <div id="modal-high-speed-tabletop" role="dialog" aria-modal="true" aria-labelledby="v236-hs-title" tabindex="-1">
      <div class="v236-dialog" role="document" tabindex="0">
        <div class="v236-header">
          <h2 id="v236-hs-title" class="v236-title">High-Speed Tabletop &amp; Macro Cinematography HUD [Shift+F3]</h2>
          <button type="button" class="v236-btn" onclick="closeAllV236HUDs('', true)" aria-label="Close High-Speed Tabletop HUD">Close</button>
        </div>
        <div class="v236-meta-row">
          <span class="v236-pill {hs_cls}">Status: {hs_status}</span>
          <span class="v236-pill">Token: {hs_tok}</span>
          <span class="v236-pill">Mode: {hs_mode}</span>
          <span class="v236-pill">Camera: {hs_cam}</span>
          <span class="v236-pill">Peak FPS: {hs_fps:.0f}</span>
          <span class="v236-pill">Light Loss: +{hs_loss:.2f} EV</span>
          <span class="v236-pill {hs_flick_cls}">Flicker: {hs_flick:.2f}%</span>
          <span class="v236-pill {hs_temp_cls}">Temp Rise: +{hs_temp:.2f} &deg;C</span>
          <span class="v236-pill">Offload: {hs_offload:.1f} GB</span>
        </div>
        <div class="v236-svg-wrap">
          <svg id="high-speed-tabletop-svg" viewBox="0 0 760 260" width="100%" height="260" role="img" aria-label="CineMag RAM Pre and Post-Trigger Burst Timeline, Flicker Modulation Curve with Mode A 3.0% and Mode B 1.0% Thresholds, EV Light-Loss and Lux Multiplier Gauge, and Subject Thermal Rise Bar"></svg>
        </div>
        <div class="v236-actions">
          <label for="v236-hs-scene-select">Scene:
            <select id="v236-hs-scene-select" class="v236-scene-select" onchange="renderV236HighSpeedTabletopSVG(parseInt(this.value, 10))">{hs_opts}</select>
          </label>
          <div>
            <button type="button" class="v236-btn" onclick="window.downloadV236HighSpeedTabletopCSV()">Download High-Speed CSV</button>
            <button type="button" class="v236-btn" onclick="window.downloadV236HighSpeedTabletopJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v236-hs-live-status" class="v236-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>

    <!-- DIT Live-Grade Video Village & Signal Routing HUD (PM-FEAT-072) -->
    <div id="modal-video-village-signal" role="dialog" aria-modal="true" aria-labelledby="v236-vv-title" tabindex="-1">
      <div class="v236-dialog" role="document" tabindex="0">
        <div class="v236-header">
          <h2 id="v236-vv-title" class="v236-title">DIT Live-Grade Video Village &amp; Signal Routing HUD [Shift+F9]</h2>
          <button type="button" class="v236-btn" onclick="closeAllV236HUDs('', true)" aria-label="Close Video Village Signal HUD">Close</button>
        </div>
        <div class="v236-meta-row">
          <span class="v236-pill {vv_cls}">Status: {vv_status}</span>
          <span class="v236-pill">Token: {vv_tok}</span>
          <span class="v236-pill">Mode: {vv_mode}</span>
          <span class="v236-pill">Links: {vv_links}</span>
          <span class="v236-pill">Monitors: {vv_mons}</span>
          <span class="v236-pill {vv_sdi_cls}">Max SDI Loss: {vv_sdi:.1f} dB</span>
          <span class="v236-pill">ST 2110 Util: {vv_util:.1f}%</span>
          <span class="v236-pill">Max Latency: {vv_lat:.1f} ms</span>
          <span class="v236-pill {vv_cal_cls}">Max &Delta;E2000: {vv_de:.2f}</span>
        </div>
        <div class="v236-svg-wrap">
          <svg id="video-village-signal-svg" viewBox="0 0 760 260" width="100%" height="260" role="img" aria-label="12G-SDI Coax Attenuation vs Distance Curve with 32.0 dB Safe Limit, 40.0 dB ST 2082-1 Cliff, and OS2 Fiber Cutover Line, ST 2110-20 Fabric Utilization Meter, Glass-to-Glass Latency Bar, and Grade-1 OLED Calibration Badge"></svg>
        </div>
        <div class="v236-actions">
          <label for="v236-vv-scene-select">Scene:
            <select id="v236-vv-scene-select" class="v236-scene-select" onchange="renderV236VideoVillageSignalSVG(parseInt(this.value, 10))">{vv_opts}</select>
          </label>
          <div>
            <button type="button" class="v236-btn" onclick="window.downloadV236VideoVillageSignalCSV()">Download Signal Routing CSV</button>
            <button type="button" class="v236-btn" onclick="window.downloadV236VideoVillageSignalJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v236-vv-live-status" class="v236-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>
    """


def build_v236_hud_js(
    bible_or_hs: Any,
    vv_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds JavaScript controllers and interactive SVG visualizations for v236 HUDs."""
    if isinstance(bible_or_hs, dict) and vv_state is not None:
        hs_state = bible_or_hs
        vid_state = vv_state
    else:
        hs_state = synthesize_v236_high_speed_tabletop_state(bible_or_hs)
        vid_state = synthesize_v236_video_village_signal_state(bible_or_hs)

    js_template = r"""
    window.v236HighSpeedTabletopData = __HIGH_SPEED_TABLETOP_JSON__;
    window.v236VideoVillageSignalData = __VIDEO_VILLAGE_SIGNAL_JSON__;
    window.v236AppVersion = __APP_VERSION__;

    window.v236HighSpeedTabletopOpen = false;
    window.v236VideoVillageSignalOpen = false;
    window.v236LastFocus = null;
    window._v236Initialized = false;
    window.v236ActiveScene = 1;

    function _v236Num(v, fb) {
      if (v === null || v === '' || v === undefined || typeof v === 'boolean') return fb;
      const n = Number(v);
      return Number.isFinite(n) ? n : fb;
    }

    function _v236Esc(val) {
      return String(val == null ? '' : val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function _v236IsModeB(modeVal) {
      const s = String(modeVal == null ? 'A' : modeVal).trim();
      return /^(?:MODE[\s_-]*B\b|B\b)|CONTINUOUS|EXTENSION|ONER/i.test(s);
    }

    function _v236IsInsideV236Modal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(el.closest('#modal-high-speed-tabletop') || el.closest('#modal-video-village-signal'));
    }

    function _v236IsInsideAnyModal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(
        _v236IsInsideV236Modal(el) ||
        el.closest('[role="dialog"]')
      );
    }

    function _v236IsUsableFocusTarget(el) {
      return Boolean(
        el &&
        el !== document.body &&
        el !== document.documentElement &&
        typeof el.focus === 'function' &&
        document.contains(el) &&
        !_v236IsInsideAnyModal(el)
      );
    }

    function _v236CaptureOpenerFocus(fallbackBtnId) {
      const active = document.activeElement;
      if (_v236IsUsableFocusTarget(active)) {
        window.v236LastFocus = active;
        return;
      }
      if (_v236IsUsableFocusTarget(window.v236LastFocus)) {
        return;
      }
      if (fallbackBtnId) {
        const fb = document.getElementById(fallbackBtnId);
        if (_v236IsUsableFocusTarget(fb)) {
          window.v236LastFocus = fb;
        }
      }
    }

    function _v236RestoreOpenerFocus(fallbackBtnId) {
      let target = window.v236LastFocus;
      window.v236LastFocus = null;
      if (!_v236IsUsableFocusTarget(target) && fallbackBtnId) {
        const fb = document.getElementById(fallbackBtnId);
        if (_v236IsUsableFocusTarget(fb)) {
          target = fb;
        }
      }
      if (_v236IsUsableFocusTarget(target)) {
        try { target.focus(); } catch (_) {}
      }
    }

    function _v236SyncLauncherBtn(btnId, isOpen) {
      const btn = document.getElementById(btnId);
      if (!btn) return;
      btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      if (isOpen) btn.classList.add('active');
      else btn.classList.remove('active');
    }

    function _v236Announce(elId, msg) {
      const el = document.getElementById(elId);
      if (el) el.textContent = msg;
    }

    function _v236Notify(msg, liveElId) {
      if (liveElId) _v236Announce(liveElId, msg);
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

    function renderV236HighSpeedTabletopSVG(sceneIdx) {
      const svg = document.getElementById('high-speed-tabletop-svg');
      if (!svg) return;
      const manifest = window.v236HighSpeedTabletopData || {};
      const scenes = manifest.scenes || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="130" fill="#94a3b8" font-size="13">No high-speed tabletop scenes configured</text>';
        return;
      }

      const modeStr = String(manifest.storytelling_mode || 'A').trim().toUpperCase();
      const isModeB = _v236IsModeB(modeStr);
      const modeAFlicker = _v236Num(manifest.mode_a_max_flicker_pct, 3.0);
      const modeBFlicker = _v236Num(manifest.mode_b_max_flicker_pct, 1.0);
      const activeFlickerLimit = _v236Num(manifest.max_flicker_threshold_pct, isModeB ? modeBFlicker : modeAFlicker);
      const ramHeadroom = _v236Num(manifest.ram_headroom_factor, 1.25);

      const burst = sc.burst || {};
      const macro = sc.macro_optics || {};
      const ft = sc.flicker_thermal || {};
      const violations = Array.isArray(sc.violations) ? sc.violations : [];

      const capFps = _v236Num(burst.capture_fps, 1000.0);
      const shutterDeg = _v236Num(burst.shutter_angle_deg, 180.0);
      const ramGb = _v236Num(burst.ram_buffer_gb, 128.0);
      const burstSec = _v236Num(burst.burst_duration_sec, 2.0);
      const maxRamSec = _v236Num(burst.max_ram_record_sec, 9.645);
      const prePct = Math.max(0.0, Math.min(100.0, _v236Num(burst.pre_trigger_pct, 50.0)));
      const rawGbps = _v236Num(burst.raw_data_rate_gbps, 106.17);
      const sustGbps = _v236Num(burst.sustained_stream_gbps, 0.0);
      const streamingCapable = sustGbps >= rawGbps && rawGbps < 999.0;

      const effT = _v236Num(macro.effective_t_stop, 4.2);
      const nomT = _v236Num(macro.nominal_t_stop, 2.8);
      const mag = _v236Num(macro.magnification_ratio, 0.5);
      const bellowsStops = _v236Num(macro.bellows_light_loss_stops, 1.17);
      const dofMm = _v236Num(macro.macro_dof_mm, 0.64);
      const totalLoss = _v236Num(sc.total_light_loss_stops, 6.55);
      const luxMult = _v236Num(sc.lux_multiplier, Math.pow(2, Math.max(0, Math.min(12, totalLoss))));

      const flickerPct = _v236Num(ft.flicker_modulation_pct, 0.0);
      const flickerOk = Boolean(ft.flicker_free_ok) && flickerPct <= activeFlickerLimit + 1e-9;
      const reqLux = _v236Num(ft.required_lux, 24000.0);
      const irradWm2 = _v236Num(ft.radiant_irradiance_w_m2, 218.0);
      const dwellSec = _v236Num(ft.dwell_seconds, 8.0);
      const tempRise = _v236Num(ft.subject_temp_rise_c, 0.0);
      const maxSafeTemp = Math.max(0.1, _v236Num(ft.max_safe_temp_rise_c, 2.0));
      const thermalOk = Boolean(ft.thermal_safe_ok) && tempRise <= maxSafeTemp + 1e-9;

      const reqRamSec = burstSec * ramHeadroom;
      const ramOk = streamingCapable || maxRamSec >= reqRamSec - 1e-9;
      const cleared =
        String(sc.clearance_status || '').toUpperCase() === 'CLEARED' &&
        flickerOk &&
        thermalOk &&
        ramOk &&
        violations.length === 0;
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Panel A (Top-Left): CineMag RAM Pre/Post-Trigger Burst Timeline Bar (x=24..376, y=54..116)
      const ramX = 24;
      const ramW = 340;
      const ramScaleMax = Math.max(maxRamSec, reqRamSec, burstSec, 1.0);
      const burstBarW = Math.min(ramW, Math.max(6, Math.round((burstSec / ramScaleMax) * ramW)));
      const preW = Math.round(burstBarW * (prePct / 100.0));
      const postW = Math.max(0, burstBarW - preW);
      const trigX = ramX + preW;
      const headroomX = ramX + Math.min(ramW, Math.round((reqRamSec / ramScaleMax) * ramW));
      const ramCapX = ramX + Math.min(ramW, Math.round((maxRamSec / ramScaleMax) * ramW));
      const ramStatusCol = ramOk ? '#10b981' : '#ef4444';

      // Panel B (Bottom-Left): Flicker Modulation Curve with Mode A 3.0% & Mode B 1.0% Thresholds (x=24..364, y=136..210)
      const flX = 24;
      const flY = 142;
      const flW = 340;
      const flH = 66;
      const flScaleMax = Math.max(5.0, flickerPct * 1.2);
      const yForFlicker = (pct) => Math.round(flY + flH - (Math.min(flScaleMax, Math.max(0, pct)) / flScaleMax) * flH);
      const modeAY = yForFlicker(modeAFlicker);
      const modeBY = yForFlicker(modeBFlicker);
      const curFlY = yForFlicker(flickerPct);
      // Build deterministic flicker modulation waveform path across shutter cycles
      const pts = [];
      for (let step = 0; step <= 24; step += 1) {
        const px = flX + Math.round((step / 24) * flW);
        const wave = 0.5 + 0.5 * Math.sin(step * Math.PI * 0.75);
        const val = flickerPct * (0.45 + 0.55 * wave);
        const py = yForFlicker(val);
        pts.push((step === 0 ? 'M ' : 'L ') + px + ' ' + py);
      }
      const flCol = flickerOk ? '#10b981' : '#ef4444';

      // Panel C (Top-Right): EV Light-Loss & Lux Multiplier Gauge (x=392..736, y=54..122)
      const evX = 392;
      const evW = 344;
      const evScaleMax = 12.0;
      const totalEvW = Math.min(evW, Math.max(4, Math.round((Math.min(evScaleMax, Math.max(0, totalLoss)) / evScaleMax) * evW)));
      const bellowsEvW = Math.min(totalEvW, Math.round((Math.min(evScaleMax, Math.max(0, bellowsStops)) / evScaleMax) * evW));

      // Panel D (Bottom-Right): Subject Thermal Rise Bar vs Safe Ceiling (x=392..736, y=142..210)
      const thX = 392;
      const thW = 344;
      const thScaleMax = Math.max(maxSafeTemp * 1.35, tempRise * 1.15, 1.0);
      const thBarW = Math.min(thW, Math.max(4, Math.round((Math.max(0, tempRise) / thScaleMax) * thW)));
      const thCeilX = thX + Math.min(thW, Math.round((maxSafeTemp / thScaleMax) * thW));
      const thCol = thermalOk ? '#10b981' : '#ef4444';

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="260" fill="#0b0e15"/>' +
        '<text x="24" y="24" fill="#38bdf8" font-size="12.5" font-family="monospace">SCENE ' + _v236Esc(sc.scene_index) + ' | MODE ' + _v236Esc(modeStr) + ' | ' + _v236Esc(sc.camera_system).toUpperCase() + ' @ ' + capFps.toFixed(0) + ' FPS (' + shutterDeg.toFixed(0) + '&deg;)</text>' +
        '<rect x="598" y="8" width="138" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="667" y="24" text-anchor="middle" fill="' + badgeColor + '" font-size="10.5" font-family="monospace">' + _v236Esc(sc.clearance_status) + '</text>' +

        // Panel A: CineMag RAM Pre/Post-Trigger Burst Timeline
        '<text x="24" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">CineMag RAM Burst (' + ramGb.toFixed(0) + ' GB | ' + rawGbps.toFixed(1) + ' Gbps | ' + (streamingCapable ? 'STREAM OK' : 'Max ' + maxRamSec.toFixed(2) + 's') + ')</text>' +
        '<rect x="' + ramX + '" y="58" width="' + ramW + '" height="22" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + ramX + '" y="58" width="' + preW + '" height="22" rx="3" fill="#38bdf8" fill-opacity="0.85"/>' +
        '<rect x="' + trigX + '" y="58" width="' + postW + '" height="22" rx="2" fill="#818cf8" fill-opacity="0.85"/>' +
        '<line x1="' + trigX + '" y1="53" x2="' + trigX + '" y2="85" stroke="#facc15" stroke-width="2"/>' +
        '<line x1="' + headroomX + '" y1="54" x2="' + headroomX + '" y2="84" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="3 2"/>' +
        '<line x1="' + ramCapX + '" y1="54" x2="' + ramCapX + '" y2="84" stroke="' + ramStatusCol + '" stroke-width="1.8"/>' +
        '<text x="24" y="98" fill="#38bdf8" font-size="9" font-family="monospace">Pre ' + prePct.toFixed(0) + '%</text>' +
        '<text x="96" y="98" fill="#a5b4fc" font-size="9" font-family="monospace">Post ' + (100 - prePct).toFixed(0) + '% (' + burstSec.toFixed(2) + 's)</text>' +
        '<text x="234" y="98" fill="#f59e0b" font-size="9" font-family="monospace">1.25x Gate: ' + reqRamSec.toFixed(2) + 's</text>' +

        // Panel B: Flicker Modulation Curve (Mode A 3.0% / Mode B 1.0%)
        '<text x="24" y="134" fill="#cbd5e1" font-size="10.5" font-family="monospace">Flicker Curve: ' + flickerPct.toFixed(2) + '% (' + _v236Esc(ft.ballast_type) + ')</text>' +
        '<rect x="' + flX + '" y="' + flY + '" width="' + flW + '" height="' + flH + '" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<line x1="' + flX + '" y1="' + modeAY + '" x2="' + (flX + flW) + '" y2="' + modeAY + '" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="4 3"/>' +
        '<text x="' + (flX + flW - 4) + '" y="' + (modeAY - 3) + '" text-anchor="end" fill="#f59e0b" font-size="8.5" font-family="monospace">Mode A 3.0%</text>' +
        '<line x1="' + flX + '" y1="' + modeBY + '" x2="' + (flX + flW) + '" y2="' + modeBY + '" stroke="#ef4444" stroke-width="1.2" stroke-dasharray="3 2"/>' +
        '<text x="' + (flX + flW - 4) + '" y="' + (modeBY - 3) + '" text-anchor="end" fill="#fca5a5" font-size="8.5" font-family="monospace">Mode B 1.0%</text>' +
        '<path d="' + pts.join(' ') + '" fill="none" stroke="' + flCol + '" stroke-width="2"/>' +
        '<circle cx="' + (flX + flW - 14) + '" cy="' + curFlY + '" r="3.5" fill="' + flCol + '"/>' +

        // Panel C: EV Light-Loss & Lux Multiplier Gauge
        '<text x="' + evX + '" y="50" fill="#cbd5e1" font-size="10.5" font-family="monospace">EV Light-Loss: +' + totalLoss.toFixed(2) + ' stops (Lux &times;' + luxMult.toFixed(1) + ')</text>' +
        '<rect x="' + evX + '" y="58" width="' + evW + '" height="18" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + evX + '" y="58" width="' + totalEvW + '" height="18" rx="4" fill="#f59e0b" fill-opacity="0.82"/>' +
        '<rect x="' + evX + '" y="58" width="' + bellowsEvW + '" height="18" rx="4" fill="#ec4899" fill-opacity="0.9"/>' +
        '<text x="' + evX + '" y="94" fill="#f9a8d4" font-size="9.5" font-family="monospace">Macro Bellows: +' + bellowsStops.toFixed(2) + ' EV | T/' + nomT.toFixed(1) + ' &rarr; T/' + effT.toFixed(2) + ' (m=' + mag.toFixed(2) + 'x)</text>' +
        '<text x="' + evX + '" y="109" fill="#94a3b8" font-size="9.5" font-family="monospace">DoF: ' + dofMm.toFixed(3) + ' mm | Illuminance: ' + reqLux.toFixed(0) + ' lux</text>' +

        // Panel D: Subject Thermal Rise vs Safe Ceiling
        '<text x="' + thX + '" y="142" fill="#cbd5e1" font-size="10.5" font-family="monospace">Subject Thermal Rise: +' + tempRise.toFixed(3) + ' &deg;C (Safe &le;' + maxSafeTemp.toFixed(2) + ' &deg;C)</text>' +
        '<rect x="' + thX + '" y="152" width="' + thW + '" height="20" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + thX + '" y="152" width="' + thBarW + '" height="20" rx="4" fill="' + thCol + '"/>' +
        '<line x1="' + thCeilX + '" y1="147" x2="' + thCeilX + '" y2="177" stroke="#ef4444" stroke-width="2" stroke-dasharray="3 2"/>' +
        '<text x="' + thX + '" y="191" fill="#94a3b8" font-size="9.5" font-family="monospace">Irradiance: ' + irradWm2.toFixed(1) + ' W/m&sup2; | Dwell: ' + dwellSec.toFixed(1) + ' s | ' + (thermalOk ? 'THERMAL SAFE' : 'MELT HOLD') + '</text>' +

        // Footer status strip
        '<line x1="24" y1="220" x2="736" y2="220" stroke="#1f2937" stroke-width="1"/>' +
        '<text x="24" y="238" fill="#cbd5e1" font-size="10" font-family="monospace">Playback Dilation: ' + _v236Num(burst.playback_dilation_x, 41.67).toFixed(1) + 'x | Exposure: ' + _v236Num(burst.exposure_us, 500.0).toFixed(0) + ' &micro;s | Res: ' + _v236Num(burst.resolution_w, 4096) + '&times;' + _v236Num(burst.resolution_h, 2160) + ' ' + _v236Num(burst.bit_depth, 12) + '-bit</text>' +
        '<text x="24" y="253" fill="' + (violations.length ? '#fca5a5' : '#94a3b8') + '" font-size="10" font-family="monospace">Violations: ' + (violations.length ? _v236Esc(violations[0]) : 'None — Optics, RAM Burst, Flicker &amp; Thermal Cleared') + '</text>';

      _v236Announce('v236-hs-live-status', 'High-Speed Scene ' + sc.scene_index + ': ' + capFps.toFixed(0) + ' fps, flicker ' + flickerPct.toFixed(2) + '%, temp +' + tempRise.toFixed(2) + ' C (' + sc.clearance_status + ')');
    }

    function renderV236VideoVillageSignalSVG(sceneIdx) {
      const svg = document.getElementById('video-village-signal-svg');
      if (!svg) return;
      const manifest = window.v236VideoVillageSignalData || {};
      const scenes = manifest.scenes || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="130" fill="#94a3b8" font-size="13">No video village signal scenes configured</text>';
        return;
      }

      const modeStr = String(manifest.storytelling_mode || 'A').trim().toUpperCase();
      const isModeB = _v236IsModeB(modeStr);
      const safeLossDb = _v236Num(manifest.sdi_safe_loss_db, 32.0);
      const cliffLossDb = _v236Num(manifest.sdi_cliff_loss_db, 40.0);
      const modeALatMs = _v236Num(manifest.mode_a_max_latency_ms, 83.3);
      const modeBLatMs = _v236Num(manifest.mode_b_max_latency_ms, 41.7);
      const activeLatBudget = _v236Num(manifest.max_latency_threshold_ms, isModeB ? modeBLatMs : modeALatMs);
      const maxUtilCap = _v236Num(manifest.max_fabric_util_threshold_pct, isModeB ? 70.0 : 80.0);
      const g1MaxDe = _v236Num(manifest.grade1_max_delta_e, 1.0);
      const g1MaxDuv = _v236Num(manifest.grade1_max_duv, 0.0020);

      const links = Array.isArray(sc.links) ? sc.links : [];
      const monitors = Array.isArray(sc.monitors) ? sc.monitors : [];
      const violations = Array.isArray(sc.violations) ? sc.violations : [];

      const maxLossDb = _v236Num(sc.max_insertion_loss_db, 0.0);
      const utilPct = _v236Num(sc.fabric_utilization_pct, 0.0);
      const st2110Gbps = _v236Num(sc.total_st2110_bitrate_gbps, 0.0);
      const maxLatMs = _v236Num(sc.max_glass_to_glass_ms, 0.0);
      const ptpReq = Boolean(sc.ptp_st2059_required);
      const ptpLocked = Boolean(sc.ptp_st2059_locked);

      const g1Mon = monitors.find((m) => String(m.grade || '') === 'grade1_oled_reference') || monitors[0] || null;
      const monGrade = g1Mon ? String(g1Mon.grade || 'grade1_oled_reference') : 'grade1_oled_reference';
      const isGrade1 = monGrade === 'grade1_oled_reference';
      const isGrade2 = monGrade === 'grade2_client_village';
      const monBadgeLabel = isGrade1 ? 'Grade-1 OLED' : (isGrade2 ? 'Grade-2 Client' : 'Field Monitor');
      const activeMaxDe = isGrade1 ? g1MaxDe : (isGrade2 ? (isModeB ? 1.5 : 2.0) : 3.0);
      const activeMaxDuv = isGrade1 ? g1MaxDuv : (isGrade2 ? 0.0030 : 0.0040);
      const g1De = g1Mon ? _v236Num(g1Mon.delta_e_2000, 0.0) : _v236Num(sc.max_monitor_delta_e, 0.0);
      const g1Duv = g1Mon ? _v236Num(g1Mon.whitepoint_duv, 0.0) : _v236Num(sc.max_monitor_duv, 0.0);
      const g1Age = g1Mon ? _v236Num(g1Mon.calibration_age_days, 0) : 0;
      const g1CalOk = Boolean(g1Mon && g1Mon.calibration_cleared) && g1De <= activeMaxDe + 1e-9 && g1Duv <= activeMaxDuv + 1e-9;

      const cleared =
        String(sc.clearance_status || '').toUpperCase() === 'CLEARED' &&
        links.length > 0 &&
        monitors.length > 0 &&
        maxLossDb <= safeLossDb + 1e-9 &&
        utilPct <= maxUtilCap + 1e-9 &&
        maxLatMs <= activeLatBudget + 1e-9 &&
        (!ptpReq || ptpLocked) &&
        violations.length === 0;
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Panel A (Left): 12G-SDI Coax Attenuation vs Distance Curve (x=24..376, y=54..196)
      const pX = 36;
      const pY = 56;
      const pW = 336;
      const pH = 136;
      const distMax = 150.0;
      const dbMax = 50.0;
      const xForM = (m) => Math.round(pX + (Math.min(distMax, Math.max(0, m)) / distMax) * pW);
      const yForDb = (db) => Math.round(pY + pH - (Math.min(dbMax, Math.max(0, db)) / dbMax) * pH);

      const safeY = yForDb(safeLossDb);
      const cliffY = yForDb(cliffLossDb);
      // OS2 fiber cutover distance where Belden 4794R 12G-SDI (37.0 dB/100m) reaches 32.0 dB safe limit (~86.5 m)
      const cutoverM = (safeLossDb / 37.0) * 100.0;
      const cutoverX = xForM(cutoverM);

      // Belden 4794R curve (37 dB/100m), Belden 1694A curve (49.5 dB/100m), OS2 Fiber curve (0.04 dB/100m)
      const curve4794 = 'M ' + xForM(0) + ' ' + yForDb(0) + ' L ' + xForM(135) + ' ' + yForDb(49.95);
      const curve1694 = 'M ' + xForM(0) + ' ' + yForDb(0) + ' L ' + xForM(101) + ' ' + yForDb(50.0);
      const curveOs2 = 'M ' + xForM(0) + ' ' + yForDb(0) + ' L ' + xForM(150) + ' ' + yForDb(0.06);

      let linkDotsHtml = '';
      links.forEach((lk) => {
        const lenM = _v236Num(lk.cable_length_m, 0.0);
        const lossDb = _v236Num(lk.insertion_loss_db, 0.0);
        const cx = xForM(lenM);
        const cy = yForDb(lossDb);
        const col = lk.fiber_cutover_required || lossDb > safeLossDb ? '#ef4444' : (String(lk.cable_type || '').indexOf('fiber') >= 0 ? '#10b981' : '#38bdf8');
        linkDotsHtml +=
          '<circle cx="' + cx + '" cy="' + cy + '" r="4.2" fill="' + col + '" stroke="#0b0e15" stroke-width="1"/>' +
          '<text x="' + Math.min(pX + pW - 24, cx + 6) + '" y="' + Math.max(pY + 12, cy - 5) + '" fill="' + col + '" font-size="8" font-family="monospace">' + _v236Esc(lk.link_id) + '</text>';
      });

      // Panel B (Top-Right): ST 2110-20 Fabric Utilization Meter (x=396..736, y=54..100)
      const uX = 396;
      const uW = 340;
      const utilBarW = Math.min(uW, Math.max(4, Math.round((Math.min(100, Math.max(0, utilPct)) / 100) * uW)));
      const utilCapX = uX + Math.round((maxUtilCap / 100.0) * uW);
      const utilCol = utilPct <= maxUtilCap ? '#10b981' : '#ef4444';

      // Panel C (Mid-Right): Glass-to-Glass 1f / 2f Latency Bar (x=396..736, y=110..158)
      const lX = 396;
      const lW = 340;
      const latScaleMax = Math.max(100.0, maxLatMs * 1.15);
      const latBarW = Math.min(lW, Math.max(4, Math.round((Math.max(0, maxLatMs) / latScaleMax) * lW)));
      const lat1fX = lX + Math.min(lW, Math.round((modeBLatMs / latScaleMax) * lW));
      const lat2fX = lX + Math.min(lW, Math.round((modeALatMs / latScaleMax) * lW));
      const latCol = maxLatMs <= activeLatBudget ? '#10b981' : '#ef4444';

      // Panel D (Bottom-Right): Grade-1 OLED Delta-E 2000 & D65 Duv Calibration Badge (x=396..736, y=166..210)
      const calCol = g1CalOk ? '#10b981' : '#ef4444';

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="260" fill="#0b0e15"/>' +
        '<text x="24" y="24" fill="#38bdf8" font-size="12.5" font-family="monospace">SCENE ' + _v236Esc(sc.scene_index) + ' | MODE ' + _v236Esc(modeStr) + ' | ' + links.length + ' LINKS | ' + monitors.length + ' MONITORS | PTP: ' + (ptpReq ? (ptpLocked ? 'ST2059 LOCKED' : 'UNLOCKED HOLD') : 'SDI GENLOCK') + '</text>' +
        '<rect x="598" y="8" width="138" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="667" y="24" text-anchor="middle" fill="' + badgeColor + '" font-size="10.5" font-family="monospace">' + _v236Esc(sc.clearance_status) + '</text>' +

        // Panel A: 12G-SDI Coax Attenuation vs Distance Curve
        '<text x="36" y="49" fill="#cbd5e1" font-size="10" font-family="monospace">12G-SDI Attenuation vs Distance (dB / m)</text>' +
        '<rect x="' + pX + '" y="' + pY + '" width="' + pW + '" height="' + pH + '" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<rect x="' + pX + '" y="' + pY + '" width="' + pW + '" height="' + Math.max(0, cliffY - pY) + '" fill="#ef4444" fill-opacity="0.16"/>' +
        '<line x1="' + pX + '" y1="' + cliffY + '" x2="' + (pX + pW) + '" y2="' + cliffY + '" stroke="#ef4444" stroke-width="1.4" stroke-dasharray="4 2"/>' +
        '<text x="' + (pX + 6) + '" y="' + (cliffY - 3) + '" fill="#fca5a5" font-size="8" font-family="monospace">40.0 dB ST 2082-1 Cliff</text>' +
        '<line x1="' + pX + '" y1="' + safeY + '" x2="' + (pX + pW) + '" y2="' + safeY + '" stroke="#f59e0b" stroke-width="1.4" stroke-dasharray="4 3"/>' +
        '<text x="' + (pX + 6) + '" y="' + (safeY - 3) + '" fill="#fcd34d" font-size="8" font-family="monospace">32.0 dB Safe Limit</text>' +
        '<line x1="' + cutoverX + '" y1="' + pY + '" x2="' + cutoverX + '" y2="' + (pY + pH) + '" stroke="#10b981" stroke-width="1.3" stroke-dasharray="3 3"/>' +
        '<text x="' + (cutoverX + 4) + '" y="' + (pY + pH - 6) + '" fill="#6ee7b7" font-size="8" font-family="monospace">OS2 Fiber Cutover (' + cutoverM.toFixed(0) + 'm)</text>' +
        '<path d="' + curve1694 + '" fill="none" stroke="#f97316" stroke-width="1.3" stroke-opacity="0.75"/>' +
        '<path d="' + curve4794 + '" fill="none" stroke="#38bdf8" stroke-width="1.8"/>' +
        '<path d="' + curveOs2 + '" fill="none" stroke="#10b981" stroke-width="1.8"/>' +
        linkDotsHtml +
        '<text x="36" y="206" fill="#94a3b8" font-size="8.5" font-family="monospace">0m</text>' +
        '<text x="' + xForM(75) + '" y="206" text-anchor="middle" fill="#94a3b8" font-size="8.5" font-family="monospace">75m</text>' +
        '<text x="' + (pX + pW) + '" y="206" text-anchor="end" fill="#94a3b8" font-size="8.5" font-family="monospace">150m</text>' +

        // Panel B: ST 2110-20 Fabric Utilization Meter
        '<text x="' + uX + '" y="56" fill="#cbd5e1" font-size="10.5" font-family="monospace">ST 2110-20 Fabric Util: ' + utilPct.toFixed(1) + '% (' + st2110Gbps.toFixed(2) + ' Gbps | Cap &le;' + maxUtilCap.toFixed(0) + '%)</text>' +
        '<rect x="' + uX + '" y="64" width="' + uW + '" height="16" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + uX + '" y="64" width="' + utilBarW + '" height="16" rx="4" fill="' + utilCol + '"/>' +
        '<line x1="' + utilCapX + '" y1="60" x2="' + utilCapX + '" y2="84" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +

        // Panel C: Glass-to-Glass Latency Bar (1f = 41.7 ms Mode B, 2f = 83.3 ms Mode A)
        '<text x="' + lX + '" y="110" fill="#cbd5e1" font-size="10.5" font-family="monospace">Glass-to-Glass Latency: ' + maxLatMs.toFixed(1) + ' ms (1f 41.7ms / 2f 83.3ms)</text>' +
        '<rect x="' + lX + '" y="118" width="' + lW + '" height="16" rx="4" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + lX + '" y="118" width="' + latBarW + '" height="16" rx="4" fill="' + latCol + '"/>' +
        '<line x1="' + lat1fX + '" y1="114" x2="' + lat1fX + '" y2="138" stroke="#ef4444" stroke-width="1.6" stroke-dasharray="2 2"/>' +
        '<line x1="' + lat2fX + '" y1="114" x2="' + lat2fX + '" y2="138" stroke="#f59e0b" stroke-width="1.6" stroke-dasharray="2 2"/>' +
        '<text x="' + lat1fX + '" y="148" text-anchor="middle" fill="#fca5a5" font-size="8" font-family="monospace">1f (Mode B)</text>' +
        '<text x="' + lat2fX + '" y="148" text-anchor="middle" fill="#fcd34d" font-size="8" font-family="monospace">2f (Mode A)</text>' +

        // Panel D: Reference Monitor Calibration Badge
        '<rect x="396" y="162" width="340" height="44" rx="6" fill="' + calCol + '" fill-opacity="0.14" stroke="' + calCol + '"/>' +
        '<text x="408" y="180" fill="' + calCol + '" font-size="10.5" font-weight="bold" font-family="monospace">' + _v236Esc(monBadgeLabel) + ': &Delta;E2000 ' + g1De.toFixed(2) + ' (&le;' + activeMaxDe.toFixed(1) + ') | D65 &Delta;u&apos;v&apos; ' + g1Duv.toFixed(4) + '</text>' +
        '<text x="408" y="197" fill="#cbd5e1" font-size="9.5" font-family="monospace">Age: ' + g1Age + 'd | LUT Box: ' + (g1Mon && g1Mon.lut_box_active ? 'ACTIVE' : 'BYPASS') + ' | Status: ' + (g1CalOk ? 'CALIBRATED' : 'CAL HOLD') + '</text>' +

        // Footer status strip
        '<line x1="24" y1="220" x2="736" y2="220" stroke="#1f2937" stroke-width="1"/>' +
        '<text x="24" y="238" fill="#cbd5e1" font-size="10" font-family="monospace">Max SDI Attenuation: ' + maxLossDb.toFixed(2) + ' dB | Curves: Blue=4794R, Orange=1694A, Green=OS2 Fiber</text>' +
        '<text x="24" y="253" fill="' + (violations.length ? '#fca5a5' : '#94a3b8') + '" font-size="10" font-family="monospace">Violations: ' + (violations.length ? _v236Esc(violations[0]) : 'None — 12G-SDI, ST 2110 Fabric, Latency &amp; Grade-1 OLED Cleared') + '</text>';

      _v236Announce('v236-vv-live-status', 'Video Village Scene ' + sc.scene_index + ': SDI ' + maxLossDb.toFixed(1) + ' dB, ST2110 ' + utilPct.toFixed(1) + '%, latency ' + maxLatMs.toFixed(1) + ' ms (' + sc.clearance_status + ')');
    }

    function toggleV236HighSpeedTabletopHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-high-speed-tabletop');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v236HighSpeedTabletopOpen;
      if (willOpen && !window.v236HighSpeedTabletopOpen) {
        const hadUsableBeforeClose = _v236IsUsableFocusTarget(document.activeElement);
        if (hadUsableBeforeClose) {
          window.v236LastFocus = document.activeElement;
        }
        closeAllV236HUDs('highspeedtabletop', false);
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('modal-high-speed-tabletop');
        if (!hadUsableBeforeClose) {
          _v236CaptureOpenerFocus('btn-high-speed-tabletop-animatic');
        }
        window.v236HighSpeedTabletopOpen = true;
        modal.classList.add('open');
        _v236SyncLauncherBtn('btn-high-speed-tabletop-animatic', true);
        const sel = document.getElementById('v236-hs-scene-select');
        renderV236HighSpeedTabletopSVG(sel ? parseInt(sel.value, 10) : window.v236ActiveScene || 1);
        const dlg = modal.querySelector('.v236-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v236HighSpeedTabletopOpen) {
        window.v236HighSpeedTabletopOpen = false;
        modal.classList.remove('open');
        _v236SyncLauncherBtn('btn-high-speed-tabletop-animatic', false);
        if (restoreFocus !== false && !isV236HUDOpen()) {
          _v236RestoreOpenerFocus('btn-high-speed-tabletop-animatic');
        }
      }
    }

    function toggleV236VideoVillageSignalHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-video-village-signal');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v236VideoVillageSignalOpen;
      if (willOpen && !window.v236VideoVillageSignalOpen) {
        const hadUsableBeforeClose = _v236IsUsableFocusTarget(document.activeElement);
        if (hadUsableBeforeClose) {
          window.v236LastFocus = document.activeElement;
        }
        closeAllV236HUDs('videovillagesignal', false);
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('modal-video-village-signal');
        if (!hadUsableBeforeClose) {
          _v236CaptureOpenerFocus('btn-video-village-signal-animatic');
        }
        window.v236VideoVillageSignalOpen = true;
        modal.classList.add('open');
        _v236SyncLauncherBtn('btn-video-village-signal-animatic', true);
        const sel = document.getElementById('v236-vv-scene-select');
        renderV236VideoVillageSignalSVG(sel ? parseInt(sel.value, 10) : window.v236ActiveScene || 1);
        const dlg = modal.querySelector('.v236-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v236VideoVillageSignalOpen) {
        window.v236VideoVillageSignalOpen = false;
        modal.classList.remove('open');
        _v236SyncLauncherBtn('btn-video-village-signal-animatic', false);
        if (restoreFocus !== false && !isV236HUDOpen()) {
          _v236RestoreOpenerFocus('btn-video-village-signal-animatic');
        }
      }
    }

    function isV236HUDOpen() {
      return Boolean(window.v236HighSpeedTabletopOpen || window.v236VideoVillageSignalOpen);
    }

    function closeAllV236HUDs(except, restoreFocus) {
      const shouldRestore = restoreFocus !== false;
      let closedFallbackBtn = '';
      if (except !== 'highspeedtabletop' && except !== 'modal-high-speed-tabletop' && window.v236HighSpeedTabletopOpen) {
        closedFallbackBtn = 'btn-high-speed-tabletop-animatic';
        toggleV236HighSpeedTabletopHUD(false, false);
      }
      if (except !== 'videovillagesignal' && except !== 'modal-video-village-signal' && window.v236VideoVillageSignalOpen) {
        closedFallbackBtn = 'btn-video-village-signal-animatic';
        toggleV236VideoVillageSignalHUD(false, false);
      }
      if (shouldRestore && !isV236HUDOpen()) {
        _v236RestoreOpenerFocus(closedFallbackBtn);
      }
    }

    function sanitizeCsvV236(val) {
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

    function _v236DownloadBlob(filename, content, mimeType) {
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

    window.toggleV236HighSpeedTabletopHUD = toggleV236HighSpeedTabletopHUD;
    window.openV236HighSpeedTabletopHUD = function() { toggleV236HighSpeedTabletopHUD(true); };
    window.closeV236HighSpeedTabletopHUD = function() { toggleV236HighSpeedTabletopHUD(false); };

    window.toggleV236VideoVillageSignalHUD = toggleV236VideoVillageSignalHUD;
    window.openV236VideoVillageSignalHUD = function() { toggleV236VideoVillageSignalHUD(true); };
    window.closeV236VideoVillageSignalHUD = function() { toggleV236VideoVillageSignalHUD(false); };

    window.isV236HUDOpen = isV236HUDOpen;
    window.isV236HudOpen = isV236HUDOpen;
    window.closeAllV236HUDs = closeAllV236HUDs;
    window.renderV236HighSpeedTabletopSVG = renderV236HighSpeedTabletopSVG;
    window.renderV236VideoVillageSignalSVG = renderV236VideoVillageSignalSVG;

    window.downloadV236HighSpeedTabletopCSV = function() {
      const scenes = (window.v236HighSpeedTabletopData && window.v236HighSpeedTabletopData.scenes) || [];
      const header = ['Scene', 'CameraSystem', 'CaptureFPS', 'ShutterDeg', 'RAM_GB', 'BurstSec', 'MaxRAMSec', 'PreTriggerPct', 'EffTStop', 'BellowsLossEV', 'TotalLossEV', 'Ballast', 'FlickerPct', 'RequiredLux', 'TempRiseC', 'MaxSafeTempC', 'Status'];
      const rows = [header.map(sanitizeCsvV236).join(',')];
      scenes.forEach((s) => {
        const b = s.burst || {};
        const m = s.macro_optics || {};
        const f = s.flicker_thermal || {};
        rows.push([
          s.scene_index, s.camera_system, b.capture_fps, b.shutter_angle_deg, b.ram_buffer_gb,
          b.burst_duration_sec, b.max_ram_record_sec, b.pre_trigger_pct,
          m.effective_t_stop, m.bellows_light_loss_stops, s.total_light_loss_stops,
          f.ballast_type, f.flicker_modulation_pct, f.required_lux,
          f.subject_temp_rise_c, f.max_safe_temp_rise_c, s.clearance_status
        ].map(sanitizeCsvV236).join(','));
      });
      _v236DownloadBlob('high_speed_tabletop_macro.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v236Notify('Exported high_speed_tabletop_macro.csv', 'v236-hs-live-status');
    };

    window.downloadV236HighSpeedTabletopJSON = function() {
      _v236DownloadBlob('high_speed_tabletop_manifest.json', JSON.stringify(window.v236HighSpeedTabletopData || {}, null, 2), 'application/json;charset=utf-8');
      _v236Notify('Exported high_speed_tabletop_manifest.json', 'v236-hs-live-status');
    };

    window.downloadV236VideoVillageSignalCSV = function() {
      const scenes = (window.v236VideoVillageSignalData && window.v236VideoVillageSignalData.scenes) || [];
      const header = ['Scene', 'LinkID', 'Source', 'Destination', 'Protocol', 'CableType', 'LengthM', 'InsertionLossDB', 'FiberCutover', 'BitrateGbps', 'FabricUtilPct', 'LatencyMs', 'MaxDeltaE', 'PTPLocked', 'Status'];
      const rows = [header.map(sanitizeCsvV236).join(',')];
      scenes.forEach((s) => {
        const lks = Array.isArray(s.links) && s.links.length ? s.links : [{ link_id: 'NONE', source_device: 'None', destination_device: 'None', protocol: 'none', cable_type: 'none', cable_length_m: 0, insertion_loss_db: s.max_insertion_loss_db, fiber_cutover_required: false, bitrate_gbps: 0, link_latency_ms: s.max_glass_to_glass_ms }];
        lks.forEach((lk) => {
          rows.push([
            s.scene_index, lk.link_id, lk.source_device, lk.destination_device, lk.protocol,
            lk.cable_type, lk.cable_length_m, lk.insertion_loss_db, lk.fiber_cutover_required,
            lk.bitrate_gbps, s.fabric_utilization_pct, lk.link_latency_ms,
            s.max_monitor_delta_e, s.ptp_st2059_locked, s.clearance_status
          ].map(sanitizeCsvV236).join(','));
        });
      });
      _v236DownloadBlob('video_village_signal_routing.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v236Notify('Exported video_village_signal_routing.csv', 'v236-vv-live-status');
    };

    window.downloadV236VideoVillageSignalJSON = function() {
      _v236DownloadBlob('video_village_signal_manifest.json', JSON.stringify(window.v236VideoVillageSignalData || {}, null, 2), 'application/json;charset=utf-8');
      _v236Notify('Exported video_village_signal_manifest.json', 'v236-vv-live-status');
    };

    function initV236HUDs() {
      if (window._v236Initialized) return;
      window._v236Initialized = true;

      renderV236HighSpeedTabletopSVG(1);
      renderV236VideoVillageSignalSVG(1);

      const hsModal = document.getElementById('modal-high-speed-tabletop');
      if (hsModal) {
        hsModal.addEventListener('click', (e) => {
          if (e.target === hsModal) toggleV236HighSpeedTabletopHUD(false, true);
        });
      }
      const vvModal = document.getElementById('modal-video-village-signal');
      if (vvModal) {
        vvModal.addEventListener('click', (e) => {
          if (e.target === vvModal) toggleV236VideoVillageSignalHUD(false, true);
        });
      }

      const modalEntries = [
        {
          id: 'modal-high-speed-tabletop',
          open: () => toggleV236HighSpeedTabletopHUD(true),
          close: (restoreFocus) => toggleV236HighSpeedTabletopHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v236HighSpeedTabletopOpen),
          toggleFn: toggleV236HighSpeedTabletopHUD,
          closeFn: (restoreFocus) => toggleV236HighSpeedTabletopHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v236HighSpeedTabletopOpen)
        },
        {
          id: 'modal-video-village-signal',
          open: () => toggleV236VideoVillageSignalHUD(true),
          close: (restoreFocus) => toggleV236VideoVillageSignalHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v236VideoVillageSignalOpen),
          toggleFn: toggleV236VideoVillageSignalHUD,
          closeFn: (restoreFocus) => toggleV236VideoVillageSignalHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v236VideoVillageSignalOpen)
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
          id: 'highspeedtabletop',
          name: 'High-Speed Tabletop & Macro Cinematography HUD',
          label: 'High-Speed Tabletop & Macro Cinematography HUD',
          key: 'Shift+F3',
          shortcut: 'Shift+F3',
          hotkey: 'Shift+F3',
          category: 'Camera & Optics',
          dept: 'Camera',
          fn: 'openV236HighSpeedTabletopHUD',
          action: () => toggleV236HighSpeedTabletopHUD(true)
        });
        window.registerHudCommand({
          id: 'videovillagesignal',
          name: 'DIT Live-Grade Video Village & Signal Routing HUD',
          label: 'DIT Live-Grade Video Village & Signal Routing HUD',
          key: 'Shift+F9',
          shortcut: 'Shift+F9',
          hotkey: 'Shift+F9',
          category: 'Color & DIT',
          dept: 'Color',
          fn: 'openV236VideoVillageSignalHUD',
          action: () => toggleV236VideoVillageSignalHUD(true)
        });
      }

      if (typeof window.registerHudHotkey === 'function') {
        window.registerHudHotkey({
          key: 'F3',
          shiftKey: true,
          label: 'High-Speed Tabletop & Macro Cinematography HUD',
          fn: 'toggleV236HighSpeedTabletopHUD'
        });
        window.registerHudHotkey({
          key: 'F9',
          shiftKey: true,
          label: 'DIT Live-Grade Video Village & Signal Routing HUD',
          fn: 'toggleV236VideoVillageSignalHUD'
        });
      }

      // Playhead sync hook: keep active scene synchronized with animatic playhead
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? (evt.sceneIndex != null ? evt.sceneIndex : evt.scene) : evt);
        if (Number.isFinite(sIdx) && sIdx > 0) {
          window.v236ActiveScene = sIdx;
          if (window.v236HighSpeedTabletopOpen) {
            const sel = document.getElementById('v236-hs-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV236HighSpeedTabletopSVG(sIdx);
          }
          if (window.v236VideoVillageSignalOpen) {
            const sel = document.getElementById('v236-vv-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV236VideoVillageSignalSVG(sIdx);
          }
        }
      });

      // Escape key listener only (centralized Shift+F3 / Shift+F9 dispatch lives in html_compiler.py)
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isV236HUDOpen()) {
          closeAllV236HUDs('', true);
          e.stopPropagation();
          return;
        }
      });
    }

    window.initV236HUDs = initV236HUDs;
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initV236HUDs);
    } else {
      initV236HUDs();
    }
    """

    subs = {
        "__HIGH_SPEED_TABLETOP_JSON__": _escape_json_for_script(hs_state),
        "__VIDEO_VILLAGE_SIGNAL_JSON__": _escape_json_for_script(vid_state),
        "__APP_VERSION__": _escape_json_for_script(__version__),
    }
    return re.sub(
        r"__(?:HIGH_SPEED_TABLETOP_JSON|VIDEO_VILLAGE_SIGNAL_JSON|APP_VERSION)__",
        lambda m: subs[m.group(0)],
        js_template,
    )


def build_v236_hud_assets(bible: MasterProductionBible) -> Dict[str, str]:
    """Builds complete dictionary of CSS, HTML, JS, and launcher toolbar buttons for v236 HUDs."""
    hs_state = synthesize_v236_high_speed_tabletop_state(bible)
    vv_state = synthesize_v236_video_village_signal_state(bible)

    btn_hs = (
        '<button type="button" class="btn-animatic" id="btn-high-speed-tabletop-animatic" '
        'data-dept="camera" onclick="toggleV236HighSpeedTabletopHUD()" '
        'aria-expanded="false" aria-controls="modal-high-speed-tabletop" '
        'title="High-Speed Tabletop &amp; Macro Cinematography HUD (Shift+F3)">'
        "High-Speed [Shift+F3]</button>"
    )
    btn_vv = (
        '<button type="button" class="btn-animatic" id="btn-video-village-signal-animatic" '
        'data-dept="color" onclick="toggleV236VideoVillageSignalHUD()" '
        'aria-expanded="false" aria-controls="modal-video-village-signal" '
        'title="DIT Live-Grade Video Village &amp; Signal Routing HUD (Shift+F9)">'
        "Video Village [Shift+F9]</button>"
    )

    css_content = build_v236_hud_css()
    html_content = build_v236_hud_html(hs_state, vv_state)
    js_content = build_v236_hud_js(hs_state, vv_state)

    return {
        "css": css_content,
        "html": html_content,
        "modals_html": html_content,
        "js": js_content,
        "scripts_html": js_content,
        "launcher_high_speed_tabletop": btn_hs,
        "launcher_video_village_signal": btn_vv,
        "btn_high_speed_tabletop": btn_hs,
        "btn_video_village_signal": btn_vv,
        "toolbar_buttons": btn_hs + "\n" + btn_vv,
    }


compile_v236_hud_styles = build_v236_hud_css
compile_v236_hud_markup = build_v236_hud_html
compile_v236_hud_html = build_v236_hud_html
compile_v236_hud_script = build_v236_hud_js
compile_v236_hud_bundle = build_v236_hud_assets
build_v236_hud_bundle = build_v236_hud_assets

__all__ = [
    "synthesize_v236_high_speed_tabletop_state",
    "synthesize_v236_video_village_signal_state",
    "build_v236_hud_css",
    "build_v236_hud_html",
    "build_v236_hud_js",
    "build_v236_hud_assets",
    "build_v236_hud_bundle",
    "compile_v236_hud_styles",
    "compile_v236_hud_markup",
    "compile_v236_hud_html",
    "compile_v236_hud_script",
    "compile_v236_hud_bundle",
]
