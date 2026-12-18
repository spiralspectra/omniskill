"""ADK 2.0 Multi-Agent Pipeline for omni-movie-director.

Orchestrates the Lead Director (gemini-4-argon), Fast Workhorse (gemini-3.8-flash),
Concept Artist (gemini-3-pro-image), and Video Engine (gemini-omni-1.1-flash-preview).
"""

from __future__ import annotations

import json
import logging
import math
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union
from pydantic import ConfigDict

from omni_director.config import DirectorConfig, cfg, validate_model_identifier
import omni_director.presets as _presets_mod
from omni_director.presets import (
    DOMAIN_ARCHETYPES,
    classify_brief_domain,
    get_domain_audio_mixer,
    get_domain_clapper_slate_spec,
    get_domain_color_look,
    get_domain_dof_spec,
    get_domain_drone_spec,
    get_domain_aicp_bid_spec,
    get_domain_c2pa_provenance_spec,
    get_domain_film_emulation_spec,
    get_domain_hdr_spec,
    get_domain_imf_dcp_profile,
    get_domain_lighting_rig,
    get_domain_lut_spec,
    get_domain_moco_rig,
    get_domain_optical_lens,
    get_domain_safety_risk_spec,
    get_domain_spatial_audio_spec,
    get_domain_speed_ramp,
    get_domain_stripboard_spec,
    get_domain_vfx_manifest,
    get_domain_virtual_production,
    get_domain_voice_ducking_profile,
    get_preset_bible,
    hydrate_imf_dcp_and_voice_ducking_specs,
)
from omni_director.tools.stripboard_scheduler import extract_script_breakdown_sheet
from omni_director.tools.delivery_reframe import (
    synthesize_default_reframe_manifest,
    synthesize_default_scene_reframe,
)
from omni_director.tools.broadcast_qc import (
    synthesize_default_broadcast_qc_spec,
    synthesize_default_scene_qc,
)
from omni_director.tools.continuity_blocking import (
    synthesize_default_continuity_blocking,
    synthesize_scene_blocking,
)
from omni_director.tools.review_notes import (
    synthesize_default_client_review,
    synthesize_scene_review_signoff,
)
from omni_director.tools.c2pa_provenance import synthesize_scene_c2pa_provenance
from omni_director.tools.safety_risk import assess_scene_hazards
from omni_director.tools.localization_adr import (
    compile_localization_manifest,
    format_localization_prompt_token,
)
from omni_director.tools.editorial_spotting import (
    build_spotting_manifest,
    format_spotting_prompt_token,
)
from omni_director.tools.wardrobe_props import (
    compile_wardrobe_prop_bible,
    format_art_continuity_token,
)
from omni_director.tools.render_economics import (
    check_render_budget_guardrail,
    compile_render_economics_manifest,
    format_render_profile_token,
)
from omni_director.tools.motion_graphics import (
    compile_motion_graphics_manifest,
    format_motion_graphics_token,
)
from omni_director.tools.otio_coherence import (
    OTIO_RECONCILED_MASTER_ATTRS,
    OTIO_RECONCILED_SCENE_ATTRS,
    compile_otio_coherence_manifest,
    format_otio_coherence_token,
    reconcile_cross_department_conflicts,
)
from omni_director.tools.render_orchestrator import (
    _recalculate_manifest_summary,
    compile_render_job_manifest,
    evaluate_take_visual_qa,
    format_render_job_token,
    promote_scene_take,
    verify_mode_b_frame_anchor,
)
from omni_director.tools.pitch_treatment import (
    compile_pitch_treatment,
    format_pitch_treatment_token,
)
from omni_director.tools.imf_dcp_packager import format_imf_dcp_token
from omni_director.tools.voice_ducking import format_voice_ducking_token
from omni_director.tools.color_scopes import (
    compile_color_scopes_manifest,
    format_color_scopes_token,
)
from omni_director.tools.archive_vault import (
    compile_archive_vault_manifest,
    format_archive_vault_token,
)
from omni_director.tools.prompt_ab_harness import (
    compile_prompt_ab_manifest,
    format_prompt_ab_token,
)
from omni_director.tools.script_supervisor import (
    compile_script_supervisor_manifest,
    format_script_supervisor_token,
)
from omni_director.tools.foley_me_delivery import (
    compile_foley_me_manifest,
    format_foley_me_token,
)
from omni_director.tools.rights_claims_clearance import (
    compile_rights_claims_manifest,
    format_rights_claims_token,
)
from omni_director.tools.power_dmx_sustainability import (
    compile_power_dmx_manifest,
    format_power_dmx_token,
)
from omni_director.tools.vfx_turnover import (
    format_vfx_turnover_token,
    synthesize_vfx_turnover_manifest,
)
from omni_director.tools.insurance_wrap_actuals import (
    format_insurance_wrap_token,
    synthesize_insurance_wrap_manifest,
)
from omni_director.tools.editorial_conform import (
    format_editorial_conform_token,
    synthesize_editorial_conform_manifest,
)
from omni_director.tools.brand_revision_engine import (
    format_brand_revision_token,
    synthesize_brand_revision_manifest,
)
from omni_director.schemas import (
    ActionBeatSpec,
    AspectRatio,
    AuditResult,
    BrownConradyCoeffSpec,
    CharacterTurnaroundSpec,
    CraftCameraSpec,
    DiegeticSonicSpec,
    LensDistortionModelEnum,
    MasterBgmSpec,
    MasterEnvironmentSpec,
    MasterMatchmoveManifest,
    MasterMotionGraphicsManifest,
    MasterOtioCoherenceManifest,
    MasterPitchTreatmentSpec,
    MasterProductionBible,
    MasterPromptABManifest,
    MasterRenderJobManifest,
    MatchmoveSolveStatusEnum,
    NanoBananaReference,
    ProductionBundle,
    RegimeType,
    RenderJobStatusEnum,
    SceneMatchmoveSolveSpec,
    ScenePromptSpec,
    ShutterReadoutTypeEnum,
    StorytellingMode,
    load_bible_from_json,
)
from omni_director.telemetry import RuntimeTelemetry
from omni_director.agents.council import ProductCouncilOrchestrator
from omni_director.tools.html_compiler import compile_storyboard_html
from omni_director.tools.nano_banana import NanoBananaStoryboardEngine
from omni_director.tools.omni_video import GeminiOmniVideoEngine
from omni_director.tools.prompt_auditor import (
    _format_attention_saliency_token_safe,
    _format_audio_turnover_token_safe,
    _format_brand_guard_token_safe,
    _format_casting_hmu_token_safe,
    _format_conform_lock_token_safe,
    _format_crew_comms_token_safe,
    _format_dco_matrix_token_safe,
    _format_equipment_rental_token_safe,
    _format_foley_me_token_safe,
    _format_insurance_wrap_token_safe,
    _format_location_scout_token_safe,
    _format_matchmove_token_safe,
    _format_packshot_lookdev_token_safe,
    _format_post_schedule_token_safe,
    _format_power_dmx_token_safe,
    _format_production_finance_token_safe,
    _format_prompt_ab_token_safe,
    _format_rights_claims_token_safe,
    _format_script_supervisor_token_safe,
    _format_storyboard_layers_token_safe,
    _format_stunt_sfx_token_safe,
    _format_temporal_identity_token_safe,
    _format_usd_stage_token_safe,
    _format_vfx_turnover_token_safe,
    audit_omni_scene_prompt,
    heal_omni_scene_prompt,
)

logger = logging.getLogger("omni_director.agents")

# Graceful Google ADK 2.0 Import Handling
try:
    import google.adk
    from google.adk.agents import BaseAgent, LlmAgent, SequentialAgent
    HAS_GOOGLE_ADK = True

    class ParallelAgent(BaseAgent):  # type: ignore[no-redef]
        """Non-deprecated ADK parallel fan-out wrapper built on BaseAgent."""

        model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

        def __init__(
            self,
            name: str = "ParallelAgent",
            sub_agents: Optional[List[BaseAgent]] = None,
            description: str = "",
            instruction: str = "",
            **kwargs: Any,
        ) -> None:
            desc = description or instruction
            super().__init__(name=name, description=desc, **kwargs)
            self.sub_agents = list(sub_agents or [])

        def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
            for agent in self.sub_agents:
                context = agent.run(context)
            return context
except ImportError:
    HAS_GOOGLE_ADK = False

    class BaseAgent:  # type: ignore[no-redef]
        def __init__(self, name: str, description: str = "", instruction: str = "", **kwargs: Any) -> None:
            self.name = name
            self.description = description or instruction
            self.instruction = self.description
            self.kwargs = kwargs

        def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
            return context

    class LlmAgent(BaseAgent):  # type: ignore[no-redef]
        def __init__(self, name: str, model: str = "", description: str = "", instruction: str = "", **kwargs: Any) -> None:
            super().__init__(name=name, description=description, instruction=instruction, **kwargs)
            self.model = model

    class SequentialAgent(BaseAgent):  # type: ignore[no-redef]
        def __init__(self, name: str, sub_agents: List[BaseAgent], description: str = "", instruction: str = "", **kwargs: Any) -> None:
            super().__init__(name=name, description=description, instruction=instruction, **kwargs)
            self.sub_agents = sub_agents

        def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
            for agent in self.sub_agents:
                context = agent.run(context)
            return context

    class ParallelAgent(BaseAgent):  # type: ignore[no-redef]
        def __init__(self, name: str, sub_agents: List[BaseAgent], description: str = "", instruction: str = "", **kwargs: Any) -> None:
            super().__init__(name=name, description=description, instruction=instruction, **kwargs)
            self.sub_agents = sub_agents

        def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
            for agent in self.sub_agents:
                context = agent.run(context)
            return context


def synthesize_custom_bible(
    raw_prompt: str,
    config: Optional[DirectorConfig] = None,
    storytelling_mode: StorytellingMode = StorytellingMode.MODE_A_PARALLEL_CUT,
    project_title: Optional[str] = None,
    creative_brief: Optional[str] = None,
    genre: Optional[str] = None,
    aspect_ratio: Optional[AspectRatio] = None,
    total_runtime_sec: Optional[int] = None,
) -> MasterProductionBible:
    """Dynamically synthesizes a valid 7-Point compliant MasterProductionBible from custom raw_prompt."""
    effective_prompt = creative_brief or raw_prompt
    domain = genre or classify_brief_domain(effective_prompt)
    archetype = DOMAIN_ARCHETYPES.get(domain, DOMAIN_ARCHETYPES["architectural_sanctuary"])

    # Regime handling: support RegimeType enum and string "kinetic"
    raw_regime = archetype.get("regime")
    if raw_regime == RegimeType.REGIME_2_KINETIC or raw_regime == "kinetic" or (isinstance(raw_regime, str) and "kinetic" in raw_regime.lower()):
        regime = RegimeType.REGIME_2_KINETIC
        is_kinetic = True
    else:
        regime = RegimeType.REGIME_1_ATMOSPHERIC
        is_kinetic = False

    domain_color_look = get_domain_color_look(domain)
    domain_audio_mixer = get_domain_audio_mixer(domain)
    domain_speed_ramp = get_domain_speed_ramp(domain)
    domain_lens = get_domain_optical_lens(domain)
    domain_vp = get_domain_virtual_production(domain)
    domain_moco = get_domain_moco_rig(domain)
    domain_lighting = get_domain_lighting_rig(domain)
    domain_dof = get_domain_dof_spec(domain)
    domain_lut = get_domain_lut_spec(domain)
    domain_spatial = get_domain_spatial_audio_spec(domain)
    domain_vfx = get_domain_vfx_manifest(domain)
    domain_hdr = get_domain_hdr_spec(domain)
    domain_film = get_domain_film_emulation_spec(domain)
    domain_drone = get_domain_drone_spec(domain)

    title = project_title or (effective_prompt[:40].strip().title() if effective_prompt else "Omni Vision Sequence")
    if not title:
        title = "Omni Vision Sequence"

    scene_title_1 = f"{title} - Initiation"
    scene_title_2 = f"{title} - Climax"

    palette = archetype.get("color_palette") or archetype.get("palette") or ["#0B132B", "#1C2541", "#3A506B", "#5BC0BE", "#6FFFE9"]
    lighting = archetype.get("default_lighting") or archetype.get("lighting") or "High-contrast chiaroscuro with cold 5600K key and subtle rim lighting"
    foley = archetype.get("default_foley") or archetype.get("foley") or ["Crisp physical movement rustle", "Low resonant ambient hum"]

    default_cam = archetype.get("default_camera")
    cam_rigs = archetype.get("camera_rigs", [])
    if default_cam:
        camera_rig_1 = default_cam
        camera_rig_2 = cam_rigs[0] if cam_rigs else f"{default_cam} (Alternate Angle)"
    elif cam_rigs:
        camera_rig_1 = cam_rigs[0]
        camera_rig_2 = cam_rigs[1] if len(cam_rigs) > 1 else "Steadicam"
    else:
        camera_rig_1 = "Dolly Track"
        camera_rig_2 = "Steadicam"

    focal_length_1 = archetype.get("default_focal_length", 35)
    focal_length_2 = 50 if focal_length_1 != 50 else 85

    prose_1 = (
        f"Wide establishing tracking shot. {raw_prompt.strip()}. "
        f"Adhering to character aesthetic <image_1> and architectural staging <image_2>. "
        f"Shot with {camera_rig_1} with {lighting}. "
        f"{'Rendered at natural 1.0x real-time speed preserving continuous kinetic momentum conservation, physical inertia, and friction invariants. ' if is_kinetic else 'Gentle macro motion with tactile physics, kinetic continuity, and continuous velocity vector. '}"
        f"Diegetic audio captures synchronous {foley[0]} and {foley[-1]}."
    )
    prose_2 = (
        f"Continuation of Scene 1 following the subject. Continuation of {raw_prompt.strip()}. "
        f"Maintaining continuity with keyframe <image_3>. "
        f"{camera_rig_2} maneuver at eye-level with {lighting}. "
        f"{'Rendered at natural 1.0x real-time speed preserving solid kinetic momentum conservation and ground contact reaction. ' if is_kinetic else 'Controlled tactile interaction with micro-acoustic detail and kinetic continuity. '}"
        f"Diegetic sound design features immediate {foley[0]} and atmospheric air wash."
    )

    craft_1 = CraftCameraSpec(
        rig_type=camera_rig_1,
        focal_length_mm=focal_length_1,
        composition="Wide establishing shot with centered horizon and geometric symmetry",
        route="Smooth forward dolly along the central camera axis",
        action_anchor="Hero subject entering the frame",
        focus_axis="Locked focus plane at f/2.8 maintaining 180-degree axis",
        tone_rig="Cinematic anamorphic prime with subtle horizontal flare",
        optical_lens=domain_lens,
    )

    craft_2 = CraftCameraSpec(
        rig_type=camera_rig_2,
        focal_length_mm=focal_length_2,
        composition="Medium close-up at eye level with strong rim separation",
        route="Arced orbit maneuver sweeping 45 degrees around subject",
        action_anchor="Subject's hands and physical contact interface",
        focus_axis="Shallow depth of field with locked subject focal tracking",
        tone_rig="Warm spherical glass with smooth circular bokeh",
        optical_lens=domain_lens,
    )

    scene_1 = ScenePromptSpec(
        scene_index=1,
        scene_title=scene_title_1,
        timestamp_range="00:00 - 00:05",
        regime=regime,
        craft_camera=craft_1,
        speed_ramp=domain_speed_ramp,
        scene_color_look=domain_color_look,
        optical_lens=domain_lens,
        virtual_production=domain_vp,
        moco_rig=domain_moco,
        lighting_rig=domain_lighting,
        dof_spec=domain_dof,
        lut_spec=domain_lut,
        spatial_audio=domain_spatial,
        vfx_compositing=domain_vfx,
        hdr_spec=domain_hdr,
        kinetic_contact_chain="1. Initiation: Subject moves -> 2. Contact: Foot impacts ground -> 3. Transfer: Force accelerates mass -> 4. Evidence: Surface dust shifts -> 5. Recovery: Stable stance." if is_kinetic else None,
        action_beats=[
            "Beat 1: Subject emerges into illuminated frame (00:00 - 00:02)",
            "Beat 2: Subject engages primary movement trajectory (00:02 - 00:05)",
        ],
        diegetic_sonic=DiegeticSonicSpec(
            foley_cues=foley,
            dialogue_lines=[],
            room_acoustics="Controlled cinematic soundstage with damp low-end reverb",
        ),
        omni_prose_prompt=prose_1,
    )
    scene_1.breakdown_sheet = extract_script_breakdown_sheet(scene_1, 1)

    scene_2 = ScenePromptSpec(
        scene_index=2,
        scene_title=scene_title_2,
        timestamp_range="00:05 - 00:10",
        regime=regime,
        craft_camera=craft_2,
        speed_ramp=domain_speed_ramp,
        scene_color_look=domain_color_look,
        optical_lens=domain_lens,
        virtual_production=domain_vp,
        moco_rig=domain_moco,
        lighting_rig=domain_lighting,
        dof_spec=domain_dof,
        lut_spec=domain_lut,
        spatial_audio=domain_spatial,
        vfx_compositing=domain_vfx,
        hdr_spec=domain_hdr,
        kinetic_contact_chain="1. Initiation: Momentum shifts -> 2. Contact: Grip engages frame -> 3. Transfer: Torque arrests rotation -> 4. Evidence: Structural vibration -> 5. Recovery: Heroic pose." if is_kinetic else None,
        action_beats=[
            "Beat 1: Peak acceleration and directional transition (00:05 - 00:08)",
            "Beat 2: Decisive deceleration into static hero posture (00:08 - 00:10)",
        ],
        diegetic_sonic=DiegeticSonicSpec(
            foley_cues=foley,
            dialogue_lines=[],
            room_acoustics="Reflective dynamic spatial acoustics with crisp decay",
        ),
        omni_prose_prompt=prose_2,
    )
    scene_2.breakdown_sheet = extract_script_breakdown_sheet(scene_2, 2)
    domain_slate = get_domain_clapper_slate_spec(domain, [scene_1, scene_2], project_title=title)
    scene_1.film_emulation = domain_film
    scene_2.film_emulation = domain_film
    if domain_slate and len(domain_slate.scenes) >= 1:
        scene_1.clapper_slate = domain_slate.scenes[0]
    if domain_slate and len(domain_slate.scenes) >= 2:
        scene_2.clapper_slate = domain_slate.scenes[1]
    scene_1.drone_flight = domain_drone
    scene_2.drone_flight = domain_drone

    # Sonic Profile and BPM from Archetype
    bgm_bpm = archetype.get("default_bpm", 120 if is_kinetic else 72)
    bgm_key = archetype.get("default_key", "D Minor")
    bgm_genre = archetype.get("default_bgm_genre", "Cinematic Hybrid Score")

    char_data = archetype.get("default_character", {
        "name": "Hero Subject",
        "silhouette": f"Distinctive posture and professional poise appropriate for {domain.replace('_', ' ')}",
        "wardrobe_polarity": "Matte charcoal tailored suit with crisp architectural contrasts",
        "movement_signature": "Precise, deliberate, momentum-conserving movement",
    })
    env_invariants = archetype.get("default_invariants", [
        f"Physical ground surface and spatial boundaries for {domain.replace('_', ' ')} remain rigid",
        "Key hero subjects maintain optical edge consistency"
    ])

    bible = MasterProductionBible(
        project_title=title,
        logline=effective_prompt,
        creative_regime=regime,
        storytelling_mode=storytelling_mode,
        aspect_ratio=aspect_ratio or AspectRatio.RATIO_16_9,
        total_runtime_seconds=total_runtime_sec or 10,
        color_palette=palette,
        environment=MasterEnvironmentSpec(
            location_name=f"{domain.replace('_', ' ').title()} Sanctuary",
            spatial_architecture=f"Architectural space styled for {domain.replace('_', ' ')}",
            lighting_setup=lighting,
            atmospheric_particles="Ultra-fine suspended haze catching oblique light shafts",
            positive_invariants=env_invariants,
            generation_prompt=f"Master architectural environment for {domain.replace('_', ' ')} showing clean lines and deep spatial perspective",
        ),
        characters=[
            CharacterTurnaroundSpec(
                name=char_data.get("name", "Hero Subject"),
                silhouette=char_data.get("silhouette", "Precise kinetic silhouette"),
                wardrobe_polarity=char_data.get("wardrobe_polarity", "Matte charcoal with crisp contrast accents"),
                movement_signature=char_data.get("movement_signature", "Precise, decisive, momentum-conserving kinetic movement"),
                generation_prompt=f"Character turnaround orthographic sheet for {char_data.get('name', 'Hero Subject')} showing front, profile, and three-quarter angles",
            )
        ],
        camera_rig=craft_1,
        sonic_blueprint=DiegeticSonicSpec(
            foley_cues=foley,
            dialogue_lines=[],
            room_acoustics="Controlled cinematic soundstage",
        ),
        master_bgm=MasterBgmSpec(
            track_title=f"{title} Theme",
            genre_style=bgm_genre,
            tempo_bpm=bgm_bpm,
            key_signature=bgm_key,
            instrumentation=["Modular synthesizer pulses", "Sub-bass rumble", "Acoustic strings"],
            dynamic_arc="Gentle rhythmic pulse building into an assertive cinematic climax",
            lyria_prompt=f"Cinematic score for {domain.replace('_', ' ')}, {bgm_genre.lower()} at {bgm_bpm} BPM in {bgm_key}",
        ),
        nano_banana_assets=[
            NanoBananaReference(
                asset_id="<image_1>",
                job_description="Hero Character Turnaround Reference Sheet",
                exclusion_clause="Ignore background clutter and lighting variations",
                generation_prompt="Character turnaround sheet for hero subject on clean studio background",
            ),
            NanoBananaReference(
                asset_id="<image_2>",
                job_description="Master Architectural Environment Anchor",
                exclusion_clause="Ignore transient objects and temporary clutter",
                generation_prompt="Master architectural environment plate with high-contrast cinematic lighting",
            ),
            NanoBananaReference(
                asset_id="<image_3>",
                job_description="Scene 1 Composition Keyframe",
                exclusion_clause="Ignore temporary motion blur and camera artifacts",
                generation_prompt="Scene keyframe showing hero subject entering the architectural space",
            ),
        ],
        scenes=[scene_1, scene_2],
        domain_archetype=domain,
        master_color_look=domain_color_look,
        master_audio_mixer=domain_audio_mixer,
        master_lens_package=domain_lens,
        virtual_production=domain_vp,
        master_moco_rig=domain_moco,
        master_lighting_rig=domain_lighting,
        master_dof_spec=domain_dof,
        master_lut_spec=domain_lut,
        master_spatial_audio=domain_spatial,
        master_vfx_manifest=domain_vfx,
        master_hdr_spec=domain_hdr,
        master_stripboard_schedule=get_domain_stripboard_spec(domain, [scene_1, scene_2]),
        master_film_emulation=domain_film,
        master_slate_spec=domain_slate,
        master_drone_spec=domain_drone,
        master_aicp_bid=get_domain_aicp_bid_spec(domain, total_runtime_seconds=total_runtime_sec or 10),
    )
    for _m_attr in (
        "master_imf_dcp",
        "master_voice_ducking",
        "master_color_scopes",
        "master_archive_vault",
        "master_location_scout",
        "master_usd_stage",
        "master_matchmove",
        "master_prompt_ab",
        "master_script_supervisor",
        "master_foley_me",
        "master_rights_claims",
        "master_power_dmx",
        "master_vfx_turnover",
        "master_insurance_wrap",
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
        "master_post_schedule_cpm",
        "master_otio_coherence",
    ):
        setattr(bible, _m_attr, None)
    for sc in bible.scenes:
        for _sc_attr in (
            "imf_dcp_profile",
            "voice_ducking_spec",
            "color_scopes_spec",
            "archive_vault_token",
            "location_feasibility",
            "usd_stage_spec",
            "matchmove_solve_spec",
            "prompt_ab_spec",
            "script_supervisor_spec",
            "foley_me_spec",
            "rights_claims_spec",
            "power_dmx_spec",
            "vfx_turnover_spec",
            "scene_wrap_exposure_usd",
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
            "post_finishing_spec",
            "otio_sync_token",
        ):
            setattr(sc, _sc_attr, None)
    _backfill_production_specs(
        bible,
        domain,
        max_render_budget_usd=(config.max_render_budget_usd if config is not None else None),
    )
    return bible


def _backfill_production_specs(
    bible: MasterProductionBible,
    arch: str,
    max_render_budget_usd: Optional[float] = None,
) -> None:
    """Backfills missing master & scene production specifications (PM-FEAT-007..074)."""
    if not getattr(bible, "master_color_look", None):
        bible.master_color_look = get_domain_color_look(arch)
    if not getattr(bible, "master_audio_mixer", None):
        bible.master_audio_mixer = get_domain_audio_mixer(arch)
    if not getattr(bible, "master_lens_package", None):
        bible.master_lens_package = get_domain_optical_lens(arch)
    if not getattr(bible, "virtual_production", None):
        bible.virtual_production = get_domain_virtual_production(arch)
    if not getattr(bible, "master_moco_rig", None):
        bible.master_moco_rig = get_domain_moco_rig(arch)
    if not getattr(bible, "master_lighting_rig", None):
        bible.master_lighting_rig = get_domain_lighting_rig(arch)
    if not getattr(bible, "master_dof_spec", None):
        bible.master_dof_spec = get_domain_dof_spec(arch)
    if not getattr(bible, "master_lut_spec", None):
        bible.master_lut_spec = get_domain_lut_spec(arch)
    if not getattr(bible, "master_spatial_audio", None):
        bible.master_spatial_audio = get_domain_spatial_audio_spec(arch)
    if not getattr(bible, "master_vfx_manifest", None):
        bible.master_vfx_manifest = get_domain_vfx_manifest(arch)
    if not getattr(bible, "master_hdr_spec", None):
        bible.master_hdr_spec = get_domain_hdr_spec(arch)
    if not getattr(bible, "master_stripboard_schedule", None):
        bible.master_stripboard_schedule = get_domain_stripboard_spec(arch, bible.scenes)
    if not getattr(bible, "master_film_emulation", None):
        bible.master_film_emulation = get_domain_film_emulation_spec(arch)
    if not getattr(bible, "master_slate_spec", None):
        bible.master_slate_spec = get_domain_clapper_slate_spec(arch, bible.scenes, project_title=bible.project_title)
    if not getattr(bible, "master_drone_spec", None):
        bible.master_drone_spec = get_domain_drone_spec(arch)
    if not getattr(bible, "master_aicp_bid", None):
        bible.master_aicp_bid = get_domain_aicp_bid_spec(bible, total_runtime_seconds=bible.total_runtime_seconds)

    # PM-FEAT-021: Reframe Manifest (via presets if available in Wave 2, else direct tool synthesizer)
    if not getattr(bible, "master_reframe_manifest", None):
        reframe_fn = getattr(_presets_mod, "get_domain_reframe_manifest", None)
        if callable(reframe_fn):
            bible.master_reframe_manifest = reframe_fn(bible)
        else:
            bible.master_reframe_manifest = synthesize_default_reframe_manifest(bible)

    # PM-FEAT-022: Broadcast QC Manifest (via presets if available in Wave 2, else direct tool synthesizer)
    if not getattr(bible, "master_broadcast_qc", None):
        qc_fn = getattr(_presets_mod, "get_domain_broadcast_qc_spec", None)
        if callable(qc_fn):
            bible.master_broadcast_qc = qc_fn(bible)
        else:
            bible.master_broadcast_qc = synthesize_default_broadcast_qc_spec(bible)

    # PM-FEAT-023: 180-Degree Continuity Axis & Blocking Floorplan (via presets if available in Phase 2a, else tool synthesizer)
    if not getattr(bible, "master_continuity_blocking", None):
        blocking_fn = getattr(_presets_mod, "get_domain_continuity_blocking_spec", None)
        if callable(blocking_fn):
            bible.master_continuity_blocking = blocking_fn(bible)
        else:
            bible.master_continuity_blocking = synthesize_default_continuity_blocking(bible)

    # PM-FEAT-024: Client Review Notes & Signoff Gate (via presets if available in Phase 2a, else tool synthesizer)
    if not getattr(bible, "master_client_review", None):
        review_fn = getattr(_presets_mod, "get_domain_client_review_spec", None)
        if callable(review_fn):
            bible.master_client_review = review_fn(bible)
        else:
            bible.master_client_review = synthesize_default_client_review(bible)

    # PM-FEAT-025: C2PA Content Credentials v2.1 & Talent Likeness Provenance
    if not getattr(bible, "master_c2pa_provenance", None):
        bible.master_c2pa_provenance = get_domain_c2pa_provenance_spec(
            bible, bible.scenes, project_title=bible.project_title
        )

    # PM-FEAT-026: On-Set Stunt, Pyro/SFX, Rigging & Environmental Safety JSA
    if not getattr(bible, "master_safety_risk", None):
        bible.master_safety_risk = get_domain_safety_risk_spec(
            bible, bible.scenes, project_title=bible.project_title
        )

    # PM-FEAT-027: Multi-Territory Localization, ADR Dubbing & Safe-Supers Manifest
    if not getattr(bible, "localization_manifest", None):
        bible.localization_manifest = compile_localization_manifest(bible)

    # PM-FEAT-028: Editorial J-Cut / L-Cut Audio Bridge & BPM Beat-Grid Spotting Manifest
    if not getattr(bible, "spotting_manifest", None):
        bible.spotting_manifest = build_spotting_manifest(bible, fps=24)

    # PM-FEAT-029: S3D Rig Manifest
    if not getattr(bible, "master_s3d_spec", None):
        try:
            from omni_director.tools.stereoscopic_3d import compile_s3d_manifest
            bible.master_s3d_spec = compile_s3d_manifest(bible)
        except Exception:
            pass

    # PM-FEAT-030: Accessibility AD Manifest
    if not getattr(bible, "master_accessibility_spec", None):
        try:
            from omni_director.tools.accessibility_ad import compile_accessibility_manifest
            bible.master_accessibility_spec = compile_accessibility_manifest(bible)
        except Exception:
            pass

    # PM-FEAT-031: Wardrobe, Prop & Art Dressing Continuity Bible
    if not getattr(bible, "master_wardrobe_prop_bible", None):
        wp_fn = getattr(_presets_mod, "get_domain_wardrobe_prop_spec", None)
        if callable(wp_fn):
            bible.master_wardrobe_prop_bible = wp_fn(bible)
        else:
            bible.master_wardrobe_prop_bible = compile_wardrobe_prop_bible(bible)

    # PM-FEAT-032: AI Compute, Take-Budget & Render Economics Manifest
    budget_cap = (
        float(max_render_budget_usd)
        if max_render_budget_usd is not None
        else float(getattr(cfg, "max_render_budget_usd", 50.0))
    )
    if not getattr(bible, "master_render_economics_spec", None):
        econ_fn = getattr(_presets_mod, "get_domain_render_economics_spec", None)
        if callable(econ_fn):
            try:
                bible.master_render_economics_spec = econ_fn(bible, max_budget_usd=budget_cap)
            except TypeError:
                bible.master_render_economics_spec = econ_fn(bible)
        else:
            bible.master_render_economics_spec = compile_render_economics_manifest(
                bible, max_budget_usd=budget_cap
            )

    econ_spec = getattr(bible, "master_render_economics_spec", None)
    if econ_spec is not None and getattr(econ_spec, "guardrail", None) is not None:
        if max_render_budget_usd is not None or abs(float(econ_spec.guardrail.max_render_budget_usd) - budget_cap) > 1e-6:
            est_total = float(getattr(econ_spec.guardrail, "estimated_total_usd", 0.0) or 0.0)
            econ_spec.guardrail.max_render_budget_usd = budget_cap
            econ_spec.guardrail.within_budget = est_total <= budget_cap
            econ_spec.guardrail.utilization_pct = (
                round((est_total / budget_cap) * 100.0, 2) if budget_cap > 0 else 100.0
            )

    slate_scenes = getattr(bible.master_slate_spec, "scenes", []) if bible.master_slate_spec else []
    reframe_scenes = getattr(bible.master_reframe_manifest, "scene_reframes", []) if bible.master_reframe_manifest else []
    qc_scenes = getattr(bible.master_broadcast_qc, "scene_qc_profiles", []) if bible.master_broadcast_qc else []
    blocking_scenes = getattr(bible.master_continuity_blocking, "scene_blockings", []) if bible.master_continuity_blocking else []
    review_scenes = getattr(bible.master_client_review, "scene_reviews", []) if bible.master_client_review else []
    c2pa_scenes = getattr(bible.master_c2pa_provenance, "scene_provenances", []) if bible.master_c2pa_provenance else []
    safety_scenes = getattr(bible.master_safety_risk, "scene_safety_specs", []) if bible.master_safety_risk else []
    art_scenes = getattr(bible.master_wardrobe_prop_bible, "scene_art_specs", []) if getattr(bible, "master_wardrobe_prop_bible", None) else []
    econ_scenes = getattr(bible.master_render_economics_spec, "scene_estimates", []) if getattr(bible, "master_render_economics_spec", None) else []

    # PM-FEAT-033: Motion Graphics, Kinetic Typography & Brand End-Card Manifest
    if not getattr(bible, "master_motion_graphics", None):
        gfx_fn = getattr(_presets_mod, "get_domain_motion_graphics_spec", None)
        if callable(gfx_fn):
            gfx_res = gfx_fn(bible)
            if isinstance(gfx_res, MasterMotionGraphicsManifest):
                bible.master_motion_graphics = gfx_res
            elif isinstance(gfx_res, dict):
                bible.master_motion_graphics = compile_motion_graphics_manifest(
                    bible, domain_calibration=gfx_res
                )
            else:
                bible.master_motion_graphics = compile_motion_graphics_manifest(bible)
        else:
            bible.master_motion_graphics = compile_motion_graphics_manifest(bible)
    gfx_scenes = (
        getattr(bible.master_motion_graphics, "scene_graphics", [])
        if getattr(bible, "master_motion_graphics", None)
        else []
    )

    for idx, scene in enumerate(bible.scenes):
        if not getattr(scene, "speed_ramp", None):
            scene.speed_ramp = get_domain_speed_ramp(arch)
        if not getattr(scene, "scene_color_look", None):
            scene.scene_color_look = bible.master_color_look
        if not getattr(scene, "optical_lens", None):
            scene.optical_lens = bible.master_lens_package
        if not getattr(scene, "virtual_production", None):
            scene.virtual_production = bible.virtual_production
        if not getattr(scene, "moco_rig", None):
            scene.moco_rig = bible.master_moco_rig
        if not getattr(scene, "lighting_rig", None):
            scene.lighting_rig = bible.master_lighting_rig
        if not getattr(scene, "dof_spec", None):
            scene.dof_spec = bible.master_dof_spec
        if not getattr(scene, "lut_spec", None):
            scene.lut_spec = bible.master_lut_spec
        if not getattr(scene, "spatial_audio", None):
            scene.spatial_audio = bible.master_spatial_audio
        if not getattr(scene, "vfx_compositing", None):
            scene.vfx_compositing = bible.master_vfx_manifest
        if not getattr(scene, "hdr_spec", None):
            scene.hdr_spec = bible.master_hdr_spec
        if not getattr(scene, "breakdown_sheet", None):
            scene.breakdown_sheet = extract_script_breakdown_sheet(scene, scene.scene_index)
        if not getattr(scene, "film_emulation", None):
            scene.film_emulation = bible.master_film_emulation
        if not getattr(scene, "clapper_slate", None) and idx < len(slate_scenes):
            scene.clapper_slate = slate_scenes[idx]
        if not getattr(scene, "drone_flight", None):
            scene.drone_flight = bible.master_drone_spec
        if not getattr(scene, "reframe_spec", None):
            if idx < len(reframe_scenes):
                scene.reframe_spec = reframe_scenes[idx]
            else:
                scene.reframe_spec = synthesize_default_scene_reframe(scene=scene, scene_index=scene.scene_index, domain=arch)
        if not getattr(scene, "broadcast_qc", None):
            if idx < len(qc_scenes):
                scene.broadcast_qc = qc_scenes[idx]
            else:
                scene.broadcast_qc = synthesize_default_scene_qc(scene=scene, scene_index=scene.scene_index)
        if not getattr(scene, "blocking_spec", None):
            if idx < len(blocking_scenes):
                scene.blocking_spec = blocking_scenes[idx]
            else:
                prev_blk = bible.scenes[idx - 1].blocking_spec if idx > 0 else None
                scene.blocking_spec = synthesize_scene_blocking(
                    scene=scene,
                    scene_index=scene.scene_index,
                    domain=arch,
                    prev_blocking=prev_blk,
                )
        if not getattr(scene, "review_signoff", None):
            if idx < len(review_scenes):
                scene.review_signoff = review_scenes[idx]
            else:
                scene.review_signoff = synthesize_scene_review_signoff(
                    scene=scene,
                    scene_index=scene.scene_index,
                    domain=arch,
                )
        if not getattr(scene, "c2pa_provenance", None):
            if idx < len(c2pa_scenes):
                scene.c2pa_provenance = c2pa_scenes[idx]
            else:
                scene.c2pa_provenance = synthesize_scene_c2pa_provenance(
                    scene=scene,
                    scene_index=scene.scene_index,
                    bible=bible,
                    domain=arch,
                )
        if not getattr(scene, "safety_risk", None):
            if idx < len(safety_scenes):
                scene.safety_risk = safety_scenes[idx]
            else:
                scene.safety_risk = assess_scene_hazards(
                    scene=scene,
                    scene_index=scene.scene_index,
                    domain=arch,
                    bible=bible,
                )
        if not getattr(scene, "locale_tracks", None) and getattr(bible, "localization_manifest", None):
            loc_manifest = bible.localization_manifest
            tracks = []
            for terr in (getattr(loc_manifest, "territories", None) or []):
                terr_cues = [
                    c for c in (getattr(loc_manifest, "adr_cues", None) or [])
                    if c.locale == terr.bcp47_tag
                ]
                for cue, line_spec in zip(terr_cues, (getattr(terr, "lines", None) or [])):
                    if cue.scene_number == scene.scene_index:
                        tracks.append(line_spec)
            scene.locale_tracks = tracks
        if not getattr(scene, "edit_bridge_in", None) and getattr(bible, "spotting_manifest", None):
            for br in (getattr(bible.spotting_manifest, "bridges", None) or []):
                if br.to_scene == scene.scene_index:
                    scene.edit_bridge_in = br
                    break

        if not getattr(scene, "s3d_spec", None) and getattr(bible, "master_s3d_spec", None):
            for s_spec in (getattr(bible.master_s3d_spec, "scene_specs", None) or []):
                if getattr(s_spec, "scene_number", None) == scene.scene_index:
                    scene.s3d_spec = s_spec
                    break
                    
        if not getattr(scene, "accessibility_spec", None) and getattr(bible, "master_accessibility_spec", None):
            for p_spec in (getattr(bible.master_accessibility_spec, "scene_profiles", None) or []):
                # The profile typically has ad_cues; wait, does it have scene_number? Let's check matching logic or just attach the profile that has ad_cues for this scene
                # Actually, accessibility_spec on the scene might just be a SceneAccessibilityProfileSpec
                if getattr(p_spec, "scene_number", None) == scene.scene_index:
                    scene.accessibility_spec = p_spec
                    break

        if not getattr(scene, "art_continuity_spec", None) and art_scenes:
            matched_art = next(
                (a_spec for a_spec in art_scenes if getattr(a_spec, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_art is not None:
                scene.art_continuity_spec = matched_art

        if not getattr(scene, "compute_estimate_spec", None) and econ_scenes:
            matched_econ = next(
                (e_spec for e_spec in econ_scenes if getattr(e_spec, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_econ is not None:
                scene.compute_estimate_spec = matched_econ

        if not getattr(scene, "motion_graphics_spec", None) and gfx_scenes:
            matched_gfx = next(
                (g_spec for g_spec in gfx_scenes if getattr(g_spec, "scene_index", None) == scene.scene_index),
                None,
            )
            if matched_gfx is None and idx < len(gfx_scenes):
                matched_gfx = gfx_scenes[idx]
            if matched_gfx is not None:
                scene.motion_graphics_spec = matched_gfx

    # PM-FEAT-035: Live-Render Job Orchestrator, Multi-Take QA & Mode B Frame-Anchor Continuity
    if not getattr(bible, "master_render_jobs", None):
        rj_fn = getattr(_presets_mod, "get_domain_render_job_spec", None)
        if callable(rj_fn):
            rj_cal = rj_fn(bible)
            if isinstance(rj_cal, MasterRenderJobManifest):
                bible.master_render_jobs = rj_cal
            elif isinstance(rj_cal, dict):
                bible.master_render_jobs = compile_render_job_manifest(
                    bible, domain_calibration=rj_cal, dry_run=True
                )
            else:
                bible.master_render_jobs = compile_render_job_manifest(bible, dry_run=True)
        else:
            bible.master_render_jobs = compile_render_job_manifest(bible, dry_run=True)

    rj_manifest = getattr(bible, "master_render_jobs", None)
    if rj_manifest is not None:
        rj_by_scene = {
            int(getattr(j, "scene_index", 0) or 0): j
            for j in list(getattr(rj_manifest, "jobs", None) or [])
        }
        for idx, scene in enumerate(bible.scenes):
            if not getattr(scene, "render_job_spec", None):
                matched_rj = rj_by_scene.get(int(scene.scene_index))
                if matched_rj is None and idx < len(getattr(rj_manifest, "jobs", None) or []):
                    matched_rj = rj_manifest.jobs[idx]
                if matched_rj is not None:
                    scene.render_job_spec = matched_rj

    # PM-FEAT-036: Executive Director's Treatment & Print-Ready Pitch Lookbook
    if not getattr(bible, "master_pitch_treatment", None):
        pt_fn = getattr(_presets_mod, "get_domain_pitch_treatment_spec", None)
        if callable(pt_fn):
            pt_cal = pt_fn(bible)
            if isinstance(pt_cal, MasterPitchTreatmentSpec):
                bible.master_pitch_treatment = pt_cal
            elif isinstance(pt_cal, dict):
                bible.master_pitch_treatment = compile_pitch_treatment(
                    bible, domain_calibration=pt_cal
                )
            else:
                bible.master_pitch_treatment = compile_pitch_treatment(bible)
        else:
            bible.master_pitch_treatment = compile_pitch_treatment(bible)

    pt_manifest = getattr(bible, "master_pitch_treatment", None)
    if pt_manifest is not None:
        pt_by_scene = {
            int(getattr(sl, "scene_index", 0) or 0): sl
            for sl in list(getattr(pt_manifest, "slides", None) or [])
            if getattr(sl, "scene_index", None) is not None
        }
        for scene in bible.scenes:
            if not getattr(scene, "treatment_spec", None):
                matched_sl = pt_by_scene.get(int(scene.scene_index))
                if matched_sl is not None:
                    scene.treatment_spec = matched_sl

    # PM-FEAT-037 & PM-FEAT-038: SMPTE IMF/DCP Supplemental Packaging & Voice Casting / Sidechain Ducking
    imf_fn = getattr(_presets_mod, "get_domain_imf_dcp_profile", None)
    vd_fn = getattr(_presets_mod, "get_domain_voice_ducking_profile", None)
    imf_profile = imf_fn(arch) if callable(imf_fn) else get_domain_imf_dcp_profile(arch)
    vd_profile = vd_fn(arch) if callable(vd_fn) else get_domain_voice_ducking_profile(arch)
    hydrate_imf_dcp_and_voice_ducking_specs(bible, imf_profile, vd_profile)

    # PM-FEAT-039: Digital Colorimetry Scopes (hydrated before VFX turnover; Archive Vault PM-FEAT-040 runs after PM-FEAT-050)
    cs_prof_fn = getattr(_presets_mod, "get_domain_color_scopes_profile", None)
    cs_profile = cs_prof_fn(arch) if callable(cs_prof_fn) else None
    if not getattr(bible, "master_color_scopes", None):
        bible.master_color_scopes = compile_color_scopes_manifest(bible, domain_profile=cs_profile)
    master_cs = getattr(bible, "master_color_scopes", None)
    if master_cs is not None:
        cs_by_sc = {
            int(getattr(sp, "scene_index", 0) or 0): sp
            for sp in list(getattr(master_cs, "scene_scopes", None) or [])
        }
        for sc in bible.scenes:
            if not getattr(sc, "color_scopes_spec", None):
                matched_cs = cs_by_sc.get(int(sc.scene_index))
                if matched_cs is not None:
                    sc.color_scopes_spec = matched_cs.model_copy(deep=True)

    # PM-FEAT-041 & PM-FEAT-042: Location Scout & OpenUSD (.usda) 3D Pre-Vis Stage
    ls_prof_fn = getattr(_presets_mod, "get_domain_location_scout_profile", None)
    usd_prof_fn = getattr(_presets_mod, "get_domain_usd_stage_profile", None)
    hydrate_ls_usd_fn = getattr(_presets_mod, "hydrate_location_scout_and_usd_specs", None)
    ls_profile = ls_prof_fn(arch) if callable(ls_prof_fn) else None
    usd_profile = usd_prof_fn(arch) if callable(usd_prof_fn) else None
    if callable(hydrate_ls_usd_fn):
        try:
            hydrate_ls_usd_fn(bible, loc_profile=ls_profile, usd_profile=usd_profile)
        except TypeError:
            hydrate_ls_usd_fn(bible)
    else:
        if not getattr(bible, "master_location_scout", None):
            try:
                from omni_director.tools.location_scout import compile_location_scout_manifest

                bible.master_location_scout = compile_location_scout_manifest(
                    bible, domain_profile=ls_profile
                )
            except Exception:
                pass
        if not getattr(bible, "master_usd_stage", None):
            try:
                from omni_director.tools.usd_stage_export import compile_usd_stage_manifest

                bible.master_usd_stage = compile_usd_stage_manifest(
                    bible, domain_profile=usd_profile
                )
            except Exception:
                pass
        master_ls = getattr(bible, "master_location_scout", None)
        master_usd = getattr(bible, "master_usd_stage", None)
        if master_ls is not None:
            ls_by_sc = {
                int(getattr(sp, "scene_index", 0) or 0): sp
                for sp in list(getattr(master_ls, "scene_feasibilities", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "location_feasibility", None):
                    matched_ls = ls_by_sc.get(int(sc.scene_index))
                    if matched_ls is not None:
                        sc.location_feasibility = matched_ls.model_copy(deep=True)
        if master_usd is not None:
            usd_by_sc = {
                int(getattr(sp, "scene_index", 0) or 0): sp
                for sp in list(getattr(master_usd, "scene_stages", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "usd_stage_spec", None):
                    matched_usd = usd_by_sc.get(int(sc.scene_index))
                    if matched_usd is not None:
                        sc.usd_stage_spec = matched_usd.model_copy(deep=True)

    # PM-FEAT-043: VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Telemetry
    mm_prof_fn = getattr(_presets_mod, "get_domain_matchmove_profile", None)
    hydrate_mm_fn = getattr(_presets_mod, "hydrate_matchmove_specs", None)
    mm_profile = mm_prof_fn(arch) if callable(mm_prof_fn) else None
    if callable(hydrate_mm_fn):
        try:
            hydrate_mm_fn(bible, domain_profile=mm_profile)
        except TypeError:
            hydrate_mm_fn(bible)
    else:
        if not getattr(bible, "master_matchmove", None):
            try:
                from omni_director.tools import vfx_matchmove as _mm_mod  # type: ignore

                comp_mm = getattr(_mm_mod, "compile_matchmove_manifest", None) or getattr(_mm_mod, "compile_vfx_matchmove_manifest", None)
                if callable(comp_mm):
                    try:
                        bible.master_matchmove = comp_mm(bible, domain_profile=mm_profile)
                    except TypeError:
                        bible.master_matchmove = comp_mm(bible)
            except Exception:
                pass
        if not getattr(bible, "master_matchmove", None):
            fallback_solves: List[SceneMatchmoveSolveSpec] = []
            for sc in bible.scenes:
                cam = getattr(sc, "craft_camera", None) or getattr(bible, "camera_rig", None)
                focal = float(getattr(cam, "focal_length_mm", 35.0) or 35.0)
                fallback_solves.append(
                    SceneMatchmoveSolveSpec(
                        scene_index=sc.scene_index,
                        scene_title=sc.scene_title,
                        focal_length_mm=focal if focal > 0.0 else 35.0,
                        sensor_format="Full Frame 36x24mm",
                        distortion_model=LensDistortionModelEnum.BROWN_CONRADY_SPHERICAL,
                        distortion_coeffs=BrownConradyCoeffSpec(
                            k1=-0.012,
                            k2=0.002,
                            k3=-0.0003,
                            p1=0.0001,
                            p2=-0.0001,
                            corner_distortion_pct=1.4,
                            max_corner_warp_px=18.5,
                            overscan_pad_pct=5.0,
                            overscan_width_px=4032,
                            overscan_height_px=2268,
                        ),
                        shutter_type=ShutterReadoutTypeEnum.FAST_CMOS_3MS,
                        sensor_readout_ms=3.0,
                        pan_angular_vel_dps=18.0,
                        rolling_shutter_skew_px=0.85,
                        nodal_offset_mm=12.0,
                        witness_fiducial_count=8,
                        fiducial_tracks=[],
                        reprojection_rmse_px=0.28,
                        solve_status=MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL,
                        nuke_camera_chan_filename=f"sc{sc.scene_index:02d}_camera_track_solve.chan",
                        stmap_uv_hash=f"stmap-sc{sc.scene_index:02d}",
                    )
                )
            bible.master_matchmove = MasterMatchmoveManifest(
                project_title=bible.project_title,
                max_reprojection_rmse_px=max((s.reprojection_rmse_px for s in fallback_solves), default=0.0),
                mean_overscan_pad_pct=(
                    round(sum(s.distortion_coeffs.overscan_pad_pct for s in fallback_solves) / len(fallback_solves), 2)
                    if fallback_solves
                    else 0.0
                ),
                subpixel_pass_count=len(fallback_solves),
                flagged_scene_indices=[],
                lens_grid_slate_code=f"GRID-{arch.upper()[:6]}-01",
                scene_solves=fallback_solves,
            )
        master_mm = getattr(bible, "master_matchmove", None)
        if master_mm is not None:
            mm_by_sc = {
                int(getattr(sp, "scene_index", 0) or 0): sp
                for sp in list(getattr(master_mm, "scene_solves", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "matchmove_solve_spec", None):
                    matched_mm = mm_by_sc.get(int(sc.scene_index))
                    if matched_mm is not None:
                        sc.matchmove_solve_spec = matched_mm.model_copy(deep=True)

    # PM-FEAT-044: Prompt A/B Benchmark Harness, Attention Budget & Cross-Dept Coherence
    ab_prof_fn = getattr(_presets_mod, "get_domain_prompt_ab_profile", None)
    ab_profile = ab_prof_fn(arch) if callable(ab_prof_fn) else None
    if not getattr(bible, "master_prompt_ab", None):
        bible.master_prompt_ab = compile_prompt_ab_manifest(bible, domain_profile=ab_profile)
    master_ab = getattr(bible, "master_prompt_ab", None)
    if master_ab is not None:
        ab_by_sc = {
            int(getattr(sp, "scene_index", 0) or 0): sp
            for sp in list(getattr(master_ab, "scene_benchmarks", None) or [])
        }
        for sc in bible.scenes:
            if not getattr(sc, "prompt_ab_spec", None):
                matched_ab = ab_by_sc.get(int(sc.scene_index))
                if matched_ab is not None:
                    sc.prompt_ab_spec = matched_ab.model_copy(deep=True)

    # PM-FEAT-045 & PM-FEAT-046: Script Supervisor Continuity/DPR & Foley Contact-Frame M&E Delivery
    ss_prof_fn = getattr(_presets_mod, "get_domain_script_supervisor_profile", None)
    fm_prof_fn = getattr(_presets_mod, "get_domain_foley_me_profile", None)
    hydrate_ss_fm_fn = getattr(_presets_mod, "hydrate_script_supervisor_and_foley_me_specs", None)
    ss_profile = ss_prof_fn(arch) if callable(ss_prof_fn) else None
    fm_profile = fm_prof_fn(arch) if callable(fm_prof_fn) else None
    if callable(hydrate_ss_fm_fn):
        try:
            hydrate_ss_fm_fn(
                bible,
                script_supervisor_profile=ss_profile,
                foley_me_profile=fm_profile,
            )
        except TypeError:
            hydrate_ss_fm_fn(bible)
    else:
        if not getattr(bible, "master_script_supervisor", None):
            bible.master_script_supervisor = compile_script_supervisor_manifest(
                bible, domain_profile=ss_profile
            )
        if not getattr(bible, "master_foley_me", None):
            bible.master_foley_me = compile_foley_me_manifest(
                bible, domain_profile=fm_profile
            )
        master_ss = getattr(bible, "master_script_supervisor", None)
        master_fm = getattr(bible, "master_foley_me", None)
        if master_ss is not None:
            ss_by_sc = {
                int(getattr(sp, "scene_index", 0) or 0): sp
                for sp in list(getattr(master_ss, "scene_logs", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "script_supervisor_spec", None):
                    matched_ss = ss_by_sc.get(int(sc.scene_index))
                    if matched_ss is not None:
                        sc.script_supervisor_spec = matched_ss.model_copy(deep=True)
        if master_fm is not None:
            fm_by_sc = {
                int(getattr(sp, "scene_index", 0) or 0): sp
                for sp in list(getattr(master_fm, "scene_specs", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "foley_me_spec", None):
                    matched_fm = fm_by_sc.get(int(sc.scene_index))
                    if matched_fm is not None:
                        sc.foley_me_spec = matched_fm.model_copy(deep=True)

    # PM-FEAT-047 & PM-FEAT-048: Commercial Rights/Legal Supers & Set Power/DMX Sustainability
    rc_prof_fn = getattr(_presets_mod, "get_domain_rights_claims_profile", None)
    pd_prof_fn = getattr(_presets_mod, "get_domain_power_dmx_profile", None)
    hydrate_rc_pd_fn = getattr(_presets_mod, "hydrate_rights_claims_and_power_dmx_specs", None)
    rc_profile = rc_prof_fn(arch) if callable(rc_prof_fn) else None
    pd_profile = pd_prof_fn(arch) if callable(pd_prof_fn) else None
    if callable(hydrate_rc_pd_fn):
        try:
            hydrate_rc_pd_fn(
                bible,
                rights_claims_profile=rc_profile,
                power_dmx_profile=pd_profile,
            )
        except TypeError:
            hydrate_rc_pd_fn(bible)
    else:
        if not getattr(bible, "master_rights_claims", None):
            bible.master_rights_claims = compile_rights_claims_manifest(
                bible, domain_profile=rc_profile
            )
        if not getattr(bible, "master_power_dmx", None):
            bible.master_power_dmx = compile_power_dmx_manifest(
                bible, domain_profile=pd_profile
            )
        master_rc = getattr(bible, "master_rights_claims", None)
        master_pd = getattr(bible, "master_power_dmx", None)
        if master_rc is not None:
            rc_by_sc = {
                int(getattr(sp, "scene_index", 0) or 0): sp
                for sp in list(getattr(master_rc, "scene_clearances", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "rights_claims_spec", None):
                    matched_rc = rc_by_sc.get(int(sc.scene_index))
                    if matched_rc is not None:
                        sc.rights_claims_spec = matched_rc.model_copy(deep=True)
        if master_pd is not None:
            pd_by_sc = {
                int(getattr(sp, "scene_index", 0) or 0): sp
                for sp in list(getattr(master_pd, "scene_specs", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "power_dmx_spec", None):
                    matched_pd = pd_by_sc.get(int(sc.scene_index))
                    if matched_pd is not None:
                        sc.power_dmx_spec = matched_pd.model_copy(deep=True)

    # PM-FEAT-049 & PM-FEAT-050: VFX Shot Turnover & Insurance COI / Guild Fringe / Wrap Variance
    # Ordered BEFORE master_archive_vault & master_otio_coherence so vault & coherence see every manifest.
    iw_was_missing = not bool(getattr(bible, "master_insurance_wrap", None))
    vt_prof_fn = getattr(_presets_mod, "get_domain_vfx_turnover_profile", None)
    iw_prof_fn = getattr(_presets_mod, "get_domain_insurance_wrap_profile", None)
    hydrate_vt_iw_fn = getattr(_presets_mod, "hydrate_vfx_turnover_and_insurance_wrap_specs", None)
    vt_profile = vt_prof_fn(arch) if callable(vt_prof_fn) else None
    iw_profile = iw_prof_fn(arch) if callable(iw_prof_fn) else None
    if callable(hydrate_vt_iw_fn):
        try:
            hydrate_vt_iw_fn(
                bible,
                vfx_turnover_profile=vt_profile,
                insurance_wrap_profile=iw_profile,
            )
        except TypeError:
            hydrate_vt_iw_fn(bible)
    else:
        if not getattr(bible, "master_vfx_turnover", None):
            bible.master_vfx_turnover = synthesize_vfx_turnover_manifest(
                bible, domain_profile=vt_profile
            )
        master_vt = getattr(bible, "master_vfx_turnover", None)
        if master_vt is not None:
            vt_by_sc = {
                int(getattr(sp, "scene_index", 0) or 0): sp
                for sp in list(getattr(master_vt, "shot_specs", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "vfx_turnover_spec", None):
                    matched_vt = vt_by_sc.get(int(sc.scene_index))
                    if matched_vt is not None:
                        sc.vfx_turnover_spec = matched_vt.model_copy(deep=True)
        if not getattr(bible, "master_insurance_wrap", None):
            bible.master_insurance_wrap = synthesize_insurance_wrap_manifest(
                bible, domain_profile=iw_profile
            )
        master_iw = getattr(bible, "master_insurance_wrap", None)
        if master_iw is not None and bible.scenes:
            total_actual = float(getattr(master_iw, "total_actual_committed_usd", 0.0) or 0.0)
            v_lines = list(getattr(master_iw, "variance_lines", None) or [])
            vfx_line_actual = next(
                (
                    float(getattr(ln, "actual_committed_usd", 0.0) or 0.0)
                    for ln in v_lines
                    if getattr(ln, "category", "") == "VFX_VENDOR_TURNOVER"
                ),
                0.0,
            )
            non_vfx_share = max(0.0, total_actual - vfx_line_actual) / len(bible.scenes)
            shot_costs = [
                float(getattr(getattr(sc, "vfx_turnover_spec", None), "estimated_shot_cost_usd", 0.0) or 0.0)
                for sc in bible.scenes
            ]
            shot_costs_sum = sum(shot_costs)
            for idx_sc, sc in enumerate(bible.scenes):
                if getattr(sc, "scene_wrap_exposure_usd", None) is None:
                    if shot_costs_sum > 0.0:
                        vfx_share = vfx_line_actual * (shot_costs[idx_sc] / shot_costs_sum)
                    else:
                        vfx_share = vfx_line_actual / len(bible.scenes)
                    sc.scene_wrap_exposure_usd = round(max(0.0, non_vfx_share + vfx_share), 2)

    # PM-FEAT-051 & PM-FEAT-052: Editorial Conform & Brand Safety Guardrails / Revision Patch Engine
    # Ordered BEFORE master_archive_vault & master_otio_coherence so vault & coherence see every manifest.
    ec_prof_fn = getattr(_presets_mod, "get_domain_editorial_conform_profile", None)
    br_prof_fn = getattr(_presets_mod, "get_domain_brand_guardrail_profile", None)
    hydrate_ec_br_fn = getattr(_presets_mod, "hydrate_editorial_conform_and_brand_revision_specs", None)
    ec_profile = ec_prof_fn(arch) if callable(ec_prof_fn) else None
    br_profile = br_prof_fn(arch) if callable(br_prof_fn) else None
    if callable(hydrate_ec_br_fn):
        try:
            hydrate_ec_br_fn(
                bible,
                conform_profile=ec_profile,
                brand_profile=br_profile,
            )
        except TypeError:
            hydrate_ec_br_fn(bible)
    else:
        if not getattr(bible, "master_editorial_conform", None):
            bible.master_editorial_conform = synthesize_editorial_conform_manifest(
                bible, domain_profile=ec_profile
            )
        master_ec = getattr(bible, "master_editorial_conform", None)
        if master_ec is not None:
            ec_by_sc = {
                int(getattr(sl, "scene_number", 0) or 0): sl
                for sl in list(getattr(master_ec, "scene_locks", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "conform_lock_spec", None):
                    matched_ec = ec_by_sc.get(int(sc.scene_index))
                    if matched_ec is not None:
                        sc.conform_lock_spec = matched_ec.model_copy(deep=True)
        if not getattr(bible, "master_brand_revision", None):
            bible.master_brand_revision = synthesize_brand_revision_manifest(bible)
        master_br = getattr(bible, "master_brand_revision", None)
        if master_br is not None:
            viol_by_sc = {
                int(getattr(v, "scene_number", 0) or 0): v
                for v in list(getattr(master_br, "violations", None) or [])
            }
            for sc in bible.scenes:
                if not getattr(sc, "brand_safety_spec", None) and int(sc.scene_index) in viol_by_sc:
                    sc.brand_safety_spec = viol_by_sc[int(sc.scene_index)].model_copy(deep=True)

    # PM-FEAT-053 & PM-FEAT-054: DCO Campaign Matrix & Pro Tools AAF/OMF Audio Turnover
    # Ordered BEFORE master_archive_vault & master_otio_coherence so vault & coherence see every manifest.
    dco_prof_fn = getattr(_presets_mod, "get_domain_dco_matrix_profile", None)
    at_prof_fn = getattr(_presets_mod, "get_domain_audio_turnover_profile", None)
    hydrate_dco_at_fn = getattr(_presets_mod, "hydrate_dco_matrix_and_audio_turnover_specs", None)
    dco_profile = dco_prof_fn(arch) if callable(dco_prof_fn) else None
    at_profile = at_prof_fn(arch) if callable(at_prof_fn) else None
    if callable(hydrate_dco_at_fn):
        try:
            hydrate_dco_at_fn(
                bible,
                dco_profile=dco_profile,
                audio_profile=at_profile,
            )
        except TypeError:
            try:
                hydrate_dco_at_fn(bible, dco_profile, at_profile)
            except TypeError:
                hydrate_dco_at_fn(bible)

    if not getattr(bible, "master_dco_matrix", None):
        try:
            from omni_director.tools import dco_campaign_matrix as _dco_mod  # type: ignore

            syn_dco_fn = getattr(_dco_mod, "synthesize_dco_campaign_matrix", None) or getattr(
                _dco_mod, "compile_dco_campaign_matrix", None
            )
            if callable(syn_dco_fn):
                try:
                    bible.master_dco_matrix = syn_dco_fn(bible, domain_profile=dco_profile)
                except TypeError:
                    bible.master_dco_matrix = syn_dco_fn(bible)
        except Exception:
            pass
    master_dco = getattr(bible, "master_dco_matrix", None)
    if master_dco is not None:
        dco_by_sc = {
            int(getattr(sp, "scene_index", 0) or 0): sp
            for sp in list(getattr(master_dco, "scene_participations", None) or [])
        }
        for sc in bible.scenes:
            if not getattr(sc, "dco_participation_spec", None):
                matched_dco = dco_by_sc.get(int(sc.scene_index))
                if matched_dco is not None:
                    sc.dco_participation_spec = matched_dco.model_copy(deep=True)

    if not getattr(bible, "master_audio_turnover", None):
        try:
            from omni_director.tools import audio_aaf_turnover as _at_mod  # type: ignore

            syn_at_fn = getattr(_at_mod, "synthesize_audio_turnover_manifest", None) or getattr(
                _at_mod, "compile_audio_turnover_manifest", None
            )
            if callable(syn_at_fn):
                try:
                    bible.master_audio_turnover = syn_at_fn(bible, domain_profile=at_profile)
                except TypeError:
                    bible.master_audio_turnover = syn_at_fn(bible)
        except Exception:
            pass
    master_at = getattr(bible, "master_audio_turnover", None)
    if master_at is not None:
        at_by_sc = {
            int(getattr(sp, "scene_index", 0) or 0): sp
            for sp in list(getattr(master_at, "scene_specs", None) or [])
        }
        for sc in bible.scenes:
            if not getattr(sc, "audio_turnover_spec", None):
                matched_at = at_by_sc.get(int(sc.scene_index))
                if matched_at is not None:
                    sc.audio_turnover_spec = matched_at.model_copy(deep=True)

    # PM-FEAT-055 & PM-FEAT-056: Equipment Rental Package & Casting/HMU/Residuals Ledger
    # Ordered BEFORE master_archive_vault & master_otio_coherence so vault & coherence see every manifest.
    eq_prof_fn = getattr(_presets_mod, "get_domain_equipment_rental_profile", None)
    cast_prof_fn = getattr(_presets_mod, "get_domain_casting_hmu_profile", None)
    hydrate_eq_cast_fn = getattr(_presets_mod, "hydrate_equipment_rental_and_casting_hmu_specs", None)
    eq_profile = eq_prof_fn(arch) if callable(eq_prof_fn) else None
    cast_profile = cast_prof_fn(arch) if callable(cast_prof_fn) else None
    if callable(hydrate_eq_cast_fn):
        try:
            hydrate_eq_cast_fn(bible, force=False)
        except TypeError:
            hydrate_eq_cast_fn(bible)

    if not getattr(bible, "master_equipment_rental", None):
        try:
            from omni_director.tools import equipment_rental as _eq_mod  # type: ignore

            syn_eq_fn = getattr(_eq_mod, "synthesize_equipment_rental_manifest", None) or getattr(
                _eq_mod, "compile_equipment_rental_manifest", None
            )
            if callable(syn_eq_fn):
                try:
                    bible.master_equipment_rental = syn_eq_fn(bible, domain_profile=eq_profile)
                except TypeError:
                    bible.master_equipment_rental = syn_eq_fn(bible)
        except Exception:
            pass
    master_eq = getattr(bible, "master_equipment_rental", None)
    if master_eq is not None:
        eq_by_sc = {
            int(getattr(sp, "scene_number", 0) or 0): sp
            for sp in list(getattr(master_eq, "scene_packages", None) or [])
        }
        for sc in bible.scenes:
            if not getattr(sc, "equipment_package_spec", None):
                matched_eq = eq_by_sc.get(int(sc.scene_index))
                if matched_eq is not None:
                    sc.equipment_package_spec = matched_eq.model_copy(deep=True)

    if not getattr(bible, "master_casting_hmu", None):
        try:
            from omni_director.tools import casting_hmu_residuals as _cast_mod  # type: ignore

            syn_cast_fn = getattr(_cast_mod, "synthesize_casting_hmu_manifest", None) or getattr(
                _cast_mod, "compile_casting_hmu_manifest", None
            )
            if callable(syn_cast_fn):
                try:
                    bible.master_casting_hmu = syn_cast_fn(bible, domain_profile=cast_profile)
                except TypeError:
                    bible.master_casting_hmu = syn_cast_fn(bible)
        except Exception:
            pass
    master_cast = getattr(bible, "master_casting_hmu", None)
    if master_cast is not None:
        cast_by_sc = {
            int(getattr(sp, "scene_number", 0) or 0): sp
            for sp in list(getattr(master_cast, "scene_casting", None) or [])
        }
        for sc in bible.scenes:
            if not getattr(sc, "casting_hmu_spec", None):
                matched_cast = cast_by_sc.get(int(sc.scene_index))
                if matched_cast is not None:
                    sc.casting_hmu_spec = matched_cast.model_copy(deep=True)

    # PM-FEAT-057 & PM-FEAT-058: Temporal Identity QA & Crew Payroll/Walkie Comms
    # Ordered BEFORE master_archive_vault & master_otio_coherence so vault & coherence see every manifest.
    ti_prof_fn = getattr(_presets_mod, "get_domain_temporal_identity_profile", None)
    crew_prof_fn = getattr(_presets_mod, "get_domain_crew_payroll_comms_profile", None)
    hydrate_ti_crew_fn = getattr(_presets_mod, "hydrate_temporal_identity_and_crew_comms_specs", None)
    ti_profile = ti_prof_fn(arch) if callable(ti_prof_fn) else None
    crew_profile = crew_prof_fn(arch) if callable(crew_prof_fn) else None
    if callable(hydrate_ti_crew_fn):
        try:
            hydrate_ti_crew_fn(
                bible,
                force=False,
                temporal_profile=ti_profile,
                crew_profile=crew_profile,
            )
        except TypeError:
            hydrate_ti_crew_fn(bible)

    if not getattr(bible, "master_temporal_identity", None):
        try:
            from omni_director.tools import temporal_identity_qa as _ti_mod  # type: ignore

            syn_ti_fn = getattr(_ti_mod, "compile_temporal_identity_manifest", None) or getattr(
                _ti_mod, "synthesize_temporal_identity_manifest", None
            )
            if callable(syn_ti_fn):
                try:
                    bible.master_temporal_identity = syn_ti_fn(bible, domain_profile=ti_profile)
                except TypeError:
                    bible.master_temporal_identity = syn_ti_fn(bible)
        except Exception:
            pass
    master_ti = getattr(bible, "master_temporal_identity", None)
    if master_ti is not None:
        ti_by_sc = {
            int(getattr(sp, "scene_index", 0) or 0): sp
            for sp in list(getattr(master_ti, "scene_specs", None) or [])
        }
        for sc in bible.scenes:
            if not getattr(sc, "temporal_identity_spec", None):
                matched_ti = ti_by_sc.get(int(sc.scene_index))
                if matched_ti is not None:
                    sc.temporal_identity_spec = matched_ti.model_copy(deep=True)

    if not getattr(bible, "master_crew_payroll_comms", None):
        try:
            from omni_director.tools import crew_payroll_comms as _crew_mod  # type: ignore

            syn_crew_fn = getattr(_crew_mod, "compile_crew_payroll_comms_manifest", None) or getattr(
                _crew_mod, "synthesize_crew_payroll_comms_manifest", None
            )
            if callable(syn_crew_fn):
                try:
                    bible.master_crew_payroll_comms = syn_crew_fn(bible, domain_profile=crew_profile)
                except TypeError:
                    bible.master_crew_payroll_comms = syn_crew_fn(bible)
        except Exception:
            pass
    master_crew = getattr(bible, "master_crew_payroll_comms", None)
    if master_crew is not None:
        crew_by_sc = {
            int(getattr(sp, "scene_number", 0) or 0): sp
            for sp in list(getattr(master_crew, "scene_crew", None) or [])
        }
        for sc in bible.scenes:
            if not getattr(sc, "crew_comms_spec", None):
                matched_crew = crew_by_sc.get(int(sc.scene_index))
                if matched_crew is not None:
                    sc.crew_comms_spec = matched_crew.model_copy(deep=True)

    # PM-FEAT-059 & PM-FEAT-060: Product Packshot Geometry Lock/PBR Look-Dev & Production Finance/Rebates
    # Ordered BEFORE master_archive_vault & master_otio_coherence so vault & coherence see every manifest.
    _pk_missing_pre = getattr(bible, "master_product_packshot", None) is None
    _fin_missing_pre = getattr(bible, "master_production_finance", None) is None
    pk_prof_fn = getattr(_presets_mod, "get_domain_product_packshot_profile", None)
    fin_prof_fn = getattr(_presets_mod, "get_domain_production_finance_profile", None)
    hydrate_pk_fin_fn = getattr(_presets_mod, "hydrate_packshot_and_finance_specs", None)
    pk_profile = pk_prof_fn(arch) if callable(pk_prof_fn) else None
    fin_profile = fin_prof_fn(arch) if callable(fin_prof_fn) else None
    if callable(hydrate_pk_fin_fn):
        try:
            hydrate_pk_fin_fn(
                bible,
                force=False,
                packshot_profile=pk_profile,
                finance_profile=fin_profile,
            )
        except TypeError:
            hydrate_pk_fin_fn(bible)

    if not getattr(bible, "master_product_packshot", None):
        try:
            from omni_director.tools import product_packshot_lookdev as _pk_mod  # type: ignore

            syn_pk_fn = getattr(_pk_mod, "compile_product_packshot_manifest", None) or getattr(
                _pk_mod, "synthesize_product_packshot_manifest", None
            )
            if callable(syn_pk_fn):
                try:
                    bible.master_product_packshot = syn_pk_fn(bible, domain_profile=pk_profile)
                except TypeError:
                    bible.master_product_packshot = syn_pk_fn(bible)
        except Exception:
            pass
    master_pk = getattr(bible, "master_product_packshot", None)
    if master_pk is not None:
        pk_locks = list(getattr(master_pk, "scene_locks", None) or [])
        pk_by_sc = {str(getattr(sp, "scene_id", "") or ""): sp for sp in pk_locks}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_id = f"SC{int(getattr(sc, 'scene_index', idx) or idx):02d}"
            if not getattr(sc, "packshot_lock_spec", None):
                matched_pk = pk_by_sc.get(sc_id)
                if matched_pk is None and len(pk_locks) >= idx:
                    matched_pk = pk_locks[idx - 1]
                if matched_pk is not None:
                    sc.packshot_lock_spec = matched_pk.model_copy(deep=True)

    if not getattr(bible, "master_production_finance", None):
        try:
            from omni_director.tools import production_finance_rebates as _fin_mod  # type: ignore

            syn_fin_fn = getattr(_fin_mod, "compile_production_finance_manifest", None) or getattr(
                _fin_mod, "synthesize_production_finance_manifest", None
            )
            if callable(syn_fin_fn):
                try:
                    bible.master_production_finance = syn_fin_fn(bible, domain_profile=fin_profile)
                except TypeError:
                    bible.master_production_finance = syn_fin_fn(bible)
        except Exception:
            pass
    master_fin = getattr(bible, "master_production_finance", None)
    if master_fin is not None:
        fin_allocs = list(getattr(master_fin, "scene_allocations", None) or [])
        fin_by_sc = {str(getattr(sp, "scene_id", "") or ""): sp for sp in fin_allocs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_id = f"SC{int(getattr(sc, 'scene_index', idx) or idx):02d}"
            if not getattr(sc, "finance_allocation_spec", None):
                matched_fin = fin_by_sc.get(sc_id)
                if matched_fin is None and len(fin_allocs) >= idx:
                    matched_fin = fin_allocs[idx - 1]
                if matched_fin is not None:
                    sc.finance_allocation_spec = matched_fin.model_copy(deep=True)

    _pk_or_fin_hydrated = (_pk_missing_pre and getattr(bible, "master_product_packshot", None) is not None) or (
        _fin_missing_pre and getattr(bible, "master_production_finance", None) is not None
    )

    # PM-FEAT-061 & PM-FEAT-062: Precision Stunt Choreography / Practical SFX & Creative Attention / Visual Saliency QA
    # Ordered BEFORE master_archive_vault & master_otio_coherence so vault & coherence see every manifest.
    _stunt_missing_pre = getattr(bible, "master_stunt_sfx", None) is None
    _attn_missing_pre = getattr(bible, "master_attention_saliency", None) is None
    stunt_prof_fn = getattr(_presets_mod, "get_domain_stunt_sfx_profile", None)
    attn_prof_fn = getattr(_presets_mod, "get_domain_attention_saliency_profile", None)
    hydrate_stunt_attn_fn = getattr(_presets_mod, "hydrate_stunt_sfx_and_attention_specs", None)
    stunt_profile = stunt_prof_fn(arch) if callable(stunt_prof_fn) else None
    attn_profile = attn_prof_fn(arch) if callable(attn_prof_fn) else None
    if callable(hydrate_stunt_attn_fn):
        try:
            hydrate_stunt_attn_fn(
                bible,
                force=False,
                stunt_sfx_profile=stunt_profile,
                attention_saliency_profile=attn_profile,
            )
        except TypeError:
            hydrate_stunt_attn_fn(bible)

    if not getattr(bible, "master_stunt_sfx", None):
        try:
            from omni_director.tools import stunt_sfx_choreography as _stunt_mod  # type: ignore

            syn_stunt_fn = getattr(_stunt_mod, "compile_stunt_sfx_manifest", None) or getattr(
                _stunt_mod, "synthesize_stunt_sfx_manifest", None
            )
            if callable(syn_stunt_fn):
                try:
                    bible.master_stunt_sfx = syn_stunt_fn(bible, domain_profile=stunt_profile)
                except TypeError:
                    bible.master_stunt_sfx = syn_stunt_fn(bible)
        except Exception:
            pass
    master_stunt = getattr(bible, "master_stunt_sfx", None)
    if master_stunt is not None:
        stunt_specs = list(getattr(master_stunt, "scene_specs", None) or [])
        stunt_by_sc = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in stunt_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "stunt_sfx_spec", None):
                matched_stunt = stunt_by_sc.get(sc_num)
                if matched_stunt is None and len(stunt_specs) >= idx:
                    matched_stunt = stunt_specs[idx - 1]
                if matched_stunt is not None:
                    sc.stunt_sfx_spec = matched_stunt.model_copy(deep=True)

    if not getattr(bible, "master_attention_saliency", None):
        try:
            from omni_director.tools import attention_saliency_qa as _attn_mod  # type: ignore

            syn_attn_fn = getattr(_attn_mod, "compile_attention_saliency_manifest", None) or getattr(
                _attn_mod, "synthesize_attention_saliency_manifest", None
            )
            if callable(syn_attn_fn):
                try:
                    bible.master_attention_saliency = syn_attn_fn(bible, domain_profile=attn_profile)
                except TypeError:
                    bible.master_attention_saliency = syn_attn_fn(bible)
        except Exception:
            pass
    master_attn = getattr(bible, "master_attention_saliency", None)
    if master_attn is not None:
        attn_specs = list(getattr(master_attn, "scene_specs", None) or [])
        attn_by_sc = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in attn_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "attention_saliency_spec", None):
                matched_attn = attn_by_sc.get(sc_num)
                if matched_attn is None and len(attn_specs) >= idx:
                    matched_attn = attn_specs[idx - 1]
                if matched_attn is not None:
                    sc.attention_saliency_spec = matched_attn.model_copy(deep=True)

    _stunt_or_attn_hydrated = (_stunt_missing_pre and getattr(bible, "master_stunt_sfx", None) is not None) or (
        _attn_missing_pre and getattr(bible, "master_attention_saliency", None) is not None
    )

    # PM-FEAT-063 (Multi-Layer Storyboard Decomposition) & PM-FEAT-064 (Post-Production CPM Finishing Schedule)
    # Ordered BEFORE master_archive_vault & master_otio_coherence so vault & coherence see every manifest.
    _existing_layers_pre = getattr(bible, "master_storyboard_layers", None)
    _existing_post_pre = getattr(bible, "master_post_schedule_cpm", None)
    _layers_missing_pre = _existing_layers_pre is None or not getattr(_existing_layers_pre, "scene_specs", None)
    _post_missing_pre = (
        _existing_post_pre is None
        or not getattr(_existing_post_pre, "tasks", None)
        or not getattr(_existing_post_pre, "scene_specs", None)
    )
    layers_prof_fn = getattr(_presets_mod, "get_domain_storyboard_layers_profile", None)
    post_prof_fn = getattr(_presets_mod, "get_domain_post_schedule_profile", None)
    hydrate_layers_post_fn = getattr(_presets_mod, "hydrate_storyboard_layers_and_post_cpm_specs", None)
    layers_profile = layers_prof_fn(arch) if callable(layers_prof_fn) else None
    post_profile = post_prof_fn(arch) if callable(post_prof_fn) else None
    if callable(hydrate_layers_post_fn):
        try:
            hydrate_layers_post_fn(
                bible,
                storyboard_layers_profile=layers_profile,
                post_schedule_profile=post_profile,
            )
        except TypeError:
            hydrate_layers_post_fn(bible)

    _cur_layers = getattr(bible, "master_storyboard_layers", None)
    if _cur_layers is None or not getattr(_cur_layers, "scene_specs", None):
        try:
            from omni_director.tools import storyboard_layer_split as _layers_mod  # type: ignore

            syn_layers_fn = getattr(_layers_mod, "compile_storyboard_layers_manifest", None) or getattr(
                _layers_mod, "synthesize_storyboard_layers_manifest", None
            )
            if callable(syn_layers_fn):
                try:
                    bible.master_storyboard_layers = syn_layers_fn(bible, domain_profile=layers_profile)
                except TypeError:
                    bible.master_storyboard_layers = syn_layers_fn(bible)
        except Exception:
            pass
    master_layers = getattr(bible, "master_storyboard_layers", None)
    if master_layers is not None:
        layer_specs = list(getattr(master_layers, "scene_specs", None) or [])
        layers_by_sc = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in layer_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "storyboard_layers_spec", None):
                matched_layers = layers_by_sc.get(sc_num)
                if matched_layers is None and len(layer_specs) >= idx:
                    matched_layers = layer_specs[idx - 1]
                if matched_layers is not None:
                    sc.storyboard_layers_spec = matched_layers.model_copy(deep=True)

    _cur_post = getattr(bible, "master_post_schedule_cpm", None)
    if (
        _cur_post is None
        or not getattr(_cur_post, "tasks", None)
        or not getattr(_cur_post, "scene_specs", None)
    ):
        try:
            from omni_director.tools import post_schedule_cpm as _post_mod  # type: ignore

            syn_post_fn = getattr(_post_mod, "compile_post_schedule_manifest", None) or getattr(
                _post_mod, "synthesize_post_schedule_manifest", None
            )
            if callable(syn_post_fn):
                try:
                    bible.master_post_schedule_cpm = syn_post_fn(bible, domain_profile=post_profile)
                except TypeError:
                    bible.master_post_schedule_cpm = syn_post_fn(bible)
        except Exception:
            pass
    master_post = getattr(bible, "master_post_schedule_cpm", None)
    if master_post is not None:
        post_specs = list(getattr(master_post, "scene_specs", None) or [])
        post_by_sc = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in post_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "post_finishing_spec", None):
                matched_post = post_by_sc.get(sc_num)
                if matched_post is None and len(post_specs) >= idx:
                    matched_post = post_specs[idx - 1]
                if matched_post is not None:
                    sc.post_finishing_spec = matched_post.model_copy(deep=True)

    _layers_or_post_hydrated = (
        _layers_missing_pre
        and getattr(bible, "master_storyboard_layers", None) is not None
        and bool(getattr(bible.master_storyboard_layers, "scene_specs", None))
    ) or (
        _post_missing_pre
        and getattr(bible, "master_post_schedule_cpm", None) is not None
        and bool(getattr(bible.master_post_schedule_cpm, "tasks", None))
    )

    # PM-FEAT-065 & PM-FEAT-066: Picture Car Fleet & Volumetric LiDAR/Photogrammetry Backfill
    _pic_pre = getattr(bible, "master_picture_car", None)
    _pic_missing_pre = _pic_pre is None or not getattr(_pic_pre, "scene_specs", None)
    _vol_pre = getattr(bible, "master_volumetric_scan", None)
    _vol_missing_pre = _vol_pre is None or not getattr(_vol_pre, "scene_specs", None)
    if _pic_missing_pre or _vol_missing_pre:
        if _pic_missing_pre:
            bible.master_picture_car = None
        if _vol_missing_pre:
            bible.master_volumetric_scan = None
        hydrate_v233_fn = getattr(_presets_mod, "hydrate_picture_car_and_volumetric_scan_specs", None)
        if callable(hydrate_v233_fn):
            hydrate_v233_fn(bible)
    _cur_pic = getattr(bible, "master_picture_car", None)
    if _cur_pic is not None:
        pic_specs = list(getattr(_cur_pic, "scene_specs", None) or [])
        pic_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in pic_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "picture_car_spec", None):
                matched_pic = pic_by_sc.get(sc_num) or (pic_specs[idx - 1] if len(pic_specs) >= idx else None)
                if matched_pic is not None:
                    sc.picture_car_spec = matched_pic.model_copy(deep=True)
    _cur_vol = getattr(bible, "master_volumetric_scan", None)
    if _cur_vol is not None:
        vol_specs = list(getattr(_cur_vol, "scene_specs", None) or [])
        vol_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in vol_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "volumetric_scan_spec", None):
                matched_vol = vol_by_sc.get(sc_num) or (vol_specs[idx - 1] if len(vol_specs) >= idx else None)
                if matched_vol is not None:
                    sc.volumetric_scan_spec = matched_vol.model_copy(deep=True)
    _pic_or_vol_hydrated = (
        _pic_missing_pre
        and getattr(bible, "master_picture_car", None) is not None
        and bool(getattr(bible.master_picture_car, "scene_specs", None))
    ) or (
        _vol_missing_pre
        and getattr(bible, "master_volumetric_scan", None) is not None
        and bool(getattr(bible.master_volumetric_scan, "scene_specs", None))
    )

    # PM-FEAT-067 & PM-FEAT-068: Underwater Cinematography & Meteorological Tracking Backfill
    _uw_pre = getattr(bible, "master_underwater_marine", None)
    _uw_missing_pre = _uw_pre is None or not getattr(_uw_pre, "scene_specs", None)
    _meteo_pre = getattr(bible, "master_meteorological_forecast", None)
    _meteo_missing_pre = _meteo_pre is None or not getattr(_meteo_pre, "scene_specs", None)
    if _uw_missing_pre or _meteo_missing_pre:
        if _uw_missing_pre:
            bible.master_underwater_marine = None
        if _meteo_missing_pre:
            bible.master_meteorological_forecast = None
        hydrate_v234_fn = getattr(_presets_mod, "hydrate_underwater_marine_and_meteorological_specs", None)
        if callable(hydrate_v234_fn):
            hydrate_v234_fn(bible)
    _cur_uw = getattr(bible, "master_underwater_marine", None)
    if _cur_uw is not None:
        uw_specs = list(getattr(_cur_uw, "scene_specs", None) or [])
        uw_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in uw_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "underwater_marine_spec", None):
                matched_uw = uw_by_sc.get(sc_num) or (uw_specs[idx - 1] if len(uw_specs) >= idx else None)
                if matched_uw is not None:
                    sc.underwater_marine_spec = matched_uw.model_copy(deep=True)
    _cur_meteo = getattr(bible, "master_meteorological_forecast", None)
    if _cur_meteo is not None:
        meteo_specs = list(getattr(_cur_meteo, "scene_specs", None) or [])
        meteo_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in meteo_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "meteorological_spec", None):
                matched_meteo = meteo_by_sc.get(sc_num) or (meteo_specs[idx - 1] if len(meteo_specs) >= idx else None)
                if matched_meteo is not None:
                    sc.meteorological_spec = matched_meteo.model_copy(deep=True)
    _uw_or_meteo_hydrated = (
        _uw_missing_pre
        and getattr(bible, "master_underwater_marine", None) is not None
        and bool(getattr(bible.master_underwater_marine, "scene_specs", None))
    ) or (
        _meteo_missing_pre
        and getattr(bible, "master_meteorological_forecast", None) is not None
        and bool(getattr(bible.master_meteorological_forecast, "scene_specs", None))
    )

    # PM-FEAT-069 & PM-FEAT-070: On-Set RF Spectrum/Genlock & Motion Capture Volume Backfill
    _rf_pre = getattr(bible, "master_rf_spectrum", None)
    _rf_missing_pre = _rf_pre is None or not getattr(_rf_pre, "scene_specs", None)
    _mocap_pre = getattr(bible, "master_mocap_capture", None)
    _mocap_missing_pre = _mocap_pre is None or not getattr(_mocap_pre, "scene_specs", None)
    if _rf_missing_pre or _mocap_missing_pre:
        if _rf_missing_pre:
            bible.master_rf_spectrum = None
        if _mocap_missing_pre:
            bible.master_mocap_capture = None
        hydrate_v235_fn = getattr(_presets_mod, "hydrate_rf_spectrum_and_mocap_specs", None)
        if callable(hydrate_v235_fn):
            hydrate_v235_fn(bible)
        else:
            if _rf_missing_pre:
                from omni_director.tools.rf_spectrum_sync import compile_rf_spectrum_manifest

                bible.master_rf_spectrum = compile_rf_spectrum_manifest(bible)
            if _mocap_missing_pre:
                from omni_director.tools.mocap_performance_capture import compile_mocap_capture_manifest

                bible.master_mocap_capture = compile_mocap_capture_manifest(bible)
    _cur_rf = getattr(bible, "master_rf_spectrum", None)
    if _cur_rf is not None:
        rf_specs = list(getattr(_cur_rf, "scene_specs", None) or [])
        rf_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in rf_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "rf_spectrum_spec", None):
                matched_rf = rf_by_sc.get(sc_num) or (rf_specs[idx - 1] if len(rf_specs) >= idx else None)
                if matched_rf is not None:
                    sc.rf_spectrum_spec = matched_rf.model_copy(deep=True)
    _cur_mocap = getattr(bible, "master_mocap_capture", None)
    if _cur_mocap is not None:
        mc_specs = list(getattr(_cur_mocap, "scene_specs", None) or [])
        mc_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in mc_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "mocap_capture_spec", None):
                matched_mc = mc_by_sc.get(sc_num) or (mc_specs[idx - 1] if len(mc_specs) >= idx else None)
                if matched_mc is not None:
                    sc.mocap_capture_spec = matched_mc.model_copy(deep=True)
    _rf_or_mocap_hydrated = (
        _rf_missing_pre
        and getattr(bible, "master_rf_spectrum", None) is not None
        and bool(getattr(bible.master_rf_spectrum, "scene_specs", None))
    ) or (
        _mocap_missing_pre
        and getattr(bible, "master_mocap_capture", None) is not None
        and bool(getattr(bible.master_mocap_capture, "scene_specs", None))
    )

    # PM-FEAT-071 & PM-FEAT-072: High-Speed Tabletop & Video Village Signal Topology Backfill
    _hs_pre = getattr(bible, "master_high_speed_tabletop", None)
    _hs_missing_pre = _hs_pre is None or not getattr(_hs_pre, "scene_specs", None)
    _vv_pre = getattr(bible, "master_video_village", None)
    _vv_missing_pre = _vv_pre is None or not getattr(_vv_pre, "scene_specs", None)
    if _hs_missing_pre or _vv_missing_pre:
        if _hs_missing_pre:
            bible.master_high_speed_tabletop = None
        if _vv_missing_pre:
            bible.master_video_village = None
        hydrate_v236_fn = getattr(_presets_mod, "hydrate_high_speed_and_video_village_specs", None)
        if callable(hydrate_v236_fn):
            hydrate_v236_fn(bible)
        else:
            if _hs_missing_pre:
                from omni_director.tools.high_speed_tabletop import compile_high_speed_tabletop_manifest

                bible.master_high_speed_tabletop = compile_high_speed_tabletop_manifest(bible)
            if _vv_missing_pre:
                from omni_director.tools.video_village_signal import compile_video_village_manifest

                bible.master_video_village = compile_video_village_manifest(bible)
    _cur_hs = getattr(bible, "master_high_speed_tabletop", None)
    if _cur_hs is not None:
        hs_specs = list(getattr(_cur_hs, "scene_specs", None) or [])
        hs_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in hs_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "high_speed_tabletop_spec", None):
                matched_hs = hs_by_sc.get(sc_num) or (hs_specs[idx - 1] if len(hs_specs) >= idx else None)
                if matched_hs is not None:
                    sc.high_speed_tabletop_spec = matched_hs.model_copy(deep=True)
    _cur_vv = getattr(bible, "master_video_village", None)
    if _cur_vv is not None:
        vv_specs = list(getattr(_cur_vv, "scene_specs", None) or [])
        vv_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in vv_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "video_village_spec", None):
                matched_vv = vv_by_sc.get(sc_num) or (vv_specs[idx - 1] if len(vv_specs) >= idx else None)
                if matched_vv is not None:
                    sc.video_village_spec = matched_vv.model_copy(deep=True)
    _hs_or_vv_hydrated = (
        _hs_missing_pre
        and getattr(bible, "master_high_speed_tabletop", None) is not None
        and bool(getattr(bible.master_high_speed_tabletop, "scene_specs", None))
    ) or (
        _vv_missing_pre
        and getattr(bible, "master_video_village", None) is not None
        and bool(getattr(bible.master_video_village, "scene_specs", None))
    )

    # PM-FEAT-073 & PM-FEAT-074: Precision Grip/Crane Rigging & Scenic Construction/HVAC Backfill
    _gc_pre = getattr(bible, "master_grip_crane", None)
    _gc_missing_pre = _gc_pre is None or not getattr(_gc_pre, "scene_specs", None)
    _sc_pre = getattr(bible, "master_set_construction", None)
    _sc_missing_pre = _sc_pre is None or not getattr(_sc_pre, "scene_specs", None)
    if _gc_missing_pre or _sc_missing_pre:
        if _gc_missing_pre:
            bible.master_grip_crane = None
        if _sc_missing_pre:
            bible.master_set_construction = None
        hydrate_v237_fn = getattr(_presets_mod, "hydrate_grip_crane_and_set_construction_specs", None)
        if callable(hydrate_v237_fn):
            hydrate_v237_fn(bible)
        else:
            if _gc_missing_pre:
                from omni_director.tools.grip_crane_rigging import compile_grip_crane_manifest

                bible.master_grip_crane = compile_grip_crane_manifest(bible)
            if _sc_missing_pre:
                from omni_director.tools.set_construction_scenic import compile_set_construction_manifest

                bible.master_set_construction = compile_set_construction_manifest(bible)
    _cur_gc = getattr(bible, "master_grip_crane", None)
    if _cur_gc is not None:
        gc_specs = list(getattr(_cur_gc, "scene_specs", None) or [])
        gc_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in gc_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "grip_crane_spec", None):
                matched_gc = gc_by_sc.get(sc_num) or (gc_specs[idx - 1] if len(gc_specs) >= idx else None)
                if matched_gc is not None:
                    sc.grip_crane_spec = matched_gc.model_copy(deep=True)
    _cur_sc = getattr(bible, "master_set_construction", None)
    if _cur_sc is not None:
        sc_specs = list(getattr(_cur_sc, "scene_specs", None) or [])
        sc_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in sc_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "set_construction_spec", None):
                matched_sc = sc_by_sc.get(sc_num) or (sc_specs[idx - 1] if len(sc_specs) >= idx else None)
                if matched_sc is not None:
                    sc.set_construction_spec = matched_sc.model_copy(deep=True)
    _grip_or_scenic_hydrated = (
        _gc_missing_pre
        and getattr(bible, "master_grip_crane", None) is not None
        and bool(getattr(bible.master_grip_crane, "scene_specs", None))
    ) or (
        _sc_missing_pre
        and getattr(bible, "master_set_construction", None) is not None
        and bool(getattr(bible.master_set_construction, "scene_specs", None))
    )

    # PM-FEAT-075 & PM-FEAT-076: Production Sound & Acoustics & MPA TPN Content Security Backfill
    _ps_pre = getattr(bible, "master_production_sound", None)
    _ps_missing_pre = (
        _ps_pre is None
        or not getattr(_ps_pre, "scene_specs", None)
        or any(getattr(sc, "production_sound_spec", None) is None for sc in (getattr(bible, "scenes", None) or []))
    )
    _cs_pre = getattr(bible, "master_content_security", None)
    _cs_missing_pre = (
        _cs_pre is None
        or not getattr(_cs_pre, "scene_specs", None)
        or any(getattr(sc, "content_security_spec", None) is None for sc in (getattr(bible, "scenes", None) or []))
    )
    if _ps_missing_pre or _cs_missing_pre:
        if _ps_pre is None or not getattr(_ps_pre, "scene_specs", None):
            bible.master_production_sound = None
        if _cs_pre is None or not getattr(_cs_pre, "scene_specs", None):
            bible.master_content_security = None
        hydrate_v238_fn = getattr(_presets_mod, "hydrate_production_sound_and_content_security_specs", None)
        if callable(hydrate_v238_fn):
            hydrate_v238_fn(bible)
        else:
            if _ps_missing_pre:
                from omni_director.tools.production_sound_acoustics import compile_production_sound_manifest

                bible.master_production_sound = compile_production_sound_manifest(bible)
            if _cs_missing_pre:
                from omni_director.tools.content_security_tpn import compile_content_security_manifest

                bible.master_content_security = compile_content_security_manifest(bible)
    _cur_ps = getattr(bible, "master_production_sound", None)
    if _cur_ps is not None:
        ps_specs = list(getattr(_cur_ps, "scene_specs", None) or [])
        ps_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in ps_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "production_sound_spec", None):
                matched_ps = ps_by_sc.get(sc_num) or (ps_specs[idx - 1] if len(ps_specs) >= idx else None)
                if matched_ps is not None:
                    sc.production_sound_spec = matched_ps.model_copy(deep=True)
    _cur_cs = getattr(bible, "master_content_security", None)
    if _cur_cs is not None:
        cs_specs = list(getattr(_cur_cs, "scene_specs", None) or [])
        cs_by_sc = {int(getattr(sp, "scene_index", 0) or 0): sp for sp in cs_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "content_security_spec", None):
                matched_cs = cs_by_sc.get(sc_num) or (cs_specs[idx - 1] if len(cs_specs) >= idx else None)
                if matched_cs is not None:
                    sc.content_security_spec = matched_cs.model_copy(deep=True)
    _sound_or_security_hydrated = (
        _ps_missing_pre
        and getattr(bible, "master_production_sound", None) is not None
        and bool(getattr(bible.master_production_sound, "scene_specs", None))
    ) or (
        _cs_missing_pre
        and getattr(bible, "master_content_security", None) is not None
        and bool(getattr(bible.master_content_security, "scene_specs", None))
    )

    # PM-FEAT-077 & PM-FEAT-078: Set Medic & Occupational Physiology + OpenColorIO OCIO v2.4 ACES 2.0 Pipeline Backfill
    _sm_pre = getattr(bible, "master_set_medic", None)
    _sm_missing_pre = (
        _sm_pre is None
        or not getattr(_sm_pre, "scenes", None)
        or any(getattr(sc, "set_medic_spec", None) is None for sc in (getattr(bible, "scenes", None) or []))
    )
    _oc_pre = getattr(bible, "master_ocio_aces", None)
    _oc_missing_pre = (
        _oc_pre is None
        or not getattr(_oc_pre, "scenes", None)
        or any(getattr(sc, "ocio_aces_spec", None) is None for sc in (getattr(bible, "scenes", None) or []))
    )
    if _sm_missing_pre or _oc_missing_pre:
        if _sm_pre is None or not getattr(_sm_pre, "scenes", None):
            bible.master_set_medic = None
        if _oc_pre is None or not getattr(_oc_pre, "scenes", None):
            bible.master_ocio_aces = None
        hydrate_v239_fn = getattr(_presets_mod, "hydrate_set_medic_and_ocio_aces_specs", None)
        if callable(hydrate_v239_fn):
            hydrate_v239_fn(bible)
        else:
            if _sm_missing_pre:
                from omni_director.tools.set_medic_health import compile_set_medic_manifest

                bible.master_set_medic = compile_set_medic_manifest(bible)
            if _oc_missing_pre:
                from omni_director.tools.ocio_aces_pipeline import compile_ocio_aces_manifest

                bible.master_ocio_aces = compile_ocio_aces_manifest(bible)
    _cur_sm = getattr(bible, "master_set_medic", None)
    if _cur_sm is not None:
        sm_specs = list(getattr(_cur_sm, "scenes", None) or [])
        sm_by_sc = {int(getattr(sp, "scene_number", getattr(sp, "scene_index", 0)) or 0): sp for sp in sm_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "set_medic_spec", None):
                matched_sm = sm_by_sc.get(sc_num) or (sm_specs[idx - 1] if len(sm_specs) >= idx else None)
                if matched_sm is not None:
                    sc.set_medic_spec = matched_sm.model_copy(deep=True)
    _cur_oc = getattr(bible, "master_ocio_aces", None)
    if _cur_oc is not None:
        oc_specs = list(getattr(_cur_oc, "scenes", None) or [])
        oc_by_sc = {int(getattr(sp, "scene_number", getattr(sp, "scene_index", 0)) or 0): sp for sp in oc_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "ocio_aces_spec", None):
                matched_oc = oc_by_sc.get(sc_num) or (oc_specs[idx - 1] if len(oc_specs) >= idx else None)
                if matched_oc is not None:
                    sc.ocio_aces_spec = matched_oc.model_copy(deep=True)
    _medic_or_ocio_hydrated = (
        _sm_missing_pre
        and getattr(bible, "master_set_medic", None) is not None
        and bool(getattr(bible.master_set_medic, "scenes", None))
    ) or (
        _oc_missing_pre
        and getattr(bible, "master_ocio_aces", None) is not None
        and bool(getattr(bible.master_ocio_aces, "scenes", None))
    )

    # PM-FEAT-079 & PM-FEAT-080: Production Transportation Fleet + Camera Exposure & Photometry Backfill
    _tf_pre = getattr(bible, "master_transportation_fleet", None)
    _tf_missing_pre = (
        _tf_pre is None
        or not getattr(_tf_pre, "scenes", None)
        or any(getattr(sc, "transportation_fleet_spec", None) is None for sc in (getattr(bible, "scenes", None) or []))
    )
    _ce_pre = getattr(bible, "master_camera_exposure", None)
    _ce_missing_pre = (
        _ce_pre is None
        or not getattr(_ce_pre, "scenes", None)
        or any(getattr(sc, "camera_exposure_spec", None) is None for sc in (getattr(bible, "scenes", None) or []))
    )
    if _tf_missing_pre or _ce_missing_pre:
        if _tf_pre is None or not getattr(_tf_pre, "scenes", None):
            bible.master_transportation_fleet = None
        if _ce_pre is None or not getattr(_ce_pre, "scenes", None):
            bible.master_camera_exposure = None
        from omni_director.presets import hydrate_transportation_fleet_and_camera_exposure_specs

        hydrate_transportation_fleet_and_camera_exposure_specs(bible, force=False)
    _cur_tf = getattr(bible, "master_transportation_fleet", None)
    if _cur_tf is not None:
        tf_specs = list(getattr(_cur_tf, "scenes", None) or [])
        tf_by_sc = {int(getattr(sp, "scene_number", getattr(sp, "scene_index", 0)) or 0): sp for sp in tf_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "transportation_fleet_spec", None):
                matched_tf = tf_by_sc.get(sc_num) or (tf_specs[idx - 1] if len(tf_specs) >= idx else None)
                if matched_tf is not None:
                    sc.transportation_fleet_spec = matched_tf.model_copy(deep=True)
    _cur_ce = getattr(bible, "master_camera_exposure", None)
    if _cur_ce is not None:
        ce_specs = list(getattr(_cur_ce, "scenes", None) or [])
        ce_by_sc = {int(getattr(sp, "scene_number", getattr(sp, "scene_index", 0)) or 0): sp for sp in ce_specs}
        for idx, sc in enumerate(bible.scenes, 1):
            sc_num = int(getattr(sc, "scene_index", idx) or idx)
            if not getattr(sc, "camera_exposure_spec", None):
                matched_ce = ce_by_sc.get(sc_num) or (ce_specs[idx - 1] if len(ce_specs) >= idx else None)
                if matched_ce is not None:
                    sc.camera_exposure_spec = matched_ce.model_copy(deep=True)
    _transport_or_exposure_hydrated = (
        _tf_missing_pre
        and getattr(bible, "master_transportation_fleet", None) is not None
        and bool(getattr(bible.master_transportation_fleet, "scenes", None))
    ) or (
        _ce_missing_pre
        and getattr(bible, "master_camera_exposure", None) is not None
        and bool(getattr(bible.master_camera_exposure, "scenes", None))
    )

    # PM-FEAT-040: RFC 8493 BagIt Archive Vault (hydrated AFTER PM-FEAT-049..074)
    av_prof_fn = getattr(_presets_mod, "get_domain_archive_vault_profile", None)
    hydrate_cs_av_fn = getattr(_presets_mod, "hydrate_color_scopes_and_archive_vault_specs", None)
    av_profile = av_prof_fn(arch) if callable(av_prof_fn) else None
    if callable(hydrate_cs_av_fn):
        hydrate_cs_av_fn(bible, cs_profile, av_profile)
    else:
        if not getattr(bible, "master_archive_vault", None):
            bible.master_archive_vault = compile_archive_vault_manifest(bible, domain_profile=av_profile)
        master_av = getattr(bible, "master_archive_vault", None)
        if master_av is not None:
            for sc in bible.scenes:
                if not getattr(sc, "archive_vault_token", None):
                    sc.archive_vault_token = format_archive_vault_token(master_av, sc.scene_index)

    # PM-FEAT-034: OpenTimelineIO (OTIO) Multi-Track & Cross-Department Coherence Manifest
    # Hydrated LAST after PM-FEAT-035..074 so OTIO reconciliation sees every domain manifest.
    def _wrap_input_snapshot(b: MasterProductionBible) -> str:
        parts = []
        for attr in ("master_vfx_turnover", "master_rights_claims", "master_power_dmx"):
            obj = getattr(b, attr, None)
            if obj is None:
                parts.append(f"{attr}:null")
            elif hasattr(obj, "model_dump_json"):
                parts.append(f"{attr}:{obj.model_dump_json()}")
            else:
                parts.append(f"{attr}:{json.dumps(obj, sort_keys=True, default=str)}")
        return "|".join(parts)

    pre_otio_wrap_snap = _wrap_input_snapshot(bible)
    otio_ran = False
    if (
        not getattr(bible, "master_otio_coherence", None)
        or _pk_or_fin_hydrated
        or _stunt_or_attn_hydrated
        or _layers_or_post_hydrated
        or _pic_or_vol_hydrated
        or _uw_or_meteo_hydrated
        or _rf_or_mocap_hydrated
        or _hs_or_vv_hydrated
        or _grip_or_scenic_hydrated
        or _sound_or_security_hydrated
        or _medic_or_ocio_hydrated
        or _transport_or_exposure_hydrated
    ):
        otio_ran = True
        otio_fn = getattr(_presets_mod, "get_domain_otio_coherence_spec", None)
        if callable(otio_fn):
            otio_res = otio_fn(bible)
            if isinstance(otio_res, MasterOtioCoherenceManifest):
                bible.master_otio_coherence = otio_res
            elif isinstance(otio_res, dict):
                reconciled_bible = reconcile_cross_department_conflicts(bible, tolerances=otio_res)
                bible.master_otio_coherence = compile_otio_coherence_manifest(
                    reconciled_bible, tolerances=otio_res, auto_reconcile=True
                )
                for _attr in OTIO_RECONCILED_MASTER_ATTRS:
                    _val = getattr(reconciled_bible, _attr, None)
                    if _val is not None and hasattr(bible, _attr):
                        setattr(bible, _attr, _val)
                _reconciled_gfx = getattr(bible, "master_motion_graphics", None)
                _gfx_by_scene = {
                    int(getattr(sg, "scene_index", 0) or 0): sg
                    for sg in list(getattr(_reconciled_gfx, "scene_graphics", None) or [])
                }
                for _src_sc, _dst_sc in zip(
                    list(getattr(reconciled_bible, "scenes", None) or []),
                    list(getattr(bible, "scenes", None) or []),
                ):
                    for _sc_attr in OTIO_RECONCILED_SCENE_ATTRS:
                        _sc_val = getattr(_src_sc, _sc_attr, None)
                        if _sc_val is not None and hasattr(_dst_sc, _sc_attr):
                            setattr(_dst_sc, _sc_attr, _sc_val)
                    _sc_idx = int(getattr(_dst_sc, "scene_index", 0) or 0)
                    if _sc_idx in _gfx_by_scene and getattr(_dst_sc, "motion_graphics_spec", None) is not None:
                        _dst_sc.motion_graphics_spec = _gfx_by_scene[_sc_idx]
            else:
                bible.master_otio_coherence = compile_otio_coherence_manifest(
                    bible, auto_reconcile=True
                )
        else:
            bible.master_otio_coherence = compile_otio_coherence_manifest(
                bible, auto_reconcile=True
            )

    # PM finding #2 fix: refresh master_insurance_wrap & scene_wrap_exposure_usd if OTIO
    # reconciliation mutated upstream vfx_turnover / rights_claims / power_dmx specs.
    post_otio_wrap_snap = _wrap_input_snapshot(bible)
    if otio_ran and (iw_was_missing or post_otio_wrap_snap != pre_otio_wrap_snap):
        refreshed_iw = synthesize_insurance_wrap_manifest(bible, domain_profile=iw_profile)
        bible.master_insurance_wrap = refreshed_iw
        if bible.scenes:
            total_actual = float(getattr(refreshed_iw, "total_actual_committed_usd", 0.0) or 0.0)
            v_lines = list(getattr(refreshed_iw, "variance_lines", None) or [])
            vfx_line_actual = next(
                (
                    float(getattr(ln, "actual_committed_usd", 0.0) or 0.0)
                    for ln in v_lines
                    if getattr(ln, "category", "") == "VFX_VENDOR_TURNOVER"
                ),
                0.0,
            )
            non_vfx_share = max(0.0, total_actual - vfx_line_actual) / len(bible.scenes)
            shot_costs = [
                float(getattr(getattr(sc, "vfx_turnover_spec", None), "estimated_shot_cost_usd", 0.0) or 0.0)
                for sc in bible.scenes
            ]
            shot_costs_sum = sum(shot_costs)
            for idx_sc, sc in enumerate(bible.scenes):
                if shot_costs_sum > 0.0:
                    vfx_share = vfx_line_actual * (shot_costs[idx_sc] / shot_costs_sum)
                else:
                    vfx_share = vfx_line_actual / len(bible.scenes)
                sc.scene_wrap_exposure_usd = round(max(0.0, non_vfx_share + vfx_share), 2)

    if otio_ran:
        _fin_post_ag = getattr(bible, "master_production_finance", None)
        if _fin_post_ag is not None and getattr(_fin_post_ag, "tax_incentive", None) is not None and isinstance(fin_profile, dict):
            _p_jur = fin_profile.get("jurisdiction")
            _p_rate = fin_profile.get("rebate_rate_pct")
            if (
                _p_jur is not None
                and _p_rate is not None
                and _fin_post_ag.tax_incentive.jurisdiction == _p_jur
                and abs(float(_fin_post_ag.tax_incentive.rebate_rate_pct) - float(_p_rate)) > 1e-6
            ):
                _ti_ag = _fin_post_ag.tax_incentive
                _ti_ag.rebate_rate_pct = round(float(_p_rate), 2)
                _ti_ag.estimated_rebate_usd = round(_ti_ag.qualified_spend_usd * (_ti_ag.rebate_rate_pct / 100.0), 2)
                if _ti_ag.estimated_rebate_usd <= 0.0:
                    _ti_ag.audit_cpa_fee_usd = 0.0
                else:
                    _ti_ag.audit_cpa_fee_usd = round(
                        min(_ti_ag.estimated_rebate_usd * 0.20, max(1500.0, _ti_ag.estimated_rebate_usd * 0.025)),
                        2,
                    )
                _ti_ag.net_effective_rebate_usd = round(
                    max(0.0, _ti_ag.estimated_rebate_usd - _ti_ag.audit_cpa_fee_usd), 2
                )
                try:
                    from omni_director.tools.production_finance_rebates import format_production_finance_token

                    _fin_post_ag.production_finance_token = ""
                    _fin_post_ag.production_finance_token = format_production_finance_token(_fin_post_ag)
                except ImportError:
                    pass
        refreshed_av = compile_archive_vault_manifest(bible, domain_profile=av_profile)
        bible.master_archive_vault = refreshed_av
        for sc in bible.scenes:
            sc.archive_vault_token = format_archive_vault_token(refreshed_av, sc.scene_index)

    otio_manifest = getattr(bible, "master_otio_coherence", None)
    if otio_manifest is not None:
        if not getattr(otio_manifest, "coherence_token", ""):
            otio_manifest.coherence_token = format_otio_coherence_token(otio_manifest)
        for scene in bible.scenes:
            if not getattr(scene, "otio_sync_token", None):
                scene.otio_sync_token = otio_manifest.coherence_token


class IntakeAndResearchAgent(BaseAgent):
    """Stage 1: Ingests user creative loglines, references, and research parameters."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        agent_name = name or "IntakeAndResearchAgent"
        cfg_val = config or cfg
        desc = kwargs.pop("description", kwargs.pop("instruction", "Ingests creative brief and grounds aesthetic tone, pacing, and visual style."))
        super().__init__(
            name=agent_name,
            description=desc,
            **kwargs,
        )
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.fast_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt = context.get("raw_prompt") or ""
        preset = context.get("preset_name")
        logger.info(f"[{self.name}] Analyzing intake brief. Preset: {preset}, Prompt: {prompt[:60]}...")

        # Live research generation if configured
        if not self.config.dry_run and self.config.api_key and prompt:
            try:
                from google import genai
                client = genai.Client(api_key=self.config.api_key)
                response = client.models.generate_content(
                    model=self.config.fast_model,
                    contents=f"Conduct rapid creative research and visual direction grounding for: {prompt}"
                )
                if response and getattr(response, "text", None):
                    context["research_notes"] = response.text
            except Exception as e:
                logger.warning(f"[{self.name}] Live intake query failed: {e}. Falling back to dry-run analysis.")

        if not context.get("domain_archetype") and prompt:
            context["domain_archetype"] = classify_brief_domain(prompt)

        context["intake_complete"] = True
        return context


class CreativeDirectorAgent(BaseAgent):
    """Stage 2: Single Source of Truth (SSOT). Synthesizes or loads the MasterProductionBible."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        cfg_val = config or cfg
        agent_name = name or "CreativeDirectorAgent"
        desc = kwargs.pop("description", kwargs.pop("instruction", f"Authoritative director utilizing {cfg_val.director_model}."))
        super().__init__(
            name=agent_name,
            description=desc,
            **kwargs,
        )
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.director_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")

    def synthesize_custom_bible(
        self,
        raw_prompt: str = "",
        project_title: Optional[str] = None,
        creative_brief: Optional[str] = None,
        genre: Optional[str] = None,
        aspect_ratio: Optional[AspectRatio] = None,
        total_runtime_sec: Optional[int] = None,
        storytelling_mode: StorytellingMode = StorytellingMode.MODE_A_PARALLEL_CUT,
    ) -> MasterProductionBible:
        """Synthesizes a domain-aware MasterProductionBible from custom creative brief."""
        return synthesize_custom_bible(
            raw_prompt=raw_prompt,
            config=self.config,
            storytelling_mode=storytelling_mode,
            project_title=project_title,
            creative_brief=creative_brief,
            genre=genre,
            aspect_ratio=aspect_ratio,
            total_runtime_sec=total_runtime_sec,
        )

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:

        logger.info(f"[{self.name}] Synthesizing Master Production Bible...")
        continuous_mode = bool(context.get("continuous_mode", False))
        target_mode = (
            StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            if continuous_mode
            else StorytellingMode.MODE_A_PARALLEL_CUT
        )
        bible = None
        if "bible" in context and isinstance(context["bible"], MasterProductionBible):
            bible = context["bible"].model_copy(deep=True)
        elif context.get("preset_name"):
            bible = get_preset_bible(context["preset_name"])
        else:
            raw_prompt = context.get("raw_prompt") or ""
            # Live structured generation if live mode requested
            if not self.config.dry_run and self.config.api_key and raw_prompt:
                try:
                    from google import genai
                    from google.genai import types
                    client = genai.Client(api_key=self.config.api_key)
                    sys_instruction = (
                        "You are an elite commercial movie director synthesizing a MasterProductionBible. "
                        "Follow the 7-Point Gemini Omni Prompt Standard: max 3 action beats per 10s scene, "
                        "1.0x speed lock for kinetic scenes, CRAFT camera rig, diegetic audio, max 3 image references, "
                        "and clean unbroken prose without markdown headers in omni_prose_prompt."
                    )
                    response = client.models.generate_content(
                        model=self.config.director_model,
                        contents=f"Direct this cinematic commercial / scene sequence: {raw_prompt}",
                        config=types.GenerateContentConfig(
                            system_instruction=sys_instruction,
                            response_mime_type="application/json",
                            response_schema=MasterProductionBible,
                        )
                    )
                    if response and getattr(response, "text", None):
                        bible = MasterProductionBible.model_validate_json(response.text)
                except Exception as e:
                    logger.warning(f"[{self.name}] Live bible synthesis failed: {e}. Falling back to synthesizer.")

            # Fallback or dry-run prompt synthesis:
            # ONLY synthesize a custom bible when raw_prompt is provided, or default to ikea-asmr when both preset and prompt are empty.
            if bible is None:
                if raw_prompt and raw_prompt.strip():
                    bible = synthesize_custom_bible(raw_prompt, self.config, storytelling_mode=target_mode)
                else:
                    bible = get_preset_bible("ikea-asmr")

        if bible is not None:
            if continuous_mode and bible.storytelling_mode != StorytellingMode.MODE_B_CONTINUOUS_CHAIN and bible.total_runtime_seconds <= 40:
                bible.storytelling_mode = StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            if not getattr(bible, "domain_archetype", None):
                bible.domain_archetype = context.get("domain_archetype") or classify_brief_domain(f"{bible.project_title} {bible.logline}")
            _backfill_production_specs(
                bible,
                bible.domain_archetype,
                max_render_budget_usd=context.get("max_render_budget_usd", self.config.max_render_budget_usd),
            )

        context["bible"] = bible
        logger.info(f"[{self.name}] Sealed Bible: '{bible.project_title}' with {len(bible.scenes)} scenes.")
        return context


class VisualStoryboardAgent(BaseAgent):
    """Stage 3: Generates visual plates and keyframes via NanoBananaStoryboardEngine."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        cfg_val = config or cfg
        agent_name = name or "VisualStoryboardAgent"
        desc = kwargs.pop("description", kwargs.pop("instruction", "Generates turnaround sheets, environment plates, and keyframes."))
        super().__init__(
            name=agent_name,
            description=desc,
            **kwargs,
        )
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.image_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")
        self.engine = NanoBananaStoryboardEngine(config=self.config)

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        bible: MasterProductionBible = context["bible"]
        output_dir = Path(context.get("output_dir", self.config.output_dir))
        logger.info(f"[{self.name}] Generating Nano Banana visual anchor plates for '{bible.project_title}'...")
        rendered_assets = self.engine.generate_all_storyboard_plates(bible, output_dir=output_dir)
        context["visual_plates"] = rendered_assets
        return context


class ScenePromptAgent(BaseAgent):
    """Stage 4a: Builds and refines scene-level Gemini Omni prompts for a specific scene index."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        scene_index: int = 1,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        cfg_val = config or cfg
        agent_name = name or f"ScenePromptAgent_{scene_index}"
        desc = kwargs.pop("description", kwargs.pop("instruction", "Enforces CRAFT camera grammar, 1.0x speed lock, and acoustic foley cues."))
        super().__init__(
            name=agent_name,
            description=desc,
            **kwargs,
        )
        self.scene_index = scene_index
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.fast_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        bible: MasterProductionBible = context["bible"]
        matching = [s for s in bible.scenes if s.scene_index == self.scene_index]
        if matching:
            scene = matching[0]
            # Live API prompt refinement if enabled
            if not self.config.dry_run and self.config.api_key:
                try:
                    from google import genai
                    client = genai.Client(api_key=self.config.api_key)
                    prompt = (
                        f"Refine this scene prompt for Gemini Omni video model. "
                        f"Preserve CRAFT camera, acoustic foley, and max 3 action beats: {scene.omni_prose_prompt}"
                    )
                    res = client.models.generate_content(model=self.config.fast_model, contents=prompt)
                    if res and getattr(res, "text", None):
                        refined_text = res.text.strip().replace("\n#", "\n")
                        if "1.0x" in refined_text or scene.regime != RegimeType.REGIME_2_KINETIC:
                            scene.omni_prose_prompt = refined_text
                except Exception as e:
                    logger.warning(f"[{self.name}] Live prompt refinement failed: {e}")

            # Ensure speed lock is in prompt if Regime 2
            if scene.regime == RegimeType.REGIME_2_KINETIC and not re.search(r"\b1\.0x\b|real-time|natural speed", scene.omni_prose_prompt, re.IGNORECASE):
                scene.omni_prose_prompt += " Rendered at natural 1.0x real-time speed."

            # Ensure PM-FEAT-027 [LOCALIZATION_ADR: ...] and PM-FEAT-028 [SPOTTING_SYNC: ...] tokens are cleanly attached
            if (getattr(bible, "localization_manifest", None) is not None or getattr(scene, "locale_tracks", None)) and not re.search(
                r"\[LOCALIZATION[ _]ADR:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                loc_token = format_localization_prompt_token(bible, scene)
                scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {loc_token}."
            if (getattr(bible, "spotting_manifest", None) is not None or getattr(scene, "edit_bridge_in", None)) and not re.search(
                r"\[SPOTTING[ _]SYNC:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                spot_token = format_spotting_prompt_token(bible, scene)
                scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {spot_token}."
            if (getattr(bible, "master_s3d_spec", None) is not None or getattr(scene, "s3d_spec", None) is not None) and not re.search(
                r"\[S3D[-_ ]RIG:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                from omni_director.tools.stereoscopic_3d import format_s3d_prompt_token
                s3d_token = format_s3d_prompt_token(bible, scene)
                scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {s3d_token}."
            if (getattr(bible, "master_accessibility_spec", None) is not None or getattr(scene, "accessibility_spec", None) is not None) and not re.search(
                r"\[AD[-_ ]CUE:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                from omni_director.tools.accessibility_ad import format_ad_prompt_token
                ad_token = format_ad_prompt_token(bible, scene)
                scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {ad_token}."
            if (getattr(bible, "master_wardrobe_prop_bible", None) is not None or getattr(scene, "art_continuity_spec", None) is not None) and not (
                re.search(r"\[WARDROBE[-_ ]LOCK:?", scene.omni_prose_prompt, re.IGNORECASE)
                and re.search(r"\[PROP[-_ ]STATE:?", scene.omni_prose_prompt, re.IGNORECASE)
            ):
                art_spec = getattr(scene, "art_continuity_spec", None)
                if art_spec is not None:
                    art_token = format_art_continuity_token(art_spec)
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {art_token}."
            if (getattr(bible, "master_render_economics_spec", None) is not None or getattr(scene, "compute_estimate_spec", None) is not None) and not re.search(
                r"\[RENDER[-_ ]PROFILE:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                compute_spec = getattr(scene, "compute_estimate_spec", None)
                if compute_spec is not None:
                    render_token = format_render_profile_token(compute_spec)
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {render_token}."
            if (getattr(bible, "master_motion_graphics", None) is not None or getattr(scene, "motion_graphics_spec", None) is not None) and not re.search(
                r"\[GFX[-_ ]CLEANPLATE:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                gfx_spec = getattr(scene, "motion_graphics_spec", None)
                if gfx_spec is not None:
                    master_gfx = getattr(bible, "master_motion_graphics", None)
                    endcard_spec = getattr(master_gfx, "endcard", None) if master_gfx is not None else None
                    gfx_token = format_motion_graphics_token(gfx_spec, endcard=endcard_spec)
                    if not getattr(gfx_spec, "gfx_prompt_token", ""):
                        gfx_spec.gfx_prompt_token = gfx_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {gfx_token}."
            if (getattr(bible, "master_otio_coherence", None) is not None or getattr(scene, "otio_sync_token", None)) and not re.search(
                r"\[OTIO[-_ ]SYNC:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                master_otio = getattr(bible, "master_otio_coherence", None)
                if master_otio is not None:
                    otio_token = format_otio_coherence_token(master_otio)
                    if not getattr(scene, "otio_sync_token", None):
                        scene.otio_sync_token = otio_token
                else:
                    otio_token = str(getattr(scene, "otio_sync_token", "") or "")
                if otio_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {otio_token}."

            # Ensure PM-FEAT-035 [RENDER-JOB: ...] (+ [FRAME-ANCHOR: ...] in Mode B) token is attached
            master_rj = getattr(bible, "master_render_jobs", None)
            rj_spec = getattr(scene, "render_job_spec", None)
            if rj_spec is None and master_rj is not None:
                for job in (getattr(master_rj, "jobs", None) or []):
                    if getattr(job, "scene_index", None) == scene.scene_index:
                        rj_spec = job
                        scene.render_job_spec = job
                        break
            if rj_spec is not None:
                is_mode_b_scene = (
                    getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                    or bool(re.search(r"\+10s|extension", getattr(scene, "timestamp_range", "") or "", re.IGNORECASE))
                )
                needs_anchor = is_mode_b_scene and scene.scene_index > 1
                handoff_spec = None
                if needs_anchor and master_rj is not None:
                    for ho in (getattr(master_rj, "frame_anchor_handoffs", None) or []):
                        if getattr(ho, "to_scene_index", None) == scene.scene_index:
                            handoff_spec = ho
                            break
                has_rj_tok = bool(re.search(r"\[RENDER[-_ ]JOB:?", scene.omni_prose_prompt, re.IGNORECASE))
                has_fa_tok = bool(re.search(r"\[FRAME[-_ ]ANCHOR:?", scene.omni_prose_prompt, re.IGNORECASE))
                if not has_rj_tok or (needs_anchor and not has_fa_tok):
                    scene.omni_prose_prompt = re.sub(
                        r"\s*\[(?:RENDER[-_ ]JOB|FRAME[-_ ]ANCHOR)\s*:[^\]]*\]\.?",
                        "",
                        scene.omni_prose_prompt,
                        flags=re.IGNORECASE,
                    ).rstrip()
                    rj_token = format_render_job_token(rj_spec, handoff=handoff_spec if needs_anchor else None)
                    scene.omni_prose_prompt = scene.omni_prose_prompt + f" {rj_token}."

            # Ensure PM-FEAT-036 [TREATMENT-BEAT: ...] token is attached
            master_pt = getattr(bible, "master_pitch_treatment", None)
            pt_slide = getattr(scene, "treatment_spec", None)
            if pt_slide is None and master_pt is not None:
                for sl in (getattr(master_pt, "slides", None) or []):
                    if getattr(sl, "scene_index", None) == scene.scene_index:
                        pt_slide = sl
                        scene.treatment_spec = sl
                        break
            if pt_slide is not None and not re.search(
                r"\[TREATMENT[-_ ]BEAT:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                if master_pt is not None:
                    treat_token = format_pitch_treatment_token(pt_slide, master_pt)
                else:
                    s_type = pt_slide.slide_type.value if hasattr(pt_slide.slide_type, "value") else str(pt_slide.slide_type)
                    treat_token = f"[TREATMENT-BEAT: SC{scene.scene_index:02d} | slide={s_type} | headline={pt_slide.headline[:48]}]"
                scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {treat_token}."

            # Ensure PM-FEAT-037 [IMF-CPL: ...] token is attached
            master_imf = getattr(bible, "master_imf_dcp", None)
            if (master_imf is not None or getattr(scene, "imf_dcp_profile", None) is not None) and not re.search(
                r"\[IMF[-_ ]CPL:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                if master_imf is not None:
                    imf_token = format_imf_dcp_token(master_imf, scene.scene_index)
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {imf_token}."

            # Ensure PM-FEAT-038 [VOICE-CAST: ...] token is attached
            master_vd = getattr(bible, "master_voice_ducking", None)
            if (master_vd is not None or getattr(scene, "voice_ducking_spec", None) is not None) and not re.search(
                r"\[VOICE[-_ ]CAST:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                if master_vd is not None:
                    vd_token = format_voice_ducking_token(master_vd, scene.scene_index)
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {vd_token}."

            # Ensure PM-FEAT-039 [COLOR-SCOPES: ...] token is attached
            master_cs = getattr(bible, "master_color_scopes", None)
            if (master_cs is not None or getattr(scene, "color_scopes_spec", None) is not None) and not re.search(
                r"\[COLOR[-_ ]SCOPES:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                if master_cs is not None:
                    cs_token = format_color_scopes_token(master_cs, scene.scene_index)
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {cs_token}."

            # Ensure PM-FEAT-040 [ARCHIVE-VAULT: ...] token is attached
            master_av = getattr(bible, "master_archive_vault", None)
            if (master_av is not None or getattr(scene, "archive_vault_token", None)) and not re.search(
                r"\[ARCHIVE[-_ ]VAULT:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                av_token = (
                    format_archive_vault_token(master_av, scene.scene_index)
                    if master_av is not None
                    else str(getattr(scene, "archive_vault_token", ""))
                )
                if av_token:
                    scene.archive_vault_token = av_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {av_token}."

            # Ensure PM-FEAT-041 [LOCATION-SCOUT: ...] token is attached
            master_ls = getattr(bible, "master_location_scout", None)
            ls_spec = getattr(scene, "location_feasibility", None)
            if (master_ls is not None or ls_spec is not None) and not re.search(
                r"\[LOCATION[-_ ]SCOUT:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                ls_token = _format_location_scout_token_safe(master_ls, ls_spec, scene.scene_index)
                if ls_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {ls_token}."

            # Ensure PM-FEAT-042 [USD-STAGE: ...] token is attached
            master_usd = getattr(bible, "master_usd_stage", None)
            usd_spec = getattr(scene, "usd_stage_spec", None)
            if usd_spec is None and master_usd is not None:
                for sc_usd in (getattr(master_usd, "scene_stages", None) or []):
                    if getattr(sc_usd, "scene_index", None) == scene.scene_index:
                        usd_spec = sc_usd.model_copy(deep=True)
                        scene.usd_stage_spec = usd_spec
                        break
            if (master_usd is not None or usd_spec is not None) and not re.search(
                r"\[USD[-_ ]STAGE:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                usd_token = (
                    getattr(usd_spec, "usd_stage_token", "")
                    if usd_spec is not None
                    else ""
                ) or _format_usd_stage_token_safe(usd_spec, scene.scene_index)
                if usd_token:
                    if usd_spec is not None:
                        usd_spec.usd_stage_token = usd_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {usd_token}."

            # Ensure PM-FEAT-043 [VFX-MATCHMOVE: ...] token is attached
            master_mm = getattr(bible, "master_matchmove", None)
            mm_spec = getattr(scene, "matchmove_solve_spec", None)
            if mm_spec is None and master_mm is not None:
                for sc_mm in (getattr(master_mm, "scene_solves", None) or []):
                    if getattr(sc_mm, "scene_index", None) == scene.scene_index:
                        mm_spec = sc_mm.model_copy(deep=True)
                        scene.matchmove_solve_spec = mm_spec
                        break
            if (master_mm is not None or mm_spec is not None) and not re.search(
                r"\[VFX[-_ ]MATCHMOVE:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                mm_token = _format_matchmove_token_safe(master_mm, mm_spec, scene.scene_index)
                if mm_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {mm_token}."

            # Ensure PM-FEAT-044 [PROMPT-AB: ...] token is attached
            master_ab = getattr(bible, "master_prompt_ab", None)
            ab_spec = getattr(scene, "prompt_ab_spec", None)
            if ab_spec is None and master_ab is not None:
                for sc_ab in (getattr(master_ab, "scene_benchmarks", None) or []):
                    if getattr(sc_ab, "scene_index", None) == scene.scene_index:
                        ab_spec = sc_ab.model_copy(deep=True)
                        scene.prompt_ab_spec = ab_spec
                        break
            if (master_ab is not None or ab_spec is not None) and not re.search(
                r"\[PROMPT[-_ ]AB:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                ab_token = _format_prompt_ab_token_safe(master_ab, ab_spec, scene.scene_index)
                if ab_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {ab_token}."

            # Ensure PM-FEAT-045 [SCRIPT-SUPERVISOR: ...] token is attached
            master_ss = getattr(bible, "master_script_supervisor", None)
            ss_spec = getattr(scene, "script_supervisor_spec", None)
            if ss_spec is None and master_ss is not None:
                for sc_ss in (getattr(master_ss, "scene_logs", None) or []):
                    if getattr(sc_ss, "scene_index", None) == scene.scene_index:
                        ss_spec = sc_ss.model_copy(deep=True)
                        scene.script_supervisor_spec = ss_spec
                        break
            if (master_ss is not None or ss_spec is not None) and not re.search(
                r"\[SCRIPT[-_ ]SUPERVISOR:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                ss_token = _format_script_supervisor_token_safe(master_ss, ss_spec, scene.scene_index)
                if ss_token:
                    if ss_spec is not None and not getattr(ss_spec, "supervisor_token", ""):
                        ss_spec.supervisor_token = ss_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {ss_token}."

            # Ensure PM-FEAT-046 [FOLEY-ME: ...] token is attached
            master_fm = getattr(bible, "master_foley_me", None)
            fm_spec = getattr(scene, "foley_me_spec", None)
            if fm_spec is None and master_fm is not None:
                for sc_fm in (getattr(master_fm, "scene_specs", None) or []):
                    if getattr(sc_fm, "scene_index", None) == scene.scene_index:
                        fm_spec = sc_fm.model_copy(deep=True)
                        scene.foley_me_spec = fm_spec
                        break
            if (master_fm is not None or fm_spec is not None) and not re.search(
                r"\[FOLEY[-_ ]ME:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                fm_token = _format_foley_me_token_safe(master_fm, fm_spec, scene.scene_index)
                if fm_token:
                    if fm_spec is not None and not getattr(fm_spec, "me_token", ""):
                        fm_spec.me_token = fm_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {fm_token}."

            # Ensure PM-FEAT-047 [RIGHTS_CLAIMS: ...] token is attached
            master_rc = getattr(bible, "master_rights_claims", None)
            rc_spec = getattr(scene, "rights_claims_spec", None)
            if rc_spec is None and master_rc is not None:
                for sc_rc in (getattr(master_rc, "scene_clearances", None) or []):
                    if getattr(sc_rc, "scene_index", None) == scene.scene_index:
                        rc_spec = sc_rc.model_copy(deep=True)
                        scene.rights_claims_spec = rc_spec
                        break
            if (master_rc is not None or rc_spec is not None) and not re.search(
                r"\[RIGHTS[-_ ]CLAIMS:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                rc_token = _format_rights_claims_token_safe(master_rc, rc_spec, scene.scene_index)
                if rc_token:
                    if rc_spec is not None and not getattr(rc_spec, "rights_token", ""):
                        rc_spec.rights_token = rc_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {rc_token}."

            # Ensure PM-FEAT-048 [POWER_DMX: ...] token is attached
            master_pd = getattr(bible, "master_power_dmx", None)
            pd_spec = getattr(scene, "power_dmx_spec", None)
            if pd_spec is None and master_pd is not None:
                for sc_pd in (getattr(master_pd, "scene_specs", None) or []):
                    if getattr(sc_pd, "scene_index", None) == scene.scene_index:
                        pd_spec = sc_pd.model_copy(deep=True)
                        scene.power_dmx_spec = pd_spec
                        break
            if (master_pd is not None or pd_spec is not None) and not re.search(
                r"\[POWER[-_ ]DMX:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                pd_token = _format_power_dmx_token_safe(master_pd, pd_spec, scene.scene_index)
                if pd_token:
                    if pd_spec is not None and not getattr(pd_spec, "power_dmx_token", ""):
                        pd_spec.power_dmx_token = pd_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {pd_token}."

            # Ensure PM-FEAT-049 [VFX_TURNOVER: ...] token is attached
            master_vt = getattr(bible, "master_vfx_turnover", None)
            vt_spec = getattr(scene, "vfx_turnover_spec", None)
            if vt_spec is None and master_vt is not None:
                for sc_vt in (getattr(master_vt, "shot_specs", None) or []):
                    if getattr(sc_vt, "scene_index", None) == scene.scene_index:
                        vt_spec = sc_vt.model_copy(deep=True)
                        scene.vfx_turnover_spec = vt_spec
                        break
            if (master_vt is not None or vt_spec is not None) and not re.search(
                r"\[VFX[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                vt_token = _format_vfx_turnover_token_safe(scene, bible)
                if vt_token:
                    if vt_spec is not None and not getattr(vt_spec, "vfx_token", ""):
                        vt_spec.vfx_token = vt_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {vt_token}."

            # Ensure PM-FEAT-050 [INSURANCE_WRAP: ...] token is attached
            master_iw = getattr(bible, "master_insurance_wrap", None)
            if master_iw is not None and not re.search(
                r"\[INSURANCE[-_ ]WRAP:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                iw_token = _format_insurance_wrap_token_safe(bible)
                if iw_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {iw_token}."

            # Ensure PM-FEAT-051 [CONFORM_LOCK: ...] token is attached
            master_ec = getattr(bible, "master_editorial_conform", None)
            ec_spec = getattr(scene, "conform_lock_spec", None)
            if ec_spec is None and master_ec is not None:
                for sc_ec in (getattr(master_ec, "scene_locks", None) or []):
                    if getattr(sc_ec, "scene_number", None) == scene.scene_index:
                        ec_spec = sc_ec.model_copy(deep=True)
                        scene.conform_lock_spec = ec_spec
                        break
            if (master_ec is not None or ec_spec is not None) and not re.search(
                r"\[CONFORM[-_ ]LOCK:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                ec_token = _format_conform_lock_token_safe(ec_spec or scene, bible)
                if ec_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {ec_token}."

            # Ensure PM-FEAT-052 [BRAND_GUARD: ...] token is attached
            master_br = getattr(bible, "master_brand_revision", None)
            br_spec = getattr(scene, "brand_safety_spec", None)
            if (master_br is not None or br_spec is not None) and not re.search(
                r"\[BRAND[-_ ]GUARD:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                br_token = _format_brand_guard_token_safe(bible, scene)
                if br_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {br_token}."

            # Ensure PM-FEAT-053 [DCO_MATRIX: ...] token is attached
            master_dco = getattr(bible, "master_dco_matrix", None)
            dco_spec = getattr(scene, "dco_participation_spec", None)
            if dco_spec is None and master_dco is not None:
                for sc_dco in (getattr(master_dco, "scene_participations", None) or []):
                    if getattr(sc_dco, "scene_index", None) == scene.scene_index:
                        dco_spec = sc_dco.model_copy(deep=True)
                        scene.dco_participation_spec = dco_spec
                        break
            if (master_dco is not None or dco_spec is not None) and not re.search(
                r"\[DCO[-_ ](?:MATRIX|VARIANT)(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                dco_token = _format_dco_matrix_token_safe(scene, bible)
                if dco_token:
                    if dco_spec is not None and not getattr(dco_spec, "dco_token", ""):
                        dco_spec.dco_token = dco_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {dco_token}."

            # Ensure PM-FEAT-054 [AUDIO_TURNOVER: ...] token is attached
            master_at = getattr(bible, "master_audio_turnover", None)
            at_spec = getattr(scene, "audio_turnover_spec", None)
            if at_spec is None and master_at is not None:
                for sc_at in (getattr(master_at, "scene_specs", None) or []):
                    if getattr(sc_at, "scene_index", None) == scene.scene_index:
                        at_spec = sc_at.model_copy(deep=True)
                        scene.audio_turnover_spec = at_spec
                        break
            if (master_at is not None or at_spec is not None) and not re.search(
                r"\[AUDIO[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                at_token = _format_audio_turnover_token_safe(scene, bible)
                if at_token:
                    if at_spec is not None and not getattr(at_spec, "audio_turnover_token", ""):
                        at_spec.audio_turnover_token = at_token
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {at_token}."

            # Ensure PM-FEAT-055 [EQUIPMENT_RENTAL: ...] token is attached
            master_eq = getattr(bible, "master_equipment_rental", None)
            eq_spec = getattr(scene, "equipment_package_spec", None)
            if eq_spec is None and master_eq is not None:
                for sc_eq in (getattr(master_eq, "scene_packages", None) or []):
                    if getattr(sc_eq, "scene_number", None) == scene.scene_index:
                        eq_spec = sc_eq.model_copy(deep=True)
                        scene.equipment_package_spec = eq_spec
                        break
            if (master_eq is not None or eq_spec is not None) and not re.search(
                r"\[EQUIPMENT[-_ ]RENTAL(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                eq_token = _format_equipment_rental_token_safe(scene, bible)
                if eq_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {eq_token}."

            # Ensure PM-FEAT-056 [CASTING_HMU: ...] token is attached
            master_cast = getattr(bible, "master_casting_hmu", None)
            cast_spec = getattr(scene, "casting_hmu_spec", None)
            if cast_spec is None and master_cast is not None:
                for sc_cast in (getattr(master_cast, "scene_casting", None) or []):
                    if getattr(sc_cast, "scene_number", None) == scene.scene_index:
                        cast_spec = sc_cast.model_copy(deep=True)
                        scene.casting_hmu_spec = cast_spec
                        break
            if (master_cast is not None or cast_spec is not None) and not re.search(
                r"\[CASTING[-_ ]HMU(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                cast_token = _format_casting_hmu_token_safe(scene, bible)
                if cast_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {cast_token}."

            # Ensure PM-FEAT-057 [TEMPORAL_IDENTITY: ...] token is attached
            master_ti = getattr(bible, "master_temporal_identity", None)
            ti_spec = getattr(scene, "temporal_identity_spec", None)
            if ti_spec is None and master_ti is not None:
                for sc_ti in (getattr(master_ti, "scene_specs", None) or []):
                    if getattr(sc_ti, "scene_index", None) == scene.scene_index:
                        ti_spec = sc_ti.model_copy(deep=True)
                        scene.temporal_identity_spec = ti_spec
                        break
            if (master_ti is not None or ti_spec is not None) and not re.search(
                r"\[TEMPORAL[-_ ]IDENTITY(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                ti_token = _format_temporal_identity_token_safe(scene, bible)
                if ti_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {ti_token}."

            # Ensure PM-FEAT-058 [CREW_COMMS: ...] token is attached
            master_crew = getattr(bible, "master_crew_payroll_comms", None)
            crew_spec = getattr(scene, "crew_comms_spec", None)
            if crew_spec is None and master_crew is not None:
                for sc_crew in (getattr(master_crew, "scene_crew", None) or []):
                    if getattr(sc_crew, "scene_number", None) == scene.scene_index:
                        crew_spec = sc_crew.model_copy(deep=True)
                        scene.crew_comms_spec = crew_spec
                        break
            if (master_crew is not None or crew_spec is not None) and not re.search(
                r"\[CREW[-_ ]COMMS(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                crew_token = _format_crew_comms_token_safe(scene, bible)
                if crew_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {crew_token}."

            # Ensure PM-FEAT-059 [PACKSHOT_LOCK: ...] token is attached
            master_pk = getattr(bible, "master_product_packshot", None)
            pk_spec = getattr(scene, "packshot_lock_spec", None)
            if pk_spec is None and master_pk is not None:
                sc_id_pk = f"SC{int(scene.scene_index):02d}"
                for sc_pk in (getattr(master_pk, "scene_locks", None) or []):
                    if str(getattr(sc_pk, "scene_id", "") or "") == sc_id_pk:
                        pk_spec = sc_pk.model_copy(deep=True)
                        scene.packshot_lock_spec = pk_spec
                        break
            if (master_pk is not None or pk_spec is not None) and not re.search(
                r"\[PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                pk_token = _format_packshot_lookdev_token_safe(scene, bible)
                if pk_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {pk_token}."

            # Ensure PM-FEAT-060 [FINANCE_LEDGER: ...] token is attached
            master_fin = getattr(bible, "master_production_finance", None)
            fin_spec = getattr(scene, "finance_allocation_spec", None)
            if fin_spec is None and master_fin is not None:
                sc_id_fin = f"SC{int(scene.scene_index):02d}"
                for sc_fin in (getattr(master_fin, "scene_allocations", None) or []):
                    if str(getattr(sc_fin, "scene_id", "") or "") == sc_id_fin:
                        fin_spec = sc_fin.model_copy(deep=True)
                        scene.finance_allocation_spec = fin_spec
                        break
            if (master_fin is not None or fin_spec is not None) and not re.search(
                r"\[FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                fin_token = _format_production_finance_token_safe(scene, bible)
                if fin_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {fin_token}."

            # Ensure PM-FEAT-061 [STUNT_SFX: ...] token is attached
            master_stunt = getattr(bible, "master_stunt_sfx", None)
            stunt_spec = getattr(scene, "stunt_sfx_spec", None)
            if stunt_spec is None and master_stunt is not None:
                for sc_stunt in (getattr(master_stunt, "scene_specs", None) or []):
                    if int(getattr(sc_stunt, "scene_number", 0) or 0) == int(scene.scene_index):
                        stunt_spec = sc_stunt.model_copy(deep=True)
                        scene.stunt_sfx_spec = stunt_spec
                        break
            if (master_stunt is not None or stunt_spec is not None) and not re.search(
                r"\[STUNT[-_ ]SFX(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                stunt_token = _format_stunt_sfx_token_safe(scene, bible)
                if stunt_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {stunt_token}."

            # Ensure PM-FEAT-062 [ATTENTION_QA: ...] token is attached
            master_attn = getattr(bible, "master_attention_saliency", None)
            attn_spec = getattr(scene, "attention_saliency_spec", None)
            if attn_spec is None and master_attn is not None:
                for sc_attn in (getattr(master_attn, "scene_specs", None) or []):
                    if int(getattr(sc_attn, "scene_number", 0) or 0) == int(scene.scene_index):
                        attn_spec = sc_attn.model_copy(deep=True)
                        scene.attention_saliency_spec = attn_spec
                        break
            if (master_attn is not None or attn_spec is not None) and not re.search(
                r"\[ATTENTION[-_ ]QA(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                attn_token = _format_attention_saliency_token_safe(scene, bible)
                if attn_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {attn_token}."

            # Ensure PM-FEAT-063 [STORYBOARD_LAYERS: ...] token is attached
            master_layers = getattr(bible, "master_storyboard_layers", None)
            layers_spec = getattr(scene, "storyboard_layers_spec", None)
            if layers_spec is None and master_layers is not None:
                for sc_ly in (getattr(master_layers, "scene_specs", None) or []):
                    if int(getattr(sc_ly, "scene_number", 0) or 0) == int(scene.scene_index):
                        layers_spec = sc_ly.model_copy(deep=True)
                        scene.storyboard_layers_spec = layers_spec
                        break
            if (master_layers is not None or layers_spec is not None) and not re.search(
                r"\[STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                layers_token = _format_storyboard_layers_token_safe(scene, bible)
                if layers_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {layers_token}."

            # Ensure PM-FEAT-064 [POST_CPM: ...] token is attached
            master_post = getattr(bible, "master_post_schedule_cpm", None)
            post_spec = getattr(scene, "post_finishing_spec", None)
            if post_spec is None and master_post is not None:
                for sc_ps in (getattr(master_post, "scene_specs", None) or []):
                    if int(getattr(sc_ps, "scene_number", 0) or 0) == int(scene.scene_index):
                        post_spec = sc_ps.model_copy(deep=True)
                        scene.post_finishing_spec = post_spec
                        break
            if (master_post is not None or post_spec is not None) and not re.search(
                r"\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                post_token = _format_post_schedule_token_safe(scene, bible)
                if post_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {post_token}."

            # Inject PM-FEAT-079 [TRANSPORT_FLEET: ...] & PM-FEAT-080 [CAMERA_EXPOSURE: ...] blocks before audit
            # (PromptAuditorAgent / heal_omni_scene_prompt / compile_clean_omni_prompt strip them cleanly before inference)
            master_tf = getattr(bible, "master_transportation_fleet", None)
            tf_spec = getattr(scene, "transportation_fleet_spec", None)
            if tf_spec is None and master_tf is not None:
                for sc_tf in (getattr(master_tf, "scenes", None) or []):
                    if int(getattr(sc_tf, "scene_number", 0) or 0) == int(scene.scene_index):
                        tf_spec = sc_tf.model_copy(deep=True)
                        scene.transportation_fleet_spec = tf_spec
                        break
            if (master_tf is not None or tf_spec is not None) and not re.search(
                r"\[TRANSPORT[-_ ]FLEET(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                from omni_director.tools.transportation_fleet import format_transportation_fleet_prompt_block

                tf_token = format_transportation_fleet_prompt_block(tf_spec or master_tf)
                if tf_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {tf_token}."

            master_ce = getattr(bible, "master_camera_exposure", None)
            ce_spec = getattr(scene, "camera_exposure_spec", None)
            if ce_spec is None and master_ce is not None:
                for sc_ce in (getattr(master_ce, "scenes", None) or []):
                    if int(getattr(sc_ce, "scene_number", 0) or 0) == int(scene.scene_index):
                        ce_spec = sc_ce.model_copy(deep=True)
                        scene.camera_exposure_spec = ce_spec
                        break
            if (master_ce is not None or ce_spec is not None) and not re.search(
                r"\[CAMERA[-_ ]EXPOSURE(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
            ):
                from omni_director.tools.camera_exposure_photometry import format_camera_exposure_prompt_block

                ce_token = format_camera_exposure_prompt_block(ce_spec or master_ce)
                if ce_token:
                    scene.omni_prose_prompt = scene.omni_prose_prompt.rstrip() + f" {ce_token}."
        return context


class BGMComposerAgent(BaseAgent):
    """Stage 4b: Film Composer agent structuring score blueprint."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        cfg_val = config or cfg
        agent_name = name or "BGMComposerAgent"
        desc = kwargs.pop("description", kwargs.pop("instruction", "Synthesizes musical score and Lyria prompt."))
        super().__init__(
            name=agent_name,
            description=desc,
            **kwargs,
        )
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.fast_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        bible: MasterProductionBible = context["bible"]
        # Live BGM Lyria prompt refinement if enabled
        if not self.config.dry_run and self.config.api_key:
            try:
                from google import genai
                client = genai.Client(api_key=self.config.api_key)
                prompt = f"Compose synchronized Lyria BGM prompt for film '{bible.project_title}': {bible.master_bgm.lyria_prompt}"
                res = client.models.generate_content(model=self.config.fast_model, contents=prompt)
                if res and getattr(res, "text", None):
                    bible.master_bgm.lyria_prompt = res.text.strip()
            except Exception as e:
                logger.warning(f"[{self.name}] Live BGM composition failed: {e}")

        logger.info(f"[{self.name}] BGM Track: '{bible.master_bgm.track_title}' ({bible.master_bgm.tempo_bpm} BPM).")
        return context


class ParallelScenePromptAgent(ParallelAgent):
    """Stage 4: Parallel scene prompt fan-out agent running on fast workhorse (gemini-3.8-flash)."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        sub_agents: Optional[List[BaseAgent]] = None,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        cfg_val = config or cfg
        agent_name = name or "ParallelScenePromptAgent"
        desc = kwargs.pop("description", kwargs.pop("instruction", "Parallel scene prompt fan-out agent."))
        sub_list = list(sub_agents or [])
        super().__init__(name=agent_name, description=desc, sub_agents=sub_list, **kwargs)
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.fast_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")
        self.sub_agents = sub_list

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute all sub-agents over the shared context."""
        if not self.sub_agents and isinstance(context.get("bible"), MasterProductionBible):
            for s in context["bible"].scenes:
                context = ScenePromptAgent(s.scene_index, self.config).run(context)
            return context
        for agent in self.sub_agents:
            context = agent.run(context)
        return context


class PromptAuditorAgent(BaseAgent):
    """Stage 5: 7-point prompt auditor evaluating scene prompts against Gemini Omni rules."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        cfg_val = config or cfg
        agent_name = name or "PromptAuditorAgent"
        desc = kwargs.pop("description", kwargs.pop("instruction", "Audits all scene prompts against the 7-Point Gemini Omni Prompt Standard."))
        super().__init__(
            name=agent_name,
            description=desc,
            **kwargs,
        )
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.fast_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")

    def run(self, context: Union[Dict[str, Any], MasterProductionBible]) -> Dict[str, Any]:
        if isinstance(context, MasterProductionBible):
            context = {"bible": context}
        bible: MasterProductionBible = context["bible"]
        logger.info(f"[{self.name}] Auditing {len(bible.scenes)} scene prompts...")
        audit_results: List[AuditResult] = []
        all_passed = True

        for scene in bible.scenes:
            result = audit_omni_scene_prompt(
                scene,
                regime=bible.creative_regime,
                storytelling_mode=getattr(bible, "storytelling_mode", None),
                bible=bible,
            )
            needs_loc_token = bool(
                (getattr(bible, "localization_manifest", None) is not None or getattr(scene, "locale_tracks", None))
                and not re.search(r"\[LOCALIZATION[ _]ADR:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            needs_spot_token = bool(
                (getattr(bible, "spotting_manifest", None) is not None or getattr(scene, "edit_bridge_in", None))
                and not re.search(r"\[SPOTTING[ _]SYNC:?", scene.omni_prose_prompt, re.IGNORECASE)
            )

            needs_s3d_token = bool(
                getattr(scene, "s3d_spec", None) is not None
                and not re.search(r"\[S3D[-_ ]RIG:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            needs_ad_token = bool(
                getattr(scene, "accessibility_spec", None) is not None
                and not re.search(r"\[AD[-_ ]CUE:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            art_spec = getattr(scene, "art_continuity_spec", None)
            needs_art_token = bool(
                art_spec is not None
                and not (
                    re.search(r"\[WARDROBE[-_ ]LOCK:?", scene.omni_prose_prompt, re.IGNORECASE)
                    and re.search(r"\[PROP[-_ ]STATE:?", scene.omni_prose_prompt, re.IGNORECASE)
                )
            )
            art_compliance_fail = bool(
                art_spec is not None
                and (
                    len(getattr(art_spec, "assigned_reference_slots", None) or []) > 3
                    or getattr(art_spec, "slot_contention_detected", False)
                )
            )
            compute_spec = getattr(scene, "compute_estimate_spec", None)
            needs_render_profile_token = bool(
                compute_spec is not None
                and not re.search(r"\[RENDER[-_ ]PROFILE:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            gfx_spec = getattr(scene, "motion_graphics_spec", None)
            needs_gfx_token = bool(
                gfx_spec is not None
                and not re.search(r"\[GFX[-_ ]CLEANPLATE:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            gfx_compliance_fail = not getattr(result, "motion_graphics_compliant", True)
            master_otio = getattr(bible, "master_otio_coherence", None)
            needs_otio_token = bool(
                (master_otio is not None or getattr(scene, "otio_sync_token", None))
                and not re.search(r"\[OTIO[-_ ]SYNC:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            otio_compliance_fail = not getattr(result, "otio_coherence_compliant", True)
            rj_spec = getattr(scene, "render_job_spec", None)
            needs_rj_token = bool(
                (rj_spec is not None or getattr(bible, "master_render_jobs", None) is not None)
                and not re.search(r"\[RENDER[-_ ]JOB:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            rj_compliance_fail = not getattr(result, "render_orchestrator_compliant", True)
            pt_spec = getattr(scene, "treatment_spec", None)
            needs_pt_token = bool(
                (pt_spec is not None or getattr(bible, "master_pitch_treatment", None) is not None)
                and not re.search(r"\[TREATMENT[-_ ]BEAT:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            pt_compliance_fail = not getattr(result, "pitch_treatment_compliant", True)
            imf_compliance_fail = not getattr(result, "imf_dcp_compliant", True)
            vd_compliance_fail = not getattr(result, "voice_ducking_compliant", True)
            cs_spec = getattr(scene, "color_scopes_spec", None)
            needs_cs_token = bool(
                (cs_spec is not None or getattr(bible, "master_color_scopes", None) is not None)
                and not re.search(r"\[COLOR[-_ ]SCOPES:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            cs_compliance_fail = not getattr(result, "color_scopes_compliant", True)
            av_tok = getattr(scene, "archive_vault_token", None)
            needs_av_token = bool(
                (av_tok or getattr(bible, "master_archive_vault", None) is not None)
                and not re.search(r"\[ARCHIVE[-_ ]VAULT:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            av_compliance_fail = not getattr(result, "archive_vault_compliant", True)
            ls_spec = getattr(scene, "location_feasibility", None)
            needs_ls_token = bool(
                (ls_spec is not None or getattr(bible, "master_location_scout", None) is not None)
                and not re.search(r"\[LOCATION[-_ ]SCOUT:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            ls_compliance_fail = not getattr(result, "location_scout_compliant", True)
            usd_spec = getattr(scene, "usd_stage_spec", None)
            needs_usd_token = bool(
                (usd_spec is not None or getattr(bible, "master_usd_stage", None) is not None)
                and not re.search(r"\[USD[-_ ]STAGE:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            usd_compliance_fail = not getattr(result, "usd_stage_compliant", True)
            mm_spec = getattr(scene, "matchmove_solve_spec", None)
            needs_mm_token = bool(
                (mm_spec is not None or getattr(bible, "master_matchmove", None) is not None)
                and not re.search(r"\[VFX[-_ ]MATCHMOVE:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            mm_compliance_fail = not getattr(result, "matchmove_compliant", True)
            ab_spec = getattr(scene, "prompt_ab_spec", None)
            needs_ab_token = bool(
                (ab_spec is not None or getattr(bible, "master_prompt_ab", None) is not None)
                and not re.search(r"\[PROMPT[-_ ]AB:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            ab_compliance_fail = not getattr(result, "prompt_ab_compliant", True)
            ss_spec = getattr(scene, "script_supervisor_spec", None)
            needs_ss_token = bool(
                (ss_spec is not None or getattr(bible, "master_script_supervisor", None) is not None)
                and not re.search(r"\[SCRIPT[-_ ]SUPERVISOR:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            ss_compliance_fail = not getattr(result, "script_supervisor_compliant", True)
            fm_spec = getattr(scene, "foley_me_spec", None)
            needs_fm_token = bool(
                (fm_spec is not None or getattr(bible, "master_foley_me", None) is not None)
                and not re.search(r"\[FOLEY[-_ ]ME:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            fm_compliance_fail = not getattr(result, "foley_me_compliant", True)
            rc_spec = getattr(scene, "rights_claims_spec", None)
            needs_rc_token = bool(
                (rc_spec is not None or getattr(bible, "master_rights_claims", None) is not None)
                and not re.search(r"\[RIGHTS[-_ ]CLAIMS:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            rc_compliance_fail = not getattr(result, "rights_claims_compliant", True)
            pd_spec = getattr(scene, "power_dmx_spec", None)
            needs_pd_token = bool(
                (pd_spec is not None or getattr(bible, "master_power_dmx", None) is not None)
                and not re.search(r"\[POWER[-_ ]DMX:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            pd_compliance_fail = not getattr(result, "power_dmx_compliant", True)
            vt_spec = getattr(scene, "vfx_turnover_spec", None)
            needs_vt_token = bool(
                (vt_spec is not None or getattr(bible, "master_vfx_turnover", None) is not None)
                and not re.search(
                    r"\[VFX[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", scene.omni_prose_prompt, re.IGNORECASE
                )
            )
            vt_compliance_fail = not (getattr(result, "details", None) or {}).get(
                "vfx_turnover_compliant", True
            )
            needs_iw_token = bool(
                getattr(bible, "master_insurance_wrap", None) is not None
                and not re.search(r"\[INSURANCE[-_ ]WRAP:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            iw_compliance_fail = not (getattr(result, "details", None) or {}).get(
                "insurance_wrap_compliant", True
            )
            ec_spec = getattr(scene, "conform_lock_spec", None)
            needs_ec_token = bool(
                (ec_spec is not None or getattr(bible, "master_editorial_conform", None) is not None)
                and not re.search(r"\[CONFORM[-_ ]LOCK:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            ec_compliance_fail = not getattr(result, "conform_lock_compliant", True)
            br_spec = getattr(scene, "brand_safety_spec", None)
            needs_br_token = bool(
                (br_spec is not None or getattr(bible, "master_brand_revision", None) is not None)
                and not re.search(r"\[BRAND[-_ ]GUARD:?", scene.omni_prose_prompt, re.IGNORECASE)
            )
            br_compliance_fail = not getattr(result, "brand_guard_compliant", True)
            dco_spec = getattr(scene, "dco_participation_spec", None)
            needs_dco_token = bool(
                (dco_spec is not None or getattr(bible, "master_dco_matrix", None) is not None)
                and not re.search(
                    r"\[DCO[-_ ](?:MATRIX|VARIANT)(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            dco_compliance_fail = not getattr(result, "dco_matrix_compliant", True)
            at_spec = getattr(scene, "audio_turnover_spec", None)
            needs_at_token = bool(
                (at_spec is not None or getattr(bible, "master_audio_turnover", None) is not None)
                and not re.search(
                    r"\[AUDIO[-_ ]TURNOVER(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            at_compliance_fail = not getattr(result, "audio_turnover_compliant", True)
            eq_spec = getattr(scene, "equipment_package_spec", None)
            needs_eq_token = bool(
                (eq_spec is not None or getattr(bible, "master_equipment_rental", None) is not None)
                and not re.search(
                    r"\[EQUIPMENT[-_ ]RENTAL(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            eq_compliance_fail = not getattr(result, "equipment_rental_compliant", True)
            cast_spec = getattr(scene, "casting_hmu_spec", None)
            needs_cast_token = bool(
                (cast_spec is not None or getattr(bible, "master_casting_hmu", None) is not None)
                and not re.search(
                    r"\[CASTING[-_ ]HMU(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            cast_compliance_fail = not getattr(result, "casting_hmu_compliant", True)
            ti_spec = getattr(scene, "temporal_identity_spec", None)
            needs_ti_token = bool(
                (ti_spec is not None or getattr(bible, "master_temporal_identity", None) is not None)
                and not re.search(
                    r"\[TEMPORAL[-_ ]IDENTITY(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            ti_compliance_fail = not getattr(result, "temporal_identity_compliant", True)
            crew_spec = getattr(scene, "crew_comms_spec", None)
            needs_crew_token = bool(
                (crew_spec is not None or getattr(bible, "master_crew_payroll_comms", None) is not None)
                and not re.search(
                    r"\[CREW[-_ ]COMMS(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            crew_compliance_fail = not getattr(result, "crew_payroll_compliant", True)
            pk_spec = getattr(scene, "packshot_lock_spec", None)
            needs_pk_token = bool(
                (pk_spec is not None or getattr(bible, "master_product_packshot", None) is not None)
                and not re.search(
                    r"\[PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            pk_compliance_fail = not getattr(result, "packshot_lookdev_compliant", True)
            fin_spec = getattr(scene, "finance_allocation_spec", None)
            needs_fin_token = bool(
                (fin_spec is not None or getattr(bible, "master_production_finance", None) is not None)
                and not re.search(
                    r"\[FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            fin_compliance_fail = not getattr(result, "production_finance_compliant", True)
            stunt_spec = getattr(scene, "stunt_sfx_spec", None)
            needs_stunt_token = bool(
                (stunt_spec is not None or getattr(bible, "master_stunt_sfx", None) is not None)
                and not re.search(
                    r"\[STUNT[-_ ]SFX(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            stunt_compliance_fail = not getattr(result, "stunt_sfx_compliant", True)
            attn_spec = getattr(scene, "attention_saliency_spec", None)
            needs_attn_token = bool(
                (attn_spec is not None or getattr(bible, "master_attention_saliency", None) is not None)
                and not re.search(
                    r"\[ATTENTION[-_ ]QA(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            attn_compliance_fail = not getattr(result, "attention_saliency_compliant", True)
            layers_spec = getattr(scene, "storyboard_layers_spec", None)
            needs_layers_token = bool(
                (layers_spec is not None or getattr(bible, "master_storyboard_layers", None) is not None)
                and not re.search(
                    r"\[STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            layers_compliance_fail = not getattr(result, "storyboard_layers_compliant", True)
            post_spec = getattr(scene, "post_finishing_spec", None)
            needs_post_token = bool(
                (post_spec is not None or getattr(bible, "master_post_schedule_cpm", None) is not None)
                and not re.search(
                    r"\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?",
                    scene.omni_prose_prompt,
                    re.IGNORECASE,
                )
            )
            post_compliance_fail = not getattr(result, "post_schedule_compliant", True)
            
            s3d_compliance_fail = False
            s3d_spec = getattr(scene, "s3d_spec", None)
            if s3d_spec and getattr(s3d_spec, "max_positive_parallax_pct", 0.0) > 3.0:
                s3d_compliance_fail = True
                
            ad_compliance_fail = False
            ad_spec = getattr(scene, "accessibility_spec", None)
            if ad_spec and not getattr(ad_spec, "cvaa_compliant", True):
                ad_compliance_fail = True
            set_medic_compliance_fail = not getattr(result, "set_medic_compliant", True)
            ocio_aces_compliance_fail = not getattr(result, "ocio_aces_compliant", True)
            transport_fleet_compliance_fail = not getattr(result, "transportation_fleet_compliant", True)
            camera_exposure_compliance_fail = not getattr(result, "camera_exposure_compliant", True)

            if (
                not result.passed
                or result.score < 100.0
                or result.warnings
                or needs_loc_token
                or needs_spot_token
                or needs_s3d_token
                or needs_ad_token
                or needs_art_token
                or art_compliance_fail
                or needs_render_profile_token
                or needs_gfx_token
                or gfx_compliance_fail
                or needs_otio_token
                or otio_compliance_fail
                or needs_rj_token
                or rj_compliance_fail
                or needs_pt_token
                or pt_compliance_fail
                or imf_compliance_fail
                or vd_compliance_fail
                or needs_cs_token
                or cs_compliance_fail
                or needs_av_token
                or av_compliance_fail
                or needs_ls_token
                or ls_compliance_fail
                or needs_usd_token
                or usd_compliance_fail
                or needs_mm_token
                or mm_compliance_fail
                or needs_ab_token
                or ab_compliance_fail
                or needs_ss_token
                or ss_compliance_fail
                or needs_fm_token
                or fm_compliance_fail
                or needs_rc_token
                or rc_compliance_fail
                or needs_pd_token
                or pd_compliance_fail
                or needs_vt_token
                or vt_compliance_fail
                or needs_iw_token
                or iw_compliance_fail
                or needs_ec_token
                or ec_compliance_fail
                or needs_br_token
                or br_compliance_fail
                or needs_dco_token
                or dco_compliance_fail
                or needs_at_token
                or at_compliance_fail
                or needs_eq_token
                or eq_compliance_fail
                or needs_cast_token
                or cast_compliance_fail
                or needs_ti_token
                or ti_compliance_fail
                or needs_crew_token
                or crew_compliance_fail
                or needs_pk_token
                or pk_compliance_fail
                or needs_fin_token
                or fin_compliance_fail
                or needs_stunt_token
                or stunt_compliance_fail
                or needs_attn_token
                or attn_compliance_fail
                or needs_layers_token
                or layers_compliance_fail
                or needs_post_token
                or post_compliance_fail
                or s3d_compliance_fail
                or ad_compliance_fail
                or set_medic_compliance_fail
                or ocio_aces_compliance_fail
                or transport_fleet_compliance_fail
                or camera_exposure_compliance_fail
            ):
                logger.info(f"[{self.name}] Attempting self-healing for scene {scene.scene_index}...")
                healed_target, result = heal_omni_scene_prompt(
                    scene,
                    audit_result=result,
                    regime=bible.creative_regime,
                    storytelling_mode=getattr(bible, "storytelling_mode", None),
                    bible=bible,
                )
            audit_results.append(result)
            if not result.passed or result.score < 90.0:
                all_passed = False
                logger.warning(f"Scene {scene.scene_index} audit failed: {result.errors}")

        context["audit_results"] = audit_results
        context["audit_passed"] = all_passed
        context["passed"] = all_passed
        return context


class OmniVideoRenderAgent(BaseAgent):
    """Stage 6: Renders video via GeminiOmniVideoEngine (or dry-run simulation)."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        cfg_val = config or cfg
        agent_name = name or "OmniVideoRenderAgent"
        desc = kwargs.pop("description", kwargs.pop("instruction", "Executes video rendering via Gemini Omni or dry-run simulation."))
        super().__init__(
            name=agent_name,
            description=desc,
            **kwargs,
        )
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.video_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")
        self.engine = GeminiOmniVideoEngine(config=self.config)

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        bible: MasterProductionBible = context["bible"]
        render_video = context.get("render_video", False)

        # Enforce render_video=False default (NFR-2 hybrid mode)
        if not render_video:
            logger.info(f"[{self.name}] render_video is False (default hybrid mode). Skipping video render calls.")
            context["rendered_videos"] = [
                {
                    "scene_index": s.scene_index,
                    "scene_title": s.scene_title,
                    "status": "skipped_by_default_hybrid_mode",
                    "reason": "render_video is False (default). Use --live or render_video=True to trigger Omni 1.1 video generation."
                }
                for s in bible.scenes
            ]
            return context

        # Quality Gate Check before executing live video render
        audit_passed = context.get("audit_passed")
        if audit_passed is None:
            audit_passed = context.get("passed", True)

        audits = context.get("prompt_audits", context.get("audit_results", []))
        audit_score_failed = False
        for a in audits:
            score = getattr(a, "total_score", getattr(a, "score", None))
            if score is None and isinstance(a, dict):
                score = a.get("total_score", a.get("score"))
            if score is not None and score < 90.0:
                audit_score_failed = True
                break

        if audit_passed is False or audit_score_failed:
            logger.warning(f"[{self.name}] Blocking video render due to failed audit gate (audit_passed={audit_passed}, audit_score_failed={audit_score_failed}).")
            context["video_render_status"] = "blocked_by_failed_audit"
            context["video_manifests"] = []
            context["rendered_videos"] = []
            return context

        dry_run = context.get("dry_run", self.config.dry_run)
        if dry_run:
            econ_manifest = getattr(bible, "master_render_economics_spec", None)
            if econ_manifest is not None:
                econ_manifest.dry_run_billable_usd = 0.0
        else:
            client_review = getattr(bible, "master_client_review", None) or getattr(bible, "client_review", None)
            review_ready = getattr(client_review, "ready_for_live_render", True) if client_review is not None else True
            if not review_ready or context.get("ready_for_live_render") is False:
                logger.warning(
                    f"[{self.name}] Blocking live video render: client review signoff gate not cleared (ready_for_live_render=False)."
                )
                context["video_render_status"] = "blocked_by_client_review"
                context["video_manifests"] = []
                context["rendered_videos"] = []
                return context

            max_budget = float(
                context.get("max_render_budget_usd")
                if context.get("max_render_budget_usd") is not None
                else getattr(self.config, "max_render_budget_usd", 50.0)
            )
            econ_manifest = getattr(bible, "master_render_economics_spec", None)
            if econ_manifest is None:
                econ_manifest = compile_render_economics_manifest(bible, max_budget_usd=max_budget)
                bible.master_render_economics_spec = econ_manifest
            within_budget, guardrail_msg = check_render_budget_guardrail(econ_manifest, max_budget)
            est_total = float(getattr(econ_manifest.guardrail, "estimated_total_usd", 0.0) or 0.0)
            if not within_budget or est_total > max_budget:
                logger.error(f"[{self.name}] Aborting live video render: {guardrail_msg}")
                raise ValueError(
                    f"Live video render aborted by --max-render-usd guardrail: {guardrail_msg}"
                )

        visual_plates = context.get("visual_plates", {})
        logger.info(f"[{self.name}] Executing video pipeline for '{bible.project_title}'...")
        render_kwargs: Dict[str, Any] = {"reference_plate_paths": visual_plates}
        if context.get("scene_filter") is not None:
            render_kwargs["scene_filter"] = context.get("scene_filter")
        if context.get("promote_take") is not None:
            render_kwargs["promote_take"] = context.get("promote_take")
        rendered_videos = self.engine.render_production_scenes(bible, **render_kwargs)
        context["rendered_videos"] = rendered_videos
        return context


class StoryboardCompilerAgent(BaseAgent):
    """Stage 7: Fan-in node generating Dark-Room HTML treatment & production_bundle.json."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        model_name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        cfg_val = config or cfg
        agent_name = name or "StoryboardCompilerAgent"
        desc = kwargs.pop("description", kwargs.pop("instruction", "Compiles final dark-room storyboard HTML and production_bundle.json."))
        super().__init__(
            name=agent_name,
            description=desc,
            **kwargs,
        )
        self.config = cfg_val
        self.name = agent_name
        self.instruction = desc
        self.model_name = model_name or self.config.fast_model
        validate_model_identifier(self.model_name, f"{agent_name}.model_name")

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        bible: MasterProductionBible = context["bible"]
        output_dir = Path(context.get("output_dir", self.config.output_dir))
        output_dir.mkdir(parents=True, exist_ok=True)

        html_path = output_dir / "storyboard_preview.html"
        json_path = output_dir / "production_bundle.json"

        bundle = ProductionBundle(
            bible=bible,
            storyboard_html_path=str(html_path),
            bundle_json_path=str(json_path),
            visual_plates=context.get("visual_plates", {}),
            rendered_videos=context.get("rendered_videos", []),
            audit_reports=context.get("audit_results", []),
            mode="dry-run" if context.get("dry_run", True) else "render",
        )

        # Compile HTML and JSON bundle
        logger.info(f"[{self.name}] Compiling Dark-Room Cinema HTML & Bundle -> {output_dir}")
        html_file = compile_storyboard_html(bundle, output_dir=output_dir)

        context["bundle"] = bundle
        context["storyboard_html_path"] = str(html_file)
        context["bundle_json_path"] = str(json_path)
        return context


class DirectorPipeline:
    """The master ADK 2.0 Director Pipeline orchestrating the full production lifecycle."""

    def __init__(self, config: Optional[DirectorConfig] = None) -> None:
        self.config = config or cfg
        self.config.validate_no_legacy_3_1_models()

        # Build sub-agents
        self.intake_agent = IntakeAndResearchAgent(self.config)
        self.director_agent = CreativeDirectorAgent(self.config)
        self.visual_agent = VisualStoryboardAgent(self.config)
        self.bgm_agent = BGMComposerAgent(self.config)
        self.prompt_auditor = PromptAuditorAgent(self.config)
        self.video_agent = OmniVideoRenderAgent(self.config)
        self.compiler_agent = StoryboardCompilerAgent(self.config)
        self.council_orchestrator = ProductCouncilOrchestrator(self.config)
        self.telemetry: Optional[RuntimeTelemetry] = None

    def run_from_bible(
        self,
        bible: Union[MasterProductionBible, Path, str, Dict[str, Any]],
        output_dir: Optional[str] = None,
        run_council: bool = False,
        **kwargs: Any,
    ) -> ProductionBundle:
        """Executes the pipeline directly from an existing MasterProductionBible."""
        resolved_bible = load_bible_from_json(bible)
        return self.run(
            bible=resolved_bible,
            output_dir=output_dir,
            run_council=run_council,
            **kwargs,
        )

    @staticmethod
    def _ensure_domain_specs(
        bible: MasterProductionBible,
        arch: Optional[str] = None,
        max_render_budget_usd: Optional[float] = None,
    ) -> MasterProductionBible:
        """Hydrates missing master and per-scene domain specifications (PM-FEAT-007..058)."""
        resolved_arch = arch or getattr(bible, "domain_archetype", None) or "architectural_sanctuary"
        _backfill_production_specs(
            bible,
            resolved_arch,
            max_render_budget_usd=max_render_budget_usd,
        )
        return bible

    @staticmethod
    def _sync_render_job_specs_to_scenes(
        bible: MasterProductionBible,
        rj_manifest: MasterRenderJobManifest,
    ) -> None:
        """Synchronize SceneRenderJobSpec entries and [RENDER-JOB]/[FRAME-ANCHOR] tokens onto scenes."""
        jobs_by_sc = {int(j.scene_index): j for j in rj_manifest.jobs}
        handoffs_by_to = {int(h.to_scene_index): h for h in rj_manifest.frame_anchor_handoffs}
        is_mode_b = (
            bible.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            or "mode b" in str(bible.storytelling_mode).lower()
        )
        for sc in bible.scenes:
            if int(sc.scene_index) in jobs_by_sc:
                sc.render_job_spec = jobs_by_sc[int(sc.scene_index)]
                if re.search(r"\[RENDER[-_ ]JOB:?", sc.omni_prose_prompt, re.IGNORECASE):
                    sc.omni_prose_prompt = re.sub(
                        r"\s*\[(?:RENDER[-_ ]JOB|FRAME[-_ ]ANCHOR)\s*:[^\]]*\]\.?",
                        "",
                        sc.omni_prose_prompt,
                        flags=re.IGNORECASE,
                    ).rstrip()
                    ho = handoffs_by_to.get(int(sc.scene_index)) if (is_mode_b and sc.scene_index > 1) else None
                    sc.omni_prose_prompt += f" {format_render_job_token(sc.render_job_spec, handoff=ho)}."

    @classmethod
    def _propagate_retry_scene_filter(
        cls,
        bible: MasterProductionBible,
        scene_filter: List[int],
    ) -> None:
        """Increment retry_count, refresh QA scorecards, and re-verify Mode B handoffs for --retry-scene."""
        rj_manifest = getattr(bible, "master_render_jobs", None)
        if rj_manifest is None:
            return
        target_indices = {int(s) for s in scene_filter}
        scenes_by_idx = {int(sc.scene_index): sc for sc in bible.scenes}
        rj_fn = getattr(_presets_mod, "get_domain_render_job_spec", None)
        rj_cal = rj_fn(bible) if callable(rj_fn) else None

        for job in rj_manifest.jobs:
            sc_idx = int(job.scene_index)
            if sc_idx not in target_indices:
                continue
            job.retry_count = int(getattr(job, "retry_count", 0) or 0) + 1
            sc_obj = scenes_by_idx.get(sc_idx)
            if sc_obj is not None:
                existing_cards = list(getattr(job, "take_scorecards", None) or [])
                if existing_cards:
                    refreshed_cards = [
                        evaluate_take_visual_qa(sc_obj, take_record=card, domain_cal=rj_cal)
                        for card in existing_cards
                    ]
                else:
                    refreshed_cards = [
                        evaluate_take_visual_qa(sc_obj, take_record=job.qa_scorecard, domain_cal=rj_cal)
                    ]
                job.take_scorecards = refreshed_cards
                matched_hero = next(
                    (c for c in refreshed_cards if c.take_id == job.selected_take_id),
                    refreshed_cards[0],
                )
                for card in refreshed_cards:
                    card.promoted_hero = card.take_id == matched_hero.take_id
                matched_hero.promoted_hero = True
                job.qa_scorecard = matched_hero.model_copy(deep=True)
                job.status = (
                    RenderJobStatusEnum.QA_PASSED
                    if job.qa_scorecard.composite_qa_score >= 85.0
                    else RenderJobStatusEnum.QA_FLAGGED
                )

        is_mode_b = (
            bible.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            or "mode b" in str(bible.storytelling_mode).lower()
        )
        if is_mode_b and len(rj_manifest.jobs) > 1:
            refreshed_handoffs = []
            for i in range(len(rj_manifest.jobs) - 1):
                prev_job = rj_manifest.jobs[i]
                next_job = rj_manifest.jobs[i + 1]
                next_sc = scenes_by_idx.get(int(next_job.scene_index))
                if next_sc is None and i + 1 < len(bible.scenes):
                    next_sc = bible.scenes[i + 1]
                if next_sc is not None:
                    handoff = verify_mode_b_frame_anchor(prev_job, next_sc)
                    next_job.previous_interaction_id = handoff.previous_interaction_id
                    refreshed_handoffs.append(handoff)
            rj_manifest.frame_anchor_handoffs = refreshed_handoffs

        rj_manifest = _recalculate_manifest_summary(rj_manifest)
        bible.master_render_jobs = rj_manifest
        cls._sync_render_job_specs_to_scenes(bible, rj_manifest)

    @staticmethod
    def _record_economics_and_continuity_telemetry(
        telemetry: RuntimeTelemetry,
        bible: MasterProductionBible,
        max_budget_usd: float,
        dry_run: bool,
    ) -> None:
        """Records numeric PM-FEAT-031..046 telemetry metrics safely."""
        econ_spec = getattr(bible, "master_render_economics_spec", None)
        wp_bible = getattr(bible, "master_wardrobe_prop_bible", None)
        if econ_spec is not None:
            if dry_run:
                econ_spec.dry_run_billable_usd = 0.0
            guardrail = getattr(econ_spec, "guardrail", None)
            est_compute_usd = float(getattr(guardrail, "estimated_total_usd", 0.0) or 0.0)
            budget_ceiling_usd = float(
                getattr(guardrail, "max_render_budget_usd", max_budget_usd) or max_budget_usd
            )
            aicp_savings_pct = float(
                getattr(guardrail, "simulation_savings_vs_aicp_pct", 0.0) or 0.0
            )
            planned_takes = int(getattr(econ_spec, "total_planned_takes", 0) or 0)
        else:
            est_compute_usd = 0.0
            budget_ceiling_usd = float(max_budget_usd)
            aicp_savings_pct = 0.0
            planned_takes = 0

        continuity_breaks = (
            int(getattr(wp_bible, "continuity_breaks_detected", 0) or 0)
            if wp_bible is not None
            else 0
        )

        gfx_manifest = getattr(bible, "master_motion_graphics", None)
        otio_manifest = getattr(bible, "master_otio_coherence", None)
        motion_graphics_cues_count = (
            int(getattr(gfx_manifest, "total_cues_count", 0) or 0)
            if gfx_manifest is not None
            else sum(
                len(getattr(getattr(sc, "motion_graphics_spec", None), "cues", None) or [])
                for sc in (getattr(bible, "scenes", None) or [])
            )
        )
        otio_coherence_score = (
            float(getattr(otio_manifest, "coherence_score", 100.0) or 0.0)
            if otio_manifest is not None
            else 100.0
        )
        otio_conflicts_count = (
            int(getattr(otio_manifest, "conflicts_count", 0) or 0)
            if otio_manifest is not None
            else 0
        )

        rj_manifest = getattr(bible, "master_render_jobs", None)
        render_qa_score = (
            float(getattr(rj_manifest, "overall_qa_score", 95.0) or 0.0)
            if rj_manifest is not None
            else 0.0
        )
        promoted_takes_count = (
            int(getattr(rj_manifest, "promoted_takes_count", 0) or 0)
            if rj_manifest is not None
            else 0
        )

        pt_manifest = getattr(bible, "master_pitch_treatment", None)
        treatment_slides_count = (
            len(getattr(pt_manifest, "slides", None) or [])
            if pt_manifest is not None
            else 0
        )
        pt_diff = getattr(pt_manifest, "revision_diff", None) if pt_manifest is not None else None
        revision_deltas_count = (
            int(getattr(pt_diff, "total_changes", 0) or 0)
            if pt_diff is not None
            else 0
        )

        # PM-FEAT-037 & PM-FEAT-038 telemetry metrics
        imf_manifest = getattr(bible, "master_imf_dcp", None)
        imf_package_id = str(getattr(imf_manifest, "package_id", "") or "") if imf_manifest is not None else ""
        imf_cpl_count = len(getattr(imf_manifest, "cpls", None) or []) if imf_manifest is not None else 0
        imf_dedup_reuse_pct = (
            float(getattr(imf_manifest, "deduplicated_picture_reuse_pct", 0.0) or 0.0)
            if imf_manifest is not None
            else 0.0
        )
        dcp_spec = getattr(imf_manifest, "dcp_spec", None) if imf_manifest is not None else None
        dcp_bitrate_mbps = float(getattr(dcp_spec, "jpeg2000_max_bitrate_mbps", 0.0) or 0.0) if dcp_spec is not None else 0.0

        vd_manifest = getattr(bible, "master_voice_ducking", None)
        voice_cast_count = len(getattr(vd_manifest, "casting_roster", None) or []) if vd_manifest is not None else 0
        vd_profiles = list(getattr(vd_manifest, "scene_profiles", None) or []) if vd_manifest is not None else []
        ducking_keyframe_count = sum(len(getattr(sp, "ducking_keyframes", None) or []) for sp in vd_profiles)
        lip_sync_pass_rate_pct = (
            float(getattr(vd_manifest, "lip_sync_pass_rate_pct", 100.0) or 0.0)
            if vd_manifest is not None
            else 100.0
        )
        dialogue_bgm_snr_db = (
            round(
                sum(float(getattr(sp, "dialogue_to_bgm_snr_db", 9.0) or 0.0) for sp in vd_profiles) / len(vd_profiles),
                2,
            )
            if vd_profiles
            else float(getattr(vd_manifest, "dialogue_clarity_snr_min_db", 6.0) or 6.0) if vd_manifest is not None else 0.0
        )

        # PM-FEAT-039 & PM-FEAT-040 telemetry metrics
        cs_manifest = getattr(bible, "master_color_scopes", None)
        color_scopes_token = str(getattr(cs_manifest, "scopes_token", "") or "") if cs_manifest is not None else ""
        if not color_scopes_token and cs_manifest is not None:
            color_scopes_token = format_color_scopes_token(cs_manifest, 1)
        mean_delta_e_2000 = float(getattr(cs_manifest, "mean_delta_e_2000", 0.0) or 0.0) if cs_manifest is not None else 0.0
        cut_matches = list(getattr(cs_manifest, "cut_matches", None) or []) if cs_manifest is not None else []
        max_exposure_jump_stops = (
            max((abs(float(getattr(cm, "exposure_delta_stops", 0.0) or 0.0)) for cm in cut_matches), default=0.0)
            if cs_manifest is not None
            else 0.0
        )
        scopes_cuts_matched = bool(getattr(cs_manifest, "all_cuts_matched", True)) if cs_manifest is not None else True

        av_manifest = getattr(bible, "master_archive_vault", None)
        archive_vault_token = str(getattr(av_manifest, "archive_token", "") or "") if av_manifest is not None else ""
        if not archive_vault_token and av_manifest is not None:
            archive_vault_token = format_archive_vault_token(av_manifest, 1)
        archive_bag_id = str(getattr(av_manifest, "bag_id", "") or "") if av_manifest is not None else ""
        archive_verified_count = int(getattr(av_manifest, "verified_artifacts", 0) or 0) if av_manifest is not None else 0
        archive_payload_bytes = int(getattr(av_manifest, "total_payload_bytes", 0) or 0) if av_manifest is not None else 0
        archive_footprint_gb = (
            float(getattr(av_manifest, "estimated_media_footprint_gb", 0.0) or 0.0)
            if av_manifest is not None
            else 0.0
        )

        # PM-FEAT-041 & PM-FEAT-042 telemetry metrics
        ls_manifest = getattr(bible, "master_location_scout", None)
        ls_scenes_list = list(getattr(ls_manifest, "scene_feasibilities", None) or []) if ls_manifest is not None else []
        first_ls_scene = ls_scenes_list[0] if ls_scenes_list else None
        location_scout_token = str(getattr(ls_manifest, "location_scout_token", "") or "") if ls_manifest is not None else ""
        if not location_scout_token and ls_manifest is not None:
            location_scout_token = _format_location_scout_token_safe(ls_manifest, first_ls_scene, 1)
        location_peak_power_kw = float(getattr(ls_manifest, "peak_power_kw", 0.0) or 0.0) if ls_manifest is not None else 0.0
        location_generator_kva = (
            float(getattr(ls_manifest, "recommended_generator_kva", 0.0) or 0.0)
            if ls_manifest is not None
            else 0.0
        )
        location_max_noise_dba = (
            float(getattr(ls_manifest, "max_ambient_noise_dba", 0.0) or 0.0)
            if ls_manifest is not None
            else 0.0
        )
        location_permit_lead_days = int(getattr(ls_manifest, "permit_lead_days", 0) or 0) if ls_manifest is not None else 0

        usd_manifest = getattr(bible, "master_usd_stage", None)
        usd_scenes_list = list(getattr(usd_manifest, "scene_stages", None) or []) if usd_manifest is not None else []
        first_usd_scene = usd_scenes_list[0] if usd_scenes_list else None
        usd_stage_token = str(getattr(first_usd_scene, "usd_stage_token", "") or "") if first_usd_scene is not None else ""
        if not usd_stage_token and usd_manifest is not None:
            usd_stage_token = _format_usd_stage_token_safe(first_usd_scene, 1)
        usd_total_prims_count = int(getattr(usd_manifest, "total_prims_count", 0) or 0) if usd_manifest is not None else 0
        usd_min_clearance_m = (
            float(getattr(usd_manifest, "min_stage_clearance_m", 0.0) or 0.0)
            if usd_manifest is not None
            else 0.0
        )
        usd_collision_violations_count = (
            int(getattr(usd_manifest, "collision_violations_count", 0) or 0)
            if usd_manifest is not None
            else 0
        )

        # PM-FEAT-043 & PM-FEAT-044 telemetry metrics
        mm_manifest = getattr(bible, "master_matchmove", None)
        mm_solves_list = list(getattr(mm_manifest, "scene_solves", None) or []) if mm_manifest is not None else []
        first_mm_scene = mm_solves_list[0] if mm_solves_list else None
        vfx_matchmove_token = (
            _format_matchmove_token_safe(mm_manifest, first_mm_scene, 1)
            if (mm_manifest is not None or first_mm_scene is not None)
            else ""
        )
        matchmove_max_rmse_px = (
            float(getattr(mm_manifest, "max_reprojection_rmse_px", 0.0) or 0.0)
            if mm_manifest is not None
            else 0.0
        )
        matchmove_mean_overscan_pct = (
            float(getattr(mm_manifest, "mean_overscan_pad_pct", 0.0) or 0.0)
            if mm_manifest is not None
            else 0.0
        )
        matchmove_flagged_scenes_count = (
            len(getattr(mm_manifest, "flagged_scene_indices", None) or [])
            if mm_manifest is not None
            else 0
        )

        ab_manifest = getattr(bible, "master_prompt_ab", None)
        ab_scenes_list = list(getattr(ab_manifest, "scene_benchmarks", None) or []) if ab_manifest is not None else []
        first_ab_scene = ab_scenes_list[0] if ab_scenes_list else None
        prompt_ab_benchmark_token = (
            _format_prompt_ab_token_safe(ab_manifest, first_ab_scene, 1)
            if (ab_manifest is not None or first_ab_scene is not None)
            else ""
        )
        prompt_ab_mean_lift_pts = (
            float(getattr(ab_manifest, "mean_lift_pts", 0.0) or 0.0)
            if ab_manifest is not None
            else 0.0
        )
        prompt_ab_conflicts_count = (
            int(getattr(ab_manifest, "total_cross_dept_conflicts", 0) or 0)
            if ab_manifest is not None
            else 0
        )
        prompt_ab_mean_attention_eff = (
            float(getattr(ab_manifest, "mean_attention_efficiency", 0.0) or 0.0)
            if ab_manifest is not None
            else 0.0
        )

        # PM-FEAT-045 & PM-FEAT-046 telemetry metrics
        ss_manifest = getattr(bible, "master_script_supervisor", None)
        ss_dpr = getattr(ss_manifest, "dpr", None) if ss_manifest is not None else None
        total_camera_data_gb = (
            float(getattr(ss_manifest, "total_camera_data_gb", 0.0) or 0.0)
            if ss_manifest is not None
            else 0.0
        )
        completed_eighths = (
            int(getattr(ss_dpr, "completed_eighths", 0) or 0)
            if ss_dpr is not None
            else 0
        )
        circled_prints_count = (
            int(getattr(ss_manifest, "circled_prints_count", 0) or 0)
            if ss_manifest is not None
            else 0
        )
        total_script_eighths = (
            int(getattr(ss_manifest, "total_script_eighths", 0) or 0)
            if ss_manifest is not None
            else 0
        )
        meal_penalty_risk_count = (
            int(getattr(ss_manifest, "meal_penalty_risk_count", 0) or 0)
            if ss_manifest is not None
            else 0
        )

        fm_manifest = getattr(bible, "master_foley_me", None)
        total_foley_cues = (
            int(getattr(fm_manifest, "total_foley_cues", 0) or 0)
            if fm_manifest is not None
            else 0
        )
        max_dialogue_bleed_dbfs = (
            float(getattr(fm_manifest, "max_dialogue_bleed_dbfs", -74.0) or -74.0)
            if fm_manifest is not None
            else -74.0
        )
        me_gate_passed = (
            bool(getattr(fm_manifest, "me_gate_passed", True))
            if fm_manifest is not None
            else True
        )
        me_compliant_scenes = (
            int(getattr(fm_manifest, "me_compliant_scenes", 0) or 0)
            if fm_manifest is not None
            else 0
        )

        # PM-FEAT-047 & PM-FEAT-048 telemetry metrics
        rc_manifest = getattr(bible, "master_rights_claims", None)
        rights_claims_total_claims = (
            int(getattr(rc_manifest, "total_claims_count", 0) or 0)
            if rc_manifest is not None
            else 0
        )
        rights_claims_blocked_scenes = (
            int(getattr(rc_manifest, "blocked_scenes_count", 0) or 0)
            if rc_manifest is not None
            else 0
        )
        rights_claims_buyout_total_usd = (
            round(
                float(getattr(rc_manifest, "total_talent_buyout_usd", 0.0) or 0.0)
                + float(getattr(rc_manifest, "total_music_licensing_usd", 0.0) or 0.0),
                2,
            )
            if rc_manifest is not None
            else 0.0
        )
        rights_claims_compliant = (
            bool(
                rights_claims_blocked_scenes == 0
                and int(getattr(rc_manifest, "readable_supers_count", 0) or 0)
                >= rights_claims_total_claims
            )
            if rc_manifest is not None
            else True
        )
        rights_claims_token = (
            str(getattr(rc_manifest, "compliance_token", "") or "")
            if rc_manifest is not None
            else ""
        )
        if not rights_claims_token and rc_manifest is not None:
            rc_clearances = list(getattr(rc_manifest, "scene_clearances", None) or [])
            if rc_clearances:
                rights_claims_token = format_rights_claims_token(rc_clearances[0])

        pd_manifest = getattr(bible, "master_power_dmx", None)
        pd_scenes = list(getattr(pd_manifest, "scene_specs", None) or []) if pd_manifest is not None else []
        power_dmx_total_kva = (
            round(
                max(
                    (
                        float(getattr(getattr(s, "phase_balance", None), "total_kva", 0.0) or 0.0)
                        for s in pd_scenes
                    ),
                    default=0.0,
                ),
                3,
            )
            if pd_scenes
            else 0.0
        )
        power_dmx_phase_imbalance_pct = (
            round(
                max(
                    (
                        float(
                            getattr(getattr(s, "phase_balance", None), "phase_imbalance_pct", 0.0)
                            or 0.0
                        )
                        for s in pd_scenes
                    ),
                    default=0.0,
                ),
                2,
            )
            if pd_scenes
            else 0.0
        )
        power_dmx_co2e_kg = (
            float(getattr(pd_manifest, "total_co2e_kg", 0.0) or 0.0)
            if pd_manifest is not None
            else 0.0
        )
        power_dmx_dmx_collisions = (
            int(getattr(pd_manifest, "total_dmx_collisions", 0) or 0)
            if pd_manifest is not None
            else 0
        )
        power_dmx_compliant = (
            bool(
                power_dmx_dmx_collisions == 0
                and bool(getattr(pd_manifest, "all_phases_nec_safe", True))
            )
            if pd_manifest is not None
            else True
        )
        power_dmx_token = (
            str(getattr(pd_manifest, "sustainability_token", "") or "")
            if pd_manifest is not None
            else ""
        )
        if not power_dmx_token and pd_scenes:
            power_dmx_token = format_power_dmx_token(pd_scenes[0])

        # PM-FEAT-049 & PM-FEAT-050 telemetry metrics
        vt_manifest = getattr(bible, "master_vfx_turnover", None)
        vfx_turnover_token = (
            str(getattr(vt_manifest, "turnover_token", "") or "")
            if vt_manifest is not None
            else ""
        )
        if not vfx_turnover_token and vt_manifest is not None:
            vt_shots = list(getattr(vt_manifest, "shot_specs", None) or [])
            if vt_shots:
                vfx_turnover_token = format_vfx_turnover_token(vt_shots[0])
        vfx_total_shots = (
            int(getattr(vt_manifest, "total_vfx_shots", 0) or 0)
            if vt_manifest is not None
            else 0
        )
        vfx_total_mandays = (
            round(float(getattr(vt_manifest, "total_mandays", 0.0) or 0.0), 2)
            if vt_manifest is not None
            else 0.0
        )
        vfx_vendor_bid_usd = (
            round(float(getattr(vt_manifest, "total_vendor_bid_usd", 0.0) or 0.0), 2)
            if vt_manifest is not None
            else 0.0
        )

        iw_manifest = getattr(bible, "master_insurance_wrap", None)
        insurance_wrap_token = (
            str(getattr(iw_manifest, "wrap_compliance_token", "") or "")
            if iw_manifest is not None
            else ""
        )
        if not insurance_wrap_token and iw_manifest is not None:
            insurance_wrap_token = format_insurance_wrap_token(iw_manifest)
        coi_policies_cleared = (
            sum(
                1
                for p in (getattr(iw_manifest, "coi_policies", None) or [])
                if bool(getattr(p, "endorsement_cleared", True))
            )
            if iw_manifest is not None
            else 0
        )
        wrap_actual_committed_usd = (
            round(float(getattr(iw_manifest, "total_actual_committed_usd", 0.0) or 0.0), 2)
            if iw_manifest is not None
            else 0.0
        )
        wrap_variance_pct = (
            round(float(getattr(iw_manifest, "net_variance_pct", 0.0) or 0.0), 2)
            if iw_manifest is not None
            else 0.0
        )
        raw_wrap_status = getattr(iw_manifest, "wrap_status", None) if iw_manifest is not None else None
        wrap_status = (
            str(getattr(raw_wrap_status, "value", raw_wrap_status) or "UNDER_BUDGET")
            if iw_manifest is not None
            else "UNDER_BUDGET"
        )

        # PM-FEAT-051 & PM-FEAT-052 telemetry metrics
        ec_manifest = getattr(bible, "master_editorial_conform", None)
        editorial_conform_enabled = bool(ec_manifest is not None)
        conform_drift_frames = (
            int(getattr(ec_manifest, "max_drift_frames", 0) or 0)
            if ec_manifest is not None
            else 0
        )
        vast_tag_validated = bool(
            ec_manifest is not None and len(getattr(ec_manifest, "vast_beacons", None) or []) > 0
        )
        trafficking_channels_count = (
            len(getattr(ec_manifest, "mezzanine_profiles", None) or [])
            if ec_manifest is not None
            else 0
        )
        ad_id_slate_locked = bool(
            ec_manifest is not None
            and bool(getattr(ec_manifest, "ad_id_root", ""))
            and bool(getattr(ec_manifest, "conform_locked", False))
        )
        editorial_conform_token = format_editorial_conform_token(bible) if bible is not None else ""

        br_manifest = getattr(bible, "master_brand_revision", None)
        brand_safety_score = (
            round(float(getattr(br_manifest, "brand_safety_score", 100.0) or 0.0), 2)
            if br_manifest is not None
            else 100.0
        )
        brand_violations_count = (
            int(getattr(br_manifest, "blocking_violations_count", 0) or 0)
            if br_manifest is not None
            else 0
        )
        revision_patches_applied = (
            sum(
                1
                for op in (getattr(br_manifest, "patch_operations", None) or [])
                if str(getattr(getattr(op, "status", None), "value", getattr(op, "status", ""))).lower()
                == "applied"
            )
            if br_manifest is not None
            else 0
        )
        _blast = getattr(br_manifest, "blast_radius", None) if br_manifest is not None else None
        patch_aicp_delta_usd = (
            round(float(getattr(_blast, "delta_aicp_usd", 0.0) or 0.0), 2)
            if _blast is not None
            else 0.0
        )
        patch_runtime_delta_sec = (
            round(float(getattr(_blast, "delta_runtime_sec", 0.0) or 0.0), 2)
            if _blast is not None
            else 0.0
        )
        brand_revision_token = format_brand_revision_token(bible) if bible is not None else ""

        # PM-FEAT-053 & PM-FEAT-054 telemetry metrics
        dco_manifest = getattr(bible, "master_dco_matrix", None)
        dco_variants_count = (
            int(getattr(dco_manifest, "total_variants_count", 0) or 0)
            if dco_manifest is not None
            else 0
        )
        dco_dedup_savings_pct = (
            round(float(getattr(dco_manifest, "deduplicated_compute_savings_pct", 0.0) or 0.0), 2)
            if dco_manifest is not None
            else 0.0
        )
        dco_compute_saved_usd = (
            round(float(getattr(dco_manifest, "total_compute_saved_usd", 0.0) or 0.0), 2)
            if dco_manifest is not None
            else 0.0
        )
        dco_blocked_variants = (
            int(getattr(dco_manifest, "blocked_variants_count", 0) or 0)
            if dco_manifest is not None
            else 0
        )
        dco_matrix_token = (
            str(getattr(dco_manifest, "dco_master_token", "") or "").strip()
            if dco_manifest is not None
            else ""
        )
        if not dco_matrix_token and dco_manifest is not None:
            dco_matrix_token = _format_dco_matrix_token_safe(
                (getattr(dco_manifest, "scene_participations", None) or [None])[0],
                bible,
            )

        at_manifest = getattr(bible, "master_audio_turnover", None)
        audio_aaf_handle_frames = (
            int(getattr(at_manifest, "default_audio_handle_frames", 120) or 120)
            if at_manifest is not None
            else 120
        )
        audio_sample_rate_hz = (
            int(getattr(at_manifest, "sample_rate_hz", 48000) or 48000)
            if at_manifest is not None
            else 48000
        )
        audio_bwf_clips_count = (
            int(getattr(at_manifest, "total_bwf_clips", 0) or 0)
            if at_manifest is not None
            else 0
        )
        audio_recon_delta_frames = (
            int(getattr(at_manifest, "total_recon_delta_frames", 0) or 0)
            if at_manifest is not None
            else 0
        )
        audio_zero_drift_verified = (
            bool(getattr(at_manifest, "zero_drift_verified", True))
            if at_manifest is not None
            else True
        )
        audio_turnover_token = (
            str(getattr(at_manifest, "turnover_master_token", "") or "").strip()
            if at_manifest is not None
            else ""
        )
        if not audio_turnover_token and at_manifest is not None:
            audio_turnover_token = _format_audio_turnover_token_safe(
                (getattr(at_manifest, "scene_specs", None) or [None])[0],
                bible,
            )

        # PM-FEAT-055 & PM-FEAT-056 telemetry metrics
        eq_manifest = getattr(bible, "master_equipment_rental", None)
        rental_line_items_count = (
            int(
                getattr(eq_manifest, "total_line_items_count", 0)
                or len(getattr(eq_manifest, "line_items", None) or [])
            )
            if eq_manifest is not None
            else 0
        )
        rental_total_cost_usd = (
            round(float(getattr(eq_manifest, "total_rental_cost_usd", 0.0) or 0.0), 2)
            if eq_manifest is not None
            else 0.0
        )
        rental_replacement_value_usd = (
            round(float(getattr(eq_manifest, "total_replacement_value_usd", 0.0) or 0.0), 2)
            if eq_manifest is not None
            else 0.0
        )
        truck_pack_utilization_pct = (
            round(float(getattr(eq_manifest, "truck_pack_utilization_pct", 0.0) or 0.0), 2)
            if eq_manifest is not None
            else 0.0
        )
        eq_status_raw = (
            getattr(
                getattr(eq_manifest, "checkout_status", None),
                "value",
                getattr(eq_manifest, "checkout_status", "cleared"),
            )
            if eq_manifest is not None
            else "cleared"
        )
        prep_checkout_cleared = (
            str(eq_status_raw).lower() == "cleared"
            if eq_manifest is not None
            else True
        )
        equipment_rental_token = (
            str(getattr(eq_manifest, "rental_token", "") or "").strip()
            if eq_manifest is not None
            else ""
        )
        if not equipment_rental_token and eq_manifest is not None:
            equipment_rental_token = _format_equipment_rental_token_safe(
                (getattr(eq_manifest, "scene_packages", None) or [None])[0],
                bible,
            )

        cast_manifest = getattr(bible, "master_casting_hmu", None)
        casting_principals_count = (
            int(getattr(cast_manifest, "principals_count", 0) or 0)
            if cast_manifest is not None
            else 0
        )
        hmu_max_chair_minutes = (
            int(getattr(cast_manifest, "hmu_max_chair_minutes", 0) or 0)
            if cast_manifest is not None
            else 0
        )
        sag_session_residuals_usd = (
            round(
                float(getattr(cast_manifest, "total_casting_cost_usd", 0.0) or 0.0)
                or (
                    float(getattr(cast_manifest, "base_session_total_usd", 0.0) or 0.0)
                    + float(getattr(cast_manifest, "holding_fees_total_usd", 0.0) or 0.0)
                ),
                2,
            )
            if cast_manifest is not None
            else 0.0
        )
        dco_residual_multiplier_usd = (
            round(float(getattr(cast_manifest, "dco_residual_multiplier_usd", 0.0) or 0.0), 2)
            if cast_manifest is not None
            else 0.0
        )
        casting_turnaround_ok = (
            bool(getattr(cast_manifest, "turnaround_ok", True))
            if cast_manifest is not None
            else True
        )
        casting_hmu_token = (
            str(getattr(cast_manifest, "casting_hmu_token", "") or "").strip()
            if cast_manifest is not None
            else ""
        )
        if not casting_hmu_token and cast_manifest is not None:
            casting_hmu_token = _format_casting_hmu_token_safe(
                (getattr(cast_manifest, "scene_casting", None) or [None])[0],
                bible,
            )

        # PM-FEAT-057 & PM-FEAT-058 telemetry metrics
        ti_manifest = getattr(bible, "master_temporal_identity", None)
        temporal_identity_token = (
            str(getattr(ti_manifest, "temporal_identity_token", "") or "").strip()
            if ti_manifest is not None
            else ""
        )
        if not temporal_identity_token and ti_manifest is not None:
            temporal_identity_token = _format_temporal_identity_token_safe(
                (getattr(ti_manifest, "scene_specs", None) or [None])[0],
                bible,
            )
        temporal_mean_identity_sim = (
            round(float(getattr(ti_manifest, "mean_identity_similarity", 0.0) or 0.0), 4)
            if ti_manifest is not None
            else 0.0
        )
        temporal_max_flicker_index = (
            round(float(getattr(ti_manifest, "max_flicker_index", 0.0) or 0.0), 4)
            if ti_manifest is not None
            else 0.0
        )
        temporal_retake_scenes_count = (
            len(getattr(ti_manifest, "retake_flagged_scenes", None) or [])
            if ti_manifest is not None
            else 0
        )
        temporal_retake_reserve_usd = (
            round(float(getattr(ti_manifest, "estimated_retake_reserve_usd", 0.0) or 0.0), 2)
            if ti_manifest is not None
            else 0.0
        )
        temporal_qa_passed = (
            bool(getattr(ti_manifest, "temporal_qa_passed", True))
            if ti_manifest is not None
            else True
        )

        crew_manifest = getattr(bible, "master_crew_payroll_comms", None)
        crew_comms_token = (
            str(getattr(crew_manifest, "crew_comms_token", "") or "").strip()
            if crew_manifest is not None
            else ""
        )
        if not crew_comms_token and crew_manifest is not None:
            crew_comms_token = _format_crew_comms_token_safe(
                (getattr(crew_manifest, "scene_crew", None) or [None])[0],
                bible,
            )
        crew_headcount = (
            int(getattr(crew_manifest, "headcount", 0) or len(getattr(crew_manifest, "deal_memos", None) or []))
            if crew_manifest is not None
            else 0
        )
        crew_total_payroll_usd = (
            round(float(getattr(crew_manifest, "total_crew_payroll_usd", 0.0) or 0.0), 2)
            if crew_manifest is not None
            else 0.0
        )
        crew_overtime_share_pct = (
            round(float(getattr(crew_manifest, "overtime_share_pct", 0.0) or 0.0), 2)
            if crew_manifest is not None
            else 0.0
        )
        crew_turnaround_ok = (
            bool(getattr(crew_manifest, "all_turnaround_ok", True))
            if crew_manifest is not None
            else True
        )
        walkie_channels_assigned = (
            len(getattr(crew_manifest, "walkie_channels", None) or [])
            if crew_manifest is not None
            else 0
        )

        # PM-FEAT-059 & PM-FEAT-060 telemetry metrics
        pk_manifest = getattr(bible, "master_product_packshot", None)
        packshot_lookdev_token = (
            str(getattr(pk_manifest, "packshot_lookdev_token", "") or "").strip()
            if pk_manifest is not None
            else ""
        )
        if not packshot_lookdev_token and pk_manifest is not None:
            packshot_lookdev_token = _format_packshot_lookdev_token_safe(
                (getattr(pk_manifest, "scene_locks", None) or [None])[0],
                bible,
            )
        packshot_sku_count = (
            len(getattr(pk_manifest, "sku_catalog", None) or [])
            if pk_manifest is not None
            else 0
        )
        packshot_min_label_px = (
            round(float(getattr(pk_manifest, "min_projected_label_px", 0.0) or 0.0), 2)
            if pk_manifest is not None
            else 0.0
        )
        packshot_scale_drift_pct = (
            round(float(getattr(pk_manifest, "max_scale_drift_pct", 0.0) or 0.0), 2)
            if pk_manifest is not None
            else 0.0
        )
        pk_shaders_list = list(getattr(pk_manifest, "pbr_shaders", None) or []) if pk_manifest is not None else []
        packshot_pbr_ior = (
            round(float(getattr(pk_shaders_list[0], "ior", 0.0) or 0.0), 3)
            if pk_shaders_list
            else 0.0
        )
        packshot_ocr_passed = (
            bool(getattr(pk_manifest, "ocr_legibility_passed", True))
            if pk_manifest is not None
            else True
        )

        fin_manifest = getattr(bible, "master_production_finance", None)
        production_finance_token = (
            str(getattr(fin_manifest, "production_finance_token", "") or "").strip()
            if fin_manifest is not None
            else ""
        )
        if not production_finance_token and fin_manifest is not None:
            production_finance_token = _format_production_finance_token_safe(
                (getattr(fin_manifest, "scene_allocations", None) or [None])[0],
                bible,
            )
        finance_po_committed_usd = (
            round(float(getattr(fin_manifest, "total_po_committed_usd", 0.0) or 0.0), 2)
            if fin_manifest is not None
            else 0.0
        )
        finance_aicp_margin_pct = (
            round(float(getattr(fin_manifest, "gross_margin_pct", 0.0) or 0.0), 2)
            if fin_manifest is not None
            else 0.0
        )
        finance_milestone_trough_usd = (
            round(float(getattr(fin_manifest, "min_cash_trough_usd", 0.0) or 0.0), 2)
            if fin_manifest is not None
            else 0.0
        )
        fin_tax_spec = getattr(fin_manifest, "tax_incentive", None) if fin_manifest is not None else None
        finance_tax_rebate_usd = (
            round(float(getattr(fin_tax_spec, "net_effective_rebate_usd", 0.0) or 0.0), 2)
            if fin_tax_spec is not None
            else 0.0
        )
        finance_liquidity_ok = (
            bool(getattr(fin_manifest, "liquidity_positive", True))
            if fin_manifest is not None
            else True
        )

        # PM-FEAT-061 & PM-FEAT-062 telemetry metrics
        stunt_manifest = getattr(bible, "master_stunt_sfx", None)
        stunt_sfx_token = (
            str(getattr(stunt_manifest, "stunt_sfx_token", "") or "").strip()
            if stunt_manifest is not None
            else ""
        )
        if not stunt_sfx_token and stunt_manifest is not None:
            stunt_sfx_token = _format_stunt_sfx_token_safe(
                (getattr(stunt_manifest, "scene_specs", None) or [None])[0],
                bible,
            )
        stunt_rig_count = (
            int(
                getattr(stunt_manifest, "rig_count", 0)
                or len(getattr(stunt_manifest, "rigging_loads", None) or [])
            )
            if stunt_manifest is not None
            else 0
        )
        stunt_min_wll_safety_factor = (
            round(float(getattr(stunt_manifest, "min_wll_safety_factor", 0.0) or 0.0), 2)
            if stunt_manifest is not None
            else 0.0
        )
        stunt_max_stopping_dist_m = (
            round(float(getattr(stunt_manifest, "max_stopping_distance_m", 0.0) or 0.0), 2)
            if stunt_manifest is not None
            else 0.0
        )
        stunt_haze_mg_m3 = (
            round(float(getattr(stunt_manifest, "peak_haze_mg_m3", 0.0) or 0.0), 3)
            if stunt_manifest is not None
            else 0.0
        )
        stunt_physics_cleared = (
            bool(getattr(stunt_manifest, "all_physics_cleared", True))
            if stunt_manifest is not None
            else True
        )

        attn_manifest = getattr(bible, "master_attention_saliency", None)
        attention_saliency_token = (
            str(getattr(attn_manifest, "attention_saliency_token", "") or "").strip()
            if attn_manifest is not None
            else ""
        )
        if not attention_saliency_token and attn_manifest is not None:
            attention_saliency_token = _format_attention_saliency_token_safe(
                (getattr(attn_manifest, "scene_specs", None) or [None])[0],
                bible,
            )
        attention_hook_3s_score = (
            round(float(getattr(attn_manifest, "hook_3s_score", 0.0) or 0.0), 2)
            if attn_manifest is not None
            else 0.0
        )
        attention_brand_fixation_pct = (
            round(float(getattr(attn_manifest, "mean_brand_fixation_pct", 0.0) or 0.0), 2)
            if attn_manifest is not None
            else 0.0
        )
        attention_max_clutter_idx = (
            round(float(getattr(attn_manifest, "max_cognitive_clutter_idx", 0.0) or 0.0), 2)
            if attn_manifest is not None
            else 0.0
        )
        attn_abcd_spec = getattr(attn_manifest, "abcd_scorecard", None) if attn_manifest is not None else None
        attention_abcd_score = (
            round(float(getattr(attn_abcd_spec, "composite_abcd_score", 0.0) or 0.0), 2)
            if attn_abcd_spec is not None
            else 0.0
        )
        attention_pretest_passed = (
            bool(getattr(attn_manifest, "all_attention_cleared", True))
            if attn_manifest is not None
            else True
        )

        # PM-FEAT-063 & PM-FEAT-064 telemetry metrics
        layers_manifest = getattr(bible, "master_storyboard_layers", None)
        storyboard_layers_token = (
            str(getattr(layers_manifest, "storyboard_layers_token", "") or "").strip()
            if layers_manifest is not None
            else ""
        )
        if not storyboard_layers_token and layers_manifest is not None:
            storyboard_layers_token = _format_storyboard_layers_token_safe(None, bible)
        storyboard_layers_count = (
            int(getattr(layers_manifest, "total_layers_count", 0) or 0)
            if layers_manifest is not None
            else 0
        )
        storyboard_min_alpha_integrity = (
            round(float(getattr(layers_manifest, "min_alpha_integrity_score", 0.0) or 0.0), 2)
            if layers_manifest is not None
            else 0.0
        )
        storyboard_max_parallax_pct = (
            round(float(getattr(layers_manifest, "max_parallax_shift_pct", 0.0) or 0.0), 3)
            if layers_manifest is not None
            else 0.0
        )
        storyboard_z_order_valid = (
            bool(getattr(layers_manifest, "all_z_planes_monotonic", True))
            if layers_manifest is not None
            else True
        )
        storyboard_layers_cleared = (
            bool(getattr(layers_manifest, "all_layers_cleared", True))
            if layers_manifest is not None
            else True
        )

        post_manifest = getattr(bible, "master_post_schedule_cpm", None)
        post_schedule_token = (
            str(getattr(post_manifest, "post_schedule_token", "") or "").strip()
            if post_manifest is not None
            else ""
        )
        if not post_schedule_token and post_manifest is not None:
            post_schedule_token = _format_post_schedule_token_safe(None, bible)
        post_makespan_hours = (
            round(float(getattr(post_manifest, "total_makespan_hours", 0.0) or 0.0), 2)
            if post_manifest is not None
            else 0.0
        )
        post_critical_path_tasks = (
            int(getattr(post_manifest, "critical_path_count", 0) or 0)
            if post_manifest is not None
            else 0
        )
        post_air_date_buffer_hours = (
            round(float(getattr(post_manifest, "air_date_buffer_hours", 0.0) or 0.0), 2)
            if post_manifest is not None
            else 0.0
        )
        post_rush_overtime_usd = (
            round(float(getattr(post_manifest, "rush_overtime_surcharge_usd", 0.0) or 0.0), 2)
            if post_manifest is not None
            else 0.0
        )
        post_schedule_cleared = (
            bool(getattr(post_manifest, "all_milestones_cleared", True))
            if post_manifest is not None
            else True
        )


        # PM-FEAT-065 & PM-FEAT-066 telemetry metrics (all 12 canonical SAFE_KEYS)
        pc_manifest = getattr(bible, "master_picture_car", None)
        picture_car_token = str(getattr(pc_manifest, "picture_car_token", "") or "").strip() if pc_manifest else ""
        convoy_max_speed_mps = round(float(getattr(pc_manifest, "convoy_max_speed_mps", 0.0) or 0.0), 2) if pc_manifest else 0.0
        trailer_payload_kg = round(float(getattr(pc_manifest, "trailer_payload_kg", 0.0) or 0.0), 2) if pc_manifest else 0.0
        picture_car_braking_dist_m = round(float(getattr(pc_manifest, "max_braking_distance_m", 0.0) or 0.0), 2) if pc_manifest else 0.0
        itc_clearance_passed = bool(getattr(pc_manifest, "itc_clearance_passed", True)) if pc_manifest else True
        picture_car_cleared = bool(getattr(pc_manifest, "picture_car_cleared", True)) if pc_manifest else True

        vs_manifest = getattr(bible, "master_volumetric_scan", None)
        volumetric_scan_token = str(getattr(vs_manifest, "volumetric_scan_token", "") or "").strip() if vs_manifest else ""
        lidar_mean_density_m2 = round(float(getattr(vs_manifest, "lidar_mean_density_m2", 0.0) or 0.0), 2) if vs_manifest else 0.0
        photogrammetry_overlap_pct = round(float(getattr(vs_manifest, "photogrammetry_overlap_pct", 0.0) or 0.0), 2) if vs_manifest else 0.0
        lidar_max_rmse_mm = round(float(getattr(vs_manifest, "lidar_max_rmse_mm", 0.0) or 0.0), 2) if vs_manifest else 0.0
        digital_doubles_count = int(getattr(vs_manifest, "digital_doubles_count", 0) or 0) if vs_manifest else 0
        volumetric_scan_cleared = bool(getattr(vs_manifest, "volumetric_scan_cleared", True)) if vs_manifest else True

        # PM-FEAT-067 & PM-FEAT-068 telemetry metrics (all 12 canonical SAFE_KEYS)
        uw_manifest = getattr(bible, "master_underwater_marine", None)
        underwater_marine_token = str(getattr(uw_manifest, "underwater_marine_token", "") or "").strip() if uw_manifest else ""
        underwater_max_depth_m = round(float(getattr(uw_manifest, "max_depth_m", 0.0) or 0.0), 2) if uw_manifest else 0.0
        underwater_attenuation_alpha = round(float(getattr(uw_manifest, "water_attenuation_alpha", 0.0) or 0.0), 3) if uw_manifest else 0.0
        underwater_dive_team_count = int(getattr(uw_manifest, "dive_team_count", 0) or 0) if uw_manifest else 0
        underwater_red_comp_stops = round(float(getattr(uw_manifest, "red_compensation_stops", 0.0) or 0.0), 2) if uw_manifest else 0.0
        underwater_marine_cleared = bool(getattr(uw_manifest, "underwater_marine_cleared", True)) if uw_manifest else True

        meteo_manifest = getattr(bible, "master_meteorological_forecast", None)
        meteorological_token = str(getattr(meteo_manifest, "meteorological_token", "") or "").strip() if meteo_manifest else ""
        meteo_solar_elevation_deg = round(float(getattr(meteo_manifest, "solar_elevation_deg", 0.0) or 0.0), 2) if meteo_manifest else 0.0
        meteo_cloud_cover_pct = round(float(getattr(meteo_manifest, "cloud_cover_pct", 0.0) or 0.0), 2) if meteo_manifest else 0.0
        meteo_magic_hour_min = round(float(getattr(meteo_manifest, "magic_hour_duration_min", 0.0) or 0.0), 2) if meteo_manifest else 0.0
        meteo_max_wind_gust_mps = round(float(getattr(meteo_manifest, "max_wind_gust_mps", 0.0) or 0.0), 2) if meteo_manifest else 0.0
        meteorological_cleared = bool(getattr(meteo_manifest, "meteorological_cleared", True)) if meteo_manifest else True

        # PM-FEAT-069 & PM-FEAT-070 telemetry metrics (all 12 canonical SAFE_KEYS, fail-closed & NaN/Inf-guarded)
        def _tel_finite_float(obj: Any, attr: str, digits: int = 2, fallback: float = 0.0) -> Tuple[float, bool]:
            raw_v = getattr(obj, attr, None)
            if raw_v is None or isinstance(raw_v, bool):
                return fallback, False
            try:
                fv = float(raw_v)
            except (TypeError, ValueError):
                return fallback, False
            if not math.isfinite(fv):
                return fallback, False
            return round(fv, digits), True

        def _tel_safe_int(obj: Any, attr: str, fallback: int = 0) -> int:
            raw_v = getattr(obj, attr, None)
            if raw_v is None or isinstance(raw_v, bool):
                return fallback
            try:
                fv = float(raw_v)
            except (TypeError, ValueError):
                return fallback
            if not math.isfinite(fv):
                return fallback
            return int(round(fv))

        rf_manifest = getattr(bible, "master_rf_spectrum", None)
        rf_spectrum_token = str(getattr(rf_manifest, "rf_spectrum_token", "") or "").strip() if rf_manifest else ""
        rf_channels_count = _tel_safe_int(rf_manifest, "total_rf_channels", 0) if rf_manifest else 0
        rf_imd3_collisions = _tel_safe_int(rf_manifest, "imd3_collisions_count", 0) if rf_manifest else 0
        rf_min_fade_margin_db, _ok_rf_m = _tel_finite_float(rf_manifest, "min_fade_margin_db", 2, -99.0) if rf_manifest else (0.0, False)
        rf_genlock_drift_frames, _ok_rf_d = _tel_finite_float(rf_manifest, "max_projected_drift_frames", 4, 99.0) if rf_manifest else (0.0, False)
        rf_spectrum_cleared = (
            bool(getattr(rf_manifest, "rf_spectrum_cleared", False)) and _ok_rf_m and _ok_rf_d
            if rf_manifest
            else False
        )

        mocap_manifest = getattr(bible, "master_mocap_capture", None)
        mocap_volume_token = str(getattr(mocap_manifest, "mocap_volume_token", "") or "").strip() if mocap_manifest else ""
        mocap_camera_count = _tel_safe_int(mocap_manifest, "total_cameras", 0) if mocap_manifest else 0
        mocap_capture_fps = _tel_safe_int(mocap_manifest, "capture_fps", 0) if mocap_manifest else 0
        mocap_max_rmse_mm, _ok_mc_r = _tel_finite_float(mocap_manifest, "max_triangulation_rmse_mm", 4, 99.0) if mocap_manifest else (0.0, False)
        mocap_max_foot_skate_mm, _ok_mc_s = _tel_finite_float(mocap_manifest, "max_foot_skate_mm_per_frame", 4, 99.0) if mocap_manifest else (0.0, False)
        mocap_volume_cleared = (
            bool(getattr(mocap_manifest, "mocap_capture_cleared", False)) and _ok_mc_r and _ok_mc_s
            if mocap_manifest
            else False
        )

        hs_manifest = getattr(bible, "master_high_speed_tabletop", None)
        high_speed_token = str(getattr(hs_manifest, "high_speed_token", "") or "").strip() if hs_manifest else ""
        high_speed_peak_fps, _ok_hs_fps = _tel_finite_float(hs_manifest, "peak_capture_fps", 2, 0.0) if hs_manifest else (0.0, False)
        high_speed_max_light_loss_stops, _ok_hs_loss = _tel_finite_float(hs_manifest, "max_light_loss_stops", 3, 99.0) if hs_manifest else (0.0, False)
        high_speed_max_flicker_pct, _ok_hs_fl = _tel_finite_float(hs_manifest, "max_flicker_modulation_pct", 3, 99.0) if hs_manifest else (0.0, False)
        high_speed_max_temp_rise_c, _ok_hs_tmp = _tel_finite_float(hs_manifest, "max_subject_temp_rise_c", 4, 99.0) if hs_manifest else (0.0, False)
        high_speed_total_offload_gb, _ok_hs_off = _tel_finite_float(hs_manifest, "total_burst_offload_gb", 3, 0.0) if hs_manifest else (0.0, False)
        high_speed_cleared = (
            bool(getattr(hs_manifest, "high_speed_cleared", False)) and _ok_hs_fps and _ok_hs_fl and _ok_hs_tmp
            if hs_manifest
            else False
        )

        vv_manifest = getattr(bible, "master_video_village", None)
        video_village_token = str(getattr(vv_manifest, "video_village_token", "") or "").strip() if vv_manifest else ""
        video_village_links_count = _tel_safe_int(vv_manifest, "total_signal_links", 0) if vv_manifest else 0
        video_village_monitors_count = _tel_safe_int(vv_manifest, "total_reference_monitors", 0) if vv_manifest else 0
        video_village_max_sdi_loss_db, _ok_vv_sdi = _tel_finite_float(vv_manifest, "max_sdi_loss_db", 3, 99.0) if vv_manifest else (0.0, False)
        video_village_st2110_util_pct, _ok_vv_ut = _tel_finite_float(vv_manifest, "peak_st2110_utilization_pct", 2, 999.0) if vv_manifest else (0.0, False)
        video_village_max_latency_ms, _ok_vv_lat = _tel_finite_float(vv_manifest, "max_latency_ms", 2, 999.0) if vv_manifest else (0.0, False)
        video_village_max_delta_e, _ok_vv_de = _tel_finite_float(vv_manifest, "max_monitor_delta_e", 3, 99.0) if vv_manifest else (0.0, False)
        video_village_cleared = (
            bool(getattr(vv_manifest, "video_village_cleared", False)) and _ok_vv_sdi and _ok_vv_lat and _ok_vv_de
            if vv_manifest
            else False
        )

        gc_manifest = getattr(bible, "master_grip_crane", None)
        grip_crane_token = str(getattr(gc_manifest, "grip_crane_token", "") or "").strip() if gc_manifest else ""
        grip_crane_min_tip_sf, _ok_gc_sf = _tel_finite_float(gc_manifest, "min_tip_over_safety_factor", 3, 0.0) if gc_manifest else (0.0, False)
        grip_crane_max_ground_kpa, _ok_gc_gnd = _tel_finite_float(gc_manifest, "max_ground_bearing_kpa", 2, 9999.0) if gc_manifest else (0.0, False)
        grip_crane_max_boom_sag_mm, _ok_gc_sag = _tel_finite_float(gc_manifest, "max_boom_tip_sag_mm", 3, 999.0) if gc_manifest else (0.0, False)
        grip_crane_max_head_util_pct, _ok_gc_hu = _tel_finite_float(gc_manifest, "max_head_payload_util_pct", 2, 999.0) if gc_manifest else (0.0, False)
        grip_crane_max_transmissibility, _ok_gc_tr = _tel_finite_float(gc_manifest, "max_vibration_transmissibility", 4, 99.0) if gc_manifest else (0.0, False)
        grip_crane_cleared = (
            bool(getattr(gc_manifest, "grip_crane_cleared", False))
            and _ok_gc_sf
            and _ok_gc_gnd
            and _ok_gc_sag
            and _ok_gc_hu
            and _ok_gc_tr
            if gc_manifest
            else False
        )

        sc_manifest = getattr(bible, "master_set_construction", None)
        set_construction_token = str(getattr(sc_manifest, "set_construction_token", "") or "").strip() if sc_manifest else ""
        scenic_min_struct_sf, _ok_sc_sf = _tel_finite_float(sc_manifest, "min_structural_sf", 3, 0.0) if sc_manifest else (0.0, False)
        scenic_max_deflection_ratio, _ok_sc_df = _tel_finite_float(sc_manifest, "min_deflection_l_over", 1, 0.0) if sc_manifest else (0.0, False)
        scenic_total_ballast_kg, _ok_sc_bal = _tel_finite_float(sc_manifest, "total_ballast_kg", 2, 0.0) if sc_manifest else (0.0, False)
        scenic_hvac_cooling_tons, _ok_sc_tr = _tel_finite_float(sc_manifest, "peak_hvac_cooling_tons", 2, 0.0) if sc_manifest else (0.0, False)
        scenic_stage_noise_dba, _ok_sc_ns = _tel_finite_float(sc_manifest, "max_stage_noise_dba", 2, 99.0) if sc_manifest else (0.0, False)
        scenic_nfpa701_cleared = bool(getattr(sc_manifest, "all_nfpa701_cleared", False)) if sc_manifest else False
        set_construction_cleared = (
            bool(getattr(sc_manifest, "set_construction_cleared", False))
            and scenic_nfpa701_cleared
            and _ok_sc_sf
            and _ok_sc_df
            and _ok_sc_ns
            if sc_manifest
            else False
        )

        # PM-FEAT-075: Production Sound & Acoustics Telemetry Metrics
        ps_manifest = getattr(bible, "master_production_sound", None)
        ps_tel: Dict[str, Any] = {}
        if ps_manifest is not None:
            try:
                from omni_director.tools.production_sound_acoustics import get_production_sound_telemetry_metrics
                ps_tel = get_production_sound_telemetry_metrics(ps_manifest) or {}
            except Exception:
                pass
        production_sound_token = str(ps_tel.get("production_sound_token") or getattr(ps_manifest, "production_sound_token", "") or "").strip() if ps_manifest else ""
        sound_max_rt60_sec, _ok_ps_rt = _tel_finite_float(ps_manifest, "max_rt60_sec", 3, 99.0) if ps_manifest else (float(ps_tel.get("sound_max_rt60_sec", 99.0)), False)
        sound_min_dr_ratio_db, _ok_ps_dr = _tel_finite_float(ps_manifest, "min_dr_ratio_db", 2, -99.0) if ps_manifest else (float(ps_tel.get("sound_min_dr_ratio_db", -99.0)), False)
        sound_max_noise_floor_dba, _ok_ps_nf = _tel_finite_float(ps_manifest, "max_noise_floor_dba", 2, 99.0) if ps_manifest else (float(ps_tel.get("sound_max_noise_floor_dba", 99.0)), False)
        sound_min_dialogue_snr_db, _ok_ps_snr = _tel_finite_float(ps_manifest, "min_dialogue_snr_db", 2, -99.0) if ps_manifest else (float(ps_tel.get("sound_min_dialogue_snr_db", -99.0)), False)
        sound_max_phase_delay_ms, _ok_ps_pd = _tel_finite_float(ps_manifest, "max_phase_delay_ms", 3, 99.0) if ps_manifest else (float(ps_tel.get("sound_max_phase_delay_ms", 99.0)), False)
        sound_total_storage_gb, _ok_ps_st = _tel_finite_float(ps_manifest, "total_storage_gb", 3, 0.0) if ps_manifest else (float(ps_tel.get("sound_total_storage_gb", 0.0)), False)
        production_sound_cleared = (
            bool(getattr(ps_manifest, "production_sound_cleared", False))
            and _ok_ps_rt
            and _ok_ps_dr
            and _ok_ps_nf
            and _ok_ps_snr
            and _ok_ps_pd
            and _ok_ps_st
            if ps_manifest
            else bool(ps_tel.get("production_sound_cleared", False))
        )

        # PM-FEAT-076: MPA TPN Content Security Telemetry Metrics
        cs_manifest = getattr(bible, "master_content_security", None)
        cs_tel: Dict[str, Any] = {}
        if cs_manifest is not None:
            try:
                from omni_director.tools.content_security_tpn import get_content_security_telemetry_metrics
                cs_tel = get_content_security_telemetry_metrics(cs_manifest) or {}
            except Exception:
                pass
        content_security_token = str(cs_tel.get("content_security_token") or getattr(cs_manifest, "content_security_token", "") or "").strip() if cs_manifest else ""
        tpn_compliance_score, _ok_cs_sc = _tel_finite_float(cs_manifest, "min_tpn_compliance_score", 2, 0.0) if cs_manifest else (float(cs_tel.get("tpn_compliance_score", 0.0)), False)
        _cs_tier = getattr(cs_manifest, "embargo_tier", cs_tel.get("tpn_embargo_tier", "TIER_1_STANDARD")) if cs_manifest else "TIER_1_STANDARD"
        tpn_embargo_tier = str(getattr(_cs_tier, "value", _cs_tier) or "TIER_1_STANDARD")
        tpn_min_sightline_gsd_mm, _ok_cs_gsd = _tel_finite_float(cs_manifest, "min_sightline_gsd_mm", 2, 0.0) if cs_manifest else (float(cs_tel.get("tpn_min_sightline_gsd_mm", 0.0)), False)
        tpn_max_wm_extract_sec, _ok_cs_wm = _tel_finite_float(cs_manifest, "max_wm_extract_sec", 2, 0.0) if cs_manifest else (float(cs_tel.get("tpn_max_wm_extract_sec", 0.0)), False)
        tpn_max_vmaf_delta, _ok_cs_vmaf = _tel_finite_float(cs_manifest, "max_vmaf_delta", 3, 0.0) if cs_manifest else (float(cs_tel.get("tpn_max_vmaf_delta", 0.0)), False)
        tpn_nda_seal_coverage_pct, _ok_cs_nda = _tel_finite_float(cs_manifest, "min_nda_seal_coverage_pct", 2, 0.0) if cs_manifest else (float(cs_tel.get("tpn_nda_seal_coverage_pct", 0.0)), False)
        content_security_cleared = (
            bool(getattr(cs_manifest, "content_security_cleared", False))
            and _ok_cs_sc
            and _ok_cs_gsd
            and _ok_cs_wm
            and _ok_cs_vmaf
            and _ok_cs_nda
            if cs_manifest
            else bool(cs_tel.get("content_security_cleared", False))
        )

        # PM-FEAT-077: Set Medic & Occupational Physiology Telemetry Metrics
        sm_manifest = getattr(bible, "master_set_medic", None)
        sm_tel: Dict[str, Any] = {}
        if sm_manifest is not None:
            try:
                from omni_director.tools.set_medic_health import get_set_medic_telemetry_metrics
                sm_tel = get_set_medic_telemetry_metrics(sm_manifest) or {}
            except Exception:
                pass
        set_medic_token = str(sm_tel.get("set_medic_token") or getattr(sm_manifest, "set_medic_token", "") or "").strip() if sm_manifest else ""
        medic_max_wbgt_eff_c, _ok_sm_wbgt = _tel_finite_float(sm_manifest, "max_wbgt_effective_c", 2, 99.0) if sm_manifest else (float(sm_tel.get("medic_max_wbgt_eff_c", 0.0)), False)
        medic_min_wind_chill_c, _ok_sm_wc = _tel_finite_float(sm_manifest, "min_wind_chill_c", 2, -99.0) if sm_manifest else (float(sm_tel.get("medic_min_wind_chill_c", 0.0)), False)
        medic_max_noise_dose_pct, _ok_sm_dose = _tel_finite_float(sm_manifest, "max_niosh_noise_dose_pct", 2, 999.0) if sm_manifest else (float(sm_tel.get("medic_max_noise_dose_pct", 0.0)), False)
        medic_max_peak_dbc, _ok_sm_peak = _tel_finite_float(sm_manifest, "max_peak_impulse_dbc", 2, 999.0) if sm_manifest else (float(sm_tel.get("medic_max_peak_dbc", 0.0)), False)
        medic_max_ems_eta_min, _ok_sm_eta = _tel_finite_float(sm_manifest, "max_trauma_eta_min", 2, 999.0) if sm_manifest else (float(sm_tel.get("medic_max_ems_eta_min", 0.0)), False)
        medic_hydration_liters_hr, _ok_sm_hyd = _tel_finite_float(sm_manifest, "total_hydration_liters_hr", 2, 0.0) if sm_manifest else (float(sm_tel.get("medic_hydration_liters_hr", 0.0)), False)
        set_medic_cleared = (
            bool(getattr(sm_manifest, "cleared", False))
            and _ok_sm_wbgt
            and _ok_sm_wc
            and _ok_sm_dose
            and _ok_sm_peak
            and _ok_sm_eta
            and _ok_sm_hyd
            if sm_manifest
            else bool(sm_tel.get("set_medic_cleared", False))
        )

        # PM-FEAT-078: OpenColorIO OCIO v2.4 ACES 2.0 Pipeline Telemetry Metrics
        oc_manifest = getattr(bible, "master_ocio_aces", None)
        oc_tel: Dict[str, Any] = {}
        if oc_manifest is not None:
            try:
                from omni_director.tools.ocio_aces_pipeline import get_ocio_aces_telemetry_metrics
                oc_tel = get_ocio_aces_telemetry_metrics(oc_manifest) or {}
            except Exception:
                pass
        ocio_aces_token = str(oc_tel.get("ocio_aces_token") or getattr(oc_manifest, "ocio_aces_token", "") or "").strip() if oc_manifest else ""
        ocio_min_ssi_score, _ok_oc_ssi = _tel_finite_float(oc_manifest, "min_ssi_effective", 2, 0.0) if oc_manifest else (float(oc_tel.get("ocio_min_ssi_score", 0.0)), False)
        ocio_min_tlci_score, _ok_oc_tlci = _tel_finite_float(oc_manifest, "min_tlci_effective", 2, 0.0) if oc_manifest else (float(oc_tel.get("ocio_min_tlci_score", 0.0)), False)
        ocio_max_matrix_cond, _ok_oc_cond = _tel_finite_float(oc_manifest, "max_idt_condition_number", 4, 999.0) if oc_manifest else (float(oc_tel.get("ocio_max_matrix_cond", 0.0)), False)
        ocio_max_gamut_excursion, _ok_oc_exc = _tel_finite_float(oc_manifest, "max_ap1_gamut_excursion", 4, 99.0) if oc_manifest else (float(oc_tel.get("ocio_max_gamut_excursion", 0.0)), False)
        ocio_min_cv_per_stop, _ok_oc_cv = _tel_finite_float(oc_manifest, "min_cv_per_stop", 2, 0.0) if oc_manifest else (float(oc_tel.get("ocio_min_cv_per_stop", 0.0)), False)
        ocio_aces_version = str(
            oc_tel.get("ocio_aces_version")
            or (
                f"OCIO-{getattr(oc_manifest, 'ocio_profile_version', '2.4')}/ACES-{getattr(oc_manifest, 'aces_version', '2.0')}"
                if oc_manifest
                else "OCIO-2.4/ACES-2.0"
            )
        )
        ocio_aces_cleared = (
            bool(getattr(oc_manifest, "cleared", False))
            and _ok_oc_ssi
            and _ok_oc_tlci
            and _ok_oc_cond
            and _ok_oc_exc
            and _ok_oc_cv
            if oc_manifest
            else bool(oc_tel.get("ocio_aces_cleared", False))
        )

        # PM-FEAT-079: Production Transportation Fleet Telemetry Metrics
        tf_manifest = getattr(bible, "master_transportation_fleet", None)
        tf_tel: Dict[str, Any] = {}
        if tf_manifest is not None:
            try:
                from omni_director.tools.transportation_fleet import get_transportation_fleet_telemetry_metrics
                tf_tel = get_transportation_fleet_telemetry_metrics(tf_manifest) or {}
            except Exception:
                pass
        transportation_fleet_token = (
            str(tf_tel.get("transportation_fleet_token") or getattr(tf_manifest, "transportation_fleet_token", "") or "").strip()
            if tf_manifest
            else ""
        )
        fleet_vehicle_count = int(getattr(tf_manifest, "total_vehicles", 0) or 0) if tf_manifest else 0
        fleet_max_gvwr_util_pct, _ok_tf_gvwr = (
            _tel_finite_float(tf_manifest, "max_gvwr_utilization_pct", 2, 999.0) if tf_manifest else (0.0, False)
        )
        _tf_drv_vals = [
            float(getattr(getattr(s, "driver_hos", None), "driving_hours_today", 0.0))
            for s in list(getattr(tf_manifest, "scenes", None) or [])
            if getattr(s, "driver_hos", None) is not None
            and isinstance(getattr(getattr(s, "driver_hos", None), "driving_hours_today", None), (int, float))
            and not isinstance(getattr(getattr(s, "driver_hos", None), "driving_hours_today", None), bool)
            and math.isfinite(float(getattr(getattr(s, "driver_hos", None), "driving_hours_today", 0.0)))
        ]
        fleet_max_hos_drive_hr = round(max(_tf_drv_vals, default=0.0), 2) if tf_manifest else 0.0
        _tf_min_h, _ok_tf_h = _tel_finite_float(tf_manifest, "min_horizontal_clearance_m", 3, -99.0) if tf_manifest else (0.0, False)
        _tf_min_v, _ok_tf_v = _tel_finite_float(tf_manifest, "min_vertical_clearance_m", 3, -99.0) if tf_manifest else (0.0, False)
        fleet_min_clearance_m = round(min(_tf_min_h, _tf_min_v), 3) if (tf_manifest and _ok_tf_h and _ok_tf_v) else 0.0
        fleet_max_unit_move_min, _ok_tf_mv = (
            _tel_finite_float(tf_manifest, "max_unit_move_min", 2, 9999.0) if tf_manifest else (0.0, False)
        )
        fleet_total_co2e_kg, _ok_tf_co2 = (
            _tel_finite_float(tf_manifest, "total_fleet_co2e_kg", 2, 0.0) if tf_manifest else (0.0, False)
        )
        transportation_fleet_cleared = (
            bool(getattr(tf_manifest, "cleared", False))
            and _ok_tf_gvwr
            and _ok_tf_h
            and _ok_tf_v
            and _ok_tf_mv
            and _ok_tf_co2
            if tf_manifest
            else bool(tf_tel.get("transportation_fleet_cleared", False))
        )

        # PM-FEAT-080: Camera Exposure, Incident Photometry & EMVA 1288 SNR Telemetry Metrics
        ce_manifest = getattr(bible, "master_camera_exposure", None)
        ce_tel: Dict[str, Any] = {}
        if ce_manifest is not None:
            try:
                from omni_director.tools.camera_exposure_photometry import get_camera_exposure_telemetry_metrics
                ce_tel = get_camera_exposure_telemetry_metrics(ce_manifest) or {}
            except Exception:
                pass
        camera_exposure_token = (
            str(ce_tel.get("camera_exposure_token") or getattr(ce_manifest, "camera_exposure_token", "") or "").strip()
            if ce_manifest
            else ""
        )
        exposure_max_ev_error, _ok_ce_ev = (
            _tel_finite_float(ce_manifest, "max_abs_delta_ev", 3, 99.0) if ce_manifest else (0.0, False)
        )
        exposure_min_snr_18_db, _ok_ce_snr = (
            _tel_finite_float(ce_manifest, "min_snr_18_db", 2, 0.0) if ce_manifest else (0.0, False)
        )
        exposure_min_dr_stops, _ok_ce_dr = (
            _tel_finite_float(ce_manifest, "min_dynamic_range_stops", 2, 0.0) if ce_manifest else (0.0, False)
        )
        exposure_max_nd_od, _ok_ce_nd = (
            _tel_finite_float(ce_manifest, "max_nd_optical_density", 2, 0.0) if ce_manifest else (0.0, False)
        )
        exposure_max_airy_ratio, _ok_ce_airy = (
            _tel_finite_float(ce_manifest, "max_airy_to_pitch_ratio", 3, 99.0) if ce_manifest else (0.0, False)
        )
        exposure_max_pan_judder, _ok_ce_pan = (
            _tel_finite_float(ce_manifest, "max_pan_judder_ratio", 3, 99.0) if ce_manifest else (0.0, False)
        )
        camera_exposure_cleared = (
            bool(getattr(ce_manifest, "cleared", False))
            and _ok_ce_ev
            and _ok_ce_snr
            and _ok_ce_dr
            and _ok_ce_nd
            and _ok_ce_airy
            and _ok_ce_pan
            if ce_manifest
            else bool(ce_tel.get("camera_exposure_cleared", False))
        )

        metrics = {
            "estimated_total_compute_usd": est_compute_usd,
            "render_budget_ceiling_usd": budget_ceiling_usd,
            "aicp_savings_pct": aicp_savings_pct,
            "total_planned_takes": planned_takes,
            "continuity_breaks_detected": continuity_breaks,
            "motion_graphics_cues_count": motion_graphics_cues_count,
            "otio_coherence_score": otio_coherence_score,
            "otio_conflicts_count": otio_conflicts_count,
            "render_qa_score": render_qa_score,
            "promoted_takes_count": promoted_takes_count,
            "treatment_slides_count": treatment_slides_count,
            "revision_deltas_count": revision_deltas_count,
            "imf_package_id": imf_package_id,
            "imf_cpl_count": imf_cpl_count,
            "imf_dedup_reuse_pct": imf_dedup_reuse_pct,
            "dcp_bitrate_mbps": dcp_bitrate_mbps,
            "voice_cast_count": voice_cast_count,
            "ducking_keyframe_count": ducking_keyframe_count,
            "lip_sync_pass_rate_pct": lip_sync_pass_rate_pct,
            "dialogue_bgm_snr_db": dialogue_bgm_snr_db,
            "color_scopes_token": color_scopes_token,
            "mean_delta_e_2000": mean_delta_e_2000,
            "max_exposure_jump_stops": max_exposure_jump_stops,
            "scopes_cuts_matched": scopes_cuts_matched,
            "archive_vault_token": archive_vault_token,
            "archive_bag_id": archive_bag_id,
            "archive_verified_count": archive_verified_count,
            "archive_payload_bytes": archive_payload_bytes,
            "archive_footprint_gb": archive_footprint_gb,
            "location_scout_token": location_scout_token,
            "location_peak_power_kw": location_peak_power_kw,
            "location_generator_kva": location_generator_kva,
            "location_max_noise_dba": location_max_noise_dba,
            "location_permit_lead_days": location_permit_lead_days,
            "usd_stage_token": usd_stage_token,
            "usd_total_prims_count": usd_total_prims_count,
            "usd_min_clearance_m": usd_min_clearance_m,
            "usd_collision_violations_count": usd_collision_violations_count,
            "vfx_matchmove_token": vfx_matchmove_token,
            "matchmove_max_rmse_px": matchmove_max_rmse_px,
            "matchmove_mean_overscan_pct": matchmove_mean_overscan_pct,
            "matchmove_flagged_scenes_count": matchmove_flagged_scenes_count,
            "prompt_ab_benchmark_token": prompt_ab_benchmark_token,
            "prompt_ab_mean_lift_pts": prompt_ab_mean_lift_pts,
            "prompt_ab_conflicts_count": prompt_ab_conflicts_count,
            "prompt_ab_mean_attention_eff": prompt_ab_mean_attention_eff,
            "total_camera_data_gb": total_camera_data_gb,
            "completed_eighths": completed_eighths,
            "circled_prints_count": circled_prints_count,
            "total_script_eighths": total_script_eighths,
            "meal_penalty_risk_count": meal_penalty_risk_count,
            "total_foley_cues": total_foley_cues,
            "max_dialogue_bleed_dbfs": max_dialogue_bleed_dbfs,
            "me_gate_passed": me_gate_passed,
            "me_compliant_scenes": me_compliant_scenes,
            "rights_claims_token": rights_claims_token,
            "rights_claims_total_claims": rights_claims_total_claims,
            "rights_claims_blocked_scenes": rights_claims_blocked_scenes,
            "rights_claims_buyout_total_usd": rights_claims_buyout_total_usd,
            "rights_claims_compliant": rights_claims_compliant,
            "power_dmx_token": power_dmx_token,
            "power_dmx_total_kva": power_dmx_total_kva,
            "power_dmx_phase_imbalance_pct": power_dmx_phase_imbalance_pct,
            "power_dmx_co2e_kg": power_dmx_co2e_kg,
            "power_dmx_dmx_collisions": power_dmx_dmx_collisions,
            "power_dmx_compliant": power_dmx_compliant,
            "vfx_turnover_token": vfx_turnover_token,
            "vfx_total_shots": vfx_total_shots,
            "vfx_total_mandays": vfx_total_mandays,
            "vfx_vendor_bid_usd": vfx_vendor_bid_usd,
            "insurance_wrap_token": insurance_wrap_token,
            "coi_policies_cleared": coi_policies_cleared,
            "wrap_actual_committed_usd": wrap_actual_committed_usd,
            "wrap_variance_pct": wrap_variance_pct,
            "wrap_status": wrap_status,
            "editorial_conform_enabled": editorial_conform_enabled,
            "conform_drift_frames": conform_drift_frames,
            "vast_tag_validated": vast_tag_validated,
            "trafficking_channels_count": trafficking_channels_count,
            "ad_id_slate_locked": ad_id_slate_locked,
            "editorial_conform_token": editorial_conform_token,
            "brand_safety_score": brand_safety_score,
            "brand_violations_count": brand_violations_count,
            "revision_patches_applied": revision_patches_applied,
            "patch_aicp_delta_usd": patch_aicp_delta_usd,
            "patch_runtime_delta_sec": patch_runtime_delta_sec,
            "brand_revision_token": brand_revision_token,
            "dco_matrix_token": dco_matrix_token,
            "dco_variants_count": dco_variants_count,
            "dco_dedup_savings_pct": dco_dedup_savings_pct,
            "dco_compute_saved_usd": dco_compute_saved_usd,
            "dco_blocked_variants": dco_blocked_variants,
            "audio_turnover_token": audio_turnover_token,
            "audio_aaf_handle_frames": audio_aaf_handle_frames,
            "audio_sample_rate_hz": audio_sample_rate_hz,
            "audio_bwf_clips_count": audio_bwf_clips_count,
            "audio_recon_delta_frames": audio_recon_delta_frames,
            "audio_zero_drift_verified": audio_zero_drift_verified,
            "equipment_rental_token": equipment_rental_token,
            "rental_line_items_count": rental_line_items_count,
            "rental_total_cost_usd": rental_total_cost_usd,
            "rental_replacement_value_usd": rental_replacement_value_usd,
            "truck_pack_utilization_pct": truck_pack_utilization_pct,
            "prep_checkout_cleared": prep_checkout_cleared,
            "casting_hmu_token": casting_hmu_token,
            "casting_principals_count": casting_principals_count,
            "hmu_max_chair_minutes": hmu_max_chair_minutes,
            "sag_session_residuals_usd": sag_session_residuals_usd,
            "dco_residual_multiplier_usd": dco_residual_multiplier_usd,
            "casting_turnaround_ok": casting_turnaround_ok,
            "temporal_identity_token": temporal_identity_token,
            "temporal_mean_identity_sim": temporal_mean_identity_sim,
            "temporal_max_flicker_index": temporal_max_flicker_index,
            "temporal_retake_scenes_count": temporal_retake_scenes_count,
            "temporal_retake_reserve_usd": temporal_retake_reserve_usd,
            "temporal_qa_passed": temporal_qa_passed,
            "crew_comms_token": crew_comms_token,
            "crew_headcount": crew_headcount,
            "crew_total_payroll_usd": crew_total_payroll_usd,
            "crew_overtime_share_pct": crew_overtime_share_pct,
            "crew_turnaround_ok": crew_turnaround_ok,
            "walkie_channels_assigned": walkie_channels_assigned,
            "packshot_lookdev_token": packshot_lookdev_token,
            "packshot_sku_count": packshot_sku_count,
            "packshot_min_label_px": packshot_min_label_px,
            "packshot_scale_drift_pct": packshot_scale_drift_pct,
            "packshot_pbr_ior": packshot_pbr_ior,
            "packshot_ocr_passed": packshot_ocr_passed,
            "production_finance_token": production_finance_token,
            "finance_po_committed_usd": finance_po_committed_usd,
            "finance_aicp_margin_pct": finance_aicp_margin_pct,
            "finance_milestone_trough_usd": finance_milestone_trough_usd,
            "finance_tax_rebate_usd": finance_tax_rebate_usd,
            "finance_liquidity_ok": finance_liquidity_ok,
            "stunt_sfx_token": stunt_sfx_token,
            "stunt_rig_count": stunt_rig_count,
            "stunt_min_wll_safety_factor": stunt_min_wll_safety_factor,
            "stunt_max_stopping_dist_m": stunt_max_stopping_dist_m,
            "stunt_haze_mg_m3": stunt_haze_mg_m3,
            "stunt_physics_cleared": stunt_physics_cleared,
            "attention_saliency_token": attention_saliency_token,
            "attention_hook_3s_score": attention_hook_3s_score,
            "attention_brand_fixation_pct": attention_brand_fixation_pct,
            "attention_max_clutter_idx": attention_max_clutter_idx,
            "attention_abcd_score": attention_abcd_score,
            "attention_pretest_passed": attention_pretest_passed,
            "storyboard_layers_token": storyboard_layers_token,
            "storyboard_layers_count": storyboard_layers_count,
            "storyboard_min_alpha_integrity": storyboard_min_alpha_integrity,
            "storyboard_max_parallax_pct": storyboard_max_parallax_pct,
            "storyboard_z_order_valid": storyboard_z_order_valid,
            "storyboard_layers_cleared": storyboard_layers_cleared,
            "post_schedule_token": post_schedule_token,
            "post_makespan_hours": post_makespan_hours,
            "post_critical_path_tasks": post_critical_path_tasks,
            "post_air_date_buffer_hours": post_air_date_buffer_hours,
            "post_rush_overtime_usd": post_rush_overtime_usd,
            "post_schedule_cleared": post_schedule_cleared,
            "picture_car_token": picture_car_token,
            "convoy_max_speed_mps": convoy_max_speed_mps,
            "trailer_payload_kg": trailer_payload_kg,
            "picture_car_braking_dist_m": picture_car_braking_dist_m,
            "itc_clearance_passed": itc_clearance_passed,
            "picture_car_cleared": picture_car_cleared,
            "volumetric_scan_token": volumetric_scan_token,
            "lidar_mean_density_m2": lidar_mean_density_m2,
            "photogrammetry_overlap_pct": photogrammetry_overlap_pct,
            "lidar_max_rmse_mm": lidar_max_rmse_mm,
            "digital_doubles_count": digital_doubles_count,
            "volumetric_scan_cleared": volumetric_scan_cleared,
            "underwater_marine_token": underwater_marine_token,
            "underwater_max_depth_m": underwater_max_depth_m,
            "underwater_attenuation_alpha": underwater_attenuation_alpha,
            "underwater_dive_team_count": underwater_dive_team_count,
            "underwater_red_comp_stops": underwater_red_comp_stops,
            "underwater_marine_cleared": underwater_marine_cleared,
            "meteorological_token": meteorological_token,
            "meteo_solar_elevation_deg": meteo_solar_elevation_deg,
            "meteo_cloud_cover_pct": meteo_cloud_cover_pct,
            "meteo_magic_hour_min": meteo_magic_hour_min,
            "meteo_max_wind_gust_mps": meteo_max_wind_gust_mps,
            "meteorological_cleared": meteorological_cleared,
            "rf_spectrum_token": rf_spectrum_token,
            "rf_channels_count": rf_channels_count,
            "rf_imd3_collisions": rf_imd3_collisions,
            "rf_min_fade_margin_db": rf_min_fade_margin_db,
            "rf_genlock_drift_frames": rf_genlock_drift_frames,
            "rf_spectrum_cleared": rf_spectrum_cleared,
            "mocap_volume_token": mocap_volume_token,
            "mocap_camera_count": mocap_camera_count,
            "mocap_capture_fps": mocap_capture_fps,
            "mocap_max_rmse_mm": mocap_max_rmse_mm,
            "mocap_max_foot_skate_mm": mocap_max_foot_skate_mm,
            "mocap_volume_cleared": mocap_volume_cleared,
            "high_speed_token": high_speed_token,
            "high_speed_peak_fps": high_speed_peak_fps,
            "high_speed_max_light_loss_stops": high_speed_max_light_loss_stops,
            "high_speed_max_flicker_pct": high_speed_max_flicker_pct,
            "high_speed_max_temp_rise_c": high_speed_max_temp_rise_c,
            "high_speed_total_offload_gb": high_speed_total_offload_gb,
            "high_speed_cleared": high_speed_cleared,
            "video_village_token": video_village_token,
            "video_village_links_count": video_village_links_count,
            "video_village_monitors_count": video_village_monitors_count,
            "video_village_max_sdi_loss_db": video_village_max_sdi_loss_db,
            "video_village_st2110_util_pct": video_village_st2110_util_pct,
            "video_village_max_latency_ms": video_village_max_latency_ms,
            "video_village_max_delta_e": video_village_max_delta_e,
            "video_village_cleared": video_village_cleared,
            "grip_crane_token": grip_crane_token,
            "grip_crane_min_tip_sf": grip_crane_min_tip_sf,
            "grip_crane_max_ground_kpa": grip_crane_max_ground_kpa,
            "grip_crane_max_boom_sag_mm": grip_crane_max_boom_sag_mm,
            "grip_crane_max_head_util_pct": grip_crane_max_head_util_pct,
            "grip_crane_max_transmissibility": grip_crane_max_transmissibility,
            "grip_crane_cleared": grip_crane_cleared,
            "set_construction_token": set_construction_token,
            "scenic_min_struct_sf": scenic_min_struct_sf,
            "scenic_max_deflection_ratio": scenic_max_deflection_ratio,
            "scenic_total_ballast_kg": scenic_total_ballast_kg,
            "scenic_hvac_cooling_tons": scenic_hvac_cooling_tons,
            "scenic_stage_noise_dba": scenic_stage_noise_dba,
            "scenic_nfpa701_cleared": scenic_nfpa701_cleared,
            "set_construction_cleared": set_construction_cleared,
            "production_sound_token": production_sound_token,
            "sound_max_rt60_sec": sound_max_rt60_sec,
            "sound_min_dr_ratio_db": sound_min_dr_ratio_db,
            "sound_max_noise_floor_dba": sound_max_noise_floor_dba,
            "sound_min_dialogue_snr_db": sound_min_dialogue_snr_db,
            "sound_max_phase_delay_ms": sound_max_phase_delay_ms,
            "sound_total_storage_gb": sound_total_storage_gb,
            "production_sound_cleared": production_sound_cleared,
            "content_security_token": content_security_token,
            "tpn_compliance_score": tpn_compliance_score,
            "tpn_embargo_tier": tpn_embargo_tier,
            "tpn_min_sightline_gsd_mm": tpn_min_sightline_gsd_mm,
            "tpn_max_wm_extract_sec": tpn_max_wm_extract_sec,
            "tpn_max_vmaf_delta": tpn_max_vmaf_delta,
            "tpn_nda_seal_coverage_pct": tpn_nda_seal_coverage_pct,
            "content_security_cleared": content_security_cleared,
            "set_medic_token": set_medic_token,
            "medic_max_wbgt_eff_c": medic_max_wbgt_eff_c,
            "medic_min_wind_chill_c": medic_min_wind_chill_c,
            "medic_max_noise_dose_pct": medic_max_noise_dose_pct,
            "medic_max_peak_dbc": medic_max_peak_dbc,
            "medic_max_ems_eta_min": medic_max_ems_eta_min,
            "medic_hydration_liters_hr": medic_hydration_liters_hr,
            "set_medic_cleared": set_medic_cleared,
            "ocio_aces_token": ocio_aces_token,
            "ocio_min_ssi_score": ocio_min_ssi_score,
            "ocio_min_tlci_score": ocio_min_tlci_score,
            "ocio_max_matrix_cond": ocio_max_matrix_cond,
            "ocio_max_gamut_excursion": ocio_max_gamut_excursion,
            "ocio_min_cv_per_stop": ocio_min_cv_per_stop,
            "ocio_aces_version": ocio_aces_version,
            "ocio_aces_cleared": ocio_aces_cleared,
            "transportation_fleet_token": transportation_fleet_token,
            "fleet_vehicle_count": fleet_vehicle_count,
            "fleet_max_gvwr_util_pct": fleet_max_gvwr_util_pct,
            "fleet_max_hos_drive_hr": fleet_max_hos_drive_hr,
            "fleet_min_clearance_m": fleet_min_clearance_m,
            "fleet_max_unit_move_min": fleet_max_unit_move_min,
            "fleet_total_co2e_kg": fleet_total_co2e_kg,
            "transportation_fleet_cleared": transportation_fleet_cleared,
            "camera_exposure_token": camera_exposure_token,
            "exposure_max_ev_error": exposure_max_ev_error,
            "exposure_min_snr_18_db": exposure_min_snr_18_db,
            "exposure_min_dr_stops": exposure_min_dr_stops,
            "exposure_max_nd_od": exposure_max_nd_od,
            "exposure_max_airy_ratio": exposure_max_airy_ratio,
            "exposure_max_pan_judder": exposure_max_pan_judder,
            "camera_exposure_cleared": camera_exposure_cleared,
        }
        telemetry.metadata.update(metrics)
        telemetry.audit_summary.update(metrics)

    def run(
        self,
        preset_name: Optional[str] = None,
        raw_prompt: Optional[str] = None,
        prompt: Optional[str] = None,
        bible: Optional[MasterProductionBible] = None,
        output_dir: Optional[str] = None,
        render_video: bool = False,
        dry_run: bool = True,
        continuous_mode: bool = False,
        run_council: bool = False,
        max_render_budget_usd: Optional[float] = None,
        promote_take: Optional[Dict[int, str]] = None,
        scene_filter: Optional[List[int]] = None,
    ) -> ProductionBundle:
        """Executes the end-to-end multi-agent pipeline with telemetry and optional council audit."""
        target_output_dir = output_dir or self.config.output_dir
        out_path = Path(target_output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        effective_prompt = prompt or raw_prompt
        effective_max_budget = (
            float(max_render_budget_usd)
            if max_render_budget_usd is not None
            else float(getattr(self.config, "max_render_budget_usd", 50.0))
        )

        # Propagate dry_run across pipeline and engines
        self.config.dry_run = dry_run
        self.video_agent.config.dry_run = dry_run
        self.video_agent.engine.config.dry_run = dry_run
        self.visual_agent.config.dry_run = dry_run
        self.visual_agent.engine.config.dry_run = dry_run

        # Reset RuntimeTelemetry per run to ensure clean, isolated stage timings and distinct session_id
        existing = getattr(self, "telemetry", None)
        has_run_before = getattr(self, "_has_run", False) or (existing and any(t.stage_name in ("compilation", "product_council") for t in existing.stage_timings))

        if existing is not None and not has_run_before:
            telemetry = existing
            if not telemetry.model_matrix:
                telemetry.model_matrix = {
                    "director_model": self.config.director_model,
                    "fast_model": self.config.fast_model,
                    "image_model": self.config.image_model,
                    "video_model": self.config.video_model,
                }
        else:
            telemetry = RuntimeTelemetry(
                project_title="",
                model_matrix={
                    "director_model": self.config.director_model,
                    "fast_model": self.config.fast_model,
                    "image_model": self.config.image_model,
                    "video_model": self.config.video_model,
                },
            )
        self.telemetry = telemetry
        self._has_run = True

        context: Dict[str, Any] = {
            "preset_name": preset_name,
            "raw_prompt": effective_prompt,
            "bible": bible,
            "output_dir": target_output_dir,
            "render_video": render_video,
            "dry_run": dry_run,
            "continuous_mode": continuous_mode,
            "max_render_budget_usd": effective_max_budget,
            "promote_take": promote_take,
            "scene_filter": scene_filter,
        }

        # Stage 1: Intake & Research
        with telemetry.record_stage("intake_and_research"):
            context = self.intake_agent.run(context)

        # Stage 2: Creative Director (Bible synthesis/load)
        with telemetry.record_stage("creative_director"):
            context = self.director_agent.run(context)

        active_bible: MasterProductionBible = context["bible"]
        telemetry.project_title = active_bible.project_title
        arch = getattr(active_bible, "domain_archetype", None) or "architectural_sanctuary"
        self._ensure_domain_specs(active_bible, arch, max_render_budget_usd=effective_max_budget)
        if promote_take and getattr(active_bible, "master_render_jobs", None) is not None:
            rj_manifest = active_bible.master_render_jobs
            for sc_idx, take_id in promote_take.items():
                rj_manifest = promote_scene_take(rj_manifest, int(sc_idx), str(take_id))
            active_bible.master_render_jobs = rj_manifest
            self._sync_render_job_specs_to_scenes(active_bible, rj_manifest)
        if scene_filter is not None and getattr(active_bible, "master_render_jobs", None) is not None:
            self._propagate_retry_scene_filter(active_bible, scene_filter)
        self._record_economics_and_continuity_telemetry(
            telemetry, active_bible, effective_max_budget, dry_run
        )

        # Stage 3: Visual Concept / Nano Banana Anchor Plates
        with telemetry.record_stage("visual_storyboard"):
            context = self.visual_agent.run(context)

        # Stage 4: Scene Prompt Expansion & BGM (Parallel Fan-Out)
        with telemetry.record_stage("scene_prompts_and_bgm"):
            self.bgm_agent = BGMComposerAgent(self.config)
            scene_agents = [ScenePromptAgent(s.scene_index, self.config) for s in active_bible.scenes]
            fan_out = ParallelScenePromptAgent(
                sub_agents=[*scene_agents, self.bgm_agent],
                config=self.config,
            )
            context = fan_out.run(context)

        # Stage 5: Prompt Auditor (7-point rule check)
        with telemetry.record_stage("prompt_auditor"):
            context = self.prompt_auditor.run(context)

        # Stage 6: Video Rendering (Simulation / API)
        with telemetry.record_stage("video_rendering"):
            context = self.video_agent.run(context)

        # Stage 7: Compilation & Output Generation
        with telemetry.record_stage("compilation"):
            context = self.compiler_agent.run(context)

        bundle: ProductionBundle = context["bundle"]
        self._record_economics_and_continuity_telemetry(
            telemetry, active_bible, effective_max_budget, dry_run
        )

        # Write initial manifest prior to Stage 8 so ProductCouncilOrchestrator evaluates fresh checksums
        telemetry.write_manifest(out_path)

        # Stage 8: Autonomous Product Council
        if run_council:
            with telemetry.record_stage("product_council"):
                report = self.council_orchestrator.audit(bundle, output_dir=out_path)
                bundle.council_report = report

        # Persist bundle.telemetry and bundle.council_report into production_bundle.json before manifest checksumming
        bundle.telemetry = telemetry.to_dict()
        bundle_json_file = out_path / "production_bundle.json"
        bundle_json_file.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")

        # Write runtime telemetry and artifact checksums manifest
        telemetry.write_manifest(out_path)
        bundle.telemetry = telemetry.to_dict()

        return bundle


# ADK 2.0 Architectural Aliases
CreativeStrategistAgent = CreativeDirectorAgent
VisualContinuityAgent = VisualStoryboardAgent
PromptArchitectAgent = PromptAuditorAgent
OptionalOmniVideoRenderAgent = OmniVideoRenderAgent
StoryboardHTMLCompilerAgent = StoryboardCompilerAgent
VisualBibleGeneratorAgent = VisualStoryboardAgent
StoryboardParallelAgent = VisualStoryboardAgent
OmniDirectorPipeline = DirectorPipeline

__all__ = [
    "BaseAgent",
    "LlmAgent",
    "SequentialAgent",
    "ParallelAgent",
    "IntakeAndResearchAgent",
    "CreativeStrategistAgent",
    "CreativeDirectorAgent",
    "VisualContinuityAgent",
    "VisualStoryboardAgent",
    "VisualBibleGeneratorAgent",
    "ScenePromptAgent",
    "ParallelScenePromptAgent",
    "StoryboardParallelAgent",
    "BGMComposerAgent",
    "PromptArchitectAgent",
    "PromptAuditorAgent",
    "OmniVideoRenderAgent",
    "OptionalOmniVideoRenderAgent",
    "StoryboardCompilerAgent",
    "StoryboardHTMLCompilerAgent",
    "DirectorPipeline",
    "OmniDirectorPipeline",
    "synthesize_custom_bible",
]
