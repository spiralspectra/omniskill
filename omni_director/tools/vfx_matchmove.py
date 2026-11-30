"""VFX Camera Matchmove, Brown-Conrady Lens-Grid Distortion & Rolling-Shutter Telemetry (PM-FEAT-043).

Provides deterministic optical lens-grid calibration (Brown-Conrady radial/tangential
distortion models and even-aligned overscan padding), rolling-shutter skew physics,
sub-pixel reprojection RMSE gating (<= 0.65 px), 8-column Nuke/3DEqualizer .chan camera
solve exports, lens distortion CSV tables, and ST-Map distortion reports.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    BrownConradyCoeffSpec,
    LensDistortionModelEnum,
    MasterMatchmoveManifest,
    MasterProductionBible,
    MatchmoveFiducialTrackSpec,
    MatchmoveSolveStatusEnum,
    SceneMatchmoveSolveSpec,
    ScenePromptSpec,
    ShutterReadoutTypeEnum,
)
from omni_director.tools.optical_lens import (
    SENSOR_DIMENSIONS_MM,
    calculate_sensor_fov,
    get_sensor_dimensions,
)

SUBPIXEL_RMSE_GATE_PX = 0.65
MARGINAL_RS_RMSE_CEILING_PX = 1.15

_FALLBACK_DOMAIN_MATCHMOVE_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "shutter_type": "global_shutter",
        "sensor_readout_ms": 0.5,
        "pan_angular_vel_dps": 42.0,
        "witness_fiducial_count": 24,
        "nodal_offset_mm": 18.0,
        "target_max_rmse_px": 0.45,
        "default_focal_length_mm": 35.0,
        "default_sensor_format": "full_frame_35mm",
    },
    "culinary_asmr": {
        "shutter_type": "rolling_electronic",
        "sensor_readout_ms": 6.5,
        "pan_angular_vel_dps": 4.5,
        "witness_fiducial_count": 16,
        "nodal_offset_mm": 4.0,
        "target_max_rmse_px": 0.35,
        "default_focal_length_mm": 85.0,
        "default_sensor_format": "full_frame_35mm",
    },
    "luxury_fashion": {
        "shutter_type": "rolling_electronic",
        "sensor_readout_ms": 7.4,
        "pan_angular_vel_dps": 14.0,
        "witness_fiducial_count": 18,
        "nodal_offset_mm": 12.0,
        "target_max_rmse_px": 0.40,
        "default_focal_length_mm": 50.0,
        "default_sensor_format": "full_frame_35mm",
    },
    "kinetic_action": {
        "shutter_type": "global_shutter",
        "sensor_readout_ms": 0.8,
        "pan_angular_vel_dps": 58.0,
        "witness_fiducial_count": 28,
        "nodal_offset_mm": 15.0,
        "target_max_rmse_px": 0.50,
        "default_focal_length_mm": 28.0,
        "default_sensor_format": "super_35",
    },
    "tech_hardware": {
        "shutter_type": "global_shutter",
        "sensor_readout_ms": 0.5,
        "pan_angular_vel_dps": 6.0,
        "witness_fiducial_count": 20,
        "nodal_offset_mm": 2.5,
        "target_max_rmse_px": 0.25,
        "default_focal_length_mm": 65.0,
        "default_sensor_format": "full_frame_35mm",
    },
    "architectural_sanctuary": {
        "shutter_type": "rolling_electronic",
        "sensor_readout_ms": 7.8,
        "pan_angular_vel_dps": 3.5,
        "witness_fiducial_count": 18,
        "nodal_offset_mm": 8.0,
        "target_max_rmse_px": 0.30,
        "default_focal_length_mm": 24.0,
        "default_sensor_format": "full_frame_35mm",
    },
}


def _round_up_even(value: float, minimum: int) -> int:
    """Rounds a pixel dimension up to the nearest even integer >= minimum."""
    iv = max(int(minimum), int(math.ceil(value)))
    return iv if iv % 2 == 0 else iv + 1


def _resolve_domain_matchmove_profile(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = str(getattr(bible, "domain_archetype", "") or "architectural_sanctuary").strip().lower()
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        raw_arch = str(bible.domain_archetype.value).strip().lower()

    base = dict(
        _FALLBACK_DOMAIN_MATCHMOVE_PROFILES.get(
            raw_arch, _FALLBACK_DOMAIN_MATCHMOVE_PROFILES["architectural_sanctuary"]
        )
    )
    if domain_profile:
        base.update(domain_profile)
        return base

    try:
        from omni_director.presets import get_domain_matchmove_profile  # type: ignore

        resolved = get_domain_matchmove_profile(raw_arch)
        if isinstance(resolved, dict) and resolved:
            base.update(resolved)
    except (ImportError, AttributeError):
        pass
    return base


def _resolve_shutter_type(raw_shutter: Any, sensor_readout_ms: float) -> ShutterReadoutTypeEnum:
    if isinstance(raw_shutter, ShutterReadoutTypeEnum):
        return raw_shutter
    key = str(raw_shutter or "").strip().lower()
    if sensor_readout_ms <= 0.0 or "global" in key:
        return ShutterReadoutTypeEnum.GLOBAL_SHUTTER
    if "fast" in key or sensor_readout_ms <= 4.5:
        return ShutterReadoutTypeEnum.FAST_CMOS_3MS
    if "high" in key or sensor_readout_ms > 9.0:
        return ShutterReadoutTypeEnum.HIGH_SKEW_11MS
    return ShutterReadoutTypeEnum.STANDARD_CMOS_7MS


def _parse_scene_duration_sec(
    scene: ScenePromptSpec,
    scene_idx: int,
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


def _infer_scene_pan_vel_dps(
    scene: ScenePromptSpec,
    bible: MasterProductionBible,
    default_pan_dps: float,
) -> float:
    moco = (
        getattr(scene, "moco_rig", None)
        or (getattr(scene.craft_camera, "moco_rig", None) if getattr(scene, "craft_camera", None) else None)
        or getattr(bible, "master_moco_rig", None)
    )
    if moco is not None and getattr(moco, "waypoints", None) and len(moco.waypoints) >= 2:
        wps = sorted(moco.waypoints, key=lambda w: float(w.timecode_sec))
        max_rate = 0.0
        for i in range(1, len(wps)):
            dt = max(0.05, float(wps[i].timecode_sec) - float(wps[i - 1].timecode_sec))
            dyaw = abs(float(wps[i].yaw_deg) - float(wps[i - 1].yaw_deg))
            max_rate = max(max_rate, dyaw / dt)
        if max_rate > 0.0:
            return round(max_rate, 2)

    cam = getattr(scene, "craft_camera", None)
    route_text = f"{getattr(cam, 'rig_type', '')} {getattr(cam, 'route', '')}".lower() if cam else ""
    if "whip" in route_text:
        return max(default_pan_dps, 65.0)
    if any(tok in route_text for tok in ("locked", "static", "tripod lock", "still")):
        return min(default_pan_dps, 1.5)
    if any(tok in route_text for tok in ("slow", "drift", "breathe", "hover")):
        return min(default_pan_dps, 6.0)
    if any(tok in route_text for tok in ("chase", "tracking", "sprint", "rapid", "orbit")):
        return max(default_pan_dps, 28.0)
    return round(float(default_pan_dps), 2)


def compute_brown_conrady_coeffs(
    focal_length_mm: float,
    sensor_format: str = "full_frame_35mm",
    anamorphic_squeeze: float = 1.0,
    base_width_px: int = 3840,
    base_height_px: int = 2160,
) -> Tuple[LensDistortionModelEnum, BrownConradyCoeffSpec]:
    """Computes Brown-Conrady distortion coefficients and even-aligned overscan padding."""
    focal = max(8.0, float(focal_length_mm))
    squeeze = max(1.0, float(anamorphic_squeeze))
    base_w = max(320, int(base_width_px))
    base_h = max(240, int(base_height_px))

    if squeeze >= 1.33:
        model = LensDistortionModelEnum.ANAMORPHIC_2X_MUMPS
        k1 = round(-0.048 * ((40.0 / max(18.0, focal)) ** 0.5), 6)
        k2 = round(0.011, 6)
        k3 = round(-0.0018, 6)
        p1 = 0.0003
        p2 = -0.0002
    elif focal <= 24.0:
        model = LensDistortionModelEnum.ULTRA_WIDE_BARREL
        k1 = round(-0.068 * ((24.0 / focal) ** 0.75), 6)
        k2 = round(0.015 * ((24.0 / focal) ** 0.4), 6)
        k3 = round(-0.0025, 6)
        p1 = 0.0002
        p2 = -0.0001
    elif focal >= 85.0:
        model = LensDistortionModelEnum.TELEPHOTO_PINCUSHION
        k1 = round(0.018 * ((focal / 85.0) ** 0.45), 6)
        k2 = round(0.003, 6)
        k3 = round(0.0004, 6)
        p1 = 0.0001
        p2 = 0.0001
    else:
        model = LensDistortionModelEnum.BROWN_CONRADY_SPHERICAL
        k1 = round(-0.022 * ((35.0 / focal) ** 0.85), 6)
        k2 = round(0.004 * ((35.0 / focal) ** 0.4), 6)
        k3 = round(-0.0005, 6)
        p1 = 0.0001
        p2 = -0.0001

    # Validate sensor format resolution via optical_lens
    _w_mm, _h_mm = get_sensor_dimensions(sensor_format)
    _ = SENSOR_DIMENSIONS_MM  # Keep explicit reference for sensor gate dictionary

    # Evaluate normalized corner radius r = 1.0
    radial_delta = abs(k1 + k2 + k3)
    tangential_delta = math.hypot(3.0 * p1, 3.0 * p2)
    squeeze_factor = 1.0 + (squeeze - 1.0) * 0.25
    corner_distortion_pct = round((radial_delta * squeeze_factor + tangential_delta) * 100.0, 3)

    half_diag_px = 0.5 * math.hypot(base_w, base_h)
    max_corner_warp_px = round((corner_distortion_pct / 100.0) * half_diag_px, 2)
    overscan_pad_pct = round(
        max(2.0, corner_distortion_pct * 1.25 + (1.5 if squeeze >= 1.33 else 0.5)),
        2,
    )
    pad_scale = 1.0 + (overscan_pad_pct / 100.0)
    overscan_width_px = _round_up_even(base_w * pad_scale, base_w)
    overscan_height_px = _round_up_even(base_h * pad_scale, base_h)
    breathing_delta = round(1.8 * (50.0 / focal) if focal < 85.0 else 0.6, 2)

    coeffs = BrownConradyCoeffSpec(
        k1=k1,
        k2=k2,
        k3=k3,
        p1=p1,
        p2=p2,
        principal_point_x_norm=0.5,
        principal_point_y_norm=0.5,
        corner_distortion_pct=corner_distortion_pct,
        max_corner_warp_px=max_corner_warp_px,
        overscan_pad_pct=overscan_pad_pct,
        overscan_width_px=overscan_width_px,
        overscan_height_px=overscan_height_px,
        focus_breathing_fov_delta_pct=breathing_delta,
        edge_anamorphic_squeeze=round(squeeze, 3),
    )
    return model, coeffs


def compute_rolling_shutter_skew_px(
    sensor_readout_ms: float,
    pan_angular_vel_dps: float,
    h_fov_deg: float,
    frame_width_px: int = 3840,
) -> float:
    """Computes horizontal rolling-shutter shear skew in pixels."""
    readout = max(0.0, float(sensor_readout_ms))
    pan_vel = abs(float(pan_angular_vel_dps))
    skew = (readout / 1000.0) * (pan_vel / max(1.0, float(h_fov_deg))) * float(frame_width_px)
    return round(skew, 3)


def evaluate_matchmove_rmse(
    corner_distortion_pct: float,
    rolling_shutter_skew_px: float,
    witness_fiducial_count: int,
    pan_angular_vel_dps: float = 0.0,
) -> Tuple[float, MatchmoveSolveStatusEnum]:
    """Evaluates 3D bundle reprojection RMSE (px) against the 0.65px sub-pixel gate."""
    base_noise = 0.14
    distortion_residual = 0.018 * max(0.0, float(corner_distortion_pct))
    rs_skew = max(0.0, float(rolling_shutter_skew_px))
    rs_uncertainty = 0.014 * rs_skew
    pan_blur = 0.0012 * abs(float(pan_angular_vel_dps))
    fid_count = max(0, int(witness_fiducial_count))
    fiducial_penalty = max(0.0, (18 - fid_count) * 0.025) + (0.45 if fid_count < 8 else 0.0)

    rmse = round(base_noise + distortion_residual + rs_uncertainty + pan_blur + fiducial_penalty, 3)
    if rmse <= SUBPIXEL_RMSE_GATE_PX:
        status = MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL
    elif rmse <= MARGINAL_RS_RMSE_CEILING_PX and rs_skew > 0.0:
        status = MatchmoveSolveStatusEnum.MARGINAL_ROLLING_SHUTTER
    else:
        status = MatchmoveSolveStatusEnum.RECALIBRATE_LENS_GRID
    return rmse, status


def format_vfx_matchmove_token(solve_spec: SceneMatchmoveSolveSpec) -> str:
    """Formats the machine telemetry token for PM-FEAT-043 VFX camera matchmove."""
    status_val = (
        solve_spec.solve_status.value
        if hasattr(solve_spec.solve_status, "value")
        else str(solve_spec.solve_status)
    )
    return (
        f"[VFX-MATCHMOVE: SC{solve_spec.scene_index:02d} | "
        f"{solve_spec.focal_length_mm:g}mm | "
        f"k1={solve_spec.distortion_coeffs.k1:+.4f} | "
        f"overscan={solve_spec.distortion_coeffs.overscan_pad_pct:.1f}% | "
        f"rs_skew={solve_spec.rolling_shutter_skew_px:.2f}px | "
        f"rmse={solve_spec.reprojection_rmse_px:.2f}px | "
        f"status={status_val}]"
    )


def _build_fiducial_tracks(
    scene_index: int,
    witness_count: int,
    rmse_px: float,
) -> List[MatchmoveFiducialTrackSpec]:
    anchors = [
        ("FG_LEFT_CORNER", [-2.2, 0.4, -1.8]),
        ("FG_RIGHT_CORNER", [2.2, 0.4, -1.8]),
        ("MID_HERO_BASE", [0.0, 0.0, 0.0]),
        ("MID_LEFT_TRUSS", [-3.0, 2.5, 1.4]),
        ("MID_RIGHT_TRUSS", [3.0, 2.5, 1.4]),
        ("BG_HORIZON_CENTER", [0.0, 2.2, 5.5]),
        ("BG_LEFT_GRID", [-4.5, 3.0, 6.0]),
        ("BG_RIGHT_GRID", [4.5, 3.0, 6.0]),
    ]
    count = max(3, min(len(anchors), witness_count))
    tracks: List[MatchmoveFiducialTrackSpec] = []
    for idx in range(count):
        label, pos = anchors[idx]
        err = round(max(0.08, rmse_px * (0.78 + 0.06 * (idx % 4))), 3)
        tracks.append(
            MatchmoveFiducialTrackSpec(
                fiducial_id=f"FID_SC{scene_index:02d}_{idx + 1:02d}",
                label=label,
                world_pos_m=list(pos),
                reprojection_error_px=err,
                tracked_frames_pct=100.0 if err <= SUBPIXEL_RMSE_GATE_PX else 92.5,
            )
        )
    return tracks


def compile_matchmove_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: float = 24.0,
) -> MasterMatchmoveManifest:
    """Compiles a MasterMatchmoveManifest across all scenes in the ProductionBible (PM-FEAT-043)."""
    profile = _resolve_domain_matchmove_profile(bible, domain_profile)
    base_w = 3840
    base_h = 2160
    master_lens = getattr(bible, "master_lens_package", None)

    readout_ms = float(profile.get("sensor_readout_ms", 4.0) or 0.0)
    shutter_type = _resolve_shutter_type(profile.get("shutter_type"), readout_ms)
    if shutter_type == ShutterReadoutTypeEnum.GLOBAL_SHUTTER and profile.get("sensor_readout_ms") is None:
        readout_ms = 0.0

    default_pan_dps = float(profile.get("pan_angular_vel_dps", 12.0) or 12.0)
    default_fiducials = int(profile.get("witness_fiducial_count", 18) or 18)
    nodal_offset_mm = float(profile.get("nodal_offset_mm", 8.0) or 8.0)
    default_focal = float(profile.get("default_focal_length_mm", 35.0) or 35.0)
    default_sensor = str(profile.get("default_sensor_format", "full_frame_35mm"))

    scene_solves: List[SceneMatchmoveSolveSpec] = []
    for idx, scene in enumerate(bible.scenes, start=1):
        sc_idx = int(getattr(scene, "scene_index", idx) or idx)
        sc_title = str(getattr(scene, "scene_title", f"Scene {sc_idx}") or f"Scene {sc_idx}")

        lens = (
            getattr(scene, "optical_lens", None)
            or (getattr(scene.craft_camera, "optical_lens", None) if getattr(scene, "craft_camera", None) else None)
            or master_lens
        )
        if lens is not None:
            focal_mm = float(getattr(lens, "focal_length_mm", default_focal) or default_focal)
            raw_sensor = getattr(lens, "sensor_format", default_sensor)
            sensor_fmt = str(getattr(raw_sensor, "value", raw_sensor) or default_sensor)
            squeeze = float(getattr(lens, "anamorphic_squeeze", 1.0) or 1.0)
        else:
            cam = getattr(scene, "craft_camera", None)
            focal_mm = float(getattr(cam, "focal_length_mm", default_focal) or default_focal) if cam else default_focal
            sensor_fmt = default_sensor
            squeeze = 1.0

        model, coeffs = compute_brown_conrady_coeffs(
            focal_length_mm=focal_mm,
            sensor_format=sensor_fmt,
            anamorphic_squeeze=squeeze,
            base_width_px=base_w,
            base_height_px=base_h,
        )
        h_fov_deg, _v_fov_deg = calculate_sensor_fov(sensor_fmt, int(round(focal_mm)), squeeze)
        pan_dps = _infer_scene_pan_vel_dps(scene, bible, default_pan_dps)
        effective_readout_ms = 0.0 if shutter_type == ShutterReadoutTypeEnum.GLOBAL_SHUTTER else readout_ms
        rs_skew_px = compute_rolling_shutter_skew_px(
            sensor_readout_ms=effective_readout_ms,
            pan_angular_vel_dps=pan_dps,
            h_fov_deg=h_fov_deg,
            frame_width_px=base_w,
        )
        rmse_px, status = evaluate_matchmove_rmse(
            corner_distortion_pct=coeffs.corner_distortion_pct,
            rolling_shutter_skew_px=rs_skew_px,
            witness_fiducial_count=default_fiducials,
            pan_angular_vel_dps=pan_dps,
        )
        fid_tracks = _build_fiducial_tracks(sc_idx, default_fiducials, rmse_px)
        stmap_seed = f"SC{sc_idx:02d}:{focal_mm}:{coeffs.k1}:{coeffs.overscan_width_px}x{coeffs.overscan_height_px}"
        stmap_hash = hashlib.sha256(stmap_seed.encode("utf-8")).hexdigest()[:16]

        scene_solves.append(
            SceneMatchmoveSolveSpec(
                scene_index=sc_idx,
                scene_title=sc_title,
                focal_length_mm=round(focal_mm, 2),
                sensor_format=sensor_fmt,
                distortion_model=model,
                distortion_coeffs=coeffs,
                shutter_type=shutter_type,
                sensor_readout_ms=round(effective_readout_ms, 2),
                pan_angular_vel_dps=pan_dps,
                rolling_shutter_skew_px=rs_skew_px,
                nodal_offset_mm=round(nodal_offset_mm, 2),
                witness_fiducial_count=default_fiducials,
                fiducial_tracks=fid_tracks,
                reprojection_rmse_px=rmse_px,
                solve_status=status,
                nuke_camera_chan_filename="camera_track_solve.chan",
                stmap_uv_hash=stmap_hash,
            )
        )

    max_rmse = round(max((s.reprojection_rmse_px for s in scene_solves), default=0.0), 3)
    mean_overscan = round(
        sum(s.distortion_coeffs.overscan_pad_pct for s in scene_solves) / max(1, len(scene_solves)),
        2,
    )
    subpixel_pass_count = sum(
        1 for s in scene_solves if s.solve_status == MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL
    )
    flagged_indices = [
        s.scene_index
        for s in scene_solves
        if s.solve_status != MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL
    ]
    title = str(getattr(bible, "project_title", "Omni Production") or "Omni Production")
    slug = re.sub(r"[^A-Za-z0-9]+", "", title).upper()[:10] or "OMNI"

    return MasterMatchmoveManifest(
        project_title=title,
        solve_engine_version="2.22.0",
        fps=float(fps),
        base_resolution_px=f"{base_w}x{base_h}",
        max_reprojection_rmse_px=max_rmse,
        mean_overscan_pad_pct=mean_overscan,
        subpixel_pass_count=subpixel_pass_count,
        flagged_scene_indices=flagged_indices,
        lens_grid_slate_code=f"GRID-{slug}-{len(scene_solves):02d}SC",
        scene_solves=scene_solves,
    )


def synthesize_default_matchmove_manifest(
    bible: MasterProductionBible,
    fps: float = 24.0,
) -> MasterMatchmoveManifest:
    """Synthesizes default VFX Matchmove & Lens Distortion manifest for a ProductionBible."""
    return compile_matchmove_manifest(bible, fps=fps)


def _resolve_manifest(
    manifest_or_bible: Union[MasterMatchmoveManifest, MasterProductionBible],
    fps: float = 24.0,
) -> Tuple[MasterMatchmoveManifest, Optional[MasterProductionBible]]:
    if isinstance(manifest_or_bible, MasterMatchmoveManifest):
        return manifest_or_bible, None
    existing = getattr(manifest_or_bible, "master_matchmove", None)
    if isinstance(existing, MasterMatchmoveManifest) and existing.scene_solves:
        return existing, manifest_or_bible
    return compile_matchmove_manifest(manifest_or_bible, fps=fps), manifest_or_bible


def export_matchmove_json(
    manifest_or_bible: Union[MasterMatchmoveManifest, MasterProductionBible],
    fps: float = 24.0,
) -> str:
    """Serializes MasterMatchmoveManifest to formatted JSON."""
    manifest, _ = _resolve_manifest(manifest_or_bible, fps=fps)
    return manifest.model_dump_json(indent=2)


def export_camera_solve_chan(
    manifest_or_bible: Union[MasterMatchmoveManifest, MasterProductionBible],
    fps: float = 24.0,
) -> str:
    """Exports an 8-column Nuke/3DEqualizer .chan camera solve (frame tx ty tz rx ry rz vfov).

    Exact row count equals the sum of round(dur * fps) across all scenes in the bible/manifest.
    """
    manifest, bible = _resolve_manifest(manifest_or_bible, fps=fps)
    solves_by_idx = {s.scene_index: s for s in manifest.scene_solves}
    lines: List[str] = []
    global_frame = 1

    if bible is not None:
        total_scenes = max(1, len(bible.scenes))
        total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
        for idx, scene in enumerate(bible.scenes, start=1):
            sc_idx = int(getattr(scene, "scene_index", idx) or idx)
            solve = solves_by_idx.get(sc_idx)
            dur = _parse_scene_duration_sec(scene, idx, total_scenes, total_runtime)
            n_frames = max(1, int(round(dur * fps)))

            focal_mm = solve.focal_length_mm if solve else 35.0
            sensor_fmt = solve.sensor_format if solve else "full_frame_35mm"
            squeeze = solve.distortion_coeffs.edge_anamorphic_squeeze if solve else 1.0
            _, vfov = calculate_sensor_fov(sensor_fmt, int(round(focal_mm)), squeeze)
            pan_dps = solve.pan_angular_vel_dps if solve else 6.0

            moco = (
                getattr(scene, "moco_rig", None)
                or (getattr(scene.craft_camera, "moco_rig", None) if getattr(scene, "craft_camera", None) else None)
                or getattr(bible, "master_moco_rig", None)
            )
            wps = sorted(moco.waypoints, key=lambda w: float(w.timecode_sec)) if (moco and getattr(moco, "waypoints", None)) else []

            for f_local in range(n_frames):
                t_norm = f_local / max(1, n_frames - 1) if n_frames > 1 else 0.0
                if len(wps) >= 2:
                    t_sec = t_norm * dur
                    t_max = max(0.01, float(wps[-1].timecode_sec))
                    t_scaled = (t_sec / max(0.01, dur)) * t_max
                    w0, w1 = wps[0], wps[-1]
                    for j in range(1, len(wps)):
                        if float(wps[j].timecode_sec) >= t_scaled:
                            w0, w1 = wps[j - 1], wps[j]
                            break
                    seg_dt = max(1e-4, float(w1.timecode_sec) - float(w0.timecode_sec))
                    alpha = max(0.0, min(1.0, (t_scaled - float(w0.timecode_sec)) / seg_dt))
                    tx = float(w0.x_meters) + (float(w1.x_meters) - float(w0.x_meters)) * alpha
                    ty = float(w0.z_meters) + (float(w1.z_meters) - float(w0.z_meters)) * alpha
                    tz = -(float(w0.y_meters) + (float(w1.y_meters) - float(w0.y_meters)) * alpha)
                    rx = float(w0.pitch_deg) + (float(w1.pitch_deg) - float(w0.pitch_deg)) * alpha
                    ry = float(w0.yaw_deg) + (float(w1.yaw_deg) - float(w0.yaw_deg)) * alpha
                    rz = float(w0.roll_deg) + (float(w1.roll_deg) - float(w0.roll_deg)) * alpha
                else:
                    pan_span = min(45.0, pan_dps * dur * 0.35)
                    tx = round(-0.6 + 1.2 * t_norm, 4)
                    ty = 1.55
                    tz = round(-3.5 + 0.4 * t_norm, 4)
                    rx = round(-2.0 + 1.5 * math.sin(math.pi * t_norm), 4)
                    ry = round(-0.5 * pan_span + pan_span * t_norm, 4)
                    rz = 0.0

                lines.append(
                    f"{global_frame} {tx:.4f} {ty:.4f} {tz:.4f} {rx:.4f} {ry:.4f} {rz:.4f} {vfov:.4f}"
                )
                global_frame += 1
    else:
        for solve in manifest.scene_solves:
            dur = 8.0
            n_frames = max(1, int(round(dur * fps)))
            _, vfov = calculate_sensor_fov(solve.sensor_format, int(round(solve.focal_length_mm)), solve.distortion_coeffs.edge_anamorphic_squeeze)
            pan_span = min(45.0, solve.pan_angular_vel_dps * dur * 0.35)
            for f_local in range(n_frames):
                t_norm = f_local / max(1, n_frames - 1) if n_frames > 1 else 0.0
                tx = -0.6 + 1.2 * t_norm
                ty = 1.55
                tz = -3.5 + 0.4 * t_norm
                rx = -2.0 + 1.5 * math.sin(math.pi * t_norm)
                ry = -0.5 * pan_span + pan_span * t_norm
                rz = 0.0
                lines.append(
                    f"{global_frame} {tx:.4f} {ty:.4f} {tz:.4f} {rx:.4f} {ry:.4f} {rz:.4f} {vfov:.4f}"
                )
                global_frame += 1

    return ("\n".join(lines) + "\n") if lines else ""


def export_lens_distortion_csv(
    manifest_or_bible: Union[MasterMatchmoveManifest, MasterProductionBible],
    fps: float = 24.0,
) -> str:
    """Exports per-scene Brown-Conrady distortion, overscan, rolling-shutter, and RMSE CSV."""
    manifest, _ = _resolve_manifest(manifest_or_bible, fps=fps)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "scene_index",
        "scene_title",
        "distortion_model",
        "focal_length_mm",
        "sensor_format",
        "anamorphic_squeeze",
        "k1",
        "k2",
        "k3",
        "p1",
        "p2",
        "corner_distortion_pct",
        "max_corner_warp_px",
        "overscan_pad_pct",
        "overscan_width_px",
        "overscan_height_px",
        "shutter_type",
        "sensor_readout_ms",
        "pan_angular_vel_dps",
        "rolling_shutter_skew_px",
        "nodal_offset_mm",
        "witness_fiducial_count",
        "reprojection_rmse_px",
        "solve_status",
        "stmap_uv_hash",
        "vfx_matchmove_token",
    ])
    for s in manifest.scene_solves:
        c = s.distortion_coeffs
        writer.writerow([
            s.scene_index,
            s.scene_title,
            s.distortion_model.value if hasattr(s.distortion_model, "value") else str(s.distortion_model),
            s.focal_length_mm,
            s.sensor_format,
            c.edge_anamorphic_squeeze,
            c.k1,
            c.k2,
            c.k3,
            c.p1,
            c.p2,
            c.corner_distortion_pct,
            c.max_corner_warp_px,
            c.overscan_pad_pct,
            c.overscan_width_px,
            c.overscan_height_px,
            s.shutter_type.value if hasattr(s.shutter_type, "value") else str(s.shutter_type),
            s.sensor_readout_ms,
            s.pan_angular_vel_dps,
            s.rolling_shutter_skew_px,
            s.nodal_offset_mm,
            s.witness_fiducial_count,
            s.reprojection_rmse_px,
            s.solve_status.value if hasattr(s.solve_status, "value") else str(s.solve_status),
            s.stmap_uv_hash,
            format_vfx_matchmove_token(s),
        ])
    return buf.getvalue()


def export_lens_grid_report_md(
    manifest_or_bible: Union[MasterMatchmoveManifest, MasterProductionBible],
    fps: float = 24.0,
) -> str:
    """Exports Markdown ST-Map lens-grid calibration & matchmove solve QC report."""
    manifest, _ = _resolve_manifest(manifest_or_bible, fps=fps)
    gate_passed = len(manifest.flagged_scene_indices) == 0 and manifest.max_reprojection_rmse_px <= SUBPIXEL_RMSE_GATE_PX
    lines: List[str] = [
        f"# VFX Matchmove, Brown-Conrady Lens Grid & ST-Map Report — {manifest.project_title}",
        "",
        f"- **Solve Engine**: `OmniMatchmove v{manifest.solve_engine_version}` @ `{manifest.fps} fps` (`{manifest.base_resolution_px}`)",
        f"- **Lens Grid Slate Code**: `{manifest.lens_grid_slate_code}`",
        f"- **Sub-Pixel RMSE Gate (`<= {SUBPIXEL_RMSE_GATE_PX:.2f} px`)**: `{'PASSED' if gate_passed else 'FLAGGED'}`",
        f"- **Max Reprojection RMSE**: `{manifest.max_reprojection_rmse_px:.3f} px`",
        f"- **Mean Overscan Padding**: `{manifest.mean_overscan_pad_pct:.2f}%`",
        f"- **Sub-Pixel Pass Count**: `{manifest.subpixel_pass_count}/{len(manifest.scene_solves)}`",
        f"- **Flagged Scenes**: `{manifest.flagged_scene_indices or 'None'}`",
        "",
        "## Per-Scene Brown-Conrady Calibration & Rolling-Shutter Telemetry",
        "",
        "| Scene | Lens / Model | k1 / k2 / k3 | Corner Warp | Overscan Canvas | RS Skew | Fiducials | RMSE | Status |",
        "|---:|---|---|---:|---|---:|---:|---:|---|",
    ]
    for s in manifest.scene_solves:
        c = s.distortion_coeffs
        model_val = s.distortion_model.value if hasattr(s.distortion_model, "value") else str(s.distortion_model)
        status_val = s.solve_status.value if hasattr(s.solve_status, "value") else str(s.solve_status)
        lines.append(
            f"| SC{s.scene_index:02d} | {s.focal_length_mm:g}mm (`{model_val}`) | "
            f"`{c.k1:+.4f}` / `{c.k2:+.4f}` / `{c.k3:+.4f}` | "
            f"{c.max_corner_warp_px:.1f} px ({c.corner_distortion_pct:.2f}%) | "
            f"`{c.overscan_width_px}x{c.overscan_height_px}` (+{c.overscan_pad_pct:.1f}%) | "
            f"{s.rolling_shutter_skew_px:.2f} px | {s.witness_fiducial_count} | "
            f"{s.reprojection_rmse_px:.3f} px | `{status_val}` |"
        )
    lines.extend([
        "",
        "## Nuke / 3DEqualizer Camera Solve & ST-Map Integration",
        "",
        "- **8-Column Camera Solve**: `camera_track_solve.chan` (`frame tx ty tz rx ry rz vfov`)",
        "- **Distortion Coefficients Table**: `lens_distortion_table.csv` (even-aligned ST-Map overscan dimensions)",
        "- **JSON Manifest**: `vfx_matchmove_manifest.json`",
        "",
    ])
    return "\n".join(lines)


def export_vfx_matchmove_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    fps: float = 24.0,
) -> Dict[str, Path]:
    """Writes all 4 PM-FEAT-043 VFX matchmove & lens distortion deliverables."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    existing = getattr(bible, "master_matchmove", None)
    if isinstance(existing, MasterMatchmoveManifest) and existing.scene_solves and abs(float(existing.fps) - float(fps)) < 1e-6:
        manifest = existing
    else:
        manifest = compile_matchmove_manifest(bible, fps=fps)

    json_path = out_path / "vfx_matchmove_manifest.json"
    chan_path = out_path / "camera_track_solve.chan"
    csv_path = out_path / "lens_distortion_table.csv"
    md_path = out_path / "lens_grid_stmap_report.md"

    json_path.write_text(export_matchmove_json(manifest, fps=fps), encoding="utf-8")
    chan_path.write_text(export_camera_solve_chan(bible, fps=fps), encoding="utf-8")
    csv_path.write_text(export_lens_distortion_csv(manifest, fps=fps), encoding="utf-8")
    md_path.write_text(export_lens_grid_report_md(manifest, fps=fps), encoding="utf-8")

    return {
        "vfx_matchmove_manifest_json": json_path,
        "camera_track_solve_chan": chan_path,
        "lens_distortion_table_csv": csv_path,
        "lens_grid_stmap_report_md": md_path,
    }


__all__ = [
    "SUBPIXEL_RMSE_GATE_PX",
    "MARGINAL_RS_RMSE_CEILING_PX",
    "compute_brown_conrady_coeffs",
    "compute_rolling_shutter_skew_px",
    "evaluate_matchmove_rmse",
    "compile_matchmove_manifest",
    "synthesize_default_matchmove_manifest",
    "format_vfx_matchmove_token",
    "export_matchmove_json",
    "export_camera_solve_chan",
    "export_lens_distortion_csv",
    "export_lens_grid_report_md",
    "export_vfx_matchmove_bundle",
]
