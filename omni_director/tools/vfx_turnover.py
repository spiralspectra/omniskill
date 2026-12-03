"""VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid Engine (PM-FEAT-049).

Provides deterministic ACEScg 16-bit Half EXR VFX shot turnover synthesis with
1001-based frame handle math, SMPTE timecode source-tape mapping, reference plate
auditing (HDRI dome, Macbeth chart, cleanplate, LiDAR, matchmove .chan), AICP
Section K budget reconciliation, Avid Log Exchange (.ale) pull lists, ShotGrid/ftrack
vendor bid CSVs, Markdown turnover briefs, and [VFX_TURNOVER: ...] telemetry tokens.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    MasterProductionBible,
    MasterVfxTurnoverManifest,
    ScenePromptSpec,
    VfxComplexityTierEnum,
    VfxShotTurnoverSpec,
    __version__,
)

DEFAULT_PULL_START_FRAME = 1001
MIN_HANDLE_FRAMES = 8
DEFAULT_WORKING_COLORSPACE = "ACEScg / AP1 16-bit Half EXR"

_FALLBACK_DOMAIN_VFX_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "default_handles_frames": 12,
        "complexity_tier": VfxComplexityTierEnum.CG_ASSET_INTEGRATION,
        "blended_day_rate_usd": 925.0,
        "base_mandays": 1.3,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": True,
        "requires_matchmove_chan": True,
        "vendor_department": "3D / Matchmove & Compositing",
        "task_summary": "Vehicle rig paint-out, specular reflection cleanup, and LiDAR ground-plane integration",
    },
    "culinary_asmr": {
        "default_handles_frames": 8,
        "complexity_tier": VfxComplexityTierEnum.PAINT_RIG_REMOVAL,
        "blended_day_rate_usd": 700.0,
        "base_mandays": 0.75,
        "requires_hdri_dome": False,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": False,
        "requires_matchmove_chan": False,
        "vendor_department": "2D Paint & Tabletop Prep",
        "task_summary": "Motion-rig mount removal, macro condensation enhancement, and dust/blemish paint-out",
    },
    "luxury_fashion": {
        "default_handles_frames": 10,
        "complexity_tier": VfxComplexityTierEnum.COMP_CLEANUP,
        "blended_day_rate_usd": 800.0,
        "base_mandays": 1.0,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": False,
        "requires_matchmove_chan": True,
        "vendor_department": "Beauty & Lookdev Compositing",
        "task_summary": "Set seam cleanup, specular fabric lookdev balance, and subtle atmospheric depth pass",
    },
    "kinetic_action": {
        "default_handles_frames": 12,
        "complexity_tier": VfxComplexityTierEnum.FX_SIM_HERO,
        "blended_day_rate_usd": 950.0,
        "base_mandays": 1.4,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": True,
        "requires_matchmove_chan": True,
        "vendor_department": "FX Simulation & Compositing",
        "task_summary": "Wire/harness removal, dynamic debris/particulate sim enhancement, and deep Z-comp",
    },
    "tech_hardware": {
        "default_handles_frames": 10,
        "complexity_tier": VfxComplexityTierEnum.SCREEN_INSERT_2D,
        "blended_day_rate_usd": 825.0,
        "base_mandays": 1.1,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": False,
        "requires_matchmove_chan": True,
        "vendor_department": "2D Screen Comp & Tracking",
        "task_summary": "Planar UI screen replacement, anodized chassis specular match, and micro-scratch paint",
    },
    "architectural_sanctuary": {
        "default_handles_frames": 8,
        "complexity_tier": VfxComplexityTierEnum.COMP_CLEANUP,
        "blended_day_rate_usd": 750.0,
        "base_mandays": 0.9,
        "requires_hdri_dome": True,
        "requires_macbeth_chart": True,
        "requires_cleanplate": True,
        "requires_lidar_scan": False,
        "requires_matchmove_chan": False,
        "vendor_department": "Environment Prep & Compositing",
        "task_summary": "Fixture reflection cleanup, exterior window sky replacement, and atmospheric light-shaft balance",
    },
}


def _to_plain(obj: Any) -> Any:
    """Recursively converts Pydantic models and enums into plain Python objects."""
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


def _get(obj: Any, key: str, default: Any = None) -> Any:
    """Safely extracts a field from a dict or object attribute."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _resolve_domain_profile(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw_arch) or "").strip().lower()
    if arch_str not in _FALLBACK_DOMAIN_VFX_PROFILES:
        corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
        if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor")):
            arch_str = "automotive_robotics"
        elif any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "asmr")):
            arch_str = "culinary_asmr"
        elif any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch")):
            arch_str = "luxury_fashion"
        elif any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint")):
            arch_str = "kinetic_action"
        elif any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech")):
            arch_str = "tech_hardware"
        else:
            arch_str = "architectural_sanctuary"

    merged = dict(_FALLBACK_DOMAIN_VFX_PROFILES[arch_str])
    merged["domain_key"] = arch_str
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _resolve_complexity_tier(raw: Any) -> VfxComplexityTierEnum:
    if isinstance(raw, VfxComplexityTierEnum):
        return raw
    s = str(raw or "").strip().upper()
    for member in VfxComplexityTierEnum:
        if member.name == s or member.value.upper() == s:
            return member
    if any(k in s for k in ("SIM", "HERO", "FULL_CG", "FX")):
        return VfxComplexityTierEnum.FX_SIM_HERO
    if any(k in s for k in ("CG", "3D", "INTEGRATION", "EXT")):
        return VfxComplexityTierEnum.CG_ASSET_INTEGRATION
    if any(k in s for k in ("SCREEN", "2D", "INSERT", "TRACK")):
        return VfxComplexityTierEnum.SCREEN_INSERT_2D
    if any(k in s for k in ("PAINT", "RIG", "REMOVAL")):
        return VfxComplexityTierEnum.PAINT_RIG_REMOVAL
    return VfxComplexityTierEnum.COMP_CLEANUP


def _frames_to_smpte(total_frames: int, fps: float = 24.0) -> str:
    """Formats an absolute frame counter into HH:MM:SS:FF SMPTE timecode."""
    fps_int = max(1, int(round(fps or 24.0)))
    frames = max(0, int(total_frames))
    ff = frames % fps_int
    total_sec = frames // fps_int
    ss = total_sec % 60
    mm = (total_sec // 60) % 60
    hh = total_sec // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _parse_scene_window(
    scene: Any,
    scene_idx: int,
    total_scenes: int,
    total_runtime: float,
) -> Tuple[float, float]:
    """Extracts (start_sec, end_sec) from timestamp_range or proportional runtime fallback."""
    ts = str(_get(scene, "timestamp_range", "") or "")
    mmss = re.findall(r"(\d{1,2}):(\d{2})", ts)
    if len(mmss) >= 2:
        t0 = float(int(mmss[0][0]) * 60 + int(mmss[0][1]))
        t1 = float(int(mmss[1][0]) * 60 + int(mmss[1][1]))
        if t1 > t0:
            return t0, t1
    sec_nums = [float(m.group(1)) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*s\b", ts, re.IGNORECASE)]
    if len(sec_nums) >= 2 and sec_nums[1] > sec_nums[0]:
        return sec_nums[0], sec_nums[1]
    explicit_dur = float(_get(scene, "duration_seconds", 0.0) or 0.0)
    per_scene = explicit_dur if explicit_dur > 0 else max(4.0, float(total_runtime) / max(1, total_scenes))
    start_sec = round((scene_idx - 1) * per_scene, 3)
    end_sec = round(start_sec + per_scene, 3)
    return start_sec, end_sec


def _build_ref_summary(spec: VfxShotTurnoverSpec) -> str:
    parts: List[str] = []
    if spec.requires_hdri_dome:
        parts.append("HDRI")
    if spec.requires_macbeth_chart:
        parts.append("MACBETH")
    if spec.requires_cleanplate:
        parts.append("CLEAN")
    if spec.requires_lidar_scan:
        parts.append("LIDAR")
    if spec.requires_matchmove_chan:
        parts.append("CHAN")
    return "+".join(parts) if parts else "NONE"


def format_vfx_turnover_token(spec: VfxShotTurnoverSpec) -> str:
    """Formats the machine-parseable [VFX_TURNOVER: ...] telemetry token (PM-FEAT-049)."""
    tier_val = (
        spec.complexity_tier.value
        if hasattr(spec.complexity_tier, "value")
        else str(spec.complexity_tier)
    )
    ref_summary = _build_ref_summary(spec)
    return (
        f"[VFX_TURNOVER: shot={spec.shot_id} | tier={tier_val} | "
        f"pull={spec.pull_start_frame}-{spec.pull_end_frame} "
        f"(+{spec.head_handle_frames}/+{spec.tail_handle_frames}) | "
        f"cs=ACEScg | ref={ref_summary} | bid=${spec.estimated_shot_cost_usd:,.0f}]"
    )


def _extract_aicp_vfx_allocation(
    bible: Any,
    total_vendor_bid_usd: float,
    domain_profile: Dict[str, Any],
) -> float:
    """Derives Section K VFX/Post allocation from master_aicp_bid or calibrated baseline."""
    if domain_profile.get("aicp_vfx_allocation_usd") is not None:
        return round(max(0.0, float(domain_profile["aicp_vfx_allocation_usd"])), 2)

    aicp_bid = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    if aicp_bid is not None:
        top_sheet = _get(aicp_bid, "top_sheet", None)
        section_totals = _get(top_sheet, "section_totals", None) or {}
        sec_k = float(section_totals.get("K", 0.0) or 0.0)
        if sec_k <= 0.0:
            line_items = list(_get(aicp_bid, "line_items", None) or [])
            sec_k = sum(
                float(_get(li, "total_cost_usd", _get(li, "total", 0.0)) or 0.0)
                for li in line_items
                if str(_get(li, "section_code", _to_plain(_get(li, "section", ""))) or "").upper() == "K"
            )
        if sec_k > 0.0:
            return round(sec_k, 2)
        post_total = float(_get(top_sheet, "post_production_costs_usd", 0.0) or 0.0)
        if post_total > 0.0:
            return round(post_total * 0.40, 2)

    return round(max(6200.0, total_vendor_bid_usd * 1.15), 2)


def _infer_plate_resolution(bible: Any, matchmove: Any) -> str:
    mm_res = str(_get(matchmove, "base_resolution_px", "") or "").strip()
    if mm_res:
        return mm_res
    ar = str(_to_plain(_get(bible, "aspect_ratio", "16:9")) or "16:9")
    if ar == "2.39:1":
        return "4096x1716"
    if ar == "9:16":
        return "2160x3840"
    if ar == "1:1":
        return "2160x2160"
    return "4096x2160"


def _count_shot_missing_plates(
    spec: VfxShotTurnoverSpec,
    scene: Any,
    bible: Any,
    domain_profile: Dict[str, Any],
) -> int:
    """Counts required reference plates that are flagged missing or uncaptured."""
    if domain_profile.get("missing_reference_plates") is not None:
        return max(0, int(domain_profile["missing_reference_plates"]))

    strict_check = bool(domain_profile.get("strict_plate_check", False))
    missing = 0

    if spec.requires_hdri_dome:
        captured = domain_profile.get("hdri_dome_captured", domain_profile.get("hdri_captured", None))
        if captured is False:
            missing += 1
        elif strict_check and _get(bible, "master_lighting_rig", None) is None and _get(scene, "lighting_rig", None) is None:
            missing += 1

    if spec.requires_macbeth_chart:
        captured = domain_profile.get("macbeth_chart_captured", domain_profile.get("macbeth_captured", None))
        if captured is False:
            missing += 1
        elif strict_check and _get(bible, "master_color_look", None) is None and _get(bible, "master_color_scopes", None) is None:
            missing += 1

    if spec.requires_cleanplate:
        captured = domain_profile.get("cleanplate_captured", None)
        if captured is False:
            missing += 1
        elif strict_check and _get(scene, "keyframe_spec", None) is None and _get(scene, "vfx_compositing", None) is None:
            missing += 1

    if spec.requires_lidar_scan:
        captured = domain_profile.get("lidar_scan_captured", domain_profile.get("lidar_captured", None))
        if captured is False:
            missing += 1
        elif strict_check and _get(bible, "master_usd_stage", None) is None:
            missing += 1

    if spec.requires_matchmove_chan:
        captured = domain_profile.get("matchmove_chan_captured", domain_profile.get("matchmove_captured", None))
        if captured is False:
            missing += 1
        elif strict_check and (
            _get(bible, "master_matchmove", None) is None
            and _get(bible, "vfx_matchmove", None) is None
            and _get(bible, "master_vfx_matchmove", None) is None
        ):
            missing += 1

    return missing


def synthesize_vfx_turnover_manifest(
    bible: Any,
    fps: float = 24.0,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterVfxTurnoverManifest:
    """Synthesizes frame-accurate MasterVfxTurnoverManifest across all scenes (PM-FEAT-049)."""
    profile = _resolve_domain_profile(bible, domain_profile)
    domain_key = str(profile["domain_key"])
    fps_val = max(1.0, float(fps or 24.0))

    matchmove = (
        _get(bible, "master_vfx_matchmove", None)
        or _get(bible, "master_matchmove", None)
        or _get(bible, "vfx_matchmove", None)
    )
    master_vfx_manifest = _get(bible, "master_vfx_manifest", None)
    plate_res = _infer_plate_resolution(bible, matchmove)

    raw_scenes = list(_get(bible, "scenes", None) or [])
    if not raw_scenes:
        raw_scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Hero Establishing Plate",
            )
        ]

    total_scenes = len(raw_scenes)
    total_runtime = float(_get(bible, "total_runtime_seconds", total_scenes * 8.0) or (total_scenes * 8.0))

    default_handles = max(MIN_HANDLE_FRAMES, int(profile.get("default_handles_frames", 8) or 8))
    head_handle_cfg = max(MIN_HANDLE_FRAMES, int(profile.get("head_handle_frames", default_handles) or default_handles))
    tail_handle_cfg = max(MIN_HANDLE_FRAMES, int(profile.get("tail_handle_frames", default_handles) or default_handles))
    mandays_mult = max(0.25, float(profile.get("mandays_multiplier", 1.0) or 1.0))

    mm_solves_by_scene: Dict[int, Any] = {}
    for solve in list(_get(matchmove, "scene_solves", None) or []):
        mm_solves_by_scene[int(_get(solve, "scene_index", 0) or 0)] = solve

    shot_specs: List[VfxShotTurnoverSpec] = []
    missing_plates_total = 0
    cumulative_cut_frame = 0
    tape_base_offset_frames = int(round(3600.0 * fps_val))

    for idx, sc in enumerate(raw_scenes, start=1):
        s_idx = int(_get(sc, "scene_index", idx) or idx)
        s_title = str(_get(sc, "scene_title", f"Scene {s_idx}") or f"Scene {s_idx}")

        start_sec, end_sec = _parse_scene_window(sc, idx, total_scenes, total_runtime)
        dur_frames = max(24, int(round(max(1.0, end_sec - start_sec) * fps_val)))
        cut_in_frame = cumulative_cut_frame
        cut_out_frame = cut_in_frame + dur_frames
        cumulative_cut_frame = cut_out_frame

        existing_shot = _get(sc, "vfx_turnover_spec", None)
        head_h = max(
            MIN_HANDLE_FRAMES,
            int(_get(existing_shot, "head_handle_frames", head_handle_cfg) or head_handle_cfg),
        )
        tail_h = max(
            MIN_HANDLE_FRAMES,
            int(_get(existing_shot, "tail_handle_frames", tail_handle_cfg) or tail_handle_cfg),
        )
        pull_start = DEFAULT_PULL_START_FRAME
        pull_end = pull_start + (cut_out_frame - cut_in_frame) + head_h + tail_h - 1
        pull_span_frames = pull_end - pull_start + 1

        src_start_frames = tape_base_offset_frames + cut_in_frame
        src_end_frames = src_start_frames + pull_span_frames
        source_tc_in = _frames_to_smpte(src_start_frames, fps_val)
        source_tc_out = _frames_to_smpte(src_end_frames, fps_val)
        source_tape_name = f"A{s_idx:03d}C001"

        sc_vfx = _get(sc, "vfx_compositing", None) or master_vfx_manifest
        sc_mm = mm_solves_by_scene.get(s_idx) or _get(sc, "matchmove_solve_spec", None)
        has_vp = _get(sc, "virtual_production", None) is not None
        has_drone = _get(sc, "drone_flight", None) is not None
        has_moco = _get(sc, "moco_rig", None) is not None

        raw_tier = _get(existing_shot, "complexity_tier", None) or profile.get("complexity_tier")
        tier = _resolve_complexity_tier(raw_tier)

        req_hdri = bool(
            _get(existing_shot, "requires_hdri_dome", None)
            if _get(existing_shot, "requires_hdri_dome", None) is not None
            else (profile.get("requires_hdri_dome", True) or sc_vfx is not None or has_vp)
        )
        req_macbeth = bool(
            _get(existing_shot, "requires_macbeth_chart", None)
            if _get(existing_shot, "requires_macbeth_chart", None) is not None
            else profile.get("requires_macbeth_chart", True)
        )
        req_cleanplate = bool(
            _get(existing_shot, "requires_cleanplate", None)
            if _get(existing_shot, "requires_cleanplate", None) is not None
            else profile.get("requires_cleanplate", True)
        )
        req_lidar = bool(
            _get(existing_shot, "requires_lidar_scan", None)
            if _get(existing_shot, "requires_lidar_scan", None) is not None
            else (profile.get("requires_lidar_scan", False) or has_vp or tier in (VfxComplexityTierEnum.CG_ASSET_INTEGRATION, VfxComplexityTierEnum.FX_SIM_HERO))
        )
        req_chan = bool(
            _get(existing_shot, "requires_matchmove_chan", None)
            if _get(existing_shot, "requires_matchmove_chan", None) is not None
            else (profile.get("requires_matchmove_chan", True) or sc_mm is not None or has_drone or has_moco)
        )

        base_mandays = float(
            _get(existing_shot, "estimated_mandays", None)
            or profile.get("base_mandays", 1.0)
        )
        if sc_mm is not None and str(_to_plain(_get(sc_mm, "solve_status", ""))).lower() == "recalibrate_lens_grid":
            base_mandays = round(base_mandays + 0.25, 2)
        est_mandays = round(max(0.25, base_mandays * mandays_mult), 2)
        day_rate = float(
            _get(existing_shot, "blended_day_rate_usd", None)
            or profile.get("blended_day_rate_usd", 850.0)
        )
        est_cost = round(est_mandays * day_rate, 2)

        shot_id = str(_get(existing_shot, "shot_id", f"SH_{s_idx:03d}_010") or f"SH_{s_idx:03d}_010")
        task_summary = str(
            _get(existing_shot, "task_summary", "")
            or profile.get("task_summary", "ACEScg plate prep and compositing")
        )
        vendor_dept = str(
            _get(existing_shot, "vendor_department", "")
            or profile.get("vendor_department", "Compositing")
        )

        spec = VfxShotTurnoverSpec(
            shot_id=shot_id,
            scene_index=s_idx,
            scene_title=s_title,
            complexity_tier=tier,
            task_summary=task_summary,
            cut_in_frame=cut_in_frame,
            cut_out_frame=cut_out_frame,
            head_handle_frames=head_h,
            tail_handle_frames=tail_h,
            pull_start_frame=pull_start,
            pull_end_frame=pull_end,
            source_tc_in=source_tc_in,
            source_tc_out=source_tc_out,
            source_tape_name=source_tape_name,
            working_colorspace=DEFAULT_WORKING_COLORSPACE,
            plate_resolution=plate_res,
            requires_hdri_dome=req_hdri,
            requires_macbeth_chart=req_macbeth,
            requires_cleanplate=req_cleanplate,
            requires_lidar_scan=req_lidar,
            requires_matchmove_chan=req_chan,
            estimated_mandays=est_mandays,
            blended_day_rate_usd=round(day_rate, 2),
            estimated_shot_cost_usd=est_cost,
            vendor_department=vendor_dept,
            delivery_milestone="FINAL_EXR",
            vfx_token="",
        )
        spec.vfx_token = format_vfx_turnover_token(spec)
        missing_plates_total += _count_shot_missing_plates(spec, sc, bible, profile)
        shot_specs.append(spec)

    total_shots = len(shot_specs)
    total_mandays = round(sum(s.estimated_mandays for s in shot_specs), 2)
    total_bid_usd = round(sum(s.estimated_shot_cost_usd for s in shot_specs), 2)
    aicp_alloc = _extract_aicp_vfx_allocation(bible, total_bid_usd, profile)
    delta_usd = round(total_bid_usd - aicp_alloc, 2)
    within_budget = bool(total_bid_usd <= aicp_alloc)

    turnover_token = (
        f"[VFX_TURNOVER_MASTER: shots={total_shots} | mandays={total_mandays:.2f} | "
        f"bid=${total_bid_usd:,.0f} | aicp=${aicp_alloc:,.0f} | "
        f"delta={delta_usd:+,.0f} | budget={'PASS' if within_budget else 'OVER'} | "
        f"missing_refs={missing_plates_total}]"
    )

    return MasterVfxTurnoverManifest(
        project_title=str(_get(bible, "project_title", "Omni Production") or "Omni Production"),
        manifest_version=__version__,
        domain_key=domain_key,
        default_handles_frames=default_handles,
        shot_specs=shot_specs,
        total_vfx_shots=total_shots,
        total_mandays=total_mandays,
        total_vendor_bid_usd=total_bid_usd,
        aicp_vfx_allocation_usd=aicp_alloc,
        bid_vs_aicp_delta_usd=delta_usd,
        within_aicp_vfx_budget=within_budget,
        missing_reference_plates_count=missing_plates_total,
        turnover_token=turnover_token,
    )


compile_vfx_turnover_manifest = synthesize_vfx_turnover_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterVfxTurnoverManifest],
    fps: float = 24.0,
) -> MasterVfxTurnoverManifest:
    if isinstance(manifest, MasterVfxTurnoverManifest):
        return manifest
    existing = _get(bible, "master_vfx_turnover", None)
    if isinstance(existing, MasterVfxTurnoverManifest) and existing.shot_specs:
        return existing
    return synthesize_vfx_turnover_manifest(bible, fps=fps)


def export_vfx_turnover_json(manifest: MasterVfxTurnoverManifest) -> str:
    """Serializes MasterVfxTurnoverManifest to formatted JSON string."""
    return manifest.model_dump_json(indent=2)


def export_vfx_pull_list_ale(
    manifest: MasterVfxTurnoverManifest,
    fps: float = 24.0,
) -> str:
    """Exports an Avid Log Exchange (.ale) VFX pull list with tab-delimited columns."""
    fps_int = max(1, int(round(fps or 24.0)))
    lines: List[str] = [
        "Heading",
        "FIELD_DELIM\tTABS",
        "VIDEO_FORMAT\t1080",
        f"FPS\t{fps_int}",
        "",
        "Column",
        "Name\tTape\tStart\tEnd\tTracks\tVFX_Shot_ID\tHandles\tColorspace\tComplexity",
        "",
        "Data",
    ]
    for s in manifest.shot_specs:
        tier_val = (
            s.complexity_tier.value
            if hasattr(s.complexity_tier, "value")
            else str(s.complexity_tier)
        )
        clip_name = f"{s.shot_id}_{s.scene_title}".replace("\t", " ").replace("\n", " ").strip()[:64]
        handles_label = f"+{s.head_handle_frames}/+{s.tail_handle_frames}"
        lines.append(
            "\t".join([
                clip_name,
                s.source_tape_name,
                s.source_tc_in,
                s.source_tc_out,
                "V1",
                s.shot_id,
                handles_label,
                s.working_colorspace,
                tier_val,
            ])
        )
    return "\n".join(lines) + "\n"


def export_vfx_shotgrid_bids_csv(manifest: MasterVfxTurnoverManifest) -> str:
    """Exports a ShotGrid/ftrack-compatible CSV of VFX shot pulls, plates, and bids."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "shot_id",
        "scene_index",
        "scene_title",
        "complexity_tier",
        "vendor_department",
        "source_tape_name",
        "source_tc_in",
        "source_tc_out",
        "cut_in_frame",
        "cut_out_frame",
        "head_handle_frames",
        "tail_handle_frames",
        "pull_start_frame",
        "pull_end_frame",
        "working_colorspace",
        "plate_resolution",
        "requires_hdri_dome",
        "requires_macbeth_chart",
        "requires_cleanplate",
        "requires_lidar_scan",
        "requires_matchmove_chan",
        "estimated_mandays",
        "blended_day_rate_usd",
        "estimated_shot_cost_usd",
        "delivery_milestone",
    ])
    for s in manifest.shot_specs:
        tier_val = (
            s.complexity_tier.value
            if hasattr(s.complexity_tier, "value")
            else str(s.complexity_tier)
        )
        writer.writerow([
            s.shot_id,
            s.scene_index,
            s.scene_title,
            tier_val,
            s.vendor_department,
            s.source_tape_name,
            s.source_tc_in,
            s.source_tc_out,
            s.cut_in_frame,
            s.cut_out_frame,
            s.head_handle_frames,
            s.tail_handle_frames,
            s.pull_start_frame,
            s.pull_end_frame,
            s.working_colorspace,
            s.plate_resolution,
            str(s.requires_hdri_dome).lower(),
            str(s.requires_macbeth_chart).lower(),
            str(s.requires_cleanplate).lower(),
            str(s.requires_lidar_scan).lower(),
            str(s.requires_matchmove_chan).lower(),
            f"{s.estimated_mandays:.2f}",
            f"{s.blended_day_rate_usd:.2f}",
            f"{s.estimated_shot_cost_usd:.2f}",
            s.delivery_milestone,
        ])
    return buf.getvalue()


def export_vfx_turnover_brief_md(manifest: MasterVfxTurnoverManifest) -> str:
    """Exports an executive Markdown VFX turnover brief with pull table and AICP reconciliation."""
    budget_status = "WITHIN AICP BUDGET" if manifest.within_aicp_vfx_budget else "OVER AICP ALLOCATION"
    lines: List[str] = [
        f"# VFX Shot Turnover & Vendor Bid Brief — {manifest.project_title}",
        "",
        f"- **Manifest Version**: `{manifest.manifest_version}`",
        f"- **Domain Archetype**: `{manifest.domain_key}`",
        f"- **Default Frame Handles**: `+{manifest.default_handles_frames} / +{manifest.default_handles_frames}` frames",
        f"- **Total VFX Shots / Mandays**: `{manifest.total_vfx_shots}` shots / `{manifest.total_mandays:.2f}` mandays",
        f"- **Total Vendor Bid**: `${manifest.total_vendor_bid_usd:,.2f}`",
        f"- **AICP Section K Allocation**: `${manifest.aicp_vfx_allocation_usd:,.2f}`",
        f"- **Bid vs AICP Delta**: `${manifest.bid_vs_aicp_delta_usd:+,.2f}` (`{budget_status}`)",
        f"- **Missing Reference Plates**: `{manifest.missing_reference_plates_count}`",
        "",
        "## VFX Pull List & Shot Bid Schedule",
        "| Shot ID | Scene | Tier | Tape | Source TC In -> Out | Pull Range (Handles) | Mandays | Cost (USD) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in manifest.shot_specs:
        tier_val = (
            s.complexity_tier.value
            if hasattr(s.complexity_tier, "value")
            else str(s.complexity_tier)
        )
        lines.append(
            f"| `{s.shot_id}` | SC{s.scene_index:02d} ({s.scene_title}) | `{tier_val}` | "
            f"`{s.source_tape_name}` | `{s.source_tc_in}` -> `{s.source_tc_out}` | "
            f"`{s.pull_start_frame}-{s.pull_end_frame}` (`+{s.head_handle_frames}/+{s.tail_handle_frames}`) | "
            f"{s.estimated_mandays:.2f} | `${s.estimated_shot_cost_usd:,.2f}` |"
        )

    lines.extend([
        "",
        "## On-Set Reference Plate Checklist",
        "| Shot ID | HDRI Dome | Macbeth Chart | Cleanplate | LiDAR Scan | Matchmove .chan | Colorspace |",
        "|---|---|---|---|---|---|---|",
    ])
    for s in manifest.shot_specs:
        lines.append(
            f"| `{s.shot_id}` | {'REQ' if s.requires_hdri_dome else 'OPT'} | "
            f"{'REQ' if s.requires_macbeth_chart else 'OPT'} | "
            f"{'REQ' if s.requires_cleanplate else 'OPT'} | "
            f"{'REQ' if s.requires_lidar_scan else 'OPT'} | "
            f"{'REQ' if s.requires_matchmove_chan else 'OPT'} | `{s.working_colorspace}` |"
        )

    lines.extend([
        "",
        "## AICP Section K Financial Reconciliation",
        f"- **Vendor Estimate Total**: `${manifest.total_vendor_bid_usd:,.2f}`",
        f"- **AICP Section K VFX Allocation**: `${manifest.aicp_vfx_allocation_usd:,.2f}`",
        f"- **Net Variance**: `${manifest.bid_vs_aicp_delta_usd:+,.2f}` (`{'PASS' if manifest.within_aicp_vfx_budget else 'HOLD'}`)",
        "",
    ])
    return "\n".join(lines)


def export_vfx_turnover_bundle(
    bible: Any,
    output_dir: Union[str, Path],
    fps: float = 24.0,
    manifest: Optional[MasterVfxTurnoverManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-049 VFX turnover deliverables to output_dir."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest, fps=fps)

    json_path = out_path / "vfx_turnover_manifest.json"
    ale_path = out_path / "vfx_pull_list.ale"
    csv_path = out_path / "vfx_shotgrid_bids.csv"
    md_path = out_path / "vfx_turnover_brief.md"

    json_path.write_text(export_vfx_turnover_json(resolved), encoding="utf-8")
    ale_path.write_text(export_vfx_pull_list_ale(resolved, fps=fps), encoding="utf-8")
    csv_path.write_text(export_vfx_shotgrid_bids_csv(resolved), encoding="utf-8")
    md_path.write_text(export_vfx_turnover_brief_md(resolved), encoding="utf-8")

    return {
        "vfx_turnover_json": json_path,
        "vfx_pull_ale": ale_path,
        "vfx_bids_csv": csv_path,
        "vfx_turnover_md": md_path,
    }


__all__ = [
    "DEFAULT_PULL_START_FRAME",
    "MIN_HANDLE_FRAMES",
    "DEFAULT_WORKING_COLORSPACE",
    "format_vfx_turnover_token",
    "synthesize_vfx_turnover_manifest",
    "compile_vfx_turnover_manifest",
    "export_vfx_turnover_json",
    "export_vfx_pull_list_ale",
    "export_vfx_shotgrid_bids_csv",
    "export_vfx_turnover_brief_md",
    "export_vfx_turnover_bundle",
]
