"""PM-FEAT-070: Motion Capture Volume Calibration, Skeletal Retargeting & Facial Rig Pipeline.

Deterministic multi-view optical triangulation RMSE modeling, retargeted foot-skate velocity
analysis, Head-Mounted Camera (HMC) cervical spine ergonomic torque safety gate, Nyquist &
24fps editorial divisibility sampling checks, biometric likeness consent enforcement across
C2PA / Volumetric Digital Double manifests, and BioVision Hierarchy (.bvh) skeleton export.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    FacialRigStandardEnum,
    MasterMocapCaptureManifest,
    MasterProductionBible,
    MocapClearanceStatusEnum,
    MocapModalityEnum,
    MocapVolumeGeometrySpec,
    SceneMocapCaptureSpec,
    SkeletalRetargetSpec,
    StorytellingMode,
)

GRAVITY_MPS2 = 9.80665
MODE_A_MAX_RMSE_MM = 0.50
MODE_B_MAX_RMSE_MM = 0.35
MODE_A_MAX_FOOT_SKATE_MM_F = 2.0
MODE_B_MAX_FOOT_SKATE_MM_F = 1.0
MAX_HMC_CERVICAL_TORQUE_NM = 1.25
MODE_A_MIN_VISIBLE_CAMS = 3
MODE_B_MIN_VISIBLE_CAMS = 4
MODE_B_MIN_CAPTURE_FPS = 120


def _safe_finite_float(val: Any) -> Tuple[float, bool]:
    """Fail-closed finite float parser rejecting None, bool, NaN, and +/-Inf."""
    if val is None or isinstance(val, bool):
        return 0.0, False
    try:
        f = float(val)
    except (ValueError, TypeError):
        return 0.0, False
    if not math.isfinite(f):
        return 0.0, False
    return f, True


def _safe_int(val: Any, min_val: Optional[int] = None) -> Tuple[int, bool]:
    """Fail-closed integer parser rejecting None, bool, NaN, +/-Inf, and non-integers."""
    f, ok = _safe_finite_float(val)
    if not ok or abs(f - round(f)) > 1e-6:
        return 0, False
    i = int(round(f))
    if min_val is not None and i < min_val:
        return 0, False
    return i, True


def _parse_bool_fail_closed(val: Any, default: bool = True) -> bool:
    """Fail-closed boolean parser treating 'false'/'0'/'no'/'revoked'/'none'/'' as False."""
    if val is None:
        return False
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        if not math.isfinite(float(val)):
            return False
        return float(val) != 0.0
    if isinstance(val, str):
        cleaned = val.strip().lower()
        if cleaned in ("true", "1", "yes", "on", "verified", "approved", "granted"):
            return True
        if cleaned in ("false", "0", "no", "off", "revoked", "denied", "pending", "none", "null", ""):
            return False
        return False
    return False


def _csv_safe(value: Any) -> str:
    """Neutralizes CSV formula injection while preserving benign leading spaces."""
    if value is None:
        return ""
    raw = str(value)
    stripped = raw.lstrip(" \t\r\n")
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r")):
        return f"'{raw}"
    return raw


def _resolve_domain_str(bible: MasterProductionBible) -> str:
    domain = getattr(bible, "domain_archetype", None) or "kinetic_action"
    return domain.value if hasattr(domain, "value") else str(domain)


def _is_mode_b(bible: MasterProductionBible) -> bool:
    mode = getattr(bible, "storytelling_mode", None)
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    mode_str = mode.value if hasattr(mode, "value") else str(mode or "A")
    return "B" in mode_str.upper() or "CONTINUOUS" in mode_str.upper()


def compute_mocap_triangulation_rmse_mm(
    pixel_err_px: float,
    mean_cam_dist_mm: float,
    focal_length_px: float,
    visible_cams: int,
) -> float:
    """Computes multi-view optical triangulation residual RMSE in millimeters.

    RMSE = (pixel_err_px * mean_cam_dist_mm) / (focal_length_px * sqrt(visible_cams))
    Fail-closed to 99.0 mm on None, bool, non-finite, out-of-bounds inputs, or visible_cams < 3.
    """
    px_err, ok_px = _safe_finite_float(pixel_err_px)
    dist_mm, ok_dist = _safe_finite_float(mean_cam_dist_mm)
    focal_px, ok_foc = _safe_finite_float(focal_length_px)
    cams, ok_cams = _safe_finite_float(visible_cams)

    if not (ok_px and ok_dist and ok_foc and ok_cams):
        return 99.0
    if px_err < 0.0 or dist_mm <= 0.0 or focal_px <= 0.0 or cams < 3.0:
        return 99.0

    rmse_mm = (px_err * dist_mm) / (focal_px * math.sqrt(cams))
    if not math.isfinite(rmse_mm) or rmse_mm < 0.0:
        return 99.0
    return round(rmse_mm, 4)


def compute_foot_skate_mm_per_frame(
    sliding_vel_mm_s: float,
    capture_fps: float,
    actor_height_cm: float,
    target_height_cm: float,
) -> float:
    """Computes retargeted foot-skate displacement in mm/frame accounting for character scale ratio.

    skate_mm_f = (sliding_vel_mm_s / capture_fps) * (target_height_cm / actor_height_cm)
    Fail-closed to 99.0 on None, bool, non-finite, or non-positive scale/rate inputs.
    """
    vel, ok_v = _safe_finite_float(sliding_vel_mm_s)
    fps, ok_fps = _safe_finite_float(capture_fps)
    h_act, ok_ha = _safe_finite_float(actor_height_cm)
    h_tgt, ok_ht = _safe_finite_float(target_height_cm)

    if not (ok_v and ok_fps and ok_ha and ok_ht):
        return 99.0
    if vel < 0.0 or fps <= 0.0 or h_act <= 0.0 or h_tgt <= 0.0:
        return 99.0

    scale_ratio = h_tgt / h_act
    skate = (vel / fps) * scale_ratio
    if not math.isfinite(skate) or skate < 0.0:
        return 99.0
    return round(skate, 4)


def compute_hmc_cervical_torque_nm(
    hmc_mass_kg: float,
    boom_arm_m: float,
) -> float:
    """Computes Head-Mounted Camera (HMC) static cervical spine torque in Newton-meters.

    tau = m * g * r
    Fail-closed to 99.0 Nm on None, bool, non-finite, or negative inputs.
    """
    mass, ok_m = _safe_finite_float(hmc_mass_kg)
    arm, ok_r = _safe_finite_float(boom_arm_m)

    if not (ok_m and ok_r):
        return 99.0
    if mass < 0.0 or arm < 0.0:
        return 99.0

    torque = mass * GRAVITY_MPS2 * arm
    if not math.isfinite(torque) or torque < 0.0:
        return 99.0
    return round(torque, 4)


def evaluate_mocap_sampling_rate(
    capture_fps: float,
    peak_motion_hz: float,
    editorial_fps: int = 24,
) -> Tuple[bool, bool]:
    """Evaluates Nyquist sampling compliance (>= 2x peak_motion_hz) and editorial FPS divisibility.

    Returns (nyquist_ok, divisible_ok); fail-closed to (False, False) on invalid inputs.
    """
    c_fps, ok_c = _safe_finite_float(capture_fps)
    peak_hz, ok_p = _safe_finite_float(peak_motion_hz)
    e_fps, ok_e = _safe_finite_float(editorial_fps)

    if not (ok_c and ok_p and ok_e):
        return False, False
    if c_fps <= 0.0 or peak_hz < 0.0 or e_fps <= 0.0:
        return False, False

    nyquist_ok = c_fps >= (2.0 * peak_hz) - 1e-9

    is_int_c = abs(c_fps - round(c_fps)) < 1e-6
    is_int_e = abs(e_fps - round(e_fps)) < 1e-6
    if is_int_c and is_int_e and int(round(e_fps)) > 0:
        divisible_ok = (int(round(c_fps)) % int(round(e_fps))) == 0
    else:
        ratio = c_fps / e_fps
        divisible_ok = abs(ratio - round(ratio)) < 1e-6 and round(ratio) >= 1

    return nyquist_ok, divisible_ok


_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "modality": MocapModalityEnum.OPTICAL_ACTIVE_VICON,
        "facial_rig": FacialRigStandardEnum.FACS_72_ACTION_UNITS,
        "volume_length_m": 16.0,
        "volume_width_m": 12.0,
        "volume_height_m": 6.0,
        "camera_count": 32,
        "min_visible_cams": 6,
        "capture_fps_a": 120,
        "capture_fps_b": 120,
        "peak_motion_hz": 20.0,
        "pixel_err_px": 0.11,
        "mean_cam_dist_mm": 5500.0,
        "focal_length_px": 1800.0,
        "actor_height_cm": 178.0,
        "target_height_cm": 185.0,
        "sliding_vel_mm_s": 42.0,
        "hmc_mounted": True,
        "hmc_mass_kg": 0.34,
        "hmc_boom_arm_m": 0.17,
        "performer_name": "Robotics Operator / Stunt Driver",
    },
    "culinary_asmr": {
        "modality": MocapModalityEnum.OPTICAL_PASSIVE_OPTITRACK,
        "facial_rig": FacialRigStandardEnum.ARKIT_52_BLENDSHAPES,
        "volume_length_m": 6.0,
        "volume_width_m": 6.0,
        "volume_height_m": 3.5,
        "camera_count": 16,
        "min_visible_cams": 5,
        "capture_fps_a": 120,
        "capture_fps_b": 120,
        "peak_motion_hz": 12.0,
        "pixel_err_px": 0.09,
        "mean_cam_dist_mm": 3200.0,
        "focal_length_px": 1600.0,
        "actor_height_cm": 172.0,
        "target_height_cm": 172.0,
        "sliding_vel_mm_s": 24.0,
        "hmc_mounted": False,
        "hmc_mass_kg": 0.0,
        "hmc_boom_arm_m": 0.0,
        "performer_name": "Lead Culinary Hand Double",
    },
    "luxury_fashion": {
        "modality": MocapModalityEnum.HYBRID_OPTICAL_IMU,
        "facial_rig": FacialRigStandardEnum.METAHUMAN_DNA_4D,
        "volume_length_m": 14.0,
        "volume_width_m": 10.0,
        "volume_height_m": 5.5,
        "camera_count": 28,
        "min_visible_cams": 6,
        "capture_fps_a": 120,
        "capture_fps_b": 120,
        "peak_motion_hz": 15.0,
        "pixel_err_px": 0.10,
        "mean_cam_dist_mm": 5000.0,
        "focal_length_px": 1900.0,
        "actor_height_cm": 180.0,
        "target_height_cm": 182.0,
        "sliding_vel_mm_s": 36.0,
        "hmc_mounted": True,
        "hmc_mass_kg": 0.30,
        "hmc_boom_arm_m": 0.16,
        "performer_name": "Hero Runway Digital Double",
    },
    "kinetic_action": {
        "modality": MocapModalityEnum.OPTICAL_ACTIVE_VICON,
        "facial_rig": FacialRigStandardEnum.FACS_72_ACTION_UNITS,
        "volume_length_m": 20.0,
        "volume_width_m": 16.0,
        "volume_height_m": 8.0,
        "camera_count": 48,
        "min_visible_cams": 8,
        "capture_fps_a": 120,
        "capture_fps_b": 240,
        "peak_motion_hz": 45.0,
        "pixel_err_px": 0.12,
        "mean_cam_dist_mm": 6200.0,
        "focal_length_px": 2000.0,
        "actor_height_cm": 180.0,
        "target_height_cm": 190.0,
        "sliding_vel_mm_s": 60.0,
        "hmc_mounted": True,
        "hmc_mass_kg": 0.36,
        "hmc_boom_arm_m": 0.18,
        "performer_name": "Lead Action Stunt Performer",
    },
    "tech_hardware": {
        "modality": MocapModalityEnum.MARKERLESS_DEPTH_VOLUMETRIC,
        "facial_rig": FacialRigStandardEnum.ARKIT_52_BLENDSHAPES,
        "volume_length_m": 8.0,
        "volume_width_m": 8.0,
        "volume_height_m": 4.0,
        "camera_count": 20,
        "min_visible_cams": 6,
        "capture_fps_a": 120,
        "capture_fps_b": 120,
        "peak_motion_hz": 18.0,
        "pixel_err_px": 0.10,
        "mean_cam_dist_mm": 4000.0,
        "focal_length_px": 1750.0,
        "actor_height_cm": 175.0,
        "target_height_cm": 175.0,
        "sliding_vel_mm_s": 30.0,
        "hmc_mounted": False,
        "hmc_mass_kg": 0.0,
        "hmc_boom_arm_m": 0.0,
        "performer_name": "Hardware Ergonomics Demonstrator",
    },
    "architectural_sanctuary": {
        "modality": MocapModalityEnum.INERTIAL_IMU_XSENS,
        "facial_rig": FacialRigStandardEnum.NONE_BODY_ONLY,
        "volume_length_m": 12.0,
        "volume_width_m": 10.0,
        "volume_height_m": 5.0,
        "camera_count": 16,
        "min_visible_cams": 5,
        "capture_fps_a": 120,
        "capture_fps_b": 120,
        "peak_motion_hz": 10.0,
        "pixel_err_px": 0.11,
        "mean_cam_dist_mm": 4500.0,
        "focal_length_px": 1700.0,
        "actor_height_cm": 174.0,
        "target_height_cm": 176.0,
        "sliding_vel_mm_s": 28.0,
        "hmc_mounted": False,
        "hmc_mass_kg": 0.0,
        "hmc_boom_arm_m": 0.0,
        "performer_name": "Spatial Scale Performer",
    },
}


def get_domain_mocap_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Retrieve default motion capture calibration profile for a domain archetype."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "kinetic_action"
    elif hasattr(domain_or_bible, "domain_archetype"):
        resolved = _resolve_domain_str(domain_or_bible)
    else:
        resolved = str(getattr(domain_or_bible, "value", domain_or_bible)).lower().strip()
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["kinetic_action"])
    return dict(base)


def format_mocap_volume_token(
    spec_or_manifest: Union[SceneMocapCaptureSpec, MasterMocapCaptureManifest, None],
) -> str:
    """Formats deterministic mocap volume prompt/telemetry token for scene or master manifest."""
    if spec_or_manifest is None:
        return "[MOCAP_VOLUME: unconfigured]"
    if isinstance(spec_or_manifest, MasterMocapCaptureManifest) or hasattr(
        spec_or_manifest, "mocap_volume_token"
    ):
        m = spec_or_manifest
        mod_val = (
            m.primary_modality.value
            if hasattr(m.primary_modality, "value")
            else str(m.primary_modality)
        )
        status_val = (
            m.clearance_status.value
            if hasattr(m.clearance_status, "value")
            else str(m.clearance_status)
        )
        return (
            f"[MOCAP_VOLUME_MASTER: token={m.mocap_volume_token} modality={mod_val} "
            f"rmse={m.max_triangulation_rmse_mm:.3f}mm skate={m.max_foot_skate_mm_per_frame:.2f}mm/f "
            f"fps={m.capture_fps} torque={m.max_hmc_torque_nm:.2f}Nm status={status_val}]"
        )
    if isinstance(spec_or_manifest, SceneMocapCaptureSpec) or hasattr(
        spec_or_manifest, "volume_geometry"
    ):
        s = spec_or_manifest
        mod = getattr(s.volume_geometry, "modality", MocapModalityEnum.OPTICAL_ACTIVE_VICON)
        mod_val = mod.value if hasattr(mod, "value") else str(mod)
        status_val = (
            s.clearance_status.value
            if hasattr(s.clearance_status, "value")
            else str(s.clearance_status)
        )
        return (
            f"[MOCAP_VOLUME: modality={mod_val} rmse={s.triangulation_rmse_mm:.3f}mm "
            f"skate={s.max_foot_skate_mm_per_frame:.2f}mm/f fps={s.capture_fps} "
            f"torque={s.max_hmc_torque_nm:.2f}Nm status={status_val}]"
        )
    return "[MOCAP_VOLUME: unconfigured]"


def _check_external_biometric_consent_revoked(
    bible: MasterProductionBible,
    scene: Optional[Any] = None,
) -> List[str]:
    """Cross-checks C2PA provenance and Volumetric Digital Double manifests for revoked consent."""
    issues: List[str] = []

    c2pa = getattr(bible, "master_c2pa_provenance", None) or getattr(bible, "c2pa_provenance", None)
    if c2pa is not None:
        if getattr(c2pa, "all_likeness_consents_verified", True) is False:
            issues.append("Master C2PA provenance reports unverified or revoked talent likeness consent.")
        for rec in getattr(c2pa, "talent_likeness_records", []) or []:
            status_str = str(getattr(rec, "consent_status", "")).lower()
            if "revoked" in status_str or "pending" in status_str:
                t_name = getattr(rec, "talent_name", getattr(rec, "character_name", "performer"))
                issues.append(f"C2PA likeness consent '{status_str}' for '{t_name}'.")
        for sp in getattr(c2pa, "scene_provenances", []) or []:
            if getattr(sp, "consent_gate_passed", True) is False:
                issues.append(
                    f"C2PA scene {getattr(sp, 'scene_index', '?')} likeness consent gate failed."
                )
            for rec in getattr(sp, "talent_likeness_records", []) or []:
                status_str = str(getattr(rec, "consent_status", "")).lower()
                if "revoked" in status_str or "pending" in status_str:
                    t_name = getattr(rec, "talent_name", getattr(rec, "character_name", "performer"))
                    issues.append(f"C2PA scene likeness consent '{status_str}' for '{t_name}'.")

    if scene is not None:
        sc_c2pa = getattr(scene, "c2pa_provenance", None)
        if sc_c2pa is not None:
            if getattr(sc_c2pa, "consent_gate_passed", True) is False:
                issues.append("Scene C2PA provenance likeness consent gate failed.")
            for rec in getattr(sc_c2pa, "talent_likeness_records", []) or []:
                status_str = str(getattr(rec, "consent_status", "")).lower()
                if "revoked" in status_str or "pending" in status_str:
                    issues.append(f"Scene C2PA likeness consent '{status_str}'.")

    vol = getattr(bible, "master_volumetric_scan", None) or getattr(bible, "volumetric_scan", None)
    if vol is not None:
        for vs in getattr(vol, "scene_specs", []) or []:
            for dd in getattr(vs, "digital_doubles", []) or []:
                if getattr(dd, "consent_linked", True) is False:
                    issues.append(
                        f"Volumetric digital double '{getattr(dd, 'subject_name', dd.subject_id)}' has consent_linked=False."
                    )
        for v_msg in getattr(vol, "violations", []) or []:
            if "consent" in str(v_msg).lower():
                issues.append(f"Volumetric scan consent violation: {v_msg}")

    if scene is not None:
        sc_vol = getattr(scene, "volumetric_scan_spec", None)
        if sc_vol is not None:
            for dd in getattr(sc_vol, "digital_doubles", []) or []:
                if getattr(dd, "consent_linked", True) is False:
                    issues.append(
                        f"Scene volumetric digital double '{getattr(dd, 'subject_name', dd.subject_id)}' has consent_linked=False."
                    )

    # Deduplicate preserving order
    seen: set[str] = set()
    unique: List[str] = []
    for item in issues:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


def _evaluate_and_refresh_scene_mocap_spec(
    spec: SceneMocapCaptureSpec,
    mode_b: bool,
    external_consent_issues: Optional[List[str]] = None,
    extra_violations: Optional[List[str]] = None,
) -> SceneMocapCaptureSpec:
    """Deterministically recomputes RMSE, foot-skate, HMC torque, Nyquist/24fps, consent & holds."""
    violations: List[str] = list(extra_violations or [])
    vg = spec.volume_geometry

    max_rmse_req = MODE_B_MAX_RMSE_MM if mode_b else MODE_A_MAX_RMSE_MM
    max_skate_req = MODE_B_MAX_FOOT_SKATE_MM_F if mode_b else MODE_A_MAX_FOOT_SKATE_MM_F
    min_cams_req = MODE_B_MIN_VISIBLE_CAMS if mode_b else MODE_A_MIN_VISIBLE_CAMS

    # 1. Optical triangulation RMSE & camera visibility
    rmse_mm = compute_mocap_triangulation_rmse_mm(
        pixel_err_px=vg.pixel_err_px,
        mean_cam_dist_mm=vg.mean_cam_dist_mm,
        focal_length_px=vg.focal_length_px,
        visible_cams=vg.min_visible_cams,
    )
    vg.triangulation_rmse_mm = rmse_mm

    rmse_hold = False
    if vg.min_visible_cams < min_cams_req:
        rmse_hold = True
        violations.append(
            f"Visible camera coverage ({vg.min_visible_cams}) below Mode {'B' if mode_b else 'A'} minimum ({min_cams_req})."
        )
    if rmse_mm > max_rmse_req + 1e-9:
        rmse_hold = True
        violations.append(
            f"Triangulation RMSE ({rmse_mm:.4f} mm) exceeds Mode {'B' if mode_b else 'A'} limit ({max_rmse_req:.2f} mm)."
        )

    # 2. Nyquist & editorial FPS divisibility
    nyquist_ok, divisible_ok = evaluate_mocap_sampling_rate(
        capture_fps=vg.capture_fps,
        peak_motion_hz=vg.peak_motion_hz,
        editorial_fps=vg.editorial_fps,
    )
    vg.nyquist_compliant = nyquist_ok
    vg.fps_divisible_by_editorial = divisible_ok

    nyquist_hold = False
    if not nyquist_ok:
        nyquist_hold = True
        violations.append(
            f"Capture FPS ({vg.capture_fps}) violates Nyquist criterion for peak motion {vg.peak_motion_hz:.1f} Hz "
            f"(requires >= {2.0 * vg.peak_motion_hz:.1f} fps)."
        )
    if not divisible_ok:
        nyquist_hold = True
        violations.append(
            f"Capture FPS ({vg.capture_fps}) is not evenly divisible by editorial FPS ({vg.editorial_fps})."
        )
    if mode_b and vg.capture_fps < MODE_B_MIN_CAPTURE_FPS:
        nyquist_hold = True
        violations.append(
            f"Mode B continuous chain requires capture_fps >= {MODE_B_MIN_CAPTURE_FPS} (found {vg.capture_fps})."
        )

    # 3. Retarget foot-skate, HMC cervical torque, and performer biometric consent
    retargets = list(spec.retarget_specs or [])
    skate_warn = False
    hmc_hold = False
    consent_hold = False

    max_skate = 0.0
    max_torque = 0.0

    if not retargets:
        violations.append("No skeletal retarget performer records defined (fail-closed CONSENT_HOLD).")
        max_skate = 99.0
        skate_warn = True
        consent_hold = True
    else:
        for rt in retargets:
            skate = compute_foot_skate_mm_per_frame(
                sliding_vel_mm_s=rt.sliding_vel_mm_s,
                capture_fps=vg.capture_fps,
                actor_height_cm=rt.actor_height_cm,
                target_height_cm=rt.target_height_cm,
            )
            rt.foot_skate_mm_per_frame = skate
            max_skate = max(max_skate, skate)
            if skate > max_skate_req + 1e-9:
                skate_warn = True
                violations.append(
                    f"Performer '{rt.performer_id}' foot-skate ({skate:.4f} mm/frame) exceeds "
                    f"Mode {'B' if mode_b else 'A'} limit ({max_skate_req:.2f} mm/frame)."
                )

            if rt.hmc_mounted or rt.hmc_mass_kg > 0.0:
                torque = compute_hmc_cervical_torque_nm(
                    hmc_mass_kg=rt.hmc_mass_kg,
                    boom_arm_m=rt.hmc_boom_arm_m,
                )
            else:
                torque = 0.0
            rt.hmc_cervical_torque_nm = torque
            max_torque = max(max_torque, torque)
            if torque > MAX_HMC_CERVICAL_TORQUE_NM + 1e-9:
                hmc_hold = True
                violations.append(
                    f"Performer '{rt.performer_id}' HMC cervical torque ({torque:.4f} Nm) exceeds "
                    f"ergonomic safety ceiling ({MAX_HMC_CERVICAL_TORQUE_NM:.2f} Nm)."
                )

            if not rt.biometric_consent_verified:
                consent_hold = True
                violations.append(
                    f"Performer '{rt.performer_id}' ({rt.performer_name}) biometric motion-capture consent not verified."
                )

    if external_consent_issues:
        consent_hold = True
        for issue in external_consent_issues:
            violations.append(issue)

    all_consents_ok = not consent_hold

    # Fail-closed clearance status priority
    if consent_hold:
        status = MocapClearanceStatusEnum.CONSENT_HOLD
    elif hmc_hold:
        status = MocapClearanceStatusEnum.HMC_ERGONOMIC_HOLD
    elif rmse_hold:
        status = MocapClearanceStatusEnum.RMSE_CALIBRATION_HOLD
    elif nyquist_hold:
        status = MocapClearanceStatusEnum.NYQUIST_FPS_HOLD
    elif skate_warn:
        status = MocapClearanceStatusEnum.FOOT_SKATE_WARN
    elif violations:
        status = MocapClearanceStatusEnum.RMSE_CALIBRATION_HOLD
    else:
        status = MocapClearanceStatusEnum.CLEARED

    spec.retarget_specs = retargets
    spec.triangulation_rmse_mm = round(rmse_mm, 4)
    spec.max_foot_skate_mm_per_frame = round(max_skate, 4)
    spec.max_hmc_torque_nm = round(max_torque, 4)
    spec.capture_fps = vg.capture_fps
    spec.all_biometric_consents_verified = all_consents_ok
    spec.clearance_status = status
    spec.violations = violations
    spec.prompt_token = format_mocap_volume_token(spec)
    return spec


def _build_default_scene_mocap_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
    external_consent_issues: Optional[List[str]] = None,
) -> SceneMocapCaptureSpec:
    """Builds a calibrated default SceneMocapCaptureSpec with fail-closed enum parsing."""
    enum_violations: List[str] = []

    raw_mod = prof.get("modality", MocapModalityEnum.OPTICAL_ACTIVE_VICON)
    if not isinstance(raw_mod, MocapModalityEnum):
        try:
            modality = MocapModalityEnum(str(raw_mod))
        except ValueError:
            enum_violations.append(f"Invalid modality override '{raw_mod}' - failing closed.")
            modality = MocapModalityEnum.OPTICAL_ACTIVE_VICON
    else:
        modality = raw_mod

    raw_frig = prof.get("facial_rig", prof.get("facial_rig_standard", FacialRigStandardEnum.FACS_72_ACTION_UNITS))
    if not isinstance(raw_frig, FacialRigStandardEnum):
        try:
            facial_rig = FacialRigStandardEnum(str(raw_frig))
        except ValueError:
            enum_violations.append(f"Invalid facial_rig override '{raw_frig}' - failing closed.")
            facial_rig = FacialRigStandardEnum.NONE_BODY_ONLY
    else:
        facial_rig = raw_frig

    raw_fps = prof.get("capture_fps", prof.get("capture_fps_b" if mode_b else "capture_fps_a", 120))
    fps_f, ok_fps = _safe_finite_float(raw_fps)
    capture_fps = int(round(fps_f)) if ok_fps and fps_f >= 1.0 else 1
    if not ok_fps or fps_f < 1.0:
        enum_violations.append(f"Invalid capture_fps override '{raw_fps}' - failing closed.")

    raw_ed_fps = prof.get("editorial_fps", 24)
    editorial_fps, ok_ed = _safe_int(raw_ed_fps, min_val=1)
    if not ok_ed:
        enum_violations.append(f"Invalid editorial_fps override '{raw_ed_fps}' - failing closed.")
        editorial_fps = 24

    raw_cams = prof.get("min_visible_cams", 6)
    min_visible_cams, ok_cams = _safe_int(raw_cams, min_val=0)
    if not ok_cams:
        enum_violations.append(f"Invalid min_visible_cams override '{raw_cams}' - failing closed.")
        min_visible_cams = 0

    raw_cam_count = prof.get("camera_count", 24)
    cam_count, ok_cc = _safe_int(raw_cam_count, min_val=1)
    if not ok_cc:
        enum_violations.append(f"Invalid camera_count override '{raw_cam_count}' - failing closed.")
        cam_count = 1

    peak_hz, ok_hz = _safe_finite_float(prof.get("peak_motion_hz", 15.0))
    if not ok_hz or peak_hz < 0.0:
        enum_violations.append("Invalid peak_motion_hz override - failing closed.")
        peak_hz = 999.0

    px_err, ok_px = _safe_finite_float(prof.get("pixel_err_px", 0.11))
    if not ok_px or px_err < 0.0:
        enum_violations.append("Invalid pixel_err_px override - failing closed.")
        px_err = 99.0

    cam_dist, ok_cd = _safe_finite_float(prof.get("mean_cam_dist_mm", 5000.0))
    if not ok_cd or cam_dist <= 0.0:
        enum_violations.append("Invalid mean_cam_dist_mm override - failing closed.")
        cam_dist = 5000.0

    focal_px, ok_fp = _safe_finite_float(prof.get("focal_length_px", 1800.0))
    if not ok_fp or focal_px <= 0.0:
        enum_violations.append("Invalid focal_length_px override - failing closed.")
        focal_px = 1800.0

    vol_l, ok_vl = _safe_finite_float(prof.get("volume_length_m", 12.0))
    if not ok_vl or vol_l <= 0.0:
        enum_violations.append(f"Invalid volume_length_m override '{prof.get('volume_length_m')}' - failing closed.")
        vol_l = 12.0

    vol_w, ok_vw = _safe_finite_float(prof.get("volume_width_m", 10.0))
    if not ok_vw or vol_w <= 0.0:
        enum_violations.append(f"Invalid volume_width_m override '{prof.get('volume_width_m')}' - failing closed.")
        vol_w = 10.0

    vol_h, ok_vh = _safe_finite_float(prof.get("volume_height_m", 5.0))
    if not ok_vh or vol_h <= 0.0:
        enum_violations.append(f"Invalid volume_height_m override '{prof.get('volume_height_m')}' - failing closed.")
        vol_h = 5.0

    vg = MocapVolumeGeometrySpec(
        modality=modality,
        volume_length_m=vol_l,
        volume_width_m=vol_w,
        volume_height_m=vol_h,
        camera_count=cam_count,
        min_visible_cams=min_visible_cams,
        capture_fps=capture_fps,
        editorial_fps=editorial_fps,
        peak_motion_hz=peak_hz,
        pixel_err_px=px_err,
        mean_cam_dist_mm=cam_dist,
        focal_length_px=focal_px,
    )

    actor_h, ok_ah = _safe_finite_float(prof.get("actor_height_cm", 178.0))
    if not ok_ah or actor_h <= 0.0:
        enum_violations.append("Invalid actor_height_cm override - failing closed.")
        actor_h = 178.0

    target_h, ok_th = _safe_finite_float(prof.get("target_height_cm", 182.0))
    if not ok_th or target_h <= 0.0:
        enum_violations.append("Invalid target_height_cm override - failing closed.")
        target_h = 182.0

    slide_v, ok_sv = _safe_finite_float(prof.get("sliding_vel_mm_s", 40.0))
    if not ok_sv or slide_v < 0.0:
        enum_violations.append("Invalid sliding_vel_mm_s override - failing closed.")
        slide_v = 9999.0

    hmc_mass, ok_hm = _safe_finite_float(prof.get("hmc_mass_kg", 0.34))
    if not ok_hm or hmc_mass < 0.0:
        enum_violations.append("Invalid hmc_mass_kg override - failing closed.")
        hmc_mass = 9.0

    hmc_arm, ok_ha = _safe_finite_float(prof.get("hmc_boom_arm_m", 0.17))
    if not ok_ha or hmc_arm < 0.0:
        enum_violations.append("Invalid hmc_boom_arm_m override - failing closed.")
        hmc_arm = 1.0

    raw_jcnt = prof.get("joint_count", 53)
    joint_cnt, ok_jc = _safe_int(raw_jcnt, min_val=1)
    if not ok_jc:
        enum_violations.append(f"Invalid joint_count override '{raw_jcnt}' - failing closed.")
        joint_cnt = 53

    consent_flag = (
        _parse_bool_fail_closed(prof["biometric_consent_verified"], default=False)
        if "biometric_consent_verified" in prof
        else True
    )
    hmc_mounted_flag = (
        _parse_bool_fail_closed(prof["hmc_mounted"], default=False)
        if "hmc_mounted" in prof
        else (hmc_mass > 0.0)
    )

    rt = SkeletalRetargetSpec(
        performer_id=f"PERF-S{scene_index:02d}-01",
        performer_name=str(prof.get("performer_name", "Lead Performance Artist")),
        skeleton_hierarchy_root="Hips",
        joint_count=joint_cnt,
        actor_height_cm=actor_h,
        target_height_cm=target_h,
        sliding_vel_mm_s=slide_v,
        facial_rig_standard=facial_rig,
        hmc_mounted=hmc_mounted_flag,
        hmc_mass_kg=hmc_mass,
        hmc_boom_arm_m=hmc_arm,
        biometric_consent_verified=consent_flag,
    )

    spec = SceneMocapCaptureSpec(
        scene_index=scene_index,
        volume_geometry=vg,
        retarget_specs=[rt],
    )
    return _evaluate_and_refresh_scene_mocap_spec(
        spec,
        mode_b=mode_b,
        external_consent_issues=external_consent_issues,
        extra_violations=enum_violations,
    )


def compile_mocap_capture_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterMocapCaptureManifest:
    """Compiles the deterministic MasterMocapCaptureManifest for a MasterProductionBible.

    ALWAYS recomputes RMSE, foot-skate, HMC torque, Nyquist/24fps divisibility, biometric
    consent (including C2PA / Volumetric Digital Double revocations), and violations even if
    scene.mocap_capture_spec already exists.
    """
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"

    prof = dict(_DEFAULT_DOMAIN_PROFILES.get(domain, _DEFAULT_DOMAIN_PROFILES["kinetic_action"]))
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    scene_specs: List[SceneMocapCaptureSpec] = []
    raw_scenes = getattr(bible, "scenes", [])

    if raw_scenes:
        for idx, scene in enumerate(raw_scenes, start=1):
            raw_s_idx = getattr(scene, "scene_index", None)
            s_idx = int(raw_s_idx) if raw_s_idx is not None and int(raw_s_idx) >= 1 else idx
            ext_consent_issues = _check_external_biometric_consent_revoked(bible, scene=scene)
            existing = getattr(scene, "mocap_capture_spec", None)
            if existing is None or domain_profile is not None:
                spec = _build_default_scene_mocap_spec(
                    s_idx,
                    prof,
                    mode_b=mode_b,
                    external_consent_issues=ext_consent_issues,
                )
            else:
                spec = _evaluate_and_refresh_scene_mocap_spec(
                    existing,
                    mode_b=mode_b,
                    external_consent_issues=ext_consent_issues,
                )
            scene.mocap_capture_spec = spec
            scene_specs.append(spec)
    else:
        ext_consent_issues = _check_external_biometric_consent_revoked(bible, scene=None)
        spec = _build_default_scene_mocap_spec(
            1,
            prof,
            mode_b=mode_b,
            external_consent_issues=ext_consent_issues,
        )
        scene_specs.append(spec)

    all_violations: List[str] = []
    for s in scene_specs:
        for v in s.violations:
            all_violations.append(f"Scene {s.scene_index}: {v}")

    primary_modality = (
        scene_specs[0].volume_geometry.modality
        if scene_specs
        else MocapModalityEnum.OPTICAL_ACTIVE_VICON
    )
    primary_facial = (
        scene_specs[0].retarget_specs[0].facial_rig_standard
        if scene_specs and scene_specs[0].retarget_specs
        else FacialRigStandardEnum.FACS_72_ACTION_UNITS
    )
    total_cams = max((s.volume_geometry.camera_count for s in scene_specs), default=0)
    capture_fps = min((s.capture_fps for s in scene_specs), default=120)
    max_rmse = max((s.triangulation_rmse_mm for s in scene_specs), default=0.0)
    max_skate = max((s.max_foot_skate_mm_per_frame for s in scene_specs), default=0.0)
    max_torque = max((s.max_hmc_torque_nm for s in scene_specs), default=0.0)
    all_consents = all(s.all_biometric_consents_verified for s in scene_specs)

    open_holds = len(all_violations)
    cleared = open_holds == 0

    if cleared:
        overall_status = MocapClearanceStatusEnum.CLEARED
    elif any(s.clearance_status == MocapClearanceStatusEnum.CONSENT_HOLD for s in scene_specs):
        overall_status = MocapClearanceStatusEnum.CONSENT_HOLD
    elif any(s.clearance_status == MocapClearanceStatusEnum.HMC_ERGONOMIC_HOLD for s in scene_specs):
        overall_status = MocapClearanceStatusEnum.HMC_ERGONOMIC_HOLD
    elif any(s.clearance_status == MocapClearanceStatusEnum.RMSE_CALIBRATION_HOLD for s in scene_specs):
        overall_status = MocapClearanceStatusEnum.RMSE_CALIBRATION_HOLD
    elif any(s.clearance_status == MocapClearanceStatusEnum.NYQUIST_FPS_HOLD for s in scene_specs):
        overall_status = MocapClearanceStatusEnum.NYQUIST_FPS_HOLD
    elif any(s.clearance_status == MocapClearanceStatusEnum.FOOT_SKATE_WARN for s in scene_specs):
        overall_status = MocapClearanceStatusEnum.FOOT_SKATE_WARN
    else:
        overall_status = MocapClearanceStatusEnum.RMSE_CALIBRATION_HOLD

    sig_payload = (
        f"{bible.project_title}|{domain}|{mode_label}|{len(scene_specs)}|"
        f"{primary_modality.value}|{capture_fps}|{max_rmse:.4f}|{max_skate:.4f}|"
        f"{max_torque:.4f}|{all_consents}|{cleared}"
    )
    token = f"MC-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"

    manifest = MasterMocapCaptureManifest(
        mocap_volume_token=token,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        primary_modality=primary_modality,
        primary_facial_rig=primary_facial,
        total_cameras=total_cams,
        capture_fps=capture_fps,
        max_triangulation_rmse_mm=round(max_rmse, 4),
        max_foot_skate_mm_per_frame=round(max_skate, 4),
        max_hmc_torque_nm=round(max_torque, 4),
        all_biometric_consents_verified=all_consents,
        open_mocap_holds=open_holds,
        mocap_capture_cleared=cleared,
        clearance_status=overall_status,
        scene_specs=scene_specs,
        violations=all_violations,
        notes=(
            f"Mode {mode_label} {domain} mocap volume calibrated across {len(scene_specs)} scene(s): "
            f"{primary_modality.value}, {total_cams} cams @ {capture_fps} fps, "
            f"max RMSE {max_rmse:.4f} mm, max foot-skate {max_skate:.4f} mm/f, "
            f"max HMC torque {max_torque:.4f} Nm."
        ),
    )

    try:
        bible.master_mocap_capture = manifest
    except Exception:
        pass

    return manifest


synthesize_mocap_capture_manifest = compile_mocap_capture_manifest


def compile_mocap_manifest_json(
    bible: MasterProductionBible,
    manifest: Optional[MasterMocapCaptureManifest] = None,
) -> str:
    """Serializes the MasterMocapCaptureManifest to formatted JSON."""
    if manifest is None:
        manifest = getattr(bible, "master_mocap_capture", None) or compile_mocap_capture_manifest(bible)
    return manifest.model_dump_json(indent=2)


def compile_skeleton_retarget_bvh(
    bible: MasterProductionBible,
    manifest: Optional[MasterMocapCaptureManifest] = None,
) -> str:
    """Compiles a valid ASCII BioVision Hierarchy (.bvh) skeleton rig & motion file.

    Matches 1 ROOT (6 channels) + 19 JOINTs (57 channels) = 63 float values per motion frame,
    with Frame Time strictly equal to 1.0 / capture_fps.
    """
    if manifest is None:
        manifest = getattr(bible, "master_mocap_capture", None) or compile_mocap_capture_manifest(bible)

    capture_fps = max(1, int(manifest.capture_fps))
    frame_time = 1.0 / float(capture_fps)
    n_frames = max(24, len(manifest.scene_specs) * 24)

    # Scale hip height slightly from primary target character height if available
    target_h = 180.0
    if manifest.scene_specs and manifest.scene_specs[0].retarget_specs:
        target_h = manifest.scene_specs[0].retarget_specs[0].target_height_cm
    scale = target_h / 180.0
    hip_y = round(95.0 * scale, 4)

    lines: List[str] = [
        "HIERARCHY",
        "ROOT Hips",
        "{",
        f"\tOFFSET 0.0000 {hip_y:.4f} 0.0000",
        "\tCHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation",
        "\tJOINT Spine",
        "\t{",
        f"\t\tOFFSET 0.0000 {14.0 * scale:.4f} 0.0000",
        "\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\tJOINT Spine1",
        "\t\t{",
        f"\t\t\tOFFSET 0.0000 {14.0 * scale:.4f} 0.0000",
        "\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\tJOINT Chest",
        "\t\t\t{",
        f"\t\t\t\tOFFSET 0.0000 {16.0 * scale:.4f} 0.0000",
        "\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\tJOINT Neck",
        "\t\t\t\t{",
        f"\t\t\t\t\tOFFSET 0.0000 {12.0 * scale:.4f} 0.0000",
        "\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\tJOINT Head",
        "\t\t\t\t\t{",
        f"\t\t\t\t\t\tOFFSET 0.0000 {10.0 * scale:.4f} 0.0000",
        "\t\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\t\tEnd Site",
        "\t\t\t\t\t\t{",
        f"\t\t\t\t\t\t\tOFFSET 0.0000 {14.0 * scale:.4f} 0.0000",
        "\t\t\t\t\t\t}",
        "\t\t\t\t\t}",
        "\t\t\t\t}",
        "\t\t\t\tJOINT LeftShoulder",
        "\t\t\t\t{",
        f"\t\t\t\t\tOFFSET {8.0 * scale:.4f} {8.0 * scale:.4f} 0.0000",
        "\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\tJOINT LeftArm",
        "\t\t\t\t\t{",
        f"\t\t\t\t\t\tOFFSET {12.0 * scale:.4f} 0.0000 0.0000",
        "\t\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\t\tJOINT LeftForeArm",
        "\t\t\t\t\t\t{",
        f"\t\t\t\t\t\t\tOFFSET {28.0 * scale:.4f} 0.0000 0.0000",
        "\t\t\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\t\t\tJOINT LeftHand",
        "\t\t\t\t\t\t\t{",
        f"\t\t\t\t\t\t\t\tOFFSET {25.0 * scale:.4f} 0.0000 0.0000",
        "\t\t\t\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\t\t\t\tEnd Site",
        "\t\t\t\t\t\t\t\t{",
        f"\t\t\t\t\t\t\t\t\tOFFSET {10.0 * scale:.4f} 0.0000 0.0000",
        "\t\t\t\t\t\t\t\t}",
        "\t\t\t\t\t\t\t}",
        "\t\t\t\t\t\t}",
        "\t\t\t\t\t}",
        "\t\t\t\t}",
        "\t\t\t\tJOINT RightShoulder",
        "\t\t\t\t{",
        f"\t\t\t\t\tOFFSET {-8.0 * scale:.4f} {8.0 * scale:.4f} 0.0000",
        "\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\tJOINT RightArm",
        "\t\t\t\t\t{",
        f"\t\t\t\t\t\tOFFSET {-12.0 * scale:.4f} 0.0000 0.0000",
        "\t\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\t\tJOINT RightForeArm",
        "\t\t\t\t\t\t{",
        f"\t\t\t\t\t\t\tOFFSET {-28.0 * scale:.4f} 0.0000 0.0000",
        "\t\t\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\t\t\tJOINT RightHand",
        "\t\t\t\t\t\t\t{",
        f"\t\t\t\t\t\t\t\tOFFSET {-25.0 * scale:.4f} 0.0000 0.0000",
        "\t\t\t\t\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\t\t\t\t\tEnd Site",
        "\t\t\t\t\t\t\t\t{",
        f"\t\t\t\t\t\t\t\t\tOFFSET {-10.0 * scale:.4f} 0.0000 0.0000",
        "\t\t\t\t\t\t\t\t}",
        "\t\t\t\t\t\t\t}",
        "\t\t\t\t\t\t}",
        "\t\t\t\t\t}",
        "\t\t\t\t}",
        "\t\t\t}",
        "\t\t}",
        "\t}",
        "\tJOINT LeftUpLeg",
        "\t{",
        f"\t\tOFFSET {10.0 * scale:.4f} 0.0000 0.0000",
        "\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\tJOINT LeftLeg",
        "\t\t{",
        f"\t\t\tOFFSET 0.0000 {-45.0 * scale:.4f} 0.0000",
        "\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\tJOINT LeftFoot",
        "\t\t\t{",
        f"\t\t\t\tOFFSET 0.0000 {-42.0 * scale:.4f} 0.0000",
        "\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\tEnd Site",
        "\t\t\t\t{",
        f"\t\t\t\t\tOFFSET 0.0000 {-8.0 * scale:.4f} {15.0 * scale:.4f}",
        "\t\t\t\t}",
        "\t\t\t}",
        "\t\t}",
        "\t}",
        "\tJOINT RightUpLeg",
        "\t{",
        f"\t\tOFFSET {-10.0 * scale:.4f} 0.0000 0.0000",
        "\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\tJOINT RightLeg",
        "\t\t{",
        f"\t\t\tOFFSET 0.0000 {-45.0 * scale:.4f} 0.0000",
        "\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\tJOINT RightFoot",
        "\t\t\t{",
        f"\t\t\t\tOFFSET 0.0000 {-42.0 * scale:.4f} 0.0000",
        "\t\t\t\tCHANNELS 3 Zrotation Xrotation Yrotation",
        "\t\t\t\tEnd Site",
        "\t\t\t\t{",
        f"\t\t\t\t\tOFFSET 0.0000 {-8.0 * scale:.4f} {15.0 * scale:.4f}",
        "\t\t\t\t}",
        "\t\t\t}",
        "\t\t}",
        "\t}",
        "}",
        "MOTION",
        f"Frames: {n_frames}",
        f"Frame Time: {frame_time:.6f}",
    ]

    # 6 root channels + 19 * 3 = 63 total channels per frame
    for f_idx in range(n_frames):
        phase = (2.0 * math.pi * f_idx) / float(n_frames)
        root_x = 0.0
        root_y = hip_y + 0.8 * math.sin(phase)
        root_z = 2.0 * f_idx * frame_time
        spine_pitch = 1.5 * math.sin(phase)
        arm_swing = 6.0 * math.sin(phase)

        vals = [0.0] * 63
        vals[0] = root_x
        vals[1] = root_y
        vals[2] = root_z
        vals[7] = spine_pitch       # Spine Xrotation
        vals[25] = arm_swing        # LeftArm Xrotation
        vals[37] = -arm_swing       # RightArm Xrotation
        lines.append(" ".join(f"{v:.4f}" for v in vals))

    lines.append("")
    return "\n".join(lines)


def compile_mocap_calibration_csv(
    bible: MasterProductionBible,
    manifest: Optional[MasterMocapCaptureManifest] = None,
) -> str:
    """Compiles formula-neutralized mocap volume calibration & retarget QA CSV."""
    if manifest is None:
        manifest = getattr(bible, "master_mocap_capture", None) or compile_mocap_capture_manifest(bible)

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([
        "Scene Index",
        "Modality",
        "Camera Count",
        "Min Visible Cams",
        "Capture FPS",
        "Editorial FPS",
        "Peak Motion (Hz)",
        "Triangulation RMSE (mm)",
        "Performer ID",
        "Performer Name",
        "Facial Rig",
        "Actor Height (cm)",
        "Target Height (cm)",
        "Foot Skate (mm/frame)",
        "HMC Torque (Nm)",
        "Biometric Consent",
        "Clearance Status",
    ])
    for s in manifest.scene_specs:
        vg = s.volume_geometry
        retargets = s.retarget_specs or [SkeletalRetargetSpec(performer_id=f"PERF-S{s.scene_index:02d}-NONE")]
        for rt in retargets:
            writer.writerow([
                _csv_safe(s.scene_index),
                _csv_safe(vg.modality.value),
                _csv_safe(vg.camera_count),
                _csv_safe(vg.min_visible_cams),
                _csv_safe(vg.capture_fps),
                _csv_safe(vg.editorial_fps),
                _csv_safe(round(vg.peak_motion_hz, 2)),
                _csv_safe(round(vg.triangulation_rmse_mm, 4)),
                _csv_safe(rt.performer_id),
                _csv_safe(rt.performer_name),
                _csv_safe(rt.facial_rig_standard.value),
                _csv_safe(round(rt.actor_height_cm, 1)),
                _csv_safe(round(rt.target_height_cm, 1)),
                _csv_safe(round(rt.foot_skate_mm_per_frame, 4)),
                _csv_safe(round(rt.hmc_cervical_torque_nm, 4)),
                _csv_safe(rt.biometric_consent_verified),
                _csv_safe(s.clearance_status.value),
            ])
    return out.getvalue()


def compile_mocap_tech_brief_md(
    bible: MasterProductionBible,
    manifest: Optional[MasterMocapCaptureManifest] = None,
) -> str:
    """Compiles a Markdown motion capture stage & skeletal retargeting tech brief."""
    if manifest is None:
        manifest = getattr(bible, "master_mocap_capture", None) or compile_mocap_capture_manifest(bible)

    lines = [
        f"# Motion Capture Volume Calibration & Skeletal Retargeting Brief — {bible.project_title}",
        "",
        f"- **Manifest Token**: `{manifest.mocap_volume_token}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}` (Mode `{manifest.storytelling_mode}`)",
        f"- **Primary Modality**: `{manifest.primary_modality.value}`",
        f"- **Primary Facial Rig**: `{manifest.primary_facial_rig.value}`",
        f"- **Clearance Status**: `{manifest.clearance_status.value}` (Cleared: `{manifest.mocap_capture_cleared}`)",
        f"- **Total Cameras**: `{manifest.total_cameras}` @ `{manifest.capture_fps} fps`",
        f"- **Max Triangulation RMSE**: `{manifest.max_triangulation_rmse_mm:.4f} mm`",
        f"- **Max Foot-Skate**: `{manifest.max_foot_skate_mm_per_frame:.4f} mm/frame`",
        f"- **Max HMC Cervical Torque**: `{manifest.max_hmc_torque_nm:.4f} Nm`",
        f"- **All Biometric Consents Verified**: `{manifest.all_biometric_consents_verified}`",
        f"- **Open Mocap Holds**: `{manifest.open_mocap_holds}`",
        "",
        "## Scene Capture Volume & Retarget Telemetry",
        "| Scene | Modality | Cams (Min Vis) | FPS | RMSE (mm) | Foot-Skate (mm/f) | HMC Torque (Nm) | Consent | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in manifest.scene_specs:
        vg = s.volume_geometry
        lines.append(
            f"| {s.scene_index} | `{vg.modality.value}` | {vg.camera_count} ({vg.min_visible_cams}) | "
            f"{vg.capture_fps} | {s.triangulation_rmse_mm:.4f} | {s.max_foot_skate_mm_per_frame:.4f} | "
            f"{s.max_hmc_torque_nm:.4f} | `{s.all_biometric_consents_verified}` | `{s.clearance_status.value}` |"
        )
    if manifest.violations:
        lines.extend(["", "## Mocap QA & Safety Violations (Fail-Closed)"])
        for v in manifest.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_mocap_capture_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterMocapCaptureManifest] = None,
    fps: int = 24,
) -> Dict[str, Path]:
    """Exports motion capture calibration, BVH skeleton rig, and tech brief to output_dir."""
    if manifest is None:
        manifest = getattr(bible, "master_mocap_capture", None) or compile_mocap_capture_manifest(bible)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    json_path = out / "mocap_volume_manifest.json"
    json_path.write_text(compile_mocap_manifest_json(bible, manifest), encoding="utf-8")

    bvh_path = out / "skeleton_retarget_rig.bvh"
    bvh_path.write_text(compile_skeleton_retarget_bvh(bible, manifest), encoding="utf-8")

    calib_csv_path = out / "mocap_marker_calibration.csv"
    calib_csv_path.write_text(compile_mocap_calibration_csv(bible, manifest), encoding="utf-8")

    brief_md_path = out / "mocap_stage_tech_brief.md"
    brief_md_path.write_text(compile_mocap_tech_brief_md(bible, manifest), encoding="utf-8")

    return {
        "mocap_json": json_path,
        "skeleton_bvh": bvh_path,
        "mocap_calib_csv": calib_csv_path,
        "mocap_brief_md": brief_md_path,
    }


__all__ = [
    "GRAVITY_MPS2",
    "MODE_A_MAX_RMSE_MM",
    "MODE_B_MAX_RMSE_MM",
    "MODE_A_MAX_FOOT_SKATE_MM_F",
    "MODE_B_MAX_FOOT_SKATE_MM_F",
    "MAX_HMC_CERVICAL_TORQUE_NM",
    "MODE_A_MIN_VISIBLE_CAMS",
    "MODE_B_MIN_VISIBLE_CAMS",
    "MODE_B_MIN_CAPTURE_FPS",
    "MocapModalityEnum",
    "FacialRigStandardEnum",
    "MocapClearanceStatusEnum",
    "MocapVolumeGeometrySpec",
    "SkeletalRetargetSpec",
    "SceneMocapCaptureSpec",
    "MasterMocapCaptureManifest",
    "get_domain_mocap_profile",
    "compute_mocap_triangulation_rmse_mm",
    "compute_foot_skate_mm_per_frame",
    "compute_hmc_cervical_torque_nm",
    "evaluate_mocap_sampling_rate",
    "format_mocap_volume_token",
    "compile_mocap_capture_manifest",
    "synthesize_mocap_capture_manifest",
    "compile_mocap_manifest_json",
    "compile_skeleton_retarget_bvh",
    "compile_mocap_calibration_csv",
    "compile_mocap_tech_brief_md",
    "export_mocap_capture_bundle",
]
