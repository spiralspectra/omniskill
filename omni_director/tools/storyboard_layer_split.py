"""Multi-Layer Storyboard Decomposition, Alpha Matte Integrity & Z-Plane Parallax Engine (PM-FEAT-063).

Pure-Python deterministic storyboard layer-splitting engine synthesizing:
- 5-plane Z-depth decomposition (`sky_backdrop` -> `environment_cleanplate` ->
  `hero_subject_cutout` -> `hero_sku_prop_cutout` -> `atmosphere_gfx_foreground`).
- Alpha edge integrity scoring from halo bleed percentage, edge feathering, and contrast separation.
- Camera parallax displacement rate (%/s) enforcing Mode A (<= 14.0%/s) vs Mode B (<= 7.5%/s)
  plus Mode B continuous Z-handoff tolerance (<= 0.35m) across consecutive scenes.
- Strict 2026 Image Model Matrix enforcement (`gemini-3-pro-image`) and <= 3 `<image_1..3>` anchor ceiling.
- Layered XML-valid SVG plate export (`storyboard_layered_plate.svg`), JSON manifest, CSV matte
  inventory (formula-injection neutralized), and Markdown compositing brief.
"""

from __future__ import annotations

import csv
import html
import io
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    AlphaMatteModeEnum,
    LayerSplitClearanceEnum,
    MasterProductionBible,
    MasterStoryboardLayersManifest,
    ScenePromptSpec,
    SceneStoryboardLayerSplitSpec,
    StoryboardLayerPlaneSpec,
    StoryboardLayerRoleEnum,
    StorytellingMode,
)

DEFAULT_IMAGE_MODEL_REF: str = "gemini-3-pro-image"
MIN_Z_SEPARATION_M: float = 0.15
NEAR_CLIP_M: float = 0.20
MIN_ALPHA_INTEGRITY_SCORE: float = 85.0
HOLD_ALPHA_INTEGRITY_SCORE: float = 80.0
MAX_HALO_BLEED_PCT: float = 2.5
HOLD_HALO_BLEED_PCT: float = 4.5
MAX_PARALLAX_MODE_A_PCT: float = 14.0
MAX_PARALLAX_MODE_B_PCT: float = 7.5
MAX_MODE_B_Z_HANDOFF_DELTA_M: float = 0.35
SAFE_9X16_X_MIN: float = 0.28
SAFE_9X16_X_MAX: float = 0.72
SAFE_9X16_Y_MIN: float = 0.14
SAFE_9X16_Y_MAX: float = 0.76
INVALID_PARALLAX_SENTINEL: float = 100.0
VALID_ANCHOR_SLOTS: Tuple[str, ...] = ("<image_1>", "<image_2>", "<image_3>")

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$")

_ROLE_DEPTH_RANK: Dict[StoryboardLayerRoleEnum, int] = {
    StoryboardLayerRoleEnum.SKY_BACKDROP: 4,
    StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: 3,
    StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: 2,
    StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: 1,
    StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: 0,
}

_FALLBACK_DOMAIN_LAYER_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "lateral_camera_travel_m": 0.95,
        "focal_length_mm": 35.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 7.4,
        "base_halo_pct": 0.75,
        "base_feather_px": 1.0,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (45.0, 0.12),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (14.0, 0.45),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (4.8, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.8, 1.25),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (1.2, 1.55),
        },
        "hero_bbox": (0.34, 0.24, 0.32, 0.44),
        "sku_bbox": (0.38, 0.34, 0.24, 0.32),
        "palette_fallback": ["#0B1020", "#1E293B", "#38BDF8", "#F97316", "#E2E8F0"],
    },
    "culinary_asmr": {
        "lateral_camera_travel_m": 0.22,
        "focal_length_mm": 50.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 7.0,
        "base_halo_pct": 0.65,
        "base_feather_px": 0.8,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (12.0, 0.15),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (4.5, 0.50),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (2.2, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (1.35, 1.20),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (0.65, 1.45),
        },
        "hero_bbox": (0.35, 0.22, 0.30, 0.46),
        "sku_bbox": (0.37, 0.30, 0.26, 0.36),
        "palette_fallback": ["#1C130E", "#3B281E", "#D97706", "#F59E0B", "#FEF3C7"],
    },
    "luxury_fashion": {
        "lateral_camera_travel_m": 0.48,
        "focal_length_mm": 50.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 6.8,
        "base_halo_pct": 0.70,
        "base_feather_px": 1.1,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (28.0, 0.14),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (9.5, 0.48),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (3.8, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.3, 1.22),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (1.0, 1.50),
        },
        "hero_bbox": (0.36, 0.18, 0.28, 0.52),
        "sku_bbox": (0.40, 0.32, 0.20, 0.32),
        "palette_fallback": ["#141016", "#2E2233", "#C084FC", "#F4D03F", "#F8FAFC"],
    },
    "kinetic_action": {
        "lateral_camera_travel_m": 0.85,
        "focal_length_mm": 28.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 7.6,
        "base_halo_pct": 0.85,
        "base_feather_px": 1.0,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (40.0, 0.15),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (12.0, 0.50),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (4.2, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.5, 1.25),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (1.1, 1.60),
        },
        "hero_bbox": (0.33, 0.20, 0.34, 0.48),
        "sku_bbox": (0.38, 0.30, 0.24, 0.34),
        "palette_fallback": ["#0F172A", "#1E293B", "#EF4444", "#F59E0B", "#E2E8F0"],
    },
    "tech_hardware": {
        "lateral_camera_travel_m": 0.32,
        "focal_length_mm": 50.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 8.0,
        "base_halo_pct": 0.55,
        "base_feather_px": 0.75,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (16.0, 0.12),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (5.8, 0.46),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (2.6, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (1.55, 1.20),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (0.75, 1.45),
        },
        "hero_bbox": (0.35, 0.24, 0.30, 0.42),
        "sku_bbox": (0.36, 0.28, 0.28, 0.36),
        "palette_fallback": ["#090D16", "#162033", "#06B6D4", "#818CF8", "#F1F5F9"],
    },
    "architectural_sanctuary": {
        "lateral_camera_travel_m": 0.55,
        "focal_length_mm": 35.0,
        "sensor_width_mm": 36.0,
        "contrast_ratio": 6.6,
        "base_halo_pct": 0.72,
        "base_feather_px": 1.0,
        "z_planes": {
            StoryboardLayerRoleEnum.SKY_BACKDROP: (50.0, 0.10),
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: (15.0, 0.42),
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: (4.6, 1.00),
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: (2.7, 1.22),
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: (1.15, 1.50),
        },
        "hero_bbox": (0.35, 0.22, 0.30, 0.46),
        "sku_bbox": (0.39, 0.32, 0.22, 0.32),
        "palette_fallback": ["#0E1726", "#243447", "#38BDF8", "#D4AF37", "#E5E7EB"],
    },
}


def _to_plain(obj: Any) -> Any:
    if obj is None:
        return None
    if hasattr(obj, "value"):
        return obj.value
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    return obj


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _try_float(val: Any) -> Tuple[bool, float]:
    if isinstance(val, bool) or val is None:
        return (False, 0.0)
    try:
        f = float(val)
    except (TypeError, ValueError):
        return (False, 0.0)
    if not math.isfinite(f):
        return (False, 0.0)
    return (True, f)


def _safe_float(val: Any, fallback: float = 0.0) -> float:
    ok, f = _try_float(val)
    return f if ok else fallback


def _parse_bbox4(
    raw: Any,
    fallback: Tuple[float, float, float, float],
) -> Tuple[float, float, float, float]:
    if not isinstance(raw, (tuple, list)) or len(raw) != 4:
        return fallback
    parsed: List[float] = []
    for item in raw:
        ok, f = _try_float(item)
        if not ok:
            return fallback
        parsed.append(f)
    return (parsed[0], parsed[1], parsed[2], parsed[3])


def _safe_csv_cell(val: Any) -> str:
    """Neutralizes spreadsheet formula injection (including leading whitespace, tabs & CR) for CSV cells."""
    raw = str(val if val is not None else "")
    had_leading_ctrl = bool(raw) and raw[0] in ("\t", "\r")
    text = re.sub(r"[\r\n\x00-\x1f]+", " ", raw).strip()
    if not text:
        return ""
    stripped_lead = text.lstrip(" \t\r\n")
    if not stripped_lead:
        return ""
    if stripped_lead[0] in ("=", "+", "-", "@") or had_leading_ctrl:
        if not had_leading_ctrl and re.match(r"^[+-]?\d+(?:\.\d+)?$", stripped_lead):
            return stripped_lead
        return "'" + stripped_lead
    return stripped_lead


_csv_cell = _safe_csv_cell


def _sanitize_hex_color(raw: Any, fallback: str = "#1E293B") -> str:
    """Strictly validates a CSS hex color against ^#[0-9a-fA-F]{3,8}$."""
    candidate = str(raw or "").strip()
    if _HEX_COLOR_RE.fullmatch(candidate):
        return candidate
    return fallback


def _esc_svg(val: Any) -> str:
    """Escapes text and attribute values for safe XML/SVG emission."""
    return html.escape(str(val if val is not None else ""), quote=True)


def _safe_svg_id(raw: Any, fallback: str = "layer-0") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.:-]", "-", str(raw or "").strip())
    if not cleaned or not re.match(r"^[A-Za-z_]", cleaned):
        return fallback
    return cleaned


def _resolve_out_file(out_path: Union[str, Path], default_filename: str) -> Path:
    p = Path(out_path)
    expected_suffix = Path(default_filename).suffix.lower()
    if p.exists() and p.is_dir():
        p.mkdir(parents=True, exist_ok=True)
        return p / default_filename
    if p.exists() and p.is_file():
        return p
    if not p.suffix or (expected_suffix and p.suffix.lower() != expected_suffix):
        p.mkdir(parents=True, exist_ok=True)
        return p / default_filename
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _resolve_domain_key(bible: Any, domain_profile: Optional[Dict[str, Any]] = None) -> str:
    raw = domain_profile.get("domain_archetype") if isinstance(domain_profile, dict) else None
    if not raw:
        raw = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw) or "").strip().lower()
    if arch_str in _FALLBACK_DOMAIN_LAYER_PROFILES:
        return arch_str
    corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
    if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor", "hypercar")):
        return "automotive_robotics"
    if any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "matcha", "pour")):
        return "culinary_asmr"
    if any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch", "silk")):
        return "luxury_fashion"
    if any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint", "kinetic")):
        return "kinetic_action"
    if any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech", "silicon")):
        return "tech_hardware"
    return "architectural_sanctuary"


def _parse_scene_duration_sec(scene: Any, default_sec: float = 8.0) -> float:
    ts = str(_get(scene, "timestamp_range", "") or "")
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


def _bbox_in_9x16_safe_zone(x: float, y: float, w: float, h: float) -> bool:
    return (
        x >= SAFE_9X16_X_MIN - 1e-6
        and (x + w) <= SAFE_9X16_X_MAX + 1e-6
        and y >= SAFE_9X16_Y_MIN - 1e-6
        and (y + h) <= SAFE_9X16_Y_MAX + 1e-6
    )


def compute_alpha_edge_integrity(
    halo_bleed_pct: float,
    edge_feather_px: float,
    contrast_ratio: float = 6.0,
) -> float:
    """Computes deterministic 0.0-100.0 alpha matte edge integrity score.

    Penalizes halo color spill, over-feathered or jagged edges, and low foreground/background
    contrast ratio. Fails closed to 0.0 on non-finite or physically invalid negative inputs.
    """
    ok_h, halo = _try_float(halo_bleed_pct)
    ok_f, feather = _try_float(edge_feather_px)
    ok_c, contrast = _try_float(contrast_ratio)
    if not (ok_h and ok_f and ok_c):
        return 0.0
    if halo < 0.0 or feather < 0.0 or contrast <= 0.0:
        return 0.0

    score = 98.0 - (halo * 5.5)
    if feather > 1.5:
        score -= (feather - 1.5) * 3.0
    elif feather < 0.25:
        score -= 1.5

    if contrast >= 5.0:
        score += min(2.0, (contrast - 5.0) * 0.5)
    elif contrast < 4.0:
        score -= (4.0 - contrast) * 4.5

    return round(max(0.0, min(100.0, score)), 2)


def compute_parallax_displacement_pct(
    lateral_camera_travel_m: float,
    focal_length_mm: float,
    sensor_width_mm: float,
    z_depth_m: float,
    duration_sec: float,
) -> float:
    """Computes horizontal screen-width parallax displacement rate in %/s at depth Z.

    Formula:
        ``W_at_Z = z_depth_m * (sensor_width_mm / focal_length_mm)``
        ``rate_pct_per_sec = ((lateral_camera_travel_m / W_at_Z) * 100.0) / duration_sec``

    Never raises ``ZeroDivisionError``; fails closed to ``INVALID_PARALLAX_SENTINEL`` (100.0)
    on non-finite inputs, negative travel, or non-positive optical/time denominators.
    """
    ok_t, travel = _try_float(lateral_camera_travel_m)
    ok_fl, focal = _try_float(focal_length_mm)
    ok_sw, sensor = _try_float(sensor_width_mm)
    ok_z, z_m = _try_float(z_depth_m)
    ok_d, dur = _try_float(duration_sec)
    if not (ok_t and ok_fl and ok_sw and ok_z and ok_d):
        return INVALID_PARALLAX_SENTINEL
    if travel < 0.0 or focal <= 0.0 or sensor <= 0.0 or z_m <= 0.0 or dur <= 0.0:
        return INVALID_PARALLAX_SENTINEL
    if travel == 0.0:
        return 0.0

    denom = sensor * z_m * dur
    if denom <= 0.0 or not math.isfinite(denom):
        return INVALID_PARALLAX_SENTINEL
    rate = ((travel * focal) / denom) * 100.0
    if not math.isfinite(rate) or rate < 0.0:
        return INVALID_PARALLAX_SENTINEL
    return round(rate, 3)


def validate_z_plane_monotonicity(
    layers: List[Any],
    min_sep_m: float = MIN_Z_SEPARATION_M,
    near_clip_m: float = NEAR_CLIP_M,
) -> Tuple[bool, float]:
    """Validates strict Z-plane monotonicity, role depth ordering, separation & near-clip guard.

    Returns ``(is_valid, min_adjacent_separation_m)``. Supports both painter's back-to-front
    ordering (sky_backdrop -> foreground, decreasing Z) and front-to-back ordering (increasing Z),
    while strictly rejecting any Z-inversion, role-Z mismatch, tight spacing (< min_sep_m),
    or near-clip breach (< near_clip_m).
    """
    ok_ms, min_sep = _try_float(min_sep_m)
    ok_nc, near_clip = _try_float(near_clip_m)
    if not (ok_ms and ok_nc) or min_sep < 0.0 or near_clip <= 0.0:
        return (False, 0.0)
    if not layers:
        return (True, 0.0)

    z_vals: List[float] = []
    ranks: List[Optional[int]] = []
    for layer in layers:
        ok_z, z_f = _try_float(_get(layer, "z_depth_m", None))
        if not ok_z or z_f < near_clip:
            return (False, 0.0)
        z_vals.append(z_f)
        raw_role = _get(layer, "role", None)
        role_enum: Optional[StoryboardLayerRoleEnum] = None
        if isinstance(raw_role, StoryboardLayerRoleEnum):
            role_enum = raw_role
        elif raw_role is not None:
            try:
                role_enum = StoryboardLayerRoleEnum(str(raw_role).strip().lower())
            except ValueError:
                role_enum = None
        ranks.append(_ROLE_DEPTH_RANK.get(role_enum) if role_enum is not None else None)

    if len(z_vals) == 1:
        return (True, round(z_vals[0], 3))

    deltas = [z_vals[i] - z_vals[i + 1] for i in range(len(z_vals) - 1)]
    all_decreasing = all(d > 0.0 for d in deltas)
    all_increasing = all(d < 0.0 for d in deltas)
    min_abs_sep_raw = min(abs(d) for d in deltas)
    min_abs_sep = round(min_abs_sep_raw, 4)

    if not (all_decreasing or all_increasing):
        return (False, min_abs_sep)
    if min_abs_sep_raw < min_sep - 1e-9:
        return (False, min_abs_sep)

    # Verify semantic role depth consistency: deeper roles MUST have larger z_depth_m
    for i in range(len(z_vals)):
        for j in range(i + 1, len(z_vals)):
            ri, rj = ranks[i], ranks[j]
            if ri is not None and rj is not None and ri != rj:
                if ri > rj and (z_vals[i] - z_vals[j]) < min_sep - 1e-9:
                    return (False, min_abs_sep)
                if rj > ri and (z_vals[j] - z_vals[i]) < min_sep - 1e-9:
                    return (False, min_abs_sep)

    return (True, min_abs_sep)


def format_storyboard_layers_token(
    scene_spec_or_manifest: Any,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Formats the machine-parseable ``[STORYBOARD_LAYERS: ...]`` telemetry token (PM-FEAT-063)."""
    if isinstance(scene_spec_or_manifest, SceneStoryboardLayerSplitSpec):
        if scene_spec_or_manifest.storyboard_layers_token:
            return scene_spec_or_manifest.storyboard_layers_token
        clr = (
            scene_spec_or_manifest.clearance_status.value
            if hasattr(scene_spec_or_manifest.clearance_status, "value")
            else str(scene_spec_or_manifest.clearance_status)
        )
        return (
            f"[STORYBOARD_LAYERS: MODEL={scene_spec_or_manifest.image_model_ref} | "
            f"PLANES={len(scene_spec_or_manifest.layers)} | "
            f"ALPHA={float(scene_spec_or_manifest.min_alpha_integrity_score):.1f} | "
            f"HALO={float(scene_spec_or_manifest.max_halo_bleed_pct):.1f}% | "
            f"PARALLAX={float(scene_spec_or_manifest.max_parallax_shift_pct):.2f}%/s | "
            f"ANCHORS={int(scene_spec_or_manifest.unique_anchor_slots_used)}/3 | {clr}]"
        )

    if isinstance(scene_spec_or_manifest, MasterStoryboardLayersManifest):
        if scene_spec_or_manifest.storyboard_layers_token:
            return scene_spec_or_manifest.storyboard_layers_token
        clr = (
            scene_spec_or_manifest.clearance_status.value
            if hasattr(scene_spec_or_manifest.clearance_status, "value")
            else str(scene_spec_or_manifest.clearance_status)
        )
        return (
            f"[STORYBOARD_LAYERS: MODEL={scene_spec_or_manifest.image_model_ref} | "
            f"PLANES={int(scene_spec_or_manifest.total_layers_count)} | "
            f"ALPHA={float(scene_spec_or_manifest.min_alpha_integrity_score):.1f} | "
            f"HALO={float(scene_spec_or_manifest.max_halo_bleed_pct):.1f}% | "
            f"PARALLAX={float(scene_spec_or_manifest.max_parallax_shift_pct):.2f}%/s | "
            f"Z_MONO={'OK' if scene_spec_or_manifest.all_z_planes_monotonic else 'FAIL'} | {clr}]"
        )

    if isinstance(scene_spec_or_manifest, MasterProductionBible):
        existing = _get(scene_spec_or_manifest, "master_storyboard_layers", None)
        manifest = (
            existing
            if isinstance(existing, MasterStoryboardLayersManifest)
            else compile_storyboard_layers_manifest(scene_spec_or_manifest)
        )
        return format_storyboard_layers_token(manifest)

    sc_spec = _get(scene_spec_or_manifest, "storyboard_layers_spec", None) or _get(
        scene_spec_or_manifest, "storyboard_layers", None
    )
    if isinstance(sc_spec, SceneStoryboardLayerSplitSpec):
        return format_storyboard_layers_token(sc_spec)

    sc_idx = int(_get(scene_spec_or_manifest, "scene_index", None) or _get(scene_spec_or_manifest, "scene_number", 1) or 1)
    if bible is not None:
        existing = _get(bible, "master_storyboard_layers", None)
        manifest = (
            existing
            if isinstance(existing, MasterStoryboardLayersManifest)
            else compile_storyboard_layers_manifest(bible)
        )
        matched = next((s for s in manifest.scene_specs if int(s.scene_number) == sc_idx), None)
        if matched is not None:
            return format_storyboard_layers_token(matched)

    return (
        "[STORYBOARD_LAYERS: MODEL=gemini-3-pro-image | PLANES=5 | ALPHA=94.0 | "
        "HALO=0.8% | PARALLAX=3.20%/s | ANCHORS=3/3 | layers_locked]"
    )


def _extract_anchor_slots(bible: Any) -> Tuple[str, str, str]:
    assets = list(_get(bible, "nano_banana_assets", None) or [])
    slots: List[str] = []
    for asset in assets:
        cand_asset_id = str(_get(asset, "asset_id", "") or "").strip()
        cand_ref_slot = str(_get(asset, "reference_slot", "") or "").strip()
        chosen = cand_asset_id if cand_asset_id in VALID_ANCHOR_SLOTS else (
            cand_ref_slot if cand_ref_slot in VALID_ANCHOR_SLOTS else ""
        )
        if chosen and chosen not in slots:
            slots.append(chosen)
            if len(slots) >= 3:
                break
    if slots:
        env_slot = slots[0] if len(slots) >= 1 else ""
        hero_slot = slots[1] if len(slots) >= 2 else ""
        sku_slot = slots[2] if len(slots) >= 3 else ""
        return (env_slot, hero_slot, sku_slot)
    return ("<image_1>", "<image_2>", "<image_3>")


def _extract_focal_length_mm(scene: Any, bible: Any, default_mm: float) -> float:
    craft = _get(scene, "craft_camera", None)
    ok_c, fl_c = _try_float(_get(craft, "focal_length_mm", None))
    if ok_c and fl_c > 0.0:
        return fl_c
    lens = _get(scene, "optical_lens", None) or _get(bible, "master_lens_package", None)
    ok_l, fl_l = _try_float(_get(lens, "focal_length_mm", None))
    if ok_l and fl_l > 0.0:
        return fl_l
    return default_mm


def compile_storyboard_layers_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterStoryboardLayersManifest:
    """Compiles ``MasterStoryboardLayersManifest`` with 5-plane Z-decomposition, alpha QA & parallax checks."""
    arch = _resolve_domain_key(bible, domain_profile)
    base_prof = dict(_FALLBACK_DOMAIN_LAYER_PROFILES[arch])
    override = dict(domain_profile or {})
    merged = {**base_prof, **override}
    scene_overrides_raw = override.get("scene_overrides") or {}

    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    mode_obj = _get(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)
    mode_val = mode_obj.value if hasattr(mode_obj, "value") else str(mode_obj)
    is_mode_b = (
        mode_obj == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        or str(mode_val).lower() == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value
    )
    parallax_limit = MAX_PARALLAX_MODE_B_PCT if is_mode_b else MAX_PARALLAX_MODE_A_PCT
    image_model_ref = str(merged.get("image_model_ref") or DEFAULT_IMAGE_MODEL_REF).strip()

    scenes = list(_get(bible, "scenes", None) or [])
    attach_scenes = bool(scenes)
    if not scenes:
        scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Primary Multi-Layer Storyboard Plate",
                omni_prose_prompt=f"{title} multi-plane visual storyboard composition.",
            )
        ]

    env_slot, hero_slot, sku_slot = _extract_anchor_slots(bible)
    packshot = _get(bible, "master_product_packshot", None)
    packshot_ocr_ok = bool(_get(packshot, "ocr_legibility_passed", True)) if packshot is not None else True

    scene_specs: List[SceneStoryboardLayerSplitSpec] = []
    compliance_notes: List[str] = []
    prev_hero_z: Optional[float] = None
    all_mode_b_handoffs_ok = True

    for idx, sc in enumerate(scenes, start=1):
        sc_num = int(_get(sc, "scene_index", idx) or idx)
        sc_title = str(_get(sc, "scene_title", f"Scene {sc_num}") or f"Scene {sc_num}")
        sc_ov: Dict[str, Any] = {}
        if isinstance(scene_overrides_raw, dict):
            sc_ov = dict(scene_overrides_raw.get(sc_num) or scene_overrides_raw.get(str(sc_num)) or {})
        cfg = {**merged, **sc_ov}

        dur_sec = _parse_scene_duration_sec(sc, default_sec=8.0)
        raw_travel = cfg.get("lateral_camera_travel_m", base_prof["lateral_camera_travel_m"])
        ok_tr, travel_m = _try_float(raw_travel)
        if not ok_tr or travel_m < 0.0:
            travel_m = float(base_prof["lateral_camera_travel_m"])
        if is_mode_b and "lateral_camera_travel_m" not in sc_ov and "lateral_camera_travel_m" not in override:
            # Mode B continuous single-take cameras glide smoothly within <= 7.5%/s parallax budget
            travel_m = min(travel_m, 0.35)

        focal_mm = _extract_focal_length_mm(sc, bible, float(base_prof["focal_length_mm"]))
        if "focal_length_mm" in sc_ov or "focal_length_mm" in override:
            ok_fl, fl_ov = _try_float(cfg.get("focal_length_mm"))
            if ok_fl and fl_ov > 0.0:
                focal_mm = fl_ov
        ok_sw, sensor_w = _try_float(cfg.get("sensor_width_mm", base_prof["sensor_width_mm"]))
        if not ok_sw or sensor_w <= 0.0:
            sensor_w = 36.0

        ok_cr, contrast = _try_float(cfg.get("contrast_ratio", base_prof["contrast_ratio"]))
        if not ok_cr or contrast <= 0.0:
            contrast = 6.8

        ok_hl, base_halo = _try_float(cfg.get("base_halo_pct", base_prof["base_halo_pct"]))
        if not ok_hl or base_halo < 0.0:
            base_halo = 0.8
        ok_ft, base_feather = _try_float(cfg.get("base_feather_px", base_prof["base_feather_px"]))
        if not ok_ft or base_feather < 0.0:
            base_feather = 1.0

        z_map: Dict[StoryboardLayerRoleEnum, Tuple[float, float]] = dict(base_prof["z_planes"])
        if isinstance(cfg.get("z_planes"), dict):
            for rk, rv in cfg["z_planes"].items():
                try:
                    re_enum = rk if isinstance(rk, StoryboardLayerRoleEnum) else StoryboardLayerRoleEnum(str(rk).strip().lower())
                except ValueError:
                    continue
                if isinstance(rv, (tuple, list)) and len(rv) >= 2:
                    ok_z0, z0 = _try_float(rv[0])
                    ok_p0, p0 = _try_float(rv[1])
                    if ok_z0 and ok_p0:
                        z_map[re_enum] = (z0, p0)

        # Gentle per-scene depth drift: tightly bounded <= 0.15m in Mode B so Z-handoff <= 0.35m
        z_drift = ((idx - 1) % 3) * (0.10 if is_mode_b else 0.18)

        hero_bbox = _parse_bbox4(cfg.get("hero_bbox"), base_prof["hero_bbox"])
        sku_bbox = _parse_bbox4(cfg.get("sku_bbox"), base_prof["sku_bbox"])

        ordered_roles = [
            (
                StoryboardLayerRoleEnum.SKY_BACKDROP,
                AlphaMatteModeEnum.OPAQUE_PLATE,
                (0.0, 0.0, 1.0, 1.0),
                "",
                "normal",
                14,
                0.0,
                0.0,
            ),
            (
                StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE,
                AlphaMatteModeEnum.LUMA_KEY_CLEANPLATE,
                (0.0, 0.15, 1.0, 0.85),
                env_slot,
                "normal",
                22,
                base_halo * 0.85,
                base_feather,
            ),
            (
                StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT,
                AlphaMatteModeEnum.STRAIGHT_UNPREMULTIPLIED,
                hero_bbox,
                hero_slot,
                "normal",
                36,
                base_halo,
                base_feather,
            ),
            (
                StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT,
                AlphaMatteModeEnum.PREMULTIPLIED_LINEAR,
                sku_bbox,
                sku_slot,
                "normal",
                28,
                base_halo * 0.90,
                max(0.5, base_feather * 0.85),
            ),
            (
                StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND,
                AlphaMatteModeEnum.PREMULTIPLIED_LINEAR,
                (0.05, 0.05, 0.90, 0.90),
                "",
                "screen",
                16,
                base_halo * 1.05,
                base_feather * 1.1,
            ),
        ]

        layers: List[StoryboardLayerPlaneSpec] = []
        parallax_rates: List[float] = []
        hero_z_this_scene: Optional[float] = None
        hero_cutout_9x16_ok = True

        for plane_i, (role, alpha_mode, bbox, anchor_slot, blend, nodes, halo_v, feather_v) in enumerate(ordered_roles, start=1):
            base_z, p_fac = z_map[role]
            z_val = round(max(0.11, base_z + (z_drift if role in (StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT, StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT) else 0.0)), 3)
            if role == StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT:
                hero_z_this_scene = z_val

            bx, by, bw, bh = [round(max(0.0, min(1.0, _safe_float(v, 0.0))), 4) for v in bbox]
            in_9x16 = (
                _bbox_in_9x16_safe_zone(bx, by, bw, bh)
                if role in (StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT, StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT)
                else True
            )
            if role in (StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT, StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT) and not in_9x16:
                hero_cutout_9x16_ok = False

            alpha_score = (
                99.0
                if alpha_mode == AlphaMatteModeEnum.OPAQUE_PLATE
                else compute_alpha_edge_integrity(halo_v, feather_v, contrast)
            )
            layer_id = f"SC{sc_num:02d}-L{plane_i:02d}-{role.value.upper()}"
            svg_gid = _safe_svg_id(f"layer-sc{sc_num:02d}-{plane_i:02d}-{role.value}")

            plane = StoryboardLayerPlaneSpec(
                layer_id=layer_id,
                scene_number=sc_num,
                role=role,
                z_depth_m=z_val,
                parallax_factor=round(max(0.05, min(2.0, float(p_fac))), 3),
                alpha_mode=alpha_mode,
                edge_feather_px=round(max(0.0, float(feather_v)), 2),
                halo_bleed_pct=round(max(0.0, min(100.0, float(halo_v))), 2),
                alpha_edge_integrity_score=alpha_score,
                bbox_x_norm=bx,
                bbox_y_norm=by,
                bbox_w_norm=bw,
                bbox_h_norm=bh,
                in_9x16_safe_zone=in_9x16,
                anchor_slot_ref=anchor_slot,
                svg_group_id=svg_gid,
                blend_mode=blend,
                editable_vector_nodes=int(nodes),
            )
            layers.append(plane)

            # Parallax displacement rate evaluated for hero & midground planes (and foreground scaled by depth)
            if role in (
                StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE,
                StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT,
                StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT,
            ):
                p_rate = compute_parallax_displacement_pct(
                    lateral_camera_travel_m=travel_m,
                    focal_length_mm=focal_mm,
                    sensor_width_mm=sensor_w,
                    z_depth_m=z_val,
                    duration_sec=dur_sec,
                )
                parallax_rates.append(p_rate)

        z_mono_ok, min_z_sep = validate_z_plane_monotonicity(layers, min_sep_m=MIN_Z_SEPARATION_M, near_clip_m=NEAR_CLIP_M)
        min_alpha = round(min((l.alpha_edge_integrity_score for l in layers), default=0.0), 2)
        max_halo = round(max((l.halo_bleed_pct for l in layers), default=0.0), 2)
        max_parallax = round(max(parallax_rates, default=0.0), 3)
        unique_anchors = sorted({l.anchor_slot_ref for l in layers if l.anchor_slot_ref})
        unique_anchor_count = len(unique_anchors)

        sc_holds: List[str] = []
        sc_reviews: List[str] = []
        if not z_mono_ok:
            sc_holds.append(f"Z-plane monotonicity/near-clip violation (min_sep={min_z_sep:.2f}m)")
        if min_alpha < HOLD_ALPHA_INTEGRITY_SCORE:
            sc_holds.append(f"alpha_edge_integrity={min_alpha:.1f} < {HOLD_ALPHA_INTEGRITY_SCORE:.1f}")
        elif min_alpha < MIN_ALPHA_INTEGRITY_SCORE:
            sc_reviews.append(f"alpha_edge_integrity={min_alpha:.1f} < {MIN_ALPHA_INTEGRITY_SCORE:.1f}")
        if max_halo > HOLD_HALO_BLEED_PCT:
            sc_holds.append(f"halo_bleed={max_halo:.2f}% > {HOLD_HALO_BLEED_PCT:.1f}%")
        elif max_halo > MAX_HALO_BLEED_PCT:
            sc_reviews.append(f"halo_bleed={max_halo:.2f}% > {MAX_HALO_BLEED_PCT:.1f}%")
        if max_parallax > parallax_limit + 1e-6:
            sc_holds.append(f"parallax={max_parallax:.2f}%/s > {parallax_limit:.1f}%/s")
        if unique_anchor_count > 3:
            sc_holds.append(f"anchor slots {unique_anchor_count} > 3 ceiling")
        if not hero_cutout_9x16_ok:
            sc_reviews.append("hero/SKU cutout bbox extends outside 9:16 safe bounds")
        if not packshot_ocr_ok:
            sc_reviews.append("master_product_packshot OCR legibility unverified for SKU cutout")

        if is_mode_b and prev_hero_z is not None and hero_z_this_scene is not None:
            z_handoff_delta = abs(hero_z_this_scene - prev_hero_z)
            if z_handoff_delta > MAX_MODE_B_Z_HANDOFF_DELTA_M + 1e-6:
                all_mode_b_handoffs_ok = False
                sc_holds.append(
                    f"Mode B hero Z-handoff delta {z_handoff_delta:.2f}m > {MAX_MODE_B_Z_HANDOFF_DELTA_M:.2f}m"
                )
        prev_hero_z = hero_z_this_scene

        if sc_holds:
            sc_clearance = LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION
            sc_note = "HOLD: " + "; ".join(sc_holds)
            compliance_notes.append(f"SC{sc_num:02d}: {sc_note}")
        elif sc_reviews:
            sc_clearance = LayerSplitClearanceEnum.EDGE_REVIEW_REQUIRED
            sc_note = "REVIEW: " + "; ".join(sc_reviews)
            compliance_notes.append(f"SC{sc_num:02d}: {sc_note}")
        else:
            sc_clearance = LayerSplitClearanceEnum.LAYERS_LOCKED
            sc_note = (
                f"Locked {len(layers)} Z-planes via {image_model_ref}: min_sep={min_z_sep:.2f}m, "
                f"alpha={min_alpha:.1f}, halo={max_halo:.2f}%, parallax={max_parallax:.2f}%/s, "
                f"anchors={unique_anchor_count}/3."
            )

        sc_spec = SceneStoryboardLayerSplitSpec(
            scene_number=sc_num,
            scene_title=sc_title,
            image_model_ref=image_model_ref,
            layers=layers,
            z_monotonic_valid=z_mono_ok,
            min_z_separation_m=min_z_sep,
            min_alpha_integrity_score=min_alpha,
            max_halo_bleed_pct=max_halo,
            max_parallax_shift_pct=max_parallax,
            unique_anchor_slots_used=min(3, unique_anchor_count),
            hero_cutout_9x16_cleared=hero_cutout_9x16_ok,
            clearance_status=sc_clearance,
            storyboard_layers_token="",
            notes=sc_note,
        )
        sc_spec.storyboard_layers_token = format_storyboard_layers_token(sc_spec)
        scene_specs.append(sc_spec)

        if attach_scenes and isinstance(sc, ScenePromptSpec):
            sc.storyboard_layers_spec = sc_spec

    total_layers = sum(len(s.layers) for s in scene_specs)
    master_min_alpha = round(min((s.min_alpha_integrity_score for s in scene_specs), default=0.0), 2)
    master_max_halo = round(max((s.max_halo_bleed_pct for s in scene_specs), default=0.0), 2)
    master_max_parallax = round(max((s.max_parallax_shift_pct for s in scene_specs), default=0.0), 3)
    all_z_mono = all(s.z_monotonic_valid for s in scene_specs) and all_mode_b_handoffs_ok
    all_anchors_ok = all(s.unique_anchor_slots_used <= 3 for s in scene_specs)

    if any(s.clearance_status == LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION for s in scene_specs) or not all_z_mono:
        master_clearance = LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION
    elif any(s.clearance_status == LayerSplitClearanceEnum.EDGE_REVIEW_REQUIRED for s in scene_specs):
        master_clearance = LayerSplitClearanceEnum.EDGE_REVIEW_REQUIRED
    else:
        master_clearance = LayerSplitClearanceEnum.LAYERS_LOCKED

    all_cleared = master_clearance == LayerSplitClearanceEnum.LAYERS_LOCKED
    if not compliance_notes:
        compliance_notes.append(
            f"All {len(scene_specs)} scenes ({total_layers} Z-planes) locked with {image_model_ref}; "
            f"min alpha={master_min_alpha:.1f}, max halo={master_max_halo:.2f}%, max parallax={master_max_parallax:.2f}%/s."
        )

    manifest = MasterStoryboardLayersManifest(
        project_title=title,
        domain_archetype=arch,
        storytelling_mode=mode_val,
        image_model_ref=image_model_ref,
        total_layers_count=total_layers,
        min_alpha_integrity_score=master_min_alpha,
        max_halo_bleed_pct=master_max_halo,
        max_parallax_shift_pct=master_max_parallax,
        all_z_planes_monotonic=all_z_mono,
        all_anchor_ceilings_ok=all_anchors_ok,
        all_layers_cleared=all_cleared,
        clearance_status=master_clearance,
        scene_specs=scene_specs,
        storyboard_layers_token="",
        compliance_notes=compliance_notes,
    )
    manifest.storyboard_layers_token = format_storyboard_layers_token(manifest)
    return manifest


synthesize_storyboard_layers_manifest = compile_storyboard_layers_manifest


def _resolve_manifest(
    manifest_or_bible: Union[MasterStoryboardLayersManifest, MasterProductionBible],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterStoryboardLayersManifest:
    if isinstance(manifest_or_bible, MasterStoryboardLayersManifest):
        return manifest_or_bible
    existing = _get(manifest_or_bible, "master_storyboard_layers", None)
    if isinstance(existing, MasterStoryboardLayersManifest) and existing.scene_specs:
        return existing
    return compile_storyboard_layers_manifest(manifest_or_bible, domain_profile=domain_profile)


def export_storyboard_layer_stack_json(
    manifest: Union[MasterStoryboardLayersManifest, MasterProductionBible],
    output_dir: Union[str, Path],
) -> Path:
    """Exports ``MasterStoryboardLayersManifest`` to strict finite JSON (``allow_nan=False``)."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_dir, "storyboard_layer_stack.json")
    payload = json.dumps(resolved.model_dump(mode="json"), indent=2, allow_nan=False)
    target.write_text(payload, encoding="utf-8")
    return target


def export_layer_matte_inventory_csv(
    manifest: Union[MasterStoryboardLayersManifest, MasterProductionBible],
    output_dir: Union[str, Path],
) -> Path:
    """Exports per-plane alpha matte, Z-depth, parallax & 9:16 safe-zone inventory CSV."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_dir, "layer_matte_inventory.csv")
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_number",
        "scene_title",
        "layer_id",
        "role",
        "z_depth_m",
        "parallax_factor",
        "alpha_mode",
        "edge_feather_px",
        "halo_bleed_pct",
        "alpha_edge_integrity_score",
        "bbox_x_norm",
        "bbox_y_norm",
        "bbox_w_norm",
        "bbox_h_norm",
        "in_9x16_safe_zone",
        "anchor_slot_ref",
        "svg_group_id",
        "blend_mode",
        "editable_vector_nodes",
    ])
    for sc in resolved.scene_specs:
        for layer in sc.layers:
            role_val = layer.role.value if hasattr(layer.role, "value") else str(layer.role)
            alpha_val = layer.alpha_mode.value if hasattr(layer.alpha_mode, "value") else str(layer.alpha_mode)
            writer.writerow([
                int(layer.scene_number),
                _safe_csv_cell(sc.scene_title),
                _safe_csv_cell(layer.layer_id),
                _safe_csv_cell(role_val),
                f"{float(layer.z_depth_m):.3f}",
                f"{float(layer.parallax_factor):.3f}",
                _safe_csv_cell(alpha_val),
                f"{float(layer.edge_feather_px):.2f}",
                f"{float(layer.halo_bleed_pct):.2f}",
                f"{float(layer.alpha_edge_integrity_score):.2f}",
                f"{float(layer.bbox_x_norm):.4f}",
                f"{float(layer.bbox_y_norm):.4f}",
                f"{float(layer.bbox_w_norm):.4f}",
                f"{float(layer.bbox_h_norm):.4f}",
                str(bool(layer.in_9x16_safe_zone)),
                _safe_csv_cell(layer.anchor_slot_ref),
                _safe_csv_cell(layer.svg_group_id),
                _safe_csv_cell(layer.blend_mode),
                int(layer.editable_vector_nodes),
            ])
    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def _extract_safe_palette(bible: Any, domain_key: str) -> List[str]:
    fallbacks = list(
        _FALLBACK_DOMAIN_LAYER_PROFILES.get(domain_key, _FALLBACK_DOMAIN_LAYER_PROFILES["architectural_sanctuary"])[
            "palette_fallback"
        ]
    )
    raw_palette = _get(bible, "color_palette", None)
    colors: List[str] = []
    if isinstance(raw_palette, list):
        for item in raw_palette:
            hex_val = _get(item, "hex_code", None) if not isinstance(item, str) else item
            if hex_val:
                sanitized = _sanitize_hex_color(hex_val, "")
                if sanitized:
                    colors.append(sanitized)
    while len(colors) < 5:
        colors.append(fallbacks[len(colors) % len(fallbacks)])
    return colors[:5]


def export_layered_storyboard_svg(
    bible: Any,
    manifest: Optional[MasterStoryboardLayersManifest],
    output_dir: Union[str, Path],
) -> Path:
    """Exports an XML-valid multi-layer SVG storyboard plate with semantic <g> depth planes."""
    resolved = manifest if isinstance(manifest, MasterStoryboardLayersManifest) else _resolve_manifest(bible)
    target = _resolve_out_file(output_dir, "storyboard_layered_plate.svg")
    arch = _resolve_domain_key(bible)
    colors = _extract_safe_palette(bible, arch)

    width = 1280
    height = 720
    primary_scene = resolved.scene_specs[0] if resolved.scene_specs else None

    svg_lines: List[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" '
            f'data-image-model="{_esc_svg(resolved.image_model_ref)}" '
            f'data-project-title="{_esc_svg(resolved.project_title)}">'
        ),
        "  <defs>",
        '    <linearGradient id="sky-grad" x1="0%" y1="0%" x2="0%" y2="100%">',
        f'      <stop offset="0%" stop-color="{_sanitize_hex_color(colors[0], "#0B1020")}" />',
        f'      <stop offset="100%" stop-color="{_sanitize_hex_color(colors[1], "#1E293B")}" />',
        "    </linearGradient>",
        "  </defs>",
    ]

    role_colors = {
        StoryboardLayerRoleEnum.SKY_BACKDROP: colors[0],
        StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: colors[1],
        StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: colors[2],
        StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: colors[3],
        StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: colors[4],
    }

    layers_to_render = primary_scene.layers if primary_scene is not None else []
    for idx_l, layer in enumerate(layers_to_render):
        gid = _safe_svg_id(layer.svg_group_id, f"layer-{idx_l + 1}")
        role_val = layer.role.value if hasattr(layer.role, "value") else str(layer.role)
        alpha_val = layer.alpha_mode.value if hasattr(layer.alpha_mode, "value") else str(layer.alpha_mode)
        fill_hex = _sanitize_hex_color(role_colors.get(layer.role, colors[idx_l % len(colors)]), "#1E293B")
        rx = round(float(layer.bbox_x_norm) * width, 1)
        ry = round(float(layer.bbox_y_norm) * height, 1)
        rw = max(24.0, round(float(layer.bbox_w_norm) * width, 1))
        rh = max(24.0, round(float(layer.bbox_h_norm) * height, 1))

        svg_lines.append(
            f'  <g id="{_esc_svg(gid)}" '
            f'data-layer-id="{_esc_svg(layer.layer_id)}" '
            f'data-layer-role="{_esc_svg(role_val)}" '
            f'data-z-depth-m="{float(layer.z_depth_m):.3f}" '
            f'data-parallax-factor="{float(layer.parallax_factor):.3f}" '
            f'data-alpha-mode="{_esc_svg(alpha_val)}" '
            f'data-anchor-slot="{_esc_svg(layer.anchor_slot_ref)}">'
        )
        if layer.role == StoryboardLayerRoleEnum.SKY_BACKDROP:
            svg_lines.append(f'    <rect x="0" y="0" width="{width}" height="{height}" fill="url(#sky-grad)" />')
        elif layer.role == StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE:
            svg_lines.append(
                f'    <rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="{fill_hex}" fill-opacity="0.72" />'
            )
            svg_lines.append(
                f'    <line x1="0" y1="{round(height * 0.62, 1)}" x2="{width}" y2="{round(height * 0.62, 1)}" '
                f'stroke="{_sanitize_hex_color(colors[4], "#E2E8F0")}" stroke-opacity="0.35" stroke-width="2" />'
            )
        elif layer.role == StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT:
            svg_lines.append(
                f'    <rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="18" '
                f'fill="{fill_hex}" fill-opacity="0.82" stroke="#FFFFFF" stroke-opacity="0.75" stroke-width="2" />'
            )
        elif layer.role == StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT:
            svg_lines.append(
                f'    <rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="12" '
                f'fill="{fill_hex}" fill-opacity="0.88" stroke="#F8FAFC" stroke-width="2" stroke-dasharray="6 3" />'
            )
        else:
            svg_lines.append(
                f'    <rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="{fill_hex}" fill-opacity="0.10" '
                f'stroke="{fill_hex}" stroke-opacity="0.45" stroke-width="1.5" />'
            )

        label_text = (
            f"{layer.layer_id} | Z={float(layer.z_depth_m):.2f}m | P={float(layer.parallax_factor):.2f}x | "
            f"alpha={float(layer.alpha_edge_integrity_score):.1f}"
        )
        text_y = min(height - 16.0, ry + 26.0 + (idx_l * 4.0))
        svg_lines.append(
            f'    <text x="{round(rx + 14.0, 1)}" y="{round(text_y, 1)}" fill="#F8FAFC" '
            f'font-family="monospace" font-size="14">{_esc_svg(label_text)}</text>'
        )
        svg_lines.append("  </g>")

    # 9:16 Safe-Zone Guide Overlay
    sx = round(SAFE_9X16_X_MIN * width, 1)
    sy = round(SAFE_9X16_Y_MIN * height, 1)
    sw = round((SAFE_9X16_X_MAX - SAFE_9X16_X_MIN) * width, 1)
    sh = round((SAFE_9X16_Y_MAX - SAFE_9X16_Y_MIN) * height, 1)
    svg_lines.append(
        '  <g id="layer-safe-zone-9x16" data-layer-role="safe_zone_guide" '
        'data-z-depth-m="0.000" data-parallax-factor="0.000" data-alpha-mode="opaque_plate">'
    )
    svg_lines.append(
        f'    <rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="none" '
        f'stroke="#22D3EE" stroke-width="2" stroke-dasharray="8 6" />'
    )
    svg_lines.append(
        f'    <text x="{round(sx + 8.0, 1)}" y="{round(sy - 8.0, 1)}" fill="#22D3EE" '
        f'font-family="monospace" font-size="13">{_esc_svg(resolved.project_title)} — 9:16 SAFE ZONE</text>'
    )
    svg_lines.append("  </g>")
    svg_lines.append("</svg>")

    target.write_text("\n".join(svg_lines) + "\n", encoding="utf-8")
    return target


def export_layer_split_comp_brief_md(
    manifest: Union[MasterStoryboardLayersManifest, MasterProductionBible],
    output_dir: Union[str, Path],
) -> Path:
    """Exports Markdown compositing & layer-split brief to ``layer_split_comp_brief.md``."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_dir, "layer_split_comp_brief.md")
    clr = (
        resolved.clearance_status.value
        if hasattr(resolved.clearance_status, "value")
        else str(resolved.clearance_status)
    )
    lines = [
        f"# Multi-Layer Storyboard Decomposition & Alpha Matte Brief — {resolved.project_title}",
        "",
        f"- **Image Model Matrix Ref:** `{resolved.image_model_ref}`",
        f"- **Domain Archetype:** `{resolved.domain_archetype}`",
        f"- **Storytelling Mode:** `{resolved.storytelling_mode}`",
        f"- **Total Depth Planes:** {resolved.total_layers_count}",
        f"- **Min Alpha Edge Integrity:** {resolved.min_alpha_integrity_score:.2f} / 100.0",
        f"- **Max Halo Bleed:** {resolved.max_halo_bleed_pct:.2f}%",
        f"- **Max Parallax Displacement Rate:** {resolved.max_parallax_shift_pct:.2f}%/s",
        f"- **All Z-Planes Monotonic:** `{resolved.all_z_planes_monotonic}`",
        f"- **Anchor Ceiling (<= 3) OK:** `{resolved.all_anchor_ceilings_ok}`",
        f"- **Clearance Status:** `{clr}`",
        f"- **Telemetry Token:** `{resolved.storyboard_layers_token}`",
        "",
        "## Per-Scene Layer Stack Summary",
        "",
        "| Scene | Planes | Min Z Sep (m) | Min Alpha | Max Halo (%) | Max Parallax (%/s) | Anchors | 9:16 Safe | Status |",
        "|---:|---:|---:|---:|---:|---:|---:|:---:|---|",
    ]
    for sc in resolved.scene_specs:
        sc_clr = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        lines.append(
            f"| SC{sc.scene_number:02d} ({sc.scene_title}) | {len(sc.layers)} | {sc.min_z_separation_m:.2f} | "
            f"{sc.min_alpha_integrity_score:.1f} | {sc.max_halo_bleed_pct:.2f} | "
            f"{sc.max_parallax_shift_pct:.2f} | {sc.unique_anchor_slots_used}/3 | "
            f"{'YES' if sc.hero_cutout_9x16_cleared else 'NO'} | `{sc_clr}` |"
        )
    if resolved.compliance_notes:
        lines.extend(["", "## Compliance Notes", ""])
        for note in resolved.compliance_notes:
            lines.append(f"- {note}")

    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def export_storyboard_layers_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterStoryboardLayersManifest] = None,
) -> Dict[str, Path]:
    """Exports the complete PM-FEAT-063 multi-layer storyboard artifact bundle."""
    resolved = manifest if isinstance(manifest, MasterStoryboardLayersManifest) else _resolve_manifest(bible, domain_profile)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    return {
        "storyboard_layer_stack_json": export_storyboard_layer_stack_json(resolved, out_dir),
        "layer_matte_inventory_csv": export_layer_matte_inventory_csv(resolved, out_dir),
        "storyboard_layered_plate_svg": export_layered_storyboard_svg(bible, resolved, out_dir),
        "layer_split_comp_brief_md": export_layer_split_comp_brief_md(resolved, out_dir),
    }
