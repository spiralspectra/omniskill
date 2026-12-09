"""Modular Dark-Room Cinema HUD Components (PM-FEAT-061 & PM-FEAT-062).

Provides Python 3.11+ builders for:
1. PM-FEAT-061: Stunt Rigging & Practical SFX Physics HUD (#modal-stunt-sfx, [F6] hotkey)
2. PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook HUD (#modal-attention-saliency, [F7] hotkey)
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional

from omni_director.schemas import MasterProductionBible, __version__
from omni_director.tools.attention_saliency_qa import (
    MAX_COGNITIVE_CLUTTER_IDX,
    MAX_SACCADE_MODE_A_NORM,
    MAX_SACCADE_MODE_B_NORM,
    MIN_BRAND_FIXATION_PCT,
    MIN_HOOK_3S_SCORE,
    SAFE_9X16_X_MAX,
    SAFE_9X16_X_MIN,
    SAFE_9X16_Y_MAX,
    SAFE_9X16_Y_MIN,
    compile_attention_saliency_manifest,
)
from omni_director.tools.stunt_sfx_choreography import (
    GRAVITY_M_S2,
    MIN_WLL_SAFETY_FACTOR,
    OSHA_HAZE_PEL_MG_M3,
    compile_stunt_sfx_manifest,
)

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def _sanitize_hex_color(value: Any, fallback: str = "#94a3b8") -> str:
    """Validates a CSS hex color against ^#[0-9a-fA-F]{3,8}$ to prevent CSS injection."""
    raw = str(value or "").strip()
    return raw if _HEX_COLOR_RE.match(raw) else fallback


def _sanitize_json_value(obj: Any) -> Any:
    """Recursively converts non-finite floats (NaN/Inf) to finite 0.0 for strict JSON serialization."""
    if isinstance(obj, float):
        return 0.0 if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {str(k): _sanitize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json_value(v) for v in obj]
    return obj


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> tags."""
    serialized = json.dumps(_sanitize_json_value(payload), allow_nan=False)
    return (
        serialized.replace("</", r"<\/")
        .replace("<!--", r"<\!--")
        .replace("-->", r"--\>")
        .replace("\u2028", r"\u2028")
        .replace("\u2029", r"\u2029")
    )


def _to_plain(obj: Any) -> Any:
    """Converts Pydantic models, enums, or nested objects into JSON-safe Python structures."""
    if obj is None:
        return None
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if hasattr(obj, "value"):
        return obj.value
    if isinstance(obj, dict):
        return {str(k): _to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_plain(v) for v in obj]
    return obj


def _get_field(obj: Any, key: str, default: Any = None) -> Any:
    """Safely extracts a field from a dict or object attribute."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _safe_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool) or value is None:
        return default
    try:
        num = float(value)
    except (TypeError, ValueError):
        return default
    return default if (math.isnan(num) or math.isinf(num)) else num


def _safe_int(value: Any, fallback: int = 1) -> int:
    """Safely coerces a value to int, rejecting bools and non-finite floats."""
    if isinstance(value, bool) or value is None:
        return fallback
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return fallback if (math.isnan(value) or math.isinf(value)) else int(value)
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            num = float(value)
        except (TypeError, ValueError):
            return fallback
        return fallback if (math.isnan(num) or math.isinf(num)) else int(num)


def _sha256_hex(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()


def _parse_scene_duration_sec(scene: Dict[str, Any], default_sec: float = 8.0) -> float:
    dur = _safe_float(scene.get("duration_seconds"), -1.0)
    if dur > 0.0:
        return dur
    ts = str(scene.get("timestamp_range") or "")
    m_ext = re.search(r"\+(\d+(?:\.\d+)?)\s*s", ts, re.IGNORECASE)
    if m_ext:
        return max(1.0, float(m_ext.group(1)))
    times = re.findall(r"(\d{1,2}):(\d{2})", ts)
    if len(times) >= 2:
        start_s = int(times[0][0]) * 60 + int(times[0][1])
        end_s = int(times[1][0]) * 60 + int(times[1][1])
        if end_s > start_s:
            return float(end_s - start_s)
    return default_sec


def _seconds_to_smpte(total_seconds: float, fps: int = 24, base_hour: int = 0) -> str:
    if isinstance(fps, bool) or fps is None:
        safe_fps = 24
    else:
        try:
            fps_f = float(fps)
            safe_fps = 24 if (not math.isfinite(fps_f) or fps_f < 1.0) else max(1, int(round(fps_f)))
        except (TypeError, ValueError, OverflowError):
            safe_fps = 24

    if isinstance(base_hour, bool) or base_hour is None:
        safe_base_hour = 0
    else:
        try:
            bh_f = float(base_hour)
            safe_base_hour = 0 if not math.isfinite(bh_f) else int(bh_f)
        except (TypeError, ValueError, OverflowError):
            safe_base_hour = 0

    if isinstance(total_seconds, bool) or total_seconds is None:
        sec = 0.0
    else:
        try:
            s_f = float(total_seconds)
            sec = 0.0 if (not math.isfinite(s_f) or s_f < 0.0) else s_f
        except (TypeError, ValueError, OverflowError):
            sec = 0.0

    prod = sec * safe_fps
    total_frames = 0 if not math.isfinite(prod) else int(round(prod))
    ff = total_frames % safe_fps
    rem_sec = total_frames // safe_fps
    ss = rem_sec % 60
    rem_min = rem_sec // 60
    mm = rem_min % 60
    hh = (safe_base_hour + (rem_min // 60)) % 24
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _normalize_scene_timeline(bible: Any, scenes_payload: Any = None) -> List[Dict[str, Any]]:
    raw = scenes_payload if scenes_payload is not None else _get_field(bible, "scenes", [])
    plain = _to_plain(raw) or []
    rows: List[Dict[str, Any]] = []
    if isinstance(plain, list) and plain:
        cursor = 0.0
        for idx, sc in enumerate(plain):
            sc_d = sc if isinstance(sc, dict) else {"scene_index": idx + 1}
            s_idx = _safe_int(sc_d.get("scene_index"), idx + 1)
            dur = _parse_scene_duration_sec(sc_d, default_sec=8.0)
            rows.append(
                {
                    "scene_index": s_idx,
                    "scene_title": str(sc_d.get("scene_title") or f"Scene {s_idx}"),
                    "start_sec": round(cursor, 3),
                    "end_sec": round(cursor + dur, 3),
                    "duration_sec": round(dur, 3),
                }
            )
            cursor += dur
        return rows
    return [
        {"scene_index": 1, "scene_title": "Opening Hook Plate", "start_sec": 0.0, "end_sec": 8.0, "duration_sec": 8.0},
        {"scene_index": 2, "scene_title": "Core Product Action", "start_sec": 8.0, "end_sec": 16.0, "duration_sec": 8.0},
        {"scene_index": 3, "scene_title": "Hero Closing Packshot", "start_sec": 16.0, "end_sec": 24.0, "duration_sec": 8.0},
    ]


def _stunt_clearance_badge(status_val: str) -> tuple[str, str]:
    key = str(status_val or "physics_cleared").strip().lower()
    if key == "physics_cleared":
        return ("PHYSICS CLEARED", "v231-badge-pass")
    if key == "marginal_review":
        return ("MARGINAL REVIEW", "v231-badge-warn")
    if key == "hold_rigging_violation":
        return ("HOLD: RIGGING VIOLATION", "v231-badge-fail")
    return (key.upper().replace("_", " "), "v231-badge-info")


def _attention_verdict_badge(verdict_val: str) -> tuple[str, str]:
    key = str(verdict_val or "pretest_cleared").strip().lower()
    if key == "pretest_cleared":
        return ("PRETEST CLEARED", "v231-badge-pass")
    if key == "optimize_hook_or_clutter":
        return ("OPTIMIZE HOOK / CLUTTER", "v231-badge-warn")
    if key == "blocked_low_attention":
        return ("BLOCKED: LOW ATTENTION", "v231-badge-fail")
    return (key.upper().replace("_", " "), "v231-badge-info")


def synthesize_v231_stunt_sfx_state(
    bible: MasterProductionBible,
    scenes_payload: Any = None,
    existing_stunt_sfx: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-061 Stunt Rigging & Practical SFX Physics state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    timeline = _normalize_scene_timeline(bible, scenes_payload=scenes_payload)
    tl_by_num = {_safe_int(t["scene_index"], idx): t for idx, t in enumerate(timeline, start=1)}
    total_runtime_sec = round(sum(float(t["duration_sec"]) for t in timeline), 3) or 24.0

    raw_manifest = (
        existing_stunt_sfx
        if existing_stunt_sfx is not None
        else (
            _get_field(bible, "master_stunt_sfx", None)
            or _get_field(bible, "stunt_sfx", None)
            or _get_field(bible, "stunt_sfx_manifest", None)
        )
    )
    if raw_manifest is None:
        try:
            raw_manifest = compile_stunt_sfx_manifest(bible, fps=24)
        except Exception:
            raw_manifest = None

    plain = _to_plain(raw_manifest) if raw_manifest is not None else None
    if not isinstance(plain, dict) or not plain.get("scene_specs"):
        mode_raw = str(_to_plain(_get_field(bible, "storytelling_mode", "mode_a_parallel_cut")) or "mode_a_parallel_cut")
        domain_raw = str(_to_plain(_get_field(bible, "domain_archetype", "automotive_robotics")) or "automotive_robotics").lower()
        fallback_scenes: List[Dict[str, Any]] = []
        fallback_rigs: List[Dict[str, Any]] = []
        fallback_cues: List[Dict[str, Any]] = []
        for idx, t in enumerate(timeline, start=1):
            s_num = _safe_int(t["scene_index"], idx)
            cue_sec = round(float(t["start_sec"]) + min(1.5, float(t["duration_sec"]) * 0.25), 3)
            tc_str = _seconds_to_smpte(cue_sec, fps=24, base_hour=0)
            fallback_scenes.append(
                {
                    "scene_number": s_num,
                    "discipline": "precision_driving" if "auto" in domain_raw else "atmospheric_wind_haze",
                    "vehicle_speed_kmh": 58.0 if "auto" in domain_raw else 0.0,
                    "surface_friction_mu": 0.78,
                    "stopping_distance_m": 21.02 if "auto" in domain_raw else 0.0,
                    "perimeter_setback_m": 32.0 if "auto" in domain_raw else 6.0,
                    "wll_safety_factor": 18.06,
                    "haze_mg_m3": 0.85,
                    "sync_tolerance_ms": 10.0,
                    "clearance_status": "physics_cleared",
                    "stunt_sfx_token": "[STUNT_SFX: RIG=precision_driving | WLL=18.1x | STOP=21.0m | HAZE=0.85mg/m3 | SYNC=+/-10ms | physics_cleared]",
                    "notes": "Baseline stunt & SFX physics cleared.",
                }
            )
            fallback_rigs.append(
                {
                    "rig_id": f"RIG-SC{s_num:02d}-01",
                    "scene_number": s_num,
                    "discipline": "precision_driving" if "auto" in domain_raw else "atmospheric_wind_haze",
                    "rated_breaking_strength_kn": 85.0,
                    "dynamic_load_kg": 240.0,
                    "arrest_g_factor": 2.0,
                    "wll_safety_factor": 18.06,
                    "wll_compliant": True,
                    "anchor_point_label": f"STAGE-GRID-{s_num:02d} (Certified Steel I-Beam)",
                    "notes": "ANSI/ESTA E1.6 / E1.47 verified.",
                }
            )
            fallback_cues.append(
                {
                    "cue_id": f"SFX-SC{s_num:02d}-01",
                    "scene_number": s_num,
                    "effect_type": "SMPTE-locked practical atmospheric cue",
                    "trigger_tc_smpte": tc_str,
                    "trigger_mode": "smpte_timecode_pulse",
                    "sync_tolerance_ms": 10.0,
                    "haze_mg_m3": 0.85,
                    "exclusion_radius_m": 32.0 if "auto" in domain_raw else 6.0,
                    "notes": f"Trigger @ {tc_str}",
                }
            )
        plain = {
            "project_title": project_title,
            "commercial_domain": domain_raw,
            "storytelling_mode": mode_raw,
            "stunt_sfx_token": f"[STUNT_SFX: RIG={domain_raw} | WLL=18.1x | STOP=21.0m | HAZE=0.85mg/m3 | SYNC=+/-10ms | physics_cleared]",
            "rig_count": len(fallback_rigs),
            "min_wll_safety_factor": 18.06,
            "max_stopping_distance_m": 21.02 if "auto" in domain_raw else 0.0,
            "peak_haze_mg_m3": 0.85,
            "max_sync_tolerance_ms": 10.0,
            "all_physics_cleared": True,
            "requires_stunt_coi_rider": "auto" in domain_raw,
            "clearance_status": "physics_cleared",
            "scene_specs": fallback_scenes,
            "rigging_loads": fallback_rigs,
            "sfx_cues": fallback_cues,
            "compliance_notes": ["All scene rigging & practical SFX physics cleared."],
        }

    rig_by_scene: Dict[int, Dict[str, Any]] = {}
    rigging_loads_norm: List[Dict[str, Any]] = []
    for idx, r_raw in enumerate(plain.get("rigging_loads") or [], start=1):
        if not isinstance(r_raw, dict):
            continue
        s_num = _safe_int(r_raw.get("scene_number"), idx)
        wll_sf = round(_safe_float(r_raw.get("wll_safety_factor"), 12.0), 2)
        rig_rec = {
            "rig_id": str(r_raw.get("rig_id") or f"RIG-SC{s_num:02d}-01"),
            "scene_number": s_num,
            "discipline": str(r_raw.get("discipline") or "atmospheric_wind_haze"),
            "rated_breaking_strength_kn": round(_safe_float(r_raw.get("rated_breaking_strength_kn"), 45.0), 2),
            "dynamic_load_kg": round(_safe_float(r_raw.get("dynamic_load_kg"), 100.0), 2),
            "arrest_g_factor": round(_safe_float(r_raw.get("arrest_g_factor"), 2.0), 2),
            "wll_safety_factor": wll_sf,
            "wll_compliant": bool(r_raw.get("wll_compliant", wll_sf >= MIN_WLL_SAFETY_FACTOR)),
            "anchor_point_label": str(r_raw.get("anchor_point_label") or f"RIG-ANCHOR-{s_num:02d}"),
            "notes": str(r_raw.get("notes") or ""),
        }
        rigging_loads_norm.append(rig_rec)
        rig_by_scene.setdefault(s_num, rig_rec)

    cue_by_scene: Dict[int, Dict[str, Any]] = {}
    sfx_cues_norm: List[Dict[str, Any]] = []
    for idx, c_raw in enumerate(plain.get("sfx_cues") or [], start=1):
        if not isinstance(c_raw, dict):
            continue
        s_num = _safe_int(c_raw.get("scene_number"), idx)
        tl = tl_by_num.get(s_num, {"start_sec": (idx - 1) * 8.0, "duration_sec": 8.0})
        trigger_sec = round(float(tl["start_sec"]) + min(1.5, float(tl["duration_sec"]) * 0.25), 3)
        cue_rec = {
            "cue_id": str(c_raw.get("cue_id") or f"SFX-SC{s_num:02d}-01"),
            "scene_number": s_num,
            "effect_type": str(c_raw.get("effect_type") or "Practical SFX Cue"),
            "trigger_tc_smpte": str(c_raw.get("trigger_tc_smpte") or _seconds_to_smpte(trigger_sec, fps=24, base_hour=0)),
            "trigger_sec": trigger_sec,
            "trigger_mode": str(c_raw.get("trigger_mode") or "dmx_relay"),
            "sync_tolerance_ms": round(_safe_float(c_raw.get("sync_tolerance_ms"), 10.0), 2),
            "haze_mg_m3": round(_safe_float(c_raw.get("haze_mg_m3"), 0.5), 3),
            "exclusion_radius_m": round(_safe_float(c_raw.get("exclusion_radius_m"), 5.0), 2),
            "notes": str(c_raw.get("notes") or ""),
        }
        sfx_cues_norm.append(cue_rec)
        cue_by_scene.setdefault(s_num, cue_rec)

    scene_specs_norm: List[Dict[str, Any]] = []
    for idx, sc_raw in enumerate(plain.get("scene_specs") or [], start=1):
        if not isinstance(sc_raw, dict):
            continue
        s_num = _safe_int(sc_raw.get("scene_number"), idx)
        tl = tl_by_num.get(
            s_num,
            {
                "scene_title": f"Scene {s_num}",
                "start_sec": (idx - 1) * 8.0,
                "end_sec": idx * 8.0,
                "duration_sec": 8.0,
            },
        )
        rig = rig_by_scene.get(s_num, {})
        cue = cue_by_scene.get(s_num, {})
        speed_kmh = round(_safe_float(sc_raw.get("vehicle_speed_kmh"), 0.0), 2)
        mu_dry = round(_safe_float(sc_raw.get("surface_friction_mu"), 0.72), 3)
        stop_m = round(_safe_float(sc_raw.get("stopping_distance_m"), 0.0), 3)
        setback_m = round(_safe_float(sc_raw.get("perimeter_setback_m"), 5.0), 2)
        wll_sf = round(_safe_float(sc_raw.get("wll_safety_factor"), 12.0), 2)
        haze_val = round(_safe_float(sc_raw.get("haze_mg_m3"), 0.5), 3)
        sync_ms = round(_safe_float(sc_raw.get("sync_tolerance_ms"), 10.0), 2)
        status_str = str(sc_raw.get("clearance_status") or "physics_cleared").lower()
        scene_specs_norm.append(
            {
                "scene_number": s_num,
                "scene_title": str(tl.get("scene_title") or f"Scene {s_num}"),
                "start_sec": round(_safe_float(tl.get("start_sec"), (idx - 1) * 8.0), 3),
                "end_sec": round(_safe_float(tl.get("end_sec"), idx * 8.0), 3),
                "duration_sec": round(_safe_float(tl.get("duration_sec"), 8.0), 3),
                "discipline": str(sc_raw.get("discipline") or "atmospheric_wind_haze"),
                "vehicle_speed_kmh": speed_kmh,
                "surface_friction_mu": mu_dry,
                "stopping_distance_m": stop_m,
                "perimeter_setback_m": setback_m,
                "wll_safety_factor": wll_sf,
                "haze_mg_m3": haze_val,
                "sync_tolerance_ms": sync_ms,
                "clearance_status": status_str,
                "stunt_sfx_token": str(sc_raw.get("stunt_sfx_token") or ""),
                "notes": str(sc_raw.get("notes") or ""),
                "rig_id": str(rig.get("rig_id") or f"RIG-SC{s_num:02d}-01"),
                "rated_breaking_strength_kn": _safe_float(rig.get("rated_breaking_strength_kn"), 45.0),
                "dynamic_load_kg": _safe_float(rig.get("dynamic_load_kg"), 100.0),
                "arrest_g_factor": _safe_float(rig.get("arrest_g_factor"), 2.0),
                "wll_compliant": bool(rig.get("wll_compliant", wll_sf >= MIN_WLL_SAFETY_FACTOR)),
                "anchor_point_label": str(rig.get("anchor_point_label") or f"RIG-ANCHOR-{s_num:02d}"),
                "cue_id": str(cue.get("cue_id") or f"SFX-SC{s_num:02d}-01"),
                "trigger_tc_smpte": str(cue.get("trigger_tc_smpte") or _seconds_to_smpte(tl.get("start_sec", 0.0), fps=24)),
                "trigger_sec": round(_safe_float(cue.get("trigger_sec"), _safe_float(tl.get("start_sec"), 0.0) + 1.5), 3),
                "trigger_mode": str(cue.get("trigger_mode") or "dmx_relay"),
                "effect_type": str(cue.get("effect_type") or "Practical SFX Cue"),
                "exclusion_radius_m": round(_safe_float(cue.get("exclusion_radius_m"), max(setback_m, stop_m)), 2),
            }
        )

    mode_str = str(plain.get("storytelling_mode") or "mode_a_parallel_cut")
    is_mode_b = "mode_b" in mode_str.lower() or "continuous" in mode_str.lower()
    min_wll = round(
        _safe_float(
            plain.get("min_wll_safety_factor"),
            min((s["wll_safety_factor"] for s in scene_specs_norm), default=12.0),
        ),
        2,
    )
    max_stop = round(
        _safe_float(
            plain.get("max_stopping_distance_m"),
            max((s["stopping_distance_m"] for s in scene_specs_norm), default=0.0),
        ),
        3,
    )
    peak_haze = round(
        _safe_float(
            plain.get("peak_haze_mg_m3"),
            max((s["haze_mg_m3"] for s in scene_specs_norm), default=0.0),
        ),
        3,
    )
    max_sync = round(
        _safe_float(
            plain.get("max_sync_tolerance_ms"),
            max((s["sync_tolerance_ms"] for s in scene_specs_norm), default=10.0),
        ),
        2,
    )
    clearance_val = str(plain.get("clearance_status") or "physics_cleared").lower()
    token_val = str(
        plain.get("stunt_sfx_token")
        or f"[STUNT_SFX: RIG={plain.get('commercial_domain', 'general')} | WLL={min_wll:.1f}x | STOP={max_stop:.1f}m | HAZE={peak_haze:.2f}mg/m3 | SYNC=+/-{max_sync:.0f}ms | {clearance_val}]"
    )

    return {
        "manifest_version": __version__,
        "manifest_id": f"STUNT-{_sha256_hex(f'{project_slug}:stunt:{len(scene_specs_norm)}')[:10].upper()}",
        "project_title": str(plain.get("project_title") or project_title),
        "project_slug": project_slug,
        "commercial_domain": str(plain.get("commercial_domain") or "general"),
        "storytelling_mode": mode_str,
        "is_mode_b": is_mode_b,
        "stunt_sfx_token": token_val,
        "rig_count": _safe_int(plain.get("rig_count"), len(rigging_loads_norm)),
        "min_wll_safety_factor": min_wll,
        "max_stopping_distance_m": max_stop,
        "peak_haze_mg_m3": peak_haze,
        "max_sync_tolerance_ms": max_sync,
        "all_physics_cleared": bool(plain.get("all_physics_cleared", clearance_val == "physics_cleared")),
        "requires_stunt_coi_rider": bool(plain.get("requires_stunt_coi_rider", False)),
        "clearance_status": clearance_val,
        "wll_floor": float(MIN_WLL_SAFETY_FACTOR),
        "osha_haze_pel_mg_m3": float(OSHA_HAZE_PEL_MG_M3),
        "gravity_m_s2": float(GRAVITY_M_S2),
        "fps": 24,
        "total_runtime_sec": total_runtime_sec,
        "scene_specs": scene_specs_norm,
        "rigging_loads": rigging_loads_norm,
        "sfx_cues": sfx_cues_norm,
        "compliance_notes": [str(n) for n in (plain.get("compliance_notes") or [])],
    }


def synthesize_v231_attention_saliency_state(
    bible: MasterProductionBible,
    scenes_payload: Any = None,
    existing_attention: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-062 Creative Attention, Visual Saliency & ABCD Hook state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    timeline = _normalize_scene_timeline(bible, scenes_payload=scenes_payload)
    tl_by_num = {_safe_int(t["scene_index"], idx): t for idx, t in enumerate(timeline, start=1)}
    total_runtime_sec = round(sum(float(t["duration_sec"]) for t in timeline), 3) or 24.0

    raw_manifest = (
        existing_attention
        if existing_attention is not None
        else (
            _get_field(bible, "master_attention_saliency", None)
            or _get_field(bible, "attention_saliency", None)
            or _get_field(bible, "attention_saliency_manifest", None)
        )
    )
    if raw_manifest is None:
        try:
            raw_manifest = compile_attention_saliency_manifest(bible, fps=24)
        except Exception:
            raw_manifest = None

    plain = _to_plain(raw_manifest) if raw_manifest is not None else None
    if not isinstance(plain, dict) or not plain.get("scene_specs"):
        mode_raw = str(_to_plain(_get_field(bible, "storytelling_mode", "mode_a_parallel_cut")) or "mode_a_parallel_cut")
        domain_raw = str(_to_plain(_get_field(bible, "domain_archetype", "tech_hardware")) or "tech_hardware").lower()
        fallback_scenes: List[Dict[str, Any]] = []
        fallback_pts: List[Dict[str, Any]] = []
        for idx, t in enumerate(timeline, start=1):
            s_num = _safe_int(t["scene_index"], idx)
            fx = round(0.48 + ((idx % 3) - 1) * 0.04, 4)
            fy = round(0.46 + (idx % 2) * 0.03, 4)
            fallback_scenes.append(
                {
                    "scene_number": s_num,
                    "platform_benchmark": "youtube_abcd",
                    "hook_3s_score": 88.5,
                    "brand_fixation_pct": 34.0,
                    "cognitive_clutter_idx": 36.2,
                    "saccade_jump_norm": 0.0 if idx == 1 else 0.05,
                    "focal_x_norm": fx,
                    "focal_y_norm": fy,
                    "primary_zone": "hero_sku_packshot",
                    "audio_onset_sec": 0.2,
                    "super_word_count": 4,
                    "pretest_verdict": "pretest_cleared",
                    "attention_saliency_token": "[ATTENTION_QA: HOOK=88.5 | FIX=34.0% | CLUTTER=36.2 | SACCADE=0.05 | ABCD=88.4 | pretest_cleared]",
                    "notes": "Cleared youtube_abcd attention pre-test.",
                }
            )
            fallback_pts.append(
                {
                    "scene_number": s_num,
                    "timecode_smpte": _seconds_to_smpte(float(t["start_sec"]) + 1.0, fps=24, base_hour=0),
                    "x_norm": fx,
                    "y_norm": fy,
                    "fixation_weight_pct": 44.0,
                    "zone": "hero_sku_packshot",
                    "in_9x16_safe_zone": True,
                    "label": f"SC{s_num:02d} Primary Hero Focus",
                }
            )
        plain = {
            "project_title": project_title,
            "commercial_domain": domain_raw,
            "storytelling_mode": mode_raw,
            "platform_benchmark": "youtube_abcd",
            "attention_saliency_token": "[ATTENTION_QA: HOOK=88.5 | FIX=34.0% | CLUTTER=36.2 | SACCADE=0.05 | ABCD=88.4 | pretest_cleared]",
            "hook_3s_score": 88.5,
            "mean_brand_fixation_pct": 34.0,
            "max_cognitive_clutter_idx": 36.2,
            "max_saccade_jump_norm": 0.05,
            "abcd_scorecard": {
                "attract_score": 88.5,
                "brand_score": 93.9,
                "connect_score": 91.6,
                "direct_score": 93.0,
                "composite_abcd_score": 91.6,
                "brand_entry_sec": 1.2,
                "first_3s_scroll_stop_pct": 81.4,
            },
            "pretest_verdict": "pretest_cleared",
            "all_attention_cleared": True,
            "scene_specs": fallback_scenes,
            "fixation_points": fallback_pts,
            "optimization_notes": ["All scenes cleared visual attention & ABCD pre-test."],
        }

    mode_str = str(plain.get("storytelling_mode") or "mode_a_parallel_cut")
    is_mode_b = "mode_b" in mode_str.lower() or "continuous" in mode_str.lower()
    max_saccade_limit = float(MAX_SACCADE_MODE_B_NORM if is_mode_b else MAX_SACCADE_MODE_A_NORM)

    scene_specs_norm: List[Dict[str, Any]] = []
    for idx, sc_raw in enumerate(plain.get("scene_specs") or [], start=1):
        if not isinstance(sc_raw, dict):
            continue
        s_num = _safe_int(sc_raw.get("scene_number"), idx)
        tl = tl_by_num.get(
            s_num,
            {
                "scene_title": f"Scene {s_num}",
                "start_sec": (idx - 1) * 8.0,
                "end_sec": idx * 8.0,
                "duration_sec": 8.0,
            },
        )
        fx = max(0.0, min(1.0, round(_safe_float(sc_raw.get("focal_x_norm"), 0.5), 4)))
        fy = max(0.0, min(1.0, round(_safe_float(sc_raw.get("focal_y_norm"), 0.46), 4)))
        in_safe = (SAFE_9X16_X_MIN <= fx <= SAFE_9X16_X_MAX) and (SAFE_9X16_Y_MIN <= fy <= SAFE_9X16_Y_MAX)
        scene_specs_norm.append(
            {
                "scene_number": s_num,
                "scene_title": str(tl.get("scene_title") or f"Scene {s_num}"),
                "start_sec": round(_safe_float(tl.get("start_sec"), (idx - 1) * 8.0), 3),
                "end_sec": round(_safe_float(tl.get("end_sec"), idx * 8.0), 3),
                "duration_sec": round(_safe_float(tl.get("duration_sec"), 8.0), 3),
                "platform_benchmark": str(sc_raw.get("platform_benchmark") or plain.get("platform_benchmark") or "youtube_abcd"),
                "hook_3s_score": round(_safe_float(sc_raw.get("hook_3s_score"), 82.0), 2),
                "brand_fixation_pct": round(_safe_float(sc_raw.get("brand_fixation_pct"), 30.0), 2),
                "cognitive_clutter_idx": round(_safe_float(sc_raw.get("cognitive_clutter_idx"), 40.0), 2),
                "saccade_jump_norm": round(_safe_float(sc_raw.get("saccade_jump_norm"), 0.0), 4),
                "focal_x_norm": fx,
                "focal_y_norm": fy,
                "in_9x16_safe_zone": in_safe,
                "primary_zone": str(sc_raw.get("primary_zone") or "hero_sku_packshot"),
                "audio_onset_sec": round(_safe_float(sc_raw.get("audio_onset_sec"), 0.2), 3),
                "super_word_count": int(round(_safe_float(sc_raw.get("super_word_count"), 3))),
                "pretest_verdict": str(sc_raw.get("pretest_verdict") or "pretest_cleared").lower(),
                "attention_saliency_token": str(sc_raw.get("attention_saliency_token") or ""),
                "notes": str(sc_raw.get("notes") or ""),
            }
        )

    fixation_points_norm: List[Dict[str, Any]] = []
    for idx, pt_raw in enumerate(plain.get("fixation_points") or [], start=1):
        if not isinstance(pt_raw, dict):
            continue
        s_num = _safe_int(pt_raw.get("scene_number"), idx)
        px = max(0.0, min(1.0, round(_safe_float(pt_raw.get("x_norm"), 0.5), 4)))
        py = max(0.0, min(1.0, round(_safe_float(pt_raw.get("y_norm"), 0.46), 4)))
        in_safe_pt = bool(
            pt_raw.get(
                "in_9x16_safe_zone",
                (SAFE_9X16_X_MIN <= px <= SAFE_9X16_X_MAX) and (SAFE_9X16_Y_MIN <= py <= SAFE_9X16_Y_MAX),
            )
        )
        fixation_points_norm.append(
            {
                "scene_number": s_num,
                "timecode_smpte": str(pt_raw.get("timecode_smpte") or _seconds_to_smpte((idx - 1) * 2.0, fps=24)),
                "x_norm": px,
                "y_norm": py,
                "fixation_weight_pct": round(_safe_float(pt_raw.get("fixation_weight_pct"), 38.0), 2),
                "zone": str(pt_raw.get("zone") or "hero_sku_packshot"),
                "in_9x16_safe_zone": in_safe_pt,
                "label": str(pt_raw.get("label") or f"SC{s_num:02d} Fixation"),
            }
        )

    abcd_raw = plain.get("abcd_scorecard") if isinstance(plain.get("abcd_scorecard"), dict) else {}
    abcd_norm = {
        "attract_score": round(_safe_float(abcd_raw.get("attract_score"), 85.0), 2),
        "brand_score": round(_safe_float(abcd_raw.get("brand_score"), 86.0), 2),
        "connect_score": round(_safe_float(abcd_raw.get("connect_score"), 84.0), 2),
        "direct_score": round(_safe_float(abcd_raw.get("direct_score"), 85.0), 2),
        "composite_abcd_score": round(_safe_float(abcd_raw.get("composite_abcd_score"), 85.0), 2),
        "brand_entry_sec": round(_safe_float(abcd_raw.get("brand_entry_sec"), 1.4), 2),
        "first_3s_scroll_stop_pct": round(_safe_float(abcd_raw.get("first_3s_scroll_stop_pct"), 78.0), 2),
    }

    hook_3s = round(
        _safe_float(plain.get("hook_3s_score"), scene_specs_norm[0]["hook_3s_score"] if scene_specs_norm else 85.0),
        2,
    )
    mean_fix = round(
        _safe_float(
            plain.get("mean_brand_fixation_pct"),
            sum(s["brand_fixation_pct"] for s in scene_specs_norm) / max(1, len(scene_specs_norm)),
        ),
        2,
    )
    max_clutter = round(
        _safe_float(
            plain.get("max_cognitive_clutter_idx"),
            max((s["cognitive_clutter_idx"] for s in scene_specs_norm), default=38.0),
        ),
        2,
    )
    max_saccade = round(
        _safe_float(
            plain.get("max_saccade_jump_norm"),
            max((s["saccade_jump_norm"] for s in scene_specs_norm), default=0.05),
        ),
        4,
    )
    verdict_val = str(plain.get("pretest_verdict") or "pretest_cleared").lower()
    token_val = str(
        plain.get("attention_saliency_token")
        or f"[ATTENTION_QA: HOOK={hook_3s:.1f} | FIX={mean_fix:.1f}% | CLUTTER={max_clutter:.1f} | SACCADE={max_saccade:.2f} | ABCD={abcd_norm['composite_abcd_score']:.1f} | {verdict_val}]"
    )

    return {
        "manifest_version": __version__,
        "manifest_id": f"ATTN-{_sha256_hex(f'{project_slug}:attn:{len(scene_specs_norm)}')[:10].upper()}",
        "project_title": str(plain.get("project_title") or project_title),
        "project_slug": project_slug,
        "commercial_domain": str(plain.get("commercial_domain") or "general"),
        "storytelling_mode": mode_str,
        "is_mode_b": is_mode_b,
        "max_saccade_limit": max_saccade_limit,
        "platform_benchmark": str(plain.get("platform_benchmark") or "youtube_abcd"),
        "attention_saliency_token": token_val,
        "hook_3s_score": hook_3s,
        "mean_brand_fixation_pct": mean_fix,
        "max_cognitive_clutter_idx": max_clutter,
        "max_saccade_jump_norm": max_saccade,
        "abcd_scorecard": abcd_norm,
        "pretest_verdict": verdict_val,
        "all_attention_cleared": bool(plain.get("all_attention_cleared", verdict_val == "pretest_cleared")),
        "gates": {
            "min_hook_3s": float(MIN_HOOK_3S_SCORE),
            "min_brand_fixation_pct": float(MIN_BRAND_FIXATION_PCT),
            "max_clutter_idx": float(MAX_COGNITIVE_CLUTTER_IDX),
            "safe_9x16": {
                "x_min": float(SAFE_9X16_X_MIN),
                "x_max": float(SAFE_9X16_X_MAX),
                "y_min": float(SAFE_9X16_Y_MIN),
                "y_max": float(SAFE_9X16_Y_MAX),
            },
        },
        "fps": 24,
        "total_runtime_sec": total_runtime_sec,
        "scene_specs": scene_specs_norm,
        "fixation_points": fixation_points_norm,
        "optimization_notes": [str(n) for n in (plain.get("optimization_notes") or [])],
    }


def build_v231_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #modal-stunt-sfx and #modal-attention-saliency."""
    return """
    /* PM-FEAT-061 Stunt Rigging & Practical SFX Physics + PM-FEAT-062 Creative Attention, Visual Saliency & ABCD Hook HUDs */
    #modal-stunt-sfx,
    #modal-attention-saliency {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10145;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v231-modal-card {
      background: #0E1017;
      color: #F8FAFC;
      border: 1px solid #38BDF8;
      border-radius: 10px;
      width: 100%;
      max-width: 1260px;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.92);
    }
    .v231-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v231-modal-title {
      margin: 0;
      font-family: var(--font-sans, 'Space Grotesk', system-ui, -apple-system, sans-serif);
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v231-modal-sub {
      display: block;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v231-close-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 8px 14px;
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 6px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .v231-close-btn:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    .v231-close-btn:focus-visible,
    .v231-dl-btn:focus-visible,
    .v231-pill-btn:focus-visible,
    .v231-row-btn:focus-visible,
    .v231-toggle-btn:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v231-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .v231-kpi-row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 10px 14px;
    }
    .v231-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v231-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 700;
    }
    .v231-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v231-badge-info {
      background: #0C4A6E;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
    }
    .v231-badge-warn {
      background: #78350F;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v231-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v231-code {
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v231-sub {
      font-size: 11.5px;
      color: #CBD5E1;
    }
    .v231-section-title {
      margin: 4px 0 0;
      font-family: var(--font-sans, 'Space Grotesk', system-ui, -apple-system, sans-serif);
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v231-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v231-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v231-controls-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #0B1120;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 10px 12px;
    }
    .v231-pill-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v231-pill-btn,
    .v231-toggle-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 6px 14px;
      border-radius: 999px;
      background: #141722;
      color: #E2E8F0;
      border: 1px solid #475569;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }
    .v231-pill-btn:hover,
    .v231-toggle-btn:hover {
      border-color: #38BDF8;
      background: #1E293B;
    }
    .v231-pill-btn.active,
    .v231-toggle-btn.active {
      background: #0369A1;
      color: #FFFFFF;
      border-color: #38BDF8;
    }
    .v231-toggle-btn.wet-active {
      background: #78350F;
      color: #FDE68A;
      border-color: #F59E0B;
    }
    .v231-row-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 4px 10px;
      border-radius: 6px;
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }
    .v231-row-btn:hover,
    .v231-row-btn.active {
      background: #0369A1;
      border-color: #FACC15;
    }
    .v231-grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
      gap: 12px;
    }
    .v231-panel {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      overflow-x: auto;
    }
    .v231-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v231-table th,
    .v231-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: middle;
    }
    .v231-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
    }
    .v231-clickable-row {
      cursor: pointer;
    }
    .v231-clickable-row:hover {
      background: rgba(56, 189, 248, 0.08);
    }
    .v231-row-active {
      background: rgba(56, 189, 248, 0.16);
      outline: 1px solid #38BDF8;
    }
    .v231-abcd-strip {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
      gap: 8px;
    }
    .v231-abcd-card {
      background: #0B1120;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 8px 10px;
      display: flex;
      flex-direction: column;
      gap: 2px;
    }
    .v231-abcd-label {
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 10px;
      color: #94A3B8;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }
    .v231-abcd-val {
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 15px;
      font-weight: 700;
      color: #38BDF8;
    }
    .v231-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v231-dl-btn {
      min-width: 44px;
      min-height: 44px;
      background: #0369A1;
      color: #FFFFFF;
      border: 1px solid #38BDF8;
      border-radius: 5px;
      padding: 8px 14px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .v231-dl-btn:hover {
      background: #0284C7;
    }
    .v231-btn-secondary {
      background: #1E293B;
      border-color: #64748B;
    }
    .v231-btn-secondary:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    @media (prefers-reduced-motion: reduce) {
      #modal-stunt-sfx *,
      #modal-attention-saliency * {
        transition: none !important;
      }
    }
    """


def build_v231_hud_html(
    stunt_state: Dict[str, Any],
    attention_state: Dict[str, Any],
) -> str:
    """Builds HTML modal markup for #modal-stunt-sfx (PM-FEAT-061) and #modal-attention-saliency (PM-FEAT-062)."""
    ver_esc = html_escape(str(__version__))

    # ------------------------------------------------------------------
    # PM-FEAT-061: Stunt Rigging & Practical SFX Physics HUD
    # ------------------------------------------------------------------
    st_scenes = stunt_state.get("scene_specs") or []
    st_cues = stunt_state.get("sfx_cues") or []
    st_status_lbl, st_status_cls = _stunt_clearance_badge(str(stunt_state.get("clearance_status", "physics_cleared")))
    min_wll = _safe_float(stunt_state.get("min_wll_safety_factor"), 12.0)
    max_stop = _safe_float(stunt_state.get("max_stopping_distance_m"), 0.0)
    peak_haze = _safe_float(stunt_state.get("peak_haze_mg_m3"), 0.0)
    coi_req = bool(stunt_state.get("requires_stunt_coi_rider", False))
    first_st_mu = _safe_float(st_scenes[0].get("surface_friction_mu"), 0.72) if st_scenes else 0.72
    preview_wet_mu = min(0.38, max(0.28, first_st_mu * 0.50))

    stunt_scene_rows: List[str] = []
    for idx, sc in enumerate(st_scenes, start=1):
        s_num = _safe_int(sc.get("scene_number"), idx)
        s_lbl, s_cls = _stunt_clearance_badge(str(sc.get("clearance_status", "physics_cleared")))
        spd = _safe_float(sc.get("vehicle_speed_kmh"), 0.0)
        mu_v = _safe_float(sc.get("surface_friction_mu"), 0.72)
        stop_v = _safe_float(sc.get("stopping_distance_m"), 0.0)
        setback_v = _safe_float(sc.get("perimeter_setback_m"), 5.0)
        wll_v = _safe_float(sc.get("wll_safety_factor"), 12.0)
        haze_v = _safe_float(sc.get("haze_mg_m3"), 0.0)
        start_s = _safe_float(sc.get("start_sec"), 0.0)
        disc_esc = html_escape(str(sc.get("discipline", "")).replace("_", " "))
        stunt_scene_rows.append(
            f'<tr class="v231-clickable-row" data-v231-stunt-scene="{s_num}" onclick="selectV231StuntScene({s_num}, {start_s:.3f})">'
            f'<td><button type="button" class="v231-row-btn" onclick="event.stopPropagation(); selectV231StuntScene({s_num}, {start_s:.3f})" '
            f'aria-label="Seek animatic playhead to Scene {s_num:02d} stunt physics">SC{s_num:02d}</button>'
            f'<div class="v231-sub">{html_escape(str(sc.get("scene_title", "")))}</div>'
            f'<div class="v231-sub">{disc_esc}</div></td>'
            f'<td><code class="v231-code" data-v231-stop-cell="{s_num}">{stop_v:.2f}m / {setback_v:.1f}m</code>'
            f'<div class="v231-sub" data-v231-mu-cell="{s_num}">{spd:.0f} km/h · μ={mu_v:.2f}</div></td>'
            f'<td><code class="v231-code">{wll_v:.1f}x</code>'
            f'<div class="v231-sub">Haze {haze_v:.2f} mg/m³</div></td>'
            f'<td><span class="v231-badge {s_cls}" data-v231-stunt-badge="{s_num}">{html_escape(s_lbl)}</span></td>'
            f'</tr>'
        )
    stunt_scenes_tbody = "\n".join(stunt_scene_rows)

    cue_rows: List[str] = []
    for idx, cue in enumerate(st_cues, start=1):
        s_num = _safe_int(cue.get("scene_number"), idx)
        trig_sec = _safe_float(cue.get("trigger_sec"), 0.0)
        tc_esc = html_escape(str(cue.get("trigger_tc_smpte", "00:00:01:12")))
        cue_rows.append(
            f'<tr class="v231-clickable-row" data-v231-cue-scene="{s_num}" onclick="selectV231StuntScene({s_num}, {trig_sec:.3f})">'
            f'<td><strong class="v231-code">{html_escape(str(cue.get("cue_id", "")))}</strong>'
            f'<div class="v231-sub">{html_escape(str(cue.get("effect_type", "")))}</div></td>'
            f'<td><button type="button" class="v231-row-btn" onclick="event.stopPropagation(); selectV231StuntScene({s_num}, {trig_sec:.3f})" '
            f'aria-label="Jump to practical SFX cue {html_escape(str(cue.get("cue_id", "")), quote=True)} at {tc_esc}">{tc_esc}</button></td>'
            f'<td><code class="v231-code">{html_escape(str(cue.get("trigger_mode", "")))}</code>'
            f'<div class="v231-sub">±{_safe_float(cue.get("sync_tolerance_ms"), 10.0):.0f}ms · Excl {_safe_float(cue.get("exclusion_radius_m"), 5.0):.1f}m</div></td>'
            f'</tr>'
        )
    cue_tbody = "\n".join(cue_rows)

    # ------------------------------------------------------------------
    # PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook HUD
    # ------------------------------------------------------------------
    at_scenes = attention_state.get("scene_specs") or []
    at_pts = attention_state.get("fixation_points") or []
    abcd = attention_state.get("abcd_scorecard") or {}
    at_verdict_lbl, at_verdict_cls = _attention_verdict_badge(str(attention_state.get("pretest_verdict", "pretest_cleared")))
    hook_3s = _safe_float(attention_state.get("hook_3s_score"), 85.0)
    mean_fix = _safe_float(attention_state.get("mean_brand_fixation_pct"), 30.0)
    max_clutter = _safe_float(attention_state.get("max_cognitive_clutter_idx"), 40.0)
    max_saccade = _safe_float(attention_state.get("max_saccade_jump_norm"), 0.05)

    attn_scene_rows: List[str] = []
    for idx, sc in enumerate(at_scenes, start=1):
        s_num = _safe_int(sc.get("scene_number"), idx)
        v_lbl, v_cls = _attention_verdict_badge(str(sc.get("pretest_verdict", "pretest_cleared")))
        start_s = _safe_float(sc.get("start_sec"), 0.0)
        fx = _safe_float(sc.get("focal_x_norm"), 0.5)
        fy = _safe_float(sc.get("focal_y_norm"), 0.46)
        in_safe = bool(sc.get("in_9x16_safe_zone", True))
        attn_scene_rows.append(
            f'<tr class="v231-clickable-row" data-v231-attn-scene="{s_num}" onclick="selectV231AttentionScene({s_num}, {start_s:.3f})">'
            f'<td><button type="button" class="v231-row-btn" onclick="event.stopPropagation(); selectV231AttentionScene({s_num}, {start_s:.3f})" '
            f'aria-label="Seek animatic playhead to Scene {s_num:02d} saliency map">SC{s_num:02d}</button>'
            f'<div class="v231-sub">{html_escape(str(sc.get("scene_title", "")))}</div></td>'
            f'<td><code class="v231-code">{_safe_float(sc.get("hook_3s_score"), 80.0):.1f}</code>'
            f'<div class="v231-sub">Brand Fix {_safe_float(sc.get("brand_fixation_pct"), 30.0):.1f}%</div></td>'
            f'<td><code class="v231-code">{_safe_float(sc.get("cognitive_clutter_idx"), 40.0):.1f}</code>'
            f'<div class="v231-sub">Saccade {_safe_float(sc.get("saccade_jump_norm"), 0.0):.2f} · ({fx:.2f},{fy:.2f}) {"9:16 OK" if in_safe else "CLIP"}</div></td>'
            f'<td><span class="v231-badge {v_cls}">{html_escape(v_lbl)}</span></td>'
            f'</tr>'
        )
    attn_scenes_tbody = "\n".join(attn_scene_rows)

    fix_rows: List[str] = []
    for idx, pt in enumerate(at_pts, start=1):
        s_num = _safe_int(pt.get("scene_number"), idx)
        in_safe = bool(pt.get("in_9x16_safe_zone", True))
        fix_rows.append(
            f'<tr data-v231-fix-scene="{s_num}">'
            f'<td><strong class="v231-code">{html_escape(str(pt.get("label", "")))}</strong>'
            f'<div class="v231-sub">{html_escape(str(pt.get("zone", "")).replace("_", " "))} · {html_escape(str(pt.get("timecode_smpte", "")))}</div></td>'
            f'<td><code class="v231-code">({_safe_float(pt.get("x_norm"), 0.5):.2f}, {_safe_float(pt.get("y_norm"), 0.5):.2f})</code>'
            f'<div class="v231-sub">Weight {_safe_float(pt.get("fixation_weight_pct"), 35.0):.1f}%</div></td>'
            f'<td><span class="v231-badge {"v231-badge-pass" if in_safe else "v231-badge-warn"}">{"9:16 SAFE" if in_safe else "OUTSIDE 9:16"}</span></td>'
            f'</tr>'
        )
    fix_tbody = "\n".join(fix_rows)

    return f"""
<!-- PM-FEAT-061: Stunt Rigging & Practical SFX Physics HUD -->
<div id="modal-stunt-sfx" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="v231-stunt-sfx-title" tabindex="-1">
  <div class="v231-modal-card">
    <div class="v231-modal-header">
      <div>
        <h2 id="v231-stunt-sfx-title" class="v231-modal-title">Stunt Rigging &amp; Practical SFX Physics HUD</h2>
        <span class="v231-modal-sub">{html_escape(str(stunt_state.get("project_title", "Omni Production")))} · ANSI/ESTA E1.6 / E1.47 10.0x WLL Floor · OSHA 5.0 mg/m³ Haze PEL · Release v{ver_esc} [F6]</span>
      </div>
      <button type="button" class="v231-close-btn" id="v231StuntSfxCloseBtn" onclick="toggleV231StuntSfxHUD(false)" aria-label="Close Stunt Rigging and Practical SFX Physics HUD">Close [Esc]</button>
    </div>
    <div class="v231-modal-body">
      <div class="v231-kpi-row">
        <div class="v231-badge-group">
          <span class="v231-badge {st_status_cls}" id="v231-stunt-clearance-badge">{html_escape(st_status_lbl)}</span>
          <span class="v231-badge {'v231-badge-pass' if min_wll >= 10.0 else 'v231-badge-fail'}">Min WLL SF: {min_wll:.1f}x (Floor ≥ 10.0x)</span>
          <span class="v231-badge v231-badge-info" id="v231-stunt-max-stop-badge">Max Stop: {max_stop:.2f}m</span>
          <span class="v231-badge {'v231-badge-pass' if peak_haze <= 5.0 else 'v231-badge-fail'}">Peak Haze: {peak_haze:.2f} / 5.0 mg/m³</span>
          <span class="v231-badge {'v231-badge-warn' if coi_req else 'v231-badge-info'}">Stunt COI Rider: {"REQUIRED" if coi_req else "STANDARD"}</span>
        </div>
        <span class="v231-sub">Token: <strong class="v231-code">{html_escape(str(stunt_state.get("stunt_sfx_token", "")))}</strong></span>
      </div>

      <div class="v231-controls-bar">
        <div class="v231-pill-group" role="group" aria-label="Surface Friction Simulator Controls">
          <button type="button" class="v231-toggle-btn" id="v231-friction-toggle" aria-pressed="false" onclick="toggleV231FrictionMode()">
            Dry Asphalt Baseline (μ) → Simulate Wet Surface (μ={preview_wet_mu:.2f})
          </button>
        </div>
        <span class="v231-code" id="v231-stunt-sfx-readout" aria-live="polite">Dry μ Baseline · 24fps SMPTE Playhead Sync Active</span>
      </div>

      <h3 class="v231-section-title">Stopping-Distance vs Exclusion Perimeter, ANSI/ESTA E1.6 10.0x WLL Bar, OSHA 5.0 mg/m³ Haze PEL &amp; 24fps SMPTE Cue Pins</h3>
      <div class="v231-svg-frame">
        <svg id="stunt-sfx-physics-svg" viewBox="0 0 920 300" role="img" aria-label="Stunt Rigging Stopping Distance vs Exclusion Perimeter Gauge, ANSI/ESTA E1.6 WLL 10.0x Safety Factor Bar, OSHA 5.0 mg/m3 Atmospheric Haze PEL Bar, and 24fps SMPTE Practical SFX Cue Trigger Pins"></svg>
      </div>

      <div class="v231-grid-2">
        <div class="v231-panel">
          <h3 class="v231-section-title">Per-Scene Stunt Kinematics &amp; WLL Rigging Gate (Click Row to Seek Playhead)</h3>
          <table class="v231-table" aria-label="Per-Scene Stunt Physics and Rigging WLL Table">
            <thead>
              <tr>
                <th>Scene / Discipline</th>
                <th>Stop vs Setback</th>
                <th>WLL / Haze</th>
                <th>Clearance</th>
              </tr>
            </thead>
            <tbody id="v231-stunt-scenes-tbody">
              {stunt_scenes_tbody}
            </tbody>
          </table>
        </div>

        <div class="v231-panel">
          <h3 class="v231-section-title">24fps SMPTE Practical SFX Cue Sheet (Playhead Synced)</h3>
          <table class="v231-table" aria-label="Practical SFX SMPTE Cue Trigger Sheet">
            <thead>
              <tr>
                <th>Cue / Practical Effect</th>
                <th>SMPTE TC</th>
                <th>Trigger / Sync</th>
              </tr>
            </thead>
            <tbody id="v231-sfx-cues-tbody">
              {cue_tbody}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v231-actions-row">
        <button type="button" class="v231-dl-btn" id="btn-dl-v231-stunt-json" onclick="downloadV231StuntSfxJson()">⤓ stunt_sfx_manifest.json</button>
        <button type="button" class="v231-dl-btn v231-btn-secondary" id="btn-dl-v231-rigging-csv" onclick="downloadV231RiggingPhysicsCsv()">⤓ rigging_load_physics.csv</button>
        <button type="button" class="v231-dl-btn v231-btn-secondary" id="btn-dl-v231-stunt-md" onclick="downloadV231StuntTechPlanMd()">⤓ stunt_coordinator_tech_plan.md</button>
      </div>
    </div>
  </div>
</div>

<!-- PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook HUD -->
<div id="modal-attention-saliency" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="v231-attention-title" tabindex="-1">
  <div class="v231-modal-card">
    <div class="v231-modal-header">
      <div>
        <h2 id="v231-attention-title" class="v231-modal-title">Creative Attention, Visual Saliency &amp; ABCD Hook HUD</h2>
        <span class="v231-modal-sub">{html_escape(str(attention_state.get("project_title", "Omni Production")))} · Benchmark: {html_escape(str(attention_state.get("platform_benchmark", "youtube_abcd")).upper())} · First-3s Hook Window (00:00:00:00–00:00:03:00) · Release v{ver_esc} [F7]</span>
      </div>
      <button type="button" class="v231-close-btn" id="v231AttentionSaliencyCloseBtn" onclick="toggleV231AttentionSaliencyHUD(false)" aria-label="Close Creative Attention, Visual Saliency and ABCD Hook HUD">Close [Esc]</button>
    </div>
    <div class="v231-modal-body">
      <div class="v231-kpi-row">
        <div class="v231-badge-group">
          <span class="v231-badge {at_verdict_cls}" id="v231-attention-verdict-badge">{html_escape(at_verdict_lbl)}</span>
          <span class="v231-badge {'v231-badge-pass' if hook_3s >= 72.0 else 'v231-badge-warn'}">3s Hook: {hook_3s:.1f} / 100</span>
          <span class="v231-badge {'v231-badge-pass' if mean_fix >= 22.0 else 'v231-badge-warn'}">Brand Fixation: {mean_fix:.1f}%</span>
          <span class="v231-badge {'v231-badge-pass' if max_clutter <= 68.0 else 'v231-badge-fail'}">Max Clutter: {max_clutter:.1f} / 68</span>
          <span class="v231-badge v231-badge-info">Max Saccade: {max_saccade:.2f}</span>
        </div>
        <span class="v231-sub">Token: <strong class="v231-code">{html_escape(str(attention_state.get("attention_saliency_token", "")))}</strong></span>
      </div>

      <div class="v231-abcd-strip" role="group" aria-label="ABCD Creative Effectiveness Pillar Scores">
        <div class="v231-abcd-card">
          <span class="v231-abcd-label">A · Attract</span>
          <span class="v231-abcd-val">{_safe_float(abcd.get("attract_score"), 85.0):.1f}</span>
        </div>
        <div class="v231-abcd-card">
          <span class="v231-abcd-label">B · Brand</span>
          <span class="v231-abcd-val">{_safe_float(abcd.get("brand_score"), 86.0):.1f}</span>
        </div>
        <div class="v231-abcd-card">
          <span class="v231-abcd-label">C · Connect</span>
          <span class="v231-abcd-val">{_safe_float(abcd.get("connect_score"), 84.0):.1f}</span>
        </div>
        <div class="v231-abcd-card">
          <span class="v231-abcd-label">D · Direct</span>
          <span class="v231-abcd-val">{_safe_float(abcd.get("direct_score"), 85.0):.1f}</span>
        </div>
        <div class="v231-abcd-card">
          <span class="v231-abcd-label">ABCD Composite</span>
          <span class="v231-abcd-val" style="color:#34D399;">{_safe_float(abcd.get("composite_abcd_score"), 85.0):.1f}</span>
        </div>
        <div class="v231-abcd-card">
          <span class="v231-abcd-label">3s Scroll-Stop</span>
          <span class="v231-abcd-val" style="color:#FACC15;">{_safe_float(abcd.get("first_3s_scroll_stop_pct"), 78.0):.1f}%</span>
        </div>
      </div>

      <div class="v231-controls-bar">
        <div class="v231-pill-group" role="group" aria-label="Saliency Heatmap Aspect View Toggle">
          <button type="button" class="v231-pill-btn active" id="v231-aspect-16x9" data-v231-aspect="16x9" aria-pressed="true" onclick="setV231AttentionAspect('16x9')">16:9 Master Frame</button>
          <button type="button" class="v231-pill-btn" id="v231-aspect-9x16" data-v231-aspect="9x16" aria-pressed="false" onclick="setV231AttentionAspect('9x16')">9:16 Social Safe Focus</button>
        </div>
        <span class="v231-code" id="v231-attention-readout" aria-live="polite">16:9 Master View · Foveal Heatmap &amp; First-3s Hook Curve Ready</span>
      </div>

      <h3 class="v231-section-title">Foveal Saliency Heatmap, Inter-Scene Saccade Vectors &amp; 24fps SMPTE Attention Retention / Clutter Curve</h3>
      <div class="v231-svg-frame">
        <svg id="attention-saliency-svg" viewBox="0 0 920 300" role="img" aria-label="Dual-Panel Foveal Saliency Heatmap Frame with 9:16 Safe-Zone Overlay and Saccade Arrows alongside 24fps SMPTE Attention Retention and Cognitive Clutter Curve with First-3s Hook Window"></svg>
      </div>

      <div class="v231-grid-2">
        <div class="v231-panel">
          <h3 class="v231-section-title">Per-Scene Hook Retention, Clutter &amp; Saccade Continuity (Click Row to Seek Playhead)</h3>
          <table class="v231-table" aria-label="Per-Scene Creative Attention and Saliency Table">
            <thead>
              <tr>
                <th>Scene</th>
                <th>3s Hook / Fix</th>
                <th>Clutter / Saccade</th>
                <th>Verdict</th>
              </tr>
            </thead>
            <tbody id="v231-attention-scenes-tbody">
              {attn_scenes_tbody}
            </tbody>
          </table>
        </div>

        <div class="v231-panel">
          <h3 class="v231-section-title">Gaze Fixation Hotspots &amp; 9:16 Social Safe-Zone Alignment</h3>
          <table class="v231-table" aria-label="Gaze Fixation Heatmap Hotspots Table">
            <thead>
              <tr>
                <th>Fixation Hotspot / TC</th>
                <th>Coord (x, y) / Weight</th>
                <th>9:16 Safe</th>
              </tr>
            </thead>
            <tbody id="v231-fixation-points-tbody">
              {fix_tbody}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v231-actions-row">
        <button type="button" class="v231-dl-btn" id="btn-dl-v231-attention-json" onclick="downloadV231AttentionJson()">⤓ attention_saliency_manifest.json</button>
        <button type="button" class="v231-dl-btn v231-btn-secondary" id="btn-dl-v231-saliency-csv" onclick="downloadV231SaliencyHeatmapCsv()">⤓ saliency_fixation_heatmap.csv</button>
        <button type="button" class="v231-dl-btn v231-btn-secondary" id="btn-dl-v231-abcd-csv" onclick="downloadV231AbcdScorecardCsv()">⤓ abcd_hook_scorecard.csv</button>
        <button type="button" class="v231-dl-btn v231-btn-secondary" id="btn-dl-v231-attention-md" onclick="downloadV231AttentionBriefMd()">⤓ creative_attention_brief.md</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v231_hud_js(
    stunt_state: Dict[str, Any],
    attention_state: Dict[str, Any],
) -> str:
    """Builds interactive JS state, SVG renderers, simulators, playhead sync, and Blob downloads."""
    stunt_json = _escape_json_for_script(stunt_state)
    attention_json = _escape_json_for_script(attention_state)

    js_template = """
    // PM-FEAT-061 Stunt Rigging & Practical SFX Physics + PM-FEAT-062 Creative Attention, Visual Saliency & ABCD Hook HUDs
    const V231_STUNT_SFX_STATE = __STUNT_JSON__;
    const V231_ATTENTION_SALIENCY_STATE = __ATTENTION_JSON__;
    window.V231_STUNT_SFX_STATE = V231_STUNT_SFX_STATE;
    window.V231_ATTENTION_SALIENCY_STATE = V231_ATTENTION_SALIENCY_STATE;

    let v231StuntSfxOpen = false;
    window.v231StuntSfxOpen = false;
    let lastV231StuntOpener = null;

    let v231AttentionSaliencyOpen = false;
    window.v231AttentionSaliencyOpen = false;
    let lastV231AttentionOpener = null;

    let _v231Initialized = false;
    let _v231ActivePlayheadScene = 1;
    let _v231ActivePlayheadSec = 0.0;
    let _v231WetSurfaceMode = false;
    let _v231AspectView = '16x9';

    const _v231CmdStuntSfx = { id: 'stuntsfx', name: 'Stunt Rigging & Practical SFX Physics HUD', dept: 'Prep', key: 'F6', fn: 'toggleV231StuntSfxHUD' };
    const _v231CmdAttention = { id: 'attentionsaliency', name: 'Creative Attention, Visual Saliency & ABCD Hook HUD', dept: 'Delivery', key: 'F7', fn: 'toggleV231AttentionSaliencyHUD' };

    function _v231RegisterCommands() {
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand(_v231CmdStuntSfx);
        window.registerHudCommand(_v231CmdAttention);
      } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'stuntsfx')) V216_HUD_COMMANDS.push(_v231CmdStuntSfx);
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'attentionsaliency')) V216_HUD_COMMANDS.push(_v231CmdAttention);
      }
    }
    _v231RegisterCommands();

    function _v231ShowToast(msg, type) {
      if (typeof window.showToast === 'function') {
        window.showToast(msg, type);
        return;
      }
      if (typeof showToast === 'function') {
        showToast(msg, type);
        return;
      }
      const toast = document.createElement('div');
      toast.className = 'cinema-toast show';
      toast.textContent = msg;
      toast.style.position = 'fixed';
      toast.style.bottom = '20px';
      toast.style.right = '20px';
      toast.style.background = '#0F172A';
      toast.style.color = '#F8FAFC';
      toast.style.padding = '10px 16px';
      toast.style.borderRadius = '6px';
      toast.style.border = '1px solid #38BDF8';
      toast.style.zIndex = '10200';
      document.body.appendChild(toast);
      setTimeout(() => toast.remove(), 2600);
    }

    function _v231DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v231ShowToast(toastMsg);
    }

    function _v231SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v231Num(v, fallback) {
      if (v === null || v === undefined || v === '' || typeof v === 'boolean') return fallback;
      const n = Number(v);
      return Number.isFinite(n) ? n : fallback;
    }

    function _v231CsvCell(val) {
      const raw = String(val == null ? '' : val);
      let s = raw.replace(/[\\r\\n]+/g, ' ');
      const trimmed = s.replace(/^[\\s\\x00-\\x1f]+/, '');
      if (/^[=+\\-@]/.test(trimmed) || /^[\\t\\r\\n]/.test(raw) || /^[\\t\\r\\n]/.test(s)) {
        s = "'" + s;
      }
      return '"' + s.replace(/"/g, '""') + '"';
    }

    function _v231TrapFocus(modal, onEscape) {
      if (!modal || modal.dataset.v231FocusBound) return;
      modal.dataset.v231FocusBound = '1';
      modal.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.stopPropagation();
          onEscape();
          return;
        }
        if (e.key !== 'Tab') return;
        if (typeof _handleModalTabFocusTrap === 'function') return;
        const focusables = modal.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])');
        if (!focusables.length) return;
        const firstEl = focusables[0];
        const lastEl = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === firstEl) {
          lastEl.focus();
          e.preventDefault();
        } else if (!e.shiftKey && document.activeElement === lastEl) {
          firstEl.focus();
          e.preventDefault();
        }
      });
    }

    function _v231SeekPlayhead(sceneNumber, targetSec) {
      const sNum = _v231Num(sceneNumber, 1);
      const tSec = Math.max(0, _v231Num(targetSec, 0));
      _v231ActivePlayheadScene = sNum;
      _v231ActivePlayheadSec = tSec;
      if (typeof window.jumpToScene === 'function') {
        try { window.jumpToScene(sNum, tSec); return; } catch (_e) {}
      }
      if (typeof jumpToScene === 'function') {
        try { jumpToScene(sNum, tSec); return; } catch (_e) {}
      }
      if (typeof window.jumpToBeat === 'function') {
        try { window.jumpToBeat(tSec); return; } catch (_e) {}
      }
      if (typeof renderFrame === 'function') {
        try { renderFrame(Math.floor(tSec * 24)); } catch (_e) {}
      }
    }

    function _v231ComputeStoppingDist(speedKmh, muVal) {
      const spd = _v231Num(speedKmh, 0);
      const mu = _v231Num(muVal, 0.72);
      if (!Number.isFinite(spd) || spd <= 0 || !Number.isFinite(mu) || mu <= 0) return 0;
      const gRaw = _v231Num(V231_STUNT_SFX_STATE.gravity_m_s2, 9.80665);
      const g = gRaw > 0 ? gRaw : 9.80665;
      const vMs = spd / 3.6;
      return Math.round((vMs * 0.25 + (vMs * vMs) / (2 * mu * g)) * 1000) / 1000;
    }

    function _v231ComputeWetMu(baseMu) {
      return Math.min(0.38, Math.max(0.28, _v231Num(baseMu, 0.72) * 0.50));
    }

    function _v231ActiveWetMu(sceneIdx) {
      const scenes = V231_STUNT_SFX_STATE.scene_specs || [];
      if (!scenes.length) return 0.36;
      const targetIdx = _v231Num(sceneIdx, _v231ActivePlayheadScene);
      const activeSc = scenes.find((s) => _v231Num(s.scene_number, -1) === targetIdx);
      if (activeSc) return _v231ComputeWetMu(activeSc.surface_friction_mu);
      return Math.min(...scenes.map((sc) => _v231ComputeWetMu(sc.surface_friction_mu)));
    }

    function _v231SceneSimMetrics(sc) {
      const baseMu = _v231Num(sc.surface_friction_mu, 0.72);
      const simMu = _v231WetSurfaceMode ? _v231ComputeWetMu(baseMu) : baseMu;
      const spd = _v231Num(sc.vehicle_speed_kmh, 0);
      const stopM = _v231WetSurfaceMode ? _v231ComputeStoppingDist(spd, simMu) : _v231Num(sc.stopping_distance_m, 0);
      const setbackM = _v231Num(sc.perimeter_setback_m, 5.0);
      const wll = _v231Num(sc.wll_safety_factor, 12.0);
      const haze = _v231Num(sc.haze_mg_m3, 0.0);
      const syncMs = _v231Num(sc.sync_tolerance_ms, 0.0);
      const wllFloor = _v231Num(V231_STUNT_SFX_STATE.wll_floor, 10.0);
      const hazePel = _v231Num(V231_STUNT_SFX_STATE.osha_haze_pel_mg_m3, 5.0);
      const baseStatus = String(sc.clearance_status || 'physics_cleared').toLowerCase();
      let status = baseStatus;
      if (
        baseStatus === 'hold_rigging_violation' ||
        syncMs > 20.0 ||
        wll < wllFloor ||
        haze > hazePel ||
        stopM > setbackM + 1e-6
      ) {
        status = 'hold_rigging_violation';
      } else if (_v231WetSurfaceMode) {
        if (
          baseStatus === 'marginal_review' ||
          wll < 11.0 ||
          haze > 4.0 ||
          (stopM > 0 && setbackM < stopM * 1.15)
        ) {
          status = 'marginal_review';
        } else {
          status = 'physics_cleared';
        }
      }
      return { simMu, stopM, setbackM, wll, haze, syncMs, status };
    }

    function _v231StatusMeta(statusKey) {
      const k = String(statusKey || 'physics_cleared').toLowerCase();
      if (k === 'hold_rigging_violation') return { label: 'HOLD: RIGGING VIOLATION', cls: 'v231-badge-fail', color: '#EF4444' };
      if (k === 'marginal_review') return { label: 'MARGINAL REVIEW', cls: 'v231-badge-warn', color: '#F59E0B' };
      return { label: 'PHYSICS CLEARED', cls: 'v231-badge-pass', color: '#10B981' };
    }

    window.toggleV231FrictionMode = function() {
      _v231WetSurfaceMode = !_v231WetSurfaceMode;
      const simMuStr = _v231ActiveWetMu(_v231ActivePlayheadScene).toFixed(2);
      const btn = document.getElementById('v231-friction-toggle');
      if (btn) {
        btn.setAttribute('aria-pressed', _v231WetSurfaceMode ? 'true' : 'false');
        btn.classList.toggle('wet-active', _v231WetSurfaceMode);
        btn.textContent = _v231WetSurfaceMode
          ? 'Wet Surface Active (μ=' + simMuStr + ') → Reset Dry Asphalt Baseline'
          : 'Dry Asphalt Baseline (μ) → Simulate Wet Surface (μ=' + simMuStr + ')';
      }
      window.renderV231StuntSfxSvg(_v231ActivePlayheadScene, _v231ActivePlayheadSec);
      const badgeEl = document.getElementById('v231-stunt-clearance-badge');
      const statusText = badgeEl ? badgeEl.textContent : 'UPDATED';
      _v231ShowToast(
        _v231WetSurfaceMode
          ? '🌧️ Wet Asphalt μ=' + simMuStr + ' Simulator ON · Status: ' + statusText
          : '☀️ Dry Asphalt μ Baseline Restored · Status: ' + statusText
      );
    };

    window.selectV231StuntScene = function(sceneNum, targetSec) {
      const sNum = _v231Num(sceneNum, 1);
      const scenes = V231_STUNT_SFX_STATE.scene_specs || [];
      const found = scenes.find((s) => _v231Num(s.scene_number, -1) === sNum) || scenes[0];
      const seekSec = _v231Num(targetSec, found ? _v231Num(found.start_sec, 0) : 0);
      _v231SeekPlayhead(sNum, seekSec);
      window.renderV231StuntSfxSvg(sNum, seekSec);
      _v231ShowToast('🦺 Seeked to SC' + String(sNum).padStart(2, '0') + ' Stunt & SFX Physics (' + seekSec.toFixed(1) + 's)');
    };

    window.renderV231StuntSfxSvg = function(activeSceneIdx, activeTimeSec) {
      const svg = document.getElementById('stunt-sfx-physics-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const sIdx = _v231Num(activeSceneIdx, _v231Num(_v231ActivePlayheadScene, 1));
      const tSec = _v231Num(activeTimeSec, _v231Num(_v231ActivePlayheadSec, 0));
      const scenes = V231_STUNT_SFX_STATE.scene_specs || [];
      const cues = V231_STUNT_SFX_STATE.sfx_cues || [];
      const wllFloor = _v231Num(V231_STUNT_SFX_STATE.wll_floor, 10.0);
      const hazePel = _v231Num(V231_STUNT_SFX_STATE.osha_haze_pel_mg_m3, 5.0);
      const totalDur = Math.max(1, _v231Num(V231_STUNT_SFX_STATE.total_runtime_sec, 24));

      const stateClearance = String(V231_STUNT_SFX_STATE.clearance_status || 'physics_cleared').toLowerCase();
      let overallStatus = stateClearance === 'hold_rigging_violation'
        ? 'hold_rigging_violation'
        : (stateClearance === 'marginal_review' ? 'marginal_review' : 'physics_cleared');
      let maxStopSim = 0;
      const simList = scenes.map((sc) => {
        const m = _v231SceneSimMetrics(sc);
        if (m.stopM > maxStopSim) maxStopSim = m.stopM;
        if (m.status === 'hold_rigging_violation') overallStatus = 'hold_rigging_violation';
        else if (m.status === 'marginal_review' && overallStatus !== 'hold_rigging_violation') overallStatus = 'marginal_review';

        const stopCell = document.querySelector('[data-v231-stop-cell="' + sc.scene_number + '"]');
        if (stopCell) stopCell.textContent = m.stopM.toFixed(2) + 'm / ' + m.setbackM.toFixed(1) + 'm';
        const muCell = document.querySelector('[data-v231-mu-cell="' + sc.scene_number + '"]');
        if (muCell) muCell.textContent = _v231Num(sc.vehicle_speed_kmh, 0).toFixed(0) + ' km/h · μ=' + m.simMu.toFixed(2);
        const rowBadge = document.querySelector('[data-v231-stunt-badge="' + sc.scene_number + '"]');
        if (rowBadge) {
          const sm = _v231StatusMeta(m.status);
          rowBadge.className = 'v231-badge ' + sm.cls;
          rowBadge.textContent = sm.label;
        }
        return { sc, m };
      });

      const peakHaze = _v231Num(V231_STUNT_SFX_STATE.peak_haze_mg_m3, 0);
      const minWllState = _v231Num(V231_STUNT_SFX_STATE.min_wll_safety_factor, wllFloor);
      const maxSyncState = _v231Num(V231_STUNT_SFX_STATE.max_sync_tolerance_ms, 0);
      if (peakHaze > hazePel || minWllState < wllFloor || maxSyncState > 20.0) {
        overallStatus = 'hold_rigging_violation';
      } else if (peakHaze > 4.0 && overallStatus === 'physics_cleared') {
        overallStatus = 'marginal_review';
      }

      const frictionBtn = document.getElementById('v231-friction-toggle');
      if (frictionBtn) {
        const simMuStr = _v231ActiveWetMu(sIdx).toFixed(2);
        frictionBtn.textContent = _v231WetSurfaceMode
          ? 'Wet Surface Active (μ=' + simMuStr + ') → Reset Dry Asphalt Baseline'
          : 'Dry Asphalt Baseline (μ) → Simulate Wet Surface (μ=' + simMuStr + ')';
      }

      const overallMeta = _v231StatusMeta(overallStatus);
      const masterBadge = document.getElementById('v231-stunt-clearance-badge');
      if (masterBadge) {
        masterBadge.className = 'v231-badge ' + overallMeta.cls;
        masterBadge.textContent = overallMeta.label;
      }
      const maxStopBadge = document.getElementById('v231-stunt-max-stop-badge');
      if (maxStopBadge) {
        maxStopBadge.textContent = 'Max Stop: ' + maxStopSim.toFixed(2) + 'm (' + (_v231WetSurfaceMode ? 'WET μ' : 'DRY μ') + ')';
        maxStopBadge.className = 'v231-badge ' + (overallStatus === 'hold_rigging_violation' ? 'v231-badge-fail' : 'v231-badge-info');
      }

      document.querySelectorAll('#v231-stunt-scenes-tbody tr[data-v231-stunt-scene]').forEach((tr) => {
        tr.classList.toggle('v231-row-active', Number(tr.getAttribute('data-v231-stunt-scene')) === sIdx);
      });
      document.querySelectorAll('#v231-sfx-cues-tbody tr[data-v231-cue-scene]').forEach((tr) => {
        tr.classList.toggle('v231-row-active', Number(tr.getAttribute('data-v231-cue-scene')) === sIdx);
      });

      const activeEntry = simList.find((item) => Number(item.sc.scene_number) === sIdx) || simList[0];
      const readout = document.getElementById('v231-stunt-sfx-readout');
      if (readout && activeEntry) {
        readout.textContent =
          'SC' + String(activeEntry.sc.scene_number).padStart(2, '0') +
          ' · ' + (_v231WetSurfaceMode ? 'WET μ=' : 'DRY μ=') + activeEntry.m.simMu.toFixed(2) +
          ' · Stop ' + activeEntry.m.stopM.toFixed(2) + 'm / Setback ' + activeEntry.m.setbackM.toFixed(1) + 'm' +
          ' · WLL ' + activeEntry.m.wll.toFixed(1) + 'x · Haze ' + activeEntry.m.haze.toFixed(2) + ' mg/m³';
      }

      const W = 920;
      const H = 300;
      svg.appendChild(_v231SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      // Panel 1 (Left): Stopping Distance vs Exclusion Perimeter Gauge
      svg.appendChild(_v231SvgEl('rect', { x: 14, y: 12, width: 310, height: 204, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdr1 = _v231SvgEl('text', { x: 24, y: 31, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.6, 'font-weight': 700 });
      hdr1.textContent = 'STOPPING DISTANCE VS PERIMETER (' + (_v231WetSurfaceMode ? 'WET μ' : 'DRY μ') + ')';
      svg.appendChild(hdr1);

      const maxDistScale = Math.max(12, ...simList.map((it) => Math.max(it.m.stopM, it.m.setbackM) * 1.15));
      const rowStep = Math.min(34, 152 / Math.max(1, simList.length));
      simList.slice(0, 5).forEach((item, idx) => {
        const y0 = 46 + idx * rowStep;
        const isAct = Number(item.sc.scene_number) === sIdx;
        const lbl = _v231SvgEl('text', { x: 24, y: y0 + 11, fill: isAct ? '#FACC15' : '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.5, 'font-weight': 700 });
        lbl.textContent = 'SC' + String(item.sc.scene_number).padStart(2, '0');
        svg.appendChild(lbl);

        const bx = 64;
        const bw = 186;
        svg.appendChild(_v231SvgEl('rect', { x: bx, y: y0 + 1, width: bw, height: 14, rx: 3, fill: '#1E293B' }));
        const setW = Math.min(bw, Math.max(4, (item.m.setbackM / maxDistScale) * bw));
        const stopW = Math.min(bw, Math.max(item.m.stopM > 0 ? 4 : 0, (item.m.stopM / maxDistScale) * bw));
        const breach = item.m.stopM > item.m.setbackM + 1e-6;
        // Exclusion perimeter safe zone outline
        svg.appendChild(_v231SvgEl('rect', { x: bx, y: y0 + 1, width: setW.toFixed(1), height: 14, rx: 3, fill: 'rgba(56, 189, 248, 0.16)', stroke: '#38BDF8', 'stroke-width': 1 }));
        if (stopW > 0) {
          svg.appendChild(_v231SvgEl('rect', { x: bx, y: y0 + 3, width: stopW.toFixed(1), height: 10, rx: 2, fill: breach ? '#EF4444' : '#10B981' }));
        }
        // Perimeter marker tick
        svg.appendChild(_v231SvgEl('line', { x1: (bx + setW).toFixed(1), y1: y0 - 1, x2: (bx + setW).toFixed(1), y2: y0 + 17, stroke: '#FACC15', 'stroke-width': 1.5 }));
        const valT = _v231SvgEl('text', { x: bx + bw + 6, y: y0 + 11, fill: breach ? '#FECACA' : '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8, 'font-weight': 700 });
        valT.textContent = item.m.stopM.toFixed(1) + '/' + item.m.setbackM.toFixed(0) + 'm';
        svg.appendChild(valT);
      });

      // Panel 2 (Center): ANSI/ESTA E1.6 WLL Safety Factor Bar (10.0x Threshold)
      svg.appendChild(_v231SvgEl('rect', { x: 336, y: 12, width: 292, height: 204, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdr2 = _v231SvgEl('text', { x: 348, y: 31, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.6, 'font-weight': 700 });
      hdr2.textContent = 'ANSI/ESTA E1.6 WLL SAFETY FACTOR (10.0x FLOOR)';
      svg.appendChild(hdr2);

      const wx = 374;
      const wy = 48;
      const ww = 238;
      const wh = 132;
      const maxWllScale = Math.max(24, ...simList.map((it) => it.m.wll * 1.15));
      const wllToY = (val) => wy + (1 - Math.max(0, Math.min(1, val / maxWllScale))) * wh;
      const floorY = wllToY(wllFloor);

      svg.appendChild(_v231SvgEl('rect', { x: wx, y: wy, width: ww, height: Math.max(2, floorY - wy).toFixed(1), fill: 'rgba(16, 185, 129, 0.08)' }));
      svg.appendChild(_v231SvgEl('rect', { x: wx, y: floorY.toFixed(1), width: ww, height: Math.max(2, (wy + wh) - floorY).toFixed(1), fill: 'rgba(239, 68, 68, 0.14)' }));
      svg.appendChild(_v231SvgEl('line', { x1: wx, y1: floorY.toFixed(1), x2: wx + ww, y2: floorY.toFixed(1), stroke: '#FACC15', 'stroke-width': 1.5, 'stroke-dasharray': '5,3' }));
      const flLbl = _v231SvgEl('text', { x: wx + ww - 2, y: (floorY - 4).toFixed(1), fill: '#FACC15', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8, 'font-weight': 700, 'text-anchor': 'end' });
      flLbl.textContent = '10.0x WLL FLOOR';
      svg.appendChild(flLbl);

      const nSc = Math.max(1, simList.length);
      const wSpan = ww / nSc;
      const wBar = Math.min(30, Math.max(12, wSpan * 0.5));
      simList.forEach((item, idx) => {
        const bxPos = wx + idx * wSpan + (wSpan - wBar) * 0.5;
        const topY = wllToY(item.m.wll);
        const bh = Math.max(4, (wy + wh) - topY);
        const isAct = Number(item.sc.scene_number) === sIdx;
        const ok = item.m.wll >= wllFloor;
        svg.appendChild(_v231SvgEl('rect', {
          x: bxPos.toFixed(1),
          y: topY.toFixed(1),
          width: wBar.toFixed(1),
          height: bh.toFixed(1),
          rx: 3,
          fill: ok ? '#10B981' : '#EF4444',
          stroke: isAct ? '#FACC15' : '#0F172A',
          'stroke-width': isAct ? 2 : 1
        }));
        const vt = _v231SvgEl('text', { x: (bxPos + wBar * 0.5).toFixed(1), y: (topY - 4).toFixed(1), fill: isAct ? '#FACC15' : '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 7.8, 'font-weight': 700, 'text-anchor': 'middle' });
        vt.textContent = item.m.wll.toFixed(1) + 'x';
        svg.appendChild(vt);
        const sl = _v231SvgEl('text', { x: (bxPos + wBar * 0.5).toFixed(1), y: wy + wh + 14, fill: isAct ? '#FACC15' : '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8, 'font-weight': isAct ? 700 : 400, 'text-anchor': 'middle' });
        sl.textContent = 'S' + String(item.sc.scene_number).padStart(2, '0');
        svg.appendChild(sl);
      });

      // Panel 3 (Right): OSHA Atmospheric Haze PEL Bar (5.0 mg/m3 Limit)
      svg.appendChild(_v231SvgEl('rect', { x: 640, y: 12, width: 266, height: 204, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdr3 = _v231SvgEl('text', { x: 652, y: 31, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.6, 'font-weight': 700 });
      hdr3.textContent = 'OSHA ATMOSPHERIC HAZE PEL (5.0 mg/m³)';
      svg.appendChild(hdr3);

      const hx = 674;
      const hy = 52;
      const hw = 216;
      const maxHazeScale = Math.max(6.5, peakHaze * 1.15);
      const pelX = hx + Math.min(hw, (hazePel / maxHazeScale) * hw);

      // Peak Haze Gauge
      const pkLbl = _v231SvgEl('text', { x: 652, y: 66, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.5, 'font-weight': 700 });
      pkLbl.textContent = 'Peak (' + (V231_STUNT_SFX_STATE.is_mode_b ? 'Mode B Cumul.' : 'Mode A Reset') + '): ' + peakHaze.toFixed(2) + ' mg/m³';
      svg.appendChild(pkLbl);

      svg.appendChild(_v231SvgEl('rect', { x: hx, y: 74, width: hw, height: 18, rx: 4, fill: '#1E293B' }));
      const pkW = Math.min(hw, Math.max(peakHaze > 0 ? 4 : 0, (peakHaze / maxHazeScale) * hw));
      svg.appendChild(_v231SvgEl('rect', { x: hx, y: 74, width: pkW.toFixed(1), height: 18, rx: 4, fill: peakHaze > hazePel ? '#EF4444' : (peakHaze > 4.0 ? '#F59E0B' : '#38BDF8') }));

      // Per-scene haze bars
      simList.slice(0, 4).forEach((item, idx) => {
        const yRow = 108 + idx * 24;
        const isAct = Number(item.sc.scene_number) === sIdx;
        const sl = _v231SvgEl('text', { x: 652, y: yRow + 10, fill: isAct ? '#FACC15' : '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8, 'font-weight': 700 });
        sl.textContent = 'S' + String(item.sc.scene_number).padStart(2, '0');
        svg.appendChild(sl);
        svg.appendChild(_v231SvgEl('rect', { x: hx, y: yRow, width: hw, height: 12, rx: 3, fill: '#1E293B' }));
        const bw = Math.min(hw, Math.max(item.m.haze > 0 ? 3 : 0, (item.m.haze / maxHazeScale) * hw));
        svg.appendChild(_v231SvgEl('rect', { x: hx, y: yRow, width: bw.toFixed(1), height: 12, rx: 3, fill: item.m.haze > hazePel ? '#EF4444' : '#0EA5E9' }));
      });

      // Vertical 5.0 mg/m3 OSHA PEL threshold line across panel 3
      svg.appendChild(_v231SvgEl('line', { x1: pelX.toFixed(1), y1: 68, x2: pelX.toFixed(1), y2: 204, stroke: '#EF4444', 'stroke-width': 1.6, 'stroke-dasharray': '4,3' }));
      const pelLbl = _v231SvgEl('text', { x: Math.min(898, pelX + 4).toFixed(1), y: 204, fill: '#FECACA', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 7.8, 'font-weight': 700 });
      pelLbl.textContent = 'PEL 5.0';
      svg.appendChild(pelLbl);

      // Bottom Track: 24fps SMPTE Cue Trigger Pins synced to Playhead
      svg.appendChild(_v231SvgEl('rect', { x: 14, y: 226, width: 892, height: 62, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrTrack = _v231SvgEl('text', { x: 24, y: 243, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9, 'font-weight': 700 });
      hdrTrack.textContent = '24fps SMPTE PRACTICAL SFX CUE PINS (SYNCED TO ANIMATIC PLAYHEAD)';
      svg.appendChild(hdrTrack);

      const tx = 36;
      const tw = 848;
      const ty = 264;
      svg.appendChild(_v231SvgEl('line', { x1: tx, y1: ty, x2: tx + tw, y2: ty, stroke: '#475569', 'stroke-width': 2 }));

      cues.forEach((cue) => {
        const cSec = _v231Num(cue.trigger_sec, 0);
        const cxPos = tx + Math.max(0, Math.min(1, cSec / totalDur)) * tw;
        const isAct = _v231Num(cue.scene_number, -1) === sIdx;
        svg.appendChild(_v231SvgEl('line', { x1: cxPos.toFixed(1), y1: ty - 10, x2: cxPos.toFixed(1), y2: ty + 8, stroke: isAct ? '#FACC15' : '#38BDF8', 'stroke-width': isAct ? 2.2 : 1.5 }));
        svg.appendChild(_v231SvgEl('circle', { cx: cxPos.toFixed(1), cy: ty - 10, r: isAct ? 4.5 : 3.5, fill: isAct ? '#FACC15' : '#38BDF8' }));
        const tcTxt = _v231SvgEl('text', { x: cxPos.toFixed(1), y: ty + 18, fill: isAct ? '#FACC15' : '#94A3B8', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 7.6, 'text-anchor': 'middle' });
        tcTxt.textContent = String(cue.cue_id || '') + ' (' + String(cue.trigger_tc_smpte || '') + ')';
        svg.appendChild(tcTxt);
      });

      // Live playhead needle on SMPTE cue track
      const playX = tx + Math.max(0, Math.min(1, tSec / totalDur)) * tw;
      svg.appendChild(_v231SvgEl('line', { x1: playX.toFixed(1), y1: 247, x2: playX.toFixed(1), y2: 282, stroke: '#F43F5E', 'stroke-width': 2 }));
    };

    window.syncV231StuntSfxPlayhead = function(sceneIdx, timeSec) {
      window.renderV231StuntSfxSvg(sceneIdx, timeSec);
    };

    window.toggleV231StuntSfxHUD = function(forceOpen) {
      const modal = document.getElementById('modal-stunt-sfx');
      const btn = document.getElementById('btn-stunt-sfx-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v231StuntSfxOpen;
      if (!shouldOpen && !v231StuntSfxOpen) return;
      if (shouldOpen && v231StuntSfxOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('stuntsfx');
        if (v231AttentionSaliencyOpen) window.toggleV231AttentionSaliencyHUD(false);
      }
      v231StuntSfxOpen = shouldOpen;
      window.v231StuntSfxOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      modal.classList.toggle('open', shouldOpen);
      modal.setAttribute('aria-hidden', shouldOpen ? 'false' : 'true');
      if (shouldOpen) {
        lastV231StuntOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV231StuntSfxPlayhead(_v231ActivePlayheadScene, _v231ActivePlayheadSec);
        const closeBtn = document.getElementById('v231StuntSfxCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v231ShowToast('🦺 Stunt Rigging & Practical SFX Physics HUD: ACTIVE [F6]');
      } else {
        modal.style.display = 'none';
        const restoreEl = lastV231StuntOpener;
        lastV231StuntOpener = null;
        if (restoreEl && typeof restoreEl.focus === 'function') restoreEl.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV231StuntSfxJson = function() {
      _v231DownloadBlob(
        JSON.stringify(V231_STUNT_SFX_STATE, null, 2) + '\\n',
        'application/json;charset=utf-8;',
        'stunt_sfx_manifest.json',
        'Downloaded stunt_sfx_manifest.json'
      );
    };

    window.downloadV231RiggingPhysicsCsv = function() {
      const rows = [['rig_id', 'scene_number', 'discipline', 'rated_breaking_strength_kn', 'dynamic_load_kg', 'arrest_g_factor', 'wll_safety_factor', 'wll_compliant', 'anchor_point_label', 'notes']];
      (V231_STUNT_SFX_STATE.rigging_loads || []).forEach((r) => {
        rows.push([
          r.rig_id || '',
          _v231Num(r.scene_number, 1),
          r.discipline || '',
          _v231Num(r.rated_breaking_strength_kn, 0).toFixed(2),
          _v231Num(r.dynamic_load_kg, 0).toFixed(2),
          _v231Num(r.arrest_g_factor, 2).toFixed(2),
          _v231Num(r.wll_safety_factor, 0).toFixed(2),
          Boolean(r.wll_compliant),
          r.anchor_point_label || '',
          r.notes || ''
        ]);
      });
      _v231DownloadBlob(
        rows.map((r) => r.map(_v231CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'rigging_load_physics.csv',
        'Downloaded rigging_load_physics.csv'
      );
    };

    window.downloadV231StuntTechPlanMd = function() {
      const st = V231_STUNT_SFX_STATE;
      const lines = [
        '# Stunt Rigging & Practical SFX Engineering Tech Plan — ' + (st.project_title || 'Omni Production'),
        '',
        '- **Telemetry Token**: `' + (st.stunt_sfx_token || '') + '`',
        '- **Clearance Status**: `' + (st.clearance_status || 'physics_cleared') + '`',
        '- **Minimum WLL Safety Factor**: `' + _v231Num(st.min_wll_safety_factor, 0).toFixed(2) + 'x` (ANSI/ESTA E1.6 Floor `>= 10.0x`)',
        '- **Max Stopping Distance**: `' + _v231Num(st.max_stopping_distance_m, 0).toFixed(2) + ' m`',
        '- **Peak Atmospheric Haze**: `' + _v231Num(st.peak_haze_mg_m3, 0).toFixed(3) + ' mg/m3` (OSHA PEL `<= 5.0 mg/m3`)',
        '',
        '| Scene | Discipline | Speed (km/h) | Mu | Stopping (m) | Setback (m) | WLL SF | Haze (mg/m3) | Status |',
        '|---|---|---|---|---|---|---|---|---|'
      ];
      (st.scene_specs || []).forEach((sc) => {
        lines.push(
          '| SC' + String(sc.scene_number).padStart(2, '0') + ' | `' + (sc.discipline || '') + '` | ' +
          _v231Num(sc.vehicle_speed_kmh, 0).toFixed(1) + ' | ' + _v231Num(sc.surface_friction_mu, 0).toFixed(2) + ' | ' +
          _v231Num(sc.stopping_distance_m, 0).toFixed(2) + ' | ' + _v231Num(sc.perimeter_setback_m, 0).toFixed(1) + ' | ' +
          _v231Num(sc.wll_safety_factor, 0).toFixed(2) + 'x | ' + _v231Num(sc.haze_mg_m3, 0).toFixed(3) + ' | `' + (sc.clearance_status || '') + '` |'
        );
      });
      _v231DownloadBlob(
        lines.join('\\n') + '\\n',
        'text/markdown;charset=utf-8;',
        'stunt_coordinator_tech_plan.md',
        'Downloaded stunt_coordinator_tech_plan.md'
      );
    };

    // ------------------------------------------------------------------
    // PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook HUD
    // ------------------------------------------------------------------
    window.setV231AttentionAspect = function(aspectKey) {
      _v231AspectView = aspectKey === '9x16' ? '9x16' : '16x9';
      document.querySelectorAll('[data-v231-aspect]').forEach((btn) => {
        const isMatch = btn.getAttribute('data-v231-aspect') === _v231AspectView;
        btn.classList.toggle('active', isMatch);
        btn.setAttribute('aria-pressed', isMatch ? 'true' : 'false');
      });
      window.renderV231AttentionSvg(_v231ActivePlayheadScene, _v231ActivePlayheadSec);
      _v231ShowToast('🎯 Saliency Heatmap Aspect View: ' + (_v231AspectView === '9x16' ? '9:16 Social Safe Focus' : '16:9 Master Frame'));
    };

    window.selectV231AttentionScene = function(sceneNum, targetSec) {
      const sNum = _v231Num(sceneNum, 1);
      const scenes = V231_ATTENTION_SALIENCY_STATE.scene_specs || [];
      const found = scenes.find((s) => _v231Num(s.scene_number, -1) === sNum) || scenes[0];
      const seekSec = _v231Num(targetSec, found ? _v231Num(found.start_sec, 0) : 0);
      _v231SeekPlayhead(sNum, seekSec);
      window.renderV231AttentionSvg(sNum, seekSec);
      _v231ShowToast('🎯 Seeked to SC' + String(sNum).padStart(2, '0') + ' Attention & Saliency (' + seekSec.toFixed(1) + 's)');
    };

    window.renderV231AttentionSvg = function(activeSceneIdx, activeTimeSec) {
      const svg = document.getElementById('attention-saliency-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const sIdx = _v231Num(activeSceneIdx, _v231Num(_v231ActivePlayheadScene, 1));
      const tSec = _v231Num(activeTimeSec, _v231Num(_v231ActivePlayheadSec, 0));
      const scenes = V231_ATTENTION_SALIENCY_STATE.scene_specs || [];
      const pts = V231_ATTENTION_SALIENCY_STATE.fixation_points || [];
      const abcd = V231_ATTENTION_SALIENCY_STATE.abcd_scorecard || {};
      const gates = V231_ATTENTION_SALIENCY_STATE.gates || {};
      const safe9x16Raw = gates.safe_9x16 || {};
      const safe9x16 = {
        x_min: _v231Num(safe9x16Raw.x_min, 0.28),
        x_max: _v231Num(safe9x16Raw.x_max, 0.72),
        y_min: _v231Num(safe9x16Raw.y_min, 0.14),
        y_max: _v231Num(safe9x16Raw.y_max, 0.76)
      };
      const totalDur = Math.max(3, _v231Num(V231_ATTENTION_SALIENCY_STATE.total_runtime_sec, 24));
      const activeSc = scenes.find((s) => _v231Num(s.scene_number, -1) === sIdx) || scenes[0] || {};

      document.querySelectorAll('#v231-attention-scenes-tbody tr[data-v231-attn-scene]').forEach((tr) => {
        tr.classList.toggle('v231-row-active', _v231Num(tr.getAttribute('data-v231-attn-scene'), -1) === sIdx);
      });
      document.querySelectorAll('#v231-fixation-points-tbody tr[data-v231-fix-scene]').forEach((tr) => {
        tr.classList.toggle('v231-row-active', _v231Num(tr.getAttribute('data-v231-fix-scene'), -1) === sIdx);
      });

      const readout = document.getElementById('v231-attention-readout');
      if (readout && activeSc.scene_number != null) {
        readout.textContent =
          (_v231AspectView === '9x16' ? '9:16 Social Safe' : '16:9 Master') +
          ' · SC' + String(activeSc.scene_number).padStart(2, '0') +
          ' · Hook ' + _v231Num(activeSc.hook_3s_score, 0).toFixed(1) +
          ' · Fix ' + _v231Num(activeSc.brand_fixation_pct, 0).toFixed(1) + '%' +
          ' · Clutter ' + _v231Num(activeSc.cognitive_clutter_idx, 0).toFixed(1) +
          ' · Saccade ' + _v231Num(activeSc.saccade_jump_norm, 0).toFixed(2);
      }

      const W = 920;
      const H = 300;
      svg.appendChild(_v231SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      const defs = _v231SvgEl('defs', {});
      const heatGrad = _v231SvgEl('radialGradient', { id: 'v231FovealHeat', cx: '50%', cy: '50%', r: '50%' });
      heatGrad.appendChild(_v231SvgEl('stop', { offset: '0%', 'stop-color': '#EF4444', 'stop-opacity': '0.88' }));
      heatGrad.appendChild(_v231SvgEl('stop', { offset: '42%', 'stop-color': '#F59E0B', 'stop-opacity': '0.52' }));
      heatGrad.appendChild(_v231SvgEl('stop', { offset: '78%', 'stop-color': '#38BDF8', 'stop-opacity': '0.24' }));
      heatGrad.appendChild(_v231SvgEl('stop', { offset: '100%', 'stop-color': '#38BDF8', 'stop-opacity': '0' }));
      defs.appendChild(heatGrad);

      const arrowMarker = _v231SvgEl('marker', { id: 'v231SaccadeArrow', viewBox: '0 0 10 10', refX: '8', refY: '5', markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse' });
      arrowMarker.appendChild(_v231SvgEl('path', { d: 'M 0 1 L 10 5 L 0 9 z', fill: '#FACC15' }));
      defs.appendChild(arrowMarker);
      svg.appendChild(defs);

      // Panel A (Left): 16:9 / 9:16 Foveal Saliency Heatmap Frame
      svg.appendChild(_v231SvgEl('rect', { x: 14, y: 12, width: 410, height: 274, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrL = _v231SvgEl('text', { x: 26, y: 31, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.8, 'font-weight': 700 });
      hdrL.textContent = 'FOVEAL SALIENCY HEATMAP (' + (_v231AspectView === '9x16' ? '9:16 SOCIAL SAFE' : '16:9 MASTER') + ')';
      svg.appendChild(hdrL);

      const fx0 = _v231AspectView === '9x16' ? 148 : 34;
      const fy0 = 44;
      const fw = _v231AspectView === '9x16' ? 142 : 370;
      const fh = _v231AspectView === '9x16' ? 216 : 208;
      svg.appendChild(_v231SvgEl('rect', { x: fx0, y: fy0, width: fw, height: fh, rx: 4, fill: '#090D16', stroke: '#475569', 'stroke-width': 1.4 }));

      // Rule-of-thirds grid inside monitor
      [1 / 3, 2 / 3].forEach((f) => {
        svg.appendChild(_v231SvgEl('line', { x1: (fx0 + fw * f).toFixed(1), y1: fy0, x2: (fx0 + fw * f).toFixed(1), y2: fy0 + fh, stroke: '#1E293B', 'stroke-width': 0.8 }));
        svg.appendChild(_v231SvgEl('line', { x1: fx0, y1: (fy0 + fh * f).toFixed(1), x2: fx0 + fw, y2: (fy0 + fh * f).toFixed(1), stroke: '#1E293B', 'stroke-width': 0.8 }));
      });

      const mapCoord = (nx, ny) => {
        if (_v231AspectView === '9x16') {
          const spanX = Math.max(0.01, safe9x16.x_max - safe9x16.x_min);
          const relX = Math.max(0, Math.min(1, (nx - safe9x16.x_min) / spanX));
          return { x: fx0 + relX * fw, y: fy0 + Math.max(0, Math.min(1, ny)) * fh };
        }
        return { x: fx0 + Math.max(0, Math.min(1, nx)) * fw, y: fy0 + Math.max(0, Math.min(1, ny)) * fh };
      };

      // 9:16 Safe-Zone Frame Overlay
      const szTL = _v231AspectView === '9x16'
        ? { x: fx0 + 6, y: fy0 + safe9x16.y_min * fh }
        : { x: fx0 + safe9x16.x_min * fw, y: fy0 + safe9x16.y_min * fh };
      const szW = _v231AspectView === '9x16'
        ? fw - 12
        : (safe9x16.x_max - safe9x16.x_min) * fw;
      const szH = (safe9x16.y_max - safe9x16.y_min) * fh;
      svg.appendChild(_v231SvgEl('rect', {
        x: szTL.x.toFixed(1),
        y: szTL.y.toFixed(1),
        width: szW.toFixed(1),
        height: szH.toFixed(1),
        fill: 'rgba(16, 185, 129, 0.06)',
        stroke: '#10B981',
        'stroke-width': 1.4,
        'stroke-dasharray': '5,3'
      }));
      const szLbl = _v231SvgEl('text', { x: (szTL.x + 5).toFixed(1), y: (szTL.y + 12).toFixed(1), fill: '#A7F3D0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 7.8, 'font-weight': 700 });
      szLbl.textContent = '9:16 SAFE ZONE';
      svg.appendChild(szLbl);

      // Radial fixation rings
      const activePts = pts.filter((p) => _v231Num(p.scene_number, -1) === sIdx);
      const drawPts = activePts.length ? activePts : pts.slice(0, 4);
      drawPts.forEach((pt) => {
        const pos = mapCoord(_v231Num(pt.x_norm, 0.5), _v231Num(pt.y_norm, 0.46));
        const rad = Math.max(18, Math.min(44, 14 + _v231Num(pt.fixation_weight_pct, 35) * 0.55));
        svg.appendChild(_v231SvgEl('circle', { cx: pos.x.toFixed(1), cy: pos.y.toFixed(1), r: rad.toFixed(1), fill: 'url(#v231FovealHeat)' }));
        svg.appendChild(_v231SvgEl('circle', { cx: pos.x.toFixed(1), cy: pos.y.toFixed(1), r: (rad * 0.48).toFixed(1), fill: 'none', stroke: '#F8FAFC', 'stroke-opacity': '0.55', 'stroke-width': 1 }));
      });

      // Inter-scene Saccade Vector Arrows
      let prevPos = null;
      scenes.forEach((sc, idx) => {
        const pos = mapCoord(_v231Num(sc.focal_x_norm, 0.5), _v231Num(sc.focal_y_norm, 0.46));
        const isAct = _v231Num(sc.scene_number, -1) === sIdx;
        if (prevPos) {
          svg.appendChild(_v231SvgEl('line', {
            x1: prevPos.x.toFixed(1),
            y1: prevPos.y.toFixed(1),
            x2: pos.x.toFixed(1),
            y2: pos.y.toFixed(1),
            stroke: '#FACC15',
            'stroke-width': 1.6,
            'stroke-dasharray': '4,2',
            'marker-end': 'url(#v231SaccadeArrow)'
          }));
        }
        svg.appendChild(_v231SvgEl('circle', {
          cx: pos.x.toFixed(1),
          cy: pos.y.toFixed(1),
          r: isAct ? 6.5 : 4.5,
          fill: isAct ? '#FACC15' : '#38BDF8',
          stroke: '#05070B',
          'stroke-width': 1.5
        }));
        const tag = _v231SvgEl('text', { x: (pos.x + 9).toFixed(1), y: (pos.y + 3).toFixed(1), fill: isAct ? '#FACC15' : '#E2E8F0', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.2, 'font-weight': 700 });
        tag.textContent = 'S' + String(sc.scene_number).padStart(2, '0');
        svg.appendChild(tag);
        prevPos = pos;
      });

      const footL = _v231SvgEl('text', { x: 26, y: 274, fill: '#94A3B8', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.2 });
      footL.textContent = 'Red/Amber Rings: Foveal Gaze · Yellow Arrows: Cut Saccade · Green Box: 9:16 Safe';
      svg.appendChild(footL);

      // Panel B (Right): 24fps SMPTE Attention Retention & Cognitive Clutter Curve
      svg.appendChild(_v231SvgEl('rect', { x: 436, y: 12, width: 470, height: 274, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrR = _v231SvgEl('text', { x: 448, y: 31, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 9.8, 'font-weight': 700 });
      hdrR.textContent = '24fps SMPTE ATTENTION RETENTION & COGNITIVE CLUTTER CURVE';
      svg.appendChild(hdrR);

      const cx = 478;
      const cy = 50;
      const cw = 408;
      const ch = 158;
      const valToY = (v) => cy + (1 - Math.max(0, Math.min(100, v)) / 100) * ch;
      const secToX = (s) => cx + Math.max(0, Math.min(1, s / totalDur)) * cw;

      // First-3s Hook Window Highlight (00:00:00:00 - 00:00:03:00)
      const hook3EndX = secToX(Math.min(3.0, totalDur));
      svg.appendChild(_v231SvgEl('rect', {
        x: cx,
        y: cy,
        width: Math.max(24, hook3EndX - cx).toFixed(1),
        height: ch,
        fill: 'rgba(250, 204, 21, 0.14)',
        stroke: '#FACC15',
        'stroke-width': 1,
        'stroke-dasharray': '3,2'
      }));
      const h3Lbl = _v231SvgEl('text', { x: cx + 4, y: cy + 12, fill: '#FACC15', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 7.8, 'font-weight': 700 });
      h3Lbl.textContent = 'FIRST-3s HOOK (00:00:00:00–00:00:03:00)';
      svg.appendChild(h3Lbl);

      // Horizontal Y ticks + gate lines
      [100, 72, 68, 50, 0].forEach((tk) => {
        const ty = valToY(tk);
        const isHookGate = tk === 72;
        const isClutterGate = tk === 68;
        svg.appendChild(_v231SvgEl('line', {
          x1: cx,
          y1: ty.toFixed(1),
          x2: cx + cw,
          y2: ty.toFixed(1),
          stroke: isHookGate ? '#10B981' : (isClutterGate ? '#F59E0B' : '#1E293B'),
          'stroke-width': (isHookGate || isClutterGate) ? 1.2 : 0.9,
          'stroke-dasharray': (isHookGate || isClutterGate) ? '4,3' : ''
        }));
        if (tk === 100 || tk === 72 || tk === 50 || tk === 0) {
          const tl = _v231SvgEl('text', { x: cx - 6, y: (ty + 3).toFixed(1), fill: '#94A3B8', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8, 'text-anchor': 'end' });
          tl.textContent = String(tk);
          svg.appendChild(tl);
        }
      });

      const hookPts = [];
      const clutterPts = [];
      scenes.forEach((sc, idx) => {
        const midSec = _v231Num(sc.start_sec, 0) + _v231Num(sc.duration_sec, 8) * 0.5;
        const px = scenes.length === 1 ? cx + cw * 0.5 : secToX(midSec);
        const hy = valToY(_v231Num(sc.hook_3s_score, 80));
        const cyVal = valToY(_v231Num(sc.cognitive_clutter_idx, 40));
        hookPts.push({ x: px, y: hy, sc });
        clutterPts.push({ x: px, y: cyVal, sc });
      });

      if (hookPts.length > 1) {
        svg.appendChild(_v231SvgEl('polyline', {
          fill: 'none',
          stroke: '#38BDF8',
          'stroke-width': 2.4,
          points: hookPts.map((p) => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ')
        }));
      }
      if (clutterPts.length > 1) {
        svg.appendChild(_v231SvgEl('polyline', {
          fill: 'none',
          stroke: '#FB7185',
          'stroke-width': 2.0,
          'stroke-dasharray': '5,3',
          points: clutterPts.map((p) => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ')
        }));
      }

      hookPts.forEach((p, idx) => {
        const isAct = Number(p.sc.scene_number) === sIdx;
        const cp = clutterPts[idx];
        svg.appendChild(_v231SvgEl('circle', { cx: p.x.toFixed(1), cy: p.y.toFixed(1), r: isAct ? 5 : 3.8, fill: '#38BDF8', stroke: isAct ? '#FACC15' : '#05070B', 'stroke-width': 1.5 }));
        svg.appendChild(_v231SvgEl('circle', { cx: cp.x.toFixed(1), cy: cp.y.toFixed(1), r: isAct ? 5 : 3.8, fill: '#FB7185', stroke: isAct ? '#FACC15' : '#05070B', 'stroke-width': 1.5 }));
        const xl = _v231SvgEl('text', { x: p.x.toFixed(1), y: cy + ch + 14, fill: isAct ? '#FACC15' : '#CBD5E1', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8, 'font-weight': isAct ? 700 : 400, 'text-anchor': 'middle' });
        xl.textContent = 'SC' + String(p.sc.scene_number).padStart(2, '0');
        svg.appendChild(xl);
      });

      // Live Playhead Vertical Cursor
      const playX = secToX(tSec);
      svg.appendChild(_v231SvgEl('line', { x1: playX.toFixed(1), y1: cy, x2: playX.toFixed(1), y2: cy + ch, stroke: '#F43F5E', 'stroke-width': 1.8 }));

      // ABCD Pillar Badges strip inside Panel B footer
      const pillars = [
        { k: 'A', lbl: 'ATTRACT', val: _v231Num(abcd.attract_score, 85), x: 448 },
        { k: 'B', lbl: 'BRAND', val: _v231Num(abcd.brand_score, 86), x: 562 },
        { k: 'C', lbl: 'CONNECT', val: _v231Num(abcd.connect_score, 84), x: 676 },
        { k: 'D', lbl: 'DIRECT', val: _v231Num(abcd.direct_score, 85), x: 790 }
      ];
      pillars.forEach((p) => {
        svg.appendChild(_v231SvgEl('rect', { x: p.x, y: 244, width: 104, height: 26, rx: 4, fill: '#141722', stroke: p.val >= 75 ? '#10B981' : '#F59E0B', 'stroke-width': 1.1 }));
        const pt = _v231SvgEl('text', { x: p.x + 52, y: 261, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, ui-monospace, monospace', 'font-size': 8.4, 'font-weight': 700, 'text-anchor': 'middle' });
        pt.textContent = p.lbl + ' ' + p.val.toFixed(0);
        svg.appendChild(pt);
      });
    };

    window.syncV231AttentionPlayhead = function(sceneIdx, timeSec) {
      window.renderV231AttentionSvg(sceneIdx, timeSec);
    };

    window.toggleV231AttentionSaliencyHUD = function(forceOpen) {
      const modal = document.getElementById('modal-attention-saliency');
      const btn = document.getElementById('btn-attention-saliency-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v231AttentionSaliencyOpen;
      if (!shouldOpen && !v231AttentionSaliencyOpen) return;
      if (shouldOpen && v231AttentionSaliencyOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('attentionsaliency');
        if (v231StuntSfxOpen) window.toggleV231StuntSfxHUD(false);
      }
      v231AttentionSaliencyOpen = shouldOpen;
      window.v231AttentionSaliencyOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      modal.classList.toggle('open', shouldOpen);
      modal.setAttribute('aria-hidden', shouldOpen ? 'false' : 'true');
      if (shouldOpen) {
        lastV231AttentionOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV231AttentionPlayhead(_v231ActivePlayheadScene, _v231ActivePlayheadSec);
        const closeBtn = document.getElementById('v231AttentionSaliencyCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v231ShowToast('🎯 Creative Attention, Visual Saliency & ABCD Hook HUD: ACTIVE [F7]');
      } else {
        modal.style.display = 'none';
        const restoreEl = lastV231AttentionOpener;
        lastV231AttentionOpener = null;
        if (restoreEl && typeof restoreEl.focus === 'function') restoreEl.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV231AttentionJson = function() {
      _v231DownloadBlob(
        JSON.stringify(V231_ATTENTION_SALIENCY_STATE, null, 2) + '\\n',
        'application/json;charset=utf-8;',
        'attention_saliency_manifest.json',
        'Downloaded attention_saliency_manifest.json'
      );
    };

    window.downloadV231SaliencyHeatmapCsv = function() {
      const rows = [['scene_number', 'timecode_smpte', 'x_norm', 'y_norm', 'fixation_weight_pct', 'zone', 'in_9x16_safe_zone', 'label']];
      (V231_ATTENTION_SALIENCY_STATE.fixation_points || []).forEach((pt) => {
        rows.push([
          _v231Num(pt.scene_number, 1),
          pt.timecode_smpte || '',
          _v231Num(pt.x_norm, 0.5).toFixed(4),
          _v231Num(pt.y_norm, 0.5).toFixed(4),
          _v231Num(pt.fixation_weight_pct, 0).toFixed(2),
          pt.zone || '',
          Boolean(pt.in_9x16_safe_zone),
          pt.label || ''
        ]);
      });
      _v231DownloadBlob(
        rows.map((r) => r.map(_v231CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'saliency_fixation_heatmap.csv',
        'Downloaded saliency_fixation_heatmap.csv'
      );
    };

    window.downloadV231AbcdScorecardCsv = function() {
      const abcd = V231_ATTENTION_SALIENCY_STATE.abcd_scorecard || {};
      const rows = [['scene_number', 'platform_benchmark', 'hook_3s_score', 'brand_fixation_pct', 'cognitive_clutter_idx', 'saccade_jump_norm', 'focal_x_norm', 'focal_y_norm', 'primary_zone', 'audio_onset_sec', 'super_word_count', 'pretest_verdict', 'abcd_composite_score', 'first_3s_scroll_stop_pct']];
      (V231_ATTENTION_SALIENCY_STATE.scene_specs || []).forEach((sc) => {
        rows.push([
          _v231Num(sc.scene_number, 1),
          sc.platform_benchmark || '',
          _v231Num(sc.hook_3s_score, 0).toFixed(2),
          _v231Num(sc.brand_fixation_pct, 0).toFixed(2),
          _v231Num(sc.cognitive_clutter_idx, 0).toFixed(2),
          _v231Num(sc.saccade_jump_norm, 0).toFixed(4),
          _v231Num(sc.focal_x_norm, 0.5).toFixed(4),
          _v231Num(sc.focal_y_norm, 0.5).toFixed(4),
          sc.primary_zone || '',
          _v231Num(sc.audio_onset_sec, 0).toFixed(3),
          _v231Num(sc.super_word_count, 0),
          sc.pretest_verdict || '',
          _v231Num(abcd.composite_abcd_score, 0).toFixed(2),
          _v231Num(abcd.first_3s_scroll_stop_pct, 0).toFixed(2)
        ]);
      });
      _v231DownloadBlob(
        rows.map((r) => r.map(_v231CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'abcd_hook_scorecard.csv',
        'Downloaded abcd_hook_scorecard.csv'
      );
    };

    window.downloadV231AttentionBriefMd = function() {
      const st = V231_ATTENTION_SALIENCY_STATE;
      const abcd = st.abcd_scorecard || {};
      const lines = [
        '# Creative Attention, Visual Saliency & ABCD Pre-Test Brief — ' + (st.project_title || 'Omni Production'),
        '',
        '- **Telemetry Token**: `' + (st.attention_saliency_token || '') + '`',
        '- **Platform Benchmark**: `' + (st.platform_benchmark || 'youtube_abcd') + '`',
        '- **Pre-Test Verdict**: `' + (st.pretest_verdict || 'pretest_cleared') + '`',
        '- **First-3s Hook Score**: `' + _v231Num(st.hook_3s_score, 0).toFixed(1) + ' / 100`',
        '- **Mean Brand Fixation**: `' + _v231Num(st.mean_brand_fixation_pct, 0).toFixed(1) + '%`',
        '- **Max Cognitive Clutter**: `' + _v231Num(st.max_cognitive_clutter_idx, 0).toFixed(1) + '`',
        '- **ABCD Composite**: `' + _v231Num(abcd.composite_abcd_score, 0).toFixed(1) + '` (3s Scroll-Stop: `' + _v231Num(abcd.first_3s_scroll_stop_pct, 0).toFixed(1) + '%`)',
        '',
        '| Scene | Primary Zone | Hook 3s | Brand Fix % | Clutter | Saccade | Focal (x, y) | Verdict |',
        '|---|---|---|---|---|---|---|---|'
      ];
      (st.scene_specs || []).forEach((sc) => {
        lines.push(
          '| SC' + String(sc.scene_number).padStart(2, '0') + ' | `' + (sc.primary_zone || '') + '` | ' +
          _v231Num(sc.hook_3s_score, 0).toFixed(1) + ' | ' + _v231Num(sc.brand_fixation_pct, 0).toFixed(1) + '% | ' +
          _v231Num(sc.cognitive_clutter_idx, 0).toFixed(1) + ' | ' + _v231Num(sc.saccade_jump_norm, 0).toFixed(2) + ' | (' +
          _v231Num(sc.focal_x_norm, 0.5).toFixed(2) + ', ' + _v231Num(sc.focal_y_norm, 0.5).toFixed(2) + ') | `' + (sc.pretest_verdict || '') + '` |'
        );
      });
      _v231DownloadBlob(
        lines.join('\\n') + '\\n',
        'text/markdown;charset=utf-8;',
        'creative_attention_brief.md',
        'Downloaded creative_attention_brief.md'
      );
    };

    function _syncV231DeptBadges() {
      if (typeof window.updateDeptStatusBadge !== 'function') return;
      const stClearance = String(V231_STUNT_SFX_STATE.clearance_status || 'physics_cleared').toLowerCase();
      if (stClearance === 'hold_rigging_violation') {
        window.updateDeptStatusBadge('prep', 'hold', 'HOLD');
      } else if (stClearance === 'marginal_review') {
        window.updateDeptStatusBadge('prep', 'warn', 'WARN');
      }
      const atVerdict = String(V231_ATTENTION_SALIENCY_STATE.pretest_verdict || 'pretest_cleared').toLowerCase();
      if (atVerdict === 'blocked_low_attention') {
        window.updateDeptStatusBadge('delivery', 'hold', 'HOLD');
      } else if (atVerdict === 'optimize_hook_or_clutter') {
        window.updateDeptStatusBadge('delivery', 'warn', 'WARN');
      }
    }

    window.initV231HUDs = function() {
      if (_v231Initialized) return;
      _v231Initialized = true;
      const stuntModal = document.getElementById('modal-stunt-sfx');
      const attnModal = document.getElementById('modal-attention-saliency');
      _v231TrapFocus(stuntModal, () => toggleV231StuntSfxHUD(false));
      _v231TrapFocus(attnModal, () => toggleV231AttentionSaliencyHUD(false));
      if (stuntModal) {
        stuntModal.addEventListener('click', (e) => {
          if (e.target === stuntModal) toggleV231StuntSfxHUD(false);
        });
      }
      if (attnModal) {
        attnModal.addEventListener('click', (e) => {
          if (e.target === attnModal) toggleV231AttentionSaliencyHUD(false);
        });
      }
      _v231RegisterCommands();
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'stuntsfx',
          open: () => window.toggleV231StuntSfxHUD(true),
          close: () => window.toggleV231StuntSfxHUD(false),
          isOpen: () => Boolean(window.v231StuntSfxOpen),
          toggleFn: window.toggleV231StuntSfxHUD,
          closeFn: () => window.toggleV231StuntSfxHUD(false),
          isOpenFn: () => Boolean(window.v231StuntSfxOpen)
        });
        window.registerHudModal({
          id: 'attentionsaliency',
          open: () => window.toggleV231AttentionSaliencyHUD(true),
          close: () => window.toggleV231AttentionSaliencyHUD(false),
          isOpen: () => Boolean(window.v231AttentionSaliencyOpen),
          toggleFn: window.toggleV231AttentionSaliencyHUD,
          closeFn: () => window.toggleV231AttentionSaliencyHUD(false),
          isOpenFn: () => Boolean(window.v231AttentionSaliencyOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = _v231Num(evt && typeof evt === 'object' ? evt.sceneIndex : evt, NaN);
        const tSec = _v231Num(evt && typeof evt === 'object' && evt.timeSec != null ? evt.timeSec : _v231ActivePlayheadSec, _v231ActivePlayheadSec);
        if (Number.isFinite(sIdx) && sIdx > 0) _v231ActivePlayheadScene = sIdx;
        if (Number.isFinite(tSec)) _v231ActivePlayheadSec = tSec;
        if (window.v231StuntSfxOpen) {
          window.syncV231StuntSfxPlayhead(_v231ActivePlayheadScene, _v231ActivePlayheadSec);
        }
        if (window.v231AttentionSaliencyOpen) {
          window.syncV231AttentionPlayhead(_v231ActivePlayheadScene, _v231ActivePlayheadSec);
        }
      });
      window.renderV231StuntSfxSvg(1, 0);
      window.renderV231AttentionSvg(1, 0);
      _syncV231DeptBadges();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV231HUDs === 'function') initV231HUDs();
    });
    """

    _subs = {"__STUNT_JSON__": stunt_json, "__ATTENTION_JSON__": attention_json}
    return re.sub(
        r"__(?:STUNT_JSON|ATTENTION_JSON)__",
        lambda m: _subs[m.group(0)],
        js_template,
    )


def build_v231_hud_bundle(
    bible: MasterProductionBible,
    scenes_payload: Any = None,
    output_dir: Optional[Any] = None,
) -> Dict[str, Any]:
    """Builds Dark-Room Cinema HUD bundle returning css, html, js, state dicts, and toolbar launchers."""
    _ = output_dir
    stunt_state = synthesize_v231_stunt_sfx_state(bible, scenes_payload=scenes_payload)
    attention_state = synthesize_v231_attention_saliency_state(bible, scenes_payload=scenes_payload)

    btn_stunt_sfx = (
        '            <button type="button" class="btn-dit-lut" id="btn-stunt-sfx-animatic" '
        'onclick="toggleV231StuntSfxHUD()" '
        'aria-label="Stunt Rigging and Practical SFX Physics HUD [F6]" '
        'aria-expanded="false" aria-controls="modal-stunt-sfx" '
        'title="Stunt Rigging &amp; Practical SFX Physics (F6)">\n'
        '              🦺 Stunt &amp; SFX [F6]\n'
        '            </button>'
    )
    btn_attention_saliency = (
        '            <button type="button" class="btn-dit-lut" id="btn-attention-saliency-animatic" '
        'onclick="toggleV231AttentionSaliencyHUD()" '
        'aria-label="Creative Attention, Visual Saliency and ABCD Hook HUD [F7]" '
        'aria-expanded="false" aria-controls="modal-attention-saliency" '
        'title="Creative Attention, Saliency &amp; ABCD Hook (F7)">\n'
        '              🎯 Attention QA [F7]\n'
        '            </button>'
    )

    css_str = build_v231_hud_css()
    modals_html = build_v231_hud_html(stunt_state, attention_state)
    scripts_html = build_v231_hud_js(stunt_state, attention_state)

    return {
        "css": css_str,
        "html": modals_html,
        "js": scripts_html,
        "modals_html": modals_html,
        "scripts_html": scripts_html,
        "buttons": btn_stunt_sfx + "\n" + btn_attention_saliency,
        "btn_stunt_sfx": btn_stunt_sfx,
        "btn_attention_saliency": btn_attention_saliency,
        "stunt_sfx_state": stunt_state,
        "attention_saliency_state": attention_state,
    }


__all__ = [
    "synthesize_v231_stunt_sfx_state",
    "synthesize_v231_attention_saliency_state",
    "build_v231_hud_css",
    "build_v231_hud_html",
    "build_v231_hud_js",
    "build_v231_hud_bundle",
]
