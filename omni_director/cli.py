"""CLI entry point for omni-director and omni commands."""

from __future__ import annotations

import argparse
import importlib
import inspect
import json
import logging
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from rich import print as rprint
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

from pydantic import ValidationError

from omni_director import __version__
from omni_director.agents.agent import DirectorPipeline
from omni_director.agents.council import ProductCouncilOrchestrator
from omni_director.config import DirectorConfig, cfg, get_settings
from omni_director.doctor import DoctorReport, run_doctor
from omni_director.presets import (
    CURATED_PRESETS,
    PRESETS,
    get_preset_bible,
)
from omni_director.schemas import (
    MasterProductionBible,
    ProductCouncilReport,
    StorytellingMode,
    load_bible_from_json,
)

logger = logging.getLogger("omni_director.cli")

# Declarative optional export subsystem registry (single source of truth for --format choices,
# standalone flags, and doctor.py artifact_telemetry_parity checks).
_OPTIONAL_SUBSYSTEM_SPECS: Dict[str, Dict[str, Any]] = {
    "equipment-rental": {
        "module": "omni_director.tools.equipment_rental",
        "label": "Equipment Rental",
        "bundle_fn": "export_equipment_rental_bundle",
        "manifest_attr": "master_equipment_rental",
        "compilers": (
            "compile_equipment_rental_manifest",
            "synthesize_equipment_rental_manifest",
            "synthesize_default_equipment_rental",
        ),
        "artifacts": {
            "equipment-json": ("export_equipment_rental_json", "equipment_rental_manifest.json", "equipment_rental_manifest_json"),
            "rental-po-csv": ("export_camera_ge_rental_po_csv", "camera_ge_rental_po.csv", "camera_ge_rental_po_csv"),
            "prep-checkout-md": ("export_prep_house_checkout_md", "prep_house_checkout_checklist.md", "prep_house_checkout_checklist_md"),
            "truck-pack-csv": ("export_truck_pack_load_csv", "truck_pack_load_sheet.csv", "truck_pack_load_sheet_csv"),
        },
    },
    "casting-hmu": {
        "module": "omni_director.tools.casting_hmu_residuals",
        "label": "Casting, HMU & SAG Residuals",
        "bundle_fn": "export_casting_hmu_bundle",
        "manifest_attr": "master_casting_hmu",
        "compilers": (
            "compile_casting_hmu_manifest",
            "synthesize_casting_hmu_manifest",
            "synthesize_default_casting_hmu",
        ),
        "artifacts": {
            "casting-hmu-json": ("export_casting_hmu_json", "casting_hmu_manifest.json", "casting_hmu_manifest_json"),
            "sag-residuals-csv": ("export_sag_session_residuals_csv", "sag_session_residual_ledger.csv", "sag_session_residual_ledger_csv"),
            "hmu-bible-md": ("export_hmu_continuity_bible_md", "hmu_continuity_bible.md", "hmu_continuity_bible_md"),
            "talent-calls-csv": ("export_talent_call_times_csv", "talent_call_times_schedule.csv", "talent_call_times_schedule_csv"),
        },
    },
    "temporal-identity": {
        "module": "omni_director.tools.temporal_identity_qa",
        "label": "Temporal Identity QA",
        "bundle_fn": "export_temporal_identity_bundle",
        "manifest_attr": "master_temporal_identity",
        "compilers": (
            "compile_temporal_identity_manifest",
            "synthesize_temporal_identity_manifest",
        ),
        "artifacts": {
            "temporal-json": ("export_temporal_identity_json", "temporal_identity_manifest.json", "temporal_identity_manifest_json"),
            "identity-matrix-csv": ("export_cross_shot_identity_matrix_csv", "cross_shot_identity_matrix.csv", "cross_shot_identity_matrix_csv"),
            "retake-triage-md": ("export_temporal_retake_triage_md", "temporal_retake_triage.md", "temporal_retake_triage_md"),
            "anchor-lineage-json": ("export_anchor_lineage_graph_json", "anchor_lineage_graph.json", "anchor_lineage_graph_json"),
        },
    },
    "crew-payroll": {
        "module": "omni_director.tools.crew_payroll_comms",
        "label": "Crew Payroll & Comms",
        "bundle_fn": "export_crew_payroll_comms_bundle",
        "manifest_attr": "master_crew_payroll_comms",
        "compilers": (
            "compile_crew_payroll_comms_manifest",
            "synthesize_crew_payroll_comms_manifest",
        ),
        "artifacts": {
            "crew-json": ("export_crew_payroll_comms_json", "crew_payroll_comms_manifest.json", "crew_payroll_comms_manifest_json"),
            "deal-memos-csv": ("export_crew_deal_memos_csv", "crew_deal_memos_overtime.csv", "crew_deal_memos_overtime_csv"),
            "walkie-plan-csv": ("export_walkie_ifb_channel_plan_csv", "walkie_ifb_channel_plan.csv", "walkie_ifb_channel_plan_csv"),
            "crew-summary-md": ("export_crew_wrap_payroll_summary_md", "crew_wrap_payroll_summary.md", "crew_wrap_payroll_summary_md"),
        },
    },
    "packshot-lookdev": {
        "module": "omni_director.tools.product_packshot_lookdev",
        "label": "Product Packshot Look-Dev",
        "bundle_fn": "export_product_packshot_bundle",
        "manifest_attr": "master_product_packshot",
        "compilers": (
            "compile_product_packshot_manifest",
            "synthesize_product_packshot_manifest",
        ),
        "artifacts": {
            "packshot-json": ("export_product_packshot_json", "product_packshot_manifest.json", "product_packshot_manifest_json"),
            "sku-scale-csv": ("export_sku_dimensional_scale_csv", "sku_dimensional_scale_matrix.csv", "sku_dimensional_scale_matrix_csv"),
            "pbr-mtl": ("export_pbr_shader_mtl", "pbr_shader_lookdev.mtl", "pbr_shader_lookdev_mtl"),
            "packshot-md": ("export_packshot_qc_markdown", "packshot_qc_brief.md", "packshot_qc_brief_md"),
        },
    },
    "production-finance": {
        "module": "omni_director.tools.production_finance_rebates",
        "label": "Production Finance & Tax Rebates",
        "bundle_fn": "export_production_finance_bundle",
        "manifest_attr": "master_production_finance",
        "compilers": (
            "compile_production_finance_manifest",
            "synthesize_production_finance_manifest",
        ),
        "artifacts": {
            "finance-json": ("export_production_finance_json", "production_finance_manifest.json", "production_finance_manifest_json"),
            "po-ledger-csv": ("export_po_encumbrance_ledger_csv", "po_encumbrance_ledger.csv", "po_encumbrance_ledger_csv"),
            "milestone-billing-csv": ("export_milestone_invoice_schedule_csv", "milestone_invoice_schedule.csv", "milestone_invoice_schedule_csv"),
            "cashflow-iif": ("export_cashflow_ledger_iif", "cashflow_ledger_qbo.iif", "cashflow_ledger_qbo_iif"),
            "tax-rebate-md": ("export_tax_incentive_rebate_markdown", "tax_incentive_rebate_report.md", "tax_incentive_rebate_report_md"),
        },
    },
    "stunt-sfx": {
        "module": "omni_director.tools.stunt_sfx_choreography",
        "label": "Stunt Rigging & Practical SFX Physics",
        "bundle_fn": "export_stunt_sfx_bundle",
        "manifest_attr": "master_stunt_sfx",
        "compilers": (
            "compile_stunt_sfx_manifest",
            "synthesize_stunt_sfx_manifest",
        ),
        "artifacts": {
            "stunt-sfx-json": ("export_stunt_sfx_json", "stunt_sfx_manifest.json", "stunt_sfx_manifest_json"),
            "rigging-physics-csv": ("export_rigging_load_physics_csv", "rigging_load_physics.csv", "rigging_load_physics_csv"),
            "sfx-cues-csv": ("export_sfx_cue_trigger_csv", "sfx_cue_trigger_sheet.csv", "sfx_cue_trigger_sheet_csv"),
            "stunt-plan-md": ("export_stunt_tech_plan_markdown", "stunt_coordinator_tech_plan.md", "stunt_coordinator_tech_plan_md"),
        },
    },
    "attention-saliency": {
        "module": "omni_director.tools.attention_saliency_qa",
        "label": "Creative Attention & Visual Saliency QA",
        "bundle_fn": "export_attention_saliency_bundle",
        "manifest_attr": "master_attention_saliency",
        "compilers": (
            "compile_attention_saliency_manifest",
            "synthesize_attention_saliency_manifest",
        ),
        "artifacts": {
            "attention-json": ("export_attention_saliency_json", "attention_saliency_manifest.json", "attention_saliency_manifest_json"),
            "saliency-heatmap-csv": ("export_saliency_fixation_csv", "saliency_fixation_heatmap.csv", "saliency_fixation_heatmap_csv"),
            "abcd-scorecard-csv": ("export_abcd_hook_scorecard_csv", "abcd_hook_scorecard.csv", "abcd_hook_scorecard_csv"),
            "attention-brief-md": ("export_creative_attention_markdown", "creative_attention_brief.md", "creative_attention_brief_md"),
        },
    },
    "storyboard-layers": {
        "module": "omni_director.tools.storyboard_layer_split",
        "label": "Multi-Layer Storyboard Decomposition",
        "bundle_fn": "export_storyboard_layers_bundle",
        "manifest_attr": "master_storyboard_layers",
        "compilers": (
            "compile_storyboard_layers_manifest",
            "synthesize_storyboard_layers_manifest",
        ),
        "artifacts": {
            "layer-stack-json": ("export_storyboard_layer_stack_json", "storyboard_layer_stack.json", "storyboard_layer_stack_json"),
            "layer-matte-csv": ("export_layer_matte_inventory_csv", "layer_matte_inventory.csv", "layer_matte_inventory_csv"),
            "layered-plate-svg": ("export_layered_storyboard_svg", "storyboard_layered_plate.svg", "storyboard_layered_plate_svg"),
            "layer-brief-md": ("export_layer_split_comp_brief_md", "layer_split_comp_brief.md", "layer_split_comp_brief_md"),
        },
    },
    "post-schedule": {
        "module": "omni_director.tools.post_schedule_cpm",
        "label": "Post-Production CPM Finishing Schedule",
        "bundle_fn": "export_post_schedule_bundle",
        "manifest_attr": "master_post_schedule_cpm",
        "compilers": (
            "compile_post_schedule_manifest",
            "synthesize_post_schedule_manifest",
        ),
        "artifacts": {
            "post-cpm-json": ("export_post_schedule_json", "post_schedule_manifest.json", "post_schedule_manifest_json"),
            "post-gantt-csv": ("export_post_critical_path_csv", "post_critical_path_gantt.csv", "post_critical_path_gantt_csv"),
            "suite-bookings-ics": ("export_finishing_suite_bookings_ics", "finishing_suite_bookings.ics", "finishing_suite_bookings_ics"),
            "post-calendar-md": ("export_post_production_calendar_md", "post_production_calendar.md", "post_production_calendar_md"),
        },
    },
    "picture-car": {
        "module": "omni_director.tools.picture_car_logistics",
        "label": "Picture Car, Convoy & Rolling Roadblock ITC",
        "bundle_fn": "export_picture_car_bundle",
        "manifest_attr": "master_picture_car",
        "manifest_attr_fallbacks": ("picture_car_manifest",),
        "profile_getter": "get_domain_picture_car_profile",
        "compilers": (
            "compile_picture_car_manifest",
            "synthesize_picture_car_manifest",
        ),
        "artifacts": {
            "picture-car-json": ("compile_picture_car_json", "picture_car_manifest.json", "picture_car_manifest_json"),
            "convoy-physics-csv": ("compile_convoy_spacing_physics_csv", "convoy_spacing_physics.csv", "convoy_spacing_physics_csv"),
            "trailer-load-csv": ("compile_insert_trailer_load_sheet_csv", "insert_trailer_load_sheet.csv", "insert_trailer_load_sheet_csv"),
            "roadblock-itc-md": ("compile_rolling_roadblock_itc_md", "rolling_roadblock_itc.md", "rolling_roadblock_itc_md"),
        },
    },
    "volumetric-scan": {
        "module": "omni_director.tools.lidar_photogrammetry",
        "label": "Volumetric Scanning, LiDAR & Photogrammetry",
        "bundle_fn": "export_volumetric_scan_bundle",
        "manifest_attr": "master_volumetric_scan",
        "manifest_attr_fallbacks": ("volumetric_scan_manifest",),
        "profile_getter": "get_domain_volumetric_scan_profile",
        "compilers": (
            "compile_volumetric_scan_manifest",
            "synthesize_volumetric_scan_manifest",
        ),
        "artifacts": {
            "volumetric-json": ("compile_volumetric_scan_json", "volumetric_scan_manifest.json", "volumetric_scan_manifest_json"),
            "point-cloud-csv": ("compile_point_cloud_density_matrix_csv", "point_cloud_density_matrix.csv", "point_cloud_density_matrix_csv"),
            "albedo-md": ("compile_cross_polarized_albedo_md", "cross_polarized_albedo.md", "cross_polarized_albedo_md"),
            "digital-double-csv": ("compile_digital_double_turnover_csv", "digital_double_turnover.csv", "digital_double_turnover_csv"),
        },
    },
    "underwater-marine": {
        "module": "omni_director.tools.underwater_marine",
        "label": "Underwater Cinematography & Marine Logistics",
        "bundle_fn": "export_underwater_marine_bundle",
        "manifest_attr": "master_underwater_marine",
        "manifest_attr_fallbacks": ("underwater_marine_manifest",),
        "profile_getter": "get_domain_underwater_marine_profile",
        "compilers": (
            "compile_underwater_marine_manifest",
            "synthesize_underwater_marine_manifest",
        ),
        "artifacts": {
            "underwater-json": ("compile_underwater_marine_json", "underwater_marine_manifest.json", "underwater_marine_manifest_json"),
            "hydro-absorption-csv": ("compile_hydrodynamic_light_absorption_csv", "hydrodynamic_light_absorption.csv", "hydrodynamic_light_absorption_csv"),
            "diver-safety-csv": ("compile_diver_safety_roster_csv", "diver_safety_roster.csv", "diver_safety_roster_csv"),
            "housing-spec-md": ("compile_underwater_housing_spec_md", "underwater_housing_spec.md", "underwater_housing_spec_md"),
        },
    },
    "meteorological-forecast": {
        "module": "omni_director.tools.meteorological_forecast",
        "label": "Meteorological Tracking & Atmospheric Magic-Hour Forecasting",
        "bundle_fn": "export_meteorological_forecast_bundle",
        "manifest_attr": "master_meteorological_forecast",
        "manifest_attr_fallbacks": ("meteorological_forecast_manifest",),
        "profile_getter": "get_domain_meteorological_profile",
        "compilers": (
            "compile_meteorological_manifest",
            "synthesize_meteorological_manifest",
        ),
        "artifacts": {
            "meteorological-json": ("compile_meteorological_forecast_json", "meteorological_forecast_manifest.json", "meteorological_forecast_manifest_json"),
            "solar-ephemeris-csv": ("compile_solar_ephemeris_tracking_csv", "solar_ephemeris_tracking.csv", "solar_ephemeris_tracking_csv"),
            "atmospheric-effects-csv": ("compile_atmospheric_effects_log_csv", "atmospheric_effects_log.csv", "atmospheric_effects_log_csv"),
            "magic-hour-md": ("compile_magic_hour_schedule_md", "magic_hour_schedule.md", "magic_hour_schedule_md"),
        },
    },
    "rf-spectrum": {
        "module": "omni_director.tools.rf_spectrum_sync",
        "label": "RF Spectrum Coordination, Wireless Intercom & Genlock Timecode Sync",
        "bundle_fn": "export_rf_spectrum_bundle",
        "manifest_attr": "master_rf_spectrum",
        "manifest_attr_fallbacks": ("master_rf_spectrum_sync", "rf_spectrum_manifest"),
        "profile_getter": "get_domain_rf_spectrum_profile",
        "compilers": (
            "compile_rf_spectrum_manifest",
            "synthesize_rf_spectrum_manifest",
        ),
        "artifacts": {
            "rf-spectrum-json": ("compile_rf_spectrum_json", "rf_spectrum_manifest.json", "rf_spectrum_manifest_json"),
            "rf-freq-csv": ("compile_rf_frequency_csv", "rf_frequency_coordination.csv", "rf_frequency_coordination_csv"),
            "genlock-csv": ("compile_genlock_topology_csv", "genlock_sync_topology.csv", "genlock_sync_topology_csv"),
            "rf-brief-md": ("compile_rf_coordination_brief_md", "rf_coordination_brief.md", "rf_coordination_brief_md"),
        },
    },
    "mocap-volume": {
        "module": "omni_director.tools.mocap_performance_capture",
        "label": "Motion Capture Volume, Optical Tracking & Skeleton Retargeting",
        "bundle_fn": "export_mocap_capture_bundle",
        "manifest_attr": "master_mocap_capture",
        "manifest_attr_fallbacks": ("master_mocap_volume", "mocap_capture_manifest", "mocap_volume_manifest"),
        "profile_getter": "get_domain_mocap_volume_profile",
        "compilers": (
            "compile_mocap_capture_manifest",
            "synthesize_mocap_capture_manifest",
        ),
        "artifacts": {
            "mocap-json": ("compile_mocap_manifest_json", "mocap_volume_manifest.json", "mocap_volume_manifest_json"),
            "skeleton-bvh": ("compile_skeleton_retarget_bvh", "skeleton_retarget_rig.bvh", "skeleton_retarget_rig_bvh"),
            "mocap-calib-csv": ("compile_mocap_calibration_csv", "mocap_marker_calibration.csv", "mocap_marker_calibration_csv"),
            "mocap-brief-md": ("compile_mocap_tech_brief_md", "mocap_stage_tech_brief.md", "mocap_stage_tech_brief_md"),
        },
    },
    "high-speed-tabletop": {
        "module": "omni_director.tools.high_speed_tabletop",
        "label": "High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety",
        "bundle_fn": "export_high_speed_tabletop_bundle",
        "manifest_attr": "master_high_speed_tabletop",
        "manifest_attr_fallbacks": ("high_speed_tabletop_manifest",),
        "profile_getter": "get_domain_high_speed_tabletop_profile",
        "compilers": (
            "compile_high_speed_tabletop_manifest",
            "synthesize_high_speed_tabletop_manifest",
        ),
        "artifacts": {
            "high-speed-json": ("compile_high_speed_tabletop_json", "high_speed_tabletop_manifest.json", "high_speed_tabletop_manifest_json"),
            "phantom-ram-csv": ("compile_phantom_ram_trigger_csv", "phantom_ram_trigger_schedule.csv", "phantom_ram_trigger_schedule_csv"),
            "flicker-thermal-csv": ("compile_flicker_thermal_audit_csv", "flicker_ballast_thermal_audit.csv", "flicker_ballast_thermal_audit_csv"),
            "high-speed-brief-md": ("compile_high_speed_tabletop_brief_md", "tabletop_high_speed_brief.md", "tabletop_high_speed_brief_md"),
        },
    },
    "video-village": {
        "module": "omni_director.tools.video_village_signal",
        "label": "Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Monitor Calibration",
        "bundle_fn": "export_video_village_bundle",
        "manifest_attr": "master_video_village",
        "manifest_attr_fallbacks": ("video_village_manifest",),
        "profile_getter": "get_domain_video_village_profile",
        "compilers": (
            "compile_video_village_manifest",
            "synthesize_video_village_manifest",
        ),
        "artifacts": {
            "video-village-json": ("compile_video_village_json", "video_village_signal_manifest.json", "video_village_signal_manifest_json"),
            "sdi-routing-csv": ("compile_sdi_st2110_routing_csv", "sdi_st2110_routing_matrix.csv", "sdi_st2110_routing_matrix_csv"),
            "monitor-calib-csv": ("compile_monitor_calibration_csv", "monitor_calibration_ledger.csv", "monitor_calibration_ledger_csv"),
            "dit-topology-md": ("compile_dit_signal_topology_brief_md", "dit_signal_topology_brief.md", "dit_signal_topology_brief_md"),
        },
    },
    "grip-crane": {
        "module": "omni_director.tools.grip_crane_rigging",
        "label": "Grip, Technocrane Boom Stability, Outrigger Ground Bearing & Stabilized Head Rigging",
        "bundle_fn": "export_grip_crane_bundle",
        "manifest_attr": "master_grip_crane",
        "manifest_attr_fallbacks": ("grip_crane_manifest",),
        "profile_getter": "get_domain_grip_crane_profile",
        "compilers": (
            "compile_grip_crane_manifest",
            "synthesize_grip_crane_manifest",
        ),
        "artifacts": {
            "grip-crane-json": ("compile_grip_crane_json", "grip_crane_manifest.json", "grip_crane_manifest_json"),
            "crane-physics-csv": ("compile_crane_boom_stability_csv", "crane_boom_stability_physics.csv", "crane_boom_stability_physics_csv"),
            "dolly-head-csv": ("compile_dolly_stabilizer_head_csv", "dolly_stabilizer_head_schedule.csv", "dolly_stabilizer_head_schedule_csv"),
            "key-grip-brief-md": ("compile_key_grip_crane_brief_md", "key_grip_crane_tech_brief.md", "key_grip_crane_tech_brief_md"),
        },
    },
    "set-construction": {
        "module": "omni_director.tools.set_construction_scenic",
        "label": "Set Construction Structural Load, Scenic Flat Ballast, NFPA 701 & Stage HVAC Thermal Safety",
        "bundle_fn": "export_set_construction_bundle",
        "manifest_attr": "master_set_construction",
        "manifest_attr_fallbacks": ("set_construction_manifest",),
        "profile_getter": "get_domain_set_construction_profile",
        "compilers": (
            "compile_set_construction_manifest",
            "synthesize_set_construction_manifest",
        ),
        "artifacts": {
            "set-construction-json": ("compile_set_construction_json", "set_construction_manifest.json", "set_construction_manifest_json"),
            "scenic-structural-csv": ("compile_scenic_platform_flat_loads_csv", "scenic_platform_flat_loads.csv", "scenic_platform_flat_loads_csv"),
            "nfpa-hvac-csv": ("compile_nfpa701_hvac_thermal_csv", "nfpa701_hvac_thermal_audit.csv", "nfpa701_hvac_thermal_audit_csv"),
            "construction-brief-md": ("compile_construction_coordinator_brief_md", "construction_coordinator_brief.md", "construction_coordinator_brief_md"),
        },
    },
    "production-sound": {
        "module": "omni_director.tools.production_sound_acoustics",
        "label": "Production Sound, Boom/Lav Directivity, Room Acoustics & BWF iXML",
        "bundle_fn": "export_production_sound_bundle",
        "manifest_attr": "master_production_sound",
        "manifest_attr_fallbacks": ("production_sound_manifest", "production_sound"),
        "profile_getter": "get_domain_production_sound_profile",
        "compilers": (
            "compile_production_sound_manifest",
            "synthesize_production_sound_manifest",
        ),
        "artifacts": {
            "sound-json": ("compile_production_sound_json", "production_sound_manifest.json", "production_sound_manifest_json"),
            "acoustic-matrix-csv": ("compile_boom_lav_acoustic_matrix_csv", "boom_lav_acoustic_matrix.csv", "boom_lav_acoustic_matrix_csv"),
            "bwf-ixml-xml": ("compile_bwf_ixml_sound_report_xml", "bwf_ixml_sound_report.xml", "bwf_ixml_sound_report_xml"),
            "sound-brief-md": ("compile_production_sound_mixer_brief_md", "production_sound_mixer_brief.md", "production_sound_mixer_brief_md"),
        },
    },
    "content-security": {
        "module": "omni_director.tools.content_security_tpn",
        "label": "MPA TPN Content Security, Forensic Watermarking & Optical Sightline Audit",
        "bundle_fn": "export_content_security_bundle",
        "manifest_attr": "master_content_security",
        "manifest_attr_fallbacks": ("content_security_manifest", "content_security", "mpa_tpn_manifest"),
        "profile_getter": "get_domain_content_security_profile",
        "compilers": (
            "compile_content_security_manifest",
            "synthesize_content_security_manifest",
        ),
        "artifacts": {
            "tpn-json": ("compile_content_security_json", "content_security_tpn_manifest.json", "content_security_tpn_manifest_json"),
            "nda-seal-csv": ("compile_tpn_access_nda_seal_ledger_csv", "tpn_access_nda_seal_ledger.csv", "tpn_access_nda_seal_ledger_csv"),
            "watermark-sightline-csv": ("compile_forensic_watermark_sightline_audit_csv", "forensic_watermark_sightline_audit.csv", "forensic_watermark_sightline_audit_csv"),
            "tpn-brief-md": ("compile_mpa_tpn_security_brief_md", "mpa_tpn_security_brief.md", "mpa_tpn_security_brief_md"),
        },
    },
    "set-medic": {
        "module": "omni_director.tools.set_medic_health",
        "label": "Set Medic & Occupational Physiology (WBGT, Wind Chill, NIOSH Noise & EMS Trauma)",
        "bundle_fn": "export_all_set_medic_artifacts",
        "manifest_attr": "master_set_medic",
        "manifest_attr_fallbacks": ("set_medic_manifest", "set_medic"),
        "profile_getter": "get_domain_set_medic_profile",
        "compilers": (
            "compile_set_medic_manifest",
            "synthesize_set_medic_manifest",
        ),
        "artifacts": {
            "set-medic-json": ("compile_set_medic_json", "set_medic_health_manifest.json", "set_medic_health_manifest_json"),
            "wbgt-dosimetry-csv": ("compile_wbgt_noise_dosimetry_csv", "wbgt_noise_dosimetry_ledger.csv", "wbgt_noise_dosimetry_ledger_csv"),
            "ems-response-csv": ("compile_ems_trauma_response_csv", "ems_trauma_response_plan.csv", "ems_trauma_response_plan_csv"),
            "medic-brief-md": ("compile_set_medic_emergency_brief_md", "set_medic_emergency_brief.md", "set_medic_emergency_brief_md"),
        },
    },
    "ocio-aces": {
        "module": "omni_director.tools.ocio_aces_pipeline",
        "label": "OpenColorIO OCIO v2.4 ACES 2.0 Pipeline, IDT Matrix & AP1 Gamut Compression",
        "bundle_fn": "export_all_ocio_aces_artifacts",
        "manifest_attr": "master_ocio_aces",
        "manifest_attr_fallbacks": ("ocio_aces_manifest", "ocio_pipeline", "ocio_aces"),
        "profile_getter": "get_domain_ocio_aces_profile",
        "compilers": (
            "compile_ocio_aces_manifest",
            "synthesize_ocio_aces_manifest",
        ),
        "artifacts": {
            "ocio-json": ("compile_ocio_aces_json", "ocio_aces_pipeline_manifest.json", "ocio_aces_pipeline_manifest_json"),
            "aces-ocio": ("compile_aces_pipeline_config_ocio", "aces_pipeline_config.ocio", "aces_pipeline_config_ocio"),
            "spectral-matrix-csv": ("compile_camera_spectral_metamerism_csv", "camera_spectral_metamerism_matrix.csv", "camera_spectral_metamerism_matrix_csv"),
            "ocio-brief-md": ("compile_ocio_color_pipeline_brief_md", "ocio_color_pipeline_brief.md", "ocio_color_pipeline_brief_md"),
        },
    },
    "transportation-fleet": {
        "module": "omni_director.tools.transportation_fleet",
        "label": "Transportation, Basecamp Fleet Logistics, DOT HOS & Axle-Load Routing",
        "bundle_fn": "export_all_transportation_fleet_artifacts",
        "manifest_attr": "master_transportation_fleet",
        "manifest_attr_fallbacks": ("transportation_fleet_manifest", "transportation_fleet"),
        "profile_getter": "get_domain_transportation_fleet_profile",
        "compilers": (
            "compile_transportation_fleet_manifest",
            "synthesize_transportation_fleet_manifest",
        ),
        "artifacts": {
            "transport-json": ("compile_transportation_fleet_json", "transportation_fleet_manifest.json", "transportation_fleet_manifest_json"),
            "fleet-route-geojson": ("compile_basecamp_fleet_route_geojson", "basecamp_fleet_route.geojson", "basecamp_fleet_route_geojson"),
            "hos-axle-csv": ("compile_fleet_hos_axle_csv", "fleet_hos_axle_ledger.csv", "fleet_hos_axle_ledger_csv"),
            "transport-brief-md": ("compile_transportation_captain_brief_md", "transportation_captain_brief.md", "transportation_captain_brief_md"),
        },
    },
    "camera-exposure": {
        "module": "omni_director.tools.camera_exposure_photometry",
        "label": "Camera Exposure, Sensor Photometry, EMVA 1288 SNR, Mattebox ND & Shutter-Angle Judder",
        "bundle_fn": "export_all_camera_exposure_artifacts",
        "manifest_attr": "master_camera_exposure",
        "manifest_attr_fallbacks": ("camera_exposure_manifest", "camera_exposure"),
        "profile_getter": "get_domain_camera_exposure_profile",
        "compilers": (
            "compile_camera_exposure_manifest",
            "synthesize_camera_exposure_manifest",
        ),
        "artifacts": {
            "exposure-json": ("compile_camera_exposure_json", "camera_exposure_manifest.json", "camera_exposure_manifest_json"),
            "sensor-snr-csv": ("compile_sensor_exposure_snr_csv", "sensor_exposure_snr_ledger.csv", "sensor_exposure_snr_ledger_csv"),
            "mattebox-filters-csv": ("compile_mattebox_filter_pack_csv", "mattebox_filter_pack_order.csv", "mattebox_filter_pack_order_csv"),
            "dp-exposure-md": ("compile_dp_exposure_brief_md", "dp_exposure_photometry_brief.md", "dp_exposure_photometry_brief_md"),
        },
    },
}

_BASE_EXPORT_FORMATS: tuple[str, ...] = (
    "all", "edl", "fcpxml", "csv", "md", "srt", "vtt", "cdl", "stems", "lens", "vp", "moco",
    "lighting", "dof", "lut", "spatial", "vfx", "hdr", "stripboard", "film", "slate", "drone",
    "aicp", "reframe", "qc", "continuity", "review", "c2pa", "safety", "i18n", "spotting",
    "s3d", "ad", "ad-vtt", "art-dept", "economics", "motion-graphics", "mogrt-json",
    "supers-ass", "endcard-md", "coherence", "otio", "coherence-json", "coherence-md",
    "render-jobs", "render-manifest", "take-qa", "rough-cut",
    "treatment", "lookbook", "treatment-md", "treatment-json",
    "imf-dcp", "imf-assetmap", "imf-pkl", "imf-cpl", "dcp-spec",
    "voice-ducking", "voice-cast", "ducking-csv", "viseme-md",
    "color-scopes", "scopes-json", "shot-match-csv", "scopes-md",
    "archive-vault", "bagit-txt", "bag-info", "bag-manifest", "vault-json", "delivery-readme",
    "location-scout", "scout-json", "solar-csv", "tech-scout-md",
    "usd-stage", "usda", "usd-json", "rigging-md",
    "matchmove-bundle", "vfx-matchmove", "matchmove-json", "camera-chan", "distortion-csv", "lens-grid-md",
    "prompt-ab-bundle", "prompt-ab", "prompt-ab-json", "prompt-variant-csv", "prompt-coherence-md",
    "script-supervisor", "dailies", "facing-pages", "dpr", "dailies-json", "camera-sound-csv", "facing-pages-md", "dpr-md",
    "foley-me", "foley", "me-stems", "daw-tracks", "foley-me-json", "foley-cue-csv", "daw-track-csv", "me-qc-md",
    "rights-claims", "rights-claims-json", "legal-supers-csv", "licensing-csv", "bla-report-md",
    "power-dmx", "power-dmx-json", "dmx-patch-csv", "power-phase-csv", "carbon-audit-md",
    "vfx-turnover", "vfx-turnover-json", "vfx-pull-ale", "vfx-bids-csv", "vfx-turnover-md",
    "insurance-wrap", "insurance-wrap-json", "wrap-actuals-csv", "coi-fringe-md",
    "conform", "vast-xml", "conform-edl", "editorial-conform",
    "brand-guardrail", "revision-patch", "brand-revision",
    "dco-matrix", "dco-json", "dco-csv", "dco-fcpxml", "dco-md",
    "audio-turnover", "audio-turnover-json", "pro-tools-csv", "recon-changelist-edl", "audio-turnover-md",
)

_CORE_NLE_FORMAT_CATALOG: tuple[Dict[str, str], ...] = (
    {"format": "all", "flag": "--format all", "target_filename": "<all production artifacts>", "description": "Export full NLE, production department, and RFC 8493 BagIt archive bundle"},
    {"format": "edl", "flag": "--format edl", "target_filename": "timeline.edl", "description": "CMX 3600 Edit Decision List at 24fps with embedded ASC CDL"},
    {"format": "fcpxml", "flag": "--format fcpxml", "target_filename": "sequence.fcpxml", "description": "Final Cut Pro / DaVinci Resolve FCPXML v1.10 timeline"},
    {"format": "csv", "flag": "--format csv", "target_filename": "shot_list.csv", "description": "Structured AD / Line Producer shot list CSV"},
    {"format": "md", "flag": "--format md", "target_filename": "call_sheet.md", "description": "Director shoot brief & production call sheet Markdown"},
    {"format": "srt", "flag": "--format srt", "target_filename": "subtitles.srt", "description": "SubRip (.srt) dialogue subtitle track"},
    {"format": "vtt", "flag": "--format vtt", "target_filename": "subtitles.vtt", "description": "WebVTT (.vtt) web cinema caption track"},
    {"format": "cdl", "flag": "--format cdl", "target_filename": "production_grade.cdl", "description": "ASC CDL v1.2 primary color grade XML"},
    {"format": "stems", "flag": "--format stems", "target_filename": "audio_stems_manifest.json", "description": "Broadcast loudness & audio stems manifest JSON"},
    {"format": "otio", "flag": "--otio", "target_filename": "production_timeline.otio", "description": "ASWF OpenTimelineIO 0.16 multi-track timeline"},
    {"format": "archive-vault", "flag": "--archive-vault", "target_filename": "archive_vault_manifest.json", "description": "RFC 8493 BagIt archive vault & SHA-256 manifest package"},
)


def _build_export_formats_catalog() -> Dict[str, Any]:
    """Builds a structured discovery catalog of all supported `omni export` formats and standalone flags."""
    optional_subsystems: List[Dict[str, Any]] = []
    optional_artifact_formats: List[Dict[str, str]] = []
    for sub_key, sub_cfg in _OPTIONAL_SUBSYSTEM_SPECS.items():
        art_entries: List[Dict[str, str]] = []
        for art_fmt, art_spec in sub_cfg.get("artifacts", {}).items():
            if not isinstance(art_spec, (tuple, list)) or len(art_spec) < 3:
                continue
            _, filename, export_key = art_spec[0], art_spec[1], art_spec[2]
            entry = {
                "format": art_fmt,
                "flag": f"--{art_fmt}",
                "filename": str(filename),
                "export_key": str(export_key),
                "subsystem": sub_key,
            }
            art_entries.append(entry)
            optional_artifact_formats.append(entry)
        optional_subsystems.append({
            "subsystem": sub_key,
            "label": str(sub_cfg.get("label", sub_key)),
            "bundle_format": sub_key,
            "bundle_flag": f"--{sub_key}",
            "artifact_count": len(art_entries),
            "artifacts": art_entries,
        })

    all_format_choices: List[str] = list(_BASE_EXPORT_FORMATS)
    for sub in optional_subsystems:
        if sub["bundle_format"] not in all_format_choices:
            all_format_choices.append(sub["bundle_format"])
        for art in sub["artifacts"]:
            if art["format"] not in all_format_choices:
                all_format_choices.append(art["format"])

    return {
        "version": __version__,
        "total_formats": len(all_format_choices),
        "total_base_formats": len(_BASE_EXPORT_FORMATS),
        "total_optional_subsystems": len(optional_subsystems),
        "total_optional_artifacts": len(optional_artifact_formats),
        "core_nle_formats": list(_CORE_NLE_FORMAT_CATALOG),
        "base_formats": list(_BASE_EXPORT_FORMATS),
        "optional_subsystems": optional_subsystems,
        "optional_artifact_formats": optional_artifact_formats,
        "all_format_choices": all_format_choices,
    }


def _print_export_formats_catalog(as_json: bool = False) -> int:
    """Prints the `omni export --list-formats` catalog in JSON, Rich tables, or plain text."""
    catalog = _build_export_formats_catalog()
    if as_json:
        print(json.dumps(catalog, indent=2))
        return 0

    if HAS_RICH:
        term_width = max(160, shutil.get_terminal_size((160, 40)).columns)
        console = Console(width=term_width)
        core_table = Table(
            title=f"Omni Export — Core NLE & Base Formats (v{__version__})",
            border_style="cyan",
        )
        core_table.add_column("Format", style="bold green", no_wrap=True)
        core_table.add_column("Flag / Invocation", style="cyan", no_wrap=True)
        core_table.add_column("Target Filename", style="yellow", no_wrap=True)
        core_table.add_column("Description", style="white", overflow="fold")
        for row in catalog["core_nle_formats"]:
            core_table.add_row(row["format"], row["flag"], row["target_filename"], row["description"])
        console.print(core_table)

        sub_table = Table(
            title=(
                f"Optional Subsystem Bundles & Individual Artifact Formats "
                f"({catalog['total_optional_subsystems']} subsystems, {catalog['total_optional_artifacts']} artifacts)"
            ),
            border_style="magenta",
        )
        sub_table.add_column("Subsystem Bundle (--flag)", style="bold green", no_wrap=True)
        sub_table.add_column("Label", style="white", overflow="fold")
        sub_table.add_column("Individual Formats (--flag)", style="cyan", no_wrap=True)
        sub_table.add_column("Target Filenames", style="yellow", no_wrap=True)
        for sub in catalog["optional_subsystems"]:
            art_flags = "\n".join(f"{a['format']} ({a['flag']})" for a in sub["artifacts"])
            art_files = "\n".join(a["filename"] for a in sub["artifacts"])
            sub_table.add_row(
                f"{sub['bundle_format']}\n[dim]{sub['bundle_flag']}[/dim]",
                sub["label"],
                art_flags,
                art_files,
            )
        console.print(sub_table)
        console.print(
            f"[dim]Total export --format choices: {catalog['total_formats']} "
            f"({catalog['total_base_formats']} base + {catalog['total_optional_subsystems']} subsystem bundles + "
            f"{catalog['total_optional_artifacts']} optional subsystem artifacts). "
            f"Use `omni export --list-formats --json` for machine-readable output.[/dim]"
        )
    else:
        print(f"Omni Export Formats Catalog (v{__version__})")
        print("=" * 72)
        print("Core NLE Formats:")
        for row in catalog["core_nle_formats"]:
            print(f"  - {row['format']:16s} | {row['flag']:22s} | {row['target_filename']} — {row['description']}")
        print(f"\nOptional Subsystem Bundles ({catalog['total_optional_subsystems']} subsystems, {catalog['total_optional_artifacts']} artifacts):")
        for sub in catalog["optional_subsystems"]:
            print(f"  [{sub['bundle_format']}] ({sub['bundle_flag']}) — {sub['label']}")
            for art in sub["artifacts"]:
                print(f"      - {art['format']:24s} ({art['flag']:26s}) -> {art['filename']}")
        print(f"\nTotal --format choices: {catalog['total_formats']}")
    return 0


def print_banner() -> None:
    banner_text = (
        f"[bold cyan]OMNI MOVIE DIRECTOR {__version__}[/bold cyan] [dim]| ADK 2.0 Multi-Agent Cinema Engine[/dim]\n"
        "[italic]Gemini 4 Argon (Lead) • Gemini 3.8 Flash • Nano Banana • Gemini Omni[/italic]"
    )
    if HAS_RICH:
        console = Console()
        console.print(Panel(banner_text, border_style="cyan"))
    else:
        print("=" * 70)
        print(f"OMNI MOVIE DIRECTOR {__version__} | ADK 2.0 Multi-Agent Cinema Engine")
        print("=" * 70)


def list_presets() -> None:
    print_banner()
    if HAS_RICH:
        console = Console()
        table = Table(title="Built-in Production Bible Presets", border_style="dim")
        table.add_column("Preset Name", style="bold green")
        table.add_column("Creative Regime", style="yellow")
        table.add_column("Mode", style="cyan")
        table.add_column("Title & Logline", style="white")

        for key, bible in PRESETS.items():
            table.add_row(
                key,
                "Regime 2 (Kinetic)" if "Regime 2" in bible.creative_regime.value else "Regime 1 (Atmos)",
                "Mode B (Extension)" if "Mode B" in bible.storytelling_mode.value else "Mode A (Montage)",
                f"[bold]{bible.project_title}[/bold]\n[dim]{bible.logline[:100]}...[/dim]",
            )
        console.print(table)
    else:
        print("\nAvailable Presets:")
        for key, bible in PRESETS.items():
            print(f"- {key}: {bible.project_title} ({bible.creative_regime.value})")


def print_doctor_table(report: DoctorReport, console: Console) -> None:
    table = Table(title=f"Omni Director System Doctor (v{report.version})", border_style="cyan")
    table.add_column("Diagnostic Check", style="bold white")
    table.add_column("Status", style="bold")
    table.add_column("Message", style="dim")
    table.add_column("Remediation", style="yellow")
    for check in report.checks:
        status_style = "green" if check.status.value == "PASS" else ("yellow" if check.status.value == "WARN" else "red")
        table.add_row(
            check.name,
            f"[{status_style}]{check.status.value}[/{status_style}]",
            check.message,
            check.remediation or "None",
        )
    console.print(table)


def print_council_table(report: ProductCouncilReport, console: Console) -> None:
    status_tag = f"[green]PASS ({report.overall_score:.1f}/100.0)[/green]" if report.passed else f"[red]FAIL ({report.overall_score:.1f}/100.0)[/red]"
    table = Table(
        title=f"Autonomous Product Council Scorecard: {report.project_title} — {status_tag}",
        border_style="magenta",
    )
    table.add_column("Council Persona", style="bold white")
    table.add_column("Weight", style="cyan")
    table.add_column("Score", style="bold")
    table.add_column("Findings", style="dim")
    table.add_column("Status", style="bold")

    for persona, review in report.persona_reviews.items():
        status_str = "[green]APPROVED[/green]" if review.passed else "[red]REJECTED[/red]"
        score_str = f"{review.score:.1f} / {review.max_score:.1f}"
        findings_summary = f"{len(review.findings)} finding(s)"
        if review.findings:
            findings_summary += f" ({review.critical_count} critical)"
        table.add_row(
            review.persona_title or persona,
            f"{review.max_score:.0f} pts",
            score_str,
            findings_summary,
            status_str,
        )
    console.print(table)


def handle_doctor(args_list: List[str]) -> int:
    parser = argparse.ArgumentParser(prog="omni doctor", description="Omni Director Environment & Configuration Doctor")
    parser.add_argument("--output-dir", "-o", type=str, default="./output", help="Directory to verify write access")
    parser.add_argument("--json", action="store_true", help="Output doctor report as JSON to stdout")
    args, _ = parser.parse_known_args(args_list)

    report = run_doctor(output_dir=args.output_dir)

    if args.json:
        print(report.model_dump_json(indent=2))
    elif HAS_RICH:
        console = Console()
        print_banner()
        print_doctor_table(report, console)
        if report.passed:
            console.print("\n[bold green]✓ System doctor diagnostics passed: All core dependencies and models ready.[/bold green]")
        else:
            console.print("\n[bold red]✗ System doctor diagnostics failed: Correct issues listed above.[/bold red]")
    else:
        print(f"\n--- Omni Director System Doctor (v{report.version}) ---")
        for check in report.checks:
            print(f"[{check.status.value}] {check.name}: {check.message}")
            if check.remediation:
                print(f"  Remediation: {check.remediation}")
        print("Status:", "PASSED" if report.passed else "FAILED")

    return 0 if report.passed else 1


def handle_council(args_list: List[str]) -> int:
    parser = argparse.ArgumentParser(prog="omni council", description="Autonomous Product Council Quality Audit")
    parser.add_argument("--preset", type=str, default=None, choices=list(PRESETS.keys()), help="Audit a specific preset")
    parser.add_argument("--bible-file", "-b", type=str, default=None, help="Audit a custom MasterProductionBible JSON file")
    parser.add_argument("--all-presets", action="store_true", default=False, help="Explicitly audit all golden presets")
    parser.add_argument("--output-dir", "-o", type=str, default="./output", help="Output directory for reports")
    parser.add_argument("--council-strict", action="store_true", default=False, help="Exit with code 2 if overall score < 88.0 or critical findings > 0")
    parser.add_argument("--json", action="store_true", default=False, help="Emit JSON audit report")
    parser.add_argument("--no-heal", action="store_true", default=False, help="Disable auto-healing of defective scene prompts")

    args = parser.parse_args(args_list)
    output_path = Path(args.output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    pipeline = DirectorPipeline()
    orchestrator = ProductCouncilOrchestrator(config=pipeline.config)

    targets: List[tuple[str, Optional[MasterProductionBible]]] = []
    if args.bible_file:
        bible_p = Path(args.bible_file)
        if not bible_p.exists() or not bible_p.is_file():
            print(f"Error: Bible file does not exist at '{args.bible_file}'", file=sys.stderr)
            return 1
        try:
            bible = load_bible_from_json(args.bible_file)
            targets.append((Path(args.bible_file).stem, bible))
        except Exception as exc:
            print(f"Error loading bible file '{args.bible_file}': {exc}", file=sys.stderr)
            return 1
    elif args.preset:
        targets.append((args.preset, get_preset_bible(args.preset)))
    else:
        # Default: audit canonical golden presets (deduplicate alias unless --all-presets is passed)
        preset_keys = list(CURATED_PRESETS.keys())
        if not args.all_presets:
            preset_keys = [k for k in preset_keys if k != "sephora-london-pulse"]
        for key in preset_keys:
            targets.append((key, get_preset_bible(key)))

    overall_success = True
    reports: List[ProductCouncilReport] = []

    for name, bible in targets:
        bundle = pipeline.run(
            preset_name=name if name in PRESETS else None,
            bible=bible,
            output_dir=args.output_dir,
            render_video=False,
            dry_run=True,
            run_council=False,
        )
        report = orchestrator.audit(
            bundle=bundle,
            bible=bundle.bible,
            auto_heal=not args.no_heal,
            output_dir=output_path,
        )
        bundle.council_report = report
        telemetry_obj = getattr(pipeline, "telemetry", None)
        if telemetry_obj is None:
            from omni_director.telemetry import RuntimeTelemetry
            telemetry_obj = RuntimeTelemetry(project_title=bundle.bible.project_title)
        bundle.telemetry = telemetry_obj.to_dict()
        bundle_json_file = Path(bundle.bundle_json_path) if bundle.bundle_json_path else (output_path / "production_bundle.json")
        bundle_json_file.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")
        telemetry_obj.write_manifest(output_path)
        bundle.telemetry = telemetry_obj.to_dict()
        reports.append(report)

        if not report.passed or report.overall_score < 88.0 or report.critical_findings_count > 0:
            overall_success = False

    if args.json:
        if len(reports) == 1:
            print(reports[0].model_dump_json(indent=2))
        else:
            print(json.dumps([r.model_dump(mode="json") for r in reports], indent=2))
    elif HAS_RICH:
        console = Console()
        print_banner()
        for report in reports:
            print_council_table(report, console)
            console.print("")
    else:
        for report in reports:
            print(f"\nCouncil Report for {report.project_title}: {report.overall_score:.1f}/100.0 (Passed: {report.passed})")
            for persona, review in report.persona_reviews.items():
                print(f"  {persona}: {review.score:.1f}/{review.max_score:.1f} ({len(review.findings)} findings)")

    if args.council_strict and not overall_success:
        if HAS_RICH:
            Console().print("[bold red]✗ Council Strict Check Failed: Score < 88.0 or Critical Findings present.[/bold red]")
        else:
            print("Council Strict Check Failed: Score < 88.0 or Critical Findings present.", file=sys.stderr)
        return 2

    return 0


def _load_and_apply_patch_file(
    bible: MasterProductionBible,
    patch_path: str,
    *,
    err_stream: bool = False,
) -> tuple[MasterProductionBible, Any]:
    """Loads revision patches from JSON, applies them with rehydration, and prints blast-radius summary."""
    from omni_director.schemas import RevisionPatchOperationSpec
    from omni_director.tools.brand_revision_engine import apply_revision_patches

    p = Path(patch_path)
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"Patch file does not exist at '{patch_path}'")

    raw_data = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(raw_data, list):
        raw_ops = raw_data
    elif isinstance(raw_data, dict):
        if "patch_operations" in raw_data and isinstance(raw_data["patch_operations"], list):
            raw_ops = raw_data["patch_operations"]
        elif "operations" in raw_data and isinstance(raw_data["operations"], list):
            raw_ops = raw_data["operations"]
        elif "patches" in raw_data and isinstance(raw_data["patches"], list):
            raw_ops = raw_data["patches"]
        elif "scene_patches" in raw_data and isinstance(raw_data["scene_patches"], list):
            raw_ops = []
            for idx, sp in enumerate(raw_data["scene_patches"], start=1):
                if isinstance(sp, dict) and "target_field" not in sp:
                    raw_ops.append({
                        "patch_id": sp.get("patch_id", f"PATCH_{idx:02d}"),
                        "scene_number": int(sp.get("scene_number") or sp.get("scene_index") or 1),
                        "target_field": sp.get("field") or sp.get("target") or "prompt_copy",
                        "old_value": str(sp.get("old_value", "")),
                        "new_value": str(sp.get("new_value", sp.get("value", ""))),
                        "rationale": str(sp.get("rationale", sp.get("reason", ""))),
                    })
                else:
                    raw_ops.append(sp)
        elif "target_field" in raw_data:
            raw_ops = [raw_data]
        else:
            raise ValueError(
                f"Patch JSON '{patch_path}' must be a list of patch operations or contain 'patch_operations'."
            )
    else:
        raise ValueError(f"Unsupported JSON root type in patch file '{patch_path}'")

    ops = [RevisionPatchOperationSpec.model_validate(item) for item in raw_ops]
    updated_bible, br_manifest = apply_revision_patches(bible, ops, rehydrate=True)

    br = br_manifest.blast_radius
    stream = sys.stderr if err_stream else sys.stdout
    print(
        f"Applied {len(br_manifest.patch_operations)} revision patch(es) "
        f"[{br_manifest.revision_tag}]: "
        f"brand_safety_score={br_manifest.brand_safety_score:.1f}/100.0, "
        f"blocking_violations={br_manifest.blocking_violations_count}, "
        f"delta_runtime={br.delta_runtime_sec:+.2f}s, "
        f"delta_aicp=${br.delta_aicp_usd:+,.2f}, "
        f"delta_compute=${br.delta_compute_usd:+,.4f}, "
        f"otio_impacted={','.join(br.otio_checks_impacted) or 'none'}, "
        f"requires_re_render={br.requires_re_render}",
        file=stream,
    )
    return updated_bible, br_manifest


def handle_export(args_list: List[str]) -> int:
    """Exports NLE timeline, shot list CSV, call sheet MD, and SRT/VTT subtitles for a preset or Bible file."""
    from omni_director.tools.dialogue import compile_subtitles_srt, compile_subtitles_vtt
    from omni_director.tools.nle_export import (
        export_all_nle_artifacts,
        export_cmx3600_edl,
        export_fcpxml,
        export_production_callsheet_md,
        export_shot_list_csv,
    )
    from omni_director.tools.color_grade import export_asc_cdl_file
    from omni_director.tools.audio_mixer import export_audio_stems_file
    from omni_director.tools.optical_lens import export_lens_metadata_file
    from omni_director.tools.virtual_production import export_virtual_production_bundle
    from omni_director.tools.moco_kinematics import export_moco_bundle
    from omni_director.tools.lighting_rig import export_lighting_bundle
    from omni_director.tools.dof_simulator import (
        export_dof_bundle,
        export_focus_puller_cue_sheet,
        export_optical_chart_json,
    )
    from omni_director.tools.dit_lut import (
        export_dit_cart_manifest_json,
        export_lut_bundle,
        export_master_cube_lut,
    )
    from omni_director.tools.spatial_audio import (
        export_adm_spatial_json,
        export_ambisonic_track_csv,
        export_spatial_audio_bundle,
        export_web_audio_spatial_config,
        synthesize_default_spatial_audio,
    )
    from omni_director.tools.vfx_compositor import (
        export_cryptomatte_sidecar_json,
        export_nuke_comp_script,
        export_openexr_channel_manifest_json,
        export_vfx_compositing_bundle,
    )
    from omni_director.tools.hdr_signal import (
        export_hdr10_metadata_json,
        export_hlg_broadcast_xml,
        export_resolve_hdr_xml,
        export_hdr_bundle,
    )
    from omni_director.tools.stripboard_scheduler import (
        export_movie_magic_xml,
        export_stripboard_csv,
        export_dood_csv,
        export_stripboard_bundle,
        generate_stripboard_schedule,
    )
    from omni_director.tools.film_emulation import (
        export_film_emulation_bundle,
        generate_davinci_dctl_shader,
        export_film_stock_ale,
        synthesize_default_film_stock,
    )
    from omni_director.tools.clapper_slate import (
        export_slate_bundle,
        generate_asc_mhl_xml,
        generate_clapper_slate_log_csv,
        generate_sound_sync_ale,
        synthesize_default_slate_spec,
    )
    from omni_director.tools.drone_flight import (
        export_drone_flight_bundle,
        generate_drone_flight_kml,
        generate_drone_flight_gpx,
        synthesize_default_drone_flight,
    )
    from omni_director.tools.aicp_budget import (
        export_aicp_budget_bundle,
        generate_aicp_bid_sheet_csv,
        generate_aicp_bid_manifest_json,
        synthesize_default_aicp_bid,
    )
    from omni_director.tools.delivery_reframe import (
        export_reframe_bundle,
        generate_cutdown_edl,
        generate_reframe_fcpxml,
        generate_reframe_manifest_json,
        generate_reframe_matrix_csv,
    )
    from omni_director.tools.broadcast_qc import (
        export_broadcast_qc_bundle,
        generate_clearance_matrix_csv,
        generate_qc_certificate_md,
        generate_qc_manifest_json,
    )
    from omni_director.tools.continuity_blocking import (
        export_continuity_bundle,
        generate_blocking_floorplan_svg,
        generate_continuity_log_csv,
        generate_continuity_manifest_json,
    )
    from omni_director.tools.review_notes import (
        export_review_bundle,
        generate_client_signoff_md,
        generate_frameio_review_json,
        generate_resolve_marker_edl,
        generate_review_fcpxml_markers,
        generate_review_notes_csv,
    )

    _dynamic_optional_desc = ", ".join(
        f"{_cfg['label']} ({_key})" for _key, _cfg in _OPTIONAL_SUBSYSTEM_SPECS.items()
    )
    parser = argparse.ArgumentParser(
        prog="omni export",
        description=(
            "Export NLE timelines (EDL/FCPXML/OTIO), shot lists, call sheets, subtitles, CDL color grades, "
            "audio stem manifests, lens packages, virtual production stage manifests, MoCo kinematics tracks, "
            "lighting plots, optical DoF charts, DIT 3D LUT suites, spatial audio packages, VFX compositing manifests, "
            "HDR broadcast color volume packages, 1st AD stripboard production schedules, film stock emulation bundles, "
            "clapper slate packages, drone flight paths (KML/GPX), AICP commercial production bids, multi-aspect social "
            "reframe cutdowns, Broadcast QC / PSE / Rights clearance packages, 180-degree continuity blocking floorplans, "
            "client review marker/signoff packages, C2PA Content Credentials / AI disclosure / likeness consent packages, "
            "on-set safety JSA / risk manifests, multi-territory localization / ADR / IMSC1 TTML packages, editorial "
            "J-Cut / L-Cut spotting & beat-grid split-edit bundles, stereoscopic 3D (s3d / MV-HEVC) spatial manifests, "
            "audio description (ad / ad-vtt) accessibility tracks, wardrobe & prop art department (art-dept) continuity "
            "bibles, Gemini compute render economics (economics), Motion Graphics MOGRT/ASS/end-card specs "
            "(motion-graphics), OpenTimelineIO 7-track & cross-department coherence matrices (coherence), digital "
            "colorimetry scopes & shot-match CDL continuity (color-scopes), RFC 8493 BagIt archive vault packages "
            "(archive-vault), location tech scout & solar ephemeris (location-scout), OpenUSD 3D pre-vis stages "
            "(usd-stage), VFX camera matchmove & ST-Map distortion (matchmove-bundle), prompt A/B benchmark harnesses "
            "(prompt-ab-bundle), script supervisor dailies & DPRs (script-supervisor), foley cue sheets & M&E stem QC "
            "(foley-me), BLA legal supers & talent/music clearance (rights-claims), 3-phase power/DMX512 & carbon "
            "telemetry (power-dmx), VFX shot turnover & ShotGrid vendor bids (vfx-turnover), production insurance COI, "
            "guild fringe & wrap actuals variance (insurance-wrap), editorial conform / VAST 4.2 ad tags & multi-channel "
            "trafficking (editorial-conform / conform), brand safety guardrails & client revision patch bundles "
            "(brand-revision / brand-guardrail / revision-patch), DCO campaign matrices & variant trafficking "
            "(dco-matrix), Pro Tools AAF audio turnover & picture-lock re-conform changelists (audio-turnover), "
            f"and registered optional subsystems: {_dynamic_optional_desc}."
        ),
    )
    parser.add_argument("--preset", type=str, default=None, choices=list(PRESETS.keys()), help="Preset name to export")
    parser.add_argument("--bible-file", "-b", type=str, default=None, help="Path to MasterProductionBible or ProductionBundle JSON")
    parser.add_argument("--baseline-bible", type=str, default=None, help="Path to baseline MasterProductionBible or ProductionBundle JSON for revision diff or picture-lock audio recon generation")
    parser.add_argument("--apply-patch", type=str, default=None, help="Path to RevisionPatchOperationSpec JSON or revision_patch_bundle.patch.json to apply with rehydration before export")
    _optional_export_formats: List[str] = []
    for _spec_key, _spec_cfg in _OPTIONAL_SUBSYSTEM_SPECS.items():
        _optional_export_formats.append(_spec_key)
        _optional_export_formats.extend(_spec_cfg["artifacts"].keys())
    _all_export_format_choices: List[str] = list(_BASE_EXPORT_FORMATS) + [
        _choice for _choice in _optional_export_formats if _choice not in _BASE_EXPORT_FORMATS
    ]
    _optional_subsystem_keys_help = ", ".join(_OPTIONAL_SUBSYSTEM_SPECS.keys())
    parser.add_argument(
        "--format",
        "-f",
        type=str,
        default=None,
        choices=_all_export_format_choices,
        help=(
            "Artifact format to export (default: all; includes render-jobs, rough-cut, treatment, imf-dcp, "
            "voice-ducking, color-scopes, archive-vault, location-scout, usd-stage, matchmove-bundle, "
            "prompt-ab-bundle, script-supervisor, foley-me, rights-claims, power-dmx, vfx-turnover, "
            "insurance-wrap, conform, editorial-conform, brand-revision, dco-matrix, audio-turnover, "
            f"{_optional_subsystem_keys_help}, etc.)"
        ),
    )
    parser.add_argument(
        "--list-formats",
        action="store_true",
        default=False,
        help="List all supported export formats, optional subsystem bundles, standalone CLI flags, and target filenames, then exit",
    )
    parser.add_argument("--dof-chart", action="store_true", help="Export optical hyperfocal chart JSON (dof_chart.json)")
    parser.add_argument("--cue-sheet", action="store_true", help="Export 1st AC Focus Puller cue sheet CSV (focus_puller_cue_sheet.csv)")
    parser.add_argument("--cube-lut", action="store_true", help="Export master 3D LUT .cube file (production_look.cube)")
    parser.add_argument("--dit-manifest", action="store_true", help="Export DIT cart offload manifest JSON (dit_cart_manifest.json)")
    parser.add_argument("--spatial-adm", action="store_true", help="Export ADM spatial audio metadata JSON (spatial_audio_adm.json)")
    parser.add_argument("--ambisonic-csv", action="store_true", help="Export HOA 3rd-order ambisonic track CSV (ambisonic_b_format.csv)")
    parser.add_argument("--webaudio-config", action="store_true", help="Export Web Audio HRTF spatial panner config JSON (webaudio_spatial_config.json)")
    parser.add_argument("--vfx-manifest", action="store_true", help="Export OpenEXR channel manifest JSON (openexr_channels.json)")
    parser.add_argument("--cryptomatte-sidecar", action="store_true", help="Export Cryptomatte sidecar JSON (cryptomatte_manifest.json)")
    parser.add_argument("--nuke-script", action="store_true", help="Export Foundry Nuke compositing script (nuke_composite.nk)")
    parser.add_argument("--hdr-json", action="store_true", help="Export HDR10 / SMPTE ST 2086 metadata JSON (hdr10_metadata.json)")
    parser.add_argument("--hlg-xml", action="store_true", help="Export ARIB STD-B67 / BT.2100 HLG broadcast XML (hlg_broadcast.xml)")
    parser.add_argument("--resolve-hdr", action="store_true", help="Export DaVinci Resolve HDR color management XML (resolve_hdr_rcm.xml)")
    parser.add_argument("--movie-magic-xml", action="store_true", help="Export Movie Magic Scheduling XML (movie_magic_schedule.xml)")
    parser.add_argument("--stripboard-csv", action="store_true", help="Export 1st AD Stripboard schedule CSV (stripboard_schedule.csv)")
    parser.add_argument("--dood-csv", action="store_true", help="Export SAG-AFTRA Day-Out-of-Days matrix CSV (dood_matrix.csv)")
    parser.add_argument("--film-dctl", action="store_true", help="Export DaVinci Resolve DCTL film emulation shader (film_emulation.dctl & film_stock_shader.dctl)")
    parser.add_argument("--film-ale", action="store_true", help="Export film stock Avid Log Exchange (film_stock.ale)")
    parser.add_argument("--mhl-xml", action="store_true", help="Export ASC-MHL media hash list XML (asc_mhl_manifest.xml)")
    parser.add_argument("--sound-ale", action="store_true", help="Export sound sync Avid Log Exchange (sound_sync.ale)")
    parser.add_argument("--slate-csv", action="store_true", help="Export clapper slate log CSV (clapper_slate_log.csv)")
    parser.add_argument("--drone-kml", action="store_true", help="Export Google Earth / DJI Pilot 2 flight path KML (flight_path.kml)")
    parser.add_argument("--drone-gpx", action="store_true", help="Export GPS Exchange format waypoint GPX (flight_waypoints.gpx)")
    parser.add_argument("--aicp-csv", action="store_true", help="Export AICP commercial production bid sheet CSV (aicp_bid_sheet.csv)")
    parser.add_argument("--aicp-json", action="store_true", help="Export AICP bid manifest JSON (aicp_bid_manifest.json)")
    parser.add_argument("--reframe-csv", action="store_true", help="Export multi-aspect reframe crop & UI safe-zone CSV (reframe_crop_matrix.csv)")
    parser.add_argument("--cutdown-edl", action="store_true", help="Export :15s and :06s editorial cutdown CMX 3600 EDLs (cutdown_15s.edl, cutdown_06s.edl)")
    parser.add_argument("--reframe-fcpxml", action="store_true", help="Export 9:16 social reframe FCPXML v1.10 timeline (reframe_9x16.fcpxml)")
    parser.add_argument("--reframe-json", action="store_true", help="Export multi-aspect reframe manifest JSON (delivery_reframe_manifest.json)")
    parser.add_argument("--qc-cert", action="store_true", help="Export Broadcast QC & PSE safety certificate Markdown (broadcast_qc_certificate.md)")
    parser.add_argument("--clearance-csv", action="store_true", help="Export legal & rights clearance matrix CSV (rights_clearance_matrix.csv)")
    parser.add_argument("--qc-json", action="store_true", help="Export Broadcast QC & rights manifest JSON (broadcast_qc_manifest.json)")
    parser.add_argument("--continuity-csv", action="store_true", help="Export 180-degree continuity blocking log CSV (continuity_log.csv)")
    parser.add_argument("--blocking-svg", action="store_true", help="Export overhead 2D blocking floorplan SVG (blocking_floorplan.svg)")
    parser.add_argument("--continuity-json", action="store_true", help="Export continuity blocking manifest JSON (continuity_manifest.json)")
    parser.add_argument("--review-edl", action="store_true", help="Export DaVinci Resolve / Avid locator marker EDL (review_markers.edl)")
    parser.add_argument("--review-fcpxml", action="store_true", help="Export FCPXML v1.10 timeline markers (review_markers.fcpxml)")
    parser.add_argument("--review-json", action="store_true", help="Export Frame.io-compatible review annotations JSON (review_notes_frameio.json)")
    parser.add_argument("--review-csv", action="store_true", help="Export client review annotations ledger CSV (review_notes.csv)")
    parser.add_argument("--signoff-md", action="store_true", help="Export client review & live-render signoff report Markdown (client_signoff_report.md)")
    parser.add_argument("--c2pa-json", action="store_true", help="Export C2PA Content Credentials manifest JSON (c2pa_manifest.json)")
    parser.add_argument("--disclosure-md", action="store_true", help="Export synthetic AI disclosure certificate Markdown (ai_disclosure_certificate.md)")
    parser.add_argument("--likeness-csv", action="store_true", help="Export talent likeness & voice consent ledger CSV (likeness_consent_ledger.csv)")
    parser.add_argument("--safety-md", action="store_true", help="Export on-set safety bulletin Markdown (safety_bulletin.md)")
    parser.add_argument("--safety-csv", action="store_true", help="Export Job Safety Analysis (JSA) matrix CSV (safety_jsa_matrix.csv)")
    parser.add_argument("--safety-json", action="store_true", help="Export on-set safety risk manifest JSON (safety_risk_manifest.json)")
    parser.add_argument("--i18n-json", action="store_true", help="Export multi-territory localization manifest JSON (localization_manifest.json)")
    parser.add_argument("--adr-csv", action="store_true", help="Export ADR dubbing cue sheet CSV (adr_cue_sheet.csv)")
    parser.add_argument("--ttml", action="store_true", help="Export IMSC1 TTML timed-text subtitles (subtitles_localized.ttml)")
    parser.add_argument("--locales", type=str, default=None, help="Comma-separated BCP-47 locale list for localization/ADR export (e.g. en-US,de-DE,fr-FR,ja-JP)")
    parser.add_argument("--spotting-json", action="store_true", help="Export editorial spotting & beat-grid manifest JSON (spotting_manifest.json)")
    parser.add_argument("--spotting-csv", action="store_true", help="Export music & foley spotting cue sheet CSV (spotting_cue_sheet.csv)")
    parser.add_argument("--spotting-md", action="store_true", help="Export editorial J-Cut / L-Cut spotting sheet Markdown (spotting_sheet.md)")
    parser.add_argument("--split-edl", action="store_true", help="Export CMX 3600 split-edit EDL with staggered V/A/A2 J/L-Cut events (timeline_split_edits.edl)")
    s3d_group = parser.add_argument_group("Export Subsystem: Stereoscopic 3D & Spatial Video (PM-FEAT-029)")
    s3d_group.add_argument("--s3d-csv", action="store_true", help="Export S3D IO/Convergence parallax log CSV (s3d_parallax_log.csv)")
    s3d_group.add_argument("--spatial-manifest", action="store_true", help="Export MV-HEVC spatial video manifest JSON (spatial_video_manifest.json)")
    pic_car_group = parser.add_argument_group("Export Subsystem: Picture Car & Convoy ITC (PM-FEAT-065)")
    pic_car_group.add_argument("--picture-car", action="store_true", help="Export all PM-FEAT-065 Picture Car logistics & ITC safety artifacts")
    pic_car_group.add_argument("--picture-car-json", action="store_true", help="Export picture car manifest JSON")
    pic_car_group.add_argument("--convoy-physics-csv", action="store_true", help="Export convoy spacing & kinetic physics CSV")
    pic_car_group.add_argument("--trailer-load-csv", action="store_true", help="Export insert trailer weight limit load sheet CSV")
    pic_car_group.add_argument("--roadblock-itc-md", action="store_true", help="Export rolling roadblock ITC clearance certificate Markdown")
    vol_scan_group = parser.add_argument_group("Export Subsystem: Volumetric Scan & LiDAR (PM-FEAT-066)")
    vol_scan_group.add_argument("--volumetric-scan", action="store_true", help="Export all PM-FEAT-066 Volumetric LiDAR & Photogrammetry artifacts")
    vol_scan_group.add_argument("--volumetric-json", action="store_true", help="Export volumetric scan manifest JSON")
    vol_scan_group.add_argument("--point-cloud-csv", action="store_true", help="Export LiDAR point cloud density matrix CSV")
    vol_scan_group.add_argument("--albedo-md", action="store_true", help="Export cross-polarized albedo & diffuse texturing Markdown")
    vol_scan_group.add_argument("--digital-double-csv", action="store_true", help="Export digital double VFX turnover mapping CSV")
    underwater_group = parser.add_argument_group("Export Subsystem: Underwater Cinematography & Marine Logistics (PM-FEAT-067)")
    underwater_group.add_argument("--underwater-marine", action="store_true", help="Export all PM-FEAT-067 Underwater cinematography & marine logistics artifacts")
    underwater_group.add_argument("--underwater-json", action="store_true", help="Export underwater marine manifest JSON")
    underwater_group.add_argument("--hydro-absorption-csv", action="store_true", help="Export hydrodynamic light absorption spectral decay CSV")
    underwater_group.add_argument("--diver-safety-csv", action="store_true", help="Export diver safety roster & dive decompression table CSV")
    underwater_group.add_argument("--housing-spec-md", action="store_true", help="Export underwater camera housing & pressure enclosure spec Markdown")
    meteo_group = parser.add_argument_group("Export Subsystem: Meteorological Tracking & Atmospheric Magic-Hour (PM-FEAT-068)")
    meteo_group.add_argument("--meteorological-forecast", action="store_true", help="Export all PM-FEAT-068 Meteorological tracking & atmospheric magic-hour forecasting artifacts")
    meteo_group.add_argument("--meteorological-json", action="store_true", help="Export meteorological forecast manifest JSON")
    meteo_group.add_argument("--solar-ephemeris-csv", action="store_true", help="Export solar ephemeris tracking & golden hour window CSV")
    meteo_group.add_argument("--atmospheric-effects-csv", action="store_true", help="Export atmospheric optical effects & turbidity log CSV")
    meteo_group.add_argument("--magic-hour-md", action="store_true", help="Export magic hour production shooting schedule Markdown")
    rf_group = parser.add_argument_group("Export Subsystem: RF Spectrum Coordination, Wireless Intercom & Genlock Sync (PM-FEAT-069)")
    rf_group.add_argument("--rf-spectrum", action="store_true", help="Export all PM-FEAT-069 RF spectrum coordination, wireless intercom & genlock timecode sync artifacts")
    rf_group.add_argument("--rf-spectrum-json", action="store_true", help="Export RF spectrum & genlock sync manifest JSON (rf_spectrum_manifest.json)")
    rf_group.add_argument("--rf-freq-csv", action="store_true", help="Export RF frequency coordination & IMD3 allocation CSV (rf_frequency_coordination.csv)")
    rf_group.add_argument("--genlock-csv", action="store_true", help="Export genlock & PTP/SMPTE timecode sync topology CSV (genlock_sync_topology.csv)")
    rf_group.add_argument("--rf-brief-md", action="store_true", help="Export RF spectrum coordination & wireless intercom brief Markdown (rf_coordination_brief.md)")
    mocap_group = parser.add_argument_group("Export Subsystem: Motion Capture Volume, Optical Tracking & Skeleton Retargeting (PM-FEAT-070)")
    mocap_group.add_argument("--mocap-volume", action="store_true", help="Export all PM-FEAT-070 Motion capture volume, optical tracking & skeleton retargeting artifacts")
    mocap_group.add_argument("--mocap-json", action="store_true", help="Export motion capture volume manifest JSON (mocap_volume_manifest.json)")
    mocap_group.add_argument("--skeleton-bvh", action="store_true", help="Export Biovision Hierarchy skeleton retargeting rig BVH (skeleton_retarget_rig.bvh)")
    mocap_group.add_argument("--mocap-calib-csv", action="store_true", help="Export optical marker calibration & residual RMSE CSV (mocap_marker_calibration.csv)")
    mocap_group.add_argument("--mocap-brief-md", action="store_true", help="Export motion capture stage technical brief Markdown (mocap_stage_tech_brief.md)")
    hs_group = parser.add_argument_group("Export Subsystem: High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety (PM-FEAT-071)")
    hs_group.add_argument("--high-speed-tabletop", action="store_true", help="Export all PM-FEAT-071 High-speed tabletop cinematography, macro optics & flicker/thermal safety artifacts")
    hs_group.add_argument("--high-speed-json", action="store_true", help="Export high-speed tabletop manifest JSON (high_speed_tabletop_manifest.json)")
    hs_group.add_argument("--phantom-ram-csv", action="store_true", help="Export Phantom CineMag RAM burst & trigger schedule CSV (phantom_ram_trigger_schedule.csv)")
    hs_group.add_argument("--flicker-thermal-csv", action="store_true", help="Export ballast flicker modulation & thermal safety audit CSV (flicker_ballast_thermal_audit.csv)")
    hs_group.add_argument("--high-speed-brief-md", action="store_true", help="Export tabletop high-speed & macro bellows technical brief Markdown (tabletop_high_speed_brief.md)")
    vv_group = parser.add_argument_group("Export Subsystem: Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Monitor Calibration (PM-FEAT-072)")
    vv_group.add_argument("--video-village", action="store_true", help="Export all PM-FEAT-072 Video village 12G-SDI / SMPTE ST 2110 signal routing & reference monitor calibration artifacts")
    vv_group.add_argument("--video-village-json", action="store_true", help="Export video village signal topology manifest JSON (video_village_signal_manifest.json)")
    vv_group.add_argument("--sdi-routing-csv", action="store_true", help="Export 12G-SDI & SMPTE ST 2110-20 signal routing matrix CSV (sdi_st2110_routing_matrix.csv)")
    vv_group.add_argument("--monitor-calib-csv", action="store_true", help="Export Grade-1/Grade-2 reference monitor calibration ledger CSV (monitor_calibration_ledger.csv)")
    vv_group.add_argument("--dit-topology-md", action="store_true", help="Export DIT video village signal topology & monitor calibration brief Markdown (dit_signal_topology_brief.md)")
    gc_group = parser.add_argument_group("Export Subsystem: Grip, Technocrane Boom Stability, Outrigger Ground Bearing & Stabilized Head Rigging (PM-FEAT-073)")
    gc_group.add_argument("--grip-crane", action="store_true", help="Export all PM-FEAT-073 Grip, Technocrane boom stability, outrigger ground bearing & stabilized head artifacts")
    gc_group.add_argument("--grip-crane-json", action="store_true", help="Export grip & Technocrane stability manifest JSON (grip_crane_manifest.json)")
    gc_group.add_argument("--crane-physics-csv", action="store_true", help="Export Technocrane boom stability, tipping safety factor & ground bearing CSV (crane_boom_stability_physics.csv)")
    gc_group.add_argument("--dolly-head-csv", action="store_true", help="Export dolly track & stabilized remote head utilization schedule CSV (dolly_stabilizer_head_schedule.csv)")
    gc_group.add_argument("--key-grip-brief-md", action="store_true", help="Export Key Grip crane rigging & vibration isolation technical brief Markdown (key_grip_crane_tech_brief.md)")
    sc_group = parser.add_argument_group("Export Subsystem: Set Construction Structural Load, Scenic Flat Ballast, NFPA 701 & Stage HVAC Thermal Safety (PM-FEAT-074)")
    sc_group.add_argument("--set-construction", action="store_true", help="Export all PM-FEAT-074 Set construction structural load, scenic flat ballast, NFPA 701 & stage HVAC thermal artifacts")
    sc_group.add_argument("--set-construction-json", action="store_true", help="Export set construction & scenic engineering manifest JSON (set_construction_manifest.json)")
    sc_group.add_argument("--scenic-structural-csv", action="store_true", help="Export scenic platform beam deflection & flat brace ballast loads CSV (scenic_platform_flat_loads.csv)")
    sc_group.add_argument("--nfpa-hvac-csv", action="store_true", help="Export NFPA 701 fire retardancy & stage HVAC thermal/acoustic audit CSV (nfpa701_hvac_thermal_audit.csv)")
    sc_group.add_argument("--construction-brief-md", action="store_true", help="Export Construction Coordinator scenic structural & HVAC brief Markdown (construction_coordinator_brief.md)")
    ps_group = parser.add_argument_group("Export Subsystem: Production Sound, Boom/Lav Directivity, Room Acoustics & BWF iXML (PM-FEAT-075)")
    ps_group.add_argument("--production-sound", action="store_true", help="Export all PM-FEAT-075 Production sound, boom/lav directivity, room acoustics & BWF iXML artifacts")
    ps_group.add_argument("--sound-json", action="store_true", help="Export production sound manifest JSON (production_sound_manifest.json)")
    ps_group.add_argument("--acoustic-matrix-csv", action="store_true", help="Export boom/lav directivity, RT60 & SNR acoustic matrix CSV (boom_lav_acoustic_matrix.csv)")
    ps_group.add_argument("--bwf-ixml-xml", action="store_true", help="Export Broadcast Wave Format (BWF) iXML metadata report XML (bwf_ixml_sound_report.xml)")
    ps_group.add_argument("--sound-brief-md", action="store_true", help="Export Production Sound Mixer & Boom Operator brief Markdown (production_sound_mixer_brief.md)")
    cs_group = parser.add_argument_group("Export Subsystem: MPA TPN Content Security, Forensic Watermarking & Optical Sightline Audit (PM-FEAT-076)")
    cs_group.add_argument("--content-security", action="store_true", help="Export all PM-FEAT-076 MPA TPN content security, forensic watermarking & sightline audit artifacts")
    cs_group.add_argument("--tpn-json", action="store_true", help="Export MPA TPN content security manifest JSON (content_security_tpn_manifest.json)")
    cs_group.add_argument("--nda-seal-csv", action="store_true", help="Export TPN physical/digital access control & NDA seal ledger CSV (tpn_access_nda_seal_ledger.csv)")
    cs_group.add_argument("--watermark-sightline-csv", action="store_true", help="Export forensic watermark robustness & perimeter optical sightline audit CSV (forensic_watermark_sightline_audit.csv)")
    cs_group.add_argument("--tpn-brief-md", action="store_true", help="Export MPA TPN Content Security Officer brief Markdown (mpa_tpn_security_brief.md)")
    sm_group = parser.add_argument_group("Export Subsystem: Set Medic & Occupational Physiology (WBGT, Wind Chill, NIOSH Noise & EMS Trauma) (PM-FEAT-077)")
    sm_group.add_argument("--set-medic", action="store_true", help="Export all PM-FEAT-077 Set Medic & occupational physiology WBGT, wind chill, NIOSH noise & EMS trauma artifacts")
    sm_group.add_argument("--set-medic-json", action="store_true", help="Export Set Medic & occupational physiology manifest JSON (set_medic_health_manifest.json)")
    sm_group.add_argument("--wbgt-dosimetry-csv", action="store_true", help="Export WBGT thermal stress & NIOSH noise dosimetry ledger CSV (wbgt_noise_dosimetry_ledger.csv)")
    sm_group.add_argument("--ems-response-csv", action="store_true", help="Export EMS standby tier, Level-1 trauma ETA & AED response plan CSV (ems_trauma_response_plan.csv)")
    sm_group.add_argument("--medic-brief-md", action="store_true", help="Export Set Medic & occupational physiology emergency brief Markdown (set_medic_emergency_brief.md)")
    ocio_group = parser.add_argument_group("Export Subsystem: OpenColorIO OCIO v2.4 ACES 2.0 Pipeline, IDT Matrix & AP1 Gamut Compression (PM-FEAT-078)")
    ocio_group.add_argument("--ocio-aces", action="store_true", help="Export all PM-FEAT-078 OpenColorIO OCIO v2.4 ACES 2.0 color pipeline artifacts")
    ocio_group.add_argument("--ocio-json", action="store_true", help="Export OpenColorIO ACES 2.0 pipeline manifest JSON (ocio_aces_pipeline_manifest.json)")
    ocio_group.add_argument("--aces-ocio", action="store_true", help="Export OpenColorIO v2.4 ACES 2.0 YAML configuration (aces_pipeline_config.ocio)")
    ocio_group.add_argument("--spectral-matrix-csv", action="store_true", help="Export camera IDT conditioning, spectral metamerism & AP1 quantization matrix CSV (camera_spectral_metamerism_matrix.csv)")
    ocio_group.add_argument("--ocio-brief-md", action="store_true", help="Export OpenColorIO OCIO v2.4 ACES 2.0 color pipeline engineering brief Markdown (ocio_color_pipeline_brief.md)")
    tf_group = parser.add_argument_group("Export Subsystem: Transportation, Basecamp Fleet Logistics, DOT HOS & Axle-Load Routing (PM-FEAT-079)")
    tf_group.add_argument("--transportation-fleet", action="store_true", help="Export all PM-FEAT-079 Transportation, Basecamp Fleet, DOT HOS & Axle-Load Routing artifacts")
    tf_group.add_argument("--transport-json", action="store_true", help="Export Transportation & Basecamp Fleet manifest JSON (transportation_fleet_manifest.json)")
    tf_group.add_argument("--fleet-route-geojson", action="store_true", help="Export RFC 7946 Basecamp & Unit-Move Fleet Route GeoJSON (basecamp_fleet_route.geojson)")
    tf_group.add_argument("--hos-axle-csv", action="store_true", help="Export DOT FMCSA HOS & Federal Bridge Axle-Load Ledger CSV (fleet_hos_axle_ledger.csv)")
    tf_group.add_argument("--transport-brief-md", action="store_true", help="Export Transportation Captain & Basecamp Logistics Brief Markdown (transportation_captain_brief.md)")
    ce_group = parser.add_argument_group("Export Subsystem: Camera Exposure, Sensor Photometry, EMVA 1288 SNR, Mattebox ND & Shutter-Angle Judder (PM-FEAT-080)")
    ce_group.add_argument("--camera-exposure", action="store_true", help="Export all PM-FEAT-080 Camera Exposure, Sensor Photometry, EMVA 1288 SNR & Mattebox ND artifacts")
    ce_group.add_argument("--exposure-json", action="store_true", help="Export Camera Exposure & Sensor Photometry manifest JSON (camera_exposure_manifest.json)")
    ce_group.add_argument("--sensor-snr-csv", action="store_true", help="Export EMVA 1288 Sensor Exposure, Photometry & SNR Ledger CSV (sensor_exposure_snr_ledger.csv)")
    ce_group.add_argument("--mattebox-filters-csv", action="store_true", help="Export Mattebox ND/IRND/Polarizer Filter Pack Order CSV (mattebox_filter_pack_order.csv)")
    ce_group.add_argument("--dp-exposure-md", action="store_true", help="Export Director of Photography Exposure & Photometry Brief Markdown (dp_exposure_photometry_brief.md)")
    ad_group = parser.add_argument_group("Export Subsystem: Accessibility & Audio Description (PM-FEAT-030)")
    ad_group.add_argument("--ad-vtt", action="store_true", help="Export Audio Description WebVTT track (subtitles_ad.vtt)")
    ad_group.add_argument("--ad-csv", action="store_true", help="Export Audio Description cue sheet CSV (ad_script_cue_sheet.csv)")
    ad_group.add_argument("--ad-manifest", action="store_true", help="Export WCAG/CVAA accessibility manifest JSON (accessibility_ad_manifest.json)")
    art_group = parser.add_argument_group("Export Subsystem: Art Dept, Wardrobe & Prop Continuity (PM-FEAT-031)")
    art_group.add_argument("--art-dept", action="store_true", help="Export full Art Dept, Wardrobe & Prop continuity bundle (wardrobe_prop_bible.json, prop_continuity_matrix.csv, art_dept_pull_list.md)")
    art_group.add_argument("--wardrobe-json", action="store_true", help="Export Wardrobe & Prop continuity bible JSON (wardrobe_prop_bible.json)")
    art_group.add_argument("--prop-csv", action="store_true", help="Export Prop action-state continuity matrix CSV (prop_continuity_matrix.csv)")
    art_group.add_argument("--pull-list-md", action="store_true", help="Export Art Department pull list Markdown (art_dept_pull_list.md)")
    econ_group = parser.add_argument_group("Export Subsystem: AI Render Economics & Take Budget (PM-FEAT-032)")
    econ_group.add_argument("--economics", action="store_true", help="Export full AI Render Economics bundle (render_economics_manifest.json, take_variant_ledger.csv, ai_compute_estimate.md)")
    econ_group.add_argument("--economics-json", action="store_true", help="Export AI Render Economics manifest JSON (render_economics_manifest.json)")
    econ_group.add_argument("--takes-csv", action="store_true", help="Export Take Variant & Seed Ledger CSV (take_variant_ledger.csv)")
    econ_group.add_argument("--compute-md", action="store_true", help="Export AI Compute Estimate summary Markdown (ai_compute_estimate.md)")
    gfx_group = parser.add_argument_group("Export Subsystem: Motion Graphics, Supers & Brand End-Card (PM-FEAT-033)")
    gfx_group.add_argument("--motion-graphics", action="store_true", help="Export full Motion Graphics bundle (motion_graphics_mogrt.json, broadcast_supers.ass, brand_endcard_spec.md)")
    gfx_group.add_argument("--mogrt-json", action="store_true", help="Export Premiere/AE MOGRT JSON cue manifest (motion_graphics_mogrt.json)")
    gfx_group.add_argument("--supers-ass", action="store_true", help="Export SubStation Alpha v4+ broadcast supers (broadcast_supers.ass)")
    gfx_group.add_argument("--endcard-md", action="store_true", help="Export Brand End-Card & Legal Super spec Markdown (brand_endcard_spec.md)")
    otio_group = parser.add_argument_group("Export Subsystem: OpenTimelineIO (.otio) & Cross-Dept Coherence (PM-FEAT-034)")
    otio_group.add_argument("--coherence", action="store_true", help="Export full OTIO & Cross-Department Coherence bundle (production_timeline.otio, coherence_matrix.json, coherence_readiness_report.md)")
    otio_group.add_argument("--otio", action="store_true", help="Export ASWF OpenTimelineIO 0.16 Timeline.1 (production_timeline.otio)")
    otio_group.add_argument("--coherence-json", action="store_true", help="Export Cross-Department Coherence Matrix JSON (coherence_matrix.json)")
    otio_group.add_argument("--coherence-md", action="store_true", help="Export Cross-Department Coherence & Shoot-Day Readiness Report Markdown (coherence_readiness_report.md)")
    render_group = parser.add_argument_group("Export Subsystem: Live-Render Jobs, Take QA & Rough Cut Assembly (PM-FEAT-035)")
    render_group.add_argument("--render-jobs", action="store_true", help="Export full Render Orchestrator bundle (render_job_manifest.json, take_qa_scorecard.csv, rough_cut_assembly.sh)")
    render_group.add_argument("--render-manifest", action="store_true", help="Export Render Job Orchestrator manifest JSON (render_job_manifest.json)")
    render_group.add_argument("--take-qa-csv", action="store_true", help="Export Multi-Take Visual QA scorecard CSV (take_qa_scorecard.csv)")
    render_group.add_argument("--assembly-sh", action="store_true", help="Export ffmpeg rough-cut concat assembly script (rough_cut_assembly.sh)")
    treatment_group = parser.add_argument_group("Export Subsystem: Director Treatment Lookbook & Pitch Deck (PM-FEAT-036)")
    treatment_group.add_argument("--treatment", action="store_true", help="Export full Director Pitch Treatment bundle (director_treatment_lookbook.html, director_treatment_brief.md, pitch_treatment_manifest.json)")
    treatment_group.add_argument("--treatment-html", action="store_true", help="Export printable Director's Pitch Lookbook HTML5 (director_treatment_lookbook.html)")
    treatment_group.add_argument("--treatment-md", action="store_true", help="Export Executive Director's Treatment brief Markdown (director_treatment_brief.md)")
    treatment_group.add_argument("--treatment-json", action="store_true", help="Export Pitch Treatment manifest JSON (pitch_treatment_manifest.json)")
    imf_group = parser.add_argument_group("Export Subsystem: SMPTE IMF Supplemental Package & DCI Theatrical DCP (PM-FEAT-037)")
    imf_group.add_argument("--imf-dcp", action="store_true", help="Export full SMPTE IMF & DCI DCP bundle (ASSETMAP.xml, PKL.xml, CPL_master.xml, imf_dcp_manifest.json, dcp_cpl_spec.md)")
    imf_group.add_argument("--imf-assetmap", action="store_true", help="Export SMPTE ST 429-9 / ST 2067-2 ASSETMAP XML (ASSETMAP.xml)")
    imf_group.add_argument("--imf-pkl", action="store_true", help="Export SMPTE ST 2067-2 Packing List XML (PKL.xml)")
    imf_group.add_argument("--imf-cpl", action="store_true", help="Export SMPTE ST 2067-3 Composition Playlist XML (CPL_master.xml)")
    imf_group.add_argument("--dcp-spec", action="store_true", help="Export IMF & DCI Theatrical DCP mastering specification Markdown (dcp_cpl_spec.md)")
    voice_group = parser.add_argument_group("Export Subsystem: Voice Casting, Viseme Lip-Sync & Stem Sidechain Ducking (PM-FEAT-038)")
    voice_group.add_argument("--voice-ducking", action="store_true", help="Export full Voice Casting, Viseme Lip-Sync & Sidechain Ducking bundle (voice_casting_script.json, stem_ducking_automation.csv, adr_viseme_timing.md)")
    voice_group.add_argument("--voice-cast", action="store_true", help="Export Voice Casting & Viseme Lip-Sync manifest JSON (voice_casting_script.json)")
    voice_group.add_argument("--ducking-csv", action="store_true", help="Export Sidechain Stem Ducking automation keyframes CSV (stem_ducking_automation.csv)")
    voice_group.add_argument("--viseme-md", action="store_true", help="Export Voice Casting, ADR & Preston Blair Viseme timing script Markdown (adr_viseme_timing.md)")
    scopes_group = parser.add_argument_group("Export Subsystem: Digital Colorimetry Scopes & Shot-Match Continuity (PM-FEAT-039)")
    scopes_group.add_argument("--color-scopes", action="store_true", help="Export full Digital Colorimetry Scopes & Shot-Match CDL bundle (color_continuity_scopes.json, shot_match_cdl_deltas.csv, finishing_scopes_qc.md)")
    scopes_group.add_argument("--scopes-json", action="store_true", help="Export Digital Colorimetry Scopes manifest JSON (color_continuity_scopes.json)")
    scopes_group.add_argument("--shot-match-csv", action="store_true", help="Export Adjacent-Cut CIEDE2000 & CDL trim deltas CSV (shot_match_cdl_deltas.csv)")
    scopes_group.add_argument("--scopes-md", action="store_true", help="Export Finishing Colorimetry Scopes QC report Markdown (finishing_scopes_qc.md)")
    vault_group = parser.add_argument_group("Export Subsystem: RFC 8493 BagIt Archive Vault & Agency Delivery (PM-FEAT-040)")
    vault_group.add_argument("--archive-vault", action="store_true", help="Export full RFC 8493 BagIt Archive Vault bundle (archive_vault_manifest.json, bagit.txt, bag-info.txt, manifest-sha256.txt, agency_delivery_readme.md)")
    vault_group.add_argument("--bagit-txt", action="store_true", help="Export RFC 8493 Section 2.1.1 BagIt declaration tag file (bagit.txt)")
    vault_group.add_argument("--bag-info", action="store_true", help="Export RFC 8493 BagIt metadata tag file (bag-info.txt)")
    vault_group.add_argument("--bag-manifest", action="store_true", help="Export RFC 8493 SHA-256 payload checksum manifest (manifest-sha256.txt)")
    vault_group.add_argument("--vault-json", action="store_true", help="Export Archive Vault manifest JSON (archive_vault_manifest.json)")
    vault_group.add_argument("--delivery-readme", action="store_true", help="Export Agency Delivery & BagIt Vault Handoff README Markdown (agency_delivery_readme.md)")
    scout_group = parser.add_argument_group("Export Subsystem: Location Tech Scout, Solar Windows & Power/Noise Compliance (PM-FEAT-041)")
    scout_group.add_argument("--location-scout", action="store_true", help="Export full Location Tech Scout bundle (location_scout_manifest.json, solar_shoot_windows.csv, tech_scout_report.md)")
    scout_group.add_argument("--scout-json", action="store_true", help="Export Location Tech Scout manifest JSON (location_scout_manifest.json)")
    scout_group.add_argument("--solar-csv", action="store_true", help="Export Solar Ephemeris & Shoot Windows CSV (solar_shoot_windows.csv)")
    scout_group.add_argument("--tech-scout-md", action="store_true", help="Export Location Tech Scout & Permit Feasibility report Markdown (tech_scout_report.md)")
    usd_group = parser.add_argument_group("Export Subsystem: OpenUSD (.usda) 3D Pre-Vis Stage & Spatial Collision Gate (PM-FEAT-042)")
    usd_group.add_argument("--usd-stage", action="store_true", help="Export full OpenUSD 3D Pre-Vis Stage bundle (production_stage.usda, usd_stage_manifest.json, stage_rigging_report.md)")
    usd_group.add_argument("--usda", action="store_true", help="Export ASWF OpenUSD ASCII stage graph (production_stage.usda)")
    usd_group.add_argument("--usd-json", action="store_true", help="Export OpenUSD stage manifest JSON (usd_stage_manifest.json)")
    usd_group.add_argument("--rigging-md", action="store_true", help="Export OpenUSD 3D Stage Rigging & Spatial Collision Report Markdown (stage_rigging_report.md)")
    mm_group = parser.add_argument_group("Export Subsystem: VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Telemetry (PM-FEAT-043)")
    mm_group.add_argument("--matchmove-bundle", action="store_true", help="Export full VFX Matchmove & Lens Distortion bundle (vfx_matchmove_manifest.json, camera_track_solve.chan, lens_distortion_table.csv, lens_grid_stmap_report.md)")
    mm_group.add_argument("--matchmove-json", action="store_true", help="Export VFX Matchmove manifest JSON (vfx_matchmove_manifest.json)")
    mm_group.add_argument("--camera-chan", action="store_true", help="Export 8-column Nuke/3DEqualizer camera solve (.chan) (camera_track_solve.chan)")
    mm_group.add_argument("--distortion-csv", action="store_true", help="Export Brown-Conrady lens distortion & overscan table CSV (lens_distortion_table.csv)")
    mm_group.add_argument("--lens-grid-md", action="store_true", help="Export ST-Map lens-grid calibration & matchmove QC report Markdown (lens_grid_stmap_report.md)")
    ab_group = parser.add_argument_group("Export Subsystem: Prompt A/B Benchmark Harness, Attention Budget & Coherence Engine (PM-FEAT-044)")
    ab_group.add_argument("--prompt-ab-bundle", action="store_true", help="Export full Prompt A/B Benchmark & Coherence bundle (prompt_ab_benchmark.json, prompt_variant_matrix.csv, prompt_coherence_report.md)")
    ab_group.add_argument("--prompt-ab-json", action="store_true", help="Export Prompt A/B Benchmark manifest JSON (prompt_ab_benchmark.json)")
    ab_group.add_argument("--prompt-variant-csv", action="store_true", help="Export Prompt A/B variant matrix CSV (prompt_variant_matrix.csv)")
    ab_group.add_argument("--prompt-coherence-md", action="store_true", help="Export Prompt A/B attention budget & cross-department coherence report Markdown (prompt_coherence_report.md)")
    ss_group = parser.add_argument_group("Export Subsystem: Script Supervisor Continuity Log, Camera Report & DPR (PM-FEAT-045)")
    ss_group.add_argument("--script-supervisor", action="store_true", help="Export full Script Supervisor Continuity Log, Camera Report & DPR bundle (dailies_c2c_manifest.json, camera_sound_report.csv, script_supervisor_facing_pages.md, daily_progress_report.md)")
    ss_group.add_argument("--dailies-json", action="store_true", help="Export Script Supervisor C2C dailies manifest JSON (dailies_c2c_manifest.json)")
    ss_group.add_argument("--camera-sound-csv", action="store_true", help="Export Camera & Sound Report take log CSV (camera_sound_report.csv)")
    ss_group.add_argument("--facing-pages-md", action="store_true", help="Export Script Supervisor lined facing pages Markdown (script_supervisor_facing_pages.md)")
    ss_group.add_argument("--dpr-md", action="store_true", help="Export Daily Progress Report (DPR) Markdown (daily_progress_report.md)")
    fm_group = parser.add_argument_group("Export Subsystem: Foley Cue Sheet, Surface Material Acoustics & M&E Stem Delivery (PM-FEAT-046)")
    fm_group.add_argument("--foley-me", action="store_true", help="Export full Foley Cue Sheet & International M&E Stem Delivery bundle (foley_me_manifest.json, foley_cue_sheet.csv, daw_track_sheet.csv, me_international_qc_report.md)")
    fm_group.add_argument("--foley-me-json", action="store_true", help="Export Foley & M&E Stem Delivery manifest JSON (foley_me_manifest.json)")
    fm_group.add_argument("--foley-cue-csv", action="store_true", help="Export frame-accurate Foley contact cue sheet CSV (foley_cue_sheet.csv)")
    fm_group.add_argument("--daw-track-csv", action="store_true", help="Export 6-bus DAW stem routing matrix CSV (daw_track_sheet.csv)")
    fm_group.add_argument("--me-qc-md", action="store_true", help="Export International M&E Stem isolation & QC report Markdown (me_international_qc_report.md)")
    rc_group = parser.add_argument_group("Export Subsystem: Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance (PM-FEAT-047)")
    rc_group.add_argument("--rights-claims", action="store_true", help="Export full Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance bundle (rights_claims_manifest.json, legal_supers_clearance.csv, music_talent_licensing_schedule.csv, bla_clearcast_compliance_report.md)")
    rc_group.add_argument("--rights-claims-json", action="store_true", help="Export Commercial Rights & Claims Clearance manifest JSON (rights_claims_manifest.json)")
    rc_group.add_argument("--legal-supers-csv", action="store_true", help="Export Broadcast Legal Disclaimer Supers readability & hold-time CSV (legal_supers_clearance.csv)")
    rc_group.add_argument("--licensing-csv", action="store_true", help="Export Talent usage & Music sync/master licensing schedule CSV (music_talent_licensing_schedule.csv)")
    rc_group.add_argument("--bla-report-md", action="store_true", help="Export Broadcast Legal & Clearcast Substantiation report Markdown (bla_clearcast_compliance_report.md)")
    pd_group = parser.add_argument_group("Export Subsystem: Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry (PM-FEAT-048)")
    pd_group.add_argument("--power-dmx", action="store_true", help="Export full Set Power Load, DMX512 Patching & Carbon Sustainability bundle (power_dmx_sustainability.json, dmx512_universe_patch.csv, power_load_phase_schedule.csv, green_production_carbon_audit.md)")
    pd_group.add_argument("--power-dmx-json", action="store_true", help="Export Set Power Load, DMX512 & Carbon Sustainability manifest JSON (power_dmx_sustainability.json)")
    pd_group.add_argument("--dmx-patch-csv", action="store_true", help="Export DMX512 universe & channel patch schedule CSV (dmx512_universe_patch.csv)")
    pd_group.add_argument("--power-phase-csv", action="store_true", help="Export 3-phase electrical leg balance & NEC 80%% headroom schedule CSV (power_load_phase_schedule.csv)")
    pd_group.add_argument("--carbon-audit-md", action="store_true", help="Export Green Production Carbon & Electrical Distribution audit report Markdown (green_production_carbon_audit.md)")
    vt_group = parser.add_argument_group("Export Subsystem: VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid (PM-FEAT-049)")
    vt_group.add_argument("--vfx-turnover", action="store_true", help="Export full VFX Shot Turnover bundle (vfx_turnover_manifest.json, vfx_pull_list.ale, vfx_shotgrid_bids.csv, vfx_turnover_brief.md)")
    vt_group.add_argument("--vfx-turnover-json", action="store_true", help="Export VFX Shot Turnover manifest JSON (vfx_turnover_manifest.json)")
    vt_group.add_argument("--vfx-pull-ale", action="store_true", help="Export Avid Log Exchange VFX pull list ALE (vfx_pull_list.ale)")
    vt_group.add_argument("--vfx-bids-csv", action="store_true", help="Export ShotGrid/ftrack VFX shot pulls & vendor bids CSV (vfx_shotgrid_bids.csv)")
    vt_group.add_argument("--vfx-turnover-md", action="store_true", help="Export executive VFX Turnover & AICP Section K brief Markdown (vfx_turnover_brief.md)")
    iw_group = parser.add_argument_group("Export Subsystem: Production Insurance COI, Guild Fringe & Wrap Cost Variance (PM-FEAT-050)")
    iw_group.add_argument("--insurance-wrap", action="store_true", help="Export full Production Insurance COI, Guild Fringe & Wrap Cost Variance bundle (insurance_wrap_manifest.json, wrap_actuals_variance.csv, guild_fringe_coi_checklist.md)")
    iw_group.add_argument("--insurance-wrap-json", action="store_true", help="Export Production Insurance COI & Wrap Variance manifest JSON (insurance_wrap_manifest.json)")
    iw_group.add_argument("--wrap-actuals-csv", action="store_true", help="Export 7-category AICP budget vs actual wrap variance CSV (wrap_actuals_variance.csv)")
    iw_group.add_argument("--coi-fringe-md", action="store_true", help="Export COI endorsement clearance & guild fringe wrap report Markdown (guild_fringe_coi_checklist.md)")
    ec_group = parser.add_argument_group("Export Subsystem: Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking (PM-FEAT-051)")
    ec_group.add_argument("--export-editorial-conform", action="store_true", help="Export full Editorial Conform, VAST 4.2 & Channel Trafficking bundle")
    ec_group.add_argument("--editorial-conform", action="store_true", help="Alias for --export-editorial-conform")
    ec_group.add_argument("--vast-xml", action="store_true", help="Export IAB VAST 4.2 ad tag XML (vast_4_2_ad_tag.xml)")
    ec_group.add_argument("--conform-edl", action="store_true", help="Export FFOA 01:00:00:00 reconciliation EDL (conform_reconciliation_edl.edl)")
    br_group = parser.add_argument_group("Export Subsystem: Brand Safety Guardrails & Client Revision Patch Engine (PM-FEAT-052)")
    br_group.add_argument("--export-brand-revision", action="store_true", help="Export full Brand Safety Scorecard & Revision Patch bundle")
    br_group.add_argument("--brand-revision", action="store_true", help="Alias for --export-brand-revision")
    br_group.add_argument("--brand-guardrail", action="store_true", help="Export Brand Safety Guardrail scorecard CSV (brand_safety_scorecard.csv)")
    br_group.add_argument("--revision-patch", action="store_true", help="Export Reversible Client Revision Patch bundle JSON (revision_patch_bundle.patch.json)")
    dco_group = parser.add_argument_group("Export Subsystem: Dynamic Creative Optimization (DCO) Matrix & Variant Trafficking (PM-FEAT-053)")
    dco_group.add_argument("--dco-matrix", action="store_true", help="Export full DCO Campaign Matrix bundle (dco_campaign_matrix.json, dco_trafficking_feed.csv, dco_variant_assembly.fcpxml, dco_campaign_brief.md)")
    dco_group.add_argument("--dco-json", action="store_true", help="Export DCO Campaign Matrix manifest JSON (dco_campaign_matrix.json)")
    dco_group.add_argument("--dco-csv", action="store_true", help="Export DCO Multi-Platform Variant Trafficking Feed CSV (dco_trafficking_feed.csv)")
    dco_group.add_argument("--dco-fcpxml", action="store_true", help="Export DCO Modular Variant Assembly FCPXML v1.10 (dco_variant_assembly.fcpxml)")
    dco_group.add_argument("--dco-md", action="store_true", help="Export DCO Campaign Deduplication & Creative Brief Markdown (dco_campaign_brief.md)")
    aaf_group = parser.add_argument_group("Export Subsystem: Pro Tools AAF Audio Turnover & Picture-Lock Re-Conform (PM-FEAT-054)")
    aaf_group.add_argument("--audio-turnover", action="store_true", help="Export full Pro Tools AAF Audio Turnover & Picture-Lock Recon bundle (audio_aaf_turnover.json, pro_tools_track_sheet.csv, picture_lock_changelist.edl, audio_turnover_spec.md)")
    aaf_group.add_argument("--audio-turnover-json", action="store_true", help="Export Pro Tools AAF Audio Turnover manifest JSON (audio_aaf_turnover.json)")
    aaf_group.add_argument("--pro-tools-csv", action="store_true", help="Export Pro Tools DAW Track & Bus Routing Sheet CSV (pro_tools_track_sheet.csv)")
    aaf_group.add_argument("--recon-changelist-edl", action="store_true", help="Export Picture-Lock Re-Conform Changelist EDL (picture_lock_changelist.edl)")
    aaf_group.add_argument("--audio-turnover-md", action="store_true", help="Export Pro Tools AAF Audio Turnover & Re-Conform Spec Markdown (audio_turnover_spec.md)")
    equip_group = parser.add_argument_group("Export Subsystem: Camera/G&E Equipment Rental, Prep-House Checkout & Truck Pack (PM-FEAT-055)")
    equip_group.add_argument("--equipment-rental", action="store_true", help="Export full Equipment Rental & Truck Pack bundle (equipment_rental_manifest.json, camera_ge_rental_po.csv, prep_house_checkout_checklist.md, truck_pack_load_sheet.csv)")
    equip_group.add_argument("--equipment-json", action="store_true", help="Export Equipment Rental manifest JSON (equipment_rental_manifest.json)")
    equip_group.add_argument("--rental-po-csv", action="store_true", help="Export Camera/G&E Rental Purchase Order CSV (camera_ge_rental_po.csv)")
    equip_group.add_argument("--prep-checkout-md", action="store_true", help="Export Prep-House Checkout & Bench QC Checklist Markdown (prep_house_checkout_checklist.md)")
    equip_group.add_argument("--truck-pack-csv", action="store_true", help="Export Grip/Electric & Camera Truck Pack Load Sheet CSV (truck_pack_load_sheet.csv)")
    cast_group = parser.add_argument_group("Export Subsystem: Talent Casting, HMU Chair-Time & SAG-AFTRA Session Residuals (PM-FEAT-056)")
    cast_group.add_argument("--casting-hmu", action="store_true", help="Export full Talent Casting, HMU Continuity & SAG Residuals bundle (casting_hmu_manifest.json, sag_session_residual_ledger.csv, hmu_continuity_bible.md, talent_call_times_schedule.csv)")
    cast_group.add_argument("--casting-hmu-json", action="store_true", help="Export Talent Casting & HMU manifest JSON (casting_hmu_manifest.json)")
    cast_group.add_argument("--sag-residuals-csv", action="store_true", help="Export SAG-AFTRA Session & DCO Residual Ledger CSV (sag_session_residual_ledger.csv)")
    cast_group.add_argument("--hmu-bible-md", action="store_true", help="Export HMU Continuity & Look-Book Bible Markdown (hmu_continuity_bible.md)")
    cast_group.add_argument("--talent-calls-csv", action="store_true", help="Export Talent Call-Time & Turnaround Compliance Schedule CSV (talent_call_times_schedule.csv)")
    tid_group = parser.add_argument_group("Export Subsystem: Temporal Identity Lock, Anchor Lineage & Retake Triage (PM-FEAT-057)")
    tid_group.add_argument("--temporal-identity", action="store_true", help="Export full Temporal Identity QA & Retake Triage bundle (temporal_identity_manifest.json, cross_shot_identity_matrix.csv, temporal_retake_triage.md, anchor_lineage_graph.json)")
    tid_group.add_argument("--temporal-json", action="store_true", help="Export Temporal Identity QA manifest JSON (temporal_identity_manifest.json)")
    tid_group.add_argument("--identity-matrix-csv", action="store_true", help="Export Cross-Shot Identity Similarity & Flicker Matrix CSV (cross_shot_identity_matrix.csv)")
    tid_group.add_argument("--retake-triage-md", action="store_true", help="Export Temporal Retake Triage & Anchor Reinjection Report Markdown (temporal_retake_triage.md)")
    tid_group.add_argument("--anchor-lineage-json", action="store_true", help="Export Cross-Scene Reference Anchor Lineage Graph JSON (anchor_lineage_graph.json)")
    crew_group = parser.add_argument_group("Export Subsystem: Crew Payroll, Union Deal Memos & Walkie/IFB Comms Plan (PM-FEAT-058)")
    crew_group.add_argument("--crew-payroll", action="store_true", help="Export full Crew Payroll, Deal Memos & Walkie/IFB Comms bundle (crew_payroll_comms_manifest.json, crew_deal_memos_overtime.csv, walkie_ifb_channel_plan.csv, crew_wrap_payroll_summary.md)")
    crew_group.add_argument("--crew-json", action="store_true", help="Export Crew Payroll & Comms manifest JSON (crew_payroll_comms_manifest.json)")
    crew_group.add_argument("--deal-memos-csv", action="store_true", help="Export Crew Deal Memos, Overtime & Turnaround Compliance CSV (crew_deal_memos_overtime.csv)")
    crew_group.add_argument("--walkie-plan-csv", action="store_true", help="Export Walkie-Talkie & IFB Radio Channel Plan CSV (walkie_ifb_channel_plan.csv)")
    crew_group.add_argument("--crew-summary-md", action="store_true", help="Export Executive Crew Wrap Payroll & Comms Summary Markdown (crew_wrap_payroll_summary.md)")
    packshot_group = parser.add_argument_group("Export Subsystem: Product Packshot Continuity, Dimensional SKU Scale & PBR Look-Dev (PM-FEAT-059)")
    packshot_group.add_argument("--packshot-lookdev", action="store_true", help="Export full Product Packshot Look-Dev bundle (product_packshot_manifest.json, sku_dimensional_scale_matrix.csv, pbr_shader_lookdev.mtl, packshot_qc_brief.md)")
    packshot_group.add_argument("--packshot-json", action="store_true", help="Export Product Packshot Look-Dev manifest JSON (product_packshot_manifest.json)")
    packshot_group.add_argument("--sku-scale-csv", action="store_true", help="Export SKU Dimensional Projection & Scale Drift Matrix CSV (sku_dimensional_scale_matrix.csv)")
    packshot_group.add_argument("--pbr-mtl", action="store_true", help="Export Wavefront PBR Shader Look-Dev material library (pbr_shader_lookdev.mtl)")
    packshot_group.add_argument("--packshot-md", action="store_true", help="Export Packshot Geometry Lock & Label OCR QC brief Markdown (packshot_qc_brief.md)")
    finance_group = parser.add_argument_group("Export Subsystem: Production Finance PO Encumbrance, Milestone Cashflow & Tax Incentive Rebate (PM-FEAT-060)")
    finance_group.add_argument("--production-finance", action="store_true", help="Export full Production Finance & Tax Rebate bundle (production_finance_manifest.json, po_encumbrance_ledger.csv, milestone_invoice_schedule.csv, cashflow_ledger_qbo.iif, tax_incentive_rebate_report.md)")
    finance_group.add_argument("--finance-json", action="store_true", help="Export Production Finance manifest JSON (production_finance_manifest.json)")
    finance_group.add_argument("--po-ledger-csv", action="store_true", help="Export PO Encumbrance Ledger CSV (po_encumbrance_ledger.csv)")
    finance_group.add_argument("--milestone-billing-csv", action="store_true", help="Export 50/25/25 Milestone Invoice & Cashflow Schedule CSV (milestone_invoice_schedule.csv)")
    finance_group.add_argument("--cashflow-iif", action="store_true", help="Export QuickBooks-compatible IIF double-entry cashflow ledger (cashflow_ledger_qbo.iif)")
    finance_group.add_argument("--tax-rebate-md", action="store_true", help="Export Cash-Flow, PO Encumbrance & Tax-Incentive Rebate report Markdown (tax_incentive_rebate_report.md)")
    stunt_group = parser.add_argument_group("Export Subsystem: Precision Stunt Choreography, Practical SFX Rigging Physics & OSHA/ANSI WLL Compliance (PM-FEAT-061)")
    stunt_group.add_argument("--stunt-sfx", action="store_true", help="Export full Stunt & Practical SFX Physics bundle (stunt_sfx_manifest.json, rigging_load_physics.csv, sfx_cue_trigger_sheet.csv, stunt_coordinator_tech_plan.md)")
    stunt_group.add_argument("--stunt-sfx-json", action="store_true", help="Export Stunt & Practical SFX manifest JSON (stunt_sfx_manifest.json)")
    stunt_group.add_argument("--rigging-physics-csv", action="store_true", help="Export ANSI E1.47 / OSHA Rigging Load & WLL Safety Factor CSV (rigging_load_physics.csv)")
    stunt_group.add_argument("--sfx-cues-csv", action="store_true", help="Export SMPTE-locked Practical SFX Cue Trigger Sheet CSV (sfx_cue_trigger_sheet.csv)")
    stunt_group.add_argument("--stunt-plan-md", action="store_true", help="Export Stunt Coordinator & Practical SFX Engineering Tech Plan Markdown (stunt_coordinator_tech_plan.md)")
    attention_group = parser.add_argument_group("Export Subsystem: Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing (PM-FEAT-062)")
    attention_group.add_argument("--attention-saliency", action="store_true", help="Export full Creative Attention & Visual Saliency QA bundle (attention_saliency_manifest.json, saliency_fixation_heatmap.csv, abcd_hook_scorecard.csv, creative_attention_brief.md)")
    attention_group.add_argument("--attention-json", action="store_true", help="Export Creative Attention & Saliency QA manifest JSON (attention_saliency_manifest.json)")
    attention_group.add_argument("--saliency-heatmap-csv", action="store_true", help="Export Visual Saliency Fixation Heatmap & 9:16 Safe-Zone CSV (saliency_fixation_heatmap.csv)")
    attention_group.add_argument("--abcd-scorecard-csv", action="store_true", help="Export Per-Scene Hook Retention & ABCD Creative Scorecard CSV (abcd_hook_scorecard.csv)")
    attention_group.add_argument("--attention-brief-md", action="store_true", help="Export Creative Attention, Saliency & ABCD Pre-Test Executive Brief Markdown (creative_attention_brief.md)")
    layers_group = parser.add_argument_group("Export Subsystem: Multi-Layer Storyboard Decomposition, Alpha Matte Integrity & Z-Plane Parallax (PM-FEAT-063)")
    layers_group.add_argument("--storyboard-layers", action="store_true", help="Export full Multi-Layer Storyboard Decomposition bundle (storyboard_layer_stack.json, layer_matte_inventory.csv, storyboard_layered_plate.svg, layer_split_comp_brief.md)")
    layers_group.add_argument("--layer-stack-json", action="store_true", help="Export Multi-Layer Storyboard Stack manifest JSON (storyboard_layer_stack.json)")
    layers_group.add_argument("--layer-matte-csv", action="store_true", help="Export Per-Plane Alpha Matte & Parallax Inventory CSV (layer_matte_inventory.csv)")
    layers_group.add_argument("--layered-plate-svg", action="store_true", help="Export Layered Multi-Plane Vector Storyboard Plate SVG (storyboard_layered_plate.svg)")
    layers_group.add_argument("--layer-brief-md", action="store_true", help="Export Multi-Layer Storyboard Compositing Brief Markdown (layer_split_comp_brief.md)")
    post_cpm_group = parser.add_argument_group("Export Subsystem: Post-Production Critical-Path (CPM) Finishing Schedule & Suite Bookings (PM-FEAT-064)")
    post_cpm_group.add_argument("--post-schedule", action="store_true", help="Export full Post-Production CPM Finishing Schedule bundle (post_schedule_manifest.json, post_critical_path_gantt.csv, finishing_suite_bookings.ics, post_production_calendar.md)")
    post_cpm_group.add_argument("--post-cpm-json", action="store_true", help="Export Post-Production CPM Schedule manifest JSON (post_schedule_manifest.json)")
    post_cpm_group.add_argument("--post-gantt-csv", action="store_true", help="Export 12-Milestone CPM Gantt Schedule & Suite Costs CSV (post_critical_path_gantt.csv)")
    post_cpm_group.add_argument("--suite-bookings-ics", action="store_true", help="Export RFC 5545 Finishing Suite Bookings iCalendar (finishing_suite_bookings.ics)")
    post_cpm_group.add_argument("--post-calendar-md", action="store_true", help="Export Post-Production CPM Finishing Calendar Markdown (post_production_calendar.md)")
    parser.add_argument("--output-dir", "-o", type=str, default="./output", help="Target directory for exported files")
    parser.add_argument("--fps", type=int, default=24, choices=[24, 25, 30, 48, 60], help="Frame rate for timecode calculations (default: 24)")
    parser.add_argument("--refresh-telemetry", action="store_true", default=False, help="Refresh telemetry.json SHA-256 artifact checksums after export")
    parser.add_argument("--json", action="store_true", help="Output exported file manifest as JSON")

    args = parser.parse_args(args_list)
    if args.list_formats:
        return _print_export_formats_catalog(as_json=bool(args.json))

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.bible_file:
        bible_p = Path(args.bible_file)
        if not bible_p.exists() or not bible_p.is_file():
            print(f"Error: Bible file does not exist at '{args.bible_file}'", file=sys.stderr)
            return 1
        try:
            bible = load_bible_from_json(args.bible_file)
        except Exception as exc:
            print(f"Error loading bible file '{args.bible_file}': {exc}", file=sys.stderr)
            return 1
    else:
        preset_key = args.preset or "ikea-asmr"
        bible = get_preset_bible(preset_key)

    baseline_path: Optional[Path] = None
    baseline_bible_obj: Optional[MasterProductionBible] = None
    if args.baseline_bible:
        baseline_path = Path(args.baseline_bible)
        if not baseline_path.exists() or not baseline_path.is_file():
            print(f"Error: Baseline bible file does not exist at '{args.baseline_bible}'", file=sys.stderr)
            return 1
        try:
            baseline_bible_obj = load_bible_from_json(str(baseline_path))
        except Exception as exc:
            print(f"Error loading baseline bible file '{args.baseline_bible}': {exc}", file=sys.stderr)
            return 1

    target_locales: Optional[List[str]] = None
    if args.locales:
        target_locales = [loc.strip() for loc in args.locales.split(",") if loc.strip()]
        if target_locales:
            from omni_director.tools.localization_adr import compile_localization_manifest
            bible = bible.model_copy(
                update={"localization_manifest": compile_localization_manifest(bible, locales=target_locales)}
            )

    if args.apply_patch:
        try:
            bible, _ = _load_and_apply_patch_file(
                bible, args.apply_patch, err_stream=bool(args.json)
            )
        except Exception as exc:
            print(f"Error applying revision patch '{args.apply_patch}': {exc}", file=sys.stderr)
            return 1

    exported_files: Dict[str, str] = {}
    _non_standalone_export_dests = {
        "help",
        "preset",
        "bible_file",
        "baseline_bible",
        "apply_patch",
        "format",
        "locales",
        "output_dir",
        "fps",
        "refresh_telemetry",
        "json",
        "list_formats",
    }
    has_standalone_export_flag = any(
        bool(getattr(args, act.dest, False))
        for act in parser._actions
        if act.dest not in _non_standalone_export_dests
    )
    if args.format is None:
        fmt = "standalone" if has_standalone_export_flag else "all"
    else:
        fmt = args.format.lower()

    def _write_motion_graphics_artifact(kind: str) -> None:
        from omni_director.tools.motion_graphics import (
            compile_motion_graphics_manifest,
            export_brand_endcard_md,
            export_broadcast_supers_ass,
            export_mogrt_json,
        )
        manifest = getattr(bible, "master_motion_graphics", None) or compile_motion_graphics_manifest(bible)
        if kind == "mogrt-json":
            p = out_dir / "motion_graphics_mogrt.json"
            p.write_text(export_mogrt_json(manifest, bible), encoding="utf-8")
            exported_files["motion_graphics_mogrt_json"] = str(p.resolve())
        elif kind == "supers-ass":
            p = out_dir / "broadcast_supers.ass"
            p.write_text(export_broadcast_supers_ass(manifest, fps=args.fps), encoding="utf-8")
            exported_files["broadcast_supers_ass"] = str(p.resolve())
        elif kind == "endcard-md":
            p = out_dir / "brand_endcard_spec.md"
            p.write_text(export_brand_endcard_md(manifest), encoding="utf-8")
            exported_files["brand_endcard_spec_md"] = str(p.resolve())

    def _write_otio_coherence_artifact(kind: str) -> None:
        from omni_director.tools.otio_coherence import (
            compile_otio_coherence_manifest,
            export_coherence_matrix_json,
            export_coherence_readiness_md,
            export_otio_file,
        )
        if kind == "otio":
            p = out_dir / "production_timeline.otio"
            p.write_text(export_otio_file(bible, fps=float(args.fps)), encoding="utf-8")
            exported_files["production_timeline_otio"] = str(p.resolve())
            return
        manifest = getattr(bible, "master_otio_coherence", None) or compile_otio_coherence_manifest(bible)
        if kind == "coherence-json":
            p = out_dir / "coherence_matrix.json"
            p.write_text(export_coherence_matrix_json(manifest), encoding="utf-8")
            exported_files["coherence_matrix_json"] = str(p.resolve())
        elif kind == "coherence-md":
            p = out_dir / "coherence_readiness_report.md"
            p.write_text(export_coherence_readiness_md(manifest), encoding="utf-8")
            exported_files["coherence_readiness_report_md"] = str(p.resolve())

    def _write_render_jobs_artifact(kind: str) -> None:
        from omni_director.tools.render_orchestrator import (
            compile_render_job_manifest,
            export_render_job_manifest_json,
            export_take_qa_csv,
            generate_rough_cut_assembly_script,
        )
        manifest = getattr(bible, "master_render_jobs", None)
        if manifest is None or not getattr(manifest, "jobs", None):
            manifest = compile_render_job_manifest(bible, dry_run=True)
        if kind == "render-manifest":
            p = out_dir / "render_job_manifest.json"
            p.write_text(export_render_job_manifest_json(manifest), encoding="utf-8")
            exported_files["render_job_manifest_json"] = str(p.resolve())
        elif kind == "take-qa":
            p = out_dir / "take_qa_scorecard.csv"
            p.write_text(export_take_qa_csv(manifest), encoding="utf-8")
            exported_files["take_qa_scorecard_csv"] = str(p.resolve())
        elif kind == "rough-cut":
            p = out_dir / "rough_cut_assembly.sh"
            p.write_text(generate_rough_cut_assembly_script(manifest, bible, fps=args.fps), encoding="utf-8")
            p.chmod(0o755)
            exported_files["rough_cut_assembly_sh"] = str(p.resolve())

    def _write_treatment_artifact(kind: str) -> None:
        from omni_director.tools.pitch_treatment import (
            compile_pitch_treatment,
            export_treatment_brief_md,
            export_treatment_lookbook_html,
            export_treatment_manifest_json,
        )
        manifest = getattr(bible, "master_pitch_treatment", None) or compile_pitch_treatment(bible)
        if kind == "lookbook":
            p = out_dir / "director_treatment_lookbook.html"
            p.write_text(export_treatment_lookbook_html(manifest, bible), encoding="utf-8")
            exported_files["director_treatment_lookbook_html"] = str(p.resolve())
        elif kind == "treatment-md":
            p = out_dir / "director_treatment_brief.md"
            p.write_text(export_treatment_brief_md(manifest), encoding="utf-8")
            exported_files["director_treatment_brief_md"] = str(p.resolve())
        elif kind == "treatment-json":
            p = out_dir / "pitch_treatment_manifest.json"
            p.write_text(export_treatment_manifest_json(manifest), encoding="utf-8")
            exported_files["pitch_treatment_manifest_json"] = str(p.resolve())

    def _write_imf_dcp_artifact(kind: str) -> None:
        from omni_director.tools.imf_dcp_packager import (
            compile_imf_dcp_manifest,
            export_dcp_cpl_spec_md,
            export_imf_assetmap_xml,
            export_imf_cpl_xml,
            export_imf_pkl_xml,
        )
        manifest = getattr(bible, "master_imf_dcp", None) or compile_imf_dcp_manifest(bible)
        if kind == "imf-assetmap":
            p = out_dir / "ASSETMAP.xml"
            p.write_text(export_imf_assetmap_xml(manifest), encoding="utf-8")
            exported_files["assetmap_xml"] = str(p.resolve())
        elif kind == "imf-pkl":
            p = out_dir / "PKL.xml"
            p.write_text(export_imf_pkl_xml(manifest), encoding="utf-8")
            exported_files["pkl_xml"] = str(p.resolve())
        elif kind == "imf-cpl":
            p = out_dir / "CPL_master.xml"
            p.write_text(export_imf_cpl_xml(manifest), encoding="utf-8")
            exported_files["cpl_master_xml"] = str(p.resolve())
        elif kind == "dcp-spec":
            p = out_dir / "dcp_cpl_spec.md"
            p.write_text(export_dcp_cpl_spec_md(manifest, bible), encoding="utf-8")
            exported_files["dcp_cpl_spec_md"] = str(p.resolve())

    def _write_voice_ducking_artifact(kind: str) -> None:
        from omni_director.tools.voice_ducking import (
            compile_voice_ducking_manifest,
            export_adr_viseme_md,
            export_stem_ducking_csv,
            export_voice_casting_json,
        )
        manifest = getattr(bible, "master_voice_ducking", None) or compile_voice_ducking_manifest(bible)
        if kind == "voice-cast":
            p = out_dir / "voice_casting_script.json"
            p.write_text(export_voice_casting_json(manifest), encoding="utf-8")
            exported_files["voice_casting_script_json"] = str(p.resolve())
        elif kind == "ducking-csv":
            p = out_dir / "stem_ducking_automation.csv"
            p.write_text(export_stem_ducking_csv(manifest, fps=args.fps), encoding="utf-8")
            exported_files["stem_ducking_automation_csv"] = str(p.resolve())
        elif kind == "viseme-md":
            p = out_dir / "adr_viseme_timing.md"
            p.write_text(export_adr_viseme_md(manifest, bible), encoding="utf-8")
            exported_files["adr_viseme_timing_md"] = str(p.resolve())

    def _write_color_scopes_artifact(kind: str) -> None:
        from omni_director.tools.color_scopes import (
            compile_color_scopes_manifest,
            export_color_scopes_json,
            export_finishing_scopes_qc_md,
            export_shot_match_cdl_csv,
        )
        manifest = getattr(bible, "master_color_scopes", None) or compile_color_scopes_manifest(bible)
        if kind == "scopes-json":
            p = out_dir / "color_continuity_scopes.json"
            p.write_text(export_color_scopes_json(manifest), encoding="utf-8")
            exported_files["color_continuity_scopes_json"] = str(p.resolve())
        elif kind == "shot-match-csv":
            p = out_dir / "shot_match_cdl_deltas.csv"
            p.write_text(export_shot_match_cdl_csv(manifest), encoding="utf-8")
            exported_files["shot_match_cdl_deltas_csv"] = str(p.resolve())
        elif kind == "scopes-md":
            p = out_dir / "finishing_scopes_qc.md"
            p.write_text(export_finishing_scopes_qc_md(manifest, bible), encoding="utf-8")
            exported_files["finishing_scopes_qc_md"] = str(p.resolve())

    def _has_disk_payload_artifacts(target_dir: Path) -> bool:
        if not target_dir.is_dir():
            return False
        ignored = {
            "bag-info.txt",
            "manifest-sha256.txt",
            "bagit.txt",
            "tagmanifest-sha256.txt",
            "telemetry.json",
            "telemetry_manifest.json",
            "archive_vault_manifest.json",
            "agency_delivery_readme.md",
        }
        for p in target_dir.rglob("*"):
            if not p.is_file():
                continue
            rel_parts = p.relative_to(target_dir).parts
            if any(part.startswith(".") for part in rel_parts):
                continue
            if p.name.lower() in ignored or ".tmp_" in p.name or p.name.endswith((".tmp", ".bak")):
                continue
            return True
        return False

    def _resolve_archive_vault_manifest():
        from omni_director.tools.archive_vault import compile_archive_vault_manifest
        av_profile = None
        try:
            from omni_director.presets import get_domain_archive_vault_profile
            av_profile = get_domain_archive_vault_profile(bible)
        except Exception:
            av_profile = None
        if _has_disk_payload_artifacts(out_dir):
            return compile_archive_vault_manifest(bible, output_dir=out_dir, domain_profile=av_profile)
        return getattr(bible, "master_archive_vault", None) or compile_archive_vault_manifest(
            bible, domain_profile=av_profile
        )

    def _write_archive_vault_artifact(kind: str) -> None:
        from omni_director.tools.archive_vault import (
            export_agency_delivery_readme_md,
            export_archive_vault_json,
            export_bag_info_txt,
            export_bagit_txt,
            export_manifest_sha256_txt,
        )
        if kind == "bagit-txt":
            p = out_dir / "bagit.txt"
            p.write_text(export_bagit_txt(), encoding="utf-8")
            exported_files["bagit_txt"] = str(p.resolve())
            return
        manifest = _resolve_archive_vault_manifest()
        if kind == "vault-json":
            p = out_dir / "archive_vault_manifest.json"
            p.write_text(export_archive_vault_json(manifest), encoding="utf-8")
            exported_files["archive_vault_manifest_json"] = str(p.resolve())
        elif kind == "bag-info":
            p = out_dir / "bag-info.txt"
            p.write_text(export_bag_info_txt(manifest, bible), encoding="utf-8")
            exported_files["bag_info_txt"] = str(p.resolve())
        elif kind == "bag-manifest":
            p = out_dir / "manifest-sha256.txt"
            p.write_text(export_manifest_sha256_txt(manifest), encoding="utf-8")
            exported_files["manifest_sha256_txt"] = str(p.resolve())
        elif kind == "delivery-readme":
            p = out_dir / "agency_delivery_readme.md"
            p.write_text(export_agency_delivery_readme_md(manifest, bible), encoding="utf-8")
            exported_files["agency_delivery_readme_md"] = str(p.resolve())

    def _write_location_scout_artifact(kind: str) -> None:
        from omni_director.tools.location_scout import (
            compile_location_scout_manifest,
            export_location_scout_json,
            export_solar_windows_csv,
            export_tech_scout_report_md,
        )
        manifest = getattr(bible, "master_location_scout", None) or compile_location_scout_manifest(bible)
        if kind == "scout-json":
            p = out_dir / "location_scout_manifest.json"
            p.write_text(export_location_scout_json(manifest), encoding="utf-8")
            exported_files["location_scout_manifest_json"] = str(p.resolve())
        elif kind == "solar-csv":
            p = out_dir / "solar_shoot_windows.csv"
            p.write_text(export_solar_windows_csv(manifest), encoding="utf-8")
            exported_files["solar_shoot_windows_csv"] = str(p.resolve())
        elif kind == "tech-scout-md":
            p = out_dir / "tech_scout_report.md"
            sig = inspect.signature(export_tech_scout_report_md)
            md_text = (
                export_tech_scout_report_md(manifest, bible)
                if len(sig.parameters) >= 2
                else export_tech_scout_report_md(manifest)
            )
            p.write_text(md_text, encoding="utf-8")
            exported_files["tech_scout_report_md"] = str(p.resolve())

    def _write_usd_stage_artifact(kind: str) -> None:
        from omni_director.tools.usd_stage_export import (
            compile_usd_stage_manifest,
            export_stage_rigging_md,
            export_usd_manifest_json,
            export_usda_ascii,
        )
        manifest = getattr(bible, "master_usd_stage", None) or compile_usd_stage_manifest(
            bible, fps=float(args.fps)
        )
        if kind == "usda":
            p = out_dir / "production_stage.usda"
            p.write_text(export_usda_ascii(manifest, bible), encoding="utf-8")
            exported_files["production_stage_usda"] = str(p.resolve())
        elif kind == "usd-json":
            p = out_dir / "usd_stage_manifest.json"
            p.write_text(export_usd_manifest_json(manifest), encoding="utf-8")
            exported_files["usd_stage_manifest_json"] = str(p.resolve())
        elif kind == "rigging-md":
            p = out_dir / "stage_rigging_report.md"
            p.write_text(export_stage_rigging_md(manifest, bible), encoding="utf-8")
            exported_files["stage_rigging_report_md"] = str(p.resolve())

    def _write_matchmove_artifact(kind: str) -> None:
        from omni_director.tools.vfx_matchmove import (
            compile_matchmove_manifest,
            export_camera_solve_chan,
            export_lens_distortion_csv,
            export_lens_grid_report_md,
            export_matchmove_json,
        )
        manifest = getattr(bible, "master_matchmove", None) or compile_matchmove_manifest(
            bible, fps=float(args.fps)
        )
        if kind == "matchmove-json":
            p = out_dir / "vfx_matchmove_manifest.json"
            p.write_text(export_matchmove_json(manifest, fps=float(args.fps)), encoding="utf-8")
            exported_files["vfx_matchmove_manifest_json"] = str(p.resolve())
        elif kind == "camera-chan":
            p = out_dir / "camera_track_solve.chan"
            p.write_text(export_camera_solve_chan(bible, fps=float(args.fps)), encoding="utf-8")
            exported_files["camera_track_solve_chan"] = str(p.resolve())
        elif kind == "distortion-csv":
            p = out_dir / "lens_distortion_table.csv"
            p.write_text(export_lens_distortion_csv(manifest, fps=float(args.fps)), encoding="utf-8")
            exported_files["lens_distortion_table_csv"] = str(p.resolve())
        elif kind == "lens-grid-md":
            p = out_dir / "lens_grid_stmap_report.md"
            p.write_text(export_lens_grid_report_md(manifest, fps=float(args.fps)), encoding="utf-8")
            exported_files["lens_grid_stmap_report_md"] = str(p.resolve())

    def _write_prompt_ab_artifact(kind: str) -> None:
        from omni_director.tools.prompt_ab_harness import (
            compile_prompt_ab_manifest,
            export_prompt_ab_json,
            export_prompt_coherence_report_md,
            export_prompt_variant_csv,
        )
        manifest = getattr(bible, "master_prompt_ab", None) or compile_prompt_ab_manifest(bible)
        if kind == "prompt-ab-json":
            p = out_dir / "prompt_ab_benchmark.json"
            p.write_text(export_prompt_ab_json(manifest), encoding="utf-8")
            exported_files["prompt_ab_benchmark_json"] = str(p.resolve())
        elif kind == "prompt-variant-csv":
            p = out_dir / "prompt_variant_matrix.csv"
            p.write_text(export_prompt_variant_csv(manifest), encoding="utf-8")
            exported_files["prompt_variant_matrix_csv"] = str(p.resolve())
        elif kind == "prompt-coherence-md":
            p = out_dir / "prompt_coherence_report.md"
            p.write_text(export_prompt_coherence_report_md(manifest), encoding="utf-8")
            exported_files["prompt_coherence_report_md"] = str(p.resolve())

    def _write_script_supervisor_artifact(kind: str) -> None:
        from omni_director.tools.script_supervisor import (
            compile_script_supervisor_manifest,
            export_camera_sound_csv,
            export_dailies_c2c_json,
            export_daily_progress_report_md,
            export_facing_pages_md,
        )
        manifest = getattr(bible, "master_script_supervisor", None) or compile_script_supervisor_manifest(bible)
        if kind == "dailies-json":
            p = export_dailies_c2c_json(bible, out_dir, manifest=manifest)
            exported_files["dailies_c2c_manifest_json"] = str(p.resolve())
        elif kind == "camera-sound-csv":
            p = export_camera_sound_csv(bible, out_dir, manifest=manifest)
            exported_files["camera_sound_report_csv"] = str(p.resolve())
        elif kind == "facing-pages-md":
            p = export_facing_pages_md(bible, out_dir, manifest=manifest)
            exported_files["script_supervisor_facing_pages_md"] = str(p.resolve())
        elif kind == "dpr-md":
            p = export_daily_progress_report_md(bible, out_dir, manifest=manifest)
            exported_files["daily_progress_report_md"] = str(p.resolve())

    def _write_foley_me_artifact(kind: str) -> None:
        from omni_director.tools.foley_me_delivery import (
            compile_foley_me_manifest,
            export_daw_track_sheet_csv,
            export_foley_cue_sheet_csv,
            export_foley_me_json,
            export_me_qc_report_md,
        )
        manifest = getattr(bible, "master_foley_me", None) or compile_foley_me_manifest(
            bible, fps=float(args.fps)
        )
        if kind == "foley-me-json":
            p = export_foley_me_json(bible, out_dir, manifest=manifest)
            exported_files["foley_me_manifest_json"] = str(p.resolve())
        elif kind == "foley-cue-csv":
            p = export_foley_cue_sheet_csv(bible, out_dir, manifest=manifest)
            exported_files["foley_cue_sheet_csv"] = str(p.resolve())
        elif kind == "daw-track-csv":
            p = export_daw_track_sheet_csv(bible, out_dir, manifest=manifest)
            exported_files["daw_track_sheet_csv"] = str(p.resolve())
        elif kind == "me-qc-md":
            p = export_me_qc_report_md(bible, out_dir, manifest=manifest)
            exported_files["me_international_qc_report_md"] = str(p.resolve())

    def _write_rights_claims_artifact(kind: str) -> None:
        from omni_director.tools.rights_claims_clearance import (
            compile_rights_claims_manifest,
            export_bla_clearcast_report_md,
            export_legal_supers_csv,
            export_music_talent_licensing_csv,
            export_rights_claims_json,
        )
        manifest = getattr(bible, "master_rights_claims", None) or compile_rights_claims_manifest(bible)
        if kind == "rights-claims-json":
            p = export_rights_claims_json(bible, out_dir, manifest=manifest)
            exported_files["rights_claims_manifest_json"] = str(p.resolve())
        elif kind == "legal-supers-csv":
            p = export_legal_supers_csv(bible, out_dir, manifest=manifest)
            exported_files["legal_supers_clearance_csv"] = str(p.resolve())
        elif kind == "licensing-csv":
            p = export_music_talent_licensing_csv(bible, out_dir, manifest=manifest)
            exported_files["music_talent_licensing_schedule_csv"] = str(p.resolve())
        elif kind == "bla-report-md":
            p = export_bla_clearcast_report_md(bible, out_dir, manifest=manifest)
            exported_files["bla_clearcast_compliance_report_md"] = str(p.resolve())

    def _write_power_dmx_artifact(kind: str) -> None:
        from omni_director.tools.power_dmx_sustainability import (
            compile_power_dmx_manifest,
            export_carbon_audit_md,
            export_dmx_patch_csv,
            export_power_dmx_json,
            export_power_phase_csv,
        )
        manifest = getattr(bible, "master_power_dmx", None) or compile_power_dmx_manifest(bible)
        if kind == "power-dmx-json":
            p = export_power_dmx_json(bible, out_dir, manifest=manifest)
            exported_files["power_dmx_sustainability_json"] = str(p.resolve())
        elif kind == "dmx-patch-csv":
            p = export_dmx_patch_csv(bible, out_dir, manifest=manifest)
            exported_files["dmx512_universe_patch_csv"] = str(p.resolve())
        elif kind == "power-phase-csv":
            p = export_power_phase_csv(bible, out_dir, manifest=manifest)
            exported_files["power_load_phase_schedule_csv"] = str(p.resolve())
        elif kind == "carbon-audit-md":
            p = export_carbon_audit_md(bible, out_dir, manifest=manifest)
            exported_files["green_production_carbon_audit_md"] = str(p.resolve())

    def _write_vfx_turnover_artifact(kind: str) -> None:
        from omni_director.tools.vfx_turnover import (
            compile_vfx_turnover_manifest,
            export_vfx_pull_list_ale,
            export_vfx_shotgrid_bids_csv,
            export_vfx_turnover_brief_md,
            export_vfx_turnover_json,
        )
        manifest = getattr(bible, "master_vfx_turnover", None) or compile_vfx_turnover_manifest(
            bible, fps=float(args.fps)
        )
        if kind == "vfx-turnover-json":
            p = out_dir / "vfx_turnover_manifest.json"
            p.write_text(export_vfx_turnover_json(manifest), encoding="utf-8")
            exported_files["vfx_turnover_json"] = str(p.resolve())
        elif kind == "vfx-pull-ale":
            p = out_dir / "vfx_pull_list.ale"
            p.write_text(export_vfx_pull_list_ale(manifest, fps=float(args.fps)), encoding="utf-8")
            exported_files["vfx_pull_ale"] = str(p.resolve())
        elif kind == "vfx-bids-csv":
            p = out_dir / "vfx_shotgrid_bids.csv"
            p.write_text(export_vfx_shotgrid_bids_csv(manifest), encoding="utf-8")
            exported_files["vfx_bids_csv"] = str(p.resolve())
        elif kind == "vfx-turnover-md":
            p = out_dir / "vfx_turnover_brief.md"
            p.write_text(export_vfx_turnover_brief_md(manifest), encoding="utf-8")
            exported_files["vfx_turnover_md"] = str(p.resolve())

    def _write_insurance_wrap_artifact(kind: str) -> None:
        from omni_director.tools.insurance_wrap_actuals import (
            compile_insurance_wrap_manifest,
            export_guild_fringe_coi_checklist_md,
            export_insurance_wrap_json,
            export_wrap_actuals_variance_csv,
        )
        manifest = getattr(bible, "master_insurance_wrap", None) or compile_insurance_wrap_manifest(bible)
        if kind == "insurance-wrap-json":
            p = out_dir / "insurance_wrap_manifest.json"
            p.write_text(export_insurance_wrap_json(manifest), encoding="utf-8")
            exported_files["insurance_wrap_json"] = str(p.resolve())
        elif kind == "wrap-actuals-csv":
            p = out_dir / "wrap_actuals_variance.csv"
            p.write_text(export_wrap_actuals_variance_csv(manifest), encoding="utf-8")
            exported_files["wrap_actuals_csv"] = str(p.resolve())
        elif kind == "coi-fringe-md":
            p = out_dir / "guild_fringe_coi_checklist.md"
            p.write_text(export_guild_fringe_coi_checklist_md(manifest), encoding="utf-8")
            exported_files["coi_fringe_md"] = str(p.resolve())

    def _export_editorial_conform_bundle_guarded() -> bool:
        try:
            from omni_director.tools import editorial_conform as ec_mod
        except ImportError as exc:
            print(f"Error: Editorial Conform module not available: {exc}", file=sys.stderr)
            return False
        export_fn = getattr(ec_mod, "export_editorial_conform_bundle")
        ec_kwargs = {"fps": int(args.fps)} if "fps" in inspect.signature(export_fn).parameters else {}
        ec_files = export_fn(bible, out_dir, **ec_kwargs)
        exported_files.update({k: str(Path(v).resolve()) for k, v in ec_files.items()})
        return True

    def _write_editorial_conform_artifact(kind: str) -> bool:
        try:
            from omni_director.tools import editorial_conform as ec_mod
        except ImportError as exc:
            print(f"Error: Editorial Conform module not available: {exc}", file=sys.stderr)
            return False

        manifest = getattr(bible, "master_editorial_conform", None)
        if manifest is None:
            comp_fn = getattr(ec_mod, "compile_editorial_conform_manifest", None) or getattr(
                ec_mod, "synthesize_editorial_conform_manifest", None
            )
            if comp_fn is not None:
                c_kwargs = {"fps": int(args.fps)} if "fps" in inspect.signature(comp_fn).parameters else {}
                manifest = comp_fn(bible, **c_kwargs)

        if kind == "vast-xml":
            for fn_name in ("export_vast_4_2_ad_tag_xml", "export_vast_4_2_xml", "export_vast_xml"):
                fn = getattr(ec_mod, fn_name, None)
                if fn is not None:
                    sig_params = inspect.signature(fn).parameters
                    if "bible" in sig_params:
                        text = fn(bible, manifest=manifest) if "manifest" in sig_params else fn(bible)
                    elif manifest is not None:
                        text = fn(manifest)
                    else:
                        continue
                    p = out_dir / "vast_4_2_ad_tag.xml"
                    p.write_text(text, encoding="utf-8")
                    exported_files["vast_4_2_ad_tag_xml"] = str(p.resolve())
                    return True
        elif kind == "conform-edl":
            for fn_name in ("export_conform_reconciliation_edl", "export_conform_edl"):
                fn = getattr(ec_mod, fn_name, None)
                if fn is not None:
                    sig_params = inspect.signature(fn).parameters
                    edl_kwargs: Dict[str, Any] = {}
                    if "fps" in sig_params:
                        edl_kwargs["fps"] = int(args.fps)
                    if "manifest" in sig_params and manifest is not None:
                        edl_kwargs["manifest"] = manifest
                        text = fn(bible, **edl_kwargs) if "bible" in sig_params else fn(manifest)
                    elif "bible" in sig_params:
                        text = fn(bible, **edl_kwargs)
                    else:
                        text = fn(manifest if manifest is not None else bible)
                    p = out_dir / "conform_reconciliation_edl.edl"
                    p.write_text(text, encoding="utf-8")
                    exported_files["conform_reconciliation_edl"] = str(p.resolve())
                    return True

        return _export_editorial_conform_bundle_guarded()

    def _write_brand_revision_artifact(kind: str) -> None:
        from omni_director.tools.brand_revision_engine import (
            compile_brand_revision_manifest,
            export_brand_safety_scorecard_csv,
            export_revision_patch_bundle_json,
        )
        manifest = getattr(bible, "master_brand_revision", None) or compile_brand_revision_manifest(bible)
        if kind == "brand-guardrail":
            p = out_dir / "brand_safety_scorecard.csv"
            p.write_text(export_brand_safety_scorecard_csv(manifest), encoding="utf-8")
            exported_files["brand_safety_csv"] = str(p.resolve())
        elif kind == "revision-patch":
            p = out_dir / "revision_patch_bundle.patch.json"
            p.write_text(export_revision_patch_bundle_json(manifest), encoding="utf-8")
            exported_files["revision_patch_bundle_json"] = str(p.resolve())

    def _export_dco_campaign_bundle_guarded() -> bool:
        try:
            from omni_director.tools import dco_campaign_matrix as dco_mod
        except ImportError as exc:
            print(f"Error: DCO Campaign Matrix module not available: {exc}", file=sys.stderr)
            return False
        export_fn = getattr(dco_mod, "export_dco_campaign_bundle")
        dco_kwargs: Dict[str, Any] = {}
        sig_params = inspect.signature(export_fn).parameters
        if "fps" in sig_params:
            dco_kwargs["fps"] = int(args.fps)
        dco_files = export_fn(bible, out_dir, **dco_kwargs)
        exported_files.update({k: str(Path(v).resolve()) for k, v in dco_files.items()})
        return True

    def _write_dco_matrix_artifact(kind: str) -> bool:
        try:
            from omni_director.tools import dco_campaign_matrix as dco_mod
        except ImportError as exc:
            print(f"Error: DCO Campaign Matrix module not available: {exc}", file=sys.stderr)
            return False

        manifest = getattr(bible, "master_dco_matrix", None)
        if manifest is None:
            for comp_name in (
                "compile_dco_campaign_matrix",
                "synthesize_dco_campaign_manifest",
                "synthesize_default_dco_matrix",
            ):
                comp_fn = getattr(dco_mod, comp_name, None)
                if comp_fn is not None:
                    c_sig = inspect.signature(comp_fn).parameters
                    c_kwargs = {"fps": int(args.fps)} if "fps" in c_sig else {}
                    manifest = comp_fn(bible, **c_kwargs)
                    break

        artifact_map = {
            "dco-json": ("export_dco_matrix_json", "dco_campaign_matrix.json", "dco_campaign_matrix_json"),
            "dco-csv": ("export_dco_trafficking_csv", "dco_trafficking_feed.csv", "dco_trafficking_feed_csv"),
            "dco-fcpxml": ("export_dco_variant_fcpxml", "dco_variant_assembly.fcpxml", "dco_variant_assembly_fcpxml"),
            "dco-md": ("export_dco_campaign_brief_md", "dco_campaign_brief.md", "dco_campaign_brief_md"),
        }
        spec = artifact_map.get(kind)
        if spec is None:
            return _export_dco_campaign_bundle_guarded()
        fn_name, filename, export_key = spec
        fn = getattr(dco_mod, fn_name, None)
        if fn is None:
            return _export_dco_campaign_bundle_guarded()
        sig_params = inspect.signature(fn).parameters
        if "output_dir" in sig_params or "out_dir" in sig_params:
            call_kwargs: Dict[str, Any] = {}
            if "fps" in sig_params:
                call_kwargs["fps"] = int(args.fps)
            if "manifest" in sig_params and manifest is not None:
                call_kwargs["manifest"] = manifest
            res_p = fn(bible, out_dir, **call_kwargs)
            exported_files[export_key] = str(Path(res_p).resolve())
            return True
        fn_kwargs: Dict[str, Any] = {}
        if "fps" in sig_params:
            fn_kwargs["fps"] = int(args.fps)
        if "bible" in sig_params:
            if "manifest" in sig_params and manifest is not None:
                fn_kwargs["manifest"] = manifest
            text = fn(bible, **fn_kwargs)
        elif manifest is not None:
            text = fn(manifest, **fn_kwargs)
        else:
            text = fn(bible, **fn_kwargs)
        p = out_dir / filename
        p.write_text(text, encoding="utf-8")
        exported_files[export_key] = str(p.resolve())
        return True

    def _export_audio_turnover_bundle_guarded() -> bool:
        try:
            from omni_director.tools import audio_aaf_turnover as aaf_mod
        except ImportError as exc:
            print(f"Error: Audio AAF Turnover module not available: {exc}", file=sys.stderr)
            return False
        export_fn = getattr(aaf_mod, "export_audio_turnover_bundle")
        sig_params = inspect.signature(export_fn).parameters
        aaf_kwargs: Dict[str, Any] = {}
        if "fps" in sig_params:
            aaf_kwargs["fps"] = int(args.fps)
        if baseline_bible_obj is not None and "baseline_bible" in sig_params:
            aaf_kwargs["baseline_bible"] = baseline_bible_obj
        aaf_files = export_fn(bible, out_dir, **aaf_kwargs)
        exported_files.update({k: str(Path(v).resolve()) for k, v in aaf_files.items()})
        return True

    def _write_audio_turnover_artifact(kind: str) -> bool:
        try:
            from omni_director.tools import audio_aaf_turnover as aaf_mod
        except ImportError as exc:
            print(f"Error: Audio AAF Turnover module not available: {exc}", file=sys.stderr)
            return False

        manifest = getattr(bible, "master_audio_turnover", None)
        if manifest is None or baseline_bible_obj is not None:
            for comp_name in (
                "compile_audio_turnover_manifest",
                "synthesize_audio_turnover_manifest",
                "synthesize_default_audio_turnover",
            ):
                comp_fn = getattr(aaf_mod, comp_name, None)
                if comp_fn is not None:
                    c_sig = inspect.signature(comp_fn).parameters
                    c_kwargs: Dict[str, Any] = {}
                    if "fps" in c_sig:
                        c_kwargs["fps"] = int(args.fps)
                    if baseline_bible_obj is not None and "baseline_bible" in c_sig:
                        c_kwargs["baseline_bible"] = baseline_bible_obj
                    manifest = comp_fn(bible, **c_kwargs)
                    break

        artifact_map = {
            "audio-turnover-json": ("export_audio_turnover_json", "audio_aaf_turnover.json", "audio_aaf_turnover_json"),
            "pro-tools-csv": ("export_pro_tools_track_sheet_csv", "pro_tools_track_sheet.csv", "pro_tools_track_sheet_csv"),
            "recon-changelist-edl": ("export_picture_lock_changelist_edl", "picture_lock_changelist.edl", "picture_lock_changelist_edl"),
            "audio-turnover-md": ("export_audio_turnover_spec_md", "audio_turnover_spec.md", "audio_turnover_spec_md"),
        }
        spec = artifact_map.get(kind)
        if spec is None:
            return _export_audio_turnover_bundle_guarded()
        fn_name, filename, export_key = spec
        fn = getattr(aaf_mod, fn_name, None)
        if fn is None:
            return _export_audio_turnover_bundle_guarded()
        sig_params = inspect.signature(fn).parameters
        if "output_dir" in sig_params or "out_dir" in sig_params:
            call_kwargs: Dict[str, Any] = {}
            if "fps" in sig_params:
                call_kwargs["fps"] = int(args.fps)
            if "manifest" in sig_params and manifest is not None:
                call_kwargs["manifest"] = manifest
            if baseline_bible_obj is not None and "baseline_bible" in sig_params:
                call_kwargs["baseline_bible"] = baseline_bible_obj
            res_p = fn(bible, out_dir, **call_kwargs)
            exported_files[export_key] = str(Path(res_p).resolve())
            return True
        fn_kwargs: Dict[str, Any] = {}
        if "fps" in sig_params:
            fn_kwargs["fps"] = int(args.fps)
        if baseline_bible_obj is not None and "baseline_bible" in sig_params:
            fn_kwargs["baseline_bible"] = baseline_bible_obj
        if "bible" in sig_params:
            if "manifest" in sig_params and manifest is not None:
                fn_kwargs["manifest"] = manifest
            text = fn(bible, **fn_kwargs)
        elif manifest is not None:
            text = fn(manifest, **fn_kwargs)
        else:
            text = fn(bible, **fn_kwargs)
        p = out_dir / filename
        p.write_text(text, encoding="utf-8")
        exported_files[export_key] = str(p.resolve())
        return True

    def _resolve_optional_domain_profile(cfg_spec: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        getter_name = cfg_spec.get("profile_getter")
        if not getter_name:
            return None
        try:
            presets_mod = importlib.import_module("omni_director.presets")
            getter_fn = getattr(presets_mod, getter_name, None)
            if getter_fn is None and cfg_spec.get("module"):
                sub_mod = importlib.import_module(cfg_spec["module"])
                getter_fn = getattr(sub_mod, getter_name, None)
            if getter_fn is not None:
                return getter_fn(bible)
        except Exception as prof_exc:
            logger.warning("Domain profile lookup %s skipped: %s", getter_name, prof_exc)
        return None

    def _export_optional_subsystem_bundle_guarded(subsystem_key: str) -> bool:
        cfg_spec = _OPTIONAL_SUBSYSTEM_SPECS[subsystem_key]
        try:
            mod = importlib.import_module(cfg_spec["module"])
        except ImportError as exc:
            print(f"Error: {cfg_spec['label']} module not available: {exc}", file=sys.stderr)
            return False
        export_fn = getattr(mod, cfg_spec["bundle_fn"])
        sig_params = inspect.signature(export_fn).parameters
        kwargs: Dict[str, Any] = {"fps": int(args.fps)} if "fps" in sig_params else {}
        _prof = _resolve_optional_domain_profile(cfg_spec)
        if "domain_profile" in sig_params and _prof is not None:
            kwargs["domain_profile"] = _prof
        if "manifest" in sig_params:
            manifest = getattr(bible, cfg_spec["manifest_attr"], None)
            if manifest is None:
                for _alt_attr in cfg_spec.get("manifest_attr_fallbacks", ()):
                    manifest = getattr(bible, _alt_attr, None)
                    if manifest is not None:
                        break
            if manifest is None:
                for comp_name in cfg_spec.get("compilers", ()):
                    comp_fn = getattr(mod, comp_name, None)
                    if comp_fn is not None:
                        c_sig = inspect.signature(comp_fn).parameters
                        c_kwargs: Dict[str, Any] = {"fps": int(args.fps)} if "fps" in c_sig else {}
                        if "domain_profile" in c_sig and _prof is not None:
                            c_kwargs["domain_profile"] = _prof
                        manifest = comp_fn(bible, **c_kwargs)
                        break
            if manifest is not None:
                kwargs["manifest"] = manifest
        files = export_fn(bible, out_dir, **kwargs)
        exported_files.update({k: str(Path(v).resolve()) for k, v in files.items()})
        return True

    def _write_optional_subsystem_artifact(subsystem_key: str, kind: str) -> bool:
        cfg_spec = _OPTIONAL_SUBSYSTEM_SPECS[subsystem_key]
        try:
            mod = importlib.import_module(cfg_spec["module"])
        except ImportError as exc:
            print(f"Error: {cfg_spec['label']} module not available: {exc}", file=sys.stderr)
            return False

        manifest = getattr(bible, cfg_spec["manifest_attr"], None)
        if manifest is None:
            for _alt_attr in cfg_spec.get("manifest_attr_fallbacks", ()):
                manifest = getattr(bible, _alt_attr, None)
                if manifest is not None:
                    break
        if manifest is None:
            _prof = _resolve_optional_domain_profile(cfg_spec)
            for comp_name in cfg_spec["compilers"]:
                comp_fn = getattr(mod, comp_name, None)
                if comp_fn is not None:
                    c_sig = inspect.signature(comp_fn).parameters
                    c_kwargs: Dict[str, Any] = {"fps": int(args.fps)} if "fps" in c_sig else {}
                    if "domain_profile" in c_sig and _prof is not None:
                        c_kwargs["domain_profile"] = _prof
                    manifest = comp_fn(bible, **c_kwargs)
                    break

        art_spec = cfg_spec["artifacts"].get(kind)
        if art_spec is None:
            return _export_optional_subsystem_bundle_guarded(subsystem_key)
        fn_name, filename, export_key = art_spec
        fn = getattr(mod, fn_name, None)
        if fn is None:
            return _export_optional_subsystem_bundle_guarded(subsystem_key)

        sig_params = inspect.signature(fn).parameters
        out_param_name = next(
            (p_name for p_name in ("output_dir", "out_dir", "output_path", "file_path", "out_path") if p_name in sig_params),
            None,
        )
        if out_param_name is not None:
            target = out_dir if out_param_name in ("output_dir", "out_dir") else (out_dir / filename)
            param_names = list(sig_params.keys())
            call_kwargs: Dict[str, Any] = {}
            if "fps" in sig_params:
                call_kwargs["fps"] = int(args.fps)
            if "bible" in sig_params:
                if len(param_names) >= 2 and param_names[1] == "manifest":
                    call_kwargs[out_param_name] = target
                    res_p = fn(bible, manifest, **call_kwargs)
                else:
                    if "manifest" in sig_params and manifest is not None:
                        call_kwargs["manifest"] = manifest
                    res_p = fn(bible, target, **call_kwargs)
            elif param_names and param_names[0] == "manifest":
                res_p = fn(manifest if manifest is not None else bible, target, **call_kwargs)
            else:
                if "manifest" in sig_params and manifest is not None:
                    call_kwargs["manifest"] = manifest
                res_p = fn(target, **call_kwargs)
            exported_files[export_key] = str(Path(res_p if isinstance(res_p, (str, Path)) else target).resolve())
            return True

        fn_kwargs: Dict[str, Any] = {"fps": int(args.fps)} if "fps" in sig_params else {}
        if "bible" in sig_params:
            if "manifest" in sig_params and manifest is not None:
                fn_kwargs["manifest"] = manifest
            result = fn(bible, **fn_kwargs)
        elif manifest is not None:
            result = fn(manifest, **fn_kwargs)
        else:
            result = fn(bible, **fn_kwargs)

        if isinstance(result, Path):
            exported_files[export_key] = str(result.resolve())
            return True

        p = out_dir / filename
        p.write_text(str(result), encoding="utf-8")
        exported_files[export_key] = str(p.resolve())
        return True

    telemetry_path = out_dir / "telemetry.json"
    export_telemetry_obj: Optional[Any] = None
    if telemetry_path.is_file() or args.refresh_telemetry or fmt == "all":
        from omni_director.telemetry import RuntimeTelemetry
        if telemetry_path.is_file():
            try:
                existing_telemetry = json.loads(telemetry_path.read_text(encoding="utf-8"))
                if isinstance(existing_telemetry, dict):
                    export_telemetry_obj = RuntimeTelemetry(**existing_telemetry)
            except Exception as tel_exc:
                logger.warning(
                    "Existing telemetry.json could not be loaded (%s); reinitializing RuntimeTelemetry.",
                    tel_exc,
                )
                export_telemetry_obj = None
        if export_telemetry_obj is None:
            export_telemetry_obj = RuntimeTelemetry(project_title=bible.project_title)

    if fmt == "all":
        exported_files.update(
            export_all_nle_artifacts(
                bible,
                out_dir,
                fps=args.fps,
                include_archive_vault=False,
                telemetry=export_telemetry_obj,
            )
        )
        srt_path = out_dir / "subtitles.srt"
        vtt_path = out_dir / "subtitles.vtt"
        srt_path.write_text(compile_subtitles_srt(bible, fps=args.fps), encoding="utf-8")
        vtt_path.write_text(compile_subtitles_vtt(bible), encoding="utf-8")
        exported_files["srt"] = str(srt_path.resolve())
        exported_files["vtt"] = str(vtt_path.resolve())
        if baseline_path is not None:
            from omni_director.tools.pitch_treatment import (
                diff_production_bibles,
                export_bible_revision_diff_json,
                export_bible_revision_diff_md,
            )
            diff_report = diff_production_bibles(baseline_path, bible)
            diff_json_path = out_dir / "bible_revision_diff.json"
            diff_md_path = out_dir / "bible_revision_diff.md"
            diff_json_path.write_text(export_bible_revision_diff_json(diff_report), encoding="utf-8")
            diff_md_path.write_text(export_bible_revision_diff_md(diff_report), encoding="utf-8")
            exported_files["bible_revision_diff_json"] = str(diff_json_path.resolve())
            exported_files["bible_revision_diff_md"] = str(diff_md_path.resolve())
            if baseline_bible_obj is not None:
                try:
                    from omni_director.tools import audio_aaf_turnover as aaf_mod
                    if "baseline_bible" in inspect.signature(aaf_mod.export_audio_turnover_bundle).parameters:
                        _export_audio_turnover_bundle_guarded()
                except Exception:
                    pass
    elif fmt == "edl":
        p = out_dir / "timeline.edl"
        p.write_text(export_cmx3600_edl(bible, fps=args.fps), encoding="utf-8")
        exported_files["edl"] = str(p.resolve())
    elif fmt == "fcpxml":
        p = out_dir / "sequence.fcpxml"
        p.write_text(export_fcpxml(bible, fps=args.fps), encoding="utf-8")
        exported_files["fcpxml"] = str(p.resolve())
    elif fmt == "csv":
        p = out_dir / "shot_list.csv"
        p.write_text(export_shot_list_csv(bible, fps=args.fps), encoding="utf-8")
        exported_files["csv"] = str(p.resolve())
    elif fmt == "md":
        p = out_dir / "call_sheet.md"
        p.write_text(export_production_callsheet_md(bible), encoding="utf-8")
        exported_files["md"] = str(p.resolve())
    elif fmt == "srt":
        p = out_dir / "subtitles.srt"
        p.write_text(compile_subtitles_srt(bible, fps=args.fps), encoding="utf-8")
        exported_files["srt"] = str(p.resolve())
    elif fmt == "vtt":
        p = out_dir / "subtitles.vtt"
        p.write_text(compile_subtitles_vtt(bible), encoding="utf-8")
        exported_files["vtt"] = str(p.resolve())
    elif fmt == "cdl":
        p = out_dir / "production_grade.cdl"
        export_asc_cdl_file(bible, p)
        exported_files["cdl"] = str(p.resolve())
    elif fmt == "stems":
        p = out_dir / "audio_stems_manifest.json"
        export_audio_stems_file(bible, p)
        exported_files["stems"] = str(p.resolve())
    elif fmt == "lens":
        p = out_dir / "lens_package.csv"
        export_lens_metadata_file(bible, p)
        exported_files["lens"] = str(p.resolve())
    elif fmt == "vp":
        vp_files = export_virtual_production_bundle(bible, out_dir)
        exported_files.update(vp_files)
    elif fmt == "moco":
        moco_files = export_moco_bundle(bible, out_dir)
        exported_files.update(moco_files)
    elif fmt == "lighting":
        lighting_files = export_lighting_bundle(bible, out_dir)
        exported_files.update(lighting_files)
    elif fmt == "dof":
        dof_files = export_dof_bundle(bible, out_dir)
        exported_files.update(dof_files)
    elif fmt == "lut":
        lut_files = export_lut_bundle(bible, out_dir)
        exported_files.update(lut_files)
    elif fmt == "spatial":
        spatial_files = export_spatial_audio_bundle(bible, out_dir)
        exported_files.update(spatial_files)
    elif fmt == "vfx":
        vfx_files = export_vfx_compositing_bundle(bible, out_dir)
        exported_files.update(vfx_files)
    elif fmt == "hdr":
        from omni_director.tools.hdr_signal import export_hdr_bundle
        hdr_files = export_hdr_bundle(bible, out_dir)
        exported_files.update(hdr_files)
    elif fmt == "stripboard":
        from omni_director.tools.stripboard_scheduler import export_stripboard_bundle
        stripboard_files = export_stripboard_bundle(bible, out_dir)
        exported_files.update(stripboard_files)
    elif fmt == "film":
        film_spec = getattr(bible, "master_film_emulation", None) or getattr(bible, "film_emulation", None) or synthesize_default_film_stock()
        film_files = export_film_emulation_bundle(film_spec, out_dir, bible)
        exported_files.update(film_files)
    elif fmt == "slate":
        slate_spec = getattr(bible, "master_slate_spec", None) or getattr(bible, "slate_spec", None) or synthesize_default_slate_spec(bible)
        slate_files = export_slate_bundle(slate_spec, out_dir, bible)
        exported_files.update(slate_files)
    elif fmt == "drone":
        drone_files = export_drone_flight_bundle(bible, out_dir)
        exported_files.update(drone_files)
    elif fmt == "aicp":
        aicp_files = export_aicp_budget_bundle(bible, out_dir)
        exported_files.update(aicp_files)
    elif fmt == "reframe":
        reframe_files = export_reframe_bundle(bible, out_dir)
        exported_files.update(reframe_files)
    elif fmt == "qc":
        qc_files = export_broadcast_qc_bundle(bible, out_dir)
        exported_files.update(qc_files)
    elif fmt == "continuity":
        continuity_files = export_continuity_bundle(bible, out_dir)
        exported_files.update(continuity_files)
    elif fmt == "review":
        review_files = export_review_bundle(bible, out_dir, fps=args.fps)
        exported_files.update(review_files)
    elif fmt == "c2pa":
        from omni_director.tools.c2pa_provenance import export_c2pa_bundle
        c2pa_files = export_c2pa_bundle(bible, out_dir)
        exported_files.update(c2pa_files)
    elif fmt == "safety":
        from omni_director.tools.safety_risk import export_safety_bundle
        safety_files = export_safety_bundle(bible, out_dir)
        exported_files.update(safety_files)
    elif fmt == "i18n":
        from omni_director.tools.localization_adr import export_localization_bundle
        i18n_files = export_localization_bundle(bible, out_dir)
        exported_files.update(i18n_files)
    elif fmt == "spotting":
        from omni_director.tools.editorial_spotting import export_spotting_bundle
        spotting_files = export_spotting_bundle(bible, out_dir, fps=args.fps)
        exported_files.update(spotting_files)
    elif fmt == "s3d":
        from omni_director.tools.stereoscopic_3d import export_s3d_bundle
        s3d_files = export_s3d_bundle(bible, out_dir)
        exported_files.update(s3d_files)
    elif fmt in ("ad", "ad-vtt"):
        from omni_director.tools.accessibility_ad import export_accessibility_bundle
        ad_files = export_accessibility_bundle(bible, out_dir)
        exported_files.update(ad_files)
    elif fmt == "art-dept":
        from omni_director.tools.wardrobe_props import export_wardrobe_prop_bundle
        art_files = export_wardrobe_prop_bundle(bible, out_dir)
        exported_files.update(art_files)
    elif fmt == "economics":
        from omni_director.tools.render_economics import export_render_economics_bundle
        econ_files = export_render_economics_bundle(bible, out_dir)
        exported_files.update(econ_files)
    elif fmt == "motion-graphics":
        from omni_director.tools.motion_graphics import export_motion_graphics_bundle
        gfx_files = export_motion_graphics_bundle(bible, out_dir, fps=args.fps)
        exported_files.update({k: str(Path(v).resolve()) for k, v in gfx_files.items()})
    elif fmt in ("mogrt-json", "supers-ass", "endcard-md"):
        _write_motion_graphics_artifact(fmt)
    elif fmt == "coherence":
        from omni_director.tools.otio_coherence import export_otio_coherence_bundle
        otio_files = export_otio_coherence_bundle(bible, out_dir, fps=args.fps)
        exported_files.update({k: str(Path(v).resolve()) for k, v in otio_files.items()})
    elif fmt in ("otio", "coherence-json", "coherence-md"):
        _write_otio_coherence_artifact(fmt)
    elif fmt == "render-jobs":
        from omni_director.tools.render_orchestrator import export_render_jobs_bundle
        rj_files = export_render_jobs_bundle(bible, out_dir, fps=args.fps)
        exported_files.update({k: str(Path(v).resolve()) for k, v in rj_files.items()})
    elif fmt in ("render-manifest", "take-qa", "rough-cut"):
        _write_render_jobs_artifact(fmt)
    elif fmt == "treatment":
        from omni_director.tools.pitch_treatment import export_pitch_treatment_bundle
        pt_files = export_pitch_treatment_bundle(bible, out_dir, baseline_bible=baseline_path)
        exported_files.update({k: str(Path(v).resolve()) for k, v in pt_files.items()})
    elif fmt in ("lookbook", "treatment-md", "treatment-json"):
        _write_treatment_artifact(fmt)
    elif fmt == "imf-dcp":
        from omni_director.tools.imf_dcp_packager import export_imf_dcp_bundle
        imf_files = export_imf_dcp_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in imf_files.items()})
    elif fmt in ("imf-assetmap", "imf-pkl", "imf-cpl", "dcp-spec"):
        _write_imf_dcp_artifact(fmt)
    elif fmt == "voice-ducking":
        from omni_director.tools.voice_ducking import export_voice_ducking_bundle
        vd_files = export_voice_ducking_bundle(bible, out_dir, fps=args.fps)
        exported_files.update({k: str(Path(v).resolve()) for k, v in vd_files.items()})
    elif fmt in ("voice-cast", "ducking-csv", "viseme-md"):
        _write_voice_ducking_artifact(fmt)
    elif fmt == "color-scopes":
        from omni_director.tools.color_scopes import export_color_scopes_bundle
        cs_files = export_color_scopes_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in cs_files.items()})
    elif fmt in ("scopes-json", "shot-match-csv", "scopes-md"):
        _write_color_scopes_artifact(fmt)
    elif fmt == "archive-vault":
        from omni_director.tools.archive_vault import export_archive_vault_bundle
        av_manifest = _resolve_archive_vault_manifest()
        av_files = export_archive_vault_bundle(bible, out_dir, manifest=av_manifest)
        exported_files.update({k: str(Path(v).resolve()) for k, v in av_files.items()})
    elif fmt in ("bagit-txt", "bag-info", "bag-manifest", "vault-json", "delivery-readme"):
        _write_archive_vault_artifact(fmt)
    elif fmt == "location-scout":
        from omni_director.tools.location_scout import export_location_scout_bundle
        ls_files = export_location_scout_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in ls_files.items()})
    elif fmt in ("scout-json", "solar-csv", "tech-scout-md"):
        _write_location_scout_artifact(fmt)
    elif fmt == "usd-stage":
        from omni_director.tools.usd_stage_export import export_usd_stage_bundle
        usd_files = export_usd_stage_bundle(bible, out_dir, fps=float(args.fps))
        exported_files.update({k: str(Path(v).resolve()) for k, v in usd_files.items()})
    elif fmt in ("usda", "usd-json", "rigging-md"):
        _write_usd_stage_artifact(fmt)
    elif fmt in ("matchmove-bundle", "vfx-matchmove"):
        from omni_director.tools.vfx_matchmove import export_vfx_matchmove_bundle
        mm_files = export_vfx_matchmove_bundle(bible, out_dir, fps=float(args.fps))
        exported_files.update({k: str(Path(v).resolve()) for k, v in mm_files.items()})
    elif fmt in ("matchmove-json", "camera-chan", "distortion-csv", "lens-grid-md"):
        _write_matchmove_artifact(fmt)
    elif fmt in ("prompt-ab-bundle", "prompt-ab"):
        from omni_director.tools.prompt_ab_harness import export_prompt_ab_bundle
        ab_files = export_prompt_ab_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in ab_files.items()})
    elif fmt in ("prompt-ab-json", "prompt-variant-csv", "prompt-coherence-md"):
        _write_prompt_ab_artifact(fmt)
    elif fmt in ("script-supervisor", "dailies", "facing-pages", "dpr"):
        from omni_director.tools.script_supervisor import export_script_supervisor_bundle
        ss_files = export_script_supervisor_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in ss_files.items()})
    elif fmt in ("dailies-json", "camera-sound-csv", "facing-pages-md", "dpr-md"):
        _write_script_supervisor_artifact(fmt)
    elif fmt in ("foley-me", "foley", "me-stems", "daw-tracks"):
        from omni_director.tools.foley_me_delivery import export_foley_me_bundle
        fm_files = export_foley_me_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in fm_files.items()})
    elif fmt in ("foley-me-json", "foley-cue-csv", "daw-track-csv", "me-qc-md"):
        _write_foley_me_artifact(fmt)
    elif fmt == "rights-claims":
        from omni_director.tools.rights_claims_clearance import export_rights_claims_bundle
        rc_files = export_rights_claims_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in rc_files.items()})
    elif fmt in ("rights-claims-json", "legal-supers-csv", "licensing-csv", "bla-report-md"):
        _write_rights_claims_artifact(fmt)
    elif fmt == "power-dmx":
        from omni_director.tools.power_dmx_sustainability import export_power_dmx_bundle
        pd_files = export_power_dmx_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in pd_files.items()})
    elif fmt in ("power-dmx-json", "dmx-patch-csv", "power-phase-csv", "carbon-audit-md"):
        _write_power_dmx_artifact(fmt)
    elif fmt == "vfx-turnover":
        from omni_director.tools.vfx_turnover import export_vfx_turnover_bundle
        vt_files = export_vfx_turnover_bundle(bible, out_dir, fps=float(args.fps))
        exported_files.update({k: str(Path(v).resolve()) for k, v in vt_files.items()})
    elif fmt in ("vfx-turnover-json", "vfx-pull-ale", "vfx-bids-csv", "vfx-turnover-md"):
        _write_vfx_turnover_artifact(fmt)
    elif fmt == "insurance-wrap":
        from omni_director.tools.insurance_wrap_actuals import export_insurance_wrap_bundle
        iw_files = export_insurance_wrap_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in iw_files.items()})
    elif fmt in ("insurance-wrap-json", "wrap-actuals-csv", "coi-fringe-md"):
        _write_insurance_wrap_artifact(fmt)
    elif fmt in ("conform", "editorial-conform"):
        if not _export_editorial_conform_bundle_guarded():
            return 1
    elif fmt in ("vast-xml", "conform-edl"):
        if not _write_editorial_conform_artifact(fmt):
            return 1
    elif fmt == "brand-revision":
        from omni_director.tools.brand_revision_engine import export_brand_revision_bundle
        br_files = export_brand_revision_bundle(bible, out_dir)
        exported_files.update({k: str(Path(v).resolve()) for k, v in br_files.items()})
    elif fmt in ("brand-guardrail", "revision-patch"):
        _write_brand_revision_artifact(fmt)
    elif fmt == "dco-matrix":
        if not _export_dco_campaign_bundle_guarded():
            return 1
    elif fmt in ("dco-json", "dco-csv", "dco-fcpxml", "dco-md"):
        if not _write_dco_matrix_artifact(fmt):
            return 1
    elif fmt == "audio-turnover":
        if not _export_audio_turnover_bundle_guarded():
            return 1
    elif fmt in ("audio-turnover-json", "pro-tools-csv", "recon-changelist-edl", "audio-turnover-md"):
        if not _write_audio_turnover_artifact(fmt):
            return 1
    elif fmt in _OPTIONAL_SUBSYSTEM_SPECS:
        if not _export_optional_subsystem_bundle_guarded(fmt):
            return 1
    else:
        for _sub_key, _sub_cfg in _OPTIONAL_SUBSYSTEM_SPECS.items():
            if fmt in _sub_cfg["artifacts"]:
                if not _write_optional_subsystem_artifact(_sub_key, fmt):
                    return 1
                break

    # Process explicit granular artifact flags if requested (guarded against redundant --format all overwrites)
    if args.dof_chart and fmt not in ("all", "dof"):
        p = out_dir / "dof_chart.json"
        export_optical_chart_json(bible, p)
        exported_files["dof_chart"] = str(p.resolve())
    if args.cue_sheet and fmt not in ("all", "dof"):
        p = out_dir / "focus_puller_cue_sheet.csv"
        export_focus_puller_cue_sheet(bible, p)
        exported_files["cue_sheet"] = str(p.resolve())
    if args.cube_lut and fmt not in ("all", "lut"):
        p = out_dir / "production_look.cube"
        export_master_cube_lut(bible, p)
        exported_files["cube_lut"] = str(p.resolve())
    if args.dit_manifest and fmt not in ("all", "lut"):
        p = out_dir / "dit_cart_manifest.json"
        export_dit_cart_manifest_json(bible, p)
        exported_files["dit_manifest"] = str(p.resolve())
    if args.spatial_adm and fmt not in ("all", "spatial"):
        p = out_dir / "spatial_audio_adm.json"
        export_adm_spatial_json(bible, p)
        exported_files["spatial_adm"] = str(p.resolve())
    if args.ambisonic_csv and fmt not in ("all", "spatial"):
        p = out_dir / "ambisonic_b_format.csv"
        export_ambisonic_track_csv(bible, p)
        exported_files["ambisonic_csv"] = str(p.resolve())
    if args.webaudio_config and fmt not in ("all", "spatial"):
        spatial_spec = getattr(bible, "master_spatial_audio", None) or synthesize_default_spatial_audio(bible)
        p = out_dir / "webaudio_spatial_config.json"
        p.write_text(json.dumps(export_web_audio_spatial_config(spatial_spec), indent=2), encoding="utf-8")
        exported_files["webaudio_config"] = str(p.resolve())
    if args.vfx_manifest and fmt not in ("all", "vfx"):
        p = out_dir / "openexr_channels.json"
        export_openexr_channel_manifest_json(bible, p)
        exported_files["openexr_channels"] = str(p.resolve())
    if args.cryptomatte_sidecar and fmt not in ("all", "vfx"):
        p = out_dir / "cryptomatte_manifest.json"
        export_cryptomatte_sidecar_json(bible, p)
        exported_files["cryptomatte_manifest"] = str(p.resolve())
    if args.nuke_script and fmt not in ("all", "vfx"):
        p = out_dir / "nuke_composite.nk"
        export_nuke_comp_script(bible, p)
        exported_files["nuke_script"] = str(p.resolve())
    if args.hdr_json and fmt not in ("all", "hdr"):
        p = out_dir / "hdr10_metadata.json"
        p.write_text(export_hdr10_metadata_json(bible), encoding="utf-8")
        exported_files["hdr_json"] = str(p.resolve())
    if args.hlg_xml and fmt not in ("all", "hdr"):
        p = out_dir / "hlg_broadcast.xml"
        p.write_text(export_hlg_broadcast_xml(bible), encoding="utf-8")
        exported_files["hlg_xml"] = str(p.resolve())
    if args.resolve_hdr and fmt not in ("all", "hdr"):
        p = out_dir / "resolve_hdr_rcm.xml"
        export_resolve_hdr_xml(bible, p)
        exported_files["resolve_hdr"] = str(p.resolve())
    if (args.movie_magic_xml or args.stripboard_csv or args.dood_csv) and fmt not in ("all", "stripboard"):
        schedule = getattr(bible, "master_stripboard_schedule", None) or getattr(bible, "stripboard_schedule", None) or generate_stripboard_schedule(bible)
        if args.movie_magic_xml:
            p = out_dir / "movie_magic_schedule.xml"
            export_movie_magic_xml(schedule, p)
            exported_files["movie_magic_xml"] = str(p.resolve())
        if args.stripboard_csv:
            p = out_dir / "stripboard_schedule.csv"
            export_stripboard_csv(schedule, p)
            exported_files["stripboard_csv"] = str(p.resolve())
        if args.dood_csv:
            p = out_dir / "dood_matrix.csv"
            export_dood_csv(schedule, p)
            exported_files["dood_csv"] = str(p.resolve())
    if args.film_dctl:
        film_spec = getattr(bible, "master_film_emulation", None) or getattr(bible, "film_emulation", None) or synthesize_default_film_stock()
        dctl_code = generate_davinci_dctl_shader(film_spec)
        p = out_dir / "film_emulation.dctl"
        p.write_text(dctl_code, encoding="utf-8")
        exported_files["film_dctl"] = str(p.resolve())
        if fmt not in ("all", "film"):
            p_shader = out_dir / "film_stock_shader.dctl"
            p_shader.write_text(dctl_code, encoding="utf-8")
            exported_files["film_stock_shader_dctl"] = str(p_shader.resolve())
    if args.film_ale and fmt not in ("all", "film"):
        p = out_dir / "film_stock.ale"
        export_film_stock_ale(bible, p)
        exported_files["film_ale"] = str(p.resolve())
    if args.mhl_xml and fmt not in ("all", "slate"):
        slate_spec = getattr(bible, "master_slate_spec", None) or getattr(bible, "slate_spec", None) or synthesize_default_slate_spec(bible)
        p = out_dir / "asc_mhl_manifest.xml"
        manifest = getattr(slate_spec, "asc_mhl", None)
        if manifest:
            p.write_text(generate_asc_mhl_xml(manifest), encoding="utf-8")
        else:
            from omni_director.schemas import AscMhlManifestSpec
            from datetime import datetime, timezone
            default_m = AscMhlManifestSpec(
                project_title=bible.project_title,
                creation_date=datetime.now(timezone.utc).isoformat()
            )
            p.write_text(generate_asc_mhl_xml(default_m), encoding="utf-8")
        exported_files["mhl_xml"] = str(p.resolve())
    if args.sound_ale and fmt not in ("all", "slate"):
        p = out_dir / "sound_sync.ale"
        p.write_text(generate_sound_sync_ale(bible), encoding="utf-8")
        exported_files["sound_ale"] = str(p.resolve())
    if args.slate_csv and fmt not in ("all", "slate"):
        p = out_dir / "clapper_slate_log.csv"
        p.write_text(generate_clapper_slate_log_csv(bible), encoding="utf-8")
        exported_files["slate_csv"] = str(p.resolve())
    if args.drone_kml and fmt not in ("all", "drone"):
        drone_spec = getattr(bible, "master_drone_spec", None) or getattr(bible, "drone_spec", None) or synthesize_default_drone_flight()
        p = out_dir / "flight_path.kml"
        p.write_text(generate_drone_flight_kml(drone_spec, bible.project_title), encoding="utf-8")
        exported_files["drone_kml"] = str(p.resolve())
    if args.drone_gpx and fmt not in ("all", "drone"):
        drone_spec = getattr(bible, "master_drone_spec", None) or getattr(bible, "drone_spec", None) or synthesize_default_drone_flight()
        p = out_dir / "flight_waypoints.gpx"
        p.write_text(generate_drone_flight_gpx(drone_spec, bible.project_title), encoding="utf-8")
        exported_files["drone_gpx"] = str(p.resolve())
    if args.aicp_csv and fmt not in ("all", "aicp"):
        aicp_bid = getattr(bible, "master_aicp_bid", None) or getattr(bible, "aicp_bid", None) or synthesize_default_aicp_bid(bible)
        p = out_dir / "aicp_bid_sheet.csv"
        p.write_text(generate_aicp_bid_sheet_csv(aicp_bid), encoding="utf-8")
        exported_files["aicp_csv"] = str(p.resolve())
    if args.aicp_json and fmt not in ("all", "aicp"):
        aicp_bid = getattr(bible, "master_aicp_bid", None) or getattr(bible, "aicp_bid", None) or synthesize_default_aicp_bid(bible)
        p = out_dir / "aicp_bid_manifest.json"
        p.write_text(generate_aicp_bid_manifest_json(aicp_bid), encoding="utf-8")
        exported_files["aicp_json"] = str(p.resolve())
    if args.reframe_csv and fmt not in ("all", "reframe"):
        p = out_dir / "reframe_crop_matrix.csv"
        p.write_text(generate_reframe_matrix_csv(bible), encoding="utf-8")
        exported_files["reframe_csv"] = str(p.resolve())
    if args.cutdown_edl and fmt not in ("all", "reframe"):
        from omni_director.schemas import CutdownFormatType
        p15 = out_dir / "cutdown_15s.edl"
        p06 = out_dir / "cutdown_06s.edl"
        p15.write_text(generate_cutdown_edl(bible, CutdownFormatType.CUTDOWN_15S, fps=args.fps), encoding="utf-8")
        p06.write_text(generate_cutdown_edl(bible, CutdownFormatType.BUMPER_06S, fps=args.fps), encoding="utf-8")
        exported_files["cutdown_15s_edl"] = str(p15.resolve())
        exported_files["cutdown_06s_edl"] = str(p06.resolve())
        if float(getattr(bible, "total_runtime_seconds", 0) or 0) >= 30:
            p30 = out_dir / "cutdown_30s.edl"
            p30.write_text(generate_cutdown_edl(bible, CutdownFormatType.CUTDOWN_30S, fps=args.fps), encoding="utf-8")
            exported_files["cutdown_30s_edl"] = str(p30.resolve())
    if args.reframe_fcpxml and fmt not in ("all", "reframe"):
        p = out_dir / "reframe_9x16.fcpxml"
        p.write_text(generate_reframe_fcpxml(bible, fps=args.fps), encoding="utf-8")
        exported_files["reframe_fcpxml"] = str(p.resolve())
    if args.reframe_json and fmt not in ("all", "reframe"):
        p = out_dir / "delivery_reframe_manifest.json"
        p.write_text(generate_reframe_manifest_json(bible), encoding="utf-8")
        exported_files["reframe_json"] = str(p.resolve())
    if args.qc_cert and fmt not in ("all", "qc"):
        p = out_dir / "broadcast_qc_certificate.md"
        p.write_text(generate_qc_certificate_md(bible), encoding="utf-8")
        exported_files["qc_cert"] = str(p.resolve())
    if args.clearance_csv and fmt not in ("all", "qc"):
        p = out_dir / "rights_clearance_matrix.csv"
        p.write_text(generate_clearance_matrix_csv(bible), encoding="utf-8")
        exported_files["clearance_csv"] = str(p.resolve())
    if args.qc_json and fmt not in ("all", "qc"):
        p = out_dir / "broadcast_qc_manifest.json"
        p.write_text(generate_qc_manifest_json(bible), encoding="utf-8")
        exported_files["qc_json"] = str(p.resolve())
    if args.continuity_csv and fmt not in ("all", "continuity"):
        p = out_dir / "continuity_log.csv"
        p.write_text(generate_continuity_log_csv(bible), encoding="utf-8")
        exported_files["continuity_csv"] = str(p.resolve())
    if args.blocking_svg and fmt not in ("all", "continuity"):
        p = out_dir / "blocking_floorplan.svg"
        p.write_text(generate_blocking_floorplan_svg(bible), encoding="utf-8")
        exported_files["blocking_svg"] = str(p.resolve())
    if args.continuity_json and fmt not in ("all", "continuity"):
        p = out_dir / "continuity_manifest.json"
        p.write_text(generate_continuity_manifest_json(bible), encoding="utf-8")
        exported_files["continuity_json"] = str(p.resolve())
    if args.review_edl and fmt not in ("all", "review"):
        p = out_dir / "review_markers.edl"
        p.write_text(generate_resolve_marker_edl(bible, fps=args.fps), encoding="utf-8")
        exported_files["review_edl"] = str(p.resolve())
    if args.review_fcpxml and fmt not in ("all", "review"):
        p = out_dir / "review_markers.fcpxml"
        p.write_text(generate_review_fcpxml_markers(bible, fps=args.fps), encoding="utf-8")
        exported_files["review_fcpxml"] = str(p.resolve())
    if args.review_json and fmt not in ("all", "review"):
        p = out_dir / "review_notes_frameio.json"
        p.write_text(generate_frameio_review_json(bible), encoding="utf-8")
        exported_files["review_json"] = str(p.resolve())
    if args.review_csv and fmt not in ("all", "review"):
        p = out_dir / "review_notes.csv"
        p.write_text(generate_review_notes_csv(bible), encoding="utf-8")
        exported_files["review_csv"] = str(p.resolve())
    if args.signoff_md and fmt not in ("all", "review"):
        p = out_dir / "client_signoff_report.md"
        p.write_text(generate_client_signoff_md(bible), encoding="utf-8")
        exported_files["signoff_md"] = str(p.resolve())
    if (args.c2pa_json or args.disclosure_md or args.likeness_csv) and fmt not in ("all", "c2pa"):
        from omni_director.tools.c2pa_provenance import (
            generate_ai_disclosure_md,
            generate_c2pa_manifest_json,
            generate_likeness_consent_csv,
        )
        if args.c2pa_json:
            p = out_dir / "c2pa_manifest.json"
            p.write_text(generate_c2pa_manifest_json(bible), encoding="utf-8")
            exported_files["c2pa_json"] = str(p.resolve())
        if args.disclosure_md:
            p = out_dir / "ai_disclosure_certificate.md"
            p.write_text(generate_ai_disclosure_md(bible), encoding="utf-8")
            exported_files["disclosure_md"] = str(p.resolve())
        if args.likeness_csv:
            p = out_dir / "likeness_consent_ledger.csv"
            p.write_text(generate_likeness_consent_csv(bible), encoding="utf-8")
            exported_files["likeness_csv"] = str(p.resolve())
    if (args.safety_md or args.safety_csv or args.safety_json) and fmt not in ("all", "safety"):
        from omni_director.tools.safety_risk import (
            generate_safety_bulletin_md,
            generate_safety_jsa_csv,
            generate_safety_manifest_json,
        )
        if args.safety_md:
            p = out_dir / "safety_bulletin.md"
            p.write_text(generate_safety_bulletin_md(bible), encoding="utf-8")
            exported_files["safety_md"] = str(p.resolve())
        if args.safety_csv:
            p = out_dir / "safety_jsa_matrix.csv"
            p.write_text(generate_safety_jsa_csv(bible), encoding="utf-8")
            exported_files["safety_csv"] = str(p.resolve())
        if args.safety_json:
            p = out_dir / "safety_risk_manifest.json"
            p.write_text(generate_safety_manifest_json(bible), encoding="utf-8")
            exported_files["safety_json"] = str(p.resolve())
    if (args.i18n_json or args.adr_csv or args.ttml) and fmt not in ("all", "i18n"):
        from omni_director.tools.localization_adr import (
            export_adr_cue_sheet_csv,
            export_imsc1_ttml,
            export_localization_manifest_json,
        )
        if args.i18n_json:
            p = out_dir / "localization_manifest.json"
            export_localization_manifest_json(bible, p)
            exported_files["localization_manifest_json"] = str(p.resolve())
        if args.adr_csv:
            p = out_dir / "adr_cue_sheet.csv"
            export_adr_cue_sheet_csv(bible, p)
            exported_files["adr_cue_sheet_csv"] = str(p.resolve())
        if args.ttml:
            p = out_dir / "subtitles_localized.ttml"
            export_imsc1_ttml(bible, p, locale=target_locales[0] if target_locales else None)
            exported_files["subtitles_localized_ttml"] = str(p.resolve())
    if (args.spotting_json or args.spotting_csv or args.spotting_md or args.split_edl) and fmt not in ("all", "spotting"):
        from omni_director.tools.editorial_spotting import (
            export_split_edit_edl,
            export_spotting_cue_sheet_csv,
            export_spotting_manifest_json,
            export_spotting_sheet_md,
        )
        if args.spotting_json:
            p = out_dir / "spotting_manifest.json"
            export_spotting_manifest_json(bible, p, fps=args.fps)
            exported_files["spotting_manifest_json"] = str(p.resolve())
        if args.spotting_csv:
            p = out_dir / "spotting_cue_sheet.csv"
            export_spotting_cue_sheet_csv(bible, p, fps=args.fps)
            exported_files["spotting_cue_sheet_csv"] = str(p.resolve())
        if args.spotting_md:
            p = out_dir / "spotting_sheet.md"
            export_spotting_sheet_md(bible, p, fps=args.fps)
            exported_files["spotting_sheet_md"] = str(p.resolve())
        if args.split_edl:
            p = out_dir / "timeline_split_edits.edl"
            export_split_edit_edl(bible, p, fps=args.fps)
            exported_files["timeline_split_edits_edl"] = str(p.resolve())
    if (args.s3d_csv or args.spatial_manifest) and fmt not in ("all", "s3d"):
        from omni_director.tools.stereoscopic_3d import export_s3d_csv, export_spatial_manifest_json
        if args.s3d_csv:
            p = out_dir / "s3d_parallax_log.csv"
            export_s3d_csv(bible, p)
            exported_files["s3d_csv"] = str(p.resolve())
        if args.spatial_manifest:
            p = out_dir / "spatial_video_manifest.json"
            export_spatial_manifest_json(bible, p)
            exported_files["spatial_manifest"] = str(p.resolve())
    if (args.ad_vtt or args.ad_csv or args.ad_manifest) and fmt not in ("all", "ad", "ad-vtt"):
        from omni_director.tools.accessibility_ad import (
            export_accessibility_manifest_json,
            export_ad_script_csv,
            export_ad_vtt,
        )
        if args.ad_vtt:
            p = out_dir / "subtitles_ad.vtt"
            export_ad_vtt(bible, p)
            exported_files["ad_vtt"] = str(p.resolve())
        if args.ad_csv:
            p = out_dir / "ad_script_cue_sheet.csv"
            export_ad_script_csv(bible, p)
            exported_files["ad_csv"] = str(p.resolve())
        if args.ad_manifest:
            p = out_dir / "accessibility_ad_manifest.json"
            export_accessibility_manifest_json(bible, p)
            exported_files["ad_json"] = str(p.resolve())
    if fmt not in ("all", "art-dept") and (args.art_dept or args.wardrobe_json or args.prop_csv or args.pull_list_md):
        from omni_director.tools.wardrobe_props import export_wardrobe_prop_bundle
        if args.art_dept:
            exported_files.update(
                {k: str(Path(v).resolve()) for k, v in export_wardrobe_prop_bundle(bible, out_dir).items()}
            )
        else:
            with tempfile.TemporaryDirectory() as tmp_art_dir:
                bundle_paths = export_wardrobe_prop_bundle(bible, tmp_art_dir)
                flag_map = [
                    (args.wardrobe_json, "wardrobe_prop_bible_json", "wardrobe_prop_bible.json"),
                    (args.prop_csv, "prop_continuity_matrix_csv", "prop_continuity_matrix.csv"),
                    (args.pull_list_md, "art_dept_pull_list_md", "art_dept_pull_list.md"),
                ]
                for enabled, key, filename in flag_map:
                    if enabled and key in bundle_paths:
                        dest = out_dir / filename
                        shutil.copy2(bundle_paths[key], dest)
                        exported_files[key] = str(dest.resolve())
    if fmt not in ("all", "economics") and (args.economics or args.economics_json or args.takes_csv or args.compute_md):
        from omni_director.tools.render_economics import export_render_economics_bundle
        if args.economics:
            exported_files.update(
                {k: str(Path(v).resolve()) for k, v in export_render_economics_bundle(bible, out_dir).items()}
            )
        else:
            with tempfile.TemporaryDirectory() as tmp_econ_dir:
                bundle_paths = export_render_economics_bundle(bible, tmp_econ_dir)
                flag_map = [
                    (args.economics_json, "render_economics_manifest_json", "render_economics_manifest.json"),
                    (args.takes_csv, "take_variant_ledger_csv", "take_variant_ledger.csv"),
                    (args.compute_md, "ai_compute_estimate_md", "ai_compute_estimate.md"),
                ]
                for enabled, key, filename in flag_map:
                    if enabled and key in bundle_paths:
                        dest = out_dir / filename
                        shutil.copy2(bundle_paths[key], dest)
                        exported_files[key] = str(dest.resolve())
    if args.motion_graphics and fmt not in ("all", "motion-graphics"):
        from omni_director.tools.motion_graphics import export_motion_graphics_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_motion_graphics_bundle(bible, out_dir, fps=args.fps).items()}
        )
    elif not args.motion_graphics and fmt not in ("all", "motion-graphics"):
        if args.mogrt_json and fmt != "mogrt-json":
            _write_motion_graphics_artifact("mogrt-json")
        if args.supers_ass and fmt != "supers-ass":
            _write_motion_graphics_artifact("supers-ass")
        if args.endcard_md and fmt != "endcard-md":
            _write_motion_graphics_artifact("endcard-md")
    if args.coherence and fmt not in ("all", "coherence"):
        from omni_director.tools.otio_coherence import export_otio_coherence_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_otio_coherence_bundle(bible, out_dir, fps=args.fps).items()}
        )
    elif not args.coherence and fmt not in ("all", "coherence"):
        if args.otio and fmt != "otio":
            _write_otio_coherence_artifact("otio")
        if args.coherence_json and fmt != "coherence-json":
            _write_otio_coherence_artifact("coherence-json")
        if args.coherence_md and fmt != "coherence-md":
            _write_otio_coherence_artifact("coherence-md")
    if args.render_jobs and fmt not in ("all", "render-jobs"):
        from omni_director.tools.render_orchestrator import export_render_jobs_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_render_jobs_bundle(bible, out_dir, fps=args.fps).items()}
        )
    elif not args.render_jobs and fmt not in ("all", "render-jobs"):
        if args.render_manifest and fmt != "render-manifest":
            _write_render_jobs_artifact("render-manifest")
        if args.take_qa_csv and fmt != "take-qa":
            _write_render_jobs_artifact("take-qa")
        if args.assembly_sh and fmt != "rough-cut":
            _write_render_jobs_artifact("rough-cut")
    if args.treatment and fmt not in ("all", "treatment"):
        from omni_director.tools.pitch_treatment import export_pitch_treatment_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_pitch_treatment_bundle(bible, out_dir, baseline_bible=baseline_path).items()}
        )
    elif not args.treatment and fmt not in ("all", "treatment"):
        if args.treatment_html and fmt != "lookbook":
            _write_treatment_artifact("lookbook")
        if args.treatment_md and fmt != "treatment-md":
            _write_treatment_artifact("treatment-md")
        if args.treatment_json and fmt != "treatment-json":
            _write_treatment_artifact("treatment-json")
    if args.imf_dcp and fmt not in ("all", "imf-dcp"):
        from omni_director.tools.imf_dcp_packager import export_imf_dcp_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_imf_dcp_bundle(bible, out_dir).items()}
        )
    elif not args.imf_dcp and fmt not in ("all", "imf-dcp"):
        if args.imf_assetmap and fmt != "imf-assetmap":
            _write_imf_dcp_artifact("imf-assetmap")
        if args.imf_pkl and fmt != "imf-pkl":
            _write_imf_dcp_artifact("imf-pkl")
        if args.imf_cpl and fmt != "imf-cpl":
            _write_imf_dcp_artifact("imf-cpl")
        if args.dcp_spec and fmt != "dcp-spec":
            _write_imf_dcp_artifact("dcp-spec")
    if args.voice_ducking and fmt not in ("all", "voice-ducking"):
        from omni_director.tools.voice_ducking import export_voice_ducking_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_voice_ducking_bundle(bible, out_dir, fps=args.fps).items()}
        )
    elif not args.voice_ducking and fmt not in ("all", "voice-ducking"):
        if args.voice_cast and fmt != "voice-cast":
            _write_voice_ducking_artifact("voice-cast")
        if args.ducking_csv and fmt != "ducking-csv":
            _write_voice_ducking_artifact("ducking-csv")
        if args.viseme_md and fmt != "viseme-md":
            _write_voice_ducking_artifact("viseme-md")
    if args.color_scopes and fmt not in ("all", "color-scopes"):
        from omni_director.tools.color_scopes import export_color_scopes_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_color_scopes_bundle(bible, out_dir).items()}
        )
    elif not args.color_scopes and fmt not in ("all", "color-scopes"):
        if args.scopes_json and fmt != "scopes-json":
            _write_color_scopes_artifact("scopes-json")
        if args.shot_match_csv and fmt != "shot-match-csv":
            _write_color_scopes_artifact("shot-match-csv")
        if args.scopes_md and fmt != "scopes-md":
            _write_color_scopes_artifact("scopes-md")
    if args.location_scout and fmt not in ("all", "location-scout"):
        from omni_director.tools.location_scout import export_location_scout_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_location_scout_bundle(bible, out_dir).items()}
        )
    elif not args.location_scout and fmt not in ("all", "location-scout"):
        if args.scout_json and fmt != "scout-json":
            _write_location_scout_artifact("scout-json")
        if args.solar_csv and fmt != "solar-csv":
            _write_location_scout_artifact("solar-csv")
        if args.tech_scout_md and fmt != "tech-scout-md":
            _write_location_scout_artifact("tech-scout-md")
    if args.usd_stage and fmt not in ("all", "usd-stage"):
        from omni_director.tools.usd_stage_export import export_usd_stage_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_usd_stage_bundle(bible, out_dir, fps=float(args.fps)).items()}
        )
    elif not args.usd_stage and fmt not in ("all", "usd-stage"):
        if args.usda and fmt != "usda":
            _write_usd_stage_artifact("usda")
        if args.usd_json and fmt != "usd-json":
            _write_usd_stage_artifact("usd-json")
        if args.rigging_md and fmt != "rigging-md":
            _write_usd_stage_artifact("rigging-md")
    if args.matchmove_bundle and fmt not in ("all", "matchmove-bundle", "vfx-matchmove"):
        from omni_director.tools.vfx_matchmove import export_vfx_matchmove_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_vfx_matchmove_bundle(bible, out_dir, fps=float(args.fps)).items()}
        )
    elif not args.matchmove_bundle and fmt not in ("all", "matchmove-bundle", "vfx-matchmove"):
        if args.matchmove_json and fmt != "matchmove-json":
            _write_matchmove_artifact("matchmove-json")
        if args.camera_chan and fmt != "camera-chan":
            _write_matchmove_artifact("camera-chan")
        if args.distortion_csv and fmt != "distortion-csv":
            _write_matchmove_artifact("distortion-csv")
        if args.lens_grid_md and fmt != "lens-grid-md":
            _write_matchmove_artifact("lens-grid-md")
    if args.prompt_ab_bundle and fmt not in ("all", "prompt-ab-bundle", "prompt-ab"):
        from omni_director.tools.prompt_ab_harness import export_prompt_ab_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_prompt_ab_bundle(bible, out_dir).items()}
        )
    elif not args.prompt_ab_bundle and fmt not in ("all", "prompt-ab-bundle", "prompt-ab"):
        if args.prompt_ab_json and fmt != "prompt-ab-json":
            _write_prompt_ab_artifact("prompt-ab-json")
        if args.prompt_variant_csv and fmt != "prompt-variant-csv":
            _write_prompt_ab_artifact("prompt-variant-csv")
        if args.prompt_coherence_md and fmt != "prompt-coherence-md":
            _write_prompt_ab_artifact("prompt-coherence-md")
    if args.script_supervisor and fmt not in ("all", "script-supervisor", "dailies", "facing-pages", "dpr"):
        from omni_director.tools.script_supervisor import export_script_supervisor_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_script_supervisor_bundle(bible, out_dir).items()}
        )
    elif not args.script_supervisor and fmt not in ("all", "script-supervisor", "dailies", "facing-pages", "dpr"):
        if args.dailies_json and fmt != "dailies-json":
            _write_script_supervisor_artifact("dailies-json")
        if args.camera_sound_csv and fmt != "camera-sound-csv":
            _write_script_supervisor_artifact("camera-sound-csv")
        if args.facing_pages_md and fmt != "facing-pages-md":
            _write_script_supervisor_artifact("facing-pages-md")
        if args.dpr_md and fmt != "dpr-md":
            _write_script_supervisor_artifact("dpr-md")
    if args.foley_me and fmt not in ("all", "foley-me", "foley", "me-stems", "daw-tracks"):
        from omni_director.tools.foley_me_delivery import export_foley_me_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_foley_me_bundle(bible, out_dir).items()}
        )
    elif not args.foley_me and fmt not in ("all", "foley-me", "foley", "me-stems", "daw-tracks"):
        if args.foley_me_json and fmt != "foley-me-json":
            _write_foley_me_artifact("foley-me-json")
        if args.foley_cue_csv and fmt != "foley-cue-csv":
            _write_foley_me_artifact("foley-cue-csv")
        if args.daw_track_csv and fmt != "daw-track-csv":
            _write_foley_me_artifact("daw-track-csv")
        if args.me_qc_md and fmt != "me-qc-md":
            _write_foley_me_artifact("me-qc-md")
    if args.rights_claims and fmt not in ("all", "rights-claims"):
        from omni_director.tools.rights_claims_clearance import export_rights_claims_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_rights_claims_bundle(bible, out_dir).items()}
        )
    elif not args.rights_claims and fmt not in ("all", "rights-claims"):
        if args.rights_claims_json and fmt != "rights-claims-json":
            _write_rights_claims_artifact("rights-claims-json")
        if args.legal_supers_csv and fmt != "legal-supers-csv":
            _write_rights_claims_artifact("legal-supers-csv")
        if args.licensing_csv and fmt != "licensing-csv":
            _write_rights_claims_artifact("licensing-csv")
        if args.bla_report_md and fmt != "bla-report-md":
            _write_rights_claims_artifact("bla-report-md")
    if args.power_dmx and fmt not in ("all", "power-dmx"):
        from omni_director.tools.power_dmx_sustainability import export_power_dmx_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_power_dmx_bundle(bible, out_dir).items()}
        )
    elif not args.power_dmx and fmt not in ("all", "power-dmx"):
        if args.power_dmx_json and fmt != "power-dmx-json":
            _write_power_dmx_artifact("power-dmx-json")
        if args.dmx_patch_csv and fmt != "dmx-patch-csv":
            _write_power_dmx_artifact("dmx-patch-csv")
        if args.power_phase_csv and fmt != "power-phase-csv":
            _write_power_dmx_artifact("power-phase-csv")
        if args.carbon_audit_md and fmt != "carbon-audit-md":
            _write_power_dmx_artifact("carbon-audit-md")
    if args.vfx_turnover and fmt not in ("all", "vfx-turnover"):
        from omni_director.tools.vfx_turnover import export_vfx_turnover_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_vfx_turnover_bundle(bible, out_dir, fps=float(args.fps)).items()}
        )
    elif not args.vfx_turnover and fmt not in ("all", "vfx-turnover"):
        if args.vfx_turnover_json and fmt != "vfx-turnover-json":
            _write_vfx_turnover_artifact("vfx-turnover-json")
        if args.vfx_pull_ale and fmt != "vfx-pull-ale":
            _write_vfx_turnover_artifact("vfx-pull-ale")
        if args.vfx_bids_csv and fmt != "vfx-bids-csv":
            _write_vfx_turnover_artifact("vfx-bids-csv")
        if args.vfx_turnover_md and fmt != "vfx-turnover-md":
            _write_vfx_turnover_artifact("vfx-turnover-md")
    if args.insurance_wrap and fmt not in ("all", "insurance-wrap"):
        from omni_director.tools.insurance_wrap_actuals import export_insurance_wrap_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_insurance_wrap_bundle(bible, out_dir).items()}
        )
    elif not args.insurance_wrap and fmt not in ("all", "insurance-wrap"):
        if args.insurance_wrap_json and fmt != "insurance-wrap-json":
            _write_insurance_wrap_artifact("insurance-wrap-json")
        if args.wrap_actuals_csv and fmt != "wrap-actuals-csv":
            _write_insurance_wrap_artifact("wrap-actuals-csv")
        if args.coi_fringe_md and fmt != "coi-fringe-md":
            _write_insurance_wrap_artifact("coi-fringe-md")
    ec_bundle_flag = bool(args.export_editorial_conform or args.editorial_conform)
    if ec_bundle_flag and fmt not in ("all", "conform", "editorial-conform"):
        if not _export_editorial_conform_bundle_guarded():
            return 1
    elif not ec_bundle_flag and fmt not in ("all", "conform", "editorial-conform"):
        if args.vast_xml and fmt != "vast-xml":
            if not _write_editorial_conform_artifact("vast-xml"):
                return 1
        if args.conform_edl and fmt != "conform-edl":
            if not _write_editorial_conform_artifact("conform-edl"):
                return 1
    br_bundle_flag = bool(args.export_brand_revision or args.brand_revision)
    if br_bundle_flag and fmt not in ("all", "brand-revision"):
        from omni_director.tools.brand_revision_engine import export_brand_revision_bundle
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_brand_revision_bundle(bible, out_dir).items()}
        )
    elif not br_bundle_flag and fmt not in ("all", "brand-revision"):
        if args.brand_guardrail and fmt != "brand-guardrail":
            _write_brand_revision_artifact("brand-guardrail")
        if args.revision_patch and fmt != "revision-patch":
            _write_brand_revision_artifact("revision-patch")
    if args.dco_matrix and fmt not in ("all", "dco-matrix"):
        if not _export_dco_campaign_bundle_guarded():
            return 1
    elif not args.dco_matrix and fmt not in ("all", "dco-matrix"):
        if args.dco_json and fmt != "dco-json":
            if not _write_dco_matrix_artifact("dco-json"):
                return 1
        if args.dco_csv and fmt != "dco-csv":
            if not _write_dco_matrix_artifact("dco-csv"):
                return 1
        if args.dco_fcpxml and fmt != "dco-fcpxml":
            if not _write_dco_matrix_artifact("dco-fcpxml"):
                return 1
        if args.dco_md and fmt != "dco-md":
            if not _write_dco_matrix_artifact("dco-md"):
                return 1
    if args.audio_turnover and fmt not in ("all", "audio-turnover"):
        if not _export_audio_turnover_bundle_guarded():
            return 1
    elif not args.audio_turnover and fmt not in ("all", "audio-turnover"):
        if args.audio_turnover_json and fmt != "audio-turnover-json":
            if not _write_audio_turnover_artifact("audio-turnover-json"):
                return 1
        if args.pro_tools_csv and fmt != "pro-tools-csv":
            if not _write_audio_turnover_artifact("pro-tools-csv"):
                return 1
        if args.recon_changelist_edl and fmt != "recon-changelist-edl":
            if not _write_audio_turnover_artifact("recon-changelist-edl"):
                return 1
        if args.audio_turnover_md and fmt != "audio-turnover-md":
            if not _write_audio_turnover_artifact("audio-turnover-md"):
                return 1
    for _sub_key in _OPTIONAL_SUBSYSTEM_SPECS:
        _sub_bundle_flag = bool(getattr(args, _sub_key.replace("-", "_"), False))
        if _sub_bundle_flag and fmt not in ("all", _sub_key):
            if not _export_optional_subsystem_bundle_guarded(_sub_key):
                return 1
        elif not _sub_bundle_flag and fmt not in ("all", _sub_key):
            for _art_fmt in _OPTIONAL_SUBSYSTEM_SPECS[_sub_key]["artifacts"]:
                _flag_attr = _art_fmt.replace("-", "_")
                if getattr(args, _flag_attr, False) and fmt != _art_fmt:
                    if not _write_optional_subsystem_artifact(_sub_key, _art_fmt):
                        return 1
    if args.archive_vault and fmt not in ("all", "archive-vault"):
        from omni_director.tools.archive_vault import export_archive_vault_bundle
        av_manifest = _resolve_archive_vault_manifest()
        exported_files.update(
            {k: str(Path(v).resolve()) for k, v in export_archive_vault_bundle(bible, out_dir, manifest=av_manifest).items()}
        )
    elif not args.archive_vault and fmt not in ("all", "archive-vault"):
        if args.bagit_txt and fmt != "bagit-txt":
            _write_archive_vault_artifact("bagit-txt")
        if args.bag_info and fmt != "bag-info":
            _write_archive_vault_artifact("bag-info")
        if args.bag_manifest and fmt != "bag-manifest":
            _write_archive_vault_artifact("bag-manifest")
        if args.vault_json and fmt != "vault-json":
            _write_archive_vault_artifact("vault-json")
        if args.delivery_readme and fmt != "delivery-readme":
            _write_archive_vault_artifact("delivery-readme")

    if fmt == "all":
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
                logger.warning("Archive vault domain profile lookup skipped during --format all: %s", av_prof_exc)
                av_profile = None
            fresh_vault_manifest = compile_archive_vault_manifest(
                bible, output_dir=out_dir, domain_profile=av_profile
            )
            exported_files.update(
                {
                    k: str(Path(v).resolve())
                    for k, v in export_archive_vault_bundle(
                        bible, out_dir, manifest=fresh_vault_manifest
                    ).items()
                }
            )
        except Exception as av_exc:
            logger.warning("BagIt archive vault export skipped during --format all: %s", av_exc)
    elif (
        (out_dir / "archive_vault_manifest.json").is_file()
        and fmt not in ("archive-vault", "bagit-txt", "bag-info", "bag-manifest", "vault-json", "delivery-readme")
        and not args.archive_vault
        and not any((args.bagit_txt, args.bag_info, args.bag_manifest, args.vault_json, args.delivery_readme))
    ):
        try:
            from omni_director.tools.archive_vault import (
                compile_archive_vault_manifest,
                export_agency_delivery_readme_md,
                export_archive_vault_json,
                export_bag_info_txt,
                export_manifest_sha256_txt,
            )
            av_profile = None
            try:
                from omni_director.presets import get_domain_archive_vault_profile
                av_profile = get_domain_archive_vault_profile(bible)
            except Exception as av_prof_exc:
                logger.warning("Archive vault domain profile lookup skipped during targeted refresh: %s", av_prof_exc)
                av_profile = None
            fresh_vault_manifest = compile_archive_vault_manifest(
                bible, output_dir=out_dir, domain_profile=av_profile
            )
            (out_dir / "archive_vault_manifest.json").write_text(
                export_archive_vault_json(fresh_vault_manifest), encoding="utf-8"
            )
            (out_dir / "manifest-sha256.txt").write_text(
                export_manifest_sha256_txt(fresh_vault_manifest), encoding="utf-8"
            )
            (out_dir / "bag-info.txt").write_text(
                export_bag_info_txt(fresh_vault_manifest, bible), encoding="utf-8"
            )
            readme_path = out_dir / "agency_delivery_readme.md"
            if readme_path.is_file():
                readme_path.write_text(
                    export_agency_delivery_readme_md(fresh_vault_manifest, bible),
                    encoding="utf-8",
                )
        except Exception as av_exc:
            logger.warning("Targeted export BagIt vault refresh skipped: %s", av_exc)

    exported_files = {k: str(v) for k, v in exported_files.items()}

    if export_telemetry_obj is not None:
        export_telemetry_obj.write_manifest(out_dir)

    if args.json:
        print(json.dumps({"project_title": bible.project_title, "exported": exported_files}, indent=2))
    elif HAS_RICH:
        console = Console()
        print_banner()
        console.print(f"[bold green]✓ Exported {len(exported_files)} post-production artifact(s) for '{bible.project_title}':[/bold green]")
        for k, v in exported_files.items():
            console.print(f"  • [bold cyan]{k.upper()}[/bold cyan]: {v}")
    else:
        print(f"Exported {len(exported_files)} artifact(s) for '{bible.project_title}':")
        for k, v in exported_files.items():
            print(f"  - {k}: {v}")

    return 0


def _parse_promote_take_args(raw_values: Optional[List[str]]) -> Dict[int, str]:
    """Parses repeatable or comma-separated SCENE:TAKE overrides into Dict[int, str]."""
    mapping: Dict[int, str] = {}
    for entry in raw_values or []:
        for part in str(entry).split(","):
            item = part.strip()
            if not item:
                continue
            if ":" not in item:
                raise ValueError(f"Invalid --promote-take '{item}': expected SCENE:TAKE (e.g. 1:B or 1:SC01_T2)")
            sc_str, take_str = item.split(":", 1)
            sc_idx = int(sc_str.strip())
            take_id = take_str.strip()
            if sc_idx < 1 or not take_id:
                raise ValueError(f"Invalid --promote-take '{item}': scene index must be >= 1 and take must be non-empty")
            mapping[sc_idx] = take_id
    return mapping


def _parse_retry_scene_args(raw_values: Optional[List[str]]) -> List[int]:
    """Parses repeatable or comma-separated scene indices into a deduplicated List[int]."""
    indices: List[int] = []
    seen: set[int] = set()
    for entry in raw_values or []:
        for part in str(entry).split(","):
            tok = part.strip()
            if not tok:
                continue
            sc_idx = int(tok)
            if sc_idx < 1:
                raise ValueError(f"Invalid --retry-scene '{tok}': scene index must be >= 1")
            if sc_idx not in seen:
                seen.add(sc_idx)
                indices.append(sc_idx)
    return indices


def handle_diff(args_list: List[str]) -> int:
    """Compares two ProductionBible or ProductionBundle JSON files (PM-FEAT-036)."""
    from omni_director.tools.pitch_treatment import (
        diff_production_bibles,
        export_bible_revision_diff_json,
        export_bible_revision_diff_md,
    )

    parser = argparse.ArgumentParser(
        prog="omni diff",
        description="Compare two ProductionBible or ProductionBundle JSON files and emit SHA-256 revision deltas.",
    )
    parser.add_argument("baseline_json", type=str, help="Path to baseline MasterProductionBible or ProductionBundle JSON")
    parser.add_argument("target_json", type=str, help="Path to target MasterProductionBible or ProductionBundle JSON")
    parser.add_argument("--output-dir", "-o", type=str, default=None, help="Optional directory to write bible_revision_diff.json and bible_revision_diff.md")
    parser.add_argument("--audio-recon", action="store_true", default=False, help="When --output-dir is set, also generate Pro Tools picture_lock_changelist.edl and audio_aaf_turnover.json from baseline vs target")
    parser.add_argument("--json", action="store_true", default=False, help="Emit BibleRevisionDiffReport JSON to stdout")

    args = parser.parse_args(args_list)
    base_path = Path(args.baseline_json)
    targ_path = Path(args.target_json)
    for label, p in (("baseline", base_path), ("target", targ_path)):
        if not p.exists() or not p.is_file():
            print(f"Error: {label} JSON file does not exist at '{p}'", file=sys.stderr)
            return 1

    try:
        diff_report = diff_production_bibles(base_path, targ_path)
    except Exception as exc:
        print(f"Error computing revision diff: {exc}", file=sys.stderr)
        return 1

    if args.output_dir:
        out_dir = Path(args.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "bible_revision_diff.json").write_text(
            export_bible_revision_diff_json(diff_report), encoding="utf-8"
        )
        (out_dir / "bible_revision_diff.md").write_text(
            export_bible_revision_diff_md(diff_report), encoding="utf-8"
        )
        targ_bible_obj = None
        if args.audio_recon:
            try:
                from omni_director.tools import audio_aaf_turnover as aaf_mod
                base_bible_obj = load_bible_from_json(str(base_path))
                targ_bible_obj = load_bible_from_json(str(targ_path))
                comp_fn = getattr(aaf_mod, "compile_audio_turnover_manifest", None) or getattr(
                    aaf_mod, "synthesize_audio_turnover_manifest", None
                )
                if comp_fn is not None:
                    c_sig = inspect.signature(comp_fn).parameters
                    c_kwargs = {"baseline_bible": base_bible_obj} if "baseline_bible" in c_sig else {}
                    aaf_manifest = comp_fn(targ_bible_obj, **c_kwargs)
                    json_fn = getattr(aaf_mod, "export_audio_turnover_json", None)
                    csv_fn = getattr(aaf_mod, "export_pro_tools_track_sheet_csv", None)
                    edl_fn = getattr(aaf_mod, "export_picture_lock_changelist_edl", None)
                    md_fn = getattr(aaf_mod, "export_audio_turnover_spec_md", None)
                    if json_fn is not None:
                        (out_dir / "audio_aaf_turnover.json").write_text(
                            json_fn(aaf_manifest), encoding="utf-8"
                        )
                    if csv_fn is not None:
                        (out_dir / "pro_tools_track_sheet.csv").write_text(
                            csv_fn(aaf_manifest), encoding="utf-8"
                        )
                    if edl_fn is not None:
                        e_sig = inspect.signature(edl_fn).parameters
                        if "bible" in e_sig:
                            e_kw = {"manifest": aaf_manifest} if "manifest" in e_sig else {}
                            edl_txt = edl_fn(targ_bible_obj, **e_kw)
                        else:
                            edl_txt = edl_fn(aaf_manifest)
                        (out_dir / "picture_lock_changelist.edl").write_text(edl_txt, encoding="utf-8")
                    if md_fn is not None:
                        (out_dir / "audio_turnover_spec.md").write_text(
                            md_fn(aaf_manifest), encoding="utf-8"
                        )
            except Exception as exc:
                print(f"Warning: audio recon generation skipped: {exc}", file=sys.stderr)
        if (out_dir / "archive_vault_manifest.json").is_file():
            try:
                from omni_director.tools.archive_vault import (
                    compile_archive_vault_manifest,
                    export_archive_vault_bundle,
                )
                if targ_bible_obj is None:
                    targ_bible_obj = load_bible_from_json(str(targ_path))
                av_profile = None
                try:
                    from omni_director.presets import get_domain_archive_vault_profile
                    av_profile = get_domain_archive_vault_profile(targ_bible_obj)
                except Exception:
                    av_profile = None
                fresh_vault_manifest = compile_archive_vault_manifest(
                    targ_bible_obj, output_dir=out_dir, domain_profile=av_profile
                )
                targ_bible_obj.master_archive_vault = fresh_vault_manifest
                export_archive_vault_bundle(targ_bible_obj, out_dir, manifest=fresh_vault_manifest)
            except Exception as exc:
                print(f"Warning: archive vault refresh skipped: {exc}", file=sys.stderr)
        telemetry_path = out_dir / "telemetry.json"
        if telemetry_path.is_file():
            from omni_director.telemetry import RuntimeTelemetry
            try:
                existing_tel = json.loads(telemetry_path.read_text(encoding="utf-8"))
                tel_obj = RuntimeTelemetry(**existing_tel) if isinstance(existing_tel, dict) else RuntimeTelemetry(project_title=diff_report.target_title)
            except Exception:
                tel_obj = RuntimeTelemetry(project_title=diff_report.target_title)
            tel_obj.write_manifest(out_dir)

    if args.json:
        print(diff_report.model_dump_json(indent=2))
    elif HAS_RICH:
        console = Console()
        print_banner()
        council_delta_str = (
            f"{diff_report.council_score_delta:+.2f}"
            if diff_report.council_score_delta is not None
            else "N/A"
        )
        console.print(
            Panel(
                f"• [bold]Baseline:[/bold] {diff_report.baseline_title} (`{diff_report.baseline_sha256[:16]}`)\n"
                f"• [bold]Target:[/bold] {diff_report.target_title} (`{diff_report.target_sha256[:16]}`)\n"
                f"• [bold]Total Changes:[/bold] {diff_report.total_changes} | "
                f"[bold]Scene Prompt Deltas:[/bold] {diff_report.scene_prompt_deltas_count}\n"
                f"• [bold]AICP Delta:[/bold] ${diff_report.aicp_budget_delta_usd:+,.2f} | "
                f"[bold]Compute Delta:[/bold] ${diff_report.render_compute_delta_usd:+,.4f} | "
                f"[bold]Council Delta:[/bold] {council_delta_str}",
                title="Bible Revision Diff Summary",
                border_style="cyan",
            )
        )
        table = Table(title="Revision Deltas", border_style="magenta")
        table.add_column("Section", style="bold cyan")
        table.add_column("Field", style="white")
        table.add_column("Type", style="yellow")
        table.add_column("Previous", style="dim")
        table.add_column("Current", style="green")
        table.add_column("Severity", style="bold")
        table.add_column("Owner", style="cyan")
        if diff_report.deltas:
            for d in diff_report.deltas:
                table.add_row(
                    d.section,
                    d.field_path,
                    d.change_type,
                    d.previous_value,
                    d.current_value,
                    d.impact_severity,
                    d.department_owner,
                )
        else:
            table.add_row("All", "*", "none", "identical", "identical", "low", "Direction")
        console.print(table)
    else:
        council_delta_str = (
            f"{diff_report.council_score_delta:+.2f}"
            if diff_report.council_score_delta is not None
            else "N/A"
        )
        print(f"Bible Revision Diff: {diff_report.baseline_title} -> {diff_report.target_title}")
        print(f"  Baseline SHA-256: {diff_report.baseline_sha256}")
        print(f"  Target SHA-256:   {diff_report.target_sha256}")
        print(f"  Total Changes:    {diff_report.total_changes}")
        print(f"  Scene Prompt Deltas: {diff_report.scene_prompt_deltas_count}")
        print(f"  AICP Budget Delta:   ${diff_report.aicp_budget_delta_usd:+,.2f}")
        print(f"  Compute Cost Delta:  ${diff_report.render_compute_delta_usd:+,.4f}")
        print(f"  Council Score Delta: {council_delta_str}")
        for d in diff_report.deltas:
            print(
                f"  - [{d.impact_severity.upper()}] {d.section} {d.field_path} ({d.change_type}): "
                f"{d.previous_value} -> {d.current_value} [{d.department_owner}]"
            )

    return 0


def main(argv: Optional[list[str]] = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)

    # Check for top-level version flag without hijacking subcommands or prompt text
    if args_list and args_list[0] in ("--version", "-v"):
        print(f"omni-movie-director {__version__}")
        return 0

    # Route subcommands
    if args_list and args_list[0] == "doctor":
        return handle_doctor(args_list[1:])
    if args_list and args_list[0] == "council":
        return handle_council(args_list[1:])
    if args_list and args_list[0] == "export":
        return handle_export(args_list[1:])
    if args_list and args_list[0] == "diff":
        return handle_diff(args_list[1:])
    if args_list and args_list[0] == "verify-bundle":
        positionals = [a for a in args_list[1:] if not a.startswith("-")]
        flags = [a for a in args_list[1:] if a.startswith("-")]
        verify_target = positionals[0] if positionals else "./output"
        return main(["--verify-bundle", verify_target] + flags)
    if "--doctor" in args_list:
        clean_args = [a for a in args_list if a != "--doctor"]
        return handle_doctor(clean_args)

    # Support 'omni run ...' as well as 'omni ...'
    if args_list and args_list[0] == "run":
        args_list = args_list[1:]

    parser = argparse.ArgumentParser(
        prog="omni-director",
        description="Autonomous ADK 2.0 multi-agent cinematic production suite for Gemini Omni.",
    )
    parser.add_argument(
        "--input",
        "-i",
        type=str,
        default=None,
        help="Path to input brief file (JSON/text) or inline creative brief string.",
    )
    parser.add_argument(
        "--preset",
        type=str,
        default=None,
        choices=list(PRESETS.keys()),
        help="Select a pre-compiled golden production bible preset.",
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default=None,
        help="Custom user logline or creative brief to direct.",
    )
    parser.add_argument(
        "--bible-file",
        "-b",
        type=str,
        default=None,
        help="Path to an existing MasterProductionBible JSON file to execute directly.",
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="hybrid",
        choices=["parallel", "extension", "hybrid", "montage", "continuous"],
        help="Storytelling mode: 'parallel', 'extension', or 'hybrid' (default: hybrid).",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        type=str,
        default="./output",
        help="Target output directory for the Dark-Room HTML and bundle JSON (default: ./output).",
    )
    parser.add_argument(
        "--render-video",
        action="store_true",
        default=False,
        help="Attempt live video generation via Gemini Omni (requires GOOGLE_API_KEY/GEMINI_API_KEY).",
    )
    parser.add_argument(
        "--dry-run",
        dest="dry_run",
        action="store_true",
        default=True,
        help="Run deterministic simulation mode without billable API requests (default: True).",
    )
    parser.add_argument(
        "--live",
        dest="dry_run",
        action="store_false",
        help="Run in live API mode with credentials.",
    )
    parser.add_argument(
        "--council",
        action="store_true",
        default=False,
        help="Execute Autonomous Product Council 4-persona audit during production wrap.",
    )
    parser.add_argument(
        "--council-strict",
        "--strict",
        dest="council_strict",
        action="store_true",
        default=False,
        help="Exit code 2 if council audit score < 88.0 or critical findings count > 0.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Emit JSON bundle and telemetry to stdout.",
    )
    parser.add_argument(
        "--list-presets",
        action="store_true",
        help="List all built-in golden presets and exit.",
    )
    parser.add_argument(
        "--doctor",
        action="store_true",
        help="Run system doctor diagnostics and exit.",
    )
    parser.add_argument(
        "--verify-bundle",
        type=str,
        default=None,
        help="Verify SHA-256 artifact checksums of an existing bundle directory",
    )
    parser.add_argument(
        "--export-nle",
        action="store_true",
        default=False,
        help="Export CMX 3600 EDL, FCPXML, CSV shot list, Markdown call sheet, and SRT/VTT subtitles into output-dir.",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=24,
        choices=[24, 25, 30, 48, 60],
        help="Frame rate for timecode calculations and NLE exports (default: 24).",
    )
    parser.add_argument(
        "--max-render-usd",
        type=float,
        default=None,
        help="Override maximum live-render compute budget ceiling in USD (overrides cfg.max_render_budget_usd).",
    )
    parser.add_argument(
        "--promote-take",
        action="append",
        default=[],
        help="Promote a specific take for a scene (repeatable or comma-separated SCENE:TAKE, e.g. 1:B or 1:SC01_T2).",
    )
    parser.add_argument(
        "--retry-scene",
        action="append",
        default=[],
        help="Scene index or comma-separated scene indices to retry during render orchestration (e.g. 2 or 1,3).",
    )
    parser.add_argument(
        "--apply-patch",
        type=str,
        default=None,
        help="Path to RevisionPatchOperationSpec JSON or revision_patch_bundle.patch.json to apply with rehydration.",
    )

    args = parser.parse_args(args_list)

    if args.verify_bundle:
        from omni_director.telemetry import verify_bundle_checksums
        is_valid, errors = verify_bundle_checksums(args.verify_bundle)
        if args.json:
            print(json.dumps({"verified": is_valid, "bundle_dir": args.verify_bundle, "errors": errors}, indent=2))
        elif is_valid:
            if HAS_RICH:
                Console().print(f"[bold green]✓ Bundle artifact verification passed: All SHA-256 checksums match in '{args.verify_bundle}'.[/bold green]")
            else:
                print(f"Bundle artifact verification passed: All SHA-256 checksums match in '{args.verify_bundle}'.")
        else:
            if HAS_RICH:
                console = Console()
                console.print(f"[bold red]✗ Bundle artifact verification failed for '{args.verify_bundle}':[/bold red]")
                for err in errors:
                    console.print(f"  • [yellow]{err}[/yellow]")
            else:
                print(f"Bundle artifact verification failed for '{args.verify_bundle}':", file=sys.stderr)
                for err in errors:
                    print(f"  - {err}", file=sys.stderr)
        return 0 if is_valid else 1

    if args.doctor:
        return handle_doctor(["--output-dir", args.output_dir] + (["--json"] if args.json else []))

    if args.list_presets:
        list_presets()
        return 0

    # Ingest Bible file if provided
    loaded_bible: Optional[MasterProductionBible] = None
    if args.bible_file:
        bible_p = Path(args.bible_file)
        if not bible_p.exists() or not bible_p.is_file():
            if HAS_RICH:
                Console().print(f"[bold red]Error: Bible file does not exist at '{args.bible_file}'[/bold red]")
            else:
                print(f"Error: Bible file does not exist at '{args.bible_file}'", file=sys.stderr)
            return 1
        try:
            loaded_bible = load_bible_from_json(args.bible_file)
        except ValidationError as val_err:
            if HAS_RICH:
                Console().print(f"[bold red]Validation Error in Bible JSON '{args.bible_file}':[/bold red]")
                for err in val_err.errors():
                    Console().print(f"  • [bold yellow]{'.'.join(str(loc) for loc in err['loc'])}[/bold yellow]: {err['msg']}")
            else:
                print(f"Validation Error in Bible JSON '{args.bible_file}': {val_err}", file=sys.stderr)
            return 1
        except Exception as exc:
            if HAS_RICH:
                Console().print(f"[bold red]Failed to load Bible JSON '{args.bible_file}':[/bold red] {exc}")
            else:
                print(f"Failed to load Bible JSON '{args.bible_file}': {exc}", file=sys.stderr)
            return 1

    # Resolve input from --input or --prompt
    raw_prompt = args.prompt
    if args.input:
        input_path = Path(args.input)
        if input_path.is_file():
            try:
                data = json.loads(input_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    raw_prompt = data.get("prompt") or data.get("logline") or data.get("brief") or str(data)
                else:
                    raw_prompt = str(data)
            except Exception:
                raw_prompt = input_path.read_text(encoding="utf-8").strip()
        else:
            raw_prompt = args.input

    if not loaded_bible and not args.preset and not raw_prompt:
        # Default to ikea-asmr if nothing specified
        args.preset = "ikea-asmr"

    continuous_mode = args.mode in ("extension", "continuous")

    if not args.json:
        print_banner()

    try:
        if args.max_render_usd is not None:
            run_config = cfg.model_copy(update={"max_render_budget_usd": float(args.max_render_usd)})
            pipeline = DirectorPipeline(config=run_config)
        else:
            pipeline = DirectorPipeline()

        if not args.json:
            if HAS_RICH:
                console = Console()
                if loaded_bible:
                    target_desc = f"Bible File: [bold cyan]{args.bible_file}[/bold cyan] ('{loaded_bible.project_title}')"
                elif args.preset:
                    target_desc = f"Preset: [bold green]{args.preset}[/bold green]"
                else:
                    target_desc = f"Prompt: '{raw_prompt}'"
                console.print(f"🎬 Initiating Director Pipeline ({target_desc})...")
                console.print(f"📁 Target Output: [bold cyan]{args.output_dir}[/bold cyan]")
                console.print(f"⚙️ Mode: [bold magenta]{args.mode}[/bold magenta] | Dry Run: [bold]{args.dry_run}[/bold] | Council: [bold]{args.council or args.council_strict}[/bold]\n")
            else:
                print(f"Initiating Director Pipeline for {loaded_bible.project_title if loaded_bible else (args.preset or raw_prompt)}...")

        try:
            promote_take_map = _parse_promote_take_args(args.promote_take)
            retry_scenes_list = _parse_retry_scene_args(args.retry_scene)
        except ValueError as parse_exc:
            print(f"Error: {parse_exc}", file=sys.stderr)
            return 1

        run_council = args.council or args.council_strict
        defer_council_until_after_nle = bool(args.export_nle and run_council)

        run_sig = inspect.signature(pipeline.run)
        has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in run_sig.parameters.values())
        extra_run_kwargs: Dict[str, Any] = {}
        if promote_take_map and ("promote_take" in run_sig.parameters or has_var_kw):
            normalized_promote_map: Dict[int, str] = {}
            for sc_idx, raw_take in promote_take_map.items():
                up_take = raw_take.strip().upper()
                shorthand = {
                    "A": f"SC{sc_idx:02d}_T1",
                    "B": f"SC{sc_idx:02d}_T2",
                    "C": f"SC{sc_idx:02d}_T3",
                    "T1": f"SC{sc_idx:02d}_T1",
                    "T2": f"SC{sc_idx:02d}_T2",
                    "T3": f"SC{sc_idx:02d}_T3",
                }
                normalized_promote_map[sc_idx] = shorthand.get(up_take, raw_take)
            extra_run_kwargs["promote_take"] = normalized_promote_map
        if retry_scenes_list:
            if "scene_filter" in run_sig.parameters:
                extra_run_kwargs["scene_filter"] = retry_scenes_list
            elif "retry_scene" in run_sig.parameters or has_var_kw:
                extra_run_kwargs["retry_scene"] = retry_scenes_list
            elif "retry_scenes" in run_sig.parameters:
                extra_run_kwargs["retry_scenes"] = retry_scenes_list

        if args.apply_patch and (loaded_bible is not None or (args.preset and not raw_prompt)):
            base_bible = loaded_bible if loaded_bible is not None else get_preset_bible(args.preset)
            loaded_bible, _ = _load_and_apply_patch_file(
                base_bible, args.apply_patch, err_stream=bool(args.json)
            )

        if loaded_bible:
            bundle = pipeline.run_from_bible(
                bible=loaded_bible,
                output_dir=args.output_dir,
                render_video=args.render_video,
                dry_run=args.dry_run,
                continuous_mode=continuous_mode,
                run_council=(False if defer_council_until_after_nle else run_council),
                **extra_run_kwargs,
            )
        else:
            bundle = pipeline.run(
                preset_name=args.preset,
                raw_prompt=raw_prompt,
                output_dir=args.output_dir,
                render_video=args.render_video,
                dry_run=args.dry_run,
                continuous_mode=continuous_mode,
                run_council=(False if (defer_council_until_after_nle or args.apply_patch) else run_council),
                **extra_run_kwargs,
            )
            if args.apply_patch:
                from omni_director.telemetry import RuntimeTelemetry
                from omni_director.tools.html_compiler import compile_storyboard_html
                from omni_director.tools.prompt_auditor import audit_omni_scene_prompt

                patched_bible, _ = _load_and_apply_patch_file(
                    bundle.bible, args.apply_patch, err_stream=bool(args.json)
                )
                bundle.bible = patched_bible
                bundle.audit_reports = [
                    audit_omni_scene_prompt(
                        sc,
                        regime=bundle.bible.creative_regime,
                        storytelling_mode=getattr(bundle.bible, "storytelling_mode", None),
                        bible=bundle.bible,
                    )
                    for sc in bundle.bible.scenes
                ]

                out_p_patch = Path(args.output_dir)
                html_out_dir = (
                    Path(bundle.storyboard_html_path).parent
                    if getattr(bundle, "storyboard_html_path", None)
                    else out_p_patch
                )
                compile_storyboard_html(bundle, html_out_dir)

                telemetry_obj = getattr(pipeline, "telemetry", None)
                if telemetry_obj is None:
                    telemetry_obj = RuntimeTelemetry(project_title=bundle.bible.project_title)

                if run_council and not defer_council_until_after_nle:
                    # Refresh manifest prior to council audit so patched storyboard_preview.html SHA-256 matches
                    telemetry_obj.write_manifest(out_p_patch)
                    orchestrator = ProductCouncilOrchestrator(config=pipeline.config)
                    with telemetry_obj.record_stage("product_council"):
                        council_rep = orchestrator.audit(bundle, output_dir=out_p_patch)
                    bundle.council_report = council_rep
                    (out_p_patch / "council_report.json").write_text(
                        json.dumps(council_rep.model_dump(), indent=2), encoding="utf-8"
                    )
                    (out_p_patch / "council_report.md").write_text(
                        orchestrator.generate_markdown_report(council_rep), encoding="utf-8"
                    )

                if (out_p_patch / "archive_vault_manifest.json").is_file():
                    try:
                        from omni_director.tools.archive_vault import (
                            compile_archive_vault_manifest,
                            export_archive_vault_bundle,
                        )
                        av_profile = None
                        try:
                            from omni_director.presets import get_domain_archive_vault_profile
                            av_profile = get_domain_archive_vault_profile(bundle.bible)
                        except Exception:
                            av_profile = None
                        fresh_vault_manifest = compile_archive_vault_manifest(
                            bundle.bible, output_dir=out_p_patch, domain_profile=av_profile
                        )
                        bundle.bible.master_archive_vault = fresh_vault_manifest
                        export_archive_vault_bundle(bundle.bible, out_p_patch, manifest=fresh_vault_manifest)
                    except Exception as av_exc:
                        logger.warning("Archive vault refresh skipped during --apply-patch finalization: %s", av_exc)

                bundle.telemetry = telemetry_obj.to_dict()
                bundle_json_p = (
                    Path(bundle.bundle_json_path)
                    if getattr(bundle, "bundle_json_path", None)
                    else (out_p_patch / "production_bundle.json")
                )
                bundle_json_p.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")
                telemetry_obj.write_manifest(out_p_patch)
                bundle.telemetry = telemetry_obj.to_dict()

        if promote_take_map and "promote_take" not in extra_run_kwargs:
            master_jobs = getattr(bundle.bible, "master_render_jobs", None)
            if master_jobs is not None:
                from omni_director.tools.render_orchestrator import promote_scene_take
                for sc_idx, raw_take in promote_take_map.items():
                    cand_take = raw_take
                    letter_map = {"A": f"SC{sc_idx:02d}_T1", "B": f"SC{sc_idx:02d}_T2", "C": f"SC{sc_idx:02d}_T3"}
                    if cand_take.upper() in letter_map:
                        cand_take = letter_map[cand_take.upper()]
                    try:
                        master_jobs = promote_scene_take(master_jobs, sc_idx, cand_take)
                    except ValueError:
                        pass
                bundle.bible.master_render_jobs = master_jobs

        if args.export_nle:
            from omni_director.tools.dialogue import compile_subtitles_srt, compile_subtitles_vtt
            from omni_director.tools.nle_export import export_all_nle_artifacts
            out_p = Path(args.output_dir)
            run_fps = getattr(args, "fps", 24)
            telemetry_obj = getattr(pipeline, "telemetry", None)
            if telemetry_obj is None:
                from omni_director.telemetry import RuntimeTelemetry
                telemetry_obj = RuntimeTelemetry(project_title=bundle.bible.project_title)
            export_all_nle_artifacts(
                bundle.bible,
                out_p,
                fps=run_fps,
                include_archive_vault=False,
                telemetry=telemetry_obj,
            )
            (out_p / "subtitles.srt").write_text(compile_subtitles_srt(bundle.bible, fps=run_fps), encoding="utf-8")
            (out_p / "subtitles.vtt").write_text(compile_subtitles_vtt(bundle.bible), encoding="utf-8")

            if defer_council_until_after_nle:
                # Refresh telemetry manifest before council audit so all NLE exports are SHA-256 verified
                telemetry_obj.write_manifest(out_p)
                orchestrator = ProductCouncilOrchestrator(config=pipeline.config)
                with telemetry_obj.record_stage("product_council"):
                    council_rep = orchestrator.audit(bundle, output_dir=out_p)
                bundle.council_report = council_rep
                council_json_path = out_p / "council_report.json"
                council_md_path = out_p / "council_report.md"
                if not council_json_path.is_file():
                    council_json_path.write_text(
                        json.dumps(council_rep.model_dump(), indent=2), encoding="utf-8"
                    )
                if not council_md_path.is_file():
                    council_md_path.write_text(
                        orchestrator.generate_markdown_report(council_rep), encoding="utf-8"
                    )

            bundle_json_file = (
                Path(bundle.bundle_json_path)
                if getattr(bundle, "bundle_json_path", None)
                else (out_p / "production_bundle.json")
            )

            try:
                from omni_director.tools.archive_vault import (
                    compile_archive_vault_manifest,
                    export_archive_vault_bundle,
                )
                av_profile = None
                try:
                    from omni_director.presets import get_domain_archive_vault_profile
                    av_profile = get_domain_archive_vault_profile(bundle.bible)
                except Exception as av_prof_exc:
                    logger.warning("Archive vault domain profile lookup skipped: %s", av_prof_exc)
                    av_profile = None
                fresh_vault_manifest = compile_archive_vault_manifest(
                    bundle.bible, output_dir=out_p, domain_profile=av_profile
                )
                bundle.bible.master_archive_vault = fresh_vault_manifest
                export_archive_vault_bundle(bundle.bible, out_p, manifest=fresh_vault_manifest)
            except Exception as av_exc:
                logger.warning("Archive vault refresh skipped during --export-nle finalization: %s", av_exc)

            bundle.telemetry = telemetry_obj.to_dict()
            bundle_json_file.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")
            telemetry_obj.write_manifest(out_p)
            bundle.telemetry = telemetry_obj.to_dict()

        if args.json:
            print(bundle.model_dump_json(indent=2))
        elif HAS_RICH:
            console = Console()
            council_status = "Not Requested"
            if bundle.council_report:
                council_status = f"{bundle.council_report.overall_score:.1f}/100.0 ({'PASS' if bundle.council_report.passed else 'FAIL'})"

            console.print(Panel(
                f"[bold green]✓ Production Completed Successfully![/bold green]\n\n"
                f"• [bold]Project:[/bold] {bundle.bible.project_title}\n"
                f"• [bold]Scenes:[/bold] {len(bundle.bible.scenes)} scenes compiled\n"
                f"• [bold]Dark-Room Cinema UI:[/bold] [underline cyan]{bundle.storyboard_html_path}[/underline cyan]\n"
                f"• [bold]Production Bundle JSON:[/bold] [underline cyan]{bundle.bundle_json_path}[/underline cyan]\n"
                f"• [bold]Product Council:[/bold] {council_status}\n"
                f"• [bold]Prompt Auditor:[/bold] {'[green]All 7 Checks Passed[/green]' if all(r.passed for r in bundle.audit_reports) else '[yellow]Warnings/Errors Present[/yellow]'}",
                title="Director Wrap",
                border_style="green",
            ))
            if bundle.council_report:
                print_council_table(bundle.council_report, console)
        else:
            print("\n✓ Production Completed Successfully!")
            print(f"Title: {bundle.bible.project_title}")
            print(f"HTML Preview: {bundle.storyboard_html_path}")
            print(f"Bundle JSON: {bundle.bundle_json_path}")
            if bundle.council_report:
                print(f"Product Council: {bundle.council_report.overall_score:.1f}/100.0 (Passed: {bundle.council_report.passed})")

        # Check council-strict
        if args.council_strict and bundle.council_report:
            if not bundle.council_report.passed or bundle.council_report.overall_score < 88.0 or bundle.council_report.critical_findings_count > 0:
                if HAS_RICH:
                    Console().print("[bold red]✗ Council Strict Check Failed: Score < 88.0 or Critical Findings present.[/bold red]")
                else:
                    print("Council Strict Check Failed: Score < 88.0 or Critical Findings present.", file=sys.stderr)
                return 2

        return 0

    except Exception as exc:
        if HAS_RICH:
            Console().print(f"[bold red]Pipeline Error:[/bold red] {exc}")
        else:
            print(f"Pipeline Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
