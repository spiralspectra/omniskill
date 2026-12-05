"""Pro Tools AAF/OMF Audio Turnover, BWF Stems & Picture-Lock Re-Conform Engine (PM-FEAT-054).

Generates sample-accurate FFOA (01:00:00:00) and 2-Pop (00:59:58:00) audio turnover
manifests with >= 120-frame audio handles, domain-calibrated sample rates (96 kHz
for culinary_asmr; >= 48 kHz for all archetypes), 6-bus Pro Tools VCA stem routing
(DX, FX, AMB, MX, VO, AD), BWF UMID traceability, Picture-Lock Re-Conform delta
computation (EDL Change-List), and JSON/CSV/EDL/Markdown exports.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    AudioTurnoverFormatEnum,
    MasterAudioTurnoverManifest,
    MasterProductionBible,
    PictureLockReconEventSpec,
    ProToolsBusMappingSpec,
    ReconChangeOpcodeEnum,
    SamplePullModeEnum,
    SceneAudioTurnoverSpec,
    ScenePromptSpec,
)

FFOA_TC = "01:00:00:00"
TWO_POP_TC = "00:59:58:00"
DEFAULT_HANDLE_FRAMES = 120

_STEM_BUS_ORDER: Tuple[Tuple[int, str, str, str, str, float], ...] = (
    (1, "A1-A2_DX_Dialogue", "Mono/Stereo", "VCA_DX", "DX", -24.0),
    (2, "A3-A4_FX_HardDesign", "Stereo", "VCA_FX", "FX", -24.0),
    (3, "A5-A6_AMB_RoomTone", "5.1 / Stereo", "VCA_AMB", "AMB", -30.0),
    (4, "A7-A8_MX_ScoreStems", "Stereo", "VCA_MX", "MX", -26.0),
    (5, "A9_VO_Narration", "Mono", "VCA_VO", "VO", -24.0),
    (6, "A10_AD_AudioDesc", "Mono", "VCA_AD", "AD", -24.0),
)

_DEFAULT_DOMAIN_AUDIO_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_LINKED_BWF,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 120,
        "phase_correlation_min": 0.60,
        "broadcast_lufs": -24.0,
    },
    "culinary_asmr": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_LINKED_BWF,
        "sample_rate_hz": 96000,
        "bit_depth": 24,
        "default_audio_handle_frames": 144,
        "phase_correlation_min": 0.70,
        "broadcast_lufs": -24.0,
    },
    "luxury_fashion": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_EMBEDDED,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 120,
        "phase_correlation_min": 0.60,
        "broadcast_lufs": -24.0,
    },
    "kinetic_action": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_LINKED_BWF,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 144,
        "phase_correlation_min": 0.55,
        "broadcast_lufs": -24.0,
    },
    "tech_hardware": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_EMBEDDED,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 120,
        "phase_correlation_min": 0.65,
        "broadcast_lufs": -24.0,
    },
    "architectural_sanctuary": {
        "turnover_format": AudioTurnoverFormatEnum.AAF_LINKED_BWF,
        "sample_rate_hz": 48000,
        "bit_depth": 24,
        "default_audio_handle_frames": 120,
        "phase_correlation_min": 0.65,
        "broadcast_lufs": -24.0,
    },
}


def _to_plain(obj: Any) -> Any:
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
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _sha256_hex(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _frames_to_smpte(total_frames: int, fps: float = 24.0) -> str:
    fps_int = max(1, int(round(fps or 24.0)))
    frames = max(0, int(total_frames))
    ff = frames % fps_int
    total_sec = frames // fps_int
    ss = total_sec % 60
    mm = (total_sec // 60) % 60
    hh = total_sec // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _resolve_domain_profile(bible: Any, domain_profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    raw_arch = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw_arch) or "").strip().lower()
    if arch_str not in _DEFAULT_DOMAIN_AUDIO_PROFILES:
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
    merged = dict(_DEFAULT_DOMAIN_AUDIO_PROFILES[arch_str])
    merged["domain_key"] = arch_str
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _resolve_turnover_format(raw: Any) -> AudioTurnoverFormatEnum:
    if isinstance(raw, AudioTurnoverFormatEnum):
        return raw
    val = str(_to_plain(raw) or "").strip().lower()
    for member in AudioTurnoverFormatEnum:
        if member.value == val or member.name.lower() == val:
            return member
    return AudioTurnoverFormatEnum.AAF_LINKED_BWF


def _resolve_pull_mode(fps_val: float) -> SamplePullModeEnum:
    if abs(fps_val - 23.976) < 0.02:
        return SamplePullModeEnum.PULL_DOWN_01_23976
    if abs(fps_val - 25.0) < 0.02:
        return SamplePullModeEnum.PAL_25_SPEEDUP
    return SamplePullModeEnum.NO_PULL_TRUE_24


def _parse_scene_window(
    scene: Any,
    idx: int,
    total_scenes: int,
    total_runtime: float,
) -> Tuple[float, float]:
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
    start_sec = round((idx - 1) * per_scene, 3)
    end_sec = round(start_sec + per_scene, 3)
    return start_sec, end_sec


def _normalize_scenes(bible: Any) -> List[Any]:
    scenes = list(_get(bible, "scenes", None) or [])
    if scenes:
        return scenes
    return [
        ScenePromptSpec(
            scene_index=1,
            timestamp_range="00:00 - 00:08",
            scene_title="Hero Establishing Plate",
        )
    ]


def _extract_scene_timeline(bible: Any, fps: float = 24.0) -> Dict[int, Tuple[int, int, int]]:
    """Computes {scene_index: (ffoa_in_frame, ffoa_out_frame, duration_frames)}."""
    fps_val = max(1.0, float(fps or 24.0))
    ffoa_base = int(round(3600.0 * fps_val))
    scenes = _normalize_scenes(bible)
    total_scenes = len(scenes)
    total_runtime = float(_get(bible, "total_runtime_seconds", total_scenes * 8.0) or (total_scenes * 8.0))
    cursor = 0
    timeline: Dict[int, Tuple[int, int, int]] = {}
    for pos, sc in enumerate(scenes, start=1):
        sc_idx = int(_get(sc, "scene_index", pos) or pos)
        start_sec, end_sec = _parse_scene_window(sc, pos, total_scenes, total_runtime)
        dur_frames = max(24, int(round(max(1.0, end_sec - start_sec) * fps_val)))
        in_f = ffoa_base + cursor
        out_f = in_f + dur_frames
        timeline[sc_idx] = (in_f, out_f, dur_frames)
        cursor += dur_frames
    return timeline


def compute_picture_lock_recon(
    baseline_bible: Any,
    revised_bible: Any,
    fps: float = 24.0,
) -> List[PictureLockReconEventSpec]:
    """Computes Pro Tools picture-lock re-conform edit events between baseline and revised bibles (PM-FEAT-054)."""
    fps_val = max(1.0, float(fps or 24.0))
    stem_names = [bus[4] for bus in _STEM_BUS_ORDER]

    if baseline_bible is None and revised_bible is None:
        return []
    if baseline_bible is None:
        baseline_bible = revised_bible
    if revised_bible is None:
        revised_bible = baseline_bible

    base_tl = _extract_scene_timeline(baseline_bible, fps=fps_val)
    rev_tl = _extract_scene_timeline(revised_bible, fps=fps_val)
    all_indices = sorted(set(base_tl.keys()) | set(rev_tl.keys()))

    events: List[PictureLockReconEventSpec] = []
    for ev_num, sc_idx in enumerate(all_indices, start=1):
        in_base = sc_idx in base_tl
        in_rev = sc_idx in rev_tl
        if in_rev and not in_base:
            new_in_f, new_out_f, new_dur = rev_tl[sc_idx]
            events.append(
                PictureLockReconEventSpec(
                    event_id=f"RECON-{ev_num:03d}",
                    scene_index=sc_idx,
                    opcode=ReconChangeOpcodeEnum.INSERT,
                    old_in_tc=_frames_to_smpte(new_in_f, fps_val),
                    old_out_tc=_frames_to_smpte(new_in_f, fps_val),
                    new_in_tc=_frames_to_smpte(new_in_f, fps_val),
                    new_out_tc=_frames_to_smpte(new_out_f, fps_val),
                    delta_frames=new_dur,
                    affected_stems=stem_names,
                    reconform_notes=f"Inserted scene SC{sc_idx:02d} (+{new_dur}f across all 6 audio stems).",
                )
            )
        elif in_base and not in_rev:
            old_in_f, old_out_f, old_dur = base_tl[sc_idx]
            events.append(
                PictureLockReconEventSpec(
                    event_id=f"RECON-{ev_num:03d}",
                    scene_index=sc_idx,
                    opcode=ReconChangeOpcodeEnum.DELETE,
                    old_in_tc=_frames_to_smpte(old_in_f, fps_val),
                    old_out_tc=_frames_to_smpte(old_out_f, fps_val),
                    new_in_tc=_frames_to_smpte(old_in_f, fps_val),
                    new_out_tc=_frames_to_smpte(old_in_f, fps_val),
                    delta_frames=-old_dur,
                    affected_stems=stem_names,
                    reconform_notes=f"Deleted scene SC{sc_idx:02d} (-{old_dur}f ripple).",
                )
            )
        else:
            old_in_f, old_out_f, old_dur = base_tl[sc_idx]
            new_in_f, new_out_f, new_dur = rev_tl[sc_idx]
            dur_delta = new_dur - old_dur
            in_delta = new_in_f - old_in_f

            if dur_delta == 0 and in_delta == 0:
                opcode = ReconChangeOpcodeEnum.UNCHANGED
                delta_f = 0
                notes = f"Picture-lock verified unchanged ({new_dur}f)."
            elif dur_delta == 0 and in_delta != 0:
                opcode = ReconChangeOpcodeEnum.SLIP
                delta_f = in_delta
                notes = f"Ripple slip by {in_delta:+d}f due to upstream editorial conform change."
            elif dur_delta != 0 and in_delta != 0 and new_out_f == old_out_f:
                opcode = ReconChangeOpcodeEnum.TRIM_HEAD
                delta_f = dur_delta
                notes = f"Head trim delta {dur_delta:+d}f on SC{sc_idx:02d} ({old_dur}f -> {new_dur}f)."
            else:
                opcode = ReconChangeOpcodeEnum.TRIM_TAIL
                delta_f = dur_delta
                notes = f"Tail trim delta {dur_delta:+d}f on SC{sc_idx:02d} ({old_dur}f -> {new_dur}f)."

            events.append(
                PictureLockReconEventSpec(
                    event_id=f"RECON-{ev_num:03d}",
                    scene_index=sc_idx,
                    opcode=opcode,
                    old_in_tc=_frames_to_smpte(old_in_f, fps_val),
                    old_out_tc=_frames_to_smpte(old_out_f, fps_val),
                    new_in_tc=_frames_to_smpte(new_in_f, fps_val),
                    new_out_tc=_frames_to_smpte(new_out_f, fps_val),
                    delta_frames=delta_f,
                    affected_stems=stem_names,
                    reconform_notes=notes,
                )
            )

    return events


def compile_audio_turnover_manifest(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
    baseline_bible: Optional[Any] = None,
) -> MasterAudioTurnoverManifest:
    """Compiles a MasterAudioTurnoverManifest for Pro Tools AAF/BWF turnover (PM-FEAT-054)."""
    profile = _resolve_domain_profile(bible, domain_profile)
    domain_key = str(profile["domain_key"])
    fps_val = max(1.0, float(fps or 24.0))

    project_title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"

    sample_rate_hz = int(profile.get("sample_rate_hz", 48000) or 48000)
    if domain_key == "culinary_asmr" and "sample_rate_hz" not in (domain_profile or {}):
        sample_rate_hz = 96000
    sample_rate_hz = max(48000, sample_rate_hz)

    bit_depth = max(24, int(profile.get("bit_depth", 24) or 24))
    handle_frames = max(DEFAULT_HANDLE_FRAMES, int(profile.get("default_audio_handle_frames", DEFAULT_HANDLE_FRAMES) or DEFAULT_HANDLE_FRAMES))
    turnover_format = _resolve_turnover_format(profile.get("turnover_format", AudioTurnoverFormatEnum.AAF_LINKED_BWF))
    pull_mode = _resolve_pull_mode(fps_val)
    phase_min = float(profile.get("phase_correlation_min", 0.60) or 0.60)
    drift_ms = float(profile.get("sample_sync_drift_ms", 0.0) or 0.0)

    # Resolve target LUFS from master_audio_mixer or broadcast_qc if present
    base_lufs = float(profile.get("broadcast_lufs", -24.0) or -24.0)
    mixer = _get(bible, "master_audio_mixer", None)
    if mixer is not None:
        m_lufs = _get(mixer, "master_lufs_target", None)
        if m_lufs is not None:
            base_lufs = float(m_lufs)

    bus_mappings: List[ProToolsBusMappingSpec] = []
    for track_idx, track_name, width, vca, bus_out, bus_lufs in _STEM_BUS_ORDER:
        target_lufs = base_lufs if bus_out in ("DX", "FX", "VO", "AD") else bus_lufs
        bus_mappings.append(
            ProToolsBusMappingSpec(
                track_index=track_idx,
                track_name=track_name,
                channel_width=width,
                vca_group=vca,
                bus_output=bus_out,
                lufs_target=round(target_lufs, 1),
                sample_rate_hz=sample_rate_hz,
                bit_depth=bit_depth,
            )
        )

    scenes = _normalize_scenes(bible)
    total_scenes = len(scenes)
    total_runtime = float(_get(bible, "total_runtime_seconds", total_scenes * 8.0) or (total_scenes * 8.0))
    ffoa_base = int(round(3600.0 * fps_val))

    scene_specs: List[SceneAudioTurnoverSpec] = []
    cursor_f = 0
    for pos, sc in enumerate(scenes, start=1):
        sc_idx = int(_get(sc, "scene_index", pos) or pos)
        sc_title = str(_get(sc, "scene_title", f"Scene {sc_idx}") or f"Scene {sc_idx}")
        start_sec, end_sec = _parse_scene_window(sc, pos, total_scenes, total_runtime)
        dur_frames = max(24, int(round(max(1.0, end_sec - start_sec) * fps_val)))
        cut_in_f = ffoa_base + cursor_f
        cut_out_f = cut_in_f + dur_frames
        pull_in_f = max(0, cut_in_f - handle_frames)
        pull_out_f = cut_out_f + handle_frames
        cursor_f += dur_frames

        cut_in_tc = _frames_to_smpte(cut_in_f, fps_val)
        cut_out_tc = _frames_to_smpte(cut_out_f, fps_val)
        pull_in_tc = _frames_to_smpte(pull_in_f, fps_val)
        pull_out_tc = _frames_to_smpte(pull_out_f, fps_val)

        umid_digest = _sha256_hex(f"{project_slug}:{domain_key}:SC{sc_idx:02d}:{sample_rate_hz}")[:12].upper()
        umid_prefix = f"060A2B3401010105-{umid_digest}"
        sc_token = (
            f"[AUDIO_TURNOVER: SC{sc_idx:02d} | {sample_rate_hz}Hz/{bit_depth}b | "
            f"handles={handle_frames}f | cut={cut_in_tc}-{cut_out_tc} | "
            f"pull={pull_in_tc}-{pull_out_tc} | stems={len(bus_mappings)} | drift={drift_ms:.2f}ms]"
        )
        scene_specs.append(
            SceneAudioTurnoverSpec(
                scene_index=sc_idx,
                scene_title=sc_title,
                cut_in_tc=cut_in_tc,
                cut_out_tc=cut_out_tc,
                cut_duration_frames=dur_frames,
                audio_handle_frames=handle_frames,
                pull_in_tc=pull_in_tc,
                pull_out_tc=pull_out_tc,
                bwf_umid_prefix=umid_prefix,
                stem_clip_count=len(bus_mappings),
                phase_correlation_min=phase_min,
                sample_sync_drift_ms=round(drift_ms, 3),
                audio_turnover_token=sc_token,
            )
        )

    recon_events = compute_picture_lock_recon(
        baseline_bible=baseline_bible if baseline_bible is not None else bible,
        revised_bible=bible,
        fps=fps_val,
    )
    total_bwf_clips = sum(sp.stem_clip_count for sp in scene_specs)
    total_recon_delta = sum(abs(ev.delta_frames) for ev in recon_events)
    zero_drift_verified = all(sp.sample_sync_drift_ms <= 0.5 for sp in scene_specs)

    master_token = (
        f"[AUDIO_TURNOVER: format={turnover_format.value} | {sample_rate_hz}Hz/{bit_depth}b | "
        f"fps={fps_val:g} | pull={pull_mode.value} | handles={handle_frames}f | "
        f"2pop={TWO_POP_TC} | ffoa={FFOA_TC} | buses={len(bus_mappings)} | "
        f"clips={total_bwf_clips} | recon_delta={total_recon_delta}f | "
        f"zero_drift={zero_drift_verified}]"
    )

    return MasterAudioTurnoverManifest(
        project_title=project_title,
        domain_archetype=domain_key,
        turnover_format=turnover_format,
        sample_rate_hz=sample_rate_hz,
        bit_depth=bit_depth,
        fps=fps_val,
        pull_mode=pull_mode,
        default_audio_handle_frames=handle_frames,
        ffoa_tc=FFOA_TC,
        two_pop_tc=TWO_POP_TC,
        bus_mappings=bus_mappings,
        scene_specs=scene_specs,
        recon_events=recon_events,
        total_bwf_clips=total_bwf_clips,
        total_recon_delta_frames=total_recon_delta,
        zero_drift_verified=zero_drift_verified,
        turnover_master_token=master_token,
    )


def synthesize_audio_turnover_manifest(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
    baseline_bible: Optional[Any] = None,
) -> MasterAudioTurnoverManifest:
    """Alias wrapper for compile_audio_turnover_manifest (PM-FEAT-054)."""
    return compile_audio_turnover_manifest(
        bible,
        domain_profile=domain_profile,
        fps=fps,
        baseline_bible=baseline_bible,
    )


def synthesize_default_audio_turnover(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
) -> MasterAudioTurnoverManifest:
    """Default synthesizer wrapper for compile_audio_turnover_manifest (PM-FEAT-054)."""
    return compile_audio_turnover_manifest(
        bible,
        domain_profile=domain_profile,
        fps=fps,
        baseline_bible=None,
    )


def _resolve_manifest(
    manifest_or_bible: Any,
    manifest: Optional[MasterAudioTurnoverManifest] = None,
    fps: float = 24.0,
    baseline_bible: Optional[Any] = None,
) -> MasterAudioTurnoverManifest:
    if isinstance(manifest, MasterAudioTurnoverManifest):
        return manifest
    if isinstance(manifest_or_bible, MasterAudioTurnoverManifest):
        return manifest_or_bible
    existing = _get(manifest_or_bible, "master_audio_turnover", None) or _get(manifest_or_bible, "audio_turnover", None)
    if isinstance(existing, MasterAudioTurnoverManifest) and existing.scene_specs and baseline_bible is None:
        return existing
    return compile_audio_turnover_manifest(manifest_or_bible, fps=fps, baseline_bible=baseline_bible)


def format_audio_turnover_token(
    bible_or_manifest: Any,
    scene_index: Optional[Union[int, Any]] = None,
) -> str:
    """Formats the machine-parseable [AUDIO_TURNOVER: ...] telemetry token (PM-FEAT-054)."""
    manifest = _resolve_manifest(bible_or_manifest)
    if scene_index is not None:
        if isinstance(scene_index, int):
            sc_idx = scene_index
        else:
            sc_idx = int(_get(scene_index, "scene_index", _get(scene_index, "scene_number", 1)) or 1)
        for sp in manifest.scene_specs:
            if sp.scene_index == sc_idx and sp.audio_turnover_token:
                return sp.audio_turnover_token
        return (
            f"[AUDIO_TURNOVER: SC{sc_idx:02d} | {manifest.sample_rate_hz}Hz/{manifest.bit_depth}b | "
            f"handles={manifest.default_audio_handle_frames}f | stems={len(manifest.bus_mappings)} | "
            f"zero_drift={manifest.zero_drift_verified}]"
        )
    if manifest.turnover_master_token:
        return manifest.turnover_master_token
    fmt_val = manifest.turnover_format.value if hasattr(manifest.turnover_format, "value") else str(manifest.turnover_format)
    pull_val = manifest.pull_mode.value if hasattr(manifest.pull_mode, "value") else str(manifest.pull_mode)
    return (
        f"[AUDIO_TURNOVER: format={fmt_val} | {manifest.sample_rate_hz}Hz/{manifest.bit_depth}b | "
        f"fps={manifest.fps:g} | pull={pull_val} | handles={manifest.default_audio_handle_frames}f | "
        f"2pop={manifest.two_pop_tc} | ffoa={manifest.ffoa_tc} | buses={len(manifest.bus_mappings)} | "
        f"clips={manifest.total_bwf_clips} | recon_delta={manifest.total_recon_delta_frames}f | "
        f"zero_drift={manifest.zero_drift_verified}]"
    )


def export_audio_turnover_json(manifest_or_bible: Any) -> str:
    """Serializes MasterAudioTurnoverManifest to formatted JSON string."""
    manifest = _resolve_manifest(manifest_or_bible)
    return manifest.model_dump_json(indent=2)


def export_pro_tools_track_sheet_csv(manifest_or_bible: Any) -> str:
    """Exports the Pro Tools 6-bus track sheet & BWF handle pull CSV."""
    manifest = _resolve_manifest(manifest_or_bible)
    recon_by_sc = {ev.scene_index: ev for ev in manifest.recon_events}

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_index",
        "scene_title",
        "track_index",
        "track_name",
        "bus_output",
        "vca_group",
        "channel_width",
        "cut_in_tc",
        "cut_out_tc",
        "pull_in_tc",
        "pull_out_tc",
        "audio_handle_frames",
        "sample_rate_hz",
        "bit_depth",
        "lufs_target",
        "bwf_umid",
        "phase_correlation_min",
        "sample_sync_drift_ms",
        "recon_opcode",
        "recon_delta_frames",
    ])
    for sp in manifest.scene_specs:
        rev = recon_by_sc.get(sp.scene_index)
        op_val = rev.opcode.value if (rev and hasattr(rev.opcode, "value")) else (str(rev.opcode) if rev else "unchanged")
        delta_f = rev.delta_frames if rev else 0
        for bus in manifest.bus_mappings:
            writer.writerow([
                sp.scene_index,
                sp.scene_title,
                bus.track_index,
                bus.track_name,
                bus.bus_output,
                bus.vca_group,
                bus.channel_width,
                sp.cut_in_tc,
                sp.cut_out_tc,
                sp.pull_in_tc,
                sp.pull_out_tc,
                sp.audio_handle_frames,
                bus.sample_rate_hz,
                bus.bit_depth,
                f"{bus.lufs_target:.1f}",
                f"{sp.bwf_umid_prefix}-{bus.bus_output}",
                f"{sp.phase_correlation_min:.2f}",
                f"{sp.sample_sync_drift_ms:.3f}",
                op_val,
                delta_f,
            ])
    return buf.getvalue()


def export_picture_lock_changelist_edl(
    manifest_or_recon: Any,
    baseline_bible: Optional[Any] = None,
    revised_bible: Optional[Any] = None,
    fps: int = 24,
) -> str:
    """Exports a Pro Tools / CMX 3600 Picture-Lock Re-Conform Change-List EDL (PM-FEAT-054)."""
    fps_val = max(1.0, float(fps or 24.0))
    if baseline_bible is not None and revised_bible is not None:
        recon_events = compute_picture_lock_recon(baseline_bible, revised_bible, fps=fps_val)
        title = str(_get(revised_bible, "project_title", "OMNI_AUDIO_RECON") or "OMNI_AUDIO_RECON")
        sample_rate_hz = 96000 if str(_get(revised_bible, "domain_archetype", "")).lower() == "culinary_asmr" else 48000
        pull_mode = _resolve_pull_mode(fps_val).value
        handle_frames = DEFAULT_HANDLE_FRAMES
        two_pop_tc = TWO_POP_TC
        ffoa_tc = FFOA_TC
    elif isinstance(manifest_or_recon, (list, tuple)):
        recon_events = list(manifest_or_recon)
        title = "OMNI_AUDIO_RECON"
        sample_rate_hz = 48000
        pull_mode = _resolve_pull_mode(fps_val).value
        handle_frames = DEFAULT_HANDLE_FRAMES
        two_pop_tc = TWO_POP_TC
        ffoa_tc = FFOA_TC
    else:
        manifest = _resolve_manifest(manifest_or_recon, fps=fps_val)
        recon_events = list(manifest.recon_events)
        title = manifest.project_title or "OMNI_AUDIO_RECON"
        sample_rate_hz = manifest.sample_rate_hz
        pull_mode = manifest.pull_mode.value if hasattr(manifest.pull_mode, "value") else str(manifest.pull_mode)
        handle_frames = manifest.default_audio_handle_frames
        two_pop_tc = manifest.two_pop_tc
        ffoa_tc = manifest.ffoa_tc

    clean_title = re.sub(r"\s+", " ", title).strip().upper()[:48] or "OMNI_AUDIO_RECON"
    lines: List[str] = [
        f"TITLE: {clean_title}_RECON",
        "FCM: NON-DROP FRAME",
        f"* SAMPLE_RATE: {sample_rate_hz}HZ | PULL_MODE: {pull_mode} | HANDLES: {handle_frames}F",
        f"* TWO_POP: {two_pop_tc} | FFOA: {ffoa_tc}",
        "",
        f"001  TWOPOP   A     C        {two_pop_tc} 00:59:58:01 {two_pop_tc} 00:59:58:01",
        "* FROM CLIP NAME: SMPTE_2POP_1KHZ_MINUS20DBFS.BWF",
        f"* COMMENT: 2-POP AUDIO SYNC REFERENCE PRIOR TO FFOA ({ffoa_tc})",
        "",
    ]

    for idx, ev in enumerate(recon_events, start=2):
        op_val = ev.opcode.value if hasattr(ev.opcode, "value") else str(ev.opcode)
        reel = f"BWF{ev.scene_index:03d}"
        stems_str = ",".join(ev.affected_stems) if ev.affected_stems else "DX,FX,AMB,MX,VO,AD"
        lines.extend([
            f"{idx:03d}  {reel:<8} A     C        {ev.old_in_tc} {ev.old_out_tc} {ev.new_in_tc} {ev.new_out_tc}",
            f"* FROM CLIP NAME: SC{ev.scene_index:02d}_STEMS_AAF.BWF",
            f"* RECON_OP: {op_val.upper()} | DELTA_FRAMES: {ev.delta_frames:+d}F | STEMS: {stems_str}",
            f"* COMMENT: {ev.reconform_notes or 'Picture-lock re-conform event'}",
            "",
        ])

    return "\n".join(lines)


def export_audio_turnover_spec_md(manifest_or_bible: Any) -> str:
    """Exports an executive Markdown Pro Tools AAF Turnover & Picture-Lock Recon Spec."""
    manifest = _resolve_manifest(manifest_or_bible)
    fmt_val = manifest.turnover_format.value if hasattr(manifest.turnover_format, "value") else str(manifest.turnover_format)
    pull_val = manifest.pull_mode.value if hasattr(manifest.pull_mode, "value") else str(manifest.pull_mode)
    drift_status = "ZERO DRIFT VERIFIED" if manifest.zero_drift_verified else "DRIFT WARNING"

    lines: List[str] = [
        f"# Pro Tools AAF/BWF Audio Turnover & Picture-Lock Recon Spec — `{manifest.project_title}`",
        "",
        f"- **Domain Archetype**: `{manifest.domain_archetype}`",
        f"- **Turnover Format**: `{fmt_val}`",
        f"- **Sample Rate / Bit Depth**: `{manifest.sample_rate_hz} Hz / {manifest.bit_depth}-bit BWF`",
        f"- **Frame Rate / Pull Mode**: `{manifest.fps:g} fps` (`{pull_val}`)",
        f"- **Audio Handle Pulls**: `{manifest.default_audio_handle_frames} frames`",
        f"- **Leader Sync**: 2-Pop `{manifest.two_pop_tc}` | FFOA `{manifest.ffoa_tc}`",
        f"- **Total BWF Stem Clips**: `{manifest.total_bwf_clips}`",
        f"- **Total Recon Delta**: `{manifest.total_recon_delta_frames}f` (`{drift_status}`)",
        f"- **Telemetry Token**: `{manifest.turnover_master_token}`",
        "",
        "## Pro Tools Bus & VCA Routing Matrix",
        "| Track # | Track Name | Width | VCA Group | Bus Output | LUFS Target | Sample Rate | Bit Depth |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for b in manifest.bus_mappings:
        lines.append(
            f"| {b.track_index} | `{b.track_name}` | `{b.channel_width}` | `{b.vca_group}` | "
            f"`{b.bus_output}` | `{b.lufs_target:.1f} LUFS` | `{b.sample_rate_hz} Hz` | `{b.bit_depth}-bit` |"
        )

    lines.extend([
        "",
        "## Scene AAF/BWF Handle Pull Matrix",
        "| Scene | Title | Cut In -> Out | Pull In -> Out (Handles) | Frames | BWF UMID Prefix | Phase Min | Drift (ms) |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for sp in manifest.scene_specs:
        lines.append(
            f"| SC{sp.scene_index:02d} | {sp.scene_title} | `{sp.cut_in_tc}` -> `{sp.cut_out_tc}` | "
            f"`{sp.pull_in_tc}` -> `{sp.pull_out_tc}` (`±{sp.audio_handle_frames}f`) | "
            f"{sp.cut_duration_frames}f | `{sp.bwf_umid_prefix}` | `{sp.phase_correlation_min:.2f}` | "
            f"`{sp.sample_sync_drift_ms:.3f} ms` |"
        )

    lines.extend([
        "",
        "## Picture-Lock Re-Conform Change-List",
        "| Event ID | Scene | Opcode | Old In -> Out | New In -> Out | Delta | Affected Stems | Notes |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for ev in manifest.recon_events:
        op_val = ev.opcode.value if hasattr(ev.opcode, "value") else str(ev.opcode)
        stems_str = ",".join(ev.affected_stems)
        lines.append(
            f"| `{ev.event_id}` | SC{ev.scene_index:02d} | `{op_val}` | "
            f"`{ev.old_in_tc}` -> `{ev.old_out_tc}` | `{ev.new_in_tc}` -> `{ev.new_out_tc}` | "
            f"`{ev.delta_frames:+d}f` | `{stems_str}` | {ev.reconform_notes} |"
        )
    lines.append("")
    return "\n".join(lines)


def export_audio_turnover_bundle(
    bible: Any,
    output_dir: Union[str, Path],
    fps: float = 24.0,
    manifest: Optional[MasterAudioTurnoverManifest] = None,
    baseline_bible: Optional[Any] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-054 Pro Tools AAF turnover & recon deliverables to output_dir."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest=manifest, fps=fps, baseline_bible=baseline_bible)

    json_path = out_path / "audio_aaf_turnover.json"
    csv_path = out_path / "pro_tools_track_sheet.csv"
    edl_path = out_path / "picture_lock_changelist.edl"
    md_path = out_path / "audio_turnover_spec.md"

    json_path.write_text(export_audio_turnover_json(resolved), encoding="utf-8")
    csv_path.write_text(export_pro_tools_track_sheet_csv(resolved), encoding="utf-8")
    edl_path.write_text(export_picture_lock_changelist_edl(resolved, fps=int(round(fps or 24))), encoding="utf-8")
    md_path.write_text(export_audio_turnover_spec_md(resolved), encoding="utf-8")

    return {
        "audio_aaf_turnover": json_path,
        "pro_tools_track_sheet": csv_path,
        "picture_lock_changelist": edl_path,
        "audio_turnover_spec": md_path,
    }


__all__ = [
    "FFOA_TC",
    "TWO_POP_TC",
    "DEFAULT_HANDLE_FRAMES",
    "compute_picture_lock_recon",
    "compile_audio_turnover_manifest",
    "synthesize_audio_turnover_manifest",
    "synthesize_default_audio_turnover",
    "format_audio_turnover_token",
    "export_audio_turnover_json",
    "export_pro_tools_track_sheet_csv",
    "export_picture_lock_changelist_edl",
    "export_audio_turnover_spec_md",
    "export_audio_turnover_bundle",
]
