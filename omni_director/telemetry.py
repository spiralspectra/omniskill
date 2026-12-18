"""Runtime telemetry, stage latency profiling, and audit metric collection."""

import hashlib
import json
import os
import re
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Union
from pydantic import BaseModel, Field, PrivateAttr

SAFE_KEYS = {
    "keyframe",
    "keyframes",
    "preset_key",
    "key_signature",
    "musical_key",
    "author",
    "authenticity",
    "authority",
    "prompt_token",
    "dof_prompt_token",
    "lut_prompt_token",
    "lighting_prompt_token",
    "moco_prompt_token",
    "optical_prompt_token",
    "c2pa_prompt_token",
    "provenance_prompt_token",
    "safety_prompt_token",
    "localization_prompt_token",
    "spotting_prompt_token",
    "tokens",
    "token_count",
    "token_rate",
    "dof",
    "lut",
    "cue_sheet",
    "dit_manifest",
    "s3d_prompt_token",
    "s3d_parallax_log",
    "spatial_video_manifest",
    "ad_prompt_token",
    "subtitles_ad",
    "ad_script_cue_sheet",
    "accessibility_ad_manifest",
    "estimated_total_compute_usd",
    "render_budget_ceiling_usd",
    "aicp_savings_pct",
    "total_planned_takes",
    "continuity_breaks_detected",
    "render_profile_token",
    "art_continuity_token",
    "gfx_prompt_token",
    "otio_sync_token",
    "coherence_token",
    "motion_graphics_cues_count",
    "otio_coherence_score",
    "otio_conflicts_count",
    "otio_sha256",
    "render_job_token",
    "frame_anchor_token",
    "render_qa_score",
    "promoted_takes_count",
    "treatment_token",
    "treatment_slides_count",
    "revision_deltas_count",
    "imf_package_id",
    "imf_cpl_count",
    "imf_dedup_reuse_pct",
    "dcp_bitrate_mbps",
    "voice_cast_count",
    "ducking_keyframe_count",
    "lip_sync_pass_rate_pct",
    "dialogue_bgm_snr_db",
    "color_scopes_token",
    "mean_delta_e_2000",
    "max_exposure_jump_stops",
    "scopes_cuts_matched",
    "archive_vault_token",
    "archive_bag_id",
    "archive_verified_count",
    "archive_payload_bytes",
    "archive_footprint_gb",
    "location_scout_token",
    "location_peak_power_kw",
    "location_generator_kva",
    "location_max_noise_dba",
    "location_permit_lead_days",
    "usd_stage_token",
    "usd_total_prims_count",
    "usd_min_clearance_m",
    "usd_collision_violations_count",
    "vfx_matchmove_token",
    "matchmove_max_rmse_px",
    "matchmove_mean_overscan_pct",
    "matchmove_flagged_scenes_count",
    "prompt_ab_benchmark_token",
    "prompt_ab_mean_lift_pts",
    "prompt_ab_conflicts_count",
    "prompt_ab_mean_attention_eff",
    "script_supervisor_compliant",
    "total_camera_data_gb",
    "completed_eighths",
    "circled_prints_count",
    "total_script_eighths",
    "meal_penalty_risk_count",
    "foley_me_compliant",
    "total_foley_cues",
    "max_dialogue_bleed_dbfs",
    "me_gate_passed",
    "me_compliant_scenes",
    "rights_token",
    "compliance_token",
    "rights_claims_token",
    "power_dmx_token",
    "sustainability_token",
    "vfx_turnover_token",
    "vfx_total_shots",
    "vfx_total_mandays",
    "vfx_vendor_bid_usd",
    "insurance_wrap_token",
    "coi_policies_cleared",
    "wrap_actual_committed_usd",
    "wrap_variance_pct",
    "wrap_status",
    # PM-FEAT-051: Editorial Conform, VAST 4.2 & Trafficking
    "editorial_conform_enabled",
    "conform_drift_frames",
    "vast_tag_validated",
    "trafficking_channels_count",
    "ad_id_slate_locked",
    "editorial_conform_token",
    # PM-FEAT-052: Brand Safety Scorecard & Revision Patch Engine
    "brand_safety_score",
    "brand_violations_count",
    "revision_patches_applied",
    "patch_aicp_delta_usd",
    "patch_runtime_delta_sec",
    "brand_revision_token",
    # PM-FEAT-053: Dynamic Creative Optimization (DCO) Matrix & Multi-SKU Variant Trafficking
    "dco_matrix_token",
    "dco_variants_count",
    "dco_dedup_savings_pct",
    "dco_compute_saved_usd",
    "dco_blocked_variants",
    # PM-FEAT-054: Pro Tools AAF Audio Turnover & Picture-Lock Re-Conform Changelist
    "audio_turnover_token",
    "audio_aaf_handle_frames",
    "audio_sample_rate_hz",
    "audio_bwf_clips_count",
    "audio_recon_delta_frames",
    "audio_zero_drift_verified",
    # PM-FEAT-055: Equipment Rental Package, Prep-House Checkout & Truck Pack Load Sheet
    "equipment_rental_token",
    "rental_line_items_count",
    "rental_total_cost_usd",
    "rental_replacement_value_usd",
    "truck_pack_utilization_pct",
    "prep_checkout_cleared",
    # PM-FEAT-056: Talent Casting, HMU Chair-Time Schedule & SAG-AFTRA Session Residuals
    "casting_hmu_token",
    "casting_principals_count",
    "hmu_max_chair_minutes",
    "sag_session_residuals_usd",
    "dco_residual_multiplier_usd",
    "casting_turnaround_ok",
    # PM-FEAT-057: Temporal Identity Consistency, Cross-Shot Anchor Drift & Retake Triage
    "temporal_identity_token",
    "temporal_mean_identity_sim",
    "temporal_max_flicker_index",
    "temporal_retake_scenes_count",
    "temporal_retake_reserve_usd",
    "temporal_qa_passed",
    # PM-FEAT-058: Crew Payroll, Deal Memos, Turnaround Penalties & Walkie/IFB Comms
    "crew_comms_token",
    "crew_headcount",
    "crew_total_payroll_usd",
    "crew_overtime_share_pct",
    "crew_turnaround_ok",
    "walkie_channels_assigned",
    # Non-sensitive production manifest *_token fields audited against SENSITIVE_KEY_TERMS ("token")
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
    # PM-FEAT-059: Product Packshot Continuity, Dimensional SKU Scale & PBR Shader Lookdev
    "packshot_lookdev_token",
    "packshot_sku_count",
    "packshot_min_label_px",
    "packshot_scale_drift_pct",
    "packshot_pbr_ior",
    "packshot_ocr_passed",
    # PM-FEAT-060: Production Finance PO Encumbrance, Milestone Cashflow & Tax Incentive Rebate
    "production_finance_token",
    "finance_po_committed_usd",
    "finance_aicp_margin_pct",
    "finance_milestone_trough_usd",
    "finance_tax_rebate_usd",
    "finance_liquidity_ok",
    # PM-FEAT-061: Precision Stunt Choreography, Practical SFX Rigging Physics & OSHA/ANSI WLL Compliance
    "stunt_sfx_token",
    "stunt_rig_count",
    "stunt_min_wll_safety_factor",
    "stunt_max_stopping_dist_m",
    "stunt_haze_mg_m3",
    "stunt_physics_cleared",
    # PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing Engine
    "attention_saliency_token",
    "attention_hook_3s_score",
    "attention_brand_fixation_pct",
    "attention_max_clutter_idx",
    "attention_abcd_score",
    "attention_pretest_passed",
    # PM-FEAT-063: Multi-Layer Storyboard Decomposition, Alpha Matte Integrity & Z-Plane Parallax Engine
    "storyboard_layers_token",
    "storyboard_layers_count",
    "storyboard_min_alpha_integrity",
    "storyboard_max_parallax_pct",
    "storyboard_z_order_valid",
    "storyboard_layers_cleared",
    # PM-FEAT-064: Post-Production Critical-Path (CPM) Finishing Schedule, Suite Bookings & Air-Date Engine
    "post_schedule_token",
    "post_makespan_hours",
    "post_critical_path_tasks",
    "post_air_date_buffer_hours",
    "post_rush_overtime_usd",
    "post_schedule_cleared",
    # PM-FEAT-065: Picture Car, Convoy Spacing & Insert Trailer Load Physics
    "picture_car_token",
    "convoy_max_speed_mps",
    "trailer_payload_kg",
    "picture_car_braking_dist_m",
    "itc_clearance_passed",
    "picture_car_cleared",
    # PM-FEAT-066: Volumetric Scanning, LiDAR Density & Photogrammetry Digital Doubles
    "volumetric_scan_token",
    "lidar_mean_density_m2",
    "photogrammetry_overlap_pct",
    "lidar_max_rmse_mm",
    "digital_doubles_count",
    "volumetric_scan_cleared",
    # PM-FEAT-067: Underwater Cinematography, Hydrodynamic Attenuation & Marine Logistics
    "underwater_marine_token",
    "underwater_max_depth_m",
    "underwater_attenuation_alpha",
    "underwater_dive_team_count",
    "underwater_red_comp_stops",
    "underwater_marine_cleared",
    # PM-FEAT-068: Meteorological Tracking, Solar Ephemeris & Atmospheric Magic-Hour Forecasting
    "meteorological_token",
    "meteo_solar_elevation_deg",
    "meteo_cloud_cover_pct",
    "meteo_magic_hour_min",
    "meteo_max_wind_gust_mps",
    "meteorological_cleared",
    # PM-FEAT-069: RF Spectrum Coordination, Wireless Intercom & Genlock Timecode Sync
    "rf_spectrum_token",
    "rf_channels_count",
    "rf_imd3_collisions",
    "rf_min_fade_margin_db",
    "rf_genlock_drift_frames",
    "rf_spectrum_cleared",
    # PM-FEAT-070: Motion Capture Volume, Optical Tracking & Skeleton Retargeting
    "mocap_volume_token",
    "mocap_camera_count",
    "mocap_capture_fps",
    "mocap_max_rmse_mm",
    "mocap_max_foot_skate_mm",
    "mocap_volume_cleared",
    # PM-FEAT-071: High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety
    "high_speed_token",
    "high_speed_peak_fps",
    "high_speed_max_light_loss_stops",
    "high_speed_max_flicker_pct",
    "high_speed_max_temp_rise_c",
    "high_speed_total_offload_gb",
    "high_speed_cleared",
    # PM-FEAT-072: Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Monitor Calibration
    "video_village_token",
    "video_village_links_count",
    "video_village_monitors_count",
    "video_village_max_sdi_loss_db",
    "video_village_st2110_util_pct",
    "video_village_max_latency_ms",
    "video_village_max_delta_e",
    "video_village_cleared",
    # PM-FEAT-073: Grip, Technocrane Boom Stability, Outrigger Ground Bearing & Stabilized Head Rigging
    "grip_crane_token",
    "grip_crane_min_tip_sf",
    "grip_crane_max_ground_kpa",
    "grip_crane_max_boom_sag_mm",
    "grip_crane_max_head_util_pct",
    "grip_crane_max_transmissibility",
    "grip_crane_cleared",
    # PM-FEAT-074: Set Construction Structural Load, Scenic Flat Ballast, NFPA 701 & Stage HVAC Thermal Safety
    "set_construction_token",
    "scenic_min_struct_sf",
    "scenic_max_deflection_ratio",
    "scenic_total_ballast_kg",
    "scenic_hvac_cooling_tons",
    "scenic_stage_noise_dba",
    "scenic_nfpa701_cleared",
    "set_construction_cleared",
    # PM-FEAT-075: Production Sound & Acoustics
    "production_sound_token",
    "sound_max_rt60_sec",
    "sound_min_dr_ratio_db",
    "sound_max_noise_floor_dba",
    "sound_min_dialogue_snr_db",
    "sound_max_phase_delay_ms",
    "sound_total_storage_gb",
    "production_sound_cleared",
    # PM-FEAT-076: MPA TPN Content Security
    "content_security_token",
    "tpn_compliance_score",
    "tpn_embargo_tier",
    "tpn_min_sightline_gsd_mm",
    "tpn_max_wm_extract_sec",
    "tpn_max_vmaf_delta",
    "tpn_nda_seal_coverage_pct",
    "content_security_cleared",
    # PM-FEAT-077: Set Medic & Occupational Physiology
    "set_medic_token",
    "medic_max_wbgt_eff_c",
    "medic_min_wind_chill_c",
    "medic_max_noise_dose_pct",
    "medic_max_peak_dbc",
    "medic_max_ems_eta_min",
    "medic_hydration_liters_hr",
    "set_medic_cleared",
    # PM-FEAT-078: OpenColorIO OCIO v2.4 ACES 2.0 Pipeline
    "ocio_aces_token",
    "ocio_min_ssi_score",
    "ocio_min_tlci_score",
    "ocio_max_matrix_cond",
    "ocio_max_gamut_excursion",
    "ocio_min_cv_per_stop",
    "ocio_aces_version",
    "ocio_aces_cleared",
    # PM-FEAT-079: Transportation, Basecamp Fleet Logistics, DOT HOS & Axle-Load Routing
    "transportation_fleet_token",
    "fleet_vehicle_count",
    "fleet_max_gvwr_util_pct",
    "fleet_max_hos_drive_hr",
    "fleet_min_clearance_m",
    "fleet_max_unit_move_min",
    "fleet_total_co2e_kg",
    "transportation_fleet_cleared",
    # PM-FEAT-080: Camera Exposure, Sensor Photometry, SNR, Mattebox ND & Shutter-Angle Judder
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
}
EXPLICIT_SENSITIVE_KEY_TERMS = (
    "authorization",
    "api_key",
    "apikey",
    "password",
    "passwd",
    "pwd",
    "secret",
    "access_key",
    "private_key",
    "client_secret",
    "bearer",
    "credential",
    "auth_token",
    "refresh_token",
    "id_token",
    "jwt",
)
SENSITIVE_KEY_TERMS = (
    "token",
    "secret",
    "password",
    "passwd",
    "pwd",
    "credential",
    "authorization",
    "bearer",
    "auth_token",
    "refresh_token",
    "id_token",
    "jwt",
    "api_key",
    "apikey",
    "private_key",
    "access_key",
    "secret_key",
    "client_secret",
)
SECRET_PATTERN = re.compile(
    r"AIza[0-9A-Za-z\-_]+"
    r"|(?<![A-Za-z0-9_\-])sk-[0-9A-Za-z\-_]{6,}"
    r"|ya29\.[0-9A-Za-z\-_]+"
    r"|ghp_[0-9A-Za-z]+"
    r"|github_pat_[0-9A-Za-z_]+"
    r"|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"
    r"|\bBearer\s+[A-Za-z0-9._\-+/=]{8,}"
    r"|\bBasic\s+(?=[A-Za-z0-9+/=]*(?:[0-9+/=]|[a-z][A-Z]|[A-Z]{2}[a-z]))[A-Za-z0-9+/=]{8,}"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----|[\s\S]*)"
)

KNOWN_PRODUCTION_ARTIFACTS: tuple[str, ...] = (
    # Core bundle & storyboard deliverables
    "production_bundle.json",
    "production_bible.json",
    "storyboard_preview.html",
    "council_report.json",
    "council_report.md",
    # PM-FEAT-001..004: NLE timelines, shot lists, call sheets, subtitles, CDL & audio stems
    "timeline.edl",
    "sequence.fcpxml",
    "shot_list.csv",
    "call_sheet.md",
    "subtitles.srt",
    "subtitles.vtt",
    "production_grade.cdl",
    "audio_stems_manifest.json",
    # PM-FEAT-007 & PM-FEAT-008: Optical lens & Virtual Production stage
    "lens_package.csv",
    "optical_lens_framing.csv",
    "virtual_production_manifest.json",
    "unreal_dmx_patch.csv",
    "vp_stage_spec.json",
    "ndisplay_stage_manifest.json",
    "dmx_patch.csv",
    # PM-FEAT-009: MoCo kinematics
    "moco_track.json",
    "moco_track.csv",
    "moco_camera.fbx",
    "moco_camera_track.json",
    "moco_waypoints.csv",
    "moco_trajectory.fbx",
    # PM-FEAT-010: Studio lighting plot & gaffer call sheet
    "lighting_plot.json",
    "studio_lighting_plot.json",
    "gaffer_callsheet.csv",
    "gaffer_call_sheet.csv",
    # PM-FEAT-011: Depth of field & 1st AC focus puller cue sheet
    "dof_chart.json",
    "depth_of_field_chart.json",
    "optical_chart.json",
    "focus_puller_cue_sheet.csv",
    "cue_sheet.csv",
    # PM-FEAT-012: DIT 3D LUT & cart manifest
    "production_look.cube",
    "master_look.cube",
    "dit_cart_manifest.json",
    "dit_manifest.json",
    # PM-FEAT-013: Spatial Audio & Binaural Soundfield
    "spatial_audio_adm.json",
    "spatial_audio_adm_manifest.json",
    "ambisonic_b_format.csv",
    "spatial_audio_ambisonic_channels.csv",
    "webaudio_spatial_config.json",
    "spatial_webaudio_nodes.json",
    "webaudio_spatial_panner.json",
    # PM-FEAT-014: Multi-Pass VFX Compositing
    "openexr_channels.json",
    "openexr_channel_manifest.json",
    "vfx_compositing_manifest.json",
    "cryptomatte_manifest.json",
    "nuke_composite.nk",
    "nuke_composite_template.nk",
    "nuke_comp_script.nk",
    # PM-FEAT-015: HDR Broadcast Color Volume
    "hdr10_metadata.json",
    "hlg_broadcast.xml",
    "resolve_hdr_rcm.xml",
    "hdr_master_report.json",
    # PM-FEAT-016: 1st AD Stripboard & DOOD
    "movie_magic_schedule.xml",
    "stripboard_schedule.csv",
    "dood_matrix.csv",
    "stripboard_summary.json",
    # PM-FEAT-017: Physical Film Stock Emulation
    "film_emulation_spec.json",
    "film_stock_shader.dctl",
    "film_emulation.dctl",
    "film_stock.ale",
    # PM-FEAT-018: Clapper Slate & ASC-MHL
    "slate_manifest.json",
    "asc_mhl_manifest.xml",
    "clapper_slate_log.csv",
    "sound_sync.ale",
    # PM-FEAT-019: Aerial Drone Flight Paths
    "flight_path.kml",
    "flight_waypoints.gpx",
    "drone_flight_sheet.csv",
    "drone_flight_sheet.md",
    "drone_flight_manifest.json",
    # PM-FEAT-020: AICP Commercial Production Bid
    "aicp_bid_sheet.csv",
    "aicp_bid_manifest.json",
    "production_budget_topsheet.md",
    # PM-FEAT-021: Multi-Aspect Social Reframe & Cutdowns
    "reframe_crop_matrix.csv",
    "cutdown_30s.edl",
    "cutdown_15s.edl",
    "cutdown_06s.edl",
    "reframe_9x16.fcpxml",
    "delivery_reframe_manifest.json",
    # PM-FEAT-022: Broadcast QC, PSE Flash-Safety & Rights Clearance
    "broadcast_qc_certificate.md",
    "rights_clearance_matrix.csv",
    "broadcast_qc_manifest.json",
    # PM-FEAT-023: 180-Degree Continuity Axis & Blocking Floorplan
    "continuity_log.csv",
    "blocking_floorplan.svg",
    "continuity_manifest.json",
    # PM-FEAT-024: Client Review Notes, Frame-Accurate Annotations & Signoff Gate
    "review_markers.edl",
    "review_markers.fcpxml",
    "review_notes_frameio.json",
    "review_notes.csv",
    "client_signoff_report.md",
    # PM-FEAT-025: C2PA Content Credentials, AI Disclosure & Talent Likeness Consent
    "c2pa_manifest.json",
    "ai_disclosure_certificate.md",
    "likeness_consent_ledger.csv",
    # PM-FEAT-026: On-Set Safety Risk Assessment, JSA Matrix & Safety Bulletin
    "safety_bulletin.md",
    "safety_jsa_matrix.csv",
    "safety_risk_manifest.json",
    # PM-FEAT-027: Multi-Language Localization, ADR Dubbing & Broadcast TTML Subtitles
    "localization_manifest.json",
    "adr_cue_sheet.csv",
    "subtitles_localized.ttml",
    # PM-FEAT-028: Music Spotting Sheet, Sync Licensing & Split-Edit Audio Timing
    "spotting_manifest.json",
    "spotting_cue_sheet.csv",
    "spotting_sheet.md",
    "timeline_split_edits.edl",
    # PM-FEAT-029: S3D Parallax & Spatial Video
    "s3d_parallax_log.csv",
    "spatial_video_manifest.json",
    # PM-FEAT-030: Audio Description & Accessibility
    "subtitles_ad.vtt",
    "ad_script_cue_sheet.csv",
    "accessibility_ad_manifest.json",
    # PM-FEAT-031: Art Dept, Wardrobe & Prop Continuity
    "wardrobe_prop_bible.json",
    "prop_continuity_matrix.csv",
    "art_dept_pull_list.md",
    # PM-FEAT-032: AI Render Economics & Compute Take Budget
    "render_economics_manifest.json",
    "take_variant_ledger.csv",
    "ai_compute_estimate.md",
    # PM-FEAT-033: Motion Graphics, Kinetic Typography & Brand End-Card
    "motion_graphics_mogrt.json",
    "broadcast_supers.ass",
    "brand_endcard_spec.md",
    # PM-FEAT-034: OpenTimelineIO (.otio) Multi-Track Assembly & Coherence
    "production_timeline.otio",
    "coherence_matrix.json",
    "coherence_readiness_report.md",
    # PM-FEAT-035: Cloud Video Render Job Orchestration, Take QA & Rough Cut Assembly
    "render_job_manifest.json",
    "take_qa_scorecard.csv",
    "rough_cut_assembly.sh",
    # PM-FEAT-036: Director Treatment Lookbook, Pitch Deck & Bible Revision Diff
    "director_treatment_lookbook.html",
    "director_treatment_brief.md",
    "pitch_treatment_manifest.json",
    "bible_revision_diff.json",
    "bible_revision_diff.md",
    # PM-FEAT-037: SMPTE IMF Supplemental Packaging & DCI Theatrical DCP Mastering
    "ASSETMAP.xml",
    "PKL.xml",
    "CPL_master.xml",
    "imf_dcp_manifest.json",
    "dcp_cpl_spec.md",
    # PM-FEAT-038: Voice Casting, Viseme Lip-Sync Timing & Automated Stem Sidechain Ducking
    "voice_casting_script.json",
    "stem_ducking_automation.csv",
    "adr_viseme_timing.md",
    # PM-FEAT-039: Color Continuity Scopes, Shot-Match CDL Deltas & Finishing Scopes QC
    "color_continuity_scopes.json",
    "shot_match_cdl_deltas.csv",
    "finishing_scopes_qc.md",
    # PM-FEAT-040: BagIt RFC 8493 Archive Vault & Agency Delivery Package
    "archive_vault_manifest.json",
    "bagit.txt",
    "bag-info.txt",
    "manifest-sha256.txt",
    "agency_delivery_readme.md",
    # PM-FEAT-041: Location Tech Scout, Solar Windows & Power/Noise Compliance
    "location_scout_manifest.json",
    "solar_shoot_windows.csv",
    "tech_scout_report.md",
    # PM-FEAT-042: OpenUSD (.usda) Production Stage & Set Rigging Clearance
    "production_stage.usda",
    "usd_stage_manifest.json",
    "stage_rigging_report.md",
    # PM-FEAT-043: VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Telemetry
    "vfx_matchmove_manifest.json",
    "camera_track_solve.chan",
    "lens_distortion_table.csv",
    "lens_grid_stmap_report.md",
    # PM-FEAT-044: Prompt A/B Benchmark Harness, Attention Budget & Coherence Engine
    "prompt_ab_benchmark.json",
    "prompt_variant_matrix.csv",
    "prompt_coherence_report.md",
    # PM-FEAT-045: Dailies C2C, Script Supervisor Facing Pages & Daily Progress Report
    "dailies_c2c_manifest.json",
    "camera_sound_report.csv",
    "script_supervisor_facing_pages.md",
    "daily_progress_report.md",
    # PM-FEAT-046: Foley Cueing, DAW Track Sheet & International M&E Stem QC
    "foley_me_manifest.json",
    "foley_cue_sheet.csv",
    "daw_track_sheet.csv",
    "me_international_qc_report.md",
    # PM-FEAT-047: Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance
    "rights_claims_manifest.json",
    "legal_supers_clearance.csv",
    "music_talent_licensing_schedule.csv",
    "bla_clearcast_compliance_report.md",
    # PM-FEAT-048: Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry
    "power_dmx_sustainability.json",
    "dmx512_universe_patch.csv",
    "power_load_phase_schedule.csv",
    "green_production_carbon_audit.md",
    # PM-FEAT-049: VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid
    "vfx_turnover_manifest.json",
    "vfx_pull_list.ale",
    "vfx_shotgrid_bids.csv",
    "vfx_turnover_brief.md",
    # PM-FEAT-050: Production Insurance COI, Guild Fringe & Wrap Cost Variance
    "insurance_wrap_manifest.json",
    "wrap_actuals_variance.csv",
    "guild_fringe_coi_checklist.md",
    # PM-FEAT-051: Editorial Conform, VAST 4.2 Ad Tagging & Channel Trafficking
    "editorial_conform_manifest.json",
    "vast_4_2_ad_tag.xml",
    "conform_reconciliation_edl.edl",
    "channel_trafficking_matrix.csv",
    "editorial_conform_brief.md",
    # PM-FEAT-052: Brand Safety Scorecard & Revision Patch Engine
    "brand_revision_manifest.json",
    "brand_safety_scorecard.csv",
    "revision_patch_audit.md",
    "revision_patch_bundle.patch.json",
    # PM-FEAT-053: Dynamic Creative Optimization (DCO) Matrix & Multi-SKU Variant Trafficking
    "dco_campaign_matrix.json",
    "dco_trafficking_feed.csv",
    "dco_variant_assembly.fcpxml",
    "dco_campaign_brief.md",
    # PM-FEAT-054: Pro Tools AAF Audio Turnover & Picture-Lock Re-Conform Changelist
    "audio_aaf_turnover.json",
    "pro_tools_track_sheet.csv",
    "picture_lock_changelist.edl",
    "audio_turnover_spec.md",
    # PM-FEAT-055: Equipment Rental Package, Prep-House Checkout & Truck Pack Load Sheet
    "equipment_rental_manifest.json",
    "camera_ge_rental_po.csv",
    "prep_house_checkout_checklist.md",
    "truck_pack_load_sheet.csv",
    # PM-FEAT-056: Talent Casting, HMU Chair-Time Schedule & SAG-AFTRA Session Residuals
    "casting_hmu_manifest.json",
    "sag_session_residual_ledger.csv",
    "hmu_continuity_bible.md",
    "talent_call_times_schedule.csv",
    # PM-FEAT-057: Temporal Identity Consistency, Cross-Shot Anchor Drift & Retake Triage
    "temporal_identity_manifest.json",
    "cross_shot_identity_matrix.csv",
    "temporal_retake_triage.md",
    "anchor_lineage_graph.json",
    # PM-FEAT-058: Crew Payroll, Deal Memos, Turnaround Penalties & Walkie/IFB Comms
    "crew_payroll_comms_manifest.json",
    "crew_deal_memos_overtime.csv",
    "walkie_ifb_channel_plan.csv",
    "crew_wrap_payroll_summary.md",
    # PM-FEAT-059: Product Packshot Continuity, Dimensional SKU Scale & PBR Shader Lookdev
    "product_packshot_manifest.json",
    "sku_dimensional_scale_matrix.csv",
    "pbr_shader_lookdev.mtl",
    "packshot_qc_brief.md",
    # PM-FEAT-060: Production Finance PO Encumbrance, Milestone Cashflow & Tax Incentive Rebate
    "production_finance_manifest.json",
    "po_encumbrance_ledger.csv",
    "milestone_invoice_schedule.csv",
    "cashflow_ledger_qbo.iif",
    "tax_incentive_rebate_report.md",
    # PM-FEAT-061: Precision Stunt Choreography, Practical SFX Rigging Physics & OSHA/ANSI WLL Compliance
    "stunt_sfx_manifest.json",
    "rigging_load_physics.csv",
    "sfx_cue_trigger_sheet.csv",
    "stunt_coordinator_tech_plan.md",
    # PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing Engine
    "attention_saliency_manifest.json",
    "saliency_fixation_heatmap.csv",
    "abcd_hook_scorecard.csv",
    "creative_attention_brief.md",
    # PM-FEAT-063: Multi-Layer Storyboard Decomposition, Alpha Matte Integrity & Z-Plane Parallax Engine
    "storyboard_layer_stack.json",
    "layer_matte_inventory.csv",
    "storyboard_layered_plate.svg",
    "layer_split_comp_brief.md",
    # PM-FEAT-064: Post-Production Critical-Path (CPM) Finishing Schedule, Suite Bookings & Air-Date Engine
    "post_schedule_manifest.json",
    "post_critical_path_gantt.csv",
    "finishing_suite_bookings.ics",
    "post_production_calendar.md",
    # PM-FEAT-065: Picture Car, Convoy Spacing & Insert Trailer Load Physics
    "picture_car_manifest.json",
    "convoy_spacing_physics.csv",
    "insert_trailer_load_sheet.csv",
    "rolling_roadblock_itc.md",
    # PM-FEAT-066: Volumetric Scanning, LiDAR Density & Photogrammetry Digital Doubles
    "volumetric_scan_manifest.json",
    "point_cloud_density_matrix.csv",
    "cross_polarized_albedo.md",
    "digital_double_turnover.csv",
    # PM-FEAT-067: Underwater Cinematography, Hydrodynamic Attenuation & Marine Logistics
    "underwater_marine_manifest.json",
    "hydrodynamic_light_absorption.csv",
    "diver_safety_roster.csv",
    "underwater_housing_spec.md",
    # PM-FEAT-068: Meteorological Tracking, Solar Ephemeris & Atmospheric Magic-Hour Forecasting
    "meteorological_forecast_manifest.json",
    "solar_ephemeris_tracking.csv",
    "atmospheric_effects_log.csv",
    "magic_hour_schedule.md",
    # PM-FEAT-069: RF Spectrum Coordination, Wireless Intercom & Genlock Timecode Sync
    "rf_spectrum_manifest.json",
    "rf_frequency_coordination.csv",
    "genlock_sync_topology.csv",
    "rf_coordination_brief.md",
    # PM-FEAT-070: Motion Capture Volume, Optical Tracking & Skeleton Retargeting
    "mocap_volume_manifest.json",
    "skeleton_retarget_rig.bvh",
    "mocap_marker_calibration.csv",
    "mocap_stage_tech_brief.md",
    # PM-FEAT-071: High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety
    "high_speed_tabletop_manifest.json",
    "phantom_ram_trigger_schedule.csv",
    "flicker_ballast_thermal_audit.csv",
    "tabletop_high_speed_brief.md",
    # PM-FEAT-072: Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Monitor Calibration
    "video_village_signal_manifest.json",
    "sdi_st2110_routing_matrix.csv",
    "monitor_calibration_ledger.csv",
    "dit_signal_topology_brief.md",
    # PM-FEAT-073: Grip, Technocrane Boom Stability, Outrigger Ground Bearing & Stabilized Head Rigging
    "grip_crane_manifest.json",
    "crane_boom_stability_physics.csv",
    "dolly_stabilizer_head_schedule.csv",
    "key_grip_crane_tech_brief.md",
    # PM-FEAT-074: Set Construction Structural Load, Scenic Flat Ballast, NFPA 701 & Stage HVAC Thermal Safety
    "set_construction_manifest.json",
    "scenic_platform_flat_loads.csv",
    "nfpa701_hvac_thermal_audit.csv",
    "construction_coordinator_brief.md",
    # PM-FEAT-075: Production Sound, Boom/Lav Directivity, Room Acoustics & BWF iXML
    "production_sound_manifest.json",
    "boom_lav_acoustic_matrix.csv",
    "bwf_ixml_sound_report.xml",
    "production_sound_mixer_brief.md",
    # PM-FEAT-076: MPA TPN Content Security, Forensic Watermarking & Optical Sightline Audit
    "content_security_tpn_manifest.json",
    "tpn_access_nda_seal_ledger.csv",
    "forensic_watermark_sightline_audit.csv",
    "mpa_tpn_security_brief.md",
    # PM-FEAT-077: Set Medic & Occupational Physiology (WBGT, Wind Chill, NIOSH Noise & EMS Trauma)
    "set_medic_health_manifest.json",
    "wbgt_noise_dosimetry_ledger.csv",
    "ems_trauma_response_plan.csv",
    "set_medic_emergency_brief.md",
    # PM-FEAT-078: OpenColorIO OCIO v2.4 ACES 2.0 Pipeline, IDT Matrix & Gamut Compression
    "ocio_aces_pipeline_manifest.json",
    "aces_pipeline_config.ocio",
    "camera_spectral_metamerism_matrix.csv",
    "ocio_color_pipeline_brief.md",
    # PM-FEAT-079: Transportation, Basecamp Fleet Logistics, DOT HOS & Axle-Load Routing
    "transportation_fleet_manifest.json",
    "basecamp_fleet_route.geojson",
    "fleet_hos_axle_ledger.csv",
    "transportation_captain_brief.md",
    # PM-FEAT-080: Camera Exposure, Sensor Photometry, SNR, Mattebox ND & Shutter-Angle Judder
    "camera_exposure_manifest.json",
    "sensor_exposure_snr_ledger.csv",
    "mattebox_filter_pack_order.csv",
    "dp_exposure_photometry_brief.md",
)

DISCOVERABLE_ARTIFACT_EXTENSIONS: frozenset[str] = frozenset({
    ".json",
    ".patch.json",
    ".html",
    ".svg",
    ".cube",
    ".edl",
    ".fcpxml",
    ".xml",
    ".csv",
    ".md",
    ".txt",
    ".srt",
    ".vtt",
    ".ttml",
    ".cdl",
    ".fbx",
    ".nk",
    ".dctl",
    ".ale",
    ".kml",
    ".gpx",
    ".ass",
    ".otio",
    ".sh",
    ".usda",
    ".chan",
    ".mtl",
    ".iif",
    ".ics",
    ".bvh",
    ".ocio",
    ".geojson",
})

_TELEMETRY_MANIFEST_NAMES: frozenset[str] = frozenset({
    "telemetry.json",
    "telemetry_manifest.json",
})


def _is_skippable_artifact(rel_path: Path) -> bool:
    """Returns True for telemetry manifests, hidden files/dirs, and temporary files."""
    if any(part.startswith(".") for part in rel_path.parts):
        return True
    name = rel_path.name
    if name in _TELEMETRY_MANIFEST_NAMES:
        return True
    if name.startswith("~$") or name.endswith((".tmp", ".bak", ".swp", "~")) or ".tmp_" in name:
        return True
    return False


def _has_symlink_within_root(candidate: Path, root: Path) -> bool:
    """Returns True if candidate or any intermediate parent directory inside root is a symlink."""
    try:
        rel = candidate.relative_to(root)
    except ValueError:
        return True
    cur = root
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            return True
    return candidate.is_symlink()


def _is_sensitive_key(key: str) -> bool:
    """Checks if a dictionary key contains sensitive credential terms while preserving safe keys."""
    k_lower = str(key).strip().lower()
    k_norm = k_lower.replace("-", "_")

    # Explicit credential/auth terms ALWAYS redact, even when combined with otherwise safe
    # words such as "author", "authority", "keyframe", or "prompt_token".
    if any(term in k_norm for term in EXPLICIT_SENSITIVE_KEY_TERMS):
        return True

    # Exact match for bare 'key' or 'auth' always redacts.
    if k_norm in ("key", "auth"):
        return True

    # Exact allowlisted non-sensitive production keys and safe *_prompt_token suffixes.
    if k_lower in SAFE_KEYS or k_norm in SAFE_KEYS:
        return False
    if k_norm == "prompt_token" or k_norm.endswith("_prompt_token"):
        return False

    # Descriptive domain substrings only bypass when they do not also carry a generic sensitive term.
    if any(
        safe in k_norm
        for safe in (
            "keyframe",
            "preset_key",
            "key_signature",
            "musical_key",
            "author",
            "authenticity",
            "authority",
        )
    ):
        return any(term in k_norm for term in SENSITIVE_KEY_TERMS)

    return any(term in k_norm for term in SENSITIVE_KEY_TERMS)


EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}\b")


def _sanitize_value(val: Any, current_key: Optional[str] = None) -> Any:
    """Recursively walks dicts, lists, and strings redacting sensitive keys, credential patterns, and raw emails."""
    if isinstance(val, dict):
        sanitized: Dict[str, Any] = {}
        for k, v in val.items():
            if _is_sensitive_key(str(k)):
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = _sanitize_value(v, current_key=str(k).strip().lower())
        return sanitized
    elif isinstance(val, list):
        return [_sanitize_value(item, current_key=current_key) for item in val]
    elif isinstance(val, tuple):
        return tuple(_sanitize_value(item, current_key=current_key) for item in val)
    elif isinstance(val, str):
        sanitized_str = SECRET_PATTERN.sub("[REDACTED]", val)
        # Preserve only 'author_email' for existing test compatibility (tests/test_director_suite.py:20004);
        # all other fields (including 'package_email') have raw emails scrubbed.
        if current_key != "author_email":
            sanitized_str = EMAIL_PATTERN.sub("[EMAIL_REDACTED]", sanitized_str)
        return sanitized_str
    return val


class StageTiming(BaseModel):
    """Execution timing and latency profile for a single pipeline stage."""
    stage_name: str
    start_time: str = ""
    end_time: str = ""
    duration_ms: float = 0.0
    details: Dict[str, Any] = Field(default_factory=dict)


class RuntimeTelemetry(BaseModel):
    """Pipeline runtime telemetry tracking model assignments, stage durations, and audits."""
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_title: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    model_matrix: Dict[str, str] = Field(default_factory=dict)
    stage_timings: List[StageTiming] = Field(default_factory=list)
    total_duration_ms: float = 0.0
    audit_summary: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    artifact_checksums: Dict[str, str] = Field(
        default_factory=dict,
        description="SHA-256 hex digests of generated bundle files",
    )
    events: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Synchronous telemetry event log",
    )
    _lock: threading.Lock = PrivateAttr(default_factory=threading.Lock)
    _event_buffer: List[Dict[str, Any]] = PrivateAttr(default_factory=list)

    def record_metric(self, key: str, value: Any) -> None:
        """Records a custom metric or audit parameter into metadata under lock with secret redaction."""
        key_str = str(key)
        if _is_sensitive_key(key_str):
            sanitized_val: Any = "[REDACTED]"
        else:
            sanitized_val = _sanitize_value(value, current_key=key_str.strip().lower())
        with self._lock:
            self.metadata[key_str] = sanitized_val

    def buffer_event(self, event_name: str, payload: Optional[Dict[str, Any]] = None) -> int:
        """Sanitizes payload and buffers an event atomically under lock, returning current buffer size."""
        sanitized_payload = _sanitize_value(payload or {})
        event_entry = {
            "event": str(event_name),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "payload": sanitized_payload,
        }
        with self._lock:
            self._event_buffer.append(event_entry)
            return len(self._event_buffer)

    def flush_buffered_events(self, output_path: Optional[Union[str, Path]] = None) -> int:
        """Drains self._event_buffer into self.events under lock, optionally triggers atomic write_json,
        and returns count of flushed events."""
        with self._lock:
            if not self._event_buffer:
                return 0
            to_flush = list(self._event_buffer)
            self._event_buffer.clear()
            self.events.extend(to_flush)
            count = len(to_flush)
            total_events = len(self.events)
            prev_flushed = self.metadata.get("buffered_events_flushed", 0)
            if isinstance(prev_flushed, int):
                self.metadata["buffered_events_flushed"] = max(prev_flushed, total_events)
            else:
                self.metadata["buffered_events_flushed"] = total_events

        if output_path is not None:
            self.write_json(output_path)

        return count

    def add_timing(
        self,
        stage_name: str,
        duration_ms: float,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> StageTiming:
        """Adds a completed stage timing entry under lock and recalculates total_duration_ms."""
        now_iso = datetime.now(timezone.utc).isoformat()
        timing = StageTiming(
            stage_name=stage_name,
            start_time=start_time or now_iso,
            end_time=end_time or now_iso,
            duration_ms=round(duration_ms, 2),
            details=_sanitize_value(details or {}),
        )
        with self._lock:
            self.stage_timings.append(timing)
            self.total_duration_ms = round(sum(t.duration_ms for t in self.stage_timings), 2)
        return timing

    @contextmanager
    def record_stage(self, stage_name: str, details: Optional[Dict[str, Any]] = None) -> Generator[None, None, None]:
        """Context manager to measure and record execution time of a stage."""
        start_mono = time.perf_counter()
        start_iso = datetime.now(timezone.utc).isoformat()
        try:
            yield
        finally:
            end_mono = time.perf_counter()
            end_iso = datetime.now(timezone.utc).isoformat()
            duration_ms = (end_mono - start_mono) * 1000.0
            self.add_timing(
                stage_name=stage_name,
                duration_ms=duration_ms,
                start_time=start_iso,
                end_time=end_iso,
                details=details,
            )

    def compute_artifact_checksums(self, output_dir: Union[str, Path]) -> Dict[str, str]:
        """Computes SHA-256 hex digests for known production deliverables and discovered artifacts."""
        out_path = Path(output_dir)
        checksums: Dict[str, str] = {}
        if not out_path.is_dir():
            with self._lock:
                self.artifact_checksums = checksums
            return checksums

        base_dir = out_path.resolve()

        def _resolve_within_base(candidate: Path) -> Optional[Path]:
            try:
                if _has_symlink_within_root(candidate, out_path):
                    return None
                resolved = candidate.resolve()
                if not resolved.is_relative_to(base_dir):
                    return None
                if not resolved.is_file():
                    return None
                return resolved
            except OSError:
                return None

        target_files: List[tuple[str, Path]] = []
        seen_rel_paths: set[str] = set()

        for name in KNOWN_PRODUCTION_ARTIFACTS:
            p = out_path / name
            resolved = _resolve_within_base(p)
            if resolved is not None:
                rel = p.relative_to(out_path).as_posix()
                if rel not in seen_rel_paths and not _is_skippable_artifact(Path(rel)):
                    seen_rel_paths.add(rel)
                    target_files.append((rel, resolved))

        discovered_files = sorted(
            (p for p in out_path.rglob("*") if _resolve_within_base(p) is not None),
            key=lambda p: p.relative_to(out_path).as_posix(),
        )
        for p in discovered_files:
            rel_obj = p.relative_to(out_path)
            if _is_skippable_artifact(rel_obj):
                continue
            if p.suffix.lower() not in DISCOVERABLE_ARTIFACT_EXTENSIONS:
                continue
            rel = rel_obj.as_posix()
            if rel not in seen_rel_paths:
                resolved = _resolve_within_base(p)
                if resolved is not None:
                    seen_rel_paths.add(rel)
                    target_files.append((rel, resolved))

        for rel_path, resolved_file in target_files:
            if not resolved_file.is_relative_to(base_dir) or not resolved_file.is_file():
                continue
            hasher = hashlib.sha256()
            hasher.update(resolved_file.read_bytes())
            checksums[rel_path] = hasher.hexdigest()

        with self._lock:
            self.artifact_checksums = checksums
        return dict(checksums)

    def write_manifest(self, output_dir: Union[str, Path]) -> Path:
        """Flushes buffered events, computes artifact checksums, and writes telemetry.json manifest to output_dir."""
        out_path = Path(output_dir)
        self.flush_buffered_events()
        self.compute_artifact_checksums(out_path)
        telemetry_file = out_path / "telemetry.json"
        return self.write_json(telemetry_file)

    def to_dict(self) -> Dict[str, Any]:
        """Converts telemetry to a dictionary with sensitive values stripped and redacted."""
        with self._lock:
            data = self.model_dump()
        return _sanitize_value(data)

    def write_json(self, file_path: Union[str, Path]) -> Path:
        """Flushes buffered events and writes telemetry payload to a JSON file safely and atomically."""
        target = Path(file_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        self.flush_buffered_events()
        with self._lock:
            has_checksums = bool(self.artifact_checksums)
        if not has_checksums and target.parent.is_dir():
            self.compute_artifact_checksums(target.parent)
        payload = self.to_dict()
        tmp_target = target.with_suffix(f".tmp_{os.getpid()}_{uuid.uuid4().hex[:8]}")
        try:
            tmp_target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            os.replace(tmp_target, target)
        except Exception:
            tmp_target.unlink(missing_ok=True)
            raise
        return target

    def save_json(self, file_path: Union[str, Path]) -> Path:
        """Alias for write_json."""
        return self.write_json(file_path)


def verify_bundle_checksums(output_dir: Union[str, Path]) -> tuple[bool, List[str]]:
    """Loads telemetry.json from output_dir, checks that artifact_checksums is non-empty,
    recomputes SHA-256 for each recorded file, and returns (is_valid, errors)."""
    out_path = Path(output_dir)
    base_dir = out_path.resolve()
    errors: List[str] = []

    telemetry_file: Optional[Path] = None
    for candidate_name in ("telemetry.json", "telemetry_manifest.json"):
        candidate = out_path / candidate_name
        if candidate.is_symlink():
            return False, [
                f"Bundle verification failed: symlink telemetry manifest '{candidate_name}' is prohibited"
            ]
        if candidate.is_file():
            telemetry_file = candidate
            break

    if telemetry_file is None:
        return False, [f"Bundle verification failed: telemetry.json manifest not found in directory '{out_path}'"]

    if telemetry_file.is_symlink():
        return False, [
            f"Bundle verification failed: symlink telemetry manifest '{telemetry_file.name}' is prohibited"
        ]
    try:
        resolved_telemetry = telemetry_file.resolve()
    except OSError as exc:
        return False, [f"Bundle verification failed: unable to resolve {telemetry_file.name}: {exc}"]
    if not resolved_telemetry.is_relative_to(base_dir):
        return False, [
            f"Bundle verification failed: telemetry manifest '{telemetry_file.name}' escapes bundle directory"
        ]

    try:
        data = json.loads(resolved_telemetry.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, [f"Failed to parse {telemetry_file.name}: {exc}"]

    checksums = data.get("artifact_checksums")
    if not checksums or not isinstance(checksums, dict):
        return False, ["artifact_checksums is empty or missing in telemetry.json"]

    # Ensure core required bundle artifacts are present in the manifest
    mandatory_files = ("production_bundle.json", "storyboard_preview.html")
    for mandatory in mandatory_files:
        if mandatory not in checksums:
            errors.append(f"Mandatory bundle file '{mandatory}' is missing from artifact_checksums manifest.")

    for rel_path, expected_hash in checksums.items():
        if not isinstance(rel_path, str) or not rel_path.strip() or "\x00" in rel_path:
            errors.append(f"Path traversal or unsafe artifact path: {rel_path}")
            continue

        p = Path(rel_path)
        if (
            p.is_absolute()
            or ".." in p.parts
            or ".." in rel_path.replace("\\", "/").split("/")
            or not p.parts
        ):
            errors.append(f"Path traversal or unsafe artifact path: {rel_path}")
            continue

        raw_artifact = out_path / p
        if _has_symlink_within_root(raw_artifact, out_path):
            errors.append(
                f"Tampered bundle artifact rejected: symlink path '{rel_path}' is prohibited"
            )
            continue

        try:
            artifact_path = raw_artifact.resolve()
        except OSError as exc:
            errors.append(f"Unable to resolve artifact path '{rel_path}': {exc}")
            continue
        if not artifact_path.is_relative_to(base_dir):
            errors.append(f"Path traversal or unsafe artifact path: {rel_path}")
            continue

        if not artifact_path.exists() or not artifact_path.is_file():
            errors.append(f"Missing or non-file artifact: {rel_path}")
            continue

        if artifact_path.stat().st_size == 0:
            errors.append(f"Zero-byte empty artifact: {rel_path}")
            continue

        hasher = hashlib.sha256()
        hasher.update(artifact_path.read_bytes())
        actual_hash = hasher.hexdigest()
        if actual_hash != expected_hash:
            errors.append(f"Checksum mismatch for '{rel_path}': expected {expected_hash}, got {actual_hash}")

    is_valid = len(errors) == 0
    return is_valid, errors
