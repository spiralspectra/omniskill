"""Foley Cue Sheet, Surface Material Acoustics & International M&E Stem Delivery Engine (PM-FEAT-046).

Provides frame-accurate SMPTE Foley contact cue spotting from kinetic contact chains
and diegetic sonic blueprints, acoustic RT60 dialogue-bleed isolation grading (<= -60.0 dBFS),
dialogue-excluded M&E integrated LUFS power summation, 6-bus DAW routing matrix (DIA excluded),
[FOLEY-ME: ...] telemetry tokens, and JSON/CSV/Markdown bundle exports.
"""

from __future__ import annotations

import csv
import io
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    DawTrackBusSpec,
    FoleyContactCueSpec,
    FoleySurfaceMaterialEnum,
    FoleySyncClassEnum,
    MasterFoleyMeManifest,
    MasterProductionBible,
    MeBleedStatusEnum,
    SceneMeDeliverySpec,
    ScenePromptSpec,
    __version__,
)
from omni_director.tools.clapper_slate import format_smpte12m_timecode

ME_BLEED_CEILING_DBFS = -60.0

_FALLBACK_DOMAIN_FOLEY_ME_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "surface_material": "carbon_weave",
        "sync_class": "pneumatic_mechanical",
        "mic_rig": "Sanken CO-100K + Schoeps CMC641",
        "transient_attack_ms": 1.2,
        "boom_isolation_db": -74.0,
        "default_rt60_sec": 0.35,
        "target_me_lufs": -24.0,
        "sfx_lufs": -26.5,
        "mus_lufs": -29.0,
        "amb_lufs": -34.0,
        "sync_frame_tolerance_frames": 1,
    },
    "culinary_asmr": {
        "surface_material": "ceramic_counter",
        "sync_class": "micro_texture_asmr",
        "mic_rig": "Sennheiser MKH 8040 Stereo Pair + DPA 4060",
        "transient_attack_ms": 1.0,
        "boom_isolation_db": -76.0,
        "default_rt60_sec": 0.32,
        "target_me_lufs": -24.0,
        "sfx_lufs": -25.8,
        "mus_lufs": -31.0,
        "amb_lufs": -33.5,
        "sync_frame_tolerance_frames": 1,
    },
    "luxury_fashion": {
        "surface_material": "velvet_textile",
        "sync_class": "cloth_movement",
        "mic_rig": "Schoeps CMC641 + DPA 6060",
        "transient_attack_ms": 3.5,
        "boom_isolation_db": -74.0,
        "default_rt60_sec": 0.42,
        "target_me_lufs": -24.0,
        "sfx_lufs": -28.0,
        "mus_lufs": -26.8,
        "amb_lufs": -35.0,
        "sync_frame_tolerance_frames": 1,
    },
    "kinetic_action": {
        "surface_material": "wet_asphalt",
        "sync_class": "hard_sync_impact",
        "mic_rig": "Neumann KMR 81i + Sanken CO-100K",
        "transient_attack_ms": 0.8,
        "boom_isolation_db": -75.0,
        "default_rt60_sec": 0.38,
        "target_me_lufs": -24.0,
        "sfx_lufs": -25.5,
        "mus_lufs": -30.5,
        "amb_lufs": -34.0,
        "sync_frame_tolerance_frames": 1,
    },
    "tech_hardware": {
        "surface_material": "brushed_titanium",
        "sync_class": "pneumatic_mechanical",
        "mic_rig": "Schoeps MK41 + Earthworks QTC50",
        "transient_attack_ms": 0.7,
        "boom_isolation_db": -78.0,
        "default_rt60_sec": 0.28,
        "target_me_lufs": -24.0,
        "sfx_lufs": -26.2,
        "mus_lufs": -29.5,
        "amb_lufs": -36.0,
        "sync_frame_tolerance_frames": 1,
    },
    "architectural_sanctuary": {
        "surface_material": "oak_timber",
        "sync_class": "micro_texture_asmr",
        "mic_rig": "Schoeps CMC641 + Neumann KM184",
        "transient_attack_ms": 1.8,
        "boom_isolation_db": -74.0,
        "default_rt60_sec": 0.40,
        "target_me_lufs": -24.0,
        "sfx_lufs": -26.8,
        "mus_lufs": -29.2,
        "amb_lufs": -32.0,
        "sync_frame_tolerance_frames": 1,
    },
}


def _resolve_domain_foley_me_profile(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = str(getattr(bible, "domain_archetype", "") or "architectural_sanctuary").strip().lower()
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        raw_arch = str(bible.domain_archetype.value).strip().lower()

    base = dict(
        _FALLBACK_DOMAIN_FOLEY_ME_PROFILES.get(
            raw_arch, _FALLBACK_DOMAIN_FOLEY_ME_PROFILES["architectural_sanctuary"]
        )
    )
    if domain_profile:
        base.update(domain_profile)
        return base

    try:
        from omni_director.presets import get_domain_foley_me_profile  # type: ignore

        resolved = get_domain_foley_me_profile(raw_arch)
        if isinstance(resolved, dict) and resolved:
            base.update(resolved)
    except (ImportError, AttributeError):
        pass
    return base


def _coerce_surface_material(val: Any) -> FoleySurfaceMaterialEnum:
    if isinstance(val, FoleySurfaceMaterialEnum):
        return val
    key = str(val or "oak_timber").strip().lower()
    for member in FoleySurfaceMaterialEnum:
        if member.value == key:
            return member
    return FoleySurfaceMaterialEnum.OAK_TIMBER


def _coerce_sync_class(val: Any) -> FoleySyncClassEnum:
    if isinstance(val, FoleySyncClassEnum):
        return val
    key = str(val or "hard_sync_impact").strip().lower()
    for member in FoleySyncClassEnum:
        if member.value == key:
            return member
    return FoleySyncClassEnum.HARD_SYNC_IMPACT


def _parse_scene_duration_sec(
    scene: Any,
    total_scenes: int = 1,
    total_runtime: float = 10.0,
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


def _daw_track_for_sync_class(sync_class: FoleySyncClassEnum) -> Tuple[str, float]:
    if sync_class == FoleySyncClassEnum.MICRO_TEXTURE_ASMR:
        return "FOLEY_ASMR_02", -18.0
    if sync_class == FoleySyncClassEnum.CLOTH_MOVEMENT:
        return "FOLEY_CLOTH_03", -22.0
    if sync_class == FoleySyncClassEnum.PNEUMATIC_MECHANICAL:
        return "FOLEY_MECH_04", -14.0
    return "FOLEY_SYNC_01", -12.0


def compute_foley_contact_frames(
    scene: Any,
    scene_start_sec: float = 0.0,
    fps: float = 24.0,
    surface_material: FoleySurfaceMaterialEnum = FoleySurfaceMaterialEnum.OAK_TIMBER,
    sync_class: FoleySyncClassEnum = FoleySyncClassEnum.HARD_SYNC_IMPACT,
    mic_rig: str = "Schoeps CMC641 + Neumann KM184",
    transient_attack_ms: float = 2.0,
) -> List[FoleyContactCueSpec]:
    """Maps kinetic contact chain stages and diegetic foley cues to exact frames and SMPTE windows."""
    sc_idx = int(getattr(scene, "scene_index", 1) or 1)
    safe_fps = max(1.0, float(fps))
    dur_sec = _parse_scene_duration_sec(scene, total_scenes=1, total_runtime=10.0)
    scene_start_frame = max(0, int(round(float(scene_start_sec) * safe_fps)))
    n_frames = max(1, int(round(dur_sec * safe_fps)))
    scene_end_frame = scene_start_frame + n_frames

    events: List[str] = []
    chain = str(getattr(scene, "kinetic_contact_chain", "") or "").strip()
    if chain:
        for stage in chain.split("->"):
            cleaned = stage.strip()
            if cleaned:
                events.append(cleaned)

    sonic = getattr(scene, "diegetic_sonic", None)
    if sonic is not None:
        for cue_text in list(getattr(sonic, "foley_cues", None) or []):
            cleaned = str(cue_text or "").strip()
            if cleaned:
                events.append(cleaned)

    if not events:
        for beat in list(getattr(scene, "action_beats", None) or []):
            cleaned = str(beat or "").strip()
            if cleaned:
                events.append(cleaned)

    if not events:
        events = [f"Scene {sc_idx:02d} primary physical contact transient"]

    mat_enum = _coerce_surface_material(surface_material)
    sync_enum = _coerce_sync_class(sync_class)
    daw_track, peak_dbfs = _daw_track_for_sync_class(sync_enum)
    cue_tail_frames = max(1, int(round(0.75 * safe_fps)))

    cues: List[FoleyContactCueSpec] = []
    num_events = len(events)
    span = max(0, n_frames - 1)

    for idx, desc in enumerate(events):
        ratio = (idx + 0.5) / num_events
        offset_frames = int(round(ratio * span))
        contact_frame = min(scene_end_frame - 1, max(scene_start_frame, scene_start_frame + offset_frames))
        out_frame = min(scene_end_frame, contact_frame + cue_tail_frames)
        if out_frame <= contact_frame:
            out_frame = contact_frame + 1

        cues.append(
            FoleyContactCueSpec(
                cue_id=f"FOL_SC{sc_idx:02d}_{idx + 1:02d}",
                scene_index=sc_idx,
                smpte_in=format_smpte12m_timecode(contact_frame, fps=safe_fps),
                smpte_out=format_smpte12m_timecode(out_frame, fps=safe_fps),
                contact_frame=contact_frame,
                action_description=desc,
                surface_material=mat_enum,
                sync_class=sync_enum,
                transient_attack_ms=round(max(0.1, float(transient_attack_ms)), 2),
                peak_level_dbfs=peak_dbfs,
                mic_rig=str(mic_rig),
                daw_track_name=daw_track,
            )
        )
    return cues


def estimate_dialogue_bleed_isolation_db(
    rt60_sec: float,
    has_dialogue: bool,
    boom_isolation_db: float = -72.0,
) -> Tuple[float, MeBleedStatusEnum]:
    """Estimates dialogue bleed floor into the M&E stem and classifies isolation compliance."""
    rt60 = max(0.0, float(rt60_sec))
    raw_bleed = float(boom_isolation_db) + (18.0 * max(0.0, rt60 - 0.35)) + (4.0 if has_dialogue else 0.0)
    bleed = round(max(-96.0, min(0.0, raw_bleed)), 2)

    if bleed <= -65.0:
        status = MeBleedStatusEnum.CLEAN_ISOLATED
    elif bleed <= ME_BLEED_CEILING_DBFS:
        status = MeBleedStatusEnum.REVERB_TAIL_RISK
    else:
        status = MeBleedStatusEnum.BLEED_VIOLATION
    return bleed, status


def compute_me_stem_lufs(sfx_lufs: float, mus_lufs: float, amb_lufs: float) -> float:
    """Computes power-summed integrated M&E loudness (LUFS) from SFX, Music, and Ambience (excluding DIA)."""
    linear_sum = (
        10.0 ** (float(sfx_lufs) / 10.0)
        + 10.0 ** (float(mus_lufs) / 10.0)
        + 10.0 ** (float(amb_lufs) / 10.0)
    )
    return round(10.0 * math.log10(max(1e-12, linear_sum)), 2)


def format_foley_me_token(scene_spec: SceneMeDeliverySpec) -> str:
    """Formats the machine telemetry token for PM-FEAT-046 Foley & International M&E stems."""
    status_label = (
        scene_spec.me_bleed_status.value
        if hasattr(scene_spec.me_bleed_status, "value")
        else str(scene_spec.me_bleed_status)
    )
    return (
        f"[FOLEY-ME: SC{scene_spec.scene_index:02d} | "
        f"{scene_spec.foley_cue_count} cues | "
        f"{scene_spec.dialogue_bleed_floor_dbfs:.1f}dBFS bleed {status_label} | "
        f"M&E {scene_spec.me_lufs_integrated:.1f} LUFS | "
        f"±{scene_spec.sync_frame_tolerance_frames}f sync]"
    )


def _build_daw_track_matrix() -> List[DawTrackBusSpec]:
    return [
        DawTrackBusSpec(
            track_index=1,
            track_name="DIA_MAIN_STEM",
            stem_group="DIA",
            channel_format="5.1",
            included_in_me=False,
            bus_trim_db=0.0,
        ),
        DawTrackBusSpec(
            track_index=2,
            track_name="FOLEY_SYNC_BUS",
            stem_group="FOLEY",
            channel_format="5.1",
            included_in_me=True,
            bus_trim_db=0.0,
        ),
        DawTrackBusSpec(
            track_index=3,
            track_name="FX_DESIGN_BUS",
            stem_group="FX",
            channel_format="5.1",
            included_in_me=True,
            bus_trim_db=-1.5,
        ),
        DawTrackBusSpec(
            track_index=4,
            track_name="BG_AMBIENCE_BUS",
            stem_group="BG",
            channel_format="5.1",
            included_in_me=True,
            bus_trim_db=-3.0,
        ),
        DawTrackBusSpec(
            track_index=5,
            track_name="MUS_SCORE_BUS",
            stem_group="MUS",
            channel_format="5.1",
            included_in_me=True,
            bus_trim_db=-2.0,
        ),
        DawTrackBusSpec(
            track_index=6,
            track_name="ME_INTL_PRINT",
            stem_group="M&E_PRINT",
            channel_format="5.1",
            included_in_me=True,
            bus_trim_db=0.0,
        ),
    ]


def _scene_has_dialogue(scene: ScenePromptSpec, bible: MasterProductionBible) -> bool:
    sonic = getattr(scene, "diegetic_sonic", None) or getattr(bible, "sonic_blueprint", None)
    if sonic is not None and getattr(sonic, "dialogue_lines", None):
        return True
    if getattr(scene, "locale_tracks", None):
        return True
    return False


def compile_foley_me_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
) -> MasterFoleyMeManifest:
    """Compiles a MasterFoleyMeManifest across all scenes in the ProductionBible (PM-FEAT-046)."""
    profile = _resolve_domain_foley_me_profile(bible, domain_profile)
    arch = str(profile.get("domain_archetype") or getattr(bible, "domain_archetype", "general") or "general")
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        arch = str(bible.domain_archetype.value)

    surface_mat = _coerce_surface_material(profile.get("surface_material", "oak_timber"))
    sync_class = _coerce_sync_class(profile.get("sync_class", "hard_sync_impact"))
    mic_rig = str(profile.get("mic_rig", "Schoeps CMC641 + Neumann KM184"))
    transient_attack_ms = float(profile.get("transient_attack_ms", 2.0))
    boom_isolation_db = float(profile.get("boom_isolation_db", -74.0))
    default_rt60 = float(profile.get("default_rt60_sec", 0.40))
    sfx_lufs = float(profile.get("sfx_lufs", -26.5))
    mus_lufs = float(profile.get("mus_lufs", -29.2))
    amb_lufs = float(profile.get("amb_lufs", -33.0))
    sync_tol = max(1, int(profile.get("sync_frame_tolerance_frames", 1)))
    target_me_lufs = float(profile.get("target_me_lufs", compute_me_stem_lufs(sfx_lufs, mus_lufs, amb_lufs)))

    scenes = list(getattr(bible, "scenes", None) or [])
    total_scenes = max(1, len(scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    safe_fps = max(1.0, float(fps))

    scene_specs: List[SceneMeDeliverySpec] = []
    running_start_sec = 0.0

    for idx, scene in enumerate(scenes, start=1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        sc_title = str(getattr(scene, "scene_title", f"Scene {sc_idx}") or f"Scene {sc_idx}")
        dur_sec = _parse_scene_duration_sec(scene, total_scenes=total_scenes, total_runtime=total_runtime)

        cues = compute_foley_contact_frames(
            scene,
            scene_start_sec=running_start_sec,
            fps=safe_fps,
            surface_material=surface_mat,
            sync_class=sync_class,
            mic_rig=mic_rig,
            transient_attack_ms=transient_attack_ms,
        )
        has_dialogue = _scene_has_dialogue(scene, bible)
        # Use calibrated recording-stage RT60 from the domain profile (or override)
        # rather than the synthetic Dolby Atmos playback reverb decay on spatial_audio.
        stage_rt60 = float(profile.get("stage_rt60_sec", default_rt60))
        bleed_db, bleed_status = estimate_dialogue_bleed_isolation_db(
            rt60_sec=stage_rt60,
            has_dialogue=has_dialogue,
            boom_isolation_db=boom_isolation_db,
        )
        me_lufs = compute_me_stem_lufs(sfx_lufs, mus_lufs, amb_lufs)

        spec = SceneMeDeliverySpec(
            scene_index=sc_idx,
            scene_title=sc_title,
            foley_cue_count=len(cues),
            me_lufs_integrated=me_lufs,
            me_true_peak_dbtp=-2.0,
            dialogue_bleed_floor_dbfs=bleed_db,
            me_bleed_status=bleed_status,
            sync_frame_tolerance_frames=sync_tol,
            foley_cues=cues,
            me_token="",
        )
        spec.me_token = format_foley_me_token(spec)
        scene_specs.append(spec)
        running_start_sec += dur_sec

    total_cues = sum(s.foley_cue_count for s in scene_specs)
    compliant_scenes = sum(
        1
        for s in scene_specs
        if s.me_bleed_status != MeBleedStatusEnum.BLEED_VIOLATION
        and s.dialogue_bleed_floor_dbfs <= ME_BLEED_CEILING_DBFS
    )
    max_bleed = round(max((s.dialogue_bleed_floor_dbfs for s in scene_specs), default=-74.0), 2)
    me_gate_passed = (compliant_scenes == len(scene_specs)) and (max_bleed <= ME_BLEED_CEILING_DBFS)

    return MasterFoleyMeManifest(
        project_title=str(getattr(bible, "project_title", "Omni Production") or "Omni Production"),
        manifest_version=__version__,
        domain_archetype=arch,
        total_foley_cues=total_cues,
        me_compliant_scenes=compliant_scenes,
        max_dialogue_bleed_dbfs=max_bleed,
        target_me_lufs=round(target_me_lufs, 2),
        daw_session_format="Pro Tools .ptx / BWF WAV 48kHz 24-bit",
        tracks=_build_daw_track_matrix(),
        scene_specs=scene_specs,
        me_gate_passed=me_gate_passed,
    )


def synthesize_default_foley_me_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
) -> MasterFoleyMeManifest:
    """Synthesizes default Foley Cue Sheet & M&E Stem Delivery manifest for a ProductionBible."""
    return compile_foley_me_manifest(bible, domain_profile=domain_profile, fps=fps)


def _resolve_manifest(
    bible: MasterProductionBible,
    manifest: Optional[MasterFoleyMeManifest],
    fps: float = 24.0,
) -> MasterFoleyMeManifest:
    if isinstance(manifest, MasterFoleyMeManifest):
        return manifest
    existing = getattr(bible, "master_foley_me", None)
    if isinstance(existing, MasterFoleyMeManifest) and existing.scene_specs:
        return existing
    return compile_foley_me_manifest(bible, fps=fps)


def export_foley_me_json(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterFoleyMeManifest] = None,
) -> Path:
    """Writes foley_me_manifest.json to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    dest = out_path / "foley_me_manifest.json"
    dest.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return dest


def export_foley_cue_sheet_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterFoleyMeManifest] = None,
) -> Path:
    """Writes foley_cue_sheet.csv to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "cue_id",
        "scene_index",
        "scene_title",
        "smpte_in",
        "smpte_out",
        "contact_frame",
        "surface_material",
        "sync_class",
        "transient_attack_ms",
        "peak_level_dbfs",
        "mic_rig",
        "daw_track_name",
        "action_description",
    ])
    for sc in resolved.scene_specs:
        for cue in sc.foley_cues:
            mat_val = cue.surface_material.value if hasattr(cue.surface_material, "value") else str(cue.surface_material)
            sync_val = cue.sync_class.value if hasattr(cue.sync_class, "value") else str(cue.sync_class)
            writer.writerow([
                cue.cue_id,
                sc.scene_index,
                sc.scene_title,
                cue.smpte_in,
                cue.smpte_out,
                cue.contact_frame,
                mat_val,
                sync_val,
                cue.transient_attack_ms,
                cue.peak_level_dbfs,
                cue.mic_rig,
                cue.daw_track_name,
                cue.action_description,
            ])
    dest = out_path / "foley_cue_sheet.csv"
    dest.write_text(buf.getvalue(), encoding="utf-8")
    return dest


def export_daw_track_sheet_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterFoleyMeManifest] = None,
) -> Path:
    """Writes daw_track_sheet.csv to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "track_index",
        "track_name",
        "stem_group",
        "channel_format",
        "included_in_me",
        "bus_trim_db",
    ])
    for trk in resolved.tracks:
        writer.writerow([
            trk.track_index,
            trk.track_name,
            trk.stem_group,
            trk.channel_format,
            str(trk.included_in_me).lower(),
            trk.bus_trim_db,
        ])
    dest = out_path / "daw_track_sheet.csv"
    dest.write_text(buf.getvalue(), encoding="utf-8")
    return dest


def export_me_qc_report_md(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterFoleyMeManifest] = None,
) -> Path:
    """Writes me_international_qc_report.md to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    lines: List[str] = [
        f"# Foley Cue Sheet & International M&E Stem QC Report — {resolved.project_title}",
        "",
        f"- **Manifest Version**: `{resolved.manifest_version}`",
        f"- **Domain Archetype**: `{resolved.domain_archetype}`",
        f"- **DAW Session Format**: `{resolved.daw_session_format}`",
        f"- **International M&E Gate (`<= {ME_BLEED_CEILING_DBFS:.1f} dBFS`)**: `{'PASSED' if resolved.me_gate_passed else 'FLAGGED'}`",
        f"- **Compliant Scenes**: `{resolved.me_compliant_scenes}/{len(resolved.scene_specs)}`",
        f"- **Max Dialogue Bleed Floor**: `{resolved.max_dialogue_bleed_dbfs:.2f} dBFS`",
        f"- **Target Integrated M&E Loudness**: `{resolved.target_me_lufs:.2f} LUFS`",
        f"- **Total Foley Contact Cues**: `{resolved.total_foley_cues}`",
        "",
        "## Per-Scene M&E Stem Isolation & Sync Summary",
        "",
        "| Scene | Foley Cues | M&E LUFS | True Peak | Dialogue Bleed | Status | Sync Tol | Token |",
        "|---:|---:|---:|---:|---:|---|---:|---|",
    ]
    for sc in resolved.scene_specs:
        st_val = sc.me_bleed_status.value if hasattr(sc.me_bleed_status, "value") else str(sc.me_bleed_status)
        lines.append(
            f"| SC{sc.scene_index:02d} ({sc.scene_title}) | {sc.foley_cue_count} | "
            f"{sc.me_lufs_integrated:.1f} LUFS | {sc.me_true_peak_dbtp:.1f} dBTP | "
            f"{sc.dialogue_bleed_floor_dbfs:.1f} dBFS | `{st_val}` | ±{sc.sync_frame_tolerance_frames}f | `{sc.me_token}` |"
        )

    lines.extend([
        "",
        "## DAW Stem Routing Matrix (DIA Excluded from M&E)",
        "",
        "| Track # | Bus Name | Stem Group | Format | Included in M&E | Bus Trim |",
        "|---:|---|---|---|---|---:|",
    ])
    for trk in resolved.tracks:
        lines.append(
            f"| {trk.track_index} | `{trk.track_name}` | `{trk.stem_group}` | {trk.channel_format} | "
            f"`{'YES' if trk.included_in_me else 'NO (EXCLUDED)'}` | {trk.bus_trim_db:+.1f} dB |"
        )
    lines.append("")

    dest = out_path / "me_international_qc_report.md"
    dest.write_text("\n".join(lines), encoding="utf-8")
    return dest


def export_foley_me_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterFoleyMeManifest] = None,
) -> Dict[str, Path]:
    """Writes all 4 PM-FEAT-046 Foley Cue Sheet & International M&E Stem deliverables."""
    resolved = _resolve_manifest(bible, manifest)
    return {
        "foley_me_manifest_json": export_foley_me_json(bible, output_dir, manifest=resolved),
        "foley_cue_sheet_csv": export_foley_cue_sheet_csv(bible, output_dir, manifest=resolved),
        "daw_track_sheet_csv": export_daw_track_sheet_csv(bible, output_dir, manifest=resolved),
        "me_international_qc_report_md": export_me_qc_report_md(bible, output_dir, manifest=resolved),
    }


__all__ = [
    "ME_BLEED_CEILING_DBFS",
    "compute_foley_contact_frames",
    "estimate_dialogue_bleed_isolation_db",
    "compute_me_stem_lufs",
    "format_foley_me_token",
    "compile_foley_me_manifest",
    "synthesize_default_foley_me_manifest",
    "export_foley_me_json",
    "export_foley_cue_sheet_csv",
    "export_daw_track_sheet_csv",
    "export_me_qc_report_md",
    "export_foley_me_bundle",
]
