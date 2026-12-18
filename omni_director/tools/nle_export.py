"""Industry NLE Timeline & Production Export Suite (CMX 3600 EDL, FCPXML 1.10, CSV, Call Sheet)."""

from __future__ import annotations

import csv
import importlib
import inspect
import io
import logging
import re
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union
from xml.sax.saxutils import escape as xml_escape

from omni_director.schemas import MasterProductionBible, ScenePromptSpec, neutralize_csv_cell

logger = logging.getLogger("omni_director.nle_export")

_INLINE_SECRET_KV_RE = re.compile(
    r"(?i)\b(api[_-]?key|apikey|password|passwd|pwd|secret|access[_-]?key|private[_-]?key|"
    r"client[_-]?secret|auth[_-]?token|refresh[_-]?token|id[_-]?token|authorization|bearer|credential)\b"
    r"(\s*[:=]\s*)([^\s,;\"'\]})]+)"
)


def _sanitize_error_message(raw_message: Any, max_len: int = 500) -> str:
    """Sanitize exception text to prevent leaking credentials or tokens in telemetry/logs."""
    from omni_director.telemetry import _sanitize_value

    cleaned = str(_sanitize_value(str(raw_message or "")))
    cleaned = _INLINE_SECRET_KV_RE.sub(r"\1\2[REDACTED]", cleaned)
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip() + "..."
    return cleaned


def _seconds_to_smpte_frames(seconds: float, fps: int = 24) -> str:
    """Format seconds as SMPTE timecode HH:MM:SS:FF at given fps."""
    safe_fps = max(1, int(round(fps or 24)))
    total_frames = max(0, int(round(seconds * safe_fps)))
    ff = total_frames % safe_fps
    total_seconds = total_frames // safe_fps
    ss = total_seconds % 60
    mm = (total_seconds // 60) % 60
    hh = total_seconds // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _parse_scene_window(
    scene: ScenePromptSpec,
    scene_idx: int,
    total_scenes: int,
    total_runtime: float,
) -> Tuple[float, float]:
    """Extract (start_sec, end_sec) from scene.timestamp_range or proportional fallback."""
    ts = getattr(scene, "timestamp_range", "") or ""
    match = re.search(r"(\d+):(\d+)\s*[-–—]\s*(\d+):(\d+)", ts)
    if match:
        m1, s1, m2, s2 = map(int, match.groups())
        start_sec = float(m1 * 60 + s1)
        end_sec = float(m2 * 60 + s2)
        if end_sec > start_sec:
            return start_sec, end_sec

    per_scene = float(total_runtime) / max(1, total_scenes)
    start_sec = (scene_idx - 1) * per_scene
    end_sec = scene_idx * per_scene
    return start_sec, end_sec


def _resolve_edl_clip_name(bible: MasterProductionBible, scene: ScenePromptSpec) -> str:
    """Resolve promoted take clip name from bible.master_render_jobs, falling back to scene plate."""
    fallback = f"SCENE_{scene.scene_index:02d}_PLATE.MP4"
    master_jobs = getattr(bible, "master_render_jobs", None)
    if master_jobs is None:
        return fallback

    jobs = getattr(master_jobs, "jobs", None) or []
    matched_job: Any = None
    for job in jobs:
        if int(getattr(job, "scene_index", 0) or 0) == int(scene.scene_index):
            matched_job = job
            break
    if matched_job is None:
        return fallback

    promoted_take_id = ""
    take_scorecards = list(getattr(matched_job, "take_scorecards", None) or [])
    for card in take_scorecards:
        if getattr(card, "promoted_hero", False):
            promoted_take_id = str(getattr(card, "take_id", "") or "").strip()
            break

    qa_card = getattr(matched_job, "qa_scorecard", None)
    if not promoted_take_id and qa_card is not None and getattr(qa_card, "promoted_hero", False):
        promoted_take_id = str(
            getattr(qa_card, "take_id", "") or getattr(matched_job, "selected_take_id", "") or ""
        ).strip()

    # Support lightweight job specs without scorecard sub-objects if selected_take_id/output_media_path is set
    has_scorecards = bool(take_scorecards) or qa_card is not None
    media_path = str(getattr(matched_job, "output_media_path", "") or "").strip()
    if not promoted_take_id and not has_scorecards:
        promoted_take_id = str(getattr(matched_job, "selected_take_id", "") or "").strip()

    if promoted_take_id:
        if media_path:
            media_name = Path(media_path).name
            if promoted_take_id.lower() in media_name.lower():
                return media_name.upper()
            if not media_name.lower().startswith("rendered_scene_"):
                p = Path(media_name)
                return f"{p.stem}_{promoted_take_id}{p.suffix or '.MP4'}".upper()
        return f"SCENE_{scene.scene_index:02d}_{promoted_take_id}.MP4".upper()

    if not has_scorecards and media_path:
        return Path(media_path).name.upper()

    return fallback


def export_cmx3600_edl(
    bible: MasterProductionBible,
    fps: int = 24,
    ffoa_offset_sec: float = 0.0,
) -> str:
    """Generate an industry-standard CMX 3600 Edit Decision List (.edl) at 24fps."""
    lines = [
        f"TITLE: {bible.project_title.upper()[:60]}",
        "FCM: NON-DROP FRAME",
        "",
    ]

    total_scenes = max(1, len(bible.scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    offset_sec = max(0.0, float(ffoa_offset_sec or 0.0))

    for idx, scene in enumerate(bible.scenes, start=1):
        edit_num = f"{idx:03d}"
        rec_start_sec, rec_end_sec = _parse_scene_window(
            scene, idx, total_scenes, total_runtime
        )
        dur_sec = max(1.0, rec_end_sec - rec_start_sec)

        src_in = _seconds_to_smpte_frames(0.0, fps=fps)
        src_out = _seconds_to_smpte_frames(dur_sec, fps=fps)
        rec_in = _seconds_to_smpte_frames(rec_start_sec + offset_sec, fps=fps)
        rec_out = _seconds_to_smpte_frames(rec_end_sec + offset_sec, fps=fps)

        cam = scene.craft_camera
        focal = cam.focal_length_mm if cam else 35
        rig = cam.rig_type if cam else "Locked-off Tripod"
        comp = cam.composition if cam else "Centered Hero Framing"
        anchor = cam.action_anchor if cam else scene.scene_title
        clip_name = _resolve_edl_clip_name(bible, scene)

        lines.append(f"{edit_num}  AX       V     C        {src_in} {src_out} {rec_in} {rec_out}")
        lines.append(f"* FROM CLIP NAME: {clip_name}")
        lines.append(f"* COMMENT: CRAFT CAMERA: {focal}mm {rig} | {comp}")
        lines.append(f"* ACTION ANCHOR: {anchor}")
        lines.append("")

    edl_text = "\n".join(lines).strip() + "\n"

    # Embed CDL if master or scene color looks are defined
    has_color_look = (bible.master_color_look is not None) or any(
        getattr(s, "scene_color_look", None) is not None for s in bible.scenes
    )
    if has_color_look:
        from omni_director.tools.color_grade import embed_cdl_in_edl
        edl_text = embed_cdl_in_edl(edl_text, bible)

    return edl_text


def _resolve_fcpxml_format_params(bible: MasterProductionBible, fps: int) -> Tuple[str, int, int, str]:
    """Resolve FCPXML format name, width, height, and colorSpace from bible aspect_ratio & HDR spec."""
    aspect_raw = getattr(bible, "aspect_ratio", "16:9")
    aspect_val = (aspect_raw.value if hasattr(aspect_raw, "value") else str(aspect_raw or "16:9")).strip()

    if aspect_val == "9:16":
        format_name, width, height = f"FFVideoFormat1080x1920p{fps}", 1080, 1920
    elif aspect_val == "2.39:1":
        format_name, width, height = f"FFVideoFormat1920x804p{fps}", 1920, 804
    elif aspect_val == "1:1":
        format_name, width, height = f"FFVideoFormat1080x1080p{fps}", 1080, 1080
    else:
        format_name, width, height = f"FFVideoFormat1080p{fps}", 1920, 1080

    hdr_obj = getattr(bible, "master_hdr", None)
    if hdr_obj is None:
        hdr_obj = getattr(bible, "master_hdr_spec", None) or getattr(bible, "hdr_spec", None)

    color_space = "1-1-1 (Rec. 709)"
    if hdr_obj is True:
        color_space = "9-16-9 (Rec. 2020 PQ)"
    elif hdr_obj is not None and hdr_obj is not False:
        if isinstance(hdr_obj, dict):
            tf_raw = hdr_obj.get("transfer_function", "") or hdr_obj.get("standard", "")
            gamut_raw = hdr_obj.get("target_gamut", "") or hdr_obj.get("color_space", "")
        else:
            tf_raw = getattr(hdr_obj, "transfer_function", "") or getattr(hdr_obj, "standard", "")
            gamut_raw = getattr(hdr_obj, "target_gamut", "") or getattr(hdr_obj, "color_space", "")
        tf_val = (tf_raw.value if hasattr(tf_raw, "value") else str(tf_raw or "")).lower()
        gamut_val = (gamut_raw.value if hasattr(gamut_raw, "value") else str(gamut_raw or "")).lower()
        if "hlg" in tf_val or "b67" in tf_val:
            color_space = "9-18-9 (Rec. 2020 HLG)"
        elif "pq" in tf_val or "2084" in tf_val or "hdr10" in tf_val or "bt_2020" in gamut_val or "bt2020" in gamut_val:
            color_space = "9-16-9 (Rec. 2020 PQ)"
        elif "dci_p3" in gamut_val or "p3" in gamut_val:
            color_space = "5-1-6 (Display P3)"

    return format_name, width, height, color_space


def export_fcpxml(bible: MasterProductionBible, fps: int = 24) -> str:
    """Generate a valid Final Cut Pro / DaVinci Resolve FCPXML v1.10 timeline."""
    total_scenes = max(1, len(bible.scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    title_escaped = xml_escape(bible.project_title)

    spotting_manifest = getattr(bible, "spotting_manifest", None)
    if spotting_manifest is None:
        try:
            from omni_director.tools.editorial_spotting import build_spotting_manifest
            spotting_manifest = build_spotting_manifest(bible, fps=fps)
        except Exception as exc:
            logger.warning("Spotting manifest synthesis skipped in FCPXML: %s", exc)
            spotting_manifest = None

    beat_markers: list[Tuple[int, int, int, int, str]] = []
    tempo_bpm = 120.0
    if spotting_manifest is not None:
        tempo_bpm = float(getattr(spotting_manifest, "tempo_bpm", 120.0) or 120.0)
        bar_len = max(1, int(getattr(spotting_manifest, "bar_length_beats", 4) or 4))
        manifest_fps = max(1, int(getattr(spotting_manifest, "fps", fps) or fps))
        for beat_idx, tc_str in enumerate(getattr(spotting_manifest, "beat_grid_tc", []) or []):
            tc_parts = str(tc_str).strip().split(":")
            if len(tc_parts) != 4:
                continue
            try:
                hh, mm, ss, ff = map(int, tc_parts)
            except ValueError:
                continue
            total_sec = (hh * 3600 + mm * 60 + ss) + (ff / float(manifest_fps))
            seq_frame = max(0, int(round(total_sec * fps)))
            bar = (beat_idx // bar_len) + 1
            beat_in_bar = (beat_idx % bar_len) + 1
            beat_markers.append((beat_idx, bar, beat_in_bar, seq_frame, str(tc_str)))

    fmt_name, fmt_width, fmt_height, fmt_colorspace = _resolve_fcpxml_format_params(bible, fps)
    resources_xml = [
        f'        <format id="r1" name="{fmt_name}" '
        f'frameDuration="1/{fps}s" width="{fmt_width}" height="{fmt_height}" '
        f'colorSpace="{xml_escape(fmt_colorspace)}"/>'
    ]
    spine_xml = []

    offset_frames = 0
    for idx, scene in enumerate(bible.scenes, start=1):
        rec_start_sec, rec_end_sec = _parse_scene_window(
            scene, idx, total_scenes, total_runtime
        )
        dur_sec = max(1.0, rec_end_sec - rec_start_sec)
        clip_frames = int(round(dur_sec * fps))
        res_id = f"r{scene.scene_index + 1}"

        cam = scene.craft_camera
        focal = cam.focal_length_mm if cam else 35
        rig = cam.rig_type if cam else "Locked-off Tripod"
        anchor = cam.action_anchor if cam else scene.scene_title

        clip_name = xml_escape(f"Scene_{scene.scene_index:02d}_{scene.scene_title[:40]}")
        cam_note = xml_escape(f"{focal}mm {rig} - {anchor}")

        resources_xml.append(
            f'        <asset id="{res_id}" name="SCENE_{scene.scene_index:02d}" '
            f'start="0s" duration="{clip_frames}/{fps}s" hasVideo="1" hasAudio="1" format="r1"/>'
        )
        timemap_block = ""
        if getattr(scene, "speed_ramp", None) is not None:
            from omni_director.tools.speed_ramp import export_fcpxml_timemap
            timemap_block = "\n" + export_fcpxml_timemap(scene, sequence_fps=float(fps))

        clip_end_frame = offset_frames + clip_frames
        beat_marker_lines = []
        for beat_idx, bar, beat_in_bar, seq_frame, tc_str in beat_markers:
            if offset_frames <= seq_frame < clip_end_frame:
                local_frame = seq_frame - offset_frames
                beat_label = f"Downbeat Bar {bar}" if beat_in_bar == 1 else f"Beat {bar}.{beat_in_bar}"
                val_esc = xml_escape(f"{beat_label} ({tc_str})")
                note_esc = xml_escape(f"{tempo_bpm:.1f} BPM | Bar {bar} Beat {beat_in_bar} | Beat #{beat_idx}")
                beat_marker_lines.append(
                    f'                            <marker start="{local_frame}/{fps}s" '
                    f'duration="1/{fps}s" value="{val_esc}" note="{note_esc}"/>'
                )
        beat_markers_block = ("\n" + "\n".join(beat_marker_lines)) if beat_marker_lines else ""

        spine_xml.append(
            f'                        <asset-clip name="{clip_name}" ref="{res_id}" '
            f'offset="{offset_frames}/{fps}s" duration="{clip_frames}/{fps}s" '
            f'start="0s" format="r1">\n'
            f'                            <note>{cam_note}</note>{timemap_block}{beat_markers_block}\n'
            f'                        </asset-clip>'
        )
        offset_frames += clip_frames

    resources_block = "\n".join(resources_xml)
    spine_block = "\n".join(spine_xml)

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<fcpxml version="1.10">\n'
        '    <resources>\n'
        f'{resources_block}\n'
        '    </resources>\n'
        '    <library>\n'
        f'        <event name="{title_escaped}">\n'
        f'            <project name="{title_escaped} Timeline">\n'
        f'                <sequence format="r1" duration="{offset_frames}/{fps}s" '
        'tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">\n'
        '                    <spine>\n'
        f'{spine_block}\n'
        '                    </spine>\n'
        '                </sequence>\n'
        '            </project>\n'
        '        </event>\n'
        '    </library>\n'
        '</fcpxml>\n'
    )


_neutralize_csv_cell = neutralize_csv_cell


def export_shot_list_csv(bible: MasterProductionBible, fps: int = 24) -> str:
    """Export a structured CSV shot list for assistant directors and line producers."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "scene_index",
            "timecode_start",
            "timecode_end",
            "rig_type",
            "focal_length_mm",
            "composition",
            "action_beats",
            "audio_cues",
        ]
    )

    total_scenes = max(1, len(bible.scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)

    for idx, scene in enumerate(bible.scenes, start=1):
        rec_start_sec, rec_end_sec = _parse_scene_window(
            scene, idx, total_scenes, total_runtime
        )
        tc_start = _seconds_to_smpte_frames(rec_start_sec, fps=fps)
        tc_end = _seconds_to_smpte_frames(rec_end_sec, fps=fps)

        cam = scene.craft_camera
        rig = cam.rig_type if cam else "Locked-off Tripod"
        focal = cam.focal_length_mm if cam else 35
        comp = cam.composition if cam else "Centered Hero Framing"

        beats_str = " | ".join(str(b) for b in (scene.action_beats or []))
        audio_parts = []
        if scene.diegetic_sonic:
            audio_parts.extend(scene.diegetic_sonic.foley_cues or [])
            if scene.diegetic_sonic.dialogue_lines:
                audio_parts.extend(scene.diegetic_sonic.dialogue_lines)
        audio_str = " ; ".join(audio_parts)

        writer.writerow(
            [
                _neutralize_csv_cell(scene.scene_index),
                _neutralize_csv_cell(tc_start),
                _neutralize_csv_cell(tc_end),
                _neutralize_csv_cell(rig),
                _neutralize_csv_cell(focal),
                _neutralize_csv_cell(comp),
                _neutralize_csv_cell(beats_str),
                _neutralize_csv_cell(audio_str),
            ]
        )

    return buffer.getvalue()


def export_production_callsheet_md(bible: MasterProductionBible) -> str:
    """Export a clean Markdown production call sheet and director shoot brief."""
    env = bible.environment
    bgm = bible.master_bgm
    lines = [
        f"# Production Call Sheet: {bible.project_title}",
        "",
        f"- **Logline**: {bible.logline}",
        f"- **Domain Archetype**: `{bible.domain_archetype or 'cinematic_commercial'}`",
        f"- **Storytelling Mode**: `{bible.storytelling_mode.value}`",
        f"- **Creative Regime**: `{bible.creative_regime.value}`",
        f"- **Total Runtime**: `{bible.total_runtime_seconds}s` ({len(bible.scenes)} scenes)",
        f"- **Aspect Ratio**: `{bible.aspect_ratio.value}`",
        "",
        "## 1. Visual Continuity & Lighting Setup",
        f"- **Color Palette**: {', '.join(bible.color_palette)}",
        f"- **Master Location**: {env.location_name}",
        f"- **Spatial Architecture**: {env.spatial_architecture}",
        f"- **Lighting Setup**: {env.lighting_setup}",
        f"- **Atmospheric Particles**: {env.atmospheric_particles}",
        "",
        "## 2. Character & Subject Roster",
    ]
    for char in bible.characters:
        lines.append(
            f"- **{char.name}**: {char.silhouette} | "
            f"Wardrobe Polarity: {char.wardrobe_polarity} | "
            f"Movement: {char.movement_signature}"
        )

    lines.extend(
        [
            "",
            "## 3. Scene-by-Scene Shooting Schedule",
            "",
            "| Scene | Timestamp | Camera & Lens | Action Anchor | Key Foley / Audio |",
            "|---|---|---|---|---|",
        ]
    )
    for scene in bible.scenes:
        cam = scene.craft_camera
        focal = cam.focal_length_mm if cam else 35
        rig = cam.rig_type if cam else "Locked-off Tripod"
        anchor = cam.action_anchor if cam else scene.scene_title
        audio_summary = (
            ", ".join(scene.diegetic_sonic.foley_cues[:2])
            if (scene.diegetic_sonic and scene.diegetic_sonic.foley_cues)
            else "Tactile foley"
        )
        lines.append(
            f"| Scene {scene.scene_index:02d} ({scene.scene_title}) | `{scene.timestamp_range}` | "
            f"{focal}mm `{rig}` | {anchor} | {audio_summary} |"
        )

    lines.extend(
        [
            "",
            "## 4. Musical Score & Acoustic Direction",
            f"- **Track Title**: {bgm.track_title} ({bgm.genre_style})",
            f"- **Tempo & Key**: {bgm.tempo_bpm} BPM in {bgm.key_signature}",
            f"- **Instrumentation**: {', '.join(bgm.instrumentation)}",
            f"- **Dynamic Arc**: {bgm.dynamic_arc}",
            "",
        ]
    )

    try:
        from omni_director.tools.safety_risk import synthesize_default_safety_risk_spec
        safety_spec = (
            getattr(bible, "master_safety_risk", None)
            or getattr(bible, "safety_risk", None)
            or synthesize_default_safety_risk_spec(bible)
        )
        em = safety_spec.standby_emergency
        overall_risk = (
            safety_spec.overall_risk_level.value
            if hasattr(safety_spec.overall_risk_level, "value")
            else str(safety_spec.overall_risk_level)
        ).upper()
        signoff_status = (
            safety_spec.signoff_status.value
            if hasattr(safety_spec.signoff_status, "value")
            else str(safety_spec.signoff_status)
        ).upper()
        max_excl_m = max(
            (
                float(getattr(ss, "max_exclusion_zone_m", 0.0) or 0.0)
                for ss in (safety_spec.scene_safety_specs or [])
            ),
            default=0.0,
        )
        medic_status = (
            f"YES ({em.medic_qualification})" if em.set_medic_on_standby else "NO"
        )
        fire_status = (
            "REQUIRED"
            if em.fire_safety_officer_required
            else "STANDARD / EXTINGUISHER STAGED"
        )
        lines.extend(
            [
                "## 5. On-Set Safety & Emergency Bulletin Summary",
                f"- **Overall Risk Level**: `{overall_risk}` (Signoff: `{signoff_status}`, Peak Score: `{safety_spec.highest_risk_rating}/25`)",
                f"- **Max Exclusion Zone**: `{max_excl_m:.1f}m`",
                f"- **Standby Medic**: `{medic_status}`",
                f"- **Fire Safety Officer**: `{fire_status}`",
                f"- **Emergency Radio Channel**: `{em.emergency_radio_channel}`",
                f"- **Nearest Trauma Center**: {em.nearest_trauma_center}",
                f"- **Emergency Muster Point**: `{em.emergency_muster_point}` (Tailgate: `{em.safety_briefing_time}`)",
                "",
            ]
        )
    except Exception as exc:
        logger.warning("On-set safety bulletin summary skipped in call sheet: %s", exc)

    return "\n".join(lines)


def export_all_nle_artifacts(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    fps: int = 24,
    include_archive_vault: bool = True,
    telemetry: Optional[Any] = None,
) -> Dict[str, str]:
    """Write timeline.edl, sequence.fcpxml, shot_list.csv, and call_sheet.md to output_dir."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    edl_path = out_path / "timeline.edl"
    fcpxml_path = out_path / "sequence.fcpxml"
    csv_path = out_path / "shot_list.csv"
    md_path = out_path / "call_sheet.md"

    edl_path.write_text(export_cmx3600_edl(bible, fps=fps), encoding="utf-8")
    fcpxml_path.write_text(export_fcpxml(bible, fps=fps), encoding="utf-8")
    csv_path.write_text(export_shot_list_csv(bible, fps=fps), encoding="utf-8")
    md_path.write_text(export_production_callsheet_md(bible), encoding="utf-8")

    res = {
        "edl": str(edl_path),
        "fcpxml": str(fcpxml_path),
        "csv": str(csv_path),
        "call_sheet": str(md_path),
    }

    skipped_subsystems: list[Dict[str, str]] = []

    def _record_skipped(subsystem: str, module: str, fn_name: str, exc: Exception) -> None:
        safe_error = _sanitize_error_message(exc)
        skipped_subsystems.append({
            "subsystem": subsystem,
            "module": module,
            "function": fn_name,
            "error_type": type(exc).__name__,
            "error": safe_error,
        })
        logger.warning(
            "Subsystem export skipped | subsystem=%s module=%s fn=%s error_type=%s error=%s",
            subsystem,
            module,
            fn_name,
            type(exc).__name__,
            safe_error,
        )

    try:
        from omni_director.tools.color_grade import export_asc_cdl_file
        cdl_path = export_asc_cdl_file(bible, out_path / "production_grade.cdl")
        res["cdl"] = str(cdl_path)
    except Exception as exc:
        _record_skipped(
            "ASC CDL bundle",
            "omni_director.tools.color_grade",
            "export_asc_cdl_file",
            exc,
        )

    try:
        from omni_director.tools.audio_mixer import export_audio_stems_file
        stems_path = export_audio_stems_file(bible, out_path / "audio_stems_manifest.json")
        res["audio_stems"] = str(stems_path)
    except Exception as exc:
        _record_skipped(
            "Audio stems bundle",
            "omni_director.tools.audio_mixer",
            "export_audio_stems_file",
            exc,
        )

    try:
        from omni_director.tools.optical_lens import export_lens_metadata_file
        lens_path = out_path / "lens_package.csv"
        export_lens_metadata_file(bible, lens_path)
        res["lens"] = str(lens_path)
    except Exception as exc:
        _record_skipped(
            "Optical lens bundle",
            "omni_director.tools.optical_lens",
            "export_lens_metadata_file",
            exc,
        )

    try:
        from omni_director.tools.virtual_production import export_virtual_production_bundle
        res.update({k: str(v) for k, v in export_virtual_production_bundle(bible, out_path).items()})
    except Exception as exc:
        _record_skipped(
            "Virtual production bundle",
            "omni_director.tools.virtual_production",
            "export_virtual_production_bundle",
            exc,
        )

    try:
        from omni_director.tools.film_emulation import export_film_emulation_bundle, synthesize_default_film_stock
        film_spec = getattr(bible, "master_film_emulation", None) or getattr(bible, "film_emulation", None)
        if film_spec is None:
            domain = getattr(bible, "domain_archetype", None)
            if domain:
                try:
                    from omni_director.presets import get_domain_film_emulation_spec
                    film_spec = get_domain_film_emulation_spec(domain)
                except Exception:
                    film_spec = synthesize_default_film_stock()
            else:
                film_spec = synthesize_default_film_stock()
        res.update({k: str(v) for k, v in export_film_emulation_bundle(film_spec, out_path, bible=bible).items()})
    except Exception as exc:
        _record_skipped(
            "Film emulation bundle",
            "omni_director.tools.film_emulation",
            "export_film_emulation_bundle",
            exc,
        )

    try:
        from omni_director.tools.clapper_slate import export_slate_bundle, synthesize_default_slate_spec
        slate_spec = getattr(bible, "master_slate_spec", None) or getattr(bible, "slate_spec", None)
        if slate_spec is None:
            domain = getattr(bible, "domain_archetype", None)
            if domain:
                try:
                    from omni_director.presets import get_domain_clapper_slate_spec
                    slate_spec = get_domain_clapper_slate_spec(domain, bible.scenes, project_title=bible.project_title)
                except Exception:
                    slate_spec = synthesize_default_slate_spec(bible)
            else:
                slate_spec = synthesize_default_slate_spec(bible)
        res.update({k: str(v) for k, v in export_slate_bundle(slate_spec, out_path, bible=bible).items()})
    except Exception as exc:
        _record_skipped(
            "Clapper slate bundle",
            "omni_director.tools.clapper_slate",
            "export_slate_bundle",
            exc,
        )

    def _record_tel_metric(key: str, value: Any) -> None:
        if telemetry is None:
            return
        record_fn = getattr(telemetry, "record_metric", None)
        if callable(record_fn):
            record_fn(key, value)
        elif isinstance(getattr(telemetry, "metadata", None), dict):
            telemetry.metadata[key] = value

    def _first_attr(obj: Any, names: Tuple[str, ...], default: Any) -> Any:
        for attr_name in names:
            val = getattr(obj, attr_name, None)
            if val is not None:
                return val
        return default

    def _extract_picture_car_metrics(manifest: Any) -> Dict[str, Any]:
        return {
            "picture_car_token": str(_first_attr(manifest, ("picture_car_token",), "") or ""),
            "convoy_max_speed_mps": float(_first_attr(manifest, ("convoy_max_speed_mps",), 0.0)),
            "trailer_payload_kg": float(_first_attr(manifest, ("trailer_payload_kg",), 0.0)),
            "picture_car_braking_dist_m": float(_first_attr(manifest, ("max_braking_distance_m", "picture_car_braking_dist_m"), 0.0)),
            "itc_clearance_passed": bool(_first_attr(manifest, ("itc_clearance_passed",), False)),
            "picture_car_cleared": bool(_first_attr(manifest, ("picture_car_cleared", "cleared"), False)),
        }

    def _extract_volumetric_scan_metrics(manifest: Any) -> Dict[str, Any]:
        return {
            "volumetric_scan_token": str(_first_attr(manifest, ("volumetric_scan_token",), "") or ""),
            "lidar_mean_density_m2": float(_first_attr(manifest, ("lidar_mean_density_m2",), 0.0)),
            "photogrammetry_overlap_pct": float(_first_attr(manifest, ("photogrammetry_overlap_pct",), 0.0)),
            "lidar_max_rmse_mm": float(_first_attr(manifest, ("lidar_max_rmse_mm",), 0.0)),
            "digital_doubles_count": int(_first_attr(manifest, ("digital_doubles_count",), 0)),
            "volumetric_scan_cleared": bool(_first_attr(manifest, ("volumetric_scan_cleared", "cleared"), False)),
        }

    def _extract_underwater_marine_metrics(manifest: Any) -> Dict[str, Any]:
        return {
            "underwater_marine_token": str(_first_attr(manifest, ("underwater_marine_token",), "") or ""),
            "underwater_max_depth_m": float(_first_attr(manifest, ("max_depth_m", "underwater_max_depth_m"), 0.0)),
            "underwater_attenuation_alpha": float(_first_attr(manifest, ("water_attenuation_alpha", "underwater_attenuation_alpha"), 0.0)),
            "underwater_dive_team_count": int(_first_attr(manifest, ("dive_team_count", "underwater_dive_team_count"), 0)),
            "underwater_red_comp_stops": float(_first_attr(manifest, ("red_compensation_stops", "underwater_red_comp_stops"), 0.0)),
            "underwater_marine_cleared": bool(_first_attr(manifest, ("underwater_marine_cleared", "cleared"), False)),
        }

    def _extract_meteorological_metrics(manifest: Any) -> Dict[str, Any]:
        return {
            "meteorological_token": str(_first_attr(manifest, ("meteorological_token",), "") or ""),
            "meteo_solar_elevation_deg": float(_first_attr(manifest, ("solar_elevation_deg", "meteo_solar_elevation_deg"), 0.0)),
            "meteo_cloud_cover_pct": float(_first_attr(manifest, ("cloud_cover_pct", "meteo_cloud_cover_pct"), 0.0)),
            "meteo_magic_hour_min": float(_first_attr(manifest, ("magic_hour_duration_min", "meteo_magic_hour_min"), 0.0)),
            "meteo_max_wind_gust_mps": float(_first_attr(manifest, ("max_wind_gust_mps", "meteo_max_wind_gust_mps"), 0.0)),
            "meteorological_cleared": bool(_first_attr(manifest, ("meteorological_cleared", "cleared"), False)),
        }

    def _extract_rf_spectrum_metrics(manifest: Any) -> Dict[str, Any]:
        channels_fallback = getattr(manifest, "channels", None) or getattr(manifest, "rf_channels", None) or getattr(manifest, "frequency_channels", None) or []
        return {
            "rf_spectrum_token": str(_first_attr(manifest, ("rf_spectrum_token", "spectrum_token"), "") or ""),
            "rf_channels_count": int(_first_attr(manifest, ("rf_channels_count", "total_channels_count", "total_rf_channels", "channels_count"), len(channels_fallback))),
            "rf_imd3_collisions": int(_first_attr(manifest, ("rf_imd3_collisions", "imd3_collisions_count", "imd3_collision_count", "total_imd3_collisions", "imd3_collisions"), 0)),
            "rf_min_fade_margin_db": float(_first_attr(manifest, ("rf_min_fade_margin_db", "min_fade_margin_db", "minimum_fade_margin_db"), 0.0)),
            "rf_genlock_drift_frames": float(_first_attr(manifest, ("rf_genlock_drift_frames", "max_projected_drift_frames", "genlock_drift_frames", "max_genlock_drift_frames"), 0.0)),
            "rf_spectrum_cleared": bool(_first_attr(manifest, ("rf_spectrum_cleared", "spectrum_cleared", "cleared"), False)),
        }

    def _extract_mocap_capture_metrics(manifest: Any) -> Dict[str, Any]:
        return {
            "mocap_volume_token": str(_first_attr(manifest, ("mocap_volume_token", "mocap_token"), "") or ""),
            "mocap_camera_count": int(_first_attr(manifest, ("mocap_camera_count", "total_cameras", "total_mocap_cameras", "camera_count", "optical_camera_count"), 0)),
            "mocap_capture_fps": int(_first_attr(manifest, ("mocap_capture_fps", "capture_fps", "tracking_fps"), 0)),
            "mocap_max_rmse_mm": float(_first_attr(manifest, ("mocap_max_rmse_mm", "max_triangulation_rmse_mm", "max_rmse_mm", "max_residual_rmse_mm", "calibration_rmse_mm"), 0.0)),
            "mocap_max_foot_skate_mm": float(_first_attr(manifest, ("mocap_max_foot_skate_mm", "max_foot_skate_mm_per_frame", "max_foot_skate_mm", "foot_skate_mm"), 0.0)),
            "mocap_volume_cleared": bool(_first_attr(manifest, ("mocap_volume_cleared", "mocap_capture_cleared", "volume_cleared", "cleared"), False)),
        }

    def _extract_high_speed_tabletop_metrics(manifest: Any) -> Dict[str, Any]:
        return {
            "high_speed_token": str(_first_attr(manifest, ("high_speed_token",), "") or ""),
            "high_speed_peak_fps": float(_first_attr(manifest, ("peak_capture_fps", "high_speed_peak_fps"), 0.0)),
            "high_speed_max_light_loss_stops": float(_first_attr(manifest, ("max_light_loss_stops", "high_speed_max_light_loss_stops"), 0.0)),
            "high_speed_max_flicker_pct": float(_first_attr(manifest, ("max_flicker_modulation_pct", "high_speed_max_flicker_pct"), 0.0)),
            "high_speed_max_temp_rise_c": float(_first_attr(manifest, ("max_subject_temp_rise_c", "high_speed_max_temp_rise_c"), 0.0)),
            "high_speed_total_offload_gb": float(_first_attr(manifest, ("total_burst_offload_gb", "high_speed_total_offload_gb"), 0.0)),
            "high_speed_cleared": bool(_first_attr(manifest, ("high_speed_cleared", "cleared"), False)),
        }

    def _extract_video_village_metrics(manifest: Any) -> Dict[str, Any]:
        return {
            "video_village_token": str(_first_attr(manifest, ("video_village_token",), "") or ""),
            "video_village_links_count": int(_first_attr(manifest, ("total_signal_links", "video_village_links_count"), 0)),
            "video_village_monitors_count": int(_first_attr(manifest, ("total_reference_monitors", "video_village_monitors_count"), 0)),
            "video_village_max_sdi_loss_db": float(_first_attr(manifest, ("max_sdi_loss_db", "video_village_max_sdi_loss_db"), 0.0)),
            "video_village_st2110_util_pct": float(_first_attr(manifest, ("peak_st2110_utilization_pct", "video_village_st2110_util_pct"), 0.0)),
            "video_village_max_latency_ms": float(_first_attr(manifest, ("max_latency_ms", "video_village_max_latency_ms"), 0.0)),
            "video_village_max_delta_e": float(_first_attr(manifest, ("max_monitor_delta_e", "video_village_max_delta_e"), 0.0)),
            "video_village_cleared": bool(_first_attr(manifest, ("video_village_cleared", "cleared"), False)),
        }

    def _extract_grip_crane_metrics(manifest: Any) -> Dict[str, Any]:
        try:
            from omni_director.tools.grip_crane_rigging import get_grip_crane_telemetry_metrics
            raw_metrics = get_grip_crane_telemetry_metrics(manifest)
            if isinstance(raw_metrics, dict) and "grip_crane_token" in raw_metrics:
                return raw_metrics
        except Exception:
            pass
        return {
            "grip_crane_token": str(_first_attr(manifest, ("grip_crane_token",), "") or ""),
            "grip_crane_min_tip_sf": float(_first_attr(manifest, ("min_tip_over_safety_factor", "min_tip_over_sf", "min_tip_sf", "grip_crane_min_tip_sf"), 0.0)),
            "grip_crane_max_ground_kpa": float(_first_attr(manifest, ("max_ground_bearing_kpa", "max_ground_pressure_kpa", "max_ground_kpa", "grip_crane_max_ground_kpa"), 0.0)),
            "grip_crane_max_boom_sag_mm": float(_first_attr(manifest, ("max_boom_tip_sag_mm", "max_boom_sag_mm", "grip_crane_max_boom_sag_mm"), 0.0)),
            "grip_crane_max_head_util_pct": float(_first_attr(manifest, ("max_head_payload_util_pct", "max_head_utilization_pct", "max_head_util_pct", "grip_crane_max_head_util_pct"), 0.0)),
            "grip_crane_max_transmissibility": float(_first_attr(manifest, ("max_vibration_transmissibility", "max_transmissibility", "grip_crane_max_transmissibility"), 0.0)),
            "grip_crane_cleared": bool(_first_attr(manifest, ("grip_crane_cleared", "cleared"), False)),
        }

    def _extract_set_construction_metrics(manifest: Any) -> Dict[str, Any]:
        try:
            from omni_director.tools.set_construction_scenic import get_set_construction_telemetry_metrics
            raw_metrics = get_set_construction_telemetry_metrics(manifest)
            if isinstance(raw_metrics, dict) and "set_construction_token" in raw_metrics:
                return raw_metrics
        except Exception:
            pass
        return {
            "set_construction_token": str(_first_attr(manifest, ("set_construction_token",), "") or ""),
            "scenic_min_struct_sf": float(_first_attr(manifest, ("min_structural_sf", "min_struct_sf", "scenic_min_struct_sf"), 0.0)),
            "scenic_max_deflection_ratio": float(_first_attr(manifest, ("min_deflection_l_over", "max_deflection_ratio", "worst_deflection_ratio", "scenic_max_deflection_ratio"), 0.0)),
            "scenic_total_ballast_kg": float(_first_attr(manifest, ("total_ballast_kg", "total_required_ballast_kg", "scenic_total_ballast_kg"), 0.0)),
            "scenic_hvac_cooling_tons": float(_first_attr(manifest, ("peak_hvac_cooling_tons", "hvac_cooling_tons", "total_hvac_cooling_tons", "required_hvac_cooling_tons", "scenic_hvac_cooling_tons"), 0.0)),
            "scenic_stage_noise_dba": float(_first_attr(manifest, ("max_stage_noise_dba", "stage_noise_dba", "scenic_stage_noise_dba"), 0.0)),
            "scenic_nfpa701_cleared": bool(_first_attr(manifest, ("all_nfpa701_cleared", "nfpa701_cleared", "all_nfpa701_compliant", "scenic_nfpa701_cleared"), False)),
            "set_construction_cleared": bool(_first_attr(manifest, ("set_construction_cleared", "cleared"), False)),
        }

    def _extract_production_sound_metrics(manifest: Any) -> Dict[str, Any]:
        try:
            from omni_director.tools.production_sound_acoustics import get_production_sound_telemetry_metrics
            raw_metrics = get_production_sound_telemetry_metrics(manifest)
            if isinstance(raw_metrics, dict) and "production_sound_token" in raw_metrics:
                return raw_metrics
        except Exception:
            pass
        return {
            "production_sound_token": str(_first_attr(manifest, ("production_sound_token",), "") or ""),
            "sound_max_rt60_sec": float(_first_attr(manifest, ("max_rt60_sec", "sound_max_rt60_sec"), 0.0)),
            "sound_min_dr_ratio_db": float(_first_attr(manifest, ("min_dr_ratio_db", "sound_min_dr_ratio_db"), 0.0)),
            "sound_max_noise_floor_dba": float(_first_attr(manifest, ("max_noise_floor_dba", "sound_max_noise_floor_dba"), 0.0)),
            "sound_min_dialogue_snr_db": float(_first_attr(manifest, ("min_dialogue_snr_db", "sound_min_dialogue_snr_db"), 0.0)),
            "sound_max_phase_delay_ms": float(_first_attr(manifest, ("max_phase_delay_ms", "sound_max_phase_delay_ms"), 0.0)),
            "sound_total_storage_gb": float(_first_attr(manifest, ("total_storage_gb", "sound_total_storage_gb"), 0.0)),
            "production_sound_cleared": bool(_first_attr(manifest, ("production_sound_cleared", "cleared"), False)),
        }

    def _extract_content_security_metrics(manifest: Any) -> Dict[str, Any]:
        try:
            from omni_director.tools.content_security_tpn import get_content_security_telemetry_metrics
            raw_metrics = get_content_security_telemetry_metrics(manifest)
            if isinstance(raw_metrics, dict) and "content_security_token" in raw_metrics:
                return raw_metrics
        except Exception:
            pass
        tier_val = _first_attr(manifest, ("embargo_tier", "tpn_embargo_tier"), "TIER_1_STANDARD")
        if hasattr(tier_val, "value"):
            tier_val = tier_val.value
        return {
            "content_security_token": str(_first_attr(manifest, ("content_security_token",), "") or ""),
            "tpn_compliance_score": float(_first_attr(manifest, ("min_tpn_compliance_score", "tpn_compliance_score"), 0.0)),
            "tpn_embargo_tier": str(tier_val),
            "tpn_min_sightline_gsd_mm": float(_first_attr(manifest, ("min_sightline_gsd_mm", "tpn_min_sightline_gsd_mm"), 0.0)),
            "tpn_max_wm_extract_sec": float(_first_attr(manifest, ("max_wm_extract_sec", "tpn_max_wm_extract_sec"), 0.0)),
            "tpn_max_vmaf_delta": float(_first_attr(manifest, ("max_vmaf_delta", "tpn_max_vmaf_delta"), 0.0)),
            "tpn_nda_seal_coverage_pct": float(_first_attr(manifest, ("min_nda_seal_coverage_pct", "tpn_nda_seal_coverage_pct"), 0.0)),
            "content_security_cleared": bool(_first_attr(manifest, ("content_security_cleared", "cleared"), False)),
        }

    def _extract_set_medic_metrics(manifest: Any) -> Dict[str, Any]:
        try:
            from omni_director.tools.set_medic_health import get_set_medic_telemetry_metrics
            raw_metrics = get_set_medic_telemetry_metrics(manifest)
            if isinstance(raw_metrics, dict) and "set_medic_token" in raw_metrics:
                return raw_metrics
        except Exception:
            pass
        return {
            "set_medic_token": str(_first_attr(manifest, ("set_medic_token",), "") or ""),
            "medic_max_wbgt_eff_c": float(_first_attr(manifest, ("max_wbgt_effective_c", "medic_max_wbgt_eff_c"), 0.0)),
            "medic_min_wind_chill_c": float(_first_attr(manifest, ("min_wind_chill_c", "medic_min_wind_chill_c"), 20.0)),
            "medic_max_noise_dose_pct": float(_first_attr(manifest, ("max_niosh_noise_dose_pct", "medic_max_noise_dose_pct"), 0.0)),
            "medic_max_peak_dbc": float(_first_attr(manifest, ("max_peak_impulse_dbc", "medic_max_peak_dbc"), 0.0)),
            "medic_max_ems_eta_min": float(_first_attr(manifest, ("max_trauma_eta_min", "medic_max_ems_eta_min"), 0.0)),
            "medic_hydration_liters_hr": float(_first_attr(manifest, ("total_hydration_liters_hr", "medic_hydration_liters_hr"), 0.0)),
            "set_medic_cleared": bool(_first_attr(manifest, ("cleared", "set_medic_cleared"), False)),
        }

    def _extract_ocio_aces_metrics(manifest: Any) -> Dict[str, Any]:
        try:
            from omni_director.tools.ocio_aces_pipeline import get_ocio_aces_telemetry_metrics
            raw_metrics = get_ocio_aces_telemetry_metrics(manifest)
            if isinstance(raw_metrics, dict) and "ocio_aces_token" in raw_metrics:
                return raw_metrics
        except Exception:
            pass
        ocio_ver = str(_first_attr(manifest, ("ocio_profile_version",), "2.4") or "2.4")
        aces_ver = str(_first_attr(manifest, ("aces_version",), "2.0") or "2.0")
        return {
            "ocio_aces_token": str(_first_attr(manifest, ("ocio_aces_token",), "") or ""),
            "ocio_min_ssi_score": float(_first_attr(manifest, ("min_ssi_effective", "ocio_min_ssi_score"), 0.0)),
            "ocio_min_tlci_score": float(_first_attr(manifest, ("min_tlci_effective", "ocio_min_tlci_score"), 0.0)),
            "ocio_max_matrix_cond": float(_first_attr(manifest, ("max_idt_condition_number", "ocio_max_matrix_cond"), 1.0)),
            "ocio_max_gamut_excursion": float(_first_attr(manifest, ("max_ap1_gamut_excursion", "ocio_max_gamut_excursion"), 0.0)),
            "ocio_min_cv_per_stop": float(_first_attr(manifest, ("min_cv_per_stop", "ocio_min_cv_per_stop"), 0.0)),
            "ocio_aces_version": f"OCIO-{ocio_ver}/ACES-{aces_ver}",
            "ocio_aces_cleared": bool(_first_attr(manifest, ("cleared", "ocio_aces_cleared"), False)),
        }

    def _extract_transportation_fleet_metrics(manifest: Any) -> Dict[str, Any]:
        raw_metrics: Dict[str, Any] = {}
        try:
            from omni_director.tools.transportation_fleet import get_transportation_fleet_telemetry_metrics
            cand = get_transportation_fleet_telemetry_metrics(manifest)
            if isinstance(cand, dict):
                raw_metrics = cand
        except Exception:
            raw_metrics = {}
        scenes_list = list(getattr(manifest, "scenes", None) or [])
        drive_hrs: list[float] = []
        for _sc in scenes_list:
            _dh = getattr(_sc, "driver_hos", None)
            _val = getattr(_dh, "driving_hours_today", None) if _dh is not None else None
            if _val is not None:
                try:
                    drive_hrs.append(float(_val))
                except (TypeError, ValueError):
                    pass
        max_hos_drive = (
            max(drive_hrs)
            if drive_hrs
            else float(
                raw_metrics.get(
                    "fleet_max_hos_drive_hr",
                    _first_attr(
                        manifest,
                        ("max_driver_driving_hours", "max_driver_on_duty_hours", "fleet_max_hos_drive_hr"),
                        raw_metrics.get("fleet_max_hos_duty_hrs", 0.0),
                    ),
                )
            )
        )
        horiz_clr = _first_attr(manifest, ("min_horizontal_clearance_m",), None)
        vert_clr = _first_attr(manifest, ("min_vertical_clearance_m",), None)
        clr_candidates = [float(c) for c in (horiz_clr, vert_clr) if c is not None]
        min_clearance_m = (
            min(clr_candidates)
            if clr_candidates
            else float(
                raw_metrics.get(
                    "fleet_min_clearance_m",
                    raw_metrics.get("fleet_min_swept_margin_m", 0.0),
                )
            )
        )
        return {
            "transportation_fleet_token": str(
                raw_metrics.get("transportation_fleet_token")
                or _first_attr(manifest, ("transportation_fleet_token",), "")
                or ""
            ),
            "fleet_vehicle_count": int(
                raw_metrics.get(
                    "fleet_vehicle_count",
                    _first_attr(
                        manifest,
                        ("total_vehicles", "fleet_vehicle_count"),
                        raw_metrics.get("fleet_total_vehicles", 0),
                    ),
                )
            ),
            "fleet_max_gvwr_util_pct": float(
                raw_metrics.get(
                    "fleet_max_gvwr_util_pct",
                    _first_attr(
                        manifest,
                        ("max_gvwr_utilization_pct", "fleet_max_gvwr_util_pct"),
                        raw_metrics.get("fleet_max_gvwr_pct", 0.0),
                    ),
                )
            ),
            "fleet_max_hos_drive_hr": round(float(max_hos_drive), 3),
            "fleet_min_clearance_m": round(float(min_clearance_m), 3),
            "fleet_max_unit_move_min": float(
                raw_metrics.get(
                    "fleet_max_unit_move_min",
                    _first_attr(manifest, ("max_unit_move_min", "fleet_max_unit_move_min"), 0.0),
                )
            ),
            "fleet_total_co2e_kg": float(
                raw_metrics.get(
                    "fleet_total_co2e_kg",
                    _first_attr(manifest, ("total_fleet_co2e_kg", "fleet_total_co2e_kg"), 0.0),
                )
            ),
            "transportation_fleet_cleared": bool(
                raw_metrics.get(
                    "transportation_fleet_cleared",
                    _first_attr(manifest, ("cleared", "transportation_fleet_cleared"), False),
                )
            ),
        }

    def _extract_camera_exposure_metrics(manifest: Any) -> Dict[str, Any]:
        raw_metrics: Dict[str, Any] = {}
        try:
            from omni_director.tools.camera_exposure_photometry import get_camera_exposure_telemetry_metrics
            cand = get_camera_exposure_telemetry_metrics(manifest)
            if isinstance(cand, dict):
                raw_metrics = cand
        except Exception:
            raw_metrics = {}
        return {
            "camera_exposure_token": str(
                raw_metrics.get("camera_exposure_token")
                or _first_attr(manifest, ("camera_exposure_token",), "")
                or ""
            ),
            "exposure_max_ev_error": float(
                raw_metrics.get(
                    "exposure_max_ev_error",
                    _first_attr(
                        manifest,
                        ("max_abs_delta_ev", "exposure_max_ev_error"),
                        raw_metrics.get("exposure_max_abs_delta_ev", 0.0),
                    ),
                )
            ),
            "exposure_min_snr_18_db": float(
                raw_metrics.get(
                    "exposure_min_snr_18_db",
                    _first_attr(
                        manifest,
                        ("min_snr_18_db", "exposure_min_snr_18_db"),
                        raw_metrics.get("exposure_min_snr_db", 0.0),
                    ),
                )
            ),
            "exposure_min_dr_stops": float(
                raw_metrics.get(
                    "exposure_min_dr_stops",
                    _first_attr(manifest, ("min_dynamic_range_stops", "exposure_min_dr_stops"), 0.0),
                )
            ),
            "exposure_max_nd_od": float(
                raw_metrics.get(
                    "exposure_max_nd_od",
                    _first_attr(manifest, ("max_nd_optical_density", "exposure_max_nd_od"), 0.0),
                )
            ),
            "exposure_max_airy_ratio": float(
                raw_metrics.get(
                    "exposure_max_airy_ratio",
                    _first_attr(manifest, ("max_airy_to_pitch_ratio", "exposure_max_airy_ratio"), 0.0),
                )
            ),
            "exposure_max_pan_judder": float(
                raw_metrics.get(
                    "exposure_max_pan_judder",
                    _first_attr(manifest, ("max_pan_judder_ratio", "exposure_max_pan_judder"), 0.0),
                )
            ),
            "camera_exposure_cleared": bool(
                raw_metrics.get(
                    "camera_exposure_cleared",
                    _first_attr(manifest, ("cleared", "camera_exposure_cleared"), False),
                )
            ),
        }

    _subsystem_telemetry_hooks: Dict[str, Dict[str, Any]] = {
        "omni_director.tools.picture_car_logistics": {
            "compiler": "compile_picture_car_manifest",
            "profile_getter": "get_domain_picture_car_profile",
            "manifest_attrs": ("master_picture_car", "picture_car_manifest"),
            "extractor": _extract_picture_car_metrics,
        },
        "omni_director.tools.lidar_photogrammetry": {
            "compiler": "compile_volumetric_scan_manifest",
            "profile_getter": "get_domain_volumetric_scan_profile",
            "manifest_attrs": ("master_volumetric_scan", "volumetric_scan_manifest"),
            "extractor": _extract_volumetric_scan_metrics,
        },
        "omni_director.tools.underwater_marine": {
            "compiler": "compile_underwater_marine_manifest",
            "profile_getter": "get_domain_underwater_marine_profile",
            "manifest_attrs": ("master_underwater_marine", "underwater_marine_manifest"),
            "extractor": _extract_underwater_marine_metrics,
        },
        "omni_director.tools.meteorological_forecast": {
            "compiler": "compile_meteorological_manifest",
            "profile_getter": "get_domain_meteorological_profile",
            "manifest_attrs": ("master_meteorological_forecast", "meteorological_forecast_manifest"),
            "extractor": _extract_meteorological_metrics,
        },
        "omni_director.tools.rf_spectrum_sync": {
            "compiler": "compile_rf_spectrum_manifest",
            "profile_getter": "get_domain_rf_spectrum_profile",
            "manifest_attrs": ("master_rf_spectrum", "master_rf_spectrum_sync", "rf_spectrum_manifest"),
            "extractor": _extract_rf_spectrum_metrics,
        },
        "omni_director.tools.mocap_performance_capture": {
            "compiler": "compile_mocap_capture_manifest",
            "profile_getter": "get_domain_mocap_volume_profile",
            "manifest_attrs": ("master_mocap_capture", "master_mocap_volume", "mocap_capture_manifest", "mocap_volume_manifest"),
            "extractor": _extract_mocap_capture_metrics,
        },
        "omni_director.tools.high_speed_tabletop": {
            "compiler": "compile_high_speed_tabletop_manifest",
            "profile_getter": "get_domain_high_speed_tabletop_profile",
            "manifest_attrs": ("master_high_speed_tabletop", "high_speed_tabletop_manifest"),
            "extractor": _extract_high_speed_tabletop_metrics,
        },
        "omni_director.tools.video_village_signal": {
            "compiler": "compile_video_village_manifest",
            "profile_getter": "get_domain_video_village_profile",
            "manifest_attrs": ("master_video_village", "video_village_manifest"),
            "extractor": _extract_video_village_metrics,
        },
        "omni_director.tools.grip_crane_rigging": {
            "compiler": "compile_grip_crane_manifest",
            "profile_getter": "get_domain_grip_crane_profile",
            "manifest_attrs": ("master_grip_crane", "grip_crane_manifest"),
            "extractor": _extract_grip_crane_metrics,
        },
        "omni_director.tools.set_construction_scenic": {
            "compiler": "compile_set_construction_manifest",
            "profile_getter": "get_domain_set_construction_profile",
            "manifest_attrs": ("master_set_construction", "set_construction_manifest"),
            "extractor": _extract_set_construction_metrics,
        },
        "omni_director.tools.production_sound_acoustics": {
            "compiler": "compile_production_sound_manifest",
            "profile_getter": "get_domain_production_sound_profile",
            "manifest_attrs": ("master_production_sound", "production_sound_manifest", "production_sound"),
            "extractor": _extract_production_sound_metrics,
        },
        "omni_director.tools.content_security_tpn": {
            "compiler": "compile_content_security_manifest",
            "profile_getter": "get_domain_content_security_profile",
            "manifest_attrs": ("master_content_security", "content_security_manifest", "content_security", "mpa_tpn_manifest"),
            "extractor": _extract_content_security_metrics,
        },
        "omni_director.tools.set_medic_health": {
            "compiler": "compile_set_medic_manifest",
            "profile_getter": "get_domain_set_medic_profile",
            "manifest_attrs": ("master_set_medic", "set_medic_manifest", "set_medic"),
            "extractor": _extract_set_medic_metrics,
        },
        "omni_director.tools.ocio_aces_pipeline": {
            "compiler": "compile_ocio_aces_manifest",
            "profile_getter": "get_domain_ocio_aces_profile",
            "manifest_attrs": ("master_ocio_aces", "ocio_aces_manifest", "ocio_pipeline", "ocio_aces"),
            "extractor": _extract_ocio_aces_metrics,
        },
        "omni_director.tools.transportation_fleet": {
            "compiler": "compile_transportation_fleet_manifest",
            "profile_getter": "get_domain_transportation_fleet_profile",
            "manifest_attrs": ("master_transportation_fleet", "transportation_fleet_manifest", "transportation_fleet"),
            "extractor": _extract_transportation_fleet_metrics,
        },
        "omni_director.tools.camera_exposure_photometry": {
            "compiler": "compile_camera_exposure_manifest",
            "profile_getter": "get_domain_camera_exposure_profile",
            "manifest_attrs": ("master_camera_exposure", "camera_exposure_manifest", "camera_exposure"),
            "extractor": _extract_camera_exposure_metrics,
        },
    }

    for _mod_path, _fn_name, _label in (
        ("omni_director.tools.moco_kinematics", "export_moco_bundle", "MoCo bundle"),
        ("omni_director.tools.lighting_rig", "export_lighting_bundle", "Lighting bundle"),
        ("omni_director.tools.dof_simulator", "export_dof_bundle", "DoF bundle"),
        ("omni_director.tools.dit_lut", "export_dit_bundle", "DIT LUT bundle"),
        ("omni_director.tools.spatial_audio", "export_spatial_audio_bundle", "Spatial audio bundle"),
        ("omni_director.tools.vfx_compositor", "export_vfx_compositing_bundle", "VFX compositing bundle"),
        ("omni_director.tools.hdr_signal", "export_hdr_bundle", "HDR bundle"),
        ("omni_director.tools.stripboard_scheduler", "export_stripboard_bundle", "Stripboard bundle"),
        ("omni_director.tools.drone_flight", "export_drone_flight_bundle", "Drone flight bundle"),
        ("omni_director.tools.aicp_budget", "export_aicp_budget_bundle", "AICP budget bundle"),
        ("omni_director.tools.delivery_reframe", "export_reframe_bundle", "Delivery reframe bundle"),
        ("omni_director.tools.broadcast_qc", "export_broadcast_qc_bundle", "Broadcast QC bundle"),
        ("omni_director.tools.continuity_blocking", "export_continuity_bundle", "Continuity blocking bundle"),
        ("omni_director.tools.review_notes", "export_review_bundle", "Client review bundle"),
        ("omni_director.tools.c2pa_provenance", "export_c2pa_bundle", "C2PA provenance bundle"),
        ("omni_director.tools.safety_risk", "export_safety_bundle", "On-set safety risk bundle"),
        ("omni_director.tools.localization_adr", "export_localization_bundle", "Localization ADR bundle"),
        ("omni_director.tools.editorial_spotting", "export_spotting_bundle", "Editorial spotting bundle"),
        ("omni_director.tools.stereoscopic_3d", "export_s3d_bundle", "S3D bundle"),
        ("omni_director.tools.accessibility_ad", "export_accessibility_bundle", "Accessibility bundle"),
        ("omni_director.tools.wardrobe_props", "export_wardrobe_prop_bundle", "Wardrobe & prop continuity bundle"),
        ("omni_director.tools.render_economics", "export_render_economics_bundle", "Render economics bundle"),
        ("omni_director.tools.motion_graphics", "export_motion_graphics_bundle", "Motion graphics bundle"),
        ("omni_director.tools.otio_coherence", "export_otio_coherence_bundle", "OTIO coherence bundle"),
        ("omni_director.tools.render_orchestrator", "export_render_jobs_bundle", "Render orchestrator bundle"),
        ("omni_director.tools.pitch_treatment", "export_pitch_treatment_bundle", "Pitch treatment bundle"),
        ("omni_director.tools.imf_dcp_packager", "export_imf_dcp_bundle", "IMF/DCP bundle"),
        ("omni_director.tools.voice_ducking", "export_voice_ducking_bundle", "Voice ducking bundle"),
        ("omni_director.tools.color_scopes", "export_color_scopes_bundle", "Color scopes bundle"),
        ("omni_director.tools.location_scout", "export_location_scout_bundle", "Location scout bundle"),
        ("omni_director.tools.usd_stage_export", "export_usd_stage_bundle", "OpenUSD stage bundle"),
        ("omni_director.tools.vfx_matchmove", "export_vfx_matchmove_bundle", "VFX matchmove bundle"),
        ("omni_director.tools.prompt_ab_harness", "export_prompt_ab_bundle", "Prompt A/B benchmark bundle"),
        ("omni_director.tools.script_supervisor", "export_script_supervisor_bundle", "Script supervisor bundle"),
        ("omni_director.tools.foley_me_delivery", "export_foley_me_bundle", "Foley & M&E bundle"),
        ("omni_director.tools.rights_claims_clearance", "export_rights_claims_bundle", "Rights & claims clearance bundle"),
        ("omni_director.tools.power_dmx_sustainability", "export_power_dmx_bundle", "Power/DMX sustainability bundle"),
        ("omni_director.tools.vfx_turnover", "export_vfx_turnover_bundle", "VFX turnover bundle"),
        ("omni_director.tools.insurance_wrap_actuals", "export_insurance_wrap_bundle", "Insurance & wrap variance bundle"),
        ("omni_director.tools.editorial_conform", "export_editorial_conform_bundle", "Editorial conform bundle"),
        ("omni_director.tools.brand_revision_engine", "export_brand_revision_bundle", "Brand revision bundle"),
        ("omni_director.tools.dco_campaign_matrix", "export_dco_campaign_bundle", "DCO campaign matrix bundle"),
        ("omni_director.tools.audio_aaf_turnover", "export_audio_turnover_bundle", "Audio AAF turnover bundle"),
        ("omni_director.tools.equipment_rental", "export_equipment_rental_bundle", "Equipment rental bundle"),
        ("omni_director.tools.casting_hmu_residuals", "export_casting_hmu_bundle", "Casting & HMU residuals bundle"),
        ("omni_director.tools.temporal_identity_qa", "export_temporal_identity_bundle", "Temporal identity QA bundle"),
        ("omni_director.tools.crew_payroll_comms", "export_crew_payroll_comms_bundle", "Crew payroll & comms bundle"),
        ("omni_director.tools.product_packshot_lookdev", "export_product_packshot_bundle", "Product packshot look-dev bundle"),
        ("omni_director.tools.production_finance_rebates", "export_production_finance_bundle", "Production finance & rebates bundle"),
        ("omni_director.tools.stunt_sfx_choreography", "export_stunt_sfx_bundle", "Stunt & practical SFX bundle"),
        ("omni_director.tools.attention_saliency_qa", "export_attention_saliency_bundle", "Creative attention & saliency bundle"),
        ("omni_director.tools.storyboard_layer_split", "export_storyboard_layers_bundle", "Multi-layer storyboard decomposition bundle"),
        ("omni_director.tools.post_schedule_cpm", "export_post_schedule_bundle", "Post-production CPM schedule bundle"),
        ("omni_director.tools.picture_car_logistics", "export_picture_car_bundle", "Picture car & convoy logistics bundle"),
        ("omni_director.tools.lidar_photogrammetry", "export_volumetric_scan_bundle", "Volumetric scan & photogrammetry bundle"),
        ("omni_director.tools.underwater_marine", "export_underwater_marine_bundle", "Underwater cinematography & marine logistics bundle"),
        ("omni_director.tools.meteorological_forecast", "export_meteorological_forecast_bundle", "Meteorological tracking & magic-hour bundle"),
        ("omni_director.tools.rf_spectrum_sync", "export_rf_spectrum_bundle", "RF spectrum coordination & genlock sync bundle"),
        ("omni_director.tools.mocap_performance_capture", "export_mocap_capture_bundle", "Motion capture volume & skeleton retargeting bundle"),
        ("omni_director.tools.high_speed_tabletop", "export_high_speed_tabletop_bundle", "High-speed tabletop cinematography & macro optics bundle"),
        ("omni_director.tools.video_village_signal", "export_video_village_bundle", "Video village 12G-SDI / ST 2110 signal topology & monitor calibration bundle"),
        ("omni_director.tools.grip_crane_rigging", "export_grip_crane_bundle", "Grip, Technocrane boom stability & stabilized head rigging bundle"),
        ("omni_director.tools.set_construction_scenic", "export_set_construction_bundle", "Set construction structural loads, NFPA 701 & stage HVAC thermal bundle"),
        ("omni_director.tools.production_sound_acoustics", "export_production_sound_bundle", "Production sound, boom/lav directivity, room acoustics & BWF iXML bundle"),
        ("omni_director.tools.content_security_tpn", "export_content_security_bundle", "MPA TPN content security, forensic watermarking & sightline audit bundle"),
        ("omni_director.tools.set_medic_health", "export_all_set_medic_artifacts", "Set Medic & occupational physiology WBGT, wind chill, NIOSH noise & EMS trauma bundle"),
        ("omni_director.tools.ocio_aces_pipeline", "export_all_ocio_aces_artifacts", "OpenColorIO OCIO v2.4 ACES 2.0 pipeline, IDT matrix & AP1 gamut compression bundle"),
        ("omni_director.tools.transportation_fleet", "export_all_transportation_fleet_artifacts", "Transportation, Basecamp Fleet Logistics, DOT HOS & Axle-Load Routing bundle"),
        ("omni_director.tools.camera_exposure_photometry", "export_all_camera_exposure_artifacts", "Camera Exposure, Sensor Photometry, EMVA 1288 SNR, Mattebox ND & Shutter-Angle Judder bundle"),
    ):
        try:
            _mod = importlib.import_module(_mod_path)
            _fn = getattr(_mod, _fn_name)
            _fn_params = inspect.signature(_fn).parameters
            _kwargs: Dict[str, Any] = {"fps": fps} if "fps" in _fn_params else {}
            _hook = _subsystem_telemetry_hooks.get(_mod_path)
            _sub_manifest: Any = None
            if _hook is not None:
                _sub_profile = None
                try:
                    _presets_mod = importlib.import_module("omni_director.presets")
                    _getter = getattr(_presets_mod, _hook["profile_getter"], None) or getattr(_mod, _hook["profile_getter"], None)
                    if callable(_getter):
                        _sub_profile = _getter(bible)
                except Exception as _prof_exc:
                    logger.warning("%s domain profile lookup skipped: %s", _label, _prof_exc)
                for _m_attr in _hook["manifest_attrs"]:
                    _sub_manifest = getattr(bible, _m_attr, None)
                    if _sub_manifest is not None:
                        break
                if _sub_manifest is None:
                    _comp_fn = getattr(_mod, _hook["compiler"], None)
                    if callable(_comp_fn):
                        _comp_params = inspect.signature(_comp_fn).parameters
                        _comp_kwargs: Dict[str, Any] = {"fps": fps} if "fps" in _comp_params else {}
                        if "domain_profile" in _comp_params and _sub_profile is not None:
                            _comp_kwargs["domain_profile"] = _sub_profile
                        _sub_manifest = _comp_fn(bible, **_comp_kwargs)
                if "manifest" in _fn_params and _sub_manifest is not None:
                    _kwargs["manifest"] = _sub_manifest
                if "domain_profile" in _fn_params and _sub_profile is not None:
                    _kwargs["domain_profile"] = _sub_profile
            res.update({k: str(v) for k, v in _fn(bible, out_path, **_kwargs).items()})
            if _hook is not None and _sub_manifest is not None and telemetry is not None:
                for _mk, _mv in _hook["extractor"](_sub_manifest).items():
                    _record_tel_metric(_mk, _mv)
        except Exception as exc:
            _record_skipped(_label, _mod_path, _fn_name, exc)

    if include_archive_vault:
        try:
            from omni_director.tools.archive_vault import (
                compile_archive_vault_manifest,
                export_archive_vault_bundle,
            )
            av_profile = None
            try:
                from omni_director.presets import get_domain_archive_vault_profile
                av_profile = get_domain_archive_vault_profile(bible)
            except Exception as av_prof_exc:
                logger.warning("Archive vault domain profile lookup skipped: %s", av_prof_exc)
                av_profile = None
            disk_vault_manifest = compile_archive_vault_manifest(
                bible, output_dir=out_path, domain_profile=av_profile
            )
            res.update({
                k: str(v)
                for k, v in export_archive_vault_bundle(
                    bible, out_path, manifest=disk_vault_manifest
                ).items()
            })
        except Exception as exc:
            _record_skipped(
                "Archive vault bundle",
                "omni_director.tools.archive_vault",
                "export_archive_vault_bundle",
                exc,
            )

    if telemetry is not None:
        _record_tel_metric("nle_export_exported_count", len(res))
        _record_tel_metric("nle_export_skipped_count", len(skipped_subsystems))
        if skipped_subsystems:
            _record_tel_metric(
                "nle_export_skipped_subsystems",
                [s["subsystem"] for s in skipped_subsystems],
            )
            _record_tel_metric(
                "nle_export_skipped_details",
                [
                    {
                        "subsystem": s["subsystem"],
                        "module": s["module"],
                        "function": s["function"],
                        "error_type": s["error_type"],
                        "error": s["error"],
                    }
                    for s in skipped_subsystems
                ],
            )

    if skipped_subsystems:
        logger.warning(
            "export_all_nle_artifacts completed with %d skipped subsystem(s): %s",
            len(skipped_subsystems),
            ", ".join(f"{s['subsystem']} ({s['error_type']})" for s in skipped_subsystems),
        )

    return res
