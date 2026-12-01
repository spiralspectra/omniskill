"""Script Supervisor Continuity Log, Camera/Sound Report & Daily Progress Report (DPR) Engine (PM-FEAT-045).

Provides deterministic script-eighth calculation, camera magazine footprint and dual-RAID/LTO
offload timing math, SAG/IATSE meal-penalty window evaluation, circled-take selection,
machine-parseable [SCRIPT-SUPERVISOR: ...] telemetry tokens, and C2C/CSV/Markdown bundle exports.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    CameraTakeLogSpec,
    CoverageStatusEnum,
    DailyProgressReportSpec,
    MasterProductionBible,
    MasterScriptSupervisorManifest,
    MediaMagazineSpec,
    OffloadVerificationEnum,
    ScenePromptSpec,
    SceneScriptSupervisorSpec,
    __version__,
)

_FALLBACK_DOMAIN_SCRIPT_SUPERVISOR_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "camera_unit": "A-Cam",
        "codec_profile": "ARRIRAW 4.6K Open Gate",
        "bitrate_mbps": 1440.0,
        "mag_capacity_gb": 2048.0,
        "offload_speed_mbps": 2400.0,
        "optical_filter": "Clear Flat Optical",
        "default_t_stop": "T2.8",
        "default_iso": 800,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "06:30",
        "projected_wrap_hhmm": "18:00",
        "lunch_cadence_hours": 5.2,
        "overhead_pct": 6.0,
    },
    "culinary_asmr": {
        "camera_unit": "A-Cam",
        "codec_profile": "ProRes 4444 XQ",
        "bitrate_mbps": 680.0,
        "mag_capacity_gb": 1024.0,
        "offload_speed_mbps": 1600.0,
        "optical_filter": "1/8 Black Pro-Mist",
        "default_t_stop": "T2.0",
        "default_iso": 800,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "07:00",
        "projected_wrap_hhmm": "18:30",
        "lunch_cadence_hours": 5.0,
        "overhead_pct": 6.0,
    },
    "luxury_fashion": {
        "camera_unit": "A-Cam",
        "codec_profile": "ARRIRAW 4.6K Anamorphic",
        "bitrate_mbps": 1200.0,
        "mag_capacity_gb": 2048.0,
        "offload_speed_mbps": 2000.0,
        "optical_filter": "Hollywood Black Magic 1/8",
        "default_t_stop": "T2.0",
        "default_iso": 800,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "07:30",
        "projected_wrap_hhmm": "19:00",
        "lunch_cadence_hours": 5.3,
        "overhead_pct": 6.0,
    },
    "kinetic_action": {
        "camera_unit": "A-Cam",
        "codec_profile": "RED R3D 8K HQ",
        "bitrate_mbps": 1600.0,
        "mag_capacity_gb": 2048.0,
        "offload_speed_mbps": 2400.0,
        "optical_filter": "IRND 0.6 + Clear",
        "default_t_stop": "T2.8",
        "default_iso": 1600,
        "default_shutter_deg": 90.0,
        "default_setups_per_scene": 3,
        "takes_per_setup": 2,
        "call_time_hhmm": "06:00",
        "projected_wrap_hhmm": "18:00",
        "lunch_cadence_hours": 5.4,
        "overhead_pct": 6.5,
    },
    "tech_hardware": {
        "camera_unit": "A-Cam",
        "codec_profile": "ProRes 4444 XQ",
        "bitrate_mbps": 760.0,
        "mag_capacity_gb": 1024.0,
        "offload_speed_mbps": 1800.0,
        "optical_filter": "Linear Polarizer",
        "default_t_stop": "T4.0",
        "default_iso": 400,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "08:00",
        "projected_wrap_hhmm": "18:30",
        "lunch_cadence_hours": 4.8,
        "overhead_pct": 5.5,
    },
    "architectural_sanctuary": {
        "camera_unit": "A-Cam",
        "codec_profile": "ProRes 4444 XQ",
        "bitrate_mbps": 680.0,
        "mag_capacity_gb": 1024.0,
        "offload_speed_mbps": 1600.0,
        "optical_filter": "Clear Flat",
        "default_t_stop": "T5.6",
        "default_iso": 800,
        "default_shutter_deg": 180.0,
        "default_setups_per_scene": 2,
        "takes_per_setup": 2,
        "call_time_hhmm": "07:00",
        "projected_wrap_hhmm": "18:00",
        "lunch_cadence_hours": 5.0,
        "overhead_pct": 6.0,
    },
}


def _resolve_domain_script_supervisor_profile(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = str(getattr(bible, "domain_archetype", "") or "architectural_sanctuary").strip().lower()
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        raw_arch = str(bible.domain_archetype.value).strip().lower()

    base = dict(
        _FALLBACK_DOMAIN_SCRIPT_SUPERVISOR_PROFILES.get(
            raw_arch, _FALLBACK_DOMAIN_SCRIPT_SUPERVISOR_PROFILES["architectural_sanctuary"]
        )
    )
    if domain_profile:
        base.update(domain_profile)
        return base

    try:
        from omni_director.presets import get_domain_script_supervisor_profile  # type: ignore

        resolved = get_domain_script_supervisor_profile(raw_arch)
        if isinstance(resolved, dict) and resolved:
            base.update(resolved)
    except (ImportError, AttributeError):
        pass
    return base


def _parse_scene_duration_sec(
    scene: ScenePromptSpec,
    total_scenes: int,
    total_runtime: float,
) -> float:
    ts = getattr(scene, "timestamp_range", "") or ""
    match = re.search(r"(\d+):(\d+)\s*[-–—]\s*(\d+):(\d+)", ts)
    if match:
        m1, s1, m2, s2 = map(int, match.groups())
        start_sec = float(m1 * 60 + s1)
        end_sec = float(m2 * 60 + s2)
        if end_sec > start_sec:
            return max(1.0, end_sec - start_sec)
    return max(1.0, float(total_runtime) / max(1, total_scenes))


def compute_script_eighths(scene: Any, duration_sec: float = 10.0) -> int:
    """Maps scene runtime and dialogue line density to 1/8-page script units (clamped 1..16)."""
    dur = max(0.5, float(duration_sec))
    runtime_eighths = max(1, min(16, int(round(dur / 7.5))))
    sonic = getattr(scene, "diegetic_sonic", None)
    dialogue_lines = list(getattr(sonic, "dialogue_lines", None) or []) if sonic else []
    dialogue_eighths = (len(dialogue_lines) + 1) // 2 if dialogue_lines else 0
    return max(1, min(16, runtime_eighths + dialogue_eighths))


def compute_media_footprint_gb(
    duration_sec: float,
    bitrate_mbps: float,
    take_count: int = 1,
    overhead_pct: float = 6.0,
) -> float:
    """Computes raw camera media footprint in Gigabytes (GiB) with sidecar/metadata overhead."""
    dur = max(0.0, float(duration_sec))
    bitrate = max(0.0, float(bitrate_mbps))
    takes = max(0, int(take_count))
    overhead = max(0.0, float(overhead_pct))
    gb = (bitrate / 8.0) * dur * takes * (1.0 + overhead / 100.0) / 1024.0
    return round(gb, 4)


def compute_dual_offload_minutes(
    used_gb: float,
    offload_speed_mbps: float = 1200.0,
) -> float:
    """Computes verified dual-destination (RAID + LTO) offload duration in minutes.

    Args:
        used_gb: Captured camera magazine footprint in Gigabytes (GiB).
        offload_speed_mbps: Sustained ingest bandwidth in Megabits per second (Mbps).
    """
    gb = max(0.0, float(used_gb))
    speed = max(1.0, float(offload_speed_mbps))
    minutes = ((gb * 1024.0 * 8.0) / (speed * 60.0)) * 2.0
    return round(minutes, 2)


def evaluate_meal_penalty_window(
    elapsed_since_meal_min: float,
    threshold_min: float = 360.0,
) -> bool:
    """Returns True when elapsed time since meal exceeds the union grace threshold (default 360 min)."""
    return float(elapsed_since_meal_min) > float(threshold_min)


def format_script_supervisor_token(scene_spec: SceneScriptSupervisorSpec) -> str:
    """Formats the machine telemetry token for PM-FEAT-045 Script Supervisor continuity."""
    circled_take: Optional[CameraTakeLogSpec] = next(
        (t for t in scene_spec.takes if t.take_id == scene_spec.circled_take_id or t.is_circled_print),
        scene_spec.takes[0] if scene_spec.takes else None,
    )
    optical_filter = circled_take.optical_filter if circled_take else "Clear Flat"
    t_stop = circled_take.t_stop if circled_take else "T2.0"
    return (
        f"[SCRIPT-SUPERVISOR: SC{scene_spec.scene_index:02d} | "
        f"{scene_spec.script_eighths}/8pp | "
        f"{scene_spec.lined_coverage_pct:.0f}% cov | "
        f"Roll {scene_spec.circled_take_id}* | "
        f"{optical_filter} @ {t_stop} | "
        f"{scene_spec.estimated_data_gb:.2f}GB]"
    )


def _format_eighths_label(eighths: int) -> str:
    val = max(1, int(eighths))
    if val <= 8:
        return f"{val}/8"
    whole, rem = divmod(val, 8)
    return f"{whole}" if rem == 0 else f"{whole} {rem}/8"


def _infer_scene_t_stop(scene: ScenePromptSpec, default_t_stop: str) -> str:
    dof = getattr(scene, "dof_spec", None)
    if dof is not None:
        ap = getattr(dof, "aperture_f_stop", None) or getattr(dof, "t_stop", None)
        if ap:
            try:
                return f"T{float(ap):g}"
            except (TypeError, ValueError):
                return str(ap)
    lens = getattr(scene, "optical_lens", None)
    if lens is not None:
        ap = getattr(lens, "aperture_t_stop", None) or getattr(lens, "t_stop", None)
        if ap:
            try:
                return f"T{float(ap):g}"
            except (TypeError, ValueError):
                return str(ap)
    return default_t_stop


def _infer_scene_wb_kelvin(scene: ScenePromptSpec, bible: MasterProductionBible) -> int:
    rig = getattr(scene, "lighting_rig", None) or getattr(bible, "master_lighting_rig", None)
    if rig is not None:
        fixtures = list(getattr(rig, "fixtures", None) or [])
        ccts = [int(round(float(getattr(f, "cct_kelvin", 0) or 0))) for f in fixtures if getattr(f, "cct_kelvin", None)]
        if ccts:
            return ccts[0]
    look = getattr(scene, "scene_color_look", None) or getattr(bible, "master_color_look", None)
    if look is not None and getattr(look, "color_temp_kelvin", None):
        return int(round(float(look.color_temp_kelvin)))
    return 5600


def _infer_scene_shutter_deg(
    scene: ScenePromptSpec,
    bible: MasterProductionBible,
    default_shutter_deg: float,
) -> float:
    cam = getattr(scene, "craft_camera", None) or getattr(bible, "camera_rig", None)
    if cam is not None and getattr(cam, "shutter_angle_deg", None):
        return float(cam.shutter_angle_deg)
    return float(default_shutter_deg)


def _collect_continuity_flags(scene: ScenePromptSpec) -> List[str]:
    flags: List[str] = []
    blk = getattr(scene, "blocking_spec", None)
    if blk is not None:
        flags.append("180-deg eyeline axis locked")
    art = getattr(scene, "art_continuity_spec", None)
    if art is not None:
        flags.append("Wardrobe & hero prop continuity verified")
    slate = getattr(scene, "clapper_slate", None)
    if slate is not None:
        flags.append("SMPTE 12M slate & dual-system sync locked")
    if not flags:
        flags.append("Screen-direction & action match verified across cut")
    return flags


def compile_script_supervisor_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterScriptSupervisorManifest:
    """Compiles a MasterScriptSupervisorManifest across all scenes in the ProductionBible (PM-FEAT-045)."""
    profile = _resolve_domain_script_supervisor_profile(bible, domain_profile)
    arch = str(profile.get("domain_archetype") or getattr(bible, "domain_archetype", "general") or "general")
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        arch = str(bible.domain_archetype.value)

    codec_profile = str(profile.get("codec_profile", "ProRes 4444 XQ"))
    bitrate_mbps = float(profile.get("bitrate_mbps", 680.0))
    mag_capacity_gb = float(profile.get("mag_capacity_gb", 1024.0))
    offload_speed_mbps = float(profile.get("offload_speed_mbps", 1200.0))
    optical_filter = str(profile.get("optical_filter", "Clear Flat"))
    default_t_stop = str(profile.get("default_t_stop", "T2.0"))
    default_iso = int(profile.get("default_iso", 800))
    default_shutter = float(profile.get("default_shutter_deg", 180.0))
    setups_per_scene = max(1, int(profile.get("default_setups_per_scene", 2)))
    takes_per_setup = max(1, int(profile.get("takes_per_setup", 2)))
    overhead_pct = float(profile.get("overhead_pct", 6.0))

    scenes = list(getattr(bible, "scenes", None) or [])
    total_scenes = max(1, len(scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)

    scene_logs: List[SceneScriptSupervisorSpec] = []
    clip_counter = 1

    for idx, scene in enumerate(scenes, start=1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        sc_title = str(getattr(scene, "scene_title", f"Scene {sc_idx}") or f"Scene {sc_idx}")
        dur_sec = _parse_scene_duration_sec(scene, total_scenes, total_runtime)
        eighths = compute_script_eighths(scene, duration_sec=dur_sec)
        page_label = _format_eighths_label(eighths)
        t_stop = _infer_scene_t_stop(scene, default_t_stop)
        wb_kelvin = _infer_scene_wb_kelvin(scene, bible)
        shutter_deg = _infer_scene_shutter_deg(scene, bible, default_shutter)

        takes: List[CameraTakeLogSpec] = []
        circled_take_id = ""
        # Pick hero take in setup A (take 2 if available, else take 1)
        target_circled_t = 2 if takes_per_setup >= 2 else 1

        for s_ord in range(setups_per_scene):
            setup_letter = chr(ord("A") + (s_ord % 26))
            cam_roll = "A001" if s_ord % 2 == 0 else "B001"
            sound_roll = f"S00{1 + (idx - 1) // 4}"
            for t_num in range(1, takes_per_setup + 1):
                take_id = f"SC{sc_idx:02d}_{setup_letter}_T{t_num:02d}"
                is_circled = (s_ord == 0 and t_num == target_circled_t)
                if is_circled:
                    circled_take_id = take_id
                    note = f"CIRCLE PRINT — {sc_title}; crisp kinetic timing & clean headroom."
                elif t_num == 1:
                    note = "Safety / focus rehearsal pass; framing verified."
                else:
                    note = "Alternate coverage setup for editorial cutaways."

                takes.append(
                    CameraTakeLogSpec(
                        take_id=take_id,
                        scene_index=sc_idx,
                        setup_letter=setup_letter,
                        take_number=t_num,
                        camera_roll=cam_roll,
                        sound_roll=sound_roll,
                        proxy_filename=f"{cam_roll}_C{clip_counter:03d}_proxy.mp4",
                        duration_sec=round(dur_sec, 2),
                        is_circled_print=is_circled,
                        optical_filter=optical_filter,
                        t_stop=t_stop,
                        iso=default_iso,
                        shutter_deg=shutter_deg,
                        wb_kelvin=wb_kelvin,
                        director_note=note,
                    )
                )
                clip_counter += 1

        if not circled_take_id and takes:
            takes[0].is_circled_print = True
            circled_take_id = takes[0].take_id

        est_gb = compute_media_footprint_gb(
            duration_sec=dur_sec,
            bitrate_mbps=bitrate_mbps,
            take_count=len(takes),
            overhead_pct=overhead_pct,
        )
        coverage_pct = 100.0 if len(takes) >= 2 else 90.0
        cov_status = CoverageStatusEnum.COVERED_CLEAN if coverage_pct >= 95.0 else CoverageStatusEnum.PARTIAL_COVERAGE

        spec = SceneScriptSupervisorSpec(
            scene_index=sc_idx,
            scene_title=sc_title,
            script_eighths=eighths,
            page_range_label=page_label,
            lined_coverage_pct=coverage_pct,
            coverage_status=cov_status,
            setups_count=setups_per_scene,
            circled_take_id=circled_take_id,
            takes=takes,
            continuity_flags=_collect_continuity_flags(scene),
            estimated_data_gb=est_gb,
            supervisor_token="",
        )
        spec.supervisor_token = format_script_supervisor_token(spec)
        scene_logs.append(spec)

    total_eighths = sum(s.script_eighths for s in scene_logs)
    total_setups = sum(s.setups_count for s in scene_logs)
    circled_count = sum(1 for s in scene_logs for t in s.takes if t.is_circled_print)
    total_gb = round(sum(s.estimated_data_gb for s in scene_logs), 3)
    mean_cov = round(sum(s.lined_coverage_pct for s in scene_logs) / max(1, len(scene_logs)), 2)

    a_used = round(total_gb * 0.65, 3)
    b_used = round(max(0.0, total_gb - a_used), 3)
    magazines = [
        MediaMagazineSpec(
            mag_id="MAG_A001",
            camera_unit="A-Cam",
            capacity_gb=mag_capacity_gb,
            used_gb=a_used,
            fill_pct=round(min(100.0, (a_used / max(1.0, mag_capacity_gb)) * 100.0), 2),
            codec_profile=codec_profile,
            bitrate_mbps=bitrate_mbps,
            offload_speed_mbps=offload_speed_mbps,
            estimated_offload_min=compute_dual_offload_minutes(a_used, offload_speed_mbps),
            offload_status=OffloadVerificationEnum.DUAL_RAID_VERIFIED,
        ),
        MediaMagazineSpec(
            mag_id="MAG_B001",
            camera_unit="B-Cam",
            capacity_gb=mag_capacity_gb,
            used_gb=b_used,
            fill_pct=round(min(100.0, (b_used / max(1.0, mag_capacity_gb)) * 100.0), 2),
            codec_profile=codec_profile,
            bitrate_mbps=bitrate_mbps,
            offload_speed_mbps=offload_speed_mbps,
            estimated_offload_min=compute_dual_offload_minutes(b_used, offload_speed_mbps),
            offload_status=OffloadVerificationEnum.DUAL_RAID_VERIFIED,
        ),
    ]

    hours_since_meal = float(profile.get("lunch_cadence_hours", 5.0))
    meal_triggered = evaluate_meal_penalty_window(hours_since_meal * 60.0, threshold_min=360.0)
    c2c_proxy_mb = round(total_gb * 1024.0 * 0.035, 2)

    dpr = DailyProgressReportSpec(
        shoot_day=1,
        scheduled_eighths=total_eighths,
        completed_eighths=total_eighths,
        completion_pct=100.0 if total_eighths > 0 else 0.0,
        call_time_hhmm=str(profile.get("call_time_hhmm", "07:00")),
        projected_wrap_hhmm=str(profile.get("projected_wrap_hhmm", "18:30")),
        hours_since_meal=hours_since_meal,
        meal_penalty_triggered=meal_triggered,
        total_setups=total_setups,
        total_rolled_gb=total_gb,
        c2c_proxy_mb_total=c2c_proxy_mb,
    )

    return MasterScriptSupervisorManifest(
        project_title=str(getattr(bible, "project_title", "Omni Production") or "Omni Production"),
        manifest_version=__version__,
        domain_archetype=arch,
        total_script_eighths=total_eighths,
        total_setups=total_setups,
        circled_prints_count=circled_count,
        total_camera_data_gb=total_gb,
        mean_coverage_pct=mean_cov,
        meal_penalty_risk_count=1 if meal_triggered else 0,
        magazines=magazines,
        dpr=dpr,
        scene_logs=scene_logs,
    )


def synthesize_default_script_supervisor_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterScriptSupervisorManifest:
    """Synthesizes default Script Supervisor Continuity & DPR manifest for a ProductionBible."""
    return compile_script_supervisor_manifest(bible, domain_profile=domain_profile)


def _resolve_manifest(
    bible: MasterProductionBible,
    manifest: Optional[MasterScriptSupervisorManifest],
) -> MasterScriptSupervisorManifest:
    if isinstance(manifest, MasterScriptSupervisorManifest):
        return manifest
    existing = getattr(bible, "master_script_supervisor", None)
    if isinstance(existing, MasterScriptSupervisorManifest) and existing.scene_logs:
        return existing
    return compile_script_supervisor_manifest(bible)


def export_dailies_c2c_json(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterScriptSupervisorManifest] = None,
) -> Path:
    """Writes dailies_c2c_manifest.json to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    dest = out_path / "dailies_c2c_manifest.json"
    dest.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return dest


def export_camera_sound_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterScriptSupervisorManifest] = None,
) -> Path:
    """Writes camera_sound_report.csv to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_index",
        "scene_title",
        "take_id",
        "setup_letter",
        "take_number",
        "camera_roll",
        "sound_roll",
        "proxy_filename",
        "duration_sec",
        "is_circled_print",
        "optical_filter",
        "t_stop",
        "iso",
        "shutter_deg",
        "wb_kelvin",
        "director_note",
    ])
    for sc in resolved.scene_logs:
        for t in sc.takes:
            writer.writerow([
                sc.scene_index,
                sc.scene_title,
                t.take_id,
                t.setup_letter,
                t.take_number,
                t.camera_roll,
                t.sound_roll,
                t.proxy_filename,
                t.duration_sec,
                str(t.is_circled_print).lower(),
                t.optical_filter,
                t.t_stop,
                t.iso,
                t.shutter_deg,
                t.wb_kelvin,
                t.director_note,
            ])
    dest = out_path / "camera_sound_report.csv"
    dest.write_text(buf.getvalue(), encoding="utf-8")
    return dest


def export_facing_pages_md(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterScriptSupervisorManifest] = None,
) -> Path:
    """Writes script_supervisor_facing_pages.md to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    lines: List[str] = [
        f"# Script Supervisor Facing Pages & Continuity Log — {resolved.project_title}",
        "",
        f"- **Manifest Version**: `{resolved.manifest_version}`",
        f"- **Domain Archetype**: `{resolved.domain_archetype}`",
        f"- **Total Script Eighths**: `{resolved.total_script_eighths}/8 pp`",
        f"- **Circled Prints**: `{resolved.circled_prints_count}` across `{resolved.total_setups}` setups",
        f"- **Mean Lined Coverage**: `{resolved.mean_coverage_pct:.1f}%`",
        "",
    ]
    for sc in resolved.scene_logs:
        cov_val = sc.coverage_status.value if hasattr(sc.coverage_status, "value") else str(sc.coverage_status)
        lines.extend([
            f"## Scene {sc.scene_index:02d}: {sc.scene_title}",
            "",
            f"- **Telemetry Token**: `{sc.supervisor_token}`",
            f"- **Script Length**: `{sc.page_range_label}` (`{sc.script_eighths}/8 pp`) | **Coverage**: `{sc.lined_coverage_pct:.1f}%` (`{cov_val}`)",
            f"- **Circled Print**: `{sc.circled_take_id}` | **Setups**: `{sc.setups_count}` | **Data Footprint**: `{sc.estimated_data_gb:.3f} GB`",
            f"- **Continuity Flags**: {'; '.join(sc.continuity_flags) if sc.continuity_flags else 'None'}",
            "",
            "| Take ID | Setup | Camera / Sound Roll | Proxy File | Circled | Filter @ Stop | ISO / Shutter / WB | Note |",
            "|---|---|---|---|---|---|---|---|",
        ])
        for t in sc.takes:
            circled_str = "CIRCLE*" if t.is_circled_print else "-"
            lines.append(
                f"| `{t.take_id}` | {t.setup_letter} | {t.camera_roll} / {t.sound_roll} | "
                f"`{t.proxy_filename}` | {circled_str} | {t.optical_filter} @ {t.t_stop} | "
                f"ISO {t.iso} / {t.shutter_deg:g}deg / {t.wb_kelvin}K | {t.director_note} |"
            )
        lines.append("")

    dest = out_path / "script_supervisor_facing_pages.md"
    dest.write_text("\n".join(lines), encoding="utf-8")
    return dest


def export_daily_progress_report_md(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterScriptSupervisorManifest] = None,
) -> Path:
    """Writes daily_progress_report.md to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    dpr = resolved.dpr
    lines: List[str] = [
        f"# Daily Progress Report (DPR) — {resolved.project_title}",
        "",
        f"- **Shoot Day**: `Day {dpr.shoot_day}`",
        f"- **Call / Projected Wrap**: `{dpr.call_time_hhmm}` — `{dpr.projected_wrap_hhmm}`",
        f"- **Script Completion**: `{dpr.completed_eighths}/{dpr.scheduled_eighths}` eighths (`{dpr.completion_pct:.1f}%`)",
        f"- **Total Setups**: `{dpr.total_setups}` | **Circled Prints**: `{resolved.circled_prints_count}`",
        f"- **Hours Since Meal**: `{dpr.hours_since_meal:.2f} hrs` (`Meal Penalty Triggered: {'YES' if dpr.meal_penalty_triggered else 'NO'}`)",
        f"- **Total Camera Data Rolled**: `{dpr.total_rolled_gb:.3f} GB` | **C2C Proxy Total**: `{dpr.c2c_proxy_mb_total:.2f} MB`",
        "",
        "## Camera Magazine & Dual-RAID/LTO Offload Verification",
        "",
        "| Mag ID | Unit | Codec | Bitrate | Used / Capacity | Fill % | Est. Dual Offload | Status |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for mag in resolved.magazines:
        st_val = mag.offload_status.value if hasattr(mag.offload_status, "value") else str(mag.offload_status)
        lines.append(
            f"| `{mag.mag_id}` | {mag.camera_unit} | {mag.codec_profile} | {mag.bitrate_mbps:.0f} Mbps | "
            f"{mag.used_gb:.3f} / {mag.capacity_gb:.0f} GB | {mag.fill_pct:.2f}% | "
            f"{mag.estimated_offload_min:.2f} min | `{st_val}` |"
        )
    lines.append("")

    dest = out_path / "daily_progress_report.md"
    dest.write_text("\n".join(lines), encoding="utf-8")
    return dest


def export_script_supervisor_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterScriptSupervisorManifest] = None,
) -> Dict[str, Path]:
    """Writes all 4 PM-FEAT-045 Script Supervisor & DPR deliverables to output_dir."""
    resolved = _resolve_manifest(bible, manifest)
    return {
        "dailies_c2c_manifest_json": export_dailies_c2c_json(bible, output_dir, manifest=resolved),
        "camera_sound_report_csv": export_camera_sound_csv(bible, output_dir, manifest=resolved),
        "script_supervisor_facing_pages_md": export_facing_pages_md(bible, output_dir, manifest=resolved),
        "daily_progress_report_md": export_daily_progress_report_md(bible, output_dir, manifest=resolved),
    }


__all__ = [
    "compute_script_eighths",
    "compute_media_footprint_gb",
    "compute_dual_offload_minutes",
    "evaluate_meal_penalty_window",
    "format_script_supervisor_token",
    "compile_script_supervisor_manifest",
    "synthesize_default_script_supervisor_manifest",
    "export_dailies_c2c_json",
    "export_camera_sound_csv",
    "export_facing_pages_md",
    "export_daily_progress_report_md",
    "export_script_supervisor_bundle",
]
