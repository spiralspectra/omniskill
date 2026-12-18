"""Environment, dependency, model matrix, and preflight doctor diagnostics for Omni Director."""

from __future__ import annotations

import importlib
import importlib.metadata
import importlib.util
import os
import re
import shutil
import sys
import uuid
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from pydantic import BaseModel, Field

from omni_director.config import (
    FORBIDDEN_LEGACY_PATTERNS,
    DirectorConfig,
    get_settings,
    validate_model_identifier as _validate_model_identifier,
)


def validate_model_identifier(model_name: str, field_name: str = "model") -> bool:
    """Safe validator returning boolean status for doctor and CLI checks."""
    try:
        return bool(_validate_model_identifier(model_name, field_name))
    except Exception:
        return False


try:
    from omni_director import __version__
    DEFAULT_DOCTOR_VERSION = __version__
except Exception:
    DEFAULT_DOCTOR_VERSION = "2.40.0"


class CheckStatus(str, Enum):
    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


class DiagnosticCheck(BaseModel):
    name: str
    status: CheckStatus
    message: str
    remediation: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class DoctorReport(BaseModel):
    version: str = Field(default_factory=lambda: DEFAULT_DOCTOR_VERSION)
    checks: List[DiagnosticCheck] = Field(default_factory=list)
    passed: bool = True
    has_warnings: bool = False
    timestamp: str = ""
    summary: str = ""

    @property
    def exit_code(self) -> int:
        return 0 if self.passed else 1



def run_doctor(
    config: Optional[DirectorConfig] = None,
    output_dir: Optional[Union[str, Path]] = None,
) -> DoctorReport:
    """Runs a full preflight diagnostic suite checking runtime, dependencies, models, and write permissions."""
    checks: List[DiagnosticCheck] = []

    # 1. Python runtime check (>= 3.11)
    py_ver = sys.version_info
    py_ver_str = f"{py_ver.major}.{py_ver.minor}.{py_ver.micro}"
    if py_ver >= (3, 11):
        checks.append(DiagnosticCheck(
            name="python_runtime",
            status=CheckStatus.PASS,
            message=f"Python {py_ver_str} meets minimum runtime requirement (>= 3.11)",
            details={"version": py_ver_str},
        ))
    else:
        checks.append(DiagnosticCheck(
            name="python_runtime",
            status=CheckStatus.FAIL,
            message=f"Python {py_ver_str} does not meet minimum requirement (>= 3.11)",
            remediation="Upgrade to Python 3.11 or newer.",
            details={"version": py_ver_str},
        ))

    # 2. Pydantic check (>= 2.0)
    try:
        import pydantic
        pyd_ver = getattr(pydantic, "__version__", None)
        if not pyd_ver:
            try:
                pyd_ver = importlib.metadata.version("pydantic")
            except Exception:
                pyd_ver = "unknown"
        major_ver = int(pyd_ver.split(".")[0]) if pyd_ver and pyd_ver[0].isdigit() else 0
        if major_ver >= 2 and issubclass(pydantic.BaseModel, object):
            checks.append(DiagnosticCheck(
                name="pydantic_version",
                status=CheckStatus.PASS,
                message=f"Pydantic {pyd_ver} meets requirement (>= 2.0)",
                details={"version": pyd_ver, "major": major_ver},
            ))
        else:
            checks.append(DiagnosticCheck(
                name="pydantic_version",
                status=CheckStatus.FAIL,
                message=f"Pydantic {pyd_ver} is legacy; ADK 2.0 requires Pydantic >= 2.0",
                remediation="Upgrade to pydantic >= 2.0: pip install -U pydantic",
                details={"version": pyd_ver},
            ))
    except Exception as e:
        checks.append(DiagnosticCheck(
            name="pydantic_version",
            status=CheckStatus.FAIL,
            message=f"Failed to inspect Pydantic: {e}",
            remediation="Install pydantic: pip install pydantic",
        ))

    # 3. Core dependencies
    required_packages = ["google.genai", "rich"]
    optional_packages = ["google.adk"]
    missing_packages = []
    missing_optional = []
    for pkg in required_packages:
        try:
            spec = importlib.util.find_spec(pkg)
        except (ImportError, ModuleNotFoundError, ValueError):
            spec = None
        if spec is None:
            missing_packages.append(pkg)
    for pkg in optional_packages:
        try:
            spec = importlib.util.find_spec(pkg)
        except (ImportError, ModuleNotFoundError, ValueError):
            spec = None
        if spec is None:
            missing_optional.append(pkg)

    if not missing_packages and not missing_optional:
        checks.append(DiagnosticCheck(
            name="core_dependencies",
            status=CheckStatus.PASS,
            message=f"All required and optional core packages available ({', '.join(required_packages + optional_packages)})",
        ))
    elif not missing_packages and missing_optional:
        checks.append(DiagnosticCheck(
            name="core_dependencies",
            status=CheckStatus.WARN,
            message=f"Core packages available ({', '.join(required_packages)}); optional extras missing: {', '.join(missing_optional)} (offline ADK fallback active)",
            details={"missing_optional": missing_optional},
        ))
    else:
        checks.append(DiagnosticCheck(
            name="core_dependencies",
            status=CheckStatus.FAIL,
            message=f"Missing required dependencies: {', '.join(missing_packages)}",
            remediation=f"Install missing dependencies: pip install {' '.join(missing_packages)}",
            details={"missing": missing_packages, "missing_optional": missing_optional},
        ))

    # 4. Model Matrix Check (Zero 3.1 / Legacy Models + 2026 Whitelist)
    cfg = config or get_settings()
    model_matrix = {
        "director_model": cfg.director_model,
        "fast_model": cfg.fast_model,
        "image_model": cfg.image_model,
        "video_model": cfg.video_model,
    }
    legacy_hits = []
    whitelist_hits = []
    for field_name, model_name in model_matrix.items():
        if not model_name:
            continue
        for pat in FORBIDDEN_LEGACY_PATTERNS:
            if pat.search(model_name):
                legacy_hits.append(f"{field_name}='{model_name}' (matched {pat.pattern})")
                break
        try:
            _validate_model_identifier(model_name, field_name)
        except ValueError as exc:
            whitelist_hits.append(str(exc))

    all_violations = legacy_hits + [w for w in whitelist_hits if w not in legacy_hits]
    if all_violations:
        checks.append(DiagnosticCheck(
            name="model_matrix_compliance",
            status=CheckStatus.FAIL,
            message=f"Model matrix violation detected: {'; '.join(all_violations)}. Strict 2026 DeepMind models mandated.",
            remediation="Update your model configuration in DirectorConfig or environment variables to use 2026 models (e.g. gemini-4-argon, gemini-3.8-flash, gemini-3-pro-image, gemini-omni-1.1-flash-preview).",
            details={"violations": all_violations, "matrix": model_matrix},
        ))
    else:
        checks.append(DiagnosticCheck(
            name="model_matrix_compliance",
            status=CheckStatus.PASS,
            message="Model matrix compliant with 2026 DeepMind standards (zero 3.1 models, approved 2026 models)",
            details={"matrix": model_matrix},
        ))

    # 5. Credentials Check
    has_creds = bool((cfg.api_key if cfg else None) or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    if has_creds:
        checks.append(DiagnosticCheck(
            name="credentials",
            status=CheckStatus.PASS,
            message="Google Gemini API credentials detected in environment or configuration",
        ))
    else:
        checks.append(DiagnosticCheck(
            name="credentials",
            status=CheckStatus.WARN,
            message="No GEMINI_API_KEY or GOOGLE_API_KEY found; dry-run mock mode will be enforced",
            remediation="Set export GEMINI_API_KEY=<your-key> to enable live model generation.",
        ))

    # 6. Output directory write permission
    target_out = Path(output_dir or cfg.output_dir)
    try:
        target_out.mkdir(parents=True, exist_ok=True)
        probe_file = target_out / f".doctor_probe_{uuid.uuid4().hex[:8]}"
        try:
            probe_file.write_text("probe", encoding="utf-8")
        finally:
            probe_file.unlink(missing_ok=True)
        checks.append(DiagnosticCheck(
            name="output_directory",
            status=CheckStatus.PASS,
            message=f"Output directory writable at {target_out.resolve()}",
            details={"path": str(target_out.resolve())},
        ))
    except Exception as e:
        checks.append(DiagnosticCheck(
            name="output_directory",
            status=CheckStatus.FAIL,
            message=f"Output directory not writable at {target_out}: {e}",
            remediation=f"Ensure write permissions for output directory: {target_out}",
            details={"error": str(e)},
        ))

    # 7. Output directory free disk space check (>= 50 MB)
    try:
        usage = shutil.disk_usage(target_out)
        free_mb = usage.free / (1024 * 1024)
        if free_mb >= 50.0:
            checks.append(DiagnosticCheck(
                name="disk_space",
                status=CheckStatus.PASS,
                message=f"Sufficient storage available ({free_mb:.1f} MB free, >= 50 MB required)",
                details={"free_mb": round(free_mb, 2)},
            ))
        else:
            checks.append(DiagnosticCheck(
                name="disk_space",
                status=CheckStatus.WARN,
                message=f"Low disk space on output volume ({free_mb:.1f} MB free < 50 MB)",
                remediation="Free up disk space on the target volume before running full bundle renders.",
                details={"free_mb": round(free_mb, 2)},
            ))
    except Exception as e:
        checks.append(DiagnosticCheck(
            name="disk_space",
            status=CheckStatus.WARN,
            message=f"Could not check storage capacity: {e}",
        ))

    # 8. Advisory ffmpeg binary availability check
    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin:
        checks.append(DiagnosticCheck(
            name="ffmpeg_binary",
            status=CheckStatus.PASS,
            message=f"ffmpeg binary available at {ffmpeg_bin}",
            details={"path": ffmpeg_bin},
        ))
    else:
        checks.append(DiagnosticCheck(
            name="ffmpeg_binary",
            status=CheckStatus.WARN,
            message="Optional ffmpeg binary not found on PATH; rough_cut_assembly.sh requires ffmpeg for local video concatenation",
            remediation="Install ffmpeg (e.g. brew install ffmpeg or apt install ffmpeg) to run local rough-cut assembly.",
            details={"path": None},
        ))

    # 9. Startup telemetry SAFE_KEYS, KNOWN_PRODUCTION_ARTIFACTS, and BagIt vault parity check
    try:
        from omni_director.telemetry import (
            DISCOVERABLE_ARTIFACT_EXTENSIONS,
            KNOWN_PRODUCTION_ARTIFACTS,
            SAFE_KEYS,
        )
        from omni_director.tools.archive_vault import EXACT_ARTIFACT_DEPARTMENT_MAP

        required_safe_tokens = (
            # PM-FEAT-047
            "rights_token",
            "compliance_token",
            "rights_claims_token",
            # PM-FEAT-048
            "power_dmx_token",
            "sustainability_token",
            # PM-FEAT-049
            "vfx_turnover_token",
            "vfx_total_shots",
            "vfx_total_mandays",
            "vfx_vendor_bid_usd",
            # PM-FEAT-050
            "insurance_wrap_token",
            "coi_policies_cleared",
            "wrap_actual_committed_usd",
            "wrap_variance_pct",
            "wrap_status",
            # PM-FEAT-051
            "editorial_conform_enabled",
            "conform_drift_frames",
            "vast_tag_validated",
            "trafficking_channels_count",
            "ad_id_slate_locked",
            "editorial_conform_token",
            # PM-FEAT-052
            "brand_safety_score",
            "brand_violations_count",
            "revision_patches_applied",
            "patch_aicp_delta_usd",
            "patch_runtime_delta_sec",
            "brand_revision_token",
            # PM-FEAT-053
            "dco_matrix_token",
            "dco_variants_count",
            "dco_dedup_savings_pct",
            "dco_compute_saved_usd",
            "dco_blocked_variants",
            # PM-FEAT-054
            "audio_turnover_token",
            "audio_aaf_handle_frames",
            "audio_sample_rate_hz",
            "audio_bwf_clips_count",
            "audio_recon_delta_frames",
            "audio_zero_drift_verified",
            # PM-FEAT-055
            "equipment_rental_token",
            "rental_line_items_count",
            "rental_total_cost_usd",
            "rental_replacement_value_usd",
            "truck_pack_utilization_pct",
            "prep_checkout_cleared",
            # PM-FEAT-056
            "casting_hmu_token",
            "casting_principals_count",
            "hmu_max_chair_minutes",
            "sag_session_residuals_usd",
            "dco_residual_multiplier_usd",
            "casting_turnaround_ok",
            # PM-FEAT-057
            "temporal_identity_token",
            "temporal_mean_identity_sim",
            "temporal_max_flicker_index",
            "temporal_retake_scenes_count",
            "temporal_retake_reserve_usd",
            "temporal_qa_passed",
            # PM-FEAT-058
            "crew_comms_token",
            "crew_headcount",
            "crew_total_payroll_usd",
            "crew_overtime_share_pct",
            "crew_turnaround_ok",
            "walkie_channels_assigned",
            # Extra production manifest *_token keys
            "shutter_timing_token",
            "art_prompt_token",
            "scopes_token",
            "archive_token",
            "supervisor_token",
            "me_token",
            "vfx_token",
            "turnover_token",
            "wrap_compliance_token",
            "dco_token",
            "dco_master_token",
            "turnover_master_token",
            "rental_token",
            "crew_payroll_token",
            "conform_token",
            "brand_token",
            "temporal_token",
            # PM-FEAT-059
            "packshot_lookdev_token",
            "packshot_sku_count",
            "packshot_min_label_px",
            "packshot_scale_drift_pct",
            "packshot_pbr_ior",
            "packshot_ocr_passed",
            # PM-FEAT-060
            "production_finance_token",
            "finance_po_committed_usd",
            "finance_aicp_margin_pct",
            "finance_milestone_trough_usd",
            "finance_tax_rebate_usd",
            "finance_liquidity_ok",
            # PM-FEAT-061
            "stunt_sfx_token",
            "stunt_rig_count",
            "stunt_min_wll_safety_factor",
            "stunt_max_stopping_dist_m",
            "stunt_haze_mg_m3",
            "stunt_physics_cleared",
            # PM-FEAT-062
            "attention_saliency_token",
            "attention_hook_3s_score",
            "attention_brand_fixation_pct",
            "attention_max_clutter_idx",
            "attention_abcd_score",
            "attention_pretest_passed",
            # PM-FEAT-063
            "storyboard_layers_token",
            "storyboard_layers_count",
            "storyboard_min_alpha_integrity",
            "storyboard_max_parallax_pct",
            "storyboard_z_order_valid",
            "storyboard_layers_cleared",
            # PM-FEAT-064
            "post_schedule_token",
            "post_makespan_hours",
            "post_critical_path_tasks",
            "post_air_date_buffer_hours",
            "post_rush_overtime_usd",
            "post_schedule_cleared",
            # PM-FEAT-065
            "picture_car_token",
            "convoy_max_speed_mps",
            "trailer_payload_kg",
            "picture_car_braking_dist_m",
            "itc_clearance_passed",
            "picture_car_cleared",
            # PM-FEAT-066
            "volumetric_scan_token",
            "lidar_mean_density_m2",
            "photogrammetry_overlap_pct",
            "lidar_max_rmse_mm",
            "digital_doubles_count",
            "volumetric_scan_cleared",
            # PM-FEAT-067
            "underwater_marine_token",
            "underwater_max_depth_m",
            "underwater_attenuation_alpha",
            "underwater_dive_team_count",
            "underwater_red_comp_stops",
            "underwater_marine_cleared",
            # PM-FEAT-068
            "meteorological_token",
            "meteo_solar_elevation_deg",
            "meteo_cloud_cover_pct",
            "meteo_magic_hour_min",
            "meteo_max_wind_gust_mps",
            "meteorological_cleared",
            # PM-FEAT-069
            "rf_spectrum_token",
            "rf_channels_count",
            "rf_imd3_collisions",
            "rf_min_fade_margin_db",
            "rf_genlock_drift_frames",
            "rf_spectrum_cleared",
            # PM-FEAT-070
            "mocap_volume_token",
            "mocap_camera_count",
            "mocap_capture_fps",
            "mocap_max_rmse_mm",
            "mocap_max_foot_skate_mm",
            "mocap_volume_cleared",
            # PM-FEAT-071
            "high_speed_token",
            "high_speed_peak_fps",
            "high_speed_max_light_loss_stops",
            "high_speed_max_flicker_pct",
            "high_speed_max_temp_rise_c",
            "high_speed_total_offload_gb",
            "high_speed_cleared",
            # PM-FEAT-072
            "video_village_token",
            "video_village_links_count",
            "video_village_monitors_count",
            "video_village_max_sdi_loss_db",
            "video_village_st2110_util_pct",
            "video_village_max_latency_ms",
            "video_village_max_delta_e",
            "video_village_cleared",
            # PM-FEAT-073
            "grip_crane_token",
            "grip_crane_min_tip_sf",
            "grip_crane_max_ground_kpa",
            "grip_crane_max_boom_sag_mm",
            "grip_crane_max_head_util_pct",
            "grip_crane_max_transmissibility",
            "grip_crane_cleared",
            # PM-FEAT-074
            "set_construction_token",
            "scenic_min_struct_sf",
            "scenic_max_deflection_ratio",
            "scenic_total_ballast_kg",
            "scenic_hvac_cooling_tons",
            "scenic_stage_noise_dba",
            "scenic_nfpa701_cleared",
            "set_construction_cleared",
            # PM-FEAT-075
            "production_sound_token",
            "sound_max_rt60_sec",
            "sound_min_dr_ratio_db",
            "sound_max_noise_floor_dba",
            "sound_min_dialogue_snr_db",
            "sound_max_phase_delay_ms",
            "sound_total_storage_gb",
            "production_sound_cleared",
            # PM-FEAT-076
            "content_security_token",
            "tpn_compliance_score",
            "tpn_embargo_tier",
            "tpn_min_sightline_gsd_mm",
            "tpn_max_wm_extract_sec",
            "tpn_max_vmaf_delta",
            "tpn_nda_seal_coverage_pct",
            "content_security_cleared",
            # PM-FEAT-077
            "set_medic_token",
            "medic_max_wbgt_eff_c",
            "medic_min_wind_chill_c",
            "medic_max_noise_dose_pct",
            "medic_max_peak_dbc",
            "medic_max_ems_eta_min",
            "medic_hydration_liters_hr",
            "set_medic_cleared",
            # PM-FEAT-078
            "ocio_aces_token",
            "ocio_min_ssi_score",
            "ocio_min_tlci_score",
            "ocio_max_matrix_cond",
            "ocio_max_gamut_excursion",
            "ocio_min_cv_per_stop",
            "ocio_aces_version",
            "ocio_aces_cleared",
            # PM-FEAT-079
            "transportation_fleet_token",
            "fleet_vehicle_count",
            "fleet_max_gvwr_util_pct",
            "fleet_max_hos_drive_hr",
            "fleet_min_clearance_m",
            "fleet_max_unit_move_min",
            "fleet_total_co2e_kg",
            "transportation_fleet_cleared",
            # PM-FEAT-080
            "camera_exposure_token",
            "exposure_max_ev_error",
            "exposure_min_snr_18_db",
            "exposure_min_dr_stops",
            "exposure_max_nd_od",
            "exposure_max_airy_ratio",
            "exposure_max_pan_judder",
            "camera_exposure_cleared",
            # NLE export skip diagnostics metadata
            "nle_export_skipped_details",
        )
        required_recent_artifacts = (
            # PM-FEAT-047
            "rights_claims_manifest.json",
            # PM-FEAT-048
            "power_dmx_sustainability.json",
            # PM-FEAT-049
            "vfx_turnover_manifest.json",
            "vfx_pull_list.ale",
            "vfx_shotgrid_bids.csv",
            "vfx_turnover_brief.md",
            # PM-FEAT-050
            "insurance_wrap_manifest.json",
            "wrap_actuals_variance.csv",
            "guild_fringe_coi_checklist.md",
            # PM-FEAT-051
            "editorial_conform_manifest.json",
            "vast_4_2_ad_tag.xml",
            "conform_reconciliation_edl.edl",
            "channel_trafficking_matrix.csv",
            "editorial_conform_brief.md",
            # PM-FEAT-052
            "brand_revision_manifest.json",
            "brand_safety_scorecard.csv",
            "revision_patch_audit.md",
            "revision_patch_bundle.patch.json",
            # PM-FEAT-053
            "dco_campaign_matrix.json",
            "dco_trafficking_feed.csv",
            "dco_variant_assembly.fcpxml",
            "dco_campaign_brief.md",
            # PM-FEAT-054
            "audio_aaf_turnover.json",
            "pro_tools_track_sheet.csv",
            "picture_lock_changelist.edl",
            "audio_turnover_spec.md",
            # PM-FEAT-055
            "equipment_rental_manifest.json",
            "camera_ge_rental_po.csv",
            "prep_house_checkout_checklist.md",
            "truck_pack_load_sheet.csv",
            # PM-FEAT-056
            "casting_hmu_manifest.json",
            "sag_session_residual_ledger.csv",
            "hmu_continuity_bible.md",
            "talent_call_times_schedule.csv",
            # PM-FEAT-057
            "temporal_identity_manifest.json",
            "cross_shot_identity_matrix.csv",
            "temporal_retake_triage.md",
            "anchor_lineage_graph.json",
            # PM-FEAT-058
            "crew_payroll_comms_manifest.json",
            "crew_deal_memos_overtime.csv",
            "walkie_ifb_channel_plan.csv",
            "crew_wrap_payroll_summary.md",
            # PM-FEAT-059
            "product_packshot_manifest.json",
            "sku_dimensional_scale_matrix.csv",
            "pbr_shader_lookdev.mtl",
            "packshot_qc_brief.md",
            # PM-FEAT-060
            "production_finance_manifest.json",
            "po_encumbrance_ledger.csv",
            "milestone_invoice_schedule.csv",
            "cashflow_ledger_qbo.iif",
            "tax_incentive_rebate_report.md",
            # PM-FEAT-061
            "stunt_sfx_manifest.json",
            "rigging_load_physics.csv",
            "sfx_cue_trigger_sheet.csv",
            "stunt_coordinator_tech_plan.md",
            # PM-FEAT-062
            "attention_saliency_manifest.json",
            "saliency_fixation_heatmap.csv",
            "abcd_hook_scorecard.csv",
            "creative_attention_brief.md",
            # PM-FEAT-063
            "storyboard_layer_stack.json",
            "layer_matte_inventory.csv",
            "storyboard_layered_plate.svg",
            "layer_split_comp_brief.md",
            # PM-FEAT-064
            "post_schedule_manifest.json",
            "post_critical_path_gantt.csv",
            "finishing_suite_bookings.ics",
            "post_production_calendar.md",
            # PM-FEAT-065
            "picture_car_manifest.json",
            "convoy_spacing_physics.csv",
            "insert_trailer_load_sheet.csv",
            "rolling_roadblock_itc.md",
            # PM-FEAT-066
            "volumetric_scan_manifest.json",
            "point_cloud_density_matrix.csv",
            "cross_polarized_albedo.md",
            "digital_double_turnover.csv",
            # PM-FEAT-067
            "underwater_marine_manifest.json",
            "hydrodynamic_light_absorption.csv",
            "diver_safety_roster.csv",
            "underwater_housing_spec.md",
            # PM-FEAT-068
            "meteorological_forecast_manifest.json",
            "solar_ephemeris_tracking.csv",
            "atmospheric_effects_log.csv",
            "magic_hour_schedule.md",
            # PM-FEAT-069
            "rf_spectrum_manifest.json",
            "rf_frequency_coordination.csv",
            "genlock_sync_topology.csv",
            "rf_coordination_brief.md",
            # PM-FEAT-070
            "mocap_volume_manifest.json",
            "skeleton_retarget_rig.bvh",
            "mocap_marker_calibration.csv",
            "mocap_stage_tech_brief.md",
            # PM-FEAT-071
            "high_speed_tabletop_manifest.json",
            "phantom_ram_trigger_schedule.csv",
            "flicker_ballast_thermal_audit.csv",
            "tabletop_high_speed_brief.md",
            # PM-FEAT-072
            "video_village_signal_manifest.json",
            "sdi_st2110_routing_matrix.csv",
            "monitor_calibration_ledger.csv",
            "dit_signal_topology_brief.md",
            # PM-FEAT-073
            "grip_crane_manifest.json",
            "crane_boom_stability_physics.csv",
            "dolly_stabilizer_head_schedule.csv",
            "key_grip_crane_tech_brief.md",
            # PM-FEAT-074
            "set_construction_manifest.json",
            "scenic_platform_flat_loads.csv",
            "nfpa701_hvac_thermal_audit.csv",
            "construction_coordinator_brief.md",
            # PM-FEAT-075
            "production_sound_manifest.json",
            "boom_lav_acoustic_matrix.csv",
            "bwf_ixml_sound_report.xml",
            "production_sound_mixer_brief.md",
            # PM-FEAT-076
            "content_security_tpn_manifest.json",
            "tpn_access_nda_seal_ledger.csv",
            "forensic_watermark_sightline_audit.csv",
            "mpa_tpn_security_brief.md",
            # PM-FEAT-077
            "set_medic_health_manifest.json",
            "wbgt_noise_dosimetry_ledger.csv",
            "ems_trauma_response_plan.csv",
            "set_medic_emergency_brief.md",
            # PM-FEAT-078
            "ocio_aces_pipeline_manifest.json",
            "aces_pipeline_config.ocio",
            "camera_spectral_metamerism_matrix.csv",
            "ocio_color_pipeline_brief.md",
            # PM-FEAT-079
            "transportation_fleet_manifest.json",
            "basecamp_fleet_route.geojson",
            "fleet_hos_axle_ledger.csv",
            "transportation_captain_brief.md",
            # PM-FEAT-080
            "camera_exposure_manifest.json",
            "sensor_exposure_snr_ledger.csv",
            "mattebox_filter_pack_order.csv",
            "dp_exposure_photometry_brief.md",
        )
        missing_safe_keys = [k for k in required_safe_tokens if k not in SAFE_KEYS]
        vault_lower = {k.lower() for k in EXACT_ARTIFACT_DEPARTMENT_MAP}
        known_lower = {a.lower() for a in KNOWN_PRODUCTION_ARTIFACTS}
        missing_recent_artifacts = [
            a for a in required_recent_artifacts
            if a not in KNOWN_PRODUCTION_ARTIFACTS and a.lower() not in known_lower
        ]
        required_extensions = (
            ".ale",
            ".usda",
            ".chan",
            ".otio",
            ".patch.json",
            ".dctl",
            ".ass",
            ".ttml",
            ".kml",
            ".gpx",
            ".cdl",
            ".cube",
            ".sh",
            ".mtl",
            ".iif",
            ".ics",
            ".bvh",
            ".ocio",
            ".geojson",
        )
        missing_extensions = [
            ext for ext in required_extensions if ext not in DISCOVERABLE_ARTIFACT_EXTENSIONS
        ]
        missing_from_vault = [
            a for a in KNOWN_PRODUCTION_ARTIFACTS
            if a not in EXACT_ARTIFACT_DEPARTMENT_MAP and a.lower() not in vault_lower
        ]
        extra_in_vault = [
            k for k in EXACT_ARTIFACT_DEPARTMENT_MAP
            if k not in KNOWN_PRODUCTION_ARTIFACTS and k.lower() not in known_lower
        ]
        from omni_director.cli import _OPTIONAL_SUBSYSTEM_SPECS

        cli_spec_artifacts = [
            art_spec[1]
            for sub_cfg in _OPTIONAL_SUBSYSTEM_SPECS.values()
            for art_spec in sub_cfg.get("artifacts", {}).values()
            if isinstance(art_spec, (tuple, list)) and len(art_spec) >= 2
        ]
        missing_cli_spec_artifacts = [
            fname for fname in cli_spec_artifacts
            if fname not in KNOWN_PRODUCTION_ARTIFACTS and fname.lower() not in known_lower
        ]
        count_drift_issues = []
        if len(KNOWN_PRODUCTION_ARTIFACTS) != len(set(KNOWN_PRODUCTION_ARTIFACTS)):
            _seen_arts: set[str] = set()
            _dup_arts = sorted({a for a in KNOWN_PRODUCTION_ARTIFACTS if a in _seen_arts or _seen_arts.add(a)})
            count_drift_issues.append(
                f"duplicate entries in KNOWN_PRODUCTION_ARTIFACTS: {', '.join(_dup_arts)}"
            )
        if len(KNOWN_PRODUCTION_ARTIFACTS) < 306:
            count_drift_issues.append(
                f"KNOWN_PRODUCTION_ARTIFACTS count {len(KNOWN_PRODUCTION_ARTIFACTS)} < expected 306"
            )
        if len(SAFE_KEYS) < 328:
            count_drift_issues.append(
                f"SAFE_KEYS count {len(SAFE_KEYS)} < expected 328"
            )
        if len(cli_spec_artifacts) < 105:
            count_drift_issues.append(
                f"CLI spec artifacts count {len(cli_spec_artifacts)} < expected 105"
            )
        if (
            not missing_safe_keys
            and not missing_recent_artifacts
            and not missing_extensions
            and not missing_from_vault
            and not extra_in_vault
            and not missing_cli_spec_artifacts
            and not count_drift_issues
        ):
            checks.append(DiagnosticCheck(
                name="artifact_telemetry_parity",
                status=CheckStatus.PASS,
                message=(
                    f"Telemetry & BagIt vault parity verified "
                    f"({len(KNOWN_PRODUCTION_ARTIFACTS)} artifacts, {len(SAFE_KEYS)} safe keys, "
                    f"{len(cli_spec_artifacts)} CLI spec artifacts)"
                ),
                details={
                    "known_artifacts": len(KNOWN_PRODUCTION_ARTIFACTS),
                    "exact_vault_entries": len(EXACT_ARTIFACT_DEPARTMENT_MAP),
                    "safe_keys_count": len(SAFE_KEYS),
                    "cli_spec_artifacts_count": len(cli_spec_artifacts),
                },
            ))
        else:
            issues = []
            if missing_safe_keys:
                issues.append(f"missing SAFE_KEYS: {', '.join(missing_safe_keys)}")
            if missing_recent_artifacts:
                issues.append(f"missing KNOWN_PRODUCTION_ARTIFACTS: {', '.join(missing_recent_artifacts)}")
            if missing_extensions:
                issues.append(f"missing DISCOVERABLE_ARTIFACT_EXTENSIONS: {', '.join(missing_extensions)}")
            if missing_from_vault:
                issues.append(f"unmapped artifacts in EXACT_ARTIFACT_DEPARTMENT_MAP: {', '.join(missing_from_vault)}")
            if extra_in_vault:
                issues.append(f"extra entries in EXACT_ARTIFACT_DEPARTMENT_MAP: {', '.join(extra_in_vault)}")
            if missing_cli_spec_artifacts:
                issues.append(
                    f"CLI _OPTIONAL_SUBSYSTEM_SPECS artifacts missing from KNOWN_PRODUCTION_ARTIFACTS: "
                    f"{', '.join(missing_cli_spec_artifacts)}"
                )
            if count_drift_issues:
                issues.extend(count_drift_issues)
            checks.append(DiagnosticCheck(
                name="artifact_telemetry_parity",
                status=CheckStatus.FAIL,
                message=f"Telemetry/BagIt vault parity drift detected: {'; '.join(issues)}",
                remediation="Align telemetry.SAFE_KEYS, telemetry.KNOWN_PRODUCTION_ARTIFACTS, archive_vault.EXACT_ARTIFACT_DEPARTMENT_MAP, and cli._OPTIONAL_SUBSYSTEM_SPECS.",
                details={
                    "missing_safe_keys": missing_safe_keys,
                    "missing_recent_artifacts": missing_recent_artifacts,
                    "missing_extensions": missing_extensions,
                    "missing_from_vault": missing_from_vault,
                    "extra_in_vault": extra_in_vault,
                    "missing_cli_spec_artifacts": missing_cli_spec_artifacts,
                    "count_drift_issues": count_drift_issues,
                },
            ))
    except Exception as e:
        checks.append(DiagnosticCheck(
            name="artifact_telemetry_parity",
            status=CheckStatus.FAIL,
            message=f"Failed to verify telemetry/BagIt vault parity: {e}",
            remediation="Ensure omni_director.telemetry and omni_director.tools.archive_vault import cleanly.",
        ))

    # 10. Version metadata parity check across package metadata, core modules, dynamically discovered HUDs, and daily council runner
    try:
        import tomllib
        import omni_director as _pkg_root
        import omni_director.schemas as _schemas_mod
        from omni_director.tools import drone_flight as _drone_mod
        from omni_director.tools import html_compiler as _html_mod

        init_ver = str(getattr(_pkg_root, "__version__", "") or "").strip()
        schemas_ver = str(getattr(_schemas_mod, "__version__", "") or "").strip()
        pkg_root = Path(__file__).resolve().parent
        repo_root = pkg_root.parent
        pyproject_path = repo_root / "pyproject.toml"
        pyproject_ver: Optional[str] = None
        if pyproject_path.is_file():
            with pyproject_path.open("rb") as fh:
                pyproject_data = tomllib.load(fh)
            pyproject_ver = str(pyproject_data.get("project", {}).get("version", "") or "").strip()

        tools_dir = pkg_root / "tools"
        discovered_hud_modules: List[tuple[int, str, Path]] = []
        if tools_dir.is_dir():
            for _hud_path in tools_dir.glob("html_hud_v2*.py"):
                _m_hud = re.fullmatch(r"html_hud_v(\d+)\.py", _hud_path.name)
                if not _m_hud:
                    continue
                _hud_ver_num = int(_m_hud.group(1))
                if _hud_ver_num >= 229:
                    discovered_hud_modules.append((_hud_ver_num, _hud_path.stem, _hud_path))
        discovered_hud_modules.sort(key=lambda item: item[0])

        versions_found: Dict[str, str] = {
            "init": init_ver,
            "schemas": schemas_ver,
            "doctor_runtime": str(DEFAULT_DOCTOR_VERSION or "").strip(),
            "drone_flight_runtime": str(getattr(_drone_mod, "_OMNI_VERSION", "") or "").strip(),
            "html_compiler_runtime": str(getattr(_html_mod, "__version__", "") or "").strip(),
        }
        stale_hud_issues: Dict[str, List[str]] = {}
        for _, _hud_stem, _hud_path in discovered_hud_modules:
            _hud_mod = importlib.import_module(f"omni_director.tools.{_hud_stem}")
            versions_found[f"{_hud_stem}_runtime"] = str(getattr(_hud_mod, "__version__", "") or "").strip()
            _hud_text = _hud_path.read_text(encoding="utf-8")
            _hud_issues: List[str] = []
            if not re.search(
                r"from\s+omni_director\.schemas\s+import\s+[^\n]*\b__version__\b",
                _hud_text,
            ):
                _hud_issues.append("missing `from omni_director.schemas import __version__`")
            _quoted_vers = re.findall(r"""["']v?(\d+\.\d+\.\d+)["']""", _hud_text)
            if _quoted_vers:
                _hud_issues.append(
                    f"hardcoded version literal(s): {', '.join(sorted(set(_quoted_vers)))}"
                )
            if _hud_issues:
                stale_hud_issues[_hud_path.name] = _hud_issues

        if pyproject_ver is not None:
            versions_found["pyproject"] = pyproject_ver

        doctor_src_path = Path(__file__).resolve()
        if doctor_src_path.is_file():
            m_doc = re.search(
                r'^\s*DEFAULT_DOCTOR_VERSION\s*=\s*"(\d+\.\d+\.\d+)"',
                doctor_src_path.read_text(encoding="utf-8"),
                re.MULTILINE,
            )
            if m_doc:
                versions_found["doctor_fallback"] = m_doc.group(1)

        drone_src_path = pkg_root / "tools" / "drone_flight.py"
        if drone_src_path.is_file():
            m_drone = re.search(
                r'^\s*_OMNI_VERSION\s*=\s*"(\d+\.\d+\.\d+)"',
                drone_src_path.read_text(encoding="utf-8"),
                re.MULTILINE,
            )
            if m_drone:
                versions_found["drone_flight_fallback"] = m_drone.group(1)

        imf_src_path = pkg_root / "tools" / "imf_dcp_packager.py"
        if imf_src_path.is_file():
            imf_matches = re.findall(
                r"OmniMovieDirector/(\d+\.\d+\.\d+)",
                imf_src_path.read_text(encoding="utf-8"),
            )
            if imf_matches:
                imf_unique = sorted(set(imf_matches))
                versions_found["imf_dcp_packager"] = (
                    imf_unique[0] if len(imf_unique) == 1 else ",".join(imf_unique)
                )

        html_src_path = pkg_root / "tools" / "html_compiler.py"
        if html_src_path.is_file():
            m_html = re.search(
                r"Storyboard UI Generator \(v(\d+\.\d+\.\d+)\)",
                html_src_path.read_text(encoding="utf-8"),
            )
            if m_html:
                versions_found["html_compiler_header"] = m_html.group(1)

        daily_council_path = repo_root / "scripts" / "run_daily_council.py"
        if daily_council_path.is_file():
            dc_text = daily_council_path.read_text(encoding="utf-8")
            m_dc_doc = re.search(r"Omni Movie Director \(v(\d+\.\d+\.\d+)\)", dc_text)
            if m_dc_doc:
                versions_found["run_daily_council_doc"] = m_dc_doc.group(1)
            dc_fallbacks = re.findall(
                r'getattr\(omni_director,\s*"__version__",\s*"(\d+\.\d+\.\d+)"\)',
                dc_text,
            )
            if dc_fallbacks:
                dc_unique = sorted(set(dc_fallbacks))
                versions_found["run_daily_council_fallback"] = (
                    dc_unique[0] if len(dc_unique) == 1 else ",".join(dc_unique)
                )

        distinct = {v for v in versions_found.values() if v}
        missing_sources = [k for k, v in versions_found.items() if not v]
        _ver_nums = [int(part) for part in init_ver.split(".")[:2] if part.isdigit()]
        _expected_min_huds = max(11, _ver_nums[1] - 29 + 1) if len(_ver_nums) >= 2 and _ver_nums[0] == 2 else 11
        _expected_min_sources = 12 + _expected_min_huds
        _discovered_hud_names = ", ".join(path.name for _, _, path in discovered_hud_modules)

        if stale_hud_issues:
            checks.append(DiagnosticCheck(
                name="version_metadata_parity",
                status=CheckStatus.FAIL,
                message=f"Active HUD version drift/hardcoded literals detected: {stale_hud_issues}",
                remediation=(
                    f"Ensure all discovered HUD modules ({_discovered_hud_names}) import `__version__` from `omni_director.schemas` "
                    "with zero hardcoded version string literals."
                ),
                details={"versions_found": versions_found, "stale_hud_issues": stale_hud_issues},
            ))
        elif len(discovered_hud_modules) < _expected_min_huds or (
            pyproject_ver is not None and len(versions_found) < _expected_min_sources
        ):
            checks.append(DiagnosticCheck(
                name="version_metadata_parity",
                status=CheckStatus.FAIL,
                message=(
                    f"Insufficient version metadata sources discovered: {len(versions_found)} sources / "
                    f"{len(discovered_hud_modules)} HUD modules (expected >= {_expected_min_sources} sources / "
                    f">= {_expected_min_huds} HUD modules for v{init_ver})"
                ),
                remediation=(
                    "Ensure all html_hud_v2*.py (>= v229) modules and core version sources exist and expose `__version__`."
                ),
                details=versions_found,
            ))
        elif len(distinct) == 1 and not missing_sources and pyproject_ver is not None:
            ver_str = next(iter(distinct))
            checks.append(DiagnosticCheck(
                name="version_metadata_parity",
                status=CheckStatus.PASS,
                message=(
                    f"Version metadata aligned across {len(versions_found)} sources ({ver_str})"
                ),
                details=versions_found,
            ))
        elif len(distinct) > 1 or missing_sources:
            checks.append(DiagnosticCheck(
                name="version_metadata_parity",
                status=CheckStatus.FAIL,
                message=f"Version metadata mismatch detected: {versions_found}",
                remediation=(
                    "Align version across pyproject.toml, __init__.py, schemas.py, doctor.py, "
                    "drone_flight.py, imf_dcp_packager.py, html_compiler.py, dynamically discovered "
                    f"HUD modules ({_discovered_hud_names}), and scripts/run_daily_council.py."
                ),
                details=versions_found,
            ))
        else:
            checks.append(DiagnosticCheck(
                name="version_metadata_parity",
                status=CheckStatus.WARN,
                message=f"pyproject.toml not found at {pyproject_path}; runtime sources aligned at {init_ver}",
                details=versions_found,
            ))
    except Exception as e:
        checks.append(DiagnosticCheck(
            name="version_metadata_parity",
            status=CheckStatus.FAIL,
            message=f"Failed to verify version metadata parity: {e}",
            remediation="Ensure pyproject.toml, omni_director/__init__.py, and omni_director/schemas.py expose valid version strings.",
        ))

    pass_count = sum(1 for c in checks if c.status == CheckStatus.PASS)
    warn_count = sum(1 for c in checks if c.status == CheckStatus.WARN)
    fail_count = sum(1 for c in checks if c.status == CheckStatus.FAIL)

    passed = (fail_count == 0)
    has_warnings = (warn_count > 0)
    summary = f"Doctor check complete: {pass_count} passed, {warn_count} warnings, {fail_count} failures."

    return DoctorReport(
        version=DEFAULT_DOCTOR_VERSION,
        checks=checks,
        passed=passed,
        has_warnings=has_warnings,
        timestamp=datetime.now(timezone.utc).isoformat(),
        summary=summary,
    )


if __name__ == "__main__":
    import sys
    report = run_doctor()
    print(f"--- Omni Director System Doctor (v{report.version}) ---")
    for check in report.checks:
        print(f"[{check.status.value}] {check.name}: {check.message}")
        if check.remediation:
            print(f"  Remediation: {check.remediation}")
    print("Status:", "PASSED" if report.passed else "FAILED")
    sys.exit(0 if report.passed else 1)
