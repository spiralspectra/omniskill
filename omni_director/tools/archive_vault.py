"""RFC 8493 BagIt Archive Vault & Agency Delivery Packaging (PM-FEAT-040)."""

from __future__ import annotations

import hashlib
import mimetypes
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    ArchiveRetentionTierEnum,
    ArchiveVaultEntrySpec,
    DepartmentVaultSummarySpec,
    MasterArchiveVaultManifest,
    MasterProductionBible,
    VaultDepartmentEnum,
)
from omni_director.telemetry import (
    DISCOVERABLE_ARTIFACT_EXTENSIONS,
    KNOWN_PRODUCTION_ARTIFACTS,
    _has_symlink_within_root,
)


def _compute_retention_expiry_map() -> Dict[ArchiveRetentionTierEnum, str]:
    today_utc = datetime.now(timezone.utc).date()
    return {
        ArchiveRetentionTierEnum.AGENCY_90_DAY: (today_utc + timedelta(days=90)).isoformat(),
        ArchiveRetentionTierEnum.CAMPAIGN_2_YEAR: (today_utc + timedelta(days=730)).isoformat(),
        ArchiveRetentionTierEnum.STUDIO_LTO_PERPETUAL: "2099-12-31",
    }


_BAG_TAG_FILENAMES: frozenset[str] = frozenset({
    "bag-info.txt",
    "manifest-sha256.txt",
    "bagit.txt",
    "tagmanifest-sha256.txt",
    "telemetry.json",
    "telemetry_manifest.json",
    "archive_vault_manifest.json",
    "agency_delivery_readme.md",
})

# Exact filename -> BagIt VaultDepartmentEnum lookup covering all KNOWN_PRODUCTION_ARTIFACTS (checked before substring fallbacks).
EXACT_ARTIFACT_DEPARTMENT_MAP: Dict[str, VaultDepartmentEnum] = {
    # Core bundle & storyboard deliverables
    "production_bundle.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "production_bible.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "storyboard_preview.html": VaultDepartmentEnum.COLOR_VFX_HDR,
    "council_report.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "council_report.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    # PM-FEAT-001..004: NLE timelines, shot lists, call sheets, subtitles, CDL & audio stems
    "timeline.edl": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "sequence.fcpxml": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "shot_list.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "call_sheet.md": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "subtitles.srt": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "subtitles.vtt": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "production_grade.cdl": VaultDepartmentEnum.COLOR_VFX_HDR,
    "audio_stems_manifest.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    # PM-FEAT-007 & PM-FEAT-008: Optical lens & Virtual Production stage
    "lens_package.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "optical_lens_framing.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "virtual_production_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "unreal_dmx_patch.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "vp_stage_spec.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "ndisplay_stage_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "dmx_patch.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-009: MoCo kinematics
    "moco_track.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "moco_track.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "moco_camera.fbx": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "moco_camera_track.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "moco_waypoints.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "moco_trajectory.fbx": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-010: Studio lighting plot & gaffer call sheet
    "lighting_plot.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "studio_lighting_plot.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "gaffer_callsheet.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "gaffer_call_sheet.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-011: Depth of field & 1st AC focus puller cue sheet
    "dof_chart.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "depth_of_field_chart.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "optical_chart.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "focus_puller_cue_sheet.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "cue_sheet.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-012: DIT 3D LUT & cart manifest
    "production_look.cube": VaultDepartmentEnum.COLOR_VFX_HDR,
    "master_look.cube": VaultDepartmentEnum.COLOR_VFX_HDR,
    "dit_cart_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "dit_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-013: Spatial Audio & Binaural Soundfield
    "spatial_audio_adm.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "spatial_audio_adm_manifest.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "ambisonic_b_format.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "spatial_audio_ambisonic_channels.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "webaudio_spatial_config.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "spatial_webaudio_nodes.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "webaudio_spatial_panner.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    # PM-FEAT-014: Multi-Pass VFX Compositing
    "openexr_channels.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "openexr_channel_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "vfx_compositing_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "cryptomatte_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "nuke_composite.nk": VaultDepartmentEnum.COLOR_VFX_HDR,
    "nuke_composite_template.nk": VaultDepartmentEnum.COLOR_VFX_HDR,
    "nuke_comp_script.nk": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-015: HDR Broadcast Color Volume
    "hdr10_metadata.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "hlg_broadcast.xml": VaultDepartmentEnum.COLOR_VFX_HDR,
    "resolve_hdr_rcm.xml": VaultDepartmentEnum.COLOR_VFX_HDR,
    "hdr_master_report.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-016: 1st AD Stripboard & DOOD
    "movie_magic_schedule.xml": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "stripboard_schedule.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "dood_matrix.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "stripboard_summary.json": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    # PM-FEAT-017: Physical Film Stock Emulation
    "film_emulation_spec.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "film_stock_shader.dctl": VaultDepartmentEnum.COLOR_VFX_HDR,
    "film_emulation.dctl": VaultDepartmentEnum.COLOR_VFX_HDR,
    "film_stock.ale": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-018: Clapper Slate & ASC-MHL
    "slate_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "asc_mhl_manifest.xml": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "clapper_slate_log.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "sound_sync.ale": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-019: Aerial Drone Flight Paths
    "flight_path.kml": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "flight_waypoints.gpx": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "drone_flight_sheet.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "drone_flight_sheet.md": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "drone_flight_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-020: AICP Commercial Production Bid
    "aicp_bid_sheet.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "aicp_bid_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "production_budget_topsheet.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-021: Multi-Aspect Social Reframe & Cutdowns
    "reframe_crop_matrix.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "cutdown_30s.edl": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "cutdown_15s.edl": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "cutdown_06s.edl": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "reframe_9x16.fcpxml": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "delivery_reframe_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-022: Broadcast QC, PSE Flash-Safety & Rights Clearance
    "broadcast_qc_certificate.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "rights_clearance_matrix.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "broadcast_qc_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-023: 180-Degree Continuity Axis & Blocking Floorplan
    "continuity_log.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "blocking_floorplan.svg": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "continuity_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-024: Client Review Notes, Frame-Accurate Annotations & Signoff Gate
    "review_markers.edl": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "review_markers.fcpxml": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "review_notes_frameio.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "review_notes.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "client_signoff_report.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-025: C2PA Content Credentials, AI Disclosure & Talent Likeness Consent
    "c2pa_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "ai_disclosure_certificate.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "likeness_consent_ledger.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-026: On-Set Safety Risk Assessment, JSA Matrix & Safety Bulletin
    "safety_bulletin.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "safety_jsa_matrix.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "safety_risk_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-027: Multi-Language Localization, ADR Dubbing & Broadcast TTML Subtitles
    "localization_manifest.json": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "adr_cue_sheet.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "subtitles_localized.ttml": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    # PM-FEAT-028: Music Spotting Sheet, Sync Licensing & Split-Edit Audio Timing
    "spotting_manifest.json": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "spotting_cue_sheet.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "spotting_sheet.md": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "timeline_split_edits.edl": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    # PM-FEAT-029: S3D Parallax & Spatial Video
    "s3d_parallax_log.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "spatial_video_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-030: Audio Description & Accessibility
    "subtitles_ad.vtt": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "ad_script_cue_sheet.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "accessibility_ad_manifest.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    # PM-FEAT-031: Art Dept, Wardrobe & Prop Continuity
    "wardrobe_prop_bible.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "prop_continuity_matrix.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "art_dept_pull_list.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-032: AI Render Economics & Compute Take Budget
    "render_economics_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "take_variant_ledger.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "ai_compute_estimate.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-033: Motion Graphics, Kinetic Typography & Brand End-Card
    "motion_graphics_mogrt.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "broadcast_supers.ass": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "brand_endcard_spec.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-034: OpenTimelineIO (.otio) Multi-Track Assembly & Coherence
    "production_timeline.otio": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "coherence_matrix.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "coherence_readiness_report.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-035: Cloud Video Render Job Orchestration, Take QA & Rough Cut Assembly
    "render_job_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "take_qa_scorecard.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "rough_cut_assembly.sh": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    # PM-FEAT-036: Director Treatment Lookbook, Pitch Deck & Bible Revision Diff
    "director_treatment_lookbook.html": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "director_treatment_brief.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "pitch_treatment_manifest.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "bible_revision_diff.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "bible_revision_diff.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    # PM-FEAT-037: SMPTE IMF Supplemental Packaging & DCI Theatrical DCP Mastering
    "ASSETMAP.xml": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "PKL.xml": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "CPL_master.xml": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "imf_dcp_manifest.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "dcp_cpl_spec.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    # PM-FEAT-038: Voice Casting, Viseme Lip-Sync Timing & Automated Stem Sidechain Ducking
    "voice_casting_script.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "stem_ducking_automation.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "adr_viseme_timing.md": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    # PM-FEAT-039: Color Continuity Scopes, Shot-Match CDL Deltas & Finishing Scopes QC
    "color_continuity_scopes.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "shot_match_cdl_deltas.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "finishing_scopes_qc.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-040: BagIt RFC 8493 Archive Vault & Agency Delivery Package
    "archive_vault_manifest.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "bagit.txt": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "bag-info.txt": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "manifest-sha256.txt": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "agency_delivery_readme.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    # PM-FEAT-041: Location Tech Scout, Solar Windows & Power/Noise Compliance
    "location_scout_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "solar_shoot_windows.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "tech_scout_report.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-042: OpenUSD (.usda) Production Stage & Set Rigging Clearance
    "production_stage.usda": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "usd_stage_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "stage_rigging_report.md": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-043: VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Telemetry
    "vfx_matchmove_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "camera_track_solve.chan": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "lens_distortion_table.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "lens_grid_stmap_report.md": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-044: Prompt A/B Benchmark Harness, Attention Budget & Coherence Engine
    "prompt_ab_benchmark.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "prompt_variant_matrix.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "prompt_coherence_report.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-045: Dailies C2C, Script Supervisor Facing Pages & Daily Progress Report
    "dailies_c2c_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "camera_sound_report.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "script_supervisor_facing_pages.md": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "daily_progress_report.md": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    # PM-FEAT-046: Foley Cueing, DAW Track Sheet & International M&E Stem QC
    "foley_me_manifest.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "foley_cue_sheet.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "daw_track_sheet.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "me_international_qc_report.md": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    # PM-FEAT-047: Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance
    "rights_claims_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "legal_supers_clearance.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "music_talent_licensing_schedule.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "bla_clearcast_compliance_report.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-048: Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry
    "power_dmx_sustainability.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "dmx512_universe_patch.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "power_load_phase_schedule.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "green_production_carbon_audit.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-049: VFX Shot Turnover, Handle-Pull ALE & ShotGrid Vendor Bid
    "vfx_turnover_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "vfx_pull_list.ale": VaultDepartmentEnum.COLOR_VFX_HDR,
    "vfx_shotgrid_bids.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "vfx_turnover_brief.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-050: Production Insurance COI, Guild Fringe & Wrap Cost Variance
    "insurance_wrap_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "wrap_actuals_variance.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "guild_fringe_coi_checklist.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-051: Editorial Conform, VAST 4.2 Ad Tagging & Channel Trafficking
    "editorial_conform_manifest.json": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "vast_4_2_ad_tag.xml": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "conform_reconciliation_edl.edl": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "channel_trafficking_matrix.csv": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "editorial_conform_brief.md": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    # PM-FEAT-052: Brand Safety Scorecard & Revision Patch Engine
    "brand_revision_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "brand_safety_scorecard.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "revision_patch_audit.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "revision_patch_bundle.patch.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-053: Dynamic Creative Optimization (DCO) Matrix & Multi-SKU Variant Trafficking
    "dco_campaign_matrix.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "dco_trafficking_feed.csv": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "dco_variant_assembly.fcpxml": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "dco_campaign_brief.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    # PM-FEAT-054: Pro Tools AAF Audio Turnover & Picture-Lock Re-Conform Changelist
    "audio_aaf_turnover.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "pro_tools_track_sheet.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "picture_lock_changelist.edl": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "audio_turnover_spec.md": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    # PM-FEAT-055: Equipment Rental Package, Prep-House Checkout & Truck Pack Load Sheet
    "equipment_rental_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "camera_ge_rental_po.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "prep_house_checkout_checklist.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "truck_pack_load_sheet.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-056: Talent Casting, HMU Chair-Time Schedule & SAG-AFTRA Session Residuals
    "casting_hmu_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "sag_session_residual_ledger.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "hmu_continuity_bible.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "talent_call_times_schedule.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    # PM-FEAT-057: Temporal Identity Consistency, Cross-Shot Anchor Drift & Retake Triage
    "temporal_identity_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "cross_shot_identity_matrix.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "temporal_retake_triage.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "anchor_lineage_graph.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-058: Crew Payroll, Deal Memos, Turnaround Penalties & Walkie/IFB Comms
    "crew_payroll_comms_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "crew_deal_memos_overtime.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "walkie_ifb_channel_plan.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "crew_wrap_payroll_summary.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-059: Product Packshot Continuity, Dimensional SKU Scale & PBR Shader Lookdev
    "product_packshot_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "sku_dimensional_scale_matrix.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "pbr_shader_lookdev.mtl": VaultDepartmentEnum.COLOR_VFX_HDR,
    "packshot_qc_brief.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-060: Production Finance PO Encumbrance, Milestone Cashflow & Tax Incentive Rebate
    "production_finance_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "po_encumbrance_ledger.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "milestone_invoice_schedule.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "cashflow_ledger_qbo.iif": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "tax_incentive_rebate_report.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-061: Precision Stunt Choreography, Practical SFX Rigging Physics & OSHA/ANSI WLL Compliance
    "stunt_sfx_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "rigging_load_physics.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "sfx_cue_trigger_sheet.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "stunt_coordinator_tech_plan.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-062: Creative Attention, Visual Saliency & ABCD Hook-Retention Pre-Testing Engine
    "attention_saliency_manifest.json": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "saliency_fixation_heatmap.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "abcd_hook_scorecard.csv": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    "creative_attention_brief.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    # PM-FEAT-063: Multi-Layer Storyboard Decomposition, Alpha Matte Integrity & Z-Plane Parallax Engine
    "storyboard_layer_stack.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "layer_matte_inventory.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "storyboard_layered_plate.svg": VaultDepartmentEnum.COLOR_VFX_HDR,
    "layer_split_comp_brief.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-064: Post-Production Critical-Path (CPM) Finishing Schedule, Suite Bookings & Air-Date Engine
    "post_schedule_manifest.json": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "post_critical_path_gantt.csv": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "finishing_suite_bookings.ics": VaultDepartmentEnum.EDITORIAL_TIMELINES,
    "post_production_calendar.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    # PM-FEAT-065: Picture Car, Convoy Spacing & Insert Trailer Load Physics
    "picture_car_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "convoy_spacing_physics.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "insert_trailer_load_sheet.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "rolling_roadblock_itc.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-066: Volumetric Scanning, LiDAR Density & Photogrammetry Digital Doubles
    "volumetric_scan_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "point_cloud_density_matrix.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "cross_polarized_albedo.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    "digital_double_turnover.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-067: Underwater Cinematography, Hydrodynamic Attenuation & Marine Logistics
    "underwater_marine_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "hydrodynamic_light_absorption.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "diver_safety_roster.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "underwater_housing_spec.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-068: Meteorological Tracking, Solar Ephemeris & Atmospheric Magic-Hour Forecasting
    "meteorological_forecast_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "solar_ephemeris_tracking.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "atmospheric_effects_log.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "magic_hour_schedule.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-069: RF Spectrum Coordination, Wireless Intercom & Genlock Timecode Sync
    "rf_spectrum_manifest.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "rf_frequency_coordination.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "genlock_sync_topology.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "rf_coordination_brief.md": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    # PM-FEAT-070: Motion Capture Volume, Optical Tracking & Skeleton Retargeting
    "mocap_volume_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "skeleton_retarget_rig.bvh": VaultDepartmentEnum.COLOR_VFX_HDR,
    "mocap_marker_calibration.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "mocap_stage_tech_brief.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-071: High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety
    "high_speed_tabletop_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "phantom_ram_trigger_schedule.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "flicker_ballast_thermal_audit.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "tabletop_high_speed_brief.md": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-072: Video Village Signal Topology, 12G-SDI / SMPTE ST 2110 IP Routing & Monitor Calibration
    "video_village_signal_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "sdi_st2110_routing_matrix.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "monitor_calibration_ledger.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "dit_signal_topology_brief.md": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-073: Grip, Technocrane Boom Stability, Outrigger Ground Bearing & Stabilized Head Rigging
    "grip_crane_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "crane_boom_stability_physics.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "dolly_stabilizer_head_schedule.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "key_grip_crane_tech_brief.md": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-074: Set Construction Structural Load, Scenic Flat Ballast, NFPA 701 & Stage HVAC Thermal Safety
    "set_construction_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "scenic_platform_flat_loads.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "nfpa701_hvac_thermal_audit.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "construction_coordinator_brief.md": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    # PM-FEAT-075: Production Sound, Boom/Lav Directivity, Room Acoustics & BWF iXML
    "production_sound_manifest.json": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "boom_lav_acoustic_matrix.csv": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "bwf_ixml_sound_report.xml": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    "production_sound_mixer_brief.md": VaultDepartmentEnum.AUDIO_VOICE_MUSIC,
    # PM-FEAT-076: MPA TPN Content Security, Forensic Watermarking & Optical Sightline Audit
    "content_security_tpn_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "tpn_access_nda_seal_ledger.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "forensic_watermark_sightline_audit.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "mpa_tpn_security_brief.md": VaultDepartmentEnum.MASTERING_IMF_PITCH,
    # PM-FEAT-077: Set Medic & Occupational Physiology (WBGT, Wind Chill, NIOSH Noise & EMS Trauma)
    "set_medic_health_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "wbgt_noise_dosimetry_ledger.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "ems_trauma_response_plan.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "set_medic_emergency_brief.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-078: OpenColorIO OCIO v2.4 ACES 2.0 Pipeline, IDT Matrix & Gamut Compression
    "ocio_aces_pipeline_manifest.json": VaultDepartmentEnum.COLOR_VFX_HDR,
    "aces_pipeline_config.ocio": VaultDepartmentEnum.COLOR_VFX_HDR,
    "camera_spectral_metamerism_matrix.csv": VaultDepartmentEnum.COLOR_VFX_HDR,
    "ocio_color_pipeline_brief.md": VaultDepartmentEnum.COLOR_VFX_HDR,
    # PM-FEAT-079: Transportation, Basecamp Fleet Logistics, DOT HOS & Axle-Load Routing
    "transportation_fleet_manifest.json": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "basecamp_fleet_route.geojson": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "fleet_hos_axle_ledger.csv": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    "transportation_captain_brief.md": VaultDepartmentEnum.LEGAL_SAFETY_QC,
    # PM-FEAT-080: Camera Exposure, Sensor Photometry, SNR, Mattebox ND & Shutter-Angle Judder
    "camera_exposure_manifest.json": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "sensor_exposure_snr_ledger.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "mattebox_filter_pack_order.csv": VaultDepartmentEnum.CAMERA_OPTICS_VP,
    "dp_exposure_photometry_brief.md": VaultDepartmentEnum.CAMERA_OPTICS_VP,
}

_EXACT_ARTIFACT_DEPARTMENT_LOWER: Dict[str, VaultDepartmentEnum] = {
    k.lower(): v for k, v in EXACT_ARTIFACT_DEPARTMENT_MAP.items()
}


def classify_artifact_department(filename: Union[str, Path]) -> VaultDepartmentEnum:
    """Deterministically routes an artifact filename into one of the 6 BagIt vault departments."""
    name = Path(str(filename or "")).name.lower()
    if name in _EXACT_ARTIFACT_DEPARTMENT_LOWER:
        return _EXACT_ARTIFACT_DEPARTMENT_LOWER[name]

    if "invoice" in name:
        return VaultDepartmentEnum.LEGAL_SAFETY_QC

    if any(
        tok in name
        for tok in (
            "timeline", ".edl", ".fcpxml", ".otio", ".srt", ".vtt", ".ttml", ".ass",
            "shot_list", "call_sheet", "callsheet", "stripboard", "dood", "movie_magic",
            "spotting", "localization", "adr_cue", "subtitles", "rough_cut",
            "script_supervisor_facing_pages", "daily_progress_report",
            "editorial_conform_", "conform_", "picture_lock_", "talent_call_", "walkie_ifb_",
            "post_schedule_", "post_critical_path_", "finishing_suite_", ".ics",
        )
    ) and "gaffer" not in name:
        return VaultDepartmentEnum.EDITORIAL_TIMELINES

    if any(
        tok in name
        for tok in (
            "lens", "optical", "dof", "depth_of_field", "focus_puller", "cue_sheet",
            "moco", "virtual_production", "vp_stage", "ndisplay", "dmx", "lighting",
            "gaffer", "slate", "asc_mhl", "sound_sync", "flight_", "drone",
            "blocking", "continuity_log", "continuity_manifest", "s3d", "spatial_video",
            "reframe", "cutdown", ".fbx", ".kml", ".gpx",
            "production_stage.usda", "usd_stage_manifest", "stage_rigging_report",
            "usd_stage", "stage_rigging", ".usda",
            "camera_track_solve", ".chan", "vfx_matchmove",
            "dailies_c2c_manifest", "camera_sound_report",
            "power_dmx_sustainability", "dmx512_universe_patch", "power_load_phase_schedule",
            "equipment_rental_", "camera_ge_", "truck_pack_", "sku_dimensional_",
            "rigging_load_", "sfx_cue_", "insert_trailer_",
            "underwater_", "hydrodynamic_", "meteorological_",
            "solar_ephemeris_", "atmospheric_effects_",
            "genlock_", "mocap_marker_",
            "high_speed_tabletop", "phantom_ram_", "tabletop_high_speed",
            "video_village_", "sdi_st2110_", "dit_signal_topology",
            "grip_crane_", "dolly_stabilizer_", "key_grip_crane_", "construction_coordinator_",
            "camera_exposure_", "sensor_exposure_", "mattebox_filter_", "dp_exposure_",
        )
    ):
        if "ad_script" in name or "foley" in name:
            return VaultDepartmentEnum.AUDIO_VOICE_MUSIC
        if "underwater_housing_" in name:
            return VaultDepartmentEnum.LEGAL_SAFETY_QC
        return VaultDepartmentEnum.CAMERA_OPTICS_VP

    if any(
        tok in name
        for tok in (
            "audio", "spatial_audio", "ambisonic", "webaudio", "voice",
            "stem_ducking", "adr_viseme", "ad_script", "accessibility_ad", "bgm",
            "foley_me_manifest", "foley_cue_sheet", "foley", "daw_track_sheet",
            "me_international_qc_report",
            "audio_aaf_", "pro_tools_", "audio_turnover_",
            "rf_spectrum_", "rf_frequency_", "rf_coordination_",
            "production_sound_", "boom_lav_", "bwf_ixml_",
        )
    ) and "invoice" not in name:
        return VaultDepartmentEnum.AUDIO_VOICE_MUSIC

    if any(
        tok in name
        for tok in (
            "broadcast_qc", "rights_clearance", "c2pa", "ai_disclosure",
            "likeness_consent", "safety_", "jsa", "client_signoff", "review_",
            "aicp_bid", "production_budget", "wardrobe_prop", "prop_continuity",
            "art_dept", "coherence_",
            "location_scout_manifest", "solar_shoot_windows", "tech_scout_report",
            "location_scout", "prompt_ab", "prompt_variant", "prompt_coherence",
            "rights_claims", "legal_supers", "music_talent_licensing",
            "bla_clearcast", "green_production_carbon",
            "insurance_wrap_", "wrap_actuals_", "guild_fringe_",
            "brand_revision_", "brand_safety_", "revision_patch_",
            "prep_house_", "casting_hmu_", "sag_session_", "hmu_",
            "cross_shot_identity_", "temporal_retake_",
            "crew_payroll_", "crew_deal_memos_", "crew_wrap_",
            "production_finance_", "po_encumbrance_", "milestone_invoice_", "invoice",
            "cashflow_ledger_", "tax_incentive_",
            "stunt_sfx_", "stunt_coordinator_",
            "picture_car_", "convoy_spacing_", "rolling_roadblock_",
            "diver_safety_", "underwater_housing_", "magic_hour_",
            "flicker_ballast_",
            "crane_boom_", "set_construction_", "scenic_platform_", "nfpa701_",
            "content_security_", "tpn_access_", "forensic_watermark_",
            "set_medic_", "wbgt_noise_", "ems_trauma_",
            "transportation_fleet_", "basecamp_fleet_", "fleet_hos_", "transportation_captain_", ".geojson",
        )
    ):
        return VaultDepartmentEnum.LEGAL_SAFETY_QC

    if any(
        tok in name
        for tok in (
            "assetmap", "pkl", "cpl_", "imf_dcp", "dcp_cpl", "treatment",
            "bible_revision", "production_bundle", "production_bible",
            "archive_vault", "bag-info", "manifest-sha256", "agency_delivery",
            "council_report",
            "vast_", "channel_trafficking_", "dco_",
            "attention_saliency_", "abcd_hook_", "creative_attention_",
            "post_production_calendar", "mpa_tpn_",
        )
    ):
        return VaultDepartmentEnum.MASTERING_IMF_PITCH

    if any(
        tok in name
        for tok in (
            "cdl", "lut", ".cube", "dit_", "color", "scopes", "shot_match",
            "finishing_scopes", "hdr", "hlg_", "film_", ".dctl", "vfx",
            "openexr", "cryptomatte", "nuke", ".nk", ".svg", "storyboard_preview",
            "render_job", "take_qa", "render_economics", "take_variant",
            "ai_compute", "motion_graphics", "brand_endcard", "broadcast_supers",
            "vfx_pull_", "vfx_shotgrid_", "vfx_turnover_",
            "temporal_identity_", "anchor_lineage_",
            "product_packshot_", "pbr_shader_", "packshot_qc_",
            "saliency_fixation_",
            "storyboard_layer", "layer_matte_", "layer_split_",
            "volumetric_scan_", "point_cloud_", "cross_polarized_", "digital_double_",
            "mocap_", "skeleton_retarget_", ".bvh",
            "monitor_calibration_",
            "ocio_aces_", "aces_pipeline_", ".ocio", "camera_spectral_metamerism_", "ocio_color_pipeline_",
        )
    ):
        return VaultDepartmentEnum.COLOR_VFX_HDR

    return VaultDepartmentEnum.MASTERING_IMF_PITCH


def _guess_mime_type(filename: Union[str, Path]) -> str:
    raw_name = str(filename or "")
    name = raw_name.lower()
    if name.endswith(".patch.json"):
        return "application/json"
    ext = Path(raw_name).suffix.lower()
    custom = {
        ".json": "application/json",
        ".patch.json": "application/json",
        ".html": "text/html",
        ".svg": "image/svg+xml",
        ".md": "text/markdown",
        ".csv": "text/csv",
        ".xml": "application/xml",
        ".edl": "text/plain",
        ".fcpxml": "application/xml",
        ".otio": "application/json",
        ".cube": "text/plain",
        ".cdl": "application/xml",
        ".srt": "text/plain",
        ".vtt": "text/vtt",
        ".ttml": "application/ttml+xml",
        ".ass": "text/plain",
        ".txt": "text/plain",
        ".sh": "application/x-sh",
        ".usda": "text/plain",
        ".chan": "text/plain",
        ".ale": "text/plain",
        ".dctl": "text/plain",
        ".fbx": "application/octet-stream",
        ".nk": "text/plain",
        ".kml": "application/vnd.google-earth.kml+xml",
        ".gpx": "application/gpx+xml",
        ".mtl": "text/plain",
        ".iif": "text/tab-separated-values",
        ".ics": "text/calendar",
        ".bvh": "text/plain",
        ".ocio": "text/plain",
        ".geojson": "application/geo+json",
    }
    if ext in custom:
        return custom[ext]
    guessed, _ = mimetypes.guess_type(raw_name)
    return guessed or "application/octet-stream"


def _estimate_bytes(filename: str) -> int:
    digest = hashlib.sha256(filename.encode("utf-8")).digest()
    return 1536 + (int.from_bytes(digest[:2], "big") % 4096)


def _resolve_retention_tier(
    bible: MasterProductionBible, domain_profile: Optional[Dict[str, Any]]
) -> ArchiveRetentionTierEnum:
    if domain_profile and domain_profile.get("retention_tier"):
        raw = str(domain_profile["retention_tier"]).strip().lower()
        try:
            return ArchiveRetentionTierEnum(raw)
        except ValueError:
            pass
    return ArchiveRetentionTierEnum.STUDIO_LTO_PERPETUAL


def _resolve_rights_expiry(
    bible: MasterProductionBible, tier: ArchiveRetentionTierEnum
) -> str:
    c2pa = getattr(bible, "master_c2pa_provenance", None)
    if c2pa is not None:
        for rec in list(getattr(c2pa, "talent_consents", None) or []):
            exp = getattr(rec, "expiration_date", None)
            if exp:
                return str(exp)
    return _compute_retention_expiry_map().get(tier, "2099-12-31")


def compile_archive_vault_manifest(
    bible: MasterProductionBible,
    output_dir: Optional[Union[str, Path]] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterArchiveVaultManifest:
    """Compiles an RFC 8493 BagIt archive vault manifest across 6 department vaults (PM-FEAT-040)."""
    title = str(getattr(bible, "project_title", "Omni Production") or "Omni Production").strip()
    slug = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in title).strip("_") or "omni"
    tier = _resolve_retention_tier(bible, domain_profile)
    rights_expiry = _resolve_rights_expiry(bible, tier)

    catalog_names: List[str] = list(dict.fromkeys(KNOWN_PRODUCTION_ARTIFACTS))

    entries: List[ArchiveVaultEntrySpec] = []
    if output_dir is not None:
        out_path = Path(output_dir)
        base_dir = out_path.resolve()
        disk_files: List[Tuple[str, Path]] = []
        if out_path.is_dir():
            for p in sorted(out_path.rglob("*"), key=lambda item: item.relative_to(out_path).as_posix()):
                if _has_symlink_within_root(p, out_path):
                    continue
                try:
                    resolved = p.resolve()
                except OSError:
                    continue
                if not resolved.is_relative_to(base_dir):
                    continue
                if not resolved.is_file():
                    continue
                rel = p.relative_to(out_path).as_posix()
                rel_parts = Path(rel).parts
                if any(part.startswith(".") for part in rel_parts) or "bagit_payload" in rel_parts:
                    continue
                if p.name.lower() in _BAG_TAG_FILENAMES or ".tmp_" in p.name or p.name.endswith((".tmp", ".bak")):
                    continue
                if p.suffix.lower() in DISCOVERABLE_ARTIFACT_EXTENSIONS or rel in catalog_names:
                    disk_files.append((rel, resolved))

        seen_rel: set[str] = set()
        for rel, resolved_p in disk_files:
            if not resolved_p.is_relative_to(base_dir) or not resolved_p.is_file():
                continue
            seen_rel.add(rel)
            raw_bytes = resolved_p.read_bytes()
            entries.append(
                ArchiveVaultEntrySpec(
                    filename=rel,
                    vault_department=classify_artifact_department(rel),
                    sha256_digest=hashlib.sha256(raw_bytes).hexdigest(),
                    size_bytes=len(raw_bytes),
                    present_on_disk=True,
                    mime_type=_guess_mime_type(rel),
                )
            )
        for mandatory in ("production_bundle.json", "storyboard_preview.html"):
            if mandatory not in seen_rel:
                entries.append(
                    ArchiveVaultEntrySpec(
                        filename=mandatory,
                        vault_department=classify_artifact_department(mandatory),
                        sha256_digest=hashlib.sha256(f"{slug}:{mandatory}:missing".encode()).hexdigest(),
                        size_bytes=0,
                        present_on_disk=False,
                        mime_type=_guess_mime_type(mandatory),
                    )
                )
        verified_count = sum(1 for e in entries if e.present_on_disk)
        missing_count = sum(1 for e in entries if not e.present_on_disk)
        archive_ready = missing_count == 0 and verified_count > 0
    else:
        for fname in catalog_names:
            entries.append(
                ArchiveVaultEntrySpec(
                    filename=fname,
                    vault_department=classify_artifact_department(fname),
                    sha256_digest=hashlib.sha256(f"{slug}:{fname}".encode("utf-8")).hexdigest(),
                    size_bytes=_estimate_bytes(fname),
                    present_on_disk=False,
                    mime_type=_guess_mime_type(fname),
                )
            )
        verified_count = len(entries)
        missing_count = 0
        archive_ready = True

    dept_buckets: Dict[VaultDepartmentEnum, List[ArchiveVaultEntrySpec]] = {
        dept: [] for dept in VaultDepartmentEnum
    }
    for entry in entries:
        dept_buckets[entry.vault_department].append(entry)

    summaries: List[DepartmentVaultSummarySpec] = []
    for dept in VaultDepartmentEnum:
        bucket = dept_buckets[dept]
        v_cnt = sum(1 for e in bucket if (e.present_on_disk if output_dir is not None else True))
        summaries.append(
            DepartmentVaultSummarySpec(
                department=dept,
                folder_name=dept.value,
                artifact_count=len(bucket),
                verified_count=v_cnt,
                total_bytes=sum(e.size_bytes for e in bucket),
            )
        )

    total_bytes = sum(e.size_bytes for e in entries)
    total_count = len(entries)
    oxum = f"{total_bytes}.{total_count}"
    runtime_sec = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    footprint_gb = round(max(0.05, runtime_sec * 0.18 + total_bytes / (1024 ** 3)), 3)
    bag_hash = hashlib.sha256(f"{slug}:{oxum}:{tier.value}".encode("utf-8")).hexdigest()[:8]

    manifest = MasterArchiveVaultManifest(
        bag_id=f"bag-{bag_hash}",
        bagit_version="1.0",
        payload_oxum=oxum,
        retention_tier=tier,
        total_artifacts=total_count,
        verified_artifacts=verified_count,
        missing_artifacts=missing_count,
        total_payload_bytes=total_bytes,
        estimated_media_footprint_gb=footprint_gb,
        rights_expiry_iso=rights_expiry,
        vault_summaries=summaries,
        entries=entries,
        archive_ready=archive_ready,
        archive_token="",
    )
    manifest.archive_token = format_archive_vault_token(manifest, 1)
    return manifest


def synthesize_default_archive_vault_manifest(bible: MasterProductionBible) -> MasterArchiveVaultManifest:
    """Synthesizes default RFC 8493 BagIt archive vault manifest."""
    return compile_archive_vault_manifest(bible)


def format_archive_vault_token(manifest: MasterArchiveVaultManifest, scene_index: int = 1) -> str:
    """Formats the machine telemetry token for PM-FEAT-040 RFC 8493 BagIt archive vault."""
    tier_val = manifest.retention_tier.value if hasattr(manifest.retention_tier, "value") else str(manifest.retention_tier)
    ready_str = "true" if manifest.archive_ready else "false"
    return (
        f"[ARCHIVE-VAULT: bag={manifest.bag_id} | SC{scene_index:02d} | "
        f"tier={tier_val} | assets={manifest.total_artifacts} | "
        f"oxum={manifest.payload_oxum} | ready={ready_str}]"
    )


def export_archive_vault_json(manifest: MasterArchiveVaultManifest) -> str:
    """Serializes MasterArchiveVaultManifest to formatted JSON."""
    return manifest.model_dump_json(indent=2)


def export_bagit_txt() -> str:
    """Formats RFC 8493 Section 2.1.1 mandatory BagIt declaration file (bagit.txt)."""
    return "BagIt-Version: 1.0\nTag-File-Character-Encoding: UTF-8\n"


def export_bag_info_txt(
    manifest: MasterArchiveVaultManifest,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Formats RFC 8493 bag-info.txt metadata lines."""
    title = str(getattr(bible, "project_title", manifest.bag_id) or manifest.bag_id)
    tier_val = manifest.retention_tier.value if hasattr(manifest.retention_tier, "value") else str(manifest.retention_tier)
    size_kb = max(1, round(manifest.total_payload_bytes / 1024))
    bagging_date = datetime.now(timezone.utc).date().isoformat()
    lines = [
        "Bag-Software-Agent: Omni Movie Director Archive Vault Engine (RFC 8493)",
        "BagIt-Version: 1.0",
        "Tag-File-Character-Encoding: UTF-8",
        f"Bagging-Date: {bagging_date}",
        f"External-Identifier: {manifest.bag_id}",
        f"Internal-Sender-Description: {title}",
        f"Payload-Oxum: {manifest.payload_oxum}",
        f"Bag-Size: {size_kb} KB",
        f"Retention-Tier: {tier_val}",
        f"Rights-Expiry-ISO: {manifest.rights_expiry_iso}",
        f"Total-Artifacts: {manifest.total_artifacts}",
        f"Verified-Artifacts: {manifest.verified_artifacts}",
        f"Estimated-Mezzanine-Footprint-GB: {manifest.estimated_media_footprint_gb:.3f}",
    ]
    return "\n".join(lines) + "\n"


def export_manifest_sha256_txt(manifest: MasterArchiveVaultManifest) -> str:
    """Formats RFC 8493 manifest-sha256.txt checksum manifest lines."""
    lines: List[str] = []
    for entry in manifest.entries:
        dept_val = (
            entry.vault_department.value
            if hasattr(entry.vault_department, "value")
            else str(entry.vault_department)
        )
        lines.append(f"{entry.sha256_digest}  data/{dept_val}/{entry.filename}")
    return ("\n".join(lines) + "\n") if lines else ""


def export_agency_delivery_readme_md(
    manifest: MasterArchiveVaultManifest,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Exports an Agency Delivery & RFC 8493 BagIt Archive Handoff README."""
    title = str(getattr(bible, "project_title", manifest.bag_id) or manifest.bag_id)
    tier_val = manifest.retention_tier.value if hasattr(manifest.retention_tier, "value") else str(manifest.retention_tier)
    lines: List[str] = [
        f"# Agency Delivery & RFC 8493 BagIt Archive Vault — {title}",
        "",
        f"- **Bag ID**: `{manifest.bag_id}` (BagIt `{manifest.bagit_version}`)",
        f"- **Payload-Oxum**: `{manifest.payload_oxum}`",
        f"- **Retention Tier**: `{tier_val}` (Rights Expiry: `{manifest.rights_expiry_iso}`)",
        f"- **Artifacts**: `{manifest.verified_artifacts}/{manifest.total_artifacts}` verified (`missing={manifest.missing_artifacts}`)",
        f"- **Estimated Mezzanine Media Footprint**: `{manifest.estimated_media_footprint_gb:.3f} GB`",
        f"- **Archive Ready**: `{'READY' if manifest.archive_ready else 'INCOMPLETE'}`",
        "",
        "## Department Vault Hierarchy (`data/`)",
        "",
        "| Department Folder | Artifacts | Verified | Payload Bytes |",
        "|---|---:|---:|---:|",
    ]
    for summary in manifest.vault_summaries:
        lines.append(
            f"| `data/{summary.folder_name}/` | {summary.artifact_count} | "
            f"{summary.verified_count} | {summary.total_bytes} |"
        )
    lines.append("")
    return "\n".join(lines)


def _stage_bagit_payload_tree(
    out_path: Path,
    manifest: MasterArchiveVaultManifest,
    bible: Optional[MasterProductionBible] = None,
) -> Path:
    """Stages on-disk payload files into output_dir/bagit_payload/data/<dept>/<file> with RFC 8493 manifests."""
    base_out = out_path.resolve()
    bag_root = out_path / "bagit_payload"
    data_root = bag_root / "data"
    if bag_root.is_symlink():
        bag_root.unlink()
    elif bag_root.exists():
        shutil.rmtree(bag_root)
    data_root.mkdir(parents=True, exist_ok=True)
    resolved_bag_root = bag_root.resolve()
    resolved_data_root = data_root.resolve()

    staged_lines: List[str] = []
    staged_bytes = 0
    staged_count = 0

    for entry in manifest.entries:
        if not isinstance(entry.filename, str) or not entry.filename or not entry.filename.strip() or "\x00" in entry.filename:
            continue
        entry_rel = Path(entry.filename)
        stripped_rel = Path(entry.filename.strip())
        if (
            entry_rel.is_absolute()
            or stripped_rel.is_absolute()
            or ".." in entry_rel.parts
            or ".." in stripped_rel.parts
            or not entry_rel.parts
        ):
            continue

        raw_src = out_path / entry_rel
        if raw_src.is_symlink():
            continue
        has_symlink_parent = False
        cur_parent = raw_src.parent
        while cur_parent != out_path and cur_parent != cur_parent.parent:
            if cur_parent.is_symlink():
                has_symlink_parent = True
                break
            cur_parent = cur_parent.parent
        if has_symlink_parent:
            continue

        try:
            src_file = raw_src.resolve()
        except OSError:
            continue
        if not src_file.is_relative_to(base_out):
            continue
        if not src_file.is_file():
            continue

        dept_val = (
            entry.vault_department.value
            if hasattr(entry.vault_department, "value")
            else str(entry.vault_department)
        )
        dept_path = Path(dept_val)
        if not dept_val or not dept_val.strip() or dept_path.is_absolute() or ".." in dept_path.parts or not dept_path.parts:
            continue

        rel_payload = Path("data") / dept_path / entry_rel
        dst_file = bag_root / rel_payload
        if dst_file.is_symlink():
            continue
        try:
            resolved_dst = dst_file.resolve()
        except OSError:
            continue
        if (
            resolved_dst == resolved_bag_root
            or not resolved_dst.is_relative_to(resolved_bag_root)
            or not resolved_dst.is_relative_to(resolved_data_root)
            or src_file == resolved_dst
        ):
            continue

        dst_file.parent.mkdir(parents=True, exist_ok=True)
        if dst_file.is_symlink():
            continue
        try:
            resolved_dst_post = dst_file.resolve()
        except OSError:
            continue
        if (
            resolved_dst_post == resolved_bag_root
            or not resolved_dst_post.is_relative_to(resolved_bag_root)
            or not resolved_dst_post.is_relative_to(resolved_data_root)
            or src_file == resolved_dst_post
        ):
            continue
        shutil.copy2(src_file, dst_file)

        raw_bytes = dst_file.read_bytes()
        digest = hashlib.sha256(raw_bytes).hexdigest()
        staged_bytes += len(raw_bytes)
        staged_count += 1
        staged_lines.append(f"{digest}  {rel_payload.as_posix()}")

    staged_oxum = f"{staged_bytes}.{staged_count}"
    staged_manifest = manifest.model_copy(
        update={
            "payload_oxum": staged_oxum,
            "total_payload_bytes": staged_bytes,
            "total_artifacts": staged_count,
            "verified_artifacts": staged_count,
        }
    )

    bagit_file = bag_root / "bagit.txt"
    bag_info_file = bag_root / "bag-info.txt"
    manifest_file = bag_root / "manifest-sha256.txt"
    tagmanifest_file = bag_root / "tagmanifest-sha256.txt"

    bagit_file.write_text(export_bagit_txt(), encoding="utf-8")
    bag_info_file.write_text(export_bag_info_txt(staged_manifest, bible), encoding="utf-8")
    manifest_file.write_text(("\n".join(staged_lines) + "\n") if staged_lines else "", encoding="utf-8")

    tag_lines = []
    for tag_file in (bagit_file, bag_info_file, manifest_file):
        tag_digest = hashlib.sha256(tag_file.read_bytes()).hexdigest()
        tag_lines.append(f"{tag_digest}  {tag_file.name}")
    tagmanifest_file.write_text("\n".join(tag_lines) + "\n", encoding="utf-8")
    return bag_root


def export_archive_vault_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterArchiveVaultManifest] = None,
    stage_payload: bool = False,
) -> Dict[str, Path]:
    """Writes archive_vault_manifest.json, bagit.txt, bag-info.txt, manifest-sha256.txt, and agency_delivery_readme.md."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = manifest or getattr(bible, "master_archive_vault", None) or compile_archive_vault_manifest(
        bible, output_dir=out_path
    )

    json_path = out_path / "archive_vault_manifest.json"
    bagit_path = out_path / "bagit.txt"
    bag_info_path = out_path / "bag-info.txt"
    sha_path = out_path / "manifest-sha256.txt"
    readme_path = out_path / "agency_delivery_readme.md"

    json_path.write_text(export_archive_vault_json(resolved), encoding="utf-8")
    bagit_path.write_text(export_bagit_txt(), encoding="utf-8")
    bag_info_path.write_text(export_bag_info_txt(resolved, bible), encoding="utf-8")
    sha_path.write_text(export_manifest_sha256_txt(resolved), encoding="utf-8")
    readme_path.write_text(export_agency_delivery_readme_md(resolved, bible), encoding="utf-8")

    if stage_payload:
        _stage_bagit_payload_tree(out_path, resolved, bible)

    return {
        "archive_vault_manifest_json": json_path,
        "bagit_txt": bagit_path,
        "bag_info_txt": bag_info_path,
        "manifest_sha256_txt": sha_path,
        "agency_delivery_readme_md": readme_path,
    }


__all__ = [
    "EXACT_ARTIFACT_DEPARTMENT_MAP",
    "classify_artifact_department",
    "compile_archive_vault_manifest",
    "synthesize_default_archive_vault_manifest",
    "format_archive_vault_token",
    "export_archive_vault_json",
    "export_bagit_txt",
    "export_bag_info_txt",
    "export_manifest_sha256_txt",
    "export_agency_delivery_readme_md",
    "export_archive_vault_bundle",
]
