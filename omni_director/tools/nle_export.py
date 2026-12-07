"""Industry NLE Timeline & Production Export Suite (CMX 3600 EDL, FCPXML 1.10, CSV, Call Sheet)."""

from __future__ import annotations

import csv
import importlib
import inspect
import io
import logging
import re
from pathlib import Path
from typing import Any, Dict, Tuple, Union
from xml.sax.saxutils import escape as xml_escape

from omni_director.schemas import MasterProductionBible, ScenePromptSpec

logger = logging.getLogger("omni_director.nle_export")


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
                scene.scene_index,
                tc_start,
                tc_end,
                rig,
                focal,
                comp,
                beats_str,
                audio_str,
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

    try:
        from omni_director.tools.color_grade import export_asc_cdl_file
        from omni_director.tools.audio_mixer import export_audio_stems_file
        cdl_path = export_asc_cdl_file(bible, out_path / "production_grade.cdl")
        stems_path = export_audio_stems_file(bible, out_path / "audio_stems_manifest.json")
        res["cdl"] = str(cdl_path)
        res["audio_stems"] = str(stems_path)
    except Exception as exc:
        logger.warning("CDL/audio stems export skipped: %s", exc)

    try:
        from omni_director.tools.optical_lens import export_lens_metadata_file
        from omni_director.tools.virtual_production import export_virtual_production_bundle
        lens_path = out_path / "lens_package.csv"
        export_lens_metadata_file(bible, lens_path)
        res["lens"] = str(lens_path)
        res.update({k: str(v) for k, v in export_virtual_production_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Optical lens/virtual production export skipped: %s", exc)

    try:
        from omni_director.tools.moco_kinematics import export_moco_bundle
        res.update({k: str(v) for k, v in export_moco_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("MoCo bundle export skipped: %s", exc)

    try:
        from omni_director.tools.lighting_rig import export_lighting_bundle
        res.update({k: str(v) for k, v in export_lighting_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Lighting bundle export skipped: %s", exc)

    try:
        from omni_director.tools.dof_simulator import export_dof_bundle
        res.update({k: str(v) for k, v in export_dof_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("DoF bundle export skipped: %s", exc)

    try:
        from omni_director.tools.dit_lut import export_dit_bundle
        res.update({k: str(v) for k, v in export_dit_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("DIT LUT bundle export skipped: %s", exc)

    try:
        from omni_director.tools.spatial_audio import export_spatial_audio_bundle
        res.update({k: str(v) for k, v in export_spatial_audio_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Spatial audio bundle export skipped: %s", exc)

    try:
        from omni_director.tools.vfx_compositor import export_vfx_compositing_bundle
        res.update({k: str(v) for k, v in export_vfx_compositing_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("VFX compositing bundle export skipped: %s", exc)

    try:
        from omni_director.tools.hdr_signal import export_hdr_bundle
        res.update({k: str(v) for k, v in export_hdr_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("HDR bundle export skipped: %s", exc)

    try:
        from omni_director.tools.stripboard_scheduler import export_stripboard_bundle
        res.update({k: str(v) for k, v in export_stripboard_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Stripboard bundle export skipped: %s", exc)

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
        logger.warning("Film emulation bundle export skipped: %s", exc)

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
        logger.warning("Clapper slate bundle export skipped: %s", exc)

    try:
        from omni_director.tools.drone_flight import export_drone_flight_bundle
        res.update({k: str(v) for k, v in export_drone_flight_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Drone flight bundle export skipped: %s", exc)

    try:
        from omni_director.tools.aicp_budget import export_aicp_budget_bundle
        res.update({k: str(v) for k, v in export_aicp_budget_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("AICP budget bundle export skipped: %s", exc)

    try:
        from omni_director.tools.delivery_reframe import export_reframe_bundle
        res.update({k: str(v) for k, v in export_reframe_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Delivery reframe bundle export skipped: %s", exc)

    try:
        from omni_director.tools.broadcast_qc import export_broadcast_qc_bundle
        res.update({k: str(v) for k, v in export_broadcast_qc_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Broadcast QC bundle export skipped: %s", exc)

    try:
        from omni_director.tools.continuity_blocking import export_continuity_bundle
        res.update({k: str(v) for k, v in export_continuity_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Continuity blocking bundle export skipped: %s", exc)

    try:
        from omni_director.tools.review_notes import export_review_bundle
        res.update({k: str(v) for k, v in export_review_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("Client review bundle export skipped: %s", exc)

    try:
        from omni_director.tools.c2pa_provenance import export_c2pa_bundle
        res.update({k: str(v) for k, v in export_c2pa_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("C2PA provenance bundle export skipped: %s", exc)

    try:
        from omni_director.tools.safety_risk import export_safety_bundle
        res.update({k: str(v) for k, v in export_safety_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("On-set safety risk bundle export skipped: %s", exc)

    try:
        from omni_director.tools.localization_adr import export_localization_bundle
        res.update({k: str(v) for k, v in export_localization_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Localization ADR bundle export skipped: %s", exc)

    try:
        from omni_director.tools.editorial_spotting import export_spotting_bundle
        res.update({k: str(v) for k, v in export_spotting_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("Editorial spotting bundle export skipped: %s", exc)

    try:
        from omni_director.tools.stereoscopic_3d import export_s3d_bundle
        res.update({k: str(v) for k, v in export_s3d_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("S3D bundle export skipped: %s", exc)

    try:
        from omni_director.tools.accessibility_ad import export_accessibility_bundle
        res.update({k: str(v) for k, v in export_accessibility_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Accessibility bundle export skipped: %s", exc)

    try:
        from omni_director.tools.wardrobe_props import export_wardrobe_prop_bundle
        res.update({k: str(v) for k, v in export_wardrobe_prop_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Wardrobe & prop continuity bundle export skipped: %s", exc)

    try:
        from omni_director.tools.render_economics import export_render_economics_bundle
        res.update({k: str(v) for k, v in export_render_economics_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Render economics bundle export skipped: %s", exc)

    try:
        from omni_director.tools.motion_graphics import export_motion_graphics_bundle
        res.update({k: str(v) for k, v in export_motion_graphics_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("Motion graphics bundle export skipped: %s", exc)

    try:
        from omni_director.tools.otio_coherence import export_otio_coherence_bundle
        res.update({k: str(v) for k, v in export_otio_coherence_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("OTIO coherence bundle export skipped: %s", exc)

    try:
        from omni_director.tools.render_orchestrator import export_render_jobs_bundle
        res.update({k: str(v) for k, v in export_render_jobs_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("Render orchestrator bundle export skipped: %s", exc)

    try:
        from omni_director.tools.pitch_treatment import export_pitch_treatment_bundle
        res.update({k: str(v) for k, v in export_pitch_treatment_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Pitch treatment bundle export skipped: %s", exc)

    try:
        from omni_director.tools.imf_dcp_packager import export_imf_dcp_bundle
        res.update({k: str(v) for k, v in export_imf_dcp_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("IMF/DCP bundle export skipped: %s", exc)

    try:
        from omni_director.tools.voice_ducking import export_voice_ducking_bundle
        res.update({k: str(v) for k, v in export_voice_ducking_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("Voice ducking bundle export skipped: %s", exc)

    try:
        from omni_director.tools.color_scopes import export_color_scopes_bundle
        res.update({k: str(v) for k, v in export_color_scopes_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Color scopes bundle export skipped: %s", exc)

    try:
        from omni_director.tools.location_scout import export_location_scout_bundle
        res.update({k: str(v) for k, v in export_location_scout_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Location scout bundle export skipped: %s", exc)

    try:
        from omni_director.tools.usd_stage_export import export_usd_stage_bundle
        res.update({k: str(v) for k, v in export_usd_stage_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("OpenUSD stage bundle export skipped: %s", exc)

    try:
        from omni_director.tools.vfx_matchmove import export_vfx_matchmove_bundle
        res.update({k: str(v) for k, v in export_vfx_matchmove_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("VFX matchmove bundle export skipped: %s", exc)

    try:
        from omni_director.tools.prompt_ab_harness import export_prompt_ab_bundle
        res.update({k: str(v) for k, v in export_prompt_ab_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Prompt A/B benchmark bundle export skipped: %s", exc)

    try:
        from omni_director.tools.script_supervisor import export_script_supervisor_bundle
        res.update({k: str(v) for k, v in export_script_supervisor_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Script supervisor bundle export skipped: %s", exc)

    try:
        from omni_director.tools.foley_me_delivery import export_foley_me_bundle
        res.update({k: str(v) for k, v in export_foley_me_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Foley & M&E bundle export skipped: %s", exc)

    try:
        from omni_director.tools.rights_claims_clearance import export_rights_claims_bundle
        res.update({k: str(v) for k, v in export_rights_claims_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Rights & claims clearance bundle export skipped: %s", exc)

    try:
        from omni_director.tools.power_dmx_sustainability import export_power_dmx_bundle
        res.update({k: str(v) for k, v in export_power_dmx_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Power/DMX sustainability bundle export skipped: %s", exc)

    try:
        from omni_director.tools.vfx_turnover import export_vfx_turnover_bundle
        res.update({k: str(v) for k, v in export_vfx_turnover_bundle(bible, out_path, fps=fps).items()})
    except Exception as exc:
        logger.warning("VFX turnover bundle export skipped: %s", exc)

    try:
        from omni_director.tools.insurance_wrap_actuals import export_insurance_wrap_bundle
        res.update({k: str(v) for k, v in export_insurance_wrap_bundle(bible, out_path).items()})
    except Exception as exc:
        logger.warning("Insurance & wrap variance bundle export skipped: %s", exc)

    try:
        from omni_director.tools.editorial_conform import export_editorial_conform_bundle
        ec_kwargs = {"fps": fps} if "fps" in inspect.signature(export_editorial_conform_bundle).parameters else {}
        res.update({k: str(v) for k, v in export_editorial_conform_bundle(bible, out_path, **ec_kwargs).items()})
    except Exception as exc:
        logger.warning("Editorial conform bundle export skipped: %s", exc)

    try:
        from omni_director.tools.brand_revision_engine import export_brand_revision_bundle
        br_kwargs = {"fps": fps} if "fps" in inspect.signature(export_brand_revision_bundle).parameters else {}
        res.update({k: str(v) for k, v in export_brand_revision_bundle(bible, out_path, **br_kwargs).items()})
    except Exception as exc:
        logger.warning("Brand revision bundle export skipped: %s", exc)

    try:
        from omni_director.tools.dco_campaign_matrix import export_dco_campaign_bundle
        dco_kwargs = {"fps": fps} if "fps" in inspect.signature(export_dco_campaign_bundle).parameters else {}
        res.update({k: str(v) for k, v in export_dco_campaign_bundle(bible, out_path, **dco_kwargs).items()})
    except Exception as exc:
        logger.warning("DCO campaign matrix bundle export skipped: %s", exc)

    try:
        from omni_director.tools.audio_aaf_turnover import export_audio_turnover_bundle
        aaf_kwargs = {"fps": fps} if "fps" in inspect.signature(export_audio_turnover_bundle).parameters else {}
        res.update({k: str(v) for k, v in export_audio_turnover_bundle(bible, out_path, **aaf_kwargs).items()})
    except Exception as exc:
        logger.warning("Audio AAF turnover bundle export skipped: %s", exc)

    skipped_subsystems: list[Dict[str, str]] = []
    for _mod_path, _fn_name, _label in (
        ("omni_director.tools.equipment_rental", "export_equipment_rental_bundle", "Equipment rental bundle"),
        ("omni_director.tools.casting_hmu_residuals", "export_casting_hmu_bundle", "Casting & HMU residuals bundle"),
        ("omni_director.tools.temporal_identity_qa", "export_temporal_identity_bundle", "Temporal identity QA bundle"),
        ("omni_director.tools.crew_payroll_comms", "export_crew_payroll_comms_bundle", "Crew payroll & comms bundle"),
    ):
        try:
            _mod = importlib.import_module(_mod_path)
            _fn = getattr(_mod, _fn_name)
            _kwargs = {"fps": fps} if "fps" in inspect.signature(_fn).parameters else {}
            res.update({k: str(v) for k, v in _fn(bible, out_path, **_kwargs).items()})
        except Exception as exc:
            skipped_subsystems.append({
                "subsystem": _label,
                "module": _mod_path,
                "function": _fn_name,
                "error_type": type(exc).__name__,
                "error": str(exc),
            })
            logger.warning(
                "Subsystem export skipped | subsystem=%s module=%s fn=%s error_type=%s error=%s",
                _label,
                _mod_path,
                _fn_name,
                type(exc).__name__,
                exc,
            )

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
            skipped_subsystems.append({
                "subsystem": "Archive vault bundle",
                "module": "omni_director.tools.archive_vault",
                "function": "export_archive_vault_bundle",
                "error_type": type(exc).__name__,
                "error": str(exc),
            })
            logger.warning(
                "Archive vault bundle export skipped | error_type=%s error=%s",
                type(exc).__name__,
                exc,
            )

    if telemetry is not None and isinstance(getattr(telemetry, "metadata", None), dict):
        telemetry.metadata["nle_export_exported_count"] = len(res)
        telemetry.metadata["nle_export_skipped_count"] = len(skipped_subsystems)
        if skipped_subsystems:
            telemetry.metadata["nle_export_skipped_subsystems"] = [
                s["subsystem"] for s in skipped_subsystems
            ]

    if skipped_subsystems:
        logger.warning(
            "export_all_nle_artifacts completed with %d skipped subsystem(s): %s",
            len(skipped_subsystems),
            ", ".join(f"{s['subsystem']} ({s['error_type']})" for s in skipped_subsystems),
        )

    return res
