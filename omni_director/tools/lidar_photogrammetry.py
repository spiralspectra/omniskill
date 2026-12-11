"""PM-FEAT-066: Volumetric LiDAR Scanning, Photogrammetry & Digital Double Acquisition Engine.

Deterministic terrestrial/UAV LiDAR point-cloud density modeling, cross-polarized
photogrammetry specular suppression & overlap QA (>= 75% forward/side), Mode A vs Mode B
corridor RMSE bounds (<= 2.0mm continuous / <= 3.5mm montage), 4D LightStage digital double
capture with C2PA/likeness consent enforcement, and VFX matchmove/OpenUSD alignment.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    DigitalDoubleSpec,
    LidarPulseSpec,
    MasterProductionBible,
    MasterVolumetricScanManifest,
    PhotogrammetryOverlapSpec,
    ScanModalityEnum,
    SceneVolumetricScanSpec,
    StorytellingMode,
    VolumetricScanStatusEnum,
)

MIN_LIDAR_DENSITY_M2 = 5000.0
MIN_OVERLAP_PCT = 75.0
CRITICAL_OVERLAP_FLOOR_PCT = 60.0
MAX_RMSE_MODE_A_MM = 3.5
MAX_RMSE_MODE_B_MM = 2.0
MIN_SPECULAR_SUPPRESSION_PCT = 90.0


def _safe_finite_float(value: Any, default: float = 0.0) -> Tuple[float, bool]:
    """Fail-closed finite float parser returning (sanitized_value, is_valid)."""
    try:
        if isinstance(value, bool):
            return default, False
        f = float(value)
        if math.isfinite(f):
            return f, True
    except (ValueError, TypeError):
        pass
    return default, False


def _csv_safe(value: Any) -> str:
    """Neutralizes CSV formula injection including leading whitespace, tabs, and CR."""
    if value is None:
        return ""
    raw = str(value)
    stripped = raw.lstrip(" \t\r\n")
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r")):
        return f"'{raw}"
    return raw


def _resolve_domain_str(bible: MasterProductionBible) -> str:
    domain = getattr(bible, "domain_archetype", None) or "tech_hardware"
    return domain.value if hasattr(domain, "value") else str(domain)


def _is_mode_b(bible: MasterProductionBible) -> bool:
    mode = getattr(bible, "storytelling_mode", None)
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    mode_str = mode.value if hasattr(mode, "value") else str(mode or "A")
    return "B" in mode_str.upper() or "CONTINUOUS" in mode_str.upper()


def compute_point_cloud_density_m2(
    laser_pulse_rate_hz: float,
    scan_duration_s: float,
    scan_area_m2: float,
    surface_reflectivity_albedo: float,
) -> float:
    """Computes effective terrestrial LiDAR point-cloud density (points / m^2).

    Fail-closed on NaN, ±Inf, non-positive pulse/duration/area, or albedo outside [0, 1].
    """
    rate, ok_r = _safe_finite_float(laser_pulse_rate_hz, 0.0)
    dur, ok_d = _safe_finite_float(scan_duration_s, 0.0)
    area, ok_a = _safe_finite_float(scan_area_m2, 0.0)
    albedo, ok_al = _safe_finite_float(surface_reflectivity_albedo, -1.0)

    if not (ok_r and ok_d and ok_a and ok_al):
        return 0.0
    if rate <= 0.0 or dur <= 0.0 or area <= 0.0 or albedo < 0.0 or albedo > 1.0:
        return 0.0

    density = (rate * dur / area) * albedo
    if not math.isfinite(density) or density < 0.0:
        return 0.0
    return round(density, 2)


def compute_cross_polarized_albedo_purity(
    cross_polarized_enabled: bool,
    surface_reflectivity_albedo: float,
    raw_specular_pct: float = 18.0,
) -> float:
    """Computes specular reflection suppression percentage for pure diffuse albedo extraction."""
    albedo, ok_a = _safe_finite_float(surface_reflectivity_albedo, -1.0)
    raw_spec, ok_s = _safe_finite_float(raw_specular_pct, -1.0)
    if not (ok_a and ok_s) or albedo < 0.0 or albedo > 1.0 or raw_spec < 0.0 or raw_spec > 100.0:
        return 0.0

    if not cross_polarized_enabled:
        return round(max(0.0, min(100.0, 100.0 - raw_spec * 2.2)), 2)

    # Cross-polarized linear polarizers on strobe + lens reject >92% of direct specular reflection
    suppression = 97.5 - (raw_spec * 0.12) - (max(0.0, 0.4 - albedo) * 4.0)
    return round(max(92.0, min(99.5, suppression)), 2)


def evaluate_volumetric_scan_qa(
    scene_spec: SceneVolumetricScanSpec,
    mode_b: bool = False,
    requires_vfx_lidar: bool = False,
) -> Tuple[VolumetricScanStatusEnum, List[str]]:
    """Audits per-scene LiDAR density, photogrammetry overlap, RMSE, albedo & digital double consent."""
    violations: List[str] = []
    status = VolumetricScanStatusEnum.CLEARED

    pulse = scene_spec.lidar_pulse
    photo = scene_spec.photogrammetry

    recomputed_density = compute_point_cloud_density_m2(
        pulse.laser_pulse_rate_hz,
        pulse.scan_duration_s,
        pulse.scan_area_m2,
        pulse.surface_reflectivity_albedo,
    )
    eff_density = min(pulse.point_cloud_density_m2, recomputed_density)

    if eff_density <= 0.0:
        violations.append(
            "CRITICAL: Effective LiDAR point-cloud density collapsed to 0.0 pts/m^2 (invalid pulse/albedo)."
        )
        status = VolumetricScanStatusEnum.REJECTED
    elif eff_density < MIN_LIDAR_DENSITY_M2:
        violations.append(
            f"LiDAR point-cloud density ({eff_density:.1f} pts/m^2) below {MIN_LIDAR_DENSITY_M2:.0f} pts/m^2 floor."
        )
        status = VolumetricScanStatusEnum.REJECTED if requires_vfx_lidar else VolumetricScanStatusEnum.RESCAN_REQUIRED

    if photo.forward_overlap_pct < CRITICAL_OVERLAP_FLOOR_PCT or photo.side_overlap_pct < CRITICAL_OVERLAP_FLOOR_PCT:
        violations.append(
            f"CRITICAL: Photogrammetry overlap ({photo.forward_overlap_pct:.1f}% fwd / {photo.side_overlap_pct:.1f}% side) below 60% failure floor."
        )
        status = VolumetricScanStatusEnum.REJECTED
    elif photo.forward_overlap_pct < MIN_OVERLAP_PCT or photo.side_overlap_pct < MIN_OVERLAP_PCT:
        violations.append(
            f"Photogrammetry overlap ({photo.forward_overlap_pct:.1f}% fwd / {photo.side_overlap_pct:.1f}% side) below 75% reconstruction standard."
        )
        if status != VolumetricScanStatusEnum.REJECTED:
            status = VolumetricScanStatusEnum.RESCAN_REQUIRED

    rmse_limit = MAX_RMSE_MODE_B_MM if mode_b else MAX_RMSE_MODE_A_MM
    if pulse.registration_rmse_mm > rmse_limit + 1e-6:
        violations.append(
            f"LiDAR registration RMSE ({pulse.registration_rmse_mm:.2f}mm) exceeds Mode {'B' if mode_b else 'A'} limit ({rmse_limit:.1f}mm)."
        )
        if pulse.registration_rmse_mm > rmse_limit * 2.0:
            status = VolumetricScanStatusEnum.REJECTED
        elif status != VolumetricScanStatusEnum.REJECTED:
            status = VolumetricScanStatusEnum.RESCAN_REQUIRED

    if photo.cross_polarized_enabled and photo.specular_suppression_pct < MIN_SPECULAR_SUPPRESSION_PCT:
        violations.append(
            f"Cross-polarized specular suppression ({photo.specular_suppression_pct:.1f}%) below {MIN_SPECULAR_SUPPRESSION_PCT:.0f}% albedo threshold."
        )
        if status != VolumetricScanStatusEnum.REJECTED:
            status = VolumetricScanStatusEnum.RESCAN_REQUIRED

    for dd in scene_spec.digital_doubles:
        if not dd.consent_linked:
            violations.append(
                f"CRITICAL: Digital double '{dd.subject_id}' ({dd.subject_name}) lacks C2PA/likeness consent lock."
            )
            status = VolumetricScanStatusEnum.REJECTED

    return status, violations


_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "scan_modality": ScanModalityEnum.TERRESTRIAL_LIDAR_BLK360,
        "scanner_model": "Leica RTC360 LT Terrestrial Laser Scanner",
        "laser_pulse_rate_hz": 2000000.0,
        "scan_duration_s": 90.0,
        "scan_area_m2": 480.0,
        "surface_reflectivity_albedo": 0.62,
        "registration_rmse_mm": 1.4,
        "camera_rig_count": 8,
        "forward_overlap_pct": 84.0,
        "side_overlap_pct": 78.0,
        "cross_polarized_enabled": True,
        "raw_specular_pct": 24.0,
        "ground_sampling_distance_mm": 0.65,
        "include_digital_double": True,
        "dd_subject_name": "Precision Hero Driver Double",
        "dd_rig_cameras": 96,
    },
    "kinetic_action": {
        "scan_modality": ScanModalityEnum.AERIAL_UAV_LIDAR,
        "scanner_model": "Riegl VUX-1UAV + Leica BLK360 Ground Tie",
        "laser_pulse_rate_hz": 1200000.0,
        "scan_duration_s": 110.0,
        "scan_area_m2": 620.0,
        "surface_reflectivity_albedo": 0.58,
        "registration_rmse_mm": 1.6,
        "camera_rig_count": 12,
        "forward_overlap_pct": 85.0,
        "side_overlap_pct": 80.0,
        "cross_polarized_enabled": True,
        "raw_specular_pct": 19.0,
        "ground_sampling_distance_mm": 0.80,
        "include_digital_double": True,
        "dd_subject_name": "Hero Stunt Performer 4D Rig",
        "dd_rig_cameras": 120,
    },
    "luxury_fashion": {
        "scan_modality": ScanModalityEnum.LIGHTSTAGE_4D_DIGITAL_DOUBLE,
        "scanner_model": "Leica BLK360 G2 + Cross-Polarized LightStage Dome",
        "laser_pulse_rate_hz": 680000.0,
        "scan_duration_s": 60.0,
        "scan_area_m2": 180.0,
        "surface_reflectivity_albedo": 0.74,
        "registration_rmse_mm": 1.1,
        "camera_rig_count": 64,
        "forward_overlap_pct": 86.0,
        "side_overlap_pct": 82.0,
        "cross_polarized_enabled": True,
        "raw_specular_pct": 16.0,
        "ground_sampling_distance_mm": 0.35,
        "include_digital_double": True,
        "dd_subject_name": "Couture Principal Talent 4D Double",
        "dd_rig_cameras": 144,
    },
    "culinary_asmr": {
        "scan_modality": ScanModalityEnum.CROSS_POLARIZED_PHOTOGRAMMETRY,
        "scanner_model": "Artec Space Spider + Cross-Polarized Macro Turntable",
        "laser_pulse_rate_hz": 500000.0,
        "scan_duration_s": 45.0,
        "scan_area_m2": 65.0,
        "surface_reflectivity_albedo": 0.68,
        "registration_rmse_mm": 0.7,
        "camera_rig_count": 6,
        "forward_overlap_pct": 88.0,
        "side_overlap_pct": 84.0,
        "cross_polarized_enabled": True,
        "raw_specular_pct": 21.0,
        "ground_sampling_distance_mm": 0.18,
        "include_digital_double": False,
        "dd_subject_name": "Hero Culinary Vessel Asset",
        "dd_rig_cameras": 32,
    },
    "tech_hardware": {
        "scan_modality": ScanModalityEnum.HANDHELD_STRUCTURED_LIGHT,
        "scanner_model": "GOM ATOS Q Blue-Light Metrology + BLK360 Room Tie",
        "laser_pulse_rate_hz": 850000.0,
        "scan_duration_s": 55.0,
        "scan_area_m2": 95.0,
        "surface_reflectivity_albedo": 0.72,
        "registration_rmse_mm": 0.6,
        "camera_rig_count": 10,
        "forward_overlap_pct": 87.0,
        "side_overlap_pct": 83.0,
        "cross_polarized_enabled": True,
        "raw_specular_pct": 26.0,
        "ground_sampling_distance_mm": 0.15,
        "include_digital_double": False,
        "dd_subject_name": "Cleanroom Silicon Wafer Assembly",
        "dd_rig_cameras": 48,
    },
    "architectural_sanctuary": {
        "scan_modality": ScanModalityEnum.TERRESTRIAL_LIDAR_BLK360,
        "scanner_model": "Leica RTC360 High-Density Architectural Suite",
        "laser_pulse_rate_hz": 2000000.0,
        "scan_duration_s": 120.0,
        "scan_area_m2": 720.0,
        "surface_reflectivity_albedo": 0.76,
        "registration_rmse_mm": 1.3,
        "camera_rig_count": 8,
        "forward_overlap_pct": 84.0,
        "side_overlap_pct": 79.0,
        "cross_polarized_enabled": True,
        "raw_specular_pct": 14.0,
        "ground_sampling_distance_mm": 0.55,
        "include_digital_double": False,
        "dd_subject_name": "Architectural Pavilion Scale Reference",
        "dd_rig_cameras": 48,
    },
}


def _build_default_scene_scan_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
    vfx_matchmove_linked: bool,
    usd_stage_aligned: bool,
) -> SceneVolumetricScanSpec:
    rate = float(prof.get("laser_pulse_rate_hz", 1000000.0))
    dur = float(prof.get("scan_duration_s", 60.0))
    area = float(prof.get("scan_area_m2", 240.0))
    albedo = float(prof.get("surface_reflectivity_albedo", 0.68))
    density = compute_point_cloud_density_m2(rate, dur, area, albedo)

    base_rmse = float(prof.get("registration_rmse_mm", 1.3))
    rmse = round(min(1.85, base_rmse) if mode_b else base_rmse, 2)

    fwd_overlap = round(max(82.0 if mode_b else 78.0, float(prof.get("forward_overlap_pct", 84.0))), 1)
    side_overlap = round(max(82.0 if mode_b else 76.0, float(prof.get("side_overlap_pct", 80.0))), 1)
    cross_pol = bool(prof.get("cross_polarized_enabled", True))
    spec_supp = compute_cross_polarized_albedo_purity(
        cross_pol, albedo, float(prof.get("raw_specular_pct", 18.0))
    )

    modality = prof.get("scan_modality", ScanModalityEnum.TERRESTRIAL_LIDAR_BLK360)
    if not isinstance(modality, ScanModalityEnum):
        modality = ScanModalityEnum(str(modality))

    pulse = LidarPulseSpec(
        scanner_model=str(prof.get("scanner_model", "Leica RTC360")),
        laser_pulse_rate_hz=rate,
        scan_duration_s=dur,
        scan_area_m2=area,
        surface_reflectivity_albedo=albedo,
        point_cloud_density_m2=density,
        registration_rmse_mm=rmse,
    )
    photo = PhotogrammetryOverlapSpec(
        camera_rig_count=int(prof.get("camera_rig_count", 8)),
        forward_overlap_pct=fwd_overlap,
        side_overlap_pct=side_overlap,
        cross_polarized_enabled=cross_pol,
        specular_suppression_pct=spec_supp,
        ground_sampling_distance_mm=float(prof.get("ground_sampling_distance_mm", 0.5)),
    )

    doubles: List[DigitalDoubleSpec] = []
    if bool(prof.get("include_digital_double", False)) and scene_index == 1:
        doubles.append(
            DigitalDoubleSpec(
                subject_id=f"DD-S{scene_index:02d}-HERO",
                subject_name=str(prof.get("dd_subject_name", "Hero Talent 4D Double")),
                capture_modality=ScanModalityEnum.LIGHTSTAGE_4D_DIGITAL_DOUBLE,
                rig_camera_count=int(prof.get("dd_rig_cameras", 96)),
                albedo_bit_depth=16,
                blendshape_count=96,
                consent_linked=True,
            )
        )

    token = (
        f"[VOLUMETRIC_SCAN: modality={modality.value} | density={density:.0f}pts/m2 | "
        f"overlap={fwd_overlap:.0f}/{side_overlap:.0f}% | rmse={rmse:.2f}mm | xpol={spec_supp:.1f}%]"
    )
    return SceneVolumetricScanSpec(
        scene_index=scene_index,
        scan_modality=modality,
        lidar_pulse=pulse,
        photogrammetry=photo,
        digital_doubles=doubles,
        vfx_matchmove_linked=vfx_matchmove_linked,
        usd_stage_aligned=usd_stage_aligned,
        clearance_status=VolumetricScanStatusEnum.CLEARED,
        prompt_token=token,
    )


def compile_volumetric_scan_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterVolumetricScanManifest:
    """Builds the deterministic MasterVolumetricScanManifest for a MasterProductionBible."""
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"

    prof = dict(_DEFAULT_DOMAIN_PROFILES.get(domain, _DEFAULT_DOMAIN_PROFILES["tech_hardware"]))
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    vfx_turnover = getattr(bible, "master_vfx_turnover", None)
    vfx_matchmove = getattr(bible, "master_matchmove", None)
    usd_stage = getattr(bible, "master_usd_stage", None)
    requires_vfx_lidar = bool(vfx_turnover is not None and getattr(vfx_turnover, "total_vfx_shots", 0) > 0)

    scene_specs: List[SceneVolumetricScanSpec] = []
    total_violations: List[str] = []
    overall_status = VolumetricScanStatusEnum.CLEARED

    for idx, scene in enumerate(getattr(bible, "scenes", []), start=1):
        _raw_s_idx = getattr(scene, "scene_index", None)
        s_idx = int(_raw_s_idx) if _raw_s_idx is not None else idx
        spec = getattr(scene, "volumetric_scan_spec", None)
        if spec is None:
            spec = _build_default_scene_scan_spec(
                s_idx,
                prof,
                mode_b=mode_b,
                vfx_matchmove_linked=vfx_matchmove is not None or requires_vfx_lidar,
                usd_stage_aligned=usd_stage is not None,
            )
        else:
            # Recompute density deterministically and refresh prompt token
            recomputed = compute_point_cloud_density_m2(
                spec.lidar_pulse.laser_pulse_rate_hz,
                spec.lidar_pulse.scan_duration_s,
                spec.lidar_pulse.scan_area_m2,
                spec.lidar_pulse.surface_reflectivity_albedo,
            )
            spec.lidar_pulse.point_cloud_density_m2 = recomputed
            if not spec.prompt_token:
                spec.prompt_token = (
                    f"[VOLUMETRIC_SCAN: modality={spec.scan_modality.value} | "
                    f"density={recomputed:.0f}pts/m2 | "
                    f"overlap={spec.photogrammetry.forward_overlap_pct:.0f}/{spec.photogrammetry.side_overlap_pct:.0f}% | "
                    f"rmse={spec.lidar_pulse.registration_rmse_mm:.2f}mm]"
                )

        qa_status, qa_viols = evaluate_volumetric_scan_qa(
            spec, mode_b=mode_b, requires_vfx_lidar=requires_vfx_lidar
        )
        spec.clearance_status = qa_status
        if qa_status == VolumetricScanStatusEnum.REJECTED:
            overall_status = VolumetricScanStatusEnum.REJECTED
        elif qa_status == VolumetricScanStatusEnum.RESCAN_REQUIRED and overall_status != VolumetricScanStatusEnum.REJECTED:
            overall_status = VolumetricScanStatusEnum.RESCAN_REQUIRED

        if qa_viols:
            total_violations.extend([f"Scene {s_idx}: {v}" for v in qa_viols])

        scene.volumetric_scan_spec = spec
        scene_specs.append(spec)

    if scene_specs:
        mean_density = round(
            sum(s.lidar_pulse.point_cloud_density_m2 for s in scene_specs) / len(scene_specs), 2
        )
        mean_overlap = round(
            sum(
                min(s.photogrammetry.forward_overlap_pct, s.photogrammetry.side_overlap_pct)
                for s in scene_specs
            )
            / len(scene_specs),
            2,
        )
        max_rmse = round(max(s.lidar_pulse.registration_rmse_mm for s in scene_specs), 2)
        cross_pol_ok = all(
            s.photogrammetry.cross_polarized_enabled
            and s.photogrammetry.specular_suppression_pct >= MIN_SPECULAR_SUPPRESSION_PCT
            for s in scene_specs
        )
        dd_count = sum(len(s.digital_doubles) for s in scene_specs)
    else:
        mean_density = 0.0
        mean_overlap = 0.0
        max_rmse = 0.0
        cross_pol_ok = False
        dd_count = 0

    sig_src = (
        f"{bible.project_title}|{domain}|{mode_label}|{len(scene_specs)}|"
        f"{mean_density:.2f}|{mean_overlap:.2f}|{max_rmse:.2f}|{dd_count}|{overall_status.value}"
    )
    token = f"VOLSCAN-{hashlib.sha256(sig_src.encode('utf-8')).hexdigest()[:12].upper()}"

    return MasterVolumetricScanManifest(
        volumetric_scan_token=token,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        total_scan_stations=len(scene_specs),
        lidar_mean_density_m2=mean_density,
        photogrammetry_overlap_pct=mean_overlap,
        lidar_max_rmse_mm=max_rmse,
        digital_doubles_count=dd_count,
        cross_polarized_verified=cross_pol_ok,
        volumetric_scan_cleared=(overall_status == VolumetricScanStatusEnum.CLEARED),
        clearance_status=overall_status,
        scene_specs=scene_specs,
        violations=total_violations,
        notes=(
            f"Mode {mode_label} {domain} volumetric capture across {len(scene_specs)} station(s); "
            f"mean density {mean_density:.0f} pts/m^2, min-axis overlap {mean_overlap:.1f}%, max RMSE {max_rmse:.2f}mm."
        ),
    )


def compile_volumetric_scan_json(
    bible: MasterProductionBible,
    manifest: Optional[MasterVolumetricScanManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_volumetric_scan", None) or compile_volumetric_scan_manifest(bible)
    return manifest.model_dump_json(indent=2)


def compile_point_cloud_density_matrix_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterVolumetricScanManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_volumetric_scan", None) or compile_volumetric_scan_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Scene Index",
        "Modality",
        "Scanner Model",
        "Laser Rate (Hz)",
        "Scan Duration (s)",
        "Scan Area (m2)",
        "Surface Albedo",
        "Point Density (pts/m2)",
        "Registration RMSE (mm)",
        "Status",
    ])
    for s in manifest.scene_specs:
        pulse = s.lidar_pulse
        writer.writerow([
            _csv_safe(s.scene_index),
            _csv_safe(s.scan_modality.value),
            _csv_safe(pulse.scanner_model),
            _csv_safe(round(pulse.laser_pulse_rate_hz, 2)),
            _csv_safe(round(pulse.scan_duration_s, 2)),
            _csv_safe(round(pulse.scan_area_m2, 2)),
            _csv_safe(round(pulse.surface_reflectivity_albedo, 3)),
            _csv_safe(round(pulse.point_cloud_density_m2, 2)),
            _csv_safe(round(pulse.registration_rmse_mm, 2)),
            _csv_safe(s.clearance_status.value),
        ])
    return out.getvalue()


def compile_cross_polarized_albedo_md(
    bible: MasterProductionBible,
    manifest: Optional[MasterVolumetricScanManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_volumetric_scan", None) or compile_volumetric_scan_manifest(bible)

    lines = [
        f"# Cross-Polarized Photogrammetry & Volumetric LiDAR Albedo Brief — {bible.project_title}",
        "",
        f"- **Manifest Token**: `{manifest.volumetric_scan_token}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}` (Mode `{manifest.storytelling_mode}`)",
        f"- **Clearance Status**: `{manifest.clearance_status.value}`",
        f"- **Total Scan Stations**: `{manifest.total_scan_stations}`",
        f"- **Mean LiDAR Density**: `{manifest.lidar_mean_density_m2:.1f} pts/m^2`",
        f"- **Photogrammetry Overlap**: `{manifest.photogrammetry_overlap_pct:.1f}%`",
        f"- **Max Registration RMSE**: `{manifest.lidar_max_rmse_mm:.2f} mm`",
        f"- **Cross-Polarized Albedo Verified**: `{manifest.cross_polarized_verified}`",
        "",
        "## Scene Photogrammetry & Albedo Calibration",
    ]
    for s in manifest.scene_specs:
        photo = s.photogrammetry
        purity = compute_cross_polarized_albedo_purity(
            photo.cross_polarized_enabled,
            s.lidar_pulse.surface_reflectivity_albedo,
        )
        lines.extend([
            f"### Scene {s.scene_index} (`{s.scan_modality.value}`)",
            f"- **Scanner**: {s.lidar_pulse.scanner_model}",
            f"- **Point Cloud Density**: `{s.lidar_pulse.point_cloud_density_m2:.1f} pts/m^2` (RMSE `{s.lidar_pulse.registration_rmse_mm:.2f} mm`)",
            f"- **Cross-Polarized Capture**: `{photo.cross_polarized_enabled}` (Specular Suppression `{photo.specular_suppression_pct:.1f}%`, Purity `{purity:.1f}%`)",
            f"- **Forward / Side Overlap**: `{photo.forward_overlap_pct:.1f}%` / `{photo.side_overlap_pct:.1f}%` (GSD `{photo.ground_sampling_distance_mm:.2f} mm`)",
            f"- **Matchmove Linked**: `{s.vfx_matchmove_linked}` | **OpenUSD Aligned**: `{s.usd_stage_aligned}`",
            "",
        ])
    if manifest.violations:
        lines.extend(["## QA Violations (Fail-Closed)"])
        for v in manifest.violations:
            lines.append(f"- {v}")
        lines.append("")
    return "\n".join(lines)


def compile_digital_double_turnover_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterVolumetricScanManifest] = None,
) -> str:
    if manifest is None:
        manifest = getattr(bible, "master_volumetric_scan", None) or compile_volumetric_scan_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Scene Index",
        "Subject ID",
        "Subject Name",
        "Capture Modality",
        "Camera Rig Count",
        "Albedo Bit Depth",
        "Blendshape Count",
        "Consent Linked",
    ])
    for s in manifest.scene_specs:
        for dd in s.digital_doubles:
            writer.writerow([
                _csv_safe(s.scene_index),
                _csv_safe(dd.subject_id),
                _csv_safe(dd.subject_name),
                _csv_safe(dd.capture_modality.value),
                _csv_safe(dd.rig_camera_count),
                _csv_safe(dd.albedo_bit_depth),
                _csv_safe(dd.blendshape_count),
                _csv_safe(dd.consent_linked),
            ])
    return out.getvalue()


def export_volumetric_scan_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterVolumetricScanManifest] = None,
) -> Dict[str, Path]:
    if manifest is None:
        manifest = getattr(bible, "master_volumetric_scan", None) or compile_volumetric_scan_manifest(bible)

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    json_path = out_path / "volumetric_scan_manifest.json"
    json_path.write_text(compile_volumetric_scan_json(bible, manifest), encoding="utf-8")

    density_csv_path = out_path / "point_cloud_density_matrix.csv"
    density_csv_path.write_text(
        compile_point_cloud_density_matrix_csv(bible, manifest), encoding="utf-8"
    )

    albedo_md_path = out_path / "cross_polarized_albedo.md"
    albedo_md_path.write_text(
        compile_cross_polarized_albedo_md(bible, manifest), encoding="utf-8"
    )

    dd_csv_path = out_path / "digital_double_turnover.csv"
    dd_csv_path.write_text(
        compile_digital_double_turnover_csv(bible, manifest), encoding="utf-8"
    )

    return {
        "volumetric_json": json_path,
        "point_cloud_csv": density_csv_path,
        "albedo_md": albedo_md_path,
        "digital_double_csv": dd_csv_path,
    }


__all__ = [
    "MIN_LIDAR_DENSITY_M2",
    "MIN_OVERLAP_PCT",
    "CRITICAL_OVERLAP_FLOOR_PCT",
    "MAX_RMSE_MODE_A_MM",
    "MAX_RMSE_MODE_B_MM",
    "MIN_SPECULAR_SUPPRESSION_PCT",
    "compute_point_cloud_density_m2",
    "compute_cross_polarized_albedo_purity",
    "evaluate_volumetric_scan_qa",
    "compile_volumetric_scan_manifest",
    "compile_volumetric_scan_json",
    "compile_point_cloud_density_matrix_csv",
    "compile_cross_polarized_albedo_md",
    "compile_digital_double_turnover_csv",
    "export_volumetric_scan_bundle",
]
