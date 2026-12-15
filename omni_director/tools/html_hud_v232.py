"""Modular Dark-Room Cinema HUD Components (PM-FEAT-063 & PM-FEAT-064).

Provides Python 3.11+ builders for:
1. PM-FEAT-063: Nano Banana Layer-Split & Parallax Studio (#modal-storyboard-layers, [F3] hotkey)
2. PM-FEAT-064: Post-Production Critical-Path CPM & Suite Calendar (#modal-post-schedule-cpm, [F10] hotkey)
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional

from omni_director.schemas import AlphaMatteModeEnum, MasterProductionBible, __version__
from omni_director.tools.post_schedule_cpm import (
    MIN_SAFE_BUFFER_HOURS,
    compile_post_schedule_manifest,
)
from omni_director.tools.storyboard_layer_split import (
    DEFAULT_IMAGE_MODEL_REF,
    MAX_HALO_BLEED_PCT,
    MAX_PARALLAX_MODE_A_PCT,
    MAX_PARALLAX_MODE_B_PCT,
    MIN_ALPHA_INTEGRITY_SCORE,
    SAFE_9X16_X_MAX,
    SAFE_9X16_X_MIN,
    SAFE_9X16_Y_MAX,
    SAFE_9X16_Y_MIN,
    compile_storyboard_layers_manifest,
)

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$")

_LAYER_ROLE_COLORS: Dict[str, str] = {
    "sky_backdrop": "#38BDF8",
    "environment_cleanplate": "#818CF8",
    "hero_subject_cutout": "#F59E0B",
    "hero_sku_prop_cutout": "#10B981",
    "atmosphere_gfx_foreground": "#F472B6",
}

_VALID_ALPHA_MODES = {m.value for m in AlphaMatteModeEnum}
_ROLE_DEFAULT_ALPHA_MODE: Dict[str, str] = {
    "sky_backdrop": AlphaMatteModeEnum.OPAQUE_PLATE.value,
    "environment_cleanplate": AlphaMatteModeEnum.LUMA_KEY_CLEANPLATE.value,
    "hero_subject_cutout": AlphaMatteModeEnum.STRAIGHT_UNPREMULTIPLIED.value,
    "hero_sku_prop_cutout": AlphaMatteModeEnum.PREMULTIPLIED_LINEAR.value,
    "atmosphere_gfx_foreground": AlphaMatteModeEnum.PREMULTIPLIED_LINEAR.value,
}


def _sanitize_hex_color(value: Any, fallback: str = "#38BDF8") -> str:
    """Validates CSS hex color against ^#[0-9a-fA-F]{3,8}$ to prevent injection."""
    raw = str(value or "").strip()
    return raw if _HEX_COLOR_RE.match(raw) else fallback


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
    """Serializes JSON safely for embedding inside HTML <script> blocks."""
    serialized = json.dumps(_sanitize_json_value(payload), allow_nan=False)
    return (
        serialized.replace("</", r"<\/")
        .replace("<!--", r"<\!--")
        .replace("-->", r"--\>")
        .replace("\u2028", r"\u2028")
        .replace("\u2029", r"\u2029")
    )


def _to_plain(obj: Any) -> Any:
    """Converts Pydantic models, enums, or nested objects into JSON-safe structures."""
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
    if isinstance(value, bool) or value is None:
        return fallback
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return fallback if (math.isnan(value) or math.isinf(value)) else int(value)
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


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


def _build_scene_timings(bible: Any, scenes_payload: Any = None) -> Dict[int, Dict[str, Any]]:
    raw_scenes = _to_plain(scenes_payload) if scenes_payload else _to_plain(_get_field(bible, "scenes", []) or [])
    if not isinstance(raw_scenes, list):
        raw_scenes = []
    timings: Dict[int, Dict[str, Any]] = {}
    cursor = 0.0
    for idx, sc in enumerate(raw_scenes):
        if not isinstance(sc, dict):
            continue
        s_num = _safe_int(sc.get("scene_index"), idx + 1)
        dur = _parse_scene_duration_sec(sc, 8.0)
        timings[s_num] = {
            "scene_title": str(sc.get("scene_title") or f"Scene {s_num}"),
            "start_sec": round(cursor, 2),
            "end_sec": round(cursor + dur, 2),
            "duration_sec": round(dur, 2),
        }
        cursor += dur
    return timings


def _extract_palette_hexes(bible: Any) -> List[str]:
    raw_pal = _to_plain(_get_field(bible, "color_palette", []) or [])
    colors: List[str] = []
    if isinstance(raw_pal, list):
        for item in raw_pal:
            hex_val = item.get("hex") if isinstance(item, dict) else item
            cleaned = _sanitize_hex_color(hex_val, "")
            if cleaned:
                colors.append(cleaned)
    return colors or ["#0B1020", "#1E293B", "#38BDF8", "#F59E0B", "#E2E8F0"]


def synthesize_v232_storyboard_layers_state(
    bible: Any,
    scenes_payload: Any = None,
) -> Dict[str, Any]:
    """Extracts or compiles PM-FEAT-063 Multi-Layer Storyboard & Z-Plane Parallax state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    timings = _build_scene_timings(bible, scenes_payload)
    palette = _extract_palette_hexes(bible)

    existing = _get_field(bible, "master_storyboard_layers", None)
    plain = _to_plain(existing) if existing is not None else None
    if not isinstance(plain, dict) or not plain.get("scene_specs"):
        try:
            compiled = compile_storyboard_layers_manifest(bible)
            plain = _to_plain(compiled)
        except Exception:
            plain = {}

    if not isinstance(plain, dict):
        plain = {}

    storytelling_mode = str(plain.get("storytelling_mode") or "mode_a")
    max_parallax_limit = (
        MAX_PARALLAX_MODE_B_PCT if "mode_b" in storytelling_mode.lower() else MAX_PARALLAX_MODE_A_PCT
    )

    scene_specs_norm: List[Dict[str, Any]] = []
    for idx, sc in enumerate(plain.get("scene_specs") or []):
        if not isinstance(sc, dict):
            continue
        s_num = _safe_int(sc.get("scene_number"), idx + 1)
        t_info = timings.get(s_num, {})
        layers_norm: List[Dict[str, Any]] = []
        for l_idx, ly in enumerate(sc.get("layers") or []):
            if not isinstance(ly, dict):
                continue
            role = str(ly.get("role") or "environment_cleanplate")
            accent = _sanitize_hex_color(
                _LAYER_ROLE_COLORS.get(role, palette[l_idx % len(palette)]),
                "#38BDF8",
            )
            raw_alpha = str(ly.get("alpha_mode") or "").strip()
            alpha_mode = (
                raw_alpha
                if raw_alpha in _VALID_ALPHA_MODES
                else _ROLE_DEFAULT_ALPHA_MODE.get(
                    role, AlphaMatteModeEnum.STRAIGHT_UNPREMULTIPLIED.value
                )
            )
            layers_norm.append({
                "layer_id": str(ly.get("layer_id") or f"S{s_num:02d}_L{l_idx + 1}"),
                "scene_number": s_num,
                "role": role,
                "z_depth_m": round(_safe_float(ly.get("z_depth_m"), 2.0), 3),
                "parallax_factor": round(_safe_float(ly.get("parallax_factor"), 1.0), 3),
                "alpha_mode": alpha_mode,
                "edge_feather_px": round(_safe_float(ly.get("edge_feather_px"), 1.0), 2),
                "halo_bleed_pct": round(_safe_float(ly.get("halo_bleed_pct"), 0.8), 2),
                "alpha_edge_integrity_score": round(_safe_float(ly.get("alpha_edge_integrity_score"), 92.0), 2),
                "bbox_x_norm": round(_safe_float(ly.get("bbox_x_norm"), 0.0), 4),
                "bbox_y_norm": round(_safe_float(ly.get("bbox_y_norm"), 0.0), 4),
                "bbox_w_norm": round(_safe_float(ly.get("bbox_w_norm"), 1.0), 4),
                "bbox_h_norm": round(_safe_float(ly.get("bbox_h_norm"), 1.0), 4),
                "in_9x16_safe_zone": bool(ly.get("in_9x16_safe_zone", True)),
                "anchor_slot_ref": str(ly.get("anchor_slot_ref") or ""),
                "svg_group_id": str(ly.get("svg_group_id") or f"scene-{s_num}-layer-{l_idx}"),
                "blend_mode": str(ly.get("blend_mode") or "normal"),
                "editable_vector_nodes": _safe_int(ly.get("editable_vector_nodes"), 12),
                "accent_hex": accent,
            })

        scene_specs_norm.append({
            "scene_number": s_num,
            "scene_title": str(sc.get("scene_title") or t_info.get("scene_title") or f"Scene {s_num}"),
            "start_sec": _safe_float(t_info.get("start_sec"), round(idx * 8.0, 2)),
            "end_sec": _safe_float(t_info.get("end_sec"), round((idx + 1) * 8.0, 2)),
            "image_model_ref": str(sc.get("image_model_ref") or DEFAULT_IMAGE_MODEL_REF),
            "layers": layers_norm,
            "z_monotonic_valid": bool(sc.get("z_monotonic_valid", True)),
            "min_z_separation_m": round(_safe_float(sc.get("min_z_separation_m"), 0.5), 3),
            "min_alpha_integrity_score": round(_safe_float(sc.get("min_alpha_integrity_score"), 92.0), 2),
            "max_halo_bleed_pct": round(_safe_float(sc.get("max_halo_bleed_pct"), 0.8), 2),
            "max_parallax_shift_pct": round(_safe_float(sc.get("max_parallax_shift_pct"), 3.5), 2),
            "unique_anchor_slots_used": _safe_int(sc.get("unique_anchor_slots_used"), 0),
            "hero_cutout_9x16_cleared": bool(sc.get("hero_cutout_9x16_cleared", True)),
            "clearance_status": str(sc.get("clearance_status") or "layers_locked"),
            "storyboard_layers_token": str(sc.get("storyboard_layers_token") or ""),
            "notes": str(sc.get("notes") or ""),
        })

    if not scene_specs_norm:
        scene_specs_norm.append({
            "scene_number": 1,
            "scene_title": "Scene 1",
            "start_sec": 0.0,
            "end_sec": 8.0,
            "image_model_ref": DEFAULT_IMAGE_MODEL_REF,
            "layers": [
                {
                    "layer_id": "S01_L1_SKY",
                    "scene_number": 1,
                    "role": "sky_backdrop",
                    "z_depth_m": 25.0,
                    "parallax_factor": 0.15,
                    "alpha_mode": AlphaMatteModeEnum.OPAQUE_PLATE.value,
                    "edge_feather_px": 0.0,
                    "halo_bleed_pct": 0.0,
                    "alpha_edge_integrity_score": 99.0,
                    "bbox_x_norm": 0.0,
                    "bbox_y_norm": 0.0,
                    "bbox_w_norm": 1.0,
                    "bbox_h_norm": 1.0,
                    "in_9x16_safe_zone": True,
                    "anchor_slot_ref": "",
                    "svg_group_id": "scene-1-sky-backdrop",
                    "blend_mode": "normal",
                    "editable_vector_nodes": 8,
                    "accent_hex": "#38BDF8",
                },
                {
                    "layer_id": "S01_L2_HERO",
                    "scene_number": 1,
                    "role": "hero_subject_cutout",
                    "z_depth_m": 3.5,
                    "parallax_factor": 1.0,
                    "alpha_mode": AlphaMatteModeEnum.STRAIGHT_UNPREMULTIPLIED.value,
                    "edge_feather_px": 1.0,
                    "halo_bleed_pct": 0.7,
                    "alpha_edge_integrity_score": 94.0,
                    "bbox_x_norm": 0.34,
                    "bbox_y_norm": 0.22,
                    "bbox_w_norm": 0.32,
                    "bbox_h_norm": 0.48,
                    "in_9x16_safe_zone": True,
                    "anchor_slot_ref": "<image_1>",
                    "svg_group_id": "scene-1-hero-subject",
                    "blend_mode": "normal",
                    "editable_vector_nodes": 18,
                    "accent_hex": "#F59E0B",
                },
            ],
            "z_monotonic_valid": True,
            "min_z_separation_m": 21.5,
            "min_alpha_integrity_score": 94.0,
            "max_halo_bleed_pct": 0.7,
            "max_parallax_shift_pct": 3.2,
            "unique_anchor_slots_used": 1,
            "hero_cutout_9x16_cleared": True,
            "clearance_status": "layers_locked",
            "storyboard_layers_token": "",
            "notes": "Fallback layer stack synthesized.",
        })

    clearance_val = str(plain.get("clearance_status") or "layers_locked")
    return {
        "project_title": project_title,
        "manifest_version": str(plain.get("manifest_version") or __version__),
        "domain_archetype": str(plain.get("domain_archetype") or "general"),
        "storytelling_mode": storytelling_mode,
        "image_model_ref": str(plain.get("image_model_ref") or DEFAULT_IMAGE_MODEL_REF),
        "total_layers_count": _safe_int(
            plain.get("total_layers_count"),
            sum(len(s["layers"]) for s in scene_specs_norm),
        ),
        "min_alpha_integrity_score": round(_safe_float(plain.get("min_alpha_integrity_score"), 92.0), 2),
        "max_halo_bleed_pct": round(_safe_float(plain.get("max_halo_bleed_pct"), 0.8), 2),
        "max_parallax_shift_pct": round(_safe_float(plain.get("max_parallax_shift_pct"), 3.5), 2),
        "all_z_planes_monotonic": bool(plain.get("all_z_planes_monotonic", True)),
        "all_anchor_ceilings_ok": bool(plain.get("all_anchor_ceilings_ok", True)),
        "all_layers_cleared": bool(plain.get("all_layers_cleared", clearance_val == "layers_locked")),
        "clearance_status": clearance_val,
        "storyboard_layers_token": str(plain.get("storyboard_layers_token") or ""),
        "compliance_notes": [str(n) for n in (plain.get("compliance_notes") or [])],
        "palette": palette,
        "gates": {
            "min_alpha_integrity": float(MIN_ALPHA_INTEGRITY_SCORE),
            "max_halo_bleed_pct": float(MAX_HALO_BLEED_PCT),
            "max_parallax_pct": float(max_parallax_limit),
            "safe_9x16": {
                "x_min": float(SAFE_9X16_X_MIN),
                "x_max": float(SAFE_9X16_X_MAX),
                "y_min": float(SAFE_9X16_Y_MIN),
                "y_max": float(SAFE_9X16_Y_MAX),
            },
        },
        "scene_specs": scene_specs_norm,
    }


def synthesize_v232_post_schedule_cpm_state(
    bible: Any,
    scenes_payload: Any = None,
) -> Dict[str, Any]:
    """Extracts or compiles PM-FEAT-064 Post-Production Critical-Path CPM & Suite Calendar state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    timings = _build_scene_timings(bible, scenes_payload)

    existing = _get_field(bible, "master_post_schedule_cpm", None)
    plain = _to_plain(existing) if existing is not None else None
    if not isinstance(plain, dict) or not plain.get("tasks"):
        try:
            compiled = compile_post_schedule_manifest(bible)
            plain = _to_plain(compiled)
        except Exception:
            plain = {}

    if not isinstance(plain, dict):
        plain = {}

    tasks_norm: List[Dict[str, Any]] = []
    for idx, t in enumerate(plain.get("tasks") or []):
        if not isinstance(t, dict):
            continue
        tasks_norm.append({
            "task_id": str(t.get("task_id") or f"POST_{idx + 1:02d}"),
            "stage": str(t.get("stage") or "offline_assembly"),
            "title": str(t.get("title") or f"Milestone {idx + 1}"),
            "suite_type": str(t.get("suite_type") or "offline_edit_bay"),
            "owner_role": str(t.get("owner_role") or "Post Producer"),
            "duration_hours": round(_safe_float(t.get("duration_hours"), 8.0), 2),
            "predecessor_ids": [str(p) for p in (t.get("predecessor_ids") or [])],
            "early_start_h": round(_safe_float(t.get("early_start_h"), 0.0), 2),
            "early_finish_h": round(_safe_float(t.get("early_finish_h"), 8.0), 2),
            "late_start_h": round(_safe_float(t.get("late_start_h"), 0.0), 2),
            "late_finish_h": round(_safe_float(t.get("late_finish_h"), 8.0), 2),
            "slack_hours": round(_safe_float(t.get("slack_hours"), 0.0), 2),
            "is_critical": bool(t.get("is_critical", False)),
            "suite_rate_usd_per_hr": round(_safe_float(t.get("suite_rate_usd_per_hr"), 120.0), 2),
            "rush_multiplier": round(_safe_float(t.get("rush_multiplier"), 1.0), 2),
            "estimated_suite_cost_usd": round(_safe_float(t.get("estimated_suite_cost_usd"), 0.0), 2),
            "linked_subsystem": str(t.get("linked_subsystem") or ""),
        })

    scene_specs_norm: List[Dict[str, Any]] = []
    for idx, sc in enumerate(plain.get("scene_specs") or []):
        if not isinstance(sc, dict):
            continue
        s_num = _safe_int(sc.get("scene_number"), idx + 1)
        t_info = timings.get(s_num, {})
        scene_specs_norm.append({
            "scene_number": s_num,
            "scene_title": str(t_info.get("scene_title") or f"Scene {s_num}"),
            "start_sec": _safe_float(t_info.get("start_sec"), round(idx * 8.0, 2)),
            "end_sec": _safe_float(t_info.get("end_sec"), round((idx + 1) * 8.0, 2)),
            "vfx_finishing_hours": round(_safe_float(sc.get("vfx_finishing_hours"), 0.0), 2),
            "color_grade_hours": round(_safe_float(sc.get("color_grade_hours"), 0.0), 2),
            "audio_mix_hours": round(_safe_float(sc.get("audio_mix_hours"), 0.0), 2),
            "graphics_dco_hours": round(_safe_float(sc.get("graphics_dco_hours"), 0.0), 2),
            "total_scene_post_hours": round(_safe_float(sc.get("total_scene_post_hours"), 0.0), 2),
            "critical_bottleneck_dept": str(sc.get("critical_bottleneck_dept") or "vfx_farm_comp"),
            "rush_shift_required": bool(sc.get("rush_shift_required", False)),
            "post_schedule_token": str(sc.get("post_schedule_token") or ""),
        })

    status_val = str(plain.get("schedule_status") or "on_schedule")
    target_window_h = round(_safe_float(plain.get("target_window_hours"), 168.0), 2)
    makespan_h = round(_safe_float(plain.get("total_makespan_hours"), 120.0), 2)
    buffer_h = round(_safe_float(plain.get("air_date_buffer_hours"), target_window_h - makespan_h), 2)

    return {
        "project_title": project_title,
        "manifest_version": str(plain.get("manifest_version") or __version__),
        "domain_archetype": str(plain.get("domain_archetype") or "general"),
        "storytelling_mode": str(plain.get("storytelling_mode") or "mode_a"),
        "shoot_wrap_iso": str(plain.get("shoot_wrap_iso") or "2026-06-01T18:00:00Z"),
        "target_air_date_iso": str(plain.get("target_air_date_iso") or "2026-06-08T18:00:00Z"),
        "target_window_hours": target_window_h,
        "total_makespan_hours": makespan_h,
        "air_date_buffer_hours": buffer_h,
        "min_safe_buffer_hours": float(MIN_SAFE_BUFFER_HOURS),
        "critical_path_task_ids": [str(x) for x in (plain.get("critical_path_task_ids") or [])],
        "critical_path_count": _safe_int(plain.get("critical_path_count"), len(plain.get("critical_path_task_ids") or [])),
        "total_suite_cost_usd": round(_safe_float(plain.get("total_suite_cost_usd"), 0.0), 2),
        "rush_overtime_surcharge_usd": round(_safe_float(plain.get("rush_overtime_surcharge_usd"), 0.0), 2),
        "aicp_post_budget_usd": round(_safe_float(plain.get("aicp_post_budget_usd"), 0.0), 2),
        "within_aicp_post_budget": bool(plain.get("within_aicp_post_budget", True)),
        "schedule_status": status_val,
        "all_milestones_cleared": bool(plain.get("all_milestones_cleared", status_val == "on_schedule")),
        "post_schedule_token": str(plain.get("post_schedule_token") or ""),
        "compliance_notes": [str(n) for n in (plain.get("compliance_notes") or [])],
        "tasks": tasks_norm,
        "scene_specs": scene_specs_norm,
    }


def build_v232_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #modal-storyboard-layers and #modal-post-schedule-cpm."""
    return """
    /* PM-FEAT-063 Nano Banana Layer-Split & Parallax Studio + PM-FEAT-064 Post-Production CPM & Suite Calendar */
    #modal-storyboard-layers,
    #modal-post-schedule-cpm {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10150;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v232-modal-card {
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
    .v232-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v232-modal-title {
      margin: 0;
      font-family: var(--font-sans, 'Space Grotesk', system-ui, -apple-system, sans-serif);
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v232-modal-sub {
      display: block;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v232-close-btn {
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
    .v232-close-btn:hover { background: #334155; border-color: #38BDF8; }
    .v232-close-btn:focus-visible,
    .v232-dl-btn:focus-visible,
    .v232-pill-btn:focus-visible,
    .v232-slider:focus-visible,
    .v232-layer-chk:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v232-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .v232-kpi-row {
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
    .v232-badge-group { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .v232-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 700;
    }
    .v232-badge-pass { background: #064E3B; color: #A7F3D0; border: 1px solid #10B981; }
    .v232-badge-info { background: #0C4A6E; color: #E0F2FE; border: 1px solid #38BDF8; }
    .v232-badge-warn { background: #78350F; color: #FDE68A; border: 1px solid #F59E0B; }
    .v232-badge-fail { background: #7F1D1D; color: #FECACA; border: 1px solid #EF4444; }
    .v232-controls-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
      background: #111622;
      border: 1px solid #1E293B;
      border-radius: 8px;
      padding: 10px 14px;
    }
    .v232-pill-btn {
      min-height: 36px;
      padding: 6px 12px;
      background: #1E293B;
      color: #E2E8F0;
      border: 1px solid #334155;
      border-radius: 6px;
      font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
    }
    .v232-pill-btn.active { background: #0369A1; border-color: #38BDF8; color: #FFFFFF; }
    .v232-slider-wrap { display: flex; align-items: center; gap: 10px; font-family: var(--font-mono, monospace); font-size: 11.5px; color: #E2E8F0; }
    .v232-slider { width: 170px; accent-color: #38BDF8; cursor: pointer; }
    .v232-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v232-svg-frame svg { width: 100%; height: auto; display: block; border-radius: 6px; }
    .v232-layer-toggles { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .v232-layer-toggle-lbl {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 10px;
      background: #141926;
      border: 1px solid #334155;
      border-radius: 6px;
      font-family: var(--font-mono, monospace);
      font-size: 11px;
      color: #E2E8F0;
      cursor: pointer;
    }
    .v232-table-wrap { overflow-x: auto; border: 1px solid #334155; border-radius: 8px; }
    .v232-table { width: 100%; border-collapse: collapse; font-size: 12px; }
    .v232-table th {
      text-align: left;
      padding: 8px 10px;
      background: #141722;
      color: #93C5FD;
      font-family: var(--font-mono, monospace);
      font-size: 11px;
      border-bottom: 1px solid #334155;
      white-space: nowrap;
    }
    .v232-table td {
      padding: 8px 10px;
      border-bottom: 1px solid #1E293B;
      color: #E2E8F0;
      font-family: var(--font-mono, monospace);
      font-size: 11.5px;
    }
    .v232-table tr.v232-active-row { background: rgba(56, 189, 248, 0.16); }
    .v232-table tr.v232-critical-row td:first-child { border-left: 3px solid #EF4444; }
    .v232-dl-bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .v232-dl-btn {
      min-height: 40px;
      padding: 8px 14px;
      background: #0F172A;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
      border-radius: 6px;
      font-family: var(--font-mono, monospace);
      font-size: 11.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .v232-dl-btn:hover { background: #0C4A6E; }
    """


def _status_badge_class(status: str) -> str:
    low = status.lower()
    if any(k in low for k in ("hold", "slip", "fail", "block")):
        return "v232-badge-fail"
    if any(k in low for k in ("warn", "review", "tight")):
        return "v232-badge-warn"
    return "v232-badge-pass"


def build_v232_hud_html(
    layers_state: Dict[str, Any],
    post_state: Dict[str, Any],
) -> str:
    """Builds WCAG 2.2 AA modal HTML for PM-FEAT-063 and PM-FEAT-064."""
    l_title = html_escape(str(layers_state.get("project_title") or "Omni Production"))
    l_status = str(layers_state.get("clearance_status") or "layers_locked")
    l_model = html_escape(str(layers_state.get("image_model_ref") or DEFAULT_IMAGE_MODEL_REF))
    l_total = _safe_int(layers_state.get("total_layers_count"), 0)
    l_alpha = _safe_float(layers_state.get("min_alpha_integrity_score"), 0.0)
    l_halo = _safe_float(layers_state.get("max_halo_bleed_pct"), 0.0)
    l_para = _safe_float(layers_state.get("max_parallax_shift_pct"), 0.0)
    l_ver = html_escape(str(layers_state.get("manifest_version") or __version__))

    p_title = html_escape(str(post_state.get("project_title") or "Omni Production"))
    p_status = str(post_state.get("schedule_status") or "on_schedule")
    p_make = _safe_float(post_state.get("total_makespan_hours"), 0.0)
    p_win = _safe_float(post_state.get("target_window_hours"), 168.0)
    p_buf = _safe_float(post_state.get("air_date_buffer_hours"), 0.0)
    p_crit = _safe_int(post_state.get("critical_path_count"), 0)
    p_cost = _safe_float(post_state.get("total_suite_cost_usd"), 0.0)
    p_rush = _safe_float(post_state.get("rush_overtime_surcharge_usd"), 0.0)
    p_budget = _safe_float(post_state.get("aicp_post_budget_usd"), 0.0)
    p_within = bool(post_state.get("within_aicp_post_budget", True))
    p_air = html_escape(str(post_state.get("target_air_date_iso") or ""))
    p_ver = html_escape(str(post_state.get("manifest_version") or __version__))

    scene_pills_html = "".join(
        f'<button type="button" class="v232-pill-btn{" active" if i == 0 else ""}" '
        f'data-v232-layer-scene="{_safe_int(sc.get("scene_number"), i + 1)}" '
        f'onclick="selectV232LayersScene({_safe_int(sc.get("scene_number"), i + 1)})">'
        f'SC{_safe_int(sc.get("scene_number"), i + 1):02d}</button>'
        for i, sc in enumerate(layers_state.get("scene_specs") or [])
    )

    return f"""
  <!-- PM-FEAT-063: Nano Banana Layer-Split & Parallax Studio [F3] -->
  <div id="modal-storyboard-layers" role="dialog" aria-modal="true" aria-labelledby="modal-storyboard-layers-title" aria-hidden="true">
    <div class="v232-modal-card">
      <div class="v232-modal-header">
        <div>
          <h2 id="modal-storyboard-layers-title" class="v232-modal-title">🧩 Nano Banana Layer-Split &amp; 2.5D Parallax Studio [F3]</h2>
          <span class="v232-modal-sub">{l_title} · Multi-Plane Alpha Matte Integrity &amp; 9:16 Safe-Zone Cutout QA · v{l_ver}</span>
        </div>
        <button type="button" id="v232StoryboardLayersCloseBtn" class="v232-close-btn" onclick="toggleV232StoryboardLayersHUD(false)" aria-label="Close Nano Banana Layer-Split Studio">✕ Close [Esc]</button>
      </div>
      <div class="v232-modal-body">
        <div class="v232-kpi-row">
          <div class="v232-badge-group">
            <span class="v232-badge {_status_badge_class(l_status)}">STATUS: {html_escape(l_status.upper())}</span>
            <span class="v232-badge v232-badge-info">MODEL: {l_model}</span>
            <span class="v232-badge v232-badge-info">PLANES: {l_total}</span>
            <span class="v232-badge {"v232-badge-pass" if l_alpha >= MIN_ALPHA_INTEGRITY_SCORE else "v232-badge-warn"}">MIN ALPHA: {l_alpha:.1f}/100</span>
            <span class="v232-badge {"v232-badge-pass" if l_halo <= MAX_HALO_BLEED_PCT else "v232-badge-warn"}">MAX HALO: {l_halo:.2f}%</span>
            <span class="v232-badge v232-badge-info">MAX PARALLAX: {l_para:.2f}%/s</span>
          </div>
          <span id="v232-layers-playhead-badge" class="v232-badge v232-badge-info">PLAYHEAD: SC01 · 0.0s</span>
        </div>

        <div class="v232-controls-bar">
          <div class="v232-badge-group" role="group" aria-label="Select Storyboard Scene">
            {scene_pills_html}
          </div>
          <div class="v232-slider-wrap">
            <label for="v232ParallaxScrubSlider">2.5D Parallax Scrub:</label>
            <input type="range" id="v232ParallaxScrubSlider" class="v232-slider" min="-100" max="100" value="0" step="1" oninput="updateV232ParallaxOffset(this.value)" aria-label="2.5D Parallax Preview Scrub Offset" />
            <span id="v232ParallaxOffsetVal">0%</span>
            <label class="v232-layer-toggle-lbl">
              <input type="checkbox" id="v232Safe9x16Chk" class="v232-layer-chk" checked onchange="renderV232StoryboardLayersSvg()" />
              9:16 Safe Cutout Guide
            </label>
          </div>
        </div>

        <div class="v232-svg-frame">
          <div id="v232-layer-visibility-toggles" class="v232-layer-toggles" role="group" aria-label="Per-Layer Visibility Toggles"></div>
          <svg id="storyboard-layers-parallax-svg" viewBox="0 0 960 350" role="img" aria-label="Exploded 2.5D Z-plane parallax layer stack"></svg>
        </div>

        <div class="v232-table-wrap">
          <table class="v232-table" aria-label="Active Scene Layer Matte Inventory">
            <thead>
              <tr>
                <th>Layer ID</th>
                <th>Z-Role</th>
                <th>Z-Depth (m)</th>
                <th>Parallax Factor</th>
                <th>Alpha Mode</th>
                <th>Integrity</th>
                <th>Halo %</th>
                <th>9:16 Safe</th>
                <th>Anchor Slot</th>
              </tr>
            </thead>
            <tbody id="v232-layers-table-body"></tbody>
          </table>
        </div>

        <div class="v232-dl-bar">
          <button type="button" class="v232-dl-btn" onclick="downloadV232LayerStackJson()">⬇ storyboard_layer_stack.json</button>
          <button type="button" class="v232-dl-btn" onclick="downloadV232LayerMatteCsv()">⬇ layer_matte_inventory.csv</button>
          <button type="button" class="v232-dl-btn" onclick="downloadV232LayeredPlateSvg()">⬇ storyboard_layered_plate.svg</button>
          <button type="button" class="v232-dl-btn" onclick="downloadV232LayerCompBriefMd()">⬇ layer_split_comp_brief.md</button>
        </div>
      </div>
    </div>
  </div>

  <!-- PM-FEAT-064: Post-Production Critical-Path CPM & Suite Calendar [F10] -->
  <div id="modal-post-schedule-cpm" role="dialog" aria-modal="true" aria-labelledby="modal-post-schedule-cpm-title" aria-hidden="true">
    <div class="v232-modal-card">
      <div class="v232-modal-header">
        <div>
          <h2 id="modal-post-schedule-cpm-title" class="v232-modal-title">📅 Post-Production Critical-Path CPM &amp; Suite Calendar [F10]</h2>
          <span class="v232-modal-sub">{p_title} · 12-Milestone Finishing DAG · Air-Date Target {p_air} · v{p_ver}</span>
        </div>
        <button type="button" id="v232PostScheduleCpmCloseBtn" class="v232-close-btn" onclick="toggleV232PostScheduleCpmHUD(false)" aria-label="Close Post-Production CPM Calendar">✕ Close [Esc]</button>
      </div>
      <div class="v232-modal-body">
        <div class="v232-kpi-row">
          <div class="v232-badge-group">
            <span class="v232-badge {_status_badge_class(p_status)}">STATUS: {html_escape(p_status.upper())}</span>
            <span class="v232-badge v232-badge-info">MAKESPAN: {p_make:.1f}h / {p_win:.1f}h</span>
            <span class="v232-badge {"v232-badge-pass" if p_buf >= MIN_SAFE_BUFFER_HOURS else ("v232-badge-warn" if p_buf >= 0 else "v232-badge-fail")}">T-0 BUFFER: {p_buf:+.1f}h</span>
            <span class="v232-badge v232-badge-fail">CRITICAL PATH: {p_crit} TASKS</span>
            <span class="v232-badge {"v232-badge-pass" if p_within else "v232-badge-warn"}">SUITE COST: ${p_cost:,.0f} / ${p_budget:,.0f}</span>
            <span class="v232-badge {"v232-badge-warn" if p_rush > 0 else "v232-badge-info"}">RUSH OT: ${p_rush:,.0f}</span>
          </div>
          <span id="v232-post-playhead-badge" class="v232-badge v232-badge-info">ACTIVE SCENE: SC01</span>
        </div>

        <div class="v232-controls-bar">
          <div class="v232-badge-group" role="group" aria-label="Filter Critical Path Tasks">
            <button type="button" id="v232CpmFilterAllBtn" class="v232-pill-btn active" onclick="setV232CpmFilter('all')">All 12 Milestones</button>
            <button type="button" id="v232CpmFilterCritBtn" class="v232-pill-btn" onclick="setV232CpmFilter('critical')">Zero-Slack Critical Path Only</button>
          </div>
          <span class="v232-modal-sub">Crimson = Critical Path (0h Slack) · Cyan = Float Slack · Amber Dashed = Picture Lock · Emerald = Air-Date (T-0)</span>
        </div>

        <div class="v232-svg-frame">
          <svg id="post-schedule-cpm-svg" viewBox="0 0 960 390" role="img" aria-label="Critical-Path Post-Production Gantt Chart"></svg>
        </div>

        <div class="v232-table-wrap">
          <table class="v232-table" aria-label="Per-Scene Post-Production Finishing Hours">
            <thead>
              <tr>
                <th>Scene</th>
                <th>VFX (h)</th>
                <th>HDR Color (h)</th>
                <th>Audio Mix (h)</th>
                <th>DCO Gfx (h)</th>
                <th>Total (h)</th>
                <th>Bottleneck Dept</th>
                <th>Rush Shift</th>
              </tr>
            </thead>
            <tbody id="v232-post-scenes-table-body"></tbody>
          </table>
        </div>

        <div class="v232-dl-bar">
          <button type="button" class="v232-dl-btn" onclick="downloadV232PostScheduleJson()">⬇ post_schedule_manifest.json</button>
          <button type="button" class="v232-dl-btn" onclick="downloadV232PostGanttCsv()">⬇ post_critical_path_gantt.csv</button>
          <button type="button" class="v232-dl-btn" onclick="downloadV232SuiteBookingsIcs()">⬇ finishing_suite_bookings.ics</button>
          <button type="button" class="v232-dl-btn" onclick="downloadV232PostCalendarMd()">⬇ post_production_calendar.md</button>
        </div>
      </div>
    </div>
  </div>
"""


def build_v232_hud_js(
    layers_state: Dict[str, Any],
    post_state: Dict[str, Any],
) -> str:
    """Builds hardened vanilla ES6+ JS for PM-FEAT-063 and PM-FEAT-064 using single-pass re.sub."""
    layers_json = _escape_json_for_script(layers_state)
    post_json = _escape_json_for_script(post_state)
    ver_json = _escape_json_for_script(__version__)

    js_template = """
    // === PM-FEAT-063 (Layer-Split & Parallax Studio [F3]) & PM-FEAT-064 (Post-Production CPM [F10]) ===
    const V232_LAYERS_STATE = __LAYERS_JSON__;
    const V232_POST_CPM_STATE = __POST_CPM_JSON__;
    const V232_APP_VERSION = __APP_VERSION__;

    let v232StoryboardLayersOpen = false;
    let v232PostScheduleCpmOpen = false;
    window.v232StoryboardLayersOpen = false;
    window.v232PostScheduleCpmOpen = false;

    let _v232Initialized = false;
    let _v232ActiveScene = 1;
    let _v232ActiveTimeSec = 0.0;
    let _v232ParallaxPct = 0;
    let _v232HiddenLayerIds = {};
    let _v232CpmFilter = 'all';
    let _v232LastLayersOpener = null;
    let _v232LastPostOpener = null;

    function _v232Num(val, fallback) {
      if (val == null || val === '' || typeof val === 'boolean') return fallback;
      const n = Number(val);
      return Number.isFinite(n) ? n : fallback;
    }

    function _v232EscHtml(val) {
      return String(val == null ? '' : val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function _v232EscAttr(val) {
      return _v232EscHtml(val).replace(/`/g, '&#96;');
    }

    function _v232Hex(val, fallback) {
      const s = String(val || '').trim();
      return /^#[0-9a-fA-F]{3,8}$/.test(s) ? s : (fallback || '#38BDF8');
    }

    function _v232CsvCell(val) {
      const raw = val == null ? '' : String(val);
      const trimmed = raw.replace(/^[\\s\\x00-\\x20\\u00a0\\u2000-\\u200f\\u2028\\u2029\\u3000\\ufeff]+/, '');
      const needsPrefix =
        (trimmed.length > 0 && (trimmed[0] === '=' || trimmed[0] === '+' || trimmed[0] === '-' || trimmed[0] === '@')) ||
        raw.startsWith('\\t') ||
        raw.startsWith('\\r') ||
        raw.startsWith('\\n');
      const safe = needsPrefix ? ("'" + raw) : raw;
      return '"' + safe.replace(/"/g, '""') + '"';
    }

    function _v232IcsText(val) {
      return String(val == null ? '' : val)
        .replace(/[\\r\\n]+/g, ' ')
        .replace(/[\\x00-\\x1f\\x7f]+/g, '')
        .replace(/\\\\/g, '\\\\\\\\')
        .replace(/;/g, '\\\\;')
        .replace(/,/g, '\\\\,')
        .replace(/[\\x00-\\x1f\\x7f]+/g, '');
    }

    function _v232FoldIcsLine(line) {
      const clean = String(line == null ? '' : line).replace(/[\\x00-\\x1f\\x7f]+/g, '');
      const chunks = [];
      let cur = '';
      let curBytes = 0;
      for (const ch of clean) {
        const cp = ch.codePointAt(0);
        const chBytes = cp <= 0x7f ? 1 : (cp <= 0x7ff ? 2 : (cp <= 0xffff ? 3 : 4));
        if (curBytes + chBytes > 75 && cur.length > 0) {
          chunks.push(cur);
          cur = ' ' + ch;
          curBytes = 1 + chBytes;
        } else {
          cur += ch;
          curBytes += chBytes;
        }
      }
      if (cur.length > 0 || chunks.length === 0) chunks.push(cur);
      return chunks.join('\\r\\n');
    }

    function _v232ResolveOpener(fallbackBtn) {
      const activeEl = document.activeElement;
      const inDialog = Boolean(
        activeEl &&
        typeof activeEl.closest === 'function' &&
        activeEl.closest('[role="dialog"]')
      );
      if (!activeEl || activeEl === document.body || activeEl === document.documentElement || inDialog) {
        return fallbackBtn || null;
      }
      return activeEl;
    }

    function _v232RestoreOpenerFocus(restoreEl, fallbackBtn) {
      const canFocusRestore = Boolean(
        restoreEl &&
        restoreEl.isConnected !== false &&
        !restoreEl.disabled &&
        restoreEl.offsetParent !== null &&
        typeof restoreEl.focus === 'function'
      );
      if (canFocusRestore) {
        restoreEl.focus();
      } else if (fallbackBtn && typeof fallbackBtn.focus === 'function') {
        fallbackBtn.focus();
      }
    }

    function _v232ShowToast(msg) {
      if (typeof window.showToast === 'function') {
        window.showToast(msg);
        return;
      }
      const el = document.getElementById('cinema-toast');
      if (!el) return;
      el.textContent = String(msg || '');
      el.classList.add('show');
      clearTimeout(el._v232ToastTimer);
      el._v232ToastTimer = setTimeout(() => el.classList.remove('show'), 2800);
    }

    function _v232DownloadBlob(content, mime, filename, toastMsg) {
      try {
        const blob = new Blob([content], { type: mime });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        _v232ShowToast(toastMsg || ('Downloaded ' + filename));
      } catch (_err) {
        _v232ShowToast('Export unavailable in this browser context.');
      }
    }

    function _v232TrapFocus(modalEl, closeFn) {
      if (!modalEl) return;
      modalEl.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.preventDefault();
          e.stopPropagation();
          closeFn();
          return;
        }
        if (e.key !== 'Tab') return;
        const focusables = modalEl.querySelectorAll(
          'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
        );
        if (!focusables.length) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      });
    }

    function _v232GetLayerScene(sceneNum) {
      const specs = Array.isArray(V232_LAYERS_STATE.scene_specs) ? V232_LAYERS_STATE.scene_specs : [];
      if (!specs.length) return null;
      return specs.find((s) => _v232Num(s.scene_number, 1) === sceneNum) || specs[0];
    }

    window.selectV232LayersScene = function(sceneNum) {
      _v232ActiveScene = _v232Num(sceneNum, 1);
      document.querySelectorAll('[data-v232-layer-scene]').forEach((btn) => {
        const n = _v232Num(btn.getAttribute('data-v232-layer-scene'), 0);
        btn.classList.toggle('active', n === _v232ActiveScene);
      });
      window.renderV232StoryboardLayersSvg();
    };

    window.updateV232ParallaxOffset = function(val) {
      _v232ParallaxPct = _v232Num(val, 0);
      const lbl = document.getElementById('v232ParallaxOffsetVal');
      if (lbl) lbl.textContent = (_v232ParallaxPct >= 0 ? '+' : '') + _v232ParallaxPct + '%';
      window.renderV232StoryboardLayersSvg();
    };

    window.toggleV232LayerVisibility = function(layerId, visible) {
      const toggledId = String(layerId == null ? '' : layerId);
      if (visible) delete _v232HiddenLayerIds[toggledId];
      else _v232HiddenLayerIds[toggledId] = true;
      window.renderV232StoryboardLayersSvg();
      const modal = document.getElementById('modal-storyboard-layers');
      if (modal && toggledId) {
        const escapedId = toggledId.replace(/([\\\\"])/g, '\\\\$1');
        let chk = null;
        try {
          chk = modal.querySelector('input[type="checkbox"][data-layer-id="' + escapedId + '"]');
        } catch (_err) {
          chk = null;
        }
        if (!chk && typeof modal.querySelectorAll === 'function') {
          chk = Array.from(modal.querySelectorAll('input[type="checkbox"][data-layer-id]')).find(
            (el) => el.getAttribute('data-layer-id') === toggledId
          ) || null;
        }
        if (chk && typeof chk.focus === 'function') chk.focus();
      }
    };

    window.renderV232StoryboardLayersSvg = function() {
      const svg = document.getElementById('storyboard-layers-parallax-svg');
      const togglesEl = document.getElementById('v232-layer-visibility-toggles');
      const tbody = document.getElementById('v232-layers-table-body');
      const badge = document.getElementById('v232-layers-playhead-badge');
      const sc = _v232GetLayerScene(_v232ActiveScene);
      if (!svg || !sc) return;

      const sNum = _v232Num(sc.scene_number, 1);
      if (badge) {
        badge.textContent = 'PLAYHEAD: SC' + String(sNum).padStart(2, '0') + ' · ' + _v232Num(_v232ActiveTimeSec, 0).toFixed(1) + 's';
      }

      const layers = Array.isArray(sc.layers) ? sc.layers.slice() : [];
      layers.sort((a, b) => _v232Num(b.z_depth_m, 1) - _v232Num(a.z_depth_m, 1));

      if (togglesEl) {
        togglesEl.innerHTML = layers.map((ly) => {
          const lid = String(ly.layer_id || '');
          const checked = !_v232HiddenLayerIds[lid];
          const hex = _v232Hex(ly.accent_hex, '#38BDF8');
          return '<label class="v232-layer-toggle-lbl">' +
            '<input type="checkbox" class="v232-layer-chk" data-layer-id="' + _v232EscAttr(lid) + '"' + (checked ? ' checked' : '') +
            ' onchange="toggleV232LayerVisibility(this.getAttribute(\\'data-layer-id\\'), this.checked)" />' +
            '<span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:' + hex + ';"></span>' +
            '<span>' + _v232EscHtml(ly.role) + ' (Z=' + _v232Num(ly.z_depth_m, 0).toFixed(1) + 'm)</span>' +
            '</label>';
        }).join('');
      }

      const showSafe = !(document.getElementById('v232Safe9x16Chk') && !document.getElementById('v232Safe9x16Chk').checked);
      const safe = (V232_LAYERS_STATE.gates && V232_LAYERS_STATE.gates.safe_9x16) || { x_min: 0.28, x_max: 0.72, y_min: 0.14, y_max: 0.76 };
      const count = Math.max(1, layers.length);
      const cardW = 300;
      const cardH = 190;
      const parts = [
        '<rect x="0" y="0" width="960" height="350" fill="#05070B" rx="6" />',
        '<text x="20" y="26" fill="#BAE6FD" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">EXPLODED 2.5D Z-PLANE STACK · SC' +
          String(sNum).padStart(2, '0') + ' ' + _v232EscHtml(sc.scene_title) + ' · ' + _v232EscHtml(sc.image_model_ref || 'gemini-3-pro-image') + '</text>',
        '<line x1="60" y1="322" x2="900" y2="322" stroke="#334155" stroke-width="1.5" stroke-dasharray="4 4" />',
        '<text x="60" y="340" fill="#94A3B8" font-family="JetBrains Mono, monospace" font-size="10">FAR Z-DEPTH (BACKDROP)</text>',
        '<text x="740" y="340" fill="#94A3B8" font-family="JetBrains Mono, monospace" font-size="10">NEAR CAMERA (FOREGROUND)</text>'
      ];

      layers.forEach((ly, idx) => {
        const lid = String(ly.layer_id || '');
        if (_v232HiddenLayerIds[lid]) return;
        const hex = _v232Hex(ly.accent_hex, '#38BDF8');
        const pFactor = _v232Num(ly.parallax_factor, 1.0);
        const shiftPx = (_v232ParallaxPct / 100.0) * 42.0 * pFactor;
        const baseX = 55 + (idx * (540 / Math.max(1, count - 1 || 1))) + shiftPx;
        const baseY = 54 + idx * 14;
        const alphaScore = _v232Num(ly.alpha_edge_integrity_score, 90);
        const haloPct = _v232Num(ly.halo_bleed_pct, 0);
        const bx = baseX + _v232Num(ly.bbox_x_norm, 0) * cardW;
        const by = baseY + _v232Num(ly.bbox_y_norm, 0) * cardH;
        const bw = Math.max(24, _v232Num(ly.bbox_w_norm, 1) * cardW);
        const bh = Math.max(24, _v232Num(ly.bbox_h_norm, 1) * cardH);

        parts.push(
          '<g id="' + _v232EscAttr(ly.svg_group_id || ('layer-' + idx)) + '">' +
          '<rect x="' + baseX.toFixed(1) + '" y="' + baseY.toFixed(1) + '" width="' + cardW + '" height="' + cardH + '" rx="8" fill="#0F172A" fill-opacity="0.78" stroke="' + hex + '" stroke-width="2" />' +
          '<rect x="' + bx.toFixed(1) + '" y="' + by.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + bh.toFixed(1) + '" rx="4" fill="' + hex + '" fill-opacity="0.22" stroke="' + hex + '" stroke-dasharray="3 2" stroke-width="1.2" />' +
          '<text x="' + (baseX + 10).toFixed(1) + '" y="' + (baseY + 20).toFixed(1) + '" fill="#F8FAFC" font-family="JetBrains Mono, monospace" font-size="11" font-weight="700">' + _v232EscHtml(ly.role) + '</text>' +
          '<text x="' + (baseX + 10).toFixed(1) + '" y="' + (baseY + 36).toFixed(1) + '" fill="#CBD5E1" font-family="JetBrains Mono, monospace" font-size="10">Z=' + _v232Num(ly.z_depth_m, 0).toFixed(2) + 'm · px=' + pFactor.toFixed(2) + 'x</text>' +
          '<text x="' + (baseX + 10).toFixed(1) + '" y="' + (baseY + cardH - 12).toFixed(1) + '" fill="' + (alphaScore >= 85 ? '#A7F3D0' : '#FDE68A') + '" font-family="JetBrains Mono, monospace" font-size="10">Alpha ' + alphaScore.toFixed(1) + ' · Halo ' + haloPct.toFixed(2) + '%</text>' +
          (showSafe && (ly.role === 'hero_subject_cutout' || ly.role === 'hero_sku_prop_cutout')
            ? '<rect x="' + (baseX + safe.x_min * cardW).toFixed(1) + '" y="' + (baseY + safe.y_min * cardH).toFixed(1) +
              '" width="' + ((safe.x_max - safe.x_min) * cardW).toFixed(1) + '" height="' + ((safe.y_max - safe.y_min) * cardH).toFixed(1) +
              '" fill="none" stroke="#FACC15" stroke-width="1.5" stroke-dasharray="5 3" />' +
              '<text x="' + (baseX + safe.x_min * cardW + 4).toFixed(1) + '" y="' + (baseY + safe.y_min * cardH + 12).toFixed(1) + '" fill="#FACC15" font-family="JetBrains Mono, monospace" font-size="9">9:16 SAFE</text>'
            : '') +
          '</g>'
        );
      });

      svg.innerHTML = parts.join('');

      if (tbody) {
        tbody.innerHTML = layers.map((ly) => {
          const safeTxt = ly.in_9x16_safe_zone ? 'PASS' : 'REVIEW';
          const alphaScore = _v232Num(ly.alpha_edge_integrity_score, 0);
          const haloPct = _v232Num(ly.halo_bleed_pct, 0);
          return '<tr>' +
            '<td>' + _v232EscHtml(ly.layer_id) + '</td>' +
            '<td>' + _v232EscHtml(ly.role) + '</td>' +
            '<td>' + _v232Num(ly.z_depth_m, 0).toFixed(2) + '</td>' +
            '<td>' + _v232Num(ly.parallax_factor, 0).toFixed(2) + 'x</td>' +
            '<td>' + _v232EscHtml(ly.alpha_mode) + '</td>' +
            '<td>' + alphaScore.toFixed(1) + '</td>' +
            '<td>' + haloPct.toFixed(2) + '%</td>' +
            '<td>' + safeTxt + '</td>' +
            '<td>' + _v232EscHtml(ly.anchor_slot_ref || '—') + '</td>' +
            '</tr>';
        }).join('');
      }
    };

    window.syncV232StoryboardLayersPlayhead = function(sceneIdx, tSec) {
      const s = _v232Num(sceneIdx, _v232ActiveScene);
      if (s > 0) _v232ActiveScene = s;
      _v232ActiveTimeSec = _v232Num(tSec, _v232ActiveTimeSec);
      window.selectV232LayersScene(_v232ActiveScene);
    };

    window.toggleV232StoryboardLayersHUD = function(forceOpen) {
      const modal = document.getElementById('modal-storyboard-layers');
      const btn = document.getElementById('btn-storyboard-layers-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v232StoryboardLayersOpen;
      if (shouldOpen === v232StoryboardLayersOpen) return;
      const openerEl = _v232ResolveOpener(btn);
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('storyboardlayers');
        if (v232PostScheduleCpmOpen) window.toggleV232PostScheduleCpmHUD(false);
      }
      v232StoryboardLayersOpen = shouldOpen;
      window.v232StoryboardLayersOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      modal.classList.toggle('open', shouldOpen);
      modal.setAttribute('aria-hidden', shouldOpen ? 'false' : 'true');
      if (shouldOpen) {
        _v232LastLayersOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV232StoryboardLayersPlayhead(_v232ActiveScene, _v232ActiveTimeSec);
        const closeBtn = document.getElementById('v232StoryboardLayersCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v232ShowToast('🧩 Nano Banana Layer-Split & Parallax Studio: ACTIVE [F3]');
      } else {
        modal.style.display = 'none';
        const restoreEl = _v232LastLayersOpener;
        _v232LastLayersOpener = null;
        _v232RestoreOpenerFocus(restoreEl, btn);
      }
    };

    window.setV232CpmFilter = function(mode) {
      _v232CpmFilter = mode === 'critical' ? 'critical' : 'all';
      const allBtn = document.getElementById('v232CpmFilterAllBtn');
      const critBtn = document.getElementById('v232CpmFilterCritBtn');
      if (allBtn) allBtn.classList.toggle('active', _v232CpmFilter === 'all');
      if (critBtn) critBtn.classList.toggle('active', _v232CpmFilter === 'critical');
      window.renderV232PostScheduleSvg();
    };

    window.renderV232PostScheduleSvg = function() {
      const svg = document.getElementById('post-schedule-cpm-svg');
      const tbody = document.getElementById('v232-post-scenes-table-body');
      const badge = document.getElementById('v232-post-playhead-badge');
      if (!svg) return;

      if (badge) badge.textContent = 'ACTIVE SCENE: SC' + String(_v232ActiveScene).padStart(2, '0');

      const allTasks = Array.isArray(V232_POST_CPM_STATE.tasks) ? V232_POST_CPM_STATE.tasks : [];
      const tasks = _v232CpmFilter === 'critical' ? allTasks.filter((t) => Boolean(t.is_critical)) : allTasks;
      const targetWin = Math.max(1.0, _v232Num(V232_POST_CPM_STATE.target_window_hours, 168.0));
      const makespan = Math.max(1.0, _v232Num(V232_POST_CPM_STATE.total_makespan_hours, targetWin));
      const maxH = Math.max(targetWin, makespan) * 1.06;

      const leftX = 235;
      const rightX = 925;
      const plotW = rightX - leftX;
      const rowH = 25;
      const topY = 44;
      const svgH = Math.max(360, topY + tasks.length * rowH + 46);
      svg.setAttribute('viewBox', '0 0 960 ' + svgH);

      const xOf = (h) => leftX + (Math.max(0, _v232Num(h, 0)) / maxH) * plotW;
      const picLockTask = allTasks.find((t) => String(t.stage || '') === 'picture_lock');
      const picLockX = picLockTask ? xOf(_v232Num(picLockTask.early_finish_h, 0)) : null;
      const airX = xOf(targetWin);

      const parts = [
        '<rect x="0" y="0" width="960" height="' + svgH + '" fill="#05070B" rx="6" />',
        '<text x="16" y="24" fill="#BAE6FD" font-family="JetBrains Mono, monospace" font-size="12" font-weight="700">POST-PRODUCTION CPM GANTT · MAKESPAN ' +
          makespan.toFixed(1) + 'h · AIR-DATE GATE T-0 (' + targetWin.toFixed(0) + 'h)</text>'
      ];

      for (let tick = 0; tick <= 4; tick += 1) {
        const hVal = (maxH * tick) / 4;
        const tx = xOf(hVal);
        parts.push(
          '<line x1="' + tx.toFixed(1) + '" y1="36" x2="' + tx.toFixed(1) + '" y2="' + (svgH - 28) + '" stroke="#1E293B" stroke-width="1" />' +
          '<text x="' + (tx - 12).toFixed(1) + '" y="' + (svgH - 10) + '" fill="#94A3B8" font-family="JetBrains Mono, monospace" font-size="10">' + hVal.toFixed(0) + 'h</text>'
        );
      }

      if (picLockX !== null) {
        parts.push(
          '<line x1="' + picLockX.toFixed(1) + '" y1="36" x2="' + picLockX.toFixed(1) + '" y2="' + (svgH - 28) + '" stroke="#F59E0B" stroke-width="1.6" stroke-dasharray="5 3" />' +
          '<text x="' + (picLockX + 4).toFixed(1) + '" y="35" fill="#FDE68A" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700">PIC LOCK</text>'
        );
      }

      parts.push(
        '<line x1="' + airX.toFixed(1) + '" y1="36" x2="' + airX.toFixed(1) + '" y2="' + (svgH - 28) + '" stroke="#10B981" stroke-width="2" />' +
        '<text x="' + Math.min(845, airX - 28).toFixed(1) + '" y="35" fill="#A7F3D0" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="700">AIR-DATE T-0</text>'
      );

      tasks.forEach((t, idx) => {
        const y = topY + idx * rowH;
        const es = _v232Num(t.early_start_h, 0);
        const ef = _v232Num(t.early_finish_h, es + _v232Num(t.duration_hours, 4));
        const slack = _v232Num(t.slack_hours, 0);
        const isCrit = Boolean(t.is_critical);
        const barX = xOf(es);
        const barW = Math.max(6, xOf(ef) - barX);
        const fill = isCrit ? '#EF4444' : '#0284C7';
        const stroke = isCrit ? '#FCA5A5' : '#38BDF8';

        parts.push(
          '<text x="14" y="' + (y + 14) + '" fill="' + (isCrit ? '#FECACA' : '#CBD5E1') + '" font-family="JetBrains Mono, monospace" font-size="10.5">' +
            _v232EscHtml((t.task_id || '') + ' ' + String(t.title || '').slice(0, 22)) + '</text>' +
          '<rect x="' + barX.toFixed(1) + '" y="' + (y + 3) + '" width="' + barW.toFixed(1) + '" height="16" rx="3" fill="' + fill + '" stroke="' + stroke + '" stroke-width="1" />' +
          (slack > 0.01
            ? '<rect x="' + (barX + barW).toFixed(1) + '" y="' + (y + 7) + '" width="' + Math.max(4, xOf(ef + slack) - (barX + barW)).toFixed(1) + '" height="8" rx="2" fill="#38BDF8" fill-opacity="0.35" stroke="#38BDF8" stroke-dasharray="2 2" stroke-width="0.8" />'
            : '') +
          '<text x="' + Math.min(918, barX + barW + 5).toFixed(1) + '" y="' + (y + 14) + '" fill="#E2E8F0" font-family="JetBrains Mono, monospace" font-size="9.5">' +
            _v232Num(t.duration_hours, 0).toFixed(0) + 'h' + (isCrit ? ' [CRIT]' : ' (+' + slack.toFixed(0) + 'h)') + '</text>'
        );
      });

      svg.innerHTML = parts.join('');

      if (tbody) {
        const scenes = Array.isArray(V232_POST_CPM_STATE.scene_specs) ? V232_POST_CPM_STATE.scene_specs : [];
        tbody.innerHTML = scenes.map((sc) => {
          const sNum = _v232Num(sc.scene_number, 1);
          const isActive = sNum === _v232ActiveScene;
          return '<tr class="' + (isActive ? 'v232-active-row' : '') + (sc.rush_shift_required ? ' v232-critical-row' : '') + '">' +
            '<td>SC' + String(sNum).padStart(2, '0') + ' · ' + _v232EscHtml(sc.scene_title || '') + '</td>' +
            '<td>' + _v232Num(sc.vfx_finishing_hours, 0).toFixed(1) + '</td>' +
            '<td>' + _v232Num(sc.color_grade_hours, 0).toFixed(1) + '</td>' +
            '<td>' + _v232Num(sc.audio_mix_hours, 0).toFixed(1) + '</td>' +
            '<td>' + _v232Num(sc.graphics_dco_hours, 0).toFixed(1) + '</td>' +
            '<td>' + _v232Num(sc.total_scene_post_hours, 0).toFixed(1) + '</td>' +
            '<td>' + _v232EscHtml(sc.critical_bottleneck_dept || '') + '</td>' +
            '<td>' + (sc.rush_shift_required ? 'RUSH' : 'STD') + '</td>' +
            '</tr>';
        }).join('');
      }
    };

    window.syncV232PostSchedulePlayhead = function(sceneIdx, tSec) {
      const s = _v232Num(sceneIdx, _v232ActiveScene);
      if (s > 0) _v232ActiveScene = s;
      _v232ActiveTimeSec = _v232Num(tSec, _v232ActiveTimeSec);
      window.renderV232PostScheduleSvg();
    };

    window.toggleV232PostScheduleCpmHUD = function(forceOpen) {
      const modal = document.getElementById('modal-post-schedule-cpm');
      const btn = document.getElementById('btn-post-schedule-cpm-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v232PostScheduleCpmOpen;
      if (shouldOpen === v232PostScheduleCpmOpen) return;
      const openerEl = _v232ResolveOpener(btn);
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('postschedulecpm');
        if (v232StoryboardLayersOpen) window.toggleV232StoryboardLayersHUD(false);
      }
      v232PostScheduleCpmOpen = shouldOpen;
      window.v232PostScheduleCpmOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      modal.classList.toggle('open', shouldOpen);
      modal.setAttribute('aria-hidden', shouldOpen ? 'false' : 'true');
      if (shouldOpen) {
        _v232LastPostOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV232PostSchedulePlayhead(_v232ActiveScene, _v232ActiveTimeSec);
        const closeBtn = document.getElementById('v232PostScheduleCpmCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v232ShowToast('📅 Post-Production Critical-Path CPM & Suite Calendar: ACTIVE [F10]');
      } else {
        modal.style.display = 'none';
        const restoreEl = _v232LastPostOpener;
        _v232LastPostOpener = null;
        _v232RestoreOpenerFocus(restoreEl, btn);
      }
    };

    // === Export Actions: PM-FEAT-063 ===
    window.downloadV232LayerStackJson = function() {
      _v232DownloadBlob(
        JSON.stringify(V232_LAYERS_STATE, null, 2) + '\\n',
        'application/json;charset=utf-8;',
        'storyboard_layer_stack.json',
        'Downloaded storyboard_layer_stack.json'
      );
    };

    window.downloadV232LayerMatteCsv = function() {
      const rows = [['scene_number', 'layer_id', 'role', 'z_depth_m', 'parallax_factor', 'alpha_mode', 'edge_feather_px', 'halo_bleed_pct', 'alpha_edge_integrity_score', 'in_9x16_safe_zone', 'anchor_slot_ref', 'svg_group_id']];
      (V232_LAYERS_STATE.scene_specs || []).forEach((sc) => {
        (sc.layers || []).forEach((ly) => {
          rows.push([
            _v232Num(sc.scene_number, 1),
            ly.layer_id || '',
            ly.role || '',
            _v232Num(ly.z_depth_m, 0).toFixed(3),
            _v232Num(ly.parallax_factor, 0).toFixed(3),
            ly.alpha_mode || '',
            _v232Num(ly.edge_feather_px, 0).toFixed(2),
            _v232Num(ly.halo_bleed_pct, 0).toFixed(2),
            _v232Num(ly.alpha_edge_integrity_score, 0).toFixed(2),
            Boolean(ly.in_9x16_safe_zone),
            ly.anchor_slot_ref || '',
            ly.svg_group_id || ''
          ]);
        });
      });
      _v232DownloadBlob(
        rows.map((r) => r.map(_v232CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'layer_matte_inventory.csv',
        'Downloaded layer_matte_inventory.csv'
      );
    };

    window.downloadV232LayeredPlateSvg = function() {
      const svg = document.getElementById('storyboard-layers-parallax-svg');
      const inner = svg ? svg.innerHTML : '';
      const doc = '<?xml version="1.0" encoding="UTF-8"?>\\n' +
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 350">' + inner + '</svg>\\n';
      _v232DownloadBlob(doc, 'image/svg+xml;charset=utf-8;', 'storyboard_layered_plate.svg', 'Downloaded storyboard_layered_plate.svg');
    };

    window.downloadV232LayerCompBriefMd = function() {
      const st = V232_LAYERS_STATE;
      const lines = [
        '# Nano Banana Multi-Layer Storyboard & 2.5D Parallax Brief — ' + (st.project_title || 'Omni Production'),
        '',
        '- **Omni Version**: `v' + V232_APP_VERSION + '`',
        '- **Image Model**: `' + (st.image_model_ref || 'gemini-3-pro-image') + '`',
        '- **Clearance Status**: `' + (st.clearance_status || 'layers_locked') + '`',
        '- **Total Planes**: `' + _v232Num(st.total_layers_count, 0) + '`',
        '- **Min Alpha Integrity**: `' + _v232Num(st.min_alpha_integrity_score, 0).toFixed(1) + ' / 100`',
        '- **Max Halo Bleed**: `' + _v232Num(st.max_halo_bleed_pct, 0).toFixed(2) + '%`',
        '',
        '| Scene | Planes | Min Alpha | Max Halo % | Parallax %/s | 9:16 Safe | Status |',
        '|---|---|---|---|---|---|---|'
      ];
      (st.scene_specs || []).forEach((sc) => {
        lines.push(
          '| SC' + String(_v232Num(sc.scene_number, 1)).padStart(2, '0') + ' | ' +
          (Array.isArray(sc.layers) ? sc.layers.length : 0) + ' | ' +
          _v232Num(sc.min_alpha_integrity_score, 0).toFixed(1) + ' | ' +
          _v232Num(sc.max_halo_bleed_pct, 0).toFixed(2) + '% | ' +
          _v232Num(sc.max_parallax_shift_pct, 0).toFixed(2) + ' | ' +
          (sc.hero_cutout_9x16_cleared ? 'PASS' : 'REVIEW') + ' | `' + (sc.clearance_status || '') + '` |'
        );
      });
      _v232DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'layer_split_comp_brief.md', 'Downloaded layer_split_comp_brief.md');
    };

    // === Export Actions: PM-FEAT-064 ===
    window.downloadV232PostScheduleJson = function() {
      _v232DownloadBlob(
        JSON.stringify(V232_POST_CPM_STATE, null, 2) + '\\n',
        'application/json;charset=utf-8;',
        'post_schedule_manifest.json',
        'Downloaded post_schedule_manifest.json'
      );
    };

    window.downloadV232PostGanttCsv = function() {
      const rows = [['task_id', 'stage', 'title', 'suite_type', 'owner_role', 'duration_hours', 'early_start_h', 'early_finish_h', 'late_start_h', 'late_finish_h', 'slack_hours', 'is_critical', 'estimated_suite_cost_usd']];
      (V232_POST_CPM_STATE.tasks || []).forEach((t) => {
        rows.push([
          t.task_id || '',
          t.stage || '',
          t.title || '',
          t.suite_type || '',
          t.owner_role || '',
          _v232Num(t.duration_hours, 0).toFixed(2),
          _v232Num(t.early_start_h, 0).toFixed(2),
          _v232Num(t.early_finish_h, 0).toFixed(2),
          _v232Num(t.late_start_h, 0).toFixed(2),
          _v232Num(t.late_finish_h, 0).toFixed(2),
          _v232Num(t.slack_hours, 0).toFixed(2),
          Boolean(t.is_critical),
          _v232Num(t.estimated_suite_cost_usd, 0).toFixed(2)
        ]);
      });
      _v232DownloadBlob(
        rows.map((r) => r.map(_v232CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'post_critical_path_gantt.csv',
        'Downloaded post_critical_path_gantt.csv'
      );
    };

    window.downloadV232SuiteBookingsIcs = function() {
      const fallbackMs = Date.UTC(2026, 5, 1, 18, 0, 0);
      const rawIso = V232_POST_CPM_STATE.shoot_wrap_iso;
      const parsed = Date.parse(rawIso != null && rawIso !== '' ? rawIso : '2026-06-01T18:00:00Z');
      const baseMs = Number.isFinite(parsed) ? parsed : fallbackMs;
      const fmtIcsUtc = (ms) => new Date(ms).toISOString().replace(/[-:]/g, '').replace(/\\.\\d{3}Z$/, 'Z');
      const dtStamp = fmtIcsUtc(baseMs);
      const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//OmniMovieDirector//PostScheduleCPM//EN'];
      (V232_POST_CPM_STATE.tasks || []).forEach((t, idx) => {
        const startH = _v232Num(t.early_start_h, 0);
        const durH = Math.max(0, _v232Num(t.duration_hours, 0));
        const finishH = _v232Num(t.early_finish_h, startH + durH);
        const startMs = baseMs + startH * 3600000;
        const rawEndMs = baseMs + finishH * 3600000;
        const endMs = rawEndMs >= startMs + 1000 ? rawEndMs : (startMs + 1000);
        const cleanLocal = String(t.task_id == null ? '' : t.task_id).replace(/@/g, '').replace(/[^A-Za-z0-9_-]/g, '');
        const uidLocal = cleanLocal || ('task-' + idx);
        const uid = uidLocal + '@omnidirector.local';
        lines.push(
          'BEGIN:VEVENT',
          'UID:' + uid,
          'DTSTAMP:' + dtStamp,
          'DTSTART:' + fmtIcsUtc(startMs),
          'DTEND:' + fmtIcsUtc(endMs),
          'SUMMARY:' + _v232IcsText((t.is_critical ? '[CRITICAL] ' : '') + (t.title || t.task_id || uidLocal)),
          'LOCATION:' + _v232IcsText(t.suite_type || 'finishing_suite'),
          'DESCRIPTION:' + _v232IcsText('Owner: ' + (t.owner_role || '') + ' | Slack: ' + _v232Num(t.slack_hours, 0).toFixed(1) + 'h'),
          'END:VEVENT'
        );
      });
      lines.push('END:VCALENDAR');
      const folded = lines.map(_v232FoldIcsLine).join('\\r\\n') + '\\r\\n';
      _v232DownloadBlob(folded, 'text/calendar;charset=utf-8;', 'finishing_suite_bookings.ics', 'Downloaded finishing_suite_bookings.ics');
    };

    window.downloadV232PostCalendarMd = function() {
      const st = V232_POST_CPM_STATE;
      const lines = [
        '# Post-Production Critical-Path CPM Schedule — ' + (st.project_title || 'Omni Production'),
        '',
        '- **Omni Version**: `v' + V232_APP_VERSION + '`',
        '- **Schedule Status**: `' + (st.schedule_status || 'on_schedule') + '`',
        '- **Makespan / Target Window**: `' + _v232Num(st.total_makespan_hours, 0).toFixed(1) + 'h / ' + _v232Num(st.target_window_hours, 168).toFixed(1) + 'h`',
        '- **Air-Date Buffer (T-0)**: `' + _v232Num(st.air_date_buffer_hours, 0).toFixed(1) + 'h`',
        '- **Suite Cost / AICP Budget**: `$' + _v232Num(st.total_suite_cost_usd, 0).toFixed(2) + ' / $' + _v232Num(st.aicp_post_budget_usd, 0).toFixed(2) + '`',
        '',
        '| Task | Milestone | Suite | ES (h) | EF (h) | Slack (h) | Critical | Cost ($) |',
        '|---|---|---|---|---|---|---|---|'
      ];
      (st.tasks || []).forEach((t) => {
        lines.push(
          '| `' + (t.task_id || '') + '` | ' + (t.title || '') + ' | `' + (t.suite_type || '') + '` | ' +
          _v232Num(t.early_start_h, 0).toFixed(1) + ' | ' + _v232Num(t.early_finish_h, 0).toFixed(1) + ' | ' +
          _v232Num(t.slack_hours, 0).toFixed(1) + ' | ' + (t.is_critical ? 'YES' : 'no') + ' | $' +
          _v232Num(t.estimated_suite_cost_usd, 0).toFixed(2) + ' |'
        );
      });
      _v232DownloadBlob(lines.join('\\n') + '\\n', 'text/markdown;charset=utf-8;', 'post_production_calendar.md', 'Downloaded post_production_calendar.md');
    };

    function _v232RegisterCommands() {
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand({
          id: 'storyboardlayers',
          name: 'Nano Banana Layer-Split & 2.5D Parallax Studio',
          dept: 'Color',
          key: 'F3',
          fn: 'toggleV232StoryboardLayersHUD'
        });
        window.registerHudCommand({
          id: 'postschedulecpm',
          name: 'Post-Production Critical-Path CPM & Suite Calendar',
          dept: 'Delivery',
          key: 'F10',
          fn: 'toggleV232PostScheduleCpmHUD'
        });
      }
    }

    function _syncV232DeptBadges() {
      if (typeof window.updateDeptStatusBadge !== 'function') return;
      const lStatus = String(V232_LAYERS_STATE.clearance_status || 'layers_locked').toLowerCase();
      if (lStatus.includes('hold')) window.updateDeptStatusBadge('color', 'hold', 'HOLD');
      else if (lStatus.includes('review')) window.updateDeptStatusBadge('color', 'warn', 'WARN');
      const pStatus = String(V232_POST_CPM_STATE.schedule_status || 'on_schedule').toLowerCase();
      if (pStatus.includes('hold') || pStatus.includes('slip')) window.updateDeptStatusBadge('delivery', 'hold', 'HOLD');
      else if (pStatus.includes('warn') || pStatus.includes('tight')) window.updateDeptStatusBadge('delivery', 'warn', 'WARN');
    }

    window.initV232HUDs = function() {
      if (_v232Initialized) return;
      _v232Initialized = true;
      const layersModal = document.getElementById('modal-storyboard-layers');
      const postModal = document.getElementById('modal-post-schedule-cpm');
      _v232TrapFocus(layersModal, () => window.toggleV232StoryboardLayersHUD(false));
      _v232TrapFocus(postModal, () => window.toggleV232PostScheduleCpmHUD(false));
      if (layersModal) {
        layersModal.addEventListener('click', (e) => {
          if (e.target === layersModal) window.toggleV232StoryboardLayersHUD(false);
        });
      }
      if (postModal) {
        postModal.addEventListener('click', (e) => {
          if (e.target === postModal) window.toggleV232PostScheduleCpmHUD(false);
        });
      }
      _v232RegisterCommands();
      const modalEntries = [
        {
          id: 'storyboardlayers',
          open: () => window.toggleV232StoryboardLayersHUD(true),
          close: () => window.toggleV232StoryboardLayersHUD(false),
          isOpen: () => Boolean(window.v232StoryboardLayersOpen),
          toggleFn: window.toggleV232StoryboardLayersHUD,
          closeFn: () => window.toggleV232StoryboardLayersHUD(false),
          isOpenFn: () => Boolean(window.v232StoryboardLayersOpen)
        },
        {
          id: 'postschedulecpm',
          open: () => window.toggleV232PostScheduleCpmHUD(true),
          close: () => window.toggleV232PostScheduleCpmHUD(false),
          isOpen: () => Boolean(window.v232PostScheduleCpmOpen),
          toggleFn: window.toggleV232PostScheduleCpmHUD,
          closeFn: () => window.toggleV232PostScheduleCpmHUD(false),
          isOpenFn: () => Boolean(window.v232PostScheduleCpmOpen)
        }
      ];
      if (typeof window.registerHudModal === 'function') {
        modalEntries.forEach((m) => window.registerHudModal(m));
      } else {
        window.__omniHudModals = window.__omniHudModals || [];
        modalEntries.forEach((m) => {
          if (!window.__omniHudModals.some((e) => e && e.id === m.id)) {
            window.__omniHudModals.push(m);
          }
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = _v232Num(evt && typeof evt === 'object' ? evt.sceneIndex : evt, NaN);
        const tSec = _v232Num(evt && typeof evt === 'object' && evt.timeSec != null ? evt.timeSec : _v232ActiveTimeSec, _v232ActiveTimeSec);
        if (Number.isFinite(sIdx) && sIdx > 0) _v232ActiveScene = sIdx;
        if (Number.isFinite(tSec)) _v232ActiveTimeSec = tSec;
        if (window.v232StoryboardLayersOpen) window.syncV232StoryboardLayersPlayhead(_v232ActiveScene, _v232ActiveTimeSec);
        if (window.v232PostScheduleCpmOpen) window.syncV232PostSchedulePlayhead(_v232ActiveScene, _v232ActiveTimeSec);
      });
      window.renderV232StoryboardLayersSvg();
      window.renderV232PostScheduleSvg();
      _syncV232DeptBadges();
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV232HUDs === 'function') initV232HUDs();
    });
    """

    _subs = {
        "__LAYERS_JSON__": layers_json,
        "__POST_CPM_JSON__": post_json,
        "__APP_VERSION__": ver_json,
    }
    return re.sub(
        r"__(?:LAYERS_JSON|POST_CPM_JSON|APP_VERSION)__",
        lambda m: _subs[m.group(0)],
        js_template,
    )


def compile_v232_hud_bundle(
    bible: MasterProductionBible,
    scenes_payload: Any = None,
    output_dir: Optional[Any] = None,
) -> Dict[str, Any]:
    """Builds Dark-Room Cinema HUD bundle returning css, html, js, buttons, and payload."""
    _ = output_dir
    layers_state = synthesize_v232_storyboard_layers_state(bible, scenes_payload=scenes_payload)
    post_state = synthesize_v232_post_schedule_cpm_state(bible, scenes_payload=scenes_payload)

    btn_storyboard_layers = (
        '            <button type="button" class="btn-dit-lut" id="btn-storyboard-layers-animatic" '
        'onclick="toggleV232StoryboardLayersHUD()" '
        'aria-label="Nano Banana Layer-Split and Parallax Studio HUD [F3]" '
        'aria-expanded="false" aria-controls="modal-storyboard-layers" '
        'title="Nano Banana Layer-Split &amp; 2.5D Parallax Studio (F3)">\n'
        '              🧩 Layer-Split [F3]\n'
        '            </button>'
    )
    btn_post_schedule_cpm = (
        '            <button type="button" class="btn-dit-lut" id="btn-post-schedule-cpm-animatic" '
        'onclick="toggleV232PostScheduleCpmHUD()" '
        'aria-label="Post-Production Critical-Path CPM and Suite Calendar HUD [F10]" '
        'aria-expanded="false" aria-controls="modal-post-schedule-cpm" '
        'title="Post-Production Critical-Path CPM &amp; Suite Calendar (F10)">\n'
        '              📅 Post CPM [F10]\n'
        '            </button>'
    )

    css_str = build_v232_hud_css()
    modals_html = build_v232_hud_html(layers_state, post_state)
    scripts_html = build_v232_hud_js(layers_state, post_state)

    return {
        "css": css_str,
        "html": modals_html,
        "js": scripts_html,
        "modals_html": modals_html,
        "scripts_html": scripts_html,
        "buttons": btn_storyboard_layers + "\n" + btn_post_schedule_cpm,
        "btn_storyboard_layers": btn_storyboard_layers,
        "btn_post_schedule_cpm": btn_post_schedule_cpm,
        "payload": {
            "storyboard_layers": layers_state,
            "post_schedule_cpm": post_state,
        },
        "storyboard_layers_state": layers_state,
        "post_schedule_cpm_state": post_state,
    }


build_v232_hud_bundle = compile_v232_hud_bundle

__all__ = [
    "synthesize_v232_storyboard_layers_state",
    "synthesize_v232_post_schedule_cpm_state",
    "build_v232_hud_css",
    "build_v232_hud_html",
    "build_v232_hud_js",
    "compile_v232_hud_bundle",
    "build_v232_hud_bundle",
]
