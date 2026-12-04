"""Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking (PM-FEAT-051).

Reconciles 3 timecode bases per scene (Zero-Based NLE 00:00:00:00, Broadcast FFOA 01:00:00:00
with 00:59:50:00 Head Slate & 00:59:58:00 2-pop, and 1001-based VFX EXR pulls aligned with
master_vfx_turnover), resolves promoted takes from master_render_jobs, builds channel-specific
mezzanine transcode profiles, generates IAB VAST 4.2 XML ad tags + SCTE-35 splice PTS ticks,
and exports JSON, XML, CMX 3600 FFOA EDL, CSV, and Markdown conform briefs.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    ChannelMezzanineProfileSpec,
    ConformCheckStatusEnum,
    MasterEditorialConformManifest,
    MasterProductionBible,
    SceneConformLockSpec,
    ScenePromptSpec,
    TimecodeConformOffsetSpec,
    TrafficDestinationEnum,
    VastTrackingBeaconSpec,
    __version__,
)

HEAD_SLATE_TC = "00:59:50:00"
TWO_POP_TC = "00:59:58:00"
FFOA_BASE_TC = "01:00:00:00"

_DEFAULT_DOMAIN_CONFORM_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "ad_id_prefix": "AUTO",
        "default_handles_frames": 12,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
            TrafficDestinationEnum.THEATRICAL_PRESHOW,
        ],
    },
    "culinary_asmr": {
        "ad_id_prefix": "CULN",
        "default_handles_frames": 8,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
        ],
    },
    "luxury_fashion": {
        "ad_id_prefix": "LUXF",
        "default_handles_frames": 10,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
            TrafficDestinationEnum.THEATRICAL_PRESHOW,
        ],
    },
    "kinetic_action": {
        "ad_id_prefix": "KINA",
        "default_handles_frames": 12,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
            TrafficDestinationEnum.THEATRICAL_PRESHOW,
        ],
    },
    "tech_hardware": {
        "ad_id_prefix": "TECH",
        "default_handles_frames": 10,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
        ],
    },
    "architectural_sanctuary": {
        "ad_id_prefix": "ARCH",
        "default_handles_frames": 8,
        "clearcast_arpp_required": True,
        "broadcast_lufs": -24.0,
        "destinations": [
            TrafficDestinationEnum.LINEAR_BROADCAST,
            TrafficDestinationEnum.CTV_STREAMING,
            TrafficDestinationEnum.YOUTUBE_INSTREAM,
            TrafficDestinationEnum.SOCIAL_VERTICAL_9X16,
        ],
    },
}

_DESTINATION_TEMPLATE_SPECS: Dict[TrafficDestinationEnum, Dict[str, Any]] = {
    TrafficDestinationEnum.LINEAR_BROADCAST: {
        "suffix": "",
        "resolution_px": "1920x1080",
        "aspect_ratio": "16:9",
        "codec_container": "MXF OP1a / ProRes 422 HQ",
        "video_bitrate_mbps": 50.0,
        "audio_lufs_target": -24.0,
        "safe_title_pct": 90.0,
        "clearcast_arpp_required": True,
        "ext": "mxf",
    },
    TrafficDestinationEnum.CTV_STREAMING: {
        "suffix": "C",
        "resolution_px": "1920x1080",
        "aspect_ratio": "16:9",
        "codec_container": "MP4 / H.264 High@L4.1",
        "video_bitrate_mbps": 15.0,
        "audio_lufs_target": -24.0,
        "safe_title_pct": 93.0,
        "clearcast_arpp_required": True,
        "ext": "mp4",
    },
    TrafficDestinationEnum.YOUTUBE_INSTREAM: {
        "suffix": "Y",
        "resolution_px": "1920x1080",
        "aspect_ratio": "16:9",
        "codec_container": "MP4 / H.264 High@L4.2",
        "video_bitrate_mbps": 20.0,
        "audio_lufs_target": -14.0,
        "safe_title_pct": 93.0,
        "clearcast_arpp_required": False,
        "ext": "mp4",
    },
    TrafficDestinationEnum.SOCIAL_VERTICAL_9X16: {
        "suffix": "V",
        "resolution_px": "1080x1920",
        "aspect_ratio": "9:16",
        "codec_container": "MP4 / H.264 High@L4.1",
        "video_bitrate_mbps": 12.0,
        "audio_lufs_target": -14.0,
        "safe_title_pct": 90.0,
        "clearcast_arpp_required": False,
        "ext": "mp4",
    },
    TrafficDestinationEnum.THEATRICAL_PRESHOW: {
        "suffix": "D",
        "resolution_px": "1998x1080",
        "aspect_ratio": "1.85:1",
        "codec_container": "SMPTE DCP MXF / JPEG2000",
        "video_bitrate_mbps": 250.0,
        "audio_lufs_target": -27.0,
        "safe_title_pct": 95.0,
        "clearcast_arpp_required": False,
        "ext": "mxf",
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


def _seconds_to_hms(seconds: float) -> str:
    """Formats seconds into VAST 4.2 HH:MM:SS duration string."""
    total_sec = max(1, int(round(seconds)))
    ss = total_sec % 60
    mm = (total_sec // 60) % 60
    hh = total_sec // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d}"


def _parse_scene_window(
    scene: Any,
    scene_idx: int,
    total_scenes: int,
    total_runtime: float,
) -> Tuple[float, float]:
    """Extracts (start_sec, end_sec) from timestamp_range or proportional runtime fallback."""
    ts = str(_get(scene, "timestamp_range", "") or "")
    hms_match = re.search(r"(?<![:\d])(\d+):(\d{2}):(\d{2})\s*[-–—]\s*(\d+):(\d{2}):(\d{2})(?![:\d])", ts)
    if hms_match:
        h1, m1, s1, h2, m2, s2 = map(int, hms_match.groups())
        t0 = float(h1 * 3600 + m1 * 60 + s1)
        t1 = float(h2 * 3600 + m2 * 60 + s2)
        if t1 > t0:
            return t0, t1
    match = re.search(r"(?<![:\d])(\d+):(\d+)\s*[-–—]\s*(\d+):(\d+)(?![:\d])", ts)
    if match:
        m1, s1, m2, s2 = map(int, match.groups())
        t0 = float(m1 * 60 + s1)
        t1 = float(m2 * 60 + s2)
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


def _resolve_domain_profile(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw_arch) or "").strip().lower()
    if arch_str not in _DEFAULT_DOMAIN_CONFORM_PROFILES:
        corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
        if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor")):
            arch_str = "automotive_robotics"
        elif any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "asmr")):
            arch_str = "culinary_asmr"
        elif any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch", "sephora")):
            arch_str = "luxury_fashion"
        elif any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint", "kinetic")):
            arch_str = "kinetic_action"
        elif any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech")):
            arch_str = "tech_hardware"
        else:
            arch_str = "architectural_sanctuary"

    merged = dict(_DEFAULT_DOMAIN_CONFORM_PROFILES[arch_str])
    merged["domain_key"] = arch_str
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _resolve_promoted_take_id(bible: Any, scene: Any, scene_index: int) -> str:
    """Resolves promoted take_id from bible.master_render_jobs or scene.render_job_spec."""
    matched_job: Any = None
    master_jobs = _get(bible, "master_render_jobs", None)
    if master_jobs is not None:
        for job in list(_get(master_jobs, "jobs", None) or []):
            if int(_get(job, "scene_index", 0) or 0) == int(scene_index):
                matched_job = job
                break
    if matched_job is None:
        matched_job = _get(scene, "render_job_spec", None)
    if matched_job is None:
        return ""

    for card in list(_get(matched_job, "take_scorecards", None) or []):
        if bool(_get(card, "promoted_hero", False)):
            tid = str(_get(card, "take_id", "") or "").strip()
            if tid:
                return tid

    qa_card = _get(matched_job, "qa_scorecard", None)
    if qa_card is not None and bool(_get(qa_card, "promoted_hero", False)):
        tid = str(_get(qa_card, "take_id", "") or _get(matched_job, "selected_take_id", "") or "").strip()
        if tid:
            return tid

    return str(_get(matched_job, "selected_take_id", "") or "").strip()


def _resolve_destination_enum(raw: Any) -> TrafficDestinationEnum:
    if isinstance(raw, TrafficDestinationEnum):
        return raw
    val = str(_to_plain(raw) or "").strip().lower()
    for member in TrafficDestinationEnum:
        if member.value == val or member.name.lower() == val:
            return member
    return TrafficDestinationEnum.CTV_STREAMING


def _build_ffmpeg_command(
    dest: TrafficDestinationEnum,
    slug: str,
    ad_id_code: str,
    res_px: str,
    bitrate_mbps: float,
    lufs_target: float,
    fps_int: int,
    duration_sec: float,
) -> str:
    w_str, h_str = (res_px.split("x") + ["1080"])[:2]
    dur_s = f"{max(1.0, duration_sec):.2f}"
    if dest == TrafficDestinationEnum.LINEAR_BROADCAST:
        return (
            f'ffmpeg -y -i {slug}_master.mov -vf "scale={w_str}:{h_str},fps={fps_int}" '
            f'-c:v prores_ks -profile:v 3 -pix_fmt yuv422p10le '
            f'-af "loudnorm=I={lufs_target:.1f}:TP=-2.0:LRA=7" -c:a pcm_s24le -ar 48000 '
            f'-metadata title="{ad_id_code}" -t {dur_s} {slug}_{ad_id_code}_linear.mxf'
        )
    if dest == TrafficDestinationEnum.THEATRICAL_PRESHOW:
        return (
            f'ffmpeg -y -i {slug}_master.mov -vf "scale={w_str}:{h_str}:force_original_aspect_ratio=decrease,'
            f'pad={w_str}:{h_str}:(ow-iw)/2:(oh-ih)/2,fps={fps_int}" '
            f'-c:v libopenjpeg -pix_fmt xyz12le -b:v {int(round(bitrate_mbps))}M '
            f'-af "loudnorm=I={lufs_target:.1f}:TP=-2.0:LRA=7" -c:a pcm_s24le -ar 48000 '
            f'-metadata title="{ad_id_code}" -t {dur_s} {slug}_{ad_id_code}_dcp.mxf'
        )
    if dest == TrafficDestinationEnum.SOCIAL_VERTICAL_9X16:
        return (
            f'ffmpeg -y -i {slug}_master.mov -vf "crop=ih*9/16:ih,scale={w_str}:{h_str},fps={fps_int}" '
            f'-c:v libx264 -profile:v high -level 4.1 -b:v {bitrate_mbps:.0f}M -pix_fmt yuv420p '
            f'-af "loudnorm=I={lufs_target:.1f}:TP=-1.0:LRA=11" -c:a aac -b:a 256k -ar 48000 '
            f'-movflags +faststart -metadata title="{ad_id_code}" -t {dur_s} {slug}_{ad_id_code}_9x16.mp4'
        )
    return (
        f'ffmpeg -y -i {slug}_master.mov -vf "scale={w_str}:{h_str},fps={fps_int}" '
        f'-c:v libx264 -profile:v high -level 4.1 -b:v {bitrate_mbps:.0f}M -pix_fmt yuv420p '
        f'-af "loudnorm=I={lufs_target:.1f}:TP=-1.0:LRA=9" -c:a aac -b:a 320k -ar 48000 '
        f'-movflags +faststart -metadata title="{ad_id_code}" -t {dur_s} {slug}_{ad_id_code}_{dest.value}.mp4'
    )


def format_editorial_conform_token(
    bible: Any,
    scene: Optional[Any] = None,
) -> str:
    """Formats the machine-parseable [CONFORM_LOCK: ...] telemetry token (PM-FEAT-051)."""
    if isinstance(bible, MasterEditorialConformManifest):
        manifest = bible
    else:
        manifest = _get(bible, "master_editorial_conform", None) or _get(bible, "editorial_conform", None)

    ad_id = str(_get(manifest, "ad_id_root", "") or "OMNI2600001H") if manifest is not None else "OMNI2600001H"
    ffoa_tc = str(_get(manifest, "ffoa_tc", "") or FFOA_BASE_TC) if manifest is not None else FFOA_BASE_TC

    ec_spec: Optional[SceneConformLockSpec] = None
    if isinstance(scene, SceneConformLockSpec):
        ec_spec = scene
    elif scene is not None:
        sc_idx = int(_get(scene, "scene_index", _get(scene, "scene_number", 1)) or 1)
        cand = _get(scene, "conform_lock_spec", None)
        if isinstance(cand, SceneConformLockSpec):
            ec_spec = cand
        elif manifest is not None:
            for sl in list(_get(manifest, "scene_locks", None) or []):
                if int(_get(sl, "scene_number", 0) or 0) == sc_idx:
                    ec_spec = sl
                    break

    if ec_spec is not None:
        st_val = ec_spec.conform_status.value if hasattr(ec_spec.conform_status, "value") else str(ec_spec.conform_status)
        return (
            f"[CONFORM_LOCK: SC{ec_spec.scene_number:02d} | ad_id={ad_id} | ffoa={ffoa_tc} | "
            f"nle={ec_spec.nle_duration_frames}f | vfx={ec_spec.vfx_cut_frames}f | "
            f"delta={ec_spec.frame_delta}f | status={st_val}]"
        )

    if scene is not None:
        sc_idx = int(_get(scene, "scene_index", _get(scene, "scene_number", 1)) or 1)
        return (
            f"[CONFORM_LOCK: SC{sc_idx:02d} | ad_id={ad_id} | ffoa={ffoa_tc} | "
            f"nle=192f | vfx=192f | delta=0f | status=locked]"
        )

    total_frames = int(_get(manifest, "total_program_frames", 0) or 0) if manifest is not None else 0
    max_drift = int(_get(manifest, "max_drift_frames", 0) or 0) if manifest is not None else 0
    locked = bool(_get(manifest, "conform_locked", True)) if manifest is not None else True
    channels = len(list(_get(manifest, "mezzanine_profiles", None) or [])) if manifest is not None else 0
    status_label = "locked" if (locked and max_drift == 0) else "drift_blocked"
    return (
        f"[CONFORM_LOCK: ad_id={ad_id} | ffoa={ffoa_tc} | "
        f"frames={total_frames}f | max_drift={max_drift}f | "
        f"channels={channels} | status={status_label}]"
    )


def synthesize_editorial_conform_manifest(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24,
) -> MasterEditorialConformManifest:
    """Synthesizes MasterEditorialConformManifest across NLE, Broadcast FFOA, and VFX 1001 pulls (PM-FEAT-051)."""
    profile = _resolve_domain_profile(bible, domain_profile)
    domain_key = str(profile["domain_key"])
    fps_val = max(1.0, float(fps or 24.0))
    fps_int = max(1, int(round(fps_val)))

    project_title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"

    ad_prefix = str(profile.get("ad_id_prefix", "OMNI") or "OMNI")[:4].upper()
    seed_digest = hashlib.sha256(f"{ad_prefix}:{domain_key}:{project_title}".encode("utf-8")).hexdigest()
    ad_id_root = str(profile.get("ad_id_root", "") or "").strip()
    if not ad_id_root:
        ad_digits = str(int(seed_digest[:8], 16) % 10_000_000).zfill(7)
        ad_id_root = f"{ad_prefix}{ad_digits}H"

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

    vfx_turnover = _get(bible, "master_vfx_turnover", None) or _get(bible, "vfx_turnover", None)
    vfx_shots_by_sc: Dict[int, Any] = {
        int(_get(shot, "scene_index", 0) or 0): shot
        for shot in list(_get(vfx_turnover, "shot_specs", None) or [])
    }

    loc_manifest = _get(bible, "localization_manifest", None)
    adr_cues_by_sc: Dict[int, List[Any]] = {}
    for cue in list(_get(loc_manifest, "adr_cues", None) or []):
        c_sc = int(_get(cue, "scene_number", 0) or 0)
        adr_cues_by_sc.setdefault(c_sc, []).append(cue)

    acc_manifest = _get(bible, "master_accessibility_spec", None)
    ad_cues_by_sc: Dict[int, List[Any]] = {}
    for sp in list(_get(acc_manifest, "scene_profiles", None) or []):
        sp_sc = int(_get(sp, "scene_number", 0) or 0)
        ad_cues_by_sc[sp_sc] = list(_get(sp, "ad_cues", None) or [])

    ffoa_base_frames = int(round(3600.0 * fps_val))
    default_handles = max(8, int(profile.get("default_handles_frames", 8) or 8))

    timecode_offsets: List[TimecodeConformOffsetSpec] = []
    scene_locks: List[SceneConformLockSpec] = []
    cumulative_nle_frames = 0

    for idx, sc in enumerate(raw_scenes, start=1):
        s_idx = int(_get(sc, "scene_index", idx) or idx)
        start_sec, end_sec = _parse_scene_window(sc, idx, total_scenes, total_runtime)
        nle_dur_frames = max(24, int(round(max(1.0, end_sec - start_sec) * fps_val)))
        nle_in_f = cumulative_nle_frames
        nle_out_f = nle_in_f + nle_dur_frames
        cumulative_nle_frames = nle_out_f

        nle_tc_in = _frames_to_smpte(nle_in_f, fps_val)
        nle_tc_out = _frames_to_smpte(nle_out_f, fps_val)
        ffoa_tc_in = _frames_to_smpte(ffoa_base_frames + nle_in_f, fps_val)
        ffoa_tc_out = _frames_to_smpte(ffoa_base_frames + nle_out_f, fps_val)

        vfx_shot = vfx_shots_by_sc.get(s_idx) or _get(sc, "vfx_turnover_spec", None)
        if vfx_shot is not None:
            vfx_cut_in = int(_get(vfx_shot, "cut_in_frame", 0) or 0)
            vfx_cut_out = int(_get(vfx_shot, "cut_out_frame", 0) or 0)
            vfx_cut_frames = max(1, vfx_cut_out - vfx_cut_in)
            vfx_pull_start = max(1001, int(_get(vfx_shot, "pull_start_frame", 1001) or 1001))
            vfx_pull_end = max(
                vfx_pull_start,
                int(_get(vfx_shot, "pull_end_frame", vfx_pull_start + vfx_cut_frames - 1) or (vfx_pull_start + vfx_cut_frames - 1)),
            )
        else:
            vfx_cut_frames = nle_dur_frames
            vfx_pull_start = 1001
            vfx_pull_end = vfx_pull_start + nle_dur_frames + (2 * default_handles) - 1

        audio_stem_frames = nle_dur_frames
        subtitle_span_ok = True
        max_allowed_sec = max(total_runtime, end_sec) + 0.5
        for cue in adr_cues_by_sc.get(s_idx, []):
            if float(_get(cue, "end_time_sec", 0.0) or 0.0) > max_allowed_sec:
                subtitle_span_ok = False
                break
        if subtitle_span_ok:
            for ad_c in ad_cues_by_sc.get(s_idx, []):
                if float(_get(ad_c, "end_time_sec", 0.0) or 0.0) > max_allowed_sec:
                    subtitle_span_ok = False
                    break

        frame_delta = vfx_cut_frames - nle_dur_frames
        abs_drift = abs(frame_delta)
        if abs_drift == 0 and subtitle_span_ok:
            status = ConformCheckStatusEnum.LOCKED
        elif abs_drift <= 2 and subtitle_span_ok:
            status = ConformCheckStatusEnum.WARNING
        else:
            status = ConformCheckStatusEnum.DRIFT_BLOCKED

        promoted_take_id = _resolve_promoted_take_id(bible, sc, s_idx)

        timecode_offsets.append(
            TimecodeConformOffsetSpec(
                scene_index=s_idx,
                nle_tc_in=nle_tc_in,
                nle_tc_out=nle_tc_out,
                ffoa_tc_in=ffoa_tc_in,
                ffoa_tc_out=ffoa_tc_out,
                vfx_pull_start_frame=vfx_pull_start,
                vfx_pull_end_frame=vfx_pull_end,
                promoted_take_id=promoted_take_id,
                drift_frames=frame_delta,
                status=status,
            )
        )
        scene_locks.append(
            SceneConformLockSpec(
                scene_number=s_idx,
                nle_duration_frames=nle_dur_frames,
                vfx_cut_frames=vfx_cut_frames,
                audio_stem_frames=audio_stem_frames,
                subtitle_span_ok=subtitle_span_ok,
                frame_delta=frame_delta,
                conform_status=status,
            )
        )

    total_program_frames = cumulative_nle_frames
    total_program_sec = total_program_frames / fps_val
    max_drift_frames = max((abs(sl.frame_delta) for sl in scene_locks), default=0)
    conform_locked = all(
        sl.conform_status != ConformCheckStatusEnum.DRIFT_BLOCKED
        and sl.frame_delta == 0
        and sl.subtitle_span_ok
        for sl in scene_locks
    )

    # Align broadcast LUFS with master_broadcast_qc when available
    broadcast_lufs = float(profile.get("broadcast_lufs", -24.0))
    qc = _get(bible, "master_broadcast_qc", None)
    lc = _get(qc, "loudness_compliance", None) if qc is not None else None
    if lc is not None:
        qc_lufs = float(_get(lc, "target_integrated_lufs", broadcast_lufs) or broadcast_lufs)
        if -27.0 <= qc_lufs <= -22.0:
            broadcast_lufs = qc_lufs

    raw_dests = list(profile.get("destinations") or list(TrafficDestinationEnum))
    dest_enums: List[TrafficDestinationEnum] = []
    for d in raw_dests:
        de = _resolve_destination_enum(d)
        if de not in dest_enums:
            dest_enums.append(de)

    mezzanine_profiles: List[ChannelMezzanineProfileSpec] = []
    for dest in dest_enums:
        tpl = _DESTINATION_TEMPLATE_SPECS[dest]
        dest_ad_id = f"{ad_id_root}{tpl['suffix']}"
        lufs_val = (
            broadcast_lufs
            if dest in (TrafficDestinationEnum.LINEAR_BROADCAST, TrafficDestinationEnum.CTV_STREAMING)
            else float(tpl["audio_lufs_target"])
        )
        clearcast_req = bool(
            profile.get("clearcast_arpp_required", tpl["clearcast_arpp_required"])
            if dest in (TrafficDestinationEnum.LINEAR_BROADCAST, TrafficDestinationEnum.CTV_STREAMING)
            else tpl["clearcast_arpp_required"]
        )
        ffmpeg_cmd = _build_ffmpeg_command(
            dest=dest,
            slug=project_slug,
            ad_id_code=dest_ad_id,
            res_px=str(tpl["resolution_px"]),
            bitrate_mbps=float(tpl["video_bitrate_mbps"]),
            lufs_target=lufs_val,
            fps_int=fps_int,
            duration_sec=total_program_sec,
        )
        mezzanine_profiles.append(
            ChannelMezzanineProfileSpec(
                destination=dest,
                ad_id_code=dest_ad_id,
                resolution_px=str(tpl["resolution_px"]),
                aspect_ratio=str(tpl["aspect_ratio"]),
                codec_container=str(tpl["codec_container"]),
                video_bitrate_mbps=float(tpl["video_bitrate_mbps"]),
                audio_lufs_target=round(lufs_val, 1),
                safe_title_pct=float(tpl["safe_title_pct"]),
                ffmpeg_transcode_cmd=ffmpeg_cmd,
                clearcast_arpp_required=clearcast_req,
            )
        )

    vast_beacons: List[VastTrackingBeaconSpec] = [
        VastTrackingBeaconSpec(
            event_name="start",
            offset_sec=0.0,
            tracking_url_template=f"https://track.omni-adserver.example/vast42?ad_id={ad_id_root}&event=start&cb=[CACHEBUSTING]",
        ),
        VastTrackingBeaconSpec(
            event_name="firstQuartile",
            offset_sec=round(total_program_sec * 0.25, 2),
            tracking_url_template=f"https://track.omni-adserver.example/vast42?ad_id={ad_id_root}&event=firstQuartile&cb=[CACHEBUSTING]",
        ),
        VastTrackingBeaconSpec(
            event_name="midpoint",
            offset_sec=round(total_program_sec * 0.50, 2),
            tracking_url_template=f"https://track.omni-adserver.example/vast42?ad_id={ad_id_root}&event=midpoint&cb=[CACHEBUSTING]",
        ),
        VastTrackingBeaconSpec(
            event_name="thirdQuartile",
            offset_sec=round(total_program_sec * 0.75, 2),
            tracking_url_template=f"https://track.omni-adserver.example/vast42?ad_id={ad_id_root}&event=thirdQuartile&cb=[CACHEBUSTING]",
        ),
        VastTrackingBeaconSpec(
            event_name="complete",
            offset_sec=round(total_program_sec, 2),
            tracking_url_template=f"https://track.omni-adserver.example/vast42?ad_id={ad_id_root}&event=complete&cb=[CACHEBUSTING]",
        ),
        VastTrackingBeaconSpec(
            event_name="skip",
            offset_sec=round(min(5.0, max(1.0, total_program_sec * 0.20)), 2),
            tracking_url_template=f"https://track.omni-adserver.example/vast42?ad_id={ad_id_root}&event=skip&cb=[CACHEBUSTING]",
        ),
    ]

    # Deterministic 90kHz MPEG-TS PTS splice tick anchored at 01:00:00:00 FFOA (324,000,000 ticks)
    pts_base_1h = 3600 * 90_000
    pts_program_ticks = int(round(total_program_sec * 90_000))
    scte35_splice_pts_ticks = pts_base_1h + pts_program_ticks

    return MasterEditorialConformManifest(
        manifest_version=__version__,
        domain_key=domain_key,
        ad_id_root=ad_id_root,
        head_slate_tc=HEAD_SLATE_TC,
        two_pop_tc=TWO_POP_TC,
        ffoa_tc=FFOA_BASE_TC,
        scte35_splice_pts_ticks=scte35_splice_pts_ticks,
        total_program_frames=total_program_frames,
        max_drift_frames=max_drift_frames,
        conform_locked=conform_locked,
        timecode_offsets=timecode_offsets,
        mezzanine_profiles=mezzanine_profiles,
        vast_beacons=vast_beacons,
        scene_locks=scene_locks,
    )


compile_editorial_conform_manifest = synthesize_editorial_conform_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterEditorialConformManifest] = None,
    fps: float = 24,
) -> MasterEditorialConformManifest:
    if isinstance(manifest, MasterEditorialConformManifest):
        return manifest
    if isinstance(bible, MasterEditorialConformManifest):
        return bible
    existing = _get(bible, "master_editorial_conform", None) or _get(bible, "editorial_conform", None)
    if isinstance(existing, MasterEditorialConformManifest) and existing.scene_locks:
        return existing
    return synthesize_editorial_conform_manifest(bible, fps=fps)


def export_editorial_conform_json(manifest: MasterEditorialConformManifest) -> str:
    """Serializes MasterEditorialConformManifest to formatted JSON string."""
    return manifest.model_dump_json(indent=2)


def export_vast_4_2_xml(
    bible: Any,
    manifest: Optional[MasterEditorialConformManifest] = None,
    fps: float = 24.0,
) -> str:
    """Exports an IAB VAST 4.2 XML ad tag document parseable by xml.etree.ElementTree."""
    fps_val = max(1.0, float(fps or 24.0))
    resolved = _resolve_manifest(bible, manifest, fps=fps_val)
    raw_title = (
        str(_get(bible, "project_title", "") or "")
        if not isinstance(bible, MasterEditorialConformManifest)
        else ""
    )
    project_title = " ".join(raw_title.splitlines()).strip() or f"Omni Commercial {resolved.ad_id_root}"

    total_sec = max(1.0, float(resolved.total_program_frames or int(round(32.0 * fps_val))) / fps_val)
    duration_str = _seconds_to_hms(total_sec)
    skip_beacon = next((b for b in resolved.vast_beacons if b.event_name == "skip"), None)
    skip_offset_str = _seconds_to_hms(float(skip_beacon.offset_sec)) if skip_beacon else "00:00:05"

    vast_el = ET.Element("VAST", attrib={"version": "4.2"})
    ad_el = ET.SubElement(vast_el, "Ad", attrib={"id": resolved.ad_id_root, "sequence": "1"})
    inline_el = ET.SubElement(ad_el, "InLine")

    ad_system = ET.SubElement(inline_el, "AdSystem", attrib={"version": resolved.manifest_version})
    ad_system.text = "Omni-Director AdTrafficking Engine"

    ad_title = ET.SubElement(inline_el, "AdTitle")
    ad_title.text = project_title

    impression = ET.SubElement(inline_el, "Impression", attrib={"id": "omni-imp-01"})
    impression.text = f"https://track.omni-adserver.example/vast42/imp?ad_id={resolved.ad_id_root}&cb=[CACHEBUSTING]"

    univ_id = ET.SubElement(
        inline_el,
        "UniversalAdId",
        attrib={"idRegistry": "Ad-ID", "idValue": resolved.ad_id_root},
    )
    univ_id.text = resolved.ad_id_root

    creatives_el = ET.SubElement(inline_el, "Creatives")
    creative_el = ET.SubElement(creatives_el, "Creative", attrib={"id": f"CR-{resolved.ad_id_root}", "sequence": "1"})
    linear_el = ET.SubElement(creative_el, "Linear", attrib={"skipoffset": skip_offset_str})

    dur_el = ET.SubElement(linear_el, "Duration")
    dur_el.text = duration_str

    tracking_events_el = ET.SubElement(linear_el, "TrackingEvents")
    for beacon in resolved.vast_beacons:
        tr_attrib: Dict[str, str] = {"event": beacon.event_name}
        if beacon.event_name in ("firstQuartile", "midpoint", "thirdQuartile", "skip"):
            tr_attrib["offset"] = _seconds_to_hms(beacon.offset_sec) if beacon.offset_sec >= 1.0 else "00:00:01"
        tr_el = ET.SubElement(tracking_events_el, "Tracking", attrib=tr_attrib)
        tr_el.text = beacon.tracking_url_template

    media_files_el = ET.SubElement(linear_el, "MediaFiles")
    for prof in resolved.mezzanine_profiles:
        w_str, h_str = (prof.resolution_px.split("x") + ["1080"])[:2]
        dest_val = prof.destination.value if hasattr(prof.destination, "value") else str(prof.destination)
        mime_type = "application/mxf" if "MXF" in prof.codec_container.upper() else "video/mp4"
        mf_el = ET.SubElement(
            media_files_el,
            "MediaFile",
            attrib={
                "id": prof.ad_id_code,
                "delivery": "progressive",
                "type": mime_type,
                "width": w_str,
                "height": h_str,
                "codec": prof.codec_container,
                "bitrate": str(int(round(prof.video_bitrate_mbps * 1000.0))),
            },
        )
        mf_el.text = f"https://cdn.omni-adserver.example/mezzanine/{prof.ad_id_code}_{dest_val}.{ 'mxf' if mime_type == 'application/mxf' else 'mp4' }"

    try:
        ET.indent(vast_el, space="  ")
    except AttributeError:
        pass
    xml_body = ET.tostring(vast_el, encoding="unicode")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{xml_body}\n'


def export_conform_reconciliation_edl(
    bible: Any,
    manifest: Optional[MasterEditorialConformManifest] = None,
    fps: int = 24,
) -> str:
    """Exports an FFOA 01:00:00:00 CMX 3600 EDL with Head Slate (00:59:50:00), 2-pop (00:59:58:00), and promoted take clips."""
    resolved = _resolve_manifest(bible, manifest, fps=fps)
    fps_val = max(1.0, float(fps or 24))
    raw_title = (
        str(_get(bible, "project_title", "") or "")
        if not isinstance(bible, MasterEditorialConformManifest)
        else ""
    )
    clean_title = " ".join(raw_title.splitlines()).strip()
    title = clean_title or f"CONFORM_{resolved.ad_id_root}"

    scenes_by_idx: Dict[int, Any] = {}
    if not isinstance(bible, MasterEditorialConformManifest):
        for sc in list(_get(bible, "scenes", None) or []):
            scenes_by_idx[int(_get(sc, "scene_index", 0) or 0)] = sc

    lines: List[str] = [
        f"TITLE: {title.upper()[:60]}",
        "FCM: NON-DROP FRAME",
        f"* AD-ID ROOT: {resolved.ad_id_root} | SCTE-35 PTS: {resolved.scte35_splice_pts_ticks}",
        "",
        f"001  SLATE    V     C        {resolved.head_slate_tc} {resolved.two_pop_tc} {resolved.head_slate_tc} {resolved.two_pop_tc}",
        f"* FROM CLIP NAME: HEAD_SLATE_ADID_{resolved.ad_id_root}.MOV",
        f"* COMMENT: BROADCAST HEAD SLATE ({resolved.head_slate_tc} - {resolved.two_pop_tc}) - AD-ID {resolved.ad_id_root}",
        "",
        f"002  TWOPOP   AA/V  C        {resolved.two_pop_tc} 00:59:58:01 {resolved.two_pop_tc} 00:59:58:01",
        "* FROM CLIP NAME: SMPTE_2POP_1KHZ_MINUS20DBFS.WAV",
        f"* COMMENT: SYNC 2-POP LEADER ({resolved.two_pop_tc} - 00:59:58:01) PRIOR TO FFOA ({resolved.ffoa_tc})",
        "",
        f"003  BL       V     C        00:59:58:01 {resolved.ffoa_tc} 00:59:58:01 {resolved.ffoa_tc}",
        "* FROM CLIP NAME: SMPTE_BLACK_LEAD_IN.MOV",
        f"* COMMENT: BLACK LEAD-IN (00:59:58:01 - {resolved.ffoa_tc}) TO FIRST FRAME OF ACTION",
        "",
    ]

    lock_by_sc = {sl.scene_number: sl for sl in resolved.scene_locks}
    for idx, off in enumerate(resolved.timecode_offsets, start=4):
        edit_num = f"{idx:03d}"
        lock = lock_by_sc.get(off.scene_index)
        dur_frames = lock.nle_duration_frames if lock is not None else max(24, int(round(8.0 * fps_val)))
        src_in = _frames_to_smpte(0, fps_val)
        src_out = _frames_to_smpte(dur_frames, fps_val)

        take_id = off.promoted_take_id.strip()
        if not take_id and not isinstance(bible, MasterEditorialConformManifest):
            sc_obj = scenes_by_idx.get(off.scene_index)
            if sc_obj is not None:
                take_id = _resolve_promoted_take_id(bible, sc_obj, off.scene_index)

        clip_name = (
            f"SCENE_{off.scene_index:02d}_{take_id}.MP4".upper()
            if take_id
            else f"SCENE_{off.scene_index:02d}_PLATE.MP4"
        )
        reel = f"A{off.scene_index:03d}C001"
        lines.extend([
            f"{edit_num}  {reel:<8} V     C        {src_in} {src_out} {off.ffoa_tc_in} {off.ffoa_tc_out}",
            f"* FROM CLIP NAME: {clip_name}",
            f"* NLE TC: {off.nle_tc_in} - {off.nle_tc_out} | VFX PULL: {off.vfx_pull_start_frame}-{off.vfx_pull_end_frame}",
            f"* CONFORM STATUS: {off.status.value.upper()} (DRIFT={off.drift_frames}F)",
            "",
        ])

    return "\n".join(lines)


def export_channel_trafficking_matrix_csv(manifest: MasterEditorialConformManifest) -> str:
    """Exports the multi-channel mezzanine trafficking & loudness spec matrix as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "destination",
        "ad_id_code",
        "resolution_px",
        "aspect_ratio",
        "codec_container",
        "video_bitrate_mbps",
        "audio_lufs_target",
        "safe_title_pct",
        "clearcast_arpp_required",
        "ffmpeg_transcode_cmd",
    ])
    for prof in manifest.mezzanine_profiles:
        dest_val = prof.destination.value if hasattr(prof.destination, "value") else str(prof.destination)
        writer.writerow([
            dest_val,
            prof.ad_id_code,
            prof.resolution_px,
            prof.aspect_ratio,
            prof.codec_container,
            f"{prof.video_bitrate_mbps:.1f}",
            f"{prof.audio_lufs_target:.1f}",
            f"{prof.safe_title_pct:.1f}",
            str(prof.clearcast_arpp_required).lower(),
            prof.ffmpeg_transcode_cmd,
        ])
    return buf.getvalue()


def export_editorial_conform_brief_md(manifest: MasterEditorialConformManifest) -> str:
    """Exports an executive Markdown Editorial Conform, FFOA Timecode & Trafficking Brief."""
    lock_label = "CONFORM LOCKED (0f DRIFT)" if manifest.conform_locked else f"DRIFT DETECTED ({manifest.max_drift_frames}f)"
    lines: List[str] = [
        f"# Online Editorial Conform & Multi-Channel Trafficking Brief — `{manifest.ad_id_root}`",
        "",
        f"- **Manifest Version**: `{manifest.manifest_version}`",
        f"- **Domain Archetype**: `{manifest.domain_key}`",
        f"- **Ad-ID Root**: `{manifest.ad_id_root}`",
        f"- **Broadcast Leader**: Head Slate `{manifest.head_slate_tc}` | 2-Pop `{manifest.two_pop_tc}` | FFOA `{manifest.ffoa_tc}`",
        f"- **SCTE-35 Splice PTS (90kHz)**: `{manifest.scte35_splice_pts_ticks}`",
        f"- **Total Program Frames**: `{manifest.total_program_frames}`",
        f"- **Max Frame Drift / Status**: `{manifest.max_drift_frames}f` (`{lock_label}`)",
        "",
        "## 3-Base Timecode Conform Matrix (NLE / FFOA / VFX 1001 Pull)",
        "| Scene | NLE TC (00:00) | FFOA TC (01:00) | VFX 1001 Pull | Promoted Take | NLE Frames | VFX Frames | Drift | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    lock_by_sc = {sl.scene_number: sl for sl in manifest.scene_locks}
    for off in manifest.timecode_offsets:
        sl = lock_by_sc.get(off.scene_index)
        nle_f = sl.nle_duration_frames if sl else 0
        vfx_f = sl.vfx_cut_frames if sl else 0
        st_val = off.status.value if hasattr(off.status, "value") else str(off.status)
        lines.append(
            f"| SC{off.scene_index:02d} | `{off.nle_tc_in}` -> `{off.nle_tc_out}` | "
            f"`{off.ffoa_tc_in}` -> `{off.ffoa_tc_out}` | `{off.vfx_pull_start_frame}-{off.vfx_pull_end_frame}` | "
            f"`{off.promoted_take_id or 'PLATE'}` | {nle_f}f | {vfx_f}f | {off.drift_frames}f | `{st_val}` |"
        )

    lines.extend([
        "",
        "## Multi-Channel Mezzanine Trafficking Matrix",
        "| Destination | Ad-ID | Resolution | Aspect | Codec / Container | Bitrate | Loudness | Safe Title | Clearcast/ARPP |",
        "|---|---|---|---|---|---|---|---|---|",
    ])
    for prof in manifest.mezzanine_profiles:
        dest_val = prof.destination.value if hasattr(prof.destination, "value") else str(prof.destination)
        lines.append(
            f"| `{dest_val}` | `{prof.ad_id_code}` | `{prof.resolution_px}` | `{prof.aspect_ratio}` | "
            f"`{prof.codec_container}` | `{prof.video_bitrate_mbps:.0f} Mbps` | `{prof.audio_lufs_target:.1f} LUFS` | "
            f"`{prof.safe_title_pct:.0f}%` | `{prof.clearcast_arpp_required}` |"
        )

    lines.extend([
        "",
        "## IAB VAST 4.2 Tracking Beacons",
        "| Event | Offset (s) | Endpoint Template |",
        "|---|---|---|",
    ])
    for b in manifest.vast_beacons:
        lines.append(f"| `{b.event_name}` | `{b.offset_sec:.2f}s` | `{b.tracking_url_template}` |")
    lines.append("")
    return "\n".join(lines)


def export_editorial_conform_bundle(
    bible: Any,
    output_dir: Union[str, Path],
    fps: int = 24,
    manifest: Optional[MasterEditorialConformManifest] = None,
) -> Dict[str, Path]:
    """Exports all 5 PM-FEAT-051 editorial conform & ad-trafficking deliverables."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest, fps=fps)

    json_path = out_path / "editorial_conform_manifest.json"
    vast_path = out_path / "vast_4_2_ad_tag.xml"
    edl_path = out_path / "conform_reconciliation_edl.edl"
    csv_path = out_path / "channel_trafficking_matrix.csv"
    md_path = out_path / "editorial_conform_brief.md"

    json_path.write_text(export_editorial_conform_json(resolved), encoding="utf-8")
    vast_path.write_text(export_vast_4_2_xml(bible, manifest=resolved, fps=fps), encoding="utf-8")
    edl_path.write_text(export_conform_reconciliation_edl(bible, manifest=resolved, fps=fps), encoding="utf-8")
    csv_path.write_text(export_channel_trafficking_matrix_csv(resolved), encoding="utf-8")
    md_path.write_text(export_editorial_conform_brief_md(resolved), encoding="utf-8")

    return {
        "editorial_conform_json": json_path,
        "vast_4_2_xml": vast_path,
        "conform_reconciliation_edl": edl_path,
        "channel_trafficking_csv": csv_path,
        "editorial_conform_brief_md": md_path,
    }


__all__ = [
    "HEAD_SLATE_TC",
    "TWO_POP_TC",
    "FFOA_BASE_TC",
    "format_editorial_conform_token",
    "synthesize_editorial_conform_manifest",
    "compile_editorial_conform_manifest",
    "export_editorial_conform_json",
    "export_vast_4_2_xml",
    "export_conform_reconciliation_edl",
    "export_channel_trafficking_matrix_csv",
    "export_editorial_conform_brief_md",
    "export_editorial_conform_bundle",
]
