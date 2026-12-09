"""Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing Engine (PM-FEAT-062).

Pure-Python deterministic creative effectiveness & visual attention QA engine synthesizing:
- First-3-second hook retention scoring from luminance contrast delta, audio onset timing,
  brand entry timing, and kinetic motion energy.
- Per-cut normalized Euclidean saccade-jump continuity (`<= 0.45` Mode A / `<= 0.25` Mode B)
  and 9:16 social safe-zone fixation alignment (`x in [0.28, 0.72]`, `y in [0.14, 0.76]`).
- Cognitive clutter indexing from typography super word count, simultaneous focal zones, and
  foreground/background contrast separation (`<= 68.0` clearance gate).
- Full YouTube/Commercial ABCD (Attract, Brand, Connect, Direct) creative scorecard and exports.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    AbcdScorecardSpec,
    AttentionPlatformBenchmarkEnum,
    AttentionPretestVerdictEnum,
    MasterAttentionSaliencyManifest,
    MasterProductionBible,
    SaliencyFixationPointSpec,
    SaliencyFocusZoneEnum,
    SceneAttentionSaliencySpec,
    ScenePromptSpec,
    StorytellingMode,
)

MIN_HOOK_3S_SCORE: float = 72.0
BLOCK_HOOK_3S_SCORE: float = 60.0
MIN_BRAND_FIXATION_PCT: float = 22.0
BLOCK_BRAND_FIXATION_PCT: float = 15.0
MAX_COGNITIVE_CLUTTER_IDX: float = 68.0
BLOCK_COGNITIVE_CLUTTER_IDX: float = 80.0
MAX_SACCADE_MODE_A_NORM: float = 0.45
MAX_SACCADE_MODE_B_NORM: float = 0.25
SAFE_9X16_X_MIN: float = 0.28
SAFE_9X16_X_MAX: float = 0.72
SAFE_9X16_Y_MIN: float = 0.14
SAFE_9X16_Y_MAX: float = 0.76

_FALLBACK_DOMAIN_ATTENTION_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.YOUTUBE_ABCD,
        "primary_zone": SaliencyFocusZoneEnum.KINETIC_ACTION_VECTOR,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.86,
        "motion_energy": 0.84,
        "audio_onset_sec": 0.20,
        "brand_entry_sec": 1.40,
        "brand_fixation_pct": 32.5,
        "super_word_count": 4,
        "active_focal_zones": 2,
        "contrast_ratio": 7.5,
        "base_focal_xy": (0.50, 0.46),
    },
    "culinary_asmr": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.TIKTOK_REELS_9X16,
        "primary_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.84,
        "motion_energy": 0.72,
        "audio_onset_sec": 0.15,
        "brand_entry_sec": 1.20,
        "brand_fixation_pct": 36.0,
        "super_word_count": 3,
        "active_focal_zones": 2,
        "contrast_ratio": 7.2,
        "base_focal_xy": (0.50, 0.48),
    },
    "luxury_fashion": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.META_FEED_4X5,
        "primary_zone": SaliencyFocusZoneEnum.TALENT_GAZE_FACE,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.82,
        "motion_energy": 0.68,
        "audio_onset_sec": 0.25,
        "brand_entry_sec": 1.60,
        "brand_fixation_pct": 31.0,
        "super_word_count": 3,
        "active_focal_zones": 2,
        "contrast_ratio": 6.8,
        "base_focal_xy": (0.48, 0.42),
    },
    "kinetic_action": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.TIKTOK_REELS_9X16,
        "primary_zone": SaliencyFocusZoneEnum.KINETIC_ACTION_VECTOR,
        "end_zone": SaliencyFocusZoneEnum.TYPOGRAPHY_CTA_SUPER,
        "contrast_delta": 0.88,
        "motion_energy": 0.90,
        "audio_onset_sec": 0.18,
        "brand_entry_sec": 1.50,
        "brand_fixation_pct": 29.5,
        "super_word_count": 4,
        "active_focal_zones": 2,
        "contrast_ratio": 7.8,
        "base_focal_xy": (0.52, 0.45),
    },
    "tech_hardware": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.YOUTUBE_ABCD,
        "primary_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.87,
        "motion_energy": 0.74,
        "audio_onset_sec": 0.20,
        "brand_entry_sec": 1.10,
        "brand_fixation_pct": 38.0,
        "super_word_count": 4,
        "active_focal_zones": 2,
        "contrast_ratio": 8.2,
        "base_focal_xy": (0.50, 0.47),
    },
    "architectural_sanctuary": {
        "platform_benchmark": AttentionPlatformBenchmarkEnum.CTV_LIVING_ROOM,
        "primary_zone": SaliencyFocusZoneEnum.ARCHITECTURAL_VANISHING_POINT,
        "end_zone": SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
        "contrast_delta": 0.79,
        "motion_energy": 0.62,
        "audio_onset_sec": 0.30,
        "brand_entry_sec": 1.80,
        "brand_fixation_pct": 28.5,
        "super_word_count": 3,
        "active_focal_zones": 2,
        "contrast_ratio": 6.5,
        "base_focal_xy": (0.50, 0.46),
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


def _pick_enum(enum_cls: Any, raw: Any, default: Any) -> Any:
    if isinstance(raw, enum_cls):
        return raw
    if raw is None:
        return default
    key = str(raw).strip().lower()
    for member in enum_cls:
        if member.name.lower() == key or str(member.value).lower() == key:
            return member
    for member in enum_cls:
        if key and (key in member.name.lower() or key in str(member.value).lower()):
            return member
    return default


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


def _clamp01(val: Any, default: float = 0.5) -> Tuple[float, bool]:
    ok, f = _try_float(val)
    if not ok:
        return (default, True)
    if f < 0.0 or f > 1.0:
        return (max(0.0, min(1.0, f)), True)
    return (f, False)


def _sanitize_csv_cell(val: Any) -> str:
    """Neutralizes spreadsheet formula injection (including leading whitespace/control chars) for CSV cells."""
    raw = str(val if val is not None else "")
    text = re.sub(r"[\r\n\x00-\x1f]+", " ", raw).strip()
    if not text:
        return ""
    if text[0] in ("=", "+", "-", "@"):
        if not re.match(r"^[+-]?\d+(?:\.\d+)?$", text):
            return "'" + text
    return text


_csv_cell = _sanitize_csv_cell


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
    raw = domain_profile.get("domain_archetype") if domain_profile else None
    if not raw:
        raw = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw) or "").strip().lower()
    if arch_str in _FALLBACK_DOMAIN_ATTENTION_PROFILES:
        return arch_str
    corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
    if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor", "hypercar")):
        return "automotive_robotics"
    if any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "matcha")):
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


def _seconds_to_smpte(total_seconds: float, fps: int = 24, base_hour: int = 1) -> str:
    ok_fps, fps_f = _try_float(fps)
    safe_fps = max(1, int(fps_f) if ok_fps and fps_f > 0.0 else 24)
    ok_sec, sec_f = _try_float(total_seconds)
    sec = max(0.0, sec_f) if ok_sec else 0.0
    safe_hour = int(base_hour) if not isinstance(base_hour, bool) and isinstance(base_hour, int) else 1
    total_frames = int(round(sec * safe_fps))
    ff = total_frames % safe_fps
    rem_sec = total_frames // safe_fps
    ss = rem_sec % 60
    rem_min = rem_sec // 60
    mm = rem_min % 60
    hh = (safe_hour + (rem_min // 60)) % 24
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _is_in_9x16_safe_zone(x_norm: float, y_norm: float) -> bool:
    return (
        SAFE_9X16_X_MIN <= x_norm <= SAFE_9X16_X_MAX
        and SAFE_9X16_Y_MIN <= y_norm <= SAFE_9X16_Y_MAX
    )


def compute_first_3s_hook_score(
    contrast_delta: float,
    audio_onset_sec: float,
    brand_entry_sec: float,
    motion_energy: float,
) -> float:
    """Computes deterministic 0.0-100.0 First-3-Second hook-retention score.

    Rewards strong luminance contrast delta and kinetic motion energy; penalizes delayed
    audio onset (> 0.5s), late brand entry (> 2.5s), and negative/non-finite inputs.
    """
    ok_c, c_raw = _try_float(contrast_delta)
    ok_a, a_raw = _try_float(audio_onset_sec)
    ok_b, b_raw = _try_float(brand_entry_sec)
    ok_m, m_raw = _try_float(motion_energy)
    if not (ok_c and ok_a and ok_b and ok_m):
        return 0.0

    neg_penalty = 0.0
    for val in (c_raw, a_raw, b_raw, m_raw):
        if val < 0.0:
            neg_penalty += 25.0

    c_norm = max(0.0, min(1.0, c_raw))
    m_norm = max(0.0, min(1.0, m_raw))
    a_sec = max(0.0, a_raw)
    b_sec = max(0.0, b_raw)

    score = 42.0 + (30.0 * c_norm) + (26.0 * m_norm)
    if a_sec > 0.5:
        score -= min(24.0, (a_sec - 0.5) * 14.0)
    elif a_raw >= 0.0 and a_sec <= 0.35:
        score += 2.0

    if b_sec > 2.5:
        score -= min(26.0, (b_sec - 2.5) * 8.0)
    elif b_raw >= 0.0 and b_sec <= 2.0:
        score += 2.0

    score -= neg_penalty
    return round(max(0.0, min(100.0, score)), 2)


def compute_saccade_jump_norm(
    prev_xy: Tuple[float, float],
    curr_xy: Tuple[float, float],
) -> float:
    """Computes clamped normalized Euclidean gaze saccade jump in [0.0, 1.4142]."""
    try:
        px_raw, py_raw = prev_xy[0], prev_xy[1]
    except Exception:
        px_raw, py_raw = 0.5, 0.5
    try:
        cx_raw, cy_raw = curr_xy[0], curr_xy[1]
    except Exception:
        cx_raw, cy_raw = 0.5, 0.5

    x1, _ = _clamp01(px_raw, 0.5)
    y1, _ = _clamp01(py_raw, 0.5)
    x2, _ = _clamp01(cx_raw, 0.5)
    y2, _ = _clamp01(cy_raw, 0.5)
    dist = math.hypot(x2 - x1, y2 - y1)
    if not math.isfinite(dist):
        return 0.0
    return round(max(0.0, min(math.sqrt(2.0), dist)), 4)


def compute_cognitive_clutter_index(
    super_word_count: int,
    active_focal_zones: int,
    contrast_ratio: float,
) -> float:
    """Computes deterministic 0.0-100.0 visual cognitive clutter index (gate <= 68.0)."""
    ok_w, w_raw = _try_float(super_word_count)
    ok_z, z_raw = _try_float(active_focal_zones)
    ok_cr, cr_raw = _try_float(contrast_ratio)
    if not (ok_w and ok_z and ok_cr):
        return 100.0

    words = max(0, int(round(w_raw)))
    zones = max(0, int(round(z_raw)))
    cr = max(1.0, min(21.0, cr_raw))

    clutter = 28.0 + min(52.0, words * 1.15) + min(42.0, max(0, zones - 1) * 9.5)
    if cr >= 3.0:
        clutter -= min(9.0, (cr - 3.0) * 1.2)
    else:
        clutter += (3.0 - cr) * 8.0

    return round(max(0.0, min(100.0, clutter)), 2)


def evaluate_abcd_pillars(
    bible: MasterProductionBible,
    scene_specs: List[SceneAttentionSaliencySpec],
    brand_entry_sec: float = 1.5,
) -> AbcdScorecardSpec:
    """Computes the YouTube/Commercial ABCD (Attract, Brand, Connect, Direct) scorecard."""
    ok_be, b_entry = _try_float(brand_entry_sec)
    if not ok_be or b_entry < 0.0:
        b_entry = 4.0

    if not scene_specs:
        return AbcdScorecardSpec(
            attract_score=0.0,
            brand_score=0.0,
            connect_score=0.0,
            direct_score=0.0,
            composite_abcd_score=0.0,
            brand_entry_sec=round(b_entry, 2),
            first_3s_scroll_stop_pct=0.0,
        )

    first_hook = float(scene_specs[0].hook_3s_score)
    early_clutter = float(scene_specs[0].cognitive_clutter_idx)
    attract = max(0.0, min(100.0, first_hook - max(0.0, early_clutter - MAX_COGNITIVE_CLUTTER_IDX) * 0.6))

    mean_fix = sum(float(s.brand_fixation_pct) for s in scene_specs) / len(scene_specs)
    brand_base = min(100.0, 48.0 + mean_fix * 1.35)
    if b_entry > 2.5:
        brand_base -= min(28.0, (b_entry - 2.5) * 7.5)
    brand = max(0.0, min(100.0, brand_base))

    max_saccade = max((float(s.saccade_jump_norm) for s in scene_specs), default=0.0)
    mean_audio_onset = sum(float(s.audio_onset_sec) for s in scene_specs) / len(scene_specs)
    connect_raw = 92.0 - (max_saccade * 48.0) - max(0.0, mean_audio_onset - 0.5) * 10.0
    if len(list(_get(bible, "scenes", None) or [])) >= 2:
        connect_raw += 2.0
    connect = max(0.0, min(100.0, connect_raw))

    last_sc = scene_specs[-1]
    direct_raw = 90.0 - max(0.0, float(last_sc.cognitive_clutter_idx) - 55.0) * 0.85
    if int(last_sc.super_word_count) > 12:
        direct_raw -= min(25.0, (int(last_sc.super_word_count) - 12) * 1.5)
    if float(last_sc.brand_fixation_pct) >= MIN_BRAND_FIXATION_PCT:
        direct_raw += 3.0
    direct = max(0.0, min(100.0, direct_raw))

    composite = round(0.30 * attract + 0.30 * brand + 0.20 * connect + 0.20 * direct, 2)
    scroll_stop = round(max(0.0, min(99.0, attract * 0.92)), 2)

    return AbcdScorecardSpec(
        attract_score=round(attract, 2),
        brand_score=round(brand, 2),
        connect_score=round(connect, 2),
        direct_score=round(direct, 2),
        composite_abcd_score=composite,
        brand_entry_sec=round(b_entry, 2),
        first_3s_scroll_stop_pct=scroll_stop,
    )


def format_attention_saliency_token(
    spec: Any,
    abcd_score: Optional[float] = None,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Formats the machine-parseable ``[ATTENTION_QA: ...]`` telemetry token (PM-FEAT-062)."""
    if isinstance(spec, SceneAttentionSaliencySpec):
        if spec.attention_saliency_token:
            return spec.attention_saliency_token
        if abcd_score is not None:
            ok_a, abcd_val = _try_float(abcd_score)
            abcd_val = max(0.0, min(100.0, abcd_val)) if ok_a else 80.0
        elif bible is not None and getattr(bible, "master_attention_saliency", None) is not None:
            abcd_val = float(bible.master_attention_saliency.abcd_scorecard.composite_abcd_score)
        else:
            brand_est = min(100.0, 48.0 + float(spec.brand_fixation_pct) * 1.35)
            clutter_est = max(0.0, 100.0 - float(spec.cognitive_clutter_idx))
            abcd_val = round(
                max(0.0, min(100.0, 0.45 * float(spec.hook_3s_score) + 0.35 * brand_est + 0.20 * clutter_est)),
                1,
            )
        verdict_val = spec.pretest_verdict.value if hasattr(spec.pretest_verdict, "value") else str(spec.pretest_verdict)
        return (
            f"[ATTENTION_QA: HOOK={float(spec.hook_3s_score):.1f} | "
            f"FIX={float(spec.brand_fixation_pct):.1f}% | "
            f"CLUTTER={float(spec.cognitive_clutter_idx):.1f} | "
            f"SACCADE={float(spec.saccade_jump_norm):.2f} | "
            f"ABCD={abcd_val:.1f} | {verdict_val}]"
        )

    if isinstance(spec, MasterAttentionSaliencyManifest):
        if spec.attention_saliency_token:
            return spec.attention_saliency_token
        verdict_val = spec.pretest_verdict.value if hasattr(spec.pretest_verdict, "value") else str(spec.pretest_verdict)
        abcd_val = float(spec.abcd_scorecard.composite_abcd_score)
        return (
            f"[ATTENTION_QA: HOOK={float(spec.hook_3s_score):.1f} | "
            f"FIX={float(spec.mean_brand_fixation_pct):.1f}% | "
            f"CLUTTER={float(spec.max_cognitive_clutter_idx):.1f} | "
            f"SACCADE={float(spec.max_saccade_jump_norm):.2f} | "
            f"ABCD={abcd_val:.1f} | {verdict_val}]"
        )

    if isinstance(spec, MasterProductionBible):
        existing = _get(spec, "master_attention_saliency", None) or _get(spec, "attention_saliency", None)
        manifest = existing if isinstance(existing, MasterAttentionSaliencyManifest) else compile_attention_saliency_manifest(spec)
        return format_attention_saliency_token(manifest)

    sc_spec = _get(spec, "attention_saliency_spec", None) or _get(spec, "attention_saliency", None)
    if isinstance(sc_spec, SceneAttentionSaliencySpec):
        return format_attention_saliency_token(sc_spec, abcd_score=abcd_score, bible=bible)

    sc_idx = int(_get(spec, "scene_index", None) or _get(spec, "scene_number", 1) or 1)
    if bible is not None:
        existing = _get(bible, "master_attention_saliency", None)
        manifest = existing if isinstance(existing, MasterAttentionSaliencyManifest) else compile_attention_saliency_manifest(bible)
        matched = next((s for s in manifest.scene_specs if int(s.scene_number) == sc_idx), None)
        if matched is not None:
            return format_attention_saliency_token(
                matched,
                abcd_score=manifest.abcd_scorecard.composite_abcd_score,
                bible=bible,
            )

    return "[ATTENTION_QA: HOOK=85.0 | FIX=32.0% | CLUTTER=38.0 | SACCADE=0.08 | ABCD=84.0 | pretest_cleared]"


def _classify_verdict(
    hook_score: float,
    brand_fixation_pct: float,
    clutter_idx: float,
    saccade_jump: float,
    max_saccade_limit: float,
    in_9x16_safe_zone: bool = True,
) -> AttentionPretestVerdictEnum:
    if (
        hook_score < BLOCK_HOOK_3S_SCORE
        or brand_fixation_pct < BLOCK_BRAND_FIXATION_PCT
        or clutter_idx > BLOCK_COGNITIVE_CLUTTER_IDX
    ):
        return AttentionPretestVerdictEnum.BLOCKED_LOW_ATTENTION
    if (
        hook_score < MIN_HOOK_3S_SCORE
        or brand_fixation_pct < MIN_BRAND_FIXATION_PCT
        or clutter_idx > MAX_COGNITIVE_CLUTTER_IDX
        or saccade_jump > max_saccade_limit
        or not in_9x16_safe_zone
    ):
        return AttentionPretestVerdictEnum.OPTIMIZE_HOOK_OR_CLUTTER
    return AttentionPretestVerdictEnum.PRETEST_CLEARED


def compile_attention_saliency_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: int = 24,
) -> MasterAttentionSaliencyManifest:
    """Compiles ``MasterAttentionSaliencyManifest`` with 3s hook, saliency heatmap, clutter & ABCD QA (PM-FEAT-062)."""
    arch = _resolve_domain_key(bible, domain_profile)
    base_prof = dict(_FALLBACK_DOMAIN_ATTENTION_PROFILES[arch])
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
    max_saccade_limit = MAX_SACCADE_MODE_B_NORM if is_mode_b else MAX_SACCADE_MODE_A_NORM

    platform_benchmark = _pick_enum(
        AttentionPlatformBenchmarkEnum,
        merged.get("platform_benchmark"),
        base_prof["platform_benchmark"],
    )

    scenes = list(_get(bible, "scenes", None) or [])
    attach_scenes = bool(scenes)
    if not scenes:
        scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Hero Hook & Brand Reveal",
                omni_prose_prompt=f"{title} high-contrast commercial hook and hero packshot.",
            )
        ]

    # Pull motion-graphics super word counts if available and not explicitly overridden
    reframe_manifest = _get(bible, "master_reframe_manifest", None) or _get(bible, "reframe_manifest", None)
    reframe_by_idx: Dict[int, Any] = {
        int(_get(sr, "scene_index", 0) or 0): sr
        for sr in list(_get(reframe_manifest, "scene_reframes", None) or [])
    }

    base_x, base_y = base_prof["base_focal_xy"]
    scene_specs: List[SceneAttentionSaliencySpec] = []
    fixation_points: List[SaliencyFixationPointSpec] = []
    optimization_notes: List[str] = []

    raw_brand_entry = merged.get("brand_entry_sec", base_prof["brand_entry_sec"])
    ok_be, safe_brand_entry = _try_float(raw_brand_entry)
    if not ok_be:
        safe_brand_entry = 4.0
        optimization_notes.append("Non-finite brand_entry_sec defaulted to 4.0s penalty.")

    prev_xy: Optional[Tuple[float, float]] = None
    cursor_sec = 0.0
    total_scenes = len(scenes)

    for idx, sc in enumerate(scenes, start=1):
        sc_num = int(_get(sc, "scene_index", idx) or idx)
        sc_ov = {}
        if isinstance(scene_overrides_raw, dict):
            sc_ov = dict(scene_overrides_raw.get(sc_num) or scene_overrides_raw.get(str(sc_num)) or {})
        cfg = {**merged, **sc_ov}

        sc_platform = _pick_enum(
            AttentionPlatformBenchmarkEnum,
            cfg.get("platform_benchmark"),
            platform_benchmark,
        )
        default_zone = base_prof["end_zone"] if idx == total_scenes else base_prof["primary_zone"]
        primary_zone = _pick_enum(
            SaliencyFocusZoneEnum,
            cfg.get("primary_zone"),
            default_zone,
        )

        # Focal coordinates: prefer explicit override, else reframe center_of_interest, else gentle domain drift
        drift_step = 0.025 if is_mode_b else 0.045
        default_x = round(max(SAFE_9X16_X_MIN + 0.04, min(SAFE_9X16_X_MAX - 0.04, base_x + ((idx - 1) % 3 - 1) * drift_step)), 3)
        default_y = round(max(SAFE_9X16_Y_MIN + 0.06, min(SAFE_9X16_Y_MAX - 0.06, base_y + ((idx % 2) * 0.03 - 0.015))), 3)

        sr_ref = reframe_by_idx.get(sc_num) or _get(sc, "reframe_spec", None)
        if sr_ref is not None and "focal_x_norm" not in cfg and "focal_x_norm" not in sc_ov:
            ok_rx, rx = _try_float(_get(sr_ref, "center_of_interest_x", default_x))
            if ok_rx and SAFE_9X16_X_MIN <= rx <= SAFE_9X16_X_MAX:
                default_x = round(rx, 3)
        if sr_ref is not None and "focal_y_norm" not in cfg and "focal_y_norm" not in sc_ov:
            ok_ry, ry = _try_float(_get(sr_ref, "center_of_interest_y", default_y))
            if ok_ry and SAFE_9X16_Y_MIN <= ry <= SAFE_9X16_Y_MAX:
                default_y = round(ry, 3)

        invalid_attention_input = False
        has_fx_override = "focal_x_norm" in sc_ov or "focal_x_norm" in override
        has_fy_override = "focal_y_norm" in sc_ov or "focal_y_norm" in override

        if has_fx_override:
            ok_fx_ov, raw_fx_f = _try_float(cfg.get("focal_x_norm"))
            if not ok_fx_ov:
                fx = 0.0
                fx_clamped = True
                invalid_attention_input = True
                optimization_notes.append(
                    f"SC{sc_num:02d}: Non-finite/non-numeric focal_x_norm defaulted to failing sentinel 0.0."
                )
            else:
                fx, fx_clamped = _clamp01(raw_fx_f, 0.0)
        else:
            fx, fx_clamped = _clamp01(default_x, 0.5)

        if has_fy_override:
            ok_fy_ov, raw_fy_f = _try_float(cfg.get("focal_y_norm"))
            if not ok_fy_ov:
                fy = 0.0
                fy_clamped = True
                invalid_attention_input = True
                optimization_notes.append(
                    f"SC{sc_num:02d}: Non-finite/non-numeric focal_y_norm defaulted to failing sentinel 0.0."
                )
            else:
                fy, fy_clamped = _clamp01(raw_fy_f, 0.0)
        else:
            fy, fy_clamped = _clamp01(default_y, 0.46)

        fx = round(fx, 4)
        fy = round(fy, 4)
        if (fx_clamped or fy_clamped) and not invalid_attention_input:
            optimization_notes.append(
                f"SC{sc_num:02d}: Clamped out-of-bounds focal coordinates to ({fx:.2f}, {fy:.2f})."
            )

        if "saccade_jump_norm" in sc_ov or "saccade_jump_norm" in override:
            ok_sj, sj_val = _try_float(cfg.get("saccade_jump_norm"))
            if ok_sj:
                saccade = round(max(0.0, min(1.4142, sj_val)), 4)
            else:
                saccade = 1.4142
                invalid_attention_input = True
                optimization_notes.append(
                    f"SC{sc_num:02d}: Non-finite/non-numeric saccade_jump_norm defaulted to failing sentinel 1.4142."
                )
        elif prev_xy is None:
            saccade = 0.0
        else:
            saccade = compute_saccade_jump_norm(prev_xy, (fx, fy))
        prev_xy = (fx, fy)

        raw_contrast = cfg.get("contrast_delta", base_prof["contrast_delta"])
        raw_motion = cfg.get("motion_energy", base_prof["motion_energy"])
        raw_audio = cfg.get("audio_onset_sec", base_prof["audio_onset_sec"])
        raw_be = cfg.get("brand_entry_sec", safe_brand_entry)

        if "hook_3s_score" in sc_ov or "hook_3s_score" in override:
            ok_hk, hk_val = _try_float(cfg.get("hook_3s_score"))
            hook_score = round(max(0.0, min(100.0, hk_val)), 2) if ok_hk else 0.0
        else:
            hook_score = compute_first_3s_hook_score(raw_contrast, raw_audio, raw_be, raw_motion)

        ok_aud, safe_audio_onset = _try_float(raw_audio)
        if not ok_aud or safe_audio_onset < 0.0:
            safe_audio_onset = 0.0

        # Super word count: prefer explicit override, else read motion_graphics_spec cues
        default_words = int(base_prof["super_word_count"])
        sc_gfx = _get(sc, "motion_graphics_spec", None)
        has_word_override = "super_word_count" in override or "super_word_count" in sc_ov
        if sc_gfx is not None and not has_word_override:
            cues = list(_get(sc_gfx, "cues", None) or [])
            if cues:
                cue_words = sum(len(str(_get(c, "copy_text", "") or "").split()) for c in cues)
                if cue_words > 0:
                    default_words = cue_words

        raw_words = cfg.get("super_word_count", default_words) if has_word_override else default_words
        ok_w, w_f = _try_float(raw_words)
        super_words = max(0, int(round(w_f))) if ok_w else 0

        raw_zones = cfg.get("active_focal_zones", base_prof["active_focal_zones"])
        raw_cr = cfg.get("contrast_ratio", base_prof["contrast_ratio"])

        if "cognitive_clutter_idx" in sc_ov or "cognitive_clutter_idx" in override:
            ok_cl, cl_val = _try_float(cfg.get("cognitive_clutter_idx"))
            clutter_idx = round(max(0.0, min(100.0, cl_val)), 2) if ok_cl else 100.0
        else:
            clutter_idx = compute_cognitive_clutter_index(raw_words, raw_zones, raw_cr)

        raw_fix = cfg.get("brand_fixation_pct", base_prof["brand_fixation_pct"])
        ok_fxp, fxp_val = _try_float(raw_fix)
        brand_fix = round(max(0.0, min(100.0, fxp_val)), 2) if ok_fxp else 0.0

        in_safe_9x16 = _is_in_9x16_safe_zone(fx, fy) and not (
            (has_fx_override and not _try_float(cfg.get("focal_x_norm"))[0])
            or (has_fy_override and not _try_float(cfg.get("focal_y_norm"))[0])
        )
        verdict = _classify_verdict(
            hook_score=hook_score,
            brand_fixation_pct=brand_fix,
            clutter_idx=clutter_idx,
            saccade_jump=saccade,
            max_saccade_limit=max_saccade_limit,
            in_9x16_safe_zone=in_safe_9x16,
        )
        if invalid_attention_input and verdict == AttentionPretestVerdictEnum.PRETEST_CLEARED:
            verdict = AttentionPretestVerdictEnum.OPTIMIZE_HOOK_OR_CLUTTER

        sc_issues: List[str] = []
        if hook_score < MIN_HOOK_3S_SCORE:
            sc_issues.append(f"3s hook {hook_score:.1f} < {MIN_HOOK_3S_SCORE:.0f}")
        if brand_fix < MIN_BRAND_FIXATION_PCT:
            sc_issues.append(f"brand fixation {brand_fix:.1f}% < {MIN_BRAND_FIXATION_PCT:.0f}%")
        if clutter_idx > MAX_COGNITIVE_CLUTTER_IDX:
            sc_issues.append(f"clutter {clutter_idx:.1f} > {MAX_COGNITIVE_CLUTTER_IDX:.0f}")
        if saccade > max_saccade_limit:
            sc_issues.append(f"saccade {saccade:.2f} > {max_saccade_limit:.2f}")
        if not in_safe_9x16:
            sc_issues.append(f"focal ({fx:.2f}, {fy:.2f}) outside 9:16 safe zone")
        if invalid_attention_input:
            sc_issues.append("invalid/non-finite attention override input")

        if sc_issues:
            note_txt = "OPTIMIZE: " + "; ".join(sc_issues)
            optimization_notes.append(f"SC{sc_num:02d}: {note_txt}")
        else:
            note_txt = (
                f"Cleared {sc_platform.value}: hook={hook_score:.1f}, brand_fix={brand_fix:.1f}%, "
                f"clutter={clutter_idx:.1f}, saccade={saccade:.2f}, focal=({fx:.2f},{fy:.2f})."
            )

        sc_spec = SceneAttentionSaliencySpec(
            scene_number=sc_num,
            platform_benchmark=sc_platform,
            hook_3s_score=hook_score,
            brand_fixation_pct=brand_fix,
            cognitive_clutter_idx=clutter_idx,
            saccade_jump_norm=saccade,
            focal_x_norm=fx,
            focal_y_norm=fy,
            primary_zone=primary_zone,
            audio_onset_sec=round(safe_audio_onset, 3),
            super_word_count=super_words,
            pretest_verdict=verdict,
            attention_saliency_token="",
            notes=note_txt,
        )
        scene_specs.append(sc_spec)

        # Primary & secondary fixation hotspots for heatmap CSV
        fixation_points.append(
            SaliencyFixationPointSpec(
                scene_number=sc_num,
                timecode_smpte=_seconds_to_smpte(cursor_sec + 1.0, fps=fps, base_hour=1),
                x_norm=fx,
                y_norm=fy,
                fixation_weight_pct=round(max(brand_fix, 42.0), 2),
                zone=primary_zone,
                in_9x16_safe_zone=in_safe_9x16,
                label=f"SC{sc_num:02d} Primary {primary_zone.value}",
            )
        )
        sec_x = round(max(SAFE_9X16_X_MIN + 0.03, min(SAFE_9X16_X_MAX - 0.03, fx + (0.06 if fx <= 0.5 else -0.06))), 4)
        sec_y = round(max(SAFE_9X16_Y_MIN + 0.04, min(SAFE_9X16_Y_MAX - 0.04, fy + 0.08)), 4)
        fixation_points.append(
            SaliencyFixationPointSpec(
                scene_number=sc_num,
                timecode_smpte=_seconds_to_smpte(cursor_sec + 3.0, fps=fps, base_hour=1),
                x_norm=sec_x,
                y_norm=sec_y,
                fixation_weight_pct=brand_fix,
                zone=SaliencyFocusZoneEnum.HERO_SKU_PACKSHOT,
                in_9x16_safe_zone=_is_in_9x16_safe_zone(sec_x, sec_y),
                label=f"SC{sc_num:02d} Brand SKU Lock",
            )
        )

        cursor_sec += _parse_scene_duration_sec(sc, default_sec=8.0)

    abcd_scorecard = evaluate_abcd_pillars(bible, scene_specs, brand_entry_sec=safe_brand_entry)
    for idx, sc_spec in enumerate(scene_specs):
        sc_spec.attention_saliency_token = format_attention_saliency_token(
            sc_spec,
            abcd_score=abcd_scorecard.composite_abcd_score,
        )
        if attach_scenes and idx < len(scenes) and isinstance(scenes[idx], ScenePromptSpec):
            scenes[idx].attention_saliency_spec = sc_spec

    master_hook = round(scene_specs[0].hook_3s_score, 2) if scene_specs else 0.0
    mean_brand_fix = round(
        sum(s.brand_fixation_pct for s in scene_specs) / max(1, len(scene_specs)),
        2,
    )
    max_clutter = round(max((s.cognitive_clutter_idx for s in scene_specs), default=0.0), 2)
    max_saccade = round(max((s.saccade_jump_norm for s in scene_specs), default=0.0), 4)

    if (
        any(s.pretest_verdict == AttentionPretestVerdictEnum.BLOCKED_LOW_ATTENTION for s in scene_specs)
        or master_hook < BLOCK_HOOK_3S_SCORE
        or mean_brand_fix < BLOCK_BRAND_FIXATION_PCT
        or max_clutter > BLOCK_COGNITIVE_CLUTTER_IDX
    ):
        master_verdict = AttentionPretestVerdictEnum.BLOCKED_LOW_ATTENTION
    elif (
        any(s.pretest_verdict == AttentionPretestVerdictEnum.OPTIMIZE_HOOK_OR_CLUTTER for s in scene_specs)
        or master_hook < MIN_HOOK_3S_SCORE
        or mean_brand_fix < MIN_BRAND_FIXATION_PCT
        or max_clutter > MAX_COGNITIVE_CLUTTER_IDX
        or max_saccade > max_saccade_limit
    ):
        master_verdict = AttentionPretestVerdictEnum.OPTIMIZE_HOOK_OR_CLUTTER
    else:
        master_verdict = AttentionPretestVerdictEnum.PRETEST_CLEARED

    all_cleared = master_verdict == AttentionPretestVerdictEnum.PRETEST_CLEARED
    if not optimization_notes:
        optimization_notes.append(
            f"All {len(scene_specs)} scenes cleared {platform_benchmark.value} pre-test "
            f"(3s hook={master_hook:.1f}, mean brand fixation={mean_brand_fix:.1f}%, ABCD={abcd_scorecard.composite_abcd_score:.1f})."
        )

    manifest = MasterAttentionSaliencyManifest(
        project_title=title,
        commercial_domain=arch,
        storytelling_mode=mode_val,
        platform_benchmark=platform_benchmark,
        attention_saliency_token="",
        hook_3s_score=master_hook,
        mean_brand_fixation_pct=mean_brand_fix,
        max_cognitive_clutter_idx=max_clutter,
        max_saccade_jump_norm=max_saccade,
        abcd_scorecard=abcd_scorecard,
        pretest_verdict=master_verdict,
        all_attention_cleared=all_cleared,
        scene_specs=scene_specs,
        fixation_points=fixation_points,
        optimization_notes=optimization_notes,
    )
    manifest.attention_saliency_token = format_attention_saliency_token(manifest)
    return manifest


synthesize_attention_saliency_manifest = compile_attention_saliency_manifest


def _resolve_manifest(
    manifest_or_bible: Union[MasterAttentionSaliencyManifest, MasterProductionBible],
    fps: int = 24,
) -> MasterAttentionSaliencyManifest:
    if isinstance(manifest_or_bible, MasterAttentionSaliencyManifest):
        return manifest_or_bible
    existing = _get(manifest_or_bible, "master_attention_saliency", None) or _get(
        manifest_or_bible, "attention_saliency", None
    )
    if isinstance(existing, MasterAttentionSaliencyManifest) and existing.scene_specs:
        return existing
    return compile_attention_saliency_manifest(manifest_or_bible, fps=fps)


def export_attention_saliency_json(
    manifest: Union[MasterAttentionSaliencyManifest, MasterProductionBible],
    output_path: Union[str, Path],
) -> Path:
    """Exports ``MasterAttentionSaliencyManifest`` to strict finite JSON (``allow_nan=False``)."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_path, "attention_saliency_manifest.json")
    payload = json.dumps(resolved.model_dump(mode="json"), indent=2, allow_nan=False)
    target.write_text(payload, encoding="utf-8")
    return target


def export_saliency_fixation_csv(
    manifest: Union[MasterAttentionSaliencyManifest, MasterProductionBible],
    output_path: Union[str, Path],
) -> Path:
    """Exports gaze fixation heatmap coordinates to ``saliency_fixation_heatmap.csv``."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_path, "saliency_fixation_heatmap.csv")
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_number",
        "timecode_smpte",
        "x_norm",
        "y_norm",
        "fixation_weight_pct",
        "zone",
        "in_9x16_safe_zone",
        "label",
    ])
    for pt in resolved.fixation_points:
        zone_val = pt.zone.value if hasattr(pt.zone, "value") else str(pt.zone)
        writer.writerow([
            int(pt.scene_number),
            _csv_cell(pt.timecode_smpte),
            f"{float(pt.x_norm):.4f}",
            f"{float(pt.y_norm):.4f}",
            f"{float(pt.fixation_weight_pct):.2f}",
            _csv_cell(zone_val),
            str(bool(pt.in_9x16_safe_zone)),
            _csv_cell(pt.label),
        ])
    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def export_abcd_hook_scorecard_csv(
    manifest: Union[MasterAttentionSaliencyManifest, MasterProductionBible],
    output_path: Union[str, Path],
) -> Path:
    """Exports per-scene hook retention, clutter, saccade & ABCD metrics to ``abcd_hook_scorecard.csv``."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_path, "abcd_hook_scorecard.csv")
    abcd = resolved.abcd_scorecard
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_number",
        "platform_benchmark",
        "hook_3s_score",
        "brand_fixation_pct",
        "cognitive_clutter_idx",
        "saccade_jump_norm",
        "focal_x_norm",
        "focal_y_norm",
        "primary_zone",
        "audio_onset_sec",
        "super_word_count",
        "pretest_verdict",
        "abcd_composite_score",
        "first_3s_scroll_stop_pct",
    ])
    for sc in resolved.scene_specs:
        plat_v = sc.platform_benchmark.value if hasattr(sc.platform_benchmark, "value") else str(sc.platform_benchmark)
        zone_v = sc.primary_zone.value if hasattr(sc.primary_zone, "value") else str(sc.primary_zone)
        verd_v = sc.pretest_verdict.value if hasattr(sc.pretest_verdict, "value") else str(sc.pretest_verdict)
        writer.writerow([
            int(sc.scene_number),
            _csv_cell(plat_v),
            f"{float(sc.hook_3s_score):.2f}",
            f"{float(sc.brand_fixation_pct):.2f}",
            f"{float(sc.cognitive_clutter_idx):.2f}",
            f"{float(sc.saccade_jump_norm):.4f}",
            f"{float(sc.focal_x_norm):.4f}",
            f"{float(sc.focal_y_norm):.4f}",
            _csv_cell(zone_v),
            f"{float(sc.audio_onset_sec):.3f}",
            int(sc.super_word_count),
            _csv_cell(verd_v),
            f"{float(abcd.composite_abcd_score):.2f}",
            f"{float(abcd.first_3s_scroll_stop_pct):.2f}",
        ])
    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def export_creative_attention_markdown(
    manifest: Union[MasterAttentionSaliencyManifest, MasterProductionBible],
    output_path: Union[str, Path],
) -> Path:
    """Exports Creative Attention, Saliency & ABCD Pre-Test Executive Brief to Markdown."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_path, "creative_attention_brief.md")
    abcd = resolved.abcd_scorecard
    plat_v = resolved.platform_benchmark.value if hasattr(resolved.platform_benchmark, "value") else str(resolved.platform_benchmark)
    verd_v = resolved.pretest_verdict.value if hasattr(resolved.pretest_verdict, "value") else str(resolved.pretest_verdict)

    lines: List[str] = [
        f"# Creative Attention, Visual Saliency & ABCD Pre-Test Brief — {resolved.project_title}",
        "",
        f"- **Telemetry Token**: `{resolved.attention_saliency_token}`",
        f"- **Commercial Domain**: `{resolved.commercial_domain}`",
        f"- **Storytelling Mode**: `{resolved.storytelling_mode}`",
        f"- **Platform Benchmark**: `{plat_v}`",
        f"- **Pre-Test Verdict**: `{verd_v}` (`all_attention_cleared={resolved.all_attention_cleared}`)",
        f"- **First-3s Hook Score**: `{resolved.hook_3s_score:.1f} / 100.0` (Gate `>= {MIN_HOOK_3S_SCORE:.0f}`)",
        f"- **Mean Brand Fixation**: `{resolved.mean_brand_fixation_pct:.1f}%` (Gate `>= {MIN_BRAND_FIXATION_PCT:.0f}%`)",
        f"- **Max Cognitive Clutter Index**: `{resolved.max_cognitive_clutter_idx:.1f}` (Gate `<= {MAX_COGNITIVE_CLUTTER_IDX:.0f}`)",
        f"- **Max Saccade Jump Norm**: `{resolved.max_saccade_jump_norm:.2f}`",
        "",
        "## ABCD Creative Effectiveness Scorecard",
        "| Attract | Brand | Connect | Direct | Composite ABCD | Brand Entry (s) | 3s Scroll-Stop |",
        "|---|---|---|---|---|---|---|",
        f"| {abcd.attract_score:.1f} | {abcd.brand_score:.1f} | {abcd.connect_score:.1f} | "
        f"{abcd.direct_score:.1f} | **{abcd.composite_abcd_score:.1f}** | {abcd.brand_entry_sec:.2f}s | "
        f"{abcd.first_3s_scroll_stop_pct:.1f}% |",
        "",
        "## Per-Scene Saliency, Clutter & Saccade Matrix",
        "| Scene | Primary Zone | Hook 3s | Brand Fix % | Clutter | Saccade | Focal (x, y) | Super Words | Verdict |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for sc in resolved.scene_specs:
        zv = sc.primary_zone.value if hasattr(sc.primary_zone, "value") else str(sc.primary_zone)
        vv = sc.pretest_verdict.value if hasattr(sc.pretest_verdict, "value") else str(sc.pretest_verdict)
        lines.append(
            f"| SC{sc.scene_number:02d} | `{zv}` | {sc.hook_3s_score:.1f} | {sc.brand_fixation_pct:.1f}% | "
            f"{sc.cognitive_clutter_idx:.1f} | {sc.saccade_jump_norm:.2f} | "
            f"({sc.focal_x_norm:.2f}, {sc.focal_y_norm:.2f}) | {sc.super_word_count} | `{vv}` |"
        )

    if resolved.optimization_notes:
        lines.extend(["", "## Pre-Test Optimization Notes"])
        for note in resolved.optimization_notes:
            lines.append(f"- {note}")
    lines.append("")

    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def export_attention_saliency_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    fps: int = 24,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-062 creative attention & visual saliency deliverables to ``output_dir``."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = _resolve_manifest(bible, fps=fps)
    return {
        "attention_saliency_json": str(
            export_attention_saliency_json(manifest, out_dir / "attention_saliency_manifest.json")
        ),
        "saliency_fixation_csv": str(
            export_saliency_fixation_csv(manifest, out_dir / "saliency_fixation_heatmap.csv")
        ),
        "abcd_hook_scorecard_csv": str(
            export_abcd_hook_scorecard_csv(manifest, out_dir / "abcd_hook_scorecard.csv")
        ),
        "creative_attention_md": str(
            export_creative_attention_markdown(manifest, out_dir / "creative_attention_brief.md")
        ),
    }


__all__ = [
    "MIN_HOOK_3S_SCORE",
    "BLOCK_HOOK_3S_SCORE",
    "MIN_BRAND_FIXATION_PCT",
    "BLOCK_BRAND_FIXATION_PCT",
    "MAX_COGNITIVE_CLUTTER_IDX",
    "BLOCK_COGNITIVE_CLUTTER_IDX",
    "MAX_SACCADE_MODE_A_NORM",
    "MAX_SACCADE_MODE_B_NORM",
    "SAFE_9X16_X_MIN",
    "SAFE_9X16_X_MAX",
    "SAFE_9X16_Y_MIN",
    "SAFE_9X16_Y_MAX",
    "compute_first_3s_hook_score",
    "compute_saccade_jump_norm",
    "compute_cognitive_clutter_index",
    "evaluate_abcd_pillars",
    "format_attention_saliency_token",
    "compile_attention_saliency_manifest",
    "synthesize_attention_saliency_manifest",
    "export_attention_saliency_json",
    "export_saliency_fixation_csv",
    "export_abcd_hook_scorecard_csv",
    "export_creative_attention_markdown",
    "export_attention_saliency_bundle",
]
