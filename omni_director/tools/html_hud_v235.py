"""Modular Dark-Room Cinema HUD Components for PM-FEAT-069 (RF Spectrum Coordination & Genlock Sync)
and PM-FEAT-070 (Motion Capture Volume Calibration & Skeletal Retargeting QA).
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, Iterable, List, Optional, Tuple

from omni_director.schemas import MasterProductionBible, __version__

_MISSING = object()
_HMC_TORQUE_LIMIT_NM = 1.25


def _sanitize_csv_cell(value: Any) -> str:
    """Neutralizes CSV formula injection (including leading whitespace/tabs/CR) without mutating benign text."""
    if value is None:
        return ""
    raw = str(value)
    stripped = raw.lstrip(" \t\r\n")
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r")):
        return "'" + raw
    return raw


def _finite_float(value: Any, default: float = 0.0) -> float:
    """Preserves exact 0.0 values while replacing None/NaN/Inf with finite default."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return f if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


def _finite_int(value: Any, default: int = 0) -> int:
    """Converts value safely to int, preserving 0 while falling back on None/bool/non-finite."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return int(round(f)) if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


def _first_present(obj: Any, keys: Iterable[str], default: Any = None) -> Any:
    """Returns the first non-None attribute/key present on obj, strictly preserving 0, 0.0, and False."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        for k in keys:
            if k in obj and obj[k] is not None:
                return obj[k]
        return default
    for k in keys:
        val = getattr(obj, k, _MISSING)
        if val is not _MISSING and val is not None:
            return val
    return default


def _enum_val(val: Any, default: str = "") -> str:
    """Normalizes Enum or scalar values to string."""
    if val is None:
        return default
    return str(getattr(val, "value", val))


def _is_mode_b(mode: Any) -> bool:
    """Returns True when storytelling mode is Mode B (Continuous Extension)."""
    return str(mode or "A").strip().upper().startswith("B")


def _rf_thresholds(mode: Any) -> Tuple[float, float, bool]:
    """Returns (min_fade_margin_db, max_drift_frames, drift_inclusive) for Mode A vs Mode B."""
    if _is_mode_b(mode):
        return 20.0, 0.10, True
    return 15.0, 0.50, False


def _mocap_thresholds(mode: Any) -> Tuple[float, float, float]:
    """Returns (max_rmse_mm, max_foot_skate_mm_per_frame, max_hmc_torque_nm) for Mode A vs Mode B."""
    if _is_mode_b(mode):
        return 0.35, 1.0, _HMC_TORQUE_LIMIT_NM
    return 0.50, 2.0, _HMC_TORQUE_LIMIT_NM


def _sanitize_json_value(obj: Any) -> Any:
    """Recursively replaces non-finite floats (NaN/Inf) with finite 0.0."""
    if isinstance(obj, float):
        return 0.0 if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {str(k): _sanitize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json_value(v) for v in obj]
    return obj


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> blocks using single-pass regex."""
    serialized = json.dumps(_sanitize_json_value(payload), allow_nan=False)
    subs = {
        "</": r"<\/",
        "<!--": r"<\!--",
        "-->": r"--\>",
        "\u2028": r"\u2028",
        "\u2029": r"\u2029",
    }
    return re.sub(r"</|<!--|-->|\u2028|\u2029", lambda m: subs[m.group(0)], serialized)


def _normalize_rf_channel(ch: Any, idx: int) -> Dict[str, Any]:
    """Normalizes a single RF channel spec from RfChannelAssignmentSpec or dict."""
    freq = round(_finite_float(_first_present(ch, ("frequency_mhz",), 518.2 + idx * 6.4), 518.2), 3)
    fcc_legal_raw = _first_present(ch, ("fcc_part74_legal", "fcc_compliant"), _MISSING)
    explicit_prohibited = bool(_first_present(ch, ("in_prohibited_band",), False))
    in_608_698 = 608.0 <= freq <= 698.0
    if fcc_legal_raw is not _MISSING:
        fcc_part74_legal = bool(fcc_legal_raw) and not in_608_698
        in_prohibited = (not bool(fcc_legal_raw)) or in_608_698 or explicit_prohibited
    else:
        in_prohibited = in_608_698 or explicit_prohibited
        fcc_part74_legal = not in_prohibited

    fade_db = round(_finite_float(_first_present(ch, ("fade_margin_db",), 22.0), 22.0), 2)
    tx_mw = round(_finite_float(_first_present(ch, ("tx_power_mw",), 50.0), 50.0), 1)
    bw_khz = round(_finite_float(_first_present(ch, ("bandwidth_khz",), 200.0), 200.0), 1)
    ch_id = str(_first_present(ch, ("channel_id", "id"), f"RF-CH-{idx:02d}"))
    department = str(_first_present(ch, ("department",), "Sound"))
    device_role = _enum_val(
        _first_present(ch, ("device_role", "role", "device_type", "label"), "Talent Lav TX"),
        "Talent Lav TX",
    )
    label = str(_first_present(ch, ("label", "device_role", "role"), ch_id))
    band_class = _enum_val(_first_present(ch, ("band_class",), "uhf_tv_470_608"), "uhf_tv_470_608")
    imd3_conflict = bool(_first_present(ch, ("imd3_conflict",), False))
    return {
        "channel_id": ch_id,
        "department": department,
        "device_role": device_role,
        "label": label,
        "role": device_role,
        "band_class": band_class,
        "frequency_mhz": freq,
        "bandwidth_khz": bw_khz,
        "tx_power_mw": tx_mw,
        "fade_margin_db": fade_db,
        "fcc_part74_legal": fcc_part74_legal,
        "in_prohibited_band": in_prohibited,
        "imd3_conflict": imd3_conflict,
    }


def _normalize_genlock(gl: Any, mode: str = "A") -> Dict[str, Any]:
    """Normalizes a GenlockClockSpec (reading projected_drift_frames, sync_source, word_clock_hz, reference_fps, st2059_locked first)."""
    _, max_drift_thresh, drift_inclusive = _rf_thresholds(mode)
    if gl is None:
        return {
            "sync_source": "tri_level_bb_master",
            "sync_protocol": "tri_level_bb_master",
            "master_clock_id": "CLK-MASTER-01",
            "genlock_standard": "tri_level_1080p24",
            "projected_drift_frames": 0.0432,
            "drift_frames": 0.0432,
            "ppm_drift": 0.05,
            "ptp_domain_number": 127,
            "ptp_offset_ns": 120.0,
            "word_clock_khz": 48.0,
            "reference_fps": 24.0,
            "tc_fps": 24.0,
            "st2059_locked": True,
            "locked": True,
            "cameras_synced": 2,
        }

    sync_source = _enum_val(
        _first_present(gl, ("sync_source", "sync_protocol", "ptp_profile"), "tri_level_bb_master"),
        "tri_level_bb_master",
    )
    master_clock_id = str(_first_present(gl, ("master_clock_id",), "CLK-MASTER-01"))
    std = _enum_val(
        _first_present(gl, ("genlock_standard", "reference_standard"), "tri_level_1080p24"),
        "tri_level_1080p24",
    )
    drift = round(
        _finite_float(
            _first_present(
                gl,
                ("projected_drift_frames", "drift_frames", "max_drift_frames", "genlock_drift_frames"),
                0.0432,
            ),
            0.0432,
        ),
        4,
    )
    ppm_drift = round(_finite_float(_first_present(gl, ("ppm_drift",), 0.05), 0.05), 4)
    ptp_domain = _finite_int(_first_present(gl, ("ptp_domain_number",), 127), 127)
    offset_ns = round(_finite_float(_first_present(gl, ("ptp_offset_ns", "clock_offset_ns"), 120.0), 120.0), 1)

    wc_hz = _first_present(gl, ("word_clock_hz",), _MISSING)
    if wc_hz is not _MISSING:
        wc_khz = round(_finite_float(wc_hz, 48000.0) / 1000.0, 3)
    else:
        wc_khz = round(_finite_float(_first_present(gl, ("word_clock_khz",), 48.0), 48.0), 3)

    ref_fps = round(_finite_float(_first_present(gl, ("reference_fps", "tc_fps", "frame_rate"), 24.0), 24.0), 3)
    default_locked = (drift <= max_drift_thresh) if drift_inclusive else (drift < max_drift_thresh)
    st2059_locked = bool(_first_present(gl, ("st2059_locked", "locked", "is_locked"), default_locked))
    cams_synced = _finite_int(_first_present(gl, ("cameras_synced",), 2), 2)

    return {
        "sync_source": sync_source,
        "sync_protocol": sync_source,
        "master_clock_id": master_clock_id,
        "genlock_standard": std,
        "projected_drift_frames": drift,
        "drift_frames": drift,
        "ppm_drift": ppm_drift,
        "ptp_domain_number": ptp_domain,
        "ptp_offset_ns": offset_ns,
        "word_clock_khz": wc_khz,
        "reference_fps": ref_fps,
        "tc_fps": ref_fps,
        "st2059_locked": st2059_locked,
        "locked": st2059_locked,
        "cameras_synced": cams_synced,
    }


def synthesize_v235_rf_spectrum_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes RF Spectrum Coordination, IMD3 Intermodulation & Genlock Sync state from bible."""
    manifest = getattr(bible, "master_rf_spectrum", None)
    if manifest is None and hasattr(bible, "rf_spectrum"):
        manifest = getattr(bible, "rf_spectrum", None)

    storytelling_mode = str(
        _first_present(manifest, ("storytelling_mode",), getattr(bible, "storytelling_mode", "A"))
        if manifest is not None
        else getattr(bible, "storytelling_mode", "A")
    )
    min_fade_thresh, max_drift_thresh, drift_inclusive = _rf_thresholds(storytelling_mode)

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(_first_present(manifest, ("scene_specs",), []) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "rf_spectrum_spec", None) or getattr(sc, "rf_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for i, sp in enumerate(raw_specs, start=1):
            raw_channels = list(_first_present(sp, ("channels",), []) or [])
            channels = [_normalize_rf_channel(c, ci) for ci, c in enumerate(raw_channels, start=1)]
            genlock = _normalize_genlock(_first_present(sp, ("genlock",), None), mode=storytelling_mode)
            sp_drift = _first_present(sp, ("projected_drift_frames",), _MISSING)
            if sp_drift is not _MISSING and _first_present(sp, ("genlock",), None) is None:
                genlock["projected_drift_frames"] = round(_finite_float(sp_drift, genlock["drift_frames"]), 4)
                genlock["drift_frames"] = genlock["projected_drift_frames"]

            default_fade = min([c["fade_margin_db"] for c in channels], default=0.0)
            # Fail-closed: empty channels list is NOT FCC-compliant
            default_fcc = (
                all((c["fcc_part74_legal"] and not c["in_prohibited_band"]) for c in channels)
                if channels
                else False
            )
            imd3_cnt = _finite_int(
                _first_present(sp, ("imd3_collisions_count", "imd3_collision_count"), 0),
                0,
            )
            scenes_payload.append({
                "scene_index": _finite_int(_first_present(sp, ("scene_index",), i), i),
                "channels": channels,
                "genlock": genlock,
                "imd3_collision_count": imd3_cnt,
                "min_fade_margin_db": round(_finite_float(_first_present(sp, ("min_fade_margin_db",), default_fade), default_fade), 2),
                "fcc_band_compliant": bool(_first_present(sp, ("fcc_band_compliant",), default_fcc)),
                "clearance_status": _enum_val(_first_present(sp, ("clearance_status",), "cleared"), "cleared"),
                "prompt_token": str(_first_present(sp, ("prompt_token",), "")),
                "violations": [str(v) for v in list(_first_present(sp, ("violations",), []) or [])],
            })
    else:
        default_channels = [
            _normalize_rf_channel({"channel_id": "RF-CH-01", "department": "Sound", "device_role": "Boom TX", "band_class": "uhf_tv_470_608", "frequency_mhz": 518.2, "fade_margin_db": 24.5, "tx_power_mw": 50.0, "fcc_part74_legal": True}, 1),
            _normalize_rf_channel({"channel_id": "RF-CH-02", "department": "Sound", "device_role": "Talent Lav TX", "band_class": "uhf_tv_470_608", "frequency_mhz": 524.6, "fade_margin_db": 22.0, "tx_power_mw": 50.0, "fcc_part74_legal": True}, 2),
            _normalize_rf_channel({"channel_id": "RF-CH-03", "department": "Camera", "device_role": "FIZ Lens Control", "band_class": "ism_2400_fiz", "frequency_mhz": 2442.0, "fade_margin_db": 23.0, "tx_power_mw": 100.0, "fcc_part74_legal": True}, 3),
            _normalize_rf_channel({"channel_id": "RF-CH-04", "department": "Video Village", "device_role": "Teradek Bolt 6G", "band_class": "unii_5ghz_video", "frequency_mhz": 5500.0, "fade_margin_db": 23.2, "tx_power_mw": 100.0, "fcc_part74_legal": True}, 4),
        ]
        scenes_payload.append({
            "scene_index": 1,
            "channels": default_channels,
            "genlock": _normalize_genlock(None, mode=storytelling_mode),
            "imd3_collision_count": 0,
            "min_fade_margin_db": 22.0,
            "fcc_band_compliant": True,
            "clearance_status": "cleared",
            "prompt_token": "",
            "violations": [],
        })

    tot_channels = sum(len(s["channels"]) for s in scenes_payload)
    tot_imd3 = sum(s["imd3_collision_count"] for s in scenes_payload)
    min_fade = min([s["min_fade_margin_db"] for s in scenes_payload], default=0.0)
    max_drift = max([s["genlock"]["drift_frames"] for s in scenes_payload], default=0.0)
    all_fcc = bool(scenes_payload) and all(s["fcc_band_compliant"] for s in scenes_payload)
    manifest_violations = [str(v) for v in list(_first_present(manifest, ("violations",), []) or [])] if manifest is not None else []
    drift_ok = (max_drift <= max_drift_thresh) if drift_inclusive else (max_drift < max_drift_thresh)
    default_cleared = (
        tot_channels > 0
        and all_fcc
        and tot_imd3 == 0
        and min_fade >= min_fade_thresh
        and drift_ok
        and not manifest_violations
    )

    return {
        "rf_spectrum_token": str(_first_present(manifest, ("rf_spectrum_token",), "RF-DEFAULT") if manifest is not None else "RF-DEFAULT"),
        "domain_archetype": str(_first_present(manifest, ("domain_archetype",), getattr(bible, "domain_archetype", "general")) if manifest is not None else getattr(bible, "domain_archetype", "general")),
        "storytelling_mode": storytelling_mode,
        "min_fade_threshold_db": min_fade_thresh,
        "max_drift_threshold_frames": max_drift_thresh,
        "drift_threshold_inclusive": drift_inclusive,
        "total_rf_channels": _finite_int(_first_present(manifest, ("total_rf_channels",), tot_channels) if manifest is not None else tot_channels, tot_channels),
        "imd3_collision_count": _finite_int(_first_present(manifest, ("imd3_collisions_count", "imd3_collision_count"), tot_imd3) if manifest is not None else tot_imd3, tot_imd3),
        "min_fade_margin_db": round(_finite_float(_first_present(manifest, ("min_fade_margin_db",), min_fade) if manifest is not None else min_fade, min_fade), 2),
        "max_genlock_drift_frames": round(_finite_float(_first_present(manifest, ("max_projected_drift_frames", "max_genlock_drift_frames"), max_drift) if manifest is not None else max_drift, max_drift), 4),
        "fcc_band_compliant": bool(_first_present(manifest, ("fcc_band_compliant",), all_fcc) if manifest is not None else all_fcc),
        "rf_spectrum_cleared": bool(_first_present(manifest, ("rf_spectrum_cleared",), default_cleared) if manifest is not None else default_cleared),
        "clearance_status": _enum_val(_first_present(manifest, ("clearance_status",), "cleared" if default_cleared else "hold") if manifest is not None else "cleared", "cleared"),
        "violations": manifest_violations,
        "scenes": scenes_payload,
    }


def _normalize_mocap_volume(vol: Any) -> Dict[str, Any]:
    """Normalizes MocapVolumeGeometrySpec or dict telemetry, preserving exact 0 values."""
    if vol is None:
        return {
            "modality": "optical_active_vicon",
            "camera_count": 24,
            "capture_fps": 120.0,
            "volume_width_m": 10.0,
            "volume_depth_m": 12.0,
            "volume_height_m": 5.0,
            "triangulation_rmse_mm": 0.15,
            "marker_count": 53,
            "occlusion_pct": 1.2,
            "nyquist_compliant": True,
        }
    return {
        "modality": _enum_val(_first_present(vol, ("modality",), "optical_active_vicon"), "optical_active_vicon"),
        "camera_count": _finite_int(_first_present(vol, ("camera_count", "total_cameras"), 24), 24),
        "capture_fps": round(_finite_float(_first_present(vol, ("capture_fps", "fps"), 120.0), 120.0), 1),
        "volume_width_m": round(_finite_float(_first_present(vol, ("volume_width_m", "width_m"), 10.0), 10.0), 2),
        "volume_depth_m": round(_finite_float(_first_present(vol, ("volume_length_m", "volume_depth_m", "depth_m"), 12.0), 12.0), 2),
        "volume_height_m": round(_finite_float(_first_present(vol, ("volume_height_m", "height_m"), 5.0), 5.0), 2),
        "triangulation_rmse_mm": round(_finite_float(_first_present(vol, ("triangulation_rmse_mm", "rmse_mm"), 0.15), 0.15), 3),
        "marker_count": _finite_int(_first_present(vol, ("marker_count", "joint_count"), 53), 53),
        "occlusion_pct": round(_finite_float(_first_present(vol, ("occlusion_pct",), 1.2), 1.2), 2),
        "nyquist_compliant": bool(_first_present(vol, ("nyquist_compliant",), True)),
    }


def _normalize_retarget_rig(rig: Any, idx: int) -> Dict[str, Any]:
    """Normalizes a SkeletalRetargetSpec or dict, ensuring unverified biometric consent never emits a verified token."""
    perf_id = str(_first_present(rig, ("performer_id", "character_name", "rig_id"), f"PERF-{idx:02d}"))
    perf_name = str(_first_present(rig, ("performer_name",), perf_id))
    skel = _enum_val(
        _first_present(rig, ("facial_rig_standard", "skeleton_profile", "target_rig", "skeleton_hierarchy_root"), "facs_72_action_units"),
        "facs_72_action_units",
    )
    joint_cnt = _finite_int(_first_present(rig, ("joint_count",), 53), 53)
    skate = round(_finite_float(_first_present(rig, ("foot_skate_mm_per_frame",), 0.41), 0.41), 3)

    hmc_kg = _first_present(rig, ("hmc_mass_kg",), _MISSING)
    if hmc_kg is not _MISSING:
        hmc_mass_g = round(_finite_float(hmc_kg, 0.35) * 1000.0, 1)
    else:
        hmc_mass_g = round(_finite_float(_first_present(rig, ("hmc_mass_g", "hmc_weight_g"), 350.0), 350.0), 1)

    hmc_torque = round(
        _finite_float(
            _first_present(rig, ("hmc_cervical_torque_nm", "hmc_torque_nm", "cervical_torque_nm"), 0.62),
            0.62,
        ),
        3,
    )
    consent = bool(_first_present(rig, ("biometric_consent_verified", "sag_aftra_consent_verified"), False))
    raw_token = _first_present(rig, ("consent_token",), None)
    if not consent:
        consent_tok = "REVOKED / HOLD"
    else:
        consent_tok = str(raw_token) if raw_token else "SAG-BIO-VERIFIED"
    return {
        "performer_id": perf_id,
        "performer_name": perf_name,
        "skeleton_profile": skel,
        "joint_count": joint_cnt,
        "foot_skate_mm_per_frame": skate,
        "hmc_mass_g": hmc_mass_g,
        "hmc_torque_nm": hmc_torque,
        "biometric_consent_verified": consent,
        "consent_token": consent_tok,
    }


def synthesize_v235_mocap_volume_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes Motion Capture Volume Calibration, Retargeting & Biometric Consent state."""
    manifest = getattr(bible, "master_mocap_capture", None)
    if manifest is None and hasattr(bible, "mocap_capture"):
        manifest = getattr(bible, "mocap_capture", None)
    if manifest is None and hasattr(bible, "master_mocap_volume"):
        manifest = getattr(bible, "master_mocap_volume", None)

    storytelling_mode = str(
        _first_present(manifest, ("storytelling_mode",), getattr(bible, "storytelling_mode", "A"))
        if manifest is not None
        else getattr(bible, "storytelling_mode", "A")
    )
    max_rmse_thresh, max_skate_thresh, max_torque_thresh = _mocap_thresholds(storytelling_mode)

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(_first_present(manifest, ("scene_specs",), []) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "mocap_capture_spec", None) or getattr(sc, "mocap_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for i, sp in enumerate(raw_specs, start=1):
            vol = _normalize_mocap_volume(_first_present(sp, ("volume_geometry", "volume"), None))
            sp_rmse = _first_present(sp, ("triangulation_rmse_mm",), _MISSING)
            if sp_rmse is not _MISSING:
                vol["triangulation_rmse_mm"] = round(_finite_float(sp_rmse, vol["triangulation_rmse_mm"]), 3)
            sp_fps = _first_present(sp, ("capture_fps",), _MISSING)
            if sp_fps is not _MISSING:
                vol["capture_fps"] = round(_finite_float(sp_fps, vol["capture_fps"]), 1)

            raw_rigs = list(_first_present(sp, ("retarget_specs", "retarget_rigs"), []) or [])
            rigs = [_normalize_retarget_rig(r, ri) for ri, r in enumerate(raw_rigs, start=1)]
            default_skate = max([r["foot_skate_mm_per_frame"] for r in rigs], default=0.0)
            default_torque = max([r["hmc_torque_nm"] for r in rigs], default=0.0)
            # Fail-closed: empty retarget rigs list is NOT biometric-consent-verified
            default_consent = all(r["biometric_consent_verified"] for r in rigs) if rigs else False
            sp_modality = _enum_val(
                _first_present(sp, ("modality",), vol.get("modality", "optical_active_vicon")),
                "optical_active_vicon",
            )
            scenes_payload.append({
                "scene_index": _finite_int(_first_present(sp, ("scene_index",), i), i),
                "modality": sp_modality,
                "volume": vol,
                "retarget_rigs": rigs,
                "max_foot_skate_mm_per_frame": round(_finite_float(_first_present(sp, ("max_foot_skate_mm_per_frame",), default_skate), default_skate), 3),
                "max_hmc_torque_nm": round(_finite_float(_first_present(sp, ("max_hmc_torque_nm",), default_torque), default_torque), 3),
                "all_biometric_consents_verified": bool(_first_present(sp, ("all_biometric_consents_verified",), default_consent)),
                "clearance_status": _enum_val(_first_present(sp, ("clearance_status",), "cleared"), "cleared"),
                "prompt_token": str(_first_present(sp, ("prompt_token",), "")),
                "violations": [str(v) for v in list(_first_present(sp, ("violations",), []) or [])],
            })
    else:
        default_rigs = [
            _normalize_retarget_rig({
                "performer_id": "PERF-01",
                "performer_name": "Lead Performance Artist",
                "facial_rig_standard": "facs_72_action_units",
                "joint_count": 53,
                "foot_skate_mm_per_frame": 0.41,
                "hmc_mass_kg": 0.35,
                "hmc_cervical_torque_nm": 0.62,
                "biometric_consent_verified": True,
                "consent_token": "SAG-BIO-LOCKED",
            }, 1)
        ]
        scenes_payload.append({
            "scene_index": 1,
            "modality": "optical_active_vicon",
            "volume": _normalize_mocap_volume(None),
            "retarget_rigs": default_rigs,
            "max_foot_skate_mm_per_frame": 0.41,
            "max_hmc_torque_nm": 0.62,
            "all_biometric_consents_verified": True,
            "clearance_status": "cleared",
            "prompt_token": "",
            "violations": [],
        })

    max_cams = max([s["volume"]["camera_count"] for s in scenes_payload], default=0)
    max_fps = max([s["volume"]["capture_fps"] for s in scenes_payload], default=120.0)
    max_rmse = max([s["volume"]["triangulation_rmse_mm"] for s in scenes_payload], default=0.0)
    max_skate = max([s["max_foot_skate_mm_per_frame"] for s in scenes_payload], default=0.0)
    max_torque = max([s["max_hmc_torque_nm"] for s in scenes_payload], default=0.0)
    all_consents = bool(scenes_payload) and all(s["all_biometric_consents_verified"] for s in scenes_payload)
    manifest_violations = [str(v) for v in list(_first_present(manifest, ("violations",), []) or [])] if manifest is not None else []
    default_cleared = (
        all_consents
        and max_rmse <= max_rmse_thresh
        and max_skate <= max_skate_thresh
        and max_torque <= max_torque_thresh
        and not manifest_violations
    )

    return {
        "mocap_volume_token": str(_first_present(manifest, ("mocap_volume_token",), "MC-DEFAULT") if manifest is not None else "MC-DEFAULT"),
        "domain_archetype": str(_first_present(manifest, ("domain_archetype",), getattr(bible, "domain_archetype", "general")) if manifest is not None else getattr(bible, "domain_archetype", "general")),
        "storytelling_mode": storytelling_mode,
        "max_rmse_threshold_mm": max_rmse_thresh,
        "max_foot_skate_threshold_mm_per_frame": max_skate_thresh,
        "max_hmc_torque_threshold_nm": max_torque_thresh,
        "primary_modality": _enum_val(_first_present(manifest, ("primary_modality",), scenes_payload[0]["modality"]) if manifest is not None else scenes_payload[0]["modality"], "optical_active_vicon"),
        "total_mocap_cameras": _finite_int(_first_present(manifest, ("total_cameras", "total_mocap_cameras"), max_cams) if manifest is not None else max_cams, max_cams),
        "capture_fps": round(_finite_float(_first_present(manifest, ("capture_fps",), max_fps) if manifest is not None else max_fps, max_fps), 1),
        "max_triangulation_rmse_mm": round(_finite_float(_first_present(manifest, ("max_triangulation_rmse_mm",), max_rmse) if manifest is not None else max_rmse, max_rmse), 3),
        "max_foot_skate_mm_per_frame": round(_finite_float(_first_present(manifest, ("max_foot_skate_mm_per_frame",), max_skate) if manifest is not None else max_skate, max_skate), 3),
        "max_hmc_torque_nm": round(_finite_float(_first_present(manifest, ("max_hmc_torque_nm",), max_torque) if manifest is not None else max_torque, max_torque), 3),
        "all_biometric_consents_verified": bool(_first_present(manifest, ("all_biometric_consents_verified",), all_consents) if manifest is not None else all_consents),
        "mocap_volume_cleared": bool(_first_present(manifest, ("mocap_capture_cleared", "mocap_volume_cleared"), default_cleared) if manifest is not None else default_cleared),
        "clearance_status": _enum_val(_first_present(manifest, ("clearance_status",), "cleared" if default_cleared else "hold") if manifest is not None else "cleared", "cleared"),
        "violations": manifest_violations,
        "scenes": scenes_payload,
    }


def build_v235_hud_css() -> str:
    """Returns CSS styles for RF Spectrum Sync HUD and Motion Capture Volume QA HUD."""
    return """
    /* V235 RF Spectrum Coordination & Motion Capture Volume QA HUD CSS */
    #modal-rf-spectrum, #modal-mocap-volume {
      display: none; position: fixed; z-index: 10055; left: 0; top: 0; width: 100%; height: 100%;
      background-color: rgba(8, 10, 16, 0.88); backdrop-filter: blur(10px);
    }
    #modal-rf-spectrum.open, #modal-mocap-volume.open {
      display: flex; align-items: center; justify-content: center;
    }
    .v235-dialog {
      background: #12151f; color: #f1f5f9; padding: 22px 24px; border-radius: 10px;
      border: 1px solid #2a3347; width: min(940px, 92vw); max-height: 88vh; overflow: auto;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65);
    }
    .v235-dialog:focus-visible, .v235-btn:focus-visible, .v235-scene-select:focus-visible {
      outline: 2px solid #38bdf8; outline-offset: 2px;
    }
    .v235-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      border-bottom: 1px solid #243045; padding-bottom: 12px; margin-bottom: 14px;
    }
    .v235-title { margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.03em; color: #f8fafc; }
    .v235-meta-row {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; font-size: 12px;
      font-family: var(--font-mono, monospace);
    }
    .v235-pill {
      padding: 4px 10px; border-radius: 999px; background: #1e293b; border: 1px solid #334155;
      color: #e2e8f0;
    }
    .v235-pill.ok { border-color: #10b981; color: #6ee7b7; }
    .v235-pill.warn { border-color: #ef4444; color: #fca5a5; }
    .v235-svg-wrap {
      background: #0b0e15; border: 1px solid #1f2937; border-radius: 8px; padding: 12px;
      margin-bottom: 14px; overflow-x: auto;
    }
    .v235-actions {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    }
    .v235-btn {
      background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 6px 12px; font-size: 12px; cursor: pointer; font-family: var(--font-mono, monospace);
    }
    .v235-btn:hover { background: #334155; border-color: #38bdf8; }
    .v235-scene-select {
      background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 5px 10px; font-size: 12px; font-family: var(--font-mono, monospace);
    }
    """


def build_v235_hud_html(
    bible_or_rf: Any,
    mocap_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML markup for RF Spectrum Coordination HUD and Motion Capture Volume QA HUD modals."""
    if isinstance(bible_or_rf, dict) and mocap_state is not None:
        rf_state = bible_or_rf
        mc_state = mocap_state
    else:
        rf_state = synthesize_v235_rf_spectrum_state(bible_or_rf)
        mc_state = synthesize_v235_mocap_volume_state(bible_or_rf)

    # RF Spectrum state interpolation
    rf_tok = html_escape(str(rf_state.get("rf_spectrum_token", "")), quote=True)
    rf_status = html_escape(str(rf_state.get("clearance_status", "cleared")), quote=True)
    rf_ok = bool(rf_state.get("rf_spectrum_cleared", True)) and not (rf_state.get("violations") or [])
    rf_cls = "ok" if rf_ok else "warn"
    rf_ch_cnt = _finite_int(rf_state.get("total_rf_channels", 0), 0)
    rf_imd3 = _finite_int(rf_state.get("imd3_collision_count", 0), 0)
    rf_fade = _finite_float(rf_state.get("min_fade_margin_db", 0.0), 0.0)
    rf_drift = _finite_float(rf_state.get("max_genlock_drift_frames", 0.0), 0.0)
    rf_fcc = "FCC OK" if rf_state.get("fcc_band_compliant", False) else "FCC HOLD"
    rf_fcc_cls = "ok" if rf_state.get("fcc_band_compliant", False) else "warn"
    rf_mode = html_escape(str(rf_state.get("storytelling_mode", "A")), quote=True)

    # MoCap Volume state interpolation
    mc_tok = html_escape(str(mc_state.get("mocap_volume_token", "")), quote=True)
    mc_status = html_escape(str(mc_state.get("clearance_status", "cleared")), quote=True)
    mc_ok = bool(mc_state.get("mocap_volume_cleared", True)) and not (mc_state.get("violations") or [])
    mc_cls = "ok" if mc_ok else "warn"
    mc_mod = html_escape(str(mc_state.get("primary_modality", "optical_active_vicon")), quote=True)
    mc_cams = _finite_int(mc_state.get("total_mocap_cameras", 0), 0)
    mc_fps = _finite_float(mc_state.get("capture_fps", 120.0), 120.0)
    mc_rmse = _finite_float(mc_state.get("max_triangulation_rmse_mm", 0.0), 0.0)
    mc_skate = _finite_float(mc_state.get("max_foot_skate_mm_per_frame", 0.0), 0.0)
    mc_torque = _finite_float(mc_state.get("max_hmc_torque_nm", 0.0), 0.0)
    mc_torque_cls = "ok" if mc_torque <= _HMC_TORQUE_LIMIT_NM else "warn"
    mc_bio_ok = bool(mc_state.get("all_biometric_consents_verified", False))
    mc_bio_txt = "Biometric: VERIFIED" if mc_bio_ok else "Biometric: HOLD"
    mc_bio_cls = "ok" if mc_bio_ok else "warn"

    rf_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_index", i), i)}">Scene {_finite_int(sc.get("scene_index", i), i)} '
        f'({len(sc.get("channels") or [])} RF ch, {_finite_int(sc.get("imd3_collision_count", 0), 0)} IMD3)</option>'
        for i, sc in enumerate(rf_state.get("scenes", []) or [], start=1)
    )
    mc_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_index", i), i)}">Scene {_finite_int(sc.get("scene_index", i), i)} '
        f'({html_escape(str(sc.get("modality", "")), quote=True)})</option>'
        for i, sc in enumerate(mc_state.get("scenes", []) or [], start=1)
    )

    return f"""
    <!-- RF Spectrum Coordination, IMD3 Intermodulation & Genlock Sync HUD (PM-FEAT-069) -->
    <div id="modal-rf-spectrum" role="dialog" aria-modal="true" aria-labelledby="v235-rf-title" aria-live="polite" tabindex="-1">
      <div class="v235-dialog" role="document" tabindex="0">
        <div class="v235-header">
          <h2 id="v235-rf-title" class="v235-title">RF Spectrum Coordination, IMD3 &amp; PTP/Genlock Sync [Shift+F7]</h2>
          <button type="button" class="v235-btn" onclick="closeAllV235HUDs('', true)" aria-label="Close RF Spectrum Sync HUD">Close</button>
        </div>
        <div class="v235-meta-row">
          <span class="v235-pill {rf_cls}">Status: {rf_status}</span>
          <span class="v235-pill">Token: {rf_tok}</span>
          <span class="v235-pill">Mode: {rf_mode}</span>
          <span class="v235-pill {rf_fcc_cls}">{rf_fcc}</span>
          <span class="v235-pill">Channels: {rf_ch_cnt}</span>
          <span class="v235-pill {'ok' if rf_imd3 == 0 else 'warn'}">IMD3 Collisions: {rf_imd3}</span>
          <span class="v235-pill">Min Fade: {rf_fade:.1f} dB</span>
          <span class="v235-pill">Max Drift: {rf_drift:.3f} f</span>
        </div>
        <div class="v235-svg-wrap">
          <svg id="rf-spectrum-imd3-svg" viewBox="0 0 760 240" width="100%" height="240" role="img" aria-label="RF Spectrum 470 to 608 MHz Allocation, Prohibited 608 to 698 MHz Band, SHF ISM Legal Band, IMD3 Collision Indicator, Fade Margin Gauge and PTP Genlock Drift Meter"></svg>
        </div>
        <div class="v235-actions">
          <label for="v235-rf-scene-select">Scene:
            <select id="v235-rf-scene-select" class="v235-scene-select" onchange="renderV235RfSpectrumSVG(parseInt(this.value, 10))">{rf_opts}</select>
          </label>
          <div>
            <button type="button" class="v235-btn" onclick="window.downloadV235RfSpectrumCSV()">Download RF Coordination CSV</button>
            <button type="button" class="v235-btn" onclick="window.downloadV235RfSpectrumJSON()">Download Manifest JSON</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Motion Capture Volume Calibration & Skeletal Retargeting QA HUD (PM-FEAT-070) -->
    <div id="modal-mocap-volume" role="dialog" aria-modal="true" aria-labelledby="v235-mocap-title" aria-live="polite" tabindex="-1">
      <div class="v235-dialog" role="document" tabindex="0">
        <div class="v235-header">
          <h2 id="v235-mocap-title" class="v235-title">Motion Capture Volume, Retargeting QA &amp; Biometric Consent [Shift+F8]</h2>
          <button type="button" class="v235-btn" onclick="closeAllV235HUDs('', true)" aria-label="Close Motion Capture Volume HUD">Close</button>
        </div>
        <div class="v235-meta-row">
          <span class="v235-pill {mc_cls}">Status: {mc_status}</span>
          <span class="v235-pill">Token: {mc_tok}</span>
          <span class="v235-pill">Modality: {mc_mod}</span>
          <span class="v235-pill">Cameras: {mc_cams} @ {mc_fps:.0f} fps</span>
          <span class="v235-pill">RMSE: {mc_rmse:.2f} mm</span>
          <span class="v235-pill">Foot-Skate: {mc_skate:.2f} mm/f</span>
          <span class="v235-pill {mc_torque_cls}">HMC Torque: {mc_torque:.2f} / 1.25 N&middot;m</span>
          <span class="v235-pill {mc_bio_cls}">{mc_bio_txt}</span>
        </div>
        <div class="v235-svg-wrap">
          <svg id="mocap-volume-svg" viewBox="0 0 760 240" width="100%" height="240" role="img" aria-label="Motion Capture Overhead Optical Camera Ring, Capture Volume Frustum, Triangulation RMSE Gauge, Foot-Skate Bar, HMC Cervical Torque Arc and Biometric Consent Badge"></svg>
        </div>
        <div class="v235-actions">
          <label for="v235-mocap-scene-select">Scene:
            <select id="v235-mocap-scene-select" class="v235-scene-select" onchange="renderV235MocapVolumeSVG(parseInt(this.value, 10))">{mc_opts}</select>
          </label>
          <div>
            <button type="button" class="v235-btn" onclick="window.downloadV235MocapVolumeCSV()">Download MoCap QA CSV</button>
            <button type="button" class="v235-btn" onclick="window.downloadV235MocapVolumeJSON()">Download Manifest JSON</button>
          </div>
        </div>
      </div>
    </div>
    """


def build_v235_hud_js(
    bible_or_rf: Any,
    mocap_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds JavaScript controllers and interactive SVG visualizations for RF Spectrum & MoCap Volume HUDs."""
    if isinstance(bible_or_rf, dict) and mocap_state is not None:
        rf_state = bible_or_rf
        mc_state = mocap_state
    else:
        rf_state = synthesize_v235_rf_spectrum_state(bible_or_rf)
        mc_state = synthesize_v235_mocap_volume_state(bible_or_rf)

    js_template = r"""
    window.v235RfSpectrumData = __RF_SPECTRUM_JSON__;
    window.v235MocapVolumeData = __MOCAP_VOLUME_JSON__;
    window.v235AppVersion = __APP_VERSION__;

    window.v235RfSpectrumOpen = false;
    window.v235MocapVolumeOpen = false;
    window.v235LastFocus = null;
    window._v235Initialized = false;
    window.v235ActiveScene = 1;

    function _v235Num(v, fb) {
      if (v === null || v === '' || v === undefined || typeof v === 'boolean') return fb;
      const n = Number(v);
      return Number.isFinite(n) ? n : fb;
    }

    function _v235Esc(val) {
      return String(val == null ? '' : val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function _v235IsInsideV235Modal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(el.closest('#modal-rf-spectrum') || el.closest('#modal-mocap-volume'));
    }

    function _v235IsInsideAnyModal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(
        _v235IsInsideV235Modal(el) ||
        el.closest('[role="dialog"][aria-modal="true"]')
      );
    }

    function _v235CaptureOpenerFocus() {
      const active = document.activeElement;
      if (active && !_v235IsInsideAnyModal(active)) {
        window.v235LastFocus = active;
      }
    }

    function _v235RestoreOpenerFocus() {
      const target = window.v235LastFocus;
      window.v235LastFocus = null;
      if (target && typeof target.focus === 'function' && document.contains(target) && !_v235IsInsideAnyModal(target)) {
        try { target.focus(); } catch (_) {}
      }
    }

    function _v235SyncLauncherBtn(btnId, isOpen) {
      const btn = document.getElementById(btnId);
      if (!btn) return;
      btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      if (isOpen) btn.classList.add('active');
      else btn.classList.remove('active');
    }

    function _v235Notify(msg) {
      if (typeof window.showToast === 'function') {
        window.showToast(msg);
      } else {
        const toast = document.createElement('div');
        toast.className = 'cinema-toast';
        toast.textContent = msg;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 2200);
      }
    }

    function renderV235RfSpectrumSVG(sceneIdx) {
      const svg = document.getElementById('rf-spectrum-imd3-svg');
      if (!svg) return;
      const manifest = window.v235RfSpectrumData || {};
      const scenes = manifest.scenes || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="120" fill="#94a3b8" font-size="13">No RF spectrum coordination scenes configured</text>';
        return;
      }

      const modeStr = String(manifest.storytelling_mode || 'A').trim().toUpperCase();
      const isModeB = modeStr.startsWith('B');
      const minFadeThresh = _v235Num(manifest.min_fade_threshold_db, isModeB ? 20.0 : 15.0);
      const maxDriftThresh = _v235Num(manifest.max_drift_threshold_frames, isModeB ? 0.10 : 0.50);
      const driftInclusive = manifest.drift_threshold_inclusive !== undefined ? Boolean(manifest.drift_threshold_inclusive) : isModeB;

      const channels = Array.isArray(sc.channels) ? sc.channels : [];
      const genlock = sc.genlock || {};
      const imd3Count = _v235Num(sc.imd3_collision_count, 0);
      const minFade = _v235Num(sc.min_fade_margin_db, 0.0);
      const fccOk = Boolean(sc.fcc_band_compliant) && channels.length > 0;
      const driftFrames = _v235Num(
        genlock.projected_drift_frames !== undefined ? genlock.projected_drift_frames : genlock.drift_frames,
        0.0
      );
      const ptpOffsetNs = _v235Num(genlock.ptp_offset_ns, 0.0);
      const wcKhz = _v235Num(genlock.word_clock_khz, 48.0);
      const refFps = _v235Num(genlock.reference_fps !== undefined ? genlock.reference_fps : genlock.tc_fps, 24.0);
      const violations = Array.isArray(sc.violations) ? sc.violations : [];

      const fadeOk = minFade >= minFadeThresh;
      const driftOk = driftInclusive ? (driftFrames <= maxDriftThresh) : (driftFrames < maxDriftThresh);
      const cleared =
        String(sc.clearance_status || '').toUpperCase() === 'CLEARED' &&
        fccOk &&
        imd3Count === 0 &&
        fadeOk &&
        driftOk &&
        violations.length === 0;
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Left UHF plot: 470-698 MHz (x=24..314, width=290px)
      // 608 MHz boundary -> x = 24 + ((608 - 470) / 228) * 290 = 200
      const plotX = 24;
      const plotW = 290;
      const plotY = 56;
      const plotH = 112;
      const freqMin = 470.0;
      const freqMax = 698.0;
      const exclX = Math.round(plotX + ((608.0 - freqMin) / (freqMax - freqMin)) * plotW);
      const exclW = plotX + plotW - exclX;

      // Dedicated SHF / ISM Legal Band strip for carriers > 700 MHz (x=322..424, width=102px)
      const shfX = 322;
      const shfW = 102;
      const uhfChannels = [];
      const shfChannels = [];
      channels.forEach((ch) => {
        const f = _v235Num(ch.frequency_mhz, 520.0);
        if (f > 700.0) shfChannels.push(ch);
        else uhfChannels.push(ch);
      });

      const baseY = plotY + plotH - 8;
      let uhfSpikesHtml = '';
      uhfChannels.forEach((ch, idx) => {
        const freq = _v235Num(ch.frequency_mhz, 520.0);
        const clamped = Math.max(freqMin, Math.min(freqMax, freq));
        const cx = Math.round(plotX + ((clamped - freqMin) / (freqMax - freqMin)) * plotW);
        const fade = _v235Num(ch.fade_margin_db, 20.0);
        const spikeH = Math.max(20, Math.min(82, Math.round((Math.min(35, Math.max(0, fade)) / 35) * 82)));
        const inBadBand = Boolean(ch.in_prohibited_band) || (freq >= 608.0 && freq <= 698.0) || ch.fcc_part74_legal === false;
        const col = inBadBand ? '#ef4444' : (fade < minFadeThresh ? '#f59e0b' : '#38bdf8');
        const topY = baseY - spikeH;
        const labelY = idx % 2 === 0 ? topY - 4 : Math.max(plotY + 14, topY + 12);
        uhfSpikesHtml +=
          '<line x1="' + cx + '" y1="' + baseY + '" x2="' + cx + '" y2="' + topY + '" stroke="' + col + '" stroke-width="2.5"/>' +
          '<circle cx="' + cx + '" cy="' + topY + '" r="3.2" fill="' + col + '"/>' +
          '<text x="' + cx + '" y="' + labelY + '" text-anchor="middle" fill="' + col + '" font-size="8" font-family="monospace">' + freq.toFixed(1) + '</text>';
      });

      let shfSpikesHtml = '';
      shfChannels.forEach((ch, idx) => {
        const freq = _v235Num(ch.frequency_mhz, 2400.0);
        const slotW = shfW / Math.max(1, shfChannels.length);
        const cx = Math.round(shfX + slotW * (idx + 0.5));
        const fade = _v235Num(ch.fade_margin_db, 20.0);
        const spikeH = Math.max(20, Math.min(72, Math.round((Math.min(35, Math.max(0, fade)) / 35) * 72)));
        const inBadBand = Boolean(ch.in_prohibited_band) || ch.fcc_part74_legal === false;
        const col = inBadBand ? '#ef4444' : (fade < minFadeThresh ? '#f59e0b' : '#10b981');
        const topY = baseY - spikeH;
        const freqTag = freq >= 1000.0 ? (freq / 1000.0).toFixed(2) + 'G' : freq.toFixed(0) + 'M';
        const labelY = idx % 2 === 0 ? topY - 4 : Math.max(plotY + 26, topY + 11);
        shfSpikesHtml +=
          '<line x1="' + cx + '" y1="' + baseY + '" x2="' + cx + '" y2="' + topY + '" stroke="' + col + '" stroke-width="2.5"/>' +
          '<circle cx="' + cx + '" cy="' + topY + '" r="3.2" fill="' + col + '"/>' +
          '<text x="' + cx + '" y="' + labelY + '" text-anchor="middle" fill="' + col + '" font-size="8" font-family="monospace">' + freqTag + '</text>';
      });
      if (!shfChannels.length) {
        shfSpikesHtml = '<text x="' + (shfX + Math.round(shfW / 2)) + '" y="' + (plotY + 64) + '" text-anchor="middle" fill="#64748b" font-size="8.5" font-family="monospace">No &gt;700MHz</text>';
      }

      // Fade margin gauge (0 to 35 dB, Mode-aware threshold 15 dB Mode A / 20 dB Mode B)
      const fadeW = Math.min(280, Math.max(4, Math.round((Math.min(35, Math.max(0, minFade)) / 35) * 280)));
      const fadeThreshX = 444 + Math.round((minFadeThresh / 35.0) * 280);
      const fadeCol = fadeOk ? '#10b981' : '#ef4444';

      // PTP/Genlock drift meter (Mode-aware scale: 0 to 0.60 f for Mode A, 0 to 0.25 f for Mode B)
      const driftScaleMax = isModeB ? 0.25 : 0.60;
      const driftW = Math.min(280, Math.max(4, Math.round((Math.min(driftScaleMax, Math.max(0, driftFrames)) / driftScaleMax) * 280)));
      const driftThreshX = 444 + Math.round((Math.min(driftScaleMax, maxDriftThresh) / driftScaleMax) * 280);
      const driftCol = driftOk ? '#10b981' : '#ef4444';
      const imd3Col = imd3Count === 0 ? '#10b981' : '#ef4444';
      const driftOp = driftInclusive ? '&le;' : '&lt;';

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="240" fill="#0b0e15"/>' +
        '<text x="24" y="26" fill="#38bdf8" font-size="13" font-family="monospace">SCENE ' + _v235Esc(sc.scene_index) + ' | MODE ' + _v235Esc(modeStr) + ' | ' + channels.length + ' ACTIVE CARRIERS (' + uhfChannels.length + ' UHF / ' + shfChannels.length + ' SHF)</text>' +
        '<rect x="612" y="10" width="124" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="674" y="26" text-anchor="middle" fill="' + badgeColor + '" font-size="11" font-family="monospace">' + _v235Esc(sc.clearance_status) + '</text>' +

        // UHF 470-698 MHz Spectrum Chart
        '<text x="24" y="48" fill="#cbd5e1" font-size="10" font-family="monospace">UHF 470-608 MHz &bull; 608-698 MHz Red Excl.</text>' +
        '<rect x="' + plotX + '" y="' + plotY + '" width="' + plotW + '" height="' + plotH + '" rx="4" fill="#0f172a" stroke="#1e293b"/>' +
        '<rect x="' + exclX + '" y="' + (plotY + 1) + '" width="' + (exclW - 1) + '" height="' + (plotH - 2) + '" fill="#ef4444" fill-opacity="0.22"/>' +
        '<line x1="' + exclX + '" y1="' + plotY + '" x2="' + exclX + '" y2="' + (plotY + plotH) + '" stroke="#ef4444" stroke-width="1.5" stroke-dasharray="3 3"/>' +
        '<text x="' + (exclX + Math.round(exclW / 2)) + '" y="' + (plotY + 16) + '" text-anchor="middle" fill="#fca5a5" font-size="8.5" font-family="monospace">PROHIBITED</text>' +
        '<text x="' + (exclX + Math.round(exclW / 2)) + '" y="' + (plotY + 27) + '" text-anchor="middle" fill="#fca5a5" font-size="8" font-family="monospace">608-698</text>' +
        '<line x1="' + (plotX + 4) + '" y1="' + baseY + '" x2="' + (plotX + plotW - 4) + '" y2="' + baseY + '" stroke="#334155" stroke-width="1"/>' +
        uhfSpikesHtml +
        '<text x="26" y="182" fill="#94a3b8" font-size="8.5" font-family="monospace">470</text>' +
        '<text x="' + (exclX - 16) + '" y="182" fill="#fca5a5" font-size="8.5" font-family="monospace">608</text>' +
        '<text x="292" y="182" fill="#94a3b8" font-size="8.5" font-family="monospace">698</text>' +

        // Dedicated SHF / ISM Legal Band Zone (> 700 MHz)
        '<text x="' + shfX + '" y="48" fill="#6ee7b7" font-size="10" font-family="monospace">SHF / ISM Legal</text>' +
        '<rect x="' + shfX + '" y="' + plotY + '" width="' + shfW + '" height="' + plotH + '" rx="4" fill="#0f172a" stroke="#10b981" stroke-opacity="0.45"/>' +
        '<text x="' + (shfX + Math.round(shfW / 2)) + '" y="' + (plotY + 14) + '" text-anchor="middle" fill="#6ee7b7" font-size="7.5" font-family="monospace">DECT/2.4G/5-6G</text>' +
        '<line x1="' + (shfX + 4) + '" y1="' + baseY + '" x2="' + (shfX + shfW - 4) + '" y2="' + baseY + '" stroke="#334155" stroke-width="1"/>' +
        shfSpikesHtml +
        '<text x="' + (shfX + Math.round(shfW / 2)) + '" y="182" text-anchor="middle" fill="#6ee7b7" font-size="8.5" font-family="monospace">&gt;700 MHz OK</text>' +

        // IMD3 Collision Indicator
        '<rect x="444" y="48" width="280" height="32" rx="6" fill="' + imd3Col + '" fill-opacity="0.14" stroke="' + imd3Col + '"/>' +
        '<text x="456" y="68" fill="' + imd3Col + '" font-size="11" font-family="monospace">IMD3 (2f1-f2): ' + (imd3Count === 0 ? '0 COLLISIONS [CLEAN]' : imd3Count + ' COLLISION(S) [HOLD]') + '</text>' +

        // Fade Margin Gauge
        '<text x="444" y="102" fill="#cbd5e1" font-size="11" font-family="monospace">Min Fade: ' + minFade.toFixed(1) + ' dB (Mode ' + _v235Esc(modeStr) + ' &ge;' + minFadeThresh.toFixed(1) + ' dB)</text>' +
        '<rect x="444" y="110" width="280" height="12" rx="3" fill="#1e293b"/>' +
        '<rect x="444" y="110" width="' + fadeW + '" height="12" rx="3" fill="' + fadeCol + '"/>' +
        '<line x1="' + fadeThreshX + '" y1="106" x2="' + fadeThreshX + '" y2="126" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="2 2"/>' +

        // PTP / Genlock Drift Meter
        '<text x="444" y="148" fill="#cbd5e1" font-size="11" font-family="monospace">Genlock Drift: ' + driftFrames.toFixed(3) + ' f (Mode ' + _v235Esc(modeStr) + ' ' + driftOp + maxDriftThresh.toFixed(2) + ' f)</text>' +
        '<rect x="444" y="156" width="280" height="12" rx="3" fill="#1e293b"/>' +
        '<rect x="444" y="156" width="' + driftW + '" height="12" rx="3" fill="' + driftCol + '"/>' +
        '<line x1="' + driftThreshX + '" y1="152" x2="' + driftThreshX + '" y2="172" stroke="#ef4444" stroke-width="1.5" stroke-dasharray="2 2"/>' +

        // Footer telemetry
        '<line x1="24" y1="196" x2="736" y2="196" stroke="#1f2937" stroke-width="1"/>' +
        '<text x="24" y="214" fill="#cbd5e1" font-size="10.5" font-family="monospace">Sync: ' + _v235Esc(genlock.sync_source || genlock.sync_protocol || 'tri_level_bb_master') + ' | FPS: ' + refFps.toFixed(2) + ' | WC: ' + wcKhz.toFixed(1) + ' kHz | ST2059: ' + (genlock.st2059_locked ? 'LOCKED' : 'UNLOCKED') + ' (' + ptpOffsetNs.toFixed(0) + ' ns)</text>' +
        '<text x="24" y="231" fill="' + (violations.length ? '#fca5a5' : '#94a3b8') + '" font-size="10.5" font-family="monospace">FCC Band: ' + (fccOk ? 'COMPLIANT' : 'HOLD / VIOLATION') + ' | Violations: ' + (violations.length ? _v235Esc(violations[0]) : 'None') + '</text>';
    }

    function renderV235MocapVolumeSVG(sceneIdx) {
      const svg = document.getElementById('mocap-volume-svg');
      if (!svg) return;
      const manifest = window.v235MocapVolumeData || {};
      const scenes = manifest.scenes || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="120" fill="#94a3b8" font-size="13">No motion capture volume scenes configured</text>';
        return;
      }

      const modeStr = String(manifest.storytelling_mode || 'A').trim().toUpperCase();
      const isModeB = modeStr.startsWith('B');
      const maxRmseThresh = _v235Num(manifest.max_rmse_threshold_mm, isModeB ? 0.35 : 0.50);
      const maxSkateThresh = _v235Num(manifest.max_foot_skate_threshold_mm_per_frame, isModeB ? 1.0 : 2.0);
      const maxTorqueThresh = _v235Num(manifest.max_hmc_torque_threshold_nm, 1.25);

      const vol = sc.volume || {};
      const rigs = Array.isArray(sc.retarget_rigs) ? sc.retarget_rigs : [];
      const camCount = Math.max(0, _v235Num(vol.camera_count, 0));
      const capFps = _v235Num(vol.capture_fps, 120.0);
      const volW = _v235Num(vol.volume_width_m, 10.0);
      const volD = _v235Num(vol.volume_depth_m, 12.0);
      const volH = _v235Num(vol.volume_height_m, 5.0);
      const rmse = _v235Num(vol.triangulation_rmse_mm, 0.0);
      const footSkate = _v235Num(sc.max_foot_skate_mm_per_frame, 0.0);
      const hmcTorque = _v235Num(sc.max_hmc_torque_nm, 0.0);
      const consentOk = Boolean(sc.all_biometric_consents_verified) && rigs.length > 0;
      const markerCount = _v235Num(vol.marker_count, 0);
      const violations = Array.isArray(sc.violations) ? sc.violations : [];

      const rmseOk = rmse <= maxRmseThresh;
      const skateOk = footSkate <= maxSkateThresh;
      const torqueOk = hmcTorque <= maxTorqueThresh;
      const cleared =
        String(sc.clearance_status || '').toUpperCase() === 'CLEARED' &&
        consentOk &&
        rmseOk &&
        skateOk &&
        torqueOk &&
        violations.length === 0;
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Overhead Optical Camera Ring & Capture Volume Frustum (center 126, 118, radius 58)
      const ringCx = 126;
      const ringCy = 118;
      const ringR = 58;
      const visCams = Math.min(32, Math.max(0, Math.round(camCount)));
      let camRingHtml = '';
      for (let i = 0; i < visCams; i++) {
        const ang = (i / visCams) * Math.PI * 2 - Math.PI / 2;
        const x = (ringCx + Math.cos(ang) * ringR).toFixed(1);
        const y = (ringCy + Math.sin(ang) * ringR).toFixed(1);
        const ix = (ringCx + Math.cos(ang) * 20).toFixed(1);
        const iy = (ringCy + Math.sin(ang) * 20).toFixed(1);
        camRingHtml +=
          '<line x1="' + x + '" y1="' + y + '" x2="' + ix + '" y2="' + iy + '" stroke="#38bdf8" stroke-opacity="0.22" stroke-width="1"/>' +
          '<circle cx="' + x + '" cy="' + y + '" r="3" fill="#38bdf8" stroke="#0b0e15" stroke-width="0.8"/>';
      }

      // Triangulation RMSE Gauge (0 to 1.50 mm, Mode-aware gate 0.50 Mode A / 0.35 Mode B)
      const rmseScaleMax = 1.50;
      const rmseW = Math.min(250, Math.max(4, Math.round((Math.min(rmseScaleMax, Math.max(0, rmse)) / rmseScaleMax) * 250)));
      const rmseGateX = 248 + Math.round((Math.min(rmseScaleMax, maxRmseThresh) / rmseScaleMax) * 250);
      const rmseCol = rmseOk ? '#10b981' : (rmse <= 0.80 ? '#f59e0b' : '#ef4444');

      // Foot-Skate mm/frame Bar (0 to 4.0 mm/f, Mode-aware gate 2.0 Mode A / 1.0 Mode B)
      const skateScaleMax = 4.0;
      const skateW = Math.min(250, Math.max(4, Math.round((Math.min(skateScaleMax, Math.max(0, footSkate)) / skateScaleMax) * 250)));
      const skateGateX = 248 + Math.round((Math.min(skateScaleMax, maxSkateThresh) / skateScaleMax) * 250);
      const skateCol = skateOk ? '#10b981' : '#ef4444';

      // HMC Cervical Torque Semicircular Arc (0 to 2.00 N*m scale, ergonomic limit 1.25 N*m)
      const arcCx = 636;
      const arcCy = 136;
      const arcR = 54;
      const torqueMax = 2.0;
      const torqueFrac = Math.min(1.0, Math.max(0.0, hmcTorque / torqueMax));
      const endAng = Math.PI + torqueFrac * Math.PI;
      const arcStartX = (arcCx - arcR).toFixed(1);
      const arcStartY = arcCy.toFixed(1);
      const arcEndX = (arcCx + Math.cos(endAng) * arcR).toFixed(1);
      const arcEndY = (arcCy + Math.sin(endAng) * arcR).toFixed(1);
      const limitAng = Math.PI + (Math.min(torqueMax, maxTorqueThresh) / torqueMax) * Math.PI;
      const limX1 = (arcCx + Math.cos(limitAng) * (arcR - 6)).toFixed(1);
      const limY1 = (arcCy + Math.sin(limitAng) * (arcR - 6)).toFixed(1);
      const limX2 = (arcCx + Math.cos(limitAng) * (arcR + 6)).toFixed(1);
      const limY2 = (arcCy + Math.sin(limitAng) * (arcR + 6)).toFixed(1);
      const torqueCol = torqueOk ? '#10b981' : '#ef4444';
      const consentCol = consentOk ? '#10b981' : '#ef4444';

      const primaryRig = rigs[0]
        ? (_v235Esc(rigs[0].performer_id) + ' (' + _v235Esc(rigs[0].skeleton_profile) + ' | ' + _v235Esc(rigs[0].consent_token) + ')')
        : 'No active retarget rigs';

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="240" fill="#0b0e15"/>' +
        '<text x="24" y="26" fill="#38bdf8" font-size="13" font-family="monospace">SCENE ' + _v235Esc(sc.scene_index) + ' | MODE ' + _v235Esc(modeStr) + ' | ' + _v235Esc(sc.modality).toUpperCase() + ' | ' + camCount + ' CAM @ ' + capFps.toFixed(0) + ' FPS</text>' +
        '<rect x="612" y="10" width="124" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="674" y="26" text-anchor="middle" fill="' + badgeColor + '" font-size="11" font-family="monospace">' + _v235Esc(sc.clearance_status) + '</text>' +

        // Overhead Camera Ring & Capture Volume Frustum
        '<text x="24" y="48" fill="#cbd5e1" font-size="10.5" font-family="monospace">Overhead Ring &amp; Volume (' + volW.toFixed(1) + 'x' + volD.toFixed(1) + 'x' + volH.toFixed(1) + 'm)</text>' +
        '<rect x="24" y="54" width="204" height="130" rx="6" fill="#0f172a" stroke="#1e293b"/>' +
        '<circle cx="' + ringCx + '" cy="' + ringCy + '" r="' + ringR + '" fill="none" stroke="#334155" stroke-width="1.5" stroke-dasharray="4 3"/>' +
        '<rect x="' + (ringCx - 26) + '" y="' + (ringCy - 20) + '" width="52" height="40" rx="3" fill="#38bdf8" fill-opacity="0.16" stroke="#38bdf8" stroke-width="1.2"/>' +
        camRingHtml +
        '<text x="' + ringCx + '" y="' + (ringCy + 4) + '" text-anchor="middle" fill="#e2e8f0" font-size="9" font-family="monospace">VOL</text>' +

        // Triangulation RMSE Gauge
        '<text x="248" y="64" fill="#cbd5e1" font-size="11" font-family="monospace">Triangulation RMSE: ' + rmse.toFixed(3) + ' mm (Mode ' + _v235Esc(modeStr) + ' &le;' + maxRmseThresh.toFixed(2) + ')</text>' +
        '<rect x="248" y="72" width="250" height="12" rx="3" fill="#1e293b"/>' +
        '<rect x="248" y="72" width="' + rmseW + '" height="12" rx="3" fill="' + rmseCol + '"/>' +
        '<line x1="' + rmseGateX + '" y1="68" x2="' + rmseGateX + '" y2="88" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="2 2"/>' +

        // Foot-Skate mm/frame Bar
        '<text x="248" y="114" fill="#cbd5e1" font-size="11" font-family="monospace">Foot-Skate: ' + footSkate.toFixed(2) + ' mm/f (Mode ' + _v235Esc(modeStr) + ' &le;' + maxSkateThresh.toFixed(2) + ')</text>' +
        '<rect x="248" y="122" width="250" height="12" rx="3" fill="#1e293b"/>' +
        '<rect x="248" y="122" width="' + skateW + '" height="12" rx="3" fill="' + skateCol + '"/>' +
        '<line x1="' + skateGateX + '" y1="118" x2="' + skateGateX + '" y2="138" stroke="#ef4444" stroke-width="1.5" stroke-dasharray="2 2"/>' +

        // Biometric Consent Badge
        '<rect x="248" y="152" width="250" height="30" rx="6" fill="' + consentCol + '" fill-opacity="0.15" stroke="' + consentCol + '"/>' +
        '<text x="373" y="171" text-anchor="middle" fill="' + consentCol + '" font-size="11" font-family="monospace">' + (consentOk ? 'SAG-AFTRA BIOMETRIC: VERIFIED' : 'BIOMETRIC CONSENT HOLD') + '</text>' +

        // HMC Cervical Torque Arc (Limit 1.25 N*m)
        '<text x="636" y="64" text-anchor="middle" fill="#cbd5e1" font-size="11" font-family="monospace">HMC Cervical Torque</text>' +
        '<path d="M ' + (arcCx - arcR) + ' ' + arcCy + ' A ' + arcR + ' ' + arcR + ' 0 0 1 ' + (arcCx + arcR) + ' ' + arcCy + '" fill="none" stroke="#1e293b" stroke-width="10" stroke-linecap="round"/>' +
        '<path d="M ' + arcStartX + ' ' + arcStartY + ' A ' + arcR + ' ' + arcR + ' 0 0 1 ' + arcEndX + ' ' + arcEndY + '" fill="none" stroke="' + torqueCol + '" stroke-width="10" stroke-linecap="round"/>' +
        '<line x1="' + limX1 + '" y1="' + limY1 + '" x2="' + limX2 + '" y2="' + limY2 + '" stroke="#ef4444" stroke-width="2"/>' +
        '<text x="636" y="132" text-anchor="middle" fill="' + torqueCol + '" font-size="14" font-weight="bold" font-family="monospace">' + hmcTorque.toFixed(2) + ' N&middot;m</text>' +
        '<text x="636" y="154" text-anchor="middle" fill="#94a3b8" font-size="9.5" font-family="monospace">Limit: ' + maxTorqueThresh.toFixed(2) + ' N&middot;m</text>' +

        // Footer telemetry
        '<line x1="24" y1="196" x2="736" y2="196" stroke="#1f2937" stroke-width="1"/>' +
        '<text x="24" y="214" fill="#cbd5e1" font-size="10.5" font-family="monospace">Rigs (' + rigs.length + '): ' + primaryRig + ' | Markers: ' + _v235Esc(markerCount) + '</text>' +
        '<text x="24" y="231" fill="' + (violations.length ? '#fca5a5' : '#94a3b8') + '" font-size="10.5" font-family="monospace">Violations: ' + (violations.length ? _v235Esc(violations[0]) : 'None — Capture Volume &amp; Biometrics Cleared') + '</text>';
    }

    function toggleV235RfSpectrumHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-rf-spectrum');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v235RfSpectrumOpen;
      if (willOpen && !window.v235RfSpectrumOpen) {
        _v235CaptureOpenerFocus();
        closeAllV235HUDs('rfspectrum', false);
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('modal-rf-spectrum');
        window.v235RfSpectrumOpen = true;
        modal.classList.add('open');
        _v235SyncLauncherBtn('btn-rf-spectrum-animatic', true);
        const sel = document.getElementById('v235-rf-scene-select');
        renderV235RfSpectrumSVG(sel ? parseInt(sel.value, 10) : window.v235ActiveScene || 1);
        const dlg = modal.querySelector('.v235-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v235RfSpectrumOpen) {
        window.v235RfSpectrumOpen = false;
        modal.classList.remove('open');
        _v235SyncLauncherBtn('btn-rf-spectrum-animatic', false);
        if (restoreFocus !== false && !isV235HudOpen()) {
          _v235RestoreOpenerFocus();
        }
      }
    }

    function toggleV235MocapVolumeHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-mocap-volume');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v235MocapVolumeOpen;
      if (willOpen && !window.v235MocapVolumeOpen) {
        _v235CaptureOpenerFocus();
        closeAllV235HUDs('mocapvolume', false);
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('modal-mocap-volume');
        window.v235MocapVolumeOpen = true;
        modal.classList.add('open');
        _v235SyncLauncherBtn('btn-mocap-volume-animatic', true);
        const sel = document.getElementById('v235-mocap-scene-select');
        renderV235MocapVolumeSVG(sel ? parseInt(sel.value, 10) : window.v235ActiveScene || 1);
        const dlg = modal.querySelector('.v235-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v235MocapVolumeOpen) {
        window.v235MocapVolumeOpen = false;
        modal.classList.remove('open');
        _v235SyncLauncherBtn('btn-mocap-volume-animatic', false);
        if (restoreFocus !== false && !isV235HudOpen()) {
          _v235RestoreOpenerFocus();
        }
      }
    }

    function isV235HudOpen() {
      return Boolean(window.v235RfSpectrumOpen || window.v235MocapVolumeOpen);
    }

    function closeAllV235HUDs(except, restoreFocus) {
      const shouldRestore = restoreFocus !== false;
      if (except !== 'rfspectrum' && except !== 'modal-rf-spectrum' && window.v235RfSpectrumOpen) {
        toggleV235RfSpectrumHUD(false, false);
      }
      if (except !== 'mocapvolume' && except !== 'modal-mocap-volume' && window.v235MocapVolumeOpen) {
        toggleV235MocapVolumeHUD(false, false);
      }
      if (shouldRestore && !isV235HudOpen()) {
        _v235RestoreOpenerFocus();
      }
    }

    function sanitizeCsvV235(val) {
      const raw = String(val == null ? '' : val);
      const trimmed = raw.replace(/^[ \t\r\n]+/, '');
      const needsPrefix =
        (trimmed.length > 0 && (trimmed[0] === '=' || trimmed[0] === '+' || trimmed[0] === '-' || trimmed[0] === '@')) ||
        raw.startsWith('\t') ||
        raw.startsWith('\r');
      const safe = needsPrefix ? ("'" + raw) : raw;
      if (/[",\r\n]/.test(safe)) {
        return '"' + safe.replace(/"/g, '""') + '"';
      }
      return safe;
    }

    function _v235DownloadBlob(filename, content, mimeType) {
      try {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (_) {}
    }

    window.toggleV235RfSpectrumHUD = toggleV235RfSpectrumHUD;
    window.openV235RfSpectrumHUD = function() { toggleV235RfSpectrumHUD(true); };
    window.closeV235RfSpectrumHUD = function() { toggleV235RfSpectrumHUD(false); };

    window.toggleV235MocapVolumeHUD = toggleV235MocapVolumeHUD;
    window.openV235MocapVolumeHUD = function() { toggleV235MocapVolumeHUD(true); };
    window.closeV235MocapVolumeHUD = function() { toggleV235MocapVolumeHUD(false); };

    window.isV235HudOpen = isV235HudOpen;
    window.closeAllV235HUDs = closeAllV235HUDs;
    window.renderV235RfSpectrumSVG = renderV235RfSpectrumSVG;
    window.renderV235MocapVolumeSVG = renderV235MocapVolumeSVG;

    window.downloadV235RfSpectrumCSV = function() {
      const scenes = (window.v235RfSpectrumData && window.v235RfSpectrumData.scenes) || [];
      const header = ['Scene', 'ChannelID', 'Department', 'DeviceRole', 'BandClass', 'Frequency(MHz)', 'TxPower(mW)', 'FadeMargin(dB)', 'IMD3Collisions', 'GenlockDrift(f)', 'FCCCompliant', 'Status'];
      const rows = [header.map(sanitizeCsvV235).join(',')];
      scenes.forEach((s) => {
        const gl = s.genlock || {};
        const chs = Array.isArray(s.channels) && s.channels.length ? s.channels : [{ channel_id: 'NONE', department: 'None', device_role: 'None', band_class: 'none', frequency_mhz: 0, tx_power_mw: 0, fade_margin_db: s.min_fade_margin_db }];
        chs.forEach((c) => {
          rows.push([
            s.scene_index, c.channel_id, c.department, c.device_role, c.band_class, c.frequency_mhz,
            c.tx_power_mw, c.fade_margin_db, s.imd3_collision_count,
            gl.projected_drift_frames !== undefined ? gl.projected_drift_frames : gl.drift_frames,
            s.fcc_band_compliant, s.clearance_status
          ].map(sanitizeCsvV235).join(','));
        });
      });
      _v235DownloadBlob('rf_spectrum_genlock_coordination.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v235Notify('Exported rf_spectrum_genlock_coordination.csv');
    };

    window.downloadV235RfSpectrumJSON = function() {
      _v235DownloadBlob('rf_spectrum_manifest.json', JSON.stringify(window.v235RfSpectrumData || {}, null, 2), 'application/json;charset=utf-8');
      _v235Notify('Exported rf_spectrum_manifest.json');
    };

    window.downloadV235MocapVolumeCSV = function() {
      const scenes = (window.v235MocapVolumeData && window.v235MocapVolumeData.scenes) || [];
      const header = ['Scene', 'Modality', 'Cameras', 'FPS', 'TriangulationRMSE(mm)', 'PerformerID', 'SkeletonProfile', 'FootSkate(mm/f)', 'HMCTorque(Nm)', 'BiometricConsent', 'ConsentToken', 'Status'];
      const rows = [header.map(sanitizeCsvV235).join(',')];
      scenes.forEach((s) => {
        const vol = s.volume || {};
        const rigs = Array.isArray(s.retarget_rigs) && s.retarget_rigs.length ? s.retarget_rigs : [{ performer_id: 'NONE', skeleton_profile: 'none', foot_skate_mm_per_frame: s.max_foot_skate_mm_per_frame, hmc_torque_nm: s.max_hmc_torque_nm, biometric_consent_verified: false, consent_token: 'REVOKED / HOLD' }];
        rigs.forEach((r) => {
          rows.push([
            s.scene_index, s.modality, vol.camera_count, vol.capture_fps,
            vol.triangulation_rmse_mm, r.performer_id, r.skeleton_profile,
            r.foot_skate_mm_per_frame, r.hmc_torque_nm,
            r.biometric_consent_verified, r.consent_token, s.clearance_status
          ].map(sanitizeCsvV235).join(','));
        });
      });
      _v235DownloadBlob('mocap_volume_retargeting_qa.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v235Notify('Exported mocap_volume_retargeting_qa.csv');
    };

    window.downloadV235MocapVolumeJSON = function() {
      _v235DownloadBlob('mocap_volume_manifest.json', JSON.stringify(window.v235MocapVolumeData || {}, null, 2), 'application/json;charset=utf-8');
      _v235Notify('Exported mocap_volume_manifest.json');
    };

    function initV235HUDs() {
      if (window._v235Initialized) return;
      window._v235Initialized = true;

      renderV235RfSpectrumSVG(1);
      renderV235MocapVolumeSVG(1);

      // Backdrop click-to-close handlers
      const rfModal = document.getElementById('modal-rf-spectrum');
      if (rfModal) {
        rfModal.addEventListener('click', (e) => {
          if (e.target === rfModal) toggleV235RfSpectrumHUD(false, true);
        });
      }
      const mcModal = document.getElementById('modal-mocap-volume');
      if (mcModal) {
        mcModal.addEventListener('click', (e) => {
          if (e.target === mcModal) toggleV235MocapVolumeHUD(false, true);
        });
      }

      const modalEntries = [
        {
          id: 'modal-rf-spectrum',
          open: () => toggleV235RfSpectrumHUD(true),
          close: () => toggleV235RfSpectrumHUD(false),
          isOpen: () => Boolean(window.v235RfSpectrumOpen),
          toggleFn: toggleV235RfSpectrumHUD,
          closeFn: () => toggleV235RfSpectrumHUD(false),
          isOpenFn: () => Boolean(window.v235RfSpectrumOpen)
        },
        {
          id: 'modal-mocap-volume',
          open: () => toggleV235MocapVolumeHUD(true),
          close: () => toggleV235MocapVolumeHUD(false),
          isOpen: () => Boolean(window.v235MocapVolumeOpen),
          toggleFn: toggleV235MocapVolumeHUD,
          closeFn: () => toggleV235MocapVolumeHUD(false),
          isOpenFn: () => Boolean(window.v235MocapVolumeOpen)
        }
      ];

      if (typeof window.registerHudModal === 'function') {
        modalEntries.forEach((m) => window.registerHudModal(m));
      } else {
        window.__omniHudModals = window.__omniHudModals || [];
        modalEntries.forEach((m) => {
          const idx = window.__omniHudModals.findIndex((e) => e && e.id === m.id);
          if (idx >= 0) window.__omniHudModals[idx] = m;
          else window.__omniHudModals.push(m);
        });
      }

      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand({
          id: 'rfspectrumsync',
          name: 'RF Spectrum Coordination & Genlock Sync HUD',
          label: 'RF Spectrum Coordination & Genlock Sync HUD',
          key: 'Shift+F7',
          shortcut: 'Shift+F7',
          hotkey: 'Shift+F7',
          category: 'Audio & Sync',
          dept: 'Audio',
          fn: 'toggleV235RfSpectrumHUD',
          action: () => toggleV235RfSpectrumHUD()
        });
        window.registerHudCommand({
          id: 'mocapvolume',
          name: 'Motion Capture Volume & Retargeting QA HUD',
          label: 'Motion Capture Volume & Retargeting QA HUD',
          key: 'Shift+F8',
          shortcut: 'Shift+F8',
          hotkey: 'Shift+F8',
          category: 'VFX & Capture',
          dept: 'VFX',
          fn: 'toggleV235MocapVolumeHUD',
          action: () => toggleV235MocapVolumeHUD()
        });
      }

      if (typeof window.registerHudHotkey === 'function') {
        window.registerHudHotkey({
          key: 'F7',
          shiftKey: true,
          label: 'RF Spectrum Coordination & Genlock Sync HUD',
          fn: 'toggleV235RfSpectrumHUD'
        });
        window.registerHudHotkey({
          key: 'F8',
          shiftKey: true,
          label: 'Motion Capture Volume & Retargeting QA HUD',
          fn: 'toggleV235MocapVolumeHUD'
        });
      }

      // Playhead sync hook: keep active scene synchronized with animatic playhead
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? (evt.sceneIndex != null ? evt.sceneIndex : evt.scene) : evt);
        if (Number.isFinite(sIdx) && sIdx > 0) {
          window.v235ActiveScene = sIdx;
          if (window.v235RfSpectrumOpen) {
            const sel = document.getElementById('v235-rf-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV235RfSpectrumSVG(sIdx);
          }
          if (window.v235MocapVolumeOpen) {
            const sel = document.getElementById('v235-mocap-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV235MocapVolumeSVG(sIdx);
          }
        }
      });

      // Escape key listener only (centralized Shift+F7 / Shift+F8 dispatch lives in html_compiler.py)
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isV235HudOpen()) {
          closeAllV235HUDs('', true);
          e.stopPropagation();
          return;
        }
      });
    }

    window.initV235HUDs = initV235HUDs;
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initV235HUDs);
    } else {
      initV235HUDs();
    }
    """

    subs = {
        "__RF_SPECTRUM_JSON__": _escape_json_for_script(rf_state),
        "__MOCAP_VOLUME_JSON__": _escape_json_for_script(mc_state),
        "__APP_VERSION__": _escape_json_for_script(__version__),
    }
    return re.sub(
        r"__(?:RF_SPECTRUM_JSON|MOCAP_VOLUME_JSON|APP_VERSION)__",
        lambda m: subs[m.group(0)],
        js_template,
    )


def build_v235_hud_assets(bible: MasterProductionBible) -> Dict[str, str]:
    """Builds complete dictionary of CSS, HTML, JS, and launcher toolbar buttons for v235 HUDs."""
    rf_state = synthesize_v235_rf_spectrum_state(bible)
    mc_state = synthesize_v235_mocap_volume_state(bible)

    btn_rf = (
        '<button type="button" class="btn-animatic" id="btn-rf-spectrum-animatic" '
        'data-dept="audio" onclick="toggleV235RfSpectrumHUD()" '
        'aria-expanded="false" aria-controls="modal-rf-spectrum" '
        'title="RF Spectrum Coordination, IMD3 &amp; PTP/Genlock Sync (Shift+F7)">'
        "RF Sync [Shift+F7]</button>"
    )
    btn_mc = (
        '<button type="button" class="btn-animatic" id="btn-mocap-volume-animatic" '
        'data-dept="color" onclick="toggleV235MocapVolumeHUD()" '
        'aria-expanded="false" aria-controls="modal-mocap-volume" '
        'title="Motion Capture Volume Calibration &amp; Retargeting QA (Shift+F8)">'
        "MoCap [Shift+F8]</button>"
    )

    css_content = build_v235_hud_css()
    html_content = build_v235_hud_html(rf_state, mc_state)
    js_content = build_v235_hud_js(rf_state, mc_state)

    return {
        "css": css_content,
        "html": html_content,
        "modals_html": html_content,
        "js": js_content,
        "scripts_html": js_content,
        "launcher_rf_spectrum": btn_rf,
        "launcher_mocap_volume": btn_mc,
        "btn_rf_spectrum": btn_rf,
        "btn_mocap_volume": btn_mc,
        "toolbar_buttons": btn_rf + "\n" + btn_mc,
    }


# Alias exports matching both build_v235_* and compile_v235_* conventions
compile_v235_hud_styles = build_v235_hud_css
compile_v235_hud_markup = build_v235_hud_html
compile_v235_hud_html = build_v235_hud_html
compile_v235_hud_script = build_v235_hud_js
compile_v235_hud_bundle = build_v235_hud_assets
build_v235_hud_bundle = build_v235_hud_assets

__all__ = [
    "synthesize_v235_rf_spectrum_state",
    "synthesize_v235_mocap_volume_state",
    "build_v235_hud_css",
    "build_v235_hud_html",
    "build_v235_hud_js",
    "build_v235_hud_assets",
    "build_v235_hud_bundle",
    "compile_v235_hud_styles",
    "compile_v235_hud_markup",
    "compile_v235_hud_html",
    "compile_v235_hud_script",
    "compile_v235_hud_bundle",
]
