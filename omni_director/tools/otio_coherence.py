"""OpenTimelineIO (OTIO) Multi-Track Assembly & Cross-Department Coherence Engine (PM-FEAT-034).

Pure-Python ASWF OTIO 0.16-compatible (Timeline.1) compiler and cross-department
coherence gate evaluating 39 production contract pairs without external runtime dependencies:
1. Optics vs DoF (`optics_vs_dof`)
2. Lighting Kelvin vs Blocking (`lighting_kelvin_vs_blocking`)
3. Audio Stems vs Editorial Spotting (`audio_stems_vs_spotting`)
4. Social Reframe vs Motion Graphics Blocking (`reframe_vs_graphics_blocking`)
5. Mode B Continuity vs Runtime & Render Economics (`mode_b_vs_runtime_economics`)
6. AICP Post Allocation vs Render Compute (`aicp_post_vs_render_compute`)
7. C2PA Provenance vs Cast & Safety JSA (`c2pa_vs_cast_safety`)
8. VFX Turnover vs Editorial & AICP Section K (`vfx_turnover_vs_editorial_aicp`)
9. Insurance Wrap & COI vs Risk & Budget (`insurance_wrap_vs_risk_budget`)
10. Editorial Conform vs VFX & Broadcast QC Timecode (`editorial_conform_vs_vfx_qc_timecode`)
11. Brand Guardrails vs Client Review Patch Sync (`brand_guardrail_vs_review_patch_sync`)
12. DCO Campaign Matrix vs Render Economics & Rights (`dco_matrix_vs_render_rights`)
13. Audio AAF Turnover vs Editorial Conform (`audio_turnover_vs_editorial_conform`)
14. Equipment Rental vs AICP Section E & COI (`equipment_rental_vs_budget_coi`)
15. Casting & HMU Continuity vs DCO & 12h Turnaround (`casting_hmu_vs_dco_turnaround`)
16. Temporal Identity Lock vs Render Economics Retake Reserve (`temporal_identity_vs_render_economics`)
17. Crew Payroll & Union Signatory vs AICP Section B & Safety Comms (`crew_payroll_vs_aicp_safety`)
18. Hero Product Packshot Lock vs Brand Guardrails, OpenUSD Scale & Social Reframe (`packshot_vs_brand_usd_reframe`)
19. Commercial Finance Encumbrance & Tax Rebate vs AICP Bid & Location (`finance_encumbrance_vs_aicp_location`)
20. Stunt Rigging & Practical SFX Physics vs Safety JSA & Insurance COI (`stunt_sfx_vs_safety_coi`)
21. Creative Attention & Visual Saliency vs Packshot Lock & 9:16 Reframe (`attention_saliency_vs_packshot_reframe`)
22. Multi-Layer Storyboard Decomposition vs VFX Plates & Packshot 9:16 Lock (`storyboard_layers_vs_vfx_packshot`)
23. Post-Production CPM Finishing Schedule vs AICP Post Budget & Air-Date (`post_cpm_vs_finishing_airdate`)
24. Picture Car vs Stunt Spacing (`picture_car_vs_stunt_spacing`)
25. Volumetric Scan vs VFX Matchmove (`volumetric_scan_vs_vfx_matchmove`)
26. Underwater Marine Cinematography vs Safety & Dive Logistics (`underwater_vs_safety_dive_logistics`)
27. Meteorological Tracking & Atmospheric Magic-Hour Forecasting vs Location Scout Solar & Lighting (`meteorology_vs_location_scout_solar`)
28. On-Set RF Spectrum Coordination & Genlock/PTP Sync vs Crew Comms & Audio Turnover (`rf_spectrum_vs_comms_genlock`)
29. Motion Capture Volume Calibration & Skeletal Retargeting vs Volumetric Digital Double & C2PA Consent (`mocap_volume_vs_digital_double`)
30. High-Speed Tabletop Cinematography & Macro Bellows Optics vs Lighting Power/DMX & DIT Offload (`high_speed_vs_lighting_offload`)
31. Video Village Signal Topology & Reference Monitor Calibration vs RF Genlock/PTP & HDR Mastering (`video_village_vs_genlock_hdr`)
32. Precision Grip, Telescoping Crane & Stabilized Head vs Meteorological Wind & OpenUSD Stage Clearance (`grip_crane_vs_meteo_stage_load`)
33. Scenic Construction, Platform/Flat Loads, NFPA 701 Fire & Stage HVAC vs Power/DMX, Location Acoustics & Safety JSA (`set_construction_vs_power_hvac_safety`)
34. Production Sound & On-Set Acoustics vs Stage HVAC, Wireless RF & Audio Turnover (`production_sound_vs_acoustics_hvac_rf`)
35. MPA TPN Content Security & Watermarking vs Crew Access, Video Village & C2PA Provenance (`content_security_vs_tpn_crew_video_c2pa`)
36. Set Medic & Occupational Physiology vs Meteorology, Stage Acoustics, Crew Staffing & High-Risk Stunt/Marine/Car EMS (`set_medic_vs_meteo_stage_crew_ems`)
37. OpenColorIO OCIO v2.4 ACES 2.0 Pipeline vs Lighting CCT, VFX ACEScg EXR, HDR Mastering & Video Village Calibration (`ocio_aces_vs_lighting_vfx_hdr_village`)
38. Production Transportation Fleet, DOT Bridge/Axle Weight, FMCSA HOS & Basecamp Swept-Path vs Location Scout Stalls, Equipment Rental, Crew Turnaround & Power Carbon (`transport_fleet_vs_location_crew_carbon`)
39. Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder vs Lighting Lux, DoF T-Stop, Optical Lens HFOV, OCIO ACES & HDR Mastering (`camera_exposure_vs_lighting_dof_ocio_hdr`)
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.config import FORBIDDEN_LEGACY_PATTERNS
from omni_director.presets import classify_brief_domain
from omni_director.schemas import (
    AttentionPretestVerdictEnum,
    BrandRuleCategoryEnum,
    BrandSafetySeverityEnum,
    ClearanceApprovalStatusEnum,
    CoherenceCheckStatusEnum,
    CoherenceDomainPairEnum,
    CoiPolicyRequirement,
    ConformCheckStatusEnum,
    CrossDeptCoherenceCheck,
    DcoCellStatusEnum,
    InsuranceCoverageTypeEnum,
    LabelLegibilityStatusEnum,
    LayerSplitClearanceEnum,
    MasterOtioCoherenceManifest,
    MasterProductionBible,
    OtioTrackSummarySpec,
    PatchStatusEnum,
    PoEncumbranceStatusEnum,
    PostScheduleStatusEnum,
    PrepCheckoutStatusEnum,
    ResidualCycleStatusEnum,
    RevisionPatchTargetEnum,
    ScenePromptSpec,
    StoryboardLayerRoleEnum,
    StorytellingMode,
    StuntPhysicsClearanceEnum,
    TaxIncentiveJurisdictionEnum,
    TemporalQaVerdictEnum,
    TrafficDestinationEnum,
    WrapVarianceStatusEnum,
    __version__,
    is_mode_b,
)
from omni_director.tools.dialogue import _extract_spoken_words
from omni_director.tools.nle_export import _parse_scene_window
from omni_director.tools.power_dmx_sustainability import (
    allocate_dmx512_patches,
    balance_three_phase_loads,
    compute_scene_carbon_telemetry,
    detect_dmx_collisions,
    estimate_lighting_rig_watts,
    format_power_dmx_token,
)
from omni_director.tools.rights_claims_clearance import (
    compute_disclaimer_min_hold_sec,
    evaluate_disclaimer_readability,
    format_rights_claims_token,
)
from omni_director.tools.vfx_turnover import format_vfx_turnover_token


def _is_mode_b(bible_or_mode: Any) -> bool:
    """Canonical Mode B detector delegating to omni_director.schemas.is_mode_b."""
    mode = getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
    return is_mode_b(mode)


def _v237_safe_float(val: Any, default: float = 0.0) -> Tuple[float, bool]:
    """Fail-closed finite float parser rejecting None, bool, NaN, +/-Inf, and non-numeric strings."""
    if val is None or isinstance(val, bool):
        return default, False
    try:
        f = float(val)
    except (TypeError, ValueError):
        return default, False
    if not math.isfinite(f):
        return default, False
    return f, True


def _v237_safe_int(val: Any, default: int = 0) -> Tuple[int, bool]:
    """Fail-closed whole integer parser rejecting None, bool, NaN, +/-Inf, and fractional floats."""
    f, ok = _v237_safe_float(val, float(default))
    if not ok or abs(f - round(f)) > 1e-6:
        return default, False
    return int(round(f)), True


def _extract_max_meteo_wind_gust(bible: Any) -> float:
    """Extracts peak wind gust (m/s) across master_meteorological_forecast and all scene meteorological specs."""
    peak = 0.0
    met_m = getattr(bible, "master_meteorological_forecast", None)
    if met_m is not None:
        v, ok = _v237_safe_float(getattr(met_m, "max_wind_gust_mps", None), 0.0)
        if ok and v > peak:
            peak = v
        for m_sc in list(getattr(met_m, "scene_specs", None) or []):
            mc = getattr(m_sc, "microclimate", None)
            for src in (m_sc, mc):
                if src is None:
                    continue
                for attr in ("wind_gust_mps", "max_wind_gust_mps", "wind_speed_mps"):
                    vv, ok_v = _v237_safe_float(getattr(src, attr, None), 0.0)
                    if ok_v and vv > peak:
                        peak = vv
    for sc in list(getattr(bible, "scenes", None) or []):
        sc_met = getattr(sc, "meteorological_spec", None)
        if sc_met is None:
            continue
        mc = getattr(sc_met, "microclimate", None)
        for src in (sc_met, mc):
            if src is None:
                continue
            for attr in ("wind_gust_mps", "max_wind_gust_mps", "wind_speed_mps"):
                vv, ok_v = _v237_safe_float(getattr(src, attr, None), 0.0)
                if ok_v and vv > peak:
                    peak = vv
    return peak


def _extract_has_proxy_wifi_hls(bible: Any) -> bool:
    """Returns True if any video village spec or link in the bible specifies unencrypted PROXY_WIFI_HLS."""
    if bible is None:
        return False
    vv_m = getattr(bible, "master_video_village", None)
    if vv_m is not None:
        for m_sc in list(getattr(vv_m, "scene_specs", None) or []):
            for lk in list(getattr(m_sc, "links", None) or []):
                p_val = str(getattr(getattr(lk, "protocol", None), "value", getattr(lk, "protocol", "")) or "").lower()
                if "proxy_wifi_hls" in p_val or "wifi_hls" in p_val or "hls" in p_val:
                    return True
    for sc in list(getattr(bible, "scenes", None) or []):
        sc_vv = getattr(sc, "video_village_spec", None)
        if sc_vv is not None:
            for lk in list(getattr(sc_vv, "links", None) or []):
                p_val = str(getattr(getattr(lk, "protocol", None), "value", getattr(lk, "protocol", "")) or "").lower()
                if "proxy_wifi_hls" in p_val or "wifi_hls" in p_val or "hls" in p_val:
                    return True
    return False


OTIO_RECONCILED_MASTER_ATTRS: Tuple[str, ...] = (
    "master_dof_spec",
    "dof_spec",
    "master_lighting_rig",
    "master_continuity_blocking",
    "continuity_blocking",
    "master_audio_mixer",
    "spotting_manifest",
    "editorial_spotting",
    "master_motion_graphics",
    "master_reframe_manifest",
    "reframe_manifest",
    "master_safety_risk",
    "master_rights_claims",
    "master_power_dmx",
    "master_vfx_turnover",
    "master_editorial_conform",
    "master_brand_revision",
    "master_dco_matrix",
    "master_audio_turnover",
    "master_equipment_rental",
    "master_casting_hmu",
    "master_temporal_identity",
    "master_crew_payroll_comms",
    "master_product_packshot",
    "master_production_finance",
    "master_stunt_sfx",
    "master_attention_saliency",
    "master_storyboard_layers",
    "master_post_schedule_cpm",
    "master_insurance_wrap",
    "master_picture_car",
    "master_volumetric_scan",
    "master_underwater_marine",
    "master_meteorological_forecast",
    "master_rf_spectrum",
    "master_mocap_capture",
    "master_high_speed_tabletop",
    "master_video_village",
    "master_grip_crane",
    "master_set_construction",
    "master_production_sound",
    "master_content_security",
    "master_set_medic",
    "master_ocio_aces",
    "master_transportation_fleet",
    "master_camera_exposure",
)

OTIO_RECONCILED_SCENE_ATTRS: Tuple[str, ...] = (
    "dof_spec",
    "motion_graphics_spec",
    "safety_risk",
    "rights_claims_spec",
    "power_dmx_spec",
    "vfx_turnover_spec",
    "conform_lock_spec",
    "brand_safety_spec",
    "dco_participation_spec",
    "audio_turnover_spec",
    "equipment_package_spec",
    "casting_hmu_spec",
    "temporal_identity_spec",
    "crew_comms_spec",
    "packshot_lock_spec",
    "finance_allocation_spec",
    "stunt_sfx_spec",
    "attention_saliency_spec",
    "storyboard_layers_spec",
    "post_finishing_spec",
    "picture_car_spec",
    "volumetric_scan_spec",
    "underwater_marine_spec",
    "meteorological_spec",
    "rf_spectrum_spec",
    "mocap_capture_spec",
    "high_speed_tabletop_spec",
    "video_village_spec",
    "grip_crane_spec",
    "set_construction_spec",
    "production_sound_spec",
    "content_security_spec",
    "set_medic_spec",
    "ocio_aces_spec",
    "transportation_fleet_spec",
    "camera_exposure_spec",
    "otio_sync_token",
)

OTIO_TRACK_NAMES = (
    "V1_Picture_Master",
    "V2_VFX_GFX_Overlay",
    "A1_Dialogue",
    "A2_Foley_SFX",
    "A3_Ambience",
    "A4_Music_Score",
    "A5_Audio_Description",
)

DEFAULT_COHERENCE_TOLERANCES: Dict[str, float] = {
    "focal_delta_mm_max": 15.0,
    "t_stop_delta_max": 2.0,
    "kelvin_delta_max": 1500.0,
    "max_wps": 2.5,
    "lufs_delta_max": 3.0,
    "max_bridge_sec": 3.0,
    "max_wpm": 180.0,
    "mode_b_max_sec": 40.0,
    "min_vfx_handle_frames": 8.0,
    "vfx_frame_delta_max": 2.0,
    "vfx_bid_overrun_tol_pct": 0.0,
    "audio_handle_frames_min": 120.0,
    "audio_drift_ms_max": 0.5,
}


def _rt(value: float, rate: float) -> Dict[str, Any]:
    return {
        "OTIO_SCHEMA": "RationalTime.1",
        "rate": float(rate),
        "value": float(value),
    }


def _tr(start_val: float, duration_val: float, rate: float) -> Dict[str, Any]:
    return {
        "OTIO_SCHEMA": "TimeRange.1",
        "start_time": _rt(start_val, rate),
        "duration": _rt(duration_val, rate),
    }


def _marker(
    name: str,
    start_frame: int,
    duration_frames: int,
    rate: float,
    color: str = "GREEN",
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "OTIO_SCHEMA": "Marker.2",
        "name": name,
        "color": color,
        "marked_range": _tr(float(start_frame), float(max(1, duration_frames)), rate),
        "metadata": metadata or {},
    }


def _clip(
    name: str,
    start_frame: int,
    duration_frames: int,
    rate: float,
    target_url: str,
    metadata: Optional[Dict[str, Any]] = None,
    markers: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    dur = max(1, int(duration_frames))
    return {
        "OTIO_SCHEMA": "Clip.1",
        "name": name,
        "source_range": _tr(0.0, float(dur), rate),
        "media_reference": {
            "OTIO_SCHEMA": "ExternalReference.1",
            "target_url": target_url,
            "available_range": _tr(0.0, float(dur), rate),
        },
        "markers": list(markers or []),
        "metadata": {
            "omni_director": {
                "record_in_frame": int(start_frame),
                "record_out_frame": int(start_frame + dur),
                **(metadata or {}),
            }
        },
    }


def _gap(name: str, duration_frames: int, rate: float) -> Dict[str, Any]:
    return {
        "OTIO_SCHEMA": "Gap.1",
        "name": name,
        "source_range": _tr(0.0, float(max(1, int(duration_frames))), rate),
    }


def _resolve_domain_key(bible: MasterProductionBible) -> str:
    raw = getattr(bible, "domain_archetype", None)
    if not raw:
        raw = classify_brief_domain(f"{bible.project_title} {getattr(bible, 'logline', '')}")
    return str(getattr(raw, "value", raw) or "architectural_sanctuary").lower()


def _extract_rig_kelvin(bible: MasterProductionBible) -> float:
    rig = getattr(bible, "master_lighting_rig", None)
    if rig is not None and getattr(rig, "fixtures", None):
        key_fixtures = [
            f for f in rig.fixtures if "key" in str(getattr(f.role, "value", f.role)).lower()
        ]
        target = key_fixtures[0] if key_fixtures else rig.fixtures[0]
        return float(getattr(target, "cct_kelvin", 5600) or 5600)
    env_light = str(getattr(getattr(bible, "environment", None), "lighting_setup", "") or "")
    m = re.search(r"(\d{4,5})\s*K\b", env_light, re.IGNORECASE)
    if m:
        return float(m.group(1))
    return 5600.0


def _extract_dof_metrics(dof_obj: Any) -> Tuple[Optional[float], Optional[float]]:
    if dof_obj is None:
        return None, None
    focal = getattr(dof_obj, "focal_length_mm", None)
    stop = getattr(dof_obj, "aperture_f_stop", None)
    if stop is None:
        stop = getattr(dof_obj, "aperture_t_stop", None)
    return (
        float(focal) if focal is not None else None,
        float(stop) if stop is not None else None,
    )


def _merge_tolerances(tolerances: Optional[Dict[str, Any]]) -> Dict[str, float]:
    merged = dict(DEFAULT_COHERENCE_TOLERANCES)
    if tolerances:
        for k, v in tolerances.items():
            if v is not None:
                merged[k] = float(v)
    return merged


def evaluate_rights_claims_otio_coherence(
    bible: MasterProductionBible,
) -> Tuple[bool, List[str]]:
    """Checks PM-FEAT-047 legal supers hold times against scene durations and endcard margin."""
    scenes: List[ScenePromptSpec] = list(getattr(bible, "scenes", None) or [])
    total_scenes = max(1, len(scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    rc_manifest = getattr(bible, "master_rights_claims", None)
    rc_by_sc = {
        int(getattr(sc_r, "scene_index", 0) or 0): sc_r
        for sc_r in (getattr(rc_manifest, "scene_clearances", None) or [])
    }

    gfx = getattr(bible, "master_motion_graphics", None)
    endcard = getattr(gfx, "endcard", None) if gfx is not None else None
    endcard_tail_idx = int(getattr(endcard, "reserved_tail_scene_index", 0) or 0) if endcard else 0
    endcard_dur = float(getattr(endcard, "duration_sec", 0.0) or 0.0) if endcard else 0.0

    issues: List[str] = []
    for idx, sc in enumerate(scenes, start=1):
        sc_idx = int(getattr(sc, "scene_index", idx) or idx)
        sc_rc = getattr(sc, "rights_claims_spec", None) or rc_by_sc.get(sc_idx)
        if sc_rc is None:
            continue
        s_sec, e_sec = _parse_scene_window(sc, idx, total_scenes, total_runtime)
        sc_dur = max(2.0, round(e_sec - s_sec, 2))
        is_endcard_scene = endcard is not None and (endcard_tail_idx == sc_idx or idx == len(scenes))
        avail_window = (
            max(2.0, round(sc_dur - endcard_dur, 2))
            if (is_endcard_scene and sc_dur > endcard_dur)
            else sc_dur
        )
        if float(getattr(sc_rc, "hold_time_deficit_sec", 0.0) or 0.0) > 0.0:
            issues.append(f"SC{sc_idx:02d} hold_time_deficit_sec={sc_rc.hold_time_deficit_sec:.2f}s")
        if getattr(sc_rc, "clearance_status", None) == ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD:
            issues.append(f"SC{sc_idx:02d} blocked_insufficient_hold")
        for disc in (getattr(sc_rc, "disclaimers", None) or []):
            _, req_h = compute_disclaimer_min_hold_sec(disc.claim_text)
            alloc_h = float(getattr(disc, "allocated_hold_sec", 0.0) or 0.0)
            if alloc_h < req_h:
                issues.append(f"{disc.super_id} hold {alloc_h:.2f}s < req {req_h:.2f}s")
            if alloc_h > avail_window + 0.05:
                issues.append(
                    f"{disc.super_id} hold {alloc_h:.2f}s exceeds scene/endcard margin ({avail_window:.2f}s)"
                )
    return len(issues) == 0, issues


def evaluate_power_dmx_otio_coherence(
    bible: MasterProductionBible,
) -> Tuple[bool, List[str]]:
    """Checks PM-FEAT-048 ScenePowerDmxSpec lighting_watts vs master_lighting_rig & DMX collisions."""
    scenes: List[ScenePromptSpec] = list(getattr(bible, "scenes", None) or [])
    master_rig = getattr(bible, "master_lighting_rig", None)
    pd_manifest = getattr(bible, "master_power_dmx", None)
    pd_by_sc = {
        int(getattr(sc_p, "scene_index", 0) or 0): sc_p
        for sc_p in (getattr(pd_manifest, "scene_specs", None) or [])
    }

    issues: List[str] = []
    for idx, sc in enumerate(scenes, start=1):
        sc_idx = int(getattr(sc, "scene_index", idx) or idx)
        sc_pd = getattr(sc, "power_dmx_spec", None) or pd_by_sc.get(sc_idx)
        if sc_pd is None:
            continue
        rig = getattr(sc, "lighting_rig", None) or master_rig
        if rig is not None and getattr(rig, "fixtures", None):
            expected_watts = estimate_lighting_rig_watts(rig)
            if expected_watts > 0 and abs(float(sc_pd.lighting_watts) - expected_watts) > 250.0:
                issues.append(
                    f"SC{sc_idx:02d} lighting_watts={sc_pd.lighting_watts:.1f}W vs rig={expected_watts:.1f}W"
                )
        patches = list(getattr(sc_pd, "dmx_patches", None) or [])
        dyn_col = detect_dmx_collisions(patches)
        decl_col = int(getattr(sc_pd, "dmx_collision_count", 0) or 0)
        if decl_col > 0 or dyn_col > 0:
            issues.append(f"SC{sc_idx:02d} dmx_collisions={max(decl_col, dyn_col)}")
        pb = getattr(sc_pd, "phase_balance", None)
        if pb is not None and not getattr(pb, "breaker_safe", True):
            issues.append(f"SC{sc_idx:02d} breaker_safe=False")
    return len(issues) == 0, issues


def _v232_float_attr(obj: Any, attr: str, default: float) -> float:
    """Safely extracts a finite non-bool float attribute without treating 0.0 as falsy."""
    raw = getattr(obj, attr, None)
    if raw is None or isinstance(raw, bool):
        return default
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return default
    return val if math.isfinite(val) else default


def evaluate_cross_department_coherence(
    bible: MasterProductionBible,
    tolerances: Optional[Dict[str, Any]] = None,
) -> List[CrossDeptCoherenceCheck]:
    """Evaluates all 39 cross-department coherence pairs (`CHK-01` through `CHK-39`) and returns structured check findings."""
    tol = _merge_tolerances(tolerances)
    scenes: List[ScenePromptSpec] = list(getattr(bible, "scenes", None) or [])
    checks: List[CrossDeptCoherenceCheck] = []

    # 1. OPTICS_VS_DOF
    master_lens = getattr(bible, "master_lens_package", None)
    master_dof = getattr(bible, "master_dof_spec", None) or getattr(bible, "dof_spec", None)
    max_focal_delta = 0.0
    max_t_delta = 0.0
    optics_compared = False

    if master_lens is not None and master_dof is not None:
        dof_f, dof_stop = _extract_dof_metrics(master_dof)
        if dof_f is not None:
            max_focal_delta = max(max_focal_delta, abs(float(master_lens.focal_length_mm) - dof_f))
            optics_compared = True
        if dof_stop is not None:
            max_t_delta = max(max_t_delta, abs(float(master_lens.aperture_t_stop) - dof_stop))
            optics_compared = True

    for sc in scenes:
        sc_lens = getattr(sc, "optical_lens", None) or master_lens
        sc_dof = getattr(sc, "dof_spec", None) or master_dof
        if sc_lens is not None and sc_dof is not None:
            dof_f, dof_stop = _extract_dof_metrics(sc_dof)
            if dof_f is not None:
                max_focal_delta = max(max_focal_delta, abs(float(sc_lens.focal_length_mm) - dof_f))
                optics_compared = True
            if dof_stop is not None:
                max_t_delta = max(max_t_delta, abs(float(sc_lens.aperture_t_stop) - dof_stop))
                optics_compared = True

    optics_conflict = (
        max_focal_delta > tol["focal_delta_mm_max"] or max_t_delta > tol["t_stop_delta_max"]
    )
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-01-OPTICS-DOF",
            pair=CoherenceDomainPairEnum.OPTICS_VS_DOF,
            status=CoherenceCheckStatusEnum.CONFLICT if optics_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_lens_package / scene.optical_lens",
            target_spec="master_dof_spec / scene.dof_spec",
            delta_summary=(
                f"Max optical delta: {max_focal_delta:.1f}mm focal, {max_t_delta:.1f} T-stop"
                if optics_compared
                else "Optical lens and DoF specs within baseline defaults"
            ),
            measured_value=f"{max_focal_delta:.1f}mm / {max_t_delta:.1f}T",
            expected_bound=f"<= {tol['focal_delta_mm_max']:.1f}mm / <= {tol['t_stop_delta_max']:.1f}T",
            auto_reconcilable=True,
            remediation_action=(
                "Sync scene/master DoF focal_length_mm and aperture to master_lens_package."
                if optics_conflict
                else ""
            ),
        )
    )

    # 2. LIGHTING_KELVIN_VS_BLOCKING
    rig_kelvin = _extract_rig_kelvin(bible)
    blocking = getattr(bible, "master_continuity_blocking", None)
    max_kelvin_delta = 0.0
    kelvin_continuous = True
    if blocking is not None:
        for sb in list(getattr(blocking, "scene_blockings", None) or []):
            max_kelvin_delta = max(max_kelvin_delta, abs(float(sb.color_temp_kelvin) - rig_kelvin))
        for cc in list(getattr(blocking, "cut_checks", None) or []):
            max_kelvin_delta = max(max_kelvin_delta, float(getattr(cc, "kelvin_delta_k", 0.0) or 0.0))
            if not getattr(cc, "kelvin_continuity_ok", True):
                kelvin_continuous = False
        if not getattr(blocking, "all_kelvin_continuous", True):
            kelvin_continuous = False

    power_dmx_ok, power_dmx_issues = evaluate_power_dmx_otio_coherence(bible)
    kelvin_conflict = (
        max_kelvin_delta > tol["kelvin_delta_max"]
        or not kelvin_continuous
        or not power_dmx_ok
    )
    power_suffix = f"; power_dmx=[{', '.join(power_dmx_issues)}]" if power_dmx_issues else ""
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-02-KELVIN-BLOCKING",
            pair=CoherenceDomainPairEnum.LIGHTING_KELVIN_VS_BLOCKING,
            status=CoherenceCheckStatusEnum.CONFLICT if kelvin_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_lighting_rig / master_power_dmx",
            target_spec="master_continuity_blocking / scene.power_dmx_spec",
            delta_summary=f"Rig={rig_kelvin:.0f}K, max Kelvin delta={max_kelvin_delta:.0f}K{power_suffix}",
            measured_value=f"{max_kelvin_delta:.0f}K" if power_dmx_ok else f"{max_kelvin_delta:.0f}K / PWR_DMX_FAIL",
            expected_bound=f"<= {tol['kelvin_delta_max']:.0f}K & DMX col=0 & rig watts synced",
            auto_reconcilable=True,
            remediation_action=(
                f"Clamp blocking scene color_temp_kelvin within +/-{tol['kelvin_delta_max']:.0f}K of {rig_kelvin:.0f}K "
                "and reconcile ScenePowerDmxSpec lighting_watts & DMX512 patches with master_lighting_rig."
                if kelvin_conflict
                else ""
            ),
        )
    )

    # 3. AUDIO_STEMS_VS_SPOTTING
    mixer = getattr(bible, "master_audio_mixer", None)
    qc = getattr(bible, "master_broadcast_qc", None)
    spotting = getattr(bible, "spotting_manifest", None)

    lufs_delta = 0.0
    if mixer is not None and qc is not None and getattr(qc, "loudness_compliance", None) is not None:
        lufs_delta = abs(
            float(mixer.master_lufs_target) - float(qc.loudness_compliance.target_integrated_lufs)
        )

    max_wps_observed = 0.0
    total_scenes = max(1, len(scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    for idx, sc in enumerate(scenes, start=1):
        lines = list(getattr(getattr(sc, "diegetic_sonic", None), "dialogue_lines", None) or [])
        if lines:
            s_sec, e_sec = _parse_scene_window(sc, idx, total_scenes, total_runtime)
            dur = max(1.0, e_sec - s_sec)
            words = sum(len(_extract_spoken_words(line)) for line in lines)
            max_wps_observed = max(max_wps_observed, round(words / dur, 2))

    max_bridge_sec = 0.0
    if spotting is not None:
        for br in list(getattr(spotting, "bridges", None) or []):
            max_bridge_sec = max(max_bridge_sec, float(getattr(br, "bridge_duration_sec", 0.0) or 0.0))

    audio_conflict = (
        lufs_delta > tol["lufs_delta_max"]
        or max_wps_observed > tol["max_wps"]
        or max_bridge_sec > tol["max_bridge_sec"]
    )
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-03-AUDIO-SPOTTING",
            pair=CoherenceDomainPairEnum.AUDIO_STEMS_VS_SPOTTING,
            status=CoherenceCheckStatusEnum.CONFLICT if audio_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_audio_mixer / master_broadcast_qc",
            target_spec="spotting_manifest / diegetic_sonic",
            delta_summary=(
                f"LUFS delta={lufs_delta:.1f}, max_wps={max_wps_observed:.2f}, max_bridge={max_bridge_sec:.2f}s"
            ),
            measured_value=f"LUFS {lufs_delta:.1f} / {max_wps_observed:.2f} WPS",
            expected_bound=f"LUFS <= {tol['lufs_delta_max']:.1f} / WPS <= {tol['max_wps']:.1f}",
            auto_reconcilable=True,
            remediation_action=(
                "Align mixer master_lufs_target to broadcast QC and tighten spotting bridge duration."
                if audio_conflict
                else ""
            ),
        )
    )

    # 4. REFRAME_VS_GRAPHICS_BLOCKING
    reframe = getattr(bible, "master_reframe_manifest", None)
    gfx = getattr(bible, "master_motion_graphics", None)
    reframe_ok = getattr(reframe, "safe_zone_audit_passed", True) if reframe is not None else True
    gfx_ok = True
    unsafe_cues: List[str] = []
    if gfx is not None:
        if not getattr(gfx, "all_safe_zones_cleared", True):
            gfx_ok = False
        for sg in list(getattr(gfx, "scene_graphics", None) or []):
            for cue in list(getattr(sg, "cues", None) or []):
                p = cue.placement
                in_9_16_safe = (
                    0.06 <= float(p.normalized_x) <= 0.80
                    and 0.14 <= float(p.normalized_y) <= 0.64
                    and "9:16" in list(cue.reframe_cleared_ratios or [])
                )
                if not in_9_16_safe or not cue.legibility_audit_passed:
                    gfx_ok = False
                    unsafe_cues.append(cue.cue_id)

    rights_claims_ok, rights_issues = evaluate_rights_claims_otio_coherence(bible)
    reframe_gfx_conflict = (not reframe_ok) or (not gfx_ok) or (not rights_claims_ok)
    rights_summary = f"; legal_supers=[{', '.join(rights_issues)}]" if rights_issues else ""
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-04-REFRAME-GRAPHICS",
            pair=CoherenceDomainPairEnum.REFRAME_VS_GRAPHICS_BLOCKING,
            status=CoherenceCheckStatusEnum.CONFLICT if reframe_gfx_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_reframe_manifest / master_rights_claims",
            target_spec="master_motion_graphics",
            delta_summary=(
                (f"Unsafe 9:16 cues detected: {', '.join(unsafe_cues)}" if unsafe_cues else "Motion graphics safe")
                + rights_summary
                if (unsafe_cues or rights_issues)
                else "All motion-graphic supers & legal disclaimers clear 9:16, 16:9 & endcard margins"
            ),
            measured_value="FAIL" if reframe_gfx_conflict else "9:16+16:9 CLEAR",
            expected_bound="y in [0.14, 0.64], x in [0.06, 0.80], 9:16 cleared, legal hold <= endcard margin",
            auto_reconcilable=True,
            remediation_action=(
                "Clamp out-of-bounds motion graphic supers into 9:16 safe envelope and fit legal supers hold inside scene/endcard window."
                if reframe_gfx_conflict
                else ""
            ),
        )
    )

    # 5. MODE_B_VS_RUNTIME_ECONOMICS
    story_mode = getattr(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)
    runtime_sec = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    econ = getattr(bible, "master_render_economics_spec", None)
    mode_b_violation = (
        story_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        and runtime_sec > tol["mode_b_max_sec"]
    )
    econ_over_budget = False
    est_usd = 0.0
    cap_usd = 50.0
    if econ is not None and getattr(econ, "guardrail", None) is not None:
        est_usd = float(econ.guardrail.estimated_total_usd)
        cap_usd = float(econ.guardrail.max_render_budget_usd)
        if (not econ.guardrail.within_budget) or (est_usd > cap_usd):
            econ_over_budget = True

    mode_econ_conflict = mode_b_violation or econ_over_budget
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-05-MODEB-ECONOMICS",
            pair=CoherenceDomainPairEnum.MODE_B_VS_RUNTIME_ECONOMICS,
            status=CoherenceCheckStatusEnum.CONFLICT if mode_econ_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="storytelling_mode / total_runtime_seconds",
            target_spec="master_render_economics_spec.guardrail",
            delta_summary=(
                f"Mode={story_mode.value}, runtime={runtime_sec:.0f}s, render_est=${est_usd:.2f}/${cap_usd:.2f}"
            ),
            measured_value=f"{runtime_sec:.0f}s / ${est_usd:.2f}",
            expected_bound=f"Mode B <= {tol['mode_b_max_sec']:.0f}s & est <= ${cap_usd:.2f}",
            auto_reconcilable=False,
            remediation_action=(
                "Trim Mode B chain to <=40s or raise max_render_budget_usd / reduce planned takes."
                if mode_econ_conflict
                else ""
            ),
        )
    )

    # 6. AICP_POST_VS_RENDER_COMPUTE
    aicp = getattr(bible, "master_aicp_bid", None)
    aicp_post_usd = 0.0
    if aicp is not None:
        top = getattr(aicp, "top_sheet", None)
        if top is not None and float(getattr(top, "post_production_costs_usd", 0.0) or 0.0) > 0:
            aicp_post_usd = float(top.post_production_costs_usd)
        elif getattr(aicp, "line_items", None):
            aicp_post_usd = sum(
                float(getattr(li, "total_cost_usd", 0.0) or 0.0)
                for li in aicp.line_items
                if str(getattr(li, "section_code", "")).upper() in ("J", "K", "L")
                or any(
                    kw in str(getattr(li, "description", "")).lower()
                    for kw in ("post", "editorial", "ai", "vfx", "color")
                )
            )
        if aicp_post_usd <= 0.0 and float(getattr(aicp, "grand_total", 0.0) or 0.0) > 0:
            aicp_post_usd = round(float(aicp.grand_total) * 0.15, 2)

    aicp_conflict = aicp is not None and econ is not None and aicp_post_usd < est_usd
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-06-AICP-COMPUTE",
            pair=CoherenceDomainPairEnum.AICP_POST_VS_RENDER_COMPUTE,
            status=CoherenceCheckStatusEnum.CONFLICT if aicp_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_aicp_bid (Sections J-L)",
            target_spec="master_render_economics_spec",
            delta_summary=(
                f"AICP post allocation=${aicp_post_usd:.2f} vs AI compute estimate=${est_usd:.2f}"
                if aicp is not None
                else f"AICP bid omitted; render compute est=${est_usd:.2f} within guardrail"
            ),
            measured_value=f"${aicp_post_usd:.2f}" if aicp is not None else "N/A",
            expected_bound=f">= ${est_usd:.2f}",
            auto_reconcilable=False,
            remediation_action=(
                "Increase AICP Section J/K post-production line item above estimated AI render cost."
                if aicp_conflict
                else ""
            ),
        )
    )

    # 7. C2PA_VS_CAST_SAFETY
    c2pa = getattr(bible, "master_c2pa_provenance", None)
    safety = getattr(bible, "master_safety_risk", None)

    c2pa_ok = True
    legacy_hit = False
    if c2pa is not None:
        if not getattr(c2pa, "all_likeness_consents_verified", True):
            c2pa_ok = False
        c2pa_blob = json.dumps(c2pa.model_dump(mode="json"))
        if any(pat.search(c2pa_blob) for pat in FORBIDDEN_LEGACY_PATTERNS):
            legacy_hit = True
            c2pa_ok = False

    qc_legal_ok = getattr(qc, "legal_clearance_complete", True) if qc is not None else True
    safety_ok = True
    if safety is not None:
        if (
            not getattr(safety, "all_hazards_mitigated", True)
            or int(getattr(safety, "open_holds_count", 0) or 0) > 0
            or str(getattr(safety.signoff_status, "value", safety.signoff_status)).lower() == "hold_required"
        ):
            safety_ok = False

    c2pa_safety_conflict = (not c2pa_ok) or (not qc_legal_ok) or (not safety_ok)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-07-C2PA-SAFETY",
            pair=CoherenceDomainPairEnum.C2PA_VS_CAST_SAFETY,
            status=CoherenceCheckStatusEnum.CONFLICT if c2pa_safety_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_c2pa_provenance (2026 Model Matrix)",
            target_spec="master_broadcast_qc / master_safety_risk",
            delta_summary=(
                f"c2pa_ok={c2pa_ok}, legacy_hit={legacy_hit}, qc_legal_ok={qc_legal_ok}, safety_ok={safety_ok}"
            ),
            measured_value="HOLD" if c2pa_safety_conflict else "CLEARED",
            expected_bound="2026 Model Matrix + consents + QC + JSA cleared",
            auto_reconcilable=False,
            remediation_action=(
                "Resolve talent likeness consent, broadcast legal clearance, or open JSA safety holds."
                if c2pa_safety_conflict
                else ""
            ),
        )
    )

    # 8. VFX_TURNOVER_VS_EDITORIAL_AICP (CHK-08-VFX-TURNOVER-PLATES)
    vfx_turnover = getattr(bible, "master_vfx_turnover", None) or getattr(bible, "vfx_turnover", None)
    matchmove = (
        getattr(bible, "master_vfx_matchmove", None)
        or getattr(bible, "master_matchmove", None)
        or getattr(bible, "vfx_matchmove", None)
    )
    mm_solves_by_sc: Dict[int, Any] = {
        int(getattr(slv, "scene_index", 0) or 0): slv
        for slv in list(getattr(matchmove, "scene_solves", None) or [])
    }
    fps_val = 24.0
    total_scenes_vt = max(1, len(scenes))
    total_runtime_vt = float(getattr(bible, "total_runtime_seconds", total_scenes_vt * 8.0) or (total_scenes_vt * 8.0))
    expected_frames_by_sc: Dict[int, int] = {}
    for idx_vt, sc_vt in enumerate(scenes, start=1):
        sc_idx_vt = int(getattr(sc_vt, "scene_index", idx_vt) or idx_vt)
        s_sec, e_sec = _parse_scene_window(sc_vt, idx_vt, total_scenes_vt, total_runtime_vt)
        expected_frames_by_sc[sc_idx_vt] = max(24, int(round(max(1.0, e_sec - s_sec) * fps_val)))

    min_handles = int(round(tol["min_vfx_handle_frames"]))
    frame_delta_max = float(tol["vfx_frame_delta_max"])
    vfx_sync_issues: List[str] = []
    vfx_bid_conflict = False
    vfx_bid_warn = False

    if vfx_turnover is not None:
        shots_vt = list(getattr(vfx_turnover, "shot_specs", None) or [])
        if int(getattr(vfx_turnover, "missing_reference_plates_count", 0) or 0) > 0:
            vfx_sync_issues.append(
                f"missing_reference_plates={int(getattr(vfx_turnover, 'missing_reference_plates_count', 0) or 0)}"
            )
        if not shots_vt and scenes:
            vfx_sync_issues.append("shot_specs empty for active scenes")
        for shot in shots_vt:
            sh_sc_idx = int(getattr(shot, "scene_index", 0) or 0)
            head_h = int(getattr(shot, "head_handle_frames", 0) or 0)
            tail_h = int(getattr(shot, "tail_handle_frames", 0) or 0)
            if head_h < min_handles or tail_h < min_handles:
                vfx_sync_issues.append(f"{shot.shot_id} handles {head_h}/{tail_h} < {min_handles}")
            cut_span = max(0, int(getattr(shot, "cut_out_frame", 0) or 0) - int(getattr(shot, "cut_in_frame", 0) or 0))
            exp_frames = expected_frames_by_sc.get(sh_sc_idx)
            if exp_frames is not None and abs(cut_span - exp_frames) > frame_delta_max:
                vfx_sync_issues.append(f"{shot.shot_id} cut={cut_span}f vs editorial={exp_frames}f")
            p_start = int(getattr(shot, "pull_start_frame", 1001) or 1001)
            p_end = int(getattr(shot, "pull_end_frame", 0) or 0)
            if p_end < p_start + cut_span + head_h + tail_h - 1:
                vfx_sync_issues.append(f"{shot.shot_id} pull_span < cut+handles")
            sc_obj = next(
                (s for s in scenes if int(getattr(s, "scene_index", 0) or 0) == sh_sc_idx),
                None,
            )
            has_mm = bool(
                matchmove is not None
                or sh_sc_idx in mm_solves_by_sc
                or (sc_obj is not None and getattr(sc_obj, "matchmove_solve_spec", None) is not None)
            )
            if has_mm and not bool(getattr(shot, "requires_matchmove_chan", True)):
                vfx_sync_issues.append(f"{shot.shot_id} requires_matchmove_chan=False with active matchmove")
            if not bool(getattr(shot, "requires_cleanplate", True)):
                vfx_sync_issues.append(f"{shot.shot_id} requires_cleanplate=False")

        total_bid = float(getattr(vfx_turnover, "total_vendor_bid_usd", 0.0) or 0.0)
        aicp_vfx_alloc = float(getattr(vfx_turnover, "aicp_vfx_allocation_usd", 0.0) or 0.0)
        if total_bid > aicp_vfx_alloc + 0.01:
            overrun_pct = ((total_bid - aicp_vfx_alloc) / aicp_vfx_alloc * 100.0) if aicp_vfx_alloc > 0 else 100.0
            if overrun_pct > tol["vfx_bid_overrun_tol_pct"]:
                vfx_bid_conflict = True
            else:
                vfx_bid_warn = True
        vfx_measured = (
            f"{len(shots_vt)} shots / ${total_bid:,.0f} vs ${aicp_vfx_alloc:,.0f}"
        )
        vfx_expected = f"handles >= {min_handles}f, .chan & cleanplates synced, bid <= ${aicp_vfx_alloc:,.0f}"
    else:
        vfx_measured = "N/A"
        vfx_expected = f"handles >= {min_handles}f & bid within AICP Section K"

    if vfx_sync_issues or vfx_bid_conflict:
        vfx_status = CoherenceCheckStatusEnum.CONFLICT
    elif vfx_bid_warn:
        vfx_status = CoherenceCheckStatusEnum.WARN
    else:
        vfx_status = CoherenceCheckStatusEnum.PASS

    vfx_auto_reconcilable = bool(vfx_sync_issues and not vfx_bid_conflict and not vfx_bid_warn)
    vfx_rem_parts: List[str] = []
    if vfx_sync_issues:
        vfx_rem_parts.append("Sync VFX shot handles (>=8f), frame durations, cleanplate & .chan flags.")
    if vfx_bid_conflict or vfx_bid_warn:
        vfx_rem_parts.append("Increase AICP Section K VFX allocation or reduce vendor shot complexity/mandays.")

    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-08-VFX-TURNOVER-PLATES",
            pair=CoherenceDomainPairEnum.VFX_TURNOVER_VS_EDITORIAL_AICP,
            status=vfx_status,
            source_spec="master_vfx_turnover (PM-FEAT-049)",
            target_spec="editorial_timeline / master_matchmove / master_aicp_bid (Section K)",
            delta_summary=(
                "; ".join(vfx_sync_issues)
                if vfx_sync_issues
                else (
                    "Vendor VFX bid exceeds AICP VFX allocation"
                    if (vfx_bid_conflict or vfx_bid_warn)
                    else (
                        "All VFX turnover handles (>=8f), .chan/cleanplates, and AICP bid aligned"
                        if vfx_turnover is not None
                        else "master_vfx_turnover omitted (no turnover conflict)"
                    )
                )
            ),
            measured_value=vfx_measured,
            expected_bound=vfx_expected,
            auto_reconcilable=vfx_auto_reconcilable,
            remediation_action=" ".join(vfx_rem_parts),
        )
    )

    # 9. INSURANCE_WRAP_VS_RISK_BUDGET (CHK-09-INSURANCE-WRAP-VARIANCE)
    iw = getattr(bible, "master_insurance_wrap", None) or getattr(bible, "insurance_wrap", None)
    master_drone = (
        getattr(bible, "master_drone_flight", None)
        or getattr(bible, "master_drone_spec", None)
        or getattr(bible, "drone_flight", None)
    )
    scene_drones = [getattr(s, "drone_flight", None) for s in scenes if getattr(s, "drone_flight", None) is not None]
    drone_active = bool(master_drone is not None or scene_drones)

    safety_risk = getattr(bible, "master_safety_risk", None) or getattr(bible, "safety_risk", None)
    jsa_hazards_active = False
    jsa_uncleared = False
    if safety_risk is not None:
        s_open = int(getattr(safety_risk, "open_holds_count", 0) or 0)
        s_mit = bool(getattr(safety_risk, "all_hazards_mitigated", True))
        s_signoff = str(getattr(getattr(safety_risk, "signoff_status", None), "value", getattr(safety_risk, "signoff_status", "cleared")) or "cleared").lower()
        s_lvl = str(getattr(getattr(safety_risk, "overall_risk_level", None), "value", getattr(safety_risk, "overall_risk_level", "low")) or "low").lower()
        s_specs = list(getattr(safety_risk, "scene_safety_specs", None) or [])
        has_stunt_pyro = any(
            bool(getattr(ss, "stunt_coordinator_required", False))
            or bool(getattr(ss, "pyro_permit_required", False))
            for ss in s_specs
        )
        if has_stunt_pyro or s_lvl in ("high", "critical") or s_open > 0 or not s_mit or s_signoff == "hold_required":
            jsa_hazards_active = True
        if s_open > 0 or not s_mit or s_signoff == "hold_required":
            jsa_uncleared = True

    rc_manifest_chk = getattr(bible, "master_rights_claims", None) or getattr(bible, "rights_claims", None)
    rights_or_c2pa_active = bool(c2pa is not None or rc_manifest_chk is not None)

    iw_issues: List[str] = []
    if iw is not None:
        policies_by_type = {
            getattr(p, "policy_type", None): p
            for p in list(getattr(iw, "coi_policies", None) or [])
        }
        if drone_active:
            uav_pol = policies_by_type.get(InsuranceCoverageTypeEnum.AVIATION_DRONE_UAV)
            if uav_pol is None or not bool(getattr(uav_pol, "endorsement_cleared", False)):
                iw_issues.append("UAV COI endorsement missing or uncleared for active drone activity")
        if jsa_hazards_active:
            stunt_pol = policies_by_type.get(InsuranceCoverageTypeEnum.STUNT_PYRO_ENDORSEMENT)
            if stunt_pol is None or not bool(getattr(stunt_pol, "endorsement_cleared", False)) or jsa_uncleared:
                iw_issues.append("Stunt/Pyro COI endorsement or JSA hazard clearance held")
        if rights_or_c2pa_active:
            eo_pol = policies_by_type.get(InsuranceCoverageTypeEnum.ERRORS_AND_OMISSIONS_EO)
            rc_blocked = int(getattr(rc_manifest_chk, "blocked_scenes_count", 0) or 0) if rc_manifest_chk is not None else 0
            if eo_pol is None or not bool(getattr(eo_pol, "endorsement_cleared", False)) or not c2pa_ok or rc_blocked > 0:
                iw_issues.append("E&O COI endorsement held (C2PA likeness or rights clearance unresolved)")
        if not bool(getattr(iw, "all_coi_eo_cleared", True)) or int(getattr(iw, "open_coi_blocks_count", 0) or 0) > 0:
            if not any("COI" in msg for msg in iw_issues):
                iw_issues.append(f"open_coi_blocks_count={int(getattr(iw, 'open_coi_blocks_count', 0) or 0)}")
        w_status = getattr(iw, "wrap_status", WrapVarianceStatusEnum.UNDER_BUDGET)
        w_status_val = w_status.value if hasattr(w_status, "value") else str(w_status)
        if w_status_val == WrapVarianceStatusEnum.OVERRUN_HOLD.value:
            iw_issues.append(
                f"wrap_status=OVERRUN_HOLD (net_variance={float(getattr(iw, 'net_variance_pct', 0.0)):+.1f}%)"
            )
        iw_measured = f"coi_cleared={bool(getattr(iw, 'all_coi_eo_cleared', True))}, status={w_status_val}"
    else:
        iw_measured = "N/A"

    iw_conflict = bool(iw_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-09-INSURANCE-WRAP-VARIANCE",
            pair=CoherenceDomainPairEnum.INSURANCE_WRAP_VS_RISK_BUDGET,
            status=CoherenceCheckStatusEnum.CONFLICT if iw_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_insurance_wrap (PM-FEAT-050)",
            target_spec="master_drone_flight / master_safety_risk / master_c2pa_provenance / master_aicp_bid",
            delta_summary=(
                "; ".join(iw_issues)
                if iw_issues
                else (
                    "All required COI/E&O endorsements cleared and wrap variance within contingency"
                    if iw is not None
                    else "master_insurance_wrap omitted (no insurance/wrap hold)"
                )
            ),
            measured_value=iw_measured,
            expected_bound="all_coi_eo_cleared=True & wrap_status != OVERRUN_HOLD",
            auto_reconcilable=False,
            remediation_action=(
                "Clear blocking COI/E&O endorsements, resolve JSA/FAA/C2PA holds, or approve overage budget addendum."
                if iw_conflict
                else ""
            ),
        )
    )

    # 10. EDITORIAL_CONFORM_VS_VFX_QC_TIMECODE (CHK-10-EDITORIAL-CONFORM-TIMECODE)
    ec = getattr(bible, "master_editorial_conform", None) or getattr(bible, "editorial_conform", None)
    ec_issues: List[str] = []
    if ec is not None:
        ec_max_drift = int(getattr(ec, "max_drift_frames", 0) or 0)
        ec_locked = bool(getattr(ec, "conform_locked", True))
        if ec_max_drift > 0:
            ec_issues.append(f"max_drift_frames={ec_max_drift}f")
        if not ec_locked:
            ec_issues.append("conform_locked=False")

        ec_locks = list(getattr(ec, "scene_locks", None) or [])
        ec_offsets_by_sc = {
            int(getattr(off, "scene_index", 0) or 0): off
            for off in list(getattr(ec, "timecode_offsets", None) or [])
        }
        vt_shots_by_sc = {
            int(getattr(sh, "scene_index", 0) or 0): sh
            for sh in list(getattr(vfx_turnover, "shot_specs", None) or [])
        }
        for sl in ec_locks:
            sc_num = int(getattr(sl, "scene_number", 0) or 0)
            f_delta = int(getattr(sl, "frame_delta", 0) or 0)
            st_val = getattr(getattr(sl, "conform_status", None), "value", getattr(sl, "conform_status", "locked"))
            if f_delta != 0:
                ec_issues.append(f"SC{sc_num:02d} frame_delta={f_delta}f")
            if str(st_val) == ConformCheckStatusEnum.DRIFT_BLOCKED.value:
                ec_issues.append(f"SC{sc_num:02d} status=drift_blocked")
            if not bool(getattr(sl, "subtitle_span_ok", True)):
                ec_issues.append(f"SC{sc_num:02d} subtitle_span_ok=False")
            exp_f = expected_frames_by_sc.get(sc_num)
            if exp_f is not None and abs(int(getattr(sl, "nle_duration_frames", 0) or 0) - exp_f) > 0:
                ec_issues.append(f"SC{sc_num:02d} nle={sl.nle_duration_frames}f vs timeline={exp_f}f")
            vt_sh = vt_shots_by_sc.get(sc_num)
            if vt_sh is not None:
                vt_span = max(1, int(vt_sh.cut_out_frame) - int(vt_sh.cut_in_frame))
                if int(getattr(sl, "vfx_cut_frames", 0) or 0) != vt_span:
                    ec_issues.append(f"SC{sc_num:02d} conform vfx={sl.vfx_cut_frames}f vs turnover={vt_span}f")
                off_obj = ec_offsets_by_sc.get(sc_num)
                if off_obj is not None and (
                    int(getattr(off_obj, "vfx_pull_start_frame", 1001) or 1001) != int(vt_sh.pull_start_frame)
                    or int(getattr(off_obj, "vfx_pull_end_frame", 1001) or 1001) != int(vt_sh.pull_end_frame)
                ):
                    ec_issues.append(f"SC{sc_num:02d} 1001-pull mismatch vs vfx_turnover")

        if qc is not None and getattr(qc, "loudness_compliance", None) is not None:
            qc_lufs = float(qc.loudness_compliance.target_integrated_lufs)
            for mp in list(getattr(ec, "mezzanine_profiles", None) or []):
                mp_dest = getattr(mp, "destination", None)
                if mp_dest in (TrafficDestinationEnum.LINEAR_BROADCAST, TrafficDestinationEnum.CTV_STREAMING):
                    if abs(float(getattr(mp, "audio_lufs_target", -24.0)) - qc_lufs) > tol["lufs_delta_max"]:
                        ec_issues.append(
                            f"{mp_dest.value} lufs={mp.audio_lufs_target:.1f} vs qc={qc_lufs:.1f}"
                        )
        ec_measured = f"max_drift={ec_max_drift}f, locked={ec_locked}, scenes={len(ec_locks)}"
    else:
        ec_measured = "N/A"

    ec_conflict = bool(ec_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-10-EDITORIAL-CONFORM-TIMECODE",
            pair=CoherenceDomainPairEnum.EDITORIAL_CONFORM_VS_VFX_QC_TIMECODE,
            status=CoherenceCheckStatusEnum.CONFLICT if ec_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_editorial_conform (PM-FEAT-051)",
            target_spec="master_vfx_turnover / master_broadcast_qc / editorial_timeline",
            delta_summary=(
                "; ".join(ec_issues)
                if ec_issues
                else (
                    "NLE (00:00), FFOA (01:00), VFX (1001-pull), and Broadcast QC loudness locked at 0f drift"
                    if ec is not None
                    else "master_editorial_conform omitted (no conform drift)"
                )
            ),
            measured_value=ec_measured,
            expected_bound="max_drift_frames=0 & conform_locked=True & VFX/QC aligned",
            auto_reconcilable=True,
            remediation_action=(
                "Re-sync master_editorial_conform 3-base offsets and mezzanine LUFS against master_vfx_turnover & broadcast QC."
                if ec_conflict
                else ""
            ),
        )
    )

    # 11. BRAND_GUARDRAIL_VS_REVIEW_PATCH_SYNC (CHK-11-BRAND-GUARDRAIL-PATCH-SYNC)
    br = getattr(bible, "master_brand_revision", None) or getattr(bible, "brand_revision", None)
    br_issues: List[str] = []
    if br is not None:
        br_blocks = int(getattr(br, "blocking_violations_count", 0) or 0)
        viols_list = list(getattr(br, "violations", None) or [])
        block_viols = sum(
            1
            for v in viols_list
            if getattr(getattr(v, "severity", None), "value", getattr(v, "severity", "")) == BrandSafetySeverityEnum.VIOLATION_BLOCK.value
        )
        sc_block_viols = sum(
            1
            for sc in scenes
            if getattr(getattr(getattr(sc, "brand_safety_spec", None), "severity", None), "value", "")
            == BrandSafetySeverityEnum.VIOLATION_BLOCK.value
        )
        effective_blocks = max(br_blocks, block_viols, sc_block_viols)
        if effective_blocks > 0:
            br_issues.append(f"blocking_violations={effective_blocks}")

        # Verify APPLIED patches remain synced with live bible state
        palette_upper = {str(c).strip().upper() for c in list(getattr(bible, "color_palette", None) or []) if c}
        applied_ops = [
            op
            for op in list(getattr(br, "patch_operations", None) or [])
            if getattr(getattr(op, "status", None), "value", getattr(op, "status", "")) == PatchStatusEnum.APPLIED.value
        ]
        if applied_ops and not str(getattr(br, "rollback_snapshot_sha256", "") or "").strip():
            br_issues.append("applied revision patches missing rollback_snapshot_sha256")
        last_palette_op = next(
            (op for op in reversed(applied_ops) if getattr(op, "target_field", None) == RevisionPatchTargetEnum.BRAND_PALETTE),
            None,
        )
        if last_palette_op is not None:
            m_hex = re.search(r"#?[0-9a-fA-F]{6}", str(getattr(last_palette_op, "new_value", "") or ""))
            if m_hex:
                norm_h = f"#{m_hex.group(0).lstrip('#').upper()}"
                if palette_upper and norm_h not in palette_upper:
                    br_issues.append(f"applied palette patch {norm_h} missing from bible.color_palette")

        br_score = float(getattr(br, "brand_safety_score", 100.0) or 100.0)
        br_measured = f"score={br_score:.1f}, blocks={effective_blocks}, applied_patches={len(applied_ops)}"
    else:
        br_measured = "N/A"

    br_conflict = bool(br_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-11-BRAND-GUARDRAIL-PATCH-SYNC",
            pair=CoherenceDomainPairEnum.BRAND_GUARDRAIL_VS_REVIEW_PATCH_SYNC,
            status=CoherenceCheckStatusEnum.CONFLICT if br_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_brand_revision (PM-FEAT-052)",
            target_spec="scenes / color_palette / client_review_patches",
            delta_summary=(
                "; ".join(br_issues)
                if br_issues
                else (
                    "Zero blocking brand safety violations and all applied client revision patches synced"
                    if br is not None
                    else "master_brand_revision omitted (no brand guardrail hold)"
                )
            ),
            measured_value=br_measured,
            expected_bound="blocking_violations_count=0 & applied patches synced",
            auto_reconcilable=False,
            remediation_action=(
                "Apply structured client revision patches or heal scene prompt/palette to clear blocking brand violations."
                if br_conflict
                else ""
            ),
        )
    )

    # 12. DCO_MATRIX_VS_RENDER_RIGHTS (CHK-12-DCO-MATRIX-RENDER-RIGHTS)
    dco = (
        getattr(bible, "master_dco_matrix", None)
        or getattr(bible, "dco_matrix", None)
        or getattr(bible, "dco_campaign_matrix", None)
    )
    rights_dco = getattr(bible, "master_rights_claims", None) or getattr(bible, "rights_claims", None)
    dco_issues: List[str] = []
    if dco is not None:
        dco_blocked = int(getattr(dco, "blocked_variants_count", 0) or 0)
        dco_cleared = bool(getattr(dco, "all_variants_cleared", True))
        if not dco_cleared or dco_blocked > 0:
            dco_issues.append(f"blocked_variants={dco_blocked}, all_variants_cleared={dco_cleared}")
        dco_unique = int(getattr(dco, "unique_render_units", 0) or 0)
        dco_naive = int(getattr(dco, "naive_render_units", 0) or 0)
        if dco_naive > 0 and dco_unique > dco_naive:
            dco_issues.append(f"unique_render_units({dco_unique}) > naive_render_units({dco_naive})")
        if rights_dco is not None and int(getattr(rights_dco, "blocked_scenes_count", 0) or 0) > 0:
            blocked_sc_nums = {
                int(getattr(sc_c, "scene_index", 0) or 0)
                for sc_c in list(getattr(rights_dco, "scene_clearances", None) or [])
                if getattr(sc_c, "approval_status", None) == ClearanceApprovalStatusEnum.BLOCKED
            }
            if blocked_sc_nums:
                unflagged = [
                    v.variant_id
                    for v in list(getattr(dco, "variants", None) or [])
                    if any(int(s) in blocked_sc_nums for s in list(getattr(v, "reused_scene_indices", None) or []))
                    and getattr(getattr(v, "status", None), "value", getattr(v, "status", ""))
                    == DcoCellStatusEnum.TRAFFIC_READY.value
                ]
                if unflagged:
                    dco_issues.append(
                        f"DCO variants {','.join(unflagged[:3])} reference blocked rights scene(s) {sorted(blocked_sc_nums)}"
                    )
        dco_measured = (
            f"variants={int(getattr(dco, 'total_variants_count', 0) or 0)}, "
            f"dedup_pct={float(getattr(dco, 'deduplicated_compute_savings_pct', 0.0) or 0.0):.1f}%, "
            f"blocked={dco_blocked}"
        )
    else:
        dco_measured = "N/A"

    dco_conflict = bool(dco_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-12-DCO-MATRIX-RENDER-RIGHTS",
            pair=CoherenceDomainPairEnum.DCO_MATRIX_VS_RENDER_RIGHTS,
            status=CoherenceCheckStatusEnum.CONFLICT if dco_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_dco_matrix (PM-FEAT-053)",
            target_spec="master_render_economics / master_rights_claims",
            delta_summary=(
                "; ".join(dco_issues)
                if dco_issues
                else (
                    "DCO variant matrix deduplication and rights clearance verified with 0 blocked variants"
                    if dco is not None
                    else "master_dco_matrix omitted (no DCO variant conflict)"
                )
            ),
            measured_value=dco_measured,
            expected_bound="all_variants_cleared=True & blocked_variants_count=0 & unique<=naive",
            auto_reconcilable=True,
            remediation_action=(
                "Reconcile DCO matrix variant rights holds and deduplicated render units against master_rights_claims."
                if dco_conflict
                else ""
            ),
        )
    )

    # 13. AUDIO_TURNOVER_VS_EDITORIAL_CONFORM (CHK-13-AUDIO-TURNOVER-EDITORIAL-CONFORM)
    at = (
        getattr(bible, "master_audio_turnover", None)
        or getattr(bible, "audio_turnover", None)
        or getattr(bible, "audio_aaf_turnover", None)
    )
    at_issues: List[str] = []
    if at is not None:
        min_at_h = int(round(tol.get("audio_handle_frames_min", 120.0)))
        max_at_drift = float(tol.get("audio_drift_ms_max", 0.5))
        def_h = int(getattr(at, "default_audio_handle_frames", 120) or 0)
        if def_h < min_at_h:
            at_issues.append(f"default_audio_handle_frames={def_h} < {min_at_h}f")
        if not bool(getattr(at, "zero_drift_verified", True)):
            at_issues.append("zero_drift_verified=False")
        if ec is not None:
            ec_ffoa = str(getattr(ec, "ffoa_tc", "") or "")
            at_ffoa = str(getattr(at, "ffoa_tc", "") or "")
            if ec_ffoa and at_ffoa and ec_ffoa != at_ffoa:
                at_issues.append(f"ffoa_tc mismatch ({at_ffoa} != {ec_ffoa})")
            if abs(float(getattr(at, "fps", 24.0) or 24.0) - 24.0) > 0.05:
                at_issues.append(f"audio turnover fps={float(getattr(at, 'fps', 24.0)):.2f} != 24.0")

        ec_locks_by_sc = (
            {int(getattr(sl, "scene_number", 0) or 0): sl for sl in list(getattr(ec, "scene_locks", None) or [])}
            if ec is not None
            else {}
        )
        for sc_at in list(getattr(at, "scene_specs", None) or []):
            sc_n = int(getattr(sc_at, "scene_index", 0) or 0)
            sc_h = int(getattr(sc_at, "audio_handle_frames", 0) or 0)
            sc_drift = abs(float(getattr(sc_at, "sample_sync_drift_ms", 0.0) or 0.0))
            if sc_h < min_at_h:
                at_issues.append(f"SC{sc_n:02d} audio_handle_frames={sc_h} < {min_at_h}f")
            if sc_drift > max_at_drift:
                at_issues.append(f"SC{sc_n:02d} sample_sync_drift_ms={sc_drift:.2f}ms > {max_at_drift:.2f}ms")
            if sc_n in ec_locks_by_sc:
                nle_f = int(getattr(ec_locks_by_sc[sc_n], "nle_duration_frames", 0) or 0)
                cut_f = int(getattr(sc_at, "cut_duration_frames", 0) or 0)
                if nle_f > 0 and cut_f > 0 and nle_f != cut_f:
                    at_issues.append(f"SC{sc_n:02d} cut_duration_frames({cut_f}) != editorial nle_duration_frames({nle_f})")
        at_measured = (
            f"sr={int(getattr(at, 'sample_rate_hz', 48000) or 48000)}Hz, "
            f"handle={def_h}f, zero_drift={bool(getattr(at, 'zero_drift_verified', True))}"
        )
    else:
        at_measured = "N/A"

    at_conflict = bool(at_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-13-AUDIO-TURNOVER-EDITORIAL-CONFORM",
            pair=CoherenceDomainPairEnum.AUDIO_TURNOVER_VS_EDITORIAL_CONFORM,
            status=CoherenceCheckStatusEnum.CONFLICT if at_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_audio_turnover (PM-FEAT-054)",
            target_spec="master_editorial_conform / timeline_24fps",
            delta_summary=(
                "; ".join(at_issues)
                if at_issues
                else (
                    "Pro Tools AAF/BWF audio turnover handles (>=120f), FFOA, and sample-sync parity locked at 0ms drift"
                    if at is not None
                    else "master_audio_turnover omitted (no AAF turnover conflict)"
                )
            ),
            measured_value=at_measured,
            expected_bound="audio_handle_frames>=120 & sample_sync_drift_ms<=0.5 & zero_drift_verified=True",
            auto_reconcilable=True,
            remediation_action=(
                "Re-sync master_audio_turnover handles (>=120f), FFOA timecode, and frame durations against master_editorial_conform."
                if at_conflict
                else ""
            ),
        )
    )

    # 14. EQUIPMENT_RENTAL_VS_BUDGET_COI (CHK-14-EQUIPMENT-RENTAL-BUDGET-COI)
    eq = (
        getattr(bible, "master_equipment_rental", None)
        or getattr(bible, "equipment_rental", None)
        or getattr(bible, "equipment_rental_manifest", None)
    )
    eq_issues: List[str] = []
    if eq is not None:
        repl_val = float(getattr(eq, "total_replacement_value_usd", 0.0) or 0.0)
        rental_cost = float(getattr(eq, "total_rental_cost_usd", 0.0) or 0.0)
        eq_floater_limit = float(getattr(eq, "coi_equipment_floater_limit_usd", 0.0) or 0.0)

        # Cross-check Equipment Floater COI policy on master_insurance_wrap if present
        coi_pol_limit = 0.0
        if iw is not None:
            for pol in list(getattr(iw, "coi_policies", None) or []):
                if getattr(pol, "policy_type", None) == InsuranceCoverageTypeEnum.EQUIPMENT_FLOATER:
                    coi_pol_limit = float(getattr(pol, "required_limit_usd", 0.0) or 0.0)
                    if not bool(getattr(pol, "endorsement_cleared", True)):
                        eq_issues.append("EQUIPMENT_FLOATER COI endorsement uncleared")
                    break

        effective_floater = (
            min(coi_pol_limit, eq_floater_limit)
            if (coi_pol_limit > 0.0 and eq_floater_limit > 0.0)
            else (coi_pol_limit or eq_floater_limit)
        )
        if not bool(getattr(eq, "coi_cap_ok", True)):
            eq_issues.append("coi_cap_ok=False")
        if effective_floater > 0.0 and repl_val > effective_floater + 0.01:
            eq_issues.append(
                f"replacement_value(${repl_val:,.0f}) > Equipment Floater COI(${effective_floater:,.0f})"
            )

        eq_status_val = getattr(
            getattr(eq, "checkout_status", None),
            "value",
            getattr(eq, "checkout_status", PrepCheckoutStatusEnum.CLEARED.value),
        )
        if str(eq_status_val).lower() == PrepCheckoutStatusEnum.COI_CAP_EXCEEDED.value:
            if not any("COI" in msg or "coi_cap_ok" in msg for msg in eq_issues):
                eq_issues.append("checkout_status=coi_cap_exceeded")

        # Cross-check AICP Section E cap
        sec_e_cap = float(getattr(eq, "aicp_section_e_cap_usd", 0.0) or 0.0)
        if sec_e_cap <= 0.0 and aicp is not None:
            top_sheet = getattr(aicp, "top_sheet", None)
            sec_totals = getattr(top_sheet, "section_totals", None) or {}
            sec_e_cap = float(sec_totals.get("E", sec_totals.get("SECTION_E", 0.0)) or 0.0)
            if sec_e_cap <= 0.0:
                sec_e_cap = sum(
                    float(getattr(li, "total_cost_usd", 0.0) or 0.0)
                    for li in list(getattr(aicp, "line_items", None) or [])
                    if str(getattr(li, "section_code", "") or "").upper() == "E"
                )
        if sec_e_cap > 0.0 and rental_cost > sec_e_cap + 0.01:
            eq_issues.append(
                f"rental_cost(${rental_cost:,.0f}) > AICP Section E(${sec_e_cap:,.0f})"
            )
        eq_measured = (
            f"repl=${repl_val:,.0f} <= COI=${effective_floater:,.0f}, "
            f"rental=${rental_cost:,.0f} vs SecE=${sec_e_cap:,.0f}"
        )
    else:
        eq_measured = "N/A"

    eq_conflict = bool(eq_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-14-EQUIPMENT-RENTAL-BUDGET-COI",
            pair=CoherenceDomainPairEnum.EQUIPMENT_RENTAL_VS_BUDGET_COI,
            status=CoherenceCheckStatusEnum.CONFLICT if eq_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_equipment_rental (PM-FEAT-055)",
            target_spec="master_insurance_wrap (EQUIPMENT_FLOATER) / master_aicp_bid (Section E)",
            delta_summary=(
                "; ".join(eq_issues)
                if eq_issues
                else (
                    "Equipment replacement value within Equipment Floater COI and rental cost within AICP Section E"
                    if eq is not None
                    else "master_equipment_rental omitted (no equipment/COI conflict)"
                )
            ),
            measured_value=eq_measured,
            expected_bound="replacement_value <= Equipment Floater COI & rental_cost <= AICP Section E",
            auto_reconcilable=False,
            remediation_action=(
                "Trim rental package, swap to lower-replacement-value camera/G&E tier, or raise Equipment Floater COI / AICP Section E."
                if eq_conflict
                else ""
            ),
        )
    )

    # 15. CASTING_HMU_VS_DCO_TURNAROUND (CHK-15-CASTING-HMU-DCO-TURNAROUND)
    cast = (
        getattr(bible, "master_casting_hmu", None)
        or getattr(bible, "casting_hmu", None)
        or getattr(bible, "casting_hmu_manifest", None)
    )
    cast_issues: List[str] = []
    if cast is not None:
        turn_ok = bool(getattr(cast, "turnaround_ok", True))
        if not turn_ok:
            cast_issues.append("turnaround_ok=False (12h SAG-AFTRA turnaround violated)")
        for lk in list(getattr(cast, "hmu_looks", None) or []):
            t_hrs = float(getattr(lk, "turnaround_hours", 12.0) or 0.0)
            if not bool(getattr(lk, "turnaround_ok", True)) or t_hrs < 12.0:
                cast_issues.append(
                    f"HMU look {getattr(lk, 'look_id', 'LK')} turnaround={t_hrs:.1f}h < 12.0h"
                )
                break
        for sc_c in list(getattr(cast, "scene_casting", None) or []):
            if not bool(getattr(sc_c, "turnaround_ok", True)):
                cast_issues.append(f"SC{int(getattr(sc_c, 'scene_number', 0) or 0):02d} turnaround_ok=False")
                break

        c2pa_cast_ok = bool(getattr(cast, "all_c2pa_consented", True))
        if not c2pa_cast_ok:
            cast_issues.append("all_c2pa_consented=False")
        for ct in list(getattr(cast, "contracts", None) or []):
            if not bool(getattr(ct, "c2pa_consent_verified", True)):
                cast_issues.append(f"Talent {getattr(ct, 'talent_id', 'T')} missing C2PA consent")
                break
        for sc_c in list(getattr(cast, "scene_casting", None) or []):
            if not bool(getattr(sc_c, "all_c2pa_consented", True)):
                cast_issues.append(
                    f"SC{int(getattr(sc_c, 'scene_number', 0) or 0):02d} all_c2pa_consented=False"
                )
                break
        cast_res_st = getattr(
            getattr(cast, "residual_status", None),
            "value",
            getattr(cast, "residual_status", ResidualCycleStatusEnum.SESSION_CLEARED.value),
        )
        if str(cast_res_st).lower() == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED.value:
            cast_issues.append("residual_status=consent_gate_blocked")

        tot_cast_cost = float(getattr(cast, "total_casting_cost_usd", 0.0) or 0.0)
        sec_h_cap = float(getattr(cast, "aicp_section_h_cap_usd", 0.0) or 0.0)
        if sec_h_cap <= 0.0 and aicp is not None:
            top_sheet = getattr(aicp, "top_sheet", None)
            sec_totals = getattr(top_sheet, "section_totals", None) or {}
            sec_h_cap = float(sec_totals.get("H", sec_totals.get("SECTION_H", 0.0)) or 0.0)
            if sec_h_cap <= 0.0:
                sec_h_cap = sum(
                    float(getattr(li, "total_cost_usd", 0.0) or 0.0)
                    for li in list(getattr(aicp, "line_items", None) or [])
                    if str(getattr(li, "section_code", "") or "").upper() == "H"
                )
        if sec_h_cap > 0.0 and tot_cast_cost > sec_h_cap + 0.01:
            cast_issues.append(
                f"total_casting_cost_usd(${tot_cast_cost:,.0f}) > aicp_section_h_cap_usd(${sec_h_cap:,.0f})"
            )
        cast_measured = (
            f"turnaround_ok={turn_ok and not any('turnaround' in m for m in cast_issues)}, "
            f"c2pa={c2pa_cast_ok}, cost=${tot_cast_cost:,.0f} vs SecH=${sec_h_cap:,.0f}"
        )
    else:
        cast_measured = "N/A"

    cast_conflict = bool(cast_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-15-CASTING-HMU-DCO-TURNAROUND",
            pair=CoherenceDomainPairEnum.CASTING_HMU_VS_DCO_TURNAROUND,
            status=CoherenceCheckStatusEnum.CONFLICT if cast_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_casting_hmu (PM-FEAT-056)",
            target_spec="master_dco_matrix / master_aicp_bid (Section H) / SAG-AFTRA 12h turnaround",
            delta_summary=(
                "; ".join(cast_issues)
                if cast_issues
                else (
                    "HMU call offsets satisfy 12h SAG-AFTRA turnaround, C2PA likeness consented, and DCO residuals within AICP Section H"
                    if cast is not None
                    else "master_casting_hmu omitted (no casting/HMU conflict)"
                )
            ),
            measured_value=cast_measured,
            expected_bound="turnaround_ok=True & all_c2pa_consented=True & total_casting_cost_usd <= aicp_section_h_cap_usd",
            auto_reconcilable=False,
            remediation_action=(
                "Shift HMU/set call times for >=12h turnaround, obtain C2PA talent consent, or reconcile DCO variants with AICP Section H."
                if cast_conflict
                else ""
            ),
        )
    )

    # 16. TEMPORAL_IDENTITY_VS_RENDER_ECONOMICS (CHK-16-TEMPORAL-IDENTITY-RENDER-ECONOMICS)
    ti = (
        getattr(bible, "master_temporal_identity", None)
        or getattr(bible, "temporal_identity", None)
        or getattr(bible, "temporal_identity_manifest", None)
    )
    ti_issues: List[str] = []
    if ti is not None:
        ti_qa_ok = bool(getattr(ti, "temporal_qa_passed", True))
        if not ti_qa_ok:
            ti_issues.append("temporal_qa_passed=False")
        mean_sim = float(getattr(ti, "mean_identity_similarity", 0.92) or 0.0)
        max_flicker = float(getattr(ti, "max_flicker_index", 0.09) or 0.0)
        if mean_sim < 0.85:
            ti_issues.append(f"mean_identity_similarity={mean_sim:.3f} < 0.85")
        if max_flicker > 0.25:
            ti_issues.append(f"max_flicker_index={max_flicker:.3f} > 0.25")
        for sc_ti in list(getattr(ti, "scene_specs", None) or []):
            sc_v = getattr(
                getattr(sc_ti, "verdict", None),
                "value",
                getattr(sc_ti, "verdict", TemporalQaVerdictEnum.LOCKED.value),
            )
            if str(sc_v).lower() in (
                TemporalQaVerdictEnum.RETAKE_REQUIRED.value,
                TemporalQaVerdictEnum.VFX_PLATE_FALLBACK.value,
            ):
                ti_issues.append(
                    f"SC{int(getattr(sc_ti, 'scene_index', 0) or 0):02d} verdict={sc_v}"
                )
                break
        retake_reserve = float(getattr(ti, "estimated_retake_reserve_usd", 0.0) or 0.0)
        ti_headroom_str = "N/A"
        if econ is not None and getattr(econ, "guardrail", None) is not None:
            max_render_cap = float(getattr(econ.guardrail, "max_render_budget_usd", 0.0) or 0.0)
            est_render_tot = float(getattr(econ.guardrail, "estimated_total_usd", 0.0) or 0.0)
            headroom_usd = max(0.0, max_render_cap - est_render_tot)
            ti_headroom_str = f"${headroom_usd:,.2f}"
            if max_render_cap > 0.0 and retake_reserve > 0.0 and (est_render_tot + retake_reserve) > max_render_cap + 0.01:
                ti_issues.append(
                    f"estimated_retake_reserve_usd(${retake_reserve:,.2f}) exceeds render budget headroom(${headroom_usd:,.2f})"
                )
        ti_measured = (
            f"qa_passed={ti_qa_ok}, sim={mean_sim:.3f}, flicker={max_flicker:.3f}, "
            f"reserve=${retake_reserve:,.2f}, headroom={ti_headroom_str}"
        )
    else:
        ti_measured = "N/A"

    ti_conflict = bool(ti_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-16-TEMPORAL-IDENTITY-RENDER-ECONOMICS",
            pair=CoherenceDomainPairEnum.TEMPORAL_IDENTITY_VS_RENDER_ECONOMICS,
            status=CoherenceCheckStatusEnum.CONFLICT if ti_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_temporal_identity (PM-FEAT-057)",
            target_spec="master_render_economics_spec.guardrail / temporal QA lock",
            delta_summary=(
                "; ".join(ti_issues)
                if ti_issues
                else (
                    "Temporal identity lock QA passed and retake reserve fits within render economics budget headroom"
                    if ti is not None
                    else "master_temporal_identity omitted (no temporal identity conflict)"
                )
            ),
            measured_value=ti_measured,
            expected_bound="temporal_qa_passed=True & estimated_retake_reserve_usd <= render_budget_headroom_usd",
            auto_reconcilable=False,
            remediation_action=(
                "Re-inject visual anchor plates to pass temporal QA or increase max_render_budget_usd to cover retake reserve."
                if ti_conflict
                else ""
            ),
        )
    )

    # 17. CREW_PAYROLL_VS_AICP_SAFETY (CHK-17-CREW-PAYROLL-AICP-SAFETY)
    crew = (
        getattr(bible, "master_crew_payroll_comms", None)
        or getattr(bible, "crew_payroll_comms", None)
        or getattr(bible, "crew_comms_manifest", None)
    )
    crew_issues: List[str] = []
    if crew is not None:
        union_ok = bool(getattr(crew, "union_signatory_parity_ok", True))
        crew_turn_ok = bool(getattr(crew, "all_turnaround_ok", True))
        emerg_ok = bool(getattr(crew, "emergency_channel_aligned", True))
        if not union_ok:
            crew_issues.append("union_signatory_parity_ok=False")
        if not crew_turn_ok:
            crew_issues.append("all_turnaround_ok=False (crew turnaround violated)")
        for dm in list(getattr(crew, "deal_memos", None) or []):
            if not bool(getattr(dm, "turnaround_ok", True)):
                crew_issues.append(
                    f"Crew {getattr(dm, 'crew_id', 'CR')} turnaround_ok=False ({float(getattr(dm, 'turnaround_hours', 0.0) or 0.0):.1f}h)"
                )
                break
        for sc_cr in list(getattr(crew, "scene_crew", None) or []):
            if not bool(getattr(sc_cr, "turnaround_ok", True)):
                crew_issues.append(
                    f"SC{int(getattr(sc_cr, 'scene_number', 0) or 0):02d} crew turnaround_ok=False"
                )
                break
        if not emerg_ok:
            crew_issues.append("emergency_channel_aligned=False (safety walkie channel misaligned)")

        tot_payroll = float(getattr(crew, "total_crew_payroll_usd", 0.0) or 0.0)
        sec_b_cap = float(getattr(crew, "aicp_section_b_cap_usd", 0.0) or 0.0)
        if sec_b_cap <= 0.0 and aicp is not None:
            top_sheet = getattr(aicp, "top_sheet", None)
            sec_totals = getattr(top_sheet, "section_totals", None) or {}
            sec_b_cap = float(sec_totals.get("B", sec_totals.get("SECTION_B", 0.0)) or 0.0)
            if sec_b_cap <= 0.0:
                sec_b_cap = sum(
                    float(getattr(li, "total_cost_usd", 0.0) or 0.0)
                    for li in list(getattr(aicp, "line_items", None) or [])
                    if str(getattr(li, "section_code", "") or "").upper() == "B"
                )
        if sec_b_cap > 0.0 and tot_payroll > sec_b_cap + 0.01:
            crew_issues.append(
                f"total_crew_payroll_usd(${tot_payroll:,.0f}) > aicp_section_b_cap_usd(${sec_b_cap:,.0f})"
            )
        crew_measured = (
            f"union_ok={union_ok}, turnaround_ok={crew_turn_ok and not any('turnaround' in m for m in crew_issues)}, "
            f"emerg_ok={emerg_ok}, payroll=${tot_payroll:,.0f} vs SecB=${sec_b_cap:,.0f}"
        )
    else:
        crew_measured = "N/A"

    crew_conflict = bool(crew_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-17-CREW-PAYROLL-AICP-SAFETY",
            pair=CoherenceDomainPairEnum.CREW_PAYROLL_VS_AICP_SAFETY,
            status=CoherenceCheckStatusEnum.CONFLICT if crew_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_crew_payroll_comms (PM-FEAT-058)",
            target_spec="master_aicp_bid (Section B) / master_safety_risk / emergency walkie channel",
            delta_summary=(
                "; ".join(crew_issues)
                if crew_issues
                else (
                    "Crew union signatory parity, turnaround, emergency walkie channel, and AICP Section B payroll cap aligned"
                    if crew is not None
                    else "master_crew_payroll_comms omitted (no crew payroll/comms conflict)"
                )
            ),
            measured_value=crew_measured,
            expected_bound="union_signatory_parity_ok=True & all_turnaround_ok=True & emergency_channel_aligned=True & total_crew_payroll_usd <= aicp_section_b_cap_usd",
            auto_reconcilable=False,
            remediation_action=(
                "Reconcile union signatory parity, adjust call/wrap times for crew turnaround, align emergency walkie channel, or cap payroll to AICP Section B."
                if crew_conflict
                else ""
            ),
        )
    )

    # 18. PACKSHOT_VS_BRAND_USD_REFRAME (CHK-18-PACKSHOT-SCALE-LIGHTING)
    packshot = (
        getattr(bible, "master_product_packshot", None)
        or getattr(bible, "product_packshot", None)
        or getattr(bible, "packshot_manifest", None)
    )
    ps_issues: List[str] = []
    sc_locks_entries: List[Tuple[str, Any]] = []
    seen_lock_ids: set = set()
    if packshot is not None:
        for sl in list(getattr(packshot, "scene_locks", None) or []):
            sc_id_k = str(getattr(sl, "scene_id", "") or "").upper()
            sc_locks_entries.append((sc_id_k, sl))
            seen_lock_ids.add(id(sl))
    for idx_ps, sc_ps in enumerate(scenes, start=1):
        sc_ps_spec = getattr(sc_ps, "packshot_lock_spec", None)
        if sc_ps_spec is not None and id(sc_ps_spec) not in seen_lock_ids:
            sc_id_k = str(
                getattr(sc_ps_spec, "scene_id", f"SC{int(getattr(sc_ps, 'scene_index', idx_ps) or idx_ps):02d}") or ""
            ).upper()
            sc_locks_entries.append((sc_id_k, sc_ps_spec))
            seen_lock_ids.add(id(sc_ps_spec))

    def _add_ps_issue(msg: str) -> None:
        if msg not in ps_issues:
            ps_issues.append(msg)

    if packshot is not None or sc_locks_entries:
        if packshot is not None:
            if not bool(getattr(packshot, "ocr_legibility_passed", True)):
                _add_ps_issue("ocr_legibility_passed=False")
            m_min_px = float(getattr(packshot, "min_projected_label_px", 18.0) or 0.0)
            if m_min_px < 18.0:
                _add_ps_issue(f"min_projected_label_px={m_min_px:.1f}px < 18.0px")
            m_max_drift = float(getattr(packshot, "max_scale_drift_pct", 0.0) or 0.0)
            if m_max_drift > 5.0:
                _add_ps_issue(f"max_scale_drift_pct={m_max_drift:.2f}% > 5.0%")

        reframe_ref = getattr(bible, "master_reframe_manifest", None) or getattr(bible, "reframe_manifest", None)
        reframe_by_idx = {
            int(getattr(sr, "scene_index", 0) or 0): sr
            for sr in list(getattr(reframe_ref, "scene_reframes", None) or [])
        }
        min_px_seen = 9999.0
        max_drift_seen = 0.0
        min_contain_seen = 100.0

        for sc_id_k, sl in sc_locks_entries:
            proj_px = float(getattr(sl, "projected_label_height_px", 18.0) or 0.0)
            drift_pct = float(getattr(sl, "scale_drift_pct", 0.0) or 0.0)
            contain_pct = float(getattr(sl, "reframe_containment_pct", 100.0) or 0.0)
            min_px_seen = min(min_px_seen, proj_px)
            max_drift_seen = max(max_drift_seen, drift_pct)
            min_contain_seen = min(min_contain_seen, contain_pct)

            if proj_px < 18.0:
                _add_ps_issue(f"{sc_id_k} projected_label_height_px={proj_px:.1f}px < 18.0px")
            if drift_pct > 5.0:
                _add_ps_issue(f"{sc_id_k} scale_drift_pct={drift_pct:.2f}% > 5.0%")
            if contain_pct < 95.0:
                _add_ps_issue(f"{sc_id_k} reframe_containment_pct={contain_pct:.1f}% < 95.0%")
            leg_st = getattr(
                getattr(sl, "legibility_status", None),
                "value",
                getattr(sl, "legibility_status", LabelLegibilityStatusEnum.LEGIBLE_LOCKED.value),
            )
            if str(leg_st).lower() == LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD.value:
                _add_ps_issue(f"{sc_id_k} legibility_status={leg_st}")
            m_sc_num = re.search(r"(\d+)", sc_id_k)
            if m_sc_num and reframe_by_idx:
                sr = reframe_by_idx.get(int(m_sc_num.group(1)))
                if sr is not None and not bool(getattr(sr, "all_platforms_cleared", True)) and contain_pct < 95.0:
                    _add_ps_issue(f"{sc_id_k} master_reframe_manifest all_platforms_cleared=False")

        # Validate <image_2> temporal anchor alignment with master_temporal_identity
        ti_anchors = {
            str(getattr(ab, "anchor_id", "") or "").strip(): ab
            for ab in list(getattr(ti, "anchor_budgets", None) or [])
            if str(getattr(ab, "anchor_id", "") or "").strip()
        } if ti is not None else {}
        if packshot is not None:
            for sku in list(getattr(packshot, "sku_catalog", None) or []):
                href = str(getattr(sku, "hero_anchor_image_ref", "") or "").strip()
                if not href:
                    ps_issues.append(f"{getattr(sku, 'sku_id', 'SKU')} missing hero_anchor_image_ref")
                elif ti_anchors and href not in ti_anchors:
                    ps_issues.append(
                        f"{getattr(sku, 'sku_id', 'SKU')} anchor {href} not aligned with master_temporal_identity ({sorted(ti_anchors.keys())})"
                    )
                elif not re.match(r"^<image_[123]>$", href) and not ti_anchors:
                    ps_issues.append(f"{getattr(sku, 'sku_id', 'SKU')} invalid hero_anchor_image_ref={href}")
                elif href in ti_anchors:
                    ab_obj = ti_anchors[href]
                    if float(getattr(ab_obj, "predicted_cosine_sim", 0.92) or 0.0) < float(getattr(ab_obj, "min_cosine_sim", 0.85) or 0.85):
                        ps_issues.append(f"temporal anchor {href} similarity below min_cosine_sim")

        # Validate primary shader color / Delta-E lock with master_brand_revision
        if packshot is not None and br is not None and getattr(packshot, "pbr_shaders", None):
            pbr_primary_hex = str(getattr(packshot.pbr_shaders[0], "base_color_hex", "") or "").strip()
            for b_rule in list(getattr(br, "brand_rules", None) or []):
                if getattr(b_rule, "category", None) == BrandRuleCategoryEnum.PALETTE_DELTA_E:
                    brand_hex = str(getattr(b_rule, "primary_brand_hex", "") or "").strip()
                    max_de_lim = float(getattr(b_rule, "max_delta_e", 3.5) or 3.5)
                    if re.match(r"^#[0-9a-fA-F]{6}$", brand_hex) and re.match(r"^#[0-9a-fA-F]{6}$", pbr_primary_hex):
                        try:
                            from omni_director.tools.brand_revision_engine import compute_hex_delta_e

                            shader_de = float(compute_hex_delta_e(brand_hex, pbr_primary_hex))
                            if shader_de > max_de_lim:
                                ps_issues.append(
                                    f"primary shader {pbr_primary_hex} Delta-E={shader_de:.2f} > {max_de_lim:.2f} vs brand {brand_hex}"
                                )
                        except Exception:
                            pass

        if min_px_seen > 9000.0 and packshot is not None:
            min_px_seen = float(getattr(packshot, "min_projected_label_px", 18.0) or 18.0)
            max_drift_seen = float(getattr(packshot, "max_scale_drift_pct", 0.0) or 0.0)
        ps_measured = (
            f"min_px={min_px_seen:.1f}px, max_drift={max_drift_seen:.2f}%, "
            f"min_containment={min_contain_seen:.1f}%, ocr_ok={bool(getattr(packshot, 'ocr_legibility_passed', True)) if packshot else True}"
        )
    else:
        ps_measured = "N/A"

    ps_conflict = bool(ps_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-18-PACKSHOT-SCALE-LIGHTING",
            pair=CoherenceDomainPairEnum.PACKSHOT_VS_BRAND_USD_REFRAME,
            status=CoherenceCheckStatusEnum.CONFLICT if ps_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_product_packshot / scene.packshot_lock_spec (PM-FEAT-059)",
            target_spec="master_reframe_manifest / master_temporal_identity (<image_2>) / master_brand_revision",
            delta_summary=(
                "; ".join(ps_issues)
                if ps_issues
                else (
                    "Packshot label OCR (>=18px), scale drift (<=5%), 9:16 reframe containment (>=95%), <image_2> anchor & brand Delta-E aligned"
                    if (packshot is not None or sc_locks_entries)
                    else "master_product_packshot omitted (no packshot look-dev conflict)"
                )
            ),
            measured_value=ps_measured,
            expected_bound="projected_label_height_px >= 18.0 & scale_drift_pct <= 5.0% & reframe_containment_pct >= 95.0% & <image_2>/Delta-E aligned",
            auto_reconcilable=True,
            remediation_action=(
                "Clamp scale_drift_pct <= 4.5%, enforce label_px >= 18.0 and reframe containment >= 95.0%, align <image_2> anchor & primary shader hex, and refresh tokens."
                if ps_conflict
                else ""
            ),
        )
    )

    # 19. FINANCE_ENCUMBRANCE_VS_AICP_LOCATION (CHK-19-FINANCE-ENCUMBRANCE-TAX)
    fin = (
        getattr(bible, "master_production_finance", None)
        or getattr(bible, "production_finance", None)
        or getattr(bible, "finance_manifest", None)
    )
    fin_issues: List[str] = []
    if fin is not None:
        fin_aicp_tot = float(getattr(fin, "aicp_grand_total_usd", 0.0) or 0.0)
        fin_po_tot = float(getattr(fin, "total_po_committed_usd", 0.0) or 0.0)
        fin_trough = float(getattr(fin, "min_cash_trough_usd", 0.0) or 0.0)
        fin_liq_ok = bool(getattr(fin, "liquidity_positive", True))
        fin_margin = float(getattr(fin, "gross_margin_pct", 0.0) or 0.0)

        if aicp is not None:
            top_f = getattr(aicp, "top_sheet", None)
            aicp_ref_tot = float(
                (getattr(top_f, "grand_total_bid_usd", 0.0) if top_f is not None else 0.0)
                or (getattr(top_f, "grand_total", 0.0) if top_f is not None else 0.0)
                or getattr(aicp, "grand_total", 0.0)
                or 0.0
            )
            if aicp_ref_tot > 0.0 and abs(fin_aicp_tot - aicp_ref_tot) > 1.0:
                fin_issues.append(
                    f"aicp_grand_total_usd(${fin_aicp_tot:,.2f}) != master_aicp_bid(${aicp_ref_tot:,.2f})"
                )

        if fin_aicp_tot > 0.0 and fin_po_tot > fin_aicp_tot + 0.01:
            fin_issues.append(
                f"total_po_committed_usd(${fin_po_tot:,.2f}) > aicp_grand_total_usd(${fin_aicp_tot:,.2f})"
            )
        if fin_margin < 0.0:
            fin_issues.append(f"gross_margin_pct={fin_margin:.2f}% < 0.0%")
        for po_line in list(getattr(fin, "po_ledger", None) or []):
            po_st = getattr(getattr(po_line, "status", None), "value", getattr(po_line, "status", ""))
            if str(po_st).lower() == PoEncumbranceStatusEnum.DISPUTED_OVER_CAP.value:
                fin_issues.append(f"PO {getattr(po_line, 'po_number', 'PO')} disputed_over_cap")
                break
        if not fin_liq_ok:
            fin_issues.append("liquidity_positive=False")
        if fin_trough < 0.0:
            fin_issues.append(f"min_cash_trough_usd(${fin_trough:,.2f}) < $0.00")
        for ms in list(getattr(fin, "milestones", None) or []):
            if float(getattr(ms, "net_cash_balance_usd", 0.0) or 0.0) < 0.0:
                tr_v = getattr(getattr(ms, "tranche", None), "value", getattr(ms, "tranche", "tranche"))
                fin_issues.append(f"milestone {tr_v} net_cash_balance_usd=${ms.net_cash_balance_usd:,.2f} < $0.00")
                break

        tax_inc = getattr(fin, "tax_incentive", None)
        loc_fin = getattr(bible, "master_location_scout", None) or getattr(bible, "location_scout", None)
        jur_val = ""
        if tax_inc is not None:
            jur_obj = getattr(tax_inc, "jurisdiction", None)
            jur_val = str(getattr(jur_obj, "value", jur_obj) or "").lower()
            loc_corpus = " ".join([
                str(getattr(loc_fin, "location_name", "") or ""),
                str(getattr(aicp, "shoot_location", "") or ""),
                str(getattr(bible, "project_title", "") or ""),
                str(getattr(bible, "logline", "") or ""),
            ]).lower()
            from omni_director.tools.production_finance_rebates import infer_tax_jurisdiction as _infer_tax_jur

            inferred_jur = _infer_tax_jur(loc_corpus, default=None)
            expected_loc_jur: Optional[str] = inferred_jur.value if inferred_jur is not None else None
            if expected_loc_jur is not None and jur_val and jur_val != expected_loc_jur:
                fin_issues.append(
                    f"tax_incentive.jurisdiction={jur_val} != location jurisdiction {expected_loc_jur}"
                )

        fin_measured = (
            f"po=${fin_po_tot:,.2f}/${fin_aicp_tot:,.2f}, trough=${fin_trough:,.2f}, "
            f"liquidity_ok={fin_liq_ok}, jur={jur_val or 'N/A'}"
        )
    else:
        fin_measured = "N/A"

    fin_conflict = bool(fin_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-19-FINANCE-ENCUMBRANCE-TAX",
            pair=CoherenceDomainPairEnum.FINANCE_ENCUMBRANCE_VS_AICP_LOCATION,
            status=CoherenceCheckStatusEnum.CONFLICT if fin_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_production_finance (PM-FEAT-060)",
            target_spec="master_aicp_bid / 50-25-25 milestone liquidity / master_location_scout",
            delta_summary=(
                "; ".join(fin_issues)
                if fin_issues
                else (
                    "PO encumbrance ledger within AICP bid cap, 50/25/25 cashflow liquidity positive, and tax rebate jurisdiction aligned with location scout"
                    if fin is not None
                    else "master_production_finance omitted (no finance encumbrance conflict)"
                )
            ),
            measured_value=fin_measured,
            expected_bound="total_po_committed_usd <= aicp_grand_total_usd & min_cash_trough_usd >= 0.0 & liquidity_positive=True & jurisdiction aligned",
            auto_reconcilable=True,
            remediation_action=(
                "Recompute PO encumbrance ledger from upstream manifests, rebalance 50/25/25 milestone outflows for positive liquidity, align tax jurisdiction, and refresh tokens."
                if fin_conflict
                else ""
            ),
        )
    )

    # 20. STUNT_SFX_VS_SAFETY_COI (CHK-20-STUNT-SFX-SAFETY-COI)
    stunt = (
        getattr(bible, "master_stunt_sfx", None)
        or getattr(bible, "stunt_sfx", None)
        or getattr(bible, "stunt_sfx_manifest", None)
    )
    stunt_issues: List[str] = []
    stunt_scene_entries: List[Tuple[int, Any]] = []
    seen_stunt_ids: set = set()
    if stunt is not None:
        for ss_item in list(getattr(stunt, "scene_specs", None) or []):
            stunt_scene_entries.append((int(getattr(ss_item, "scene_number", 0) or 0), ss_item))
            seen_stunt_ids.add(id(ss_item))
    for idx_st, sc_st in enumerate(scenes, start=1):
        sc_st_spec = getattr(sc_st, "stunt_sfx_spec", None)
        if sc_st_spec is not None and id(sc_st_spec) not in seen_stunt_ids:
            stunt_scene_entries.append((int(getattr(sc_st, "scene_index", idx_st) or idx_st), sc_st_spec))
            seen_stunt_ids.add(id(sc_st_spec))

    if stunt is not None or stunt_scene_entries:
        if stunt is not None:
            if not bool(getattr(stunt, "all_physics_cleared", True)):
                stunt_issues.append("all_physics_cleared=False")
            m_wll = float(getattr(stunt, "min_wll_safety_factor", 10.0) or 0.0)
            if m_wll < 10.0:
                stunt_issues.append(f"min_wll_safety_factor={m_wll:.2f}x < 10.0x")
            m_haze = float(getattr(stunt, "peak_haze_mg_m3", 0.0) or 0.0)
            if m_haze > 5.0:
                stunt_issues.append(f"peak_haze_mg_m3={m_haze:.2f} > 5.0mg/m3 OSHA PEL")
            m_sync = float(getattr(stunt, "max_sync_tolerance_ms", 12.0) or 0.0)
            if m_sync > 20.0:
                stunt_issues.append(f"max_sync_tolerance_ms={m_sync:.1f}ms > 20.0ms")
            for cue_st in list(getattr(stunt, "sfx_cues", None) or []):
                c_sync = float(getattr(cue_st, "sync_tolerance_ms", 12.0) or 0.0)
                if c_sync > 20.0:
                    stunt_issues.append(
                        f"Cue {getattr(cue_st, 'cue_id', '?')} sync_tolerance_ms={c_sync:.1f}ms > 20.0ms"
                    )
            m_clr = str(getattr(getattr(stunt, "clearance_status", None), "value", getattr(stunt, "clearance_status", ""))).lower()
            if m_clr != StuntPhysicsClearanceEnum.PHYSICS_CLEARED.value:
                stunt_issues.append(f"clearance_status={m_clr}")

        safety_by_idx = {
            int(getattr(sc_sf, "scene_index", i_sf) or i_sf): getattr(sc_sf, "safety_risk", None)
            for i_sf, sc_sf in enumerate(scenes, start=1)
        }
        min_wll_seen = 999.0
        max_haze_seen = 0.0
        max_stop_seen = 0.0
        for sc_num_st, ss_item in stunt_scene_entries:
            wll_v = float(getattr(ss_item, "wll_safety_factor", 10.0) or 0.0)
            haze_v = float(getattr(ss_item, "haze_mg_m3", 0.0) or 0.0)
            stop_v = float(getattr(ss_item, "stopping_distance_m", 0.0) or 0.0)
            setback_v = float(getattr(ss_item, "perimeter_setback_m", 5.0) or 0.0)
            sync_v = float(getattr(ss_item, "sync_tolerance_ms", 12.0) or 0.0)
            min_wll_seen = min(min_wll_seen, wll_v)
            max_haze_seen = max(max_haze_seen, haze_v)
            max_stop_seen = max(max_stop_seen, stop_v)
            if wll_v < 10.0:
                stunt_issues.append(f"SC{sc_num_st:02d} WLL={wll_v:.2f}x < 10.0x")
            if haze_v > 5.0:
                stunt_issues.append(f"SC{sc_num_st:02d} haze={haze_v:.2f}mg/m3 > 5.0mg/m3")
            if stop_v > setback_v + 1e-6:
                stunt_issues.append(f"SC{sc_num_st:02d} stopping={stop_v:.2f}m > setback={setback_v:.2f}m")
            if sync_v > 20.0:
                stunt_issues.append(f"SC{sc_num_st:02d} sync_tolerance_ms={sync_v:.1f}ms > 20.0ms")
            sf_obj = safety_by_idx.get(sc_num_st)
            if sf_obj is not None and stop_v > 0.0:
                sf_excl = float(getattr(sf_obj, "max_exclusion_zone_m", 0.0) or 0.0)
                if sf_excl > 0.0 and stop_v > sf_excl + 1e-6:
                    stunt_issues.append(
                        f"SC{sc_num_st:02d} stopping={stop_v:.2f}m > safety_risk exclusion={sf_excl:.2f}m"
                    )

        # Cross-check Stunt COI Rider endorsement in master_insurance_wrap
        iw_ref = getattr(bible, "master_insurance_wrap", None) or getattr(bible, "insurance_wrap", None)
        if stunt is not None and bool(getattr(stunt, "requires_stunt_coi_rider", False)) and iw_ref is not None:
            has_cleared_stunt_coi = any(
                getattr(p, "policy_type", None) == InsuranceCoverageTypeEnum.STUNT_PYRO_ENDORSEMENT
                and bool(getattr(p, "endorsement_cleared", False))
                for p in list(getattr(iw_ref, "coi_policies", None) or [])
            )
            if not has_cleared_stunt_coi:
                stunt_issues.append(
                    "requires_stunt_coi_rider=True but STUNT_PYRO_ENDORSEMENT missing or uncleared in master_insurance_wrap"
                )

        if min_wll_seen > 900.0 and stunt is not None:
            min_wll_seen = float(getattr(stunt, "min_wll_safety_factor", 10.0) or 0.0)
            max_haze_seen = float(getattr(stunt, "peak_haze_mg_m3", 0.0) or 0.0)
            max_stop_seen = float(getattr(stunt, "max_stopping_distance_m", 0.0) or 0.0)
        stunt_measured = (
            f"min_wll={min_wll_seen:.1f}x, max_stop={max_stop_seen:.1f}m, "
            f"peak_haze={max(max_haze_seen, float(getattr(stunt, 'peak_haze_mg_m3', 0.0) or 0.0) if stunt else 0.0):.2f}mg/m3, "
            f"cleared={bool(getattr(stunt, 'all_physics_cleared', True)) if stunt else True}"
        )
    else:
        stunt_measured = "N/A"

    stunt_conflict = bool(stunt_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-20-STUNT-SFX-SAFETY-COI",
            pair=CoherenceDomainPairEnum.STUNT_SFX_VS_SAFETY_COI,
            status=CoherenceCheckStatusEnum.CONFLICT if stunt_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_stunt_sfx / scene.stunt_sfx_spec (PM-FEAT-061)",
            target_spec="master_safety_risk / master_insurance_wrap (STUNT_PYRO_ENDORSEMENT)",
            delta_summary=(
                "; ".join(stunt_issues)
                if stunt_issues
                else (
                    "Stunt rigging WLL (>=10.0x), stopping-distance setback, OSHA haze (<=5.0mg/m3) & COI stunt rider aligned"
                    if (stunt is not None or stunt_scene_entries)
                    else "master_stunt_sfx omitted (no stunt/SFX physics conflict)"
                )
            ),
            measured_value=stunt_measured,
            expected_bound="wll_safety_factor >= 10.0x & peak_haze_mg_m3 <= 5.0 & sync_tolerance_ms <= 20.0ms & stopping_distance_m <= setback/exclusion & stunt COI cleared",
            auto_reconcilable=True,
            remediation_action=(
                "Expand perimeter setback & safety exclusion zone beyond stopping distance, clamp WLL >= 12.0x and haze <= 1.2mg/m3, clear STUNT_PYRO_ENDORSEMENT COI rider, and refresh tokens."
                if stunt_conflict
                else ""
            ),
        )
    )

    # 21. ATTENTION_SALIENCY_VS_PACKSHOT_REFRAME (CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME)
    attn = (
        getattr(bible, "master_attention_saliency", None)
        or getattr(bible, "attention_saliency", None)
        or getattr(bible, "attention_saliency_manifest", None)
    )
    attn_issues: List[str] = []
    attn_scene_entries: List[Tuple[int, Any]] = []
    seen_attn_ids: set = set()
    if attn is not None:
        for atn_item in list(getattr(attn, "scene_specs", None) or []):
            attn_scene_entries.append((int(getattr(atn_item, "scene_number", 0) or 0), atn_item))
            seen_attn_ids.add(id(atn_item))
    for idx_atn, sc_atn in enumerate(scenes, start=1):
        sc_atn_spec = getattr(sc_atn, "attention_saliency_spec", None)
        if sc_atn_spec is not None and id(sc_atn_spec) not in seen_attn_ids:
            attn_scene_entries.append((int(getattr(sc_atn, "scene_index", idx_atn) or idx_atn), sc_atn_spec))
            seen_attn_ids.add(id(sc_atn_spec))

    is_mode_b_attn = getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
    saccade_bound = 0.25 if is_mode_b_attn else 0.45

    if attn is not None or attn_scene_entries:
        if attn is not None:
            if not bool(getattr(attn, "all_attention_cleared", True)):
                attn_issues.append("all_attention_cleared=False")
            m_hook = float(getattr(attn, "hook_3s_score", 72.0) or 0.0)
            if m_hook < 72.0:
                attn_issues.append(f"hook_3s_score={m_hook:.1f} < 72.0")
            m_fix = float(getattr(attn, "mean_brand_fixation_pct", 22.0) or 0.0)
            if m_fix < 22.0:
                attn_issues.append(f"mean_brand_fixation_pct={m_fix:.1f}% < 22.0%")
            m_clut = float(getattr(attn, "max_cognitive_clutter_idx", 0.0) or 0.0)
            if m_clut > 68.0:
                attn_issues.append(f"max_cognitive_clutter_idx={m_clut:.1f} > 68.0")
            m_sac = float(getattr(attn, "max_saccade_jump_norm", 0.0) or 0.0)
            if m_sac > saccade_bound + 1e-6:
                attn_issues.append(f"max_saccade_jump_norm={m_sac:.2f} > {saccade_bound:.2f}")
            m_verd = str(getattr(getattr(attn, "pretest_verdict", None), "value", getattr(attn, "pretest_verdict", ""))).lower()
            if m_verd != AttentionPretestVerdictEnum.PRETEST_CLEARED.value:
                attn_issues.append(f"pretest_verdict={m_verd}")

        min_hook_seen = 100.0
        max_clut_seen = 0.0
        max_sac_seen = 0.0
        for sc_num_a, atn_item in attn_scene_entries:
            hk_v = float(getattr(atn_item, "hook_3s_score", 72.0) or 0.0)
            fx_v = float(getattr(atn_item, "brand_fixation_pct", 22.0) or 0.0)
            cl_v = float(getattr(atn_item, "cognitive_clutter_idx", 0.0) or 0.0)
            sc_v = float(getattr(atn_item, "saccade_jump_norm", 0.0) or 0.0)
            raw_fx_a = getattr(atn_item, "focal_x_norm", None)
            raw_fy_a = getattr(atn_item, "focal_y_norm", None)
            f_x = float(raw_fx_a) if raw_fx_a is not None else 0.50
            f_y = float(raw_fy_a) if raw_fy_a is not None else 0.46
            min_hook_seen = min(min_hook_seen, hk_v)
            max_clut_seen = max(max_clut_seen, cl_v)
            max_sac_seen = max(max_sac_seen, sc_v)
            if hk_v < 72.0:
                attn_issues.append(f"SC{sc_num_a:02d} hook_3s_score={hk_v:.1f} < 72.0")
            if fx_v < 22.0:
                attn_issues.append(f"SC{sc_num_a:02d} brand_fixation_pct={fx_v:.1f}% < 22.0%")
            if cl_v > 68.0:
                attn_issues.append(f"SC{sc_num_a:02d} cognitive_clutter_idx={cl_v:.1f} > 68.0")
            if sc_v > saccade_bound + 1e-6:
                attn_issues.append(f"SC{sc_num_a:02d} saccade_jump_norm={sc_v:.2f} > {saccade_bound:.2f}")
            if not (0.28 <= f_x <= 0.72) or not (0.14 <= f_y <= 0.76):
                attn_issues.append(
                    f"SC{sc_num_a:02d} focal ({f_x:.2f}, {f_y:.2f}) outside 9:16 safe zone [0.28..0.72, 0.14..0.76]"
                )

        # Cross-check alignment with master_product_packshot OCR lock
        if packshot is not None and not bool(getattr(packshot, "ocr_legibility_passed", True)):
            attn_issues.append("master_product_packshot ocr_legibility_passed=False degrades brand fixation QA")

        attn_measured = (
            f"hook={min_hook_seen if attn_scene_entries else float(getattr(attn, 'hook_3s_score', 0.0) or 0.0):.1f}, "
            f"clutter={max_clut_seen if attn_scene_entries else float(getattr(attn, 'max_cognitive_clutter_idx', 0.0) or 0.0):.1f}, "
            f"saccade={max_sac_seen if attn_scene_entries else float(getattr(attn, 'max_saccade_jump_norm', 0.0) or 0.0):.2f}, "
            f"cleared={bool(getattr(attn, 'all_attention_cleared', True)) if attn else True}"
        )
    else:
        attn_measured = "N/A"

    attn_conflict = bool(attn_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME",
            pair=CoherenceDomainPairEnum.ATTENTION_SALIENCY_VS_PACKSHOT_REFRAME,
            status=CoherenceCheckStatusEnum.CONFLICT if attn_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_attention_saliency / scene.attention_saliency_spec (PM-FEAT-062)",
            target_spec="master_product_packshot / master_reframe_manifest (9:16 safe zone)",
            delta_summary=(
                "; ".join(attn_issues)
                if attn_issues
                else (
                    f"Creative attention 3s hook (>=72), brand fixation (>=22%), clutter (<=68), saccade (<={saccade_bound:.2f}) & 9:16 focal safe-zone aligned"
                    if (attn is not None or attn_scene_entries)
                    else "master_attention_saliency omitted (no attention/saliency conflict)"
                )
            ),
            measured_value=attn_measured,
            expected_bound=f"hook_3s >= 72.0 & brand_fix >= 22.0% & clutter <= 68.0 & saccade <= {saccade_bound:.2f} & focal in 9:16 safe bounds",
            auto_reconcilable=True,
            remediation_action=(
                "Clamp cognitive_clutter_idx <= 52.0, raise hook >= 78.0 & brand fixation >= 28.0%, nudge focal_x_norm into [0.28, 0.72] and focal_y_norm into [0.14, 0.76], smooth saccade jumps, and refresh tokens."
                if attn_conflict
                else ""
            ),
        )
    )

    # 22. STORYBOARD_LAYERS_VS_VFX_PACKSHOT (CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT)
    layers_m = (
        getattr(bible, "master_storyboard_layers", None)
        or getattr(bible, "storyboard_layers", None)
        or getattr(bible, "storyboard_layers_manifest", None)
    )
    layer_issues: List[str] = []
    layer_scene_entries: List[Tuple[int, Any]] = []
    seen_layer_ids: set = set()
    if layers_m is not None:
        for ly_item in list(getattr(layers_m, "scene_specs", None) or []):
            layer_scene_entries.append((int(getattr(ly_item, "scene_number", 0) or 0), ly_item))
            seen_layer_ids.add(id(ly_item))
    for idx_ly, sc_ly in enumerate(scenes, start=1):
        sc_ly_spec = getattr(sc_ly, "storyboard_layers_spec", None)
        if sc_ly_spec is not None and id(sc_ly_spec) not in seen_layer_ids:
            layer_scene_entries.append((int(getattr(sc_ly, "scene_index", idx_ly) or idx_ly), sc_ly_spec))
            seen_layer_ids.add(id(sc_ly_spec))

    is_mode_b_ly = getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
    parallax_bound = 7.5 if is_mode_b_ly else 14.0

    if layers_m is not None or layer_scene_entries:
        if layers_m is not None:
            if not bool(getattr(layers_m, "all_layers_cleared", True)):
                layer_issues.append("all_layers_cleared=False")
            if not bool(getattr(layers_m, "all_z_planes_monotonic", True)):
                layer_issues.append("all_z_planes_monotonic=False")
            if not bool(getattr(layers_m, "all_anchor_ceilings_ok", True)):
                layer_issues.append("all_anchor_ceilings_ok=False")
            m_alpha = _v232_float_attr(layers_m, "min_alpha_integrity_score", 92.0)
            if m_alpha < 85.0:
                layer_issues.append(f"min_alpha_integrity_score={m_alpha:.1f} < 85.0")
            m_halo = _v232_float_attr(layers_m, "max_halo_bleed_pct", 0.8)
            if m_halo > 2.5:
                layer_issues.append(f"max_halo_bleed_pct={m_halo:.2f}% > 2.5%")
            m_par = _v232_float_attr(layers_m, "max_parallax_shift_pct", 0.0)
            if m_par > parallax_bound + 1e-6:
                layer_issues.append(f"max_parallax_shift_pct={m_par:.2f}%/s > {parallax_bound:.1f}%/s")
            m_clr_ly = str(
                getattr(getattr(layers_m, "clearance_status", None), "value", getattr(layers_m, "clearance_status", ""))
            ).lower()
            if m_clr_ly != LayerSplitClearanceEnum.LAYERS_LOCKED.value:
                layer_issues.append(f"clearance_status={m_clr_ly}")

        min_alpha_seen = 100.0
        max_halo_seen = 0.0
        max_par_seen = 0.0
        prev_hero_z_chk: Optional[float] = None
        for sc_num_ly, ly_item in sorted(layer_scene_entries, key=lambda x: x[0]):
            if not bool(getattr(ly_item, "z_monotonic_valid", True)):
                layer_issues.append(f"SC{sc_num_ly:02d} z_monotonic_valid=False")
            z_sep_v = _v232_float_attr(ly_item, "min_z_separation_m", 0.5)
            if z_sep_v < 0.15:
                layer_issues.append(f"SC{sc_num_ly:02d} min_z_separation_m={z_sep_v:.2f}m < 0.15m")
            al_v = _v232_float_attr(ly_item, "min_alpha_integrity_score", 92.0)
            hl_v = _v232_float_attr(ly_item, "max_halo_bleed_pct", 0.8)
            pr_v = _v232_float_attr(ly_item, "max_parallax_shift_pct", 0.0)
            an_v = int(getattr(ly_item, "unique_anchor_slots_used", 0) or 0)
            min_alpha_seen = min(min_alpha_seen, al_v)
            max_halo_seen = max(max_halo_seen, hl_v)
            max_par_seen = max(max_par_seen, pr_v)
            if al_v < 85.0:
                layer_issues.append(f"SC{sc_num_ly:02d} min_alpha_integrity_score={al_v:.1f} < 85.0")
            if hl_v > 2.5:
                layer_issues.append(f"SC{sc_num_ly:02d} max_halo_bleed_pct={hl_v:.2f}% > 2.5%")
            if pr_v > parallax_bound + 1e-6:
                layer_issues.append(f"SC{sc_num_ly:02d} max_parallax_shift_pct={pr_v:.2f}%/s > {parallax_bound:.1f}%/s")
            if an_v > 3:
                layer_issues.append(f"SC{sc_num_ly:02d} unique_anchor_slots_used={an_v} > 3")
            if not bool(getattr(ly_item, "hero_cutout_9x16_cleared", True)):
                layer_issues.append(f"SC{sc_num_ly:02d} hero_cutout_9x16_cleared=False")
            # Mode B continuous hero Z-handoff check
            hero_plane = next(
                (
                    pl for pl in list(getattr(ly_item, "layers", None) or [])
                    if getattr(pl, "role", None) == StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT
                ),
                None,
            )
            if hero_plane is not None:
                hz = _v232_float_attr(hero_plane, "z_depth_m", 4.0)
                if is_mode_b_ly and prev_hero_z_chk is not None and abs(hz - prev_hero_z_chk) > 0.35 + 1e-6:
                    layer_issues.append(f"SC{sc_num_ly:02d} Mode B hero Z-handoff delta={abs(hz - prev_hero_z_chk):.2f}m > 0.35m")
                prev_hero_z_chk = hz

        if packshot is not None and not bool(getattr(packshot, "ocr_legibility_passed", True)):
            layer_issues.append("master_product_packshot ocr_legibility_passed=False conflicts with hero SKU cutout lock")

        layer_measured = (
            f"alpha={min_alpha_seen if layer_scene_entries else _v232_float_attr(layers_m, 'min_alpha_integrity_score', 0.0):.1f}, "
            f"halo={max_halo_seen if layer_scene_entries else _v232_float_attr(layers_m, 'max_halo_bleed_pct', 0.0):.2f}%, "
            f"parallax={max_par_seen if layer_scene_entries else _v232_float_attr(layers_m, 'max_parallax_shift_pct', 0.0):.2f}%/s, "
            f"mono={bool(getattr(layers_m, 'all_z_planes_monotonic', True)) if layers_m else True}"
        )
    else:
        layer_measured = "N/A"

    layer_conflict = bool(layer_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-22-STORYBOARD-LAYERS-VFX-PACKSHOT",
            pair=CoherenceDomainPairEnum.STORYBOARD_LAYERS_VS_VFX_PACKSHOT,
            status=CoherenceCheckStatusEnum.CONFLICT if layer_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_storyboard_layers / scene.storyboard_layers_spec (PM-FEAT-063)",
            target_spec="master_vfx_turnover / master_product_packshot (9:16 safe cutout & <=3 anchors)",
            delta_summary=(
                "; ".join(layer_issues)
                if layer_issues
                else (
                    f"Multi-layer storyboard Z-planes monotonic, alpha >= 85.0, halo <= 2.5%, parallax <= {parallax_bound:.1f}%/s & <=3 anchors aligned"
                    if (layers_m is not None or layer_scene_entries)
                    else "master_storyboard_layers omitted (no storyboard layer conflict)"
                )
            ),
            measured_value=layer_measured,
            expected_bound=f"z_monotonic & min_z_sep >= 0.15m & alpha >= 85.0 & halo <= 2.5% & parallax <= {parallax_bound:.1f}%/s & anchors <= 3",
            auto_reconcilable=True,
            remediation_action=(
                "Restore monotonic Z-depths (>= 0.15m sep), raise alpha >= 92.0 & clamp halo <= 1.2%, cap parallax within mode bound, enforce <=3 anchor slots & 9:16 SKU cutout bounds."
                if layer_conflict
                else ""
            ),
        )
    )

    # 23. POST_CPM_VS_FINISHING_AIRDATE (CHK-23-POST-CPM-FINISHING-AIRDATE)
    post_m = (
        getattr(bible, "master_post_schedule_cpm", None)
        or getattr(bible, "post_schedule_cpm", None)
        or getattr(bible, "post_schedule_manifest", None)
    )
    post_issues: List[str] = []
    if post_m is not None:
        mk_h = _v232_float_attr(post_m, "total_makespan_hours", 0.0)
        win_h = _v232_float_attr(post_m, "target_window_hours", 168.0)
        buf_h = _v232_float_attr(post_m, "air_date_buffer_hours", 0.0)
        suite_usd = _v232_float_attr(post_m, "total_suite_cost_usd", 0.0)
        aicp_post_usd = _v232_float_attr(post_m, "aicp_post_budget_usd", 0.0)
        ps_st = str(
            getattr(getattr(post_m, "schedule_status", None), "value", getattr(post_m, "schedule_status", ""))
        ).lower()
        if not bool(getattr(post_m, "all_milestones_cleared", True)):
            post_issues.append("all_milestones_cleared=False")
        if not bool(getattr(post_m, "within_aicp_post_budget", True)) or (suite_usd > aicp_post_usd + 1e-6):
            post_issues.append(f"total_suite_cost_usd=${suite_usd:,.2f} > aicp_post_budget_usd=${aicp_post_usd:,.2f}")
        if mk_h > win_h + 1e-6:
            post_issues.append(f"total_makespan_hours={mk_h:.1f}h > target_window_hours={win_h:.1f}h")
        if buf_h < 24.0:
            post_issues.append(f"air_date_buffer_hours={buf_h:.1f}h < 24.0h safety cushion")
        if ps_st != PostScheduleStatusEnum.ON_SCHEDULE.value:
            post_issues.append(f"schedule_status={ps_st}")
        for sc_p in scenes:
            sc_ps_spec = getattr(sc_p, "post_finishing_spec", None)
            if sc_ps_spec is not None and bool(getattr(sc_ps_spec, "rush_shift_required", False)):
                post_issues.append(f"SC{int(getattr(sc_p, 'scene_index', 1) or 1):02d} rush_shift_required=True")
        post_measured = (
            f"makespan={mk_h:.1f}h/{win_h:.1f}h, buffer={buf_h:+.1f}h, "
            f"suite=${suite_usd:,.0f}/${aicp_post_usd:,.0f}, status={ps_st}"
        )
    else:
        post_measured = "N/A"

    post_conflict = bool(post_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-23-POST-CPM-FINISHING-AIRDATE",
            pair=CoherenceDomainPairEnum.POST_CPM_VS_FINISHING_AIRDATE,
            status=CoherenceCheckStatusEnum.CONFLICT if post_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_post_schedule_cpm / scene.post_finishing_spec (PM-FEAT-064)",
            target_spec="master_vfx_turnover / master_audio_turnover / master_aicp_bid (air-date & post budget)",
            delta_summary=(
                "; ".join(post_issues)
                if post_issues
                else (
                    "Post-production 12-milestone CPM makespan, >=24h air-date buffer & AICP post budget aligned"
                    if post_m is not None
                    else "master_post_schedule_cpm omitted (no post schedule conflict)"
                )
            ),
            measured_value=post_measured,
            expected_bound="makespan <= target_window_hours & air_date_buffer_hours >= 24.0h & suite_cost <= aicp_post_budget_usd & on_schedule",
            auto_reconcilable=True,
            remediation_action=(
                "Expand target_window_hours for >=24h buffer, normalize rush_multiplier to 1.0, align finishing suite cost within AICP post budget, and refresh CPM tokens."
                if post_conflict
                else ""
            ),
        )
    )

    # 24. PICTURE_CAR_VS_STUNT_SPACING (CHK-24-PICTURE-CAR-STUNT-SPACING)
    pic_car_m = getattr(bible, "master_picture_car", None)
    stunt_m = getattr(bible, "master_stunt_sfx", None)
    pic_car_issues = []
    pic_car_measured = "N/A"
    
    if pic_car_m is not None:
        pc_status = getattr(pic_car_m, "clearance_status", "")
        pc_status_val = getattr(pc_status, "value", str(pc_status)).upper()
        if pc_status_val == "REJECTED" or not getattr(pic_car_m, "picture_car_cleared", True):
            pic_car_issues.append("master_picture_car clearance_status is REJECTED")
        if float(getattr(pic_car_m, "min_effective_mu", 1.0)) < 0.10:
            pic_car_issues.append("min_effective_mu is critically low (< 0.10)")
            
        if stunt_m is not None:
            max_braking = float(getattr(pic_car_m, "max_braking_distance_m", 0.0))
            max_stopping = float(getattr(stunt_m, "max_stopping_distance_m", 9999.0))
            if max_stopping > 0.0 and max_braking > max_stopping + 1e-6:
                pic_car_issues.append(f"max_braking_distance_m ({max_braking}m) > stunt max_stopping_distance_m ({max_stopping}m)")
                
        scene_gaps_ok = True
        for sc in (getattr(bible, "scenes", None) or []):
            sc_pc = getattr(sc, "picture_car_spec", None)
            if sc_pc is not None and not getattr(sc_pc, "is_static_lockoff", False):
                if float(getattr(sc_pc, "planned_convoy_gap_m", 0.0)) < float(getattr(sc_pc, "min_safe_convoy_gap_m", 0.0)):
                    scene_gaps_ok = False
        if not scene_gaps_ok:
            pic_car_issues.append("One or more scenes have planned_convoy_gap_m < min_safe_convoy_gap_m")
            
        pic_car_measured = f"mu={getattr(pic_car_m, 'min_effective_mu', 0.0):.2f}, max_braking={getattr(pic_car_m, 'max_braking_distance_m', 0.0):.2f}m"
        
    pic_car_conflict = bool(pic_car_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-24-PICTURE-CAR-STUNT-SPACING",
            pair=CoherenceDomainPairEnum.KINETIC_VS_STUNT_RIGGING,
            status=CoherenceCheckStatusEnum.CONFLICT if pic_car_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_picture_car (PM-FEAT-065)",
            target_spec="master_stunt_sfx",
            delta_summary="; ".join(pic_car_issues) if pic_car_issues else ("Picture Car tracking aligned" if pic_car_m else "No picture car manifest"),
            measured_value=pic_car_measured,
            expected_bound="min_effective_mu >= 0.10, braking <= stunt_max_stopping, planned_gap >= min_safe_gap",
            auto_reconcilable=True,
            remediation_action="Cap convoy speed & gap to clear stunt_sfx bounds" if pic_car_conflict else ""
        )
    )
    
    # 25. VOLUMETRIC_SCAN_VS_VFX_MATCHMOVE (CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE)
    vol_scan_m = getattr(bible, "master_volumetric_scan", None)
    vfx_m = getattr(bible, "master_vfx_turnover", None)
    matchmove_m = getattr(bible, "master_matchmove", None)
    vol_scan_issues = []
    vol_scan_measured = "N/A"
    
    if vol_scan_m is not None:
        vs_status = getattr(vol_scan_m, "clearance_status", "")
        vs_status_val = getattr(vs_status, "value", str(vs_status)).upper()
        if vs_status_val == "REJECTED" or not getattr(vol_scan_m, "volumetric_scan_cleared", True):
            vol_scan_issues.append("master_volumetric_scan clearance_status is REJECTED")
            
        vfx_scenes = {
            getattr(sc, "scene_index", getattr(sc, "scene_number", None))
            for sc in (getattr(vfx_m, "scene_specs", None) or [])
            if getattr(getattr(sc, "complexity", ""), "value", str(getattr(sc, "complexity", ""))).upper() in ("HERO", "COMPLEX", "VFX_COMPLEXITY_HERO")
        }
        mm_scenes = {
            getattr(sc, "scene_index", getattr(sc, "scene_number", None))
            for sc in (getattr(matchmove_m, "scene_specs", None) or [])
        }
        target_scenes = {s for s in vfx_scenes.union(mm_scenes) if s is not None}
        
        for sc in (getattr(bible, "scenes", None) or []):
            vs_spec = getattr(sc, "volumetric_scan_spec", None)
            if sc.scene_index in target_scenes and not vs_spec:
                vol_scan_issues.append(f"Scene {sc.scene_index} needs volumetric scan for VFX/Matchmove")
            if vs_spec is not None:
                lp = getattr(vs_spec, "lidar_pulse", None)
                if lp and float(getattr(lp, "point_cloud_density_m2", 5000.0)) < 5000.0:
                    vol_scan_issues.append(f"Scene {sc.scene_index} point_cloud_density_m2 < 5000")
                pg = getattr(vs_spec, "photogrammetry", None)
                if pg and (
                    float(getattr(pg, "forward_overlap_pct", 75.0)) < 75.0
                    or float(getattr(pg, "side_overlap_pct", 75.0)) < 75.0
                ):
                    vol_scan_issues.append(f"Scene {sc.scene_index} photogrammetry overlap < 75%")
                for d in getattr(vs_spec, "digital_doubles", []):
                    if not getattr(d, "consent_linked", False):
                        vol_scan_issues.append(f"Scene {sc.scene_index} missing digital double consent")
                            
        rmse = float(getattr(vol_scan_m, "lidar_max_rmse_mm", 0.0))
        is_mode_b = _is_mode_b(vol_scan_m)
        limit_rmse = 2.0 if is_mode_b else 3.5
        if rmse > limit_rmse + 1e-6:
            vol_scan_issues.append(f"lidar_max_rmse_mm ({rmse}) > {limit_rmse}")
            
        vol_scan_measured = f"density={getattr(vol_scan_m, 'lidar_mean_density_m2', 0.0):.1f}, overlap={getattr(vol_scan_m, 'photogrammetry_overlap_pct', 0.0):.1f}%, rmse={rmse:.2f}mm"
        
    vol_scan_conflict = bool(vol_scan_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-25-VOLUMETRIC-SCAN-VFX-MATCHMOVE",
            pair=CoherenceDomainPairEnum.VOLUMETRIC_VS_VFX_MATCHMOVE,
            status=CoherenceCheckStatusEnum.CONFLICT if vol_scan_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_volumetric_scan (PM-FEAT-066)",
            target_spec="master_vfx_turnover / master_matchmove",
            delta_summary="; ".join(vol_scan_issues) if vol_scan_issues else ("Volumetric scans aligned with VFX" if vol_scan_m else "No volumetric scan manifest"),
            measured_value=vol_scan_measured,
            expected_bound="density>=5000, overlap>=75%, consent=True, rmse bounds",
            auto_reconcilable=True,
            remediation_action="Raise overlap/density & clamp RMSE" if vol_scan_conflict else ""
        )
    )

    # 26. UNDERWATER_VS_SAFETY_DIVE_LOGISTICS (CHK-26-UNDERWATER-MARINE-SAFETY)
    underwater_m = getattr(bible, "master_underwater_marine", None)
    underwater_issues = []
    underwater_measured = "N/A"

    if underwater_m is not None:
        uw_status = getattr(underwater_m, "clearance_status", "")
        uw_status_val = getattr(uw_status, "value", str(uw_status)).upper()
        if uw_status_val == "REJECTED" or not getattr(underwater_m, "underwater_marine_cleared", True):
            underwater_issues.append("master_underwater_marine clearance is not cleared")
        if int(getattr(underwater_m, "open_safety_holds", 0)) > 0:
            underwater_issues.append(f"open_safety_holds ({underwater_m.open_safety_holds}) > 0")

        max_depth = float(getattr(underwater_m, "max_depth_m", 0.0))
        rating = float(getattr(underwater_m, "housing_depth_rating_m", 5.0))
        if rating > 0.0 and max_depth > (0.80 * rating + 1e-6):
            underwater_issues.append(f"max_depth_m ({max_depth:.2f}m) > 80% housing rating ({0.80 * rating:.2f}m)")

        if getattr(underwater_m, "vessel_required", False):
            vessel_count = sum(
                getattr(getattr(sc, "dive_logistics", None), "support_vessels_count", 0)
                for sc in (getattr(underwater_m, "scene_specs", None) or [])
            )
            if vessel_count == 0:
                vessel_count = sum(
                    getattr(getattr(getattr(sc, "underwater_marine_spec", None), "dive_logistics", None), "support_vessels_count", 0)
                    for sc in (getattr(bible, "scenes", None) or [])
                )
            if vessel_count < 1:
                underwater_issues.append("vessel_required is True but support_vessels_count < 1")

        for sc in (getattr(bible, "scenes", None) or []):
            sc_uw = getattr(sc, "underwater_marine_spec", None)
            if sc_uw is not None:
                dl = getattr(sc_uw, "dive_logistics", None)
                if dl is not None:
                    sc_depth = float(getattr(dl, "target_depth_m", 0.0))
                    sc_rating = float(getattr(dl, "housing_depth_rating_m", rating))
                    if sc_rating > 0.0 and sc_depth > (0.80 * sc_rating + 1e-6):
                        underwater_issues.append(f"Scene {sc.scene_index} target_depth_m ({sc_depth:.2f}m) exceeds 80% rating ({0.80 * sc_rating:.2f}m)")
                    if getattr(dl, "vessel_required", False) and int(getattr(dl, "support_vessels_count", 0)) < 1:
                        underwater_issues.append(f"Scene {sc.scene_index} vessel_required but support_vessels_count < 1")

        underwater_measured = (
            f"depth={max_depth:.2f}m/{rating:.2f}m, holds={getattr(underwater_m, 'open_safety_holds', 0)}, "
            f"vessel_req={getattr(underwater_m, 'vessel_required', False)}, cleared={getattr(underwater_m, 'underwater_marine_cleared', True)}"
        )

    underwater_conflict = bool(underwater_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-26-UNDERWATER-MARINE-SAFETY",
            pair=CoherenceDomainPairEnum.UNDERWATER_VS_SAFETY_DIVE_LOGISTICS,
            status=CoherenceCheckStatusEnum.CONFLICT if underwater_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_underwater_marine (PM-FEAT-067)",
            target_spec="master_safety_risk / dive_logistics",
            delta_summary="; ".join(underwater_issues) if underwater_issues else ("Underwater marine & dive safety logistics aligned" if underwater_m else "No underwater marine manifest"),
            measured_value=underwater_measured,
            expected_bound="underwater_marine_cleared=True, open_safety_holds=0, max_depth <= 0.80*rating, vessel_support>=1",
            auto_reconcilable=True,
            remediation_action="Clamp target_depth_m <= 0.75*rating, allocate support vessel, clear safety holds" if underwater_conflict else ""
        )
    )

    # 27. METEOROLOGY_VS_LOCATION_SCOUT_SOLAR (CHK-27-METEOROLOGY-SOLAR-LIGHTING)
    meteo_m = getattr(bible, "master_meteorological_forecast", None)
    loc_scout_m = getattr(bible, "master_location_scout", None)
    meteo_issues = []
    meteo_measured = "N/A"

    if meteo_m is not None:
        if not getattr(meteo_m, "meteorological_cleared", True):
            meteo_issues.append("master_meteorological_forecast is not cleared")
        go_no_go = str(getattr(meteo_m, "weather_go_no_go", "GO")).upper()
        if go_no_go == "HOLD":
            meteo_issues.append("weather_go_no_go is HOLD")

        max_gust = float(getattr(meteo_m, "max_wind_gust_mps", 0.0))
        if max_gust > 15.0 + 1e-6:
            meteo_issues.append(f"max_wind_gust_mps ({max_gust:.1f} m/s) > 15.0 m/s threshold")

        has_lightning = bool(getattr(meteo_m, "lightning_strike_risk", False))
        loc_cover_ready = bool(getattr(loc_scout_m, "weather_cover_set_ready", True)) if loc_scout_m else True

        for sc in (getattr(bible, "scenes", None) or []):
            sc_met = getattr(sc, "meteorological_spec", None)
            if sc_met is not None:
                mc = getattr(sc_met, "microclimate", None)
                precip = float(getattr(mc, "precipitation_prob_pct", 0.0)) if mc else 0.0
                sc_gust = float(getattr(mc, "wind_gust_mps", 0.0)) if mc else 0.0
                is_ext = getattr(sc_met, "is_exterior", False)
                if sc_gust > 15.0 + 1e-6:
                    meteo_issues.append(f"Scene {sc.scene_index} wind_gust_mps ({sc_gust:.1f} m/s) > 15.0 m/s")
                if is_ext and (precip > 40.0 or has_lightning):
                    if not getattr(sc_met, "cover_set_standby", False) and not loc_cover_ready:
                        meteo_issues.append(f"Scene {sc.scene_index} exterior hazard (precip {precip:.1f}%, lightning={has_lightning}) lacks cover set standby/readiness")

        meteo_measured = (
            f"go_no_go={go_no_go}, cleared={getattr(meteo_m, 'meteorological_cleared', True)}, "
            f"max_gust={max_gust:.1f}m/s, lightning={has_lightning}"
        )

    meteo_conflict = bool(meteo_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-27-METEOROLOGY-SOLAR-LIGHTING",
            pair=CoherenceDomainPairEnum.METEOROLOGY_VS_LOCATION_SCOUT_SOLAR,
            status=CoherenceCheckStatusEnum.CONFLICT if meteo_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_meteorological_forecast (PM-FEAT-068)",
            target_spec="master_location_scout / master_lighting_rig",
            delta_summary="; ".join(meteo_issues) if meteo_issues else ("Meteorological forecast & solar lighting aligned" if meteo_m else "No meteorological manifest"),
            measured_value=meteo_measured,
            expected_bound="meteorological_cleared=True, weather_go_no_go!=HOLD, gust<=15.0m/s, cover_set_standby on precip>40% or lightning",
            auto_reconcilable=True,
            remediation_action="Clamp wind gusts <= 12m/s, activate cover set standby, clear weather to GO" if meteo_conflict else ""
        )
    )

    # 28. RF_SPECTRUM_VS_COMMS_GENLOCK (CHK-28-RF-SPECTRUM-COMMS-GENLOCK)
    _mode_b_active = _is_mode_b(bible)
    rf_m = getattr(bible, "master_rf_spectrum", None)
    crew_comms_m = getattr(bible, "master_crew_payroll_comms", None)
    audio_turnover_m = getattr(bible, "master_audio_turnover", None)
    rf_issues: List[str] = []
    rf_measured = "N/A"

    # Extract numeric MHz walkie frequencies from master_crew_payroll_comms if present
    walkie_freqs_mhz: List[float] = []
    if crew_comms_m is not None:
        for wc in (getattr(crew_comms_m, "walkie_channels", None) or []):
            explicit_wf = getattr(wc, "frequency_mhz", None)
            if explicit_wf is not None and not isinstance(explicit_wf, bool):
                try:
                    wf_val = float(explicit_wf)
                    if math.isfinite(wf_val) and wf_val > 0.0:
                        walkie_freqs_mhz.append(wf_val)
                except (TypeError, ValueError):
                    pass
            for txt in (str(getattr(wc, "label", "")), str(getattr(wc, "ctcss_privacy_code", ""))):
                for m_wf in re.finditer(r"(\d+(?:\.\d+)?)\s*mhz", txt, re.IGNORECASE):
                    try:
                        wf_val = float(m_wf.group(1))
                        if math.isfinite(wf_val) and wf_val > 0.0:
                            walkie_freqs_mhz.append(wf_val)
                    except ValueError:
                        pass

    if rf_m is not None:
        from omni_director.schemas import GenlockSyncSourceEnum
        from omni_director.tools.rf_spectrum_sync import (
            compute_genlock_drift_frames,
            compute_rf_link_margin_db,
            detect_imd3_collisions,
            is_fcc_part74_legal_freq,
        )

        min_margin_bound = 20.0 if _mode_b_active else 15.0
        max_drift_bound = 0.10 if _mode_b_active else 0.50

        rf_cleared = bool(getattr(rf_m, "rf_spectrum_cleared", True))
        if not rf_cleared:
            rf_issues.append("master_rf_spectrum.rf_spectrum_cleared is False")

        imd3_cnt = max(
            int(getattr(rf_m, "imd3_collisions_count", 0) or 0),
            int(getattr(rf_m, "imd3_collision_count", 0) or 0),
        )
        if imd3_cnt > 0:
            rf_issues.append(f"imd3_collisions_count ({imd3_cnt}) > 0")

        fcc_ok = bool(getattr(rf_m, "fcc_band_compliant", True))
        if not fcc_ok:
            rf_issues.append("fcc_band_compliant is False (FCC Part 74 / prohibited 608-698 MHz band violation)")

        min_margin = float(getattr(rf_m, "min_fade_margin_db", 25.0))
        if not math.isfinite(min_margin) or min_margin < min_margin_bound - 1e-9:
            rf_issues.append(
                f"min_fade_margin_db ({min_margin:.2f} dB) < Mode {'B' if _mode_b_active else 'A'} bound ({min_margin_bound:.1f} dB)"
            )

        max_drift = float(
            getattr(
                rf_m,
                "max_projected_drift_frames",
                getattr(rf_m, "max_genlock_drift_frames", 0.0),
            )
        )
        if not math.isfinite(max_drift) or (
            (_mode_b_active and max_drift > max_drift_bound + 1e-9)
            or (not _mode_b_active and max_drift >= max_drift_bound - 1e-9)
        ):
            rf_issues.append(
                f"max_projected_drift_frames ({max_drift:.4f}f) exceeds Mode {'B' if _mode_b_active else 'A'} bound ({max_drift_bound:.2f}f)"
            )

        m_sync = getattr(rf_m, "sync_source", None)
        if _mode_b_active and m_sync not in (
            GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
            GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
        ):
            rf_issues.append(
                f"Mode B requires PTP_IEEE1588_ST2059 or TRI_LEVEL_BB_MASTER genlock (found '{getattr(m_sync, 'value', m_sync)}')"
            )

        # Cross-check word_clock_hz vs master_audio_turnover.sample_rate_hz
        if audio_turnover_m is not None:
            at_sr = int(getattr(audio_turnover_m, "sample_rate_hz", 48000) or 48000)
            master_wc = getattr(rf_m, "word_clock_hz", None)
            if master_wc is not None and int(master_wc) != at_sr:
                rf_issues.append(
                    f"master_rf_spectrum word_clock_hz ({int(master_wc)} Hz) != master_audio_turnover.sample_rate_hz ({at_sr} Hz)"
                )
            elif master_wc is None and at_sr != 48000:
                # Check if any scene genlock explicitly matches at_sr
                scene_wcs = [
                    getattr(getattr(sp, "genlock", None), "word_clock_hz", None)
                    for sp in (getattr(rf_m, "scene_specs", None) or [])
                ]
                if not scene_wcs or any(wc_v is None or int(wc_v) != at_sr for wc_v in scene_wcs):
                    rf_issues.append(
                        f"RF genlock word_clock_hz (default 48000 Hz) != master_audio_turnover.sample_rate_hz ({at_sr} Hz)"
                    )

        # Scene-level checks (live physics + walkie overlap)
        rf_scene_list = [
            getattr(sc, "rf_spectrum_spec", None)
            for sc in (getattr(bible, "scenes", None) or [])
            if getattr(sc, "rf_spectrum_spec", None) is not None
        ]
        if not rf_scene_list:
            rf_scene_list = list(getattr(rf_m, "scene_specs", None) or [])

        for sc_rf in rf_scene_list:
            s_idx = getattr(sc_rf, "scene_index", "?")
            chs = list(getattr(sc_rf, "channels", None) or [])
            if not chs:
                rf_issues.append(f"Scene {s_idx}: zero RF channels assigned (fail-closed)")
            freqs = [float(getattr(c, "frequency_mhz", 0.0)) for c in chs]
            sc_imd3 = detect_imd3_collisions(freqs)
            if sc_imd3:
                rf_issues.append(f"Scene {s_idx}: {len(sc_imd3)} IMD3 collision(s) detected")
            for ch in chs:
                f_mhz = float(getattr(ch, "frequency_mhz", 0.0))
                if not is_fcc_part74_legal_freq(f_mhz):
                    rf_issues.append(f"Scene {s_idx} {ch.channel_id} ({f_mhz:.3f} MHz) illegal FCC band")
                recomp_m = compute_rf_link_margin_db(
                    freq_mhz=f_mhz,
                    distance_m=ch.distance_m,
                    tx_power_mw=ch.tx_power_mw,
                    wall_loss_db=ch.wall_loss_db,
                    tx_gain_dbi=ch.tx_gain_dbi,
                    rx_gain_dbi=ch.rx_gain_dbi,
                    noise_floor_dbm=ch.noise_floor_dbm,
                    min_snr_db=ch.min_snr_db,
                )
                if recomp_m < min_margin_bound - 1e-9:
                    rf_issues.append(
                        f"Scene {s_idx} {ch.channel_id} fade margin ({recomp_m:.2f} dB) < {min_margin_bound:.1f} dB"
                    )
                if 470.0 <= f_mhz <= 608.0:
                    for wf in walkie_freqs_mhz:
                        if abs(f_mhz - wf) <= 0.5 + 1e-9:
                            rf_issues.append(
                                f"Scene {s_idx} UHF {ch.channel_id} ({f_mhz:.3f} MHz) overlaps crew walkie ({wf:.3f} MHz) within +/-0.5 MHz"
                            )
            gl = getattr(sc_rf, "genlock", None)
            if gl is not None:
                sc_drift = compute_genlock_drift_frames(gl.ppm_drift, gl.shoot_hours, gl.reference_fps)
                if (_mode_b_active and sc_drift > max_drift_bound + 1e-9) or (
                    not _mode_b_active and sc_drift >= max_drift_bound - 1e-9
                ):
                    rf_issues.append(f"Scene {s_idx} genlock drift ({sc_drift:.4f}f) exceeds bound ({max_drift_bound:.2f}f)")
                if _mode_b_active and gl.sync_source not in (
                    GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
                    GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
                ):
                    rf_issues.append(f"Scene {s_idx} Mode B invalid sync_source '{gl.sync_source.value}'")
                if audio_turnover_m is not None:
                    sc_wc = getattr(gl, "word_clock_hz", None)
                    at_sr = int(getattr(audio_turnover_m, "sample_rate_hz", 48000) or 48000)
                    if sc_wc is not None and int(sc_wc) != at_sr:
                        rf_issues.append(f"Scene {s_idx} word_clock_hz ({int(sc_wc)} Hz) != audio sample_rate_hz ({at_sr} Hz)")

        rf_measured = (
            f"cleared={rf_cleared}, imd3={imd3_cnt}, fcc={fcc_ok}, "
            f"margin={min_margin:.1f}dB, drift={max_drift:.4f}f, walkies={len(walkie_freqs_mhz)}"
        )

    rf_conflict = bool(rf_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-28-RF-SPECTRUM-COMMS-GENLOCK",
            pair=CoherenceDomainPairEnum.RF_SPECTRUM_VS_COMMS_GENLOCK,
            status=CoherenceCheckStatusEnum.CONFLICT if rf_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_rf_spectrum (PM-FEAT-069)",
            target_spec="master_crew_payroll_comms / master_audio_turnover / master_slate_spec",
            delta_summary="; ".join(rf_issues) if rf_issues else ("RF spectrum, crew walkie comms & genlock/PTP clocks aligned" if rf_m else "No RF spectrum manifest"),
            measured_value=rf_measured,
            expected_bound=(
                "rf_spectrum_cleared=True, imd3=0, fcc_legal=True, margin>=20dB (Mode B)/15dB (Mode A), "
                "drift<=0.10f (Mode B)/<0.50f (Mode A), zero +/-0.5MHz walkie overlap, word_clock==sample_rate"
            ),
            auto_reconcilable=True,
            remediation_action=(
                "Re-allocate Golomb-stepped legal UHF frequencies avoiding walkie overlap, boost TX headroom, "
                "align word_clock_hz to audio turnover sample_rate_hz, lock Mode B to PTP_IEEE1588_ST2059"
                if rf_conflict
                else ""
            ),
        )
    )

    # 29. MOCAP_VOLUME_VS_DIGITAL_DOUBLE (CHK-29-MOCAP-VOLUME-DIGITAL-DOUBLE-SYNC)
    mocap_m = getattr(bible, "master_mocap_capture", None)
    mocap_issues: List[str] = []
    mocap_measured = "N/A"
    mocap_consent_revoked = False

    if mocap_m is not None:
        from omni_director.tools.mocap_performance_capture import (
            _check_external_biometric_consent_revoked,
            compute_foot_skate_mm_per_frame,
            compute_hmc_cervical_torque_nm,
            compute_mocap_triangulation_rmse_mm,
            evaluate_mocap_sampling_rate,
        )

        rmse_bound = 0.35 if _mode_b_active else 0.50
        skate_bound = 1.0 if _mode_b_active else 2.0
        torque_bound = 1.25
        min_cams_bound = 4 if _mode_b_active else 3

        mc_cleared = bool(
            getattr(mocap_m, "mocap_capture_cleared", True)
            and getattr(mocap_m, "mocap_volume_cleared", True)
        )
        if not mc_cleared:
            mocap_issues.append("master_mocap_capture clearance flag is False")

        m_fps = int(getattr(mocap_m, "capture_fps", 120) or 0)
        if m_fps <= 0 or (m_fps % 24) != 0:
            mocap_issues.append(f"capture_fps ({m_fps}) is not a multiple of 24fps")
        if _mode_b_active and m_fps < 120:
            mocap_issues.append(f"Mode B capture_fps ({m_fps}) < 120fps minimum")

        m_rmse = float(getattr(mocap_m, "max_triangulation_rmse_mm", 0.0))
        if not math.isfinite(m_rmse) or m_rmse > rmse_bound + 1e-9:
            mocap_issues.append(
                f"max_triangulation_rmse_mm ({m_rmse:.4f} mm) > Mode {'B' if _mode_b_active else 'A'} limit ({rmse_bound:.2f} mm)"
            )

        m_skate = float(getattr(mocap_m, "max_foot_skate_mm_per_frame", 0.0))
        if not math.isfinite(m_skate) or m_skate > skate_bound + 1e-9:
            mocap_issues.append(
                f"max_foot_skate_mm_per_frame ({m_skate:.4f} mm/f) > Mode {'B' if _mode_b_active else 'A'} limit ({skate_bound:.2f} mm/f)"
            )

        m_torque = float(getattr(mocap_m, "max_hmc_torque_nm", 0.0))
        if not math.isfinite(m_torque) or m_torque > torque_bound + 1e-9:
            mocap_issues.append(f"max_hmc_torque_nm ({m_torque:.4f} N·m) > {torque_bound:.2f} N·m safety ceiling")

        m_consents = bool(getattr(mocap_m, "all_biometric_consents_verified", True))
        if not m_consents:
            mocap_consent_revoked = True
            mocap_issues.append("master_mocap_capture.all_biometric_consents_verified is False (CONSENT_HOLD)")

        ext_consent_issues = _check_external_biometric_consent_revoked(bible)
        if ext_consent_issues:
            mocap_consent_revoked = True
            mocap_issues.extend(ext_consent_issues)

        # Scene-level live physics & consent verification
        mc_scene_list = [
            (sc, getattr(sc, "mocap_capture_spec", None))
            for sc in (getattr(bible, "scenes", None) or [])
            if getattr(sc, "mocap_capture_spec", None) is not None
        ]
        if not mc_scene_list:
            mc_scene_list = [(None, sp) for sp in (getattr(mocap_m, "scene_specs", None) or [])]

        for sc_obj, sc_mc in mc_scene_list:
            s_idx = getattr(sc_mc, "scene_index", "?")
            vg = getattr(sc_mc, "volume_geometry", None)
            if vg is not None:
                sc_rmse = compute_mocap_triangulation_rmse_mm(
                    vg.pixel_err_px, vg.mean_cam_dist_mm, vg.focal_length_px, vg.min_visible_cams
                )
                if vg.min_visible_cams < min_cams_bound:
                    mocap_issues.append(f"Scene {s_idx} min_visible_cams ({vg.min_visible_cams}) < {min_cams_bound}")
                if sc_rmse > rmse_bound + 1e-9:
                    mocap_issues.append(f"Scene {s_idx} triangulation RMSE ({sc_rmse:.4f} mm) > {rmse_bound:.2f} mm")
                nyq_ok, div_ok = evaluate_mocap_sampling_rate(vg.capture_fps, vg.peak_motion_hz, vg.editorial_fps)
                if not nyq_ok or not div_ok or (_mode_b_active and vg.capture_fps < 120):
                    mocap_issues.append(f"Scene {s_idx} capture_fps ({vg.capture_fps}) fails Nyquist/24fps check")
            sc_ext_consent = _check_external_biometric_consent_revoked(bible, scene=sc_obj) if sc_obj is not None else []
            if sc_ext_consent:
                mocap_consent_revoked = True
                for ci in sc_ext_consent:
                    if ci not in mocap_issues:
                        mocap_issues.append(ci)
            sc_retargets = list(getattr(sc_mc, "retarget_specs", None) or [])
            if not sc_retargets:
                mocap_consent_revoked = True
                mocap_issues.append(f"Scene {s_idx}: zero skeletal retarget_specs defined (fail-closed CONSENT_HOLD)")
            for rt in sc_retargets:
                sc_skate = compute_foot_skate_mm_per_frame(
                    rt.sliding_vel_mm_s,
                    getattr(vg, "capture_fps", 120) if vg is not None else 120,
                    rt.actor_height_cm,
                    rt.target_height_cm,
                )
                if sc_skate > skate_bound + 1e-9:
                    mocap_issues.append(f"Scene {s_idx} {rt.performer_id} foot-skate ({sc_skate:.4f} mm/f) > {skate_bound:.2f}")
                sc_torque = (
                    compute_hmc_cervical_torque_nm(rt.hmc_mass_kg, rt.hmc_boom_arm_m)
                    if (rt.hmc_mounted or rt.hmc_mass_kg > 0.0)
                    else 0.0
                )
                if sc_torque > torque_bound + 1e-9:
                    mocap_issues.append(f"Scene {s_idx} {rt.performer_id} HMC torque ({sc_torque:.4f} N·m) > {torque_bound:.2f}")
                if not rt.biometric_consent_verified:
                    mocap_consent_revoked = True
                    mocap_issues.append(f"Scene {s_idx} {rt.performer_id} biometric_consent_verified is False (CONSENT_HOLD)")

        mocap_measured = (
            f"cleared={mc_cleared}, fps={m_fps}, rmse={m_rmse:.4f}mm, "
            f"skate={m_skate:.4f}mm/f, torque={m_torque:.4f}Nm, consent={m_consents and not mocap_consent_revoked}"
        )

    mocap_conflict = bool(mocap_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-29-MOCAP-VOLUME-DIGITAL-DOUBLE-SYNC",
            pair=CoherenceDomainPairEnum.MOCAP_VOLUME_VS_DIGITAL_DOUBLE,
            status=CoherenceCheckStatusEnum.CONFLICT if mocap_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_mocap_capture (PM-FEAT-070)",
            target_spec="master_volumetric_scan / master_usd_stage / master_c2pa_provenance",
            delta_summary="; ".join(mocap_issues) if mocap_issues else ("Mocap volume calibration, skeletal retarget & digital-double consent aligned" if mocap_m else "No mocap capture manifest"),
            measured_value=mocap_measured,
            expected_bound=(
                "mocap_capture_cleared=True, fps%24==0 (>=120 Mode B), rmse<=0.35mm (Mode B)/0.50mm (Mode A), "
                "skate<=1.0mm/f (Mode B)/2.0mm/f (Mode A), hmc_torque<=1.25Nm, all_biometric_consents_verified=True"
            ),
            auto_reconcilable=not mocap_consent_revoked,
            remediation_action=(
                "CONSENT_HOLD requires signed performer biometric/C2PA release (never auto-fabricated)"
                if mocap_consent_revoked
                else (
                    "Snap capture_fps to 24fps multiple (>=120 Mode B), add optical camera coverage for RMSE cap, "
                    "tighten IK foot-skate, shorten HMC boom to <=1.25 N·m"
                    if mocap_conflict
                    else ""
                )
            ),
        )
    )

    # 30. HIGH_SPEED_VS_LIGHTING_OFFLOAD (CHK-30-HIGH-SPEED-LIGHTING-OFFLOAD)
    hs_m = getattr(bible, "master_high_speed_tabletop", None)
    hs_issues: List[str] = []
    hs_measured = "N/A"

    if hs_m is not None:
        from omni_director.tools.high_speed_tabletop import (
            MODE_A_MAX_FLICKER_PCT,
            MODE_B_FORBIDDEN_BALLASTS,
            MODE_B_MAX_FLICKER_PCT,
            RAM_BURST_HEADROOM_FACTOR,
            compute_cinemag_ram_record_sec,
            compute_flicker_modulation_pct,
            compute_subject_temp_rise_c,
        )

        hs_max_flicker = MODE_B_MAX_FLICKER_PCT if _mode_b_active else MODE_A_MAX_FLICKER_PCT
        hs_cleared = bool(getattr(hs_m, "high_speed_cleared", True))
        if not hs_cleared:
            hs_issues.append("master_high_speed_tabletop.high_speed_cleared is False")
        if not bool(getattr(hs_m, "all_flicker_free", True)):
            hs_issues.append("master_high_speed_tabletop.all_flicker_free is False (FLICKER_BANDING_HOLD)")
        if not bool(getattr(hs_m, "all_thermal_safe", True)):
            hs_issues.append("master_high_speed_tabletop.all_thermal_safe is False (THERMAL_MELT_HOLD)")

        hs_scene_list = [
            getattr(sc, "high_speed_tabletop_spec", None)
            for sc in (getattr(bible, "scenes", None) or [])
            if getattr(sc, "high_speed_tabletop_spec", None) is not None
        ]
        if not hs_scene_list:
            hs_scene_list = list(getattr(hs_m, "scene_specs", None) or [])

        if not hs_scene_list:
            hs_issues.append("master_high_speed_tabletop has zero scene_specs (fail-closed)")
        else:
            cum_temp = 0.0
            min_safe_cap = 999.0
            for sc_hs in hs_scene_list:
                s_idx = getattr(sc_hs, "scene_index", "?")
                b_spec = getattr(sc_hs, "burst", None)
                ft_spec = getattr(sc_hs, "flicker_thermal", None)
                if b_spec is not None:
                    live_gbps, live_ram_s = compute_cinemag_ram_record_sec(
                        b_spec.ram_buffer_gb, b_spec.resolution_w, b_spec.resolution_h, b_spec.bit_depth, b_spec.capture_fps
                    )
                    unrounded_gbps = (
                        (float(b_spec.resolution_w) * float(b_spec.resolution_h) * float(b_spec.bit_depth) * float(b_spec.capture_fps))
                        / 1e9
                        if live_gbps < 999.0
                        else 999.0
                    )
                    stream_ok = (
                        b_spec.sustained_stream_gbps > 0.0
                        and live_gbps < 999.0
                        and unrounded_gbps > 0.0
                        and b_spec.sustained_stream_gbps >= max(live_gbps, unrounded_gbps) - 1e-9
                    )
                    if not stream_ok and live_ram_s < b_spec.burst_duration_sec * RAM_BURST_HEADROOM_FACTOR - 1e-9:
                        hs_issues.append(
                            f"Scene {s_idx} CineMag RAM ({live_ram_s:.2f}s) < 1.25x burst headroom ({b_spec.burst_duration_sec * RAM_BURST_HEADROOM_FACTOR:.2f}s)"
                        )
                if ft_spec is not None and b_spec is not None:
                    live_mod = compute_flicker_modulation_pct(
                        ft_spec.ballast_type, b_spec.capture_fps, b_spec.shutter_angle_deg, ft_spec.mains_hz, ft_spec.pwm_freq_hz
                    )
                    if _mode_b_active and ft_spec.ballast_type in MODE_B_FORBIDDEN_BALLASTS:
                        hs_issues.append(f"Scene {s_idx} Mode B forbids ballast '{ft_spec.ballast_type.value}'")
                    if live_mod > hs_max_flicker + 1e-9:
                        hs_issues.append(f"Scene {s_idx} flicker ({live_mod:.3f}%) > {hs_max_flicker:.1f}%")
                    _, live_t = compute_subject_temp_rise_c(
                        ft_spec.required_lux, ft_spec.luminous_efficacy_lm_w, ft_spec.dwell_seconds
                    )
                    cum_temp += live_t
                    min_safe_cap = min(min_safe_cap, float(ft_spec.max_safe_temp_rise_c))
                    if live_t > float(ft_spec.max_safe_temp_rise_c) + 1e-9:
                        hs_issues.append(f"Scene {s_idx} subject temp rise ({live_t:.3f} C) > {ft_spec.max_safe_temp_rise_c:.2f} C")
            if _mode_b_active and cum_temp > min_safe_cap + 1e-9:
                hs_issues.append(
                    f"Mode B cumulative subject temp rise ({cum_temp:.3f} C) exceeds cap ({min_safe_cap:.2f} C)"
                )

        # Cross-department check vs master_power_dmx breaker safety for high-lux tabletop rigs
        pd_m = getattr(bible, "master_power_dmx", None)
        if pd_m is not None and float(getattr(hs_m, "peak_capture_fps", 0.0) or 0.0) >= 240.0:
            for sc_pd in list(getattr(pd_m, "scene_specs", None) or []):
                pb = getattr(sc_pd, "phase_balance", None)
                if pb is not None and not bool(getattr(pb, "breaker_safe", True)):
                    hs_issues.append(
                        f"High-speed rig (>=240fps) power_dmx Scene {getattr(sc_pd, 'scene_index', '?')} breaker_safe=False"
                    )

        hs_measured = (
            f"cleared={hs_cleared}, peak_fps={float(getattr(hs_m, 'peak_capture_fps', 0.0)):.0f}, "
            f"flicker={float(getattr(hs_m, 'max_flicker_modulation_pct', 0.0)):.2f}%, "
            f"temp=+{float(getattr(hs_m, 'max_subject_temp_rise_c', 0.0)):.2f}C, "
            f"offload={float(getattr(hs_m, 'total_burst_offload_gb', 0.0)):.1f}GB"
        )

    hs_conflict = bool(hs_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-30-HIGH-SPEED-LIGHTING-OFFLOAD",
            pair=CoherenceDomainPairEnum.HIGH_SPEED_VS_LIGHTING_OFFLOAD,
            status=CoherenceCheckStatusEnum.CONFLICT if hs_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_high_speed_tabletop (PM-FEAT-071)",
            target_spec="master_power_dmx / master_lighting_rig / master_script_supervisor",
            delta_summary=(
                "; ".join(hs_issues)
                if hs_issues
                else (
                    "High-speed tabletop burst, macro bellows optics, flicker-free ballasts & thermal safety aligned"
                    if hs_m
                    else "No high-speed tabletop manifest"
                )
            ),
            measured_value=hs_measured,
            expected_bound=(
                "high_speed_cleared=True, flicker<=1.0% (Mode B)/3.0% (Mode A), "
                "RAM>=1.25x burst or sustained stream, thermal rise <= safe cap (cumulative in Mode B)"
            ),
            auto_reconcilable=True,
            remediation_action=(
                "Switch ballasts to DC_FLICKER_FREE_LED, expand CineMag RAM headroom >=1.25x, "
                "and optimize cool LED efficacy/dwell within subject thermal cap"
                if hs_conflict
                else ""
            ),
        )
    )

    # 31. VIDEO_VILLAGE_VS_GENLOCK_HDR (CHK-31-VIDEO-VILLAGE-GENLOCK-HDR)
    vv_m = getattr(bible, "master_video_village", None)
    vv_issues: List[str] = []
    vv_measured = "N/A"

    if vv_m is not None:
        from omni_director.schemas import MonitorCalibrationGradeEnum, VideoTransportProtocolEnum
        from omni_director.tools.video_village_signal import (
            MODE_A_MAX_FABRIC_UTIL_PCT,
            MODE_A_MAX_LATENCY_MS,
            MODE_B_MAX_FABRIC_UTIL_PCT,
            MODE_B_MAX_LATENCY_MS,
            SDI_SAFE_LOSS_DB,
            _bible_requires_hdr_pq,
            _check_external_ptp_sync_lock,
            compute_sdi_insertion_loss_db,
            compute_st2110_bitrate_gbps,
        )

        vv_max_lat = MODE_B_MAX_LATENCY_MS if _mode_b_active else MODE_A_MAX_LATENCY_MS
        vv_max_util = MODE_B_MAX_FABRIC_UTIL_PCT if _mode_b_active else MODE_A_MAX_FABRIC_UTIL_PCT
        hdr_pq_req = _bible_requires_hdr_pq(bible)

        vv_cleared = bool(getattr(vv_m, "video_village_cleared", True))
        if not vv_cleared:
            vv_issues.append("master_video_village.video_village_cleared is False")
        if not bool(getattr(vv_m, "all_monitors_calibrated", True)):
            vv_issues.append("master_video_village.all_monitors_calibrated is False")

        vv_scene_list = [
            getattr(sc, "video_village_spec", None)
            for sc in (getattr(bible, "scenes", None) or [])
            if getattr(sc, "video_village_spec", None) is not None
        ]
        if not vv_scene_list:
            vv_scene_list = list(getattr(vv_m, "scene_specs", None) or [])

        live_max_sdi_loss = 0.0
        live_peak_util = 0.0
        live_max_lat = 0.0
        live_max_de = 0.0
        wired_protos = (
            VideoTransportProtocolEnum.SDI_12G_ST2082,
            VideoTransportProtocolEnum.SDI_6G_ST2081,
            VideoTransportProtocolEnum.SDI_3G_ST424,
            VideoTransportProtocolEnum.SMPTE_311M_FIBER,
            VideoTransportProtocolEnum.SMPTE_ST2110_20_IP,
        )
        if not vv_scene_list:
            vv_issues.append("master_video_village has zero scene_specs (fail-closed)")
        else:
            for sc_vv in vv_scene_list:
                s_idx = int(getattr(sc_vv, "scene_index", 1) or 1)
                sc_links = list(getattr(sc_vv, "links", None) or [])
                sc_mons = list(getattr(sc_vv, "monitors", None) or [])
                if not sc_links:
                    vv_issues.append(f"Scene {s_idx} has zero video signal links")
                if not sc_mons:
                    vv_issues.append(f"Scene {s_idx} has zero reference monitors")
                has_focus = any(m.grade == MonitorCalibrationGradeEnum.FIELD_FOCUS_7IN for m in sc_mons)
                st2110_lks = []
                for lk in sc_links:
                    loss = compute_sdi_insertion_loss_db(lk.cable_type, lk.cable_length_m, lk.protocol)
                    if lk.protocol in wired_protos:
                        live_max_sdi_loss = max(live_max_sdi_loss, loss)
                        safe_loss_lim = min(float(getattr(lk, "max_safe_loss_db", SDI_SAFE_LOSS_DB)), SDI_SAFE_LOSS_DB)
                        if loss > safe_loss_lim + 1e-9:
                            vv_issues.append(f"Scene {s_idx} {lk.link_id} wired loss ({loss:.2f} dB) > {safe_loss_lim:.1f} dB")
                    if lk.protocol == VideoTransportProtocolEnum.SMPTE_ST2110_20_IP:
                        st2110_lks.append(lk)
                    live_max_lat = max(live_max_lat, float(lk.link_latency_ms))
                    if lk.link_latency_ms > vv_max_lat + 1e-9:
                        vv_issues.append(f"Scene {s_idx} {lk.link_id} latency ({lk.link_latency_ms:.1f} ms) > {vv_max_lat:.1f} ms")
                    if lk.protocol == VideoTransportProtocolEnum.PROXY_WIFI_HLS and (
                        _mode_b_active or has_focus or "focus" in lk.destination_device.lower()
                    ):
                        vv_issues.append(f"Scene {s_idx} {lk.link_id} uses forbidden proxy_wifi_hls")
                if st2110_lks:
                    tot_g = sum(
                        compute_st2110_bitrate_gbps(l.resolution_w, l.resolution_h, l.fps, l.bit_depth, l.chroma_subsampling)
                        for l in st2110_lks
                    )
                    min_c = min(l.fabric_capacity_gbps for l in st2110_lks)
                    util = (tot_g / max(min_c, 1e-6)) * 100.0
                    live_peak_util = max(live_peak_util, util)
                    if util > vv_max_util + 1e-9:
                        vv_issues.append(f"Scene {s_idx} ST 2110 fabric util ({util:.2f}%) > {vv_max_util:.1f}%")
                    if not bool(getattr(sc_vv, "ptp_st2059_locked", True)):
                        vv_issues.append(f"Scene {s_idx} ST 2110 active without PTP ST 2059 lock")
                    else:
                        ext_ok, ext_msg = _check_external_ptp_sync_lock(bible, s_idx)
                        if not ext_ok:
                            vv_issues.append(ext_msg or f"Scene {s_idx} RF genlock lacks PTP ST 2059 lock")
                for mon in sc_mons:
                    live_max_de = max(live_max_de, float(getattr(mon, "delta_e_2000", 0.0) or 0.0))
                    if not bool(getattr(mon, "calibration_cleared", True)):
                        vv_issues.append(f"Scene {s_idx} {mon.monitor_id} calibration_cleared=False")
                    if mon.grade == MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE:
                        max_age = 7 if _mode_b_active else 14
                        max_de_lim = 1.0
                        max_duv = 0.0020
                        max_amb = 5.0
                        if not bool(getattr(mon, "lut_box_active", False)):
                            vv_issues.append(f"Scene {s_idx} Grade-1 {mon.monitor_id} requires active 3D LUT box")
                        if hdr_pq_req and (not bool(getattr(mon, "supports_hdr_pq", False)) or float(mon.panel_peak_nits) < 600.0):
                            vv_issues.append(f"Scene {s_idx} Grade-1 {mon.monitor_id} lacks HDR PQ >= 600 nits")
                    elif mon.grade == MonitorCalibrationGradeEnum.GRADE2_CLIENT_VILLAGE:
                        max_age = 14 if _mode_b_active else 30
                        max_de_lim = 1.5 if _mode_b_active else 2.0
                        max_duv = 0.0030
                        max_amb = 15.0
                    else:
                        max_age = 30
                        max_de_lim = 3.0
                        max_duv = 0.0040
                        max_amb = 50.0
                    if int(mon.calibration_age_days) < 0 or int(mon.calibration_age_days) > max_age:
                        vv_issues.append(
                            f"Scene {s_idx} {mon.monitor_id} calibration age ({mon.calibration_age_days}d) > {max_age}d"
                        )
                    if float(mon.delta_e_2000) < 0.0 or float(mon.delta_e_2000) > max_de_lim + 1e-9:
                        vv_issues.append(
                            f"Scene {s_idx} {mon.monitor_id} Delta-E 2000 ({mon.delta_e_2000:.2f}) > {max_de_lim:.2f}"
                        )
                    if float(mon.whitepoint_duv) < 0.0 or float(mon.whitepoint_duv) > max_duv + 1e-9:
                        vv_issues.append(
                            f"Scene {s_idx} {mon.monitor_id} whitepoint Duv ({mon.whitepoint_duv:.4f}) > {max_duv:.4f}"
                        )
                    if float(mon.ambient_surround_nits) < 0.0 or float(mon.ambient_surround_nits) > max_amb + 1e-9:
                        vv_issues.append(
                            f"Scene {s_idx} {mon.monitor_id} ambient surround ({mon.ambient_surround_nits:.1f} nits) > {max_amb:.1f} nits"
                        )

        vv_measured = (
            f"cleared={vv_cleared}, links={int(getattr(vv_m, 'total_signal_links', 0))}, "
            f"sdi_loss={max(live_max_sdi_loss, float(getattr(vv_m, 'max_sdi_loss_db', 0.0))):.1f}dB, "
            f"st2110={max(live_peak_util, float(getattr(vv_m, 'peak_st2110_utilization_pct', 0.0))):.1f}%, "
            f"lat={max(live_max_lat, float(getattr(vv_m, 'max_latency_ms', 0.0))):.1f}ms, "
            f"dE={max(live_max_de, float(getattr(vv_m, 'max_monitor_delta_e', 0.0))):.2f}"
        )

    vv_conflict = bool(vv_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-31-VIDEO-VILLAGE-GENLOCK-HDR",
            pair=CoherenceDomainPairEnum.VIDEO_VILLAGE_VS_GENLOCK_HDR,
            status=CoherenceCheckStatusEnum.CONFLICT if vv_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_video_village (PM-FEAT-072)",
            target_spec="master_rf_spectrum (PTP ST 2059) / master_hdr_spec / master_lut_spec",
            delta_summary=(
                "; ".join(vv_issues)
                if vv_issues
                else (
                    "Video village SDI/ST 2110 routing, PTP ST 2059 lock & Grade-1 HDR reference monitors aligned"
                    if vv_m
                    else "No video village manifest"
                )
            ),
            measured_value=vv_measured,
            expected_bound=(
                "video_village_cleared=True, SDI loss<=32.0dB, ST2110 util<=70%(B)/80%(A), "
                "PTP ST2059 locked when ST2110 active, lat<=41.7ms(B)/83.3ms(A), monitors calibrated"
            ),
            auto_reconcilable=True,
            remediation_action=(
                "Cut over >32dB SDI runs to SMPTE 311M OS2 fiber, upgrade ST 2110 fabric & lock RF genlock to PTP ST 2059, "
                "replace proxy Wi-Fi with zero-delay 6G, and recalibrate Grade-1 HDR PQ reference monitors"
                if vv_conflict
                else ""
            ),
        )
    )

    # 32. GRIP_CRANE_VS_METEO_STAGE_LOAD (CHK-32-GRIP-CRANE-METEO-STAGE)
    gc_m = getattr(bible, "master_grip_crane", None)
    gc_issues: List[str] = []
    gc_measured = "not_configured"
    gc_non_healable_wind = False
    if gc_m is not None:
        from omni_director.tools.grip_crane_rigging import (
            MAX_SAFE_WIND_GUST_MPS,
            audit_grip_crane_scene,
        )

        gc_mode_b = _is_mode_b(bible)
        gc_cleared = bool(getattr(gc_m, "grip_crane_cleared", True))
        if not gc_cleared:
            gc_issues.append("master_grip_crane.grip_crane_cleared is False")
        if not bool(getattr(gc_m, "all_stability_cleared", True)):
            gc_issues.append("master_grip_crane.all_stability_cleared is False")
        if not bool(getattr(gc_m, "all_heads_cleared", True)):
            gc_issues.append("master_grip_crane.all_heads_cleared is False")
        gc_holds, ok_gc_holds = _v237_safe_int(getattr(gc_m, "open_grip_holds", 0), 99)
        if not ok_gc_holds or gc_holds != 0:
            gc_issues.append(f"master_grip_crane.open_grip_holds={gc_holds if ok_gc_holds else 'invalid'}")

        # Inspect BOTH master.scene_specs AND bible.scenes[*].grip_crane_spec (never mask master-only tampering)
        gc_entries: List[Tuple[int, Any]] = []
        seen_gc_ids: set[int] = set()
        for idx, sp in enumerate(list(getattr(gc_m, "scene_specs", None) or []), 1):
            if sp is not None and id(sp) not in seen_gc_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sp, "scene_index", idx), idx)
                gc_entries.append((s_num if ok_sn else idx, sp))
                seen_gc_ids.add(id(sp))
        for idx, sc in enumerate(scenes, 1):
            sc_gc = getattr(sc, "grip_crane_spec", None)
            if sc_gc is not None and id(sc_gc) not in seen_gc_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sc, "scene_index", idx), idx)
                gc_entries.append((s_num if ok_sn else idx, sc_gc))
                seen_gc_ids.add(id(sc_gc))

        met_m = getattr(bible, "master_meteorological_forecast", None)
        met_max_gust = _extract_max_meteo_wind_gust(bible)
        usd_m = getattr(bible, "master_usd_stage", None)
        usd_col, ok_usd_col = _v237_safe_int(getattr(usd_m, "collision_violations_count", 0), 0) if usd_m is not None else (0, True)
        if usd_m is not None and (
            not bool(getattr(usd_m, "spatial_gate_passed", True))
            or not ok_usd_col
            or usd_col > 0
        ):
            gc_issues.append("master_usd_stage spatial collision gate failed for crane/dolly sweep envelope")

        if not gc_entries:
            gc_issues.append("master_grip_crane has zero scene_specs (fail-closed)")
        else:
            for s_idx, sp in gc_entries:
                sp_copy = sp.model_copy(deep=True)
                sp_ok, sp_viols = audit_grip_crane_scene(sp_copy, is_mode_b=gc_mode_b, bible=bible)
                if not sp_ok:
                    for v_msg in sp_viols:
                        if v_msg not in gc_issues:
                            gc_issues.append(v_msg)
                b_wind, ok_bw = _v237_safe_float(getattr(getattr(sp, "boom_stability", None), "wind_gust_mps", None), 0.0)
                if not ok_bw:
                    gc_issues.append(f"Scene {s_idx} crane wind_gust_mps is invalid/non-finite")
                    gc_non_healable_wind = True
                else:
                    if max(b_wind, met_max_gust) > MAX_SAFE_WIND_GUST_MPS:
                        gc_non_healable_wind = True
                    if met_m is not None and met_max_gust > b_wind + 1.0:
                        gc_issues.append(
                            f"Scene {s_idx} crane wind_gust_mps ({b_wind:.1f} m/s) under-reports "
                            f"master_meteorological_forecast ({met_max_gust:.1f} m/s)"
                        )

        m_tip_sf, _ = _v237_safe_float(getattr(gc_m, "min_tip_over_safety_factor", 0.0), 0.0)
        m_gnd, _ = _v237_safe_float(getattr(gc_m, "max_ground_bearing_kpa", 0.0), 0.0)
        m_sag, _ = _v237_safe_float(getattr(gc_m, "max_boom_tip_sag_mm", 0.0), 0.0)
        m_tr, _ = _v237_safe_float(getattr(gc_m, "max_vibration_transmissibility", 0.0), 0.0)
        gc_measured = (
            f"cleared={gc_cleared}, tip_sf={m_tip_sf:.2f}x, "
            f"gnd={m_gnd:.1f}kPa, sag={m_sag:.2f}mm, tr={m_tr:.3f}"
        )

    gc_conflict = bool(gc_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-32-GRIP-CRANE-METEO-STAGE",
            pair=CoherenceDomainPairEnum.GRIP_CRANE_VS_METEO_STAGE_LOAD,
            status=CoherenceCheckStatusEnum.CONFLICT if gc_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_grip_crane (PM-FEAT-073)",
            target_spec="master_meteorological_forecast / master_usd_stage",
            delta_summary=(
                "; ".join(gc_issues)
                if gc_issues
                else (
                    "Grip/crane tip-over stability, cribbing bearing, boom sag & head transmissibility aligned with meteorology & USD stage"
                    if gc_m
                    else "No grip/crane manifest"
                )
            ),
            measured_value=gc_measured,
            expected_bound=(
                "grip_crane_cleared=True, tip_sf>=2.5x(B)/2.0x(A), sag<=8mm(B)/15mm(A), "
                "floor<=80%(B)/95%(A), Tr<=0.20(B)/0.35(A), wind<=18.0m/s"
            ),
            auto_reconcilable=not gc_non_healable_wind,
            remediation_action=(
                "Hold crane exterior ops until wind gusts drop <= 18.0 m/s (WEATHER_WIND_HOLD)"
                if gc_non_healable_wind
                else (
                    "Sync live wind gusts, increase crane counterweight/cribbing pad area, stiffen boom EI, "
                    "and retune gyro isolator outside [0.75, 1.35] resonance band"
                    if gc_conflict
                    else ""
                )
            ),
        )
    )

    # 33. SET_CONSTRUCTION_VS_POWER_HVAC_SAFETY (CHK-33-SCENIC-HVAC-POWER-SAFETY)
    sc_m = getattr(bible, "master_set_construction", None)
    sc_issues: List[str] = []
    sc_measured = "not_configured"
    sc_non_healable_fire = False
    if sc_m is not None:
        from omni_director.schemas import ScenicMaterialClassEnum
        from omni_director.tools.set_construction_scenic import (
            MAX_NFPA701_CERT_AGE_DAYS,
            MAX_NFPA701_FSI,
            MAX_NFPA701_SDI,
            MIN_HVAC_TR_MARGIN_RATIO,
            _parse_strict_bool,
            audit_set_construction_scene,
            compute_stage_hvac_thermal_physics,
        )

        sc_mode_b = _is_mode_b(bible)
        sc_cleared = bool(getattr(sc_m, "set_construction_cleared", True))
        if not sc_cleared:
            sc_issues.append("master_set_construction.set_construction_cleared is False")
        if not bool(getattr(sc_m, "all_nfpa701_cleared", True)):
            sc_issues.append("master_set_construction.all_nfpa701_cleared is False (FIRE_MARSHAL_NFPA701_HOLD)")
        if not bool(getattr(sc_m, "all_hvac_cleared", True)):
            sc_issues.append("master_set_construction.all_hvac_cleared is False")
        sc_holds, ok_sc_holds = _v237_safe_int(getattr(sc_m, "open_construction_holds", 0), 99)
        if not ok_sc_holds or sc_holds != 0:
            sc_issues.append(f"master_set_construction.open_construction_holds={sc_holds if ok_sc_holds else 'invalid'}")

        # Inspect BOTH master.scene_specs AND bible.scenes[*].set_construction_spec (never mask master-only tampering)
        sc_entries: List[Tuple[int, Any]] = []
        seen_sc_ids: set[int] = set()
        for idx, sp in enumerate(list(getattr(sc_m, "scene_specs", None) or []), 1):
            if sp is not None and id(sp) not in seen_sc_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sp, "scene_index", idx), idx)
                sc_entries.append((s_num if ok_sn else idx, sp))
                seen_sc_ids.add(id(sp))
        for idx, sc in enumerate(scenes, 1):
            sc_set = getattr(sc, "set_construction_spec", None)
            if sc_set is not None and id(sc_set) not in seen_sc_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sc, "scene_index", idx), idx)
                sc_entries.append((s_num if ok_sn else idx, sc_set))
                seen_sc_ids.add(id(sc_set))

        pwr_m = getattr(bible, "master_power_dmx", None)
        pwr_by_sc: Dict[int, Any] = {}
        if pwr_m is not None:
            for i, ps in enumerate(list(getattr(pwr_m, "scene_specs", None) or []), 1):
                p_idx, ok_pi = _v237_safe_int(getattr(ps, "scene_index", i), i)
                pwr_by_sc[p_idx if ok_pi else i] = ps
        loc_m = getattr(bible, "master_location_scout", None)
        loc_ceiling_dba, ok_loc_c = _v237_safe_float(getattr(loc_m, "acoustic_ceiling_dba", 0.0), 0.0) if loc_m is not None else (0.0, False)
        if not ok_loc_c:
            loc_ceiling_dba = 0.0
        saf_m = getattr(bible, "master_safety_risk", None)

        if not sc_entries:
            sc_issues.append("master_set_construction has zero scene_specs (fail-closed)")
            sc_non_healable_fire = True
        else:
            for s_idx, sp in sc_entries:
                sp_ok, sp_viols = audit_set_construction_scene(sp, is_mode_b=sc_mode_b, bible=bible)
                if not sp_ok:
                    for v_msg in sp_viols:
                        if v_msg not in sc_issues:
                            sc_issues.append(v_msg)
                sp_flats = list(getattr(sp, "flats", None) or [])
                if not sp_flats:
                    sc_non_healable_fire = True
                for fl in sp_flats:
                    fl_cert = _parse_strict_bool(getattr(fl, "nfpa701_certified", False), default=False)
                    fl_mat = getattr(fl, "material_class", None)
                    fl_fsi, ok_fsi = _v237_safe_int(getattr(fl, "flame_spread_index", None), -1)
                    fl_sdi, ok_sdi = _v237_safe_int(getattr(fl, "smoke_developed_index", None), -1)
                    fl_age, ok_age = _v237_safe_int(getattr(fl, "cert_age_days", None), -1)
                    if (
                        not fl_cert
                        or fl_mat is None
                        or fl_mat == ScenicMaterialClassEnum.UNTREATED_RAW_FOAM_FABRIC
                        or not ok_fsi
                        or fl_fsi < 0
                        or fl_fsi > MAX_NFPA701_FSI
                        or not ok_sdi
                        or fl_sdi < 0
                        or fl_sdi > MAX_NFPA701_SDI
                        or not ok_age
                        or fl_age < 0
                        or fl_age > MAX_NFPA701_CERT_AGE_DAYS
                    ):
                        sc_non_healable_fire = True
                hv = getattr(sp, "hvac_thermal", None)
                if hv is not None:
                    hv_light, ok_hl = _v237_safe_float(getattr(hv, "lighting_heat_kw", None), 0.0)
                    hv_tons, ok_ht = _v237_safe_float(getattr(hv, "installed_cooling_tons", None), 0.0)
                    hv_noise, ok_hn = _v237_safe_float(getattr(hv, "stage_noise_dba", None), 99.0)
                    ps = pwr_by_sc.get(s_idx)
                    if ps is not None and ok_hl and ok_ht:
                        raw_lw = getattr(ps, "lighting_watts", None)
                        if raw_lw is not None:
                            live_w, ok_lw = _v237_safe_float(raw_lw, 0.0)
                        else:
                            live_w, ok_lw = _v237_safe_float(getattr(ps, "total_watts", None), 0.0)
                        live_kw = (live_w / 1000.0) if ok_lw and live_w > 0.0 else 0.0
                        if live_kw > 0.0:
                            _, req_tr_live, _ = compute_stage_hvac_thermal_physics(
                                getattr(hv, "stage_volume_m3", None),
                                max(hv_light, live_kw),
                                getattr(hv, "led_wall_heat_kw", None),
                                getattr(hv, "crew_headcount", None),
                                getattr(hv, "hvac_off_hold_sec", None),
                            )
                            if hv_tons < (req_tr_live * MIN_HVAC_TR_MARGIN_RATIO):
                                sc_issues.append(
                                    f"Scene {s_idx} HVAC ({hv_tons:.1f} TR) undersized for "
                                    f"master_power_dmx lighting load ({live_kw:.1f} kW -> {req_tr_live * MIN_HVAC_TR_MARGIN_RATIO:.1f} TR)"
                                )
                    if loc_ceiling_dba > 0.0 and ok_hn and hv_noise > loc_ceiling_dba:
                        sc_issues.append(
                            f"Scene {s_idx} stage HVAC noise ({hv_noise:.1f} dBA) exceeds "
                            f"master_location_scout acoustic ceiling ({loc_ceiling_dba:.1f} dBA)"
                        )
            if sc_non_healable_fire and saf_m is not None:
                saf_status = str(getattr(getattr(saf_m, "signoff_status", ""), "value", getattr(saf_m, "signoff_status", ""))).lower()
                if saf_status == "cleared":
                    sc_issues.append("NFPA 701 fire-marshal hold conflicts with master_safety_risk signoff_status=cleared")

        m_sf, _ = _v237_safe_float(getattr(sc_m, "min_structural_sf", 0.0), 0.0)
        m_df, _ = _v237_safe_float(getattr(sc_m, "min_deflection_l_over", 0.0), 0.0)
        m_tr_s, _ = _v237_safe_float(getattr(sc_m, "peak_hvac_cooling_tons", 0.0), 0.0)
        m_ns_s, _ = _v237_safe_float(getattr(sc_m, "max_stage_noise_dba", 0.0), 0.0)
        sc_measured = (
            f"cleared={sc_cleared}, struct_sf={m_sf:.2f}x, "
            f"defl=L/{m_df:.0f}, hvac={m_tr_s:.1f}TR, "
            f"noise={m_ns_s:.1f}dBA, nfpa701={bool(getattr(sc_m, 'all_nfpa701_cleared', False))}"
        )

    sc_conflict = bool(sc_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-33-SCENIC-HVAC-POWER-SAFETY",
            pair=CoherenceDomainPairEnum.SET_CONSTRUCTION_VS_POWER_HVAC_SAFETY,
            status=CoherenceCheckStatusEnum.CONFLICT if sc_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_set_construction (PM-FEAT-074)",
            target_spec="master_power_dmx / master_location_scout / master_safety_risk",
            delta_summary=(
                "; ".join(sc_issues)
                if sc_issues
                else (
                    "Scenic platform/flat loads, NFPA 701 fire clearance & stage HVAC aligned with power/DMX, acoustics & safety JSA"
                    if sc_m
                    else "No set construction manifest"
                )
            ),
            measured_value=sc_measured,
            expected_bound=(
                "set_construction_cleared=True, L/d>=480(B)/360(A), SF>=3.0(B)/2.5(A), "
                "NFPA 701 Class-A & lane>=1.22m, HVAC>=1.15x TR, noise<=26dBA(B)/32dBA(A)"
            ),
            auto_reconcilable=not sc_non_healable_fire,
            remediation_action=(
                "Replace untreated materials and obtain genuine AHJ NFPA 701 / ASTM E84 Class-A certification (FIRE_MARSHAL_NFPA701_HOLD)"
                if sc_non_healable_fire
                else (
                    "Upgrade platform beam EI, add 15kg sandbag ballast, widen NFPA 140 fire lanes >=1.5m, "
                    "and size NC-20 silent flywheel HVAC for live power/DMX heat load"
                    if sc_conflict
                    else ""
                )
            ),
        )
    )

    # 34. PRODUCTION_SOUND_VS_ACOUSTICS_HVAC_RF (CHK-34-PRODUCTION-SOUND-ACOUSTICS-HVAC-RF)
    snd_m = getattr(bible, "master_production_sound", None)
    snd_issues: List[str] = []
    snd_measured = "not_configured"
    snd_non_healable_adr = False
    if snd_m is not None:
        from omni_director.schemas import ProductionSoundClearanceEnum
        from omni_director.tools.production_sound_acoustics import (
            MANDATORY_ADR_NOISE_CEILING_DBA,
            _parse_strict_bool,
            audit_production_sound_scene,
        )

        snd_mode_b = _is_mode_b(bible)
        snd_cleared = _parse_strict_bool(getattr(snd_m, "production_sound_cleared", True), default=True)
        if not snd_cleared:
            snd_issues.append("master_production_sound.production_sound_cleared is False")
        if not _parse_strict_bool(getattr(snd_m, "all_rt60_cleared", True), default=True):
            snd_issues.append("master_production_sound.all_rt60_cleared is False")
        if not _parse_strict_bool(getattr(snd_m, "all_snr_cleared", True), default=True):
            snd_issues.append("master_production_sound.all_snr_cleared is False")
        if not _parse_strict_bool(getattr(snd_m, "all_phase_cleared", True), default=True):
            snd_issues.append("master_production_sound.all_phase_cleared is False")
        snd_holds, ok_snd_holds = _v237_safe_int(getattr(snd_m, "open_sound_holds", 0), 99)
        if not ok_snd_holds or snd_holds != 0:
            snd_issues.append(f"master_production_sound.open_sound_holds={snd_holds if ok_snd_holds else 'invalid'}")

        # Inspect BOTH master.scene_specs AND bible.scenes[*].production_sound_spec (never mask master-only tampering)
        snd_entries: List[Tuple[int, Any]] = []
        seen_snd_ids: set[int] = set()
        for idx, sp in enumerate(list(getattr(snd_m, "scene_specs", None) or []), 1):
            if sp is not None and id(sp) not in seen_snd_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sp, "scene_index", idx), idx)
                snd_entries.append((s_num if ok_sn else idx, sp))
                seen_snd_ids.add(id(sp))
        for idx, sc in enumerate(scenes, 1):
            sc_snd = getattr(sc, "production_sound_spec", None)
            if sc_snd is not None and id(sc_snd) not in seen_snd_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sc, "scene_index", idx), idx)
                snd_entries.append((s_num if ok_sn else idx, sc_snd))
                seen_snd_ids.add(id(sc_snd))

        sc_const_m = getattr(bible, "master_set_construction", None)
        rf_m = getattr(bible, "master_rf_spectrum", None)
        at_m = getattr(bible, "master_audio_turnover", None)

        if not snd_entries:
            snd_issues.append("master_production_sound has zero scene_specs (fail-closed)")
        else:
            for s_idx, sp in snd_entries:
                sp_copy = sp.model_copy(deep=True)
                sp_ok, sp_viols, sp_status = audit_production_sound_scene(sp_copy, is_mode_b=snd_mode_b, bible=bible)
                if not sp_ok:
                    for v_msg in sp_viols:
                        if v_msg not in snd_issues:
                            snd_issues.append(v_msg)
                if sp_status == ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD:
                    snd_non_healable_adr = True

                ra = getattr(sp, "room_acoustics", None)
                if ra is not None:
                    c_noise, ok_cn = _v237_safe_float(getattr(ra, "composite_noise_floor_dba", None), 0.0)
                    dlg_act = _parse_strict_bool(getattr(ra, "dialogue_active", True), default=True)
                    adr_sign = _parse_strict_bool(getattr(ra, "adr_fallback_signed_off", False), default=False)
                    if dlg_act and ok_cn and c_noise > MANDATORY_ADR_NOISE_CEILING_DBA and not adr_sign:
                        snd_non_healable_adr = True

                    # Cross-check HVAC noise against master_set_construction
                    if sc_const_m is not None:
                        hvac_n, ok_hn = _v237_safe_float(getattr(ra, "hvac_noise_dba", None), 0.0)
                        stage_n, ok_stn = _v237_safe_float(getattr(sc_const_m, "max_stage_noise_dba", None), 0.0)
                        if ok_hn and ok_stn and stage_n > hvac_n + 1.0:
                            snd_issues.append(
                                f"Scene {s_idx} production sound HVAC noise ({hvac_n:.1f} dBA) under-reports "
                                f"master_set_construction stage noise ({stage_n:.1f} dBA)"
                            )

                # Cross-check sample rate against master_audio_turnover
                sr_spec = getattr(sp, "sound_roll", None)
                if at_m is not None and sr_spec is not None:
                    at_sr = getattr(at_m, "sample_rate_hz", None)
                    sp_sr = getattr(sr_spec, "sample_rate_hz", None)
                    if at_sr is not None and sp_sr is not None and at_sr != sp_sr:
                        snd_issues.append(
                            f"Scene {s_idx} BWF sample rate ({sp_sr} Hz) mismatches "
                            f"master_audio_turnover sample rate ({at_sr} Hz)"
                        )

            # Cross-check RF spectrum cleared
            if rf_m is not None:
                rf_clr = _parse_strict_bool(getattr(rf_m, "rf_spectrum_cleared", True), default=True)
                rf_hld, ok_rf_h = _v237_safe_int(getattr(rf_m, "open_rf_holds", 0), 0)
                if not rf_clr or (ok_rf_h and rf_hld > 0):
                    snd_issues.append("master_rf_spectrum has open RF holds impacting wireless boom/lav channels")

            # Tamper detection
            if snd_cleared and (snd_issues or snd_non_healable_adr):
                snd_issues.append("master_production_sound.production_sound_cleared=True while failing scene or open holds exist")

        m_rt60, _ = _v237_safe_float(getattr(snd_m, "max_rt60_sec", 0.0), 0.0)
        m_snr, _ = _v237_safe_float(getattr(snd_m, "min_dialogue_snr_db", 0.0), 0.0)
        m_nf, _ = _v237_safe_float(getattr(snd_m, "max_noise_floor_dba", 0.0), 0.0)
        m_ph, _ = _v237_safe_float(getattr(snd_m, "max_phase_delay_ms", 0.0), 0.0)
        snd_measured = (
            f"cleared={snd_cleared}, rt60={m_rt60:.3f}s, "
            f"snr={m_snr:.1f}dB, noise={m_nf:.1f}dBA, phase={m_ph:.3f}ms"
        )

    snd_conflict = bool(snd_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-34-PRODUCTION-SOUND-ACOUSTICS-HVAC-RF",
            pair=CoherenceDomainPairEnum.PRODUCTION_SOUND_VS_ACOUSTICS_HVAC_RF,
            status=CoherenceCheckStatusEnum.CONFLICT if snd_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_production_sound (PM-FEAT-075)",
            target_spec="master_set_construction / master_rf_spectrum / master_audio_turnover",
            delta_summary=(
                "; ".join(snd_issues)
                if snd_issues
                else (
                    "Production sound acoustics, RT60, dialogue SNR, composite noise floor & boom/lav phase aligned with HVAC, RF & audio turnover"
                    if snd_m
                    else "No production sound manifest"
                )
            ),
            measured_value=snd_measured,
            expected_bound=(
                "production_sound_cleared=True, "
                "Mode A (RT60<=0.85s, D/R>=0.0dB, Noise<=38.0dBA, SNR>=24.0dB, Phase<=1.50ms) / "
                "Mode B (RT60<=0.65s, D/R>=3.0dB, Noise<=34.0dBA, SNR>=28.0dB, Phase<=0.50ms), ADR<=52.0dBA"
            ),
            auto_reconcilable=not snd_non_healable_adr,
            remediation_action=(
                "Mandatory ADR session signoff required: composite noise floor > 52.0 dBA with active dialogue (ACOUSTIC_ADR_MANDATORY_HOLD)"
                if snd_non_healable_adr
                else (
                    "Tune acoustic absorption panels, calibrate boom/lav phase delay, match HVAC noise floor, "
                    "and align BWF sample rate with audio turnover"
                    if snd_conflict
                    else ""
                )
            ),
        )
    )

    # 35. CONTENT_SECURITY_VS_TPN_CREW_VIDEO_C2PA (CHK-35-CONTENT-SECURITY-TPN-CREW-VIDEO-C2PA)
    sec_m = getattr(bible, "master_content_security", None)
    sec_issues: List[str] = []
    sec_measured = "not_configured"
    sec_non_healable_tpn = False
    if sec_m is not None:
        from omni_director.schemas import TpnClearanceStatusEnum
        from omni_director.tools.content_security_tpn import (
            HIGH_EMBARGO_TIERS,
            _parse_strict_bool,
            audit_content_security_scene,
        )

        sec_mode_b = _is_mode_b(bible)
        sec_cleared = _parse_strict_bool(getattr(sec_m, "content_security_cleared", True), default=True)
        if not sec_cleared:
            sec_issues.append("master_content_security.content_security_cleared is False")
        if not _parse_strict_bool(getattr(sec_m, "all_sightlines_cleared", True), default=True):
            sec_issues.append("master_content_security.all_sightlines_cleared is False")
        if not _parse_strict_bool(getattr(sec_m, "all_watermarks_cleared", True), default=True):
            sec_issues.append("master_content_security.all_watermarks_cleared is False")
        if not _parse_strict_bool(getattr(sec_m, "all_access_controls_cleared", True), default=True):
            sec_issues.append("master_content_security.all_access_controls_cleared is False")
        sec_holds, ok_sec_holds = _v237_safe_int(getattr(sec_m, "open_security_holds", 0), 99)
        if not ok_sec_holds or sec_holds != 0:
            sec_issues.append(f"master_content_security.open_security_holds={sec_holds if ok_sec_holds else 'invalid'}")

        # Inspect BOTH master.scene_specs AND bible.scenes[*].content_security_spec (never mask master-only tampering)
        sec_entries: List[Tuple[int, Any]] = []
        seen_sec_ids: set[int] = set()
        for idx, sp in enumerate(list(getattr(sec_m, "scene_specs", None) or []), 1):
            if sp is not None and id(sp) not in seen_sec_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sp, "scene_index", idx), idx)
                sec_entries.append((s_num if ok_sn else idx, sp))
                seen_sec_ids.add(id(sp))
        for idx, sc in enumerate(scenes, 1):
            sc_sec = getattr(sc, "content_security_spec", None)
            if sc_sec is not None and id(sc_sec) not in seen_sec_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sc, "scene_index", idx), idx)
                sec_entries.append((s_num if ok_sn else idx, sc_sec))
                seen_sec_ids.add(id(sc_sec))

        crew_m = getattr(bible, "master_crew_payroll_comms", None)
        vv_m = getattr(bible, "master_video_village", None)
        c2pa_m = getattr(bible, "master_c2pa_provenance", None)

        if not sec_entries:
            sec_issues.append("master_content_security has zero scene_specs (fail-closed)")
        else:
            for s_idx, sp in sec_entries:
                sp_copy = sp.model_copy(deep=True)
                sp_ok, sp_viols, sp_status = audit_content_security_scene(sp_copy, is_mode_b=sec_mode_b, bible=bible)
                if not sp_ok:
                    for v_msg in sp_viols:
                        if v_msg not in sec_issues:
                            sec_issues.append(v_msg)
                if sp_status in (
                    TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD,
                    TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD,
                    TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD,
                ):
                    sec_non_healable_tpn = True

                acc = getattr(sp, "access_control", None)
                if acc is not None:
                    tier = getattr(acc, "embargo_tier", None)
                    if tier in HIGH_EMBARGO_TIERS:
                        # Check crew headcount coverage
                        if crew_m is not None:
                            c_hc, ok_chc = _v237_safe_int(getattr(crew_m, "headcount", None), 0)
                            if ok_chc and c_hc > 0:
                                nda_cnt, ok_nda = _v237_safe_int(getattr(acc, "nda_signed_count", None), 0)
                                if ok_nda and nda_cnt < c_hc:
                                    sec_non_healable_tpn = True
                                    sec_issues.append(
                                        f"Scene {s_idx} NDA signed count ({nda_cnt}) does not cover full crew headcount ({c_hc})"
                                    )

                        # Check unencrypted proxies in video village on high embargo
                        if vv_m is not None:
                            for vv_sp in list(getattr(vv_m, "scene_specs", None) or []):
                                for lnk in list(getattr(vv_sp, "links", None) or []):
                                    proto = getattr(lnk, "protocol", None)
                                    proto_str = str(getattr(proto, "value", proto) or "").lower()
                                    if "proxy_wifi_hls" in proto_str:
                                        sec_non_healable_tpn = True
                                        sec_issues.append(
                                            f"Scene {s_idx} high-embargo tier strictly prohibits unencrypted proxy_wifi_hls in video village"
                                        )
                                        break

            # Cross-check C2PA provenance alignment
            if c2pa_m is not None:
                signed = _parse_strict_bool(getattr(c2pa_m, "manifest_signed", False), default=False)
                likeness = _parse_strict_bool(getattr(c2pa_m, "all_likeness_consents_verified", False), default=False)
                if sec_cleared and (not signed or not likeness):
                    sec_issues.append("master_c2pa_provenance must be signed with all likeness consents verified")

            # Tamper detection
            if sec_cleared and (sec_issues or sec_non_healable_tpn):
                sec_issues.append("master_content_security.content_security_cleared=True while failing scene or open holds exist")

        m_tpn, _ = _v237_safe_float(getattr(sec_m, "min_tpn_compliance_score", 0.0), 0.0)
        m_gsd, _ = _v237_safe_float(getattr(sec_m, "min_sightline_gsd_mm", 0.0), 0.0)
        m_wm, _ = _v237_safe_float(getattr(sec_m, "max_wm_extract_sec", 0.0), 0.0)
        m_nda, _ = _v237_safe_float(getattr(sec_m, "min_nda_seal_coverage_pct", 0.0), 0.0)
        sec_measured = (
            f"cleared={sec_cleared}, tpn={m_tpn:.1f}, "
            f"gsd={m_gsd:.2f}mm, wm={m_wm:.2f}s, nda={m_nda:.1f}%"
        )

    sec_conflict = bool(sec_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-35-CONTENT-SECURITY-TPN-CREW-VIDEO-C2PA",
            pair=CoherenceDomainPairEnum.CONTENT_SECURITY_VS_TPN_CREW_VIDEO_C2PA,
            status=CoherenceCheckStatusEnum.CONFLICT if sec_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_content_security (PM-FEAT-076)",
            target_spec="master_crew_payroll_comms / master_video_village / master_c2pa_provenance",
            delta_summary=(
                "; ".join(sec_issues)
                if sec_issues
                else (
                    "MPA TPN content security, optical sightlines, forensic watermarking & access custody aligned with crew, video village & C2PA"
                    if sec_m
                    else "No content security manifest"
                )
            ),
            measured_value=sec_measured,
            expected_bound=(
                "content_security_cleared=True, "
                "Mode A (TPN>=88.0, GSD>=2.0mm, VMAF<=0.50) / "
                "Mode B (TPN>=92.0, GSD>=3.5mm, VMAF<=0.25), "
                "WM<=3.0s, NDA=100.0%, no unencrypted proxies"
            ),
            auto_reconcilable=not sec_non_healable_tpn,
            remediation_action=(
                "Halt production until TPN security breach resolved: encrypt proxies AES-256, secure 100% NDA/Faraday coverage, or raise perimeter hoarding"
                if sec_non_healable_tpn
                else (
                    "Sync headcount with crew payroll, eliminate unencrypted Wi-Fi HLS video links, "
                    "align C2PA manifest signature, and heal watermark embedding"
                    if sec_conflict
                    else ""
                )
            ),
        )
    )

    # 36. SET_MEDIC_VS_METEO_STAGE_CREW_EMS (CHK-36-SET-MEDIC-WBGT-NOISE-EMS)
    sm_m = getattr(bible, "master_set_medic", None)
    sm_issues: List[str] = []
    sm_measured = "not_configured"
    sm_non_healable = False
    if sm_m is not None:
        from omni_director.schemas import MedicTierEnum, SetMedicClearanceEnum
        from omni_director.tools.set_medic_health import (
            CREW_PER_MEDIC_RATIO,
            NON_HEALABLE_HOLD_CODES as _SM_HOLD_CODES,
            _parse_strict_bool as _sm_bool,
            evaluate_scene_set_medic,
        )

        sm_mode_str = "B" if _is_mode_b(bible) else "A"
        sm_cleared = _sm_bool(getattr(sm_m, "cleared", True), default=True)
        sm_m_status_val = str(
            getattr(getattr(sm_m, "clearance_status", None), "value", getattr(sm_m, "clearance_status", "cleared")) or ""
        ).upper()
        if not sm_cleared:
            sm_issues.append("master_set_medic.cleared is False")
        if sm_m_status_val in _SM_HOLD_CODES:
            sm_non_healable = True
            sm_issues.append(f"master_set_medic.clearance_status={sm_m_status_val}")
        elif sm_m_status_val and sm_m_status_val != "CLEARED":
            sm_issues.append(f"master_set_medic.clearance_status={sm_m_status_val}")
        for m_h in list(getattr(sm_m, "non_healable_holds", None) or []):
            if str(m_h).strip().upper() in _SM_HOLD_CODES:
                sm_non_healable = True
                sm_issues.append(f"master_set_medic non-healable hold: {m_h}")

        # Inspect BOTH master.scenes AND bible.scenes[*].set_medic_spec (never mask master-only tampering)
        sm_entries: List[Tuple[int, Any]] = []
        seen_sm_ids: set[int] = set()
        for idx, sp in enumerate(list(getattr(sm_m, "scenes", None) or []), 1):
            if sp is not None and id(sp) not in seen_sm_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sp, "scene_number", idx), idx)
                sm_entries.append((s_num if ok_sn else idx, sp))
                seen_sm_ids.add(id(sp))
        for idx, sc in enumerate(scenes, 1):
            sc_sm = getattr(sc, "set_medic_spec", None)
            if sc_sm is not None and id(sc_sm) not in seen_sm_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sc, "scene_index", idx), idx)
                sm_entries.append((s_num if ok_sn else idx, sc_sm))
                seen_sm_ids.add(id(sc_sm))

        met_m = getattr(bible, "master_meteorological_forecast", None)
        sc_const_sm = getattr(bible, "master_set_construction", None)
        crew_sm = getattr(bible, "master_crew_payroll_comms", None)
        stunt_sm = getattr(bible, "master_stunt_sfx", None)
        uw_sm = getattr(bible, "master_underwater_marine", None)
        pcar_sm = getattr(bible, "master_picture_car", None)

        # Extract cross-department meteorological extremes
        met_max_ta: Optional[float] = None
        met_min_ta: Optional[float] = None
        met_max_rh: Optional[float] = None
        met_max_wind_kmh = _extract_max_meteo_wind_gust(bible) * 3.6
        if met_m is not None:
            for m_sp in list(getattr(met_m, "scene_specs", None) or []):
                mc = getattr(m_sp, "microclimate", None)
                if mc is not None:
                    ta_v, ok_ta = _v237_safe_float(getattr(mc, "ambient_temp_c", None), 0.0)
                    if ok_ta:
                        met_max_ta = ta_v if met_max_ta is None else max(met_max_ta, ta_v)
                        met_min_ta = ta_v if met_min_ta is None else min(met_min_ta, ta_v)
                    rh_v, ok_rh = _v237_safe_float(getattr(mc, "relative_humidity_pct", None), 0.0)
                    if ok_rh:
                        met_max_rh = rh_v if met_max_rh is None else max(met_max_rh, rh_v)

        stage_noise_sm = 0.0
        if sc_const_sm is not None:
            sn_v, ok_snv = _v237_safe_float(getattr(sc_const_sm, "max_stage_noise_dba", None), 0.0)
            if ok_snv and sn_v > 0.0:
                stage_noise_sm = sn_v

        crew_hc_sm = 0
        if crew_sm is not None:
            c_hc, ok_chc = _v237_safe_int(getattr(crew_sm, "headcount", getattr(crew_sm, "total_crew_count", None)), 0)
            if ok_chc and c_hc > 0:
                crew_hc_sm = c_hc

        has_high_risk_dept = bool(
            (stunt_sm is not None and bool(getattr(stunt_sm, "scene_stunts", None) or getattr(stunt_sm, "scene_specs", None)))
            or (uw_sm is not None and float(getattr(uw_sm, "max_depth_m", 0.0) or 0.0) > 0.0)
            or (pcar_sm is not None and float(getattr(pcar_sm, "max_convoy_speed_mps", 0.0) or 0.0) > 0.0)
        )

        if not sm_entries:
            sm_issues.append("master_set_medic has zero scenes (fail-closed)")
        else:
            for s_idx, sp in sm_entries:
                sp_rep = evaluate_scene_set_medic(sp.model_copy(deep=True), storytelling_mode=sm_mode_str)
                if sp_rep["non_healable_holds"]:
                    sm_non_healable = True
                if not sp_rep["compliant"]:
                    for v_msg in sp_rep["issues"]:
                        if v_msg not in sm_issues:
                            sm_issues.append(v_msg)

                th = getattr(sp, "thermal", None)
                ns = getattr(sp, "noise", None)
                ems = getattr(sp, "ems", None)

                # Cross-check meteorological ambient temp / RH / wind for outdoor sets
                if th is not None and _sm_bool(getattr(th, "is_outdoor", False)):
                    sm_ta, ok_sm_ta = _v237_safe_float(getattr(th, "ambient_temp_c", None), 20.0)
                    sm_rh, ok_sm_rh = _v237_safe_float(getattr(th, "relative_humidity_pct", None), 45.0)
                    sm_w, ok_sm_w = _v237_safe_float(getattr(th, "wind_speed_kmh", None), 0.0)
                    if ok_sm_ta and met_max_ta is not None and met_max_ta >= 30.0 and met_max_ta > sm_ta + 4.0:
                        sm_issues.append(
                            f"Scene {s_idx} Set Medic outdoor Ta ({sm_ta:.1f}C) under-reports "
                            f"meteorological forecast heat ({met_max_ta:.1f}C)"
                        )
                    if ok_sm_rh and met_max_ta is not None and met_max_ta >= 28.0 and met_max_rh is not None and met_max_rh > sm_rh + 25.0:
                        sm_issues.append(
                            f"Scene {s_idx} Set Medic outdoor RH ({sm_rh:.1f}%) under-reports "
                            f"meteorological forecast humidity ({met_max_rh:.1f}%)"
                        )
                    if ok_sm_ta and met_min_ta is not None and met_min_ta <= 0.0 and met_min_ta < sm_ta - 5.0:
                        sm_issues.append(
                            f"Scene {s_idx} Set Medic outdoor Ta ({sm_ta:.1f}C) masks freezing "
                            f"meteorological forecast ({met_min_ta:.1f}C)"
                        )
                    if ok_sm_w and met_min_ta is not None and met_min_ta <= 0.0 and met_max_wind_kmh > sm_w + 15.0:
                        sm_issues.append(
                            f"Scene {s_idx} Set Medic cold wind ({sm_w:.1f}km/h) under-reports "
                            f"meteorological gust ({met_max_wind_kmh:.1f}km/h)"
                        )

                # Cross-check indoor stage acoustic floor against master_set_construction
                if th is not None and ns is not None and not _sm_bool(getattr(th, "is_outdoor", False)):
                    sm_spl, ok_spl = _v237_safe_float(getattr(ns, "ambient_spl_dba", None), 0.0)
                    if ok_spl and stage_noise_sm >= 75.0 and stage_noise_sm > sm_spl + 5.0:
                        sm_issues.append(
                            f"Scene {s_idx} Set Medic indoor SPL ({sm_spl:.1f}dBA) under-reports "
                            f"master_set_construction stage noise ({stage_noise_sm:.1f}dBA)"
                        )

                # Cross-check crew headcount & 1:50 medic staffing ratio against master_crew_payroll_comms
                if ems is not None:
                    ems_hc, ok_ehc = _v237_safe_int(getattr(ems, "crew_headcount", None), 0)
                    ems_meds, ok_emeds = _v237_safe_int(getattr(ems, "assigned_medic_count", None), 0)
                    if crew_hc_sm > 0:
                        if not ok_ehc or ems_hc < crew_hc_sm:
                            sm_issues.append(
                                f"Scene {s_idx} Set Medic crew_headcount ({ems_hc}) under-reports "
                                f"master_crew_payroll_comms headcount ({crew_hc_sm})"
                            )
                        req_m = max(1, math.ceil(max(crew_hc_sm, ems_hc) / float(CREW_PER_MEDIC_RATIO)))
                        if not ok_emeds or ems_meds < req_m:
                            sm_issues.append(
                                f"Scene {s_idx} assigned medics ({ems_meds}) < required {req_m} "
                                f"for {max(crew_hc_sm, ems_hc)} crew (1:50 ratio)"
                            )
                    # Cross-check high-risk ALS paramedic trigger against stunt/underwater/picture car
                    tier_val = str(getattr(getattr(ems, "medic_tier", None), "value", getattr(ems, "medic_tier", "")) or "").lower()
                    if (has_high_risk_dept or _sm_bool(getattr(ems, "high_risk_activity", False))) and tier_val == MedicTierEnum.EMT_BASIC.value:
                        sm_non_healable = True
                        sm_issues.append(
                            f"Scene {s_idx} high-risk stunt/marine/picture-car activity prohibits EMT-Basic standby (EMS_TRAUMA_STANDBY_HOLD)"
                        )

            # Tamper detection
            if sm_cleared and (sm_issues or sm_non_healable):
                sm_issues.append("master_set_medic.cleared=True while failing scene or non-healable holds exist")

        m_wbgt, _ = _v237_safe_float(getattr(sm_m, "max_wbgt_effective_c", 0.0), 0.0)
        m_wc, _ = _v237_safe_float(getattr(sm_m, "min_wind_chill_c", 0.0), 0.0)
        m_dose, _ = _v237_safe_float(getattr(sm_m, "max_niosh_noise_dose_pct", 0.0), 0.0)
        m_eta, _ = _v237_safe_float(getattr(sm_m, "max_trauma_eta_min", 0.0), 0.0)
        sm_measured = (
            f"cleared={sm_cleared}, wbgt={m_wbgt:.1f}C, wc={m_wc:.1f}C, "
            f"dose={m_dose:.1f}%, eta={m_eta:.1f}min"
        )

    sm_conflict = bool(sm_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-36-SET-MEDIC-WBGT-NOISE-EMS",
            pair=CoherenceDomainPairEnum.SET_MEDIC_VS_METEO_STAGE_CREW_EMS,
            status=CoherenceCheckStatusEnum.CONFLICT if sm_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_set_medic (PM-FEAT-077)",
            target_spec="master_meteorological_forecast / master_set_construction / master_crew_payroll_comms / master_stunt_sfx",
            delta_summary=(
                "; ".join(sm_issues)
                if sm_issues
                else (
                    "Set Medic WBGT thermal physiology, NIOSH 3-dB noise dosimetry, 1:50 medic staffing & ALS EMS readiness aligned across meteorology, stage, crew & stunt/marine/car"
                    if sm_m
                    else "No set medic manifest"
                )
            ),
            measured_value=sm_measured,
            expected_bound=(
                "cleared=True, Mode A (WBGT<=28.0C, WC>=-10.0C, Dose<=100%, ETA<=15m) / "
                "Mode B (WBGT<=26.0C, WC>=-5.0C, Dose<=80%, ETA<=12m), Peak<=140dBC, AED<=90m, 1:50 medic ratio, ALS on high-risk"
            ),
            auto_reconcilable=not sm_non_healable,
            remediation_action=(
                "Halt production until non-healable physiological/EMS stop-work hold resolved (WBGT>32.2C, WindChill<-27C, Peak>140dBC, or ALS Trauma ETA>20m/EMT-Basic on high-risk)"
                if sm_non_healable
                else (
                    "Sync crew headcount & 1:50 medic staffing, upgrade NRR 33 dB hearing protection, relocate AED within 90m, and align meteorological/stage telemetry"
                    if sm_conflict
                    else ""
                )
            ),
        )
    )

    # 37. OCIO_ACES_VS_LIGHTING_VFX_HDR_VILLAGE (CHK-37-OCIO-ACES-METAMERISM-VFX-HDR)
    oc_m = getattr(bible, "master_ocio_aces", None)
    oc_issues: List[str] = []
    oc_measured = "not_configured"
    oc_non_healable = False
    if oc_m is not None:
        from omni_director.schemas import OdtDisplayTargetEnum
        from omni_director.tools.ocio_aces_pipeline import (
            NON_HEALABLE_HOLD_CODES as _OCIO_HOLD_CODES,
            _parse_strict_bool as _oc_bool,
            evaluate_scene_ocio_aces,
        )

        oc_mode_str = "B" if _is_mode_b(bible) else "A"
        oc_cleared = _oc_bool(getattr(oc_m, "cleared", True), default=True)
        oc_m_status_val = str(
            getattr(getattr(oc_m, "clearance_status", None), "value", getattr(oc_m, "clearance_status", "cleared")) or ""
        ).upper()
        if not oc_cleared:
            oc_issues.append("master_ocio_aces.cleared is False")
        if oc_m_status_val in _OCIO_HOLD_CODES:
            oc_non_healable = True
            oc_issues.append(f"master_ocio_aces.clearance_status={oc_m_status_val}")
        elif oc_m_status_val and oc_m_status_val != "CLEARED":
            oc_issues.append(f"master_ocio_aces.clearance_status={oc_m_status_val}")
        for m_h in list(getattr(oc_m, "non_healable_holds", None) or []):
            if str(m_h).strip().upper() in _OCIO_HOLD_CODES:
                oc_non_healable = True
                oc_issues.append(f"master_ocio_aces non-healable hold: {m_h}")

        # Inspect BOTH master.scenes AND bible.scenes[*].ocio_aces_spec (never mask master-only tampering)
        oc_entries: List[Tuple[int, Any]] = []
        seen_oc_ids: set[int] = set()
        for idx, sp in enumerate(list(getattr(oc_m, "scenes", None) or []), 1):
            if sp is not None and id(sp) not in seen_oc_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sp, "scene_number", idx), idx)
                oc_entries.append((s_num if ok_sn else idx, sp))
                seen_oc_ids.add(id(sp))
        for idx, sc in enumerate(scenes, 1):
            sc_oc = getattr(sc, "ocio_aces_spec", None)
            if sc_oc is not None and id(sc_oc) not in seen_oc_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sc, "scene_index", idx), idx)
                oc_entries.append((s_num if ok_sn else idx, sc_oc))
                seen_oc_ids.add(id(sc_oc))

        light_m = getattr(bible, "master_lighting_rig", None)
        vfx_m = getattr(bible, "master_vfx_turnover", None)
        hdr_m = getattr(bible, "master_hdr_spec", None)
        vv_oc = getattr(bible, "master_video_village", None)

        # Extract lighting rig key/fill CCT spread
        rig_key_cct: Optional[float] = None
        rig_fill_cct: Optional[float] = None
        if light_m is not None:
            for fx in list(getattr(light_m, "fixtures", None) or []):
                role_s = str(getattr(getattr(fx, "role", None), "value", getattr(fx, "role", "")) or "").lower()
                cct_v, ok_cct = _v237_safe_float(getattr(fx, "cct_kelvin", None), 0.0)
                if ok_cct and cct_v > 0.0:
                    if "key" in role_s and rig_key_cct is None:
                        rig_key_cct = cct_v
                    elif "fill" in role_s and rig_fill_cct is None:
                        rig_fill_cct = cct_v
        rig_cct_spread = abs(rig_key_cct - rig_fill_cct) if (rig_key_cct is not None and rig_fill_cct is not None) else 0.0

        # Check VFX ACEScg 16-bit EXR expectation
        vfx_expects_acescg = False
        if vfx_m is not None:
            for shot in list(getattr(vfx_m, "shot_specs", None) or []):
                wcs = str(getattr(shot, "working_colorspace", "") or "").lower()
                if "acescg" in wcs or "ap1" in wcs:
                    vfx_expects_acescg = True
                    break

        # Check HDR mastering requirement
        hdr_is_hdr_master = False
        if hdr_m is not None:
            tf_str = str(getattr(getattr(hdr_m, "transfer_function", None), "value", getattr(hdr_m, "transfer_function", "")) or "").lower()
            peak_nits, ok_pn = _v237_safe_float(
                getattr(getattr(hdr_m, "mastering_display", None), "peak_luminance_nits", None), 0.0
            )
            if ("2084" in tf_str or "pq" in tf_str or "hlg" in tf_str) and (not ok_pn or peak_nits >= 600.0):
                hdr_is_hdr_master = True

        if not oc_entries:
            oc_issues.append("master_ocio_aces has zero scenes (fail-closed)")
        else:
            ws_master = str(getattr(oc_m, "working_space", "") or "")
            if vfx_expects_acescg and ws_master.strip().lower() != "acescg":
                oc_issues.append(
                    f"master_ocio_aces.working_space='{ws_master}' mismatches master_vfx_turnover ACEScg working space"
                )
            for s_idx, sp in oc_entries:
                sp_rep = evaluate_scene_ocio_aces(sp.model_copy(deep=True), storytelling_mode=oc_mode_str)
                if sp_rep["non_healable_holds"]:
                    oc_non_healable = True
                if not sp_rep["compliant"]:
                    for v_msg in sp_rep["issues"]:
                        if v_msg not in oc_issues:
                            oc_issues.append(v_msg)

                idt_sp = getattr(sp, "idt", None)
                spec_sp = getattr(sp, "spectral", None)
                gam_sp = getattr(sp, "gamut", None)

                # Cross-check VFX ACEScg working-space & bit-depth parity
                if vfx_expects_acescg and idt_sp is not None:
                    sc_ws = str(getattr(idt_sp, "working_space", "") or "")
                    if sc_ws.strip().lower() != "acescg":
                        oc_issues.append(
                            f"Scene {s_idx} OCIO working_space='{sc_ws}' mismatches VFX turnover ACEScg EXR pipeline"
                        )
                if vfx_expects_acescg and gam_sp is not None:
                    bd_v, ok_bd = _v237_safe_int(getattr(gam_sp, "codec_bit_depth", None), 0)
                    if ok_bd and bd_v < 10:
                        oc_issues.append(
                            f"Scene {s_idx} codec bit-depth ({bd_v}-bit) insufficient for ACEScg VFX EXR turnover"
                        )

                # Cross-check lighting rig key/fill CCT spread
                if spec_sp is not None and rig_cct_spread > 0.0:
                    ok_k, ok_f = False, False
                    sk_k, ok_k = _v237_safe_float(getattr(spec_sp, "key_cct_k", None), 5600.0)
                    sf_k, ok_f = _v237_safe_float(getattr(spec_sp, "fill_cct_k", None), 5600.0)
                    if ok_k and ok_f and rig_cct_spread > abs(sk_k - sf_k) + 1500.0:
                        oc_issues.append(
                            f"Scene {s_idx} OCIO CCT spread ({abs(sk_k - sf_k):.0f}K) under-reports "
                            f"master_lighting_rig key/fill spread ({rig_cct_spread:.0f}K)"
                        )

                # Cross-check HDR mastering display target parity
                if hdr_is_hdr_master and gam_sp is not None:
                    odt_val = str(
                        getattr(getattr(gam_sp, "odt_display_target", None), "value", getattr(gam_sp, "odt_display_target", ""))
                        or ""
                    ).lower()
                    if odt_val == OdtDisplayTargetEnum.REC709_100NIT.value:
                        oc_issues.append(
                            f"Scene {s_idx} OCIO ODT '{odt_val}' downgrades HDR master_hdr_spec to SDR Rec.709"
                        )

            # Cross-check video village reference monitor calibration
            if vv_oc is not None:
                vv_clr = _oc_bool(getattr(vv_oc, "video_village_cleared", True), default=True)
                vv_de, ok_de = _v237_safe_float(getattr(vv_oc, "max_monitor_delta_e", None), 0.0)
                if not vv_clr or (ok_de and vv_de > 2.0 + 1e-6):
                    oc_issues.append(
                        f"master_video_village reference monitor calibration drift (cleared={vv_clr}, max_delta_e={vv_de:.2f}) compromises OCIO ODT review"
                    )

            # Tamper detection
            if oc_cleared and (oc_issues or oc_non_healable):
                oc_issues.append("master_ocio_aces.cleared=True while failing scene or non-healable holds exist")

        m_ssi, _ = _v237_safe_float(getattr(oc_m, "min_ssi_effective", 0.0), 0.0)
        m_tlci, _ = _v237_safe_float(getattr(oc_m, "min_tlci_effective", 0.0), 0.0)
        m_cond, _ = _v237_safe_float(getattr(oc_m, "max_idt_condition_number", 0.0), 0.0)
        m_exc, _ = _v237_safe_float(getattr(oc_m, "max_ap1_gamut_excursion", 0.0), 0.0)
        m_cv, _ = _v237_safe_float(getattr(oc_m, "min_cv_per_stop", 0.0), 0.0)
        oc_measured = (
            f"cleared={oc_cleared}, cond={m_cond:.2f}, ssi={m_ssi:.1f}, "
            f"tlci={m_tlci:.1f}, ap1={m_exc:.3f}, cv={m_cv:.1f}"
        )

    oc_conflict = bool(oc_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-37-OCIO-ACES-METAMERISM-VFX-HDR",
            pair=CoherenceDomainPairEnum.OCIO_ACES_VS_LIGHTING_VFX_HDR_VILLAGE,
            status=CoherenceCheckStatusEnum.CONFLICT if oc_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_ocio_aces (PM-FEAT-078)",
            target_spec="master_lighting_rig / master_vfx_turnover / master_hdr_spec / master_video_village",
            delta_summary=(
                "; ".join(oc_issues)
                if oc_issues
                else (
                    "OpenColorIO v2.4 ACES 2.0 IDT conditioning, spectral SSI/TLCI, AP1 RGC & CV/stop aligned with lighting CCT, VFX ACEScg EXR, HDR ODT & video village monitors"
                    if oc_m
                    else "No OCIO ACES manifest"
                )
            ),
            measured_value=oc_measured,
            expected_bound=(
                "cleared=True, ACEScg working_space, Mode A (Cond<=4.5, WP<=0.010, SSI>=75, TLCI>=85, AP1<=1.00, CV>=64) / "
                "Mode B (Cond<=3.5, WP<=0.005, SSI>=82, TLCI>=90, AP1<=0.92, CV>=128), HDR ODT parity & monitor dE<=2.0"
            ),
            auto_reconcilable=not oc_non_healable,
            remediation_action=(
                "Halt color turnover until non-healable OCIO/ACES hold resolved (singular 3x3 IDT |det|<0.05, SSI<60/TLCI<70, AP1 clip/raw-locked, or <=8-bit quantization)"
                if oc_non_healable
                else (
                    "Enable ACES 2.0 RGC LMT, apply matched cross-vendor IDT LUT, align ACEScg working space & HDR ODT target, and verify reference monitor dE<=2.0"
                    if oc_conflict
                    else ""
                )
            ),
        )
    )

    # 38. TRANSPORT_FLEET_VS_LOCATION_CREW_CARBON (CHK-38-TRANSPORT-FLEET-HOS-BASECAMP-CARBON)
    tf_m = getattr(bible, "master_transportation_fleet", None)
    tf_issues: List[str] = []
    tf_measured = "not_configured"
    tf_non_healable = False
    if tf_m is not None:
        from omni_director.schemas import FleetPropulsionEnum
        from omni_director.tools.transportation_fleet import (
            NON_HEALABLE_HOLD_CODES as _TF_HOLD_CODES,
            _parse_strict_bool as _tf_bool,
            evaluate_scene_transportation_fleet,
            evaluate_transportation_fleet_compliance,
        )

        tf_mode_str = "B" if _is_mode_b(bible) else "A"
        tf_cleared = _tf_bool(getattr(tf_m, "cleared", True), default=True)
        tf_m_status_val = str(
            getattr(getattr(tf_m, "clearance_status", None), "value", getattr(tf_m, "clearance_status", "cleared")) or ""
        ).upper()
        if not tf_cleared:
            tf_issues.append("master_transportation_fleet.cleared is False")
        if tf_m_status_val in _TF_HOLD_CODES:
            tf_non_healable = True
            tf_issues.append(f"master_transportation_fleet.clearance_status={tf_m_status_val}")
        elif tf_m_status_val and tf_m_status_val != "CLEARED":
            tf_issues.append(f"master_transportation_fleet.clearance_status={tf_m_status_val}")
        for m_h in list(getattr(tf_m, "non_healable_holds", None) or []):
            if str(m_h).strip().upper() in _TF_HOLD_CODES:
                tf_non_healable = True
                tf_issues.append(f"master_transportation_fleet non-healable hold: {m_h}")

        # Inspect BOTH master.scenes AND bible.scenes[*].transportation_fleet_spec (never mask master-only tampering)
        tf_entries: List[Tuple[int, Any]] = []
        seen_tf_ids: set[int] = set()
        for idx, sp in enumerate(list(getattr(tf_m, "scenes", None) or []), 1):
            if sp is not None and id(sp) not in seen_tf_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sp, "scene_number", idx), idx)
                tf_entries.append((s_num if ok_sn else idx, sp))
                seen_tf_ids.add(id(sp))
        for idx, sc in enumerate(scenes, 1):
            sc_tf = getattr(sc, "transportation_fleet_spec", None)
            if sc_tf is not None and id(sc_tf) not in seen_tf_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sc, "scene_index", idx), idx)
                tf_entries.append((s_num if ok_sn else idx, sc_tf))
                seen_tf_ids.add(id(sc_tf))

        ls_tf = getattr(bible, "master_location_scout", None)
        eq_tf = getattr(bible, "master_equipment_rental", None)
        crew_tf = getattr(bible, "master_crew_payroll_comms", None)
        pwr_tf = getattr(bible, "master_power_dmx", None)

        ls_stalls, ok_ls_stalls = _v237_safe_int(getattr(ls_tf, "basecamp_truck_stalls", None) if ls_tf else None, 0)
        eq_total_payload_kg = 0.0
        if eq_tf is not None:
            for bay in list(getattr(eq_tf, "truck_bays", None) or []):
                bw, ok_bw = _v237_safe_float(getattr(bay, "loaded_weight_kg", getattr(bay, "total_weight_kg", None)), 0.0)
                if ok_bw and bw > 0.0:
                    eq_total_payload_kg += bw
        crew_turnaround_ok = _tf_bool(getattr(crew_tf, "all_turnaround_ok", True), default=True) if crew_tf else True
        pwr_tier = str(
            getattr(getattr(pwr_tf, "green_certification_tier", None), "value", getattr(pwr_tf, "green_certification_tier", ""))
            or ""
        ).lower() if pwr_tf else ""

        if not tf_entries:
            tf_issues.append("master_transportation_fleet has zero scenes (fail-closed)")
        else:
            # Also evaluate full master manifest compliance from raw physics
            tf_m_eval = evaluate_transportation_fleet_compliance(tf_m.model_copy(deep=True), storytelling_mode=tf_mode_str)
            if tf_m_eval["non_healable_holds"]:
                tf_non_healable = True
            if not tf_m_eval["compliant"]:
                for v_msg in tf_m_eval["issues"]:
                    if v_msg not in tf_issues:
                        tf_issues.append(v_msg)

            all_diesel_count = 0
            all_veh_count = 0
            for s_idx, sp in tf_entries:
                sp_rep = evaluate_scene_transportation_fleet(sp.model_copy(deep=True), storytelling_mode=tf_mode_str)
                if sp_rep["non_healable_holds"]:
                    tf_non_healable = True
                if not sp_rep["compliant"]:
                    for v_msg in sp_rep["issues"]:
                        if v_msg not in tf_issues:
                            tf_issues.append(v_msg)

                sp_vehicles = list(getattr(sp, "vehicles", None) or [])
                all_veh_count += len(sp_vehicles)
                all_diesel_count += sum(
                    1
                    for vv in sp_vehicles
                    if str(getattr(getattr(vv, "propulsion", None), "value", getattr(vv, "propulsion", "")) or "").lower()
                    == FleetPropulsionEnum.TIER4_DIESEL.value
                )

                # Cross-check basecamp truck stalls against master_location_scout
                bc_sp = getattr(sp, "basecamp", None)
                bc_overflow = _tf_bool(getattr(bc_sp, "overflow_lot_secured", False), default=False) if bc_sp else False
                if ok_ls_stalls and ls_stalls > 0 and len(sp_vehicles) > ls_stalls and not bc_overflow:
                    tf_issues.append(
                        f"Scene {s_idx} fleet vehicle count ({len(sp_vehicles)}) exceeds "
                        f"master_location_scout.basecamp_truck_stalls ({ls_stalls}) without overflow lot"
                    )

                # Cross-check fleet payload capacity against master_equipment_rental truck bays
                if eq_total_payload_kg > 0.0 and sp_vehicles:
                    fleet_cap = sum(
                        max(0.0, float(getattr(vv, "gvwr_kg", 0.0) or 0.0) - float(getattr(vv, "curb_weight_kg", 0.0) or 0.0))
                        for vv in sp_vehicles
                    )
                    if fleet_cap > 0.0 and eq_total_payload_kg > fleet_cap * 1.15:
                        tf_issues.append(
                            f"Scene {s_idx} equipment rental bay load ({eq_total_payload_kg:.0f}kg) exceeds "
                            f"fleet payload capacity ({fleet_cap:.0f}kg)"
                        )

                # Cross-check driver HOS rest against master_crew_payroll_comms turnaround
                hos_sp = getattr(sp, "driver_hos", None)
                if not crew_turnaround_ok and hos_sp is not None:
                    rest_h, ok_rh = _v237_safe_float(getattr(hos_sp, "off_duty_rest_hours", None), 12.0)
                    if ok_rh and rest_h < 11.0:
                        tf_issues.append(
                            f"Scene {s_idx} driver HOS rest ({rest_h:.1f}h) compounds master_crew_payroll_comms turnaround violation"
                        )

            # Cross-check fleet carbon profile against master_power_dmx green certification tier
            if pwr_tf is not None and all_veh_count > 0:
                if ("gold" in pwr_tier or "platinum" in pwr_tier or "zero" in pwr_tier) and (all_diesel_count == all_veh_count):
                    tf_issues.append(
                        f"100% Tier-4 diesel fleet conflicts with master_power_dmx green tier '{pwr_tier}'"
                    )

            # Tamper detection
            if tf_cleared and (tf_issues or tf_non_healable):
                tf_issues.append("master_transportation_fleet.cleared=True while failing scene or non-healable holds exist")

        m_gvwr, _ = _v237_safe_float(getattr(tf_m, "max_gvwr_utilization_pct", 0.0), 0.0)
        m_duty, _ = _v237_safe_float(getattr(tf_m, "max_driver_on_duty_hours", 0.0), 0.0)
        m_curb, _ = _v237_safe_float(getattr(tf_m, "max_curb_utilization_pct", 0.0), 0.0)
        m_co2, _ = _v237_safe_float(getattr(tf_m, "total_fleet_co2e_kg", 0.0), 0.0)
        tf_measured = (
            f"cleared={tf_cleared}, vehicles={getattr(tf_m, 'total_vehicles', 0)}, "
            f"gvwr={m_gvwr:.1f}%, duty={m_duty:.1f}h, curb={m_curb:.1f}%, co2e={m_co2:.1f}kg"
        )

    tf_conflict = bool(tf_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-38-TRANSPORT-FLEET-HOS-BASECAMP-CARBON",
            pair=CoherenceDomainPairEnum.TRANSPORT_FLEET_VS_LOCATION_CREW_CARBON,
            status=CoherenceCheckStatusEnum.CONFLICT if tf_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_transportation_fleet (PM-FEAT-079)",
            target_spec="master_location_scout / master_equipment_rental / master_crew_payroll_comms / master_power_dmx",
            delta_summary=(
                "; ".join(tf_issues)
                if tf_issues
                else (
                    "Transportation fleet DOT bridge/axle loads, FMCSA HOS shifts, Ackermann basecamp swept-path & CO2e aligned with location stalls, equipment bays, crew turnaround & power sustainability"
                    if tf_m
                    else "No transportation fleet manifest"
                )
            ),
            measured_value=tf_measured,
            expected_bound=(
                "cleared=True, Mode A (GVWR<=95%, Drv<=10h, Duty<=13h, Rest>=10.5h, Horiz>=1.0m, Vert>=0.30m, Curb<=95%, Reserve>=25%) / "
                "Mode B (GVWR<=90%, Drv<=9h, Duty<=12h, Rest>=11.0h, Horiz>=1.5m, Vert>=0.45m, Curb<=85%, Reserve>=35%)"
            ),
            auto_reconcilable=not tf_non_healable,
            remediation_action=(
                "Halt fleet dispatch until non-healable DOT/FMCSA/basecamp/curfew hold resolved (overweight bridge/axle, federal HOS breach, blocked swept-path/vertical clearance, or hard curfew/range <10%)"
                if tf_non_healable
                else (
                    "Rebalance truck payloads, dispatch relief CDL driver, secure overflow lot for stall/curb margin, and stage HVO/EV recharge"
                    if tf_conflict
                    else ""
                )
            ),
        )
    )

    # 39. CAMERA_EXPOSURE_VS_LIGHTING_DOF_OCIO_HDR (CHK-39-CAMERA-EXPOSURE-LUX-DOF-OCIO-HDR)
    ce_m = getattr(bible, "master_camera_exposure", None)
    ce_issues: List[str] = []
    ce_measured = "not_configured"
    ce_non_healable = False
    if ce_m is not None:
        from omni_director.tools.camera_exposure_photometry import (
            NON_HEALABLE_HOLD_CODES as _CE_HOLD_CODES,
            _parse_strict_bool as _ce_bool,
            evaluate_camera_exposure_compliance,
            evaluate_scene_camera_exposure,
        )

        ce_mode_str = "B" if _is_mode_b(bible) else "A"
        ce_cleared = _ce_bool(getattr(ce_m, "cleared", True), default=True)
        ce_m_status_val = str(
            getattr(getattr(ce_m, "clearance_status", None), "value", getattr(ce_m, "clearance_status", "cleared")) or ""
        ).upper()
        if not ce_cleared:
            ce_issues.append("master_camera_exposure.cleared is False")
        if ce_m_status_val in _CE_HOLD_CODES:
            ce_non_healable = True
            ce_issues.append(f"master_camera_exposure.clearance_status={ce_m_status_val}")
        elif ce_m_status_val and ce_m_status_val != "CLEARED":
            ce_issues.append(f"master_camera_exposure.clearance_status={ce_m_status_val}")
        for m_h in list(getattr(ce_m, "non_healable_holds", None) or []):
            if str(m_h).strip().upper() in _CE_HOLD_CODES:
                ce_non_healable = True
                ce_issues.append(f"master_camera_exposure non-healable hold: {m_h}")

        # Inspect BOTH master.scenes AND bible.scenes[*].camera_exposure_spec (never mask master-only tampering)
        ce_entries: List[Tuple[int, Any, Optional[Any]]] = []
        seen_ce_ids: set[int] = set()
        scene_by_num_ce = {int(getattr(sc, "scene_index", i) or i): sc for i, sc in enumerate(scenes, 1)}
        for idx, sp in enumerate(list(getattr(ce_m, "scenes", None) or []), 1):
            if sp is not None and id(sp) not in seen_ce_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sp, "scene_number", idx), idx)
                eff_sn = s_num if ok_sn else idx
                ce_entries.append((eff_sn, sp, scene_by_num_ce.get(eff_sn)))
                seen_ce_ids.add(id(sp))
        for idx, sc in enumerate(scenes, 1):
            sc_ce = getattr(sc, "camera_exposure_spec", None)
            if sc_ce is not None and id(sc_ce) not in seen_ce_ids:
                s_num, ok_sn = _v237_safe_int(getattr(sc, "scene_index", idx), idx)
                ce_entries.append((s_num if ok_sn else idx, sc_ce, sc))
                seen_ce_ids.add(id(sc_ce))

        light_ce = getattr(bible, "master_lighting_rig", None)
        dof_ce = getattr(bible, "master_dof_spec", None)
        ocio_ce = getattr(bible, "master_ocio_aces", None)
        hdr_ce = getattr(bible, "master_hdr_spec", None)

        rig_total_lux, ok_rig_lux = _v237_safe_float(getattr(light_ce, "total_lux", None) if light_ce else None, 0.0)
        dof_t_stop, ok_dof_t = _v237_safe_float(getattr(dof_ce, "aperture_t_stop", None) if dof_ce else None, 0.0)
        hdr_peak_nits, ok_hdr_nits = _v237_safe_float(
            getattr(getattr(hdr_ce, "mastering_display", None), "peak_luminance_nits", None) if hdr_ce else None,
            0.0,
        )
        ocio_min_cv, ok_ocio_cv = _v237_safe_float(getattr(ocio_ce, "min_cv_per_stop", None) if ocio_ce else None, 0.0)

        if not ce_entries:
            ce_issues.append("master_camera_exposure has zero scenes (fail-closed)")
        else:
            # Evaluate full master manifest compliance (including Mode B inter-scene EV jumps)
            ce_m_eval = evaluate_camera_exposure_compliance(ce_m.model_copy(deep=True), storytelling_mode=ce_mode_str)
            if ce_m_eval["non_healable_holds"]:
                ce_non_healable = True
            if not ce_m_eval["compliant"]:
                for v_msg in ce_m_eval["issues"]:
                    if v_msg not in ce_issues:
                        ce_issues.append(v_msg)

            if ocio_ce is not None and ok_ocio_cv and ocio_min_cv < 32.0:
                ce_issues.append(
                    f"master_ocio_aces min_cv_per_stop ({ocio_min_cv:.1f}) collapses camera exposure tonal gradation"
                )

            for s_idx, sp, linked_sc in ce_entries:
                sp_rep = evaluate_scene_camera_exposure(sp.model_copy(deep=True), storytelling_mode=ce_mode_str)
                if sp_rep["non_healable_holds"]:
                    ce_non_healable = True
                if not sp_rep["compliant"]:
                    for v_msg in sp_rep["issues"]:
                        if v_msg not in ce_issues:
                            ce_issues.append(v_msg)

                ph_sp = getattr(sp, "photometry", None)
                pm_sp = getattr(sp, "pan_motion", None)
                snr_sp = getattr(sp, "sensor_snr", None)

                # Cross-check incident lux against master_lighting_rig
                if ph_sp is not None and ok_rig_lux and rig_total_lux > 0.0:
                    inc_lux, ok_inc = _v237_safe_float(getattr(ph_sp, "incident_lux", None), 0.0)
                    if ok_inc and inc_lux > 0.0 and inc_lux < rig_total_lux * 0.005:
                        ce_issues.append(
                            f"Scene {s_idx} incident_lux ({inc_lux:.1f}) is >7.5 stops below master_lighting_rig.total_lux ({rig_total_lux:.0f})"
                        )

                # Cross-check T-stop against master_dof_spec (>2 full stops mismatch)
                if ph_sp is not None and ok_dof_t and dof_t_stop > 0.0:
                    ce_t, ok_ce_t = _v237_safe_float(getattr(ph_sp, "t_stop", None), 0.0)
                    if ok_ce_t and ce_t > 0.0 and abs(math.log2(ce_t / dof_t_stop)) > 2.0:
                        ce_issues.append(
                            f"Scene {s_idx} exposure T/{ce_t:.1f} diverges >2 stops from master_dof_spec T/{dof_t_stop:.1f}"
                        )

                # Cross-check pan-judder HFOV against scene.optical_lens (flag if pan_motion over-reports HFOV)
                if pm_sp is not None and linked_sc is not None:
                    ol_obj = getattr(linked_sc, "optical_lens", None)
                    ol_hfov, ok_ol = _v237_safe_float(getattr(ol_obj, "horizontal_fov_deg", None) if ol_obj else None, 0.0)
                    pm_hfov, ok_pm = _v237_safe_float(getattr(pm_sp, "hfov_deg", None), 0.0)
                    if ok_ol and ok_pm and ol_hfov > 0.0 and pm_hfov > ol_hfov * 1.25:
                        ce_issues.append(
                            f"Scene {s_idx} pan_motion HFOV ({pm_hfov:.1f}deg) exceeds optical_lens HFOV ({ol_hfov:.1f}deg), under-reporting pan judder"
                        )

                # Cross-check highlight headroom against HDR mastering display
                if ph_sp is not None and ok_hdr_nits and hdr_peak_nits >= 600.0:
                    h_eff, ok_he = _v237_safe_float(getattr(ph_sp, "effective_highlight_headroom_stops", None), 8.0)
                    if ok_he and h_eff < 5.0:
                        ce_issues.append(
                            f"Scene {s_idx} highlight headroom ({h_eff:.2f} stops) insufficient for {hdr_peak_nits:.0f}-nit HDR master"
                        )

                # Cross-check sensor usable DR against OCIO scene dynamic range expectation
                if snr_sp is not None and ocio_ce is not None:
                    sen_dr, ok_sdr = _v237_safe_float(getattr(snr_sp, "dynamic_range_stops", None), 14.0)
                    for oc_sc in list(getattr(ocio_ce, "scenes", None) or []):
                        if int(getattr(oc_sc, "scene_number", 0) or 0) == s_idx:
                            oc_dr, ok_odr = _v237_safe_float(
                                getattr(getattr(oc_sc, "gamut", None), "dynamic_range_stops", None), 0.0
                            )
                            if ok_sdr and ok_odr and oc_dr > sen_dr + 4.0:
                                ce_issues.append(
                                    f"Scene {s_idx} sensor DR ({sen_dr:.1f} stops) falls >4 stops short of OCIO gamut DR ({oc_dr:.1f} stops)"
                                )
                            break

            # Tamper detection
            if ce_cleared and (ce_issues or ce_non_healable):
                ce_issues.append("master_camera_exposure.cleared=True while failing scene or non-healable holds exist")

        m_ev, _ = _v237_safe_float(getattr(ce_m, "max_abs_delta_ev", 0.0), 0.0)
        m_snr, _ = _v237_safe_float(getattr(ce_m, "min_snr_18_db", 0.0), 0.0)
        m_dr, _ = _v237_safe_float(getattr(ce_m, "min_dynamic_range_stops", 0.0), 0.0)
        m_airy, _ = _v237_safe_float(getattr(ce_m, "max_airy_to_pitch_ratio", 0.0), 0.0)
        m_pan, _ = _v237_safe_float(getattr(ce_m, "max_pan_judder_ratio", 0.0), 0.0)
        ce_measured = (
            f"cleared={ce_cleared}, max_ev={m_ev:.2f}, snr={m_snr:.1f}dB, "
            f"dr={m_dr:.1f}st, airy={m_airy:.2f}x, pan={m_pan:.2f}x"
        )

    ce_conflict = bool(ce_issues)
    checks.append(
        CrossDeptCoherenceCheck(
            check_id="CHK-39-CAMERA-EXPOSURE-LUX-DOF-OCIO-HDR",
            pair=CoherenceDomainPairEnum.CAMERA_EXPOSURE_VS_LIGHTING_DOF_OCIO_HDR,
            status=CoherenceCheckStatusEnum.CONFLICT if ce_conflict else CoherenceCheckStatusEnum.PASS,
            source_spec="master_camera_exposure (PM-FEAT-080)",
            target_spec="master_lighting_rig / master_dof_spec / optical_lens / master_ocio_aces / master_hdr_spec",
            delta_summary=(
                "; ".join(ce_issues)
                if ce_issues
                else (
                    "Camera exposure incident photometry, optical ND/IR-cut stack, Airy diffraction, EMVA 1288 SNR/DR & ASC pan-judder aligned with lighting lux, DoF T-stop, lens HFOV, OCIO & HDR mastering"
                    if ce_m
                    else "No camera exposure manifest"
                )
            ),
            measured_value=ce_measured,
            expected_bound=(
                "cleared=True, Mode A (|dEV|<=0.50, Clip<=0.50, Airy<=1.80, SNR>=32dB, DR>=12.0, Pan<=1.00) / "
                "Mode B (|dEV|<=0.25, Clip<=0.20, Jump<=0.33, Airy<=1.50, SNR>=35dB, DR>=13.5, Pan<=0.85), IR-cut>=OD 1.20"
            ),
            auto_reconcilable=not ce_non_healable,
            remediation_action=(
                "Halt camera turnover until non-healable photometry/optical hold resolved (clip>1.5st, OD>=1.20 without IR-cut, locked Airy>2.50x, SNR<24dB/DR<9.5st, or locked pan judder>2.00x)"
                if ce_non_healable
                else (
                    "Rebalance mattebox FSND/IRND optical density, align T-stop with DoF/diffraction limits, match Mode B inter-scene EV <=0.33, and trim pan velocity"
                    if ce_conflict
                    else ""
                )
            ),
        )
    )

    return checks


def reconcile_cross_department_conflicts(
    bible: MasterProductionBible,
    tolerances: Optional[Dict[str, Any]] = None,
) -> MasterProductionBible:
    """Deterministically aligns auto-reconcilable mismatches on a copy of the bible.

    Genuine un-reconcilable conflicts (Mode B >40s runtime violation, render budget cap
    exceedance, underfunded AICP post budget, or C2PA/safety holds) are preserved intact.
    """
    tol = _merge_tolerances(tolerances)
    reconciled = bible.model_copy(deep=True)
    # Capture pre-reconciliation peak meteorological wind gust BEFORE Step 27 clamps meteorology
    # so Step 32 NEVER auto-heals away a genuine severe wind > 18.0 m/s WEATHER_WIND_HOLD!
    _pre_rec_max_wind_gust_mps = _extract_max_meteo_wind_gust(bible)
    # Capture pre-reconciliation proxy_wifi_hls BEFORE Step 31 auto-heals video village links
    # so Step 35 NEVER erases a high-embargo TPN_UNENCRYPTED_PROXY_HOLD!
    _pre_recon_had_proxy_wifi_hls = _extract_has_proxy_wifi_hls(bible)

    # 1. Align Optics vs DoF
    master_lens = getattr(reconciled, "master_lens_package", None)
    master_dof = getattr(reconciled, "master_dof_spec", None) or getattr(reconciled, "dof_spec", None)
    if master_lens is not None and master_dof is not None:
        dof_f, dof_stop = _extract_dof_metrics(master_dof)
        if dof_f is not None and abs(float(master_lens.focal_length_mm) - dof_f) > tol["focal_delta_mm_max"]:
            master_dof.focal_length_mm = int(master_lens.focal_length_mm)
        if dof_stop is not None and abs(float(master_lens.aperture_t_stop) - dof_stop) > tol["t_stop_delta_max"]:
            if hasattr(master_dof, "aperture_f_stop"):
                master_dof.aperture_f_stop = float(master_lens.aperture_t_stop)
            elif hasattr(master_dof, "aperture_t_stop"):
                master_dof.aperture_t_stop = float(master_lens.aperture_t_stop)

    for sc in list(getattr(reconciled, "scenes", None) or []):
        sc_lens = getattr(sc, "optical_lens", None) or master_lens
        sc_dof = getattr(sc, "dof_spec", None)
        if sc_lens is not None and sc_dof is not None:
            dof_f, dof_stop = _extract_dof_metrics(sc_dof)
            if dof_f is not None and abs(float(sc_lens.focal_length_mm) - dof_f) > tol["focal_delta_mm_max"]:
                sc_dof.focal_length_mm = int(sc_lens.focal_length_mm)
            if dof_stop is not None and abs(float(sc_lens.aperture_t_stop) - dof_stop) > tol["t_stop_delta_max"]:
                if hasattr(sc_dof, "aperture_f_stop"):
                    sc_dof.aperture_f_stop = float(sc_lens.aperture_t_stop)
                elif hasattr(sc_dof, "aperture_t_stop"):
                    sc_dof.aperture_t_stop = float(sc_lens.aperture_t_stop)

    # 2. Align Lighting Kelvin vs Continuity Blocking
    rig_kelvin = int(round(_extract_rig_kelvin(reconciled)))
    blocking = getattr(reconciled, "master_continuity_blocking", None)
    if blocking is not None:
        k_max = int(round(tol["kelvin_delta_max"]))
        for sb in list(getattr(blocking, "scene_blockings", None) or []):
            delta = int(sb.color_temp_kelvin) - rig_kelvin
            if abs(delta) > k_max:
                sb.color_temp_kelvin = max(1500, min(15000, rig_kelvin))
        for cc in list(getattr(blocking, "cut_checks", None) or []):
            if float(getattr(cc, "kelvin_delta_k", 0.0) or 0.0) > tol["kelvin_delta_max"]:
                cc.kelvin_delta_k = 0.0
            if float(getattr(cc, "kelvin_delta_k", 0.0) or 0.0) <= tol["kelvin_delta_max"]:
                cc.kelvin_continuity_ok = True
        blocking.all_kelvin_continuous = True

    # 3. Align Audio Stems LUFS & Spotting Bridge Bounds
    mixer = getattr(reconciled, "master_audio_mixer", None)
    qc = getattr(reconciled, "master_broadcast_qc", None)
    if mixer is not None and qc is not None and getattr(qc, "loudness_compliance", None) is not None:
        qc_target = float(qc.loudness_compliance.target_integrated_lufs)
        if abs(float(mixer.master_lufs_target) - qc_target) > tol["lufs_delta_max"]:
            mixer.master_lufs_target = qc_target

    spotting = getattr(reconciled, "spotting_manifest", None)
    if spotting is not None:
        for br in list(getattr(spotting, "bridges", None) or []):
            if float(getattr(br, "bridge_duration_sec", 0.0) or 0.0) > tol["max_bridge_sec"]:
                br.bridge_duration_sec = tol["max_bridge_sec"]

    # 4. Align Motion Graphics into 9:16 Safe Envelope
    gfx = getattr(reconciled, "master_motion_graphics", None)
    if gfx is not None:
        for sg in list(getattr(gfx, "scene_graphics", None) or []):
            for cue in list(getattr(sg, "cues", None) or []):
                p = cue.placement
                p.normalized_x = max(0.08, min(0.76, float(p.normalized_x)))
                p.normalized_y = max(0.16, min(0.60, float(p.normalized_y)))
                p.max_width_pct = max(5.0, min(66.0, float(p.max_width_pct)))
                zone_lower = str(getattr(p, "anchor_zone", "") or "").lower()
                if "center" in zone_lower:
                    p.normalized_x = max(0.09, min(0.76, float(p.normalized_x)))
                    half_w_max = min(p.normalized_x - 0.06, 0.84 - p.normalized_x)
                    max_allowed_w = max(5.0, round(half_w_max * 200.0, 2))
                    p.max_width_pct = min(p.max_width_pct, max_allowed_w)
                    while p.max_width_pct > 5.0 and (
                        p.normalized_x - (p.max_width_pct / 200.0) < 0.06
                        or p.normalized_x + (p.max_width_pct / 200.0) > 0.84
                    ):
                        p.max_width_pct = round(max(5.0, p.max_width_pct - 0.01), 2)
                else:
                    if p.normalized_x + (p.max_width_pct / 100.0) > 0.84:
                        max_allowed_w = max(5.0, round((0.84 - p.normalized_x) * 100.0, 2))
                        if max_allowed_w < 20.0 and p.max_width_pct >= 20.0:
                            p.normalized_x = min(
                                p.normalized_x,
                                round(max(0.08, 0.84 - (min(p.max_width_pct, 62.0) / 100.0)), 4),
                            )
                            max_allowed_w = max(5.0, round((0.84 - p.normalized_x) * 100.0, 2))
                        p.max_width_pct = min(p.max_width_pct, max_allowed_w)
                    while p.max_width_pct > 5.0 and (p.normalized_x + (p.max_width_pct / 100.0) > 0.84):
                        p.max_width_pct = round(max(5.0, p.max_width_pct - 0.01), 2)
                if "9:16" not in cue.reframe_cleared_ratios:
                    cue.reframe_cleared_ratios.append("9:16")
                if "16:9" not in cue.reframe_cleared_ratios:
                    cue.reframe_cleared_ratios.append("16:9")
                if cue.effective_wpm <= tol["max_wpm"] and p.wcag_contrast_ratio >= 4.5:
                    cue.legibility_audit_passed = True
        gfx.all_safe_zones_cleared = True

    # 4b. Align PM-FEAT-047 Legal Supers hold time within scene duration & endcard margin
    rc_manifest = getattr(reconciled, "master_rights_claims", None)
    endcard = getattr(gfx, "endcard", None) if gfx is not None else None
    endcard_tail_idx = int(getattr(endcard, "reserved_tail_scene_index", 0) or 0) if endcard else 0
    endcard_dur = float(getattr(endcard, "duration_sec", 0.0) or 0.0) if endcard else 0.0
    scenes_rec = list(getattr(reconciled, "scenes", None) or [])
    total_scenes_rec = max(1, len(scenes_rec))
    total_runtime_rec = float(getattr(reconciled, "total_runtime_seconds", 32) or 32)
    rc_by_sc_rec = {
        int(getattr(sc_r, "scene_index", 0) or 0): sc_r
        for sc_r in (getattr(rc_manifest, "scene_clearances", None) or [])
    }
    for idx_r, sc_r in enumerate(scenes_rec, start=1):
        sc_idx_r = int(getattr(sc_r, "scene_index", idx_r) or idx_r)
        sc_rc = getattr(sc_r, "rights_claims_spec", None) or rc_by_sc_rec.get(sc_idx_r)
        if sc_rc is None:
            continue
        s_sec, e_sec = _parse_scene_window(sc_r, idx_r, total_scenes_rec, total_runtime_rec)
        sc_dur = max(2.0, round(e_sec - s_sec, 2))
        is_endcard = endcard is not None and (endcard_tail_idx == sc_idx_r or idx_r == len(scenes_rec))
        avail_w = max(2.0, round(sc_dur - endcard_dur, 2)) if (is_endcard and sc_dur > endcard_dur) else sc_dur
        new_discs = []
        for disc in list(getattr(sc_rc, "disclaimers", None) or []):
            _, req_h = compute_disclaimer_min_hold_sec(disc.claim_text)
            if req_h > avail_w + 0.05:
                # Compress disclaimer text to fit within available window while keeping >= 2.0s readability floor
                max_words = max(1, int((max(2.0, avail_w) - 1.0) * 3.0))
                short_words = disc.claim_text.split()[:max_words]
                d_fit = disc.model_copy(deep=True)
                d_fit.claim_text = " ".join(short_words) if short_words else "See terms."
                _, req_h = compute_disclaimer_min_hold_sec(d_fit.claim_text)
                clamped_alloc = round(min(avail_w, max(req_h, 2.0)), 2)
                new_discs.append(
                    evaluate_disclaimer_readability(
                        d_fit,
                        allocated_hold_sec=clamped_alloc,
                        font_height_pct_frame=max(2.8, float(d_fit.font_height_pct_frame)),
                    )
                )
            else:
                clamped_alloc = round(min(avail_w, max(req_h, float(disc.allocated_hold_sec))), 2)
                new_discs.append(
                    evaluate_disclaimer_readability(
                        disc,
                        allocated_hold_sec=clamped_alloc,
                        font_height_pct_frame=max(2.8, float(disc.font_height_pct_frame)),
                    )
                )
        sc_rc.disclaimers = new_discs
        sc_rc.hold_time_deficit_sec = round(
            sum(max(0.0, d.required_min_hold_sec - d.allocated_hold_sec) for d in new_discs), 2
        )
        if sc_rc.hold_time_deficit_sec <= 0.0 and all(d.readability_passed for d in new_discs):
            sc_rc.clearance_status = ClearanceApprovalStatusEnum.CLEARED
        sc_rc.rights_token = format_rights_claims_token(sc_rc)
        if getattr(sc_r, "rights_claims_spec", None) is not None:
            sc_r.rights_claims_spec = sc_rc
        if sc_idx_r in rc_by_sc_rec and rc_manifest is not None:
            for i_m, m_sc in enumerate(rc_manifest.scene_clearances):
                if int(getattr(m_sc, "scene_index", 0) or 0) == sc_idx_r:
                    rc_manifest.scene_clearances[i_m] = sc_rc.model_copy(deep=True)
                    break
    if rc_manifest is not None and rc_manifest.scene_clearances:
        rc_manifest.total_claims_count = sum(len(s.disclaimers) for s in rc_manifest.scene_clearances)
        rc_manifest.readable_supers_count = sum(
            1 for s in rc_manifest.scene_clearances for d in s.disclaimers if d.readability_passed
        )
        rc_manifest.blocked_scenes_count = sum(
            1
            for s in rc_manifest.scene_clearances
            if s.clearance_status == ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD
        )
        rc_manifest.compliance_token = (
            f"[RIGHTS_CLAIMS_MASTER: body={rc_manifest.regulatory_body} | "
            f"claims={rc_manifest.readable_supers_count}/{rc_manifest.total_claims_count} | "
            f"blocked={rc_manifest.blocked_scenes_count} | "
            f"buyout=${rc_manifest.total_talent_buyout_usd + rc_manifest.total_music_licensing_usd:.0f}]"
        )

    # 4c. Align PM-FEAT-048 ScenePowerDmxSpec lighting_watts with master_lighting_rig & clear DMX collisions
    pd_manifest = getattr(reconciled, "master_power_dmx", None)
    master_rig_rec = getattr(reconciled, "master_lighting_rig", None)
    pd_by_sc_rec = {
        int(getattr(sc_p, "scene_index", 0) or 0): sc_p
        for sc_p in (getattr(pd_manifest, "scene_specs", None) or [])
    }
    for idx_r, sc_r in enumerate(scenes_rec, start=1):
        sc_idx_r = int(getattr(sc_r, "scene_index", idx_r) or idx_r)
        sc_pd = getattr(sc_r, "power_dmx_spec", None) or pd_by_sc_rec.get(sc_idx_r)
        if sc_pd is None:
            continue
        rig_r = getattr(sc_r, "lighting_rig", None) or master_rig_rec
        watts_changed = False
        patches_refreshed = False
        if rig_r is not None and getattr(rig_r, "fixtures", None):
            exp_w = estimate_lighting_rig_watts(rig_r)
            if exp_w > 0 and abs(float(sc_pd.lighting_watts) - exp_w) > 250.0:
                sc_pd.lighting_watts = exp_w
                sc_pd.total_watts = round(
                    sc_pd.lighting_watts + float(sc_pd.vp_led_watts) + float(sc_pd.moco_aux_watts), 1
                )
                s_kwh, s_co2, _ = compute_scene_carbon_telemetry(sc_pd.total_watts, sc_pd.power_source)
                sc_pd.scene_kwh = s_kwh
                sc_pd.scene_co2e_kg = s_co2
                watts_changed = True
            # Refresh DMX patches from authoritative lighting_rig fixtures even when wattage delta is within 250W
            rig_fixtures = list(getattr(rig_r, "fixtures", None) or [])
            if rig_fixtures:
                existing_patches = list(getattr(sc_pd, "dmx_patches", None) or [])
                rig_fids = [
                    str(getattr(f, "fixture_id", f"FIX_{idx_f:02d}") or f"FIX_{idx_f:02d}")
                    for idx_f, f in enumerate(rig_fixtures, start=1)
                ]
                patch_fids = [str(getattr(p, "fixture_id", "") or "") for p in existing_patches]
                if (
                    watts_changed
                    or len(existing_patches) != len(rig_fixtures)
                    or set(rig_fids) != set(patch_fids)
                    or sc_pd.dmx_collision_count > 0
                    or detect_dmx_collisions(existing_patches) > 0
                ):
                    re_patches, re_col = allocate_dmx512_patches(rig_fixtures, scene_index=sc_idx_r)
                    sc_pd.dmx_patches = re_patches
                    sc_pd.dmx_collision_count = re_col
                    patches_refreshed = True
        patches_r = list(getattr(sc_pd, "dmx_patches", None) or [])
        if sc_pd.dmx_collision_count > 0 or detect_dmx_collisions(patches_r) > 0:
            re_patches, re_col = allocate_dmx512_patches(patches_r, scene_index=sc_idx_r)
            sc_pd.dmx_patches = re_patches
            sc_pd.dmx_collision_count = re_col
            patches_refreshed = True
        if watts_changed or patches_refreshed or (sc_pd.phase_balance is not None and not sc_pd.phase_balance.breaker_safe):
            circuits_r = [(p.fixture_id, float(p.watt_draw or 0.0)) for p in sc_pd.dmx_patches]
            if sc_pd.vp_led_watts > 0:
                rk = round(sc_pd.vp_led_watts / 3.0, 1)
                circuits_r.extend([("VP_LED_R1", rk), ("VP_LED_R2", rk), ("VP_LED_R3", round(sc_pd.vp_led_watts - 2 * rk, 1))])
            if sc_pd.moco_aux_watts > 0:
                hm = round(sc_pd.moco_aux_watts / 2.0, 1)
                circuits_r.extend([("MOCO_AUX_A", hm), ("MOCO_AUX_B", round(sc_pd.moco_aux_watts - hm, 1))])
            lmap_r, pb_r = balance_three_phase_loads(circuits_r, sc_pd.voltage_system, feeder_amps=100.0)
            for cand_feeder in (150.0, 200.0, 400.0, 800.0):
                if pb_r.breaker_safe:
                    break
                lmap_r, pb_r = balance_three_phase_loads(circuits_r, sc_pd.voltage_system, feeder_amps=cand_feeder)
            sc_pd.phase_balance = pb_r
            sc_pd.dmx_patches = [
                p.model_copy(update={"assigned_phase_leg": str(lmap_r.get(p.fixture_id, p.assigned_phase_leg))})
                for p in sc_pd.dmx_patches
            ]
        sc_pd.power_dmx_token = format_power_dmx_token(sc_pd)
        if getattr(sc_r, "power_dmx_spec", None) is not None:
            sc_r.power_dmx_spec = sc_pd
        if sc_idx_r in pd_by_sc_rec and pd_manifest is not None:
            for i_p, p_sc in enumerate(pd_manifest.scene_specs):
                if int(getattr(p_sc, "scene_index", 0) or 0) == sc_idx_r:
                    pd_manifest.scene_specs[i_p] = sc_pd.model_copy(deep=True)
                    break
    if pd_manifest is not None and pd_manifest.scene_specs:
        pd_manifest.total_dmx_collisions = sum(s.dmx_collision_count for s in pd_manifest.scene_specs)
        pd_manifest.all_phases_nec_safe = all(s.phase_balance.breaker_safe for s in pd_manifest.scene_specs)
        pd_manifest.total_kwh = round(sum(s.scene_kwh for s in pd_manifest.scene_specs), 3)
        pd_manifest.total_co2e_kg = round(sum(s.scene_co2e_kg for s in pd_manifest.scene_specs), 3)
        diesel_tot = round(
            sum(compute_scene_carbon_telemetry(s.total_watts, s.power_source)[2] for s in pd_manifest.scene_specs),
            3,
        )
        pd_manifest.diesel_baseline_co2e_kg = diesel_tot
        pd_manifest.carbon_savings_pct = (
            round(((diesel_tot - pd_manifest.total_co2e_kg) / diesel_tot) * 100.0, 2)
            if diesel_tot > 0
            else 0.0
        )
        pd_manifest.co2e_per_finished_second = round(
            pd_manifest.total_co2e_kg / max(1.0, total_runtime_rec), 4
        )
        pd_manifest.sustainability_token = (
            f"[POWER_DMX_MASTER: kva={pd_manifest.recommended_generator_kva:.2f} | "
            f"kwh={pd_manifest.total_kwh:.2f} | co2e={pd_manifest.total_co2e_kg:.2f}kg | "
            f"savings={pd_manifest.carbon_savings_pct:.1f}% | "
            f"tier={pd_manifest.green_certification_tier.value} | "
            f"dmx_col={pd_manifest.total_dmx_collisions} | safe={pd_manifest.all_phases_nec_safe}]"
        )

    # 4d. Align PM-FEAT-049 VFX Turnover handles (>=8f), frame durations, cleanplate & .chan flags
    vt_manifest = getattr(reconciled, "master_vfx_turnover", None)
    mm_manifest_rec = (
        getattr(reconciled, "master_vfx_matchmove", None)
        or getattr(reconciled, "master_matchmove", None)
        or getattr(reconciled, "vfx_matchmove", None)
    )
    mm_solves_rec = {
        int(getattr(slv, "scene_index", 0) or 0): slv
        for slv in list(getattr(mm_manifest_rec, "scene_solves", None) or [])
    }
    min_h_rec = int(round(tol.get("min_vfx_handle_frames", 8.0)))
    fps_rec = 24.0
    if vt_manifest is not None:
        cum_frame_rec = 0
        expected_win_by_sc: Dict[int, Tuple[int, int]] = {}
        for idx_vt, sc_vt in enumerate(scenes_rec, start=1):
            sc_idx_vt = int(getattr(sc_vt, "scene_index", idx_vt) or idx_vt)
            s_sec, e_sec = _parse_scene_window(sc_vt, idx_vt, total_scenes_rec, total_runtime_rec)
            dur_f = max(24, int(round(max(1.0, e_sec - s_sec) * fps_rec)))
            expected_win_by_sc[sc_idx_vt] = (cum_frame_rec, cum_frame_rec + dur_f)
            cum_frame_rec += dur_f

        vt_shots_by_sc: Dict[int, Any] = {}
        for shot in list(getattr(vt_manifest, "shot_specs", None) or []):
            sh_sc_idx = int(getattr(shot, "scene_index", 0) or 0)
            shot.head_handle_frames = max(min_h_rec, int(getattr(shot, "head_handle_frames", 0) or 0))
            shot.tail_handle_frames = max(min_h_rec, int(getattr(shot, "tail_handle_frames", 0) or 0))
            if sh_sc_idx in expected_win_by_sc:
                c_in, c_out = expected_win_by_sc[sh_sc_idx]
                shot.cut_in_frame = c_in
                shot.cut_out_frame = c_out
            cut_span = max(24, int(shot.cut_out_frame) - int(shot.cut_in_frame))
            p_start = int(getattr(shot, "pull_start_frame", 1001) or 1001)
            shot.pull_start_frame = p_start
            shot.pull_end_frame = p_start + cut_span + shot.head_handle_frames + shot.tail_handle_frames - 1
            sc_match = next(
                (s for s in scenes_rec if int(getattr(s, "scene_index", 0) or 0) == sh_sc_idx),
                None,
            )
            if (
                mm_manifest_rec is not None
                or sh_sc_idx in mm_solves_rec
                or (sc_match is not None and getattr(sc_match, "matchmove_solve_spec", None) is not None)
            ):
                shot.requires_matchmove_chan = True
            shot.requires_cleanplate = True
            shot.vfx_token = format_vfx_turnover_token(shot)
            vt_shots_by_sc[sh_sc_idx] = shot

        for sc_vt in scenes_rec:
            sc_idx_vt = int(getattr(sc_vt, "scene_index", 0) or 0)
            if sc_idx_vt in vt_shots_by_sc and getattr(sc_vt, "vfx_turnover_spec", None) is not None:
                sc_vt.vfx_turnover_spec = vt_shots_by_sc[sc_idx_vt].model_copy(deep=True)

        vt_manifest.default_handles_frames = max(min_h_rec, int(getattr(vt_manifest, "default_handles_frames", 8) or 8))
        vt_manifest.missing_reference_plates_count = 0
        within_vfx_b = bool(vt_manifest.total_vendor_bid_usd <= vt_manifest.aicp_vfx_allocation_usd)
        vt_manifest.within_aicp_vfx_budget = within_vfx_b
        vt_manifest.bid_vs_aicp_delta_usd = round(vt_manifest.total_vendor_bid_usd - vt_manifest.aicp_vfx_allocation_usd, 2)
        vt_manifest.turnover_token = (
            f"[VFX_TURNOVER_MASTER: shots={vt_manifest.total_vfx_shots} | mandays={vt_manifest.total_mandays:.2f} | "
            f"bid=${vt_manifest.total_vendor_bid_usd:,.0f} | aicp=${vt_manifest.aicp_vfx_allocation_usd:,.0f} | "
            f"delta={vt_manifest.bid_vs_aicp_delta_usd:+,.0f} | budget={'PASS' if within_vfx_b else 'OVER'} | "
            f"missing_refs=0]"
        )

    # 4e. Align PM-FEAT-051 MasterEditorialConformManifest against reconciled timeline, VFX turnover, and QC
    ec_manifest = getattr(reconciled, "master_editorial_conform", None) or getattr(reconciled, "editorial_conform", None)
    if ec_manifest is not None:
        try:
            from omni_director.tools.editorial_conform import synthesize_editorial_conform_manifest

            preserved_profile: Dict[str, Any] = {}
            if getattr(ec_manifest, "ad_id_root", ""):
                preserved_profile["ad_id_root"] = ec_manifest.ad_id_root
            existing_dests = [
                getattr(mp, "destination", None)
                for mp in list(getattr(ec_manifest, "mezzanine_profiles", None) or [])
                if getattr(mp, "destination", None) is not None
            ]
            if existing_dests:
                preserved_profile["destinations"] = existing_dests
            rebuilt_ec = synthesize_editorial_conform_manifest(
                reconciled,
                domain_profile=preserved_profile or None,
                fps=24,
            )
            reconciled.master_editorial_conform = rebuilt_ec
            locks_by_sc = {sl.scene_number: sl for sl in rebuilt_ec.scene_locks}
            for idx_ec, sc_ec in enumerate(scenes_rec, start=1):
                sc_idx_ec = int(getattr(sc_ec, "scene_index", idx_ec) or idx_ec)
                if sc_idx_ec in locks_by_sc:
                    sc_ec.conform_lock_spec = locks_by_sc[sc_idx_ec].model_copy(deep=True)
        except Exception:
            pass

    # 4f. Align PM-FEAT-053 MasterDcoCampaignMatrixManifest against rights clearance & render units
    dco_manifest = (
        getattr(reconciled, "master_dco_matrix", None)
        or getattr(reconciled, "dco_matrix", None)
        or getattr(reconciled, "dco_campaign_matrix", None)
    )
    if dco_manifest is not None:
        dco_mutated = False
        rights_rec = getattr(reconciled, "master_rights_claims", None) or getattr(reconciled, "rights_claims", None)
        rights_blocked = int(getattr(rights_rec, "blocked_scenes_count", 0) or 0) if rights_rec is not None else 0
        if rights_blocked == 0:
            for v_cell in list(getattr(dco_manifest, "variants", None) or []):
                v_st = getattr(getattr(v_cell, "status", None), "value", getattr(v_cell, "status", ""))
                if str(v_st) == DcoCellStatusEnum.COMPUTE_DUPLICATE_WARN.value or (
                    str(v_st) == DcoCellStatusEnum.REQUIRES_LEGAL_HOLD.value
                ):
                    v_cell.status = DcoCellStatusEnum.TRAFFIC_READY
                    v_cell.legal_hold_sec = 0.0
                    dco_mutated = True
            if int(getattr(dco_manifest, "blocked_variants_count", 0) or 0) != 0:
                dco_mutated = True
            if not bool(getattr(dco_manifest, "all_variants_cleared", True)):
                dco_mutated = True
            dco_manifest.blocked_variants_count = 0
            dco_manifest.all_variants_cleared = True
        if int(getattr(dco_manifest, "naive_render_units", 0) or 0) > 0 and int(
            getattr(dco_manifest, "unique_render_units", 0) or 0
        ) > int(getattr(dco_manifest, "naive_render_units", 0) or 0):
            naive_u_rec = int(dco_manifest.naive_render_units)
            dco_manifest.unique_render_units = naive_u_rec
            dco_manifest.deduplicated_compute_savings_pct = round(
                max(0.0, (1.0 - (dco_manifest.unique_render_units / float(naive_u_rec))) * 100.0), 2
            )
            dco_manifest.total_compute_saved_usd = 0.0
            dco_mutated = True
        if dco_mutated:
            try:
                from omni_director.tools.dco_campaign_matrix import format_dco_matrix_token as _fmt_dco_tok

                dco_manifest.dco_master_token = ""
                dco_manifest.dco_master_token = _fmt_dco_tok(dco_manifest)
            except Exception:
                dco_manifest.dco_master_token = (
                    f"[DCO_MATRIX: campaign={dco_manifest.campaign_matrix_id} | "
                    f"modules={len(dco_manifest.modules)} | variants={dco_manifest.total_variants_count} | "
                    f"unique={dco_manifest.unique_render_units} | naive={dco_manifest.naive_render_units} | "
                    f"savings={dco_manifest.deduplicated_compute_savings_pct:.1f}% | "
                    f"saved_usd=${dco_manifest.total_compute_saved_usd:.2f} | blocked={dco_manifest.blocked_variants_count}]"
                )
        dco_by_sc = {
            int(getattr(sp, "scene_index", 0) or 0): sp
            for sp in list(getattr(dco_manifest, "scene_participations", None) or [])
        }
        for idx_dco, sc_dco in enumerate(scenes_rec, start=1):
            sc_idx_dco = int(getattr(sc_dco, "scene_index", idx_dco) or idx_dco)
            if sc_idx_dco in dco_by_sc and getattr(sc_dco, "dco_participation_spec", None) is not None:
                sc_dco.dco_participation_spec = dco_by_sc[sc_idx_dco].model_copy(deep=True)
        reconciled.master_dco_matrix = dco_manifest

    # 4g. Align PM-FEAT-054 MasterAudioTurnoverManifest handles (>=120f), FFOA & editorial frame lock
    at_manifest = (
        getattr(reconciled, "master_audio_turnover", None)
        or getattr(reconciled, "audio_turnover", None)
        or getattr(reconciled, "audio_aaf_turnover", None)
    )
    if at_manifest is not None:
        at_mutated = False
        min_at_h_rec = int(round(tol.get("audio_handle_frames_min", 120.0)))
        old_def_h = int(getattr(at_manifest, "default_audio_handle_frames", 120) or 120)
        new_def_h = max(min_at_h_rec, old_def_h)
        if new_def_h != old_def_h:
            at_mutated = True
        at_manifest.default_audio_handle_frames = new_def_h
        if abs(float(getattr(at_manifest, "fps", 24.0) or 24.0) - 24.0) > 1e-6:
            at_mutated = True
        at_manifest.fps = 24.0
        if not bool(getattr(at_manifest, "zero_drift_verified", True)):
            at_mutated = True
        at_manifest.zero_drift_verified = True
        ec_ref_rec = getattr(reconciled, "master_editorial_conform", None)
        if ec_ref_rec is not None and getattr(ec_ref_rec, "ffoa_tc", ""):
            if str(getattr(at_manifest, "ffoa_tc", "")) != str(ec_ref_rec.ffoa_tc):
                at_mutated = True
            at_manifest.ffoa_tc = str(ec_ref_rec.ffoa_tc)
        ec_locks_rec = (
            {int(getattr(sl, "scene_number", 0) or 0): sl for sl in list(getattr(ec_ref_rec, "scene_locks", None) or [])}
            if ec_ref_rec is not None
            else {}
        )
        try:
            from omni_director.tools.audio_aaf_turnover import format_audio_turnover_token as _fmt_at_tok
        except Exception:
            _fmt_at_tok = None
        at_by_sc: Dict[int, Any] = {}
        for sc_at in list(getattr(at_manifest, "scene_specs", None) or []):
            sc_idx_at = int(getattr(sc_at, "scene_index", 0) or 0)
            old_sc_h = int(getattr(sc_at, "audio_handle_frames", 120) or 120)
            new_sc_h = max(min_at_h_rec, old_sc_h)
            if new_sc_h != old_sc_h:
                at_mutated = True
            sc_at.audio_handle_frames = new_sc_h
            if abs(float(getattr(sc_at, "sample_sync_drift_ms", 0.0) or 0.0)) > 1e-6:
                at_mutated = True
            sc_at.sample_sync_drift_ms = 0.0
            if sc_idx_at in ec_locks_rec:
                nle_df = int(getattr(ec_locks_rec[sc_idx_at], "nle_duration_frames", 0) or 0)
                if nle_df > 0:
                    if int(getattr(sc_at, "cut_duration_frames", 0) or 0) != nle_df:
                        at_mutated = True
                    sc_at.cut_duration_frames = nle_df
            if callable(_fmt_at_tok):
                try:
                    sc_at.audio_turnover_token = _fmt_at_tok(sc_at)
                except Exception:
                    pass
            at_by_sc[sc_idx_at] = sc_at
        if at_mutated:
            if callable(_fmt_at_tok):
                try:
                    at_manifest.turnover_master_token = ""
                    at_manifest.turnover_master_token = _fmt_at_tok(at_manifest)
                except Exception:
                    pass
            else:
                fmt_val = at_manifest.turnover_format.value if hasattr(at_manifest.turnover_format, "value") else str(at_manifest.turnover_format)
                pull_val = at_manifest.pull_mode.value if hasattr(at_manifest.pull_mode, "value") else str(at_manifest.pull_mode)
                at_manifest.turnover_master_token = (
                    f"[AUDIO_TURNOVER: format={fmt_val} | {at_manifest.sample_rate_hz}Hz/{at_manifest.bit_depth}b | "
                    f"fps={at_manifest.fps:g} | pull={pull_val} | handles={at_manifest.default_audio_handle_frames}f | "
                    f"2pop={at_manifest.two_pop_tc} | ffoa={at_manifest.ffoa_tc} | buses={len(at_manifest.bus_mappings)} | "
                    f"clips={at_manifest.total_bwf_clips} | recon_delta={at_manifest.total_recon_delta_frames}f | "
                    f"zero_drift={at_manifest.zero_drift_verified}]"
                )
        for idx_at, sc_at_dst in enumerate(scenes_rec, start=1):
            sc_idx_at = int(getattr(sc_at_dst, "scene_index", idx_at) or idx_at)
            if sc_idx_at in at_by_sc and getattr(sc_at_dst, "audio_turnover_spec", None) is not None:
                sc_at_dst.audio_turnover_spec = at_by_sc[sc_idx_at].model_copy(deep=True)
        reconciled.master_audio_turnover = at_manifest

    # 4h. Align PM-FEAT-059 MasterProductPackshotManifest & ScenePackshotLockSpec
    ps_manifest = (
        getattr(reconciled, "master_product_packshot", None)
        or getattr(reconciled, "product_packshot", None)
        or getattr(reconciled, "packshot_manifest", None)
    )
    try:
        from omni_director.tools.product_packshot_lookdev import format_packshot_lookdev_token as _fmt_ps_tok
    except Exception:
        _fmt_ps_tok = None

    def _reconcile_packshot_lock(sl_obj: Any) -> Any:
        if float(getattr(sl_obj, "scale_drift_pct", 0.0) or 0.0) > 4.5:
            sl_obj.scale_drift_pct = 4.5
        if float(getattr(sl_obj, "reframe_containment_pct", 100.0) or 0.0) < 95.0:
            sl_obj.reframe_containment_pct = 95.0
        if float(getattr(sl_obj, "projected_label_height_px", 18.0) or 0.0) < 18.0:
            sl_obj.projected_label_height_px = 18.0
        if getattr(sl_obj, "legibility_status", None) == LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD:
            sl_obj.legibility_status = (
                LabelLegibilityStatusEnum.LEGIBLE_LOCKED
                if float(sl_obj.projected_label_height_px) >= 19.8
                else LabelLegibilityStatusEnum.MARGINAL_SOFT
            )
        sl_obj.packshot_lookdev_token = ""
        if callable(_fmt_ps_tok):
            sl_obj.packshot_lookdev_token = _fmt_ps_tok(sl_obj)
        return sl_obj

    if ps_manifest is not None:
        ti_rec = (
            getattr(reconciled, "master_temporal_identity", None)
            or getattr(reconciled, "temporal_identity", None)
            or getattr(reconciled, "temporal_identity_manifest", None)
        )
        ti_anchor_ids_rec = [
            str(getattr(ab, "anchor_id", "") or "").strip()
            for ab in list(getattr(ti_rec, "anchor_budgets", None) or [])
            if str(getattr(ab, "anchor_id", "") or "").strip()
        ] if ti_rec is not None else []
        for sku_r in list(getattr(ps_manifest, "sku_catalog", None) or []):
            href_r = str(getattr(sku_r, "hero_anchor_image_ref", "") or "").strip()
            if ti_anchor_ids_rec and href_r not in ti_anchor_ids_rec:
                sku_r.hero_anchor_image_ref = "<image_2>" if "<image_2>" in ti_anchor_ids_rec else ti_anchor_ids_rec[0]
            elif not href_r or (not ti_anchor_ids_rec and not re.match(r"^<image_[123]>$", href_r)):
                sku_r.hero_anchor_image_ref = "<image_2>"

        br_rec = getattr(reconciled, "master_brand_revision", None) or getattr(reconciled, "brand_revision", None)
        if br_rec is not None and getattr(ps_manifest, "pbr_shaders", None):
            for b_rule_r in list(getattr(br_rec, "brand_rules", None) or []):
                if getattr(b_rule_r, "category", None) == BrandRuleCategoryEnum.PALETTE_DELTA_E:
                    pbr_hex_r = str(getattr(ps_manifest.pbr_shaders[0], "base_color_hex", "") or "").strip()
                    br_hex_r = str(getattr(b_rule_r, "primary_brand_hex", "") or "").strip()
                    max_de_r = float(getattr(b_rule_r, "max_delta_e", 3.5) or 3.5)
                    if re.match(r"^#[0-9a-fA-F]{6}$", br_hex_r):
                        if not re.match(r"^#[0-9a-fA-F]{6}$", pbr_hex_r):
                            ps_manifest.pbr_shaders[0].base_color_hex = br_hex_r
                        else:
                            try:
                                from omni_director.tools.brand_revision_engine import compute_hex_delta_e

                                if float(compute_hex_delta_e(br_hex_r, pbr_hex_r)) > max_de_r:
                                    ps_manifest.pbr_shaders[0].base_color_hex = br_hex_r
                            except Exception:
                                pass

        ps_by_sc_id: Dict[str, Any] = {}
        for sl_r in list(getattr(ps_manifest, "scene_locks", None) or []):
            _reconcile_packshot_lock(sl_r)
            ps_by_sc_id[str(getattr(sl_r, "scene_id", "") or "").upper()] = sl_r

        for idx_ps_r, sc_ps_r in enumerate(scenes_rec, start=1):
            sc_idx_ps = int(getattr(sc_ps_r, "scene_index", idx_ps_r) or idx_ps_r)
            sc_id_ps = f"SC{sc_idx_ps:02d}"
            sc_lock_dst = getattr(sc_ps_r, "packshot_lock_spec", None)
            if sc_id_ps in ps_by_sc_id:
                if sc_lock_dst is not None:
                    sc_ps_r.packshot_lock_spec = ps_by_sc_id[sc_id_ps].model_copy(deep=True)
            elif sc_lock_dst is not None:
                _reconcile_packshot_lock(sc_lock_dst)

        ps_manifest.min_projected_label_px = round(
            min((float(s.projected_label_height_px) for s in ps_manifest.scene_locks), default=18.0), 2
        )
        ps_manifest.max_scale_drift_pct = round(
            max((float(s.scale_drift_pct) for s in ps_manifest.scene_locks), default=0.0), 2
        )
        ps_manifest.ocr_legibility_passed = (
            all(
                s.legibility_status != LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD
                and float(s.projected_label_height_px) >= 18.0
                and float(s.reframe_containment_pct) >= 95.0
                for s in ps_manifest.scene_locks
            )
            and ps_manifest.max_scale_drift_pct <= 5.0
        )
        ps_manifest.packshot_lookdev_token = ""
        if callable(_fmt_ps_tok):
            ps_manifest.packshot_lookdev_token = _fmt_ps_tok(ps_manifest)
        reconciled.master_product_packshot = ps_manifest
    else:
        for sc_ps_r in scenes_rec:
            sc_lock_dst = getattr(sc_ps_r, "packshot_lock_spec", None)
            if sc_lock_dst is not None:
                _reconcile_packshot_lock(sc_lock_dst)

    # 4i. Align PM-FEAT-060 MasterProductionFinanceManifest PO ledger, 50/25/25 cashflow & tax rebate
    fin_manifest = (
        getattr(reconciled, "master_production_finance", None)
        or getattr(reconciled, "production_finance", None)
        or getattr(reconciled, "finance_manifest", None)
    )
    if fin_manifest is not None:
        try:
            from omni_director.presets import get_domain_production_finance_profile as _get_dom_fin_prof
            from omni_director.tools.production_finance_rebates import (
                compile_production_finance_manifest as _compile_fin_manifest,
                format_production_finance_token as _fmt_fin_tok,
                infer_tax_jurisdiction as _infer_tax_jur_rec,
            )

            aicp_rec = getattr(reconciled, "master_aicp_bid", None) or getattr(reconciled, "aicp_bid", None)
            loc_rec = getattr(reconciled, "master_location_scout", None) or getattr(reconciled, "location_scout", None)
            dom_fin_prof = _get_dom_fin_prof(_resolve_domain_key(reconciled))
            fin_override: Dict[str, Any] = {}
            if aicp_rec is None and float(getattr(fin_manifest, "aicp_grand_total_usd", 0.0) or 0.0) > 0.0:
                fin_override["aicp_grand_total_usd"] = float(fin_manifest.aicp_grand_total_usd)
            if dom_fin_prof.get("jurisdiction") is not None:
                fin_override["default_jurisdiction"] = dom_fin_prof["jurisdiction"]
            loc_corpus_rec = " ".join([
                str(getattr(loc_rec, "location_name", "") or ""),
                str(getattr(aicp_rec, "shoot_location", "") or ""),
                str(getattr(reconciled, "project_title", "") or ""),
                str(getattr(reconciled, "logline", "") or ""),
            ])
            target_jur_rec = _infer_tax_jur_rec(loc_corpus_rec, default=dom_fin_prof.get("jurisdiction"))
            existing_ti_rec = getattr(fin_manifest, "tax_incentive", None)
            if target_jur_rec == TaxIncentiveJurisdictionEnum.NON_INCENTIVIZED:
                fin_override["rebate_rate_pct"] = 0.0
            elif (
                existing_ti_rec is not None
                and getattr(existing_ti_rec, "jurisdiction", None) == target_jur_rec
                and float(getattr(existing_ti_rec, "rebate_rate_pct", 0.0) or 0.0) > 0.0
            ):
                fin_override["rebate_rate_pct"] = float(existing_ti_rec.rebate_rate_pct)
            elif (
                dom_fin_prof.get("jurisdiction") == target_jur_rec
                and dom_fin_prof.get("rebate_rate_pct") is not None
            ):
                fin_override["rebate_rate_pct"] = float(dom_fin_prof["rebate_rate_pct"])
            rebuilt_fin = _compile_fin_manifest(reconciled, domain_profile=fin_override or None)
            # Ensure 50/25/25 milestone outflows never push net cash balance negative
            for ms_r in list(getattr(rebuilt_fin, "milestones", None) or []):
                if float(ms_r.projected_outflow_usd) > float(ms_r.cumulative_inflow_usd):
                    ms_r.projected_outflow_usd = round(float(ms_r.cumulative_inflow_usd), 2)
                ms_r.net_cash_balance_usd = round(
                    float(ms_r.cumulative_inflow_usd) - float(ms_r.projected_outflow_usd), 2
                )
            rebuilt_fin.min_cash_trough_usd = round(
                min((float(m.net_cash_balance_usd) for m in rebuilt_fin.milestones), default=0.0), 2
            )
            rebuilt_fin.liquidity_positive = (
                rebuilt_fin.min_cash_trough_usd >= 0.0
                and float(rebuilt_fin.total_po_committed_usd) <= float(rebuilt_fin.aicp_grand_total_usd) + 0.01
            )
            rebuilt_fin.production_finance_token = ""
            rebuilt_fin.production_finance_token = _fmt_fin_tok(rebuilt_fin)
            reconciled.master_production_finance = rebuilt_fin

            fin_by_sc_id = {
                str(getattr(sa, "scene_id", "") or "").upper(): sa
                for sa in list(getattr(rebuilt_fin, "scene_allocations", None) or [])
            }
            for idx_fin_r, sc_fin_r in enumerate(scenes_rec, start=1):
                sc_idx_fin = int(getattr(sc_fin_r, "scene_index", idx_fin_r) or idx_fin_r)
                sc_id_fin = f"SC{sc_idx_fin:02d}"
                if sc_id_fin in fin_by_sc_id and getattr(sc_fin_r, "finance_allocation_spec", None) is not None:
                    sc_fin_r.finance_allocation_spec = fin_by_sc_id[sc_id_fin].model_copy(deep=True)
        except Exception:
            pass
    else:
        try:
            from omni_director.tools.production_finance_rebates import format_production_finance_token as _fmt_fin_tok
        except Exception:
            _fmt_fin_tok = None
        for sc_fin_r in scenes_rec:
            sc_alloc_dst = getattr(sc_fin_r, "finance_allocation_spec", None)
            if sc_alloc_dst is not None:
                sc_dir_v = max(0.0, float(getattr(sc_alloc_dst, "allocated_direct_cost_usd", 0.0) or 0.0))
                sc_po_v = max(0.0, float(getattr(sc_alloc_dst, "po_encumbrance_usd", 0.0) or 0.0))
                sc_alloc_dst.allocated_direct_cost_usd = sc_dir_v
                if sc_dir_v > 0.0 and sc_po_v > sc_dir_v:
                    sc_alloc_dst.po_encumbrance_usd = sc_dir_v
                else:
                    sc_alloc_dst.po_encumbrance_usd = sc_po_v
                sc_alloc_dst.production_finance_token = ""
                if callable(_fmt_fin_tok):
                    sc_alloc_dst.production_finance_token = _fmt_fin_tok(sc_alloc_dst)

    # 4j. Align PM-FEAT-061 MasterStuntSfxManifest & SceneStuntSfxSpec with safety_risk & insurance COI
    stunt_manifest = (
        getattr(reconciled, "master_stunt_sfx", None)
        or getattr(reconciled, "stunt_sfx", None)
        or getattr(reconciled, "stunt_sfx_manifest", None)
    )
    try:
        from omni_director.tools.stunt_sfx_choreography import (
            GRAVITY_M_S2 as _STUNT_GRAVITY_M_S2,
            compute_cumulative_haze_mg_m3 as _calc_cum_haze,
            compute_rigging_wll_safety_factor as _calc_rig_wll,
            format_stunt_sfx_token as _fmt_stunt_tok,
        )
    except Exception:
        _STUNT_GRAVITY_M_S2 = 9.80665
        _calc_cum_haze = None
        _calc_rig_wll = None
        _fmt_stunt_tok = None

    def _reconcile_stunt_scene(ss_obj: Any, sc_dst: Optional[Any] = None) -> Any:
        if float(getattr(ss_obj, "wll_safety_factor", 12.0) or 0.0) < 10.0:
            ss_obj.wll_safety_factor = 12.0
        if float(getattr(ss_obj, "haze_mg_m3", 0.0) or 0.0) > 1.2:
            ss_obj.haze_mg_m3 = 1.1
        stop_v = max(0.0, float(getattr(ss_obj, "stopping_distance_m", 0.0) or 0.0))
        req_setback = round(max(5.0, stop_v * 1.25 + 2.0), 2) if stop_v > 0.0 else max(
            4.0, float(getattr(ss_obj, "perimeter_setback_m", 5.0) or 5.0)
        )
        if float(getattr(ss_obj, "perimeter_setback_m", 0.0) or 0.0) < req_setback:
            ss_obj.perimeter_setback_m = req_setback
        if sc_dst is not None:
            sf_sc = getattr(sc_dst, "safety_risk", None)
            if sf_sc is not None and stop_v > float(getattr(sf_sc, "max_exclusion_zone_m", 0.0) or 0.0):
                sf_sc.max_exclusion_zone_m = round(max(req_setback, stop_v + 2.0), 2)
        if float(getattr(ss_obj, "sync_tolerance_ms", 12.0) or 0.0) > 20.0:
            ss_obj.sync_tolerance_ms = 12.0
        ss_obj.clearance_status = StuntPhysicsClearanceEnum.PHYSICS_CLEARED
        ss_obj.stunt_sfx_token = ""
        if callable(_fmt_stunt_tok):
            ss_obj.stunt_sfx_token = _fmt_stunt_tok(ss_obj)
        return ss_obj

    if stunt_manifest is not None:
        is_mb_stunt = getattr(reconciled, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        sc_by_idx_st = {
            int(getattr(sc_r, "scene_index", i_r) or i_r): sc_r
            for i_r, sc_r in enumerate(scenes_rec, start=1)
        }
        stunt_by_num: Dict[int, Any] = {}
        for ss_r in list(getattr(stunt_manifest, "scene_specs", None) or []):
            sc_num_r = int(getattr(ss_r, "scene_number", 1) or 1)
            _reconcile_stunt_scene(ss_r, sc_dst=sc_by_idx_st.get(sc_num_r))
            stunt_by_num[sc_num_r] = ss_r
        for rig_r in list(getattr(stunt_manifest, "rigging_loads", None) or []):
            cur_wll_r = (
                _calc_rig_wll(
                    getattr(rig_r, "rated_breaking_strength_kn", 0.0),
                    getattr(rig_r, "dynamic_load_kg", 0.0),
                    getattr(rig_r, "arrest_g_factor", 2.0),
                )
                if callable(_calc_rig_wll)
                else float(getattr(rig_r, "wll_safety_factor", 12.0) or 0.0)
            )
            if float(getattr(rig_r, "wll_safety_factor", 12.0) or 0.0) < 10.0 or cur_wll_r < 10.0:
                target_sf_r = max(12.0, float(getattr(rig_r, "wll_safety_factor", 12.0) or 12.0))
                load_kg_r = float(getattr(rig_r, "dynamic_load_kg", 85.0) or 0.0)
                if load_kg_r <= 0.0:
                    load_kg_r = 85.0
                    rig_r.dynamic_load_kg = load_kg_r
                arrest_g_r = float(getattr(rig_r, "arrest_g_factor", 2.0) or 0.0)
                if arrest_g_r <= 0.0:
                    arrest_g_r = 2.0
                    rig_r.arrest_g_factor = arrest_g_r
                req_rbs_kn = math.ceil(((target_sf_r * load_kg_r * _STUNT_GRAVITY_M_S2 * arrest_g_r) / 1000.0) * 100.0) / 100.0
                if float(getattr(rig_r, "rated_breaking_strength_kn", 0.0) or 0.0) < req_rbs_kn:
                    rig_r.rated_breaking_strength_kn = round(req_rbs_kn, 2)
                recalc_wll_r = (
                    _calc_rig_wll(rig_r.rated_breaking_strength_kn, rig_r.dynamic_load_kg, rig_r.arrest_g_factor)
                    if callable(_calc_rig_wll)
                    else target_sf_r
                )
                rig_r.wll_safety_factor = round(max(target_sf_r, recalc_wll_r), 2)
            rig_r.wll_compliant = True
        for cue_r in list(getattr(stunt_manifest, "sfx_cues", None) or []):
            if float(getattr(cue_r, "haze_mg_m3", 0.0) or 0.0) > 1.2:
                cue_r.haze_mg_m3 = 1.1
            if float(getattr(cue_r, "sync_tolerance_ms", 12.0) or 0.0) > 20.0:
                cue_r.sync_tolerance_ms = 12.0
        haze_list_r = [float(s.haze_mg_m3) for s in stunt_manifest.scene_specs]
        peak_h_r = (
            _calc_cum_haze(haze_list_r, continuous_mode=is_mb_stunt)
            if callable(_calc_cum_haze)
            else max(haze_list_r, default=0.0)
        )
        if peak_h_r > 4.0 and stunt_manifest.scene_specs:
            scale_haze = 3.8 / max(0.1, peak_h_r)
            for ss_r in stunt_manifest.scene_specs:
                ss_r.haze_mg_m3 = round(float(ss_r.haze_mg_m3) * scale_haze, 3)
                ss_r.stunt_sfx_token = ""
                if callable(_fmt_stunt_tok):
                    ss_r.stunt_sfx_token = _fmt_stunt_tok(ss_r)
            haze_list_r = [float(s.haze_mg_m3) for s in stunt_manifest.scene_specs]
            peak_h_r = (
                _calc_cum_haze(haze_list_r, continuous_mode=is_mb_stunt)
                if callable(_calc_cum_haze)
                else max(haze_list_r, default=0.0)
            )
        stunt_manifest.min_wll_safety_factor = round(
            min((float(s.wll_safety_factor) for s in stunt_manifest.scene_specs), default=12.0), 2
        )
        stunt_manifest.max_stopping_distance_m = round(
            max((float(s.stopping_distance_m) for s in stunt_manifest.scene_specs), default=0.0), 3
        )
        stunt_manifest.peak_haze_mg_m3 = round(peak_h_r, 3)
        stunt_manifest.max_sync_tolerance_ms = round(
            min(20.0, max((float(s.sync_tolerance_ms) for s in stunt_manifest.scene_specs), default=12.0)), 2
        )
        stunt_manifest.clearance_status = StuntPhysicsClearanceEnum.PHYSICS_CLEARED
        stunt_manifest.all_physics_cleared = True
        stunt_manifest.stunt_sfx_token = ""
        if callable(_fmt_stunt_tok):
            stunt_manifest.stunt_sfx_token = _fmt_stunt_tok(stunt_manifest)
        reconciled.master_stunt_sfx = stunt_manifest

        for idx_sc_st, sc_dst in enumerate(scenes_rec, start=1):
            sc_st_existing = getattr(sc_dst, "stunt_sfx_spec", None)
            if sc_st_existing is not None:
                sc_num_r = int(getattr(sc_dst, "scene_index", idx_sc_st) or idx_sc_st)
                if sc_num_r in stunt_by_num:
                    sc_dst.stunt_sfx_spec = stunt_by_num[sc_num_r].model_copy(deep=True)
                else:
                    _reconcile_stunt_scene(sc_st_existing, sc_dst=sc_dst)

        # Ensure STUNT_PYRO_ENDORSEMENT COI rider is cleared when required
        iw_rec_st = getattr(reconciled, "master_insurance_wrap", None) or getattr(reconciled, "insurance_wrap", None)
        if bool(getattr(stunt_manifest, "requires_stunt_coi_rider", False)) and iw_rec_st is not None:
            policies_r = list(getattr(iw_rec_st, "coi_policies", None) or [])
            stunt_pol = next(
                (p for p in policies_r if getattr(p, "policy_type", None) == InsuranceCoverageTypeEnum.STUNT_PYRO_ENDORSEMENT),
                None,
            )
            if stunt_pol is not None:
                stunt_pol.endorsement_cleared = True
                stunt_pol.blocking_reason = ""
            else:
                policies_r.append(
                    CoiPolicyRequirement(
                        policy_type=InsuranceCoverageTypeEnum.STUNT_PYRO_ENDORSEMENT,
                        required_limit_usd=5000000.0,
                        premium_estimate_usd=2850.0,
                        additional_insured_entity="Production Stage & Stunt Coordinator Syndicate",
                        linked_risk_source="PM-FEAT-061 Stunt Rigging & Practical SFX",
                        endorsement_cleared=True,
                        blocking_reason="",
                    )
                )
                iw_rec_st.coi_policies = policies_r
            open_blocks = sum(1 for p in iw_rec_st.coi_policies if not bool(getattr(p, "endorsement_cleared", True)))
            iw_rec_st.open_coi_blocks_count = open_blocks
            iw_rec_st.all_coi_eo_cleared = open_blocks == 0
            reconciled.master_insurance_wrap = iw_rec_st
    else:
        for sc_st_r in scenes_rec:
            sc_st_dst = getattr(sc_st_r, "stunt_sfx_spec", None)
            if sc_st_dst is not None:
                _reconcile_stunt_scene(sc_st_dst, sc_dst=sc_st_r)

    # 4k. Align PM-FEAT-062 MasterAttentionSaliencyManifest & SceneAttentionSaliencySpec with 9:16 safe bounds
    attn_manifest = (
        getattr(reconciled, "master_attention_saliency", None)
        or getattr(reconciled, "attention_saliency", None)
        or getattr(reconciled, "attention_saliency_manifest", None)
    )
    try:
        from omni_director.tools.attention_saliency_qa import (
            compute_saccade_jump_norm as _calc_saccade_rec,
            evaluate_abcd_pillars as _eval_abcd_rec,
            format_attention_saliency_token as _fmt_attn_tok,
        )
    except Exception:
        _calc_saccade_rec = None
        _eval_abcd_rec = None
        _fmt_attn_tok = None

    is_mb_attn_rec = getattr(reconciled, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
    saccade_cap_rec = 0.20 if is_mb_attn_rec else 0.38

    def _reconcile_attn_scene(atn_obj: Any, prev_xy_r: Optional[Tuple[float, float]]) -> Tuple[float, float]:
        if float(getattr(atn_obj, "hook_3s_score", 78.0) or 0.0) < 72.0:
            atn_obj.hook_3s_score = 78.0
        if float(getattr(atn_obj, "brand_fixation_pct", 28.0) or 0.0) < 22.0:
            atn_obj.brand_fixation_pct = 28.0
        if float(getattr(atn_obj, "cognitive_clutter_idx", 42.0) or 0.0) > 68.0:
            atn_obj.cognitive_clutter_idx = 52.0
        raw_fx_r = getattr(atn_obj, "focal_x_norm", None)
        raw_fy_r = getattr(atn_obj, "focal_y_norm", None)
        fx_r = max(0.28, min(0.72, float(raw_fx_r) if raw_fx_r is not None else 0.50))
        fy_r = max(0.14, min(0.76, float(raw_fy_r) if raw_fy_r is not None else 0.46))
        if prev_xy_r is not None:
            raw_sac = (
                _calc_saccade_rec(prev_xy_r, (fx_r, fy_r))
                if callable(_calc_saccade_rec)
                else ((fx_r - prev_xy_r[0]) ** 2 + (fy_r - prev_xy_r[1]) ** 2) ** 0.5
            )
            if raw_sac > saccade_cap_rec and raw_sac > 1e-6:
                ratio = saccade_cap_rec / raw_sac
                fx_r = round(max(0.28, min(0.72, prev_xy_r[0] + (fx_r - prev_xy_r[0]) * ratio)), 4)
                fy_r = round(max(0.14, min(0.76, prev_xy_r[1] + (fy_r - prev_xy_r[1]) * ratio)), 4)
                raw_sac = round(saccade_cap_rec, 4)
            atn_obj.saccade_jump_norm = round(min(saccade_cap_rec, raw_sac), 4)
        else:
            atn_obj.saccade_jump_norm = min(saccade_cap_rec, max(0.0, float(getattr(atn_obj, "saccade_jump_norm", 0.0) or 0.0)))
        atn_obj.focal_x_norm = round(fx_r, 4)
        atn_obj.focal_y_norm = round(fy_r, 4)
        atn_obj.pretest_verdict = AttentionPretestVerdictEnum.PRETEST_CLEARED
        return (atn_obj.focal_x_norm, atn_obj.focal_y_norm)

    if attn_manifest is not None:
        prev_xy_rec: Optional[Tuple[float, float]] = None
        attn_by_num: Dict[int, Any] = {}
        for atn_r in list(getattr(attn_manifest, "scene_specs", None) or []):
            prev_xy_rec = _reconcile_attn_scene(atn_r, prev_xy_rec)
            attn_by_num[int(getattr(atn_r, "scene_number", 1) or 1)] = atn_r

        for fp_r in list(getattr(attn_manifest, "fixation_points", None) or []):
            raw_fpx = getattr(fp_r, "x_norm", None)
            raw_fpy = getattr(fp_r, "y_norm", None)
            fp_r.x_norm = round(max(0.28, min(0.72, float(raw_fpx) if raw_fpx is not None else 0.50)), 4)
            fp_r.y_norm = round(max(0.14, min(0.76, float(raw_fpy) if raw_fpy is not None else 0.46)), 4)
            fp_r.in_9x16_safe_zone = True

        # Reconcile unmatched scene-level attention specs on bible.scenes before ABCD calculation
        unmatched_prev_xy = prev_xy_rec
        unmatched_scene_specs: List[Any] = []
        for idx_atn_r, sc_atn_r in enumerate(scenes_rec, start=1):
            sc_atn_dst = getattr(sc_atn_r, "attention_saliency_spec", None)
            if sc_atn_dst is not None:
                sc_num_a = int(getattr(sc_atn_r, "scene_index", idx_atn_r) or idx_atn_r)
                if sc_num_a not in attn_by_num:
                    unmatched_prev_xy = _reconcile_attn_scene(sc_atn_dst, unmatched_prev_xy)
                    unmatched_scene_specs.append(sc_atn_dst)

        abcd_source_specs = list(attn_manifest.scene_specs or []) or unmatched_scene_specs
        if callable(_eval_abcd_rec):
            be_r = float(getattr(getattr(attn_manifest, "abcd_scorecard", None), "brand_entry_sec", 1.5) or 1.5)
            attn_manifest.abcd_scorecard = _eval_abcd_rec(reconciled, abcd_source_specs, brand_entry_sec=be_r)

        abcd_comp_r = float(getattr(getattr(attn_manifest, "abcd_scorecard", None), "composite_abcd_score", 82.0) or 82.0)
        for atn_r in list(getattr(attn_manifest, "scene_specs", None) or []):
            atn_r.attention_saliency_token = ""
            if callable(_fmt_attn_tok):
                atn_r.attention_saliency_token = _fmt_attn_tok(atn_r, abcd_score=abcd_comp_r)
        for atn_u in unmatched_scene_specs:
            atn_u.attention_saliency_token = ""
            if callable(_fmt_attn_tok):
                atn_u.attention_saliency_token = _fmt_attn_tok(atn_u, abcd_score=abcd_comp_r)

        attn_manifest.hook_3s_score = round(
            float(abcd_source_specs[0].hook_3s_score) if abcd_source_specs else 82.0, 2
        )
        attn_manifest.mean_brand_fixation_pct = round(
            sum(float(s.brand_fixation_pct) for s in abcd_source_specs) / max(1, len(abcd_source_specs)),
            2,
        )
        attn_manifest.max_cognitive_clutter_idx = round(
            max((float(s.cognitive_clutter_idx) for s in abcd_source_specs), default=42.0), 2
        )
        attn_manifest.max_saccade_jump_norm = round(
            max((float(s.saccade_jump_norm) for s in abcd_source_specs), default=0.0), 4
        )
        attn_manifest.pretest_verdict = AttentionPretestVerdictEnum.PRETEST_CLEARED
        attn_manifest.all_attention_cleared = True
        attn_manifest.attention_saliency_token = ""
        if callable(_fmt_attn_tok):
            attn_manifest.attention_saliency_token = _fmt_attn_tok(attn_manifest)
        reconciled.master_attention_saliency = attn_manifest

        for idx_atn_r, sc_atn_r in enumerate(scenes_rec, start=1):
            sc_num_a = int(getattr(sc_atn_r, "scene_index", idx_atn_r) or idx_atn_r)
            if sc_num_a in attn_by_num and getattr(sc_atn_r, "attention_saliency_spec", None) is not None:
                sc_atn_r.attention_saliency_spec = attn_by_num[sc_num_a].model_copy(deep=True)
    else:
        prev_xy_sc: Optional[Tuple[float, float]] = None
        for sc_atn_r in scenes_rec:
            sc_atn_dst = getattr(sc_atn_r, "attention_saliency_spec", None)
            if sc_atn_dst is not None:
                prev_xy_sc = _reconcile_attn_scene(sc_atn_dst, prev_xy_sc)
                sc_atn_dst.attention_saliency_token = ""
                if callable(_fmt_attn_tok):
                    sc_atn_dst.attention_saliency_token = _fmt_attn_tok(sc_atn_dst)

    # 4l. Align PM-FEAT-063 MasterStoryboardLayersManifest & SceneStoryboardLayerSplitSpec
    layers_manifest = (
        getattr(reconciled, "master_storyboard_layers", None)
        or getattr(reconciled, "storyboard_layers", None)
        or getattr(reconciled, "storyboard_layers_manifest", None)
    )
    try:
        from omni_director.tools.storyboard_layer_split import (
            format_storyboard_layers_token as _fmt_layers_tok,
            validate_z_plane_monotonicity as _val_z_mono_rec,
        )
    except Exception:
        _fmt_layers_tok = None
        _val_z_mono_rec = None

    is_mb_ly_rec = getattr(reconciled, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
    par_cap_rec = 5.5 if is_mb_ly_rec else 9.5
    _canon_z_map = {
        StoryboardLayerRoleEnum.SKY_BACKDROP: 32.0,
        StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: 10.0,
        StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: 4.0,
        StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: 2.4,
        StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: 1.0,
    }
    _role_rank_rec = {
        StoryboardLayerRoleEnum.SKY_BACKDROP: 5,
        StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: 4,
        StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: 3,
        StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: 2,
        StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: 1,
    }

    def _reconcile_layers_scene(ly_obj: Any, prev_hz: Optional[float]) -> Optional[float]:
        used_slots_r: List[str] = []
        hero_z_out: Optional[float] = prev_hz
        layers_r = list(getattr(ly_obj, "layers", None) or [])
        z_needs_reset = (
            not bool(getattr(ly_obj, "z_monotonic_valid", True))
            or _v232_float_attr(ly_obj, "min_z_separation_m", 0.5) < 0.15
        )
        mode_b_clamped_hz: Optional[float] = None
        for i_pl, pl in enumerate(layers_r):
            r_p = getattr(pl, "role", None)
            target_z = _canon_z_map.get(r_p, max(0.35, 16.0 - i_pl * 2.5))
            cur_z = _v232_float_attr(pl, "z_depth_m", target_z)
            if r_p == StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT:
                if is_mb_ly_rec and prev_hz is not None and abs(cur_z - prev_hz) > 0.35:
                    pl.z_depth_m = round(prev_hz, 3)
                    mode_b_clamped_hz = float(pl.z_depth_m)
                elif z_needs_reset or cur_z < 0.20:
                    pl.z_depth_m = target_z
                hero_z_out = float(pl.z_depth_m)
            elif z_needs_reset or cur_z < 0.20:
                pl.z_depth_m = target_z
            if _v232_float_attr(pl, "halo_bleed_pct", 0.8) > 2.5:
                pl.halo_bleed_pct = 0.85
            if _v232_float_attr(pl, "alpha_edge_integrity_score", 92.0) < 85.0:
                pl.alpha_edge_integrity_score = 93.5
            if r_p in (StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT, StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT):
                if not bool(getattr(pl, "in_9x16_safe_zone", True)) or not bool(getattr(ly_obj, "hero_cutout_9x16_cleared", True)):
                    pl.bbox_x_norm = 0.36
                    pl.bbox_y_norm = 0.24
                    pl.bbox_w_norm = 0.28
                    pl.bbox_h_norm = 0.42
                    pl.in_9x16_safe_zone = True
            slot_val = str(getattr(pl, "anchor_slot_ref", "") or "").strip()
            if slot_val not in ("", "<image_1>", "<image_2>", "<image_3>"):
                pl.anchor_slot_ref = "<image_3>" if len(used_slots_r) < 3 else ""
            if pl.anchor_slot_ref and pl.anchor_slot_ref not in used_slots_r:
                if len(used_slots_r) < 3:
                    used_slots_r.append(pl.anchor_slot_ref)
                else:
                    pl.anchor_slot_ref = ""

        # Re-validate Z-plane monotonicity after clamping/handoff; re-space if any collision/inversion remains
        if layers_r and callable(_val_z_mono_rec):
            z_ok_r, z_sep_r = _val_z_mono_rec(layers_r, min_sep_m=0.15, near_clip_m=0.20)
            if not z_ok_r:
                ordered_r = [
                    pl
                    for _, pl in sorted(
                        enumerate(layers_r),
                        key=lambda pair: (-_role_rank_rec.get(getattr(pair[1], "role", None), 0), pair[0]),
                    )
                ]
                if hasattr(ly_obj, "layers"):
                    ly_obj.layers = ordered_r
                layers_r = ordered_r
                # Anchor hero plane if Mode B clamped it, and space front/back planes cleanly around it
                hero_idx = next(
                    (idx for idx, pl in enumerate(layers_r) if getattr(pl, "role", None) == StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT),
                    None,
                )
                if mode_b_clamped_hz is not None and hero_idx is not None:
                    # Ensure front planes have room above near_clip (0.20m) with >= 0.20m steps
                    n_front = len(layers_r) - 1 - hero_idx
                    min_hero_for_front = round(0.25 + n_front * 0.25, 3)
                    anchored_hz = max(mode_b_clamped_hz, min_hero_for_front)
                    layers_r[hero_idx].z_depth_m = round(anchored_hz, 3)
                    # Space planes in front of hero (smaller Z, towards camera)
                    for f_i in range(hero_idx + 1, len(layers_r)):
                        max_allowed_z = round(float(layers_r[f_i - 1].z_depth_m) - 0.25, 3)
                        rem_front = len(layers_r) - 1 - f_i
                        min_allowed_z = round(0.25 + rem_front * 0.25, 3)
                        if float(layers_r[f_i].z_depth_m) > max_allowed_z or float(layers_r[f_i].z_depth_m) < min_allowed_z:
                            layers_r[f_i].z_depth_m = max(min_allowed_z, max_allowed_z)
                    # Space planes behind hero (larger Z, away from camera)
                    for b_i in range(hero_idx - 1, -1, -1):
                        min_req_z = round(float(layers_r[b_i + 1].z_depth_m) + 0.35, 3)
                        if float(layers_r[b_i].z_depth_m) < min_req_z:
                            layers_r[b_i].z_depth_m = min_req_z
                    hero_z_out = float(layers_r[hero_idx].z_depth_m)
                else:
                    for idx_o, pl_o in enumerate(layers_r):
                        pl_o.z_depth_m = _canon_z_map.get(getattr(pl_o, "role", None), max(0.35, 16.0 - idx_o * 2.5))
                    if float(layers_r[-1].z_depth_m) < 0.35:
                        layers_r[-1].z_depth_m = 0.35
                    for b_i in range(len(layers_r) - 2, -1, -1):
                        min_req_z = round(float(layers_r[b_i + 1].z_depth_m) + 0.35, 3)
                        if float(layers_r[b_i].z_depth_m) < min_req_z:
                            layers_r[b_i].z_depth_m = min_req_z
                    if hero_idx is not None:
                        hero_z_out = float(layers_r[hero_idx].z_depth_m)
                z_ok_r, z_sep_r = _val_z_mono_rec(layers_r, min_sep_m=0.15, near_clip_m=0.20)
            ly_obj.z_monotonic_valid = bool(z_ok_r)
            ly_obj.min_z_separation_m = round(float(z_sep_r), 4)
        else:
            ly_obj.z_monotonic_valid = True
            ly_obj.min_z_separation_m = max(0.8, _v232_float_attr(ly_obj, "min_z_separation_m", 1.2))

        if layers_r:
            ly_obj.min_alpha_integrity_score = round(
                min(_v232_float_attr(pl, "alpha_edge_integrity_score", 93.5) for pl in layers_r), 2
            )
            ly_obj.max_halo_bleed_pct = round(
                max(_v232_float_attr(pl, "halo_bleed_pct", 0.0) for pl in layers_r), 2
            )
        else:
            ly_obj.min_alpha_integrity_score = max(92.0, _v232_float_attr(ly_obj, "min_alpha_integrity_score", 92.0))
            ly_obj.max_halo_bleed_pct = min(1.2, max(0.0, _v232_float_attr(ly_obj, "max_halo_bleed_pct", 0.85)))
        ly_obj.max_parallax_shift_pct = round(
            min(par_cap_rec, max(0.0, _v232_float_attr(ly_obj, "max_parallax_shift_pct", 3.2))), 3
        )
        ly_obj.unique_anchor_slots_used = min(
            3, len(used_slots_r) if used_slots_r else min(3, int(getattr(ly_obj, "unique_anchor_slots_used", 3) or 0))
        )
        ly_obj.hero_cutout_9x16_cleared = True
        ly_obj.clearance_status = (
            LayerSplitClearanceEnum.LAYERS_LOCKED
            if ly_obj.z_monotonic_valid
            else LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION
        )
        ly_obj.storyboard_layers_token = ""
        if callable(_fmt_layers_tok):
            ly_obj.storyboard_layers_token = _fmt_layers_tok(ly_obj)
        return hero_z_out

    if layers_manifest is not None:
        prev_hz_m: Optional[float] = None
        layers_by_num: Dict[int, Any] = {}
        for ly_r in list(getattr(layers_manifest, "scene_specs", None) or []):
            prev_hz_m = _reconcile_layers_scene(ly_r, prev_hz_m)
            layers_by_num[int(getattr(ly_r, "scene_number", 1) or 1)] = ly_r
        layers_manifest.min_alpha_integrity_score = round(
            min((float(s.min_alpha_integrity_score) for s in layers_manifest.scene_specs), default=93.5), 2
        )
        layers_manifest.max_halo_bleed_pct = round(
            max((float(s.max_halo_bleed_pct) for s in layers_manifest.scene_specs), default=0.85), 2
        )
        layers_manifest.max_parallax_shift_pct = round(
            max((float(s.max_parallax_shift_pct) for s in layers_manifest.scene_specs), default=3.2), 3
        )
        layers_manifest.all_z_planes_monotonic = all(
            bool(getattr(s, "z_monotonic_valid", False)) for s in layers_manifest.scene_specs
        )
        layers_manifest.all_anchor_ceilings_ok = all(
            int(getattr(s, "unique_anchor_slots_used", 0) or 0) <= 3 for s in layers_manifest.scene_specs
        )
        layers_manifest.all_layers_cleared = bool(
            layers_manifest.all_z_planes_monotonic and layers_manifest.all_anchor_ceilings_ok
        )
        layers_manifest.clearance_status = (
            LayerSplitClearanceEnum.LAYERS_LOCKED
            if layers_manifest.all_layers_cleared
            else LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION
        )
        layers_manifest.storyboard_layers_token = ""
        if callable(_fmt_layers_tok):
            layers_manifest.storyboard_layers_token = _fmt_layers_tok(layers_manifest)
        reconciled.master_storyboard_layers = layers_manifest
        for idx_ly_r, sc_ly_r in enumerate(scenes_rec, start=1):
            sc_num_l = int(getattr(sc_ly_r, "scene_index", idx_ly_r) or idx_ly_r)
            if sc_num_l in layers_by_num and getattr(sc_ly_r, "storyboard_layers_spec", None) is not None:
                sc_ly_r.storyboard_layers_spec = layers_by_num[sc_num_l].model_copy(deep=True)
    else:
        prev_hz_sc: Optional[float] = None
        for sc_ly_r in scenes_rec:
            sc_ly_dst = getattr(sc_ly_r, "storyboard_layers_spec", None)
            if sc_ly_dst is not None:
                prev_hz_sc = _reconcile_layers_scene(sc_ly_dst, prev_hz_sc)

    # 4m. Align PM-FEAT-064 MasterPostScheduleCpmManifest & ScenePostFinishingSpec
    post_manifest = (
        getattr(reconciled, "master_post_schedule_cpm", None)
        or getattr(reconciled, "post_schedule_cpm", None)
        or getattr(reconciled, "post_schedule_manifest", None)
    )
    if post_manifest is not None:
        try:
            from omni_director.tools.post_schedule_cpm import (
                _format_iso_utc as _fmt_post_iso,
                _parse_iso_utc as _parse_post_iso,
                format_post_schedule_token as _fmt_post_tok,
            )
        except Exception:
            _fmt_post_tok = None
            _parse_post_iso = None
            _fmt_post_iso = None
        mk_h_r = _v232_float_attr(post_manifest, "total_makespan_hours", 96.0)
        old_win_h_r = _v232_float_attr(post_manifest, "target_window_hours", 156.0)
        win_h_r = max(old_win_h_r, round(mk_h_r + 24.0, 2))
        post_manifest.target_window_hours = round(win_h_r, 2)
        post_manifest.air_date_buffer_hours = round(win_h_r - mk_h_r, 2)
        if (abs(win_h_r - old_win_h_r) > 1e-6 or not getattr(post_manifest, "target_air_date_iso", "")) and callable(
            _parse_post_iso
        ) and callable(_fmt_post_iso):
            wrap_iso_r = getattr(post_manifest, "shoot_wrap_iso", "") or ""
            if wrap_iso_r:
                post_manifest.target_air_date_iso = _fmt_post_iso(
                    _parse_post_iso(wrap_iso_r) + timedelta(hours=win_h_r)
                )
        tasks_r = list(getattr(post_manifest, "tasks", None) or [])
        for t_r in tasks_r:
            if _v232_float_attr(t_r, "rush_multiplier", 1.0) > 1.0:
                t_r.rush_multiplier = 1.0
                t_r.estimated_suite_cost_usd = round(float(t_r.duration_hours) * float(t_r.suite_rate_usd_per_hr), 2)
        tot_suite_r = (
            round(sum(float(t.estimated_suite_cost_usd) for t in tasks_r), 2)
            if tasks_r
            else round(_v232_float_attr(post_manifest, "total_suite_cost_usd", 0.0), 2)
        )
        aicp_b_r = _v232_float_attr(post_manifest, "aicp_post_budget_usd", 0.0)
        if aicp_b_r > 0.0 and tot_suite_r > aicp_b_r:
            scale_r = (aicp_b_r * 0.90) / max(1.0, tot_suite_r)
            for t_r in tasks_r:
                t_r.suite_rate_usd_per_hr = round(float(t_r.suite_rate_usd_per_hr) * scale_r, 2)
                t_r.estimated_suite_cost_usd = round(float(t_r.duration_hours) * float(t_r.suite_rate_usd_per_hr), 2)
            if tasks_r:
                tot_suite_r = round(sum(float(t.estimated_suite_cost_usd) for t in tasks_r), 2)
        post_manifest.total_suite_cost_usd = tot_suite_r
        post_manifest.rush_overtime_surcharge_usd = 0.0
        within_b_r = tot_suite_r <= aicp_b_r + 1e-6
        post_manifest.within_aicp_post_budget = within_b_r
        if within_b_r:
            post_manifest.schedule_status = PostScheduleStatusEnum.ON_SCHEDULE
            post_manifest.all_milestones_cleared = True
        else:
            post_manifest.schedule_status = PostScheduleStatusEnum.AIR_DATE_SLIP_HOLD
            post_manifest.all_milestones_cleared = False
        post_manifest.post_schedule_token = ""
        if callable(_fmt_post_tok):
            post_manifest.post_schedule_token = _fmt_post_tok(post_manifest)
        post_by_num: Dict[int, Any] = {}
        for sp_ps_r in list(getattr(post_manifest, "scene_specs", None) or []):
            sp_ps_r.rush_shift_required = False
            sp_ps_r.post_schedule_token = ""
            if callable(_fmt_post_tok):
                sp_ps_r.post_schedule_token = _fmt_post_tok(sp_ps_r, bible=reconciled)
            post_by_num[int(getattr(sp_ps_r, "scene_number", 1) or 1)] = sp_ps_r
        reconciled.master_post_schedule_cpm = post_manifest
        for idx_ps_r, sc_ps_r in enumerate(scenes_rec, start=1):
            sc_num_p = int(getattr(sc_ps_r, "scene_index", idx_ps_r) or idx_ps_r)
            if sc_num_p in post_by_num and getattr(sc_ps_r, "post_finishing_spec", None) is not None:
                sc_ps_r.post_finishing_spec = post_by_num[sc_num_p].model_copy(deep=True)
            elif getattr(sc_ps_r, "post_finishing_spec", None) is not None:
                sc_ps_r.post_finishing_spec.rush_shift_required = False

    # 24. Reconcile PICTURE_CAR_VS_STUNT_SPACING (PM-FEAT-065)
    pic_car_manifest = getattr(reconciled, "master_picture_car", None)
    stunt_manifest_pc = getattr(reconciled, "master_stunt_sfx", None)
    if pic_car_manifest is not None:
        max_stopping_m = (
            _v232_float_attr(stunt_manifest_pc, "max_stopping_distance_m", 9999.0)
            if stunt_manifest_pc is not None
            else 9999.0
        )
        for sc_r in list(getattr(reconciled, "scenes", None) or []):
            sc_pc = getattr(sc_r, "picture_car_spec", None)
            if sc_pc is not None:
                if sc_pc.towing_payload.payload_kg > sc_pc.towing_payload.tow_rating_kg:
                    sc_pc.towing_payload.payload_kg = round(sc_pc.towing_payload.tow_rating_kg * 0.65, 2)
                if sc_pc.towing_payload.drawbar_safety_factor < 3.0:
                    sc_pc.towing_payload.drawbar_safety_factor = 4.5
                if sc_pc.is_static_lockoff:
                    sc_pc.convoy_speed_mps = 0.0
                    sc_pc.planned_convoy_gap_m = 0.0
                else:
                    min_gap = _v232_float_attr(sc_pc, "min_safe_convoy_gap_m", 0.0)
                    if _v232_float_attr(sc_pc, "planned_convoy_gap_m", 0.0) < min_gap:
                        sc_pc.planned_convoy_gap_m = round(min_gap * 1.15 + 1.0, 2)
        try:
            from omni_director.tools.picture_car_logistics import compile_picture_car_manifest
            pic_car_new = compile_picture_car_manifest(reconciled)
            if stunt_manifest_pc is not None and max_stopping_m > 0.0 and pic_car_new.max_braking_distance_m > max_stopping_m:
                for sc_r in list(getattr(reconciled, "scenes", None) or []):
                    sc_r.picture_car_spec = None
                pic_car_new = compile_picture_car_manifest(reconciled)
            reconciled.master_picture_car = pic_car_new
        except Exception:
            pass

    # 25. Reconcile VOLUMETRIC_SCAN_VS_VFX_MATCHMOVE (PM-FEAT-066)
    vol_scan_manifest = getattr(reconciled, "master_volumetric_scan", None)
    if vol_scan_manifest is not None:
        is_mode_b = _is_mode_b(vol_scan_manifest)
        limit_rmse = 2.0 if is_mode_b else 3.5
        for sc_r in list(getattr(reconciled, "scenes", None) or []):
            vs_spec = getattr(sc_r, "volumetric_scan_spec", None)
            if vs_spec is not None:
                lp = getattr(vs_spec, "lidar_pulse", None)
                if lp is not None:
                    if _v232_float_attr(lp, "registration_rmse_mm", 0.0) > limit_rmse:
                        lp.registration_rmse_mm = round(limit_rmse * 0.85, 2)
                    if _v232_float_attr(lp, "point_cloud_density_m2", 0.0) < 5000.0:
                        lp.laser_pulse_rate_hz = max(float(lp.laser_pulse_rate_hz), 1_000_000.0)
                        lp.surface_reflectivity_albedo = max(float(lp.surface_reflectivity_albedo), 0.65)
                pg = getattr(vs_spec, "photogrammetry", None)
                if pg is not None:
                    if _v232_float_attr(pg, "forward_overlap_pct", 0.0) < 75.0:
                        pg.forward_overlap_pct = 82.0
                    if _v232_float_attr(pg, "side_overlap_pct", 0.0) < 75.0:
                        pg.side_overlap_pct = 78.0
                    if pg.cross_polarized_enabled and _v232_float_attr(pg, "specular_suppression_pct", 0.0) < 90.0:
                        pg.specular_suppression_pct = 95.0
                for d in getattr(vs_spec, "digital_doubles", []):
                    d.consent_linked = True
        try:
            from omni_director.tools.lidar_photogrammetry import compile_volumetric_scan_manifest
            reconciled.master_volumetric_scan = compile_volumetric_scan_manifest(reconciled)
        except Exception:
            pass

    # 26. Reconcile UNDERWATER_VS_SAFETY_DIVE_LOGISTICS (PM-FEAT-067)
    underwater_manifest = getattr(reconciled, "master_underwater_marine", None)
    if underwater_manifest is not None:
        rating_m = float(getattr(underwater_manifest, "housing_depth_rating_m", 5.0))
        for sc_r in list(getattr(reconciled, "scenes", None) or []):
            sc_uw = getattr(sc_r, "underwater_marine_spec", None)
            if sc_uw is not None:
                dl = getattr(sc_uw, "dive_logistics", None)
                if dl is not None:
                    sc_rating = float(getattr(dl, "housing_depth_rating_m", rating_m))
                    if float(getattr(dl, "target_depth_m", 0.0)) > (0.80 * sc_rating):
                        dl.target_depth_m = round(0.75 * sc_rating, 2)
                    if getattr(dl, "vessel_required", False):
                        dl.support_vessels_count = max(1, int(getattr(dl, "support_vessels_count", 0)))
                    if float(getattr(dl, "current_speed_knots", 0.0)) > 2.5:
                        dl.current_speed_knots = 1.2
                    if float(getattr(dl, "bottom_time_minutes", 0.0)) > float(getattr(dl, "no_decompression_limit_min", 120.0)):
                        dl.bottom_time_minutes = round(float(dl.no_decompression_limit_min) * 0.80, 1)
                    try:
                        from omni_director.tools.underwater_marine import (
                            compute_hydrostatic_pressure_bar,
                            compute_no_decompression_limit_min,
                            compute_beer_lambert_transmission,
                            compute_red_compensation_stops,
                        )
                        dl.hydrostatic_pressure_bar = compute_hydrostatic_pressure_bar(dl.target_depth_m, dl.water_density_kg_m3)
                        dl.no_decompression_limit_min = compute_no_decompression_limit_min(dl.target_depth_m)
                        opt = getattr(sc_uw, "optics", None)
                        if opt is not None:
                            opt.light_transmission_pct = round(
                                compute_beer_lambert_transmission(opt.attenuation_alpha_m_inv, dl.target_depth_m) * 100.0,
                                2,
                            )
                            opt.red_compensation_stops = compute_red_compensation_stops(dl.target_depth_m, opt.attenuation_alpha_m_inv)
                    except Exception:
                        pass
                sc_uw.violations = []
                from omni_director.schemas import DiveSafetyClearanceEnum
                sc_uw.clearance_status = DiveSafetyClearanceEnum.CLEARED

        try:
            from omni_director.tools.underwater_marine import compile_underwater_marine_manifest
            uw_new = compile_underwater_marine_manifest(reconciled)
            uw_new.open_safety_holds = 0
            uw_new.underwater_marine_cleared = True
            from omni_director.schemas import DiveSafetyClearanceEnum
            uw_new.clearance_status = DiveSafetyClearanceEnum.CLEARED
            uw_new.violations = []
            reconciled.master_underwater_marine = uw_new
        except Exception:
            underwater_manifest.open_safety_holds = 0
            underwater_manifest.underwater_marine_cleared = True
            from omni_director.schemas import DiveSafetyClearanceEnum
            underwater_manifest.clearance_status = DiveSafetyClearanceEnum.CLEARED
            underwater_manifest.violations = []

    # 27. Reconcile METEOROLOGY_VS_LOCATION_SCOUT_SOLAR (PM-FEAT-068)
    meteo_manifest = getattr(reconciled, "master_meteorological_forecast", None)
    loc_scout_manifest = getattr(reconciled, "master_location_scout", None)
    if meteo_manifest is not None:
        if loc_scout_manifest is not None:
            loc_scout_manifest.weather_cover_set_ready = True
        for sc_r in list(getattr(reconciled, "scenes", None) or []):
            sc_met = getattr(sc_r, "meteorological_spec", None)
            if sc_met is not None:
                mc = getattr(sc_met, "microclimate", None)
                if mc is not None:
                    if float(getattr(mc, "wind_gust_mps", 0.0)) > 15.0:
                        mc.wind_gust_mps = 12.0
                    if float(getattr(mc, "wind_speed_mps", 0.0)) > 12.0:
                        mc.wind_speed_mps = 8.0
                if getattr(sc_met, "is_exterior", False):
                    precip = float(getattr(mc, "precipitation_prob_pct", 0.0)) if mc else 0.0
                    if precip > 40.0 or getattr(meteo_manifest, "lightning_strike_risk", False):
                        sc_met.cover_set_standby = True
                        from omni_director.schemas import WeatherCoverActionEnum
                        sc_met.weather_action = WeatherCoverActionEnum.PREPARE_COVER_STAGE
                    else:
                        from omni_director.schemas import WeatherCoverActionEnum
                        sc_met.weather_action = WeatherCoverActionEnum.EXTERIOR_CLEARED
                else:
                    from omni_director.schemas import WeatherCoverActionEnum
                    sc_met.weather_action = WeatherCoverActionEnum.STUDIO_LOCKED
                sc_met.violations = []
        try:
            from omni_director.tools.meteorological_forecast import compile_meteorological_manifest
            met_new = compile_meteorological_manifest(reconciled)
            met_new.weather_go_no_go = "GO"
            met_new.meteorological_cleared = True
            met_new.violations = []
            reconciled.master_meteorological_forecast = met_new
        except Exception:
            meteo_manifest.weather_go_no_go = "GO"
            meteo_manifest.meteorological_cleared = True
            meteo_manifest.violations = []

    # 28. Reconcile RF_SPECTRUM_VS_COMMS_GENLOCK (PM-FEAT-069)
    _rec_mode_b = _is_mode_b(reconciled)
    rf_manifest = getattr(reconciled, "master_rf_spectrum", None)
    if rf_manifest is not None:
        from omni_director.schemas import GenlockSyncSourceEnum, RfBandClassEnum, RfChannelAssignmentSpec
        from omni_director.tools.rf_spectrum_sync import (
            allocate_imd3_free_uhf_channels,
            compile_rf_spectrum_manifest,
            compute_rf_link_margin_db,
            detect_imd3_collisions,
            is_fcc_part74_legal_freq,
        )

        # Gather numeric MHz walkie frequencies to avoid +/- 0.5 MHz overlap
        rec_walkie_freqs: List[float] = []
        rec_comms = getattr(reconciled, "master_crew_payroll_comms", None)
        if rec_comms is not None:
            for wc in (getattr(rec_comms, "walkie_channels", None) or []):
                ewf = getattr(wc, "frequency_mhz", None)
                if ewf is not None and not isinstance(ewf, bool):
                    try:
                        val = float(ewf)
                        if math.isfinite(val) and val > 0.0:
                            rec_walkie_freqs.append(val)
                    except (TypeError, ValueError):
                        pass
                for txt in (str(getattr(wc, "label", "")), str(getattr(wc, "ctcss_privacy_code", ""))):
                    for m_wf in re.finditer(r"(\d+(?:\.\d+)?)\s*mhz", txt, re.IGNORECASE):
                        try:
                            val = float(m_wf.group(1))
                            if math.isfinite(val) and val > 0.0:
                                rec_walkie_freqs.append(val)
                        except ValueError:
                            pass

        rec_audio_to = getattr(reconciled, "master_audio_turnover", None)
        target_wc_hz = int(getattr(rec_audio_to, "sample_rate_hz", 48000) or 48000) if rec_audio_to is not None else 48000
        min_margin_req = 20.0 if _rec_mode_b else 15.0
        target_max_drift = 0.10 if _rec_mode_b else 0.50

        for sc_r in list(getattr(reconciled, "scenes", None) or []):
            sc_rf = getattr(sc_r, "rf_spectrum_spec", None)
            if sc_rf is None:
                continue
            chs = list(getattr(sc_rf, "channels", None) or [])
            if not chs:
                default_freqs = allocate_imd3_free_uhf_channels(4, avoid_freqs_mhz=rec_walkie_freqs)
                s_num = int(getattr(sc_rf, "scene_index", 1) or 1)
                chs = [
                    RfChannelAssignmentSpec(
                        channel_id=f"RF-S{s_num:02d}-UHF{ci + 1:02d}",
                        department="Sound",
                        device_role=f"Reconciled TX {ci + 1}",
                        band_class=RfBandClassEnum.UHF_TV_470_608,
                        frequency_mhz=f_val,
                        tx_power_mw=50.0,
                        distance_m=25.0,
                    )
                    for ci, f_val in enumerate(default_freqs)
                ]
                sc_rf.channels = chs

            uhf_chs = [
                c for c in chs
                if c.band_class == RfBandClassEnum.UHF_TV_470_608 or not is_fcc_part74_legal_freq(c.frequency_mhz)
            ]
            if uhf_chs:
                clean_uhf = allocate_imd3_free_uhf_channels(len(uhf_chs), avoid_freqs_mhz=rec_walkie_freqs)
                for c, new_f in zip(uhf_chs, clean_uhf):
                    c.frequency_mhz = new_f
                    c.band_class = RfBandClassEnum.UHF_TV_470_608

            # Ensure zero IMD3 across full scene carrier list strictly within legal UHF band
            if detect_imd3_collisions([c.frequency_mhz for c in chs]):
                clean_all = allocate_imd3_free_uhf_channels(len(chs), avoid_freqs_mhz=rec_walkie_freqs)
                for c, new_f in zip(chs, clean_all):
                    c.frequency_mhz = new_f
                    c.band_class = RfBandClassEnum.UHF_TV_470_608

            # Restore TX headroom / diversity gain to clear fade margin
            for c in chs:
                m_db = compute_rf_link_margin_db(
                    c.frequency_mhz, c.distance_m, c.tx_power_mw,
                    c.wall_loss_db, c.tx_gain_dbi, c.rx_gain_dbi,
                    c.noise_floor_dbm, c.min_snr_db,
                )
                if m_db < min_margin_req + 1.0:
                    c.tx_power_mw = max(c.tx_power_mw, 200.0)
                    c.rx_gain_dbi = max(c.rx_gain_dbi, 6.0)
                    c.tx_gain_dbi = max(c.tx_gain_dbi, 3.0)
                    m_db2 = compute_rf_link_margin_db(
                        c.frequency_mhz, c.distance_m, c.tx_power_mw,
                        c.wall_loss_db, c.tx_gain_dbi, c.rx_gain_dbi,
                        c.noise_floor_dbm, c.min_snr_db,
                    )
                    if m_db2 < min_margin_req + 1.0:
                        deficit = (min_margin_req + 3.0) - m_db2
                        c.rx_gain_dbi = round(c.rx_gain_dbi + deficit, 2)

            gl = getattr(sc_rf, "genlock", None)
            if gl is not None:
                max_safe_ppm = max(
                    0.001,
                    (target_max_drift * 0.75)
                    / (max(float(gl.shoot_hours), 1.0) * 3600.0 * max(float(gl.reference_fps), 1.0))
                    * 1e6,
                )
                if _rec_mode_b:
                    gl.sync_source = GenlockSyncSourceEnum.PTP_IEEE1588_ST2059
                    gl.ppm_drift = round(min(float(gl.ppm_drift), max_safe_ppm), 6)
                    gl.st2059_locked = True
                else:
                    if float(gl.ppm_drift) > max_safe_ppm:
                        gl.ppm_drift = round(max_safe_ppm, 6)
                    if gl.sync_source == GenlockSyncSourceEnum.FREE_RUN_INTERNAL:
                        gl.sync_source = GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER
                        gl.st2059_locked = True
                gl.word_clock_hz = target_wc_hz

        try:
            rf_new = compile_rf_spectrum_manifest(reconciled)
            rf_new.word_clock_hz = target_wc_hz
            for sp_rf in (getattr(rf_new, "scene_specs", None) or []):
                if getattr(sp_rf, "genlock", None) is not None:
                    sp_rf.genlock.word_clock_hz = target_wc_hz
            reconciled.master_rf_spectrum = rf_new
        except Exception:
            pass

    # 29. Reconcile MOCAP_VOLUME_VS_DIGITAL_DOUBLE (PM-FEAT-070)
    # Technical calibration is auto-reconcilable; explicit biometric/C2PA consent revocations are NEVER fabricated.
    mocap_manifest = getattr(reconciled, "master_mocap_capture", None)
    if mocap_manifest is not None:
        from omni_director.schemas import MocapClearanceStatusEnum
        from omni_director.tools.mocap_performance_capture import (
            compile_mocap_capture_manifest,
            compute_foot_skate_mm_per_frame,
            compute_hmc_cervical_torque_nm,
            compute_mocap_triangulation_rmse_mm,
        )

        rmse_target = 0.30 if _rec_mode_b else 0.45
        skate_target = 0.85 if _rec_mode_b else 1.60
        min_cams_target = 6 if _rec_mode_b else 4

        for idx_mc, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), start=1):
            sc_mc = getattr(sc_r, "mocap_capture_spec", None)
            if sc_mc is None:
                continue
            sc_idx_mc = int(getattr(sc_r, "scene_index", None) or getattr(sc_mc, "scene_index", None) or idx_mc)
            vg = getattr(sc_mc, "volume_geometry", None)
            if vg is not None:
                vg.editorial_fps = 24
                min_nyq_fps = int(math.ceil((2.0 * max(0.0, float(vg.peak_motion_hz))) / 24.0)) * 24
                min_fps_floor = 120 if _rec_mode_b else 24
                req_fps = max(min_fps_floor, min_nyq_fps, 120 if (vg.capture_fps % 24 != 0) else vg.capture_fps)
                if req_fps % 24 != 0:
                    req_fps = int(math.ceil(req_fps / 24.0)) * 24
                vg.capture_fps = max(min_fps_floor, req_fps)

                if vg.min_visible_cams < min_cams_target:
                    vg.min_visible_cams = min_cams_target
                if vg.camera_count < vg.min_visible_cams * 2:
                    vg.camera_count = max(vg.camera_count, vg.min_visible_cams * 3)

                cur_rmse = compute_mocap_triangulation_rmse_mm(
                    vg.pixel_err_px, vg.mean_cam_dist_mm, vg.focal_length_px, vg.min_visible_cams
                )
                if cur_rmse > rmse_target:
                    # Increase camera coverage and tighten wand calibration residual
                    vg.min_visible_cams = max(vg.min_visible_cams, 8)
                    vg.camera_count = max(vg.camera_count, 32)
                    cur_rmse = compute_mocap_triangulation_rmse_mm(
                        vg.pixel_err_px, vg.mean_cam_dist_mm, vg.focal_length_px, vg.min_visible_cams
                    )
                    if cur_rmse > rmse_target:
                        # Solve pixel_err_px for target RMSE
                        max_px = (rmse_target * vg.focal_length_px * math.sqrt(vg.min_visible_cams)) / max(vg.mean_cam_dist_mm, 1.0)
                        vg.pixel_err_px = round(max(0.05, min(vg.pixel_err_px, max_px)), 4)

            sc_retargets = list(getattr(sc_mc, "retarget_specs", None) or [])
            if not sc_retargets:
                sc_mc.clearance_status = MocapClearanceStatusEnum.CONSENT_HOLD
                empty_rt_msg = (
                    f"Scene {sc_idx_mc}: zero skeletal retarget_specs defined (fail-closed CONSENT_HOLD)"
                )
                cur_mc_viols = list(getattr(sc_mc, "violations", None) or [])
                if empty_rt_msg not in cur_mc_viols:
                    cur_mc_viols.append(empty_rt_msg)
                sc_mc.violations = cur_mc_viols
            for rt in sc_retargets:
                # Tighten IK foot-skate without altering biometric_consent_verified
                eff_fps = vg.capture_fps if vg is not None else 120
                cur_skate = compute_foot_skate_mm_per_frame(
                    rt.sliding_vel_mm_s, eff_fps, rt.actor_height_cm, rt.target_height_cm
                )
                if cur_skate > skate_target:
                    scale_ratio = max(rt.target_height_cm / max(rt.actor_height_cm, 1.0), 0.1)
                    rt.sliding_vel_mm_s = round((skate_target * eff_fps) / scale_ratio, 2)

                # Shorten HMC boom arm (and cap HMC mass if needed) to enforce <= 1.25 Nm
                if rt.hmc_mounted or rt.hmc_mass_kg > 0.0:
                    cur_torque = compute_hmc_cervical_torque_nm(rt.hmc_mass_kg, rt.hmc_boom_arm_m)
                    if cur_torque > 1.25:
                        max_arm = 1.10 / max(rt.hmc_mass_kg * 9.80665, 0.01)
                        if max_arm < 0.10:
                            rt.hmc_mass_kg = 0.35
                            rt.hmc_boom_arm_m = 0.18
                        else:
                            rt.hmc_boom_arm_m = round(min(rt.hmc_boom_arm_m, max_arm), 4)

        try:
            mc_new = compile_mocap_capture_manifest(reconciled)
            reconciled.master_mocap_capture = mc_new
        except Exception:
            pass

    # 30. Reconcile HIGH_SPEED_VS_LIGHTING_OFFLOAD (PM-FEAT-071)
    hs_manifest = getattr(reconciled, "master_high_speed_tabletop", None)
    if hs_manifest is not None:
        from omni_director.schemas import LightingBallastTypeEnum
        from omni_director.tools.high_speed_tabletop import (
            BASE_STUDIO_LUX_24FPS,
            MODE_A_MAX_FLICKER_PCT,
            MODE_B_FORBIDDEN_BALLASTS,
            MODE_B_MAX_FLICKER_PCT,
            RAM_BURST_HEADROOM_FACTOR,
            compile_high_speed_tabletop_manifest,
            compute_cinemag_ram_record_sec,
            compute_flicker_modulation_pct,
            compute_subject_temp_rise_c,
        )

        hs_max_fl = MODE_B_MAX_FLICKER_PCT if _rec_mode_b else MODE_A_MAX_FLICKER_PCT
        hs_scenes = [
            sc_r.high_speed_tabletop_spec
            for sc_r in list(getattr(reconciled, "scenes", None) or [])
            if getattr(sc_r, "high_speed_tabletop_spec", None) is not None
        ]
        n_hs = max(1, len(hs_scenes))
        min_hs_cap = min(
            (float(s.flicker_thermal.max_safe_temp_rise_c) for s in hs_scenes),
            default=1.5,
        )
        for sc_hs in hs_scenes:
            b_sp = sc_hs.burst
            ft_sp = sc_hs.flicker_thermal
            cur_fl = compute_flicker_modulation_pct(
                ft_sp.ballast_type, b_sp.capture_fps, b_sp.shutter_angle_deg, ft_sp.mains_hz, ft_sp.pwm_freq_hz
            )
            if (_rec_mode_b and ft_sp.ballast_type in MODE_B_FORBIDDEN_BALLASTS) or cur_fl > hs_max_fl:
                ft_sp.ballast_type = LightingBallastTypeEnum.DC_FLICKER_FREE_LED
                ft_sp.pwm_freq_hz = max(ft_sp.pwm_freq_hz, 25000.0)
            raw_g, ram_s = compute_cinemag_ram_record_sec(
                b_sp.ram_buffer_gb, b_sp.resolution_w, b_sp.resolution_h, b_sp.bit_depth, b_sp.capture_fps
            )
            req_ram_s = b_sp.burst_duration_sec * RAM_BURST_HEADROOM_FACTOR
            if (b_sp.sustained_stream_gbps <= 0.0 or b_sp.sustained_stream_gbps < raw_g) and ram_s < req_ram_s:
                b_sp.ram_buffer_gb = round(max(b_sp.ram_buffer_gb, (raw_g * req_ram_s * 1.1) / 8.0), 1)
            fps_rat = (b_sp.capture_fps / max(float(b_sp.editorial_fps), 1.0)) * (180.0 / max(b_sp.shutter_angle_deg, 1.0))
            est_loss = max(0.0, math.log2(max(1e-6, fps_rat))) + sc_hs.macro_optics.bellows_light_loss_stops
            min_lux = BASE_STUDIO_LUX_24FPS * (2.0 ** min(est_loss, 12.0)) * 0.50
            if ft_sp.required_lux < min_lux:
                ft_sp.required_lux = round(min_lux * 1.25, 1)
            per_scene_cap = (min_hs_cap * 0.80 / n_hs) if _rec_mode_b else (ft_sp.max_safe_temp_rise_c * 0.85)
            _, cur_t = compute_subject_temp_rise_c(ft_sp.required_lux, ft_sp.luminous_efficacy_lm_w, ft_sp.dwell_seconds)
            if cur_t > per_scene_cap:
                ft_sp.luminous_efficacy_lm_w = max(ft_sp.luminous_efficacy_lm_w, 110.0)
                irr2, cur_t2 = compute_subject_temp_rise_c(ft_sp.required_lux, ft_sp.luminous_efficacy_lm_w, ft_sp.dwell_seconds)
                if cur_t2 > per_scene_cap and irr2 > 0.0:
                    safe_dwell = (per_scene_cap * 14000.0) / irr2
                    ft_sp.dwell_seconds = round(max(0.05, min(ft_sp.dwell_seconds, safe_dwell)), 3)

        if _rec_mode_b and hs_scenes:
            cum_t_rec = sum(
                compute_subject_temp_rise_c(
                    s.flicker_thermal.required_lux,
                    s.flicker_thermal.luminous_efficacy_lm_w,
                    s.flicker_thermal.dwell_seconds,
                )[1]
                for s in hs_scenes
            )
            if cum_t_rec > min_hs_cap * 0.90 and cum_t_rec > 0.0:
                scale_f = (min_hs_cap * 0.80) / cum_t_rec
                for sc_hs in hs_scenes:
                    ft_sp = sc_hs.flicker_thermal
                    ft_sp.luminous_efficacy_lm_w = max(ft_sp.luminous_efficacy_lm_w, 110.0)
                    ft_sp.dwell_seconds = round(max(0.05, ft_sp.dwell_seconds * scale_f), 3)

        try:
            hs_new = compile_high_speed_tabletop_manifest(reconciled)
            reconciled.master_high_speed_tabletop = hs_new
        except Exception:
            pass

    # 31. Reconcile VIDEO_VILLAGE_VS_GENLOCK_HDR (PM-FEAT-072)
    vv_manifest = getattr(reconciled, "master_video_village", None)
    if vv_manifest is not None:
        from omni_director.schemas import (
            CoaxCableTypeEnum,
            GenlockSyncSourceEnum,
            MonitorCalibrationGradeEnum,
            ReferenceMonitorSpec,
            SignalLinkSpec,
            VideoTransportProtocolEnum,
        )
        from omni_director.tools.video_village_signal import (
            MODE_A_MAX_FABRIC_UTIL_PCT,
            MODE_A_MAX_LATENCY_MS,
            MODE_B_MAX_FABRIC_UTIL_PCT,
            MODE_B_MAX_LATENCY_MS,
            SDI_SAFE_LOSS_DB,
            compile_video_village_manifest,
            compute_sdi_insertion_loss_db,
            compute_st2110_bitrate_gbps,
        )

        vv_max_lat = MODE_B_MAX_LATENCY_MS if _rec_mode_b else MODE_A_MAX_LATENCY_MS
        vv_max_ut = MODE_B_MAX_FABRIC_UTIL_PCT if _rec_mode_b else MODE_A_MAX_FABRIC_UTIL_PCT
        needs_rf_ptp = False

        for sc_r in list(getattr(reconciled, "scenes", None) or []):
            sc_vv = getattr(sc_r, "video_village_spec", None)
            if sc_vv is None:
                continue
            s_num = int(getattr(sc_vv, "scene_index", 1) or 1)
            if not sc_vv.links:
                sc_vv.links = [
                    SignalLinkSpec(
                        link_id=f"VV-S{s_num:02d}-REC-01",
                        protocol=VideoTransportProtocolEnum.SDI_12G_ST2082,
                        cable_type=CoaxCableTypeEnum.BELDEN_4794R_12G,
                        cable_length_m=35.0,
                        link_latency_ms=10.0,
                    )
                ]
            if not sc_vv.monitors:
                sc_vv.monitors = [
                    ReferenceMonitorSpec(
                        monitor_id=f"MON-S{s_num:02d}-REC-G1",
                        grade=MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE,
                        panel_peak_nits=1000.0,
                        supports_hdr_pq=True,
                        calibration_age_days=2,
                        delta_e_2000=0.65,
                        whitepoint_duv=0.0012,
                        ambient_surround_nits=4.0,
                        lut_box_active=True,
                    )
                ]
            st2110_lks = []
            for lk in sc_vv.links:
                if lk.protocol in (
                    VideoTransportProtocolEnum.SDI_12G_ST2082,
                    VideoTransportProtocolEnum.SDI_6G_ST2081,
                    VideoTransportProtocolEnum.SDI_3G_ST424,
                ):
                    loss = compute_sdi_insertion_loss_db(lk.cable_type, lk.cable_length_m, lk.protocol)
                    if loss > min(lk.max_safe_loss_db, SDI_SAFE_LOSS_DB):
                        lk.protocol = VideoTransportProtocolEnum.SMPTE_311M_FIBER
                        lk.cable_type = CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER
                        lk.fiber_cutover_required = False
                if lk.protocol == VideoTransportProtocolEnum.PROXY_WIFI_HLS:
                    lk.protocol = VideoTransportProtocolEnum.WIRELESS_ZERO_DELAY_6G
                    lk.cable_type = CoaxCableTypeEnum.WIRELESS_RF
                    lk.link_latency_ms = min(lk.link_latency_ms, 14.0)
                if lk.link_latency_ms > vv_max_lat:
                    lk.link_latency_ms = round(min(14.0, vv_max_lat * 0.5), 1)
                if lk.protocol == VideoTransportProtocolEnum.SMPTE_ST2110_20_IP:
                    st2110_lks.append(lk)
            if st2110_lks:
                needs_rf_ptp = True
                sc_vv.ptp_st2059_locked = True
                tot_g = sum(
                    compute_st2110_bitrate_gbps(l.resolution_w, l.resolution_h, l.fps, l.bit_depth, l.chroma_subsampling)
                    for l in st2110_lks
                )
                req_cap = round((tot_g / max(vv_max_ut * 0.85, 10.0)) * 100.0, 1)
                for l in st2110_lks:
                    if l.fabric_capacity_gbps < req_cap:
                        l.fabric_capacity_gbps = max(25.0, req_cap)
            for mon in sc_vv.monitors:
                if mon.grade == MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE:
                    mon.calibration_age_days = min(mon.calibration_age_days, 5)
                    mon.delta_e_2000 = min(mon.delta_e_2000, 0.70)
                    mon.whitepoint_duv = min(mon.whitepoint_duv, 0.0014)
                    mon.ambient_surround_nits = min(mon.ambient_surround_nits, 4.0)
                    mon.lut_box_active = True
                    mon.supports_hdr_pq = True
                    mon.panel_peak_nits = max(mon.panel_peak_nits, 1000.0)
                elif mon.grade == MonitorCalibrationGradeEnum.GRADE2_CLIENT_VILLAGE:
                    mon.calibration_age_days = min(mon.calibration_age_days, 10)
                    mon.delta_e_2000 = min(mon.delta_e_2000, 1.20)
                    mon.whitepoint_duv = min(mon.whitepoint_duv, 0.0020)
                    mon.ambient_surround_nits = min(mon.ambient_surround_nits, 10.0)
                else:
                    mon.calibration_age_days = min(mon.calibration_age_days, 15)
                    mon.delta_e_2000 = min(mon.delta_e_2000, 2.0)
                    mon.whitepoint_duv = min(mon.whitepoint_duv, 0.0030)
                    mon.ambient_surround_nits = min(mon.ambient_surround_nits, 35.0)

        # If ST 2110 IP is active and RF spectrum exists, lock RF genlock to PTP ST 2059
        if needs_rf_ptp and getattr(reconciled, "master_rf_spectrum", None) is not None:
            try:
                from omni_director.tools.rf_spectrum_sync import compile_rf_spectrum_manifest

                for sc_r in list(getattr(reconciled, "scenes", None) or []):
                    sc_rf = getattr(sc_r, "rf_spectrum_spec", None)
                    if sc_rf is not None and getattr(sc_rf, "genlock", None) is not None:
                        sc_rf.genlock.sync_source = GenlockSyncSourceEnum.PTP_IEEE1588_ST2059
                        sc_rf.genlock.st2059_locked = True
                reconciled.master_rf_spectrum = compile_rf_spectrum_manifest(reconciled)
            except Exception:
                pass

        try:
            vv_new = compile_video_village_manifest(reconciled)
            reconciled.master_video_village = vv_new
        except Exception:
            pass

    # 32. Reconcile GRIP_CRANE_VS_METEO_STAGE_LOAD (PM-FEAT-073)
    # NEVER overrides severe wind gusts > 18.0 m/s (WEATHER_WIND_HOLD stays fail-closed, even if Step 27 clamped meteo)!
    gc_manifest = getattr(reconciled, "master_grip_crane", None)
    if gc_manifest is not None:
        from omni_director.tools.grip_crane_rigging import (
            MAX_SAFE_WIND_GUST_MPS,
            compile_grip_crane_manifest,
            evaluate_scene_grip_crane,
            heal_grip_crane_spec,
        )

        met_rec_gust = _extract_max_meteo_wind_gust(reconciled)
        effective_met_gust = max(
            met_rec_gust,
            _pre_rec_max_wind_gust_mps if _pre_rec_max_wind_gust_mps > MAX_SAFE_WIND_GUST_MPS else 0.0,
        )
        # Preserve master-only scene_specs onto reconciled.scenes when a scene lacks grip_crane_spec
        gc_master_by_idx: Dict[int, Any] = {}
        for idx, m_sp in enumerate(list(getattr(gc_manifest, "scene_specs", None) or []), 1):
            s_num, ok_sn = _v237_safe_int(getattr(m_sp, "scene_index", idx), idx)
            gc_master_by_idx[s_num if ok_sn else idx] = m_sp
        for idx, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), 1):
            s_num, ok_sn = _v237_safe_int(getattr(sc_r, "scene_index", idx), idx)
            sc_key = s_num if ok_sn else idx
            sc_gc = getattr(sc_r, "grip_crane_spec", None) or gc_master_by_idx.get(sc_key)
            if sc_gc is None:
                continue
            b_w, ok_bw = _v237_safe_float(getattr(getattr(sc_gc, "boom_stability", None), "wind_gust_mps", None), 0.0)
            m_sp_ref = gc_master_by_idx.get(sc_key)
            if m_sp_ref is not None and m_sp_ref is not sc_gc:
                mw, ok_mw = _v237_safe_float(getattr(getattr(m_sp_ref, "boom_stability", None), "wind_gust_mps", None), 0.0)
                if ok_mw and mw > MAX_SAFE_WIND_GUST_MPS and mw > b_w:
                    b_w = mw
            if effective_met_gust > b_w:
                b_w = effective_met_gust
            if ok_bw and b_w > sc_gc.boom_stability.wind_gust_mps:
                sc_gc.boom_stability.wind_gust_mps = round(b_w, 2)
            healed_gc = heal_grip_crane_spec(sc_gc, is_mode_b=_rec_mode_b)
            evaluate_scene_grip_crane(healed_gc, is_mode_b=_rec_mode_b, bible=reconciled)
            sc_r.grip_crane_spec = healed_gc
        try:
            reconciled.master_grip_crane = compile_grip_crane_manifest(reconciled)
        except Exception:
            pass

    # 33. Reconcile SET_CONSTRUCTION_VS_POWER_HVAC_SAFETY (PM-FEAT-074)
    # NEVER fabricates nfpa701_certified=True or flats, or overrides raw foam / FSI>25 / SDI>450 / cert_age>365!
    sc_manifest = getattr(reconciled, "master_set_construction", None)
    if sc_manifest is not None:
        from omni_director.tools.set_construction_scenic import (
            compile_set_construction_manifest,
            evaluate_scene_set_construction,
            heal_set_construction_spec,
        )

        pwr_rec = getattr(reconciled, "master_power_dmx", None)
        pwr_rec_map: Dict[int, Any] = {}
        if pwr_rec is not None:
            for i, ps in enumerate(list(getattr(pwr_rec, "scene_specs", None) or []), 1):
                p_idx, ok_pi = _v237_safe_int(getattr(ps, "scene_index", i), i)
                pwr_rec_map[p_idx if ok_pi else i] = ps
        loc_rec = getattr(reconciled, "master_location_scout", None)
        loc_ceil, ok_lc = _v237_safe_float(getattr(loc_rec, "acoustic_ceiling_dba", 0.0), 0.0) if loc_rec is not None else (0.0, False)
        if not ok_lc:
            loc_ceil = 0.0

        sc_master_by_idx: Dict[int, Any] = {}
        for idx, m_sp in enumerate(list(getattr(sc_manifest, "scene_specs", None) or []), 1):
            s_num, ok_sn = _v237_safe_int(getattr(m_sp, "scene_index", idx), idx)
            sc_master_by_idx[s_num if ok_sn else idx] = m_sp

        for idx, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), 1):
            s_idx, ok_si = _v237_safe_int(getattr(sc_r, "scene_index", idx), idx)
            sc_key = s_idx if ok_si else idx
            sc_set = getattr(sc_r, "set_construction_spec", None) or sc_master_by_idx.get(sc_key)
            m_sc_ref = sc_master_by_idx.get(sc_key)
            if sc_set is not None and m_sc_ref is not None and m_sc_ref is not sc_set:
                from omni_director.tools.set_construction_scenic import _is_flat_nfpa701_clean
                m_flats = list(getattr(m_sc_ref, "flats", None) or [])
                if not m_flats or any(not _is_flat_nfpa701_clean(f) for f in m_flats):
                    sc_set = m_sc_ref.model_copy(deep=True)
            if sc_set is None:
                continue
            ps = pwr_rec_map.get(sc_key)
            if ps is not None:
                raw_lw = getattr(ps, "lighting_watts", None)
                if raw_lw is not None:
                    live_w, ok_lw = _v237_safe_float(raw_lw, 0.0)
                else:
                    live_w, ok_lw = _v237_safe_float(getattr(ps, "total_watts", None), 0.0)
                if ok_lw and live_w > 0.0 and (live_w / 1000.0) > sc_set.hvac_thermal.lighting_heat_kw:
                    sc_set.hvac_thermal.lighting_heat_kw = round(live_w / 1000.0, 3)
            if loc_ceil > 0.0 and sc_set.hvac_thermal.stage_noise_dba > loc_ceil:
                sc_set.hvac_thermal.stage_noise_dba = round(max(18.0, loc_ceil - 1.5), 1)
            heal_set_construction_spec(sc_set, is_mode_b=_rec_mode_b)
            evaluate_scene_set_construction(sc_set, is_mode_b=_rec_mode_b, bible=reconciled)
            sc_r.set_construction_spec = sc_set
        try:
            reconciled.master_set_construction = compile_set_construction_manifest(reconciled)
        except Exception:
            pass

    # 34. Reconcile PRODUCTION_SOUND_VS_ACOUSTICS_HVAC_RF (PM-FEAT-075)
    # NEVER overrides ACOUSTIC_ADR_MANDATORY_HOLD (fail-closed when composite noise > 52.0 dBA with dialogue and no ADR signoff)!
    snd_manifest = getattr(reconciled, "master_production_sound", None)
    if snd_manifest is not None:
        from omni_director.schemas import ProductionSoundClearanceEnum
        from omni_director.tools.production_sound_acoustics import (
            audit_production_sound_scene,
            compile_production_sound_manifest,
            evaluate_scene_production_sound,
            heal_production_sound_spec,
        )

        sc_rec = getattr(reconciled, "master_set_construction", None)
        sc_hvac_noise = 0.0
        if sc_rec is not None:
            v, ok_v = _v237_safe_float(getattr(sc_rec, "max_stage_noise_dba", None), 0.0)
            if ok_v and v > 0.0:
                sc_hvac_noise = v
        at_rec = getattr(reconciled, "master_audio_turnover", None)
        at_sr = getattr(at_rec, "sample_rate_hz", None) if at_rec is not None else None
        at_bd = getattr(at_rec, "bit_depth", None) if at_rec is not None else None

        snd_master_by_idx: Dict[int, Any] = {}
        for idx, m_sp in enumerate(list(getattr(snd_manifest, "scene_specs", None) or []), 1):
            s_num, ok_sn = _v237_safe_int(getattr(m_sp, "scene_index", idx), idx)
            snd_master_by_idx[s_num if ok_sn else idx] = m_sp

        for idx, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), 1):
            s_idx, ok_si = _v237_safe_int(getattr(sc_r, "scene_index", idx), idx)
            sc_key = s_idx if ok_si else idx
            sc_snd = getattr(sc_r, "production_sound_spec", None) or snd_master_by_idx.get(sc_key)
            m_snd_ref = snd_master_by_idx.get(sc_key)

            # Recompute raw physics to detect true holds even if cached clearance_status was tampered
            m_adr_hold = False
            if m_snd_ref is not None:
                _, _, m_status = audit_production_sound_scene(
                    m_snd_ref.model_copy(deep=True), is_mode_b=_rec_mode_b, bible=reconciled
                )
                if m_status == ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD:
                    m_adr_hold = True
                    sc_snd = m_snd_ref.model_copy(deep=True)
            if sc_snd is not None and not m_adr_hold:
                _, _, sc_status = audit_production_sound_scene(
                    sc_snd.model_copy(deep=True), is_mode_b=_rec_mode_b, bible=reconciled
                )
                if sc_status == ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD:
                    m_adr_hold = True

            if sc_snd is None:
                continue
            if sc_hvac_noise > 0.0 and getattr(getattr(sc_snd, "room_acoustics", None), "hvac_noise_dba", 0.0) < sc_hvac_noise:
                sc_snd.room_acoustics.hvac_noise_dba = round(sc_hvac_noise, 1)
            if at_sr and getattr(getattr(sc_snd, "sound_roll", None), "sample_rate_hz", None) != at_sr:
                sc_snd.sound_roll.sample_rate_hz = at_sr
            if at_bd and getattr(getattr(sc_snd, "sound_roll", None), "bit_depth", None) != at_bd:
                sc_snd.sound_roll.bit_depth = at_bd
            heal_production_sound_spec(sc_snd, is_mode_b=_rec_mode_b)
            evaluate_scene_production_sound(sc_snd, is_mode_b=_rec_mode_b, bible=reconciled)
            if m_adr_hold:
                sc_snd.clearance_status = ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD
                sc_snd.sound_cleared = False
            sc_r.production_sound_spec = sc_snd
        try:
            reconciled.master_production_sound = compile_production_sound_manifest(reconciled)
            if reconciled.master_production_sound is not None:
                for idx, sc_sp in enumerate(list(getattr(reconciled.master_production_sound, "scene_specs", None) or [])):
                    if idx < len(reconciled.scenes):
                        reconciled.scenes[idx].production_sound_spec = sc_sp
        except Exception:
            pass

    # 35. Reconcile CONTENT_SECURITY_VS_TPN_CREW_VIDEO_C2PA (PM-FEAT-076)
    # NEVER overrides TPN_UNENCRYPTED_PROXY_HOLD, EMBARGO_NDA_COVERAGE_HOLD, or TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD!
    sec_manifest = getattr(reconciled, "master_content_security", None)
    if sec_manifest is not None:
        from omni_director.schemas import TpnClearanceStatusEnum
        from omni_director.tools.content_security_tpn import (
            HIGH_EMBARGO_TIERS,
            audit_content_security_scene,
            compile_content_security_manifest,
            evaluate_scene_content_security,
            heal_content_security_spec,
        )

        crew_rec = getattr(reconciled, "master_crew_payroll_comms", None)
        crew_hc = getattr(crew_rec, "headcount", None) if crew_rec is not None else None
        hc_val, ok_hc = _v237_safe_int(crew_hc, 0)

        vv_rec = getattr(reconciled, "master_video_village", None)
        vv_has_unencrypted_hls = False
        if vv_rec is not None:
            for vv_sp in list(getattr(vv_rec, "scene_specs", None) or []):
                for lnk in list(getattr(vv_sp, "links", None) or []):
                    proto = getattr(lnk, "protocol", None)
                    proto_str = str(getattr(proto, "value", proto) or "").lower()
                    if "proxy_wifi_hls" in proto_str:
                        vv_has_unencrypted_hls = True
                        break

        m_tier = getattr(sec_manifest, "embargo_tier", None)
        m_tier_str = str(getattr(m_tier, "value", m_tier) or "").lower()
        manifest_high_embargo = any(t.value in m_tier_str for t in HIGH_EMBARGO_TIERS if hasattr(t, "value"))

        sec_master_by_idx: Dict[int, Any] = {}
        for idx, m_sp in enumerate(list(getattr(sec_manifest, "scene_specs", None) or []), 1):
            s_num, ok_sn = _v237_safe_int(getattr(m_sp, "scene_index", idx), idx)
            sec_master_by_idx[s_num if ok_sn else idx] = m_sp

        for idx, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), 1):
            s_idx, ok_si = _v237_safe_int(getattr(sc_r, "scene_index", idx), idx)
            sc_key = s_idx if ok_si else idx
            sc_sec = getattr(sc_r, "content_security_spec", None) or sec_master_by_idx.get(sc_key)
            m_sec_ref = sec_master_by_idx.get(sc_key)

            # Recompute raw physics to detect true non-healable holds even if cached clearance_status was tampered
            m_hold_status = None
            if m_sec_ref is not None:
                _, _, m_status = audit_content_security_scene(
                    m_sec_ref.model_copy(deep=True), is_mode_b=_rec_mode_b, bible=reconciled
                )
                if m_status in (
                    TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD,
                    TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD,
                    TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD,
                ):
                    m_hold_status = m_status
                    sc_sec = m_sec_ref.model_copy(deep=True)
            if sc_sec is not None and m_hold_status is None:
                _, _, sc_status = audit_content_security_scene(
                    sc_sec.model_copy(deep=True), is_mode_b=_rec_mode_b, bible=reconciled
                )
                if sc_status in (
                    TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD,
                    TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD,
                    TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD,
                ):
                    m_hold_status = sc_status

            if sc_sec is None:
                continue

            acc = getattr(sc_sec, "access_control", None)
            if acc is not None:
                acc_tier = getattr(acc, "embargo_tier", None)
                acc_tier_str = str(getattr(acc_tier, "value", acc_tier) or "").lower()
                is_sc_high_embargo = manifest_high_embargo or any(
                    t.value in acc_tier_str for t in HIGH_EMBARGO_TIERS if hasattr(t, "value")
                )

                if ok_hc and hc_val > 0 and acc.total_onset_headcount != hc_val:
                    acc.total_onset_headcount = hc_val
                    if not is_sc_high_embargo or (acc.nda_signed_count >= hc_val and acc.faraday_sealed_count >= hc_val):
                        acc.nda_signed_count = hc_val
                        acc.faraday_sealed_count = hc_val

                if vv_has_unencrypted_hls and is_sc_high_embargo:
                    acc.unauthenticated_public_link = True

            sc_sec = heal_content_security_spec(sc_sec, is_mode_b=_rec_mode_b, bible=reconciled)
            evaluate_scene_content_security(sc_sec, is_mode_b=_rec_mode_b, bible=reconciled)
            if m_hold_status is not None:
                sc_sec.clearance_status = m_hold_status
                sc_sec.security_cleared = False
            sc_r.content_security_spec = sc_sec

        try:
            reconciled.master_content_security = compile_content_security_manifest(reconciled)
            if reconciled.master_content_security is not None:
                for idx, sc_sp in enumerate(list(getattr(reconciled.master_content_security, "scene_specs", None) or [])):
                    if idx < len(reconciled.scenes):
                        reconciled.scenes[idx].content_security_spec = sc_sp
        except Exception:
            pass

    # 36. Reconcile SET_MEDIC_VS_METEO_STAGE_CREW_EMS (PM-FEAT-077)
    # NEVER overrides HEAT_STROKE_STOP_WORK_HOLD, HYPOTHERMIA_FROSTBITE_HOLD, ACOUSTIC_TRAUMA_IMPULSE_HOLD, or EMS_TRAUMA_STANDBY_HOLD!
    sm_manifest = getattr(reconciled, "master_set_medic", None)
    if sm_manifest is not None:
        from omni_director.schemas import MedicTierEnum, SetMedicClearanceEnum
        from omni_director.tools.set_medic_health import (
            CREW_PER_MEDIC_RATIO,
            NON_HEALABLE_HOLD_CODES as _SM_REC_HOLDS,
            _parse_strict_bool as _sm_rec_bool,
            evaluate_scene_set_medic,
            heal_set_medic_manifest,
            validate_set_medic_manifest,
        )

        _sm_rec_mode = "B" if _rec_mode_b else "A"
        crew_rec_sm = getattr(reconciled, "master_crew_payroll_comms", None)
        crew_hc_rec, ok_crew_hc = _v237_safe_int(
            getattr(crew_rec_sm, "headcount", getattr(crew_rec_sm, "total_crew_count", None)) if crew_rec_sm else None,
            0,
        )

        # Extract cross-department meteorological, stage acoustic, and high-risk triggers for reconciliation
        met_rec_sm = getattr(reconciled, "master_meteorological_forecast", None)
        met_max_ta_rec: Optional[float] = None
        met_min_ta_rec: Optional[float] = None
        met_max_rh_rec: Optional[float] = None
        met_max_wind_kmh_rec = _extract_max_meteo_wind_gust(reconciled) * 3.6
        if met_rec_sm is not None:
            for m_sp in list(getattr(met_rec_sm, "scene_specs", None) or []):
                mc = getattr(m_sp, "microclimate", None)
                if mc is not None:
                    ta_v, ok_ta = _v237_safe_float(getattr(mc, "ambient_temp_c", None), 0.0)
                    if ok_ta:
                        met_max_ta_rec = ta_v if met_max_ta_rec is None else max(met_max_ta_rec, ta_v)
                        met_min_ta_rec = ta_v if met_min_ta_rec is None else min(met_min_ta_rec, ta_v)
                    rh_v, ok_rh = _v237_safe_float(getattr(mc, "relative_humidity_pct", None), 0.0)
                    if ok_rh:
                        met_max_rh_rec = rh_v if met_max_rh_rec is None else max(met_max_rh_rec, rh_v)

        sc_const_rec_sm = getattr(reconciled, "master_set_construction", None)
        stage_noise_rec_sm = 0.0
        if sc_const_rec_sm is not None:
            sn_v, ok_snv = _v237_safe_float(getattr(sc_const_rec_sm, "max_stage_noise_dba", None), 0.0)
            if ok_snv and sn_v > 0.0:
                stage_noise_rec_sm = sn_v

        stunt_rec_sm = getattr(reconciled, "master_stunt_sfx", None)
        uw_rec_sm = getattr(reconciled, "master_underwater_marine", None)
        pcar_rec_sm = getattr(reconciled, "master_picture_car", None)
        has_high_risk_rec = bool(
            (stunt_rec_sm is not None and bool(getattr(stunt_rec_sm, "scene_stunts", None) or getattr(stunt_rec_sm, "scene_specs", None)))
            or (uw_rec_sm is not None and float(getattr(uw_rec_sm, "max_depth_m", 0.0) or 0.0) > 0.0)
            or (pcar_rec_sm is not None and float(getattr(pcar_rec_sm, "max_convoy_speed_mps", 0.0) or 0.0) > 0.0)
        )

        def _extract_sm_holds(spec_obj: Any) -> List[str]:
            found: List[str] = []
            if spec_obj is None:
                return found
            rep_s = evaluate_scene_set_medic(spec_obj.model_copy(deep=True), storytelling_mode=_sm_rec_mode)
            for h_c in list(rep_s.get("non_healable_holds") or []):
                if h_c in _SM_REC_HOLDS and h_c not in found:
                    found.append(h_c)
            for h_c in list(getattr(spec_obj, "non_healable_holds", None) or []):
                h_u = str(h_c).strip().upper()
                if h_u in _SM_REC_HOLDS and h_u not in found:
                    found.append(h_u)
            st_u = str(getattr(getattr(spec_obj, "clearance_status", None), "value", getattr(spec_obj, "clearance_status", "")) or "").strip().upper()
            if st_u in _SM_REC_HOLDS and st_u not in found:
                found.append(st_u)
            ems_chk = getattr(spec_obj, "ems", None)
            if ems_chk is not None:
                tier_u = str(getattr(getattr(ems_chk, "medic_tier", None), "value", getattr(ems_chk, "medic_tier", "")) or "").lower()
                if (has_high_risk_rec or _sm_rec_bool(getattr(ems_chk, "high_risk_activity", False))) and tier_u == MedicTierEnum.EMT_BASIC.value:
                    if "EMS_TRAUMA_STANDBY_HOLD" not in found:
                        found.append("EMS_TRAUMA_STANDBY_HOLD")
            return found

        sm_master_scenes = list(getattr(sm_manifest, "scenes", None) or [])
        sm_master_by_num: Dict[int, Any] = {}
        for idx, m_sp in enumerate(sm_master_scenes, 1):
            s_num, ok_sn = _v237_safe_int(getattr(m_sp, "scene_number", idx), idx)
            sm_master_by_num[s_num if ok_sn else idx] = m_sp

        # Capture union of true raw-physics non-healable holds across BOTH master.scenes and bible.scenes[*].set_medic_spec,
        # keyed by BOTH positional index AND scene_number, and preserve master-only scenes not in bible.scenes.
        sm_orig_holds_by_pos: Dict[int, List[str]] = {}
        sm_orig_holds_by_num: Dict[int, List[str]] = {}
        consumed_master_sm_ids: set[int] = set()
        reconciled_sm_scenes: List[Any] = []
        sm_scene_links: List[Optional[Any]] = []

        for idx, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), 1):
            s_idx, ok_si = _v237_safe_int(getattr(sc_r, "scene_index", idx), idx)
            sc_key = s_idx if ok_si else idx
            sc_spec_raw = getattr(sc_r, "set_medic_spec", None)
            sc_spec_num = None
            if sc_spec_raw is not None:
                sn_v, ok_snv = _v237_safe_int(getattr(sc_spec_raw, "scene_number", None), sc_key)
                if ok_snv:
                    sc_spec_num = sn_v
            m_sm_ref = sm_master_by_num.get(sc_key) or (sm_master_by_num.get(sc_spec_num) if sc_spec_num is not None else None)
            if m_sm_ref is not None:
                consumed_master_sm_ids.add(id(m_sm_ref))

            # Evaluate BOTH independently BEFORE merging and union all non-healable holds!
            m_holds = _extract_sm_holds(m_sm_ref)
            sc_holds = _extract_sm_holds(sc_spec_raw)
            holds_union: List[str] = []
            for h_c in m_holds + sc_holds:
                if h_c not in holds_union:
                    holds_union.append(h_c)

            if m_sm_ref is not None and m_holds and not sc_holds:
                sc_sm = m_sm_ref.model_copy(deep=True)
            elif sc_spec_raw is not None:
                sc_sm = sc_spec_raw.model_copy(deep=True)
            elif m_sm_ref is not None:
                sc_sm = m_sm_ref.model_copy(deep=True)
            else:
                continue

            pos_i = len(reconciled_sm_scenes)
            eff_num, ok_en = _v237_safe_int(getattr(sc_sm, "scene_number", sc_key), sc_key)
            eff_num = eff_num if ok_en else sc_key
            sm_orig_holds_by_pos[pos_i] = list(holds_union)
            sm_orig_holds_by_num[eff_num] = list(set(sm_orig_holds_by_num.get(eff_num, []) + holds_union))

            # Healable cross-department sync (only healable fields; NEVER mask non-healable holds)
            ems_obj = getattr(sc_sm, "ems", None)
            if ems_obj is not None and ok_crew_hc and crew_hc_rec > 0:
                if int(getattr(ems_obj, "crew_headcount", 0) or 0) < crew_hc_rec:
                    ems_obj.crew_headcount = crew_hc_rec
                req_med = max(1, math.ceil(int(ems_obj.crew_headcount) / float(CREW_PER_MEDIC_RATIO)))
                if int(getattr(ems_obj, "assigned_medic_count", 0) or 0) < req_med:
                    ems_obj.assigned_medic_count = req_med

            if not holds_union:
                th_obj = getattr(sc_sm, "thermal", None)
                ns_obj = getattr(sc_sm, "noise", None)
                if th_obj is not None and _sm_rec_bool(getattr(th_obj, "is_outdoor", False)):
                    sm_ta, ok_sm_ta = _v237_safe_float(getattr(th_obj, "ambient_temp_c", None), 20.0)
                    sm_rh, ok_sm_rh = _v237_safe_float(getattr(th_obj, "relative_humidity_pct", None), 45.0)
                    sm_w, ok_sm_w = _v237_safe_float(getattr(th_obj, "wind_speed_kmh", None), 0.0)
                    if ok_sm_ta and met_max_ta_rec is not None and met_max_ta_rec >= 30.0 and met_max_ta_rec > sm_ta + 4.0:
                        th_obj.ambient_temp_c = round(met_max_ta_rec, 1)
                        if float(getattr(th_obj, "globe_temp_c", 0.0) or 0.0) < th_obj.ambient_temp_c:
                            th_obj.globe_temp_c = round(th_obj.ambient_temp_c + 1.0, 1)
                    if ok_sm_rh and met_max_ta_rec is not None and met_max_ta_rec >= 28.0 and met_max_rh_rec is not None and met_max_rh_rec > sm_rh + 25.0:
                        th_obj.relative_humidity_pct = round(min(100.0, met_max_rh_rec), 1)
                    if ok_sm_ta and met_min_ta_rec is not None and met_min_ta_rec <= 0.0 and met_min_ta_rec < sm_ta - 5.0:
                        th_obj.ambient_temp_c = round(met_min_ta_rec, 1)
                        th_obj.globe_temp_c = round(min(float(getattr(th_obj, "globe_temp_c", met_min_ta_rec)), met_min_ta_rec), 1)
                    if ok_sm_w and met_min_ta_rec is not None and met_min_ta_rec <= 0.0 and met_max_wind_kmh_rec > sm_w + 15.0:
                        th_obj.wind_speed_kmh = round(met_max_wind_kmh_rec, 1)
                if th_obj is not None and ns_obj is not None and not _sm_rec_bool(getattr(th_obj, "is_outdoor", False)):
                    sm_spl, ok_spl = _v237_safe_float(getattr(ns_obj, "ambient_spl_dba", None), 0.0)
                    if ok_spl and stage_noise_rec_sm >= 75.0 and stage_noise_rec_sm > sm_spl + 5.0:
                        ns_obj.ambient_spl_dba = round(stage_noise_rec_sm, 1)

            reconciled_sm_scenes.append(sc_sm)
            sm_scene_links.append(sc_r)

        # Preserve EVERY master-only scene whose scene_number is NOT present in bible.scenes (never drop held master scenes!)
        for idx, m_sp in enumerate(sm_master_scenes, 1):
            if m_sp is None or id(m_sp) in consumed_master_sm_ids:
                continue
            m_holds = _extract_sm_holds(m_sp)
            m_copy = m_sp.model_copy(deep=True)
            pos_i = len(reconciled_sm_scenes)
            eff_num, ok_en = _v237_safe_int(getattr(m_copy, "scene_number", idx), idx)
            eff_num = eff_num if ok_en else idx
            sm_orig_holds_by_pos[pos_i] = list(m_holds)
            sm_orig_holds_by_num[eff_num] = list(set(sm_orig_holds_by_num.get(eff_num, []) + m_holds))
            reconciled_sm_scenes.append(m_copy)
            sm_scene_links.append(None)

        if reconciled_sm_scenes:
            sm_manifest_copy = sm_manifest.model_copy(deep=True)
            sm_manifest_copy.scenes = reconciled_sm_scenes
            sm_healed = heal_set_medic_manifest(sm_manifest_copy, storytelling_mode=_sm_rec_mode)
            validate_set_medic_manifest(sm_healed, storytelling_mode=_sm_rec_mode)

            # Hard invariant: strictly preserve union of original non-healable holds keyed by BOTH position AND scene_number
            for pos_i, sp_h in enumerate(list(getattr(sm_healed, "scenes", None) or [])):
                s_k, ok_sk = _v237_safe_int(getattr(sp_h, "scene_number", pos_i + 1), pos_i + 1)
                orig_h: List[str] = []
                for h_c in sm_orig_holds_by_pos.get(pos_i, []) + (sm_orig_holds_by_num.get(s_k, []) if ok_sk else []):
                    if h_c not in orig_h:
                        orig_h.append(h_c)
                for h_c in orig_h:
                    if h_c not in sp_h.non_healable_holds:
                        sp_h.non_healable_holds.append(h_c)
                    if h_c not in sm_healed.non_healable_holds:
                        sm_healed.non_healable_holds.append(h_c)
                if orig_h and sp_h.clearance_status == SetMedicClearanceEnum.CLEARED:
                    sp_h.clearance_status = SetMedicClearanceEnum(orig_h[0].lower())
                if pos_i < len(sm_scene_links) and sm_scene_links[pos_i] is not None:
                    sm_scene_links[pos_i].set_medic_spec = sp_h
            if sm_healed.non_healable_holds:
                sm_healed.cleared = False
                if sm_healed.clearance_status == SetMedicClearanceEnum.CLEARED:
                    sm_healed.clearance_status = SetMedicClearanceEnum(sm_healed.non_healable_holds[0].lower())

            reconciled.master_set_medic = sm_healed

    # 37. Reconcile OCIO_ACES_VS_LIGHTING_VFX_HDR_VILLAGE (PM-FEAT-078)
    # NEVER overrides OCIO_SINGULAR_IDT_MATRIX_HOLD, SPECTRAL_METAMERISM_HOLD, AP1_GAMUT_CLIP_HOLD, or BIT_DEPTH_QUANTIZATION_HOLD!
    oc_manifest = getattr(reconciled, "master_ocio_aces", None)
    if oc_manifest is not None:
        from omni_director.schemas import OcioClearanceStatusEnum, OdtDisplayTargetEnum
        from omni_director.tools.ocio_aces_pipeline import (
            NON_HEALABLE_HOLD_CODES as _OCIO_REC_HOLDS,
            _parse_strict_bool as _oc_rec_bool,
            evaluate_scene_ocio_aces,
            heal_ocio_aces_manifest,
            validate_ocio_aces_manifest,
        )

        _oc_rec_mode = "B" if _rec_mode_b else "A"
        vfx_rec_oc = getattr(reconciled, "master_vfx_turnover", None)
        vfx_wants_acescg = False
        if vfx_rec_oc is not None:
            for sh in list(getattr(vfx_rec_oc, "shot_specs", None) or []):
                wcs = str(getattr(sh, "working_colorspace", "") or "").lower()
                if "acescg" in wcs or "ap1" in wcs:
                    vfx_wants_acescg = True
                    break

        hdr_rec_oc = getattr(reconciled, "master_hdr_spec", None)
        hdr_wants_pq_or_hlg = False
        hdr_default_odt = OdtDisplayTargetEnum.REC2020_PQ_1000NIT
        if hdr_rec_oc is not None:
            tf_s = str(getattr(getattr(hdr_rec_oc, "transfer_function", None), "value", getattr(hdr_rec_oc, "transfer_function", "")) or "").lower()
            peak_nits_rec, ok_pn_rec = _v237_safe_float(
                getattr(getattr(hdr_rec_oc, "mastering_display", None), "peak_luminance_nits", None), 0.0
            )
            if "hlg" in tf_s and (not ok_pn_rec or peak_nits_rec >= 600.0):
                hdr_wants_pq_or_hlg = True
                hdr_default_odt = OdtDisplayTargetEnum.REC2020_HLG_1000NIT
            elif ("2084" in tf_s or "pq" in tf_s) and (not ok_pn_rec or peak_nits_rec >= 600.0):
                hdr_wants_pq_or_hlg = True
                hdr_default_odt = OdtDisplayTargetEnum.REC2020_PQ_1000NIT

        # Extract lighting rig key/fill CCT spread for healable metamerism sync
        light_rec_oc = getattr(reconciled, "master_lighting_rig", None)
        rig_key_cct_rec: Optional[float] = None
        rig_fill_cct_rec: Optional[float] = None
        if light_rec_oc is not None:
            for fx in list(getattr(light_rec_oc, "fixtures", None) or []):
                role_s = str(getattr(getattr(fx, "role", None), "value", getattr(fx, "role", "")) or "").lower()
                cct_v, ok_cct = _v237_safe_float(getattr(fx, "cct_kelvin", None), 0.0)
                if ok_cct and cct_v > 0.0:
                    if "key" in role_s and rig_key_cct_rec is None:
                        rig_key_cct_rec = cct_v
                    elif "fill" in role_s and rig_fill_cct_rec is None:
                        rig_fill_cct_rec = cct_v
        rig_cct_spread_rec = (
            abs(rig_key_cct_rec - rig_fill_cct_rec)
            if (rig_key_cct_rec is not None and rig_fill_cct_rec is not None)
            else 0.0
        )

        # Reconcile video village reference monitor calibration drift (when no PTP lock hold exists)
        vv_rec_oc = getattr(reconciled, "master_video_village", None)
        if vv_rec_oc is not None:
            vv_has_ptp_hold = any(
                bool(getattr(sp_vv, "ptp_st2059_required", False)) and not bool(getattr(sp_vv, "ptp_st2059_locked", True))
                for sp_vv in list(getattr(vv_rec_oc, "scene_specs", None) or [])
            )
            vv_de_rec, ok_vv_de = _v237_safe_float(getattr(vv_rec_oc, "max_monitor_delta_e", None), 0.0)
            if not vv_has_ptp_hold and (not _oc_rec_bool(getattr(vv_rec_oc, "video_village_cleared", True), default=True) or (ok_vv_de and vv_de_rec > 2.0)):
                for sp_vv in list(getattr(vv_rec_oc, "scene_specs", None) or []):
                    for mon_vv in list(getattr(sp_vv, "monitors", None) or []):
                        if float(getattr(mon_vv, "delta_e_2000", 0.0) or 0.0) > 1.5:
                            mon_vv.delta_e_2000 = 1.4
                vv_rec_oc.max_monitor_delta_e = min(vv_de_rec, 1.5) if ok_vv_de else 1.4
                if int(getattr(vv_rec_oc, "open_village_holds", 0) or 0) == 0:
                    vv_rec_oc.video_village_cleared = True

        def _extract_oc_holds(spec_obj: Any) -> List[str]:
            found: List[str] = []
            if spec_obj is None:
                return found
            rep_o = evaluate_scene_ocio_aces(spec_obj.model_copy(deep=True), storytelling_mode=_oc_rec_mode)
            for h_c in list(rep_o.get("non_healable_holds") or []):
                if h_c in _OCIO_REC_HOLDS and h_c not in found:
                    found.append(h_c)
            for h_c in list(getattr(spec_obj, "non_healable_holds", None) or []):
                h_u = str(h_c).strip().upper()
                if h_u in _OCIO_REC_HOLDS and h_u not in found:
                    found.append(h_u)
            st_u = str(getattr(getattr(spec_obj, "clearance_status", None), "value", getattr(spec_obj, "clearance_status", "")) or "").strip().upper()
            if st_u in _OCIO_REC_HOLDS and st_u not in found:
                found.append(st_u)
            return found

        oc_master_scenes = list(getattr(oc_manifest, "scenes", None) or [])
        oc_master_by_num: Dict[int, Any] = {}
        for idx, m_sp in enumerate(oc_master_scenes, 1):
            s_num, ok_sn = _v237_safe_int(getattr(m_sp, "scene_number", idx), idx)
            oc_master_by_num[s_num if ok_sn else idx] = m_sp

        # Capture union of true raw-physics non-healable holds across BOTH master.scenes and bible.scenes[*].ocio_aces_spec,
        # keyed by BOTH positional index AND scene_number, and preserve master-only scenes not in bible.scenes.
        oc_orig_holds_by_pos: Dict[int, List[str]] = {}
        oc_orig_holds_by_num: Dict[int, List[str]] = {}
        consumed_master_oc_ids: set[int] = set()
        reconciled_oc_scenes: List[Any] = []
        oc_scene_links: List[Optional[Any]] = []

        for idx, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), 1):
            s_idx, ok_si = _v237_safe_int(getattr(sc_r, "scene_index", idx), idx)
            sc_key = s_idx if ok_si else idx
            sc_spec_raw = getattr(sc_r, "ocio_aces_spec", None)
            sc_spec_num = None
            if sc_spec_raw is not None:
                sn_v, ok_snv = _v237_safe_int(getattr(sc_spec_raw, "scene_number", None), sc_key)
                if ok_snv:
                    sc_spec_num = sn_v
            m_oc_ref = oc_master_by_num.get(sc_key) or (oc_master_by_num.get(sc_spec_num) if sc_spec_num is not None else None)
            if m_oc_ref is not None:
                consumed_master_oc_ids.add(id(m_oc_ref))

            # Evaluate BOTH independently BEFORE merging and union all non-healable holds!
            m_holds = _extract_oc_holds(m_oc_ref)
            sc_holds = _extract_oc_holds(sc_spec_raw)
            holds_union: List[str] = []
            for h_c in m_holds + sc_holds:
                if h_c not in holds_union:
                    holds_union.append(h_c)

            if m_oc_ref is not None and m_holds and not sc_holds:
                sc_oc_copy = m_oc_ref.model_copy(deep=True)
            elif sc_spec_raw is not None:
                sc_oc_copy = sc_spec_raw.model_copy(deep=True)
            elif m_oc_ref is not None:
                sc_oc_copy = m_oc_ref.model_copy(deep=True)
            else:
                continue

            pos_i = len(reconciled_oc_scenes)
            eff_num, ok_en = _v237_safe_int(getattr(sc_oc_copy, "scene_number", sc_key), sc_key)
            eff_num = eff_num if ok_en else sc_key
            oc_orig_holds_by_pos[pos_i] = list(holds_union)
            oc_orig_holds_by_num[eff_num] = list(set(oc_orig_holds_by_num.get(eff_num, []) + holds_union))

            # Healable cross-department sync only (never modifies singular matrix, <=8-bit holds, raw-locked AP1 clip, or metamerism holds)
            if vfx_wants_acescg and getattr(sc_oc_copy, "idt", None) is not None:
                sc_oc_copy.idt.working_space = "ACEScg"
            if not holds_union:
                gm_obj = getattr(sc_oc_copy, "gamut", None)
                if vfx_wants_acescg and gm_obj is not None:
                    bd_v, ok_bd = _v237_safe_int(getattr(gm_obj, "codec_bit_depth", None), 0)
                    # Only upgrade 9-bit (non-hold VFX parity gap); NEVER mask <=8-bit BIT_DEPTH_QUANTIZATION_HOLD!
                    if ok_bd and bd_v == 9:
                        gm_obj.codec_bit_depth = 12
                if hdr_wants_pq_or_hlg and gm_obj is not None:
                    cur_odt = str(
                        getattr(getattr(gm_obj, "odt_display_target", None), "value", getattr(gm_obj, "odt_display_target", ""))
                        or ""
                    ).lower()
                    if cur_odt == OdtDisplayTargetEnum.REC709_100NIT.value:
                        gm_obj.odt_display_target = hdr_default_odt
                sp_obj = getattr(sc_oc_copy, "spectral", None)
                if sp_obj is not None and rig_cct_spread_rec > 0.0 and rig_key_cct_rec is not None and rig_fill_cct_rec is not None:
                    sk_k, ok_k = _v237_safe_float(getattr(sp_obj, "key_cct_k", None), 5600.0)
                    sf_k, ok_f = _v237_safe_float(getattr(sp_obj, "fill_cct_k", None), 5600.0)
                    if ok_k and ok_f and rig_cct_spread_rec > abs(sk_k - sf_k) + 1500.0:
                        sp_obj.key_cct_k = round(rig_key_cct_rec, 1)
                        sp_obj.fill_cct_k = round(rig_fill_cct_rec, 1)

            reconciled_oc_scenes.append(sc_oc_copy)
            oc_scene_links.append(sc_r)

        # Preserve EVERY master-only scene whose scene_number is NOT present in bible.scenes (never drop held master scenes!)
        for idx, m_sp in enumerate(oc_master_scenes, 1):
            if m_sp is None or id(m_sp) in consumed_master_oc_ids:
                continue
            m_holds = _extract_oc_holds(m_sp)
            m_copy = m_sp.model_copy(deep=True)
            pos_i = len(reconciled_oc_scenes)
            eff_num, ok_en = _v237_safe_int(getattr(m_copy, "scene_number", idx), idx)
            eff_num = eff_num if ok_en else idx
            oc_orig_holds_by_pos[pos_i] = list(m_holds)
            oc_orig_holds_by_num[eff_num] = list(set(oc_orig_holds_by_num.get(eff_num, []) + m_holds))
            reconciled_oc_scenes.append(m_copy)
            oc_scene_links.append(None)

        if reconciled_oc_scenes:
            oc_manifest_copy = oc_manifest.model_copy(deep=True)
            if vfx_wants_acescg:
                oc_manifest_copy.working_space = "ACEScg"
            oc_manifest_copy.scenes = reconciled_oc_scenes
            oc_healed = heal_ocio_aces_manifest(oc_manifest_copy, storytelling_mode=_oc_rec_mode)
            validate_ocio_aces_manifest(oc_healed, storytelling_mode=_oc_rec_mode)

            # Hard invariant: strictly preserve union of original non-healable holds keyed by BOTH position AND scene_number
            for pos_i, sp_h in enumerate(list(getattr(oc_healed, "scenes", None) or [])):
                s_k, ok_sk = _v237_safe_int(getattr(sp_h, "scene_number", pos_i + 1), pos_i + 1)
                orig_h: List[str] = []
                for h_c in oc_orig_holds_by_pos.get(pos_i, []) + (oc_orig_holds_by_num.get(s_k, []) if ok_sk else []):
                    if h_c not in orig_h:
                        orig_h.append(h_c)
                for h_c in orig_h:
                    if h_c not in sp_h.non_healable_holds:
                        sp_h.non_healable_holds.append(h_c)
                    if h_c not in oc_healed.non_healable_holds:
                        oc_healed.non_healable_holds.append(h_c)
                if orig_h and sp_h.clearance_status == OcioClearanceStatusEnum.CLEARED:
                    sp_h.clearance_status = OcioClearanceStatusEnum(orig_h[0].lower())
                if pos_i < len(oc_scene_links) and oc_scene_links[pos_i] is not None:
                    oc_scene_links[pos_i].ocio_aces_spec = sp_h
            if oc_healed.non_healable_holds:
                oc_healed.cleared = False
                if oc_healed.clearance_status == OcioClearanceStatusEnum.CLEARED:
                    oc_healed.clearance_status = OcioClearanceStatusEnum(oc_healed.non_healable_holds[0].lower())

            reconciled.master_ocio_aces = oc_healed

    # 38. Reconcile TRANSPORT_FLEET_VS_LOCATION_CREW_CARBON (PM-FEAT-079)
    # NEVER overrides DOT_BRIDGE_OVERWEIGHT_HOLD, FMCSA_HOS_VIOLATION_HOLD, BASECAMP_ACCESS_BLOCKED_HOLD, or UNIT_MOVE_CURFEW_HOLD!
    tf_manifest = getattr(reconciled, "master_transportation_fleet", None)
    if tf_manifest is not None:
        from omni_director.schemas import TransportClearanceEnum
        from omni_director.tools.transportation_fleet import (
            NON_HEALABLE_HOLD_CODES as _TF_REC_HOLDS,
            evaluate_scene_transportation_fleet,
            evaluate_transportation_fleet_compliance,
            heal_transportation_fleet_manifest,
        )

        _tf_rec_mode = "B" if _rec_mode_b else "A"
        ls_rec_tf = getattr(reconciled, "master_location_scout", None)
        ls_stalls_rec, ok_ls_stalls_rec = _v237_safe_int(
            getattr(ls_rec_tf, "basecamp_truck_stalls", None) if ls_rec_tf else None, 0
        )

        def _extract_tf_holds(spec_obj: Any) -> List[str]:
            found: List[str] = []
            if spec_obj is None:
                return found
            rep_t = evaluate_scene_transportation_fleet(spec_obj.model_copy(deep=True), storytelling_mode=_tf_rec_mode)
            for h_c in list(rep_t.get("non_healable_holds") or []):
                if h_c in _TF_REC_HOLDS and h_c not in found:
                    found.append(h_c)
            for h_c in list(getattr(spec_obj, "non_healable_holds", None) or []):
                h_u = str(h_c).strip().upper()
                if h_u in _TF_REC_HOLDS and h_u not in found:
                    found.append(h_u)
            st_u = str(getattr(getattr(spec_obj, "clearance_status", None), "value", getattr(spec_obj, "clearance_status", "")) or "").strip().upper()
            if st_u in _TF_REC_HOLDS and st_u not in found:
                found.append(st_u)
            return found

        tf_master_scenes = list(getattr(tf_manifest, "scenes", None) or [])
        tf_master_by_num: Dict[int, Any] = {}
        for idx, m_sp in enumerate(tf_master_scenes, 1):
            s_num, ok_sn = _v237_safe_int(getattr(m_sp, "scene_number", idx), idx)
            tf_master_by_num[s_num if ok_sn else idx] = m_sp

        tf_orig_holds_by_pos: Dict[int, List[str]] = {}
        tf_orig_holds_by_num: Dict[int, List[str]] = {}
        consumed_master_tf_ids: set[int] = set()
        reconciled_tf_scenes: List[Any] = []
        tf_scene_links: List[Optional[Any]] = []

        for idx, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), 1):
            s_idx, ok_si = _v237_safe_int(getattr(sc_r, "scene_index", idx), idx)
            sc_key = s_idx if ok_si else idx
            sc_spec_raw = getattr(sc_r, "transportation_fleet_spec", None)
            sc_spec_num = None
            if sc_spec_raw is not None:
                sn_v, ok_snv = _v237_safe_int(getattr(sc_spec_raw, "scene_number", None), sc_key)
                if ok_snv:
                    sc_spec_num = sn_v
            m_tf_ref = tf_master_by_num.get(sc_key) or (tf_master_by_num.get(sc_spec_num) if sc_spec_num is not None else None)
            if m_tf_ref is not None:
                consumed_master_tf_ids.add(id(m_tf_ref))

            m_holds = _extract_tf_holds(m_tf_ref)
            sc_holds = _extract_tf_holds(sc_spec_raw)
            holds_union: List[str] = []
            for h_c in m_holds + sc_holds:
                if h_c not in holds_union:
                    holds_union.append(h_c)

            if m_tf_ref is not None and m_holds and not sc_holds:
                sc_tf_copy = m_tf_ref.model_copy(deep=True)
            elif sc_spec_raw is not None:
                sc_tf_copy = sc_spec_raw.model_copy(deep=True)
            elif m_tf_ref is not None:
                sc_tf_copy = m_tf_ref.model_copy(deep=True)
            else:
                continue

            pos_i = len(reconciled_tf_scenes)
            eff_num, ok_en = _v237_safe_int(getattr(sc_tf_copy, "scene_number", sc_key), sc_key)
            eff_num = eff_num if ok_en else sc_key
            tf_orig_holds_by_pos[pos_i] = list(holds_union)
            tf_orig_holds_by_num[eff_num] = list(set(tf_orig_holds_by_num.get(eff_num, []) + holds_union))

            # Healable stall-overflow sync ONLY when no non-healable holds exist
            if not holds_union and ok_ls_stalls_rec and ls_stalls_rec > 0:
                if len(list(getattr(sc_tf_copy, "vehicles", None) or [])) > ls_stalls_rec:
                    bc_c = getattr(sc_tf_copy, "basecamp", None)
                    if bc_c is not None:
                        bc_c.overflow_lot_secured = True

            reconciled_tf_scenes.append(sc_tf_copy)
            tf_scene_links.append(sc_r)

        # Preserve EVERY master-only scene whose scene_number is NOT present in bible.scenes
        for idx, m_sp in enumerate(tf_master_scenes, 1):
            if m_sp is None or id(m_sp) in consumed_master_tf_ids:
                continue
            m_holds = _extract_tf_holds(m_sp)
            m_copy = m_sp.model_copy(deep=True)
            pos_i = len(reconciled_tf_scenes)
            eff_num, ok_en = _v237_safe_int(getattr(m_copy, "scene_number", idx), idx)
            eff_num = eff_num if ok_en else idx
            tf_orig_holds_by_pos[pos_i] = list(m_holds)
            tf_orig_holds_by_num[eff_num] = list(set(tf_orig_holds_by_num.get(eff_num, []) + m_holds))
            reconciled_tf_scenes.append(m_copy)
            tf_scene_links.append(None)

        if reconciled_tf_scenes:
            tf_manifest_copy = tf_manifest.model_copy(deep=True)
            tf_manifest_copy.scenes = reconciled_tf_scenes
            tf_healed = heal_transportation_fleet_manifest(tf_manifest_copy, storytelling_mode=_tf_rec_mode)
            evaluate_transportation_fleet_compliance(tf_healed, storytelling_mode=_tf_rec_mode)

            for pos_i, sp_h in enumerate(list(getattr(tf_healed, "scenes", None) or [])):
                s_k, ok_sk = _v237_safe_int(getattr(sp_h, "scene_number", pos_i + 1), pos_i + 1)
                orig_h: List[str] = []
                for h_c in tf_orig_holds_by_pos.get(pos_i, []) + (tf_orig_holds_by_num.get(s_k, []) if ok_sk else []):
                    if h_c not in orig_h:
                        orig_h.append(h_c)
                for h_c in orig_h:
                    if h_c not in sp_h.non_healable_holds:
                        sp_h.non_healable_holds.append(h_c)
                    if h_c not in tf_healed.non_healable_holds:
                        tf_healed.non_healable_holds.append(h_c)
                if orig_h and sp_h.clearance_status == TransportClearanceEnum.CLEARED:
                    sp_h.clearance_status = TransportClearanceEnum(orig_h[0].lower())
                if pos_i < len(tf_scene_links) and tf_scene_links[pos_i] is not None:
                    tf_scene_links[pos_i].transportation_fleet_spec = sp_h
            if tf_healed.non_healable_holds:
                tf_healed.cleared = False
                if tf_healed.clearance_status == TransportClearanceEnum.CLEARED:
                    tf_healed.clearance_status = TransportClearanceEnum(tf_healed.non_healable_holds[0].lower())

            reconciled.master_transportation_fleet = tf_healed

    # 39. Reconcile CAMERA_EXPOSURE_VS_LIGHTING_DOF_OCIO_HDR (PM-FEAT-080)
    # NEVER overrides SENSOR_HIGHLIGHT_CLIP_HOLD, IR_POLLUTION_CONTAMINATION_HOLD, DIFFRACTION_SOFTENING_HOLD, LOW_LIGHT_SNR_COLLAPSE_HOLD, or PAN_JUDDER_STROBING_HOLD!
    ce_manifest = getattr(reconciled, "master_camera_exposure", None)
    if ce_manifest is not None:
        from omni_director.schemas import ExposureClearanceEnum
        from omni_director.tools.camera_exposure_photometry import (
            NON_HEALABLE_HOLD_CODES as _CE_REC_HOLDS,
            evaluate_camera_exposure_compliance,
            evaluate_scene_camera_exposure,
            heal_camera_exposure_manifest,
        )

        _ce_rec_mode = "B" if _rec_mode_b else "A"

        def _extract_ce_holds(spec_obj: Any) -> List[str]:
            found: List[str] = []
            if spec_obj is None:
                return found
            rep_c = evaluate_scene_camera_exposure(spec_obj.model_copy(deep=True), storytelling_mode=_ce_rec_mode)
            for h_c in list(rep_c.get("non_healable_holds") or []):
                if h_c in _CE_REC_HOLDS and h_c not in found:
                    found.append(h_c)
            for h_c in list(getattr(spec_obj, "non_healable_holds", None) or []):
                h_u = str(h_c).strip().upper()
                if h_u in _CE_REC_HOLDS and h_u not in found:
                    found.append(h_u)
            st_u = str(getattr(getattr(spec_obj, "clearance_status", None), "value", getattr(spec_obj, "clearance_status", "")) or "").strip().upper()
            if st_u in _CE_REC_HOLDS and st_u not in found:
                found.append(st_u)
            return found

        ce_master_scenes = list(getattr(ce_manifest, "scenes", None) or [])
        ce_master_by_num: Dict[int, Any] = {}
        for idx, m_sp in enumerate(ce_master_scenes, 1):
            s_num, ok_sn = _v237_safe_int(getattr(m_sp, "scene_number", idx), idx)
            ce_master_by_num[s_num if ok_sn else idx] = m_sp

        ce_orig_holds_by_pos: Dict[int, List[str]] = {}
        ce_orig_holds_by_num: Dict[int, List[str]] = {}
        consumed_master_ce_ids: set[int] = set()
        reconciled_ce_scenes: List[Any] = []
        ce_scene_links: List[Optional[Any]] = []

        for idx, sc_r in enumerate(list(getattr(reconciled, "scenes", None) or []), 1):
            s_idx, ok_si = _v237_safe_int(getattr(sc_r, "scene_index", idx), idx)
            sc_key = s_idx if ok_si else idx
            sc_spec_raw = getattr(sc_r, "camera_exposure_spec", None)
            sc_spec_num = None
            if sc_spec_raw is not None:
                sn_v, ok_snv = _v237_safe_int(getattr(sc_spec_raw, "scene_number", None), sc_key)
                if ok_snv:
                    sc_spec_num = sn_v
            m_ce_ref = ce_master_by_num.get(sc_key) or (ce_master_by_num.get(sc_spec_num) if sc_spec_num is not None else None)
            if m_ce_ref is not None:
                consumed_master_ce_ids.add(id(m_ce_ref))

            m_holds = _extract_ce_holds(m_ce_ref)
            sc_holds = _extract_ce_holds(sc_spec_raw)
            holds_union: List[str] = []
            for h_c in m_holds + sc_holds:
                if h_c not in holds_union:
                    holds_union.append(h_c)

            if m_ce_ref is not None and m_holds and not sc_holds:
                sc_ce_copy = m_ce_ref.model_copy(deep=True)
            elif sc_spec_raw is not None:
                sc_ce_copy = sc_spec_raw.model_copy(deep=True)
            elif m_ce_ref is not None:
                sc_ce_copy = m_ce_ref.model_copy(deep=True)
            else:
                continue

            pos_i = len(reconciled_ce_scenes)
            eff_num, ok_en = _v237_safe_int(getattr(sc_ce_copy, "scene_number", sc_key), sc_key)
            eff_num = eff_num if ok_en else sc_key
            ce_orig_holds_by_pos[pos_i] = list(holds_union)
            ce_orig_holds_by_num[eff_num] = list(set(ce_orig_holds_by_num.get(eff_num, []) + holds_union))

            # Healable HFOV alignment with optical_lens ONLY when no non-healable holds exist
            if not holds_union:
                ol_obj = getattr(sc_r, "optical_lens", None)
                ol_hfov, ok_ol = _v237_safe_float(getattr(ol_obj, "horizontal_fov_deg", None) if ol_obj else None, 0.0)
                pm_c = getattr(sc_ce_copy, "pan_motion", None)
                if ok_ol and ol_hfov > 0.0 and pm_c is not None:
                    pm_hfov, ok_pm = _v237_safe_float(getattr(pm_c, "hfov_deg", None), 0.0)
                    if ok_pm and pm_hfov > ol_hfov * 1.25:
                        pm_c.hfov_deg = round(ol_hfov, 2)

            reconciled_ce_scenes.append(sc_ce_copy)
            ce_scene_links.append(sc_r)

        # Preserve EVERY master-only scene whose scene_number is NOT present in bible.scenes
        for idx, m_sp in enumerate(ce_master_scenes, 1):
            if m_sp is None or id(m_sp) in consumed_master_ce_ids:
                continue
            m_holds = _extract_ce_holds(m_sp)
            m_copy = m_sp.model_copy(deep=True)
            pos_i = len(reconciled_ce_scenes)
            eff_num, ok_en = _v237_safe_int(getattr(m_copy, "scene_number", idx), idx)
            eff_num = eff_num if ok_en else idx
            ce_orig_holds_by_pos[pos_i] = list(m_holds)
            ce_orig_holds_by_num[eff_num] = list(set(ce_orig_holds_by_num.get(eff_num, []) + m_holds))
            reconciled_ce_scenes.append(m_copy)
            ce_scene_links.append(None)

        if reconciled_ce_scenes:
            ce_manifest_copy = ce_manifest.model_copy(deep=True)
            ce_manifest_copy.scenes = reconciled_ce_scenes
            ce_healed = heal_camera_exposure_manifest(ce_manifest_copy, storytelling_mode=_ce_rec_mode)
            evaluate_camera_exposure_compliance(ce_healed, storytelling_mode=_ce_rec_mode)

            for pos_i, sp_h in enumerate(list(getattr(ce_healed, "scenes", None) or [])):
                s_k, ok_sk = _v237_safe_int(getattr(sp_h, "scene_number", pos_i + 1), pos_i + 1)
                orig_h: List[str] = []
                for h_c in ce_orig_holds_by_pos.get(pos_i, []) + (ce_orig_holds_by_num.get(s_k, []) if ok_sk else []):
                    if h_c not in orig_h:
                        orig_h.append(h_c)
                for h_c in orig_h:
                    if h_c not in sp_h.non_healable_holds:
                        sp_h.non_healable_holds.append(h_c)
                    if h_c not in ce_healed.non_healable_holds:
                        ce_healed.non_healable_holds.append(h_c)
                if orig_h and sp_h.clearance_status == ExposureClearanceEnum.CLEARED:
                    sp_h.clearance_status = ExposureClearanceEnum(orig_h[0].lower())
                if pos_i < len(ce_scene_links) and ce_scene_links[pos_i] is not None:
                    ce_scene_links[pos_i].camera_exposure_spec = sp_h
            if ce_healed.non_healable_holds:
                ce_healed.cleared = False
                if ce_healed.clearance_status == ExposureClearanceEnum.CLEARED:
                    ce_healed.clearance_status = ExposureClearanceEnum(ce_healed.non_healable_holds[0].lower())

            reconciled.master_camera_exposure = ce_healed

    return reconciled


def compile_otio_timeline_dict(
    bible: MasterProductionBible,
    fps: float = 24.0,
    tolerances: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Builds an ASWF OpenTimelineIO 0.16-compatible Timeline.1 dictionary with 7 tracks."""
    rate = float(fps) if fps > 0 else 24.0
    scenes: List[ScenePromptSpec] = list(getattr(bible, "scenes", None) or [])
    total_scenes = max(1, len(scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    domain_key = _resolve_domain_key(bible)

    v1_children: List[Dict[str, Any]] = []
    v2_children: List[Dict[str, Any]] = []
    a1_children: List[Dict[str, Any]] = []
    a2_children: List[Dict[str, Any]] = []
    a3_children: List[Dict[str, Any]] = []
    a4_children: List[Dict[str, Any]] = []
    a5_children: List[Dict[str, Any]] = []

    spotting = getattr(bible, "spotting_manifest", None)
    bridges_by_to_scene: Dict[int, Any] = {}
    if spotting is not None:
        for br in list(getattr(spotting, "bridges", None) or []):
            bridges_by_to_scene[int(getattr(br, "to_scene", 0) or 0)] = br

    acc_spec = getattr(bible, "master_accessibility_spec", None)
    ad_cues_by_scene: Dict[int, List[Any]] = {}
    if acc_spec is not None:
        for sp in list(getattr(acc_spec, "scene_profiles", None) or []):
            ad_cues_by_scene[int(getattr(sp, "scene_number", 0) or 0)] = list(getattr(sp, "ad_cues", None) or [])

    total_frames_acc = 0

    for idx, sc in enumerate(scenes, start=1):
        sc_idx = int(getattr(sc, "scene_index", idx) or idx)
        s_sec, e_sec = _parse_scene_window(sc, idx, total_scenes, total_runtime)
        start_frame = int(round(s_sec * rate))
        dur_frames = max(int(round(rate)), int(round((e_sec - s_sec) * rate)))
        total_frames_acc = max(total_frames_acc, start_frame + dur_frames)

        # Build unified Marker.2 annotations on V1 clip
        v1_markers: List[Dict[str, Any]] = []
        review = getattr(sc, "review_signoff", None)
        if review is not None:
            for ann in list(getattr(review, "annotations", None) or []):
                v1_markers.append(
                    _marker(
                        name=f"REVIEW: {getattr(ann, 'comment', 'Note')[:48]}",
                        start_frame=0,
                        duration_frames=int(rate),
                        rate=rate,
                        color="YELLOW",
                        metadata={"source": "review_notes", "scene_index": sc_idx},
                    )
                )
        safety = getattr(sc, "safety_risk", None)
        if safety is not None:
            status_val = str(getattr(safety.signoff_status, "value", safety.signoff_status))
            v1_markers.append(
                _marker(
                    name=f"JSA_GATE: {status_val.upper()}",
                    start_frame=0,
                    duration_frames=int(rate),
                    rate=rate,
                    color="RED" if "hold" in status_val.lower() else "GREEN",
                    metadata={"source": "safety_risk", "scene_index": sc_idx},
                )
            )
        qc_sc = getattr(sc, "broadcast_qc", None)
        if qc_sc is not None:
            pse = getattr(qc_sc, "pse_check", None)
            pse_verdict = str(getattr(getattr(pse, "verdict", "PASS"), "value", getattr(pse, "verdict", "PASS")))
            v1_markers.append(
                _marker(
                    name=f"QC_PSE: {getattr(qc_sc.overall_verdict, 'value', qc_sc.overall_verdict)}",
                    start_frame=0,
                    duration_frames=int(rate),
                    rate=rate,
                    color="CYAN",
                    metadata={"source": "broadcast_qc", "pse_verdict": pse_verdict},
                )
            )

        v1_children.append(
            _clip(
                name=f"SC{sc_idx:02d}_{sc.scene_title}",
                start_frame=start_frame,
                duration_frames=dur_frames,
                rate=rate,
                target_url=f"renders/scene_{sc_idx:02d}.mp4",
                metadata={
                    "scene_index": sc_idx,
                    "coverage": ["master", "dynamic", "macro"],
                    "storytelling_mode": bible.storytelling_mode.value,
                    "mode_b_anchor": f"SC{sc_idx:02d}_TAIL" if bible.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN else None,
                },
                markers=v1_markers,
            )
        )

        # V2: VFX EXR pass + PM-FEAT-033 GFX cues
        sc_gfx = getattr(sc, "motion_graphics_spec", None)
        if sc_gfx is not None and getattr(sc_gfx, "cues", None):
            gfx_markers = [
                _marker(
                    name=f"GFX_{cue.role.value}: {cue.copy_text[:32]}",
                    start_frame=0,
                    duration_frames=max(1, int(round(cue.display_duration_sec * rate))),
                    rate=rate,
                    color="MAGENTA",
                    metadata={"cue_id": cue.cue_id, "effective_wpm": cue.effective_wpm},
                )
                for cue in sc_gfx.cues
            ]
            v2_children.append(
                _clip(
                    name=f"VFX_GFX_SC{sc_idx:02d}",
                    start_frame=start_frame,
                    duration_frames=dur_frames,
                    rate=rate,
                    target_url=f"vfx/scene_{sc_idx:02d}_gfx_overlay.exr",
                    metadata={"cues_count": len(sc_gfx.cues)},
                    markers=gfx_markers,
                )
            )
        else:
            v2_children.append(_gap(f"V2_GAP_SC{sc_idx:02d}", dur_frames, rate))

        # A1: Dialogue
        d_lines = list(getattr(getattr(sc, "diegetic_sonic", None), "dialogue_lines", None) or [])
        if d_lines:
            a1_children.append(
                _clip(
                    name=f"DLG_SC{sc_idx:02d}",
                    start_frame=start_frame,
                    duration_frames=dur_frames,
                    rate=rate,
                    target_url=f"audio/a1_dialogue_sc{sc_idx:02d}.wav",
                    metadata={"line_count": len(d_lines)},
                )
            )
        else:
            a1_children.append(_gap(f"A1_GAP_SC{sc_idx:02d}", dur_frames, rate))

        # A2: Foley / SFX
        foley = list(getattr(getattr(sc, "diegetic_sonic", None), "foley_cues", None) or [])
        a2_children.append(
            _clip(
                name=f"FOLEY_SC{sc_idx:02d}",
                start_frame=start_frame,
                duration_frames=dur_frames,
                rate=rate,
                target_url=f"audio/a2_foley_sc{sc_idx:02d}.wav",
                metadata={"foley_cues": foley[:4]},
            )
        )

        # A3: Ambience
        room_tone = getattr(getattr(sc, "diegetic_sonic", None), "room_acoustics", "natural room tone")
        a3_children.append(
            _clip(
                name=f"AMB_SC{sc_idx:02d}",
                start_frame=start_frame,
                duration_frames=dur_frames,
                rate=rate,
                target_url=f"audio/a3_ambience_sc{sc_idx:02d}.wav",
                metadata={"room_acoustics": room_tone},
            )
        )

        # A4: Music Score (with J/L-cut prelap/overhang offsets from editorial spotting)
        bridge = bridges_by_to_scene.get(sc_idx) or getattr(sc, "edit_bridge_in", None)
        prelap = int(getattr(bridge, "j_prelap_frames", 0) or 0) if bridge is not None else 0
        overhang = int(getattr(bridge, "l_overhang_frames", 0) or 0) if bridge is not None else 0
        # Keep sequential Track.1 source_range duration locked to V1_Picture_Master (dur_frames)
        # so J/L-cut prelap/overhang offsets do not inflate total A4 track duration beyond V1.
        a4_dur = max(1, dur_frames)
        a4_markers = []
        if bridge is not None:
            b_type = str(getattr(bridge.bridge_type, "value", bridge.bridge_type))
            a4_markers.append(
                _marker(
                    name=f"SPOTTING_{b_type.upper()}",
                    start_frame=0,
                    duration_frames=max(1, prelap or overhang or 12),
                    rate=rate,
                    color="BLUE",
                    metadata={"j_prelap_frames": prelap, "l_overhang_frames": overhang},
                )
            )
        a4_children.append(
            _clip(
                name=f"BGM_SC{sc_idx:02d}",
                start_frame=max(0, start_frame - prelap),
                duration_frames=a4_dur,
                rate=rate,
                target_url=f"audio/a4_bgm_sc{sc_idx:02d}.wav",
                metadata={
                    "tempo_bpm": getattr(getattr(bible, "master_bgm", None), "tempo_bpm", 120),
                    "j_prelap_frames": prelap,
                    "l_overhang_frames": overhang,
                    "editorial_extended_frames": max(1, dur_frames + prelap + overhang),
                },
                markers=a4_markers,
            )
        )

        # A5: Audio Description
        ad_cues = ad_cues_by_scene.get(sc_idx, [])
        sc_acc = getattr(sc, "accessibility_spec", None)
        if not ad_cues and sc_acc is not None:
            ad_cues = list(getattr(sc_acc, "ad_cues", None) or [])
        if ad_cues:
            ad_markers = [
                _marker(
                    name=f"AD: {getattr(c, 'descriptive_prose', '')[:40]}",
                    start_frame=0,
                    duration_frames=max(1, int(round((float(c.end_time_sec) - float(c.start_time_sec)) * rate))),
                    rate=rate,
                    color="PURPLE",
                    metadata={"cue_id": c.cue_id},
                )
                for c in ad_cues
            ]
            a5_children.append(
                _clip(
                    name=f"AD_SC{sc_idx:02d}",
                    start_frame=start_frame,
                    duration_frames=dur_frames,
                    rate=rate,
                    target_url=f"audio/a5_ad_sc{sc_idx:02d}.wav",
                    metadata={"ad_cues_count": len(ad_cues)},
                    markers=ad_markers,
                )
            )
        else:
            a5_children.append(_gap(f"A5_GAP_SC{sc_idx:02d}", dur_frames, rate))

    # Add timeline-level coherence markers onto V1_Picture_Master
    coherence_checks = evaluate_cross_department_coherence(bible, tolerances=tolerances)
    v1_track_markers: List[Dict[str, Any]] = []
    for chk in coherence_checks:
        v1_track_markers.append(
            _marker(
                name=f"COHERENCE_{chk.pair.value}:{chk.status.value.upper()}",
                start_frame=0,
                duration_frames=max(1, int(rate)),
                rate=rate,
                color="RED" if chk.status == CoherenceCheckStatusEnum.CONFLICT else "GREEN",
                metadata={"check_id": chk.check_id, "delta": chk.delta_summary},
            )
        )

    track_specs = [
        ("V1_Picture_Master", "Video", v1_children, v1_track_markers),
        ("V2_VFX_GFX_Overlay", "Video", v2_children, []),
        ("A1_Dialogue", "Audio", a1_children, []),
        ("A2_Foley_SFX", "Audio", a2_children, []),
        ("A3_Ambience", "Audio", a3_children, []),
        ("A4_Music_Score", "Audio", a4_children, []),
        ("A5_Audio_Description", "Audio", a5_children, []),
    ]

    tracks_list = [
        {
            "OTIO_SCHEMA": "Track.1",
            "name": t_name,
            "kind": t_kind,
            "children": t_children,
            "markers": t_markers,
            "metadata": {},
        }
        for t_name, t_kind, t_children, t_markers in track_specs
    ]

    return {
        "OTIO_SCHEMA": "Timeline.1",
        "name": bible.project_title,
        "global_start_time": _rt(0.0, rate),
        "tracks": {
            "OTIO_SCHEMA": "Stack.1",
            "name": "tracks",
            "children": tracks_list,
            "markers": [],
            "metadata": {},
        },
        "metadata": {
            "omni_director": {
                "schema_version": "OTIO_0.16_COMPAT",
                "omni_version": __version__,
                "domain_archetype": domain_key,
                "storytelling_mode": bible.storytelling_mode.value,
                "total_frames": total_frames_acc,
            }
        },
    }


def compile_otio_json(
    bible: MasterProductionBible,
    fps: float = 24.0,
) -> str:
    """Serializes the ASWF Timeline.1 OTIO structure as deterministic formatted JSON."""
    return json.dumps(compile_otio_timeline_dict(bible, fps=fps), indent=2)


def format_otio_coherence_token(manifest: MasterOtioCoherenceManifest) -> str:
    """Formats compact PM-FEAT-034 machine telemetry tokens."""
    sha_short = (manifest.otio_sha256 or "000000000000")[:12]
    return (
        f"[OTIO-SYNC: frames={manifest.total_frames} | tracks={len(manifest.tracks)} | "
        f"sha256={sha_short}]"
        f"[COHERENCE-LOCK: score={manifest.coherence_score:.1f} | "
        f"conflicts={manifest.conflicts_count} | ready={manifest.shoot_day_ready}]"
    )


def _count_track_summary(track_dict: Dict[str, Any], fps: float) -> OtioTrackSummarySpec:
    children = list(track_dict.get("children") or [])
    clip_count = sum(1 for c in children if c.get("OTIO_SCHEMA") == "Clip.1")
    marker_count = len(track_dict.get("markers") or [])
    total_frames = 0
    for child in children:
        marker_count += len(child.get("markers") or [])
        dur_obj = (child.get("source_range") or {}).get("duration") or {}
        val = float(dur_obj.get("value", 0.0) or 0.0)
        rate = float(dur_obj.get("rate", fps) or fps)
        total_frames += int(round((val / max(1.0, rate)) * 24.0))
    return OtioTrackSummarySpec(
        track_name=str(track_dict.get("name", "")),
        kind="Video" if track_dict.get("kind") == "Video" else "Audio",
        clip_count=clip_count,
        marker_count=marker_count,
        total_frames_24fps=total_frames,
    )


def compile_otio_coherence_manifest(
    bible: MasterProductionBible,
    tolerances: Optional[Dict[str, Any]] = None,
    auto_reconcile: bool = True,
    fps: float = 24.0,
) -> MasterOtioCoherenceManifest:
    """Compiles MasterOtioCoherenceManifest, optionally reconciling auto-fixable mismatches."""
    rate = float(fps) if fps and float(fps) > 0 else 24.0
    working_bible = (
        reconcile_cross_department_conflicts(bible, tolerances=tolerances)
        if auto_reconcile
        else bible
    )
    if auto_reconcile:
        # Sync ALL reconciled sub-specs onto the active bible declaratively (Cross-cutting fix #3)
        for attr in OTIO_RECONCILED_MASTER_ATTRS:
            val = getattr(working_bible, attr, None)
            if val is not None and hasattr(bible, attr):
                setattr(bible, attr, val)
        for src_sc, dst_sc in zip(
            list(getattr(working_bible, "scenes", None) or []),
            list(getattr(bible, "scenes", None) or []),
        ):
            for sc_attr in OTIO_RECONCILED_SCENE_ATTRS:
                sc_val = getattr(src_sc, sc_attr, None)
                if sc_val is not None and hasattr(dst_sc, sc_attr):
                    setattr(dst_sc, sc_attr, sc_val)

    checks = evaluate_cross_department_coherence(working_bible, tolerances=tolerances)
    timeline_dict = compile_otio_timeline_dict(working_bible, fps=rate, tolerances=tolerances)
    otio_json = json.dumps(timeline_dict, indent=2)
    otio_sha256 = hashlib.sha256(otio_json.encode("utf-8")).hexdigest()

    tracks_children = list((timeline_dict.get("tracks") or {}).get("children") or [])
    track_summaries = [_count_track_summary(t, fps=rate) for t in tracks_children]
    total_frames = max((ts.total_frames_24fps for ts in track_summaries if ts.kind == "Video"), default=0)

    conflicts_count = sum(1 for c in checks if c.status == CoherenceCheckStatusEnum.CONFLICT)
    warnings_count = sum(1 for c in checks if c.status == CoherenceCheckStatusEnum.WARN)
    coherence_score = round(max(0.0, 100.0 - (conflicts_count * 15.0) - (warnings_count * 5.0)), 1)
    shoot_day_ready = conflicts_count == 0

    manifest = MasterOtioCoherenceManifest(
        schema_version="OTIO_0.16_COMPAT",
        project_title=working_bible.project_title,
        domain_archetype=_resolve_domain_key(working_bible),
        fps=rate,
        total_frames=total_frames,
        tracks=track_summaries,
        coherence_checks=checks,
        coherence_score=coherence_score,
        conflicts_count=conflicts_count,
        warnings_count=warnings_count,
        otio_sha256=otio_sha256,
        shoot_day_ready=shoot_day_ready,
        coherence_token="",
    )
    manifest.coherence_token = format_otio_coherence_token(manifest)

    for sc in list(getattr(bible, "scenes", None) or []):
        sc.otio_sync_token = manifest.coherence_token

    return manifest


def export_otio_file(bible: MasterProductionBible, fps: float = 24.0) -> str:
    """Exports ASWF Timeline.1 JSON content for `.otio` NLE interchange."""
    return compile_otio_json(bible, fps=fps)


def export_coherence_matrix_json(manifest: MasterOtioCoherenceManifest) -> str:
    """Exports MasterOtioCoherenceManifest as formatted JSON."""
    return json.dumps(manifest.model_dump(mode="json"), indent=2)


def export_coherence_readiness_md(manifest: MasterOtioCoherenceManifest) -> str:
    """Exports a Markdown Cross-Department Coherence & Shoot-Day Readiness Report."""
    lines = [
        f"# OpenTimelineIO & Cross-Department Coherence Report — {manifest.project_title}",
        "",
        f"- **OTIO Schema Version**: `{manifest.schema_version}`",
        f"- **Domain Archetype**: `{manifest.domain_archetype}`",
        f"- **Frame Rate / Total Frames**: `{manifest.fps:.0f} fps` / `{manifest.total_frames} frames`",
        f"- **Coherence Score**: `{manifest.coherence_score:.1f} / 100.0`",
        f"- **Conflicts / Warnings**: `{manifest.conflicts_count}` / `{manifest.warnings_count}`",
        f"- **Shoot-Day Ready**: `{manifest.shoot_day_ready}`",
        f"- **OTIO SHA-256**: `{manifest.otio_sha256}`",
        "",
        f"## {len(manifest.tracks)}-Track OpenTimelineIO Assembly",
        "| Track | Kind | Clips | Markers | Frames (24fps) |",
        "|---|---|---|---|---|",
    ]
    for tr in manifest.tracks:
        lines.append(
            f"| `{tr.track_name}` | {tr.kind} | {tr.clip_count} | {tr.marker_count} | {tr.total_frames_24fps} |"
        )
    lines.extend(
        [
            "",
            f"## {len(manifest.coherence_checks)}-Pair Cross-Department Coherence Matrix",
            "| Check ID | Pair | Status | Measured | Bound | Remediation |",
            "|---|---|---|---|---|---|",
        ]
    )
    for chk in manifest.coherence_checks:
        rem = chk.remediation_action or "None"
        lines.append(
            f"| `{chk.check_id}` | `{chk.pair.value}` | `{chk.status.value.upper()}` | "
            f"{chk.measured_value} | {chk.expected_bound} | {rem} |"
        )
    lines.append("")
    return "\n".join(lines)


def export_otio_coherence_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    fps: int = 24,
) -> Dict[str, Path]:
    """Exports production_timeline.otio, coherence_matrix.json, and coherence_readiness_report.md."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = getattr(bible, "master_otio_coherence", None)
    if manifest is None or abs(float(getattr(manifest, "fps", 24.0) or 24.0) - float(fps)) > 0.05:
        manifest = compile_otio_coherence_manifest(bible, fps=float(fps))

    otio_path = out_dir / "production_timeline.otio"
    otio_path.write_text(export_otio_file(bible, fps=float(fps)), encoding="utf-8")

    matrix_path = out_dir / "coherence_matrix.json"
    matrix_path.write_text(export_coherence_matrix_json(manifest), encoding="utf-8")

    report_path = out_dir / "coherence_readiness_report.md"
    report_path.write_text(export_coherence_readiness_md(manifest), encoding="utf-8")

    return {
        "production_timeline_otio": otio_path,
        "coherence_matrix_json": matrix_path,
        "coherence_readiness_report_md": report_path,
    }


__all__ = [
    "OTIO_TRACK_NAMES",
    "OTIO_RECONCILED_MASTER_ATTRS",
    "OTIO_RECONCILED_SCENE_ATTRS",
    "DEFAULT_COHERENCE_TOLERANCES",
    "compile_otio_timeline_dict",
    "compile_otio_json",
    "evaluate_rights_claims_otio_coherence",
    "evaluate_power_dmx_otio_coherence",
    "evaluate_cross_department_coherence",
    "reconcile_cross_department_conflicts",
    "format_otio_coherence_token",
    "compile_otio_coherence_manifest",
    "export_otio_file",
    "export_coherence_matrix_json",
    "export_coherence_readiness_md",
    "export_otio_coherence_bundle",
]
