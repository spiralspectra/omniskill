"""Autonomous Product Council Orchestrator for Omni Movie Director ADK 2.0.

Evaluates productions across 4 specialized personas:
1. council-fde: Forward Deployed Engineer & Production Rigor (Schema, outputs, bundle structure)
2. council-agent-engineer: Prompt Architect & Heuristics (7-Point audit, self-healing, zero 3.1)
3. council-strategist: Creative Strategist (Domain archetypes, narrative, positive invariants)
4. council-ux-designer: UX & Visual Continuity (ViewBox, SMPTE safe guides, SVG keyframes)
"""

from __future__ import annotations

import json
import logging
import math
import re
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from pydantic import ConfigDict

from omni_director.config import (
    FORBIDDEN_LEGACY_PATTERNS,
    DirectorConfig,
    cfg,
    validate_model_identifier,
)
import omni_director.presets as _presets_mod
from omni_director.presets import (
    DOMAIN_ARCHETYPES,
    classify_brief_domain,
    get_domain_localization_spec,
    get_domain_spotting_spec,
    get_domain_s3d_spec,
    get_domain_accessibility_spec,
    get_domain_wardrobe_prop_spec,
    get_domain_render_economics_spec,
    get_domain_motion_graphics_spec,
    get_domain_otio_coherence_spec,
    get_domain_render_job_spec,
    get_domain_pitch_treatment_spec,
    get_domain_imf_dcp_profile,
    get_domain_voice_ducking_profile,
    get_domain_color_scopes_profile,
    get_domain_archive_vault_profile,
    get_domain_location_scout_profile,
    get_domain_usd_stage_profile,
    get_domain_matchmove_profile,
    get_domain_prompt_ab_profile,
    get_domain_script_supervisor_profile,
    get_domain_foley_me_profile,
    get_domain_rights_claims_profile,
    get_domain_power_dmx_profile,
    get_domain_vfx_turnover_profile,
    get_domain_insurance_wrap_profile,
    get_domain_editorial_conform_profile,
    get_domain_brand_guardrail_profile,
    get_domain_dco_matrix_profile,
    get_domain_audio_turnover_profile,
    get_domain_equipment_rental_profile,
    get_domain_casting_hmu_profile,
    get_domain_temporal_identity_profile,
    get_domain_crew_payroll_comms_profile,
    get_domain_product_packshot_profile,
    get_domain_production_finance_profile,
    get_domain_stunt_sfx_profile,
    get_domain_attention_saliency_profile,
)
from omni_director.schemas import (
    AttentionPretestVerdictEnum,
    BrandSafetySeverityEnum,
    ConformCheckStatusEnum,
    LabelLegibilityStatusEnum,
    PoEncumbranceStatusEnum,
    StorytellingMode,
    CouncilFinding,
    CouncilFindingSeverity,
    CouncilPersona,
    MasterLocationScoutManifest,
    MasterProductionBible,
    MasterUsdStageManifest,
    PersonaReviewResult,
    PrepCheckoutStatusEnum,
    ProductCouncilReport,
    ProductFeatureProposal,
    ProductionBundle,
    ResidualCycleStatusEnum,
    SENIOR_PM_PERSONA_PROMPT,
    SolarWindowSuitabilityEnum,
    SpatialClearanceStatusEnum,
    StuntPhysicsClearanceEnum,
    TemporalQaVerdictEnum,
    WrapVarianceStatusEnum,
    load_bible_from_json,
    __version__,
)
from omni_director.telemetry import SECRET_PATTERN, verify_bundle_checksums
from omni_director.tools.c2pa_provenance import verify_model_lineage_2026
from omni_director.tools.html_compiler import compile_storyboard_html
from omni_director.tools.prompt_auditor import (
    audit_bible_inter_scene_continuity,
    audit_omni_scene_prompt,
    heal_omni_scene_prompt,
    compile_clean_omni_prompt,
)

logger = logging.getLogger("omni_director.council")


def _v231_float_or_fail(val: Any, fail_default: float) -> float:
    """Fail-closed float coercion for v2.31 physics/attention QA checks.

    Returns ``fail_default`` whenever ``val`` is ``None``, a ``bool``,
    non-parseable, or non-finite (NaN/Inf), while preserving legitimate ``0.0``.
    """
    if val is None or isinstance(val, bool):
        return fail_default
    try:
        num = float(val)
    except (TypeError, ValueError):
        return fail_default
    return num if math.isfinite(num) else fail_default

try:
    from google.adk.agents import BaseAgent
except ImportError:
    class BaseAgent:  # type: ignore[no-redef]
        def __init__(self, name: str, description: str = "", **kwargs: Any) -> None:
            self.name = name
            self.description = description
            self.kwargs = kwargs

        def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
            return context


FORBIDDEN_COUNCIL_MODEL_PATTERNS = [
    re.compile(r"gemini[-_]?(?:1\.5|2\.0|2\.5|3\.0|3\.1)", re.IGNORECASE),
    re.compile(r"veo[-_]?(?:3\.0|3\.1)", re.IGNORECASE),
    re.compile(r"imagen[-_]?3", re.IGNORECASE),
    re.compile(r"\b3\.1\b", re.IGNORECASE),
    re.compile(r"[-_]3\.1", re.IGNORECASE),
]

# Data-driven HUD hotkey contract covering Dark-Room Cinema v2.12.0 through v2.31.0.
# Each entry: (version_tag, finding_category, ((key_label, js_key_regex, hud_label), ...))
REQUIRED_HUD_HOTKEYS = (
    ("v212", "animatic_hotkeys_wn", (
        ("W", r"e\.key\s*===\s*['\"][wW]['\"]", "Blocking HUD"),
        ("N", r"e\.key\s*===\s*['\"][nN]['\"]", "Client Review HUD"),
    )),
    ("v213", "animatic_hotkeys_yz", (
        ("Y", r"e\.key\s*===\s*['\"][yY]['\"]", "C2PA Provenance HUD"),
        ("Z", r"e\.key\s*===\s*['\"][zZ]['\"]", "On-Set Safety JSA HUD"),
    )),
    ("v214", "animatic_hotkeys_ij", (
        ("I", r"e\.key\s*===\s*['\"][iI]['\"]", "Localization & ADR HUD"),
        ("J", r"e\.key\s*===\s*['\"][jJ]['\"]", "Editorial Spotting HUD"),
    )),
    ("v215", "animatic_hotkeys_s3d_ad_palette", (
        ("]", r"""e\.key\s*===\s*(?:'\]'|"\]")""", "S3D Spatial Video HUD"),
        ("[", r"""e\.key\s*===\s*(?:'\['|"\[")""", "Accessibility & AD HUD"),
        ("/", r"""e\.key\s*===\s*(?:'/'|"/")""", "HUD Command Palette"),
    )),
    ("v216", "animatic_hotkeys_art_econ", (
        ("\\", r"""e\.key\s*===\s*(?:'\\\\'|"\\\\")""", "Art & Wardrobe Continuity HUD"),
        (";", r"""e\.key\s*===\s*(?:';'|";")""", "Render Economics HUD"),
    )),
    ("v217", "animatic_hotkeys_eq_quote", (
        ("=", r"""e\.key\s*===\s*(?:'='|"=")""", "Motion Graphics Studio HUD"),
        ("'", r"""e\.key\s*===\s*(?:"'"|'\\'')""", "OTIO Coherence Matrix HUD"),
    )),
    ("v218", "animatic_hotkeys_backtick_minus", (
        ("`", r"""e\.key\s*===\s*(?:'`'|"`")""", "Live-Render Jobs HUD"),
        ("-", r"""e\.key\s*===\s*(?:'-'|"-")""", "Director Pitch Treatment HUD"),
    )),
    ("v219", "animatic_hotkeys_braces", (
        ("}", r"""e\.key\s*===\s*(?:'\}'|"\}"|'}'|"\}")""", "IMF/DCP Mastering HUD"),
        ("{", r"""e\.key\s*===\s*(?:'\{'|"\{")""", "Voice Casting & Ducking HUD"),
    )),
    ("v220", "animatic_hotkeys_plus_colon", (
        ("+", r"""e\.key\s*===\s*(?:'\+'|"\+")""", "Colorist Scopes HUD"),
        (":", r"""e\.key\s*===\s*(?:'\:'|"\:"|':'|":")""", "RFC 8493 Archive Vault HUD"),
    )),
    ("v221", "animatic_hotkeys_at_tilde", (
        ("@", r"""e\.key\s*===\s*(?:'@'|"@")""", "Location Scout & Solar HUD"),
        ("~", r"""e\.key\s*===\s*(?:'~'|"~")""", "OpenUSD 3D Stage HUD"),
    )),
    ("v222", "animatic_hotkeys_hash_pct", (
        ("#", r"""e\.key\s*===\s*(?:'#'|"#")""", "VFX Matchmove HUD"),
        ("%", r"""e\.key\s*===\s*(?:'%'|"%")""", "Prompt A/B Coherence HUD"),
    )),
    ("v223", "animatic_hotkeys_caret_amp", (
        ("^", r"""e\.key\s*===\s*(?:'\^'|"\^")""", "Script Supervisor & Dailies HUD"),
        ("&", r"""e\.key\s*===\s*(?:'&'|"&")""", "Foley & M&E QC HUD"),
    )),
    ("v224", "animatic_hotkeys_dollar_star", (
        ("$", r"""e\.key\s*===\s*(?:'\$'|"\$")""", "Rights & Claims HUD"),
        ("*", r"""e\.key\s*===\s*(?:'\*'|"\*")""", "Set Power & DMX512 HUD"),
    )),
    ("v225", "animatic_hotkeys_bang_underscore", (
        ("!", r"""e\.key\s*===\s*(?:'!'|"!")""", "VFX Shot Turnover HUD"),
        ("_", r"""e\.key\s*===\s*(?:'_'|"_")""", "Insurance COI & Wrap Variance HUD"),
    )),
    ("v226", "animatic_hotkeys_parens", (
        ("(", r"""e\.key\s*===\s*(?:'\('|"\()""", "Online Editorial Conform HUD"),
        (")", r"""e\.key\s*===\s*(?:'\)'|"\))""", "Brand-Safety & Revision Patch HUD"),
    )),
    ("v227", "animatic_hotkeys_quote_pipe", (
        ('"', r"""e\.key\s*===\s*(?:'"'|"\\\"")""", "DCO Campaign Matrix HUD"),
        ("|", r"""e\.key\s*===\s*(?:'\|'|"\|")""", "Audio AAF Turnover HUD"),
    )),
    ("v228", "animatic_hotkeys_equip_cast", (
        ("<", r"""e\.key\s*===\s*(?:'<'|"<")""", "Equipment Rental & Truck-Pack HUD"),
        (">", r"""e\.key\s*===\s*(?:'>'|">")""", "Casting/HMU & SAG-AFTRA Residuals HUD"),
    )),
    ("v229", "animatic_hotkeys_temporal_crew", (
        ("F8", r"""e\.key\s*===\s*(?:'F8'|"F8")""", "Temporal Identity & Drift QA HUD"),
        ("F9", r"""e\.key\s*===\s*(?:'F9'|"F9")""", "Crew Roster, Overtime & Walkie Comms HUD"),
    )),
    ("v230", "animatic_hotkeys_packshot_finance", (
        ("F2", r"""e\.key\s*===\s*(?:'F2'|"F2")""", "Product Packshot Scale, OCR & PBR LookDev HUD"),
        ("F4", r"""e\.key\s*===\s*(?:'F4'|"F4")""", "Production Finance, 50/25/25 Cashflow & Tax Rebate HUD"),
    )),
    ("v231", "animatic_hotkeys_stunt_attention", (
        ("F6", r"""e\.key\s*===\s*(?:'F6'|"F6")""", "Stunt Rigging, Practical SFX Physics & WLL HUD"),
        ("F7", r"""e\.key\s*===\s*(?:'F7'|"F7")""", "Creative Attention, Visual Saliency & ABCD Hook QA HUD"),
    )),
)


def _extract_js_function_body(html_text: str, fn_name: str) -> str:
    """Extracts a JS function body using balanced-brace scanning (handles nested blocks, strings, and comments)."""
    match = re.search(rf"function\s+{re.escape(fn_name)}\s*\([^)]*\)\s*\{{", html_text)
    if not match:
        return ""
    body_start = match.end()
    depth = 1
    idx = body_start
    n = len(html_text)
    in_quote: Optional[str] = None
    in_line_comment = False
    in_block_comment = False
    escaped = False
    while idx < n and depth > 0:
        ch = html_text[idx]
        nxt = html_text[idx + 1] if idx + 1 < n else ""
        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
        elif in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                idx += 1
        elif in_quote is not None:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == in_quote:
                in_quote = None
        else:
            if ch == "/" and nxt == "/":
                in_line_comment = True
                idx += 1
            elif ch == "/" and nxt == "*":
                in_block_comment = True
                idx += 1
            elif ch in ("'", '"', "`"):
                in_quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return html_text[body_start:idx]
        idx += 1
    return html_text[body_start:]


class ProductManagerAgent(BaseAgent):
    """Senior Product Manager agent (`council-product-manager`) inspecting product capabilities and driving daily feature releases."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        persona_prompt: str = SENIOR_PM_PERSONA_PROMPT,
        **kwargs: Any,
    ) -> None:
        agent_name = name or "ProductManagerAgent"
        desc = kwargs.pop("description", kwargs.pop("instruction", persona_prompt))
        super().__init__(name=agent_name, description=desc, **kwargs)
        self.config = config or cfg
        self.persona = CouncilPersona.PRODUCT_MANAGER
        self.persona_prompt = persona_prompt

    def inspect_product(
        self,
        bible: Optional[MasterProductionBible] = None,
        bundle: Optional[ProductionBundle] = None,
        output_dir: Optional[Path] = None,
    ) -> List[ProductFeatureProposal]:
        """Inspects the product end-to-end and returns high-impact feature recommendations for the Product Council."""
        del bundle, output_dir
        project_ctx = f" for '{bible.project_title}'" if bible else ""
        return [
            ProductFeatureProposal(
                feature_id="PM-FEAT-001",
                title="Industry NLE Timeline & Production Export Suite (EDL, FCPXML, CSV, Call Sheet)",
                problem_statement=(
                    f"Commercial directors and post-production editors reviewing pre-vis storyboards{project_ctx} "
                    "need direct timeline handoff into DaVinci Resolve, Premiere Pro, and Final Cut Pro without manual re-logging."
                ),
                proposed_solution=(
                    "Ship omni_director.tools.nle_export (CMX 3600 24fps EDL, FCPXML v1.10, CSV shot list, "
                    "and Markdown Production Call Sheet) plus the `omni export` CLI subcommand."
                ),
                target_modules=["omni_director/tools/nle_export.py", "omni_director/cli.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-002",
                title="SMPTE Dialogue Pacing Guardrail & Closed Caption Suite (SRT & WebVTT)",
                problem_statement=(
                    "Over-stuffed spoken dialogue in 8-second clips causes accelerated lip-sync artifacts, and "
                    "enterprise creative reviews require synchronized closed captions (SRT/VTT) and live animatic CC overlays."
                ),
                proposed_solution=(
                    "Ship omni_director.tools.dialogue with a 2.5 WPS speech-rate guardrail, SubRip (.srt) and "
                    "WebVTT (.vtt) compilers, and an interactive #animatic-cc-hud overlay ([C] hotkey) in the Cinema UI."
                ),
                target_modules=["omni_director/tools/dialogue.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-003",
                title="Multi-Cam Coverage & Conversational Delta Branching Engine",
                problem_statement=(
                    "Single-angle scene prompts limit editorial cutting flexibility; directors need A/B/C camera coverage "
                    "(24mm Master Wide, 50mm Dynamic Hero, 100mm Macro Insert) and Turn 2-4 conversational edit deltas."
                ),
                proposed_solution=(
                    "Ship omni_director.tools.coverage (generate_scene_coverage & synthesize_conversational_deltas) "
                    "and interactive .coverage-selector multi-cam tabs inside each scene card in the HTML5 animatic."
                ),
                target_modules=["omni_director/tools/coverage.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-004",
                title="ASC CDL Color Science, Cinematic Look Presets & SVG Filter Grading Engine",
                problem_statement=(
                    f"Commercial directors, DPs, and colorists reviewing storyboards{project_ctx} require industry-standard "
                    "ASC CDL transfer functions (Slope, Offset, Power, Saturation) and established look presets (Kodak 5219, "
                    "Fuji Eterna, Bleach Bypass, Teal & Orange) for DaVinci Resolve handoff rather than raw static hex codes."
                ),
                proposed_solution=(
                    "Implement AscCdlSpec and ColorLookSpec schemas, omni_director.tools.color_grade (Resolve CDL XML export "
                    "and EDL SOP/SAT comments), and real-time SVG filter grading matrices in the HTML5 animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/color_grade.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-005",
                title="Dynamic Speed Ramping, Shutter Angle & Motion Timing Engine",
                problem_statement=(
                    f"High-velocity commercial spots{project_ctx} require dynamic speed ramping (time-warp keyframe curves) "
                    "and explicit 180° / 90° shutter angle calibration to eliminate temporal smearing or stutter in Gemini Omni video generation."
                ),
                proposed_solution=(
                    "Implement SpeedRampCurveSpec, shutter timing camera grammar in CraftCameraSpec, omni_director.tools.speed_ramp "
                    "(FCPXML timeMap export), prompt auditor shutter verification, and animatic velocity curve scrubbing."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/speed_ramp.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-006",
                title="Interactive Diegetic Stem Audio Mixer & Metering Console",
                problem_statement=(
                    f"Omni Director models high-fidelity 4-stem sound design (Dialogue, Foley, Ambience, BGM){project_ctx}, "
                    "but pitch reviews require interactive channel balance, solo/mute auditioning, and broadcast loudness "
                    "(EBU R128 / ATSC A/85) compliance metering."
                ),
                proposed_solution=(
                    "Implement AudioStemMixerSpec, omni_director.tools.audio_mixer (DAW track manifests and loudness estimation), "
                    "and a slide-out 4-channel audio mixing desk with Web Audio acoustic synthesis and canvas LED VU meters in the animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/audio_mixer.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-007",
                title="Cinematic Optical Lens & Sensor Framing Suite (Anamorphic Squeeze, Focal Length, Hyperfocal Depth & Viewfinder Guides)",
                problem_statement=(
                    f"Directors of Photography and camera operators reviewing storyboards{project_ctx} require precise optical modeling "
                    "(sensor format crop factors, 1.33x/1.5x/2.0x anamorphic squeeze, horizontal field of view, hyperfocal distance) "
                    "to avoid focal distortion in prompt generation, export lens metadata for ACs, and preview safe reticles directly in the animatic."
                ),
                proposed_solution=(
                    "Ship SensorFormat, AnamorphicSqueeze, OpticalLensSpec schemas, omni_director.tools.optical_lens "
                    "(FOV and hyperfocal distance formulas, CSV metadata export, CRAFT optical prompt tokens), "
                    "prompt auditor lens token verification, and Viewfinder Safe Guides HUD (#btn-viewfinder-animatic / #animatic-viewfinder-overlay [V] hotkey) in the HTML5 animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/optical_lens.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-008",
                title="Virtual Production LED Volume & Unreal Engine Stage Manifest / ICVFX Suite",
                problem_statement=(
                    f"High-end commercial productions{project_ctx} increasingly film on curved LED volume stages with Unreal Engine 5 in-camera visual effects (ICVFX); "
                    "production crews require nDisplay frustum tracking manifests, DMX lighting patch tables, and visual stage geometry blueprints directly from the storyboard bible."
                ),
                proposed_solution=(
                    "Ship LedWallGeometry, DmxLightingFixture, VirtualProductionStageSpec schemas, omni_director.tools.virtual_production "
                    "(Unreal Engine nDisplay manifest JSON export, DMX lighting console patch CSV, frustum prompt tokens), "
                    "and an interactive Virtual Production Stage Modal (#btn-vp-stage-animatic / #animatic-vp-stage-modal [P] hotkey) in the HTML5 animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/virtual_production.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-009",
                title="Kinetic Motion Control (MoCo) Rig & 6-DOF Camera Kinematics Engine",
                problem_statement=(
                    f"Complex kinetic camera maneuvers{project_ctx} require precision mechanical motion control "
                    "(Bolt Cinebot, Technocrane, Cablecam, Steadicam, FPV Drone) and 6-DOF trajectory waypoint tracking "
                    "(X/Y/Z position, Roll/Pitch/Yaw orientation, velocity, acceleration) to guarantee repeatable camera paths "
                    "and exportable camera tracking data for VFX pipelines (Nuke, Maya, Blender, Unreal Engine)."
                ),
                proposed_solution=(
                    "Ship MotionControlRigType, TrajectoryWaypoint6DOF, MocoRigSpec schemas, omni_director.tools.moco_kinematics "
                    "(path distance and velocity calculation, JSON, CSV, FBX ASCII camera transform exports), CRAFT camera MoCo prompt tokens, "
                    "prompt auditor MoCo token verification, and an interactive MoCo Trajectory HUD (#btn-moco-animatic / #animatic-moco-hud [K] hotkey) in the animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/moco_kinematics.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-010",
                title="Volumetric Atmospheric & Studio Lighting Rig Simulator",
                problem_statement=(
                    f"High-end cinematic visuals{project_ctx} require calibrated multi-point studio lighting "
                    "(Key, Fill, Rim, Kicker, Practicals, Ambient) with color temperature (Kelvin), photometric illuminance (Lux), "
                    "diffusion grades, particulate atmospheric haze/fog modeling, and lighting contrast ratios (Key:Fill, Key:Rim) "
                    "to eliminate flat lighting and export gaffer setup call sheets."
                ),
                proposed_solution=(
                    "Ship LightingFixtureRole, DiffusionGrade, ParticulateHazeType, StudioLightFixtureSpec, AtmosphericHazeSpec, "
                    "LightingRigSpec schemas, omni_director.tools.lighting_rig (Key:Fill & Key:Rim photometric contrast formulas, "
                    "lighting plot JSON and gaffer equipment CSV exports), prompt auditor lighting tokens, and an interactive "
                    "Studio Gaffer HUD (#btn-gaffer-animatic / #animatic-gaffer-hud [G] hotkey) in the animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/lighting_rig.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-011",
                title="Domain-Calibrated Depth of Field (DoF), Iris Aperture & Optical Focus Engine",
                problem_statement=(
                    f"Commercial film genres{project_ctx} require domain-specific optical focus depth behavior—"
                    "from macro razor-thin depth of field in culinary ASMR (T1.4 on 100mm) and creamy 2x oval bokeh in luxury fashion portraiture (T1.8 on 85mm), "
                    "to hyperfocal deep tracking in automotive action (T5.6 on 24mm) and panoramic infinite focus in architecture (T8.0 on 18mm)—"
                    "to prevent optical inconsistency across scenes."
                ),
                proposed_solution=(
                    "Ship DomainDofSpec schema in omni_director.schemas, calibrate get_domain_dof_spec() across all 6 commercial domain archetypes "
                    "in omni_director.presets, bind dof_spec to ScenePromptSpec and master_dof_spec to MasterProductionBible, "
                    "and integrate domain DoF verification into ProductCouncilOrchestrator."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/presets.py", "omni_director/agents/council.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-012",
                title="Domain 3D LUT Color Science & Film Emulation (.cube) Suite",
                problem_statement=(
                    f"Cinematic production pipelines{project_ctx} require authentic color science and film stock emulation 3D LUTs (.cube)—"
                    "such as warm Kodak 5219 Vision3 for culinary, bleach bypass silver for high-contrast fashion, metallic teal & orange for automotive, "
                    "and cold surgical Rec.709 for cleanroom tech—to guide professional colorists and post-production grading."
                ),
                proposed_solution=(
                    "Ship DomainLutSpec schema in omni_director.schemas, calibrate get_domain_lut_spec() across all 6 commercial domain archetypes "
                    "in omni_director.presets, bind lut_spec to ScenePromptSpec and master_lut_spec to MasterProductionBible, "
                    "export 33x33x33 .cube metadata, and integrate 3D LUT verification into ProductCouncilOrchestrator."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/presets.py", "omni_director/agents/council.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-013",
                title="Spatial Audio & Binaural Soundfield Acoustic Simulation (Dolby Atmos 7.1.4 & HOA Ambisonics)",
                problem_statement=(
                    f"Enterprise cinematic productions and game engines{project_ctx} require physics-based spatial audio modeling—"
                    "including 7.1.4 Dolby Atmos speaker beds, Higher-Order Ambisonics (HOA 3rd-order), Sabine and Eyring reverberation decay (RT60), "
                    "wall material acoustic absorption coefficients, 3D Vector Base Amplitude Panning (VBAP), and Audio Definition Model (ADM) metadata—"
                    "to eliminate flat stereo audio and deliver immersive binaural soundfields."
                ),
                proposed_solution=(
                    "Ship SpatialCoordinate3D, AcousticRoomImpulseResponse, SpatialAudioObjectSpec, and SpatialAudioSoundfieldSpec schemas, "
                    "omni_director.tools.spatial_audio (Sabine/Eyring RT60 formulas, 7.1.4 VBAP matrix, ITU-R BS.2076 ADM JSON and Ambisonics CSV exports), "
                    "CRAFT diegetic spatial audio prompt tokens, prompt auditor spatial compliance rules, and an interactive Spatial Audio Console "
                    "(#btn-spatial-animatic / #animatic-spatial-hud [S] hotkey) in the dark-room animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/spatial_audio.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py", "omni_director/tools/nle_export.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-014",
                title="Advanced Multi-Pass VFX Compositing & Render Layer Manifest Engine (OpenEXR & Cryptomatte)",
                problem_statement=(
                    f"Professional studio VFX pipelines (Foundry Nuke, Maya, Blender, Unreal Engine){project_ctx} require multi-pass "
                    "render layer decomposition—such as Beauty RGBA, Direct/Indirect Diffuse, Specular Reflection, Transmission/Refraction, "
                    "Subsurface Scattering, Emission, Z-Depth, World Normals, Motion Vectors, and 32-bit Murmur3 hex-hashed Cryptomatte object/material IDs—"
                    "to allow seamless live-action visual effects integration rather than un-decomposed flat video renders."
                ),
                proposed_solution=(
                    "Ship VfxRenderPassType, VfxLayerChannelSpec, CryptomatteManifestSpec, and VfxCompositingManifestSpec schemas, "
                    "omni_director.tools.vfx_compositor (16/32-bit OpenEXR channel manifests, Murmur3 Cryptomatte hash generator, and Foundry Nuke .nk template generator), "
                    "prompt auditor VFX compositing tokens, NLE bundle export, and an interactive Multi-Pass VFX Compositing HUD "
                    "(#btn-vfx-animatic / #animatic-vfx-hud [X] hotkey) in the dark-room animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/vfx_compositor.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py", "omni_director/tools/nle_export.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-015",
                title="HDR10 / HLG Broadcast Color Volume & Mastering Display Metadata Engine (SMPTE ST 2084 PQ & ST 2086)",
                problem_statement=(
                    f"High-end cinematic theatrical distribution and commercial streaming broadcasters (Apple TV+, Netflix, BBC, YouTube HDR){project_ctx} "
                    "require rigorous SMPTE ST 2084 PQ (Perceptual Quantizer) and ARIB STD-B67 HLG color volume mastering metadata—including SMPTE ST 2086 "
                    "mastering display color primaries, white point chromaticity, peak/minimum luminance nits, MaxCLL (Maximum Content Light Level), "
                    "MaxFALL (Maximum Frame Average Light Level), and ACES/Reinhard/BT.2446 tone mapping—to prevent highlight clipping and gamut distortion."
                ),
                proposed_solution=(
                    "Implement HdrMetadataSpec, HdrMasteringDisplaySpec, and SceneHdrReport schemas, omni_director.tools.hdr_signal "
                    "(pure-Python PQ/HLG transforms, EOTF/OETF curves, MaxCLL/MaxFALL calculations, tone mapping operators, HDR10 JSON, HLG XML, "
                    "DaVinci Resolve HDR XML export), CRAFT HDR prompt tokens, prompt auditor calibration rules, and an interactive HDR Color Volume HUD "
                    "(#btn-hdr-animatic / #animatic-hdr-hud [H] hotkey) with HTML5 Canvas waveform monitor in the dark-room animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/hdr_signal.py", "omni_director/presets.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py", "omni_director/tools/nle_export.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-016",
                title="1st AD Script Breakdown & Interactive Stripboard Production Scheduler Engine (Movie Magic & DOOD)",
                problem_statement=(
                    f"Professional cinematic and commercial production workflows{project_ctx} require standardized 1st Assistant Director (1st AD) "
                    "production scheduling: automated 1/8th-page scene breakdown across 12 industry categories (Cast, Extras, Stunts, Vehicles, Props, "
                    "SFX, VFX, Wardrobe, Makeup, Sound, Special Equipment, Animals), Hollywood color-coded stripboard strips (Yellow/Blue/White/Green), "
                    "shooting day breaks, and Day-Out-of-Days (DOOD) talent matrices enforcing SAG-AFTRA 12-hour turnaround rest compliance."
                ),
                proposed_solution=(
                    "Implement ScriptBreakdownSheet, StripboardStripSpec, MasterStripboardScheduleSpec, and DayOutOfDaysRecord schemas, "
                    "omni_director.tools.stripboard_scheduler (1/8th-page breakdown generator, stripboard strip color-coding, DOOD matrix with SAG-AFTRA "
                    "12-hour turnaround validation, Movie Magic XML, Stripboard CSV, DOOD CSV export), CRAFT 1st AD prompt tokens, and an interactive "
                    "Stripboard & DOOD Production Console (#btn-stripboard-animatic / #animatic-stripboard-hud [B] hotkey) in the dark-room animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/stripboard_scheduler.py", "omni_director/presets.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py", "omni_director/tools/nle_export.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-017",
                title="Physical Film Stock Emulation & Chemical Chemistry Engine (Microscopic Grain, Halation & Gate Weave)",
                problem_statement=(
                    f"Directors of Photography and colorists reviewing storyboards{project_ctx} require authentic photochemical film stock "
                    "emulation—including silver halide crystal RMS granularity, dye cloud diffusion, rem-jet anti-halation layer absorption, "
                    "gate weave mechanical jitter (±3.5μm to ±12.0μm), push/pull development chemistry (±2.0 EV), and DaVinci Resolve DCTL shader exports—"
                    "to eliminate clinical digital video artifacts and ensure cinematic analog texture."
                ),
                proposed_solution=(
                    "Implement FilmStockManufacturer, FilmGaugeFormat, GrainPhysicsSpec, HalationPhysicsSpec, GateWeavePhysicsSpec, and FilmStockSpec schemas, "
                    "omni_director.tools.film_emulation (RMS grain density formulas, halation PSF simulation, gate weave sinusoidal jitter, Kodak/Fuji presets, "
                    "DaVinci Resolve DCTL shader generator, Avid ALE log, Film Stock JSON export), CRAFT film emulation prompt tokens ([FILM_STOCK: ...]), "
                    "prompt auditor photochemical verification rules, and an interactive Film Stock Emulation HUD in the dark-room animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/film_emulation.py", "omni_director/presets.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py", "omni_director/tools/nle_export.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-018",
                title="SMPTE 12M Timecode Sync, Digital Clapper Slate & ASC-MHL Offload Manifest Engine",
                problem_statement=(
                    f"Production sound mixers, script supervisors, and DIT offload technicians{project_ctx} require standardized SMPTE 12M "
                    "linear/drop-frame timecode synchronization (HH:MM:SS:FF / HH:MM:SS;FF), production clapper slates (Scene/Take/Roll/Filter/FPS), "
                    "and American Society of Cinematographers Media Hash List (ASC-MHL v2.0 XML) cryptographically sealed offload manifests (MD5, SHA-1, C4) "
                    "to guarantee picture-to-sound synchronization and dual-destination archival data integrity."
                ),
                proposed_solution=(
                    "Implement Smpte12MTimecodeSpec, ClapperSlateSpec, AscMhlHashEntry, AscMhlManifestSpec, and MasterProductionSlateSpec schemas, "
                    "omni_director.tools.clapper_slate (SMPTE 12M frame conversion, drop-frame alignment, audio sync offset calculation, ASC-MHL v2.0 XML generator, "
                    "clapper slate CSV log, Avid ALE sound sync log export), CRAFT clapper slate prompt tokens ([CLAPPER_SLATE: ...]), prompt auditor slate verification rules, "
                    "and an interactive Digital Clapper Slate Console with clapper arm animation in the dark-room animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/clapper_slate.py", "omni_director/presets.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py", "omni_director/tools/nle_export.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-019",
                title="Aerial Drone Flight Path Simulator & FAA Part 107 Airspace Compliance Engine",
                problem_statement=(
                    f"Aerial directors of photography and remote pilot in command (RPIC) operators{project_ctx} require standardized 3D waypoint "
                    "navigation (latitude/longitude/altitude AGL), 3-axis gimbal pitch/yaw trajectories, solar ephemeris calculation (golden hour/blue hour/solar noon), "
                    "dynamic wind drift vectors, and strict FAA Part 107 regulatory compliance (120m / 400ft AGL ceiling, 45 m/s speed limits) with professional "
                    "KML, GPX, and CSV flight manifests to ensure aerial shot safety and cinematographic continuity."
                ),
                proposed_solution=(
                    "Implement DroneRigType, FlightProfile, FlightWaypointSpec, GimbalTrajectorySpec, WindVectorSpec, SolarEphemerisSpec, DroneFlightPathSpec, and "
                    "MasterDroneSpec schemas, omni_director.tools.drone_flight / drone_aerial (3D waypoint interpolation, haversine distance, solar position math, "
                    "wind drift deflection, KML flight path export, GPX GPS track export, drone flight sheet CSV/MD, flight manifest JSON), CRAFT drone flight prompt "
                    "tokens ([DRONE_FLIGHT: ...]), prompt auditor aerial compliance rules, and an interactive 3D Drone Flight Path HUD in the dark-room animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/drone_flight.py", "omni_director/presets.py", "omni_director/tools/prompt_auditor.py", "omni_director/tools/html_compiler.py", "omni_director/tools/nle_export.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-020",
                title="AICP Commercial Production Budget & Bid Form Estimator",
                problem_statement=(
                    f"Commercial line producers, executive producers, and agency procurement directors{project_ctx} require standardized Association of Independent "
                    "Commercial Producers (AICP) commercial production budgeting across all canonical sections A through K (Pre-Production/Wrap, Production Crew, "
                    "Location & Travel, Props & Wardrobe, Studio & Equipment, Film Raw Stock/DIT, Director/Creative, Talent & Session, Editorial/Post, "
                    "Contingency & Insurance, Production Markups/Fees) with automated tier-calibrated top sheets and CSV/JSON/Markdown exports to validate "
                    "commercial feasibility and agency procurement compliance."
                ),
                proposed_solution=(
                    "Implement AicpSectionCode, AicpLineItemSpec, AicpSectionBudgetSpec, AicpTopSheetSummarySpec, and MasterAicpBidSpec schemas, "
                    "omni_director.tools.aicp_budget (line item rate calculation, overtime/fringes compounding, production markup application, top sheet synthesis, "
                    "AICP bid sheet CSV generator, production budget top sheet Markdown generator, bid manifest JSON export), domain budget tier calibration "
                    "($95k-$480k across 6 archetypes), and an interactive AICP Commercial Production Bid HUD in the dark-room animatic."
                ),
                target_modules=["omni_director/schemas.py", "omni_director/tools/aicp_budget.py", "omni_director/presets.py", "omni_director/tools/html_compiler.py", "omni_director/tools/nle_export.py"],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-021",
                title="Multi-Aspect Social Reframe, Safe-Zone Cropping & Cutdown Delivery Engine",
                problem_statement=(
                    f"Agency social producers and finishing editors{project_ctx} must deliver 16:9 broadcast masters alongside "
                    "9:16 TikTok/Instagram Reels/YouTube Shorts, 4:5 Meta/LinkedIn, and 1:1 feeds without subject cropping or "
                    "platform UI overlay collisions, plus frame-accurate :30s, :15s, and :06s editorial cutdowns."
                ),
                proposed_solution=(
                    "Implement DeliverableAspectRatio, CutdownFormatType, SocialDeliveryPlatform, ReframePanMode, "
                    "AspectCropWindowSpec, CutdownSegmentSpec, CutdownVersionSpec, SceneReframeSpec, and "
                    "DeliveryReframeManifestSpec schemas; omni_director.tools.delivery_reframe (COI crop window math, "
                    "platform safe-zone validation, cutdown EDL/FCPXML/CSV/JSON exporters, [REFRAME: ...] prompt tokens); "
                    "6-domain calibration via get_domain_reframe_manifest(); and an interactive Multi-Aspect Reframe HUD [R] "
                    "in the dark-room animatic. Acceptance criteria: safe_zone_audit_passed across all 6 archetypes, "
                    "deliverable EDL/FCPXML/CSV/JSON exports, and HUD #btn-reframe-animatic / #animatic-reframe-hud."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/delivery_reframe.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/nle_export.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-022",
                title="Broadcast Technical QC, ITU-R BT.1702 PSE Flash-Safety, Loudness & Rights Clearance Suite",
                problem_statement=(
                    f"Commercial trafficking teams and network standards-and-practices engineers{project_ctx} require pre-delivery "
                    "ITU-R BT.1702 photosensitive epilepsy (PSE) <=3Hz flash-safety verification, ATSC A/85 (-24 LKFS) & EBU R128 "
                    "(-23 LUFS) loudness compliance, Ad-ID/ISCI head-slate specs, and SAG-AFTRA/music/location/FAA legal "
                    "clearance tracking before broadcast trafficking."
                ),
                proposed_solution=(
                    "Implement BroadcastLoudnessStandard, ClearanceCategory, ClearanceStatus, QcVerdictStatus, "
                    "BroadcastTraffickingSlateSpec, LoudnessComplianceSpec, PseFlashCheckSpec, ClearanceRecordSpec, "
                    "SceneQcProfileSpec, and MasterBroadcastQcSpec schemas; omni_director.tools.broadcast_qc (PSE flash evaluator, "
                    "loudness validator, rights clearance matrix, QC certificate Markdown/CSV/JSON exporters, [BROADCAST_QC: ...] "
                    "prompt tokens); 6-domain calibration via get_domain_broadcast_qc_spec(); and an interactive Broadcast QC & "
                    "Trafficking HUD [Q] in the dark-room animatic. Acceptance criteria: 0 PSE (>3Hz) failures, ATSC A/85 or EBU R128 "
                    "PASS across all 6 archetypes, and HUD #btn-qc-animatic / #animatic-qc-hud."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/broadcast_qc.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/nle_export.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-023",
                title="Inter-Scene Editorial Continuity, 180-Degree Axis & Overhead Blocking Floorplan Engine",
                problem_statement=(
                    f"Script supervisors, directors of photography, and finishing editors{project_ctx} need automated "
                    "180-degree line-of-action enforcement, 30-degree camera angle delta validation, eyeline match checks, "
                    "Kelvin continuity bounds (<=1500K across cuts), and overhead 2D stage blocking floorplans to eliminate "
                    "screen-direction reversals and axial jump cuts prior to rendering."
                ),
                proposed_solution=(
                    "Implement ScreenDirection, ShotScaleSize, EditorialCutType, StageBlockingEntity, CameraAxisPlacement, "
                    "InterSceneCutCheckSpec, SceneBlockingSpec, and MasterContinuityBlockingSpec schemas; "
                    "omni_director.tools.continuity_blocking (evaluate_180_axis_and_30_rule, synthesize_scene_blocking, "
                    "continuity_log.csv, blocking_floorplan.svg, continuity_manifest.json exporters, [CONTINUITY_AXIS: ...] "
                    "prompt tokens); audit_bible_inter_scene_continuity in prompt_auditor.py; 6-domain calibration via "
                    "get_domain_continuity_blocking_spec(); and an interactive 180-Degree Blocking & Continuity HUD [W] "
                    "(#btn-blocking-animatic, #animatic-blocking-hud, #blocking-floorplan-svg) in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/continuity_blocking.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/nle_export.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-024",
                title="Client Review, Frame-Accurate Pin Annotation, NLE Markers & Revision Sign-Off Engine",
                problem_statement=(
                    f"Agency creatives, brand clients, directors, and post producers{project_ctx} require frame-accurate "
                    "spatial pin annotations on storyboard frames, DaVinci Resolve/FCPXML/Frame.io v4 marker round-tripping, "
                    "deterministic edit-delta compilation, and a strict live-render sign-off gate before committing "
                    "billable Gemini Omni video generation credits."
                ),
                proposed_solution=(
                    "Implement ReviewApprovalStatus, ReviewerRole, MarkerColorTag, ReviewPinCoordinate, "
                    "ReviewAnnotationSpec, SceneReviewSignoffSpec, and MasterClientReviewSpec schemas; "
                    "omni_director.tools.review_notes (compile_review_note_to_delta, review_markers.edl, "
                    "review_markers.fcpxml, review_notes_frameio.json, review_notes.csv, client_signoff_report.md exporters, "
                    "[REVIEW_GATE: ...] prompt tokens); 6-domain calibration via get_domain_client_review_spec(); and an "
                    "interactive Client Review & Frame Pin Annotation HUD [N] (#btn-review-animatic, #animatic-review-hud, "
                    "#review-pin-stage) in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/review_notes.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/nle_export.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-025",
                title="C2PA Content Credentials v2.1, EU AI Act Art. 50 & Talent Likeness Provenance Engine",
                problem_statement=(
                    f"Enterprise broadcasters, legal compliance teams, and agency distributors{project_ctx} require "
                    "cryptographically verifiable C2PA v2.1 Content Credentials, EU AI Act Article 50 synthetic disclosure "
                    "tiers, strict 2026 Gemini Model Matrix lineage verification (zero legacy models), and SAG-AFTRA "
                    "digital replica / talent likeness consent gating before rendering or publishing."
                ),
                proposed_solution=(
                    "Implement SyntheticDisclosureTier, C2paActionType, LikenessConsentStatus, C2paIngredientSpec, "
                    "C2paAssertionActionSpec, TalentLikenessRecordSpec, SceneC2paProvenanceSpec, and "
                    "MasterC2paProvenanceSpec schemas; omni_director.tools.c2pa_provenance (verify_model_lineage_2026, "
                    "compute_prompt_lineage_digest, c2pa_manifest.json, ai_disclosure_certificate.md, "
                    "likeness_consent_ledger.csv exporters, [C2PA_PROVENANCE: ...] prompt tokens); 6-domain calibration "
                    "via get_domain_c2pa_provenance_spec(); and an interactive C2PA Provenance & Content Credentials HUD "
                    "[Y] (#btn-c2pa-animatic, #animatic-c2pa-hud, #c2pa-lineage-svg) in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/c2pa_provenance.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v213.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-026",
                title="On-Set Stunt, Pyro/SFX, Rigging & Environmental Safety Risk Assessment Matrix / JSA Engine",
                problem_statement=(
                    f"Physical production units, 1st Assistant Directors, Stunt Coordinators, and Unit Safety Officers{project_ctx} "
                    "require physics-calibrated kinetic exclusion zones (MoCo arm reach + E-stop braking distance, FAA Part 107 "
                    "UAV standoff perimeters, stunt vehicle braking buffers), 5x5 Job Safety Analysis (JSA) hazard matrices "
                    "aligned with CSATF Safety Bulletins, and standby medical/fire/E-stop emergency protocols prior to stage call."
                ),
                proposed_solution=(
                    "Implement SafetyHazardCategory, RiskSeverityLevel, SafetySignoffStatus, SafetyHazardControlSpec, "
                    "StandbyMedicalAndEmergencySpec, SceneSafetyRiskSpec, and MasterSafetyRiskSpec schemas; "
                    "omni_director.tools.safety_risk (calculate_kinetic_exclusion_zone_m, assess_scene_hazards, "
                    "safety_bulletin.md, safety_jsa_matrix.csv, safety_risk_manifest.json exporters, [SAFETY_JSA: ...] "
                    "prompt tokens); 6-domain calibration via get_domain_safety_risk_spec(); and an interactive On-Set Safety "
                    "Risk & Exclusion Perimeter HUD [Z] (#btn-safety-animatic, #animatic-safety-hud, #safety-perimeter-svg) "
                    "in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/safety_risk.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v213.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-027",
                title="Multi-Territory Localization, ADR Dubbing Studio, Lip-Sync Timing & Safe-Supers Engine",
                problem_statement=(
                    f"Global brand campaigns and multi-territory broadcast distributors{project_ctx} require "
                    "deterministic ADR dubbing cue sheets with pre-roll beeps, syllable/WPS lip-sync drift gating, "
                    "RTL/CJK text-expansion modeling, on-screen graphic supers safe-zone enforcement, and W3C "
                    "IMSC1 TTML / SRT / VTT timed-text packages prior to international trafficking."
                ),
                proposed_solution=(
                    "Implement LocaleSyncStatus, SupersSafeStatus, LocalizedLineSpec, LocaleAdaptationSpec, "
                    "AdrSpottingCueSpec, and LocalizationManifestSpec schemas; omni_director.tools.localization_adr "
                    "(LOCALE_PROFILES, compile_localization_manifest, synthesize_default_localization_manifest, "
                    "audit_locale_lip_sync_and_supers, format_localization_prompt_token, export_imsc1_ttml, "
                    "export_adr_cue_sheet_csv, export_localization_manifest_json, export_localized_subtitles, "
                    "export_localization_bundle, [LOCALIZATION_ADR: ...] prompt tokens); 6-domain calibration via "
                    "get_domain_localization_spec(); and an interactive Multi-Language Localization & ADR Dubbing "
                    "Studio HUD [I] (#btn-localization-animatic, #animatic-localization-hud, #localization-lipsync-svg) "
                    "in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/localization_adr.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v214.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-028",
                title="Editorial J-Cut / L-Cut Audio Bridge, BPM Beat-Grid Sync & Music/Foley Spotting Engine",
                problem_statement=(
                    f"Commercial editors, music supervisors, and re-recording mixers{project_ctx} require "
                    "frame-accurate split-edit audio bridges (J-Cut pre-lap, L-Cut overhang, and JL overlap), "
                    "24fps BPM beat-grid locking across picture cuts, downbeat-aligned music/foley spotting sheets, "
                    "and CMX 3600 split-edit EDL deliverables."
                ),
                proposed_solution=(
                    "Implement AudioBridgeType, EditBridgeSpec, SpottingCueEntry, and SpottingManifestSpec schemas; "
                    "omni_director.tools.editorial_spotting (compute_bpm_beat_grid, build_spotting_manifest, "
                    "synthesize_default_spotting_manifest, format_spotting_prompt_token, export_split_edit_edl, "
                    "export_spotting_cue_sheet_csv, export_spotting_sheet_md, export_spotting_manifest_json, "
                    "export_spotting_bundle, [SPOTTING_SYNC: ...] prompt tokens); 6-domain calibration via "
                    "get_domain_spotting_spec(); and an interactive Editorial Spotting & Beat-Grid HUD [J] "
                    "(#btn-spotting-animatic, #animatic-spotting-hud, #spotting-timeline-svg) in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/editorial_spotting.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v214.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-029",
                title="Stereoscopic 3D (S3D) & Apple Vision Pro Immersive Video",
                problem_statement=(
                    f"Spatial computing platforms and immersive theater campaigns{project_ctx} require "
                    "physically calibrated stereoscopic interaxial baselines, convergence plane tracking, "
                    "<=3.0% positive retinal parallax comfort gating, and Apple Vision Pro MV-HEVC (hvc1) "
                    "metadata packages across every scene."
                ),
                proposed_solution=(
                    "Implement StereoscopicRigType, SpatialVideoFormat, S3DCameraSpec, SceneStereoscopicSpec, "
                    "and MasterSpatialVideoSpec schemas; omni_director.tools.stereoscopic_3d "
                    "(calculate_parallax_budget, compute_mv_hevc_metadata, compile_s3d_manifest, "
                    "format_s3d_prompt_token, export_s3d_csv, export_spatial_manifest_json, export_s3d_bundle, "
                    "[S3D-RIG: ...] prompt tokens); 6-domain calibration via get_domain_s3d_spec(); and an "
                    "interactive S3D Stereoscopy & MV-HEVC Spatial HUD []] (#btn-s3d-animatic, "
                    "#modal-s3d-stereography, #s3d-anaglyph-canvas, #s3d-depth-svg) in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/stereoscopic_3d.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v215.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/cli.py",
                    "omni_director/tools/nle_export.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-030",
                title="Audio Description (AD) & Streaming Accessibility Compliance (WCAG/CVAA)",
                problem_statement=(
                    f"Broadcast networks, streaming distributors, and public-sector brand spots{project_ctx} "
                    "require 21st Century CVAA Audio Description cue sheets fitted strictly into open "
                    "dialogue gaps (zero collision), speech-rate pacing checks, WCAG 2.2 AA/AAA contrast "
                    "verification, and WebVTT AD subtitle deliverables."
                ),
                proposed_solution=(
                    "Implement AdTargetAudience, AudioDescriptionCueSpec, SceneAccessibilityProfileSpec, and "
                    "MasterAccessibilitySpec schemas; omni_director.tools.accessibility_ad "
                    "(detect_dialogue_gaps, verify_wcag_color_contrast, compile_accessibility_manifest, "
                    "format_ad_prompt_token, export_ad_vtt, export_ad_script_csv, "
                    "export_accessibility_manifest_json, export_accessibility_bundle, [AD-CUE: ...] prompt tokens); "
                    "6-domain calibration via get_domain_accessibility_spec(); and an interactive Accessibility & "
                    "AD Compliance HUD [[] (#btn-ad-animatic, #modal-accessibility-ad, #ad-scrubber-ribbon) "
                    "in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/accessibility_ad.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v215.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/cli.py",
                    "omni_director/tools/nle_export.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-031",
                title="Wardrobe, Prop Action-State Continuity & Art Department Dressing Bible",
                problem_statement=(
                    f"Multi-scene commercial productions{project_ctx} suffer from unmotivated prop state "
                    "reversals (e.g. damaged->intact or left/right hand swaps), costume weathering drift, "
                    "and <image_1..3> Nano Banana reference slot contention when wardrobe, environment, and "
                    "hero prop plates exceed the 3-slot architectural ceiling."
                ),
                proposed_solution=(
                    "Implement ScenePropContinuityState, SceneWardrobeStateSpec, ArtDressingAnchorSpec, "
                    "SceneArtContinuitySpec, and MasterWardrobePropBible schemas; omni_director.tools.wardrobe_props "
                    "(detect_prop_state_transitions, validate_reference_slot_budget, format_art_continuity_token, "
                    "compile_wardrobe_prop_bible, export_wardrobe_prop_bundle, [WARDROBE-LOCK:]/[PROP-STATE:] tokens); "
                    "6-domain calibration via get_domain_wardrobe_prop_spec(); and the Art & Wardrobe Continuity "
                    "Locker HUD [\\] (#btn-art-dept-animatic, #modal-art-wardrobe-continuity) plus Unified HUD "
                    "Command Palette [/] (#btn-command-palette-animatic, #modal-hud-command-palette)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/wardrobe_props.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/telemetry.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-032",
                title="Gemini Model Matrix Compute Economics, Live-Render Cost Guardrail & Multi-Take Variant Ledger",
                problem_statement=(
                    f"Executive producers and virtual production supervisors{project_ctx} need deterministic "
                    "per-scene token, Nano Banana plate, and Omni video compute cost estimates strictly "
                    "priced on the 2026 Gemini Model Matrix, with hard live-render budget caps, AI-vs-AICP "
                    "savings telemetry, and reproducible seed/take variant ledgers."
                ),
                proposed_solution=(
                    "Implement ModelTierRateSpec, TakeVariantRecord, SceneComputeEstimateSpec, "
                    "RenderBudgetGuardrailSpec, and MasterRenderEconomicsManifest schemas; "
                    "omni_director.tools.render_economics (get_2026_model_matrix_rates, estimate_scene_compute_cost, "
                    "check_render_budget_guardrail, compile_render_economics_manifest, format_render_profile_token, "
                    "export_render_economics_bundle, [RENDER-PROFILE: ...] tokens); 6-domain calibration via "
                    "get_domain_render_economics_spec(); and the Compute Economics & Take-Variant Inspector HUD [;] "
                    "(#btn-economics-animatic, #modal-render-economics) in the dark-room animatic."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/render_economics.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/telemetry.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-033",
                title="Broadcast Kinetic Typography, MOGRT Supers & Brand End-Card Compositing Engine",
                problem_statement=(
                    f"Broadcast and vertical social deliverables{project_ctx} risk failing readability and safe-zone "
                    "clearance when on-screen kinetic supers exceed the 180 WPM reading ceiling, collide with 9:16 "
                    "TikTok/Reels engagement chrome, lack WCAG 2.2 AA/AAA scrim contrast, omit mandatory legal "
                    "disclaimers (such as closed-course automotive supers), or desynchronize tail Brand End-Cards."
                ),
                proposed_solution=(
                    "Implement GraphicLayerRoleEnum, CompositeStrategyEnum, TypographyPlacementSpec, "
                    "GraphicSuperCueSpec, BrandEndcardSpec, SceneMotionGraphicsSpec, and "
                    "MasterMotionGraphicsManifest schemas; omni_director.tools.motion_graphics "
                    "(compile_motion_graphics_manifest, compute_effective_wpm, compute_wcag_contrast_ratio, "
                    "format_motion_graphics_token, export_motion_graphics_bundle exporting motion_graphics_mogrt.json, "
                    "broadcast_supers.ass, and brand_endcard_spec.md, plus [GFX-SUPER:]/[GFX-CLEANPLATE:]/[ENDCARD:] "
                    "telemetry tokens); 6-domain calibration via get_domain_motion_graphics_spec(); and the Motion "
                    "Graphics, Supers & End-Card Studio HUD [=] (#btn-motion-gfx-animatic, #modal-motion-graphics-studio)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/motion_graphics.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v217.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-034",
                title="Universal OpenTimelineIO (.otio) Multi-Track Interchange & Cross-Departmental Coherence Gate",
                problem_statement=(
                    f"Complex multi-department productions{project_ctx} lack a unified ASWF OpenTimelineIO 0.16 "
                    "(Timeline.1) 7-track interchange container and an automated shoot-day coherence gate reconciling "
                    "optics vs. DoF, lighting Kelvin vs. blocking, audio stems vs. spotting, 9:16 reframe vs. "
                    "motion graphics, Mode B runtime vs. render economics, AICP post vs. compute, and C2PA vs. safety JSA."
                ),
                proposed_solution=(
                    "Implement CoherenceDomainPairEnum, CoherenceCheckStatusEnum, CrossDeptCoherenceCheck, "
                    "OtioTrackSummarySpec, and MasterOtioCoherenceManifest schemas; omni_director.tools.otio_coherence "
                    "(compile_otio_timeline_dict, evaluate_cross_department_coherence, "
                    "reconcile_cross_department_conflicts, compile_otio_coherence_manifest, format_otio_coherence_token, "
                    "export_otio_coherence_bundle exporting production_timeline.otio, coherence_matrix.json, and "
                    "coherence_readiness_report.md, plus [OTIO-SYNC:]/[COHERENCE-LOCK:] tokens); 6-domain tolerance "
                    "calibration via get_domain_otio_coherence_spec(); and the OpenTimelineIO (.otio) & Cross-Dept "
                    "Coherence Matrix HUD ['] (#btn-otio-coherence-animatic, #modal-otio-coherence)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v217.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-035",
                title="Live-Render Job Orchestrator, Multi-Take Visual QA & Mode B Frame-Anchor Continuity Engine",
                problem_statement=(
                    f"Production pipelines{project_ctx} transitioning from dry-run storyboards to live video "
                    "rendering lack deterministic multi-take visual/audio QA scoring, Mode B frame-anchor "
                    "handoff validation (End_Frame_0N.png & previous_interaction_id), and one-click ffmpeg "
                    "rough-cut assembly scripts."
                ),
                proposed_solution=(
                    "Implement RenderJobStatusEnum, TakeQaScorecardSpec, FrameAnchorHandoffSpec, "
                    "SceneRenderJobSpec, and MasterRenderJobManifest schemas; omni_director.tools.render_orchestrator "
                    "(evaluate_take_visual_qa, verify_mode_b_frame_anchor, compile_render_job_manifest, "
                    "promote_scene_take, generate_rough_cut_assembly_script, format_render_job_token, "
                    "export_render_jobs_bundle exporting render_job_manifest.json, take_qa_scorecard.csv, and "
                    "rough_cut_assembly.sh, plus [RENDER-JOB:]/[FRAME-ANCHOR:] telemetry tokens); 6-domain QA "
                    "calibration via get_domain_render_job_spec(); and the Live-Render Jobs, Take A/B/C QA & "
                    "Frame-Anchor HUD [`] (#btn-render-jobs-animatic, #modal-render-jobs, #render-anchor-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/render_orchestrator.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v218.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-036",
                title="Executive Director's Treatment, Print-Ready Pitch Lookbook & Bible Revision Diff Engine",
                problem_statement=(
                    f"Executive stakeholders and agency creative directors{project_ctx} lack a print-ready "
                    "director's pitch treatment lookbook combining Nano Banana visual plates, color scripts, "
                    "sonic arcs, and AI-vs-AICP ROI summaries, as well as a deterministic SHA-256 revision "
                    "diff engine comparing Bible iterations and council scores."
                ),
                proposed_solution=(
                    "Implement TreatmentSlideTypeEnum, TreatmentBoardSlideSpec, BibleRevisionDeltaItem, "
                    "BibleRevisionDiffReport, and MasterPitchTreatmentSpec schemas; omni_director.tools.pitch_treatment "
                    "(compile_pitch_treatment, diff_production_bibles, format_pitch_treatment_token, "
                    "export_treatment_lookbook_html with @media print page breaks and html.escape(), "
                    "export_pitch_treatment_bundle exporting director_treatment_lookbook.html, "
                    "director_treatment_brief.md, and pitch_treatment_manifest.json, plus [TREATMENT-BEAT:] "
                    "tokens); 6-domain calibration via get_domain_pitch_treatment_spec(); and the Director's "
                    "Pitch Treatment & Lookbook Studio HUD [-] (#btn-treatment-animatic, #modal-pitch-treatment)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/pitch_treatment.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v218.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-037",
                title="SMPTE ST 2067 IMF Multi-Version Mastering & DCI Theatrical DCP Packaging Engine",
                problem_statement=(
                    f"Multi-territory and multi-cutdown commercial deliveries{project_ctx} duplicate 12-bit master "
                    "picture essence across localized/cutdown renders and lack SMPTE ST 2067 ASSETMAP/PKL/CPL "
                    "XML packaging plus SMPTE ST 429 DCI Theatrical DCP bitrate/color/KDM verification."
                ),
                proposed_solution=(
                    "Implement ImfApplicationProfileEnum, ImfAssetTrackSpec, ImfCompositionPlaylistSpec, "
                    "DciTheatricalDcpSpec, and MasterImfDcpManifest schemas; omni_director.tools.imf_dcp_packager "
                    "(compile_imf_dcp_manifest, format_imf_dcp_token, export_imf_assetmap_xml, export_imf_pkl_xml, "
                    "export_imf_cpl_xml, export_imf_dcp_manifest_json, export_dcp_cpl_spec_md, export_imf_dcp_bundle "
                    "with deduplicated OV picture essence reuse and <=250.0 Mbps JPEG2000 DCI cap); 6-domain "
                    "calibration via get_domain_imf_dcp_profile(); [IMF-CPL:] telemetry token stripping; and the "
                    "IMF Package & Theatrical DCP Mastering HUD [}] (#btn-imf-dcp, #imfDcpModal)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/imf_dcp_packager.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v219.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-038",
                title="Voice Casting, Phoneme/Viseme Lip-Sync Scripting & Automated Stem Sidechain Ducking Engine",
                problem_statement=(
                    f"Dialogue, voice-over, and Audio Description (AD) tracks{project_ctx} lack explicit "
                    "vocal register casting, Preston Blair 13-class viseme lip-sync timing <=2.5 WPS, and "
                    "sample-accurate sidechain stem ducking automation preserving >=6.0 dB dialogue-to-BGM SNR."
                ),
                proposed_solution=(
                    "Implement VocalRegisterEnum, VisemeClassEnum, VoiceCastingProfile, VisemeLipSyncCue, "
                    "SidechainDuckingKeyframe, SceneVoiceDuckingSpec, and MasterVoiceDuckingManifest schemas; "
                    "omni_director.tools.voice_ducking (compile_voice_ducking_manifest, format_voice_ducking_token, "
                    "export_voice_casting_json, export_stem_ducking_csv, export_adr_viseme_md, "
                    "export_voice_ducking_bundle); 6-domain calibration via get_domain_voice_ducking_profile(); "
                    "[VOICE-CAST:] telemetry token stripping; and the Voice Casting, Viseme Lip-Sync & Sidechain "
                    "Ducking Studio HUD [{] (#btn-voice-ducking, #voiceDuckingModal, #v219-ducking-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/voice_ducking.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v219.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-039",
                title="Colorist Finishing Scopes, CIELAB Delta-E2000 Shot-to-Shot Continuity Match & Interactive A/B Wipe Monitor",
                problem_statement=(
                    f"Finishing colorists and directors inspecting multi-scene commercials{project_ctx} lack "
                    "real-time Luma Waveform, RGB Parade, and Rec.709 Vectorscope telemetry, perceptual "
                    "CIEDE2000 inter-cut chromatic drift diagnostics with ASC CDL trim offsets, and an "
                    "interactive A/B split-screen comparison monitor."
                ),
                proposed_solution=(
                    "Implement ScopeSignalStandardEnum, ShotMatchStatusEnum, SceneScopeTelemetrySpec, "
                    "AdjacentCutColorMatchSpec, and MasterColorScopesManifest schemas; "
                    "omni_director.tools.color_scopes (compile_color_scopes_manifest, compute_ciede2000, "
                    "format_color_scopes_token, export_color_scopes_json, export_shot_match_cdl_csv, "
                    "export_finishing_scopes_qc_md, export_color_scopes_bundle); 6-domain calibration via "
                    "get_domain_color_scopes_profile(); [COLOR-SCOPES:] telemetry token stripping; and the "
                    "Colorist Scopes & A/B Wipe HUD [+] (#btn-color-scopes, #colorScopesModal, "
                    "#v220-scopes-svg, #v220-ab-wipe-stage)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/color_scopes.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v220.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-040",
                title="RFC 8493 BagIt Production Archive Vault, Checksum Verification & Agency/DAM Handoff Engine",
                problem_statement=(
                    f"Agency producers and post-finishing supervisors handing off final commercial bundles{project_ctx} "
                    "lack an RFC 8493 BagIt-compliant archival package with deterministic 6-department payload "
                    "routing, SHA-256 manifest verification, Payload-Oxum integrity, and retention SLA governance."
                ),
                proposed_solution=(
                    "Implement ArchiveRetentionTierEnum, VaultDepartmentEnum, ArchiveVaultEntrySpec, "
                    "DepartmentVaultSummarySpec, and MasterArchiveVaultManifest schemas; "
                    "omni_director.tools.archive_vault (compile_archive_vault_manifest, classify_artifact_department, "
                    "format_archive_vault_token, export_archive_vault_json, export_bag_info_txt, "
                    "export_manifest_sha256_txt, export_agency_delivery_readme_md, export_archive_vault_bundle); "
                    "6-domain calibration via get_domain_archive_vault_profile(); [ARCHIVE-VAULT:] telemetry "
                    "token stripping; and the RFC 8493 Archive Vault HUD [:] (#btn-archive-vault, "
                    "#archiveVaultModal, #v220-vault-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v220.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-041",
                title="Location Scouting, Hourly Solar-Window Planner, Acoustic Noise-Floor & Unit Power/Permit Engine",
                problem_statement=(
                    f"Line producers, gaffers, and sound mixers prepping commercial shoots{project_ctx} "
                    "lack an integrated physical tech-scout engine combining 15-hour solar ephemeris windows, "
                    "ambient dBA acoustic floor compliance, 3-phase generator kVA sizing, and municipal permit lead times."
                ),
                proposed_solution=(
                    "Implement LocationEnvironmentClassEnum, SolarWindowSuitabilityEnum, AcousticFloorStatusEnum, "
                    "PermitRiskTierEnum, SolarShootWindowSpec, SceneLocationFeasibilitySpec, and "
                    "MasterLocationScoutManifest schemas; omni_director.tools.location_scout "
                    "(compute_hourly_solar_arc, estimate_rig_power_load_kw, evaluate_acoustic_noise_floor, "
                    "format_location_scout_token, compile_location_scout_manifest, "
                    "synthesize_default_location_scout_manifest, export_location_scout_json, "
                    "export_solar_windows_csv, export_tech_scout_report_md, export_location_scout_bundle); "
                    "6-domain calibration via get_domain_location_scout_profile() & hydrate_location_scout_and_usd_specs(); "
                    "[LOCATION-SCOUT: ...] telemetry token stripping; and the Location Scout & Solar Planner HUD [@] "
                    "(#btn-location-scout, #locationScoutModal, #v221-solar-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/location_scout.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v221.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-042",
                title="ASWF OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate",
                problem_statement=(
                    f"Pre-vis supervisors, MoCo programmers, and LED volume virtual-production engineers{project_ctx} "
                    "lack an ASWF OpenUSD (#usda 1.0) 3D stage export with camera optical frustums, 6-DOF MoCo "
                    "keyframes, and deterministic 3D Euclidean spatial clearance collision checks."
                ),
                proposed_solution=(
                    "Implement UsdUpAxisEnum, SpatialClearanceStatusEnum, UsdPrimTransformSpec, "
                    "SpatialCollisionCheckSpec, SceneUsdStageSpec, and MasterUsdStageManifest schemas; "
                    "omni_director.tools.usd_stage_export (compile_usd_stage_manifest, "
                    "synthesize_default_usd_stage_manifest, format_usd_stage_token, export_usda_ascii, "
                    "export_usd_manifest_json, export_stage_rigging_md, export_usd_stage_bundle); "
                    "6-domain calibration via get_domain_usd_stage_profile() & hydrate_location_scout_and_usd_specs(); "
                    "[USD-STAGE: ...] telemetry token stripping; and the OpenUSD 3D Stage & Collision Gate HUD [~] "
                    "(#btn-usd-stage, #usdStageModal, #v221-usd-stage-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/usd_stage_export.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v221.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-043",
                title="VFX Matchmove, Brown-Conrady Lens-Grid Distortion (ST-Map) & 3D Camera Solve Engine",
                problem_statement=(
                    f"VFX compositors, matchmove TDs, and virtual-production supervisors prepping commercial shots{project_ctx} "
                    "lack an integrated optical matchmove and lens-distortion solver providing Brown-Conrady radial/tangential "
                    "coefficients (k1, k2, p1, p2), ST-Map undistort grids, rolling-shutter skew & nodal-offset telemetry, "
                    "witness fiducial tracking, and Nuke/Maya .chan 3D camera track solve deliverables."
                ),
                proposed_solution=(
                    "Implement Brown-Conrady lens-grid distortion, per-scene matchmove solve, and master matchmove manifest "
                    "schemas (master_matchmove / scene.matchmove_solve_spec); omni_director.tools.vfx_matchmove "
                    "(compile_matchmove_manifest, export_vfx_matchmove_bundle, .chan camera solve & ST-Map JSON exports); "
                    "6-domain calibration via get_domain_matchmove_profile() & hydrate_matchmove_and_prompt_ab_specs(); "
                    "[VFX-MATCHMOVE: ...] telemetry token stripping; and the VFX Matchmove & ST-Map HUD [#] (#v222MatchmoveModal)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/vfx_matchmove.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v222.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-044",
                title="Multi-Variant Prompt A/B Experimentation, Attention-Budget & Cross-Department Coherence Harness",
                problem_statement=(
                    f"Prompt architects, creative directors, and agent engineers{project_ctx} lack a deterministic multi-variant "
                    "Prompt A/B experimentation harness to benchmark attention-budget efficiency, telemetry token overhead %, "
                    "CRAFT pillar density, zero-legacy model compliance, and cross-department coherence lift across competing "
                    "prompt formulations."
                ),
                proposed_solution=(
                    "Implement Prompt A/B variant, per-scene experimentation, and master benchmark manifest schemas "
                    "(master_prompt_ab / scene.prompt_ab_spec); omni_director.tools.prompt_ab_harness "
                    "(compile_prompt_ab_manifest, export_prompt_ab_bundle, prompt_ab_benchmark.json export); "
                    "6-domain calibration via get_domain_prompt_ab_profile() & hydrate_matchmove_and_prompt_ab_specs(); "
                    "[PROMPT-AB: ...] telemetry token stripping; and the Prompt A/B & Attention-Budget HUD [%] (#v222PromptABModal)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/prompt_ab_harness.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v222.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-045",
                title="Script Supervisor Continuity, Camera Mag/Dailies Ledger & DPR Engine",
                problem_statement=(
                    f"Script supervisors, DITs, and 2nd ACs running commercial shoots{project_ctx} "
                    "lack an automated lined-script coverage ledger linking camera/sound rolls, circled print takes, "
                    "dual-RAID/LTO mag offload footprints, C2C proxy totals, and 360-minute meal-penalty DPR tracking."
                ),
                proposed_solution=(
                    "Implement MediaMagazineSpec, CameraTakeLogSpec, SceneScriptSupervisorSpec, DailyProgressReportSpec, "
                    "and MasterScriptSupervisorManifest schemas (master_script_supervisor / scene.script_supervisor_spec); "
                    "omni_director.tools.script_supervisor (compile_script_supervisor_manifest, export_dailies_c2c_json, "
                    "export_camera_sound_csv, export_facing_pages_md, export_daily_progress_report_md, "
                    "export_script_supervisor_bundle); 6-domain calibration via get_domain_script_supervisor_profile() "
                    "& hydrate_script_supervisor_and_foley_me_specs(); [SCRIPT-SUPERVISOR: ...] telemetry token stripping; "
                    "and the Script Supervisor & C2C Dailies Ledger HUD [^] (#v223ScriptSupervisorModal, #btn-v223-script-supervisor, #v223-script-supervisor-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/script_supervisor.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v223.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-046",
                title="Foley Contact-Frame Cue Sheet, International M&E Split QC & DAW Track Matrix",
                problem_statement=(
                    f"Foley artists, re-recording mixers, and international localization distributors{project_ctx} "
                    "lack a deterministic 24fps SMPTE contact-frame Foley cueing engine paired with DAW M&E stem routing "
                    "and an automated <= -60.0 dBFS dialogue-bleed isolation QC gate."
                ),
                proposed_solution=(
                    "Implement FoleySurfaceMaterialEnum, FoleySyncClassEnum, MeBleedStatusEnum, FoleyContactCueSpec, "
                    "DawTrackBusSpec, SceneMeDeliverySpec, and MasterFoleyMeManifest schemas (master_foley_me / "
                    "scene.foley_me_spec); omni_director.tools.foley_me_delivery (compile_foley_me_manifest, "
                    "compute_foley_contact_frames, estimate_dialogue_bleed_isolation_db, compute_me_stem_lufs, "
                    "export_foley_me_json, export_foley_cue_sheet_csv, export_daw_track_sheet_csv, "
                    "export_me_qc_report_md, export_foley_me_bundle); 6-domain calibration via get_domain_foley_me_profile() "
                    "& hydrate_script_supervisor_and_foley_me_specs(); [FOLEY-ME: ...] telemetry token stripping; "
                    "and the Foley Contact-Frame & International M&E QC HUD [&] (#v223FoleyMeModal, #btn-v223-foley-me, #v223-foley-me-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/foley_me_delivery.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v212.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v223.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-047",
                title="Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance Engine",
                problem_statement=(
                    f"Broadcast legal clearance teams, business affairs, and agency producers{project_ctx} "
                    "lack deterministic Clearcast/FTC/NAD reading-speed hold-time math (3 words/sec + 1.0s with 2.0s floor), "
                    "1080p frame-height readability gating (>= 30.0px), C2PA likeness consent expiration alignment, "
                    "and itemized talent buyout + music sync/master licensing schedules."
                ),
                proposed_solution=(
                    "Implement ClaimRiskTierEnum, ClearanceApprovalStatusEnum, MediaUsageTerritoryEnum, MusicRightsTypeEnum, "
                    "LegalDisclaimerSuperSpec, TalentUsageRightSpec, MusicSyncLicenseSpec, SceneRightsClaimsSpec, and "
                    "MasterRightsClaimsManifest schemas (master_rights_claims / scene.rights_claims_spec); "
                    "omni_director.tools.rights_claims_clearance (compute_disclaimer_min_hold_sec, evaluate_disclaimer_readability, "
                    "compile_rights_claims_manifest, export_rights_claims_json, export_legal_supers_csv, "
                    "export_music_talent_licensing_csv, export_bla_clearcast_report_md, export_rights_claims_bundle); "
                    "6-domain calibration via get_domain_rights_claims_profile() & hydrate_rights_claims_and_power_dmx_specs(); "
                    "[RIGHTS_CLAIMS: ...] telemetry token stripping; and the Rights & Claims HUD "
                    "(#v224RightsClaimsModal, #btn-v224-rights-claims)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/rights_claims_clearance.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v224.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-048",
                title="Set Power Load, DMX512 Patching & Carbon Sustainability Telemetry Engine",
                problem_statement=(
                    f"Gaffers, best boy electrics, dimmer board operators, and sustainability supervisors{project_ctx} "
                    "lack deterministic LPT 3-phase load balancing with vector neutral current and NEC 80% continuous-duty "
                    "breaker headroom checks, collision-free DMX512 universe/channel patching (1..512), and emission-factor "
                    "carbon footprint telemetry (BESS, HVO100, Studio Grid vs Tier-4 Diesel baseline)."
                ),
                proposed_solution=(
                    "Implement PowerSourceTypeEnum, VoltageSystemEnum, DmxProtocolEnum, GreenCertificationTierEnum, "
                    "DmxPatchChannelSpec, PhaseLoadBalanceSpec, ScenePowerDmxSpec, and MasterPowerDmxSustainabilityManifest "
                    "schemas (master_power_dmx / scene.power_dmx_spec); omni_director.tools.power_dmx_sustainability "
                    "(balance_three_phase_loads, allocate_dmx512_patches, detect_dmx_collisions, compute_scene_carbon_telemetry, "
                    "compile_power_dmx_manifest, export_power_dmx_json, export_dmx_patch_csv, export_power_phase_csv, "
                    "export_carbon_audit_md, export_power_dmx_bundle); 6-domain calibration via get_domain_power_dmx_profile() "
                    "& hydrate_rights_claims_and_power_dmx_specs(); [POWER_DMX: ...] telemetry token stripping; "
                    "and the Set Power & DMX512 Sustainability HUD (#v224PowerDmxModal, #btn-v224-power-dmx)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/power_dmx_sustainability.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v216.py",
                    "omni_director/tools/html_hud_v224.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-049",
                title="VFX Shot Turnover, Plate Pull List (ALE) & Vendor Bid Reconciliation Engine",
                problem_statement=(
                    f"VFX supervisors, post producers, and editorial conform teams{project_ctx} "
                    "lack deterministic SMPTE Avid Log Exchange (ALE) plate pull lists with >=8f head/tail frame handles, "
                    "ACEScg 16-bit half-EXR color-pipeline specs, on-set reference plate checklists (HDRI, Macbeth, cleanplate, "
                    "LiDAR, matchmove .chan), and ShotGrid vendor manday/rate reconciliation against AICP Section K VFX caps."
                ),
                proposed_solution=(
                    "Implement VfxComplexityTierEnum, VfxShotTurnoverSpec, and MasterVfxTurnoverManifest schemas "
                    "(master_vfx_turnover / scene.vfx_turnover_spec); omni_director.tools.vfx_turnover "
                    "(format_vfx_turnover_token, synthesize_vfx_turnover_manifest, compile_vfx_turnover_manifest, "
                    "export_vfx_turnover_json, export_vfx_pull_list_ale, export_vfx_shotgrid_bids_csv, "
                    "export_vfx_turnover_brief_md, export_vfx_turnover_bundle); 6-domain calibration via "
                    "get_domain_vfx_turnover_profile() & hydrate_vfx_turnover_and_insurance_wrap_specs(); "
                    "[VFX_TURNOVER: ...] telemetry token stripping; OTIO cross-department VFX_TURNOVER_VS_EDITORIAL_AICP "
                    "coherence check; and the VFX Shot Turnover HUD (#v225VfxTurnoverModal, #btn-v225-vfx-turnover, "
                    "#v225-vfx-timeline-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/vfx_turnover.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v225.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-050",
                title="Production Insurance (COI/E&O), Guild Signatory Fringe & Wrap Actualization Ledger",
                problem_statement=(
                    f"Executive producers, line producers, and agency business affairs teams{project_ctx} "
                    "lack automated Certificate of Insurance (COI) & Errors and Omissions (E&O) endorsement verification "
                    "(General Liability, Equipment Floater, Aviation/Drone UAV, Stunt/Pyro), signatory guild fringe "
                    "calculations (SAG-AFTRA, IATSE/AICP, DGA), and wrap cost actualization variance tracking against contingency."
                ),
                proposed_solution=(
                    "Implement InsuranceCoverageTypeEnum, GuildSignatoryUnionEnum, WrapVarianceStatusEnum, "
                    "CoiPolicyRequirement, GuildFringeBreakdown, WrapCostVarianceLine, and MasterInsuranceWrapManifest "
                    "schemas (master_insurance_wrap); omni_director.tools.insurance_wrap_actuals "
                    "(format_insurance_wrap_token, synthesize_insurance_wrap_manifest, compile_insurance_wrap_manifest, "
                    "export_insurance_wrap_json, export_wrap_actuals_variance_csv, export_guild_fringe_coi_checklist_md, "
                    "export_insurance_wrap_bundle); 6-domain calibration via get_domain_insurance_wrap_profile() & "
                    "hydrate_vfx_turnover_and_insurance_wrap_specs(); [INSURANCE_WRAP: ...] telemetry token stripping; "
                    "OTIO cross-department INSURANCE_WRAP_VS_RISK_BUDGET coherence check; and the Insurance COI & Wrap "
                    "Variance HUD (#v225InsuranceWrapModal, #btn-v225-insurance-wrap, #v225-wrap-variance-svg)."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/insurance_wrap_actuals.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v225.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-051",
                title="Online Editorial Conform, Broadcast Ad-ID, 3-Base Timecode & VAST 4.2 Trafficking",
                problem_statement=(
                    f"Online conform editors, trafficking producers, and ad-ops teams{project_ctx} "
                    "lack deterministic 3-base timecode reconciliation across zero-based NLE timelines, "
                    "01:00:00:00 Broadcast FFOA masters (with 00:59:50:00 head slate & 00:59:58:00 2-pop), "
                    "and 1001+ EXR VFX pulls, alongside VAST 4.2 XML ad tags, SCTE-35 splice points, and "
                    "channel-specific FFmpeg mezzanine transcode commands."
                ),
                proposed_solution=(
                    "Implement TrafficDestinationEnum, TimecodeBaseEnum, ConformCheckStatusEnum, "
                    "AdServerStandardEnum, TimecodeConformOffsetSpec, ChannelMezzanineProfileSpec, "
                    "VastTrackingBeaconSpec, SceneConformLockSpec, and MasterEditorialConformManifest schemas "
                    "(master_editorial_conform / scene.conform_lock_spec); omni_director.tools.editorial_conform "
                    "(format_editorial_conform_token, synthesize_editorial_conform_manifest, "
                    "compile_editorial_conform_manifest, export_editorial_conform_json, export_vast_4_2_xml, "
                    "export_conform_reconciliation_edl, export_channel_trafficking_matrix_csv, "
                    "export_editorial_conform_brief_md, export_editorial_conform_bundle); 6-domain calibration via "
                    "get_domain_editorial_conform_profile(); [CONFORM_LOCK: ...] telemetry token stripping; OTIO "
                    "EDITORIAL_CONFORM_VS_VFX_QC_TIMECODE coherence check; and the Online Editorial Conform HUD "
                    "(#v226EditorialConformModal, #btn-v226-editorial-conform, #v226-conform-timeline-svg, hotkey '(')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/editorial_conform.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v226.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-052",
                title="Brand Safety Guardrails, CIEDE2000 Delta-E Color Lock & Client Revision Patch Engine",
                problem_statement=(
                    f"Brand stewards, agency creative directors, and finishing producers{project_ctx} "
                    "lack automated perceptual CIEDE2000 Delta-E color swatch guardrails, prohibited/regulatory "
                    "lexicon checks, hero/end-card hold duration gates, and reversible client review patch "
                    "operations with full cross-department cost, runtime, and OTIO blast-radius simulation."
                ),
                proposed_solution=(
                    "Implement BrandSafetySeverityEnum, BrandRuleCategoryEnum, RevisionPatchTargetEnum, "
                    "PatchStatusEnum, BrandGuidelineRuleSpec, BrandSafetyViolationSpec, "
                    "RevisionPatchOperationSpec, PatchBlastRadiusSpec, and MasterBrandRevisionManifest schemas "
                    "(master_brand_revision / scene.brand_safety_spec); omni_director.tools.brand_revision_engine "
                    "(compute_hex_delta_e, evaluate_brand_safety_guardrails, parse_review_notes_to_patches, "
                    "apply_revision_patches, synthesize_brand_revision_manifest, format_brand_revision_token, "
                    "export_brand_revision_bundle); 6-domain calibration via get_domain_brand_guardrail_profile(); "
                    "[BRAND_GUARD: ...] telemetry token stripping; OTIO BRAND_GUARDRAIL_VS_REVIEW_PATCH_SYNC "
                    "coherence check; and the Brand-Safety & Revision Patch HUD (#v226BrandRevisionModal, "
                    "#btn-v226-brand-revision, #v226-brand-guard-svg, hotkey ')')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/brand_revision_engine.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v226.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-053",
                title="Multi-Variant DCO Creative Matrix & Compute Deduplication",
                problem_statement=(
                    f"Performance marketing teams, media trafficking leads, and render producers{project_ctx} "
                    "lack a modular Hook x Body x Offer x CTA permutation matrix that deduplicates shared "
                    "backbone scene renders across Meta Advantage+, YouTube ABCD, TikTok Smart Creative, "
                    "and CTV Innovid while enforcing per-variant legal-hold and rights clearance gates."
                ),
                proposed_solution=(
                    "Implement DcoModuleRoleEnum, DcoPlatformTargetEnum, DcoCellStatusEnum, "
                    "DcoCreativeModuleSpec, DcoVariantCellSpec, SceneDcoParticipationSpec, and "
                    "MasterDcoCampaignMatrixManifest schemas (master_dco_matrix / scene.dco_participation_spec); "
                    "omni_director.tools.dco_campaign_matrix (format_dco_matrix_token, "
                    "synthesize_dco_campaign_matrix, export_dco_campaign_matrix_json, "
                    "export_dco_trafficking_feed_csv, export_dco_variant_assembly_fcpxml, "
                    "export_dco_campaign_brief_md, export_dco_campaign_bundle); 6-domain calibration via "
                    "get_domain_dco_matrix_profile(); [DCO_MATRIX: ...] telemetry token stripping; OTIO "
                    "DCO_MATRIX_VS_RENDER_RIGHTS coherence check; and the DCO Campaign Matrix HUD "
                    "(#modal-dco-campaign-matrix, #btn-dco-matrix-animatic, #dco-permutation-svg, hotkey '\"')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/dco_campaign_matrix.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v227.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-054",
                title="Pro Tools AAF/OMF Audio Turnover & Picture-Lock Re-Conform",
                problem_statement=(
                    f"Re-recording mixers, dialogue editors, and finishing post supervisors{project_ctx} "
                    "lack an automated Pro Tools AAF/BWF audio turnover specification with >=120-frame "
                    "audio handles, 2-pop / FFOA sample-rate pull parity, track-to-VCA bus sheets, "
                    "and picture-lock EDL/Change-List re-conform delta tracking at <=0.5ms drift."
                ),
                proposed_solution=(
                    "Implement AudioTurnoverFormatEnum, SamplePullModeEnum, ReconChangeOpcodeEnum, "
                    "ProToolsBusMappingSpec, SceneAudioTurnoverSpec, PictureLockReconEventSpec, and "
                    "MasterAudioTurnoverManifest schemas (master_audio_turnover / scene.audio_turnover_spec); "
                    "omni_director.tools.audio_aaf_turnover (format_audio_turnover_token, "
                    "synthesize_audio_turnover_manifest, export_audio_aaf_turnover_json, "
                    "export_pro_tools_track_sheet_csv, export_picture_lock_changelist_edl, "
                    "export_audio_turnover_spec_md, export_audio_turnover_bundle); 6-domain calibration via "
                    "get_domain_audio_turnover_profile(); [AUDIO_TURNOVER: ...] telemetry token stripping; "
                    "OTIO AUDIO_TURNOVER_VS_EDITORIAL_CONFORM coherence check; and the Audio AAF Turnover HUD "
                    "(#modal-audio-aaf-turnover, #btn-audio-turnover-animatic, #audio-turnover-recon-svg, hotkey '|')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/audio_aaf_turnover.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v227.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-055",
                title="Camera, Grip & Electric (G&E) Equipment Rental Package, Prep-House Checkout & Truck-Pack Logistics Engine",
                problem_statement=(
                    f"Line producers, 1st ACs, gaffers, and key grips{project_ctx} lack a unified Camera & G&E "
                    "equipment rental engine that validates 3-day week pricing against AICP Section E, optical "
                    "filter-tray vignette clearance, >=2.0x media mag redundancy, hot-spare camera bodies, "
                    "Equipment Floater COI limits, and truck-bay payload/cubic volume utilization."
                ),
                proposed_solution=(
                    "Implement RentalDepartmentEnum, PrepCheckoutStatusEnum, FilterTraySizeEnum, "
                    "EquipmentRentalLineSpec, TruckBayLoadSpec, SceneEquipmentPackageSpec, and "
                    "MasterEquipmentRentalManifest schemas (master_equipment_rental / scene.equipment_package_spec); "
                    "omni_director.tools.equipment_rental (format_equipment_rental_token, "
                    "synthesize_equipment_rental_manifest, compile_equipment_rental_manifest, "
                    "export_equipment_rental_json, export_camera_ge_rental_po_csv, "
                    "export_prep_house_checkout_md, export_truck_pack_load_csv, export_equipment_rental_bundle); "
                    "6-domain calibration via get_domain_equipment_rental_profile(); [EQUIPMENT_RENTAL: ...] "
                    "telemetry token stripping; OTIO EQUIPMENT_RENTAL_VS_BUDGET_COI (CHK-14) coherence check; "
                    "and the Equipment Rental & Truck-Pack HUD (#modal-equipment-rental, "
                    "#btn-equipment-rental-animatic, #equipment-truck-pack-svg, Command Palette 'equipmentrental', hotkey '<')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/equipment_rental.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v228.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-056",
                title="Casting Roster, Hair/Makeup/Prosthetics (HMU) Continuity & SAG-AFTRA Session/Residual Ledger Engine",
                problem_statement=(
                    f"Producers, 1st ADs, HMU department heads, and talent payroll coordinators{project_ctx} "
                    "lack an integrated casting & HMU continuity ledger connecting chair-time call offsets, "
                    ">=12.0h SAG-AFTRA turnaround locks, C2PA likeness consent gates, 13-week holding fees, "
                    "and DCO variant edit residual multipliers against AICP Section H caps."
                ),
                proposed_solution=(
                    "Implement TalentContractCategoryEnum, HmuContinuityStateEnum, ResidualCycleStatusEnum, "
                    "TalentSessionContractSpec, HmuLookContinuitySpec, SceneCastingHmuSpec, and "
                    "MasterCastingHmuManifest schemas (master_casting_hmu / scene.casting_hmu_spec); "
                    "omni_director.tools.casting_hmu_residuals (format_casting_hmu_token, "
                    "synthesize_casting_hmu_manifest, compile_casting_hmu_manifest, export_casting_hmu_json, "
                    "export_sag_session_residuals_csv, export_hmu_continuity_bible_md, "
                    "export_talent_call_times_csv, export_casting_hmu_bundle); 6-domain calibration via "
                    "get_domain_casting_hmu_profile(); [CASTING_HMU: ...] telemetry token stripping; "
                    "OTIO CASTING_HMU_VS_DCO_TURNAROUND (CHK-15) coherence check; and the Casting/HMU & "
                    "SAG-AFTRA Residuals HUD (#modal-casting-hmu, #btn-casting-hmu-animatic, "
                    "#casting-hmu-timeline-svg, Command Palette 'castinghmu', hotkey '>')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/casting_hmu_residuals.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v228.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P1",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-057",
                title="Temporal Identity Lock & Multi-Clip Consistency QA",
                problem_statement=(
                    f"AI directors, VFX supervisors, and finishing colorists{project_ctx} lack a deterministic "
                    "cross-shot temporal identity & flicker QA engine that binds <image_1..3> reference anchors, "
                    "tracks cosine similarity and Delta-E lock budgets, enforces boundary EV continuity, and "
                    "caps estimated retake reserves within Render Economics headroom."
                ),
                proposed_solution=(
                    "Implement IdentityAnchorClassEnum, TemporalArtifactRiskEnum, TemporalQaVerdictEnum, "
                    "IdentityAnchorBudgetSpec, SceneTemporalIdentitySpec, and MasterTemporalIdentityManifest "
                    "schemas (master_temporal_identity / scene.temporal_identity_spec); "
                    "omni_director.tools.temporal_identity_qa (format_temporal_identity_token, "
                    "compile_temporal_identity_manifest, export_temporal_identity_json, "
                    "export_cross_shot_identity_matrix_csv, export_temporal_retake_triage_md, "
                    "export_anchor_lineage_graph_json, export_temporal_identity_bundle); "
                    "6-domain calibration via get_domain_temporal_identity_profile(); [TEMPORAL_IDENTITY: ...] "
                    "telemetry token stripping; OTIO TEMPORAL_IDENTITY_VS_RENDER_ECONOMICS (CHK-16) coherence check; "
                    "and the Temporal Identity & Drift QA HUD (#modal-temporal-identity, "
                    "#btn-temporal-identity-animatic, #temporal-identity-drift-svg, Command Palette 'temporalidentity', hotkey 'F8')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/temporal_identity_qa.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v229.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-058",
                title="Below-the-Line Crew Roster, Union Deal Memos, Overtime Waterfall & Set Walkie/IFB Comms",
                problem_statement=(
                    f"Line producers, 1st ADs, UPMs, and production coordinators{project_ctx} lack an automated "
                    "below-the-line crew payroll and radio comms planner that calculates 8h/10h/12h/14h overtime "
                    "waterfalls, validates union signatory parity and turnaround windows, checks AICP Section B "
                    "headroom, and assigns CTCSS-isolated walkie/IFB channels with emergency safety override."
                ),
                proposed_solution=(
                    "Implement CrewUnionLocalEnum, OvertimeTierEnum, CommsChannelScopeEnum, CrewDealMemoSpec, "
                    "WalkieChannelAssignmentSpec, SceneCrewCommsSpec, and MasterCrewPayrollCommsManifest schemas "
                    "(master_crew_payroll_comms / scene.crew_comms_spec); omni_director.tools.crew_payroll_comms "
                    "(format_crew_comms_token, compile_crew_payroll_comms_manifest, export_crew_payroll_comms_json, "
                    "export_crew_deal_memos_csv, export_walkie_ifb_channel_plan_csv, "
                    "export_crew_wrap_payroll_summary_md, export_crew_payroll_comms_bundle); "
                    "6-domain calibration via get_domain_crew_payroll_comms_profile(); [CREW_COMMS: ...] "
                    "telemetry token stripping; OTIO CREW_PAYROLL_VS_AICP_SAFETY (CHK-17) coherence check; "
                    "and the Below-the-Line Crew & Walkie Comms HUD (#modal-crew-payroll-comms, "
                    "#btn-crew-payroll-animatic, #crew-overtime-walkie-svg, Command Palette 'crewpayroll', hotkey 'F9')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/crew_payroll_comms.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v229.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P1",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-059",
                title="Hero Product / SKU Packshot Geometry Lock, Label OCR Legibility & PBR Material Look-Dev Engine",
                problem_statement=(
                    f"Brand directors, tabletop DPs, and CG look-dev supervisors{project_ctx} lack a deterministic "
                    "product packshot continuity engine that locks physical millimeter SKU CAD envelopes to <image_2>, "
                    "projects 1080p label OCR pixel height against an 18.0px legibility gate, bounds cross-scene scale "
                    "drift, and exports calibrated Wavefront .mtl PBR shaders."
                ),
                proposed_solution=(
                    "Implement PackshotSurfaceShaderEnum, LabelLegibilityStatusEnum, PackshotAngleZoneEnum, "
                    "SkuDimensionsSpec, PbrMaterialShaderSpec, ScenePackshotLockSpec, and MasterProductPackshotManifest "
                    "schemas (master_product_packshot / scene.packshot_lock_spec); "
                    "omni_director.tools.product_packshot_lookdev (format_packshot_lookdev_token, "
                    "compile_product_packshot_manifest, export_product_packshot_json, "
                    "export_sku_dimensional_scale_csv, export_pbr_shader_mtl, export_packshot_qc_markdown, "
                    "export_product_packshot_bundle); 6-domain calibration via get_domain_product_packshot_profile(); "
                    "[PACKSHOT_LOCK: ...] telemetry token stripping; OTIO PACKSHOT_VS_BRAND_USD_REFRAME (CHK-18) "
                    "coherence check; and the Product Packshot Scale, OCR & PBR LookDev HUD (#modal-product-packshot, "
                    "#btn-packshot-lookdev-animatic, #packshot-scale-pbr-svg, Command Palette 'packshotlookdev', hotkey 'F2')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/product_packshot_lookdev.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v230.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-060",
                title="Commercial Cash-Flow Milestone Billing (50/25/25), PO Encumbrance Ledger & Film Tax-Incentive Rebate Engine",
                problem_statement=(
                    f"Executive producers, production accountants, and agency business affairs{project_ctx} lack an "
                    "automated commercial finance engine reconciling AICP top sheets with vendor PO encumbrances, "
                    "modeling 50/25/25 milestone liquidity troughs, computing jurisdiction tax-incentive rebates, "
                    "and exporting QuickBooks .iif cashflow ledgers."
                ),
                proposed_solution=(
                    "Implement MilestoneTrancheEnum, PoEncumbranceStatusEnum, TaxIncentiveJurisdictionEnum, "
                    "BillingMilestoneSpec, PoEncumbranceLineSpec, TaxIncentiveEstimateSpec, "
                    "SceneFinanceAllocationSpec, and MasterProductionFinanceManifest schemas "
                    "(master_production_finance / scene.finance_allocation_spec); "
                    "omni_director.tools.production_finance_rebates (format_production_finance_token, "
                    "compile_production_finance_manifest, export_production_finance_json, "
                    "export_po_encumbrance_ledger_csv, export_milestone_invoice_schedule_csv, "
                    "export_cashflow_ledger_iif, export_tax_incentive_rebate_markdown, export_production_finance_bundle); "
                    "6-domain calibration via get_domain_production_finance_profile(); [FINANCE_LEDGER: ...] "
                    "telemetry token stripping; OTIO FINANCE_ENCUMBRANCE_VS_AICP_LOCATION (CHK-19) coherence check; "
                    "and the Production Finance, Cashflow & Rebate HUD (#modal-production-finance, "
                    "#btn-production-finance-animatic, #finance-cashflow-rebate-svg, Command Palette 'productionfinance', hotkey 'F4')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/production_finance_rebates.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v230.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P1",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-061",
                title="Stunt Rigging, Practical SFX Physics & Precision Action Choreography Engine",
                problem_statement=(
                    f"Stunt coordinators, special effects supervisors, and unit production managers{project_ctx} lack "
                    "a deterministic stunt rigging and practical SFX physics engine that verifies vehicle stopping "
                    "distances against perimeter setbacks, enforces ANSI E1.47/OSHA Working Load Limit (>= 10.0x WLL) "
                    "safety factors on overhead/wire rigs, tracks Mode A/Mode B cumulative theatrical haze against the "
                    "OSHA 5.0 mg/m3 PEL ceiling, and exports SMPTE-locked SFX cue sheets."
                ),
                proposed_solution=(
                    "Implement StuntDisciplineEnum, PracticalSfxTriggerModeEnum, StuntPhysicsClearanceEnum, "
                    "RiggingLoadSpec, PracticalSfxCueSpec, SceneStuntSfxSpec, and MasterStuntSfxManifest schemas "
                    "(master_stunt_sfx / scene.stunt_sfx_spec); omni_director.tools.stunt_sfx_choreography "
                    "(compute_stopping_distance_m, compute_rigging_wll_safety_factor, compute_cumulative_haze_mg_m3, "
                    "format_stunt_sfx_token, compile_stunt_sfx_manifest, export_stunt_sfx_json, "
                    "export_rigging_load_physics_csv, export_sfx_cue_trigger_csv, export_stunt_tech_plan_markdown, "
                    "export_stunt_sfx_bundle); 6-domain calibration via get_domain_stunt_sfx_profile(); "
                    "[STUNT_SFX: ...] telemetry token stripping; OTIO CHK-20-STUNT-SFX-SAFETY-COI coherence check; "
                    "and the Stunt Rigging & Practical SFX Physics HUD (#modal-stunt-sfx, #btn-stunt-sfx-animatic, "
                    "#stunt-sfx-physics-svg, hotkey 'F6')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/stunt_sfx_choreography.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v231.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P0",
                status="implemented",
            ),
            ProductFeatureProposal(
                feature_id="PM-FEAT-062",
                title="Pre-Flight Creative Attention, Visual Saliency & ABCD Hook-Retention QA Engine",
                problem_statement=(
                    f"Brand strategists, media buyers, and creative directors{project_ctx} lack a deterministic "
                    "pre-flight creative attention and visual saliency QA engine that scores first-3-second hook "
                    "retention, locks brand/SKU gaze fixation share (>= 22%), caps visual cognitive clutter (<= 68.0), "
                    "bounds Mode A/Mode B cut saccade jumps inside 9:16 social safe zones, and compiles YouTube ABCD "
                    "(Attract, Brand, Connect, Direct) scorecards before shoot day."
                ),
                proposed_solution=(
                    "Implement AttentionPlatformBenchmarkEnum, SaliencyFocusZoneEnum, AttentionPretestVerdictEnum, "
                    "SaliencyFixationPointSpec, AbcdScorecardSpec, SceneAttentionSaliencySpec, and "
                    "MasterAttentionSaliencyManifest schemas (master_attention_saliency / scene.attention_saliency_spec); "
                    "omni_director.tools.attention_saliency_qa (compute_first_3s_hook_score, compute_saccade_jump_norm, "
                    "compute_cognitive_clutter_index, evaluate_abcd_pillars, format_attention_saliency_token, "
                    "compile_attention_saliency_manifest, export_attention_saliency_json, export_saliency_fixation_csv, "
                    "export_abcd_hook_scorecard_csv, export_creative_attention_markdown, export_attention_saliency_bundle); "
                    "6-domain calibration via get_domain_attention_saliency_profile(); [ATTENTION_QA: ...] telemetry token "
                    "stripping; OTIO CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME coherence check; and the Creative "
                    "Attention & Visual Saliency QA HUD (#modal-attention-saliency, #btn-attention-saliency-animatic, "
                    "#attention-saliency-svg, hotkey 'F7')."
                ),
                target_modules=[
                    "omni_director/schemas.py",
                    "omni_director/tools/attention_saliency_qa.py",
                    "omni_director/presets.py",
                    "omni_director/tools/prompt_auditor.py",
                    "omni_director/tools/otio_coherence.py",
                    "omni_director/tools/archive_vault.py",
                    "omni_director/tools/html_compiler.py",
                    "omni_director/tools/html_hud_v231.py",
                    "omni_director/agents/agent.py",
                    "omni_director/agents/council.py",
                    "omni_director/tools/nle_export.py",
                    "omni_director/telemetry.py",
                    "omni_director/cli.py",
                    "omni_director/tools/__init__.py",
                    "omni_director/__init__.py",
                ],
                priority="P1",
                status="implemented",
            ),
        ]

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """ADK 2.0 Agent invocation hook."""
        bible = context.get("bible")
        bundle = context.get("bundle")
        out_dir = Path(context["output_dir"]) if context.get("output_dir") else None
        context["pm_recommendations"] = self.inspect_product(bible=bible, bundle=bundle, output_dir=out_dir)
        return context


class ProductCouncilOrchestrator(BaseAgent):
    """Orchestrates 4-persona autonomous product council audit of production bibles and bundles."""

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(
        self,
        config: Optional[DirectorConfig] = None,
        *,
        name: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        agent_name = name or "ProductCouncilOrchestrator"
        desc = kwargs.pop("description", kwargs.pop("instruction", "Autonomous Product Council Orchestrator"))
        super().__init__(name=agent_name, description=desc, **kwargs)
        self.config = config or cfg
        self.product_manager = ProductManagerAgent(config=self.config)

    def consult_product_manager(
        self,
        bible: Optional[MasterProductionBible] = None,
        bundle: Optional[ProductionBundle] = None,
        output_dir: Optional[Path] = None,
    ) -> List[ProductFeatureProposal]:
        """Consults the Senior Product Manager persona to inspect the product and recommend features."""
        return self.product_manager.inspect_product(bible=bible, bundle=bundle, output_dir=output_dir)

    def convene_council(
        self,
        bundle_or_bible: Optional[Union[ProductionBundle, MasterProductionBible, Dict[str, Any], str, Path]] = None,
        output_dir: Optional[Union[str, Path]] = None,
        auto_heal: bool = True,
        *,
        bundle: Optional[ProductionBundle] = None,
        bible: Optional[MasterProductionBible] = None,
    ) -> ProductCouncilReport:
        """Convenes the autonomous 4-persona product council and senior product manager."""
        return self.audit(
            bundle_or_bible=bundle_or_bible,
            output_dir=output_dir,
            auto_heal=auto_heal,
            bundle=bundle,
            bible=bible,
        )

    def review_production_bundle(
        self,
        bundle: ProductionBundle,
        output_dir: Optional[Union[str, Path]] = None,
        auto_heal: bool = True,
    ) -> ProductCouncilReport:
        """Audits and reviews a production bundle."""
        return self.audit(bundle=bundle, output_dir=output_dir, auto_heal=auto_heal)

    def audit(
        self,
        bundle_or_bible: Optional[Union[ProductionBundle, MasterProductionBible, Dict[str, Any], str, Path]] = None,
        output_dir: Optional[Union[str, Path]] = None,
        auto_heal: bool = True,
        *,
        bundle: Optional[ProductionBundle] = None,
        bible: Optional[MasterProductionBible] = None,
    ) -> ProductCouncilReport:
        """Executes a 100-point council audit across all 4 personas."""
        resolved_bundle: Optional[ProductionBundle] = bundle
        resolved_bible: Optional[MasterProductionBible] = bible
        resolved_out_dir: Optional[Path] = None

        target = bundle_or_bible if bundle_or_bible is not None else (bundle or bible)
        if target is None:
            raise ValueError("No target bundle or bible provided for council audit.")

        if isinstance(target, ProductionBundle):
            resolved_bundle = target
            resolved_bible = target.bible
            if target.bundle_json_path:
                resolved_out_dir = Path(target.bundle_json_path).parent
        elif isinstance(target, MasterProductionBible):
            resolved_bible = target
        elif isinstance(target, dict):
            if "bible" in target and isinstance(target["bible"], dict):
                try:
                    resolved_bundle = ProductionBundle.model_validate(target)
                    resolved_bible = resolved_bundle.bible
                except Exception:
                    resolved_bible = load_bible_from_json(target)
            else:
                resolved_bible = load_bible_from_json(target)
        elif isinstance(target, (str, Path)):
            path = Path(target)
            if path.is_file():
                resolved_out_dir = path.parent
            resolved_bible = load_bible_from_json(path)
        else:
            raise ValueError(f"Unsupported payload for council audit: {type(target)}")

        bundle = resolved_bundle
        bible = resolved_bible

        if output_dir:
            resolved_out_dir = Path(output_dir)
        elif not resolved_out_dir:
            resolved_out_dir = Path(self.config.output_dir)

        reviews: List[PersonaReviewResult] = []
        recommendations: List[str] = []

        # 1. Council FDE Review (25 pts max)
        fde_review = self._review_fde(bible=bible, bundle=bundle, output_dir=resolved_out_dir)
        reviews.append(fde_review)

        # 2. Council Agent Engineer Review (25 pts max)
        ae_review = self._review_agent_engineer(bible=bible, auto_heal=auto_heal, bundle=bundle)
        reviews.append(ae_review)

        # 3. Council Strategist Review (25 pts max)
        strat_review = self._review_strategist(bible=bible)
        reviews.append(strat_review)

        # 4. Council UX Designer Review (25 pts max)
        ux_review = self._review_ux_designer(bible=bible, bundle=bundle, output_dir=resolved_out_dir)
        reviews.append(ux_review)

        total_score = round(sum(r.score for r in reviews), 2)
        critical_count = sum(
            len([f for f in r.findings if f.severity == CouncilFindingSeverity.CRITICAL])
            for r in reviews
        )
        passed = (total_score >= 88.0 and critical_count == 0)

        for r in reviews:
            for f in r.findings:
                if f.suggested_fix and f.suggested_fix not in recommendations:
                    recommendations.append(f.suggested_fix)

        pm_proposals = self.consult_product_manager(bible=bible, bundle=bundle, output_dir=resolved_out_dir)

        report = ProductCouncilReport(
            version=__version__,
            project_title=bible.project_title if bible else "Omni Production",
            timestamp=datetime.now(timezone.utc).isoformat(),
            overall_score=total_score,
            passed=passed,
            critical_findings_count=critical_count,
            reviews=reviews,
            recommendations=recommendations,
            pm_persona_prompt=self.product_manager.persona_prompt,
            pm_recommendations=pm_proposals,
        )

        if bundle is not None:
            bundle.council_report = report

        # Write reports to output directory
        if resolved_out_dir:
            try:
                resolved_out_dir.mkdir(parents=True, exist_ok=True)
                json_path = resolved_out_dir / "council_report.json"
                json_path.write_text(json.dumps(report.model_dump(), indent=2), encoding="utf-8")
                # Also create council_audit_report.json alias
                (resolved_out_dir / "council_audit_report.json").write_text(
                    json.dumps(report.model_dump(), indent=2), encoding="utf-8"
                )
                md_path = resolved_out_dir / "council_report.md"
                md_path.write_text(self.generate_markdown_report(report), encoding="utf-8")
            except Exception as e:
                logger.warning(f"Could not persist council reports to {resolved_out_dir}: {e}")

        return report

    def evaluate_bundle(
        self,
        bundle_or_bible: Optional[Union[ProductionBundle, MasterProductionBible, Dict[str, Any], str, Path]] = None,
        output_dir: Optional[Union[str, Path]] = None,
        auto_heal: bool = True,
        *,
        bundle: Optional[ProductionBundle] = None,
        bible: Optional[MasterProductionBible] = None,
    ) -> ProductCouncilReport:
        """Alias for audit()."""
        return self.audit(
            bundle_or_bible=bundle_or_bible,
            output_dir=output_dir,
            auto_heal=auto_heal,
            bundle=bundle,
            bible=bible,
        )

    def _review_fde(
        self,
        bible: Optional[MasterProductionBible],
        bundle: Optional[ProductionBundle] = None,
        output_dir: Optional[Union[Path, str]] = None,
        bundle_dir: Optional[Union[Path, str]] = None,
        **kwargs: Any,
    ) -> PersonaReviewResult:
        """Evaluates schema integrity, output structure, and bundle artifacts."""
        findings: List[CouncilFinding] = []
        score = 25.0

        if bible is None:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.CRITICAL,
                category="schema_integrity",
                message="MasterProductionBible is missing or could not be loaded.",
                suggested_fix="Ensure valid MasterProductionBible is provided."
            ))
            return PersonaReviewResult(
                persona=CouncilPersona.COUNCIL_FDE,
                score=0.0,
                findings=findings,
                summary="Fatal: MasterProductionBible missing."
            )

        if not bible.scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.CRITICAL,
                category="scene_completeness",
                message="Bible has zero scenes defined.",
                suggested_fix="Define at least one scene in bible.scenes."
            ))
            score -= 25.0
        else:
            scene_indices = [s.scene_index for s in bible.scenes]
            expected = list(range(1, len(bible.scenes) + 1))
            if scene_indices != expected:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="scene_indexing",
                    message=f"Scene indices {scene_indices} are not 1-indexed sequential {expected}.",
                    suggested_fix="Renumber scenes sequentially starting at 1."
                ))
                score -= 3.0

        if bundle is not None:
            if not bundle.storyboard_html_path or not Path(bundle.storyboard_html_path).exists():
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="artifact_delivery",
                    message="storyboard_preview.html is missing or does not exist on disk.",
                    suggested_fix="Compile storyboard HTML before compiling bundle."
                ))
                score -= 4.0
            if not bundle.bundle_json_path or not Path(bundle.bundle_json_path).exists():
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="artifact_delivery",
                    message="production_bundle.json file path does not exist on disk.",
                    suggested_fix="Persist production_bundle.json to output directory."
                ))
                score -= 2.0

        # Active Checksum Integrity Verification & Zero-Leak Secret Scan
        eval_target = output_dir or bundle_dir
        eval_dir = Path(eval_target) if eval_target else (Path(bundle.bundle_json_path).parent if bundle and bundle.bundle_json_path else None)
        if eval_dir:
            scanned_files: List[str] = []
            secret_leak_files: List[str] = []
            for sec_fname in ("telemetry.json", "production_bundle.json"):
                sec_path = eval_dir / sec_fname
                if sec_path.is_file():
                    scanned_files.append(sec_fname)
                    try:
                        raw_txt = sec_path.read_text(encoding="utf-8")
                        if SECRET_PATTERN.search(raw_txt):
                            secret_leak_files.append(sec_fname)
                    except Exception:
                        pass
            if secret_leak_files:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="telemetry_secret_leak",
                    message=f"Secret or API credential pattern detected in exported artifact(s): {', '.join(secret_leak_files)}.",
                    suggested_fix="Sanitize all credentials via RuntimeTelemetry before writing telemetry.json or production_bundle.json.",
                ))
                score -= 10.0
            elif scanned_files:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="telemetry_secret_scan",
                    message=f"Zero-leak SECRET_PATTERN scan passed cleanly on: {', '.join(scanned_files)}.",
                    details={"scanned_files": scanned_files},
                ))

        if eval_dir and (eval_dir / "telemetry.json").is_file():
            is_valid, checksum_errors = verify_bundle_checksums(eval_dir)
            if not is_valid:
                is_standalone_export_dir = (
                    bundle is None
                    and not (eval_dir / "production_bundle.json").is_file()
                    and not (eval_dir / "storyboard_preview.html").is_file()
                )
                effective_errors = (
                    [err for err in checksum_errors if "Mandatory bundle file" not in err]
                    if is_standalone_export_dir
                    else checksum_errors
                )
                if effective_errors:
                    has_mismatch = any("Checksum mismatch" in err for err in effective_errors)
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.CRITICAL if has_mismatch else CouncilFindingSeverity.HIGH,
                        category="artifact_integrity",
                        message=f"Bundle artifact checksum verification failed ({len(effective_errors)} issue(s)): {'; '.join(effective_errors[:2])}",
                        suggested_fix="Re-run compilation to regenerate artifacts with matching SHA-256 digests."
                    ))
                    score -= 6.0 if has_mismatch else 4.0

        # Verify Optical Depth-of-Field (DoF) and Focus Puller deliverables (PM-FEAT-011)
        if eval_dir:
            dof_chart = eval_dir / "dof_chart.json"
            cue_sheet = eval_dir / "focus_puller_cue_sheet.csv"
            if dof_chart.is_file() or cue_sheet.is_file():
                dof_items = []
                if dof_chart.is_file():
                    dof_items.append("dof_chart.json")
                if cue_sheet.is_file():
                    dof_items.append("focus_puller_cue_sheet.csv")
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="optical_dof_delivery",
                    message=f"Optical Depth-of-Field (DoF) hyperfocal chart and 1st AC cue sheet verified on disk: {', '.join(dof_items)}.",
                    details={"dof_artifacts": dof_items}
                ))

            # Verify DIT 3D Cube Color Grading LUT suite deliverables (PM-FEAT-012)
            cube_lut = eval_dir / "production_look.cube"
            dit_manifest = eval_dir / "dit_cart_manifest.json"
            if cube_lut.is_file() or dit_manifest.is_file():
                lut_items = []
                if cube_lut.is_file():
                    lut_items.append("production_look.cube")
                if dit_manifest.is_file():
                    lut_items.append("dit_cart_manifest.json")
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="color_lut_delivery",
                    message=f"DIT 3D Cube Color Grading LUT suite and offload cart manifest verified on disk: {', '.join(lut_items)}.",
                    details={"lut_artifacts": lut_items}
                ))

            # Verify Spatial Audio & Binaural Soundfield deliverables (PM-FEAT-013)
            spatial_adm = eval_dir / "spatial_audio_adm.json"
            spatial_adm_alt = eval_dir / "spatial_audio_adm_manifest.json"
            ambisonic_csv = eval_dir / "ambisonic_b_format.csv"
            ambisonic_alt = eval_dir / "spatial_audio_ambisonic_channels.csv"
            if spatial_adm.is_file() or spatial_adm_alt.is_file() or ambisonic_csv.is_file() or ambisonic_alt.is_file():
                spatial_items = []
                if spatial_adm.is_file() or spatial_adm_alt.is_file():
                    spatial_items.append("spatial_audio_adm.json")
                if ambisonic_csv.is_file() or ambisonic_alt.is_file():
                    spatial_items.append("ambisonic_b_format.csv")
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="spatial_audio_delivery",
                    message=f"Spatial audio Dolby Atmos ADM manifest and HOA Ambisonics matrix verified on disk: {', '.join(spatial_items)}.",
                    details={"spatial_artifacts": spatial_items}
                ))

            # Verify Advanced Multi-Pass VFX Compositing deliverables (PM-FEAT-014)
            exr_manifest = eval_dir / "openexr_channels.json"
            exr_alt = eval_dir / "vfx_compositing_manifest.json"
            cryptomatte_json = eval_dir / "cryptomatte_manifest.json"
            nuke_script = eval_dir / "nuke_composite.nk"
            nuke_alt = eval_dir / "nuke_composite_template.nk"
            if exr_manifest.is_file() or exr_alt.is_file() or cryptomatte_json.is_file() or nuke_script.is_file() or nuke_alt.is_file():
                vfx_items = []
                if exr_manifest.is_file() or exr_alt.is_file():
                    vfx_items.append("openexr_channels.json")
                if cryptomatte_json.is_file():
                    vfx_items.append("cryptomatte_manifest.json")
                if nuke_script.is_file() or nuke_alt.is_file():
                    vfx_items.append("nuke_composite.nk")
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="vfx_compositing_delivery",
                    message=f"Multi-pass VFX OpenEXR channels, Cryptomatte manifest, and Nuke composite script verified on disk: {', '.join(vfx_items)}.",
                    details={"vfx_artifacts": vfx_items}
                ))

            # Verify HDR10 / HLG Broadcast Color Volume Metadata deliverables (PM-FEAT-015)
            hdr_candidates = [
                "hdr10_metadata.json",
                "hlg_broadcast.xml",
                "hlg_broadcast_metadata.xml",
                "resolve_hdr_rcm.xml",
                "resolve_hdr_parameters.xml",
                "hdr_master_report.json",
            ]
            hdr_items = [name for name in hdr_candidates if (eval_dir / name).is_file()]
            if hdr_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="hdr_metadata_delivery",
                    message=f"HDR10 mastering metadata JSON, HLG XML, and DaVinci Resolve HDR XML verified on disk: {', '.join(hdr_items)}.",
                    details={"hdr_artifacts": hdr_items}
                ))

            # Verify 1st AD Stripboard Production Scheduler deliverables (PM-FEAT-016)
            strip_candidates = [
                "movie_magic_schedule.xml",
                "stripboard_schedule.csv",
                "dood_matrix.csv",
                "day_out_of_days_matrix.csv",
                "stripboard_summary.json",
                "script_breakdown_sheets.json",
            ]
            stripboard_items = [name for name in strip_candidates if (eval_dir / name).is_file()]
            if stripboard_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="stripboard_schedule_delivery",
                    message=f"1st AD Movie Magic schedule XML, Stripboard CSV, DOOD matrix, and Breakdown sheets verified on disk: {', '.join(stripboard_items)}.",
                    details={"stripboard_artifacts": stripboard_items}
                ))

            # Verify Physical Film Stock Emulation deliverables (PM-FEAT-017)
            film_candidates = [
                "film_stock_shader.dctl",
                "film_stock.ale",
                "film_emulation_spec.json",
                "film_emulation_manifest.json",
            ]
            film_items = [name for name in film_candidates if (eval_dir / name).is_file()]
            if film_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="film_emulation_delivery",
                    message=f"Film stock DCTL shader, Avid ALE log, and Emulation manifest verified on disk: {', '.join(film_items)}.",
                    details={"film_artifacts": film_items}
                ))

            # Verify SMPTE 12M Clapper Slate & ASC-MHL deliverables (PM-FEAT-018)
            slate_candidates = [
                "asc_mhl_manifest.xml",
                "clapper_slate_log.csv",
                "sound_sync.ale",
                "sound_sync_ale.ale",
                "slate_manifest.json",
                "master_slate_spec.json",
            ]
            slate_items = [name for name in slate_candidates if (eval_dir / name).is_file()]
            if slate_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="clapper_slate_delivery",
                    message=f"ASC-MHL hash list XML, Clapper slate CSV, Sound sync ALE, and Slate JSON verified on disk: {', '.join(slate_items)}.",
                    details={"slate_artifacts": slate_items}
                ))

            # Verify Aerial Drone Flight Path deliverables (PM-FEAT-019)
            kml_file = eval_dir / "flight_path.kml" if (eval_dir / "flight_path.kml").is_file() else (eval_dir / "drone_flight_plan.kml")
            gpx_file = eval_dir / "flight_waypoints.gpx" if (eval_dir / "flight_waypoints.gpx").is_file() else (eval_dir / "drone_flight_track.gpx")
            drone_csv = eval_dir / "drone_flight_sheet.csv"
            drone_json = eval_dir / "drone_flight_manifest.json"
            drone_md = eval_dir / "drone_flight_sheet.md"
            if kml_file.is_file() or gpx_file.is_file() or drone_csv.is_file() or drone_json.is_file() or drone_md.is_file():
                drone_items = []
                if kml_file.is_file():
                    drone_items.append(kml_file.name)
                if gpx_file.is_file():
                    drone_items.append(gpx_file.name)
                if drone_csv.is_file():
                    drone_items.append("drone_flight_sheet.csv")
                if drone_md.is_file():
                    drone_items.append("drone_flight_sheet.md")
                if drone_json.is_file():
                    drone_items.append("drone_flight_manifest.json")
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="drone_flight_delivery",
                    message=f"Drone flight path KML, GPX track, Flight sheet CSV/MD, and Flight manifest JSON verified on disk: {', '.join(drone_items)}.",
                    details={"drone_artifacts": drone_items}
                ))

            # Verify AICP Commercial Production Bid deliverables (PM-FEAT-020)
            aicp_csv = eval_dir / "aicp_bid_sheet.csv" if (eval_dir / "aicp_bid_sheet.csv").is_file() else (eval_dir / "aicp_budget_bid.csv")
            aicp_json = eval_dir / "aicp_bid_manifest.json" if (eval_dir / "aicp_bid_manifest.json").is_file() else (eval_dir / "aicp_budget_manifest.json")
            aicp_md = eval_dir / "production_budget_topsheet.md" if (eval_dir / "production_budget_topsheet.md").is_file() else (eval_dir / "aicp_budget_summary.md")
            if aicp_csv.is_file() or aicp_json.is_file() or aicp_md.is_file():
                aicp_items = []
                if aicp_csv.is_file():
                    aicp_items.append(aicp_csv.name)
                if aicp_json.is_file():
                    aicp_items.append(aicp_json.name)
                if aicp_md.is_file():
                    aicp_items.append(aicp_md.name)
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="aicp_budget_delivery",
                    message=f"AICP commercial bid sheet CSV, Bid manifest JSON, and Production budget topsheet Markdown verified on disk: {', '.join(aicp_items)}.",
                    details={"aicp_artifacts": aicp_items}
                ))

            # Verify Multi-Aspect Reframe & Cutdown Delivery deliverables (PM-FEAT-021)
            reframe_candidates = [
                "reframe_crop_matrix.csv",
                "cutdown_15s.edl",
                "cutdown_06s.edl",
                "reframe_9x16.fcpxml",
                "delivery_reframe_manifest.json",
            ]
            reframe_items = [name for name in reframe_candidates if (eval_dir / name).is_file()]
            if reframe_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="reframe_delivery",
                    message=f"Multi-aspect reframe crop matrix, cutdown EDLs, 9:16 FCPXML, and Reframe manifest verified on disk: {', '.join(reframe_items)}.",
                    details={"reframe_artifacts": reframe_items},
                ))

            # Verify Broadcast Technical QC & Rights Clearance deliverables (PM-FEAT-022)
            qc_candidates = [
                "broadcast_qc_certificate.md",
                "rights_clearance_matrix.csv",
                "broadcast_qc_manifest.json",
            ]
            qc_items = [name for name in qc_candidates if (eval_dir / name).is_file()]
            if qc_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="broadcast_qc_delivery",
                    message=f"Broadcast QC certificate, Rights clearance matrix CSV, and Broadcast QC manifest JSON verified on disk: {', '.join(qc_items)}.",
                    details={"qc_artifacts": qc_items},
                ))

            # Verify Inter-Scene Editorial Continuity & Overhead Blocking Floorplan deliverables (PM-FEAT-023)
            continuity_candidates = [
                "continuity_log.csv",
                "blocking_floorplan.svg",
                "continuity_manifest.json",
            ]
            continuity_items = [name for name in continuity_candidates if (eval_dir / name).is_file()]
            if continuity_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="continuity_blocking_delivery",
                    message=f"Inter-scene continuity log CSV, 180-degree blocking floorplan SVG, and Continuity manifest JSON verified on disk: {', '.join(continuity_items)}.",
                    details={"continuity_artifacts": continuity_items},
                ))

            # Verify Client Review, Frame-Accurate Markers & Sign-Off deliverables (PM-FEAT-024)
            review_candidates = [
                "review_markers.edl",
                "review_markers.fcpxml",
                "review_notes_frameio.json",
                "review_notes.csv",
                "client_signoff_report.md",
            ]
            review_items = [name for name in review_candidates if (eval_dir / name).is_file()]
            if review_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="client_review_delivery",
                    message=f"Client review Resolve EDL, FCPXML markers, Frame.io JSON, Review notes CSV, and Sign-off report verified on disk: {', '.join(review_items)}.",
                    details={"review_artifacts": review_items},
                ))

            # Verify C2PA Content Credentials & Likeness Provenance deliverables (PM-FEAT-025)
            c2pa_candidates = [
                "c2pa_manifest.json",
                "ai_disclosure_certificate.md",
                "likeness_consent_ledger.csv",
            ]
            c2pa_items = [name for name in c2pa_candidates if (eval_dir / name).is_file()]
            if c2pa_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="c2pa_provenance_delivery",
                    message=f"C2PA Content Credentials manifest JSON, AI disclosure certificate MD, and Likeness consent ledger CSV verified on disk: {', '.join(c2pa_items)}.",
                    details={"c2pa_artifacts": c2pa_items},
                ))

            # Verify On-Set Safety Risk & JSA deliverables (PM-FEAT-026)
            safety_candidates = [
                "safety_bulletin.md",
                "safety_jsa_matrix.csv",
                "safety_risk_manifest.json",
            ]
            safety_items = [name for name in safety_candidates if (eval_dir / name).is_file()]
            if safety_items:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="safety_risk_delivery",
                    message=f"On-set safety bulletin MD, Safety JSA matrix CSV, and Safety risk manifest JSON verified on disk: {', '.join(safety_items)}.",
                    details={"safety_artifacts": safety_items},
                ))

            has_full_nle_exports = (
                (eval_dir / "timeline.edl").is_file()
                and (eval_dir / "sequence.fcpxml").is_file()
            )

            # Verify Multi-Territory Localization, ADR Dubbing & IMSC1 TTML deliverables (PM-FEAT-027)
            loc_candidates = [
                "localization_manifest.json",
                "adr_cue_sheet.csv",
                "subtitles_localized.ttml",
            ]
            loc_items = [name for name in loc_candidates if (eval_dir / name).is_file()]
            if loc_items:
                missing_loc = [name for name in loc_candidates if name not in loc_items]
                if missing_loc and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="localization_adr_delivery",
                        message=(
                            f"Partial localization ADR deliverables on disk ({', '.join(loc_items)}); "
                            f"missing: {', '.join(missing_loc)}."
                        ),
                        suggested_fix="Run export_localization_bundle() or export_all_nle_artifacts() to export all PM-FEAT-027 artifacts.",
                        details={"localization_artifacts": loc_items, "missing_artifacts": missing_loc},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="localization_adr_delivery",
                        message=f"Localization manifest JSON, ADR cue sheet CSV, and IMSC1 TTML verified on disk: {', '.join(loc_items)}.",
                        details={"localization_artifacts": loc_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="localization_adr_delivery",
                    message="NLE exports present on disk without PM-FEAT-027 localization deliverables (localization_manifest.json, adr_cue_sheet.csv, subtitles_localized.ttml).",
                    suggested_fix="Run export_localization_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": loc_candidates},
                ))
                score -= 1.0

            # Verify Editorial Spotting & Split-Edit EDL deliverables (PM-FEAT-028)
            spotting_candidates = [
                "spotting_manifest.json",
                "spotting_cue_sheet.csv",
                "spotting_sheet.md",
                "timeline_split_edits.edl",
            ]
            spotting_items = [name for name in spotting_candidates if (eval_dir / name).is_file()]
            if spotting_items:
                missing_spot = [name for name in spotting_candidates if name not in spotting_items]
                if missing_spot and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="spotting_delivery",
                        message=(
                            f"Partial editorial spotting deliverables on disk ({', '.join(spotting_items)}); "
                            f"missing: {', '.join(missing_spot)}."
                        ),
                        suggested_fix="Run export_spotting_bundle() or export_all_nle_artifacts() to export all PM-FEAT-028 artifacts.",
                        details={"spotting_artifacts": spotting_items, "missing_artifacts": missing_spot},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="spotting_delivery",
                        message=f"Editorial spotting manifest JSON, cue sheet CSV, spotting sheet MD, and split-edit EDL verified on disk: {', '.join(spotting_items)}.",
                        details={"spotting_artifacts": spotting_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="spotting_delivery",
                    message="NLE exports present on disk without PM-FEAT-028 spotting deliverables (spotting_manifest.json, spotting_cue_sheet.csv, spotting_sheet.md, timeline_split_edits.edl).",
                    suggested_fix="Run export_spotting_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": spotting_candidates},
                ))
                score -= 1.0

            # Verify Stereoscopic 3D deliverables (PM-FEAT-029)
            s3d_candidates = [
                "s3d_parallax_log.csv",
                "spatial_video_manifest.json",
            ]
            s3d_items = [name for name in s3d_candidates if (eval_dir / name).is_file()]
            if s3d_items:
                missing_s3d = [name for name in s3d_candidates if name not in s3d_items]
                if missing_s3d and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="s3d_delivery",
                        message=(
                            f"Partial S3D deliverables on disk ({', '.join(s3d_items)}); "
                            f"missing: {', '.join(missing_s3d)}."
                        ),
                        suggested_fix="Run export_s3d_bundle() or export_all_nle_artifacts() to export all PM-FEAT-029 artifacts.",
                        details={"s3d_artifacts": s3d_items, "missing_artifacts": missing_s3d},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="s3d_delivery",
                        message=f"S3D parallax log and spatial manifest JSON verified on disk: {', '.join(s3d_items)}.",
                        details={"s3d_artifacts": s3d_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="s3d_delivery",
                    message="NLE exports present on disk without PM-FEAT-029 S3D deliverables (s3d_parallax_log.csv, spatial_video_manifest.json).",
                    suggested_fix="Run export_s3d_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": s3d_candidates},
                ))
                score -= 1.0

            # Verify Accessibility AD deliverables (PM-FEAT-030)
            ad_candidates = [
                "subtitles_ad.vtt",
                "ad_script_cue_sheet.csv",
                "accessibility_ad_manifest.json",
            ]
            ad_items = [name for name in ad_candidates if (eval_dir / name).is_file()]
            if ad_items:
                missing_ad = [name for name in ad_candidates if name not in ad_items]
                if missing_ad and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="accessibility_ad_delivery",
                        message=(
                            f"Partial Accessibility AD deliverables on disk ({', '.join(ad_items)}); "
                            f"missing: {', '.join(missing_ad)}."
                        ),
                        suggested_fix="Run export_accessibility_bundle() or export_all_nle_artifacts() to export all PM-FEAT-030 artifacts.",
                        details={"ad_artifacts": ad_items, "missing_artifacts": missing_ad},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="accessibility_ad_delivery",
                        message=f"Accessibility AD manifest JSON, cue sheet CSV, and VTT verified on disk: {', '.join(ad_items)}.",
                        details={"ad_artifacts": ad_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="accessibility_ad_delivery",
                    message="NLE exports present on disk without PM-FEAT-030 Accessibility AD deliverables (subtitles_ad.vtt, ad_script_cue_sheet.csv, accessibility_ad_manifest.json).",
                    suggested_fix="Run export_accessibility_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": ad_candidates},
                ))
                score -= 1.0

            # Verify Wardrobe, Prop & Art Dept deliverables (PM-FEAT-031)
            wardrobe_candidates = [
                "wardrobe_prop_bible.json",
                "prop_continuity_matrix.csv",
                "art_dept_pull_list.md",
            ]
            wardrobe_items = [name for name in wardrobe_candidates if (eval_dir / name).is_file()]
            if wardrobe_items:
                missing_wardrobe = [name for name in wardrobe_candidates if name not in wardrobe_items]
                if missing_wardrobe and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="wardrobe_prop_delivery",
                        message=(
                            f"Partial Wardrobe & Prop deliverables on disk ({', '.join(wardrobe_items)}); "
                            f"missing: {', '.join(missing_wardrobe)}."
                        ),
                        suggested_fix="Run export_wardrobe_prop_bundle() or export_all_nle_artifacts() to export all PM-FEAT-031 artifacts.",
                        details={"wardrobe_artifacts": wardrobe_items, "missing_artifacts": missing_wardrobe},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="wardrobe_prop_delivery",
                        message=f"Wardrobe/Prop Bible JSON, continuity matrix CSV, and pull list MD verified on disk: {', '.join(wardrobe_items)}.",
                        details={"wardrobe_artifacts": wardrobe_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="wardrobe_prop_delivery",
                    message="NLE exports present on disk without PM-FEAT-031 Art Dept deliverables (wardrobe_prop_bible.json, prop_continuity_matrix.csv, art_dept_pull_list.md).",
                    suggested_fix="Run export_wardrobe_prop_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": wardrobe_candidates},
                ))
                score -= 1.0

            # Verify Render Economics & Compute Ledger deliverables (PM-FEAT-032)
            econ_candidates = [
                "render_economics_manifest.json",
                "take_variant_ledger.csv",
                "ai_compute_estimate.md",
            ]
            econ_items = [name for name in econ_candidates if (eval_dir / name).is_file()]
            if econ_items:
                missing_econ = [name for name in econ_candidates if name not in econ_items]
                if missing_econ and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="render_economics_delivery",
                        message=(
                            f"Partial Render Economics deliverables on disk ({', '.join(econ_items)}); "
                            f"missing: {', '.join(missing_econ)}."
                        ),
                        suggested_fix="Run export_render_economics_bundle() or export_all_nle_artifacts() to export all PM-FEAT-032 artifacts.",
                        details={"economics_artifacts": econ_items, "missing_artifacts": missing_econ},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="render_economics_delivery",
                        message=f"Render Economics manifest JSON, take variant ledger CSV, and compute estimate MD verified on disk: {', '.join(econ_items)}.",
                        details={"economics_artifacts": econ_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="render_economics_delivery",
                    message="NLE exports present on disk without PM-FEAT-032 Render Economics deliverables (render_economics_manifest.json, take_variant_ledger.csv, ai_compute_estimate.md).",
                    suggested_fix="Run export_render_economics_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": econ_candidates},
                ))
                score -= 1.0

            # Verify Motion Graphics, MOGRT Supers & Brand End-Card deliverables (PM-FEAT-033)
            gfx_candidates = [
                "motion_graphics_mogrt.json",
                "broadcast_supers.ass",
                "brand_endcard_spec.md",
            ]
            gfx_items = [name for name in gfx_candidates if (eval_dir / name).is_file()]
            if gfx_items:
                missing_gfx = [name for name in gfx_candidates if name not in gfx_items]
                mogrt_valid = True
                mogrt_err = ""
                if (eval_dir / "motion_graphics_mogrt.json").is_file():
                    try:
                        mogrt_payload = json.loads((eval_dir / "motion_graphics_mogrt.json").read_text(encoding="utf-8"))
                        if not isinstance(mogrt_payload, dict) or "cues" not in mogrt_payload:
                            mogrt_valid = False
                            mogrt_err = "motion_graphics_mogrt.json missing 'cues' array."
                    except Exception as exc:
                        mogrt_valid = False
                        mogrt_err = f"Invalid JSON in motion_graphics_mogrt.json: {exc}"
                if not mogrt_valid:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="motion_graphics_delivery",
                        message=mogrt_err,
                        suggested_fix="Regenerate motion_graphics_mogrt.json via export_motion_graphics_bundle().",
                    ))
                    score -= 2.0
                elif missing_gfx and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="motion_graphics_delivery",
                        message=(
                            f"Partial Motion Graphics deliverables on disk ({', '.join(gfx_items)}); "
                            f"missing: {', '.join(missing_gfx)}."
                        ),
                        suggested_fix="Run export_motion_graphics_bundle() or export_all_nle_artifacts() to export all PM-FEAT-033 artifacts.",
                        details={"motion_graphics_artifacts": gfx_items, "missing_artifacts": missing_gfx},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="motion_graphics_delivery",
                        message=f"Motion Graphics MOGRT JSON, ASS supers, and Brand End-Card MD verified on disk: {', '.join(gfx_items)}.",
                        details={"motion_graphics_artifacts": gfx_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="motion_graphics_delivery",
                    message="NLE exports present on disk without PM-FEAT-033 Motion Graphics deliverables (motion_graphics_mogrt.json, broadcast_supers.ass, brand_endcard_spec.md).",
                    suggested_fix="Run export_motion_graphics_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": gfx_candidates},
                ))
                score -= 1.0

            # Verify OpenTimelineIO (.otio) & Cross-Dept Coherence deliverables (PM-FEAT-034)
            otio_candidates = [
                "production_timeline.otio",
                "coherence_matrix.json",
                "coherence_readiness_report.md",
            ]
            otio_items = [name for name in otio_candidates if (eval_dir / name).is_file()]
            if otio_items:
                missing_otio = [name for name in otio_candidates if name not in otio_items]
                otio_invalid_reasons: List[str] = []
                if (eval_dir / "production_timeline.otio").is_file():
                    try:
                        otio_doc = json.loads((eval_dir / "production_timeline.otio").read_text(encoding="utf-8"))
                        otio_tracks = ((otio_doc.get("tracks") or {}).get("children") or []) if isinstance(otio_doc, dict) else []
                        if not isinstance(otio_doc, dict) or otio_doc.get("OTIO_SCHEMA") != "Timeline.1" or len(otio_tracks) != 7:
                            otio_invalid_reasons.append(
                                f"production_timeline.otio invalid schema/tracks (OTIO_SCHEMA={otio_doc.get('OTIO_SCHEMA') if isinstance(otio_doc, dict) else None}, tracks={len(otio_tracks)})."
                            )
                    except Exception as exc:
                        otio_invalid_reasons.append(f"Invalid JSON in production_timeline.otio: {exc}")
                if (eval_dir / "coherence_matrix.json").is_file():
                    try:
                        coh_doc = json.loads((eval_dir / "coherence_matrix.json").read_text(encoding="utf-8"))
                        sha_val = str(coh_doc.get("otio_sha256", "") or "") if isinstance(coh_doc, dict) else ""
                        if not isinstance(coh_doc, dict) or coh_doc.get("schema_version") != "OTIO_0.16_COMPAT" or not re.fullmatch(r"[0-9a-f]{64}", sha_val.lower()):
                            otio_invalid_reasons.append("coherence_matrix.json failed OTIO_0.16_COMPAT / otio_sha256 check.")
                    except Exception as exc:
                        otio_invalid_reasons.append(f"Invalid JSON in coherence_matrix.json: {exc}")
                if otio_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="otio_coherence_delivery",
                        message=" ".join(otio_invalid_reasons),
                        suggested_fix="Regenerate OTIO coherence deliverables via export_otio_coherence_bundle().",
                    ))
                    score -= 2.0
                elif missing_otio and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="otio_coherence_delivery",
                        message=(
                            f"Partial OpenTimelineIO Coherence deliverables on disk ({', '.join(otio_items)}); "
                            f"missing: {', '.join(missing_otio)}."
                        ),
                        suggested_fix="Run export_otio_coherence_bundle() or export_all_nle_artifacts() to export all PM-FEAT-034 artifacts.",
                        details={"otio_artifacts": otio_items, "missing_artifacts": missing_otio},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="otio_coherence_delivery",
                        message=f"OpenTimelineIO 7-track .otio, coherence matrix JSON, and readiness report MD verified on disk: {', '.join(otio_items)}.",
                        details={"otio_artifacts": otio_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="otio_coherence_delivery",
                    message="NLE exports present on disk without PM-FEAT-034 OTIO Coherence deliverables (production_timeline.otio, coherence_matrix.json, coherence_readiness_report.md).",
                    suggested_fix="Run export_otio_coherence_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": otio_candidates},
                ))
                score -= 1.0

            # Verify Live-Render Job Orchestrator & Multi-Take QA deliverables (PM-FEAT-035)
            rj_candidates = [
                "render_job_manifest.json",
                "take_qa_scorecard.csv",
                "rough_cut_assembly.sh",
            ]
            rj_items = [name for name in rj_candidates if (eval_dir / name).is_file()]
            if rj_items:
                missing_rj = [name for name in rj_candidates if name not in rj_items]
                rj_invalid_reasons: List[str] = []
                if (eval_dir / "render_job_manifest.json").is_file():
                    try:
                        rj_doc = json.loads((eval_dir / "render_job_manifest.json").read_text(encoding="utf-8"))
                        if not isinstance(rj_doc, dict) or not isinstance(rj_doc.get("jobs"), list):
                            rj_invalid_reasons.append("render_job_manifest.json missing 'jobs' list.")
                        else:
                            for job in rj_doc.get("jobs", []):
                                m_id = str((job or {}).get("model_id", "") or "")
                                try:
                                    validate_model_identifier(m_id, "render_job_manifest.jobs.model_id")
                                except Exception:
                                    rj_invalid_reasons.append(f"Unapproved model_id {m_id!r} in render_job_manifest.json.")
                                    break
                    except Exception as exc:
                        rj_invalid_reasons.append(f"Invalid JSON in render_job_manifest.json: {exc}")
                if rj_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="render_job_delivery",
                        message=" ".join(rj_invalid_reasons),
                        suggested_fix="Regenerate render job deliverables via export_render_jobs_bundle().",
                    ))
                    score -= 2.0
                elif missing_rj and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="render_job_delivery",
                        message=(
                            f"Partial Live-Render Job deliverables on disk ({', '.join(rj_items)}); "
                            f"missing: {', '.join(missing_rj)}."
                        ),
                        suggested_fix="Run export_render_jobs_bundle() or export_all_nle_artifacts() to export all PM-FEAT-035 artifacts.",
                        details={"render_job_artifacts": rj_items, "missing_artifacts": missing_rj},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="render_job_delivery",
                        message=f"Live-Render Job manifest JSON, Take QA CSV, and Rough-Cut Assembly script verified on disk: {', '.join(rj_items)}.",
                        details={"render_job_artifacts": rj_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="render_job_delivery",
                    message="NLE exports present on disk without PM-FEAT-035 Render Job deliverables (render_job_manifest.json, take_qa_scorecard.csv, rough_cut_assembly.sh).",
                    suggested_fix="Run export_render_jobs_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": rj_candidates},
                ))
                score -= 1.0

            # Verify Executive Director's Treatment & Pitch Lookbook deliverables (PM-FEAT-036)
            pt_candidates = [
                "director_treatment_lookbook.html",
                "director_treatment_brief.md",
                "pitch_treatment_manifest.json",
            ]
            pt_items = [name for name in pt_candidates if (eval_dir / name).is_file()]
            if pt_items:
                missing_pt = [name for name in pt_candidates if name not in pt_items]
                pt_invalid_reasons: List[str] = []
                if (eval_dir / "pitch_treatment_manifest.json").is_file():
                    try:
                        pt_doc = json.loads((eval_dir / "pitch_treatment_manifest.json").read_text(encoding="utf-8"))
                        if not isinstance(pt_doc, dict) or not pt_doc.get("treatment_id") or not isinstance(pt_doc.get("slides"), list):
                            pt_invalid_reasons.append("pitch_treatment_manifest.json missing 'treatment_id' or 'slides' list.")
                    except Exception as exc:
                        pt_invalid_reasons.append(f"Invalid JSON in pitch_treatment_manifest.json: {exc}")
                if (eval_dir / "director_treatment_lookbook.html").is_file():
                    try:
                        lookbook_html = (eval_dir / "director_treatment_lookbook.html").read_text(encoding="utf-8")
                        if "@media print" not in lookbook_html:
                            pt_invalid_reasons.append("director_treatment_lookbook.html missing @media print styling.")
                    except Exception as exc:
                        pt_invalid_reasons.append(f"Failed reading director_treatment_lookbook.html: {exc}")
                if pt_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="pitch_treatment_delivery",
                        message=" ".join(pt_invalid_reasons),
                        suggested_fix="Regenerate pitch treatment deliverables via export_pitch_treatment_bundle().",
                    ))
                    score -= 2.0
                elif missing_pt and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="pitch_treatment_delivery",
                        message=(
                            f"Partial Pitch Treatment deliverables on disk ({', '.join(pt_items)}); "
                            f"missing: {', '.join(missing_pt)}."
                        ),
                        suggested_fix="Run export_pitch_treatment_bundle() or export_all_nle_artifacts() to export all PM-FEAT-036 artifacts.",
                        details={"pitch_treatment_artifacts": pt_items, "missing_artifacts": missing_pt},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="pitch_treatment_delivery",
                        message=f"Director's Treatment Lookbook HTML, Brief MD, and Manifest JSON verified on disk: {', '.join(pt_items)}.",
                        details={"pitch_treatment_artifacts": pt_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="pitch_treatment_delivery",
                    message="NLE exports present on disk without PM-FEAT-036 Pitch Treatment deliverables (director_treatment_lookbook.html, director_treatment_brief.md, pitch_treatment_manifest.json).",
                    suggested_fix="Run export_pitch_treatment_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": pt_candidates},
                ))
                score -= 1.0

            # Verify SMPTE ST 2067 IMF & DCI Theatrical DCP deliverables (PM-FEAT-037)
            imf_candidates = [
                "ASSETMAP.xml",
                "PKL.xml",
                "CPL_master.xml",
                "imf_dcp_manifest.json",
                "dcp_cpl_spec.md",
            ]
            imf_items = [name for name in imf_candidates if (eval_dir / name).is_file()]
            if imf_items:
                missing_imf = [name for name in imf_candidates if name not in imf_items]
                imf_invalid_reasons: List[str] = []
                for xml_name in ("ASSETMAP.xml", "PKL.xml", "CPL_master.xml"):
                    xml_path = eval_dir / xml_name
                    if xml_path.is_file():
                        try:
                            ET.fromstring(xml_path.read_text(encoding="utf-8"))
                        except Exception as exc:
                            imf_invalid_reasons.append(f"Invalid XML in {xml_name}: {exc}")
                if (eval_dir / "imf_dcp_manifest.json").is_file():
                    try:
                        imf_doc = json.loads((eval_dir / "imf_dcp_manifest.json").read_text(encoding="utf-8"))
                        if (
                            not isinstance(imf_doc, dict)
                            or not imf_doc.get("package_id")
                            or not isinstance(imf_doc.get("assets"), list)
                        ):
                            imf_invalid_reasons.append("imf_dcp_manifest.json missing 'package_id' or 'assets' list.")
                        else:
                            for asset in imf_doc.get("assets", []):
                                dig = str((asset or {}).get("sha256_digest", "") or "")
                                if not re.fullmatch(r"[0-9a-fA-F]{64}", dig):
                                    imf_invalid_reasons.append(
                                        f"imf_dcp_manifest.json asset {asset.get('asset_uuid', '')!r} lacks 64-char SHA-256 digest."
                                    )
                                    break
                    except Exception as exc:
                        imf_invalid_reasons.append(f"Invalid JSON in imf_dcp_manifest.json: {exc}")
                if imf_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="imf_dcp_delivery",
                        message=" ".join(imf_invalid_reasons),
                        suggested_fix="Regenerate IMF/DCP deliverables via export_imf_dcp_bundle().",
                    ))
                    score -= 2.0
                elif missing_imf and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="imf_dcp_delivery",
                        message=(
                            f"Partial IMF/DCP deliverables on disk ({', '.join(imf_items)}); "
                            f"missing: {', '.join(missing_imf)}."
                        ),
                        suggested_fix="Run export_imf_dcp_bundle() or export_all_nle_artifacts() to export all PM-FEAT-037 artifacts.",
                        details={"imf_dcp_artifacts": imf_items, "missing_artifacts": missing_imf},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="imf_dcp_delivery",
                        message=f"SMPTE IMF XML (ASSETMAP, PKL, CPL_master) & DCI DCP deliverables verified on disk: {', '.join(imf_items)}.",
                        details={"imf_dcp_artifacts": imf_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="imf_dcp_delivery",
                    message="NLE exports present on disk without PM-FEAT-037 IMF/DCP deliverables (ASSETMAP.xml, PKL.xml, CPL_master.xml, imf_dcp_manifest.json, dcp_cpl_spec.md).",
                    suggested_fix="Run export_imf_dcp_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": imf_candidates},
                ))
                score -= 1.0

            # Verify Voice Casting, Viseme Lip-Sync & Sidechain Ducking deliverables (PM-FEAT-038)
            vd_candidates = [
                "voice_casting_script.json",
                "stem_ducking_automation.csv",
                "adr_viseme_timing.md",
            ]
            vd_items = [name for name in vd_candidates if (eval_dir / name).is_file()]
            if vd_items:
                missing_vd = [name for name in vd_candidates if name not in vd_items]
                vd_invalid_reasons: List[str] = []
                if (eval_dir / "voice_casting_script.json").is_file():
                    try:
                        vd_doc = json.loads((eval_dir / "voice_casting_script.json").read_text(encoding="utf-8"))
                        if not isinstance(vd_doc, dict) or not vd_doc.get("casting_roster"):
                            vd_invalid_reasons.append("voice_casting_script.json missing non-empty 'casting_roster'.")
                    except Exception as exc:
                        vd_invalid_reasons.append(f"Invalid JSON in voice_casting_script.json: {exc}")
                if (eval_dir / "stem_ducking_automation.csv").is_file():
                    try:
                        csv_lines = (eval_dir / "stem_ducking_automation.csv").read_text(encoding="utf-8").strip().splitlines()
                        if not csv_lines or "attenuation_db" not in csv_lines[0]:
                            vd_invalid_reasons.append("stem_ducking_automation.csv missing canonical sidechain ducking header.")
                    except Exception as exc:
                        vd_invalid_reasons.append(f"Failed reading stem_ducking_automation.csv: {exc}")
                if vd_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="voice_ducking_delivery",
                        message=" ".join(vd_invalid_reasons),
                        suggested_fix="Regenerate Voice Casting & Ducking deliverables via export_voice_ducking_bundle().",
                    ))
                    score -= 2.0
                elif missing_vd and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="voice_ducking_delivery",
                        message=(
                            f"Partial Voice Casting & Ducking deliverables on disk ({', '.join(vd_items)}); "
                            f"missing: {', '.join(missing_vd)}."
                        ),
                        suggested_fix="Run export_voice_ducking_bundle() or export_all_nle_artifacts() to export all PM-FEAT-038 artifacts.",
                        details={"voice_ducking_artifacts": vd_items, "missing_artifacts": missing_vd},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="voice_ducking_delivery",
                        message=f"Voice Casting JSON, Stem Ducking CSV, and ADR/Viseme MD deliverables verified on disk: {', '.join(vd_items)}.",
                        details={"voice_ducking_artifacts": vd_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="voice_ducking_delivery",
                    message="NLE exports present on disk without PM-FEAT-038 Voice Casting & Ducking deliverables (voice_casting_script.json, stem_ducking_automation.csv, adr_viseme_timing.md).",
                    suggested_fix="Run export_voice_ducking_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": vd_candidates},
                ))
                score -= 1.0

            # Verify Colorist Finishing Scopes & Shot-Match Continuity deliverables (PM-FEAT-039)
            cs_candidates = [
                "color_continuity_scopes.json",
                "shot_match_cdl_deltas.csv",
                "finishing_scopes_qc.md",
            ]
            cs_items = [name for name in cs_candidates if (eval_dir / name).is_file()]
            if cs_items:
                missing_cs = [name for name in cs_candidates if name not in cs_items]
                cs_invalid_reasons: List[str] = []
                if (eval_dir / "color_continuity_scopes.json").is_file():
                    try:
                        cs_doc = json.loads((eval_dir / "color_continuity_scopes.json").read_text(encoding="utf-8"))
                        if (
                            not isinstance(cs_doc, dict)
                            or not cs_doc.get("manifest_id")
                            or not isinstance(cs_doc.get("scene_scopes"), list)
                            or not cs_doc.get("scene_scopes")
                        ):
                            cs_invalid_reasons.append("color_continuity_scopes.json missing 'manifest_id' or non-empty 'scene_scopes'.")
                    except Exception as exc:
                        cs_invalid_reasons.append(f"Invalid JSON in color_continuity_scopes.json: {exc}")
                if (eval_dir / "shot_match_cdl_deltas.csv").is_file():
                    try:
                        csv_lines = (eval_dir / "shot_match_cdl_deltas.csv").read_text(encoding="utf-8").strip().splitlines()
                        if not csv_lines or "delta_e_2000" not in csv_lines[0] or "cdl_offset_r" not in csv_lines[0]:
                            cs_invalid_reasons.append("shot_match_cdl_deltas.csv missing canonical CIEDE2000/CDL header.")
                    except Exception as exc:
                        cs_invalid_reasons.append(f"Failed reading shot_match_cdl_deltas.csv: {exc}")
                if cs_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="color_scopes_delivery",
                        message=" ".join(cs_invalid_reasons),
                        suggested_fix="Regenerate Color Scopes deliverables via export_color_scopes_bundle().",
                    ))
                    score -= 2.0
                elif missing_cs and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="color_scopes_delivery",
                        message=(
                            f"Partial Color Scopes deliverables on disk ({', '.join(cs_items)}); "
                            f"missing: {', '.join(missing_cs)}."
                        ),
                        suggested_fix="Run export_color_scopes_bundle() or export_all_nle_artifacts() to export all PM-FEAT-039 artifacts.",
                        details={"color_scopes_artifacts": cs_items, "missing_artifacts": missing_cs},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="color_scopes_delivery",
                        message=f"Color Scopes JSON, Shot-Match CDL CSV, and Finishing QC MD deliverables verified on disk: {', '.join(cs_items)}.",
                        details={"color_scopes_artifacts": cs_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="color_scopes_delivery",
                    message="NLE exports present on disk without PM-FEAT-039 Color Scopes deliverables (color_continuity_scopes.json, shot_match_cdl_deltas.csv, finishing_scopes_qc.md).",
                    suggested_fix="Run export_color_scopes_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": cs_candidates},
                ))
                score -= 1.0

            # Verify RFC 8493 BagIt Production Archive Vault deliverables (PM-FEAT-040)
            av_candidates = [
                "archive_vault_manifest.json",
                "bagit.txt",
                "bag-info.txt",
                "manifest-sha256.txt",
                "agency_delivery_readme.md",
            ]
            av_items = [name for name in av_candidates if (eval_dir / name).is_file()]
            if av_items:
                missing_av = [name for name in av_candidates if name not in av_items]
                av_invalid_reasons: List[str] = []
                if (eval_dir / "archive_vault_manifest.json").is_file():
                    try:
                        av_doc = json.loads((eval_dir / "archive_vault_manifest.json").read_text(encoding="utf-8"))
                        oxum_doc = str((av_doc or {}).get("payload_oxum", "") or "")
                        if (
                            not isinstance(av_doc, dict)
                            or not av_doc.get("bag_id")
                            or "." not in oxum_doc
                            or not isinstance(av_doc.get("entries"), list)
                            or not av_doc.get("entries")
                        ):
                            av_invalid_reasons.append("archive_vault_manifest.json missing 'bag_id', valid 'payload_oxum', or non-empty 'entries'.")
                    except Exception as exc:
                        av_invalid_reasons.append(f"Invalid JSON in archive_vault_manifest.json: {exc}")
                if (eval_dir / "bagit.txt").is_file():
                    try:
                        bagit_txt = (eval_dir / "bagit.txt").read_text(encoding="utf-8")
                        for req_hdr in ("BagIt-Version:", "Tag-File-Character-Encoding:"):
                            if req_hdr not in bagit_txt:
                                av_invalid_reasons.append(f"bagit.txt missing '{req_hdr}' RFC 8493 declaration.")
                                break
                    except Exception as exc:
                        av_invalid_reasons.append(f"Failed reading bagit.txt: {exc}")
                if (eval_dir / "bag-info.txt").is_file():
                    try:
                        bag_txt = (eval_dir / "bag-info.txt").read_text(encoding="utf-8")
                        for req_hdr in ("BagIt-Version:", "Payload-Oxum:", "Retention-Tier:"):
                            if req_hdr not in bag_txt:
                                av_invalid_reasons.append(f"bag-info.txt missing '{req_hdr}' RFC 8493 tag.")
                                break
                    except Exception as exc:
                        av_invalid_reasons.append(f"Failed reading bag-info.txt: {exc}")
                if (eval_dir / "manifest-sha256.txt").is_file():
                    try:
                        sha_lines = [
                            ln.strip()
                            for ln in (eval_dir / "manifest-sha256.txt").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if not sha_lines:
                            av_invalid_reasons.append("manifest-sha256.txt is empty.")
                        elif not all(re.match(r"^[0-9a-fA-F]{64}\s+data/", ln) for ln in sha_lines):
                            av_invalid_reasons.append("manifest-sha256.txt contains malformed RFC 8493 SHA-256 payload line.")
                    except Exception as exc:
                        av_invalid_reasons.append(f"Failed reading manifest-sha256.txt: {exc}")
                if av_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="archive_vault_delivery",
                        message=" ".join(av_invalid_reasons),
                        suggested_fix="Regenerate RFC 8493 BagIt Archive Vault deliverables via export_archive_vault_bundle().",
                    ))
                    score -= 2.0
                elif missing_av and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="archive_vault_delivery",
                        message=(
                            f"Partial Archive Vault deliverables on disk ({', '.join(av_items)}); "
                            f"missing: {', '.join(missing_av)}."
                        ),
                        suggested_fix="Run export_archive_vault_bundle() or export_all_nle_artifacts() to export all PM-FEAT-040 artifacts.",
                        details={"archive_vault_artifacts": av_items, "missing_artifacts": missing_av},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="archive_vault_delivery",
                        message=f"RFC 8493 BagIt Archive Vault deliverables (bagit.txt, bag-info.txt, manifest-sha256.txt, archive_vault_manifest.json) verified on disk: {', '.join(av_items)}.",
                        details={"archive_vault_artifacts": av_items},
                    ))
            elif has_full_nle_exports:
                av_spec_ctx = getattr(bible, "master_archive_vault", None) if bible is not None else None
                av_hydrated = bool(
                    av_spec_ctx is not None
                    and getattr(av_spec_ctx, "bag_id", None)
                    and "." in str(getattr(av_spec_ctx, "payload_oxum", "") or "")
                    and getattr(av_spec_ctx, "entries", None)
                )
                if av_hydrated:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="archive_vault_delivery",
                        message=(
                            "RFC 8493 BagIt Archive Vault manifest hydrated on bible "
                            "(disk export deferred until post-council SHA-256 finalization)."
                        ),
                        details={"bag_id": str(getattr(av_spec_ctx, "bag_id", ""))},
                    ))
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="archive_vault_delivery",
                        message="NLE exports present on disk without PM-FEAT-040 Archive Vault deliverables (archive_vault_manifest.json, bagit.txt, bag-info.txt, manifest-sha256.txt, agency_delivery_readme.md).",
                        suggested_fix="Run export_archive_vault_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": av_candidates},
                    ))
                    score -= 1.0

            # Verify Location Scouting, Solar Ephemeris, Acoustic Floor & Power/Permit deliverables (PM-FEAT-041)
            ls_candidates = [
                "location_scout_manifest.json",
                "solar_shoot_windows.csv",
                "tech_scout_report.md",
            ]
            ls_items = [name for name in ls_candidates if (eval_dir / name).is_file()]
            if ls_items:
                missing_ls = [name for name in ls_candidates if name not in ls_items]
                ls_invalid_reasons: List[str] = []
                if (eval_dir / "location_scout_manifest.json").is_file():
                    try:
                        ls_doc = json.loads((eval_dir / "location_scout_manifest.json").read_text(encoding="utf-8"))
                        arc = ls_doc.get("hourly_solar_arc") if isinstance(ls_doc, dict) else None
                        peak_kw_doc = float((ls_doc or {}).get("peak_power_kw", 0.0) or 0.0) if isinstance(ls_doc, dict) else 0.0
                        gen_kva_doc = float((ls_doc or {}).get("recommended_generator_kva", 0.0) or 0.0) if isinstance(ls_doc, dict) else 0.0
                        if (
                            not isinstance(ls_doc, dict)
                            or not ls_doc.get("location_name")
                            or not isinstance(arc, list)
                            or len(arc) != 15
                            or peak_kw_doc <= 0.0
                            or gen_kva_doc < peak_kw_doc * 1.25 - 0.05
                        ):
                            ls_invalid_reasons.append(
                                "location_scout_manifest.json missing 'location_name', 15-hour 'hourly_solar_arc', or valid 1.25x generator kVA sizing."
                            )
                    except Exception as exc:
                        ls_invalid_reasons.append(f"Invalid JSON in location_scout_manifest.json: {exc}")
                if (eval_dir / "solar_shoot_windows.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "solar_shoot_windows.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 16 or "solar_elevation_deg" not in csv_lines[0]:
                            ls_invalid_reasons.append("solar_shoot_windows.csv missing header or 15 hourly solar rows.")
                    except Exception as exc:
                        ls_invalid_reasons.append(f"Failed reading solar_shoot_windows.csv: {exc}")
                if (eval_dir / "tech_scout_report.md").is_file():
                    try:
                        md_txt = (eval_dir / "tech_scout_report.md").read_text(encoding="utf-8").strip()
                        if not md_txt or len(md_txt) < 32:
                            ls_invalid_reasons.append("tech_scout_report.md is empty or truncated.")
                    except Exception as exc:
                        ls_invalid_reasons.append(f"Failed reading tech_scout_report.md: {exc}")
                if ls_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="location_scout_delivery",
                        message=" ".join(ls_invalid_reasons),
                        suggested_fix="Regenerate Location Scout deliverables via export_location_scout_bundle().",
                    ))
                    score -= 2.0
                elif missing_ls and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="location_scout_delivery",
                        message=(
                            f"Partial Location Scout deliverables on disk ({', '.join(ls_items)}); "
                            f"missing: {', '.join(missing_ls)}."
                        ),
                        suggested_fix="Run export_location_scout_bundle() or export_all_nle_artifacts() to export all PM-FEAT-041 artifacts.",
                        details={"location_scout_artifacts": ls_items, "missing_artifacts": missing_ls},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="location_scout_delivery",
                        message=f"Location Scout deliverables (manifest JSON, 15-hr solar CSV, tech scout MD) verified on disk: {', '.join(ls_items)}.",
                        details={"location_scout_artifacts": ls_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="location_scout_delivery",
                    message="NLE exports present on disk without PM-FEAT-041 Location Scout deliverables (location_scout_manifest.json, solar_shoot_windows.csv, tech_scout_report.md).",
                    suggested_fix="Run export_location_scout_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": ls_candidates},
                ))
                score -= 1.0

            # Verify ASWF OpenUSD (.usda) 3D Pre-Vis Stage & Spatial Collision Gate deliverables (PM-FEAT-042)
            usd_candidates = [
                "production_stage.usda",
                "usd_stage_manifest.json",
                "stage_rigging_report.md",
            ]
            usd_items = [name for name in usd_candidates if (eval_dir / name).is_file()]
            if usd_items:
                missing_usd = [name for name in usd_candidates if name not in usd_items]
                usd_invalid_reasons: List[str] = []
                if (eval_dir / "production_stage.usda").is_file():
                    try:
                        usda_txt = (eval_dir / "production_stage.usda").read_text(encoding="utf-8")
                        if "#usda 1.0" not in usda_txt or ("def Xform" not in usda_txt and "def Camera" not in usda_txt):
                            usd_invalid_reasons.append("production_stage.usda missing '#usda 1.0' header or valid OpenUSD prim definitions.")
                    except Exception as exc:
                        usd_invalid_reasons.append(f"Failed reading production_stage.usda: {exc}")
                if (eval_dir / "usd_stage_manifest.json").is_file():
                    try:
                        usd_doc = json.loads((eval_dir / "usd_stage_manifest.json").read_text(encoding="utf-8"))
                        sha_doc = str((usd_doc or {}).get("stage_sha256", "") or "") if isinstance(usd_doc, dict) else ""
                        if (
                            not isinstance(usd_doc, dict)
                            or int(usd_doc.get("total_prims_count", 0) or 0) <= 0
                            or not isinstance(usd_doc.get("scene_stages"), list)
                            or not usd_doc.get("scene_stages")
                            or (sha_doc and not re.fullmatch(r"[0-9a-fA-F]{64}", sha_doc))
                        ):
                            usd_invalid_reasons.append("usd_stage_manifest.json missing positive 'total_prims_count', 'scene_stages', or valid 'stage_sha256'.")
                    except Exception as exc:
                        usd_invalid_reasons.append(f"Invalid JSON in usd_stage_manifest.json: {exc}")
                if (eval_dir / "stage_rigging_report.md").is_file():
                    try:
                        rig_txt = (eval_dir / "stage_rigging_report.md").read_text(encoding="utf-8").strip()
                        if not rig_txt or len(rig_txt) < 32:
                            usd_invalid_reasons.append("stage_rigging_report.md is empty or truncated.")
                    except Exception as exc:
                        usd_invalid_reasons.append(f"Failed reading stage_rigging_report.md: {exc}")
                if usd_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="usd_stage_delivery",
                        message=" ".join(usd_invalid_reasons),
                        suggested_fix="Regenerate OpenUSD stage deliverables via export_usd_stage_bundle().",
                    ))
                    score -= 2.0
                elif missing_usd and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="usd_stage_delivery",
                        message=(
                            f"Partial OpenUSD stage deliverables on disk ({', '.join(usd_items)}); "
                            f"missing: {', '.join(missing_usd)}."
                        ),
                        suggested_fix="Run export_usd_stage_bundle() or export_all_nle_artifacts() to export all PM-FEAT-042 artifacts.",
                        details={"usd_stage_artifacts": usd_items, "missing_artifacts": missing_usd},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="usd_stage_delivery",
                        message=f"ASWF OpenUSD deliverables (#usda 1.0, stage manifest JSON, rigging report MD) verified on disk: {', '.join(usd_items)}.",
                        details={"usd_stage_artifacts": usd_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="usd_stage_delivery",
                    message="NLE exports present on disk without PM-FEAT-042 OpenUSD stage deliverables (production_stage.usda, usd_stage_manifest.json, stage_rigging_report.md).",
                    suggested_fix="Run export_usd_stage_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": usd_candidates},
                ))
                score -= 1.0

            # Verify VFX Matchmove, Brown-Conrady Lens-Grid & 3D Camera Solve deliverables (PM-FEAT-043)
            mm_candidates = [
                "vfx_matchmove_manifest.json",
                "camera_track_solve.chan",
            ]
            mm_items = [name for name in mm_candidates if (eval_dir / name).is_file()]
            if mm_items:
                missing_mm = [name for name in mm_candidates if name not in mm_items]
                mm_invalid_reasons: List[str] = []
                if (eval_dir / "vfx_matchmove_manifest.json").is_file():
                    try:
                        mm_doc = json.loads((eval_dir / "vfx_matchmove_manifest.json").read_text(encoding="utf-8"))
                        mm_scenes = (
                            mm_doc.get("scene_solves")
                            or mm_doc.get("scene_matchmoves")
                            or mm_doc.get("scene_specs")
                            or mm_doc.get("scenes")
                            if isinstance(mm_doc, dict)
                            else None
                        )
                        rmse_val = (
                            mm_doc.get("max_reprojection_rmse_px")
                            if isinstance(mm_doc, dict) and mm_doc.get("max_reprojection_rmse_px") is not None
                            else (
                                mm_doc.get("mean_solve_rmse_px")
                                if isinstance(mm_doc, dict) and mm_doc.get("mean_solve_rmse_px") is not None
                                else (mm_doc.get("max_solve_rmse_px") if isinstance(mm_doc, dict) else None)
                            )
                        )
                        if (
                            not isinstance(mm_doc, dict)
                            or not isinstance(mm_scenes, list)
                            or not mm_scenes
                            or (rmse_val is not None and (float(rmse_val) < 0.0 or float(rmse_val) > 1.5))
                        ):
                            mm_invalid_reasons.append(
                                "vfx_matchmove_manifest.json missing non-empty scene solves or valid RMSE bounds."
                            )
                    except Exception as exc:
                        mm_invalid_reasons.append(f"Invalid JSON in vfx_matchmove_manifest.json: {exc}")
                if (eval_dir / "camera_track_solve.chan").is_file():
                    try:
                        chan_lines = [
                            ln.strip()
                            for ln in (eval_dir / "camera_track_solve.chan").read_text(encoding="utf-8").splitlines()
                            if ln.strip() and not ln.strip().startswith("#")
                        ]
                        if not chan_lines or len(chan_lines[0].split()) < 7:
                            mm_invalid_reasons.append(
                                "camera_track_solve.chan missing numeric Nuke/Maya 7+ column camera keyframes."
                            )
                    except Exception as exc:
                        mm_invalid_reasons.append(f"Failed reading camera_track_solve.chan: {exc}")
                if mm_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="vfx_matchmove_delivery",
                        message=" ".join(mm_invalid_reasons),
                        suggested_fix="Regenerate VFX Matchmove deliverables via export_vfx_matchmove_bundle().",
                    ))
                    score -= 2.0
                elif missing_mm and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="vfx_matchmove_delivery",
                        message=(
                            f"Partial VFX Matchmove deliverables on disk ({', '.join(mm_items)}); "
                            f"missing: {', '.join(missing_mm)}."
                        ),
                        suggested_fix="Run export_vfx_matchmove_bundle() or export_all_nle_artifacts() to export all PM-FEAT-043 artifacts.",
                        details={"vfx_matchmove_artifacts": mm_items, "missing_artifacts": missing_mm},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="vfx_matchmove_delivery",
                        message=f"VFX Matchmove deliverables (manifest JSON, .chan camera solve) verified on disk: {', '.join(mm_items)}.",
                        details={"vfx_matchmove_artifacts": mm_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="vfx_matchmove_delivery",
                    message="NLE exports present on disk without PM-FEAT-043 VFX Matchmove deliverables (vfx_matchmove_manifest.json, camera_track_solve.chan).",
                    suggested_fix="Run export_vfx_matchmove_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": mm_candidates},
                ))
                score -= 1.0

            # Verify Multi-Variant Prompt A/B & Attention-Budget Coherence deliverables (PM-FEAT-044)
            ab_candidates = ["prompt_ab_benchmark.json"]
            ab_items = [name for name in ab_candidates if (eval_dir / name).is_file()]
            if ab_items:
                ab_invalid_reasons: List[str] = []
                try:
                    ab_doc = json.loads((eval_dir / "prompt_ab_benchmark.json").read_text(encoding="utf-8"))
                    ab_scenes = (
                        ab_doc.get("scene_experiments")
                        or ab_doc.get("scene_ab_specs")
                        or ab_doc.get("scene_benchmarks")
                        or ab_doc.get("scene_specs")
                        or ab_doc.get("scenes")
                        if isinstance(ab_doc, dict)
                        else None
                    )
                    if not isinstance(ab_doc, dict) or not isinstance(ab_scenes, list) or not ab_scenes:
                        ab_invalid_reasons.append("prompt_ab_benchmark.json missing non-empty scene A/B experiments.")
                except Exception as exc:
                    ab_invalid_reasons.append(f"Invalid JSON in prompt_ab_benchmark.json: {exc}")
                if ab_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="prompt_ab_delivery",
                        message=" ".join(ab_invalid_reasons),
                        suggested_fix="Regenerate Prompt A/B deliverables via export_prompt_ab_bundle().",
                    ))
                    score -= 2.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="prompt_ab_delivery",
                        message=f"Prompt A/B & Attention-Budget benchmark verified on disk: {', '.join(ab_items)}.",
                        details={"prompt_ab_artifacts": ab_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="prompt_ab_delivery",
                    message="NLE exports present on disk without PM-FEAT-044 Prompt A/B deliverables (prompt_ab_benchmark.json).",
                    suggested_fix="Run export_prompt_ab_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": ab_candidates},
                ))
                score -= 1.0

            # Verify Script Supervisor Continuity, Camera Mag/Dailies & DPR deliverables (PM-FEAT-045)
            ss_candidates = [
                "dailies_c2c_manifest.json",
                "camera_sound_report.csv",
                "script_supervisor_facing_pages.md",
                "daily_progress_report.md",
            ]
            ss_items = [name for name in ss_candidates if (eval_dir / name).is_file()]
            if ss_items:
                missing_ss = [name for name in ss_candidates if name not in ss_items]
                ss_invalid_reasons: List[str] = []
                if (eval_dir / "dailies_c2c_manifest.json").is_file():
                    try:
                        ss_doc = json.loads((eval_dir / "dailies_c2c_manifest.json").read_text(encoding="utf-8"))
                        ss_logs = ss_doc.get("scene_logs") if isinstance(ss_doc, dict) else None
                        ss_mags = ss_doc.get("magazines") if isinstance(ss_doc, dict) else None
                        if (
                            not isinstance(ss_doc, dict)
                            or not isinstance(ss_logs, list)
                            or not ss_logs
                            or not isinstance(ss_mags, list)
                            or not ss_mags
                        ):
                            ss_invalid_reasons.append("dailies_c2c_manifest.json missing non-empty scene_logs or magazines.")
                    except Exception as exc:
                        ss_invalid_reasons.append(f"Invalid JSON in dailies_c2c_manifest.json: {exc}")
                if (eval_dir / "camera_sound_report.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "camera_sound_report.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            ss_invalid_reasons.append("camera_sound_report.csv missing data rows.")
                    except Exception as exc:
                        ss_invalid_reasons.append(f"Failed reading camera_sound_report.csv: {exc}")
                for md_name in ("script_supervisor_facing_pages.md", "daily_progress_report.md"):
                    if (eval_dir / md_name).is_file() and not (eval_dir / md_name).read_text(encoding="utf-8").strip():
                        ss_invalid_reasons.append(f"{md_name} is empty.")
                if ss_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="script_supervisor_delivery",
                        message=" ".join(ss_invalid_reasons),
                        suggested_fix="Regenerate Script Supervisor deliverables via export_script_supervisor_bundle().",
                    ))
                    score -= 2.0
                elif missing_ss and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="script_supervisor_delivery",
                        message=(
                            f"Partial Script Supervisor deliverables on disk ({', '.join(ss_items)}); "
                            f"missing: {', '.join(missing_ss)}."
                        ),
                        suggested_fix="Run export_script_supervisor_bundle() or export_all_nle_artifacts() to export all PM-FEAT-045 artifacts.",
                        details={"script_supervisor_artifacts": ss_items, "missing_artifacts": missing_ss},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="script_supervisor_delivery",
                        message=f"Script Supervisor & DPR deliverables verified on disk: {', '.join(ss_items)}.",
                        details={"script_supervisor_artifacts": ss_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="script_supervisor_delivery",
                    message=(
                        "NLE exports present on disk without PM-FEAT-045 Script Supervisor deliverables "
                        "(dailies_c2c_manifest.json, camera_sound_report.csv, script_supervisor_facing_pages.md, daily_progress_report.md)."
                    ),
                    suggested_fix="Run export_script_supervisor_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": ss_candidates},
                ))
                score -= 1.0

            # Verify Foley Contact-Frame Cue Sheet & International M&E Stem QC deliverables (PM-FEAT-046)
            fm_candidates = [
                "foley_me_manifest.json",
                "foley_cue_sheet.csv",
                "daw_track_sheet.csv",
                "me_international_qc_report.md",
            ]
            fm_items = [name for name in fm_candidates if (eval_dir / name).is_file()]
            if fm_items:
                missing_fm = [name for name in fm_candidates if name not in fm_items]
                fm_invalid_reasons: List[str] = []
                if (eval_dir / "foley_me_manifest.json").is_file():
                    try:
                        fm_doc = json.loads((eval_dir / "foley_me_manifest.json").read_text(encoding="utf-8"))
                        fm_scenes = fm_doc.get("scene_specs") if isinstance(fm_doc, dict) else None
                        fm_tracks = fm_doc.get("tracks") if isinstance(fm_doc, dict) else None
                        fm_bleed = fm_doc.get("max_dialogue_bleed_dbfs") if isinstance(fm_doc, dict) else None
                        fm_gate = fm_doc.get("me_gate_passed") if isinstance(fm_doc, dict) else None
                        if (
                            not isinstance(fm_doc, dict)
                            or not isinstance(fm_scenes, list)
                            or not fm_scenes
                            or not isinstance(fm_tracks, list)
                            or not fm_tracks
                            or (fm_bleed is not None and float(fm_bleed) > -60.0)
                            or fm_gate is False
                        ):
                            fm_invalid_reasons.append(
                                "foley_me_manifest.json missing scene_specs/tracks or failed <= -60.0 dBFS M&E bleed QC gate."
                            )
                    except Exception as exc:
                        fm_invalid_reasons.append(f"Invalid JSON in foley_me_manifest.json: {exc}")
                for csv_name in ("foley_cue_sheet.csv", "daw_track_sheet.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                fm_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            fm_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "me_international_qc_report.md").is_file() and not (
                    eval_dir / "me_international_qc_report.md"
                ).read_text(encoding="utf-8").strip():
                    fm_invalid_reasons.append("me_international_qc_report.md is empty.")
                if fm_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="foley_me_delivery",
                        message=" ".join(fm_invalid_reasons),
                        suggested_fix="Regenerate Foley & International M&E deliverables via export_foley_me_bundle().",
                    ))
                    score -= 2.0
                elif missing_fm and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="foley_me_delivery",
                        message=(
                            f"Partial Foley & M&E deliverables on disk ({', '.join(fm_items)}); "
                            f"missing: {', '.join(missing_fm)}."
                        ),
                        suggested_fix="Run export_foley_me_bundle() or export_all_nle_artifacts() to export all PM-FEAT-046 artifacts.",
                        details={"foley_me_artifacts": fm_items, "missing_artifacts": missing_fm},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="foley_me_delivery",
                        message=f"Foley Contact-Frame & International M&E deliverables verified on disk: {', '.join(fm_items)}.",
                        details={"foley_me_artifacts": fm_items},
                    ))
            elif has_full_nle_exports:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="foley_me_delivery",
                    message=(
                        "NLE exports present on disk without PM-FEAT-046 Foley & M&E deliverables "
                        "(foley_me_manifest.json, foley_cue_sheet.csv, daw_track_sheet.csv, me_international_qc_report.md)."
                    ),
                    suggested_fix="Run export_foley_me_bundle() or export_all_nle_artifacts().",
                    details={"missing_artifacts": fm_candidates},
                ))
                score -= 1.0

            # Verify Commercial Rights, Legal Disclaimer Supers & Licensing deliverables (PM-FEAT-047)
            rc_candidates = [
                "rights_claims_manifest.json",
                "legal_supers_clearance.csv",
                "music_talent_licensing_schedule.csv",
                "bla_clearcast_compliance_report.md",
            ]
            rc_items = [name for name in rc_candidates if (eval_dir / name).is_file()]
            if rc_items:
                missing_rc = [name for name in rc_candidates if name not in rc_items]
                rc_invalid_reasons: List[str] = []
                if (eval_dir / "rights_claims_manifest.json").is_file():
                    try:
                        rc_doc = json.loads((eval_dir / "rights_claims_manifest.json").read_text(encoding="utf-8"))
                        rc_scenes = rc_doc.get("scene_clearances") if isinstance(rc_doc, dict) else None
                        rc_blocked = rc_doc.get("blocked_scenes_count") if isinstance(rc_doc, dict) else None
                        rc_total = rc_doc.get("total_claims_count") if isinstance(rc_doc, dict) else None
                        rc_read = rc_doc.get("readable_supers_count") if isinstance(rc_doc, dict) else None
                        if (
                            not isinstance(rc_doc, dict)
                            or not isinstance(rc_scenes, list)
                            or not rc_scenes
                            or (rc_blocked is not None and int(rc_blocked) > 0)
                            or (rc_total is not None and rc_read is not None and int(rc_read) < int(rc_total))
                        ):
                            rc_invalid_reasons.append(
                                "rights_claims_manifest.json missing scene_clearances or has blocked/unreadable legal supers."
                            )
                    except Exception as exc:
                        rc_invalid_reasons.append(f"Invalid JSON in rights_claims_manifest.json: {exc}")
                for csv_name in ("legal_supers_clearance.csv", "music_talent_licensing_schedule.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                rc_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            rc_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "bla_clearcast_compliance_report.md").is_file() and not (
                    eval_dir / "bla_clearcast_compliance_report.md"
                ).read_text(encoding="utf-8").strip():
                    rc_invalid_reasons.append("bla_clearcast_compliance_report.md is empty.")
                if rc_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="rights_claims_delivery",
                        message=" ".join(rc_invalid_reasons),
                        suggested_fix="Regenerate Rights & Claims deliverables via export_rights_claims_bundle().",
                    ))
                    score -= 2.0
                elif missing_rc and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="rights_claims_delivery",
                        message=(
                            f"Partial Rights & Claims deliverables on disk ({', '.join(rc_items)}); "
                            f"missing: {', '.join(missing_rc)}."
                        ),
                        suggested_fix="Run export_rights_claims_bundle() or export_all_nle_artifacts() to export all PM-FEAT-047 artifacts.",
                        details={"rights_claims_artifacts": rc_items, "missing_artifacts": missing_rc},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="rights_claims_delivery",
                        message=f"Rights, Legal Supers & Licensing deliverables verified on disk: {', '.join(rc_items)}.",
                        details={"rights_claims_artifacts": rc_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_has_rc = "export_rights_claims_bundle" in inspect.getsource(_nle_mod.export_all_nle_artifacts)
                except Exception:
                    _nle_has_rc = False
                if _nle_has_rc:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="rights_claims_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-047 Rights & Claims deliverables "
                            "(rights_claims_manifest.json, legal_supers_clearance.csv, music_talent_licensing_schedule.csv, bla_clearcast_compliance_report.md)."
                        ),
                        suggested_fix="Run export_rights_claims_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": rc_candidates},
                    ))
                    score -= 1.0

            # Verify Set Power Load, DMX512 Patch & Carbon Sustainability deliverables (PM-FEAT-048)
            pd_candidates = [
                "power_dmx_sustainability.json",
                "dmx512_universe_patch.csv",
                "power_load_phase_schedule.csv",
                "green_production_carbon_audit.md",
            ]
            pd_items = [name for name in pd_candidates if (eval_dir / name).is_file()]
            if pd_items:
                missing_pd = [name for name in pd_candidates if name not in pd_items]
                pd_invalid_reasons: List[str] = []
                if (eval_dir / "power_dmx_sustainability.json").is_file():
                    try:
                        pd_doc = json.loads((eval_dir / "power_dmx_sustainability.json").read_text(encoding="utf-8"))
                        pd_scenes = pd_doc.get("scene_specs") if isinstance(pd_doc, dict) else None
                        pd_cols = pd_doc.get("total_dmx_collisions") if isinstance(pd_doc, dict) else None
                        pd_safe = pd_doc.get("all_phases_nec_safe") if isinstance(pd_doc, dict) else None
                        if (
                            not isinstance(pd_doc, dict)
                            or not isinstance(pd_scenes, list)
                            or not pd_scenes
                            or (pd_cols is not None and int(pd_cols) > 0)
                            or pd_safe is False
                        ):
                            pd_invalid_reasons.append(
                                "power_dmx_sustainability.json missing scene_specs or failed DMX collision / NEC 80% breaker safety gate."
                            )
                    except Exception as exc:
                        pd_invalid_reasons.append(f"Invalid JSON in power_dmx_sustainability.json: {exc}")
                for csv_name in ("dmx512_universe_patch.csv", "power_load_phase_schedule.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                pd_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            pd_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "green_production_carbon_audit.md").is_file() and not (
                    eval_dir / "green_production_carbon_audit.md"
                ).read_text(encoding="utf-8").strip():
                    pd_invalid_reasons.append("green_production_carbon_audit.md is empty.")
                if pd_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="power_dmx_delivery",
                        message=" ".join(pd_invalid_reasons),
                        suggested_fix="Regenerate Power & DMX deliverables via export_power_dmx_bundle().",
                    ))
                    score -= 2.0
                elif missing_pd and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="power_dmx_delivery",
                        message=(
                            f"Partial Power & DMX deliverables on disk ({', '.join(pd_items)}); "
                            f"missing: {', '.join(missing_pd)}."
                        ),
                        suggested_fix="Run export_power_dmx_bundle() or export_all_nle_artifacts() to export all PM-FEAT-048 artifacts.",
                        details={"power_dmx_artifacts": pd_items, "missing_artifacts": missing_pd},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="power_dmx_delivery",
                        message=f"Power Load, DMX512 Patch & Carbon Sustainability deliverables verified on disk: {', '.join(pd_items)}.",
                        details={"power_dmx_artifacts": pd_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_has_pd = "export_power_dmx_bundle" in inspect.getsource(_nle_mod.export_all_nle_artifacts)
                except Exception:
                    _nle_has_pd = False
                if _nle_has_pd:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="power_dmx_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-048 Power & DMX deliverables "
                            "(power_dmx_sustainability.json, dmx512_universe_patch.csv, power_load_phase_schedule.csv, green_production_carbon_audit.md)."
                        ),
                        suggested_fix="Run export_power_dmx_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": pd_candidates},
                    ))
                    score -= 1.0

            # Verify VFX Shot Turnover, Handle-Pull ALE & Vendor Bid deliverables (PM-FEAT-049)
            vt_candidates = [
                "vfx_turnover_manifest.json",
                "vfx_pull_list.ale",
                "vfx_shotgrid_bids.csv",
                "vfx_turnover_brief.md",
            ]
            vt_items = [name for name in vt_candidates if (eval_dir / name).is_file()]
            if vt_items:
                missing_vt = [name for name in vt_candidates if name not in vt_items]
                vt_invalid_reasons: List[str] = []
                if (eval_dir / "vfx_turnover_manifest.json").is_file():
                    try:
                        vt_doc = json.loads((eval_dir / "vfx_turnover_manifest.json").read_text(encoding="utf-8"))
                        vt_shots = vt_doc.get("shot_specs") if isinstance(vt_doc, dict) else None
                        vt_total = vt_doc.get("total_vfx_shots") if isinstance(vt_doc, dict) else None
                        vt_handles = vt_doc.get("default_handles_frames") if isinstance(vt_doc, dict) else None
                        vt_budget_ok = vt_doc.get("within_aicp_vfx_budget") if isinstance(vt_doc, dict) else None
                        if (
                            not isinstance(vt_doc, dict)
                            or not isinstance(vt_shots, list)
                            or not vt_shots
                            or int(vt_total or 0) < 1
                            or int(vt_handles or 0) < 8
                            or vt_budget_ok is False
                        ):
                            vt_invalid_reasons.append(
                                "vfx_turnover_manifest.json missing shot_specs, handles >= 8f, or exceeded AICP VFX budget."
                            )
                    except Exception as exc:
                        vt_invalid_reasons.append(f"Invalid JSON in vfx_turnover_manifest.json: {exc}")
                if (eval_dir / "vfx_pull_list.ale").is_file():
                    try:
                        ale_txt = (eval_dir / "vfx_pull_list.ale").read_text(encoding="utf-8")
                        if not all(sec in ale_txt for sec in ("Heading", "Column", "Data")):
                            vt_invalid_reasons.append("vfx_pull_list.ale missing required ALE Heading/Column/Data sections.")
                    except Exception as exc:
                        vt_invalid_reasons.append(f"Failed reading vfx_pull_list.ale: {exc}")
                if (eval_dir / "vfx_shotgrid_bids.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "vfx_shotgrid_bids.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            vt_invalid_reasons.append("vfx_shotgrid_bids.csv missing data rows.")
                    except Exception as exc:
                        vt_invalid_reasons.append(f"Failed reading vfx_shotgrid_bids.csv: {exc}")
                if (eval_dir / "vfx_turnover_brief.md").is_file() and not (
                    eval_dir / "vfx_turnover_brief.md"
                ).read_text(encoding="utf-8").strip():
                    vt_invalid_reasons.append("vfx_turnover_brief.md is empty.")
                if vt_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="vfx_turnover_delivery",
                        message=" ".join(vt_invalid_reasons),
                        suggested_fix="Regenerate VFX Turnover deliverables via export_vfx_turnover_bundle().",
                    ))
                    score -= 2.0
                elif missing_vt and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="vfx_turnover_delivery",
                        message=(
                            f"Partial VFX Turnover deliverables on disk ({', '.join(vt_items)}); "
                            f"missing: {', '.join(missing_vt)}."
                        ),
                        suggested_fix="Run export_vfx_turnover_bundle() or export_all_nle_artifacts() to export all PM-FEAT-049 artifacts.",
                        details={"vfx_turnover_artifacts": vt_items, "missing_artifacts": missing_vt},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="vfx_turnover_delivery",
                        message=f"VFX Shot Turnover, Handle-Pull ALE & Vendor Bid deliverables verified on disk: {', '.join(vt_items)}.",
                        details={"vfx_turnover_artifacts": vt_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_has_vt = "export_vfx_turnover_bundle" in inspect.getsource(_nle_mod.export_all_nle_artifacts)
                except Exception:
                    _nle_has_vt = False
                if _nle_has_vt:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="vfx_turnover_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-049 VFX Turnover deliverables "
                            "(vfx_turnover_manifest.json, vfx_pull_list.ale, vfx_shotgrid_bids.csv, vfx_turnover_brief.md)."
                        ),
                        suggested_fix="Run export_vfx_turnover_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": vt_candidates},
                    ))
                    score -= 1.0

            # Verify Production Insurance COI, Guild Fringe & Wrap Actualization deliverables (PM-FEAT-050)
            iw_candidates = [
                "insurance_wrap_manifest.json",
                "wrap_actuals_variance.csv",
                "guild_fringe_coi_checklist.md",
            ]
            iw_items = [name for name in iw_candidates if (eval_dir / name).is_file()]
            if iw_items:
                missing_iw = [name for name in iw_candidates if name not in iw_items]
                iw_invalid_reasons: List[str] = []
                if (eval_dir / "insurance_wrap_manifest.json").is_file():
                    try:
                        iw_doc = json.loads((eval_dir / "insurance_wrap_manifest.json").read_text(encoding="utf-8"))
                        iw_cois = iw_doc.get("coi_policies") if isinstance(iw_doc, dict) else None
                        iw_lines = iw_doc.get("variance_lines") if isinstance(iw_doc, dict) else None
                        iw_cleared = iw_doc.get("all_coi_eo_cleared") if isinstance(iw_doc, dict) else None
                        iw_blocks = iw_doc.get("open_coi_blocks_count") if isinstance(iw_doc, dict) else None
                        iw_status = str((iw_doc or {}).get("wrap_status", "") or "")
                        if (
                            not isinstance(iw_doc, dict)
                            or not isinstance(iw_cois, list)
                            or not iw_cois
                            or not isinstance(iw_lines, list)
                            or not iw_lines
                            or iw_cleared is False
                            or (iw_blocks is not None and int(iw_blocks) > 0)
                            or iw_status == WrapVarianceStatusEnum.OVERRUN_HOLD.value
                        ):
                            iw_invalid_reasons.append(
                                "insurance_wrap_manifest.json missing COI/variance lines or failed COI/E&O / wrap status gate."
                            )
                    except Exception as exc:
                        iw_invalid_reasons.append(f"Invalid JSON in insurance_wrap_manifest.json: {exc}")
                if (eval_dir / "wrap_actuals_variance.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "wrap_actuals_variance.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            iw_invalid_reasons.append("wrap_actuals_variance.csv missing data rows.")
                    except Exception as exc:
                        iw_invalid_reasons.append(f"Failed reading wrap_actuals_variance.csv: {exc}")
                if (eval_dir / "guild_fringe_coi_checklist.md").is_file() and not (
                    eval_dir / "guild_fringe_coi_checklist.md"
                ).read_text(encoding="utf-8").strip():
                    iw_invalid_reasons.append("guild_fringe_coi_checklist.md is empty.")
                if iw_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="insurance_wrap_delivery",
                        message=" ".join(iw_invalid_reasons),
                        suggested_fix="Regenerate Insurance & Wrap Actuals deliverables via export_insurance_wrap_bundle().",
                    ))
                    score -= 2.0
                elif missing_iw and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="insurance_wrap_delivery",
                        message=(
                            f"Partial Insurance & Wrap Actuals deliverables on disk ({', '.join(iw_items)}); "
                            f"missing: {', '.join(missing_iw)}."
                        ),
                        suggested_fix="Run export_insurance_wrap_bundle() or export_all_nle_artifacts() to export all PM-FEAT-050 artifacts.",
                        details={"insurance_wrap_artifacts": iw_items, "missing_artifacts": missing_iw},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="insurance_wrap_delivery",
                        message=f"Insurance COI, Guild Fringe & Wrap Variance deliverables verified on disk: {', '.join(iw_items)}.",
                        details={"insurance_wrap_artifacts": iw_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_has_iw = "export_insurance_wrap_bundle" in inspect.getsource(_nle_mod.export_all_nle_artifacts)
                except Exception:
                    _nle_has_iw = False
                if _nle_has_iw:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="insurance_wrap_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-050 Insurance & Wrap deliverables "
                            "(insurance_wrap_manifest.json, wrap_actuals_variance.csv, guild_fringe_coi_checklist.md)."
                        ),
                        suggested_fix="Run export_insurance_wrap_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": iw_candidates},
                    ))
                    score -= 1.0

            # Verify Online Editorial Conform, FFOA Timecode & VAST 4.2 deliverables (PM-FEAT-051)
            ec_candidates = [
                "editorial_conform_manifest.json",
                "vast_4_2_ad_tag.xml",
                "conform_reconciliation_edl.edl",
                "channel_trafficking_matrix.csv",
                "editorial_conform_brief.md",
            ]
            ec_items = [name for name in ec_candidates if (eval_dir / name).is_file()]
            if ec_items:
                missing_ec = [name for name in ec_candidates if name not in ec_items]
                ec_invalid_reasons: List[str] = []
                if (eval_dir / "editorial_conform_manifest.json").is_file():
                    try:
                        ec_doc = json.loads((eval_dir / "editorial_conform_manifest.json").read_text(encoding="utf-8"))
                        ec_locked = ec_doc.get("conform_locked") if isinstance(ec_doc, dict) else None
                        ec_drift = ec_doc.get("max_drift_frames") if isinstance(ec_doc, dict) else None
                        ec_profiles = ec_doc.get("mezzanine_profiles") if isinstance(ec_doc, dict) else None
                        ec_locks = ec_doc.get("scene_locks") if isinstance(ec_doc, dict) else None
                        if (
                            not isinstance(ec_doc, dict)
                            or ec_locked is not True
                            or int(ec_drift or 0) > 0
                            or not isinstance(ec_profiles, list)
                            or not ec_profiles
                            or not isinstance(ec_locks, list)
                            or not ec_locks
                        ):
                            ec_invalid_reasons.append(
                                "editorial_conform_manifest.json failed conform_locked, max_drift_frames==0, or mezzanine_profiles/scene_locks gate."
                            )
                    except Exception as exc:
                        ec_invalid_reasons.append(f"Invalid JSON in editorial_conform_manifest.json: {exc}")
                if (eval_dir / "vast_4_2_ad_tag.xml").is_file():
                    try:
                        vast_xml_text = (eval_dir / "vast_4_2_ad_tag.xml").read_text(encoding="utf-8")
                        vast_root = ET.fromstring(vast_xml_text)
                        if vast_root.tag.upper() != "VAST":
                            ec_invalid_reasons.append(f"vast_4_2_ad_tag.xml unexpected root tag '{vast_root.tag}' (expected VAST).")
                    except Exception as exc:
                        ec_invalid_reasons.append(f"Invalid XML in vast_4_2_ad_tag.xml: {exc}")
                if (eval_dir / "conform_reconciliation_edl.edl").is_file():
                    try:
                        edl_txt = (eval_dir / "conform_reconciliation_edl.edl").read_text(encoding="utf-8")
                        if "TITLE:" not in edl_txt or not edl_txt.strip():
                            ec_invalid_reasons.append("conform_reconciliation_edl.edl missing TITLE header or content.")
                    except Exception as exc:
                        ec_invalid_reasons.append(f"Failed reading conform_reconciliation_edl.edl: {exc}")
                if (eval_dir / "channel_trafficking_matrix.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "channel_trafficking_matrix.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            ec_invalid_reasons.append("channel_trafficking_matrix.csv missing data rows.")
                    except Exception as exc:
                        ec_invalid_reasons.append(f"Failed reading channel_trafficking_matrix.csv: {exc}")
                if (eval_dir / "editorial_conform_brief.md").is_file() and not (
                    eval_dir / "editorial_conform_brief.md"
                ).read_text(encoding="utf-8").strip():
                    ec_invalid_reasons.append("editorial_conform_brief.md is empty.")
                if ec_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="editorial_conform_delivery",
                        message=" ".join(ec_invalid_reasons),
                        suggested_fix="Regenerate Editorial Conform deliverables via export_editorial_conform_bundle().",
                    ))
                    score -= 2.0
                elif missing_ec and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="editorial_conform_delivery",
                        message=(
                            f"Partial Editorial Conform deliverables on disk ({', '.join(ec_items)}); "
                            f"missing: {', '.join(missing_ec)}."
                        ),
                        suggested_fix="Run export_editorial_conform_bundle() or export_all_nle_artifacts() to export all PM-FEAT-051 artifacts.",
                        details={"editorial_conform_artifacts": ec_items, "missing_artifacts": missing_ec},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="editorial_conform_delivery",
                        message=f"Online Editorial Conform & VAST 4.2 deliverables verified on disk: {', '.join(ec_items)}.",
                        details={"editorial_conform_artifacts": ec_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_has_ec = "export_editorial_conform_bundle" in inspect.getsource(_nle_mod.export_all_nle_artifacts)
                except Exception:
                    _nle_has_ec = False
                if _nle_has_ec:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="editorial_conform_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-051 Editorial Conform deliverables "
                            "(editorial_conform_manifest.json, vast_4_2_ad_tag.xml, conform_reconciliation_edl.edl, "
                            "channel_trafficking_matrix.csv, editorial_conform_brief.md)."
                        ),
                        suggested_fix="Run export_editorial_conform_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": ec_candidates},
                    ))
                    score -= 1.0

            # Verify Brand Safety Guardrails & Client Revision Patch deliverables (PM-FEAT-052)
            br_candidates = [
                "brand_revision_manifest.json",
                "brand_safety_scorecard.csv",
                "revision_patch_audit.md",
                "revision_patch_bundle.patch.json",
            ]
            br_items = [name for name in br_candidates if (eval_dir / name).is_file()]
            if br_items:
                missing_br = [name for name in br_candidates if name not in br_items]
                br_invalid_reasons: List[str] = []
                if (eval_dir / "brand_revision_manifest.json").is_file():
                    try:
                        br_doc = json.loads((eval_dir / "brand_revision_manifest.json").read_text(encoding="utf-8"))
                        br_score = br_doc.get("brand_safety_score") if isinstance(br_doc, dict) else None
                        br_blocks = br_doc.get("blocking_violations_count") if isinstance(br_doc, dict) else None
                        br_rules = br_doc.get("brand_rules") if isinstance(br_doc, dict) else None
                        if (
                            not isinstance(br_doc, dict)
                            or br_score is None
                            or float(br_score) < 90.0
                            or (br_blocks is not None and int(br_blocks) > 0)
                            or not isinstance(br_rules, list)
                            or not br_rules
                        ):
                            br_invalid_reasons.append(
                                "brand_revision_manifest.json failed brand_safety_score >= 90.0, blocking_violations_count == 0, or brand_rules check."
                            )
                    except Exception as exc:
                        br_invalid_reasons.append(f"Invalid JSON in brand_revision_manifest.json: {exc}")
                if (eval_dir / "brand_safety_scorecard.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "brand_safety_scorecard.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            br_invalid_reasons.append("brand_safety_scorecard.csv missing data rows.")
                    except Exception as exc:
                        br_invalid_reasons.append(f"Failed reading brand_safety_scorecard.csv: {exc}")
                if (eval_dir / "revision_patch_audit.md").is_file() and not (
                    eval_dir / "revision_patch_audit.md"
                ).read_text(encoding="utf-8").strip():
                    br_invalid_reasons.append("revision_patch_audit.md is empty.")
                if (eval_dir / "revision_patch_bundle.patch.json").is_file():
                    try:
                        pb_doc = json.loads((eval_dir / "revision_patch_bundle.patch.json").read_text(encoding="utf-8"))
                        if (
                            not isinstance(pb_doc, dict)
                            or not isinstance(pb_doc.get("patch_operations"), list)
                            or not str(pb_doc.get("rollback_snapshot_sha256", "") or "").strip()
                        ):
                            br_invalid_reasons.append(
                                "revision_patch_bundle.patch.json missing patch_operations or rollback_snapshot_sha256."
                            )
                    except Exception as exc:
                        br_invalid_reasons.append(f"Invalid JSON in revision_patch_bundle.patch.json: {exc}")
                if br_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="brand_revision_delivery",
                        message=" ".join(br_invalid_reasons),
                        suggested_fix="Regenerate Brand Safety & Revision Patch deliverables via export_brand_revision_bundle().",
                    ))
                    score -= 2.0
                elif missing_br and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="brand_revision_delivery",
                        message=(
                            f"Partial Brand Safety & Revision deliverables on disk ({', '.join(br_items)}); "
                            f"missing: {', '.join(missing_br)}."
                        ),
                        suggested_fix="Run export_brand_revision_bundle() or export_all_nle_artifacts() to export all PM-FEAT-052 artifacts.",
                        details={"brand_revision_artifacts": br_items, "missing_artifacts": missing_br},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="brand_revision_delivery",
                        message=f"Brand Safety Guardrails & Revision Patch deliverables verified on disk: {', '.join(br_items)}.",
                        details={"brand_revision_artifacts": br_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_has_br = "export_brand_revision_bundle" in inspect.getsource(_nle_mod.export_all_nle_artifacts)
                except Exception:
                    _nle_has_br = False
                if _nle_has_br:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="brand_revision_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-052 Brand Safety & Revision deliverables "
                            "(brand_revision_manifest.json, brand_safety_scorecard.csv, revision_patch_audit.md, revision_patch_bundle.patch.json)."
                        ),
                        suggested_fix="Run export_brand_revision_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": br_candidates},
                    ))
                    score -= 1.0

            # Verify DCO Campaign Matrix deliverables (PM-FEAT-053)
            dco_candidates = [
                "dco_campaign_matrix.json",
                "dco_trafficking_feed.csv",
                "dco_variant_assembly.fcpxml",
                "dco_campaign_brief.md",
            ]
            dco_items = [name for name in dco_candidates if (eval_dir / name).is_file()]
            if dco_items:
                missing_dco = [name for name in dco_candidates if name not in dco_items]
                dco_invalid_reasons: List[str] = []
                if (eval_dir / "dco_campaign_matrix.json").is_file():
                    try:
                        dco_doc = json.loads((eval_dir / "dco_campaign_matrix.json").read_text(encoding="utf-8"))
                        dco_vars = dco_doc.get("variants") if isinstance(dco_doc, dict) else None
                        dco_mods = dco_doc.get("modules") if isinstance(dco_doc, dict) else None
                        dco_cleared = dco_doc.get("all_variants_cleared") if isinstance(dco_doc, dict) else None
                        dco_blocked = dco_doc.get("blocked_variants_count") if isinstance(dco_doc, dict) else None
                        if (
                            not isinstance(dco_doc, dict)
                            or not isinstance(dco_vars, list)
                            or not dco_vars
                            or not isinstance(dco_mods, list)
                            or not dco_mods
                            or dco_cleared is False
                            or (dco_blocked is not None and int(dco_blocked) > 0)
                        ):
                            dco_invalid_reasons.append(
                                "dco_campaign_matrix.json failed variants/modules non-empty, all_variants_cleared, or blocked_variants_count==0 gate."
                            )
                    except Exception as exc:
                        dco_invalid_reasons.append(f"Invalid JSON in dco_campaign_matrix.json: {exc}")
                if (eval_dir / "dco_trafficking_feed.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "dco_trafficking_feed.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            dco_invalid_reasons.append("dco_trafficking_feed.csv missing data rows.")
                    except Exception as exc:
                        dco_invalid_reasons.append(f"Failed reading dco_trafficking_feed.csv: {exc}")
                if (eval_dir / "dco_variant_assembly.fcpxml").is_file():
                    try:
                        fcpxml_txt = (eval_dir / "dco_variant_assembly.fcpxml").read_text(encoding="utf-8").strip()
                        if not fcpxml_txt or "<fcpxml" not in fcpxml_txt:
                            dco_invalid_reasons.append("dco_variant_assembly.fcpxml missing <fcpxml> root.")
                        else:
                            ET.fromstring(fcpxml_txt)
                    except Exception as exc:
                        dco_invalid_reasons.append(f"Invalid XML in dco_variant_assembly.fcpxml: {exc}")
                if (eval_dir / "dco_campaign_brief.md").is_file() and not (
                    eval_dir / "dco_campaign_brief.md"
                ).read_text(encoding="utf-8").strip():
                    dco_invalid_reasons.append("dco_campaign_brief.md is empty.")
                if dco_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="dco_campaign_matrix_delivery",
                        message=" ".join(dco_invalid_reasons),
                        suggested_fix="Regenerate DCO Campaign Matrix deliverables via export_dco_campaign_bundle().",
                    ))
                    score -= 2.0
                elif missing_dco and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="dco_campaign_matrix_delivery",
                        message=(
                            f"Partial DCO Campaign Matrix deliverables on disk ({', '.join(dco_items)}); "
                            f"missing: {', '.join(missing_dco)}."
                        ),
                        suggested_fix="Run export_dco_campaign_bundle() or export_all_nle_artifacts() to export all PM-FEAT-053 artifacts.",
                        details={"dco_matrix_artifacts": dco_items, "missing_artifacts": missing_dco},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="dco_campaign_matrix_delivery",
                        message=f"DCO Campaign Matrix deliverables verified on disk: {', '.join(dco_items)}.",
                        details={"dco_matrix_artifacts": dco_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_dco = any(
                        tok in _nle_src
                        for tok in ("export_dco_campaign_bundle", "export_dco_matrix_bundle", "dco_campaign_matrix.json")
                    )
                except Exception:
                    _nle_has_dco = False
                if _nle_has_dco:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="dco_campaign_matrix_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-053 DCO Campaign Matrix deliverables "
                            "(dco_campaign_matrix.json, dco_trafficking_feed.csv, dco_variant_assembly.fcpxml, dco_campaign_brief.md)."
                        ),
                        suggested_fix="Run export_dco_campaign_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": dco_candidates},
                    ))
                    score -= 1.0

            # Verify Pro Tools AAF/OMF Audio Turnover deliverables (PM-FEAT-054)
            at_candidates = [
                "audio_aaf_turnover.json",
                "pro_tools_track_sheet.csv",
                "picture_lock_changelist.edl",
                "audio_turnover_spec.md",
            ]
            at_items = [name for name in at_candidates if (eval_dir / name).is_file()]
            if at_items:
                missing_at = [name for name in at_candidates if name not in at_items]
                at_invalid_reasons: List[str] = []
                if (eval_dir / "audio_aaf_turnover.json").is_file():
                    try:
                        at_doc = json.loads((eval_dir / "audio_aaf_turnover.json").read_text(encoding="utf-8"))
                        at_zero = at_doc.get("zero_drift_verified") if isinstance(at_doc, dict) else None
                        at_handles = at_doc.get("default_audio_handle_frames") if isinstance(at_doc, dict) else None
                        at_buses = at_doc.get("bus_mappings") if isinstance(at_doc, dict) else None
                        at_scenes = at_doc.get("scene_specs") if isinstance(at_doc, dict) else None
                        if (
                            not isinstance(at_doc, dict)
                            or at_zero is not True
                            or at_handles is None
                            or int(at_handles) < 120
                            or not isinstance(at_buses, list)
                            or not at_buses
                            or not isinstance(at_scenes, list)
                            or not at_scenes
                        ):
                            at_invalid_reasons.append(
                                "audio_aaf_turnover.json failed zero_drift_verified==True, default_audio_handle_frames>=120, or bus_mappings/scene_specs gate."
                            )
                    except Exception as exc:
                        at_invalid_reasons.append(f"Invalid JSON in audio_aaf_turnover.json: {exc}")
                if (eval_dir / "pro_tools_track_sheet.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "pro_tools_track_sheet.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            at_invalid_reasons.append("pro_tools_track_sheet.csv missing data rows.")
                    except Exception as exc:
                        at_invalid_reasons.append(f"Failed reading pro_tools_track_sheet.csv: {exc}")
                if (eval_dir / "picture_lock_changelist.edl").is_file() and not (
                    eval_dir / "picture_lock_changelist.edl"
                ).read_text(encoding="utf-8").strip():
                    at_invalid_reasons.append("picture_lock_changelist.edl is empty.")
                if (eval_dir / "audio_turnover_spec.md").is_file() and not (
                    eval_dir / "audio_turnover_spec.md"
                ).read_text(encoding="utf-8").strip():
                    at_invalid_reasons.append("audio_turnover_spec.md is empty.")
                if at_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="audio_aaf_turnover_delivery",
                        message=" ".join(at_invalid_reasons),
                        suggested_fix="Regenerate Audio AAF Turnover deliverables via export_audio_turnover_bundle().",
                    ))
                    score -= 2.0
                elif missing_at and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="audio_aaf_turnover_delivery",
                        message=(
                            f"Partial Audio AAF Turnover deliverables on disk ({', '.join(at_items)}); "
                            f"missing: {', '.join(missing_at)}."
                        ),
                        suggested_fix="Run export_audio_turnover_bundle() or export_all_nle_artifacts() to export all PM-FEAT-054 artifacts.",
                        details={"audio_turnover_artifacts": at_items, "missing_artifacts": missing_at},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="audio_aaf_turnover_delivery",
                        message=f"Pro Tools AAF/OMF Audio Turnover deliverables verified on disk: {', '.join(at_items)}.",
                        details={"audio_turnover_artifacts": at_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_at = any(
                        tok in _nle_src
                        for tok in ("export_audio_turnover_bundle", "export_audio_aaf_turnover_bundle", "audio_aaf_turnover.json")
                    )
                except Exception:
                    _nle_has_at = False
                if _nle_has_at:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="audio_aaf_turnover_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-054 Audio AAF Turnover deliverables "
                            "(audio_aaf_turnover.json, pro_tools_track_sheet.csv, picture_lock_changelist.edl, audio_turnover_spec.md)."
                        ),
                        suggested_fix="Run export_audio_turnover_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": at_candidates},
                    ))
                    score -= 1.0

            # Verify Camera, Grip & Electric Equipment Rental deliverables (PM-FEAT-055)
            eq_candidates = [
                "equipment_rental_manifest.json",
                "camera_ge_rental_po.csv",
                "prep_house_checkout_checklist.md",
                "truck_pack_load_sheet.csv",
            ]
            eq_items = [name for name in eq_candidates if (eval_dir / name).is_file()]
            if eq_items:
                missing_eq = [name for name in eq_candidates if name not in eq_items]
                eq_invalid_reasons: List[str] = []
                if (eval_dir / "equipment_rental_manifest.json").is_file():
                    try:
                        eq_doc = json.loads((eval_dir / "equipment_rental_manifest.json").read_text(encoding="utf-8"))
                        eq_lines = eq_doc.get("line_items") if isinstance(eq_doc, dict) else None
                        eq_pkgs = eq_doc.get("scene_packages") if isinstance(eq_doc, dict) else None
                        eq_bays = eq_doc.get("truck_bays") if isinstance(eq_doc, dict) else None
                        eq_vig = eq_doc.get("all_vignette_clear") if isinstance(eq_doc, dict) else None
                        eq_mag = eq_doc.get("all_mag_redundancy_ok") if isinstance(eq_doc, dict) else None
                        eq_spare = eq_doc.get("all_spare_bodies_ok") if isinstance(eq_doc, dict) else None
                        eq_coi = eq_doc.get("coi_cap_ok") if isinstance(eq_doc, dict) else None
                        eq_stat = str(eq_doc.get("checkout_status", "") or "").lower() if isinstance(eq_doc, dict) else ""
                        if (
                            not isinstance(eq_doc, dict)
                            or not isinstance(eq_lines, list)
                            or not eq_lines
                            or not isinstance(eq_pkgs, list)
                            or not eq_pkgs
                            or not isinstance(eq_bays, list)
                            or not eq_bays
                            or eq_vig is False
                            or eq_mag is False
                            or eq_spare is False
                            or eq_coi is False
                            or eq_stat != PrepCheckoutStatusEnum.CLEARED.value
                        ):
                            eq_invalid_reasons.append(
                                "equipment_rental_manifest.json failed line_items/scene_packages/truck_bays non-empty, vignette/mag/spare/COI, or checkout_status==cleared gate."
                            )
                    except Exception as exc:
                        eq_invalid_reasons.append(f"Invalid JSON in equipment_rental_manifest.json: {exc}")
                for csv_name in ("camera_ge_rental_po.csv", "truck_pack_load_sheet.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                eq_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            eq_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "prep_house_checkout_checklist.md").is_file() and not (
                    eval_dir / "prep_house_checkout_checklist.md"
                ).read_text(encoding="utf-8").strip():
                    eq_invalid_reasons.append("prep_house_checkout_checklist.md is empty.")
                if eq_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="equipment_rental_delivery",
                        message=" ".join(eq_invalid_reasons),
                        suggested_fix="Regenerate Equipment Rental deliverables via export_equipment_rental_bundle().",
                    ))
                    score -= 2.0
                elif missing_eq and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="equipment_rental_delivery",
                        message=(
                            f"Partial Equipment Rental deliverables on disk ({', '.join(eq_items)}); "
                            f"missing: {', '.join(missing_eq)}."
                        ),
                        suggested_fix="Run export_equipment_rental_bundle() or export_all_nle_artifacts() to export all PM-FEAT-055 artifacts.",
                        details={"equipment_rental_artifacts": eq_items, "missing_artifacts": missing_eq},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="equipment_rental_delivery",
                        message=f"Equipment Rental & Truck-Pack deliverables verified on disk: {', '.join(eq_items)}.",
                        details={"equipment_rental_artifacts": eq_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_eq = any(
                        tok in _nle_src
                        for tok in ("export_equipment_rental_bundle", "equipment_rental_manifest.json")
                    )
                except Exception:
                    _nle_has_eq = False
                if _nle_has_eq:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="equipment_rental_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-055 Equipment Rental deliverables "
                            "(equipment_rental_manifest.json, camera_ge_rental_po.csv, prep_house_checkout_checklist.md, truck_pack_load_sheet.csv)."
                        ),
                        suggested_fix="Run export_equipment_rental_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": eq_candidates},
                    ))
                    score -= 1.0

            # Verify Casting Roster, HMU Continuity & SAG-AFTRA Residual Ledger deliverables (PM-FEAT-056)
            cast_candidates = [
                "casting_hmu_manifest.json",
                "sag_session_residual_ledger.csv",
                "hmu_continuity_bible.md",
                "talent_call_times_schedule.csv",
            ]
            cast_items = [name for name in cast_candidates if (eval_dir / name).is_file()]
            if cast_items:
                missing_cast = [name for name in cast_candidates if name not in cast_items]
                cast_invalid_reasons: List[str] = []
                if (eval_dir / "casting_hmu_manifest.json").is_file():
                    try:
                        cast_doc = json.loads((eval_dir / "casting_hmu_manifest.json").read_text(encoding="utf-8"))
                        cast_contracts = cast_doc.get("contracts") if isinstance(cast_doc, dict) else None
                        cast_looks = cast_doc.get("hmu_looks") if isinstance(cast_doc, dict) else None
                        cast_scenes = cast_doc.get("scene_casting") if isinstance(cast_doc, dict) else None
                        cast_turn = cast_doc.get("turnaround_ok") if isinstance(cast_doc, dict) else None
                        cast_c2pa = cast_doc.get("all_c2pa_consented") if isinstance(cast_doc, dict) else None
                        cast_stat = str(cast_doc.get("residual_status", "") or "").lower() if isinstance(cast_doc, dict) else ""
                        if (
                            not isinstance(cast_doc, dict)
                            or not isinstance(cast_contracts, list)
                            or not cast_contracts
                            or not isinstance(cast_looks, list)
                            or not cast_looks
                            or not isinstance(cast_scenes, list)
                            or not cast_scenes
                            or cast_turn is False
                            or cast_c2pa is False
                            or cast_stat == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED.value
                        ):
                            cast_invalid_reasons.append(
                                "casting_hmu_manifest.json failed contracts/hmu_looks/scene_casting non-empty, turnaround_ok, all_c2pa_consented, or residual_status gate."
                            )
                    except Exception as exc:
                        cast_invalid_reasons.append(f"Invalid JSON in casting_hmu_manifest.json: {exc}")
                for csv_name in ("sag_session_residual_ledger.csv", "talent_call_times_schedule.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                cast_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            cast_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "hmu_continuity_bible.md").is_file() and not (
                    eval_dir / "hmu_continuity_bible.md"
                ).read_text(encoding="utf-8").strip():
                    cast_invalid_reasons.append("hmu_continuity_bible.md is empty.")
                if cast_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="casting_hmu_delivery",
                        message=" ".join(cast_invalid_reasons),
                        suggested_fix="Regenerate Casting/HMU & SAG Residual deliverables via export_casting_hmu_bundle().",
                    ))
                    score -= 2.0
                elif missing_cast and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="casting_hmu_delivery",
                        message=(
                            f"Partial Casting/HMU deliverables on disk ({', '.join(cast_items)}); "
                            f"missing: {', '.join(missing_cast)}."
                        ),
                        suggested_fix="Run export_casting_hmu_bundle() or export_all_nle_artifacts() to export all PM-FEAT-056 artifacts.",
                        details={"casting_hmu_artifacts": cast_items, "missing_artifacts": missing_cast},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="casting_hmu_delivery",
                        message=f"Casting Roster, HMU & SAG-AFTRA Residual deliverables verified on disk: {', '.join(cast_items)}.",
                        details={"casting_hmu_artifacts": cast_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_cast = any(
                        tok in _nle_src
                        for tok in ("export_casting_hmu_bundle", "casting_hmu_manifest.json")
                    )
                except Exception:
                    _nle_has_cast = False
                if _nle_has_cast:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="casting_hmu_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-056 Casting/HMU deliverables "
                            "(casting_hmu_manifest.json, sag_session_residual_ledger.csv, hmu_continuity_bible.md, talent_call_times_schedule.csv)."
                        ),
                        suggested_fix="Run export_casting_hmu_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": cast_candidates},
                    ))
                    score -= 1.0

            # Verify Temporal Identity Lock & Multi-Clip Consistency QA deliverables (PM-FEAT-057)
            ti_candidates = [
                "temporal_identity_manifest.json",
                "cross_shot_identity_matrix.csv",
                "temporal_retake_triage.md",
                "anchor_lineage_graph.json",
            ]
            ti_items = [name for name in ti_candidates if (eval_dir / name).is_file()]
            if ti_items:
                missing_ti = [name for name in ti_candidates if name not in ti_items]
                ti_invalid_reasons: List[str] = []
                if (eval_dir / "temporal_identity_manifest.json").is_file():
                    try:
                        ti_doc = json.loads((eval_dir / "temporal_identity_manifest.json").read_text(encoding="utf-8"))
                        ti_anchors = ti_doc.get("anchor_budgets") if isinstance(ti_doc, dict) else None
                        ti_scenes = ti_doc.get("scene_specs") if isinstance(ti_doc, dict) else None
                        ti_passed = ti_doc.get("temporal_qa_passed") if isinstance(ti_doc, dict) else None
                        if (
                            not isinstance(ti_doc, dict)
                            or not isinstance(ti_anchors, list)
                            or not ti_anchors
                            or not isinstance(ti_scenes, list)
                            or not ti_scenes
                            or ti_passed is False
                        ):
                            ti_invalid_reasons.append(
                                "temporal_identity_manifest.json failed anchor_budgets/scene_specs non-empty or temporal_qa_passed gate."
                            )
                    except Exception as exc:
                        ti_invalid_reasons.append(f"Invalid JSON in temporal_identity_manifest.json: {exc}")
                if (eval_dir / "cross_shot_identity_matrix.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "cross_shot_identity_matrix.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            ti_invalid_reasons.append("cross_shot_identity_matrix.csv missing data rows.")
                    except Exception as exc:
                        ti_invalid_reasons.append(f"Failed reading cross_shot_identity_matrix.csv: {exc}")
                if (eval_dir / "temporal_retake_triage.md").is_file() and not (
                    eval_dir / "temporal_retake_triage.md"
                ).read_text(encoding="utf-8").strip():
                    ti_invalid_reasons.append("temporal_retake_triage.md is empty.")
                if (eval_dir / "anchor_lineage_graph.json").is_file():
                    try:
                        alg_doc = json.loads((eval_dir / "anchor_lineage_graph.json").read_text(encoding="utf-8"))
                        if not isinstance(alg_doc, dict) or not alg_doc.get("nodes"):
                            ti_invalid_reasons.append("anchor_lineage_graph.json missing nodes.")
                    except Exception as exc:
                        ti_invalid_reasons.append(f"Invalid JSON in anchor_lineage_graph.json: {exc}")
                if ti_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="temporal_identity_delivery",
                        message=" ".join(ti_invalid_reasons),
                        suggested_fix="Regenerate Temporal Identity QA deliverables via export_temporal_identity_bundle().",
                    ))
                    score -= 2.0
                elif missing_ti and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="temporal_identity_delivery",
                        message=(
                            f"Partial Temporal Identity QA deliverables on disk ({', '.join(ti_items)}); "
                            f"missing: {', '.join(missing_ti)}."
                        ),
                        suggested_fix="Run export_temporal_identity_bundle() or export_all_nle_artifacts() to export all PM-FEAT-057 artifacts.",
                        details={"temporal_identity_artifacts": ti_items, "missing_artifacts": missing_ti},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="temporal_identity_delivery",
                        message=f"Temporal Identity Lock & QA deliverables verified on disk: {', '.join(ti_items)}.",
                        details={"temporal_identity_artifacts": ti_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_ti = any(
                        tok in _nle_src
                        for tok in ("export_temporal_identity_bundle", "temporal_identity_manifest.json")
                    )
                except Exception:
                    _nle_has_ti = False
                if _nle_has_ti:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="temporal_identity_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-057 Temporal Identity deliverables "
                            "(temporal_identity_manifest.json, cross_shot_identity_matrix.csv, temporal_retake_triage.md, anchor_lineage_graph.json)."
                        ),
                        suggested_fix="Run export_temporal_identity_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": ti_candidates},
                    ))
                    score -= 1.0

            # Verify Crew Payroll, Union Signatory & Walkie Comms deliverables (PM-FEAT-058)
            crew_candidates = [
                "crew_payroll_comms_manifest.json",
                "crew_deal_memos_overtime.csv",
                "walkie_ifb_channel_plan.csv",
                "crew_wrap_payroll_summary.md",
            ]
            crew_items = [name for name in crew_candidates if (eval_dir / name).is_file()]
            if crew_items:
                missing_crew = [name for name in crew_candidates if name not in crew_items]
                crew_invalid_reasons: List[str] = []
                if (eval_dir / "crew_payroll_comms_manifest.json").is_file():
                    try:
                        crew_doc = json.loads((eval_dir / "crew_payroll_comms_manifest.json").read_text(encoding="utf-8"))
                        crew_memos = crew_doc.get("deal_memos") if isinstance(crew_doc, dict) else None
                        crew_channels = crew_doc.get("walkie_channels") if isinstance(crew_doc, dict) else None
                        crew_scenes = crew_doc.get("scene_crew") if isinstance(crew_doc, dict) else None
                        crew_union = crew_doc.get("union_signatory_parity_ok") if isinstance(crew_doc, dict) else None
                        crew_turn = crew_doc.get("all_turnaround_ok") if isinstance(crew_doc, dict) else None
                        crew_emg = crew_doc.get("emergency_channel_aligned") if isinstance(crew_doc, dict) else None
                        if (
                            not isinstance(crew_doc, dict)
                            or not isinstance(crew_memos, list)
                            or not crew_memos
                            or not isinstance(crew_channels, list)
                            or not crew_channels
                            or not isinstance(crew_scenes, list)
                            or not crew_scenes
                            or crew_union is False
                            or crew_turn is False
                            or crew_emg is False
                        ):
                            crew_invalid_reasons.append(
                                "crew_payroll_comms_manifest.json failed deal_memos/walkie_channels/scene_crew non-empty or union/turnaround/emergency gate."
                            )
                    except Exception as exc:
                        crew_invalid_reasons.append(f"Invalid JSON in crew_payroll_comms_manifest.json: {exc}")
                for csv_name in ("crew_deal_memos_overtime.csv", "walkie_ifb_channel_plan.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                crew_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            crew_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "crew_wrap_payroll_summary.md").is_file() and not (
                    eval_dir / "crew_wrap_payroll_summary.md"
                ).read_text(encoding="utf-8").strip():
                    crew_invalid_reasons.append("crew_wrap_payroll_summary.md is empty.")
                if crew_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="crew_payroll_comms_delivery",
                        message=" ".join(crew_invalid_reasons),
                        suggested_fix="Regenerate Crew Payroll & Walkie Comms deliverables via export_crew_payroll_comms_bundle().",
                    ))
                    score -= 2.0
                elif missing_crew and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="crew_payroll_comms_delivery",
                        message=(
                            f"Partial Crew Payroll & Comms deliverables on disk ({', '.join(crew_items)}); "
                            f"missing: {', '.join(missing_crew)}."
                        ),
                        suggested_fix="Run export_crew_payroll_comms_bundle() or export_all_nle_artifacts() to export all PM-FEAT-058 artifacts.",
                        details={"crew_payroll_comms_artifacts": crew_items, "missing_artifacts": missing_crew},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="crew_payroll_comms_delivery",
                        message=f"Crew Payroll & Walkie Comms deliverables verified on disk: {', '.join(crew_items)}.",
                        details={"crew_payroll_comms_artifacts": crew_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_crew = any(
                        tok in _nle_src
                        for tok in ("export_crew_payroll_comms_bundle", "crew_payroll_comms_manifest.json")
                    )
                except Exception:
                    _nle_has_crew = False
                if _nle_has_crew:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="crew_payroll_comms_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-058 Crew Payroll & Comms deliverables "
                            "(crew_payroll_comms_manifest.json, crew_deal_memos_overtime.csv, walkie_ifb_channel_plan.csv, crew_wrap_payroll_summary.md)."
                        ),
                        suggested_fix="Run export_crew_payroll_comms_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": crew_candidates},
                    ))
                    score -= 1.0

            # Verify Hero Product / SKU Packshot Geometry Lock & PBR Look-Dev deliverables (PM-FEAT-059)
            pk_candidates = [
                "product_packshot_manifest.json",
                "sku_dimensional_scale_matrix.csv",
                "pbr_shader_lookdev.mtl",
                "packshot_qc_brief.md",
            ]
            pk_items = [name for name in pk_candidates if (eval_dir / name).is_file()]
            if pk_items:
                missing_pk = [name for name in pk_candidates if name not in pk_items]
                pk_invalid_reasons: List[str] = []
                if (eval_dir / "product_packshot_manifest.json").is_file():
                    try:
                        pk_doc = json.loads((eval_dir / "product_packshot_manifest.json").read_text(encoding="utf-8"))
                        pk_skus = pk_doc.get("sku_catalog") if isinstance(pk_doc, dict) else None
                        pk_shaders = pk_doc.get("pbr_shaders") if isinstance(pk_doc, dict) else None
                        pk_locks = pk_doc.get("scene_locks") if isinstance(pk_doc, dict) else None
                        pk_ocr = pk_doc.get("ocr_legibility_passed") if isinstance(pk_doc, dict) else None
                        pk_drift = float(pk_doc.get("max_scale_drift_pct", 0.0) or 0.0) if isinstance(pk_doc, dict) else 99.0
                        if (
                            not isinstance(pk_doc, dict)
                            or not isinstance(pk_skus, list)
                            or not pk_skus
                            or not isinstance(pk_shaders, list)
                            or not pk_shaders
                            or not isinstance(pk_locks, list)
                            or not pk_locks
                            or pk_ocr is False
                            or pk_drift > 5.0
                        ):
                            pk_invalid_reasons.append(
                                "product_packshot_manifest.json failed sku_catalog/pbr_shaders/scene_locks non-empty or OCR/scale-drift gate."
                            )
                    except Exception as exc:
                        pk_invalid_reasons.append(f"Invalid JSON in product_packshot_manifest.json: {exc}")
                if (eval_dir / "sku_dimensional_scale_matrix.csv").is_file():
                    try:
                        csv_lines = [
                            ln.strip()
                            for ln in (eval_dir / "sku_dimensional_scale_matrix.csv").read_text(encoding="utf-8").splitlines()
                            if ln.strip()
                        ]
                        if len(csv_lines) < 2:
                            pk_invalid_reasons.append("sku_dimensional_scale_matrix.csv missing data rows.")
                    except Exception as exc:
                        pk_invalid_reasons.append(f"Failed reading sku_dimensional_scale_matrix.csv: {exc}")
                if (eval_dir / "pbr_shader_lookdev.mtl").is_file():
                    mtl_txt = (eval_dir / "pbr_shader_lookdev.mtl").read_text(encoding="utf-8").strip()
                    if not mtl_txt or "newmtl " not in mtl_txt:
                        pk_invalid_reasons.append("pbr_shader_lookdev.mtl missing Wavefront newmtl definitions.")
                if (eval_dir / "packshot_qc_brief.md").is_file() and not (
                    eval_dir / "packshot_qc_brief.md"
                ).read_text(encoding="utf-8").strip():
                    pk_invalid_reasons.append("packshot_qc_brief.md is empty.")
                if pk_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="product_packshot_delivery",
                        message=" ".join(pk_invalid_reasons),
                        suggested_fix="Regenerate Product Packshot Look-Dev deliverables via export_product_packshot_bundle().",
                    ))
                    score -= 2.0
                elif missing_pk and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="product_packshot_delivery",
                        message=(
                            f"Partial Product Packshot Look-Dev deliverables on disk ({', '.join(pk_items)}); "
                            f"missing: {', '.join(missing_pk)}."
                        ),
                        suggested_fix="Run export_product_packshot_bundle() or export_all_nle_artifacts() to export all PM-FEAT-059 artifacts.",
                        details={"product_packshot_artifacts": pk_items, "missing_artifacts": missing_pk},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="product_packshot_delivery",
                        message=f"Product Packshot Look-Dev deliverables verified on disk: {', '.join(pk_items)}.",
                        details={"product_packshot_artifacts": pk_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_pk = any(
                        tok in _nle_src
                        for tok in ("export_product_packshot_bundle", "product_packshot_manifest.json")
                    )
                except Exception:
                    _nle_has_pk = False
                if _nle_has_pk:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="product_packshot_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-059 Product Packshot deliverables "
                            "(product_packshot_manifest.json, sku_dimensional_scale_matrix.csv, pbr_shader_lookdev.mtl, packshot_qc_brief.md)."
                        ),
                        suggested_fix="Run export_product_packshot_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": pk_candidates},
                    ))
                    score -= 1.0

            # Verify Commercial Cash-Flow Milestone, PO Encumbrance & Tax-Incentive Rebate deliverables (PM-FEAT-060)
            fin_candidates = [
                "production_finance_manifest.json",
                "po_encumbrance_ledger.csv",
                "milestone_invoice_schedule.csv",
                "cashflow_ledger_qbo.iif",
                "tax_incentive_rebate_report.md",
            ]
            fin_items = [name for name in fin_candidates if (eval_dir / name).is_file()]
            if fin_items:
                missing_fin = [name for name in fin_candidates if name not in fin_items]
                fin_invalid_reasons: List[str] = []
                if (eval_dir / "production_finance_manifest.json").is_file():
                    try:
                        fin_doc = json.loads((eval_dir / "production_finance_manifest.json").read_text(encoding="utf-8"))
                        fin_ms = fin_doc.get("milestones") if isinstance(fin_doc, dict) else None
                        fin_pos = fin_doc.get("po_ledger") if isinstance(fin_doc, dict) else None
                        fin_scs = fin_doc.get("scene_allocations") if isinstance(fin_doc, dict) else None
                        fin_liq = fin_doc.get("liquidity_positive") if isinstance(fin_doc, dict) else None
                        fin_trough = float(fin_doc.get("min_cash_trough_usd", 0.0) or 0.0) if isinstance(fin_doc, dict) else -1.0
                        fin_po_tot = float(fin_doc.get("total_po_committed_usd", 0.0) or 0.0) if isinstance(fin_doc, dict) else 0.0
                        fin_aicp_tot = float(fin_doc.get("aicp_grand_total_usd", 0.0) or 0.0) if isinstance(fin_doc, dict) else 0.0
                        if (
                            not isinstance(fin_doc, dict)
                            or not isinstance(fin_ms, list)
                            or not fin_ms
                            or not isinstance(fin_pos, list)
                            or not fin_pos
                            or not isinstance(fin_scs, list)
                            or not fin_scs
                            or fin_liq is False
                            or fin_trough < 0.0
                            or (fin_aicp_tot > 0.0 and fin_po_tot > fin_aicp_tot + 0.01)
                        ):
                            fin_invalid_reasons.append(
                                "production_finance_manifest.json failed milestones/po_ledger/scene_allocations non-empty or liquidity/PO-cap gate."
                            )
                    except Exception as exc:
                        fin_invalid_reasons.append(f"Invalid JSON in production_finance_manifest.json: {exc}")
                for csv_name in ("po_encumbrance_ledger.csv", "milestone_invoice_schedule.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                fin_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            fin_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "cashflow_ledger_qbo.iif").is_file():
                    iif_txt = (eval_dir / "cashflow_ledger_qbo.iif").read_text(encoding="utf-8").strip()
                    if not iif_txt or "!TRNS" not in iif_txt:
                        fin_invalid_reasons.append("cashflow_ledger_qbo.iif missing QuickBooks !TRNS records.")
                if (eval_dir / "tax_incentive_rebate_report.md").is_file() and not (
                    eval_dir / "tax_incentive_rebate_report.md"
                ).read_text(encoding="utf-8").strip():
                    fin_invalid_reasons.append("tax_incentive_rebate_report.md is empty.")
                if fin_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="production_finance_delivery",
                        message=" ".join(fin_invalid_reasons),
                        suggested_fix="Regenerate Production Finance & Tax-Rebate deliverables via export_production_finance_bundle().",
                    ))
                    score -= 2.0
                elif missing_fin and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="production_finance_delivery",
                        message=(
                            f"Partial Production Finance deliverables on disk ({', '.join(fin_items)}); "
                            f"missing: {', '.join(missing_fin)}."
                        ),
                        suggested_fix="Run export_production_finance_bundle() or export_all_nle_artifacts() to export all PM-FEAT-060 artifacts.",
                        details={"production_finance_artifacts": fin_items, "missing_artifacts": missing_fin},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="production_finance_delivery",
                        message=f"Production Finance & Tax-Rebate deliverables verified on disk: {', '.join(fin_items)}.",
                        details={"production_finance_artifacts": fin_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_fin = any(
                        tok in _nle_src
                        for tok in ("export_production_finance_bundle", "production_finance_manifest.json")
                    )
                except Exception:
                    _nle_has_fin = False
                if _nle_has_fin:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="production_finance_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-060 Production Finance deliverables "
                            "(production_finance_manifest.json, po_encumbrance_ledger.csv, milestone_invoice_schedule.csv, cashflow_ledger_qbo.iif, tax_incentive_rebate_report.md)."
                        ),
                        suggested_fix="Run export_production_finance_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": fin_candidates},
                    ))
                    score -= 1.0

            # Verify Stunt Rigging & Practical SFX Physics deliverables (PM-FEAT-061)
            stunt_candidates = [
                "stunt_sfx_manifest.json",
                "rigging_load_physics.csv",
                "sfx_cue_trigger_sheet.csv",
                "stunt_coordinator_tech_plan.md",
            ]
            stunt_items = [name for name in stunt_candidates if (eval_dir / name).is_file()]
            if stunt_items:
                missing_stunt = [name for name in stunt_candidates if name not in stunt_items]
                stunt_invalid_reasons: List[str] = []
                if (eval_dir / "stunt_sfx_manifest.json").is_file():
                    try:
                        st_doc = json.loads((eval_dir / "stunt_sfx_manifest.json").read_text(encoding="utf-8"))
                        st_scs = st_doc.get("scene_specs") if isinstance(st_doc, dict) else None
                        st_rigs = st_doc.get("rigging_loads") if isinstance(st_doc, dict) else None
                        st_cues = st_doc.get("sfx_cues") if isinstance(st_doc, dict) else None
                        st_clr = st_doc.get("all_physics_cleared") if isinstance(st_doc, dict) else None
                        st_wll = _v231_float_or_fail(st_doc.get("min_wll_safety_factor"), 0.0) if isinstance(st_doc, dict) else 0.0
                        st_haze = _v231_float_or_fail(st_doc.get("peak_haze_mg_m3"), 99.0) if isinstance(st_doc, dict) else 99.0
                        st_sync = _v231_float_or_fail(st_doc.get("max_sync_tolerance_ms"), 999.0) if isinstance(st_doc, dict) else 999.0
                        st_bad_scene_sync = [
                            sp.get("scene_number", "?")
                            for sp in (st_scs if isinstance(st_scs, list) else [])
                            if not isinstance(sp, dict) or _v231_float_or_fail(sp.get("sync_tolerance_ms"), 999.0) > 20.0
                        ]
                        st_bad_cue_sync = [
                            cu.get("cue_id", "CUE")
                            for cu in (st_cues if isinstance(st_cues, list) else [])
                            if not isinstance(cu, dict) or _v231_float_or_fail(cu.get("sync_tolerance_ms"), 999.0) > 20.0
                        ]
                        if (
                            not isinstance(st_doc, dict)
                            or not isinstance(st_scs, list)
                            or not st_scs
                            or not isinstance(st_rigs, list)
                            or not st_rigs
                            or not isinstance(st_cues, list)
                            or not st_cues
                            or st_clr is not True
                            or st_wll < 10.0
                            or st_haze > 5.0
                            or st_sync > 20.0
                            or bool(st_bad_scene_sync)
                            or bool(st_bad_cue_sync)
                        ):
                            stunt_invalid_reasons.append(
                                "stunt_sfx_manifest.json failed scene_specs/rigging_loads/sfx_cues non-empty or WLL>=10.0x / OSHA haze<=5.0mg/m3 / sync_tolerance<=20.0ms gate."
                            )
                    except Exception as exc:
                        stunt_invalid_reasons.append(f"Invalid JSON in stunt_sfx_manifest.json: {exc}")
                for csv_name in ("rigging_load_physics.csv", "sfx_cue_trigger_sheet.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                stunt_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            stunt_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "stunt_coordinator_tech_plan.md").is_file() and not (
                    eval_dir / "stunt_coordinator_tech_plan.md"
                ).read_text(encoding="utf-8").strip():
                    stunt_invalid_reasons.append("stunt_coordinator_tech_plan.md is empty.")
                if stunt_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="stunt_sfx_delivery",
                        message=" ".join(stunt_invalid_reasons),
                        suggested_fix="Regenerate Stunt Rigging & Practical SFX deliverables via export_stunt_sfx_bundle().",
                    ))
                    score -= 2.0
                elif missing_stunt and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="stunt_sfx_delivery",
                        message=(
                            f"Partial Stunt & Practical SFX deliverables on disk ({', '.join(stunt_items)}); "
                            f"missing: {', '.join(missing_stunt)}."
                        ),
                        suggested_fix="Run export_stunt_sfx_bundle() or export_all_nle_artifacts() to export all PM-FEAT-061 artifacts.",
                        details={"stunt_sfx_artifacts": stunt_items, "missing_artifacts": missing_stunt},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="stunt_sfx_delivery",
                        message=f"Stunt Rigging & Practical SFX Physics deliverables verified on disk: {', '.join(stunt_items)}.",
                        details={"stunt_sfx_artifacts": stunt_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_stunt = any(
                        tok in _nle_src
                        for tok in ("export_stunt_sfx_bundle", "stunt_sfx_manifest.json")
                    )
                except Exception:
                    _nle_has_stunt = False
                if _nle_has_stunt:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="stunt_sfx_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-061 Stunt Rigging & Practical SFX deliverables "
                            "(stunt_sfx_manifest.json, rigging_load_physics.csv, sfx_cue_trigger_sheet.csv, stunt_coordinator_tech_plan.md)."
                        ),
                        suggested_fix="Run export_stunt_sfx_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": stunt_candidates},
                    ))
                    score -= 1.0

            # Verify Creative Attention, Visual Saliency & ABCD Hook-Retention deliverables (PM-FEAT-062)
            attn_candidates = [
                "attention_saliency_manifest.json",
                "saliency_fixation_heatmap.csv",
                "abcd_hook_scorecard.csv",
                "creative_attention_brief.md",
            ]
            attn_items = [name for name in attn_candidates if (eval_dir / name).is_file()]
            if attn_items:
                missing_attn = [name for name in attn_candidates if name not in attn_items]
                attn_invalid_reasons: List[str] = []
                if (eval_dir / "attention_saliency_manifest.json").is_file():
                    try:
                        at_doc = json.loads((eval_dir / "attention_saliency_manifest.json").read_text(encoding="utf-8"))
                        at_scs = at_doc.get("scene_specs") if isinstance(at_doc, dict) else None
                        at_pts = at_doc.get("fixation_points") if isinstance(at_doc, dict) else None
                        at_clr = at_doc.get("all_attention_cleared") if isinstance(at_doc, dict) else None
                        at_hook = _v231_float_or_fail(at_doc.get("hook_3s_score"), 0.0) if isinstance(at_doc, dict) else 0.0
                        at_fix = _v231_float_or_fail(at_doc.get("mean_brand_fixation_pct"), 0.0) if isinstance(at_doc, dict) else 0.0
                        at_clut = _v231_float_or_fail(at_doc.get("max_cognitive_clutter_idx"), 100.0) if isinstance(at_doc, dict) else 100.0
                        at_sac = _v231_float_or_fail(at_doc.get("max_saccade_jump_norm"), 9.0) if isinstance(at_doc, dict) else 9.0
                        at_mode_b = str(at_doc.get("storytelling_mode", "") or "") == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value if isinstance(at_doc, dict) else False
                        at_sac_cap = 0.25 if at_mode_b else 0.45
                        if (
                            not isinstance(at_doc, dict)
                            or not isinstance(at_scs, list)
                            or not at_scs
                            or not isinstance(at_pts, list)
                            or not at_pts
                            or at_clr is not True
                            or at_hook < 72.0
                            or at_fix < 22.0
                            or at_clut > 68.0
                            or at_sac > at_sac_cap + 1e-6
                        ):
                            attn_invalid_reasons.append(
                                "attention_saliency_manifest.json failed scene_specs/fixation_points non-empty or hook>=72 / fixation>=22% / clutter<=68 / saccade gate."
                            )
                    except Exception as exc:
                        attn_invalid_reasons.append(f"Invalid JSON in attention_saliency_manifest.json: {exc}")
                for csv_name in ("saliency_fixation_heatmap.csv", "abcd_hook_scorecard.csv"):
                    if (eval_dir / csv_name).is_file():
                        try:
                            csv_lines = [
                                ln.strip()
                                for ln in (eval_dir / csv_name).read_text(encoding="utf-8").splitlines()
                                if ln.strip()
                            ]
                            if len(csv_lines) < 2:
                                attn_invalid_reasons.append(f"{csv_name} missing data rows.")
                        except Exception as exc:
                            attn_invalid_reasons.append(f"Failed reading {csv_name}: {exc}")
                if (eval_dir / "creative_attention_brief.md").is_file() and not (
                    eval_dir / "creative_attention_brief.md"
                ).read_text(encoding="utf-8").strip():
                    attn_invalid_reasons.append("creative_attention_brief.md is empty.")
                if attn_invalid_reasons:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="attention_saliency_delivery",
                        message=" ".join(attn_invalid_reasons),
                        suggested_fix="Regenerate Creative Attention & Visual Saliency deliverables via export_attention_saliency_bundle().",
                    ))
                    score -= 2.0
                elif missing_attn and has_full_nle_exports:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="attention_saliency_delivery",
                        message=(
                            f"Partial Creative Attention & Saliency deliverables on disk ({', '.join(attn_items)}); "
                            f"missing: {', '.join(missing_attn)}."
                        ),
                        suggested_fix="Run export_attention_saliency_bundle() or export_all_nle_artifacts() to export all PM-FEAT-062 artifacts.",
                        details={"attention_saliency_artifacts": attn_items, "missing_artifacts": missing_attn},
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="attention_saliency_delivery",
                        message=f"Creative Attention, Visual Saliency & ABCD deliverables verified on disk: {', '.join(attn_items)}.",
                        details={"attention_saliency_artifacts": attn_items},
                    ))
            elif has_full_nle_exports:
                try:
                    import inspect
                    from omni_director.tools import nle_export as _nle_mod
                    _nle_src = inspect.getsource(_nle_mod.export_all_nle_artifacts)
                    _nle_has_attn = any(
                        tok in _nle_src
                        for tok in ("export_attention_saliency_bundle", "attention_saliency_manifest.json")
                    )
                except Exception:
                    _nle_has_attn = False
                if _nle_has_attn:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="attention_saliency_delivery",
                        message=(
                            "NLE exports present on disk without PM-FEAT-062 Creative Attention & Saliency deliverables "
                            "(attention_saliency_manifest.json, saliency_fixation_heatmap.csv, abcd_hook_scorecard.csv, creative_attention_brief.md)."
                        ),
                        suggested_fix="Run export_attention_saliency_bundle() or export_all_nle_artifacts().",
                        details={"missing_artifacts": attn_candidates},
                    ))
                    score -= 1.0

        # Verify PM-FEAT-023 & PM-FEAT-024 schema specs when attached to bible/bundle
        blocking_spec = getattr(bible, "master_continuity_blocking", None)
        if blocking_spec is not None:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="continuity_blocking_schema",
                message=(
                    f"MasterContinuityBlockingSpec verified ({len(getattr(blocking_spec, 'scene_blockings', []) or [])} scenes, "
                    f"continuity_passed={bool(getattr(blocking_spec, 'continuity_passed', True))})."
                ),
                details={"scene_count": len(getattr(blocking_spec, "scene_blockings", []) or [])},
            ))

        review_spec = getattr(bible, "master_client_review", None)
        if review_spec is not None:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="client_review_schema",
                message=(
                    f"MasterClientReviewSpec verified ({len(getattr(review_spec, 'scene_reviews', []) or [])} scenes, "
                    f"ready_for_live_render={bool(getattr(review_spec, 'ready_for_live_render', True))})."
                ),
                details={"scene_count": len(getattr(review_spec, "scene_reviews", []) or [])},
            ))

        # Verify PM-FEAT-025 & PM-FEAT-026 schema specs when attached to bible/bundle
        c2pa_spec = getattr(bible, "master_c2pa_provenance", None)
        if c2pa_spec is not None:
            if not getattr(c2pa_spec, "manifest_id", "") or not getattr(c2pa_spec, "c2pa_spec_version", ""):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="c2pa_provenance_schema",
                    message="MasterC2paProvenanceSpec is missing required manifest_id or c2pa_spec_version.",
                    suggested_fix="Hydrate master_c2pa_provenance via get_domain_c2pa_provenance_spec().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="c2pa_provenance_schema",
                    message=(
                        f"MasterC2paProvenanceSpec verified (C2PA v{getattr(c2pa_spec, 'c2pa_spec_version', '2.1')}, "
                        f"{len(getattr(c2pa_spec, 'scene_provenances', []) or [])} scenes, "
                        f"manifest_signed={bool(getattr(c2pa_spec, 'manifest_signed', True))})."
                    ),
                    details={"scene_count": len(getattr(c2pa_spec, "scene_provenances", []) or [])},
                ))

        safety_spec = getattr(bible, "master_safety_risk", None)
        if safety_spec is not None:
            if not getattr(safety_spec, "jsa_document_id", "") or not getattr(safety_spec, "standby_emergency", None):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="safety_risk_schema",
                    message="MasterSafetyRiskSpec is missing required jsa_document_id or standby_emergency protocol.",
                    suggested_fix="Hydrate master_safety_risk via get_domain_safety_risk_spec().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="safety_risk_schema",
                    message=(
                        f"MasterSafetyRiskSpec verified ({len(getattr(safety_spec, 'scene_safety_specs', []) or [])} scenes, "
                        f"hazards={getattr(safety_spec, 'total_hazards_identified', 0)}, "
                        f"open_holds={getattr(safety_spec, 'open_holds_count', 0)})."
                    ),
                    details={"scene_count": len(getattr(safety_spec, "scene_safety_specs", []) or [])},
                ))

        # Verify PM-FEAT-027 & PM-FEAT-028 schema specs when attached to bible/bundle
        loc_spec = getattr(bible, "localization_manifest", None)
        if loc_spec is not None:
            loc_locales = getattr(loc_spec, "target_locales", None) or []
            loc_territories = getattr(loc_spec, "territories", None) or []
            if not loc_locales or not loc_territories:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="localization_adr_schema",
                    message="LocalizationManifestSpec is missing required target_locales or territories.",
                    suggested_fix="Hydrate localization_manifest via compile_localization_manifest(bible).",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="localization_adr_schema",
                    message=(
                        f"LocalizationManifestSpec verified ({len(loc_territories)} territories, "
                        f"{len(getattr(loc_spec, 'adr_cues', []) or [])} ADR cues, "
                        f"broadcast_ready={bool(getattr(loc_spec, 'broadcast_ready', True))})."
                    ),
                    details={"territory_count": len(loc_territories), "target_locales": list(loc_locales)},
                ))

        spot_spec = getattr(bible, "spotting_manifest", None)
        if spot_spec is not None:
            spot_bpm = float(getattr(spot_spec, "tempo_bpm", 0.0) or 0.0)
            spot_grid = getattr(spot_spec, "beat_grid_tc", None) or []
            if spot_bpm <= 0.0 or not spot_grid:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="spotting_manifest_schema",
                    message="SpottingManifestSpec is missing valid tempo_bpm or beat_grid_tc.",
                    suggested_fix="Hydrate spotting_manifest via build_spotting_manifest(bible, fps=24).",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="spotting_manifest_schema",
                    message=(
                        f"SpottingManifestSpec verified ({spot_bpm:.1f} BPM, "
                        f"{len(getattr(spot_spec, 'bridges', []) or [])} bridges, "
                        f"{len(getattr(spot_spec, 'spotting_cues', []) or [])} cues)."
                    ),
                    details={
                        "tempo_bpm": spot_bpm,
                        "bridge_count": len(getattr(spot_spec, "bridges", []) or []),
                        "cue_count": len(getattr(spot_spec, "spotting_cues", []) or []),
                    },
                ))

        # Verify PM-FEAT-029 & PM-FEAT-030 schema specs when attached to bible/bundle
        s3d_spec = getattr(bible, "master_s3d_spec", None)
        if s3d_spec is not None:
            if not getattr(s3d_spec, "baseline_interaxial_mm", 0.0) or not getattr(s3d_spec, "max_parallax_budget_pct", 0.0):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="s3d_spec_schema",
                    message="MasterSpatialVideoSpec is missing required properties.",
                    suggested_fix="Hydrate master_s3d_spec via get_domain_s3d_spec().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="s3d_spec_schema",
                    message=(
                        f"MasterSpatialVideoSpec verified ({len(getattr(s3d_spec, 'scene_specs', []) or [])} scenes, "
                        f"comfort_audit_passed={bool(getattr(s3d_spec, 'comfort_audit_passed', True))})."
                    ),
                    details={"scene_count": len(getattr(s3d_spec, "scene_specs", []) or [])},
                ))

        ad_spec = getattr(bible, "master_accessibility_spec", None)
        if ad_spec is not None:
            if not getattr(ad_spec, "target_audience", "") or not getattr(ad_spec, "standard", ""):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="accessibility_ad_schema",
                    message="MasterAccessibilitySpec is missing required target_audience or standard.",
                    suggested_fix="Hydrate master_accessibility_spec via get_domain_accessibility_spec().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="accessibility_ad_schema",
                    message=(
                        f"MasterAccessibilitySpec verified ({len(getattr(ad_spec, 'scene_profiles', []) or [])} scenes, "
                        f"all_scenes_cvaa_compliant={bool(getattr(ad_spec, 'all_scenes_cvaa_compliant', True))})."
                    ),
                    details={"scene_count": len(getattr(ad_spec, "scene_profiles", []) or [])},
                ))

        # Verify PM-FEAT-031 & PM-FEAT-032 schema specs when attached to bible/bundle
        wp_bible = getattr(bible, "master_wardrobe_prop_bible", None)
        if wp_bible is not None:
            if not getattr(wp_bible, "bible_id", ""):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="wardrobe_prop_schema",
                    message="MasterWardrobePropBible is missing required bible_id.",
                    suggested_fix="Hydrate master_wardrobe_prop_bible via compile_wardrobe_prop_bible() or get_domain_wardrobe_prop_spec().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="wardrobe_prop_schema",
                    message=(
                        f"MasterWardrobePropBible verified ({len(getattr(wp_bible, 'scene_art_specs', []) or [])} scenes, "
                        f"looks={getattr(wp_bible, 'total_looks', 1)}, hero_props={getattr(wp_bible, 'total_hero_props', 0)}, "
                        f"pull_list_ready={bool(getattr(wp_bible, 'pull_list_ready', True))})."
                    ),
                    details={"scene_count": len(getattr(wp_bible, "scene_art_specs", []) or [])},
                ))

        econ_spec = getattr(bible, "master_render_economics_spec", None)
        if econ_spec is not None:
            is_dry_run = bundle is None or str(getattr(bundle, "mode", "dry-run") or "dry-run").lower() == "dry-run"
            dry_run_billable = float(getattr(econ_spec, "dry_run_billable_usd", 0.0) or 0.0)
            model_rates = list(getattr(econ_spec, "model_rates", None) or [])
            invalid_rate_models: List[str] = []
            for rate in model_rates:
                m_id = str(getattr(rate, "model_id", "") or "")
                try:
                    validate_model_identifier(m_id, "master_render_economics_spec.model_rates.model_id")
                except Exception:
                    invalid_rate_models.append(m_id or "<empty>")
            if invalid_rate_models:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="render_economics_model_matrix",
                    message=(
                        f"Forbidden or unapproved model ID(s) in master_render_economics_spec.model_rates: "
                        f"{', '.join(invalid_rate_models)}."
                    ),
                    suggested_fix="Use strictly approved 2026 Gemini Model Matrix IDs via get_2026_model_matrix_rates().",
                ))
                score -= 5.0
            elif not model_rates:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="render_economics_schema",
                    message="MasterRenderEconomicsManifest has empty model_rates table.",
                    suggested_fix="Populate model_rates via get_2026_model_matrix_rates().",
                ))
                score -= 2.0
            elif is_dry_run and dry_run_billable != 0.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="render_economics_dry_run_billing",
                    message=f"Dry-run MasterRenderEconomicsManifest reports non-zero dry_run_billable_usd=${dry_run_billable:.2f} (must be $0.00).",
                    suggested_fix="Enforce dry_run_billable_usd == 0.0 in dry-run simulation mode.",
                ))
                score -= 3.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="render_economics_schema",
                    message=(
                        f"MasterRenderEconomicsManifest verified ({len(model_rates)} 2026 model rates, "
                        f"dry_run_billable_usd=${dry_run_billable:.2f}, "
                        f"takes={getattr(econ_spec, 'total_planned_takes', 0)})."
                    ),
                    details={
                        "model_rate_ids": [getattr(r, "model_id", "") for r in model_rates],
                        "dry_run_billable_usd": dry_run_billable,
                    },
                ))

        # Verify PM-FEAT-033 & PM-FEAT-034 schema specs when attached to bible/bundle
        gfx_spec = getattr(bible, "master_motion_graphics", None)
        if gfx_spec is not None:
            if not getattr(gfx_spec, "primary_typeface", "") or not getattr(gfx_spec, "secondary_typeface", "") or getattr(gfx_spec, "endcard", None) is None:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="motion_graphics_schema",
                    message="MasterMotionGraphicsManifest is missing required primary_typeface, secondary_typeface, or endcard.",
                    suggested_fix="Hydrate master_motion_graphics via compile_motion_graphics_manifest() or get_domain_motion_graphics_spec().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="motion_graphics_schema",
                    message=(
                        f"MasterMotionGraphicsManifest verified ({getattr(gfx_spec, 'total_cues_count', 0)} cues, "
                        f"max_wpm={float(getattr(gfx_spec, 'max_wpm_detected', 0.0) or 0.0):.1f}, "
                        f"all_safe_zones_cleared={bool(getattr(gfx_spec, 'all_safe_zones_cleared', True))}, "
                        f"legal_supers_compliant={bool(getattr(gfx_spec, 'legal_supers_compliant', True))})."
                    ),
                    details={
                        "total_cues_count": getattr(gfx_spec, "total_cues_count", 0),
                        "max_wpm_detected": float(getattr(gfx_spec, "max_wpm_detected", 0.0) or 0.0),
                    },
                ))

        otio_spec = getattr(bible, "master_otio_coherence", None)
        if otio_spec is not None:
            otio_schema = str(getattr(otio_spec, "schema_version", "") or "")
            otio_tracks = list(getattr(otio_spec, "tracks", None) or [])
            otio_sha = str(getattr(otio_spec, "otio_sha256", "") or "")
            sha_ok = bool(re.fullmatch(r"[0-9a-f]{64}", otio_sha.lower()))
            if otio_schema != "OTIO_0.16_COMPAT" or len(otio_tracks) != 7 or not sha_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="otio_coherence_schema",
                    message=(
                        f"MasterOtioCoherenceManifest failed FDE contract check "
                        f"(schema_version={otio_schema!r}, tracks={len(otio_tracks)}, sha256_valid={sha_ok})."
                    ),
                    suggested_fix="Hydrate master_otio_coherence via compile_otio_coherence_manifest() or get_domain_otio_coherence_spec().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="otio_coherence_schema",
                    message=(
                        f"MasterOtioCoherenceManifest verified ({otio_schema}, 7 tracks, "
                        f"otio_sha256={otio_sha[:12]}..., coherence_score={float(getattr(otio_spec, 'coherence_score', 100.0) or 0.0):.1f}, "
                        f"shoot_day_ready={bool(getattr(otio_spec, 'shoot_day_ready', True))})."
                    ),
                    details={
                        "schema_version": otio_schema,
                        "track_count": len(otio_tracks),
                        "otio_sha256_prefix": otio_sha[:12],
                    },
                ))

        # Verify PM-FEAT-035 (Live-Render Jobs) & PM-FEAT-036 (Pitch Treatment) schema presence & 2026 Model Matrix
        rj_spec = getattr(bible, "master_render_jobs", None)
        if rj_spec is not None:
            rj_jobs = list(getattr(rj_spec, "jobs", None) or [])
            invalid_rj_models: List[str] = []
            for job in rj_jobs:
                m_id = str(getattr(job, "model_id", "") or "")
                try:
                    validate_model_identifier(m_id, "master_render_jobs.jobs.model_id")
                except Exception:
                    invalid_rj_models.append(m_id or "<empty>")
            if invalid_rj_models:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="render_jobs_model_matrix",
                    message=(
                        f"Forbidden or unapproved model ID(s) in master_render_jobs.jobs: "
                        f"{', '.join(invalid_rj_models)}."
                    ),
                    suggested_fix="Use strictly approved 2026 Gemini Model Matrix IDs (gemini-omni-1.1-flash-preview).",
                ))
                score -= 5.0
            elif not rj_jobs:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="render_jobs_schema",
                    message="MasterRenderJobManifest has empty jobs list.",
                    suggested_fix="Hydrate master_render_jobs via compile_render_job_manifest().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="render_jobs_schema",
                    message=(
                        f"MasterRenderJobManifest verified ({len(rj_jobs)} job(s), 2026 Model Matrix compliant, "
                        f"overall_qa_score={float(getattr(rj_spec, 'overall_qa_score', 95.0) or 0.0):.1f}, "
                        f"assembly_ready={bool(getattr(rj_spec, 'assembly_ready', True))})."
                    ),
                    details={
                        "jobs_count": len(rj_jobs),
                        "model_ids": sorted({str(getattr(j, "model_id", "")) for j in rj_jobs}),
                        "overall_qa_score": float(getattr(rj_spec, "overall_qa_score", 95.0) or 0.0),
                    },
                ))

        pt_spec = getattr(bible, "master_pitch_treatment", None)
        if pt_spec is not None:
            pt_id = str(getattr(pt_spec, "treatment_id", "") or "").strip()
            pt_slides = list(getattr(pt_spec, "slides", None) or [])
            if not pt_id or not pt_slides:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="pitch_treatment_schema",
                    message="MasterPitchTreatmentSpec is missing treatment_id or slides.",
                    suggested_fix="Hydrate master_pitch_treatment via compile_pitch_treatment().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="pitch_treatment_schema",
                    message=(
                        f"MasterPitchTreatmentSpec verified (id={pt_id}, {len(pt_slides)} board(s), "
                        f"domain={getattr(pt_spec, 'domain_archetype', 'general')})."
                    ),
                    details={
                        "treatment_id": pt_id,
                        "slides_count": len(pt_slides),
                    },
                ))

        # Verify PM-FEAT-037 (SMPTE IMF & DCI DCP) & PM-FEAT-038 (Voice Casting & Ducking) schemas
        imf_spec = getattr(bible, "master_imf_dcp", None)
        if imf_spec is not None:
            imf_assets = list(getattr(imf_spec, "assets", None) or [])
            imf_cpls = list(getattr(imf_spec, "cpls", None) or [])
            bad_digests = [
                str(getattr(a, "asset_uuid", "") or "")
                for a in imf_assets
                if not re.fullmatch(r"[0-9a-fA-F]{64}", str(getattr(a, "sha256_digest", "") or ""))
            ]
            if not imf_assets or not imf_cpls or bad_digests:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="imf_dcp_schema",
                    message=(
                        f"MasterImfDcpManifest invalid (assets={len(imf_assets)}, cpls={len(imf_cpls)}, "
                        f"invalid_sha256_assets={bad_digests[:3]})."
                    ),
                    suggested_fix="Hydrate master_imf_dcp via compile_imf_dcp_manifest() with 64-char SHA-256 track digests.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="imf_dcp_schema",
                    message=(
                        f"MasterImfDcpManifest verified (pkg={getattr(imf_spec, 'package_id', '')}, "
                        f"assets={len(imf_assets)} with 64-char SHA-256 digests, cpls={len(imf_cpls)})."
                    ),
                    details={
                        "package_id": str(getattr(imf_spec, "package_id", "")),
                        "assets_count": len(imf_assets),
                        "cpls_count": len(imf_cpls),
                    },
                ))

        vd_spec = getattr(bible, "master_voice_ducking", None)
        if vd_spec is not None:
            vd_roster = list(getattr(vd_spec, "casting_roster", None) or [])
            vd_scenes = list(getattr(vd_spec, "scene_profiles", None) or [])
            non_mono_scenes: List[int] = []
            total_kfs = 0
            for sp in vd_scenes:
                kfs = list(getattr(sp, "ducking_keyframes", None) or [])
                total_kfs += len(kfs)
                times = [float(getattr(kf, "time_sec", 0.0) or 0.0) for kf in kfs]
                if any(t < 0.0 for t in times) or any(times[i] > times[i + 1] for i in range(len(times) - 1)):
                    non_mono_scenes.append(int(getattr(sp, "scene_index", 0) or 0))
            if not vd_roster or non_mono_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="voice_ducking_schema",
                    message=(
                        f"MasterVoiceDuckingManifest invalid (casting_roster={len(vd_roster)}, "
                        f"non_monotonic_ducking_scenes={non_mono_scenes})."
                    ),
                    suggested_fix="Hydrate master_voice_ducking via compile_voice_ducking_manifest() with monotonic keyframes.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="voice_ducking_schema",
                    message=(
                        f"MasterVoiceDuckingManifest verified (roster={len(vd_roster)}, "
                        f"scene_profiles={len(vd_scenes)}, monotonic_keyframes={total_kfs})."
                    ),
                    details={
                        "roster_count": len(vd_roster),
                        "scene_profiles_count": len(vd_scenes),
                        "ducking_keyframes_count": total_kfs,
                    },
                ))

        # Verify PM-FEAT-039 (Colorist Scopes) & PM-FEAT-040 (RFC 8493 BagIt Archive Vault) schemas
        cs_spec = getattr(bible, "master_color_scopes", None)
        if cs_spec is not None:
            cs_scenes = list(getattr(cs_spec, "scene_scopes", None) or [])
            bad_bins = [
                int(getattr(sc, "scene_index", 0) or 0)
                for sc in cs_scenes
                if len(getattr(sc, "waveform_bins", None) or []) != 16
                or not (
                    float(getattr(sc, "luma_min_ire", 0.0) or 0.0)
                    <= float(getattr(sc, "luma_avg_ire", 0.0) or 0.0)
                    <= float(getattr(sc, "luma_peak_ire", 100.0) or 100.0)
                )
            ]
            if not cs_scenes or bad_bins:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="color_scopes_schema",
                    message=(
                        f"MasterColorScopesManifest invalid (scene_scopes={len(cs_scenes)}, "
                        f"invalid_waveform_or_ire_scenes={bad_bins})."
                    ),
                    suggested_fix="Hydrate master_color_scopes via compile_color_scopes_manifest() with 16-bin IRE waveforms.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="color_scopes_schema",
                    message=(
                        f"MasterColorScopesManifest verified (id={getattr(cs_spec, 'manifest_id', '')}, "
                        f"scene_scopes={len(cs_scenes)}, mean_dE2000={float(getattr(cs_spec, 'mean_delta_e_2000', 0.0) or 0.0):.2f})."
                    ),
                    details={
                        "manifest_id": str(getattr(cs_spec, "manifest_id", "")),
                        "scene_scopes_count": len(cs_scenes),
                        "mean_delta_e_2000": float(getattr(cs_spec, "mean_delta_e_2000", 0.0) or 0.0),
                    },
                ))

        av_spec = getattr(bible, "master_archive_vault", None)
        if av_spec is not None:
            av_entries = list(getattr(av_spec, "entries", None) or [])
            av_summaries = list(getattr(av_spec, "vault_summaries", None) or [])
            av_oxum = str(getattr(av_spec, "payload_oxum", "") or "")
            bad_av_digests = [
                str(getattr(e, "filename", "") or "")
                for e in av_entries
                if not re.fullmatch(r"[0-9a-fA-F]{64}", str(getattr(e, "sha256_digest", "") or ""))
            ]
            if not getattr(av_spec, "bag_id", None) or "." not in av_oxum or not av_entries or len(av_summaries) != 6 or bad_av_digests:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="archive_vault_schema",
                    message=(
                        f"MasterArchiveVaultManifest invalid (bag_id={getattr(av_spec, 'bag_id', '')!r}, "
                        f"oxum={av_oxum!r}, entries={len(av_entries)}, depts={len(av_summaries)}, "
                        f"invalid_sha256={bad_av_digests[:3]})."
                    ),
                    suggested_fix="Hydrate master_archive_vault via compile_archive_vault_manifest() across 6 BagIt departments.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="archive_vault_schema",
                    message=(
                        f"MasterArchiveVaultManifest verified (bag_id={getattr(av_spec, 'bag_id', '')}, "
                        f"oxum={av_oxum}, entries={len(av_entries)} across {len(av_summaries)} departments)."
                    ),
                    details={
                        "bag_id": str(getattr(av_spec, "bag_id", "")),
                        "payload_oxum": av_oxum,
                        "entries_count": len(av_entries),
                    },
                ))

        # Verify PM-FEAT-041 (Location Scout) & PM-FEAT-042 (OpenUSD Stage) schemas
        ls_spec = getattr(bible, "master_location_scout", None)
        if ls_spec is not None:
            ls_solar = list(getattr(ls_spec, "hourly_solar_arc", None) or [])
            ls_peak_kw = float(getattr(ls_spec, "peak_power_kw", 0.0) or 0.0)
            ls_gen_kva = float(getattr(ls_spec, "recommended_generator_kva", 0.0) or 0.0)
            ls_feasible = bool(getattr(ls_spec, "all_locations_feasible", False))
            if len(ls_solar) != 15 or ls_peak_kw <= 0.0 or ls_gen_kva < ls_peak_kw * 1.25 - 0.01 or not ls_feasible:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="location_scout_schema",
                    message=(
                        f"MasterLocationScoutManifest invalid (solar_points={len(ls_solar)}, "
                        f"peak_power_kw={ls_peak_kw:.2f}, recommended_generator_kva={ls_gen_kva:.2f}, "
                        f"all_locations_feasible={ls_feasible})."
                    ),
                    suggested_fix="Hydrate master_location_scout via compile_location_scout_manifest() with 15 hourly solar points and >= 1.25x kVA sizing.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="location_scout_schema",
                    message=(
                        f"MasterLocationScoutManifest verified (location={getattr(ls_spec, 'location_name', '')}, "
                        f"solar_points={len(ls_solar)}, peak={ls_peak_kw:.1f}kW, gen={ls_gen_kva:.1f}kVA, feasible={ls_feasible})."
                    ),
                    details={
                        "location_name": str(getattr(ls_spec, "location_name", "")),
                        "solar_points": len(ls_solar),
                        "peak_power_kw": ls_peak_kw,
                        "recommended_generator_kva": ls_gen_kva,
                    },
                ))

        usd_spec = getattr(bible, "master_usd_stage", None)
        if usd_spec is not None:
            usd_prims = int(getattr(usd_spec, "total_prims_count", 0) or 0)
            usd_gate = bool(getattr(usd_spec, "spatial_gate_passed", False))
            usd_violations = int(getattr(usd_spec, "collision_violations_count", 0) or 0)
            if usd_prims <= 0 or not usd_gate or usd_violations != 0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="usd_stage_schema",
                    message=(
                        f"MasterUsdStageManifest invalid (total_prims_count={usd_prims}, "
                        f"spatial_gate_passed={usd_gate}, collision_violations_count={usd_violations})."
                    ),
                    suggested_fix="Hydrate master_usd_stage via compile_usd_stage_manifest() with >0 prims and 0 spatial collision violations.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="usd_stage_schema",
                    message=(
                        f"MasterUsdStageManifest verified (up_axis={getattr(getattr(usd_spec, 'up_axis', None), 'value', getattr(usd_spec, 'up_axis', 'Y'))}, "
                        f"prims={usd_prims}, min_clearance={float(getattr(usd_spec, 'min_stage_clearance_m', 0.0) or 0.0):.2f}m, "
                        f"spatial_gate_passed={usd_gate})."
                    ),
                    details={
                        "total_prims_count": usd_prims,
                        "spatial_gate_passed": usd_gate,
                        "collision_violations_count": usd_violations,
                    },
                ))

        # Verify PM-FEAT-043 (VFX Matchmove) & PM-FEAT-044 (Prompt A/B) schemas
        mm_spec = getattr(bible, "master_matchmove", None)
        if mm_spec is not None:
            mm_scenes = list(
                getattr(mm_spec, "scene_solves", None)
                or getattr(mm_spec, "scene_matchmoves", None)
                or getattr(mm_spec, "scene_specs", None)
                or getattr(mm_spec, "scenes", None)
                or []
            )
            mm_rmse = getattr(
                mm_spec,
                "max_reprojection_rmse_px",
                getattr(mm_spec, "mean_solve_rmse_px", getattr(mm_spec, "max_solve_rmse_px", None)),
            )
            mm_flagged = list(getattr(mm_spec, "flagged_scene_indices", None) or [])
            mm_passed = getattr(mm_spec, "solve_passed", getattr(mm_spec, "all_solves_locked", len(mm_flagged) == 0))
            if not mm_scenes or (mm_rmse is not None and (float(mm_rmse) < 0.0 or float(mm_rmse) > 1.5)) or not bool(mm_passed):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="vfx_matchmove_schema",
                    message=(
                        f"MasterMatchmoveManifest invalid (scene_solves={len(mm_scenes)}, "
                        f"rmse_px={mm_rmse}, flagged={mm_flagged}, solve_passed={mm_passed})."
                    ),
                    suggested_fix="Hydrate master_matchmove via compile_matchmove_manifest() with locked sub-pixel RMSE solves.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="vfx_matchmove_schema",
                    message=(
                        f"MasterMatchmoveManifest verified (scene_solves={len(mm_scenes)}, "
                        f"rmse_px={mm_rmse if mm_rmse is not None else 'n/a'}, solve_passed={bool(mm_passed)})."
                    ),
                    details={
                        "scene_solves_count": len(mm_scenes),
                        "rmse_px": float(mm_rmse) if mm_rmse is not None else None,
                    },
                ))

        ab_spec = getattr(bible, "master_prompt_ab", None)
        if ab_spec is not None:
            ab_scenes = list(
                getattr(ab_spec, "scene_benchmarks", None)
                or getattr(ab_spec, "scene_experiments", None)
                or getattr(ab_spec, "scene_ab_specs", None)
                or getattr(ab_spec, "scene_specs", None)
                or getattr(ab_spec, "scenes", None)
                or []
            )
            ab_eff = getattr(ab_spec, "mean_attention_efficiency", getattr(ab_spec, "attention_efficiency", None))
            if not ab_scenes or (ab_eff is not None and (float(ab_eff) <= 0.0 or float(ab_eff) > 100.0)):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="prompt_ab_schema",
                    message=(
                        f"MasterPromptAbManifest invalid (scene_benchmarks={len(ab_scenes)}, "
                        f"attention_efficiency={ab_eff})."
                    ),
                    suggested_fix="Hydrate master_prompt_ab via compile_prompt_ab_manifest() with valid attention efficiency.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="prompt_ab_schema",
                    message=(
                        f"MasterPromptAbManifest verified (scene_benchmarks={len(ab_scenes)}, "
                        f"attention_efficiency={ab_eff if ab_eff is not None else 'n/a'})."
                    ),
                    details={
                        "scene_experiments_count": len(ab_scenes),
                        "attention_efficiency": float(ab_eff) if ab_eff is not None else None,
                    },
                ))

        # Verify PM-FEAT-045 (Script Supervisor & DPR) & PM-FEAT-046 (Foley & International M&E) schemas
        ss_spec = getattr(bible, "master_script_supervisor", None)
        if ss_spec is not None:
            ss_logs = list(getattr(ss_spec, "scene_logs", None) or [])
            ss_mags = list(getattr(ss_spec, "magazines", None) or [])
            ss_eighths = int(getattr(ss_spec, "total_script_eighths", 0) or 0)
            ss_circled = int(getattr(ss_spec, "circled_prints_count", 0) or 0)
            ss_gb = float(getattr(ss_spec, "total_camera_data_gb", 0.0) or 0.0)
            if not ss_logs or not ss_mags or ss_eighths <= 0 or ss_circled <= 0 or ss_gb <= 0.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="script_supervisor_schema",
                    message=(
                        f"MasterScriptSupervisorManifest invalid (scene_logs={len(ss_logs)}, "
                        f"magazines={len(ss_mags)}, eighths={ss_eighths}, circled={ss_circled}, data_gb={ss_gb:.3f})."
                    ),
                    suggested_fix="Hydrate master_script_supervisor via compile_script_supervisor_manifest().",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="script_supervisor_schema",
                    message=(
                        f"MasterScriptSupervisorManifest verified (scenes={len(ss_logs)}, mags={len(ss_mags)}, "
                        f"eighths={ss_eighths}/8, circled={ss_circled}, data_gb={ss_gb:.2f})."
                    ),
                    details={
                        "scene_logs_count": len(ss_logs),
                        "magazines_count": len(ss_mags),
                        "total_script_eighths": ss_eighths,
                        "circled_prints_count": ss_circled,
                        "total_camera_data_gb": ss_gb,
                    },
                ))

        fm_spec = getattr(bible, "master_foley_me", None)
        if fm_spec is not None:
            fm_scenes = list(getattr(fm_spec, "scene_specs", None) or [])
            fm_tracks = list(getattr(fm_spec, "tracks", None) or [])
            fm_cues = int(getattr(fm_spec, "total_foley_cues", 0) or 0)
            fm_bleed = float(getattr(fm_spec, "max_dialogue_bleed_dbfs", -74.0) or -74.0)
            fm_gate = bool(getattr(fm_spec, "me_gate_passed", False))
            if not fm_scenes or not fm_tracks or fm_cues <= 0 or fm_bleed > -60.0 or not fm_gate:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="foley_me_schema",
                    message=(
                        f"MasterFoleyMeManifest invalid (scene_specs={len(fm_scenes)}, tracks={len(fm_tracks)}, "
                        f"cues={fm_cues}, max_bleed={fm_bleed:.2f}dBFS, me_gate_passed={fm_gate})."
                    ),
                    suggested_fix="Hydrate master_foley_me via compile_foley_me_manifest() with <= -60.0 dBFS dialogue bleed floor.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="foley_me_schema",
                    message=(
                        f"MasterFoleyMeManifest verified (scenes={len(fm_scenes)}, tracks={len(fm_tracks)}, "
                        f"cues={fm_cues}, max_bleed={fm_bleed:.2f}dBFS <= -60.0, me_gate_passed={fm_gate})."
                    ),
                    details={
                        "scene_specs_count": len(fm_scenes),
                        "tracks_count": len(fm_tracks),
                        "total_foley_cues": fm_cues,
                        "max_dialogue_bleed_dbfs": fm_bleed,
                        "me_gate_passed": fm_gate,
                    },
                ))

        # Verify PM-FEAT-047 (Rights & Claims) & PM-FEAT-048 (Power & DMX Sustainability) schemas
        rc_spec = getattr(bible, "master_rights_claims", None)
        if rc_spec is not None:
            rc_scenes = list(getattr(rc_spec, "scene_clearances", None) or [])
            rc_total = int(getattr(rc_spec, "total_claims_count", 0) or 0)
            rc_read = int(getattr(rc_spec, "readable_supers_count", 0) or 0)
            rc_blocked = int(getattr(rc_spec, "blocked_scenes_count", 0) or 0)
            rc_talent = list(getattr(rc_spec, "talent_rights", None) or [])
            rc_music = list(getattr(rc_spec, "music_licenses", None) or [])
            rc_c2pa_ok = all(bool(getattr(t, "c2pa_consent_aligned", False)) for t in rc_talent)
            rc_music_ok = bool(rc_music) and all(bool(getattr(m, "cleared", False)) for m in rc_music)
            if not rc_scenes or rc_total <= 0 or rc_read < rc_total or rc_blocked > 0 or not rc_c2pa_ok or not rc_music_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="rights_claims_schema",
                    message=(
                        f"MasterRightsClaimsManifest invalid (scenes={len(rc_scenes)}, claims={rc_total}, "
                        f"readable={rc_read}, blocked={rc_blocked}, c2pa_ok={rc_c2pa_ok}, music_ok={rc_music_ok})."
                    ),
                    suggested_fix="Hydrate master_rights_claims via compile_rights_claims_manifest() with readable supers (>= 30px @ 1080p) and zero blocked scenes.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="rights_claims_schema",
                    message=(
                        f"MasterRightsClaimsManifest verified (scenes={len(rc_scenes)}, claims={rc_total}, "
                        f"readable={rc_read}/{rc_total}, blocked={rc_blocked}, c2pa_ok={rc_c2pa_ok}, music_ok={rc_music_ok})."
                    ),
                    details={
                        "scene_clearances_count": len(rc_scenes),
                        "total_claims_count": rc_total,
                        "readable_supers_count": rc_read,
                        "blocked_scenes_count": rc_blocked,
                        "c2pa_consent_aligned": rc_c2pa_ok,
                    },
                ))

        pd_spec = getattr(bible, "master_power_dmx", None)
        if pd_spec is not None:
            pd_scenes = list(getattr(pd_spec, "scene_specs", None) or [])
            pd_cols = int(getattr(pd_spec, "total_dmx_collisions", 0) or 0)
            pd_safe = bool(getattr(pd_spec, "all_phases_nec_safe", False))
            pd_kwh = float(getattr(pd_spec, "total_kwh", 0.0) or 0.0)
            pd_co2e = float(getattr(pd_spec, "total_co2e_kg", 0.0) or 0.0)
            pd_savings = float(getattr(pd_spec, "carbon_savings_pct", 0.0) or 0.0)
            if not pd_scenes or pd_cols > 0 or not pd_safe or pd_kwh < 0.0 or pd_co2e < 0.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="power_dmx_schema",
                    message=(
                        f"MasterPowerDmxSustainabilityManifest invalid (scenes={len(pd_scenes)}, "
                        f"dmx_collisions={pd_cols}, nec_safe={pd_safe}, kwh={pd_kwh:.2f}, co2e={pd_co2e:.3f}kg)."
                    ),
                    suggested_fix="Hydrate master_power_dmx via compile_power_dmx_manifest() with zero DMX collisions and NEC 80% breaker safety.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="power_dmx_schema",
                    message=(
                        f"MasterPowerDmxSustainabilityManifest verified (scenes={len(pd_scenes)}, "
                        f"dmx_collisions={pd_cols}, nec_safe={pd_safe}, co2e={pd_co2e:.3f}kg, savings={pd_savings:.1f}%)."
                    ),
                    details={
                        "scene_specs_count": len(pd_scenes),
                        "total_dmx_collisions": pd_cols,
                        "all_phases_nec_safe": pd_safe,
                        "total_kwh": pd_kwh,
                        "total_co2e_kg": pd_co2e,
                        "carbon_savings_pct": pd_savings,
                    },
                ))

        # Verify PM-FEAT-049 (VFX Shot Turnover) & PM-FEAT-050 (Insurance COI & Wrap Variance) schemas
        vt_spec = getattr(bible, "master_vfx_turnover", None)
        if vt_spec is not None:
            vt_shots = list(getattr(vt_spec, "shot_specs", None) or [])
            vt_total = int(getattr(vt_spec, "total_vfx_shots", 0) or 0)
            vt_handles = int(getattr(vt_spec, "default_handles_frames", 0) or 0)
            vt_missing_refs = int(getattr(vt_spec, "missing_reference_plates_count", 0) or 0)
            vt_budget_ok = bool(getattr(vt_spec, "within_aicp_vfx_budget", False))
            vt_bid = float(getattr(vt_spec, "total_vendor_bid_usd", 0.0) or 0.0)
            vt_bad_handles = [
                str(getattr(sh, "shot_id", f"sc_{idx}"))
                for idx, sh in enumerate(vt_shots, 1)
                if int(getattr(sh, "head_handle_frames", 0) or 0) < 8
                or int(getattr(sh, "tail_handle_frames", 0) or 0) < 8
            ]
            if not vt_shots or vt_total < 1 or vt_handles < 8 or vt_bad_handles or vt_missing_refs > 0 or not vt_budget_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="vfx_turnover_schema",
                    message=(
                        f"MasterVfxTurnoverManifest invalid (shots={len(vt_shots)}, total={vt_total}, "
                        f"handles={vt_handles}f, bad_handles={vt_bad_handles[:3]}, missing_refs={vt_missing_refs}, "
                        f"within_aicp_vfx_budget={vt_budget_ok})."
                    ),
                    suggested_fix="Hydrate master_vfx_turnover via synthesize_vfx_turnover_manifest() with >= 8f handles and complete ref plates.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="vfx_turnover_schema",
                    message=(
                        f"MasterVfxTurnoverManifest verified (shots={vt_total}, handles=+{vt_handles}f, "
                        f"vendor_bid=${vt_bid:,.2f}, within_aicp_vfx_budget={vt_budget_ok})."
                    ),
                    details={
                        "total_vfx_shots": vt_total,
                        "default_handles_frames": vt_handles,
                        "total_vendor_bid_usd": vt_bid,
                        "within_aicp_vfx_budget": vt_budget_ok,
                    },
                ))

        iw_spec = getattr(bible, "master_insurance_wrap", None)
        if iw_spec is not None:
            iw_cois = list(getattr(iw_spec, "coi_policies", None) or [])
            iw_fringes = list(getattr(iw_spec, "guild_fringes", None) or [])
            iw_lines = list(getattr(iw_spec, "variance_lines", None) or [])
            iw_cleared = bool(getattr(iw_spec, "all_coi_eo_cleared", False))
            iw_blocks = int(getattr(iw_spec, "open_coi_blocks_count", 0) or 0)
            raw_ws = getattr(iw_spec, "wrap_status", WrapVarianceStatusEnum.WITHIN_CONTINGENCY)
            iw_status = str(getattr(raw_ws, "value", raw_ws) or "")
            iw_var_pct = float(getattr(iw_spec, "net_variance_pct", 0.0) or 0.0)
            if (
                not iw_cois
                or not iw_fringes
                or not iw_lines
                or not iw_cleared
                or iw_blocks > 0
                or iw_status == WrapVarianceStatusEnum.OVERRUN_HOLD.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="insurance_wrap_schema",
                    message=(
                        f"MasterInsuranceWrapManifest invalid (coi_policies={len(iw_cois)}, fringes={len(iw_fringes)}, "
                        f"variance_lines={len(iw_lines)}, all_coi_eo_cleared={iw_cleared}, "
                        f"open_blocks={iw_blocks}, wrap_status={iw_status})."
                    ),
                    suggested_fix="Hydrate master_insurance_wrap via synthesize_insurance_wrap_manifest() with cleared COI/E&O and bounded wrap variance.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="insurance_wrap_schema",
                    message=(
                        f"MasterInsuranceWrapManifest verified (coi={len(iw_cois)} cleared, fringes={len(iw_fringes)}, "
                        f"wrap_status={iw_status}, variance={iw_var_pct:+.2f}%)."
                    ),
                    details={
                        "coi_policies_count": len(iw_cois),
                        "guild_fringes_count": len(iw_fringes),
                        "variance_lines_count": len(iw_lines),
                        "all_coi_eo_cleared": iw_cleared,
                        "wrap_status": iw_status,
                        "net_variance_pct": iw_var_pct,
                    },
                ))

        # Verify PM-FEAT-051 (Editorial Conform) & PM-FEAT-052 (Brand Revision) schemas
        ec_spec = getattr(bible, "master_editorial_conform", None)
        if ec_spec is not None:
            ec_locked = bool(getattr(ec_spec, "conform_locked", False))
            ec_drift = int(getattr(ec_spec, "max_drift_frames", 0) or 0)
            ec_profiles = list(getattr(ec_spec, "mezzanine_profiles", None) or [])
            ec_locks = list(getattr(ec_spec, "scene_locks", None) or [])
            ec_beacons = list(getattr(ec_spec, "vast_beacons", None) or [])
            if not ec_locked or ec_drift > 0 or not ec_profiles or not ec_locks:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="editorial_conform_schema",
                    message=(
                        f"MasterEditorialConformManifest invalid (conform_locked={ec_locked}, "
                        f"max_drift_frames={ec_drift}, profiles={len(ec_profiles)}, locks={len(ec_locks)})."
                    ),
                    suggested_fix="Hydrate master_editorial_conform via synthesize_editorial_conform_manifest() with 0-frame drift.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="editorial_conform_schema",
                    message=(
                        f"MasterEditorialConformManifest verified (ad_id={getattr(ec_spec, 'ad_id_root', '')}, "
                        f"conform_locked={ec_locked}, drift={ec_drift}f, profiles={len(ec_profiles)}, beacons={len(ec_beacons)})."
                    ),
                    details={
                        "ad_id_root": getattr(ec_spec, "ad_id_root", ""),
                        "conform_locked": ec_locked,
                        "max_drift_frames": ec_drift,
                        "mezzanine_profiles_count": len(ec_profiles),
                        "scene_locks_count": len(ec_locks),
                    },
                ))

        br_spec = getattr(bible, "master_brand_revision", None)
        if br_spec is not None:
            br_score = float(getattr(br_spec, "brand_safety_score", 0.0) or 0.0)
            br_blocks = int(getattr(br_spec, "blocking_violations_count", 0) or 0)
            br_rules = list(getattr(br_spec, "brand_rules", None) or [])
            if br_blocks > 0 or br_score < 90.0 or not br_rules:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="brand_revision_schema",
                    message=(
                        f"MasterBrandRevisionManifest invalid (brand_safety_score={br_score:.1f}, "
                        f"blocking_violations={br_blocks}, rules={len(br_rules)})."
                    ),
                    suggested_fix="Hydrate master_brand_revision via synthesize_brand_revision_manifest() with 0 blocking violations.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="brand_revision_schema",
                    message=(
                        f"MasterBrandRevisionManifest verified (rev={getattr(br_spec, 'revision_tag', 'rev-01')}, "
                        f"score={br_score:.1f}, blocking={br_blocks}, rules={len(br_rules)})."
                    ),
                    details={
                        "revision_tag": getattr(br_spec, "revision_tag", "rev-01"),
                        "brand_safety_score": br_score,
                        "blocking_violations_count": br_blocks,
                        "brand_rules_count": len(br_rules),
                    },
                ))

        dco_spec = getattr(bible, "master_dco_matrix", None)
        if dco_spec is not None:
            dco_cleared = bool(getattr(dco_spec, "all_variants_cleared", False))
            dco_blocked = int(getattr(dco_spec, "blocked_variants_count", 0) or 0)
            dco_vars = list(getattr(dco_spec, "variants", None) or [])
            dco_mods = list(getattr(dco_spec, "modules", None) or [])
            if not dco_cleared or dco_blocked > 0 or not dco_vars or not dco_mods:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="dco_campaign_matrix_schema",
                    message=(
                        f"MasterDcoCampaignMatrixManifest invalid (all_variants_cleared={dco_cleared}, "
                        f"blocked_variants_count={dco_blocked}, variants={len(dco_vars)}, modules={len(dco_mods)})."
                    ),
                    suggested_fix="Hydrate master_dco_matrix via synthesize_dco_campaign_matrix() with 0 blocked variants.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="dco_campaign_matrix_schema",
                    message=(
                        f"MasterDcoCampaignMatrixManifest verified (id={getattr(dco_spec, 'campaign_matrix_id', '')}, "
                        f"variants={len(dco_vars)}, modules={len(dco_mods)}, "
                        f"dedup_savings={float(getattr(dco_spec, 'deduplicated_compute_savings_pct', 0.0) or 0.0):.1f}%)."
                    ),
                    details={
                        "campaign_matrix_id": getattr(dco_spec, "campaign_matrix_id", ""),
                        "variants_count": len(dco_vars),
                        "modules_count": len(dco_mods),
                        "deduplicated_compute_savings_pct": float(
                            getattr(dco_spec, "deduplicated_compute_savings_pct", 0.0) or 0.0
                        ),
                    },
                ))

        at_spec = getattr(bible, "master_audio_turnover", None)
        if at_spec is not None:
            at_zero = bool(getattr(at_spec, "zero_drift_verified", False))
            at_handles = int(getattr(at_spec, "default_audio_handle_frames", 0) or 0)
            at_buses = list(getattr(at_spec, "bus_mappings", None) or [])
            at_scenes = list(getattr(at_spec, "scene_specs", None) or [])
            if not at_zero or at_handles < 120 or not at_buses or not at_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audio_aaf_turnover_schema",
                    message=(
                        f"MasterAudioTurnoverManifest invalid (zero_drift_verified={at_zero}, "
                        f"default_audio_handle_frames={at_handles}, buses={len(at_buses)}, scenes={len(at_scenes)})."
                    ),
                    suggested_fix="Hydrate master_audio_turnover via synthesize_audio_turnover_manifest() with >=120f handles and zero drift.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audio_aaf_turnover_schema",
                    message=(
                        f"MasterAudioTurnoverManifest verified (sr={getattr(at_spec, 'sample_rate_hz', 48000)}Hz, "
                        f"handles=+{at_handles}f, zero_drift={at_zero}, buses={len(at_buses)}, scenes={len(at_scenes)})."
                    ),
                    details={
                        "sample_rate_hz": int(getattr(at_spec, "sample_rate_hz", 48000) or 48000),
                        "default_audio_handle_frames": at_handles,
                        "zero_drift_verified": at_zero,
                        "bus_mappings_count": len(at_buses),
                    },
                ))

        eq_spec = getattr(bible, "master_equipment_rental", None)
        if eq_spec is not None:
            eq_lines = list(getattr(eq_spec, "line_items", None) or [])
            eq_pkgs = list(getattr(eq_spec, "scene_packages", None) or [])
            eq_bays = list(getattr(eq_spec, "truck_bays", None) or [])
            eq_vig = bool(getattr(eq_spec, "all_vignette_clear", False))
            eq_mag = bool(getattr(eq_spec, "all_mag_redundancy_ok", False))
            eq_spare = bool(getattr(eq_spec, "all_spare_bodies_ok", False))
            eq_coi = bool(getattr(eq_spec, "coi_cap_ok", False))
            eq_stat = str(
                getattr(getattr(eq_spec, "checkout_status", None), "value", getattr(eq_spec, "checkout_status", "")) or ""
            ).lower()
            if (
                not eq_lines
                or not eq_pkgs
                or not eq_bays
                or not eq_vig
                or not eq_mag
                or not eq_spare
                or not eq_coi
                or eq_stat != PrepCheckoutStatusEnum.CLEARED.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="equipment_rental_schema",
                    message=(
                        f"MasterEquipmentRentalManifest invalid (lines={len(eq_lines)}, scenes={len(eq_pkgs)}, "
                        f"bays={len(eq_bays)}, vignette_clear={eq_vig}, mag_redundancy={eq_mag}, "
                        f"spare_bodies={eq_spare}, coi_cap_ok={eq_coi}, checkout_status={eq_stat})."
                    ),
                    suggested_fix="Hydrate master_equipment_rental via synthesize_equipment_rental_manifest() with CLEARED status.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="equipment_rental_schema",
                    message=(
                        f"MasterEquipmentRentalManifest verified (id={getattr(eq_spec, 'manifest_id', '')}, "
                        f"items={len(eq_lines)}, cost=${float(getattr(eq_spec, 'total_rental_cost_usd', 0.0) or 0.0):,.0f}, "
                        f"truck_util={float(getattr(eq_spec, 'truck_pack_utilization_pct', 0.0) or 0.0):.1f}%, status={eq_stat})."
                    ),
                    details={
                        "manifest_id": getattr(eq_spec, "manifest_id", ""),
                        "total_line_items_count": len(eq_lines),
                        "total_rental_cost_usd": float(getattr(eq_spec, "total_rental_cost_usd", 0.0) or 0.0),
                        "total_replacement_value_usd": float(getattr(eq_spec, "total_replacement_value_usd", 0.0) or 0.0),
                        "truck_pack_utilization_pct": float(getattr(eq_spec, "truck_pack_utilization_pct", 0.0) or 0.0),
                        "checkout_status": eq_stat,
                    },
                ))

        cast_spec = getattr(bible, "master_casting_hmu", None)
        if cast_spec is not None:
            cast_contracts = list(getattr(cast_spec, "contracts", None) or [])
            cast_looks = list(getattr(cast_spec, "hmu_looks", None) or [])
            cast_scenes = list(getattr(cast_spec, "scene_casting", None) or [])
            cast_turn = bool(getattr(cast_spec, "turnaround_ok", False))
            cast_c2pa = bool(getattr(cast_spec, "all_c2pa_consented", False))
            cast_stat = str(
                getattr(getattr(cast_spec, "residual_status", None), "value", getattr(cast_spec, "residual_status", "")) or ""
            ).lower()
            if (
                not cast_contracts
                or not cast_looks
                or not cast_scenes
                or not cast_turn
                or not cast_c2pa
                or cast_stat == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="casting_hmu_schema",
                    message=(
                        f"MasterCastingHmuManifest invalid (contracts={len(cast_contracts)}, looks={len(cast_looks)}, "
                        f"scenes={len(cast_scenes)}, turnaround_ok={cast_turn}, c2pa_consented={cast_c2pa}, "
                        f"residual_status={cast_stat})."
                    ),
                    suggested_fix="Hydrate master_casting_hmu via synthesize_casting_hmu_manifest() with 12h turnaround and C2PA consent.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="casting_hmu_schema",
                    message=(
                        f"MasterCastingHmuManifest verified (id={getattr(cast_spec, 'manifest_id', '')}, "
                        f"union={getattr(cast_spec, 'union_signatory', '')}, "
                        f"cost=${float(getattr(cast_spec, 'total_casting_cost_usd', 0.0) or 0.0):,.0f}, "
                        f"chair={int(getattr(cast_spec, 'hmu_max_chair_minutes', 0) or 0)}m, turnaround_ok={cast_turn})."
                    ),
                    details={
                        "manifest_id": getattr(cast_spec, "manifest_id", ""),
                        "union_signatory": getattr(cast_spec, "union_signatory", ""),
                        "principals_count": int(getattr(cast_spec, "principals_count", 0) or 0),
                        "total_casting_cost_usd": float(getattr(cast_spec, "total_casting_cost_usd", 0.0) or 0.0),
                        "hmu_max_chair_minutes": int(getattr(cast_spec, "hmu_max_chair_minutes", 0) or 0),
                        "turnaround_ok": cast_turn,
                        "all_c2pa_consented": cast_c2pa,
                    },
                ))

        if eval_dir and (eval_dir / "telemetry.json").is_file() and (eq_spec is not None or cast_spec is not None):
            try:
                _tel_doc = json.loads((eval_dir / "telemetry.json").read_text(encoding="utf-8"))
                _tel_meta = _tel_doc.get("metadata") if isinstance(_tel_doc, dict) else {}
                _tel_audit = _tel_doc.get("audit_summary") if isinstance(_tel_doc, dict) else {}
                _redacted_v228: List[str] = []
                for _tel_k in (
                    "equipment_rental_token",
                    "rental_line_items_count",
                    "rental_total_cost_usd",
                    "casting_hmu_token",
                    "casting_principals_count",
                    "sag_session_residuals_usd",
                ):
                    if isinstance(_tel_meta, dict) and _tel_k in _tel_meta and _tel_meta[_tel_k] == "[REDACTED]":
                        _redacted_v228.append(f"metadata.{_tel_k}")
                    if isinstance(_tel_audit, dict) and _tel_k in _tel_audit and _tel_audit[_tel_k] == "[REDACTED]":
                        _redacted_v228.append(f"audit_summary.{_tel_k}")
                if _redacted_v228:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="v228_telemetry_safe_keys",
                        message=f"v2.28 telemetry SAFE_KEYS were unexpectedly redacted in telemetry.json: {', '.join(_redacted_v228)}.",
                        suggested_fix="Add PM-FEAT-055/056 telemetry keys to SAFE_KEYS in omni_director/telemetry.py.",
                    ))
                    score -= 1.5
            except Exception:
                pass

        ti_spec = getattr(bible, "master_temporal_identity", None)
        if ti_spec is not None:
            ti_anchors = list(getattr(ti_spec, "anchor_budgets", None) or [])
            ti_scenes = list(getattr(ti_spec, "scene_specs", None) or [])
            ti_passed = bool(getattr(ti_spec, "temporal_qa_passed", False))
            ti_sim = float(getattr(ti_spec, "mean_identity_similarity", 0.0) or 0.0)
            ti_flicker = float(getattr(ti_spec, "max_flicker_index", 1.0) or 0.0)
            if not ti_anchors or not ti_scenes or not ti_passed or ti_sim < 0.85 or ti_flicker > 0.25:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="temporal_identity_schema",
                    message=(
                        f"MasterTemporalIdentityManifest invalid (anchors={len(ti_anchors)}, scenes={len(ti_scenes)}, "
                        f"qa_passed={ti_passed}, mean_sim={ti_sim:.3f}, max_flicker={ti_flicker:.3f})."
                    ),
                    suggested_fix="Hydrate master_temporal_identity via compile_temporal_identity_manifest() with temporal_qa_passed=True.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="temporal_identity_schema",
                    message=(
                        f"MasterTemporalIdentityManifest verified (id={getattr(ti_spec, 'manifest_id', '')}, "
                        f"anchors={len(ti_anchors)}, sim={ti_sim:.3f}, flicker={ti_flicker:.3f}, "
                        f"reserve=${float(getattr(ti_spec, 'estimated_retake_reserve_usd', 0.0) or 0.0):,.2f})."
                    ),
                    details={
                        "manifest_id": getattr(ti_spec, "manifest_id", ""),
                        "anchors_count": len(ti_anchors),
                        "mean_identity_similarity": ti_sim,
                        "max_flicker_index": ti_flicker,
                        "temporal_qa_passed": ti_passed,
                    },
                ))

        crew_spec = getattr(bible, "master_crew_payroll_comms", None)
        if crew_spec is not None:
            crew_memos = list(getattr(crew_spec, "deal_memos", None) or [])
            crew_channels = list(getattr(crew_spec, "walkie_channels", None) or [])
            crew_scenes = list(getattr(crew_spec, "scene_crew", None) or [])
            crew_union = bool(getattr(crew_spec, "union_signatory_parity_ok", False))
            crew_turn = bool(getattr(crew_spec, "all_turnaround_ok", False))
            crew_emg = bool(getattr(crew_spec, "emergency_channel_aligned", False))
            if (
                not crew_memos
                or not crew_channels
                or not crew_scenes
                or not crew_union
                or not crew_turn
                or not crew_emg
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="crew_payroll_comms_schema",
                    message=(
                        f"MasterCrewPayrollCommsManifest invalid (memos={len(crew_memos)}, channels={len(crew_channels)}, "
                        f"scenes={len(crew_scenes)}, union_parity={crew_union}, turnaround_ok={crew_turn}, "
                        f"emergency_aligned={crew_emg})."
                    ),
                    suggested_fix="Hydrate master_crew_payroll_comms via compile_crew_payroll_comms_manifest() with union/turnaround/emergency gates passing.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="crew_payroll_comms_schema",
                    message=(
                        f"MasterCrewPayrollCommsManifest verified (id={getattr(crew_spec, 'manifest_id', '')}, "
                        f"headcount={len(crew_memos)}, payroll=${float(getattr(crew_spec, 'total_crew_payroll_usd', 0.0) or 0.0):,.0f}, "
                        f"channels={len(crew_channels)}, turnaround_ok={crew_turn})."
                    ),
                    details={
                        "manifest_id": getattr(crew_spec, "manifest_id", ""),
                        "headcount": len(crew_memos),
                        "total_crew_payroll_usd": float(getattr(crew_spec, "total_crew_payroll_usd", 0.0) or 0.0),
                        "walkie_channels_count": len(crew_channels),
                        "all_turnaround_ok": crew_turn,
                    },
                ))

        if eval_dir and (eval_dir / "telemetry.json").is_file() and (ti_spec is not None or crew_spec is not None):
            try:
                _tel_doc = json.loads((eval_dir / "telemetry.json").read_text(encoding="utf-8"))
                _tel_meta = _tel_doc.get("metadata") if isinstance(_tel_doc, dict) else {}
                _tel_audit = _tel_doc.get("audit_summary") if isinstance(_tel_doc, dict) else {}
                _redacted_v229: List[str] = []
                for _tel_k in (
                    "temporal_identity_token",
                    "temporal_mean_identity_sim",
                    "temporal_max_flicker_index",
                    "temporal_retake_scenes_count",
                    "temporal_retake_reserve_usd",
                    "temporal_qa_passed",
                    "crew_comms_token",
                    "crew_headcount",
                    "crew_total_payroll_usd",
                    "crew_overtime_share_pct",
                    "crew_turnaround_ok",
                    "walkie_channels_assigned",
                ):
                    if isinstance(_tel_meta, dict) and _tel_k in _tel_meta and _tel_meta[_tel_k] == "[REDACTED]":
                        _redacted_v229.append(f"metadata.{_tel_k}")
                    if isinstance(_tel_audit, dict) and _tel_k in _tel_audit and _tel_audit[_tel_k] == "[REDACTED]":
                        _redacted_v229.append(f"audit_summary.{_tel_k}")
                if _redacted_v229:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="v229_telemetry_safe_keys",
                        message=f"v2.29 telemetry SAFE_KEYS were unexpectedly redacted in telemetry.json: {', '.join(_redacted_v229)}.",
                        suggested_fix="Add PM-FEAT-057/058 telemetry keys to SAFE_KEYS in omni_director/telemetry.py.",
                    ))
                    score -= 1.5
            except Exception:
                pass

        pk_spec = getattr(bible, "master_product_packshot", None)
        if pk_spec is not None:
            pk_skus = list(getattr(pk_spec, "sku_catalog", None) or [])
            pk_shaders = list(getattr(pk_spec, "pbr_shaders", None) or [])
            pk_locks = list(getattr(pk_spec, "scene_locks", None) or [])
            pk_ocr = bool(getattr(pk_spec, "ocr_legibility_passed", False))
            pk_min_px = float(getattr(pk_spec, "min_projected_label_px", 0.0) or 0.0)
            pk_drift = float(getattr(pk_spec, "max_scale_drift_pct", 99.0) or 0.0)
            if not pk_skus or not pk_shaders or not pk_locks or not pk_ocr or pk_min_px < 18.0 or pk_drift > 5.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="product_packshot_schema",
                    message=(
                        f"MasterProductPackshotManifest invalid (skus={len(pk_skus)}, shaders={len(pk_shaders)}, "
                        f"locks={len(pk_locks)}, ocr_passed={pk_ocr}, min_px={pk_min_px:.1f}, max_drift={pk_drift:.2f}%)."
                    ),
                    suggested_fix="Hydrate master_product_packshot via compile_product_packshot_manifest() with OCR >= 18px and drift <= 5.0%.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="product_packshot_schema",
                    message=(
                        f"MasterProductPackshotManifest verified (skus={len(pk_skus)}, shaders={len(pk_shaders)}, "
                        f"min_px={pk_min_px:.1f}px, max_drift={pk_drift:.2f}%, ocr_passed={pk_ocr})."
                    ),
                    details={
                        "sku_count": len(pk_skus),
                        "shader_count": len(pk_shaders),
                        "min_projected_label_px": pk_min_px,
                        "max_scale_drift_pct": pk_drift,
                        "ocr_legibility_passed": pk_ocr,
                    },
                ))

        fin_spec = getattr(bible, "master_production_finance", None)
        if fin_spec is not None:
            fin_ms = list(getattr(fin_spec, "milestones", None) or [])
            fin_pos = list(getattr(fin_spec, "po_ledger", None) or [])
            fin_scs = list(getattr(fin_spec, "scene_allocations", None) or [])
            fin_liq = bool(getattr(fin_spec, "liquidity_positive", False))
            fin_trough = float(getattr(fin_spec, "min_cash_trough_usd", -1.0) or 0.0)
            fin_po_tot = float(getattr(fin_spec, "total_po_committed_usd", 0.0) or 0.0)
            fin_aicp_tot = float(getattr(fin_spec, "aicp_grand_total_usd", 0.0) or 0.0)
            fin_cap_ok = (fin_aicp_tot <= 0.0) or (fin_po_tot <= fin_aicp_tot + 0.01)
            if not fin_ms or not fin_pos or not fin_scs or not fin_liq or fin_trough < 0.0 or not fin_cap_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="production_finance_schema",
                    message=(
                        f"MasterProductionFinanceManifest invalid (milestones={len(fin_ms)}, pos={len(fin_pos)}, "
                        f"scenes={len(fin_scs)}, liquidity_ok={fin_liq}, trough=${fin_trough:,.2f}, "
                        f"po=${fin_po_tot:,.2f} vs aicp=${fin_aicp_tot:,.2f})."
                    ),
                    suggested_fix="Hydrate master_production_finance via compile_production_finance_manifest() with positive liquidity and POs within AICP cap.",
                ))
                score -= 2.0
            else:
                fin_tax_obj = getattr(fin_spec, "tax_incentive", None)
                fin_rebate = float(getattr(fin_tax_obj, "net_effective_rebate_usd", 0.0) or 0.0) if fin_tax_obj else 0.0
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="production_finance_schema",
                    message=(
                        f"MasterProductionFinanceManifest verified (po=${fin_po_tot:,.0f}/${fin_aicp_tot:,.0f}, "
                        f"margin={float(getattr(fin_spec, 'gross_margin_pct', 0.0) or 0.0):.1f}%, "
                        f"trough=${fin_trough:,.0f}, net_rebate=${fin_rebate:,.0f})."
                    ),
                    details={
                        "total_po_committed_usd": fin_po_tot,
                        "aicp_grand_total_usd": fin_aicp_tot,
                        "min_cash_trough_usd": fin_trough,
                        "net_effective_rebate_usd": fin_rebate,
                        "liquidity_positive": fin_liq,
                    },
                ))

        if eval_dir and (eval_dir / "telemetry.json").is_file() and (pk_spec is not None or fin_spec is not None):
            try:
                _tel_doc = json.loads((eval_dir / "telemetry.json").read_text(encoding="utf-8"))
                _tel_meta = _tel_doc.get("metadata") if isinstance(_tel_doc, dict) else {}
                _tel_audit = _tel_doc.get("audit_summary") if isinstance(_tel_doc, dict) else {}
                _redacted_v230: List[str] = []
                for _tel_k in (
                    "packshot_lookdev_token",
                    "packshot_sku_count",
                    "packshot_min_label_px",
                    "packshot_scale_drift_pct",
                    "packshot_pbr_ior",
                    "packshot_ocr_passed",
                    "production_finance_token",
                    "finance_po_committed_usd",
                    "finance_aicp_margin_pct",
                    "finance_milestone_trough_usd",
                    "finance_tax_rebate_usd",
                    "finance_liquidity_ok",
                ):
                    if isinstance(_tel_meta, dict) and _tel_k in _tel_meta and _tel_meta[_tel_k] == "[REDACTED]":
                        _redacted_v230.append(f"metadata.{_tel_k}")
                    if isinstance(_tel_audit, dict) and _tel_k in _tel_audit and _tel_audit[_tel_k] == "[REDACTED]":
                        _redacted_v230.append(f"audit_summary.{_tel_k}")
                if _redacted_v230:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="v230_telemetry_safe_keys",
                        message=f"v2.30 telemetry SAFE_KEYS were unexpectedly redacted in telemetry.json: {', '.join(_redacted_v230)}.",
                        suggested_fix="Add PM-FEAT-059/060 telemetry keys to SAFE_KEYS in omni_director/telemetry.py.",
                    ))
                    score -= 1.5
            except Exception:
                pass

        stunt_spec = getattr(bible, "master_stunt_sfx", None)
        if stunt_spec is not None:
            st_scs = list(getattr(stunt_spec, "scene_specs", None) or [])
            st_rigs = list(getattr(stunt_spec, "rigging_loads", None) or [])
            st_cues = list(getattr(stunt_spec, "sfx_cues", None) or [])
            st_clr = bool(getattr(stunt_spec, "all_physics_cleared", False))
            st_wll = float(getattr(stunt_spec, "min_wll_safety_factor", 0.0) or 0.0)
            st_haze = float(getattr(stunt_spec, "peak_haze_mg_m3", 99.0) or 0.0)
            st_status = str(getattr(getattr(stunt_spec, "clearance_status", None), "value", getattr(stunt_spec, "clearance_status", "")) or "").lower()
            st_notes_blob = " ".join(
                [str(n) for n in list(getattr(stunt_spec, "compliance_notes", None) or [])]
                + [str(getattr(sp, "notes", "") or "") for sp in st_scs]
                + [str(getattr(rg, "notes", "") or "") for rg in st_rigs]
                + [str(getattr(cu, "notes", "") or "") for cu in st_cues]
            )
            st_legacy_hits = [
                pat.search(st_notes_blob).group(0)
                for pat in FORBIDDEN_COUNCIL_MODEL_PATTERNS
                if pat.search(st_notes_blob)
            ]
            if st_legacy_hits:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="model_matrix_violation",
                    message=f"Legacy model reference '{st_legacy_hits[0]}' detected in master_stunt_sfx notes.",
                    suggested_fix="Purge all deprecated legacy model strings from stunt/SFX engineering notes per 2026 Model Matrix Law.",
                ))
                score -= 4.0
            if (
                not st_scs
                or not st_rigs
                or not st_cues
                or not st_clr
                or st_wll < 10.0
                or st_haze > 5.0
                or st_status == StuntPhysicsClearanceEnum.HOLD_RIGGING_VIOLATION.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="stunt_sfx_schema",
                    message=(
                        f"MasterStuntSfxManifest invalid (scenes={len(st_scs)}, rigs={len(st_rigs)}, "
                        f"cues={len(st_cues)}, cleared={st_clr}, min_wll={st_wll:.2f}x, "
                        f"peak_haze={st_haze:.2f}mg/m3, status={st_status})."
                    ),
                    suggested_fix="Hydrate master_stunt_sfx via compile_stunt_sfx_manifest() with WLL >= 10.0x, OSHA haze <= 5.0 mg/m3, and all_physics_cleared=True.",
                ))
                score -= 2.0
            elif not st_legacy_hits:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="stunt_sfx_schema",
                    message=(
                        f"MasterStuntSfxManifest verified (scenes={len(st_scs)}, rigs={len(st_rigs)}, "
                        f"min_wll={st_wll:.1f}x, peak_haze={st_haze:.2f}mg/m3, cleared={st_clr})."
                    ),
                    details={
                        "rig_count": len(st_rigs),
                        "min_wll_safety_factor": st_wll,
                        "peak_haze_mg_m3": st_haze,
                        "all_physics_cleared": st_clr,
                    },
                ))

        attn_spec = getattr(bible, "master_attention_saliency", None)
        if attn_spec is not None:
            at_scs = list(getattr(attn_spec, "scene_specs", None) or [])
            at_pts = list(getattr(attn_spec, "fixation_points", None) or [])
            at_clr = bool(getattr(attn_spec, "all_attention_cleared", False))
            at_hook = float(getattr(attn_spec, "hook_3s_score", 0.0) or 0.0)
            at_fix = float(getattr(attn_spec, "mean_brand_fixation_pct", 0.0) or 0.0)
            at_clut = float(getattr(attn_spec, "max_cognitive_clutter_idx", 100.0) or 0.0)
            at_verdict = str(getattr(getattr(attn_spec, "pretest_verdict", None), "value", getattr(attn_spec, "pretest_verdict", "")) or "").lower()
            at_notes_blob = " ".join(
                [str(n) for n in list(getattr(attn_spec, "optimization_notes", None) or [])]
                + [str(getattr(sp, "notes", "") or "") for sp in at_scs]
                + [str(getattr(fp, "label", "") or "") for fp in at_pts]
            )
            at_legacy_hits = [
                pat.search(at_notes_blob).group(0)
                for pat in FORBIDDEN_COUNCIL_MODEL_PATTERNS
                if pat.search(at_notes_blob)
            ]
            if at_legacy_hits:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="model_matrix_violation",
                    message=f"Legacy model reference '{at_legacy_hits[0]}' detected in master_attention_saliency notes.",
                    suggested_fix="Purge all deprecated legacy model strings from creative attention QA notes per 2026 Model Matrix Law.",
                ))
                score -= 4.0
            if (
                not at_scs
                or not at_pts
                or not at_clr
                or at_hook < 72.0
                or at_fix < 22.0
                or at_clut > 68.0
                or at_verdict != AttentionPretestVerdictEnum.PRETEST_CLEARED.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="attention_saliency_schema",
                    message=(
                        f"MasterAttentionSaliencyManifest invalid (scenes={len(at_scs)}, fixations={len(at_pts)}, "
                        f"cleared={at_clr}, hook={at_hook:.1f}, brand_fix={at_fix:.1f}%, "
                        f"clutter={at_clut:.1f}, verdict={at_verdict})."
                    ),
                    suggested_fix="Hydrate master_attention_saliency via compile_attention_saliency_manifest() with hook >= 72.0, brand fixation >= 22.0%, clutter <= 68.0, and all_attention_cleared=True.",
                ))
                score -= 2.0
            elif not at_legacy_hits:
                at_abcd = float(getattr(getattr(attn_spec, "abcd_scorecard", None), "composite_abcd_score", 0.0) or 0.0)
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="attention_saliency_schema",
                    message=(
                        f"MasterAttentionSaliencyManifest verified (scenes={len(at_scs)}, hook={at_hook:.1f}, "
                        f"brand_fix={at_fix:.1f}%, clutter={at_clut:.1f}, abcd={at_abcd:.1f}, cleared={at_clr})."
                    ),
                    details={
                        "hook_3s_score": at_hook,
                        "mean_brand_fixation_pct": at_fix,
                        "max_cognitive_clutter_idx": at_clut,
                        "composite_abcd_score": at_abcd,
                        "all_attention_cleared": at_clr,
                    },
                ))

        if eval_dir and (eval_dir / "telemetry.json").is_file() and (stunt_spec is not None or attn_spec is not None):
            try:
                _tel_doc = json.loads((eval_dir / "telemetry.json").read_text(encoding="utf-8"))
                _tel_meta = _tel_doc.get("metadata") if isinstance(_tel_doc, dict) else {}
                _tel_audit = _tel_doc.get("audit_summary") if isinstance(_tel_doc, dict) else {}
                _redacted_v231: List[str] = []
                for _tel_k in (
                    "stunt_sfx_token",
                    "stunt_rig_count",
                    "stunt_min_wll_factor",
                    "stunt_max_stopping_m",
                    "stunt_peak_haze_mg_m3",
                    "stunt_physics_cleared",
                    "attention_saliency_token",
                    "attention_hook_3s_score",
                    "attention_brand_fixation_pct",
                    "attention_clutter_idx",
                    "attention_max_saccade",
                    "attention_abcd_score",
                    "attention_pretest_cleared",
                ):
                    if isinstance(_tel_meta, dict) and _tel_k in _tel_meta and _tel_meta[_tel_k] == "[REDACTED]":
                        _redacted_v231.append(f"metadata.{_tel_k}")
                    if isinstance(_tel_audit, dict) and _tel_k in _tel_audit and _tel_audit[_tel_k] == "[REDACTED]":
                        _redacted_v231.append(f"audit_summary.{_tel_k}")
                if _redacted_v231:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="v231_telemetry_safe_keys",
                        message=f"v2.31 telemetry SAFE_KEYS were unexpectedly redacted in telemetry.json: {', '.join(_redacted_v231)}.",
                        suggested_fix="Add PM-FEAT-061/062 telemetry keys to SAFE_KEYS in omni_director/telemetry.py.",
                    ))
                    score -= 1.5
            except Exception:
                pass

        score = max(0.0, min(25.0, round(score, 2)))
        summary = f"FDE review completed with score {score}/25.0. {len(findings)} findings."
        return PersonaReviewResult(
            persona=CouncilPersona.COUNCIL_FDE,
            score=score,
            findings=findings,
            summary=summary,
        )

    def _review_agent_engineer(
        self,
        bible: Optional[MasterProductionBible],
        auto_heal: bool = True,
        bundle: Optional[ProductionBundle] = None,
    ) -> PersonaReviewResult:
        """Audits scene prompts against 7-Point standards and self-heals defects."""
        if bible is None and bundle is not None:
            bible = bundle.bible
        findings: List[CouncilFinding] = []
        penalty_points = 0.0
        if bible is None or not bible.scenes:
            return PersonaReviewResult(
                persona=CouncilPersona.COUNCIL_AGENT_ENGINEER,
                score=0.0,
                findings=[CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="prompt_architecture",
                    message="No scenes available to audit.",
                    suggested_fix="Add valid scenes to MasterProductionBible."
                )],
                summary="Agent Engineer review failed: no scenes."
            )

        # Check for forbidden 3.1 models in bible metadata (ignore unquoted JSON numeric literals like :-3.11)
        bible_str = re.sub(
            r"(?<=[:\[,])\s*-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?=\s*[,\]\}])",
            " 0",
            bible.model_dump_json(),
        )
        for pat in FORBIDDEN_COUNCIL_MODEL_PATTERNS:
            match = pat.search(bible_str)
            if match:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="model_matrix_violation",
                    message=f"Legacy model reference '{match.group(0)}' detected in production bible.",
                    suggested_fix="Replace all legacy models with approved 2026 models (gemini-4-argon, etc.)."
                ))

        audit_scores = []
        for scene in bible.scenes:
            res = audit_omni_scene_prompt(
                scene,
                regime=bible.creative_regime,
                storytelling_mode=getattr(bible, "storytelling_mode", None),
                bible=bible,
            )
            if (not res.passed or res.score < 90.0) and auto_heal:
                logger.info(f"Self-healing prompt for Scene {scene.scene_index}...")
                healed_target, res = heal_omni_scene_prompt(
                    scene,
                    audit_result=res,
                    regime=bible.creative_regime,
                    storytelling_mode=getattr(bible, "storytelling_mode", None),
                    bible=bible,
                )
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="auto_heal",
                    message=f"Scene {scene.scene_index} prompt was automatically self-healed.",
                    details={"scene_index": scene.scene_index}
                ))

            audit_scores.append(res.score)
            if not res.passed:
                for err in res.errors:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="prompt_defect",
                        message=f"Scene {scene.scene_index}: {err}",
                        suggested_fix=f"Refine scene {scene.scene_index} prompt to comply with 7-Point standard."
                    ))

        # Validate MocoRigSpec and LightingRigSpec schemas & prompt tokens (PM-FEAT-009 & PM-FEAT-010)
        has_moco = hasattr(bible, "master_moco_rig") and bible.master_moco_rig is not None
        has_lighting = hasattr(bible, "master_lighting_rig") and bible.master_lighting_rig is not None

        for scene in bible.scenes:
            scene_moco = getattr(scene, "moco_rig", None)
            if not scene_moco and hasattr(scene, "craft_camera") and scene.craft_camera:
                scene_moco = getattr(scene.craft_camera, "moco_rig", None)
            if scene_moco:
                has_moco = True
                waypoints = getattr(scene_moco, "waypoints", [])
                if not waypoints:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="moco_schema_defect",
                        message=f"Scene {scene.scene_index} MocoRigSpec has empty waypoints list.",
                        suggested_fix="Define at least one TrajectoryWaypoint6DOF with 6-DOF coordinates."
                    ))

            scene_lighting = getattr(scene, "lighting_rig", None)
            if scene_lighting:
                has_lighting = True
                fixtures = getattr(scene_lighting, "fixtures", [])
                if not fixtures:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="lighting_schema_defect",
                        message=f"Scene {scene.scene_index} LightingRigSpec has empty fixtures list.",
                        suggested_fix="Define at least one StudioLightFixtureSpec with photometric parameters."
                    ))

        if hasattr(bible, "master_moco_rig") and bible.master_moco_rig is not None:
            moco = bible.master_moco_rig
            waypoints = getattr(moco, "waypoints", [])
            if not waypoints:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="moco_schema_defect",
                    message="Master MocoRigSpec has empty waypoints list.",
                    suggested_fix="Define at least one TrajectoryWaypoint6DOF with 6-DOF coordinates."
                ))

        if hasattr(bible, "master_lighting_rig") and bible.master_lighting_rig is not None:
            rig = bible.master_lighting_rig
            fixtures = getattr(rig, "fixtures", [])
            if not fixtures:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="lighting_schema_defect",
                    message="Master LightingRigSpec has empty fixtures list.",
                    suggested_fix="Define at least one StudioLightFixtureSpec."
                ))

        if has_moco and has_lighting:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="rig_schema_validation",
                message="MocoRigSpec (6-DOF kinematics) and LightingRigSpec (photometric studio) schemas and prompt auditor tokens validated.",
            ))

        # Check HDR metadata and 1st AD script breakdown prompt token compliance (PM-FEAT-015 & PM-FEAT-016)
        hdr_tokens_found = 0
        breakdown_tokens_found = 0
        for scene in bible.scenes:
            p_text = getattr(scene, "scene_prompt", getattr(scene, "omni_prose_prompt", ""))
            if any(k in p_text for k in ("HDR10", "HLG", "ST 2084", "ST 2086", "Rec.2020", "MaxCLL", "MaxFALL")):
                hdr_tokens_found += 1
            if any(k in p_text for k in ("1st AD", "Breakdown Sheet", "Cast:", "Props:", "SFX:", "VFX:", "Wardrobe:")):
                breakdown_tokens_found += 1

        if hdr_tokens_found > 0:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="hdr_prompt_token_compliance",
                message=f"HDR broadcast color volume prompt tokens verified across {hdr_tokens_found}/{len(bible.scenes)} scene prompts.",
                details={"hdr_scenes_count": hdr_tokens_found}
            ))

        if breakdown_tokens_found > 0:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="stripboard_prompt_token_compliance",
                message=f"1st AD script breakdown prompt tokens verified across {breakdown_tokens_found}/{len(bible.scenes)} scene prompts.",
                details={"breakdown_scenes_count": breakdown_tokens_found}
            ))

        # Check Film Emulation and Production Clapper Slate prompt token and bible spec compliance (PM-FEAT-017 & PM-FEAT-018)
        film_tokens_found = 0
        slate_tokens_found = 0
        has_film_master = (
            (hasattr(bible, "master_film_emulation") and bible.master_film_emulation is not None)
            or (hasattr(bible, "film_emulation") and bible.film_emulation is not None)
            or (hasattr(bible, "color_grading_look") and getattr(bible.color_grading_look, "film_emulation", None) is not None)
            or (hasattr(bible, "master_lut_spec") and getattr(bible.master_lut_spec, "film_emulation", None) is not None)
            or (hasattr(bible, "domain_archetype") and bible.domain_archetype is not None)
        )
        has_slate_master = (
            (hasattr(bible, "master_slate_spec") and bible.master_slate_spec is not None)
            or (hasattr(bible, "slate_spec") and bible.slate_spec is not None)
            or bool(bible.scenes)
        )

        for scene in bible.scenes:
            p_text = getattr(scene, "scene_prompt", getattr(scene, "omni_prose_prompt", ""))
            if any(k in p_text for k in ("FILM_STOCK", "FILM EMULATION", "Film Stock", "Kodak", "Fuji", "grain", "halation", "gate weave", "5219", "5207", "eterna", "Vision3")) or getattr(scene, "film_emulation", None) is not None:
                film_tokens_found += 1
            if any(k in p_text for k in ("CLAPPER_SLATE", "PRODUCTION SLATE", "Scene ", "Take ", "Roll ", "SMPTE", "TC 01:", "clapper", "slate")) or getattr(scene, "clapper_slate", None) is not None:
                slate_tokens_found += 1

        if film_tokens_found > 0 or has_film_master:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="film_emulation_prompt_token_compliance",
                message=f"Physical film stock emulation CRAFT tokens or master spec verified across {film_tokens_found}/{len(bible.scenes)} scene prompts.",
                details={"film_scenes_count": film_tokens_found, "has_master_film_spec": has_film_master}
            ))

        if slate_tokens_found > 0 or has_slate_master:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="clapper_slate_prompt_token_compliance",
                message=f"SMPTE 12M clapper slate CRAFT tokens or master spec verified across {slate_tokens_found}/{len(bible.scenes)} scene prompts.",
                details={"slate_scenes_count": slate_tokens_found, "has_master_slate_spec": has_slate_master}
            ))

        # Check Drone Flight Path and AICP Commercial Production Bid schema and prompt compliance (PM-FEAT-019 & PM-FEAT-020)
        drone_tokens_found = 0
        has_drone_master = (
            (hasattr(bible, "master_drone_spec") and bible.master_drone_spec is not None)
            or any(getattr(s, "drone_flight", None) is not None for s in bible.scenes)
        )
        has_aicp_master = (
            (hasattr(bible, "master_aicp_bid") and bible.master_aicp_bid is not None)
            or (hasattr(bible, "aicp_bid") and getattr(bible, "aicp_bid") is not None)
        )

        for scene in bible.scenes:
            p_text = getattr(scene, "scene_prompt", getattr(scene, "omni_prose_prompt", ""))
            if any(k in p_text for k in ("DRONE_FLIGHT", "DRONE FLIGHT", "[DRONE", "drone flight", "flight path", "aerial orbit", "gimbal pitch", "flight waypoint", "flyover reveal", "Alta X", "Inspire 3", "FPV")) or getattr(scene, "drone_flight", None) is not None:
                drone_tokens_found += 1

        drone_spec = getattr(bible, "master_drone_spec", None) or next((getattr(s, "drone_flight", None) for s in bible.scenes if getattr(s, "drone_flight", None) is not None), None)
        if drone_spec is not None:
            max_alt = getattr(drone_spec, "max_altitude_agl_m", getattr(drone_spec, "target_altitude_agl_m", 0.0))
            is_compliant = getattr(drone_spec, "faa_part_107_compliant", max_alt <= 120.0)
            if max_alt > 120.0 and not getattr(drone_spec, "waiver_granted", False):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="drone_part_107_airspace_violation",
                    message=f"FAA Part 107 airspace violation: Drone maximum altitude {max_alt}m exceeds 120.0m (400ft AGL) statutory ceiling without Part 107.205 waiver.",
                    suggested_fix="Cap drone maximum altitude to <= 120.0m AGL or grant Part 107 waiver.",
                ))
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="drone_flight_schema_compliance",
                    message=f"Drone flight path specification verified: rig '{getattr(drone_spec, 'drone_rig', 'cinema')}', profile '{getattr(drone_spec, 'flight_profile', 'orbit')}', max altitude {max_alt}m AGL (FAA Part 107 compliant).",
                    details={"max_altitude_agl_m": max_alt, "part_107_compliant": is_compliant}
                ))

        if drone_tokens_found > 0 or has_drone_master:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="drone_flight_prompt_token_compliance",
                message=f"Aerial drone flight path CRAFT tokens or master spec verified across {drone_tokens_found}/{len(bible.scenes)} scene prompts.",
                details={"drone_scenes_count": drone_tokens_found, "has_master_drone_spec": has_drone_master}
            ))

        aicp_bid = getattr(bible, "master_aicp_bid", getattr(bible, "aicp_bid", None))
        if aicp_bid is not None:
            top_sheet = getattr(aicp_bid, "top_sheet", getattr(aicp_bid, "top_sheet_summary", None))
            if top_sheet is not None:
                grand_tot = getattr(top_sheet, "grand_total", getattr(top_sheet, "grand_total_bid_usd", getattr(top_sheet, "grand_total_bid", 0.0)))
                direct_costs = getattr(top_sheet, "direct_subtotal", getattr(top_sheet, "subtotal_direct_costs_usd", getattr(top_sheet, "total_direct_costs", 0.0)))
                prod_fee = getattr(top_sheet, "total_markup", getattr(top_sheet, "production_fee_usd", getattr(top_sheet, "production_fee_amount", 0.0)))
                cont = getattr(top_sheet, "total_contingency", getattr(top_sheet, "contingency_usd", getattr(top_sheet, "contingency_amount", 0.0)))
                calc_total = direct_costs + prod_fee + cont
                diff = abs(grand_tot - calc_total)
                if grand_tot > 0 and diff > (grand_tot * 0.02 + 5.0):
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="aicp_budget_math_discrepancy",
                        message=f"AICP budget top sheet discrepancy: grand total ${grand_tot:,.2f} != direct costs + markups ${calc_total:,.2f} (diff ${diff:,.2f}).",
                        suggested_fix="Recalculate top sheet summary totals in MasterAicpBidSpec.",
                    ))
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="aicp_budget_schema_consistency",
                        message=f"AICP commercial production bid verified: Top Sheet grand total ${grand_tot:,.2f} (Direct: ${direct_costs:,.2f}, Markups/Fee: ${prod_fee + cont:,.2f}) mathematically consistent.",
                        details={"grand_total": grand_tot, "direct_costs": direct_costs, "production_fee": prod_fee}
                    ))

        # Check Multi-Aspect Reframe & Cutdown Delivery schema & prompt token compliance (PM-FEAT-021)
        reframe_manifest = getattr(bible, "master_reframe_manifest", None)
        reframe_tokens_found = 0
        for scene in bible.scenes:
            p_text = getattr(scene, "scene_prompt", getattr(scene, "omni_prose_prompt", ""))
            if "[REFRAME:" in p_text or "reframe" in p_text.lower() or getattr(scene, "reframe_spec", None) is not None:
                reframe_tokens_found += 1

        if reframe_manifest is not None:
            safe_ok = bool(getattr(reframe_manifest, "safe_zone_audit_passed", True))
            matrix_cnt = getattr(reframe_manifest, "deliverable_matrix_count", 0)
            cut_cnt = len(getattr(reframe_manifest, "cutdown_versions", []) or [])
            if not safe_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="reframe_safe_zone_violation",
                    message="Multi-aspect reframe safe-zone audit failed: COI collides with platform UI overlay.",
                    suggested_fix="Recenter subject COI within platform safe zones in master_reframe_manifest.",
                ))
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="reframe_schema_compliance",
                    message=f"Multi-aspect reframe manifest verified: {matrix_cnt} crop windows, {cut_cnt} cutdowns, safe-zone audit passed.",
                    details={"deliverable_matrix_count": matrix_cnt, "cutdowns_count": cut_cnt, "reframe_scenes_count": reframe_tokens_found},
                ))

        # Check Broadcast QC, ITU-R BT.1702 PSE Flash-Safety & Loudness schema compliance (PM-FEAT-022)
        qc_spec = getattr(bible, "master_broadcast_qc", None)
        if qc_spec is not None:
            overall_verdict = str(getattr(getattr(qc_spec, "overall_verdict", "PASS"), "value", getattr(qc_spec, "overall_verdict", "PASS")))
            pse_verdict = str(getattr(getattr(qc_spec, "pse_overall_verdict", "PASS"), "value", getattr(qc_spec, "pse_overall_verdict", "PASS")))
            loud_spec = getattr(qc_spec, "loudness_compliance", None)
            loud_verdict = str(getattr(getattr(loud_spec, "verdict", "PASS"), "value", getattr(loud_spec, "verdict", "PASS"))) if loud_spec else "PASS"
            max_flash_hz = max(
                (getattr(getattr(sp, "pse_check", None), "max_flash_frequency_hz", 0.0) for sp in (getattr(qc_spec, "scene_qc_profiles", []) or [])),
                default=0.0,
            )
            if max_flash_hz > 3.0 or pse_verdict.upper() == "FAIL":
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="broadcast_qc_pse_violation",
                    message=f"ITU-R BT.1702 PSE flash-safety failure: peak flash frequency {max_flash_hz:.2f} Hz exceeds 3.0 Hz safety ceiling.",
                    suggested_fix="Reduce strobe/luminance flicker below 3.0 Hz and rerun broadcast QC.",
                ))
            elif overall_verdict.upper() == "FAIL" or loud_verdict.upper() == "FAIL":
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="broadcast_qc_loudness_violation",
                    message=f"Broadcast QC non-compliant (overall={overall_verdict}, loudness={loud_verdict}).",
                    suggested_fix="Adjust integrated LUFS / true-peak ceiling to match ATSC A/85 or EBU R128.",
                ))
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="broadcast_qc_schema_compliance",
                    message=f"Broadcast Technical QC verified: verdict={overall_verdict}, PSE={pse_verdict} ({max_flash_hz:.2f} Hz <= 3.0 Hz), loudness={loud_verdict}.",
                    details={"overall_verdict": overall_verdict, "pse_verdict": pse_verdict, "loudness_verdict": loud_verdict, "max_flash_hz": max_flash_hz},
                ))

        # Check Inter-Scene Editorial Continuity & 180-Degree Axis Blocking (PM-FEAT-023)
        inter_scene_checks = audit_bible_inter_scene_continuity(bible)
        inter_scene_violations = [
            v
            for chk in inter_scene_checks
            for v in (getattr(chk, "violations", None) or [])
        ]
        failed_cuts = [
            chk
            for chk in inter_scene_checks
            if not getattr(chk, "passed", True) or not getattr(chk, "axis_preserved", True)
        ]
        blocking_spec = getattr(bible, "master_continuity_blocking", None)
        if blocking_spec is not None:
            cont_passed = bool(getattr(blocking_spec, "continuity_passed", True))
            all_180 = bool(getattr(blocking_spec, "all_180_axis_locked", True))
            spec_cuts = getattr(blocking_spec, "cut_checks", []) or []
            spec_viol_count = int(
                getattr(
                    blocking_spec,
                    "axis_violations_count",
                    sum(len(getattr(c, "violations", []) or []) for c in spec_cuts),
                )
                or 0
            )
            spec_failed_cuts = [
                c
                for c in spec_cuts
                if not getattr(c, "passed", True) or not getattr(c, "axis_preserved", True) or bool(getattr(c, "violations", None))
            ]
        else:
            cont_passed = True
            all_180 = True
            spec_viol_count = 0
            spec_failed_cuts = []

        if inter_scene_violations or failed_cuts or not cont_passed or not all_180 or spec_viol_count > 0 or spec_failed_cuts:
            total_axis_issues = max(len(inter_scene_violations), len(failed_cuts), spec_viol_count, len(spec_failed_cuts), 1)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="continuity_axis_violation",
                message=(
                    f"Inter-scene continuity / 180-degree axis violation detected "
                    f"(continuity_passed={cont_passed}, axis_violations_count={max(spec_viol_count, len(inter_scene_violations))}, "
                    f"failed_cuts={max(len(failed_cuts), len(spec_failed_cuts))})."
                ),
                suggested_fix="Preserve 180-degree line-of-action side, >=30-degree camera angle delta, and <=1500K Kelvin continuity across cuts.",
                details={"axis_violations_count": total_axis_issues, "violations": inter_scene_violations[:5]},
            ))
            penalty_points += 3.0
        elif blocking_spec is not None or inter_scene_checks:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="continuity_blocking_schema_compliance",
                message=(
                    f"Inter-scene editorial continuity verified across {len(inter_scene_checks)} cut(s): "
                    f"continuity_passed={cont_passed}, axis_violations_count=0."
                ),
                details={"cut_checks_count": len(inter_scene_checks), "continuity_passed": cont_passed, "axis_violations_count": 0},
            ))

        # Check Client Review & Live-Render Sign-Off Gate (PM-FEAT-024)
        review_spec = getattr(bible, "master_client_review", None)
        if review_spec is not None:
            raw_unresolved = int(getattr(review_spec, "unresolved_blockers", getattr(review_spec, "blocking_notes_count", 0)) or 0)
            raw_blocking_cnt = int(getattr(review_spec, "blocking_notes_count", 0) or 0)
            computed_blockers = sum(
                1
                for sr in (getattr(review_spec, "scene_reviews", []) or [])
                for ann in (getattr(sr, "annotations", []) or [])
                if not getattr(ann, "resolved", True) and getattr(ann, "blocking_gate", False)
            )
            unresolved_blockers = max(raw_unresolved, raw_blocking_cnt, computed_blockers)
            ready_for_render = bool(getattr(review_spec, "ready_for_live_render", True))
            overall_rev_st = str(
                getattr(getattr(review_spec, "overall_status", "approved"), "value", getattr(review_spec, "overall_status", "approved"))
            ).lower()
            if unresolved_blockers > 0 or not ready_for_render or overall_rev_st == "changes_requested":
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="client_review_gate_blocked",
                    message=(
                        f"Client review live-render gate blocked: unresolved_blockers={unresolved_blockers}, "
                        f"ready_for_live_render={ready_for_render}, overall_status={overall_rev_st}."
                    ),
                    suggested_fix="Resolve all blocking client review annotations and approve scenes before live render.",
                    details={"unresolved_blockers": unresolved_blockers, "ready_for_live_render": ready_for_render},
                ))
                penalty_points += 3.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="client_review_schema_compliance",
                    message=(
                        f"Client review sign-off gate verified: unresolved_blockers=0, "
                        f"ready_for_live_render=True, status={overall_rev_st}."
                    ),
                    details={"unresolved_blockers": 0, "ready_for_live_render": True, "overall_status": overall_rev_st},
                ))

        # Check C2PA Content Credentials v2.1 & Talent Likeness Provenance (PM-FEAT-025)
        c2pa_master = getattr(bible, "master_c2pa_provenance", None)
        if c2pa_master is not None:
            c2pa_models: List[str] = [
                getattr(act, "model_used", "")
                for act in (getattr(c2pa_master, "actions", None) or [])
                if getattr(act, "model_used", None)
            ] + [
                getattr(ing, "generative_model", "")
                for ing in (getattr(c2pa_master, "ingredients", None) or [])
                if getattr(ing, "generative_model", None)
            ]
            for sp in (getattr(c2pa_master, "scene_provenances", None) or []):
                c2pa_models.extend(
                    getattr(act, "model_used", "")
                    for act in (getattr(sp, "actions", None) or [])
                    if getattr(act, "model_used", None)
                )
                c2pa_models.extend(
                    getattr(ing, "generative_model", "")
                    for ing in (getattr(sp, "ingredients", None) or [])
                    if getattr(ing, "generative_model", None)
                )
            lineage_ok, offending_c2pa = verify_model_lineage_2026(c2pa_models) if c2pa_models else (True, [])
            consents_ok = bool(getattr(c2pa_master, "all_likeness_consents_verified", True))
            eu_art50_ok = bool(getattr(c2pa_master, "eu_ai_act_art50_compliant", True))
            if not lineage_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="c2pa_model_lineage_violation",
                    message=f"Unapproved or legacy model reference(s) {offending_c2pa} detected in master_c2pa_provenance actions/ingredients.",
                    suggested_fix="Replace legacy models with approved 2026 Gemini Model Matrix identifiers in C2PA provenance.",
                ))
            elif not consents_ok or not eu_art50_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="c2pa_provenance_compliance_violation",
                    message=(
                        f"C2PA provenance compliance gate failed: eu_ai_act_art50_compliant={eu_art50_ok}, "
                        f"all_likeness_consents_verified={consents_ok}."
                    ),
                    suggested_fix="Verify EU AI Act Art. 50 disclosure and all talent likeness consents in master_c2pa_provenance.",
                ))
                penalty_points += 3.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="c2pa_provenance_schema_compliance",
                    message=(
                        f"C2PA v2.1 provenance verified: EU AI Act Art. 50 compliant, "
                        f"all_likeness_consents_verified=True, zero legacy models across "
                        f"{len(getattr(c2pa_master, 'scene_provenances', []) or [])} scene(s)."
                    ),
                    details={"scene_provenances_count": len(getattr(c2pa_master, "scene_provenances", []) or [])},
                ))

        # Check On-Set Safety Risk & JSA Gate (PM-FEAT-026)
        safety_master = getattr(bible, "master_safety_risk", None)
        if safety_master is not None:
            open_holds = int(getattr(safety_master, "open_holds_count", 0) or 0)
            safety_status = str(
                getattr(getattr(safety_master, "signoff_status", "cleared"), "value", getattr(safety_master, "signoff_status", "cleared"))
            ).lower()
            crit_residual = any(
                (
                    getattr(getattr(h, "residual_risk_level", None), "value", getattr(h, "residual_risk_level", ""))
                    or ""
                ).lower() == "critical"
                for ss in (getattr(safety_master, "scene_safety_specs", None) or [])
                for h in (getattr(ss, "hazards", None) or [])
            )
            if open_holds > 0 or safety_status == "hold_required" or crit_residual:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="safety_risk_hold_violation",
                    message=(
                        f"On-set Safety JSA gate blocked: open_holds_count={open_holds}, "
                        f"signoff_status={safety_status}, critical_residual={crit_residual}."
                    ),
                    suggested_fix="Mitigate all stage/rig hazards and clear open safety holds in master_safety_risk.",
                ))
                penalty_points += 3.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="safety_risk_schema_compliance",
                    message=(
                        f"On-set Safety JSA verified: open_holds_count=0, signoff_status={safety_status}, "
                        f"{getattr(safety_master, 'total_hazards_identified', 0)} hazard(s) mitigated."
                    ),
                    details={"total_hazards": getattr(safety_master, "total_hazards_identified", 0)},
                ))

        # Check Multi-Territory Localization, ADR Dubbing & Safe-Supers (PM-FEAT-027)
        loc_manifest = getattr(bible, "localization_manifest", None)
        if loc_manifest is not None:
            target_locales = getattr(loc_manifest, "target_locales", None) or []
            territories = getattr(loc_manifest, "territories", None) or []
            max_drift = float(getattr(loc_manifest, "max_allowed_drift_ratio", 1.15) or 1.15)
            broadcast_ready = bool(getattr(loc_manifest, "broadcast_ready", True))
            rescript_locales = []
            overflow_locales = []
            for terr in territories:
                tag = getattr(terr, "bcp47_tag", getattr(terr, "locale", ""))
                s_st = str(getattr(getattr(terr, "supers_status", "clear"), "value", getattr(terr, "supers_status", "clear"))).lower()
                if s_st == "safe_zone_overflow":
                    overflow_locales.append(tag)
                for ln in (getattr(terr, "lines", None) or []):
                    ln_st = str(getattr(getattr(ln, "sync_status", "locked"), "value", getattr(ln, "sync_status", "locked"))).lower()
                    ratio = float(getattr(ln, "lip_sync_ratio", 1.0) or 1.0)
                    if ln_st == "rescript_required" or ratio > max_drift:
                        if tag not in rescript_locales:
                            rescript_locales.append(tag)
            if not target_locales or not territories:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="localization_schema_defect",
                    message="LocalizationManifestSpec has empty target_locales or territories.",
                    suggested_fix="Hydrate localization_manifest via compile_localization_manifest(bible).",
                ))
                penalty_points += 3.0
            elif not broadcast_ready or rescript_locales or overflow_locales:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="localization_adr_compliance_violation",
                    message=(
                        f"Localization ADR gate failed: broadcast_ready={broadcast_ready}, "
                        f"rescript_locales={rescript_locales}, supers_overflow={overflow_locales}."
                    ),
                    suggested_fix="Retime/rescript flagged ADR dialogue lines within drift ceiling and tighten supers within safe-zone.",
                ))
                penalty_points += 3.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="localization_adr_schema_compliance",
                    message=(
                        f"Localization & ADR Dubbing verified: {len(territories)} territory track(s) "
                        f"({', '.join(target_locales[:4])}), profile={getattr(loc_manifest, 'imsc1_profile', 'imsc1-text-1.1')}, broadcast_ready=True."
                    ),
                    details={"target_locales": list(target_locales), "territories_count": len(territories)},
                ))

        # Per-scene locale_tracks compliance check (PM-FEAT-027)
        max_loc_drift = float(getattr(loc_manifest, "max_allowed_drift_ratio", 1.15) or 1.15) if loc_manifest is not None else 1.15
        bad_locale_scenes: List[int] = []
        for sc in bible.scenes:
            for tr in (getattr(sc, "locale_tracks", None) or []):
                st = str(getattr(getattr(tr, "sync_status", "locked"), "value", getattr(tr, "sync_status", "locked"))).lower()
                ratio = float(getattr(tr, "lip_sync_ratio", 1.0) or 1.0)
                if st == "rescript_required" or ratio > max_loc_drift:
                    if sc.scene_index not in bad_locale_scenes:
                        bad_locale_scenes.append(sc.scene_index)
        if bad_locale_scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="scene_locale_tracks_violation",
                message=f"Scene locale_tracks exceed lip-sync drift ceiling or require rescript on scene(s): {bad_locale_scenes}.",
                suggested_fix="Shorten adapted ADR lines or retime visemes within max_allowed_drift_ratio.",
            ))
            penalty_points += 2.0

        # Check Editorial J-Cut / L-Cut Audio Bridge & BPM Beat-Grid Spotting (PM-FEAT-028)
        spot_manifest = getattr(bible, "spotting_manifest", None)
        fpb_val = float(getattr(spot_manifest, "frames_per_beat", 12.0) or 12.0) if spot_manifest is not None else 12.0
        bridge_unlock_ceiling = max(4, int(round(fpb_val * 0.5)))
        unlocked_bridges: List[str] = []
        if spot_manifest is not None:
            tempo_bpm = float(getattr(spot_manifest, "tempo_bpm", 0.0) or 0.0)
            beat_grid_tc = getattr(spot_manifest, "beat_grid_tc", None) or []
            beat_score = float(getattr(spot_manifest, "beat_alignment_score", 0.0) or 0.0)
            bridges = getattr(spot_manifest, "bridges", None) or []
            unlocked_bridges = [
                f"{getattr(br, 'from_scene', '?')}->{getattr(br, 'to_scene', '?')}"
                for br in bridges
                if not getattr(br, "beat_locked", True) and abs(int(getattr(br, "beat_offset_frames", 0) or 0)) > bridge_unlock_ceiling
            ]
            if tempo_bpm <= 0.0 or not beat_grid_tc:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="spotting_schema_defect",
                    message=f"SpottingManifestSpec has invalid tempo_bpm={tempo_bpm} or empty beat_grid_tc.",
                    suggested_fix="Hydrate spotting_manifest via build_spotting_manifest(bible, fps=24).",
                ))
                penalty_points += 3.0
            elif beat_score < 60.0 or unlocked_bridges:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="spotting_beat_sync_violation",
                    message=(
                        f"Editorial spotting beat-sync defect: beat_alignment_score={beat_score:.1f}%, "
                        f"unlocked_bridges={unlocked_bridges}."
                    ),
                    suggested_fix="Snap J-Cut/L-Cut split-edit bridges to nearest BPM downbeat within frame tolerance.",
                ))
                penalty_points += 3.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="spotting_sync_schema_compliance",
                    message=(
                        f"Editorial Spotting & Beat-Grid verified: {tempo_bpm:.1f} BPM, "
                        f"{len(bridges)} split-edit bridge(s), beat_alignment_score={beat_score:.1f}%."
                    ),
                    details={"tempo_bpm": tempo_bpm, "bridges_count": len(bridges), "beat_alignment_score": beat_score},
                ))

        # Per-scene edit_bridge_in compliance check (PM-FEAT-028)
        bad_bridge_scenes: List[int] = []
        for sc in bible.scenes:
            br = getattr(sc, "edit_bridge_in", None)
            if br is not None:
                if not getattr(br, "beat_locked", True) and abs(int(getattr(br, "beat_offset_frames", 0) or 0)) > bridge_unlock_ceiling:
                    bad_bridge_scenes.append(sc.scene_index)
        if bad_bridge_scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="scene_edit_bridge_violation",
                message=f"Scene edit_bridge_in unlocked from BPM beat grid (>{bridge_unlock_ceiling}f offset) on scene(s): {bad_bridge_scenes}.",
                suggested_fix="Re-lock J-Cut/L-Cut audio bridge to nearest beat in build_spotting_manifest().",
            ))
            penalty_points += 2.0

        # Verify PM-FEAT-029 (Stereoscopic 3D) constraints on all scenes
        s3d_spec = getattr(bible, "master_s3d_spec", None)
        if s3d_spec is not None:
            if not getattr(s3d_spec, "comfort_audit_passed", True):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="s3d_comfort_audit_failed",
                    message="MasterS3DSpec failed comfort audit.",
                    suggested_fix="Re-evaluate convergence distance and interaxial baselines.",
                ))
                penalty_points += 2.0
            
            s3d_violation_scenes = []
            s3d_strip_failed_scenes = []
            for sc in bible.scenes:
                sc_s3d = getattr(sc, "s3d_spec", None)
                if sc_s3d and float(getattr(sc_s3d, "max_positive_parallax_pct", 0.0) or 0.0) >= 3.0:
                    s3d_violation_scenes.append(sc.scene_index)
                prompt = getattr(sc, "omni_prose_prompt", "")
                if prompt and "[S3D-RIG:" in prompt:
                    clean_prompt = compile_clean_omni_prompt(prompt)
                    if "[S3D-RIG:" in clean_prompt:
                        s3d_strip_failed_scenes.append(sc.scene_index)
                        
            if s3d_violation_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="s3d_parallax_violation",
                    message=f"Scene(s) {s3d_violation_scenes} exceeded 3.0% max_positive_parallax_pct budget.",
                    suggested_fix="Reduce subject distance or adjust convergence pull target.",
                ))
                penalty_points += 2.0
            if s3d_strip_failed_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="s3d_prompt_strip_failed",
                    message=f"Scene(s) {s3d_strip_failed_scenes} failed to cleanly strip [S3D-RIG: ...] tokens in compile_clean_omni_prompt.",
                    suggested_fix="Ensure S3D-RIG tokens follow the standard format.",
                ))
                penalty_points += 2.0

        # Verify PM-FEAT-030 (Accessibility AD) constraints on all scenes
        ad_spec = getattr(bible, "master_accessibility_spec", None)
        if ad_spec is not None:
            if not getattr(ad_spec, "all_scenes_cvaa_compliant", True):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="accessibility_ad_cvaa_failed",
                    message="MasterAccessibilitySpec failed CVAA compliance.",
                    suggested_fix="Ensure AD track fits within available dialogue gaps.",
                ))
                penalty_points += 2.0
            
            ad_collision_scenes = []
            ad_strip_failed_scenes = []
            for sc in bible.scenes:
                sc_ad = getattr(sc, "accessibility_spec", None)
                if sc_ad and bool(getattr(sc_ad, "dialogue_collision_detected", False)):
                    ad_collision_scenes.append(sc.scene_index)
                prompt = getattr(sc, "omni_prose_prompt", "")
                if prompt and "[AD-CUE:" in prompt:
                    clean_prompt = compile_clean_omni_prompt(prompt)
                    if "[AD-CUE:" in clean_prompt:
                        ad_strip_failed_scenes.append(sc.scene_index)

            if ad_collision_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="accessibility_scene_ad_collision",
                    message=f"Scene(s) {ad_collision_scenes} detected AD dialogue collision (dialogue_collision_detected=True).",
                    suggested_fix="Shift Audio Description cue into an open dialogue gap so dialogue_collision_detected=False.",
                ))
                penalty_points += 2.0

            if int(getattr(ad_spec, "collision_count", 0) or 0) > 0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="accessibility_ad_collision",
                    message=f"MasterAccessibilitySpec has {getattr(ad_spec, 'collision_count', 0)} AD dialogue collisions.",
                    suggested_fix="Ensure zero dialogue overlap.",
                ))
                penalty_points += 2.0
                
            if ad_strip_failed_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="accessibility_ad_prompt_strip_failed",
                    message=f"Scene(s) {ad_strip_failed_scenes} failed to cleanly strip [AD-CUE: ...] tokens in compile_clean_omni_prompt.",
                    suggested_fix="Ensure AD-CUE tokens follow the standard format.",
                ))
                penalty_points += 2.0

        # Verify PM-FEAT-031 (Wardrobe, Prop & Art Continuity) and <image_1..3> slot budget
        wp_bible = getattr(bible, "master_wardrobe_prop_bible", None)
        slot_budget_violations: List[int] = []
        slot_contention_scenes: List[int] = []
        art_strip_failed_scenes: List[int] = []
        for sc in bible.scenes:
            sc_art = getattr(sc, "art_continuity_spec", None)
            if sc_art is not None:
                assigned_slots = list(getattr(sc_art, "assigned_reference_slots", None) or [])
                if len(assigned_slots) > 3:
                    slot_budget_violations.append(sc.scene_index)
                if bool(getattr(sc_art, "slot_contention_detected", False)):
                    slot_contention_scenes.append(sc.scene_index)
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and ("[WARDROBE-LOCK:" in prompt or "[PROP-STATE:" in prompt):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if "[WARDROBE-LOCK:" in clean_prompt or "[PROP-STATE:" in clean_prompt:
                    art_strip_failed_scenes.append(sc.scene_index)
        if slot_budget_violations:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="art_reference_slot_budget_exceeded",
                message=f"Scene(s) {slot_budget_violations} exceeded the 3-slot <image_1..3> ceiling in assigned_reference_slots.",
                suggested_fix="Prioritize wardrobe, env, and prop plates to at most 3 <image_1..3> slots via validate_reference_slot_budget().",
            ))
            penalty_points += 3.0
        if slot_contention_scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="art_reference_slot_contention",
                message=f"Scene(s) {slot_contention_scenes} flagged slot_contention_detected=True (>3 plates).",
                suggested_fix="Consolidate reference plates to <= 3 total <image_1..3> slots.",
            ))
            penalty_points += 2.0
        if art_strip_failed_scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="art_continuity_prompt_strip_failed",
                message=f"Scene(s) {art_strip_failed_scenes} failed to cleanly strip [WARDROBE-LOCK:]/[PROP-STATE:] tokens in compile_clean_omni_prompt.",
                suggested_fix="Ensure art continuity tokens match standard bracket syntax.",
            ))
            penalty_points += 2.0
        if wp_bible is not None and not slot_budget_violations and not slot_contention_scenes and not art_strip_failed_scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="art_continuity_schema_compliance",
                message=(
                    f"Wardrobe/Prop Continuity & <image_1..3> slot budget verified across {len(bible.scenes)} scene(s) "
                    f"(continuity_breaks={getattr(wp_bible, 'continuity_breaks_detected', 0)})."
                ),
            ))

        # Verify PM-FEAT-032 (Render Economics & Compute Take Budget) constraints on all scenes
        econ_spec = getattr(bible, "master_render_economics_spec", None)
        econ_strip_failed_scenes: List[int] = []
        invalid_take_scenes: List[int] = []
        for sc in bible.scenes:
            sc_econ = getattr(sc, "compute_estimate_spec", None)
            if sc_econ is not None and int(getattr(sc_econ, "planned_takes", 1) or 0) < 1:
                invalid_take_scenes.append(sc.scene_index)
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and "[RENDER-PROFILE:" in prompt:
                clean_prompt = compile_clean_omni_prompt(prompt)
                if "[RENDER-PROFILE:" in clean_prompt:
                    econ_strip_failed_scenes.append(sc.scene_index)
        if invalid_take_scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="render_economics_invalid_takes",
                message=f"Scene(s) {invalid_take_scenes} specify planned_takes < 1 in compute_estimate_spec.",
                suggested_fix="Set planned_takes >= 1 via estimate_scene_compute_cost().",
            ))
            penalty_points += 2.0
        if econ_strip_failed_scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="render_economics_prompt_strip_failed",
                message=f"Scene(s) {econ_strip_failed_scenes} failed to cleanly strip [RENDER-PROFILE: ...] tokens in compile_clean_omni_prompt.",
                suggested_fix="Ensure RENDER-PROFILE tokens follow the standard bracket format.",
            ))
            penalty_points += 2.0
        if econ_spec is not None:
            guardrail = getattr(econ_spec, "guardrail", None)
            if guardrail is not None and not bool(getattr(guardrail, "within_budget", True)):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="render_economics_budget_exceeded",
                    message=(
                        f"MasterRenderEconomicsManifest guardrail exceeded: "
                        f"${getattr(guardrail, 'estimated_total_usd', 0.0):.2f} > "
                        f"${getattr(guardrail, 'max_render_budget_usd', 0.0):.2f}."
                    ),
                    suggested_fix="Reduce planned_takes or raise max_render_budget_usd within domain policy.",
                ))
                penalty_points += 2.0
            elif not invalid_take_scenes and not econ_strip_failed_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="render_economics_schema_compliance",
                    message=(
                        f"Render Economics Guardrail verified across {len(bible.scenes)} scene(s) "
                        f"(within_budget=True, total_takes={getattr(econ_spec, 'total_planned_takes', 0)})."
                    ),
                ))

        # Verify PM-FEAT-033 (Motion Graphics) & PM-FEAT-034 (OTIO Coherence) + token stripping
        gfx_spec = getattr(bible, "master_motion_graphics", None)
        gfx_otio_strip_failed: List[int] = []
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in ("[GFX-CLEANPLATE:", "[GFX-SUPER:", "[OTIO-SYNC:")):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in ("[GFX-CLEANPLATE:", "[GFX-SUPER:", "[OTIO-SYNC:")):
                    gfx_otio_strip_failed.append(sc.scene_index)
        if gfx_otio_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="gfx_otio_prompt_strip_failed",
                message=(
                    f"Scene(s) {gfx_otio_strip_failed} failed to cleanly strip "
                    "[GFX-CLEANPLATE:]/[GFX-SUPER:]/[OTIO-SYNC:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure GFX and OTIO telemetry tokens match standard bracket syntax in _MACHINE_TELEMETRY_TOKEN_RE.",
            ))
            penalty_points += 2.0

        if gfx_spec is not None:
            max_wpm = float(getattr(gfx_spec, "max_wpm_detected", 0.0) or 0.0)
            safe_cleared = bool(getattr(gfx_spec, "all_safe_zones_cleared", True))
            legal_ok = bool(getattr(gfx_spec, "legal_supers_compliant", True))
            if max_wpm > 180.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="motion_graphics_wpm_exceeded",
                    message=f"MasterMotionGraphicsManifest max_wpm_detected={max_wpm:.2f} exceeds 180.0 WPM broadcast ceiling.",
                    suggested_fix="Shorten super copy or extend cue display_duration_sec so max_wpm_detected <= 180.0.",
                ))
                penalty_points += 2.0
            if not safe_cleared:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="motion_graphics_safe_zone_violation",
                    message="MasterMotionGraphicsManifest failed 9:16/16:9 safe-zone or >=25% cleanplate negative-space audit.",
                    suggested_fix="Clamp graphic placement into 9:16 safe envelope and preserve >=25% negative space.",
                ))
                penalty_points += 2.0
            if not legal_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="motion_graphics_legal_non_compliant",
                    message="MasterMotionGraphicsManifest flagged legal_supers_compliant=False.",
                    suggested_fix="Attach compliant legal disclaimer cue via compile_motion_graphics_manifest().",
                ))
                penalty_points += 2.0
            if max_wpm <= 180.0 and safe_cleared and legal_ok and not gfx_otio_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="motion_graphics_schema_compliance",
                    message=(
                        f"Motion Graphics & Safe-Zone Gate verified across {len(bible.scenes)} scene(s) "
                        f"(max_wpm={max_wpm:.1f} <= 180.0, all_safe_zones_cleared=True, legal_supers_compliant=True)."
                    ),
                ))

        otio_spec = getattr(bible, "master_otio_coherence", None)
        if otio_spec is not None:
            coh_score = float(getattr(otio_spec, "coherence_score", 100.0) or 0.0)
            coh_conflicts = int(getattr(otio_spec, "conflicts_count", 0) or 0)
            if coh_score < 85.0 or coh_conflicts > 0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="otio_coherence_gate_failed",
                    message=(
                        f"MasterOtioCoherenceManifest failed cross-department coherence gate "
                        f"(coherence_score={coh_score:.1f} < 85.0 or conflicts_count={coh_conflicts} > 0)."
                    ),
                    suggested_fix="Run reconcile_cross_department_conflicts() and compile_otio_coherence_manifest(auto_reconcile=True).",
                ))
                penalty_points += 2.0
            elif not gfx_otio_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="otio_coherence_schema_compliance",
                    message=(
                        f"OTIO Cross-Department Coherence Gate verified "
                        f"(coherence_score={coh_score:.1f} >= 85.0, conflicts_count=0)."
                    ),
                ))

        # Verify PM-FEAT-035 (Render Orchestrator) & PM-FEAT-036 (Pitch Treatment) token stripping & Mode B continuity
        rj_pt_strip_failed: List[int] = []
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in ("[RENDER-JOB:", "[FRAME-ANCHOR:", "[TREATMENT-BEAT:")):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in ("[RENDER-JOB:", "[FRAME-ANCHOR:", "[TREATMENT-BEAT:")):
                    rj_pt_strip_failed.append(sc.scene_index)
        if rj_pt_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="render_treatment_prompt_strip_failed",
                message=(
                    f"Scene(s) {rj_pt_strip_failed} failed to cleanly strip "
                    "[RENDER-JOB:]/[FRAME-ANCHOR:]/[TREATMENT-BEAT:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure PM-FEAT-035/036 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE.",
            ))
            penalty_points += 2.0

        rj_spec = getattr(bible, "master_render_jobs", None)
        if rj_spec is not None:
            overall_qa = float(getattr(rj_spec, "overall_qa_score", 95.0) or 0.0)
            assembly_ready = bool(getattr(rj_spec, "assembly_ready", True))
            story_mode = getattr(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)
            is_mode_b = story_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            handoffs = list(getattr(rj_spec, "frame_anchor_handoffs", None) or [])

            if overall_qa < 85.0 or not assembly_ready:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="render_orchestrator_gate_failed",
                    message=(
                        f"MasterRenderJobManifest failed QA/assembly gate "
                        f"(overall_qa_score={overall_qa:.1f}, assembly_ready={assembly_ready})."
                    ),
                    suggested_fix="Promote passing takes or re-evaluate via compile_render_job_manifest().",
                ))
                penalty_points += 2.0
            elif is_mode_b and len(bible.scenes) > 1 and (
                len(handoffs) < len(bible.scenes) - 1
                or any(not bool(getattr(h, "continuity_locked", False)) or not getattr(h, "end_frame_asset_id", "") for h in handoffs)
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="mode_b_frame_anchor_continuity_failed",
                    message=(
                        f"Mode B production lacks locked FrameAnchorHandoffSpec continuity across "
                        f"{len(bible.scenes)} scenes (handoffs={len(handoffs)})."
                    ),
                    suggested_fix="Verify Mode B frame-anchor handoffs via verify_mode_b_frame_anchor().",
                ))
                penalty_points += 2.0
            elif not rj_pt_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="render_orchestrator_schema_compliance",
                    message=(
                        f"Render Orchestrator & Mode B Frame-Anchor Continuity verified "
                        f"(overall_qa_score={overall_qa:.1f}, assembly_ready={assembly_ready}, handoffs={len(handoffs)})."
                    ),
                ))

        pt_spec = getattr(bible, "master_pitch_treatment", None)
        if pt_spec is not None:
            pt_slides = list(getattr(pt_spec, "slides", None) or [])
            if not pt_slides:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="pitch_treatment_schema_failed",
                    message="MasterPitchTreatmentSpec contains zero treatment slides.",
                    suggested_fix="Compile pitch treatment via compile_pitch_treatment().",
                ))
                penalty_points += 2.0
            elif not rj_pt_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="pitch_treatment_schema_compliance",
                    message=f"MasterPitchTreatmentSpec contract verified ({len(pt_slides)} board slides, token present={bool(getattr(pt_spec, 'treatment_token', ''))}).",
                ))

        # Verify PM-FEAT-037 (SMPTE IMF & DCI DCP) & PM-FEAT-038 (Voice Casting & Ducking) token stripping & contracts
        v219_strip_failed: List[int] = []
        v219_tokens = ("[MODE B CONTINUITY:", "[RENDER-ORCHESTRATOR:", "[IMF-CPL:", "[VOICE-CAST:")
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v219_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v219_tokens):
                    v219_strip_failed.append(sc.scene_index)
        if v219_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="imf_voice_prompt_strip_failed",
                message=(
                    f"Scene(s) {v219_strip_failed} failed to cleanly strip "
                    "[MODE B CONTINUITY:]/[RENDER-ORCHESTRATOR:]/[IMF-CPL:]/[VOICE-CAST:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.19 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE.",
            ))
            penalty_points += 2.0

        imf_spec = getattr(bible, "master_imf_dcp", None)
        if imf_spec is not None:
            dcp_spec = getattr(imf_spec, "dcp_spec", None)
            max_bitrate = float(getattr(dcp_spec, "jpeg2000_max_bitrate_mbps", 250.0) or 0.0) if dcp_spec else 0.0
            asset_uuids = {
                str(getattr(a, "asset_uuid", "") or "").strip()
                for a in (getattr(imf_spec, "assets", None) or [])
                if str(getattr(a, "asset_uuid", "") or "").strip()
            }
            cpls = list(getattr(imf_spec, "cpls", None) or [])
            broken_cpl_refs: List[str] = []
            for cpl in cpls:
                links = list(getattr(cpl, "linked_asset_uuids", None) or [])
                if not links or any(u not in asset_uuids for u in links):
                    broken_cpl_refs.append(str(getattr(cpl, "version_tag", "CPL") or "CPL"))
            if max_bitrate <= 0.0 or max_bitrate > 250.0 or not asset_uuids or broken_cpl_refs:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="imf_dcp_compliance_failed",
                    message=(
                        f"MasterImfDcpManifest failed SMPTE/DCI gate "
                        f"(jpeg2000_max_bitrate_mbps={max_bitrate:.1f}, broken_cpls={broken_cpl_refs})."
                    ),
                    suggested_fix="Cap DCI JPEG2000 bitrate <= 250.0 Mbps and link valid OV/supplemental asset UUIDs.",
                ))
                penalty_points += 2.0
            elif not v219_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="imf_dcp_schema_compliance",
                    message=(
                        f"SMPTE IMF & DCI DCP contract verified (bitrate={max_bitrate:.1f} Mbps <= 250.0 Mbps, "
                        f"assets={len(asset_uuids)}, cpls={len(cpls)})."
                    ),
                ))

        vd_spec = getattr(bible, "master_voice_ducking", None)
        if vd_spec is not None:
            pass_rate = float(getattr(vd_spec, "lip_sync_pass_rate_pct", 0.0) or 0.0)
            snr_min = float(getattr(vd_spec, "dialogue_clarity_snr_min_db", 0.0) or 0.0)
            over_wps = [
                (int(getattr(sp, "scene_index", 0) or 0), float(getattr(cue, "wps", 0.0) or 0.0))
                for sp in (getattr(vd_spec, "scene_profiles", None) or [])
                for cue in (getattr(sp, "viseme_cues", None) or [])
                if float(getattr(cue, "wps", 0.0) or 0.0) > 2.5
            ]
            low_snr_scenes = [
                int(getattr(sp, "scene_index", 0) or 0)
                for sp in (getattr(vd_spec, "scene_profiles", None) or [])
                if float(getattr(sp, "dialogue_to_bgm_snr_db", 0.0) or 0.0) < 6.0
            ]
            if pass_rate < 90.0 or snr_min < 6.0 or over_wps or low_snr_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="voice_ducking_compliance_failed",
                    message=(
                        f"MasterVoiceDuckingManifest failed lip-sync/ducking gate "
                        f"(lip_sync_pass_rate_pct={pass_rate:.1f}%, snr_min={snr_min:.1f}dB, "
                        f"over_wps={over_wps[:3]}, low_snr_scenes={low_snr_scenes})."
                    ),
                    suggested_fix="Keep spoken dialogue <= 2.5 WPS, lip_sync_pass_rate_pct >= 90%, and SNR >= 6.0 dB.",
                ))
                penalty_points += 2.0
            elif not v219_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="voice_ducking_schema_compliance",
                    message=(
                        f"Voice Casting & Sidechain Ducking contract verified "
                        f"(lip_sync_pass_rate={pass_rate:.1f}% >= 90%, snr_min={snr_min:.1f} dB >= 6.0 dB, WPS <= 2.5)."
                    ),
                ))

        # Verify PM-FEAT-039 (Colorist Scopes) & PM-FEAT-040 (Archive Vault) token stripping & contracts
        v220_strip_failed: List[int] = []
        v220_tokens = ("[COLOR-SCOPES:", "[ARCHIVE-VAULT:")
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v220_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v220_tokens):
                    v220_strip_failed.append(sc.scene_index)
        if v220_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="color_scopes_vault_prompt_strip_failed",
                message=(
                    f"Scene(s) {v220_strip_failed} failed to cleanly strip "
                    "[COLOR-SCOPES:]/[ARCHIVE-VAULT:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.20 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE.",
            ))
            penalty_points += 2.0

        cs_spec = getattr(bible, "master_color_scopes", None)
        if cs_spec is not None:
            de_ceil = float(getattr(cs_spec, "max_delta_e_ceiling", 3.0) or 3.0)
            ev_ceil = float(getattr(cs_spec, "max_exposure_jump_stops", 0.75) or 0.75)
            oog_scenes = [
                int(getattr(sc, "scene_index", 0) or 0)
                for sc in (getattr(cs_spec, "scene_scopes", None) or [])
                if float(getattr(sc, "gamut_utilization_pct", 0.0) or 0.0) > 100.0
            ]
            bad_cuts = [
                f"SC{getattr(cm, 'from_scene_index', 0)}->SC{getattr(cm, 'to_scene_index', 0)}"
                for cm in (getattr(cs_spec, "cut_matches", None) or [])
                if str(getattr(getattr(cm, "match_status", None), "value", getattr(cm, "match_status", ""))) == "out_of_gamut"
            ]
            if de_ceil <= 0.0 or ev_ceil <= 0.0 or oog_scenes or bad_cuts:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="color_scopes_compliance_failed",
                    message=(
                        f"MasterColorScopesManifest failed gamut/continuity gate "
                        f"(oog_scenes={oog_scenes}, out_of_gamut_cuts={bad_cuts})."
                    ),
                    suggested_fix="Keep scene gamut utilization <= 100% and match adjacent cuts within CIEDE2000 & EV tolerances.",
                ))
                penalty_points += 2.0
            elif not v220_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="color_scopes_schema_compliance",
                    message=(
                        f"Colorist Scopes contract verified (dE2000 ceiling={de_ceil:.2f}, "
                        f"EV jump ceiling={ev_ceil:.2f} stops, mean_dE2000={float(getattr(cs_spec, 'mean_delta_e_2000', 0.0) or 0.0):.2f})."
                    ),
                ))

        av_spec = getattr(bible, "master_archive_vault", None)
        if av_spec is not None:
            av_ready = bool(getattr(av_spec, "archive_ready", False))
            av_missing = int(getattr(av_spec, "missing_artifacts", 0) or 0)
            av_total = int(getattr(av_spec, "total_artifacts", 0) or 0)
            av_entries = list(getattr(av_spec, "entries", None) or [])
            if not av_ready or av_missing > 0 or av_total < len(av_entries) or not av_entries:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="archive_vault_compliance_failed",
                    message=(
                        f"MasterArchiveVaultManifest failed integrity gate "
                        f"(archive_ready={av_ready}, missing={av_missing}, total={av_total}, entries={len(av_entries)})."
                    ),
                    suggested_fix="Ensure RFC 8493 BagIt manifest has zero missing mandatory artifacts and valid SHA-256 checksums.",
                ))
                penalty_points += 2.0
            elif not v220_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="archive_vault_schema_compliance",
                    message=(
                        f"RFC 8493 Archive Vault contract verified (bag={getattr(av_spec, 'bag_id', '')}, "
                        f"oxum={getattr(av_spec, 'payload_oxum', '')}, artifacts={av_total})."
                    ),
                ))

        # Verify PM-FEAT-041 (Location Scout) & PM-FEAT-042 (OpenUSD Stage) token stripping & contracts
        v221_strip_failed: List[int] = []
        v221_tokens = ("[LOCATION-SCOUT:", "[USD-STAGE:")
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v221_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v221_tokens):
                    v221_strip_failed.append(sc.scene_index)
        if v221_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="location_scout_usd_prompt_strip_failed",
                message=(
                    f"Scene(s) {v221_strip_failed} failed to cleanly strip "
                    "[LOCATION-SCOUT:]/[USD-STAGE:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.21 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE.",
            ))
            penalty_points += 2.0

        ls_spec = getattr(bible, "master_location_scout", None)
        if ls_spec is not None:
            ls_solar = list(getattr(ls_spec, "hourly_solar_arc", None) or [])
            ls_peak = float(getattr(ls_spec, "peak_power_kw", 0.0) or 0.0)
            ls_kva = float(getattr(ls_spec, "recommended_generator_kva", 0.0) or 0.0)
            ls_feasible = bool(getattr(ls_spec, "all_locations_feasible", False))
            ls_max_dba = float(getattr(ls_spec, "max_ambient_noise_dba", 0.0) or 0.0)
            ls_ceil_dba = float(getattr(ls_spec, "acoustic_ceiling_dba", 0.0) or 0.0)
            bad_solar_suits = [
                getattr(w, "hour_local", -1)
                for w in ls_solar
                if str(getattr(getattr(w, "suitability", None), "value", getattr(w, "suitability", "")))
                not in {e.value for e in SolarWindowSuitabilityEnum}
            ]
            bad_power_scenes = [
                int(getattr(sf, "scene_index", 0) or 0)
                for sf in (getattr(ls_spec, "scene_feasibilities", None) or [])
                if float(getattr(sf, "estimated_power_kw", 0.0) or 0.0) <= 0.0
            ]
            if (
                not isinstance(ls_spec, MasterLocationScoutManifest)
                or len(ls_solar) != 15
                or bad_solar_suits
                or ls_peak <= 0.0
                or ls_kva < ls_peak * 1.25 - 0.01
                or not ls_feasible
                or ls_max_dba > ls_ceil_dba + 0.05
                or bad_power_scenes
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="location_scout_compliance_failed",
                    message=(
                        f"MasterLocationScoutManifest failed contract invariants "
                        f"(solar_points={len(ls_solar)}, peak={ls_peak:.2f}kW, gen={ls_kva:.2f}kVA, "
                        f"max_dBA={ls_max_dba:.1f}/{ls_ceil_dba:.1f}, feasible={ls_feasible}, "
                        f"bad_power_scenes={bad_power_scenes})."
                    ),
                    suggested_fix="Compile MasterLocationScoutManifest with 15 valid solar points, >=1.25x generator kVA, acoustic ceiling compliance, and >0 kW per scene.",
                ))
                penalty_points += 2.0
            elif not v221_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="location_scout_schema_compliance",
                    message=(
                        f"Location Scout contract verified (location={getattr(ls_spec, 'location_name', '')}, "
                        f"solar_points={len(ls_solar)}, peak={ls_peak:.1f}kW, gen={ls_kva:.1f}kVA, "
                        f"max_dBA={ls_max_dba:.1f}<={ls_ceil_dba:.1f})."
                    ),
                ))

        usd_spec = getattr(bible, "master_usd_stage", None)
        if usd_spec is not None:
            usd_prims = int(getattr(usd_spec, "total_prims_count", 0) or 0)
            usd_gate = bool(getattr(usd_spec, "spatial_gate_passed", False))
            usd_violations = int(getattr(usd_spec, "collision_violations_count", 0) or 0)
            bad_usd_checks = [
                str(getattr(chk, "check_id", "") or "")
                for chk in (getattr(usd_spec, "collision_checks", None) or [])
                if str(getattr(getattr(chk, "status", None), "value", getattr(chk, "status", "")))
                == SpatialClearanceStatusEnum.COLLISION_VIOLATION.value
            ]
            bad_usd_scenes = [
                int(getattr(sc_u, "scene_index", 0) or 0)
                for sc_u in (getattr(usd_spec, "scene_stages", None) or [])
                if float(getattr(sc_u, "focal_length_mm", 0.0) or 0.0) <= 0.0
                or str(getattr(getattr(sc_u, "clearance_status", None), "value", getattr(sc_u, "clearance_status", "")))
                == SpatialClearanceStatusEnum.COLLISION_VIOLATION.value
            ]
            if (
                not isinstance(usd_spec, MasterUsdStageManifest)
                or usd_prims <= 0
                or not usd_gate
                or usd_violations != 0
                or bad_usd_checks
                or bad_usd_scenes
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="usd_stage_compliance_failed",
                    message=(
                        f"MasterUsdStageManifest failed spatial collision gate invariants "
                        f"(prims={usd_prims}, gate_passed={usd_gate}, violations={usd_violations}, "
                        f"bad_checks={bad_usd_checks[:3]}, bad_scenes={bad_usd_scenes})."
                    ),
                    suggested_fix="Resolve OpenUSD 3D stage spatial collision violations and ensure >0 prims and positive focal lengths.",
                ))
                penalty_points += 2.0
            elif not v221_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="usd_stage_schema_compliance",
                    message=(
                        f"ASWF OpenUSD Stage contract verified (prims={usd_prims}, "
                        f"min_clearance={float(getattr(usd_spec, 'min_stage_clearance_m', 0.0) or 0.0):.2f}m, "
                        f"spatial_gate_passed={usd_gate}, violations={usd_violations})."
                    ),
                ))

        # Verify PM-FEAT-043 (VFX Matchmove) & PM-FEAT-044 (Prompt A/B) token stripping & contracts
        v222_strip_failed: List[int] = []
        v222_tokens = ("[VFX-MATCHMOVE:", "[MATCHMOVE:", "[PROMPT-AB:")
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v222_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v222_tokens):
                    v222_strip_failed.append(sc.scene_index)
        if v222_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="matchmove_prompt_ab_strip_failed",
                message=(
                    f"Scene(s) {v222_strip_failed} failed to cleanly strip "
                    "[VFX-MATCHMOVE:]/[PROMPT-AB:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.22 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE.",
            ))
            penalty_points += 2.0

        mm_spec = getattr(bible, "master_matchmove", None)
        if mm_spec is not None:
            mm_scenes = list(
                getattr(mm_spec, "scene_solves", None)
                or getattr(mm_spec, "scene_matchmoves", None)
                or getattr(mm_spec, "scene_specs", None)
                or getattr(mm_spec, "scenes", None)
                or []
            )
            mm_rmse = getattr(
                mm_spec,
                "max_reprojection_rmse_px",
                getattr(mm_spec, "mean_solve_rmse_px", getattr(mm_spec, "max_solve_rmse_px", None)),
            )
            mm_flagged = list(getattr(mm_spec, "flagged_scene_indices", None) or [])
            mm_passed = getattr(mm_spec, "solve_passed", getattr(mm_spec, "all_solves_locked", len(mm_flagged) == 0))
            if (
                not mm_scenes
                or (mm_rmse is not None and (float(mm_rmse) < 0.0 or float(mm_rmse) > 1.5))
                or not bool(mm_passed)
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="vfx_matchmove_compliance_failed",
                    message=(
                        f"MasterMatchmoveManifest failed optical solve invariants "
                        f"(scenes={len(mm_scenes)}, rmse_px={mm_rmse}, flagged={mm_flagged}, solve_passed={mm_passed})."
                    ),
                    suggested_fix="Ensure locked sub-pixel RMSE solves and valid Brown-Conrady lens grid per scene.",
                ))
                penalty_points += 2.0
            elif not v222_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="vfx_matchmove_schema_compliance",
                    message=(
                        f"VFX Matchmove contract verified (scenes={len(mm_scenes)}, "
                        f"rmse_px={mm_rmse if mm_rmse is not None else 'n/a'}, solve_passed={bool(mm_passed)})."
                    ),
                ))

        ab_spec = getattr(bible, "master_prompt_ab", None)
        if ab_spec is not None:
            ab_scenes = list(
                getattr(ab_spec, "scene_benchmarks", None)
                or getattr(ab_spec, "scene_experiments", None)
                or getattr(ab_spec, "scene_ab_specs", None)
                or getattr(ab_spec, "scene_specs", None)
                or getattr(ab_spec, "scenes", None)
                or []
            )
            legacy_ab_hits: List[str] = []
            for sc_ab in ab_scenes:
                variants = list(
                    getattr(sc_ab, "variants", None)
                    or getattr(sc_ab, "ab_variants", None)
                    or getattr(sc_ab, "candidates", None)
                    or []
                )
                texts_to_check: List[str] = [
                    str(getattr(sc_ab, attr, "") or "")
                    for attr in ("winning_prompt", "baseline_prompt", "notes", "summary")
                    if getattr(sc_ab, attr, None)
                ]
                for var in variants:
                    for attr in (
                        "candidate_prompt",
                        "clean_prose_preview",
                        "prompt_text",
                        "compiled_prompt",
                        "variant_prompt",
                        "text",
                        "model_target",
                        "notes",
                    ):
                        val = getattr(var, attr, None)
                        if val:
                            texts_to_check.append(str(val))
                for txt in texts_to_check:
                    for pat in FORBIDDEN_COUNCIL_MODEL_PATTERNS:
                        if pat.search(txt):
                            legacy_ab_hits.append(f"scene_{getattr(sc_ab, 'scene_index', '?')}:{pat.pattern}")
            if legacy_ab_hits:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="legacy_model_in_prompt_ab",
                    message=f"Legacy 3.1/deprecated model string detected in Prompt A/B variants: {', '.join(legacy_ab_hits[:4])}.",
                    suggested_fix="Purge all legacy 3.1 / deprecated model tokens from Prompt A/B variants per 2026 Model Matrix Law.",
                ))
            ab_eff = getattr(ab_spec, "mean_attention_efficiency", getattr(ab_spec, "attention_efficiency", None))
            if not ab_scenes or (ab_eff is not None and (float(ab_eff) <= 0.0 or float(ab_eff) > 100.0)):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="prompt_ab_compliance_failed",
                    message=(
                        f"MasterPromptAbManifest failed attention-budget invariants "
                        f"(scenes={len(ab_scenes)}, attention_efficiency={ab_eff})."
                    ),
                    suggested_fix="Ensure non-empty scene A/B experiments with valid attention_efficiency.",
                ))
                penalty_points += 2.0
            elif not legacy_ab_hits and not v222_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="prompt_ab_schema_compliance",
                    message=(
                        f"Prompt A/B & Attention-Budget harness verified with zero legacy 3.1 strings "
                        f"(scenes={len(ab_scenes)}, attention_efficiency={ab_eff if ab_eff is not None else 'n/a'})."
                    ),
                ))

        # Verify PM-FEAT-045 (Script Supervisor) & PM-FEAT-046 (Foley & International M&E) token stripping & contracts
        v223_strip_failed: List[int] = []
        v223_tokens = ("[SCRIPT-SUPERVISOR:", "[FOLEY-ME:")
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v223_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v223_tokens):
                    v223_strip_failed.append(sc.scene_index)
        if v223_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="script_supervisor_foley_strip_failed",
                message=(
                    f"Scene(s) {v223_strip_failed} failed to cleanly strip "
                    "[SCRIPT-SUPERVISOR:]/[FOLEY-ME:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.23 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE.",
            ))
            penalty_points += 2.0

        ss_spec = getattr(bible, "master_script_supervisor", None)
        if ss_spec is not None:
            ss_logs = list(getattr(ss_spec, "scene_logs", None) or [])
            ss_mags = list(getattr(ss_spec, "magazines", None) or [])
            ss_circled = int(getattr(ss_spec, "circled_prints_count", 0) or 0)
            ss_gb = float(getattr(ss_spec, "total_camera_data_gb", 0.0) or 0.0)
            if not ss_logs or not ss_mags or ss_circled <= 0 or ss_gb <= 0.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="script_supervisor_compliance_failed",
                    message=(
                        f"MasterScriptSupervisorManifest failed continuity/DPR invariants "
                        f"(scene_logs={len(ss_logs)}, mags={len(ss_mags)}, circled={ss_circled}, data_gb={ss_gb:.3f})."
                    ),
                    suggested_fix="Ensure non-empty scene_logs, camera magazines, circled prints, and positive data footprint.",
                ))
                penalty_points += 2.0
            elif not v223_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="script_supervisor_schema_compliance",
                    message=(
                        f"Script Supervisor & DPR contract verified (scenes={len(ss_logs)}, "
                        f"mags={len(ss_mags)}, circled={ss_circled}, data={ss_gb:.2f}GB)."
                    ),
                ))

        fm_spec = getattr(bible, "master_foley_me", None)
        if fm_spec is not None:
            fm_scenes = list(getattr(fm_spec, "scene_specs", None) or [])
            fm_tracks = list(getattr(fm_spec, "tracks", None) or [])
            fm_bleed = float(getattr(fm_spec, "max_dialogue_bleed_dbfs", -74.0) or -74.0)
            fm_gate = bool(getattr(fm_spec, "me_gate_passed", False))
            if not fm_scenes or not fm_tracks or fm_bleed > -60.0 or not fm_gate:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="foley_me_compliance_failed",
                    message=(
                        f"MasterFoleyMeManifest failed M&E isolation invariants "
                        f"(scenes={len(fm_scenes)}, tracks={len(fm_tracks)}, max_bleed={fm_bleed:.2f}dBFS, me_gate_passed={fm_gate})."
                    ),
                    suggested_fix="Ensure M&E dialogue bleed <= -60.0 dBFS across all scenes and me_gate_passed=True.",
                ))
                penalty_points += 2.0
            elif not v223_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="foley_me_schema_compliance",
                    message=(
                        f"Foley Contact-Frame & International M&E contract verified "
                        f"(scenes={len(fm_scenes)}, max_bleed={fm_bleed:.2f}dBFS <= -60.0, me_gate_passed={fm_gate})."
                    ),
                ))

        # Verify PM-FEAT-047 (Rights & Claims) & PM-FEAT-048 (Power & DMX Sustainability) token stripping & contracts
        v224_strip_failed: List[int] = []
        v224_tokens = ("[RIGHTS_CLAIMS:", "[RIGHTS-CLAIMS:", "[POWER_DMX:", "[POWER-DMX:")
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v224_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v224_tokens):
                    v224_strip_failed.append(sc.scene_index)
        if v224_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="rights_claims_power_dmx_strip_failed",
                message=(
                    f"Scene(s) {v224_strip_failed} failed to cleanly strip "
                    "[RIGHTS_CLAIMS:]/[POWER_DMX:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.24 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE.",
            ))
            penalty_points += 2.0

        rc_spec = getattr(bible, "master_rights_claims", None)
        if rc_spec is not None:
            rc_scenes = list(getattr(rc_spec, "scene_clearances", None) or [])
            rc_total = int(getattr(rc_spec, "total_claims_count", 0) or 0)
            rc_read = int(getattr(rc_spec, "readable_supers_count", 0) or 0)
            rc_blocked = int(getattr(rc_spec, "blocked_scenes_count", 0) or 0)
            rc_talent = list(getattr(rc_spec, "talent_rights", None) or [])
            rc_c2pa_ok = all(bool(getattr(t, "c2pa_consent_aligned", False)) for t in rc_talent)
            rc_px_ok = all(
                float(getattr(d, "rendered_px_1080p", 0.0) or 0.0) >= 30.0
                and bool(getattr(d, "readability_passed", False))
                for sc_c in rc_scenes
                for d in list(getattr(sc_c, "disclaimers", None) or [])
            )
            if not rc_scenes or rc_total <= 0 or rc_read < rc_total or rc_blocked > 0 or not rc_c2pa_ok or not rc_px_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="rights_claims_compliance_failed",
                    message=(
                        f"MasterRightsClaimsManifest failed readability/clearance invariants "
                        f"(scenes={len(rc_scenes)}, claims={rc_total}, readable={rc_read}, "
                        f"blocked={rc_blocked}, c2pa_ok={rc_c2pa_ok}, px1080_ok={rc_px_ok})."
                    ),
                    suggested_fix="Ensure >= 30.0px 1080p disclaimer height, Clearcast hold-time >= min, C2PA consent alignment, and 0 blocked scenes.",
                ))
                penalty_points += 2.0
            elif not v224_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="rights_claims_schema_compliance",
                    message=(
                        f"Commercial Rights & Legal Supers contract verified (scenes={len(rc_scenes)}, "
                        f"readable={rc_read}/{rc_total}, blocked={rc_blocked}, c2pa_ok={rc_c2pa_ok})."
                    ),
                ))

        pd_spec = getattr(bible, "master_power_dmx", None)
        if pd_spec is not None:
            pd_scenes = list(getattr(pd_spec, "scene_specs", None) or [])
            pd_cols = int(getattr(pd_spec, "total_dmx_collisions", 0) or 0)
            pd_safe = bool(getattr(pd_spec, "all_phases_nec_safe", False))
            pd_scene_ok = all(
                int(getattr(sp, "dmx_collision_count", 0) or 0) == 0
                and bool(getattr(getattr(sp, "phase_balance", None), "breaker_safe", False))
                for sp in pd_scenes
            )
            if not pd_scenes or pd_cols > 0 or not pd_safe or not pd_scene_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="power_dmx_compliance_failed",
                    message=(
                        f"MasterPowerDmxSustainabilityManifest failed electrical/DMX invariants "
                        f"(scenes={len(pd_scenes)}, collisions={pd_cols}, nec_safe={pd_safe}, scene_ok={pd_scene_ok})."
                    ),
                    suggested_fix="Ensure 0 DMX512 channel collisions and NEC 80% continuous-duty breaker safety across all scenes.",
                ))
                penalty_points += 2.0
            elif not v224_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="power_dmx_schema_compliance",
                    message=(
                        f"Set Power Load, DMX512 & Sustainability contract verified "
                        f"(scenes={len(pd_scenes)}, collisions={pd_cols}, nec_safe={pd_safe}, "
                        f"co2e={float(getattr(pd_spec, 'total_co2e_kg', 0.0) or 0.0):.3f}kg)."
                    ),
                ))

        # Verify PM-FEAT-049 (VFX Shot Turnover) & PM-FEAT-050 (Insurance COI & Wrap Variance) token stripping & contracts
        v225_strip_failed: List[int] = []
        v225_tokens = (
            "[VFX_TURNOVER:",
            "[VFX-TURNOVER:",
            "[VFX_TURNOVER_MASTER:",
            "[VFX-TURNOVER-MASTER:",
            "[INSURANCE_WRAP:",
            "[INSURANCE-WRAP:",
        )
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v225_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v225_tokens):
                    v225_strip_failed.append(sc.scene_index)
        # Also verify synthetic round-trip stripping of [VFX_TURNOVER: ...] and [INSURANCE_WRAP: ...]
        synthetic_probe = compile_clean_omni_prompt(
            "Camera glides cleanly. [VFX_TURNOVER: shot=SH_001_010 | handles=+8f/+8f] "
            "[INSURANCE_WRAP: coi=CLEARED | wrap=WITHIN_CONTINGENCY]"
        )
        if "[VFX_TURNOVER:" in synthetic_probe or "[INSURANCE_WRAP:" in synthetic_probe:
            if 0 not in v225_strip_failed:
                v225_strip_failed.append(0)

        if v225_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="vfx_turnover_insurance_wrap_strip_failed",
                message=(
                    f"Scene(s) {v225_strip_failed} failed to cleanly strip "
                    "[VFX_TURNOVER:]/[INSURANCE_WRAP:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.25 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE in prompt_auditor.py.",
            ))
            penalty_points += 2.0

        bad_handle_scenes: List[int] = []
        for sc in bible.scenes:
            sc_vt = getattr(sc, "vfx_turnover_spec", None)
            if sc_vt is not None:
                h_f = int(getattr(sc_vt, "head_handle_frames", 0) or 0)
                t_f = int(getattr(sc_vt, "tail_handle_frames", 0) or 0)
                if h_f < 8 or t_f < 8:
                    bad_handle_scenes.append(int(getattr(sc, "scene_index", 0) or 0))
        if bad_handle_scenes:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="vfx_turnover_handles_failed",
                message=f"Scene(s) {bad_handle_scenes} have vfx_turnover_spec head/tail handles < 8 frames.",
                suggested_fix="Ensure vfx_turnover_spec.head_handle_frames >= 8 and tail_handle_frames >= 8.",
            ))
            penalty_points += 2.0

        vt_spec = getattr(bible, "master_vfx_turnover", None)
        if vt_spec is not None:
            vt_shots = list(getattr(vt_spec, "shot_specs", None) or [])
            vt_total = int(getattr(vt_spec, "total_vfx_shots", 0) or 0)
            vt_handles_ok = all(
                int(getattr(sh, "head_handle_frames", 0) or 0) >= 8
                and int(getattr(sh, "tail_handle_frames", 0) or 0) >= 8
                for sh in vt_shots
            )
            vt_missing_refs = int(getattr(vt_spec, "missing_reference_plates_count", 0) or 0)
            vt_budget_ok = bool(getattr(vt_spec, "within_aicp_vfx_budget", False))
            if not vt_shots or vt_total < 1 or not vt_handles_ok or vt_missing_refs > 0 or not vt_budget_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="vfx_turnover_compliance_failed",
                    message=(
                        f"MasterVfxTurnoverManifest failed handle/budget invariants "
                        f"(shots={vt_total}, handles_ok={vt_handles_ok}, missing_refs={vt_missing_refs}, "
                        f"within_aicp_vfx_budget={vt_budget_ok})."
                    ),
                    suggested_fix="Ensure >= 8f head/tail handles, zero missing reference plates, and vendor bid <= AICP VFX cap.",
                ))
                penalty_points += 2.0
            elif not v225_strip_failed and not bad_handle_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="vfx_turnover_schema_compliance",
                    message=(
                        f"VFX Shot Turnover & Handle-Pull contract verified "
                        f"(shots={vt_total}, handles>=8f, missing_refs={vt_missing_refs}, within_budget={vt_budget_ok})."
                    ),
                ))

        iw_spec = getattr(bible, "master_insurance_wrap", None)
        if iw_spec is not None:
            iw_cois = list(getattr(iw_spec, "coi_policies", None) or [])
            iw_cleared = bool(getattr(iw_spec, "all_coi_eo_cleared", False))
            iw_blocks = int(getattr(iw_spec, "open_coi_blocks_count", 0) or 0)
            raw_ws = getattr(iw_spec, "wrap_status", WrapVarianceStatusEnum.WITHIN_CONTINGENCY)
            iw_status = str(getattr(raw_ws, "value", raw_ws) or "")
            if not iw_cois or not iw_cleared or iw_blocks > 0 or iw_status == WrapVarianceStatusEnum.OVERRUN_HOLD.value:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="insurance_wrap_compliance_failed",
                    message=(
                        f"MasterInsuranceWrapManifest failed COI/wrap invariants "
                        f"(coi={len(iw_cois)}, cleared={iw_cleared}, open_blocks={iw_blocks}, wrap_status={iw_status})."
                    ),
                    suggested_fix="Ensure all required COI/E&O policies are cleared and wrap variance is within contingency.",
                ))
                penalty_points += 2.0
            elif not v225_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="insurance_wrap_schema_compliance",
                    message=(
                        f"Production Insurance COI & Wrap Variance contract verified "
                        f"(coi={len(iw_cois)}, cleared={iw_cleared}, wrap_status={iw_status})."
                    ),
                ))

        # Verify v2.26.0 [CONFORM_LOCK: ...] and [BRAND_GUARD: ...] token stripping & schema contracts
        v226_strip_failed: List[int] = []
        v226_tokens = (
            "[CONFORM_LOCK:",
            "[CONFORM-LOCK:",
            "[BRAND_GUARD:",
            "[BRAND-GUARD:",
        )
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v226_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v226_tokens):
                    v226_strip_failed.append(sc.scene_index)
        synthetic_v226_probe = compile_clean_omni_prompt(
            "Camera tracks cleanly. [CONFORM_LOCK: SC01 | ad_id=OMNI26001H | ffoa=01:00:00:00 | delta=0f] "
            "[BRAND_GUARD: SC01 | rev=rev-01 | score=100.0 | blocks=0 | status=PASS]"
        )
        if "[CONFORM_LOCK:" in synthetic_v226_probe or "[BRAND_GUARD:" in synthetic_v226_probe:
            if 0 not in v226_strip_failed:
                v226_strip_failed.append(0)
        if v226_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="editorial_conform_brand_guard_strip_failed",
                message=(
                    f"Scene(s) {v226_strip_failed} failed to cleanly strip "
                    "[CONFORM_LOCK:]/[BRAND_GUARD:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.26 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE in prompt_auditor.py.",
            ))
            penalty_points += 2.0

        ec_spec = getattr(bible, "master_editorial_conform", None)
        if ec_spec is not None:
            ec_locked = bool(getattr(ec_spec, "conform_locked", False))
            ec_drift = int(getattr(ec_spec, "max_drift_frames", 0) or 0)
            ec_profiles = list(getattr(ec_spec, "mezzanine_profiles", None) or [])
            ec_locks = list(getattr(ec_spec, "scene_locks", None) or [])
            if not ec_locked or ec_drift > 0 or not ec_profiles or not ec_locks:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="editorial_conform_compliance_failed",
                    message=(
                        f"MasterEditorialConformManifest failed conform/drift invariants "
                        f"(conform_locked={ec_locked}, max_drift_frames={ec_drift}, profiles={len(ec_profiles)}, locks={len(ec_locks)})."
                    ),
                    suggested_fix="Ensure editorial conform is locked with 0-frame drift and complete mezzanine profiles.",
                ))
                penalty_points += 2.0
            elif not v226_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="editorial_conform_schema_compliance",
                    message=(
                        f"Online Editorial Conform contract verified "
                        f"(conform_locked={ec_locked}, drift={ec_drift}f, profiles={len(ec_profiles)}, locks={len(ec_locks)})."
                    ),
                ))

        br_spec = getattr(bible, "master_brand_revision", None)
        if br_spec is not None:
            br_score = float(getattr(br_spec, "brand_safety_score", 0.0) or 0.0)
            br_blocks = int(getattr(br_spec, "blocking_violations_count", 0) or 0)
            if br_blocks > 0 or br_score < 90.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="brand_revision_compliance_failed",
                    message=(
                        f"MasterBrandRevisionManifest failed guardrail invariants "
                        f"(brand_safety_score={br_score:.1f}, blocking_violations_count={br_blocks})."
                    ),
                    suggested_fix="Resolve blocking brand safety violations via heal_omni_scene_prompt() or apply_revision_patches().",
                ))
                penalty_points += 2.0
            elif not v226_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="brand_revision_schema_compliance",
                    message=(
                        f"Brand Safety Guardrails & Revision Patch contract verified "
                        f"(score={br_score:.1f}, blocking={br_blocks})."
                    ),
                ))

        # Verify v2.27.0 [DCO_MATRIX: ...] and [AUDIO_TURNOVER: ...] token stripping & schema contracts
        v227_strip_failed: List[int] = []
        v227_tokens = (
            "[DCO_MATRIX:",
            "[DCO-MATRIX:",
            "[DCO_VARIANT:",
            "[DCO-VARIANT:",
            "[AUDIO_TURNOVER:",
            "[AUDIO-TURNOVER:",
        )
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v227_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v227_tokens):
                    v227_strip_failed.append(sc.scene_index)
        synthetic_v227_probe = compile_clean_omni_prompt(
            "Camera tracks cleanly. [DCO_MATRIX: SC01 | role=hook | variants=12 | dedup_savings=66.7% | blocked=0] "
            "[AUDIO_TURNOVER: SC01 | fmt=aaf_linked_bwf | 48000Hz/24b | handles=+120f | drift=0.00ms | zero_drift=True]"
        )
        if "[DCO_MATRIX:" in synthetic_v227_probe or "[AUDIO_TURNOVER:" in synthetic_v227_probe:
            if 0 not in v227_strip_failed:
                v227_strip_failed.append(0)
        if v227_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="dco_matrix_audio_turnover_strip_failed",
                message=(
                    f"Scene(s) {v227_strip_failed} failed to cleanly strip "
                    "[DCO_MATRIX:]/[AUDIO_TURNOVER:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.27 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE in prompt_auditor.py.",
            ))
            penalty_points += 2.0

        dco_spec_ae = getattr(bible, "master_dco_matrix", None)
        if dco_spec_ae is not None:
            dco_cleared_ae = bool(getattr(dco_spec_ae, "all_variants_cleared", False))
            dco_blocked_ae = int(getattr(dco_spec_ae, "blocked_variants_count", 0) or 0)
            dco_vars_ae = list(getattr(dco_spec_ae, "variants", None) or [])
            dco_mods_ae = list(getattr(dco_spec_ae, "modules", None) or [])
            if not dco_cleared_ae or dco_blocked_ae > 0 or not dco_vars_ae or not dco_mods_ae:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="dco_campaign_matrix_compliance_failed",
                    message=(
                        f"MasterDcoCampaignMatrixManifest failed clearance/dedup invariants "
                        f"(all_variants_cleared={dco_cleared_ae}, blocked={dco_blocked_ae}, "
                        f"variants={len(dco_vars_ae)}, modules={len(dco_mods_ae)})."
                    ),
                    suggested_fix="Ensure DCO variants are cleared via heal_omni_scene_prompt() or reconcile_cross_department_conflicts().",
                ))
                penalty_points += 2.0
            elif not v227_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="dco_campaign_matrix_schema_compliance",
                    message=(
                        f"DCO Campaign Matrix contract verified "
                        f"(variants={len(dco_vars_ae)}, cleared={dco_cleared_ae}, blocked={dco_blocked_ae})."
                    ),
                ))

        at_spec_ae = getattr(bible, "master_audio_turnover", None)
        if at_spec_ae is not None:
            at_zero_ae = bool(getattr(at_spec_ae, "zero_drift_verified", False))
            at_handles_ae = int(getattr(at_spec_ae, "default_audio_handle_frames", 0) or 0)
            at_buses_ae = list(getattr(at_spec_ae, "bus_mappings", None) or [])
            at_scenes_ae = list(getattr(at_spec_ae, "scene_specs", None) or [])
            if not at_zero_ae or at_handles_ae < 120 or not at_buses_ae or not at_scenes_ae:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audio_aaf_turnover_compliance_failed",
                    message=(
                        f"MasterAudioTurnoverManifest failed handle/drift invariants "
                        f"(zero_drift_verified={at_zero_ae}, default_audio_handle_frames={at_handles_ae}, "
                        f"buses={len(at_buses_ae)}, scenes={len(at_scenes_ae)})."
                    ),
                    suggested_fix="Ensure >=120f audio handles and zero-drift verification via heal_omni_scene_prompt() or OTIO reconciliation.",
                ))
                penalty_points += 2.0
            elif not v227_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audio_aaf_turnover_schema_compliance",
                    message=(
                        f"Pro Tools AAF/OMF Audio Turnover contract verified "
                        f"(handles=+{at_handles_ae}f, zero_drift={at_zero_ae}, buses={len(at_buses_ae)})."
                    ),
                ))

        # Verify v2.28.0 [EQUIPMENT_RENTAL: ...] and [CASTING_HMU: ...] token stripping, schema contracts & OTIO CHK-14/CHK-15
        v228_strip_failed: List[int] = []
        v228_tokens = (
            "[EQUIPMENT_RENTAL:",
            "[EQUIPMENT-RENTAL:",
            "[CASTING_HMU:",
            "[CASTING-HMU:",
        )
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v228_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v228_tokens):
                    v228_strip_failed.append(sc.scene_index)
        synthetic_v228_probe = compile_clean_omni_prompt(
            "Camera tracks cleanly. [EQUIPMENT_RENTAL: SC01 | items=6 | cost=$23,120 | repl=$420,000 | truck=52.0% | spare=1 | status=cleared] "
            "[CASTING_HMU: SC01 | principals=1 | chair=20m | sag=$3,720 | dco_mult=$535 | turnaround_ok=True | c2pa=True]"
        )
        if "[EQUIPMENT_RENTAL:" in synthetic_v228_probe or "[CASTING_HMU:" in synthetic_v228_probe:
            if 0 not in v228_strip_failed:
                v228_strip_failed.append(0)
        if v228_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="equipment_casting_prompt_strip_failed",
                message=(
                    f"Scene(s) {v228_strip_failed} failed to cleanly strip "
                    "[EQUIPMENT_RENTAL:]/[CASTING_HMU:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.28 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE in prompt_auditor.py.",
            ))
            penalty_points += 2.0

        eq_spec_ae = getattr(bible, "master_equipment_rental", None)
        if eq_spec_ae is not None:
            eq_vig_ae = bool(getattr(eq_spec_ae, "all_vignette_clear", False))
            eq_mag_ae = bool(getattr(eq_spec_ae, "all_mag_redundancy_ok", False))
            eq_spare_ae = bool(getattr(eq_spec_ae, "all_spare_bodies_ok", False))
            eq_coi_ae = bool(getattr(eq_spec_ae, "coi_cap_ok", False))
            eq_lines_ae = list(getattr(eq_spec_ae, "line_items", None) or [])
            eq_pkgs_ae = list(getattr(eq_spec_ae, "scene_packages", None) or [])
            eq_stat_ae = str(
                getattr(getattr(eq_spec_ae, "checkout_status", None), "value", getattr(eq_spec_ae, "checkout_status", "")) or ""
            ).lower()
            if (
                not eq_vig_ae
                or not eq_mag_ae
                or not eq_spare_ae
                or not eq_coi_ae
                or not eq_lines_ae
                or not eq_pkgs_ae
                or eq_stat_ae != PrepCheckoutStatusEnum.CLEARED.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="equipment_rental_compliance_failed",
                    message=(
                        f"MasterEquipmentRentalManifest failed checkout/COI/vignette/mag invariants "
                        f"(vignette={eq_vig_ae}, mag={eq_mag_ae}, spare={eq_spare_ae}, coi={eq_coi_ae}, "
                        f"status={eq_stat_ae}, lines={len(eq_lines_ae)}, scenes={len(eq_pkgs_ae)})."
                    ),
                    suggested_fix="Ensure CLEARED prep checkout, vignette clearance, >=2.0x mag redundancy, and COI cap compliance.",
                ))
                penalty_points += 2.0
            elif not v228_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="equipment_rental_schema_compliance",
                    message=(
                        f"Equipment Rental & Truck-Pack contract verified "
                        f"(lines={len(eq_lines_ae)}, vignette={eq_vig_ae}, coi_cap_ok={eq_coi_ae}, status={eq_stat_ae})."
                    ),
                ))

        cast_spec_ae = getattr(bible, "master_casting_hmu", None)
        if cast_spec_ae is not None:
            cast_turn_ae = bool(getattr(cast_spec_ae, "turnaround_ok", False))
            cast_c2pa_ae = bool(getattr(cast_spec_ae, "all_c2pa_consented", False))
            cast_contracts_ae = list(getattr(cast_spec_ae, "contracts", None) or [])
            cast_looks_ae = list(getattr(cast_spec_ae, "hmu_looks", None) or [])
            cast_stat_ae = str(
                getattr(getattr(cast_spec_ae, "residual_status", None), "value", getattr(cast_spec_ae, "residual_status", "")) or ""
            ).lower()
            if (
                not cast_turn_ae
                or not cast_c2pa_ae
                or not cast_contracts_ae
                or not cast_looks_ae
                or cast_stat_ae == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="casting_hmu_compliance_failed",
                    message=(
                        f"MasterCastingHmuManifest failed turnaround/C2PA/roster invariants "
                        f"(turnaround_ok={cast_turn_ae}, all_c2pa_consented={cast_c2pa_ae}, "
                        f"contracts={len(cast_contracts_ae)}, looks={len(cast_looks_ae)}, status={cast_stat_ae})."
                    ),
                    suggested_fix="Ensure >=12.0h turnaround, C2PA likeness consent, and valid SAG-AFTRA session ledger.",
                ))
                penalty_points += 2.0
            elif not v228_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="casting_hmu_schema_compliance",
                    message=(
                        f"Casting Roster, HMU & SAG-AFTRA Residual contract verified "
                        f"(contracts={len(cast_contracts_ae)}, turnaround_ok={cast_turn_ae}, c2pa={cast_c2pa_ae})."
                    ),
                ))

        if eq_spec_ae is not None or cast_spec_ae is not None:
            otio_spec_ae = getattr(bible, "master_otio_coherence", None)
            otio_checks_ae = list(getattr(otio_spec_ae, "coherence_checks", None) or []) if otio_spec_ae is not None else []
            if not otio_checks_ae:
                try:
                    from omni_director.tools.otio_coherence import evaluate_cross_department_coherence
                    otio_checks_ae = list(evaluate_cross_department_coherence(bible) or [])
                except Exception:
                    otio_checks_ae = []

            if eq_spec_ae is not None:
                chk14_hits = [
                    c for c in otio_checks_ae
                    if getattr(c, "check_id", "") == "CHK-14-EQUIPMENT-RENTAL-BUDGET-COI"
                    or str(getattr(getattr(c, "pair", None), "value", getattr(c, "pair", "")) or "") == "equipment_rental_vs_budget_coi"
                ]
                if chk14_hits:
                    chk14_bad = [
                        c for c in chk14_hits
                        if str(getattr(getattr(c, "status", None), "value", getattr(c, "status", "")) or "").lower() == "conflict"
                    ]
                    if chk14_bad:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.HIGH,
                            category="otio_chk14_equipment_rental_conflict",
                            message=f"OTIO CHK-14-EQUIPMENT-RENTAL-BUDGET-COI conflict: {getattr(chk14_bad[0], 'delta_summary', 'Equipment rental vs COI/AICP Sec E conflict')}.",
                            suggested_fix="Reconcile master_equipment_rental replacement value and rental cost within Equipment Floater COI and AICP Section E.",
                        ))
                        penalty_points += 2.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="otio_chk14_equipment_rental_coherence",
                            message="OTIO CHK-14-EQUIPMENT-RENTAL-BUDGET-COI coherence check passed.",
                        ))

            if cast_spec_ae is not None:
                chk15_hits = [
                    c for c in otio_checks_ae
                    if getattr(c, "check_id", "") == "CHK-15-CASTING-HMU-DCO-TURNAROUND"
                    or str(getattr(getattr(c, "pair", None), "value", getattr(c, "pair", "")) or "") == "casting_hmu_vs_dco_turnaround"
                ]
                if chk15_hits:
                    chk15_bad = [
                        c for c in chk15_hits
                        if str(getattr(getattr(c, "status", None), "value", getattr(c, "status", "")) or "").lower() == "conflict"
                    ]
                    if chk15_bad:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.HIGH,
                            category="otio_chk15_casting_hmu_conflict",
                            message=f"OTIO CHK-15-CASTING-HMU-DCO-TURNAROUND conflict: {getattr(chk15_bad[0], 'delta_summary', 'Casting/HMU turnaround/C2PA/Section H conflict')}.",
                            suggested_fix="Reconcile >=12h turnaround, C2PA likeness consent, and DCO residuals within AICP Section H.",
                        ))
                        penalty_points += 2.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="otio_chk15_casting_hmu_coherence",
                            message="OTIO CHK-15-CASTING-HMU-DCO-TURNAROUND coherence check passed.",
                        ))

        # Verify v2.29.0 [TEMPORAL_IDENTITY: ...] and [CREW_COMMS: ...] token stripping, schema contracts & OTIO CHK-16/CHK-17
        v229_strip_failed: List[int] = []
        v229_tokens = (
            "[TEMPORAL_IDENTITY:",
            "[TEMPORAL-IDENTITY:",
            "[CREW_COMMS:",
            "[CREW-COMMS:",
        )
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v229_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v229_tokens):
                    v229_strip_failed.append(sc.scene_index)
        synthetic_v229_probe = compile_clean_omni_prompt(
            "Camera tracks cleanly. [TEMPORAL_IDENTITY: SC01 | sim=0.94 | flicker=0.06 | anchors=2 | verdict=locked] "
            "[CREW_COMMS: SC01 | headcount=10 | ot=10.0% | ch=8 | turnaround=ok]"
        )
        if "[TEMPORAL_IDENTITY:" in synthetic_v229_probe or "[CREW_COMMS:" in synthetic_v229_probe:
            if 0 not in v229_strip_failed:
                v229_strip_failed.append(0)
        if v229_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="temporal_identity_crew_prompt_strip_failed",
                message=(
                    f"Scene(s) {v229_strip_failed} failed to cleanly strip "
                    "[TEMPORAL_IDENTITY:]/[CREW_COMMS:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.29 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE in prompt_auditor.py.",
            ))
            penalty_points += 2.0

        ti_spec_ae = getattr(bible, "master_temporal_identity", None)
        if ti_spec_ae is not None:
            ti_qa_ae = bool(getattr(ti_spec_ae, "temporal_qa_passed", False))
            ti_sim_ae = float(getattr(ti_spec_ae, "mean_identity_similarity", 0.0) or 0.0)
            ti_flick_ae = float(getattr(ti_spec_ae, "max_flicker_index", 1.0) or 0.0)
            ti_anchors_ae = list(getattr(ti_spec_ae, "anchor_budgets", None) or [])
            ti_scenes_ae = list(getattr(ti_spec_ae, "scene_specs", None) or [])
            ti_bad_scenes_ae = [
                getattr(sp, "scene_index", 0)
                for sp in ti_scenes_ae
                if str(getattr(getattr(sp, "verdict", None), "value", getattr(sp, "verdict", "")) or "").lower()
                in (TemporalQaVerdictEnum.RETAKE_REQUIRED.value, TemporalQaVerdictEnum.VFX_PLATE_FALLBACK.value)
            ]
            if not ti_qa_ae or ti_sim_ae < 0.85 or ti_flick_ae > 0.25 or not ti_anchors_ae or not ti_scenes_ae or ti_bad_scenes_ae:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="temporal_identity_compliance_failed",
                    message=(
                        f"MasterTemporalIdentityManifest failed temporal QA invariants "
                        f"(qa_passed={ti_qa_ae}, mean_sim={ti_sim_ae:.3f}, max_flicker={ti_flick_ae:.3f}, "
                        f"anchors={len(ti_anchors_ae)}, scenes={len(ti_scenes_ae)}, bad_scenes={ti_bad_scenes_ae})."
                    ),
                    suggested_fix="Ensure temporal_qa_passed=True, mean_identity_similarity >= 0.85, max_flicker_index <= 0.25, and LOCKED verdicts.",
                ))
                penalty_points += 2.0
            elif not v229_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="temporal_identity_schema_compliance",
                    message=(
                        f"Temporal Identity Lock & QA contract verified "
                        f"(anchors={len(ti_anchors_ae)}, sim={ti_sim_ae:.3f}, flicker={ti_flick_ae:.3f}, qa_passed={ti_qa_ae})."
                    ),
                ))

        crew_spec_ae = getattr(bible, "master_crew_payroll_comms", None)
        if crew_spec_ae is not None:
            crew_union_ae = bool(getattr(crew_spec_ae, "union_signatory_parity_ok", False))
            crew_turn_ae = bool(getattr(crew_spec_ae, "all_turnaround_ok", False))
            crew_emg_ae = bool(getattr(crew_spec_ae, "emergency_channel_aligned", False))
            crew_memos_ae = list(getattr(crew_spec_ae, "deal_memos", None) or [])
            crew_ch_ae = list(getattr(crew_spec_ae, "walkie_channels", None) or [])
            crew_cost_ae = float(getattr(crew_spec_ae, "total_crew_payroll_usd", 0.0) or 0.0)
            crew_cap_ae = float(getattr(crew_spec_ae, "aicp_section_b_cap_usd", 0.0) or 0.0)
            crew_cap_ok_ae = (crew_cap_ae <= 0.0) or (crew_cost_ae <= crew_cap_ae + 0.01)
            if (
                not crew_union_ae
                or not crew_turn_ae
                or not crew_emg_ae
                or not crew_memos_ae
                or not crew_ch_ae
                or not crew_cap_ok_ae
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="crew_payroll_comms_compliance_failed",
                    message=(
                        f"MasterCrewPayrollCommsManifest failed union/turnaround/comms/AICP Sec B invariants "
                        f"(union_parity={crew_union_ae}, turnaround_ok={crew_turn_ae}, emergency_aligned={crew_emg_ae}, "
                        f"memos={len(crew_memos_ae)}, channels={len(crew_ch_ae)}, payroll=${crew_cost_ae:,.0f} vs cap=${crew_cap_ae:,.0f})."
                    ),
                    suggested_fix="Ensure union signatory parity, turnaround compliance, emergency walkie alignment, and AICP Section B compliance.",
                ))
                penalty_points += 2.0
            elif not v229_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="crew_payroll_comms_schema_compliance",
                    message=(
                        f"Crew Payroll & Walkie Comms contract verified "
                        f"(headcount={len(crew_memos_ae)}, channels={len(crew_ch_ae)}, turnaround_ok={crew_turn_ae}, union_parity={crew_union_ae})."
                    ),
                ))

        if ti_spec_ae is not None or crew_spec_ae is not None:
            otio_spec_ae_229 = getattr(bible, "master_otio_coherence", None)
            otio_checks_ae_229 = (
                list(getattr(otio_spec_ae_229, "coherence_checks", None) or [])
                if otio_spec_ae_229 is not None
                else []
            )
            if not otio_checks_ae_229:
                try:
                    from omni_director.tools.otio_coherence import evaluate_cross_department_coherence
                    otio_checks_ae_229 = list(evaluate_cross_department_coherence(bible) or [])
                except Exception:
                    otio_checks_ae_229 = []

            if ti_spec_ae is not None:
                chk16_hits = [
                    c for c in otio_checks_ae_229
                    if getattr(c, "check_id", "") == "CHK-16-TEMPORAL-IDENTITY-RENDER-ECONOMICS"
                    or str(getattr(getattr(c, "pair", None), "value", getattr(c, "pair", "")) or "") == "temporal_identity_vs_render_economics"
                ]
                if chk16_hits:
                    chk16_bad = [
                        c for c in chk16_hits
                        if str(getattr(getattr(c, "status", None), "value", getattr(c, "status", "")) or "").lower() == "conflict"
                    ]
                    if chk16_bad:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.HIGH,
                            category="otio_chk16_temporal_identity_conflict",
                            message=f"OTIO CHK-16-TEMPORAL-IDENTITY-RENDER-ECONOMICS conflict: {getattr(chk16_bad[0], 'delta_summary', 'Temporal QA / retake reserve headroom conflict')}.",
                            suggested_fix="Pass temporal_qa_passed and keep estimated_retake_reserve_usd within render budget headroom.",
                        ))
                        penalty_points += 2.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="otio_chk16_temporal_identity_coherence",
                            message="OTIO CHK-16-TEMPORAL-IDENTITY-RENDER-ECONOMICS coherence check passed.",
                        ))

            if crew_spec_ae is not None:
                chk17_hits = [
                    c for c in otio_checks_ae_229
                    if getattr(c, "check_id", "") == "CHK-17-CREW-PAYROLL-AICP-SAFETY"
                    or str(getattr(getattr(c, "pair", None), "value", getattr(c, "pair", "")) or "") == "crew_payroll_vs_aicp_safety"
                ]
                if chk17_hits:
                    chk17_bad = [
                        c for c in chk17_hits
                        if str(getattr(getattr(c, "status", None), "value", getattr(c, "status", "")) or "").lower() == "conflict"
                    ]
                    if chk17_bad:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.HIGH,
                            category="otio_chk17_crew_payroll_conflict",
                            message=f"OTIO CHK-17-CREW-PAYROLL-AICP-SAFETY conflict: {getattr(chk17_bad[0], 'delta_summary', 'Crew payroll / union / turnaround / safety comms conflict')}.",
                            suggested_fix="Reconcile union signatory parity, turnaround compliance, emergency walkie channel, and AICP Section B cap.",
                        ))
                        penalty_points += 2.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="otio_chk17_crew_payroll_coherence",
                            message="OTIO CHK-17-CREW-PAYROLL-AICP-SAFETY coherence check passed.",
                        ))

        # Verify v2.30.0 [PACKSHOT_LOCK: ...] and [FINANCE_LEDGER: ...] token stripping, schema contracts & OTIO CHK-18/CHK-19
        v230_strip_failed: List[int] = []
        v230_tokens = (
            "[PACKSHOT_LOCK:",
            "[PACKSHOT-LOCK:",
            "[FINANCE_LEDGER:",
            "[FINANCE-LEDGER:",
        )
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v230_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v230_tokens):
                    v230_strip_failed.append(sc.scene_index)
        synthetic_v230_probe = compile_clean_omni_prompt(
            "Camera tracks cleanly. [PACKSHOT_LOCK: SC01 | sku=SKU-01 | zone=three_quarter_hero | label_px=28.0px | drift=1.35% | status=legible_locked] "
            "[FINANCE_LEDGER: SC01 | direct=$50,000.00 | po=$45,000.00 | tranche=award_pre_prod_50]"
        )
        if "[PACKSHOT_LOCK:" in synthetic_v230_probe or "[FINANCE_LEDGER:" in synthetic_v230_probe:
            if 0 not in v230_strip_failed:
                v230_strip_failed.append(0)
        if v230_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="packshot_finance_prompt_strip_failed",
                message=(
                    f"Scene(s) {v230_strip_failed} failed to cleanly strip "
                    "[PACKSHOT_LOCK:]/[FINANCE_LEDGER:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.30 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE in prompt_auditor.py.",
            ))
            penalty_points += 2.0

        pk_spec_ae = getattr(bible, "master_product_packshot", None)
        if pk_spec_ae is not None:
            pk_ocr_ae = bool(getattr(pk_spec_ae, "ocr_legibility_passed", False))
            pk_min_px_ae = float(getattr(pk_spec_ae, "min_projected_label_px", 0.0) or 0.0)
            pk_drift_ae = float(getattr(pk_spec_ae, "max_scale_drift_pct", 99.0) or 0.0)
            pk_skus_ae = list(getattr(pk_spec_ae, "sku_catalog", None) or [])
            pk_shaders_ae = list(getattr(pk_spec_ae, "pbr_shaders", None) or [])
            pk_locks_ae = list(getattr(pk_spec_ae, "scene_locks", None) or [])
            pk_bad_scenes_ae = [
                getattr(sp, "scene_id", "?")
                for sp in pk_locks_ae
                if str(getattr(getattr(sp, "legibility_status", None), "value", getattr(sp, "legibility_status", "")) or "").lower()
                == LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD.value
            ]
            if (
                not pk_ocr_ae
                or pk_min_px_ae < 18.0
                or pk_drift_ae > 5.0
                or not pk_skus_ae
                or not pk_shaders_ae
                or not pk_locks_ae
                or pk_bad_scenes_ae
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="product_packshot_compliance_failed",
                    message=(
                        f"MasterProductPackshotManifest failed packshot look-dev invariants "
                        f"(ocr_passed={pk_ocr_ae}, min_px={pk_min_px_ae:.1f}, max_drift={pk_drift_ae:.2f}%, "
                        f"skus={len(pk_skus_ae)}, shaders={len(pk_shaders_ae)}, locks={len(pk_locks_ae)}, "
                        f"illegible_scenes={pk_bad_scenes_ae})."
                    ),
                    suggested_fix="Ensure ocr_legibility_passed=True, min_projected_label_px >= 18.0, max_scale_drift_pct <= 5.0%, and valid SKUs/shaders.",
                ))
                penalty_points += 2.0
            elif not v230_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="product_packshot_schema_compliance",
                    message=(
                        f"Product Packshot Look-Dev contract verified "
                        f"(skus={len(pk_skus_ae)}, shaders={len(pk_shaders_ae)}, min_px={pk_min_px_ae:.1f}px, max_drift={pk_drift_ae:.2f}%)."
                    ),
                ))

        fin_spec_ae = getattr(bible, "master_production_finance", None)
        if fin_spec_ae is not None:
            fin_liq_ae = bool(getattr(fin_spec_ae, "liquidity_positive", False))
            fin_trough_ae = float(getattr(fin_spec_ae, "min_cash_trough_usd", -1.0) or 0.0)
            fin_po_ae = float(getattr(fin_spec_ae, "total_po_committed_usd", 0.0) or 0.0)
            fin_aicp_ae = float(getattr(fin_spec_ae, "aicp_grand_total_usd", 0.0) or 0.0)
            fin_cap_ok_ae = (fin_aicp_ae <= 0.0) or (fin_po_ae <= fin_aicp_ae + 0.01)
            fin_ms_ae = list(getattr(fin_spec_ae, "milestones", None) or [])
            fin_pos_ae = list(getattr(fin_spec_ae, "po_ledger", None) or [])
            fin_disputed_ae = [
                getattr(po, "po_number", "PO")
                for po in fin_pos_ae
                if str(getattr(getattr(po, "status", None), "value", getattr(po, "status", "")) or "").lower()
                == PoEncumbranceStatusEnum.DISPUTED_OVER_CAP.value
            ]
            if (
                not fin_liq_ae
                or fin_trough_ae < 0.0
                or not fin_cap_ok_ae
                or not fin_ms_ae
                or not fin_pos_ae
                or fin_disputed_ae
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="production_finance_compliance_failed",
                    message=(
                        f"MasterProductionFinanceManifest failed cashflow/PO/rebate invariants "
                        f"(liquidity_ok={fin_liq_ae}, trough=${fin_trough_ae:,.2f}, po=${fin_po_ae:,.0f} vs aicp=${fin_aicp_ae:,.0f}, "
                        f"disputed_pos={fin_disputed_ae})."
                    ),
                    suggested_fix="Ensure positive 50/25/25 cash trough >= $0.00, POs within AICP cap, and zero disputed_over_cap POs.",
                ))
                penalty_points += 2.0
            elif not v230_strip_failed:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="production_finance_schema_compliance",
                    message=(
                        f"Production Finance & Tax-Rebate contract verified "
                        f"(po=${fin_po_ae:,.0f}/${fin_aicp_ae:,.0f}, trough=${fin_trough_ae:,.0f}, liquidity_ok={fin_liq_ae})."
                    ),
                ))

        if pk_spec_ae is not None or fin_spec_ae is not None:
            otio_spec_ae_230 = getattr(bible, "master_otio_coherence", None)
            otio_checks_ae_230 = (
                list(getattr(otio_spec_ae_230, "coherence_checks", None) or [])
                if otio_spec_ae_230 is not None
                else []
            )
            if not otio_checks_ae_230:
                try:
                    from omni_director.tools.otio_coherence import evaluate_cross_department_coherence
                    otio_checks_ae_230 = list(evaluate_cross_department_coherence(bible) or [])
                except Exception:
                    otio_checks_ae_230 = []

            if pk_spec_ae is not None:
                chk18_hits = [
                    c for c in otio_checks_ae_230
                    if getattr(c, "check_id", "") == "CHK-18-PACKSHOT-SCALE-LIGHTING"
                    or str(getattr(getattr(c, "pair", None), "value", getattr(c, "pair", "")) or "") == "packshot_vs_brand_usd_reframe"
                ]
                if chk18_hits:
                    chk18_bad = [
                        c for c in chk18_hits
                        if str(getattr(getattr(c, "status", None), "value", getattr(c, "status", "")) or "").lower() == "conflict"
                    ]
                    if chk18_bad:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.HIGH,
                            category="otio_chk18_packshot_conflict",
                            message=f"OTIO CHK-18-PACKSHOT-SCALE-LIGHTING conflict: {getattr(chk18_bad[0], 'delta_summary', 'Packshot OCR / scale drift / reframe / brand Delta-E conflict')}.",
                            suggested_fix="Align packshot label OCR >= 18px, scale drift <= 5%, 9:16 containment >= 95%, <image_2> anchor, and brand Delta-E.",
                        ))
                        penalty_points += 2.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="otio_chk18_packshot_coherence",
                            message="OTIO CHK-18-PACKSHOT-SCALE-LIGHTING coherence check passed.",
                        ))

            if fin_spec_ae is not None:
                chk19_hits = [
                    c for c in otio_checks_ae_230
                    if getattr(c, "check_id", "") == "CHK-19-FINANCE-ENCUMBRANCE-TAX"
                    or str(getattr(getattr(c, "pair", None), "value", getattr(c, "pair", "")) or "") == "finance_encumbrance_vs_aicp_location"
                ]
                if chk19_hits:
                    chk19_bad = [
                        c for c in chk19_hits
                        if str(getattr(getattr(c, "status", None), "value", getattr(c, "status", "")) or "").lower() == "conflict"
                    ]
                    if chk19_bad:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.HIGH,
                            category="otio_chk19_production_finance_conflict",
                            message=f"OTIO CHK-19-FINANCE-ENCUMBRANCE-TAX conflict: {getattr(chk19_bad[0], 'delta_summary', 'PO encumbrance / cashflow liquidity / tax jurisdiction conflict')}.",
                            suggested_fix="Reconcile PO ledger within AICP bid cap, maintain positive 50/25/25 cash trough, and align tax jurisdiction.",
                        ))
                        penalty_points += 2.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="otio_chk19_production_finance_coherence",
                            message="OTIO CHK-19-FINANCE-ENCUMBRANCE-TAX coherence check passed.",
                        ))

        # Verify v2.31.0 [STUNT_SFX: ...] and [ATTENTION_QA: ...] token stripping, schema contracts & OTIO CHK-20/CHK-21
        v231_strip_failed: List[int] = []
        v231_tokens = (
            "[STUNT_SFX:",
            "[STUNT-SFX:",
            "[ATTENTION_QA:",
            "[ATTENTION-QA:",
        )
        for sc in bible.scenes:
            prompt = getattr(sc, "omni_prose_prompt", "")
            if prompt and any(tok in prompt for tok in v231_tokens):
                clean_prompt = compile_clean_omni_prompt(prompt)
                if any(tok in clean_prompt for tok in v231_tokens):
                    v231_strip_failed.append(sc.scene_index)
        synthetic_v231_probe = compile_clean_omni_prompt(
            "Camera tracks smoothly. [STUNT_SFX: RIG=precision_driving | WLL=15.1x | STOP=44.1m | HAZE=0.80mg/m3 | SYNC=+/-10ms | physics_cleared] "
            "[ATTENTION_QA: HOOK=93.9 | FIX=32.5% | CLUTTER=36.7 | SACCADE=0.00 | ABCD=92.0 | pretest_cleared]"
        )
        if "[STUNT_SFX:" in synthetic_v231_probe or "[ATTENTION_QA:" in synthetic_v231_probe:
            if 0 not in v231_strip_failed:
                v231_strip_failed.append(0)
        if v231_strip_failed:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.HIGH,
                category="stunt_attention_prompt_strip_failed",
                message=(
                    f"Scene(s) {v231_strip_failed} failed to cleanly strip "
                    "[STUNT_SFX:]/[ATTENTION_QA:] tokens in compile_clean_omni_prompt."
                ),
                suggested_fix="Ensure v2.31 telemetry tokens match _MACHINE_TELEMETRY_TOKEN_RE in prompt_auditor.py.",
            ))
            penalty_points += 2.0

        stunt_spec_ae = getattr(bible, "master_stunt_sfx", None)
        if stunt_spec_ae is not None:
            st_clr_ae = bool(getattr(stunt_spec_ae, "all_physics_cleared", False))
            st_wll_ae = _v231_float_or_fail(getattr(stunt_spec_ae, "min_wll_safety_factor", None), 0.0)
            st_haze_ae = _v231_float_or_fail(getattr(stunt_spec_ae, "peak_haze_mg_m3", None), 99.0)
            st_sync_ae = _v231_float_or_fail(getattr(stunt_spec_ae, "max_sync_tolerance_ms", None), 999.0)
            st_scs_ae = list(getattr(stunt_spec_ae, "scene_specs", None) or [])
            st_rigs_ae = list(getattr(stunt_spec_ae, "rigging_loads", None) or [])
            st_cues_ae = list(getattr(stunt_spec_ae, "sfx_cues", None) or [])
            st_status_ae = str(getattr(getattr(stunt_spec_ae, "clearance_status", None), "value", getattr(stunt_spec_ae, "clearance_status", "")) or "").lower()
            st_hold_scenes_ae = [
                getattr(sp, "scene_number", "?")
                for sp in st_scs_ae
                if str(getattr(getattr(sp, "clearance_status", None), "value", getattr(sp, "clearance_status", "")) or "").lower()
                == StuntPhysicsClearanceEnum.HOLD_RIGGING_VIOLATION.value
                or _v231_float_or_fail(getattr(sp, "stopping_distance_m", None), 9999.0)
                > _v231_float_or_fail(getattr(sp, "perimeter_setback_m", None), 0.0) + 1e-6
            ]
            st_bad_sync_scenes_ae = [
                getattr(sp, "scene_number", "?")
                for sp in st_scs_ae
                if _v231_float_or_fail(getattr(sp, "sync_tolerance_ms", None), 999.0) > 20.0
            ]
            st_bad_sync_cues_ae = [
                getattr(cu, "cue_id", "CUE")
                for cu in st_cues_ae
                if _v231_float_or_fail(getattr(cu, "sync_tolerance_ms", None), 999.0) > 20.0
            ]
            st_bad_rigs_ae = [
                getattr(rg, "rig_id", "RIG")
                for rg in st_rigs_ae
                if not bool(getattr(rg, "wll_compliant", True))
                or _v231_float_or_fail(getattr(rg, "wll_safety_factor", None), 0.0) < 10.0
            ]
            st_notes_ae = " ".join(
                [str(n) for n in list(getattr(stunt_spec_ae, "compliance_notes", None) or [])]
                + [str(getattr(sp, "notes", "") or "") for sp in st_scs_ae]
                + [str(getattr(rg, "notes", "") or "") + " " + str(getattr(rg, "anchor_point_label", "") or "") for rg in st_rigs_ae]
                + [str(getattr(cu, "notes", "") or "") + " " + str(getattr(cu, "effect_type", "") or "") for cu in st_cues_ae]
            )
            st_legacy_ae = [
                pat.search(st_notes_ae).group(0)
                for pat in FORBIDDEN_COUNCIL_MODEL_PATTERNS
                if pat.search(st_notes_ae)
            ]
            if st_legacy_ae:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="legacy_model_in_stunt_sfx",
                    message=f"Legacy deprecated model string '{st_legacy_ae[0]}' detected in master_stunt_sfx notes/specs.",
                    suggested_fix="Purge all legacy model strings from stunt rigging and practical SFX notes per 2026 Model Matrix Law.",
                ))
            if (
                not st_clr_ae
                or st_wll_ae < 10.0
                or st_haze_ae > 5.0
                or st_sync_ae > 20.0
                or not st_scs_ae
                or not st_rigs_ae
                or not st_cues_ae
                or st_status_ae != StuntPhysicsClearanceEnum.PHYSICS_CLEARED.value
                or st_hold_scenes_ae
                or st_bad_sync_scenes_ae
                or st_bad_sync_cues_ae
                or st_bad_rigs_ae
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="stunt_sfx_compliance_failed",
                    message=(
                        f"MasterStuntSfxManifest failed rigging WLL/stopping/OSHA-haze/sync-tolerance invariants "
                        f"(cleared={st_clr_ae}, min_wll={st_wll_ae:.2f}x, peak_haze={st_haze_ae:.2f}mg/m3, "
                        f"max_sync={st_sync_ae:.1f}ms, status={st_status_ae}, hold_scenes={st_hold_scenes_ae}, "
                        f"bad_sync_scenes={st_bad_sync_scenes_ae}, bad_sync_cues={st_bad_sync_cues_ae}, bad_rigs={st_bad_rigs_ae})."
                    ),
                    suggested_fix="Ensure WLL >= 10.0x, stopping distance <= perimeter setback, OSHA haze <= 5.0 mg/m3, sync_tolerance <= 20.0ms, and all_physics_cleared=True.",
                ))
                penalty_points += 2.0
            elif not v231_strip_failed and not st_legacy_ae:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="stunt_sfx_schema_compliance",
                    message=(
                        f"Stunt Rigging & Practical SFX Physics contract verified "
                        f"(rigs={len(st_rigs_ae)}, min_wll={st_wll_ae:.1f}x, peak_haze={st_haze_ae:.2f}mg/m3, max_sync={st_sync_ae:.1f}ms, cleared={st_clr_ae})."
                    ),
                ))

        attn_spec_ae = getattr(bible, "master_attention_saliency", None)
        if attn_spec_ae is not None:
            at_clr_ae = bool(getattr(attn_spec_ae, "all_attention_cleared", False))
            at_hook_ae = _v231_float_or_fail(getattr(attn_spec_ae, "hook_3s_score", None), 0.0)
            at_fix_ae = _v231_float_or_fail(getattr(attn_spec_ae, "mean_brand_fixation_pct", None), 0.0)
            at_clut_ae = _v231_float_or_fail(getattr(attn_spec_ae, "max_cognitive_clutter_idx", None), 100.0)
            at_sac_ae = _v231_float_or_fail(getattr(attn_spec_ae, "max_saccade_jump_norm", None), 9.0)
            is_mode_b_ae = getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            sac_cap_ae = 0.25 if is_mode_b_ae else 0.45
            at_scs_ae = list(getattr(attn_spec_ae, "scene_specs", None) or [])
            at_pts_ae = list(getattr(attn_spec_ae, "fixation_points", None) or [])
            at_verdict_ae = str(getattr(getattr(attn_spec_ae, "pretest_verdict", None), "value", getattr(attn_spec_ae, "pretest_verdict", "")) or "").lower()
            at_blocked_ae = [
                getattr(sp, "scene_number", "?")
                for sp in at_scs_ae
                if str(getattr(getattr(sp, "pretest_verdict", None), "value", getattr(sp, "pretest_verdict", "")) or "").lower()
                == AttentionPretestVerdictEnum.BLOCKED_LOW_ATTENTION.value
            ]
            at_notes_ae = " ".join(
                [str(n) for n in list(getattr(attn_spec_ae, "optimization_notes", None) or [])]
                + [str(getattr(sp, "notes", "") or "") for sp in at_scs_ae]
                + [str(getattr(fp, "label", "") or "") for fp in at_pts_ae]
            )
            at_legacy_ae = [
                pat.search(at_notes_ae).group(0)
                for pat in FORBIDDEN_COUNCIL_MODEL_PATTERNS
                if pat.search(at_notes_ae)
            ]
            if at_legacy_ae:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="legacy_model_in_attention_saliency",
                    message=f"Legacy deprecated model string '{at_legacy_ae[0]}' detected in master_attention_saliency notes/labels.",
                    suggested_fix="Purge all legacy model strings from creative attention and saliency QA notes per 2026 Model Matrix Law.",
                ))
            if (
                not at_clr_ae
                or at_hook_ae < 72.0
                or at_fix_ae < 22.0
                or at_clut_ae > 68.0
                or at_sac_ae > sac_cap_ae + 1e-6
                or not at_scs_ae
                or not at_pts_ae
                or at_verdict_ae != AttentionPretestVerdictEnum.PRETEST_CLEARED.value
                or at_blocked_ae
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="attention_saliency_compliance_failed",
                    message=(
                        f"MasterAttentionSaliencyManifest failed hook/fixation/clutter/saccade invariants "
                        f"(cleared={at_clr_ae}, hook={at_hook_ae:.1f}, brand_fix={at_fix_ae:.1f}%, "
                        f"clutter={at_clut_ae:.1f}, saccade={at_sac_ae:.2f} vs cap {sac_cap_ae:.2f}, "
                        f"verdict={at_verdict_ae}, blocked_scenes={at_blocked_ae})."
                    ),
                    suggested_fix="Ensure hook >= 72.0, brand fixation >= 22.0%, cognitive clutter <= 68.0, saccade within mode cap, and all_attention_cleared=True.",
                ))
                penalty_points += 2.0
            elif not v231_strip_failed and not at_legacy_ae:
                at_abcd_ae = float(getattr(getattr(attn_spec_ae, "abcd_scorecard", None), "composite_abcd_score", 0.0) or 0.0)
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="attention_saliency_schema_compliance",
                    message=(
                        f"Creative Attention & Visual Saliency contract verified "
                        f"(hook={at_hook_ae:.1f}, brand_fix={at_fix_ae:.1f}%, clutter={at_clut_ae:.1f}, abcd={at_abcd_ae:.1f}, cleared={at_clr_ae})."
                    ),
                ))

        if stunt_spec_ae is not None or attn_spec_ae is not None:
            otio_spec_ae_231 = getattr(bible, "master_otio_coherence", None)
            otio_checks_ae_231 = (
                list(getattr(otio_spec_ae_231, "coherence_checks", None) or [])
                if otio_spec_ae_231 is not None
                else []
            )
            if not otio_checks_ae_231:
                try:
                    from omni_director.tools.otio_coherence import evaluate_cross_department_coherence
                    otio_checks_ae_231 = list(evaluate_cross_department_coherence(bible) or [])
                except Exception:
                    otio_checks_ae_231 = []

            if stunt_spec_ae is not None:
                chk20_hits = [
                    c for c in otio_checks_ae_231
                    if getattr(c, "check_id", "") == "CHK-20-STUNT-SFX-SAFETY-COI"
                    or str(getattr(getattr(c, "pair", None), "value", getattr(c, "pair", "")) or "") == "stunt_sfx_vs_safety_coi"
                ]
                if chk20_hits:
                    chk20_bad = [
                        c for c in chk20_hits
                        if str(getattr(getattr(c, "status", None), "value", getattr(c, "status", "")) or "").lower() == "conflict"
                    ]
                    if chk20_bad:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.HIGH,
                            category="otio_chk20_stunt_sfx_conflict",
                            message=f"OTIO CHK-20-STUNT-SFX-SAFETY-COI conflict: {getattr(chk20_bad[0], 'delta_summary', 'Stunt rigging WLL / stopping setback / OSHA haze / COI rider conflict')}.",
                            suggested_fix="Align stunt rigging WLL >= 10.0x, stopping-distance exclusion setback, OSHA haze <= 5.0 mg/m3, and STUNT_PYRO_ENDORSEMENT COI.",
                        ))
                        penalty_points += 2.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="otio_chk20_stunt_sfx_coherence",
                            message="OTIO CHK-20-STUNT-SFX-SAFETY-COI coherence check passed.",
                        ))

            if attn_spec_ae is not None:
                chk21_hits = [
                    c for c in otio_checks_ae_231
                    if getattr(c, "check_id", "") == "CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME"
                    or str(getattr(getattr(c, "pair", None), "value", getattr(c, "pair", "")) or "") == "attention_saliency_vs_packshot_reframe"
                ]
                if chk21_hits:
                    chk21_bad = [
                        c for c in chk21_hits
                        if str(getattr(getattr(c, "status", None), "value", getattr(c, "status", "")) or "").lower() == "conflict"
                    ]
                    if chk21_bad:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.HIGH,
                            category="otio_chk21_attention_saliency_conflict",
                            message=f"OTIO CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME conflict: {getattr(chk21_bad[0], 'delta_summary', 'Creative attention hook / clutter / saccade / 9:16 safe-zone conflict')}.",
                            suggested_fix="Align 3s hook >= 72.0, brand fixation >= 22.0%, clutter <= 68.0, mode saccade cap, and 9:16 focal safe-zone.",
                        ))
                        penalty_points += 2.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="otio_chk21_attention_saliency_coherence",
                            message="OTIO CHK-21-ATTENTION-SALIENCY-PACKSHOT-REFRAME coherence check passed.",
                        ))

        # Check continuity_blocking_compliant, review_gate_compliant, c2pa_provenance_compliant, safety_risk_compliant, localization_adr_compliant, and spotting_sync_compliant on bundle.audit_reports
        if bundle is not None and getattr(bundle, "audit_reports", None):
            non_cont_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "continuity_blocking_compliant", True)
            ]
            non_rev_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "review_gate_compliant", True)
            ]
            non_c2pa_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "c2pa_provenance_compliant", True)
            ]
            non_safety_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "safety_risk_compliant", True)
            ]
            non_loc_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "localization_adr_compliant", True)
            ]
            non_spot_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "spotting_sync_compliant", True)
            ]
            non_art_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "art_continuity_compliant", True)
            ]
            non_econ_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "render_economics_compliant", True)
            ]
            non_gfx_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "motion_graphics_compliant", True)
            ]
            non_otio_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "otio_coherence_compliant", True)
            ]
            non_rj_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "render_orchestrator_compliant", True)
            ]
            non_pt_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "pitch_treatment_compliant", True)
            ]
            non_imf_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "imf_dcp_compliant", True)
            ]
            non_vd_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "voice_ducking_compliant", True)
            ]
            non_cs_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "color_scopes_compliant", True)
            ]
            non_av_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "archive_vault_compliant", True)
            ]
            non_ls_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "location_scout_compliant", True)
            ]
            non_usd_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "usd_stage_compliant", True)
            ]
            non_mm_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "matchmove_compliant", True)
            ]
            non_ab_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "prompt_ab_compliant", True)
            ]
            non_ss_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "script_supervisor_compliant", True)
            ]
            non_fm_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "foley_me_compliant", True)
            ]
            non_rc_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "rights_claims_compliant", True)
            ]
            non_pd_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not getattr(rep, "power_dmx_compliant", True)
            ]
            if non_cont_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_continuity_non_compliant",
                    message=f"Bundle audit_reports flagged continuity_blocking_compliant=False on scene(s): {non_cont_scenes}.",
                    suggested_fix="Heal 180-degree continuity axis locks and rerun scene prompt audits.",
                ))
                penalty_points += 2.0
            if non_rev_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_review_gate_non_compliant",
                    message=f"Bundle audit_reports flagged review_gate_compliant=False on scene(s): {non_rev_scenes}.",
                    suggested_fix="Resolve pending client review change requests on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_c2pa_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_c2pa_non_compliant",
                    message=f"Bundle audit_reports flagged c2pa_provenance_compliant=False on scene(s): {non_c2pa_scenes}.",
                    suggested_fix="Verify 2026 model lineage, EU AI Act Art. 50 disclosure, and talent likeness consent on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_safety_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_safety_non_compliant",
                    message=f"Bundle audit_reports flagged safety_risk_compliant=False on scene(s): {non_safety_scenes}.",
                    suggested_fix="Clear JSA safety holds and mitigate residual hazards on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_loc_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_localization_non_compliant",
                    message=f"Bundle audit_reports flagged localization_adr_compliant=False on scene(s): {non_loc_scenes}.",
                    suggested_fix="Retime/rescript flagged localized dialogue tracks within drift ceiling.",
                ))
                penalty_points += 2.0
            if non_spot_scenes:
                bridge_map = {
                    int(getattr(br, "to_scene", 0)): br
                    for br in (getattr(spot_manifest, "bridges", None) or [])
                } if spot_manifest is not None else {}
                scene_map = {int(sc.scene_index): sc for sc in bible.scenes}
                all_non_spot_within_half_beat = all(
                    (
                        (br := getattr(scene_map.get(sc_idx), "edit_bridge_in", None) or bridge_map.get(sc_idx)) is not None
                        and abs(int(getattr(br, "beat_offset_frames", 0) or 0)) <= bridge_unlock_ceiling
                    )
                    for sc_idx in non_spot_scenes
                )
                spot_beat_ok = (
                    spot_manifest is not None
                    and float(getattr(spot_manifest, "beat_alignment_score", 0.0) or 0.0) >= 70.0
                    and not unlocked_bridges
                    and not bad_bridge_scenes
                    and all_non_spot_within_half_beat
                )
                if spot_beat_ok:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="audit_report_spotting_advisory",
                        message=f"Scene(s) {non_spot_scenes} within half-beat BPM tolerance (beat_alignment_score >= 70%).",
                    ))
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="audit_report_spotting_non_compliant",
                        message=f"Bundle audit_reports flagged spotting_sync_compliant=False on scene(s): {non_spot_scenes}.",
                        suggested_fix="Lock incoming J-Cut/L-Cut audio bridge to BPM beat grid on flagged scenes.",
                    ))
                    penalty_points += 2.0
            if not non_cont_scenes and not non_rev_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_continuity_and_review_compliance",
                    message=f"Bundle audit_reports verified continuity_blocking_compliant=True and review_gate_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if not non_c2pa_scenes and not non_safety_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_c2pa_and_safety_compliance",
                    message=f"Bundle audit_reports verified c2pa_provenance_compliant=True and safety_risk_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if not non_loc_scenes and not non_spot_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_localization_and_spotting_compliance",
                    message=f"Bundle audit_reports verified localization_adr_compliant=True and spotting_sync_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_art_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_art_continuity_non_compliant",
                    message=f"Bundle audit_reports flagged art_continuity_compliant=False on scene(s): {non_art_scenes}.",
                    suggested_fix="Resolve <image_1..3> slot contention and hydrate art_continuity_spec on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_econ_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_render_economics_non_compliant",
                    message=f"Bundle audit_reports flagged render_economics_compliant=False on scene(s): {non_econ_scenes}.",
                    suggested_fix="Ensure compute_estimate_spec planned_takes >= 1 and within_budget=True on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_art_scenes and not non_econ_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_art_and_economics_compliance",
                    message=f"Bundle audit_reports verified art_continuity_compliant=True and render_economics_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_gfx_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_motion_graphics_non_compliant",
                    message=f"Bundle audit_reports flagged motion_graphics_compliant=False on scene(s): {non_gfx_scenes}.",
                    suggested_fix="Ensure motion graphics WPM <= 180, 9:16 safe zones, and [GFX-CLEANPLATE] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_otio_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_otio_coherence_non_compliant",
                    message=f"Bundle audit_reports flagged otio_coherence_compliant=False on scene(s): {non_otio_scenes}.",
                    suggested_fix="Ensure OTIO cross-department coherence reconciliation succeeds on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_gfx_scenes and not non_otio_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_gfx_and_otio_compliance",
                    message=f"Bundle audit_reports verified motion_graphics_compliant=True and otio_coherence_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_rj_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_render_orchestrator_non_compliant",
                    message=f"Bundle audit_reports flagged render_orchestrator_compliant=False on scene(s): {non_rj_scenes}.",
                    suggested_fix="Resolve flagged render job QA or Mode B frame-anchor continuity on affected scenes.",
                ))
                penalty_points += 2.0
            if non_pt_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_pitch_treatment_non_compliant",
                    message=f"Bundle audit_reports flagged pitch_treatment_compliant=False on scene(s): {non_pt_scenes}.",
                    suggested_fix="Hydrate scene treatment_spec and master_pitch_treatment on affected scenes.",
                ))
                penalty_points += 2.0
            if not non_rj_scenes and not non_pt_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_render_and_treatment_compliance",
                    message=f"Bundle audit_reports verified render_orchestrator_compliant=True and pitch_treatment_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_imf_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_imf_dcp_non_compliant",
                    message=f"Bundle audit_reports flagged imf_dcp_compliant=False on scene(s): {non_imf_scenes}.",
                    suggested_fix="Ensure DCI JPEG2000 bitrate <= 250.0 Mbps and valid OV asset UUID links on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_vd_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_voice_ducking_non_compliant",
                    message=f"Bundle audit_reports flagged voice_ducking_compliant=False on scene(s): {non_vd_scenes}.",
                    suggested_fix="Ensure dialogue WPS <= 2.5 and sidechain ducking SNR >= 6.0 dB on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_imf_scenes and not non_vd_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_imf_and_voice_compliance",
                    message=f"Bundle audit_reports verified imf_dcp_compliant=True and voice_ducking_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_cs_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_color_scopes_non_compliant",
                    message=f"Bundle audit_reports flagged color_scopes_compliant=False on scene(s): {non_cs_scenes}.",
                    suggested_fix="Keep 16-bin IRE waveforms, <=100% gamut utilization, and CIEDE2000/EV cut deltas within ceiling.",
                ))
                penalty_points += 2.0
            if non_av_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_archive_vault_non_compliant",
                    message=f"Bundle audit_reports flagged archive_vault_compliant=False on scene(s): {non_av_scenes}.",
                    suggested_fix="Verify RFC 8493 BagIt bag_id, payload_oxum, and archive_ready=True on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_cs_scenes and not non_av_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_scopes_and_vault_compliance",
                    message=f"Bundle audit_reports verified color_scopes_compliant=True and archive_vault_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_ls_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_location_scout_non_compliant",
                    message=f"Bundle audit_reports flagged location_scout_compliant=False on scene(s): {non_ls_scenes}.",
                    suggested_fix="Ensure >0 kW power draw, ADR mitigation for noisy scenes, and [LOCATION-SCOUT:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_usd_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_usd_stage_non_compliant",
                    message=f"Bundle audit_reports flagged usd_stage_compliant=False on scene(s): {non_usd_scenes}.",
                    suggested_fix="Resolve OpenUSD spatial collision violations and ensure positive focal_length_mm on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_ls_scenes and not non_usd_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_location_and_usd_compliance",
                    message=f"Bundle audit_reports verified location_scout_compliant=True and usd_stage_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_mm_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_matchmove_non_compliant",
                    message=f"Bundle audit_reports flagged matchmove_compliant=False on scene(s): {non_mm_scenes}.",
                    suggested_fix="Resolve VFX matchmove sub-pixel RMSE solves and [VFX-MATCHMOVE:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_ab_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_prompt_ab_non_compliant",
                    message=f"Bundle audit_reports flagged prompt_ab_compliant=False on scene(s): {non_ab_scenes}.",
                    suggested_fix="Ensure Prompt A/B attention-budget efficiency and zero legacy 3.1 variants on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_mm_scenes and not non_ab_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_matchmove_and_prompt_ab_compliance",
                    message=f"Bundle audit_reports verified matchmove_compliant=True and prompt_ab_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_ss_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_script_supervisor_non_compliant",
                    message=f"Bundle audit_reports flagged script_supervisor_compliant=False on scene(s): {non_ss_scenes}.",
                    suggested_fix="Hydrate scene script_supervisor_spec with circled prints and [SCRIPT-SUPERVISOR:] token.",
                ))
                penalty_points += 2.0
            if non_fm_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_foley_me_non_compliant",
                    message=f"Bundle audit_reports flagged foley_me_compliant=False on scene(s): {non_fm_scenes}.",
                    suggested_fix="Ensure <= -60.0 dBFS dialogue bleed floor and [FOLEY-ME:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_ss_scenes and not non_fm_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_script_supervisor_and_foley_me_compliance",
                    message=f"Bundle audit_reports verified script_supervisor_compliant=True and foley_me_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            if non_rc_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_rights_claims_non_compliant",
                    message=f"Bundle audit_reports flagged rights_claims_compliant=False on scene(s): {non_rc_scenes}.",
                    suggested_fix="Resolve insufficient disclaimer hold duration, C2PA consent alignment, or [RIGHTS_CLAIMS:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_pd_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_power_dmx_non_compliant",
                    message=f"Bundle audit_reports flagged power_dmx_compliant=False on scene(s): {non_pd_scenes}.",
                    suggested_fix="Resolve DMX512 channel collisions, NEC 80% breaker headroom, or [POWER_DMX:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_rc_scenes and not non_pd_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_rights_claims_and_power_dmx_compliance",
                    message=f"Bundle audit_reports verified rights_claims_compliant=True and power_dmx_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            non_vt_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "vfx_turnover_compliant",
                        (getattr(rep, "details", None) or {}).get("vfx_turnover_compliant", True),
                    )
                )
            ]
            non_iw_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "insurance_wrap_compliant",
                        (getattr(rep, "details", None) or {}).get("insurance_wrap_compliant", True),
                    )
                )
            ]
            if non_vt_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_vfx_turnover_non_compliant",
                    message=f"Bundle audit_reports flagged vfx_turnover_compliant=False on scene(s): {non_vt_scenes}.",
                    suggested_fix="Ensure >= 8f handles, complete reference plates, and [VFX_TURNOVER:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_iw_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_insurance_wrap_non_compliant",
                    message=f"Bundle audit_reports flagged insurance_wrap_compliant=False on scene(s): {non_iw_scenes}.",
                    suggested_fix="Resolve open COI/E&O holds, wrap overrun holds, or [INSURANCE_WRAP:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_vt_scenes and not non_iw_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_vfx_turnover_and_insurance_wrap_compliance",
                    message=f"Bundle audit_reports verified vfx_turnover_compliant=True and insurance_wrap_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            non_ec_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "conform_lock_compliant",
                        (getattr(rep, "details", None) or {}).get("conform_lock_compliant", True),
                    )
                )
            ]
            non_br_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "brand_guard_compliant",
                        (getattr(rep, "details", None) or {}).get("brand_guard_compliant", True),
                    )
                )
            ]
            if non_ec_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_conform_lock_non_compliant",
                    message=f"Bundle audit_reports flagged conform_lock_compliant=False on scene(s): {non_ec_scenes}.",
                    suggested_fix="Resolve frame drift, subtitle span issues, or [CONFORM_LOCK:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_br_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_brand_guard_non_compliant",
                    message=f"Bundle audit_reports flagged brand_guard_compliant=False on scene(s): {non_br_scenes}.",
                    suggested_fix="Strip forbidden terms, resolve Delta-E blocks, and attach [BRAND_GUARD:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_ec_scenes and not non_br_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_conform_lock_and_brand_guard_compliance",
                    message=f"Bundle audit_reports verified conform_lock_compliant=True and brand_guard_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            non_dco_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "dco_matrix_compliant",
                        (getattr(rep, "details", None) or {}).get("dco_matrix_compliant", True),
                    )
                )
            ]
            non_at_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "audio_turnover_compliant",
                        (getattr(rep, "details", None) or {}).get("audio_turnover_compliant", True),
                    )
                )
            ]
            if non_dco_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_dco_matrix_non_compliant",
                    message=f"Bundle audit_reports flagged dco_matrix_compliant=False on scene(s): {non_dco_scenes}.",
                    suggested_fix="Resolve blocked DCO variants and attach [DCO_MATRIX:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_at_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_audio_turnover_non_compliant",
                    message=f"Bundle audit_reports flagged audio_turnover_compliant=False on scene(s): {non_at_scenes}.",
                    suggested_fix="Ensure >=120f audio handles, <=0.5ms drift, and [AUDIO_TURNOVER:] compliance on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_dco_scenes and not non_at_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_dco_matrix_and_audio_turnover_compliance",
                    message=f"Bundle audit_reports verified dco_matrix_compliant=True and audio_turnover_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            non_eq_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "equipment_rental_compliant",
                        (getattr(rep, "details", None) or {}).get("equipment_rental_compliant", True),
                    )
                )
            ]
            non_cast_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "casting_hmu_compliant",
                        (getattr(rep, "details", None) or {}).get("casting_hmu_compliant", True),
                    )
                )
            ]
            if non_eq_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_equipment_rental_non_compliant",
                    message=f"Bundle audit_reports flagged equipment_rental_compliant=False on scene(s): {non_eq_scenes}.",
                    suggested_fix="Attach [EQUIPMENT_RENTAL:] telemetry token and resolve vignette/mag/spare/COI holds on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_cast_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_casting_hmu_non_compliant",
                    message=f"Bundle audit_reports flagged casting_hmu_compliant=False on scene(s): {non_cast_scenes}.",
                    suggested_fix="Attach [CASTING_HMU:] telemetry token and resolve turnaround/C2PA consent holds on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_eq_scenes and not non_cast_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_equipment_rental_and_casting_hmu_compliance",
                    message=f"Bundle audit_reports verified equipment_rental_compliant=True and casting_hmu_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            non_ti_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "temporal_identity_compliant",
                        (getattr(rep, "details", None) or {}).get("temporal_identity_compliant", True),
                    )
                )
            ]
            non_crew_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "crew_payroll_compliant",
                        (getattr(rep, "details", None) or {}).get("crew_payroll_compliant", True),
                    )
                )
            ]
            if non_ti_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_temporal_identity_non_compliant",
                    message=f"Bundle audit_reports flagged temporal_identity_compliant=False on scene(s): {non_ti_scenes}.",
                    suggested_fix="Attach [TEMPORAL_IDENTITY:] telemetry token and resolve identity similarity/flicker/EV holds on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_crew_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_crew_payroll_non_compliant",
                    message=f"Bundle audit_reports flagged crew_payroll_compliant=False on scene(s): {non_crew_scenes}.",
                    suggested_fix="Attach [CREW_COMMS:] telemetry token and resolve union/turnaround/AICP Section B holds on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_ti_scenes and not non_crew_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_temporal_identity_and_crew_payroll_compliance",
                    message=f"Bundle audit_reports verified temporal_identity_compliant=True and crew_payroll_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            non_pk_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "packshot_lookdev_compliant",
                        (getattr(rep, "details", None) or {}).get("packshot_lookdev_compliant", True),
                    )
                )
            ]
            non_fin_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "production_finance_compliant",
                        (getattr(rep, "details", None) or {}).get("production_finance_compliant", True),
                    )
                )
            ]
            if non_pk_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_product_packshot_non_compliant",
                    message=f"Bundle audit_reports flagged packshot_lookdev_compliant=False on scene(s): {non_pk_scenes}.",
                    suggested_fix="Attach [PACKSHOT_LOCK:] telemetry token and resolve label OCR / scale-drift / reframe holds on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_fin_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_production_finance_non_compliant",
                    message=f"Bundle audit_reports flagged production_finance_compliant=False on scene(s): {non_fin_scenes}.",
                    suggested_fix="Attach [FINANCE_LEDGER:] telemetry token and resolve PO encumbrance / cashflow liquidity holds on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_pk_scenes and not non_fin_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_packshot_and_production_finance_compliance",
                    message=f"Bundle audit_reports verified packshot_lookdev_compliant=True and production_finance_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))
            non_stunt_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "stunt_sfx_compliant",
                        (getattr(rep, "details", None) or {}).get("stunt_sfx_compliant", True),
                    )
                )
            ]
            non_attn_scenes = [
                getattr(rep, "scene_index", idx)
                for idx, rep in enumerate(bundle.audit_reports, 1)
                if not bool(
                    getattr(
                        rep,
                        "attention_saliency_compliant",
                        (getattr(rep, "details", None) or {}).get("attention_saliency_compliant", True),
                    )
                )
            ]
            if non_stunt_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_stunt_sfx_non_compliant",
                    message=f"Bundle audit_reports flagged stunt_sfx_compliant=False on scene(s): {non_stunt_scenes}.",
                    suggested_fix="Attach [STUNT_SFX:] telemetry token and resolve rigging WLL / stopping / OSHA-haze / sync-tolerance holds on flagged scenes.",
                ))
                penalty_points += 2.0
            if non_attn_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="audit_report_attention_saliency_non_compliant",
                    message=f"Bundle audit_reports flagged attention_saliency_compliant=False on scene(s): {non_attn_scenes}.",
                    suggested_fix="Attach [ATTENTION_QA:] telemetry token and resolve 3s hook / brand fixation / cognitive clutter / saccade holds on flagged scenes.",
                ))
                penalty_points += 2.0
            if not non_stunt_scenes and not non_attn_scenes:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="audit_report_stunt_sfx_and_attention_saliency_compliance",
                    message=f"Bundle audit_reports verified stunt_sfx_compliant=True and attention_saliency_compliant=True across {len(bundle.audit_reports)} scene(s).",
                ))

        avg_audit_score = sum(audit_scores) / len(audit_scores) if audit_scores else 0.0
        score = 25.0 * (avg_audit_score / 100.0)
        critical_count = len([f for f in findings if f.severity == CouncilFindingSeverity.CRITICAL])
        score -= (critical_count * 10.0)
        score -= penalty_points
        score = max(0.0, min(25.0, round(score, 2)))

        summary = f"Agent Engineer review completed with score {score}/25.0 (Prompt Audit avg: {avg_audit_score:.1f}%)."
        return PersonaReviewResult(
            persona=CouncilPersona.COUNCIL_AGENT_ENGINEER,
            score=score,
            findings=findings,
            summary=summary,
        )

    def _review_strategist(self, bible: Optional[MasterProductionBible]) -> PersonaReviewResult:
        """Evaluates creative domain alignment, 6-archetype styling, and positive invariants."""
        findings: List[CouncilFinding] = []
        score = 25.0

        if bible is None:
            return PersonaReviewResult(
                persona=CouncilPersona.COUNCIL_STRATEGIST,
                score=0.0,
                findings=[],
                summary="Strategist review failed: bible missing."
            )

        combined_text = f"{bible.project_title} {bible.logline}"
        detected_domain = getattr(bible, "domain_archetype", None) or classify_brief_domain(combined_text)
        archetype = DOMAIN_ARCHETYPES.get(detected_domain, {})

        # Check positive invariants across scene prompts (no negative prompt constraints)
        negative_phrases = [
            "don't ", "do not ", "avoid ", "no blur", "never ", "without any ",
            "no shaking", "no camera shake", "no cuts", "without cuts", "not blurry",
            "no jitter", "without jitter", "no artifact", "without artifact",
        ]
        for scene in bible.scenes:
            prompt_str = getattr(scene, "scene_prompt", getattr(scene, "omni_prose_prompt", ""))
            prompt_lower = prompt_str.lower()
            for phrase in negative_phrases:
                if phrase in prompt_lower:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="positive_invariants",
                        message=f"Scene {scene.scene_index} uses negative constraint '{phrase}'. Use positive direction instead.",
                        suggested_fix=f"Rephrase Scene {scene.scene_index} prompt with affirmative physical descriptions."
                    ))
                    score -= 1.0

        # Mode B Continuous Narrative Verification
        if getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
            runtime_sec = int(getattr(bible, "total_runtime_seconds", 0) or 0)
            if runtime_sec > 40:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="mode_b_runtime_ceiling",
                    message=(
                        f"Mode B continuous chain total_runtime_seconds={runtime_sec}s exceeds the 40s ceiling "
                        "(8s base + max 4x8s extensions)."
                    ),
                    suggested_fix="Reduce Mode B total_runtime_seconds to <= 40s or switch to Mode A Parallel Cut.",
                ))
                score -= 2.0
            if len(bible.scenes) > 1:
                for scene in bible.scenes[1:]:
                    prompt_str = getattr(scene, "scene_prompt", getattr(scene, "omni_prose_prompt", "")).lower()
                    has_continuity_anchor = any(
                        kw in prompt_str
                        for kw in ("continue", "continuous", "unbroken", "maintains", "extending", "momentum", "anchor")
                    )
                    if not has_continuity_anchor:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.MEDIUM,
                            category="narrative_continuity",
                            message=f"Mode B scene {scene.scene_index} lacks clear temporal/camera continuity anchor.",
                            suggested_fix=f"Add continuous camera momentum or anchor marker to scene {scene.scene_index}.",
                        ))
                        score -= 1.0

        # Check sonic identity presence
        bgm_desc = ""
        if hasattr(bible, "master_bgm") and bible.master_bgm:
            bgm_desc = (
                getattr(bible.master_bgm, "sonic_description", "")
                or getattr(bible.master_bgm, "lyria_prompt", "")
                or getattr(bible.master_bgm, "genre_style", "")
            )
        elif hasattr(bible, "sonic_identity") and bible.sonic_identity:
            bgm_obj = getattr(bible.sonic_identity, "master_bgm", bible.sonic_identity)
            bgm_desc = (
                getattr(bgm_obj, "sonic_description", "")
                or getattr(bgm_obj, "lyria_prompt", "")
                or getattr(bgm_obj, "genre_style", "")
            )

        if not bgm_desc:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.MEDIUM,
                category="sonic_strategy",
                message="Master BGM sonic description is empty.",
                suggested_fix="Define clear tempo, instrumentation, and sonic atmosphere in master_bgm."
            ))
            score -= 3.0

        # Check domain color grading spec
        if hasattr(bible, "master_color_look") and bible.master_color_look:
            preset = getattr(bible.master_color_look, "look_preset", getattr(bible.master_color_look, "preset", None))
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_color_grading",
                message=f"Deterministic ASC CDL look preset aligned: '{preset}' for domain '{detected_domain}'.",
                details={"domain": detected_domain, "preset": str(preset)},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_color_grading",
                message="Master color look spec missing from production bible.",
                suggested_fix="Assign master_color_look via get_domain_color_look().",
            ))
            score -= 0.25

        # Check calibrated 4-stem audio mixer
        if hasattr(bible, "master_audio_mixer") and bible.master_audio_mixer:
            channels = getattr(bible.master_audio_mixer, "channels", {})
            lufs = getattr(bible.master_audio_mixer, "master_lufs_target", -23.0)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="sonic_mixer_calibration",
                message=f"Calibrated 4-stem audio mixer verified for domain '{detected_domain}' with target {lufs} LUFS across {len(channels)} channels.",
                details={"domain": detected_domain, "channels": list(channels.keys()) if isinstance(channels, dict) else []},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="sonic_mixer_calibration",
                message="Master 4-stem audio mixer missing from production bible.",
                suggested_fix="Assign master_audio_mixer via get_domain_audio_mixer().",
            ))
            score -= 0.25

        # Check scene speed ramp curves
        scenes_with_ramp = [s for s in bible.scenes if getattr(s, "speed_ramp", None) is not None]
        if len(scenes_with_ramp) == len(bible.scenes) and len(bible.scenes) > 0:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="speed_ramp_alignment",
                message=f"Kinetic speed ramp curves verified across all {len(bible.scenes)} scenes for domain '{detected_domain}'.",
                details={"domain": detected_domain, "scene_count": len(bible.scenes)},
            ))
        else:
            missing_count = len(bible.scenes) - len(scenes_with_ramp)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="speed_ramp_alignment",
                message=f"{missing_count} scene(s) lack kinetic speed ramp curves.",
                suggested_fix="Assign scene.speed_ramp via get_domain_speed_ramp().",
            ))
            score -= 0.25

        # Check domain optical lens package (PM-FEAT-007)
        if hasattr(bible, "master_lens_package") and bible.master_lens_package:
            lens_pkg = bible.master_lens_package
            sensor_str = lens_pkg.sensor_format.value if hasattr(lens_pkg.sensor_format, "value") else str(lens_pkg.sensor_format)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="optical_lens_alignment",
                message=f"Cinematic optical lens package verified: {lens_pkg.focal_length_mm}mm T{lens_pkg.aperture_t_stop} ({sensor_str}) for domain '{detected_domain}'.",
                details={"domain": detected_domain, "focal_length_mm": lens_pkg.focal_length_mm},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="optical_lens_alignment",
                message="Master optical lens package missing from production bible.",
                suggested_fix="Assign master_lens_package via get_domain_optical_lens().",
            ))
            score -= 0.25

        # Check domain virtual production stage spec (PM-FEAT-008)
        if hasattr(bible, "virtual_production") and bible.virtual_production:
            vp_stage = bible.virtual_production
            fixtures = getattr(vp_stage, "dmx_fixtures", [])
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="virtual_production_alignment",
                message=f"Virtual Production stage manifest verified: '{vp_stage.stage_name}' with {len(fixtures)} DMX fixtures for domain '{detected_domain}'.",
                details={"domain": detected_domain, "stage_name": vp_stage.stage_name},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="virtual_production_alignment",
                message="Virtual production stage spec missing from production bible.",
                suggested_fix="Assign virtual_production via get_domain_virtual_production().",
            ))
            score -= 0.25

        # Check domain motion control rig spec (PM-FEAT-009)
        if hasattr(bible, "master_moco_rig") and bible.master_moco_rig:
            moco = bible.master_moco_rig
            rig_type_str = moco.rig_type.value if hasattr(moco.rig_type, "value") else str(moco.rig_type)
            waypoints_count = len(getattr(moco, "waypoints", []))
            max_vel = getattr(moco, "max_velocity_mps", 0.0)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="moco_rig_alignment",
                message=f"Kinetic MoCo rig verified: '{rig_type_str}' ({waypoints_count} 6-DOF waypoints, max {max_vel} m/s) aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "rig_type": rig_type_str, "waypoints": waypoints_count},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="moco_rig_alignment",
                message="Master motion control rig (master_moco_rig) missing from production bible.",
                suggested_fix="Assign master_moco_rig via get_domain_moco_rig().",
            ))
            score -= 0.25

        # Check domain volumetric studio lighting rig spec (PM-FEAT-010)
        if hasattr(bible, "master_lighting_rig") and bible.master_lighting_rig:
            rig = bible.master_lighting_rig
            fixtures = getattr(rig, "fixtures", [])
            haze = getattr(rig, "atmospheric_haze", None)
            haze_str = (haze.haze_type.value if hasattr(haze.haze_type, "value") else str(haze.haze_type)) if haze else "clean_air"
            k2f = getattr(rig, "key_to_fill_ratio", 2.0)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="lighting_rig_alignment",
                message=f"Volumetric studio lighting rig verified: {len(fixtures)} fixtures, Key:Fill {k2f}:1, haze '{haze_str}' aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "fixtures_count": len(fixtures), "key_to_fill": k2f},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="lighting_rig_alignment",
                message="Master studio lighting rig (master_lighting_rig) missing from production bible.",
                suggested_fix="Assign master_lighting_rig via get_domain_lighting_rig().",
            ))
            score -= 0.25

        # Check domain depth of field (DoF) and optical focus calibration (PM-FEAT-011)
        if hasattr(bible, "master_dof_spec") and bible.master_dof_spec:
            dof = bible.master_dof_spec
            focus_style = getattr(dof, "focus_style", "Unknown")
            aperture = getattr(dof, "aperture_t_stop", 0.0)
            focal_mm = getattr(dof, "focal_length_mm", 0)
            iris = getattr(dof, "iris_geometry", "Unknown")
            depth_char = getattr(dof, "depth_character", "Unknown")
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_dof_calibration",
                message=f"Domain DoF calibration verified: '{focus_style}' (T{aperture}, {focal_mm}mm, {iris}, {depth_char}) aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "focus_style": focus_style, "aperture": aperture, "iris": iris, "depth_character": depth_char},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_dof_calibration",
                message="Master depth of field spec (master_dof_spec) missing from production bible.",
                suggested_fix="Assign master_dof_spec via get_domain_dof_spec().",
            ))
            score -= 0.25

        # Check domain 3D LUT color science & film emulation suite (PM-FEAT-012)
        if hasattr(bible, "master_lut_spec") and bible.master_lut_spec:
            lut = bible.master_lut_spec
            lut_name = getattr(lut, "lut_name", "Unknown")
            emulation = getattr(lut, "film_emulation", "Unknown")
            cube_fn = getattr(lut, "cube_filename", "Unknown")
            grid = getattr(lut, "grid_size", 33)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_lut_calibration",
                message=f"Domain 3D LUT color science verified: '{lut_name}' ({emulation}, {grid}x{grid}x{grid} {cube_fn}) aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "lut_name": lut_name, "emulation": emulation, "cube": cube_fn},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_lut_calibration",
                message="Master 3D LUT spec (master_lut_spec) missing from production bible.",
                suggested_fix="Assign master_lut_spec via get_domain_lut_spec().",
            ))
            score -= 0.25

        # Check domain spatial audio & acoustic simulation (PM-FEAT-013)
        if hasattr(bible, "master_spatial_audio") and bible.master_spatial_audio:
            spatial = bible.master_spatial_audio
            bed = getattr(spatial.bed_format, "value", str(spatial.bed_format))
            room = spatial.acoustic_room.room_name if spatial.acoustic_room else "Standard Stage"
            rt60 = spatial.acoustic_room.rt60_seconds if spatial.acoustic_room else 0.45
            obj_count = len(spatial.audio_objects)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_spatial_audio_calibration",
                message=f"Domain spatial audio verified: {bed} Atmos bed, '{room}' (RT60={rt60:.2f}s, {obj_count} 3D objects) aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "bed_format": bed, "room": room, "objects": obj_count},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_spatial_audio_calibration",
                message="Master spatial audio spec (master_spatial_audio) missing from production bible.",
                suggested_fix="Assign master_spatial_audio via get_domain_spatial_audio_spec().",
            ))
            score -= 0.25

        # Check domain VFX multi-pass compositing manifest (PM-FEAT-014)
        if hasattr(bible, "master_vfx_manifest") and bible.master_vfx_manifest:
            vfx = bible.master_vfx_manifest
            fmt = getattr(vfx, "channel_format", "half_float_16")
            pass_count = len(vfx.render_passes)
            crypto_entries = len(vfx.cryptomatte.matte_entries) if vfx.cryptomatte else 0
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_vfx_compositing_calibration",
                message=f"Domain VFX compositing manifest verified: OpenEXR {fmt} ({pass_count} passes, {crypto_entries} Cryptomatte IDs, ACEScg) aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "format": fmt, "passes": pass_count, "crypto_entries": crypto_entries},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_vfx_compositing_calibration",
                message="Master VFX compositing manifest (master_vfx_manifest) missing from production bible.",
                suggested_fix="Assign master_vfx_manifest via get_domain_vfx_manifest().",
            ))
            score -= 0.25

        # Check domain HDR mastering metadata calibration (PM-FEAT-015)
        if hasattr(bible, "master_hdr_spec") and bible.master_hdr_spec:
            hdr = bible.master_hdr_spec
            peak = getattr(hdr, "target_peak_nits", 1000.0)
            tf = getattr(hdr.transfer_function, "value", str(hdr.transfer_function))
            gamut = getattr(hdr.color_gamut, "value", str(hdr.color_gamut))
            tm = getattr(hdr.tone_mapping, "value", str(hdr.tone_mapping))
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_hdr_calibration",
                message=f"Domain HDR metadata verified: {tf} ({gamut}, {peak:.0f} nits peak, MaxCLL {hdr.max_cll_nits:.0f}, MaxFALL {hdr.max_fall_nits:.0f}, tone mapper {tm}) aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "transfer_function": tf, "color_gamut": gamut, "peak_nits": peak, "tone_mapping": tm},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_hdr_calibration",
                message="Master HDR metadata spec (master_hdr_spec) missing from production bible.",
                suggested_fix="Assign master_hdr_spec via get_domain_hdr_spec().",
            ))
            score -= 0.25

        # Check domain 1st AD Stripboard Schedule & DOOD SAG-AFTRA 12h turnaround (PM-FEAT-016)
        if hasattr(bible, "master_stripboard_schedule") and bible.master_stripboard_schedule:
            sched = bible.master_stripboard_schedule
            total_days = getattr(sched, "total_shooting_days", getattr(sched, "total_shoot_days", 1))
            total_strips = len(sched.strips)
            dood_records = getattr(sched, "dood_records", getattr(sched, "day_out_of_days", []))
            dood_count = len(dood_records)
            turnaround_ok = all(getattr(r, "sag_turnaround_compliant", getattr(r, "sag_aftra_compliant", True)) for r in dood_records)
            if not turnaround_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="stripboard_turnaround_violation",
                    message="Stripboard schedule contains SAG-AFTRA 12-hour turnaround rest interval violations.",
                    suggested_fix="Re-order strips or add day breaks to guarantee 12 hours minimum rest between shooting calls."
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_stripboard_calibration",
                    message=f"1st AD Stripboard schedule verified: {total_strips} strips across {total_days} shoot day(s), {dood_count} DOOD cast records (SAG-AFTRA 12-hour turnaround rest compliant) aligned with domain '{detected_domain}'.",
                    details={"domain": detected_domain, "shoot_days": total_days, "strips_count": total_strips, "dood_count": dood_count, "sag_turnaround": turnaround_ok},
                ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_stripboard_calibration",
                message="Master stripboard schedule (master_stripboard_schedule) missing from production bible.",
                suggested_fix="Assign master_stripboard_schedule via get_domain_stripboard_spec().",
            ))
            score -= 0.25

        # Check domain physical film stock chemistry, grain, halation, and gate weave (PM-FEAT-017)
        film_spec = getattr(bible, "master_film_emulation", getattr(bible, "film_emulation", None))
        if film_spec:
            stock = getattr(film_spec, "stock_name", "Unknown Stock")
            mfr = getattr(film_spec, "manufacturer", None)
            mfr_str = mfr.value if hasattr(mfr, "value") else str(mfr)
            gauge = getattr(film_spec, "gauge", None)
            gauge_str = gauge.value if hasattr(gauge, "value") else str(gauge)
            rms = getattr(getattr(film_spec, "grain", None), "rms_granularity", 0.0)
            halation_px = getattr(getattr(film_spec, "halation", None), "halation_radius_pixels", 0.0)
            weave_um = getattr(getattr(film_spec, "gate_weave", None), "lateral_drift_microns", 0.0)
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_film_emulation_calibration",
                message=f"Physical film stock emulation verified: {stock} ({mfr_str}, {gauge_str}, RMS {rms}, halation {halation_px}px, gate weave {weave_um}μm) aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "stock": stock, "manufacturer": mfr_str, "gauge": gauge_str, "rms_granularity": rms},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_film_emulation_calibration",
                message="Master physical film stock emulation spec (master_film_emulation) missing from production bible.",
                suggested_fix="Assign master_film_emulation via get_domain_film_emulation_spec().",
            ))
            score -= 0.25

        # Check domain production clapper slate & ASC-MHL v2.0 offload manifest (PM-FEAT-018)
        slate_spec = getattr(bible, "master_slate_spec", getattr(bible, "slate_spec", None))
        if slate_spec:
            slates_count = len(getattr(slate_spec, "scenes", []))
            mhl_manifest = getattr(slate_spec, "asc_mhl", None) or getattr(slate_spec, "asc_mhl_manifest", None)
            hash_count = len(getattr(mhl_manifest, "hash_entries", [])) if mhl_manifest else 0
            first_slate = slate_spec.scenes[0] if getattr(slate_spec, "scenes", None) else None
            cam_roll = getattr(first_slate, "camera_roll", None) or getattr(slate_spec, "camera_roll", "A01")
            sound_roll = getattr(first_slate, "sound_roll", None) or getattr(slate_spec, "sound_roll", "SR01")
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_clapper_slate_calibration",
                message=f"SMPTE 12M clapper slate & ASC-MHL v2.0 manifest verified: {slates_count} scene slates (Cam {cam_roll}, Sound {sound_roll}, {hash_count} MHL hash entries) aligned with domain '{detected_domain}'.",
                details={"domain": detected_domain, "slates_count": slates_count, "camera_roll": cam_roll, "sound_roll": sound_roll, "mhl_hash_entries": hash_count},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_clapper_slate_calibration",
                message="Master production clapper slate spec (master_slate_spec) missing from production bible.",
                suggested_fix="Assign master_slate_spec via get_domain_clapper_slate_spec().",
            ))
            score -= 0.25

        # Check domain aerial drone flight path calibration (PM-FEAT-019)
        drone_spec = getattr(bible, "master_drone_spec", None) or next((getattr(s, "drone_flight", None) for s in bible.scenes if getattr(s, "drone_flight", None) is not None), None)
        if drone_spec is not None:
            rig = str(getattr(drone_spec, "drone_rig", ""))
            profile = str(getattr(drone_spec, "flight_profile", ""))
            wps = getattr(drone_spec, "waypoints", []) or []
            max_speed = max((getattr(w, "speed_mps", 0.0) for w in wps), default=getattr(drone_spec, "max_speed_mps", 0.0))
            alt = getattr(drone_spec, "max_altitude_agl_m", getattr(drone_spec, "target_altitude_agl_m", 0.0))
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.INFO,
                category="domain_drone_flight_calibration",
                message=f"Aerial drone flight spec verified: {rig} ({profile}, speed {max_speed} m/s, altitude {alt}m AGL) calibrated for domain '{detected_domain}'.",
                details={"domain": detected_domain, "drone_rig": rig, "flight_profile": profile, "speed_mps": max_speed, "altitude_agl_m": alt},
            ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_drone_flight_calibration",
                message="Master aerial drone flight path spec (master_drone_spec) missing from production bible.",
                suggested_fix="Assign master_drone_spec via get_domain_drone_spec().",
            ))
            score -= 0.25

        # Check domain commercial production budget tiering (PM-FEAT-020)
        aicp_bid = getattr(bible, "master_aicp_bid", getattr(bible, "aicp_bid", None))
        if aicp_bid is not None:
            top_sheet = getattr(aicp_bid, "top_sheet", getattr(aicp_bid, "top_sheet_summary", None))
            grand_tot = getattr(top_sheet, "grand_total", getattr(top_sheet, "grand_total_bid_usd", getattr(top_sheet, "grand_total_bid", 0.0))) if top_sheet else 0.0

            budget_targets = {
                "automotive_robotics": (320000.0, 480000.0),
                "culinary_asmr": (95000.0, 165000.0),
                "luxury_fashion": (220000.0, 380000.0),
                "kinetic_action": (280000.0, 450000.0),
                "tech_hardware": (140000.0, 240000.0),
                "architectural_sanctuary": (120000.0, 210000.0),
            }
            target_min, target_max = budget_targets.get(detected_domain, (50000.0, 500000.0))
            if target_min <= grand_tot <= target_max:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_aicp_budget_tiering",
                    message=f"AICP commercial production budget verified: Grand total ${grand_tot:,.2f} falls within target window [${target_min:,.0f} - ${target_max:,.0f}] for domain '{detected_domain}'.",
                    details={"domain": detected_domain, "grand_total": grand_tot, "target_min": target_min, "target_max": target_max},
                ))
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_aicp_budget_tiering",
                    message=f"AICP budget ${grand_tot:,.2f} outside expected commercial tier [${target_min:,.0f} - ${target_max:,.0f}] for domain '{detected_domain}'.",
                    details={"domain": detected_domain, "grand_total": grand_tot, "target_min": target_min, "target_max": target_max},
                    suggested_fix=f"Adjust line item rates to target commercial budget of ${target_min:,.0f} - ${target_max:,.0f}.",
                ))
                score -= 0.25
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_aicp_budget_tiering",
                message="Master AICP commercial production bid spec (master_aicp_bid) missing from production bible.",
                suggested_fix="Assign master_aicp_bid via get_domain_aicp_bid_spec().",
            ))
            score -= 0.25

        # Check multi-aspect social reframe & cutdown delivery alignment (PM-FEAT-021)
        reframe_manifest = getattr(bible, "master_reframe_manifest", None)
        if reframe_manifest is not None:
            cut_count = len(getattr(reframe_manifest, "cutdown_versions", []) or [])
            safe_ok = bool(getattr(reframe_manifest, "safe_zone_audit_passed", True))
            matrix_count = getattr(reframe_manifest, "deliverable_matrix_count", 0)
            if safe_ok and cut_count >= 2:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_reframe_strategy",
                    message=f"Multi-aspect social reframe manifest verified: {matrix_count} crop windows and {cut_count} cutdown timelines pass platform UI safe zones for domain '{detected_domain}'.",
                    details={"domain": detected_domain, "deliverable_matrix_count": matrix_count, "cutdowns": cut_count},
                ))
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="domain_reframe_strategy",
                    message=f"Reframe manifest incomplete or safe-zone collision detected (safe_ok={safe_ok}, cutdowns={cut_count}).",
                    suggested_fix="Regenerate master_reframe_manifest via get_domain_reframe_manifest().",
                ))
                score -= 0.5
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_reframe_strategy",
                message="Master multi-aspect reframe manifest (master_reframe_manifest) missing from production bible.",
                suggested_fix="Assign master_reframe_manifest via get_domain_reframe_manifest().",
            ))
            score -= 0.25

        # Check Broadcast QC, loudness standard alignment & rights clearance completeness (PM-FEAT-022)
        qc_spec = getattr(bible, "master_broadcast_qc", None)
        if qc_spec is not None:
            expected_std = "atsc_a85" if detected_domain in {"automotive_robotics", "kinetic_action"} else "ebu_r128"
            loud_spec = getattr(qc_spec, "loudness_compliance", None)
            actual_std = str(getattr(getattr(loud_spec, "standard", expected_std), "value", getattr(loud_spec, "standard", expected_std))).lower() if loud_spec else expected_std
            overall_v = str(getattr(getattr(qc_spec, "overall_verdict", "PASS"), "value", getattr(qc_spec, "overall_verdict", "PASS"))).upper()
            cleared = bool(getattr(qc_spec, "legal_clearance_complete", True))
            if overall_v == "FAIL":
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_broadcast_qc",
                    message=f"Broadcast Technical QC verdict FAIL for domain '{detected_domain}'.",
                    suggested_fix="Resolve PSE flash-safety or loudness target discrepancies before trafficking.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_broadcast_qc",
                    message=f"Broadcast QC & trafficking spec verified ({overall_v}, standard={actual_std}, legal_cleared={cleared}) for domain '{detected_domain}'.",
                    details={"domain": detected_domain, "loudness_standard": actual_std, "overall_verdict": overall_v, "legal_clearance_complete": cleared},
                ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_broadcast_qc",
                message="Master Broadcast QC spec (master_broadcast_qc) missing from production bible.",
                suggested_fix="Assign master_broadcast_qc via get_domain_broadcast_qc_spec().",
            ))
            score -= 0.25

        # Check Inter-Scene Continuity & 180-Degree Blocking domain alignment (PM-FEAT-023)
        expected_screen_dirs = {
            "culinary_asmr": "static_centered",
            "automotive_robotics": "left_to_right",
            "luxury_fashion": "toward_camera",
            "kinetic_action": "left_to_right",
            "tech_hardware": "static_centered",
            "architectural_sanctuary": "toward_camera",
        }
        blocking_manifest = getattr(bible, "master_continuity_blocking", None)
        if blocking_manifest is not None:
            cont_passed = bool(getattr(blocking_manifest, "continuity_passed", True))
            all_180 = bool(getattr(blocking_manifest, "all_180_axis_locked", True))
            axis_viol = int(
                getattr(
                    blocking_manifest,
                    "axis_violations_count",
                    sum(len(getattr(c, "violations", []) or []) for c in (getattr(blocking_manifest, "cut_checks", []) or [])),
                )
                or 0
            )
            dom_dir = str(
                getattr(getattr(blocking_manifest, "dominant_screen_direction", ""), "value", getattr(blocking_manifest, "dominant_screen_direction", ""))
            ).lower()
            if not cont_passed or not all_180 or axis_viol > 0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_continuity_blocking",
                    message=f"Inter-scene continuity blocking failed for domain '{detected_domain}' (continuity_passed={cont_passed}, axis_violations={axis_viol}).",
                    suggested_fix="Resolve 180-degree axis or 30-degree cut violations in master_continuity_blocking.",
                ))
                score -= 1.0
            elif detected_domain in expected_screen_dirs and dom_dir and dom_dir != expected_screen_dirs[detected_domain]:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_continuity_blocking",
                    message=(
                        f"Dominant screen direction '{dom_dir}' differs from domain archetype '{detected_domain}' "
                        f"calibration '{expected_screen_dirs[detected_domain]}'."
                    ),
                    suggested_fix="Calibrate master_continuity_blocking via get_domain_continuity_blocking_spec().",
                ))
                score -= 0.25
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_continuity_blocking",
                    message=(
                        f"Inter-scene continuity & 180-degree blocking aligned for domain '{detected_domain}' "
                        f"(screen_direction={dom_dir}, scenes={len(getattr(blocking_manifest, 'scene_blockings', []) or [])}, continuity_passed=True)."
                    ),
                    details={"domain": detected_domain, "dominant_screen_direction": dom_dir, "continuity_passed": True},
                ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_continuity_blocking",
                message="Master continuity blocking spec (master_continuity_blocking) missing from production bible.",
                suggested_fix="Assign master_continuity_blocking via get_domain_continuity_blocking_spec().",
            ))
            score -= 0.25

        # Check Client Review & Sign-Off Gate readiness across the 6 archetypes (PM-FEAT-024)
        review_manifest = getattr(bible, "master_client_review", None)
        if review_manifest is not None:
            ready_render = bool(getattr(review_manifest, "ready_for_live_render", True))
            overall_rev = str(
                getattr(getattr(review_manifest, "overall_status", "approved"), "value", getattr(review_manifest, "overall_status", "approved"))
            ).lower()
            raw_blockers = int(getattr(review_manifest, "unresolved_blockers", getattr(review_manifest, "blocking_notes_count", 0)) or 0)
            computed_blockers = sum(
                1
                for sr in (getattr(review_manifest, "scene_reviews", []) or [])
                for ann in (getattr(sr, "annotations", []) or [])
                if not getattr(ann, "resolved", True) and getattr(ann, "blocking_gate", False)
            )
            eff_blockers = max(raw_blockers, int(getattr(review_manifest, "blocking_notes_count", 0) or 0), computed_blockers)
            if not ready_render or eff_blockers > 0 or overall_rev == "changes_requested":
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_client_review",
                    message=(
                        f"Client review sign-off gate incomplete for domain '{detected_domain}' "
                        f"(status={overall_rev}, unresolved_blockers={eff_blockers}, ready_for_live_render={ready_render})."
                    ),
                    suggested_fix="Resolve blocking stakeholder annotations and obtain sign-off before live render.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_client_review",
                    message=(
                        f"Client review & sign-off readiness verified for domain '{detected_domain}' "
                        f"(status={overall_rev}, unresolved_blockers=0, ready_for_live_render=True)."
                    ),
                    details={"domain": detected_domain, "overall_status": overall_rev, "ready_for_live_render": True},
                ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_client_review",
                message="Master client review spec (master_client_review) missing from production bible.",
                suggested_fix="Assign master_client_review via get_domain_client_review_spec().",
            ))
            score -= 0.25

        # Check domain-calibrated C2PA Content Credentials & Talent Likeness Provenance (PM-FEAT-025)
        expected_c2pa_tiers = {
            "automotive_robotics": "hybrid_icvfx_assisted",
            "culinary_asmr": "full_ai_synthetic",
            "luxury_fashion": "virtual_digital_replica",
            "kinetic_action": "hybrid_icvfx_assisted",
            "tech_hardware": "full_ai_synthetic",
            "architectural_sanctuary": "full_ai_synthetic",
        }
        c2pa_manifest = getattr(bible, "master_c2pa_provenance", None)
        if c2pa_manifest is not None:
            tier_val = str(
                getattr(getattr(c2pa_manifest, "synthetic_tier", ""), "value", getattr(c2pa_manifest, "synthetic_tier", ""))
            ).lower()
            likeness_recs = getattr(c2pa_manifest, "talent_likeness_records", None) or []
            consents_verified = bool(getattr(c2pa_manifest, "all_likeness_consents_verified", True))
            exp_tier = expected_c2pa_tiers.get(detected_domain)
            if not consents_verified:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_c2pa_provenance",
                    message=f"Talent likeness consent unverified for domain '{detected_domain}' in master_c2pa_provenance.",
                    suggested_fix="Verify SAG-AFTRA & EU AI Act Art. 50 likeness consent records in master_c2pa_provenance.",
                ))
                score -= 1.0
            elif exp_tier and tier_val != exp_tier:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_c2pa_provenance",
                    message=f"C2PA synthetic_tier '{tier_val}' differs from domain '{detected_domain}' calibration '{exp_tier}'.",
                    suggested_fix="Calibrate master_c2pa_provenance via get_domain_c2pa_provenance_spec().",
                ))
                score -= 0.25
            elif not likeness_recs:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_c2pa_provenance",
                    message=f"master_c2pa_provenance has empty talent_likeness_records for domain '{detected_domain}'.",
                    suggested_fix="Populate talent_likeness_records via get_domain_c2pa_provenance_spec().",
                ))
                score -= 0.25
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_c2pa_provenance",
                    message=(
                        f"C2PA v2.1 provenance calibrated for domain '{detected_domain}' "
                        f"(tier={tier_val}, likeness_records={len(likeness_recs)}, consents_verified=True)."
                    ),
                    details={"domain": detected_domain, "synthetic_tier": tier_val, "likeness_records_count": len(likeness_recs)},
                ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_c2pa_provenance",
                message="Master C2PA provenance spec (master_c2pa_provenance) missing from production bible.",
                suggested_fix="Assign master_c2pa_provenance via get_domain_c2pa_provenance_spec().",
            ))
            score -= 0.25

        # Check domain-calibrated On-Set Safety Risk & JSA Matrix (PM-FEAT-026)
        expected_safety_calibration = {
            "automotive_robotics": (18.0, "stunt_vehicle"),
            "kinetic_action": (10.0, "wire_rigging_height"),
            "tech_hardware": (6.0, "laser_optical"),
            "luxury_fashion": (4.5, "electrical_dmx_wet"),
            "architectural_sanctuary": (4.0, "wire_rigging_height"),
            "culinary_asmr": (3.0, "food_allergen_thermal"),
        }
        safety_manifest = getattr(bible, "master_safety_risk", None)
        if safety_manifest is not None:
            scene_safeties = getattr(safety_manifest, "scene_safety_specs", None) or []
            max_excl_m = max((float(getattr(ss, "max_exclusion_zone_m", 0.0) or 0.0) for ss in scene_safeties), default=0.0)
            standby = getattr(safety_manifest, "standby_emergency", None)
            present_cats = {
                str(getattr(getattr(h, "category", ""), "value", getattr(h, "category", ""))).lower()
                for ss in scene_safeties
                for h in (getattr(ss, "hazards", None) or [])
            }
            exp_min_m, exp_cat = expected_safety_calibration.get(detected_domain, (3.0, "wire_rigging_height"))
            open_holds = int(getattr(safety_manifest, "open_holds_count", 0) or 0)
            if open_holds > 0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_safety_risk",
                    message=f"On-set Safety JSA has {open_holds} open hold(s) for domain '{detected_domain}'.",
                    suggested_fix="Clear all safety holds and verify hazard mitigations in master_safety_risk.",
                ))
                score -= 1.0
            elif standby is None or not getattr(standby, "emergency_radio_channel", ""):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_safety_risk",
                    message=f"Standby emergency protocol incomplete for domain '{detected_domain}'.",
                    suggested_fix="Populate standby_emergency via get_domain_safety_risk_spec().",
                ))
                score -= 0.25
            elif max_excl_m + 1e-6 < exp_min_m or (exp_cat and present_cats and exp_cat not in present_cats):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_safety_risk",
                    message=(
                        f"Safety JSA calibration mismatch for domain '{detected_domain}': "
                        f"max_exclusion_zone_m={max_excl_m:.1f}m (expected >= {exp_min_m:.1f}m), categories={sorted(present_cats)}."
                    ),
                    suggested_fix="Calibrate master_safety_risk via get_domain_safety_risk_spec().",
                ))
                score -= 0.25
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_safety_risk",
                    message=(
                        f"On-set Safety JSA calibrated for domain '{detected_domain}' "
                        f"(max_exclusion={max_excl_m:.1f}m, radio='{standby.emergency_radio_channel}', hazards={sorted(present_cats)})."
                    ),
                    details={"domain": detected_domain, "max_exclusion_zone_m": max_excl_m, "hazard_categories": sorted(present_cats)},
                ))
        else:
            findings.append(CouncilFinding(
                severity=CouncilFindingSeverity.LOW,
                category="domain_safety_risk",
                message="Master On-Set Safety Risk spec (master_safety_risk) missing from production bible.",
                suggested_fix="Assign master_safety_risk via get_domain_safety_risk_spec().",
            ))
            score -= 0.25

        # Check domain-calibrated Multi-Territory Localization & ADR Dubbing (PM-FEAT-027) when manifest is present
        loc_manifest = getattr(bible, "localization_manifest", None)
        if loc_manifest is not None:
            expected_loc = get_domain_localization_spec(detected_domain)
            target_locales = list(getattr(loc_manifest, "target_locales", None) or [])
            territories = list(getattr(loc_manifest, "territories", None) or [])
            max_wps = float(getattr(loc_manifest, "max_allowed_wps", 2.5) or 2.5)
            exp_wps = float(expected_loc.get("max_allowed_wps", 2.5))
            broadcast_ready = bool(getattr(loc_manifest, "broadcast_ready", True))
            if not broadcast_ready:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_localization_adr",
                    message=f"Localization manifest not broadcast_ready for domain '{detected_domain}'.",
                    suggested_fix="Resolve lip-sync drift and safe-supers overflow in localization_manifest.",
                ))
                score -= 1.0
            elif not target_locales or not territories:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_localization_adr",
                    message=f"Localization manifest has empty target_locales/territories for domain '{detected_domain}'.",
                    suggested_fix="Populate localization_manifest via compile_localization_manifest(bible).",
                ))
                score -= 0.25
            elif max_wps > exp_wps + 0.6:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_localization_adr",
                    message=(
                        f"Localization max_allowed_wps={max_wps:.2f} exceeds domain '{detected_domain}' "
                        f"calibration ceiling ({exp_wps:.2f} WPS)."
                    ),
                    suggested_fix="Calibrate localization_manifest via get_domain_localization_spec().",
                ))
                score -= 0.25
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_localization_adr",
                    message=(
                        f"Multi-Territory Localization & ADR calibrated for domain '{detected_domain}' "
                        f"(locales={', '.join(target_locales[:4])}, max_wps={max_wps:.2f}, broadcast_ready=True)."
                    ),
                    details={"domain": detected_domain, "target_locales": target_locales, "max_allowed_wps": max_wps},
                ))

        # Check domain-calibrated Editorial J-Cut/L-Cut & BPM Spotting (PM-FEAT-028) when manifest is present
        spot_manifest = getattr(bible, "spotting_manifest", None)
        if spot_manifest is not None:
            expected_spot = get_domain_spotting_spec(detected_domain)
            tempo_bpm = float(getattr(spot_manifest, "tempo_bpm", 0.0) or 0.0)
            bridges = list(getattr(spot_manifest, "bridges", None) or [])
            beat_score = float(getattr(spot_manifest, "beat_alignment_score", 0.0) or 0.0)
            exp_bridge_obj = expected_spot.get("default_bridge_type")
            exp_bridge_str = str(getattr(exp_bridge_obj, "value", exp_bridge_obj or "j_cut")).lower()
            bridge_types = {
                str(getattr(getattr(br, "bridge_type", ""), "value", getattr(br, "bridge_type", ""))).lower()
                for br in bridges
            }
            if tempo_bpm <= 0.0 or (len(bible.scenes) > 1 and not bridges):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_spotting_sync",
                    message=f"Spotting manifest incomplete for domain '{detected_domain}' (tempo_bpm={tempo_bpm}, bridges={len(bridges)}).",
                    suggested_fix="Build spotting_manifest via build_spotting_manifest(bible, fps=24).",
                ))
                score -= 0.25
            elif beat_score < 60.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_spotting_sync",
                    message=f"Editorial spotting beat_alignment_score={beat_score:.1f}% below threshold for domain '{detected_domain}'.",
                    suggested_fix="Align scene cut boundaries and J-Cut/L-Cut bridges with BPM beat grid.",
                ))
                score -= 1.0
            elif bridges and exp_bridge_str not in bridge_types and "jl_overlap" not in bridge_types:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_spotting_sync",
                    message=(
                        f"Editorial bridge types {sorted(bridge_types)} differ from domain '{detected_domain}' "
                        f"calibrated default '{exp_bridge_str}'."
                    ),
                    suggested_fix="Calibrate spotting_manifest via get_domain_spotting_spec().",
                ))
                score -= 0.25
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_spotting_sync",
                    message=(
                        f"Editorial Spotting & Beat-Grid calibrated for domain '{detected_domain}' "
                        f"({tempo_bpm:.1f} BPM, bridges={sorted(bridge_types) or [exp_bridge_str]}, beat_score={beat_score:.1f}%)."
                    ),
                    details={"domain": detected_domain, "tempo_bpm": tempo_bpm, "beat_alignment_score": beat_score},
                ))

        # Verify Stereoscopic 3D & Spatial Video constraints (PM-FEAT-029)
        s3d_spec = getattr(bible, "master_s3d_spec", None)
        if s3d_spec is not None:
            expected_s3d = get_domain_s3d_spec(detected_domain)
            exp_fov = expected_s3d.get("field_of_view_deg", 100.0)
            actual_fov = float(getattr(s3d_spec, "field_of_view_deg", 0.0) or 0.0)
            if abs(actual_fov - exp_fov) > 0.1:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_s3d_calibration",
                    message=f"S3D field_of_view_deg={actual_fov} differs from domain '{detected_domain}' baseline {exp_fov}.",
                    suggested_fix="Calibrate master_s3d_spec via get_domain_s3d_spec()."
                ))
                score -= 0.25

        # Verify Accessibility AD CVAA compliance (PM-FEAT-030)
        ad_spec = getattr(bible, "master_accessibility_spec", None)
        if ad_spec is not None:
            expected_ad = get_domain_accessibility_spec(detected_domain)
            exp_audience = str(getattr(expected_ad.get("target_audience", ""), "value", expected_ad.get("target_audience", "")))
            actual_audience = str(getattr(getattr(ad_spec, "target_audience", ""), "value", getattr(ad_spec, "target_audience", "")))
            if actual_audience and exp_audience and actual_audience != exp_audience:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_accessibility_ad_calibration",
                    message=f"AD target_audience '{actual_audience}' differs from domain '{detected_domain}' baseline '{exp_audience}'.",
                    suggested_fix="Calibrate master_accessibility_spec via get_domain_accessibility_spec()."
                ))
                score -= 0.25

        # Verify Wardrobe, Prop Continuity & Art Dressing Bible (PM-FEAT-031)
        wp_bible = getattr(bible, "master_wardrobe_prop_bible", None)
        if wp_bible is not None:
            expected_wp = get_domain_wardrobe_prop_spec(detected_domain)
            breaks = int(getattr(wp_bible, "continuity_breaks_detected", 0) or 0)
            pull_ready = bool(getattr(wp_bible, "pull_list_ready", True))
            if breaks > 0 or not pull_ready:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_wardrobe_prop_continuity",
                    message=(
                        f"MasterWardrobePropBible detected {breaks} prop continuity break(s) "
                        f"(pull_list_ready={pull_ready}) for domain '{detected_domain}'."
                    ),
                    suggested_fix="Resolve prop state reversals/hand swaps via continuity_delta_note and recompile wardrobe_prop_bible.",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_wardrobe_prop_continuity",
                    message=(
                        f"Wardrobe & Prop Continuity verified for domain '{detected_domain}' "
                        f"(looks={getattr(wp_bible, 'total_looks', 1)}, hero_props={getattr(wp_bible, 'total_hero_props', 0)}, "
                        f"continuity_breaks=0, pull_list_ready=True)."
                    ),
                    details={
                        "domain": detected_domain,
                        "continuity_breaks_detected": 0,
                        "expected_prop_id": expected_wp.get("prop_id"),
                    },
                ))

        # Verify AI Compute Economics & AICP Savings Guardrail (PM-FEAT-032)
        econ_spec = getattr(bible, "master_render_economics_spec", None)
        if econ_spec is not None:
            expected_econ = get_domain_render_economics_spec(detected_domain)
            guardrail = getattr(econ_spec, "guardrail", None)
            if guardrail is None:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_render_economics",
                    message=f"MasterRenderEconomicsManifest missing guardrail summary for domain '{detected_domain}'.",
                    suggested_fix="Compile master_render_economics_spec via compile_render_economics_manifest().",
                ))
                score -= 0.25
            else:
                within_budget = bool(getattr(guardrail, "within_budget", True))
                savings_pct = float(getattr(guardrail, "simulation_savings_vs_aicp_pct", 0.0) or 0.0)
                est_usd = float(getattr(guardrail, "estimated_total_usd", 0.0) or 0.0)
                cap_usd = float(getattr(guardrail, "max_render_budget_usd", 0.0) or 0.0)
                if not within_budget:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.HIGH,
                        category="domain_render_economics",
                        message=(
                            f"Render economics estimated spend (${est_usd:.2f}) exceeds budget ceiling "
                            f"(${cap_usd:.2f}) for domain '{detected_domain}'."
                        ),
                        suggested_fix="Calibrate take budget or cap via get_domain_render_economics_spec().",
                    ))
                    score -= 2.0
                elif savings_pct < 90.0:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="domain_render_economics",
                        message=(
                            f"AI-vs-AICP simulation savings ({savings_pct:.2f}%) below 90% commercial benchmark "
                            f"for domain '{detected_domain}'."
                        ),
                        suggested_fix="Re-evaluate planned takes and AICP bid baseline in compile_render_economics_manifest().",
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="domain_render_economics",
                        message=(
                            f"Render economics calibrated for domain '{detected_domain}' "
                            f"(est=${est_usd:.2f}/${cap_usd:.2f} cap, domain_cap=${expected_econ.get('max_render_budget_usd', cap_usd):.2f}, "
                            f"AI-vs-AICP savings={savings_pct:.2f}%)."
                        ),
                        details={
                            "domain": detected_domain,
                            "estimated_total_usd": est_usd,
                            "max_render_budget_usd": cap_usd,
                            "simulation_savings_vs_aicp_pct": savings_pct,
                        },
                    ))

        # Verify Motion Graphics, Kinetic Typography & Brand End-Card Calibration (PM-FEAT-033)
        gfx_spec = getattr(bible, "master_motion_graphics", None)
        if gfx_spec is not None:
            expected_gfx = get_domain_motion_graphics_spec(detected_domain)
            exp_primary_font = str(expected_gfx.get("primary_typeface", "") or "")
            actual_primary_font = str(getattr(gfx_spec, "primary_typeface", "") or "")
            endcard_obj = getattr(gfx_spec, "endcard", None)
            ec_dur = float(getattr(endcard_obj, "duration_sec", 0.0) or 0.0) if endcard_obj is not None else 0.0
            max_wpm = float(getattr(gfx_spec, "max_wpm_detected", 0.0) or 0.0)
            safe_ok = bool(getattr(gfx_spec, "all_safe_zones_cleared", True))
            legal_ok = bool(getattr(gfx_spec, "legal_supers_compliant", True))

            auto_legal_ok = True
            if detected_domain == "automotive_robotics":
                legal_texts = [
                    str(getattr(cue, "copy_text", "") or "")
                    for sg in (getattr(gfx_spec, "scene_graphics", None) or [])
                    for cue in (getattr(sg, "cues", None) or [])
                    if str(getattr(getattr(cue, "role", ""), "value", getattr(cue, "role", ""))).lower() == "legal_disclaimer"
                ]
                auto_legal_ok = any("Closed course. Professional driver." in txt for txt in legal_texts)

            if endcard_obj is None or ec_dur < 2.5 or ec_dur > 3.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="domain_motion_graphics_calibration",
                    message=f"BrandEndcardSpec duration ({ec_dur:.2f}s) outside calibrated 2.5s-3.0s window for domain '{detected_domain}'.",
                    suggested_fix="Calibrate master_motion_graphics via get_domain_motion_graphics_spec(bible).",
                ))
                score -= 0.5
            elif not auto_legal_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_motion_graphics_calibration",
                    message="Automotive robotics production lacks mandatory 'Closed course. Professional driver.' legal super.",
                    suggested_fix="Hydrate master_motion_graphics via get_domain_motion_graphics_spec(bible) for automotive_robotics.",
                ))
                score -= 1.0
            elif max_wpm > 180.0 or not safe_ok or not legal_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_motion_graphics_calibration",
                    message=(
                        f"Motion graphics calibration failed for domain '{detected_domain}' "
                        f"(max_wpm={max_wpm:.1f}, all_safe_zones_cleared={safe_ok}, legal_supers_compliant={legal_ok})."
                    ),
                    suggested_fix="Recompile master_motion_graphics via get_domain_motion_graphics_spec(bible).",
                ))
                score -= 1.0
            elif exp_primary_font and actual_primary_font and actual_primary_font != exp_primary_font:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.LOW,
                    category="domain_motion_graphics_calibration",
                    message=(
                        f"Motion graphics primary_typeface '{actual_primary_font}' differs from domain "
                        f"'{detected_domain}' baseline '{exp_primary_font}'."
                    ),
                    suggested_fix="Calibrate master_motion_graphics via get_domain_motion_graphics_spec().",
                ))
                score -= 0.25
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_motion_graphics_calibration",
                    message=(
                        f"Motion graphics & Brand End-Card calibrated for domain '{detected_domain}' "
                        f"(typeface='{actual_primary_font}', endcard={ec_dur:.2f}s, max_wpm={max_wpm:.1f}, 9:16_clear={safe_ok})."
                    ),
                    details={
                        "domain": detected_domain,
                        "primary_typeface": actual_primary_font,
                        "endcard_duration_sec": ec_dur,
                        "max_wpm_detected": max_wpm,
                    },
                ))

        # Verify OpenTimelineIO & Cross-Department Shoot-Day Coherence (PM-FEAT-034)
        otio_spec = getattr(bible, "master_otio_coherence", None)
        if otio_spec is not None:
            expected_otio = get_domain_otio_coherence_spec(detected_domain)
            shoot_ready = bool(getattr(otio_spec, "shoot_day_ready", False))
            coh_score = float(getattr(otio_spec, "coherence_score", 0.0) or 0.0)
            conflicts_cnt = int(getattr(otio_spec, "conflicts_count", 0) or 0)
            if not shoot_ready or conflicts_cnt > 0 or coh_score < 85.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_otio_coherence_readiness",
                    message=(
                        f"OTIO cross-department coherence gate blocked shoot-day readiness for domain '{detected_domain}' "
                        f"(shoot_day_ready={shoot_ready}, score={coh_score:.1f}, conflicts={conflicts_cnt})."
                    ),
                    suggested_fix="Reconcile cross-department conflicts via get_domain_otio_coherence_spec(bible).",
                ))
                score -= 2.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_otio_coherence_readiness",
                    message=(
                        f"OTIO 7-track cross-department coherence verified for domain '{detected_domain}' "
                        f"(shoot_day_ready=True, coherence_score={coh_score:.1f}, "
                        f"focal_tol<={expected_otio.get('focal_delta_mm_max', 15.0)}mm, "
                        f"kelvin_tol<={expected_otio.get('kelvin_delta_max', 1500.0)}K)."
                    ),
                    details={
                        "domain": detected_domain,
                        "shoot_day_ready": True,
                        "coherence_score": coh_score,
                        "conflicts_count": conflicts_cnt,
                    },
                ))

        # Verify Live-Render Job QA & Domain Alignment (PM-FEAT-035)
        rj_spec = getattr(bible, "master_render_jobs", None)
        if rj_spec is not None:
            expected_rj = get_domain_render_job_spec(detected_domain)
            overall_qa = float(getattr(rj_spec, "overall_qa_score", 0.0) or 0.0)
            assembly_ready = bool(getattr(rj_spec, "assembly_ready", False))
            if overall_qa < 90.0 or not assembly_ready:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_render_qa_calibration",
                    message=(
                        f"MasterRenderJobManifest failed domain '{detected_domain}' QA threshold "
                        f"(overall_qa_score={overall_qa:.1f} < 90.0 or assembly_ready={assembly_ready})."
                    ),
                    suggested_fix="Promote higher-scoring takes or recalibrate via get_domain_render_job_spec(bible).",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_render_qa_calibration",
                    message=(
                        f"Domain-calibrated Live-Render QA verified for '{detected_domain}' "
                        f"(overall_qa_score={overall_qa:.1f} >= 90.0, min_temporal={expected_rj.get('min_temporal_stability', 90.0)}, "
                        f"min_ref_fidelity={expected_rj.get('min_reference_fidelity', 91.0)})."
                    ),
                    details={
                        "domain": detected_domain,
                        "overall_qa_score": overall_qa,
                        "assembly_ready": assembly_ready,
                    },
                ))

        # Verify Executive Director's Treatment & Pitch Lookbook Alignment (PM-FEAT-036)
        pt_spec = getattr(bible, "master_pitch_treatment", None)
        if pt_spec is not None:
            expected_pt = get_domain_pitch_treatment_spec(detected_domain)
            dir_stmt = str(getattr(pt_spec, "executive_director_statement", "") or "").strip()
            aud_hook = str(getattr(pt_spec, "target_audience_hook", "") or "").strip()
            slides = list(getattr(pt_spec, "slides", None) or [])
            slide_types = {
                str(getattr(getattr(sl, "slide_type", None), "value", getattr(sl, "slide_type", ""))).lower()
                for sl in slides
            }
            has_roi = "budget_roi_summary" in slide_types
            if not dir_stmt or not aud_hook or len(slides) < 5 or not has_roi:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_pitch_treatment_calibration",
                    message=(
                        f"MasterPitchTreatmentSpec incomplete for domain '{detected_domain}' "
                        f"(statement={bool(dir_stmt)}, hook={bool(aud_hook)}, slides={len(slides)}, has_budget_roi={has_roi})."
                    ),
                    suggested_fix="Compile Executive Treatment via compile_pitch_treatment(bible, domain_calibration=get_domain_pitch_treatment_spec(bible)).",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_pitch_treatment_calibration",
                    message=(
                        f"Executive Director's Treatment calibrated for '{detected_domain}' "
                        f"(tone='{expected_pt.get('executive_tone', '')}', slides={len(slides)}, budget_roi_summary=True)."
                    ),
                    details={
                        "domain": detected_domain,
                        "slides_count": len(slides),
                        "hero_kpi_focus": expected_pt.get("hero_kpi_focus", ""),
                    },
                ))

        # Verify SMPTE IMF OV Picture Deduplication & Domain Alignment (PM-FEAT-037)
        imf_spec = getattr(bible, "master_imf_dcp", None)
        if imf_spec is not None:
            expected_imf = get_domain_imf_dcp_profile(detected_domain)
            imf_cpls = list(getattr(imf_spec, "cpls", None) or [])
            loc_manifest = getattr(bible, "localization_manifest", None)
            reframe_manifest = getattr(bible, "master_reframe_manifest", None) or getattr(bible, "reframe_manifest", None)
            has_locales = bool(loc_manifest and getattr(loc_manifest, "locales", None))
            has_cutdowns = bool(reframe_manifest and (getattr(reframe_manifest, "cutdowns", None) or getattr(reframe_manifest, "cutdown_versions", None)))
            has_supplemental_scope = len(imf_cpls) > 1 or has_locales or has_cutdowns
            reuse_pct = float(getattr(imf_spec, "deduplicated_picture_reuse_pct", 0.0) or 0.0)
            if has_supplemental_scope and reuse_pct <= 0.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_imf_dcp_calibration",
                    message=(
                        f"MasterImfDcpManifest for domain '{detected_domain}' has supplemental scope "
                        f"(cpls={len(imf_cpls)}, locales={has_locales}, cutdowns={has_cutdowns}) but "
                        f"deduplicated_picture_reuse_pct={reuse_pct:.1f}% <= 0.0%."
                    ),
                    suggested_fix="Reuse OV picture essence UUIDs across supplemental CPLs via compile_imf_dcp_manifest().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_imf_dcp_calibration",
                    message=(
                        f"SMPTE IMF & DCI DCP calibrated for '{detected_domain}' "
                        f"(profile={expected_imf.get('application_profile', '')}, cpls={len(imf_cpls)}, "
                        f"deduplicated_picture_reuse_pct={reuse_pct:.1f}%)."
                    ),
                    details={
                        "domain": detected_domain,
                        "cpls_count": len(imf_cpls),
                        "deduplicated_picture_reuse_pct": reuse_pct,
                    },
                ))

        # Verify Voice Casting Register/Pace & AD Ducking Protection (PM-FEAT-038)
        vd_spec = getattr(bible, "master_voice_ducking", None)
        if vd_spec is not None:
            expected_vd = get_domain_voice_ducking_profile(detected_domain)
            expected_reg = str(expected_vd.get("vocal_register", "") or "").upper()
            roster = list(getattr(vd_spec, "casting_roster", None) or [])
            roster_regs = {
                str(getattr(getattr(p, "vocal_register", None), "value", getattr(p, "vocal_register", ""))).upper()
                for p in roster
            }
            music_duck_db = float(getattr(vd_spec, "default_music_duck_db", 0.0) or 0.0)
            acc_spec = getattr(bible, "master_accessibility_spec", None)
            has_ad_cues = bool(acc_spec and int(getattr(acc_spec, "total_ad_cues", 0) or 0) > 0)
            ad_kfs = [
                kf
                for sp in (getattr(vd_spec, "scene_profiles", None) or [])
                for kf in (getattr(sp, "ducking_keyframes", None) or [])
                if "AD" in str(getattr(kf, "trigger_stem", "")).upper()
                or "AUDIO_DESC" in str(getattr(kf, "trigger_stem", "")).upper()
            ]
            ad_protected = (not has_ad_cues) or any(float(getattr(kf, "attenuation_db", 0.0) or 0.0) < 0.0 for kf in ad_kfs)
            reg_ok = bool(roster_regs) and (not expected_reg or expected_reg in roster_regs)
            pace_ok = all(float(getattr(p, "target_wpm", 0.0) or 0.0) <= 150.0 for p in roster)
            if not reg_ok or not pace_ok or music_duck_db >= 0.0 or not ad_protected:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_voice_ducking_calibration",
                    message=(
                        f"MasterVoiceDuckingManifest misaligned for domain '{detected_domain}' "
                        f"(expected_register={expected_reg}, roster_registers={sorted(roster_regs)}, "
                        f"music_duck_db={music_duck_db:.1f}, ad_protected={ad_protected})."
                    ),
                    suggested_fix="Calibrate vocal register, WPM pace (<=150), and AD ducking protection via get_domain_voice_ducking_profile().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_voice_ducking_calibration",
                    message=(
                        f"Voice Casting & Sidechain Ducking calibrated for '{detected_domain}' "
                        f"(register={expected_reg}, music_duck={music_duck_db:.1f} dB, ad_ducking_kfs={len(ad_kfs)})."
                    ),
                    details={
                        "domain": detected_domain,
                        "expected_register": expected_reg,
                        "music_duck_db": music_duck_db,
                        "ad_ducking_keyframes": len(ad_kfs),
                    },
                ))

        # Verify Colorist Scopes Signal Standard & CIEDE2000 Domain Calibration (PM-FEAT-039)
        cs_spec = getattr(bible, "master_color_scopes", None)
        if cs_spec is not None:
            expected_cs = get_domain_color_scopes_profile(detected_domain)
            expected_std = str(expected_cs.get("signal_standard", "") or "").lower()
            expected_de = float(expected_cs.get("max_delta_e_ceiling", 3.0) or 3.0)
            expected_ev = float(expected_cs.get("max_exposure_jump_stops", 0.75) or 0.75)
            actual_std = str(
                getattr(getattr(cs_spec, "signal_standard", None), "value", getattr(cs_spec, "signal_standard", ""))
            ).lower()
            actual_de = float(getattr(cs_spec, "max_delta_e_ceiling", 3.0) or 3.0)
            actual_ev = float(getattr(cs_spec, "max_exposure_jump_stops", 0.75) or 0.75)
            if actual_de > expected_de + 0.01 or actual_ev > expected_ev + 0.01 or (expected_std and actual_std != expected_std):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_color_scopes_calibration",
                    message=(
                        f"MasterColorScopesManifest misaligned for domain '{detected_domain}' "
                        f"(std={actual_std} vs {expected_std}, dE_ceil={actual_de:.2f} vs {expected_de:.2f}, "
                        f"ev_ceil={actual_ev:.2f} vs {expected_ev:.2f})."
                    ),
                    suggested_fix="Calibrate master_color_scopes via get_domain_color_scopes_profile().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_color_scopes_calibration",
                    message=(
                        f"Colorist Finishing Scopes calibrated for '{detected_domain}' "
                        f"(std={actual_std}, dE2000<={actual_de:.2f}, EV<={actual_ev:.2f})."
                    ),
                    details={
                        "domain": detected_domain,
                        "signal_standard": actual_std,
                        "max_delta_e_ceiling": actual_de,
                        "max_exposure_jump_stops": actual_ev,
                    },
                ))

        # Verify RFC 8493 BagIt Retention Tier & Rights Window Domain Calibration (PM-FEAT-040)
        av_spec = getattr(bible, "master_archive_vault", None)
        if av_spec is not None:
            expected_av = get_domain_archive_vault_profile(detected_domain)
            expected_tier = str(expected_av.get("retention_tier", "") or "").lower()
            actual_tier = str(
                getattr(getattr(av_spec, "retention_tier", None), "value", getattr(av_spec, "retention_tier", ""))
            ).lower()
            rights_iso = str(getattr(av_spec, "rights_expiry_iso", "") or "").strip()
            if (expected_tier and actual_tier != expected_tier) or not rights_iso:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_archive_vault_calibration",
                    message=(
                        f"MasterArchiveVaultManifest misaligned for domain '{detected_domain}' "
                        f"(retention_tier={actual_tier} vs {expected_tier}, rights_expiry_iso={rights_iso!r})."
                    ),
                    suggested_fix="Calibrate master_archive_vault retention tier & rights window via get_domain_archive_vault_profile().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_archive_vault_calibration",
                    message=(
                        f"RFC 8493 Archive Vault calibrated for '{detected_domain}' "
                        f"(retention_tier={actual_tier}, rights_expiry={rights_iso})."
                    ),
                    details={
                        "domain": detected_domain,
                        "retention_tier": actual_tier,
                        "rights_expiry_iso": rights_iso,
                    },
                ))

        # Verify Location Scout, Acoustic Ceiling & Permit Domain Calibration (PM-FEAT-041)
        ls_spec = getattr(bible, "master_location_scout", None)
        if ls_spec is not None:
            expected_ls = get_domain_location_scout_profile(bible)
            expected_env = str(expected_ls.get("environment_class", "") or "").lower()
            expected_permit = str(expected_ls.get("permit_tier", "") or "").lower()
            expected_dba = float(expected_ls.get("acoustic_ceiling_dba", 40.0) or 40.0)
            actual_env = str(
                getattr(getattr(ls_spec, "environment_class", None), "value", getattr(ls_spec, "environment_class", ""))
            ).lower()
            actual_permit = str(
                getattr(getattr(ls_spec, "permit_tier", None), "value", getattr(ls_spec, "permit_tier", ""))
            ).lower()
            actual_dba = float(getattr(ls_spec, "acoustic_ceiling_dba", 40.0) or 40.0)
            if (
                (expected_env and actual_env != expected_env)
                or (expected_permit and actual_permit != expected_permit)
                or abs(actual_dba - expected_dba) > 0.5
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_location_scout_calibration",
                    message=(
                        f"MasterLocationScoutManifest misaligned for domain '{detected_domain}' "
                        f"(env={actual_env} vs {expected_env}, permit={actual_permit} vs {expected_permit}, "
                        f"acoustic_ceiling={actual_dba:.1f} vs {expected_dba:.1f} dBA)."
                    ),
                    suggested_fix="Calibrate master_location_scout via get_domain_location_scout_profile().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_location_scout_calibration",
                    message=(
                        f"Location Scout calibrated for '{detected_domain}' "
                        f"(env={actual_env}, permit={actual_permit}, ceiling={actual_dba:.1f}dBA)."
                    ),
                    details={
                        "domain": detected_domain,
                        "environment_class": actual_env,
                        "permit_tier": actual_permit,
                        "acoustic_ceiling_dba": actual_dba,
                    },
                ))

        # Verify OpenUSD 3D Pre-Vis Stage & Spatial Clearance Domain Calibration (PM-FEAT-042)
        usd_spec = getattr(bible, "master_usd_stage", None)
        if usd_spec is not None:
            expected_usd = get_domain_usd_stage_profile(bible)
            expected_axis = str(expected_usd.get("up_axis", "Y") or "Y").upper()
            expected_min_clear = min(
                float(expected_usd.get("min_camera_subject_m", 0.35) or 0.35),
                float(expected_usd.get("min_camera_led_m", 2.0) or 2.0),
                float(expected_usd.get("min_moco_light_m", 0.75) or 0.75),
            )
            actual_axis = str(
                getattr(getattr(usd_spec, "up_axis", None), "value", getattr(usd_spec, "up_axis", "Y"))
            ).upper()
            actual_min_clear = float(getattr(usd_spec, "min_stage_clearance_m", 0.0) or 0.0)
            if (expected_axis and actual_axis != expected_axis) or actual_min_clear < expected_min_clear - 0.01:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_usd_stage_calibration",
                    message=(
                        f"MasterUsdStageManifest misaligned for domain '{detected_domain}' "
                        f"(up_axis={actual_axis} vs {expected_axis}, "
                        f"min_stage_clearance_m={actual_min_clear:.2f}m < {expected_min_clear:.2f}m)."
                    ),
                    suggested_fix="Calibrate master_usd_stage via get_domain_usd_stage_profile().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_usd_stage_calibration",
                    message=(
                        f"OpenUSD 3D Stage calibrated for '{detected_domain}' "
                        f"(up_axis={actual_axis}, min_stage_clearance_m={actual_min_clear:.2f}m >= {expected_min_clear:.2f}m)."
                    ),
                    details={
                        "domain": detected_domain,
                        "up_axis": actual_axis,
                        "min_stage_clearance_m": actual_min_clear,
                    },
                ))

        # Verify VFX Matchmove & Brown-Conrady Lens-Grid Domain Calibration (PM-FEAT-043)
        mm_spec = getattr(bible, "master_matchmove", None)
        if mm_spec is not None:
            expected_mm = get_domain_matchmove_profile(bible)
            expected_shutter = str(expected_mm.get("shutter_type", "") or "").lower()
            expected_rmse = float(expected_mm.get("target_max_rmse_px", 0.5) or 0.5)
            rmse_ceiling = max(0.65, expected_rmse + 0.15)
            mm_scenes = list(
                getattr(mm_spec, "scene_solves", None)
                or getattr(mm_spec, "scene_matchmoves", None)
                or getattr(mm_spec, "scene_specs", None)
                or getattr(mm_spec, "scenes", None)
                or []
            )
            first_mm = mm_scenes[0] if mm_scenes else None
            raw_shutter = getattr(mm_spec, "shutter_type", None) or (
                getattr(first_mm, "shutter_type", None) if first_mm is not None else None
            )
            actual_shutter = str(getattr(raw_shutter, "value", raw_shutter) or "").lower()
            raw_rmse = getattr(
                mm_spec,
                "max_reprojection_rmse_px",
                getattr(mm_spec, "mean_solve_rmse_px", getattr(mm_spec, "max_solve_rmse_px", None)),
            )
            actual_rmse = float(raw_rmse) if raw_rmse is not None else 0.0
            rolling_aliases = {"rolling_electronic", "fast_cmos_3ms", "standard_cmos_7ms", "high_skew_11ms"}
            if expected_shutter == "rolling_electronic":
                shutter_mismatch = bool(actual_shutter and actual_shutter not in rolling_aliases)
            elif expected_shutter:
                shutter_mismatch = bool(actual_shutter and actual_shutter != expected_shutter)
            else:
                shutter_mismatch = False
            rmse_exceeded = bool(raw_rmse is not None and actual_rmse > rmse_ceiling)
            if shutter_mismatch or rmse_exceeded:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_matchmove_calibration",
                    message=(
                        f"MasterMatchmoveManifest misaligned for domain '{detected_domain}' "
                        f"(shutter={actual_shutter or 'n/a'} vs {expected_shutter}, "
                        f"rmse={actual_rmse:.3f}px vs <= {rmse_ceiling:.3f}px)."
                    ),
                    suggested_fix="Calibrate master_matchmove via get_domain_matchmove_profile().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_matchmove_calibration",
                    message=(
                        f"VFX Matchmove calibrated for '{detected_domain}' "
                        f"(shutter={actual_shutter or expected_shutter}, rmse={actual_rmse:.3f}px <= {rmse_ceiling:.2f}px)."
                    ),
                    details={
                        "domain": detected_domain,
                        "shutter_type": actual_shutter or expected_shutter,
                        "target_max_rmse_px": expected_rmse,
                    },
                ))

        # Verify Prompt A/B & Attention-Budget Coherence Lift Domain Calibration (PM-FEAT-044)
        ab_spec = getattr(bible, "master_prompt_ab", None)
        if ab_spec is not None:
            expected_ab = get_domain_prompt_ab_profile(bible)
            expected_strategy = str(expected_ab.get("preferred_strategy", "") or "").lower()
            raw_expected_eff = float(expected_ab.get("target_attention_efficiency", 0.85) or 0.85)
            expected_eff_pct = raw_expected_eff * 100.0 if raw_expected_eff <= 1.0 else raw_expected_eff

            valid_strategies = {"baseline_control", "kinetic_compressed", "conflict_reconciled"}
            win_dist = dict(getattr(ab_spec, "winner_distribution", None) or {})
            scene_bms = list(getattr(ab_spec, "scene_benchmarks", None) or [])
            observed_strategies = [k.lower() for k, v in win_dist.items() if v]
            if not observed_strategies and scene_bms:
                for sb in scene_bms:
                    ws = getattr(sb, "winning_strategy", None)
                    if ws is not None:
                        observed_strategies.append(str(getattr(ws, "value", ws)).lower())
            actual_strategy = observed_strategies[0] if observed_strategies else ""

            raw_eff = getattr(ab_spec, "mean_attention_efficiency", getattr(ab_spec, "attention_efficiency", None))
            if raw_eff is not None:
                actual_eff_val = float(raw_eff)
                actual_eff_pct = actual_eff_val * 100.0 if actual_eff_val <= 1.0 else actual_eff_val
            else:
                actual_eff_pct = expected_eff_pct
            raw_lift = getattr(
                ab_spec,
                "mean_lift_pts",
                getattr(ab_spec, "mean_coherence_lift", getattr(ab_spec, "coherence_lift", None)),
            )
            actual_lift = float(raw_lift) if raw_lift is not None else 0.0
            strategy_invalid = bool(observed_strategies and not all(s in valid_strategies for s in observed_strategies))
            variants_missing = bool(scene_bms and any(len(getattr(sb, "variants", None) or []) < 3 for sb in scene_bms))
            eff_below = bool(raw_eff is not None and actual_eff_pct < max(55.0, expected_eff_pct - 30.0))
            lift_negative = bool(raw_lift is not None and actual_lift < 0.0)
            if strategy_invalid or variants_missing or eff_below or lift_negative:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_prompt_ab_calibration",
                    message=(
                        f"MasterPromptABManifest misaligned for domain '{detected_domain}' "
                        f"(winning_strategies={observed_strategies or 'none'}, domain_target={expected_strategy}, "
                        f"attention_eff={actual_eff_pct:.1f}% vs >= {max(55.0, expected_eff_pct - 30.0):.1f}%, "
                        f"coherence_lift={actual_lift:+.2f})."
                    ),
                    suggested_fix="Calibrate master_prompt_ab via compile_prompt_ab_manifest() with 3 valid A/B/C variants and non-negative coherence lift.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_prompt_ab_calibration",
                    message=(
                        f"Prompt A/B calibrated for '{detected_domain}' "
                        f"(strategy={actual_strategy or expected_strategy}, attention_eff={actual_eff_pct:.1f}%, "
                        f"coherence_lift={actual_lift:+.2f})."
                    ),
                    details={
                        "domain": detected_domain,
                        "preferred_strategy": actual_strategy or expected_strategy,
                        "attention_efficiency": actual_eff_pct,
                        "coherence_lift": actual_lift,
                    },
                ))

        # Verify Script Supervisor & DPR Domain Calibration (PM-FEAT-045)
        ss_spec = getattr(bible, "master_script_supervisor", None)
        if ss_spec is not None:
            expected_ss = get_domain_script_supervisor_profile(bible)
            expected_codec = str(expected_ss.get("codec_profile", "") or "")
            ss_mags = list(getattr(ss_spec, "magazines", None) or [])
            actual_codec = str(getattr(ss_mags[0], "codec_profile", "") or "") if ss_mags else ""
            ss_dpr = getattr(ss_spec, "dpr", None)
            hours_meal = float(getattr(ss_dpr, "hours_since_meal", 0.0) or 0.0) if ss_dpr is not None else 0.0
            meal_risk = int(getattr(ss_spec, "meal_penalty_risk_count", 0) or 0)
            if (expected_codec and actual_codec and actual_codec != expected_codec) or hours_meal > 6.0 or meal_risk > 0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_script_supervisor_calibration",
                    message=(
                        f"MasterScriptSupervisorManifest misaligned for domain '{detected_domain}' "
                        f"(codec={actual_codec or 'n/a'} vs {expected_codec}, hours_since_meal={hours_meal:.2f}, meal_risk={meal_risk})."
                    ),
                    suggested_fix="Calibrate master_script_supervisor via get_domain_script_supervisor_profile().",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_script_supervisor_calibration",
                    message=(
                        f"Script Supervisor & DPR calibrated for '{detected_domain}' "
                        f"(codec={actual_codec or expected_codec}, hours_since_meal={hours_meal:.2f}h)."
                    ),
                    details={
                        "domain": detected_domain,
                        "codec_profile": actual_codec or expected_codec,
                        "hours_since_meal": hours_meal,
                    },
                ))

        # Verify Foley Contact-Frame & International M&E Stem Domain Calibration (PM-FEAT-046)
        fm_spec = getattr(bible, "master_foley_me", None)
        if fm_spec is not None:
            expected_fm = get_domain_foley_me_profile(bible)
            expected_mat = str(expected_fm.get("surface_material", "") or "").lower()
            fm_scenes = list(getattr(fm_spec, "scene_specs", None) or [])
            first_cues = list(getattr(fm_scenes[0], "foley_cues", None) or []) if fm_scenes else []
            raw_mat = getattr(first_cues[0], "surface_material", None) if first_cues else None
            actual_mat = str(getattr(raw_mat, "value", raw_mat) or "").lower()
            fm_bleed = float(getattr(fm_spec, "max_dialogue_bleed_dbfs", -74.0) or -74.0)
            fm_gate = bool(getattr(fm_spec, "me_gate_passed", False))
            if (expected_mat and actual_mat and actual_mat != expected_mat) or fm_bleed > -60.0 or not fm_gate:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_foley_me_calibration",
                    message=(
                        f"MasterFoleyMeManifest misaligned for domain '{detected_domain}' "
                        f"(surface={actual_mat or 'n/a'} vs {expected_mat}, max_bleed={fm_bleed:.2f}dBFS, me_gate_passed={fm_gate})."
                    ),
                    suggested_fix="Calibrate master_foley_me via get_domain_foley_me_profile() with <= -60.0 dBFS isolation.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_foley_me_calibration",
                    message=(
                        f"Foley & International M&E calibrated for '{detected_domain}' "
                        f"(surface={actual_mat or expected_mat}, max_bleed={fm_bleed:.2f}dBFS <= -60.0, me_gate_passed={fm_gate})."
                    ),
                    details={
                        "domain": detected_domain,
                        "surface_material": actual_mat or expected_mat,
                        "max_dialogue_bleed_dbfs": fm_bleed,
                        "me_gate_passed": fm_gate,
                    },
                ))

        # Verify Commercial Rights, Legal Supers & Music/Talent Clearance Domain Calibration (PM-FEAT-047)
        rc_spec = getattr(bible, "master_rights_claims", None)
        if rc_spec is not None:
            expected_rc = get_domain_rights_claims_profile(bible)
            expected_reg = str(expected_rc.get("regulatory_body", "") or "")
            expected_mtype = str(expected_rc.get("music_rights_type", "") or "").lower()
            actual_reg = str(getattr(rc_spec, "regulatory_body", "") or "")
            rc_blocked = int(getattr(rc_spec, "blocked_scenes_count", 0) or 0)
            rc_total = int(getattr(rc_spec, "total_claims_count", 0) or 0)
            rc_read = int(getattr(rc_spec, "readable_supers_count", 0) or 0)
            rc_talent = list(getattr(rc_spec, "talent_rights", None) or [])
            rc_music = list(getattr(rc_spec, "music_licenses", None) or [])
            rc_c2pa_ok = all(bool(getattr(t, "c2pa_consent_aligned", False)) for t in rc_talent)
            actual_mtype = ""
            if rc_music:
                raw_mt = getattr(rc_music[0], "rights_type", None)
                actual_mtype = str(getattr(raw_mt, "value", raw_mt) or "").lower()
            rc_music_cleared = bool(rc_music) and all(bool(getattr(m, "cleared", False)) for m in rc_music)
            if (
                (expected_reg and actual_reg and actual_reg != expected_reg)
                or (expected_mtype and actual_mtype and actual_mtype != expected_mtype)
                or rc_blocked > 0
                or rc_total <= 0
                or rc_read < rc_total
                or not rc_c2pa_ok
                or not rc_music_cleared
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_rights_claims_calibration",
                    message=(
                        f"MasterRightsClaimsManifest misaligned for domain '{detected_domain}' "
                        f"(reg={actual_reg or 'n/a'} vs {expected_reg}, music={actual_mtype or 'n/a'} vs {expected_mtype}, "
                        f"blocked={rc_blocked}, readable={rc_read}/{rc_total}, c2pa_ok={rc_c2pa_ok}, cleared={rc_music_cleared})."
                    ),
                    suggested_fix="Calibrate master_rights_claims via get_domain_rights_claims_profile() with zero blocked scenes and C2PA consent alignment.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_rights_claims_calibration",
                    message=(
                        f"Commercial Rights & Legal Supers calibrated for '{detected_domain}' "
                        f"(reg={actual_reg or expected_reg}, claims={rc_read}/{rc_total}, blocked={rc_blocked}, c2pa_aligned={rc_c2pa_ok})."
                    ),
                    details={
                        "domain": detected_domain,
                        "regulatory_body": actual_reg or expected_reg,
                        "total_claims_count": rc_total,
                        "readable_supers_count": rc_read,
                        "blocked_scenes_count": rc_blocked,
                        "c2pa_consent_aligned": rc_c2pa_ok,
                    },
                ))

        # Verify Set Power Load, DMX512 & Carbon Sustainability Domain Calibration (PM-FEAT-048)
        pd_spec = getattr(bible, "master_power_dmx", None)
        if pd_spec is not None:
            expected_pd = get_domain_power_dmx_profile(bible)
            expected_src = str(expected_pd.get("power_source", "") or "").lower()
            expected_v = str(expected_pd.get("voltage_system", "") or "").lower()
            raw_src = getattr(pd_spec, "primary_power_source", None)
            actual_src = str(getattr(raw_src, "value", raw_src) or "").lower()
            pd_scenes = list(getattr(pd_spec, "scene_specs", None) or [])
            raw_v = getattr(pd_scenes[0], "voltage_system", None) if pd_scenes else None
            actual_v = str(getattr(raw_v, "value", raw_v) or "").lower()
            pd_cols = int(getattr(pd_spec, "total_dmx_collisions", 0) or 0)
            pd_safe = bool(getattr(pd_spec, "all_phases_nec_safe", False))
            pd_savings = float(getattr(pd_spec, "carbon_savings_pct", 0.0) or 0.0)
            raw_tier = getattr(pd_spec, "green_certification_tier", None)
            actual_tier = str(getattr(raw_tier, "value", raw_tier) or "").lower()
            if (
                (expected_src and actual_src and actual_src != expected_src)
                or (expected_v and actual_v and actual_v != expected_v)
                or pd_cols > 0
                or not pd_safe
                or pd_savings <= 0.0
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_power_dmx_calibration",
                    message=(
                        f"MasterPowerDmxSustainabilityManifest misaligned for domain '{detected_domain}' "
                        f"(source={actual_src or 'n/a'} vs {expected_src}, voltage={actual_v or 'n/a'} vs {expected_v}, "
                        f"dmx_col={pd_cols}, nec_safe={pd_safe}, savings={pd_savings:.1f}%)."
                    ),
                    suggested_fix="Calibrate master_power_dmx via get_domain_power_dmx_profile() with NEC 80% safety and 0 DMX collisions.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_power_dmx_calibration",
                    message=(
                        f"Power Load, DMX512 & Carbon Sustainability calibrated for '{detected_domain}' "
                        f"(source={actual_src or expected_src}, voltage={actual_v or expected_v}, "
                        f"dmx_col={pd_cols}, nec_safe={pd_safe}, savings={pd_savings:.1f}%, tier={actual_tier})."
                    ),
                    details={
                        "domain": detected_domain,
                        "power_source": actual_src or expected_src,
                        "voltage_system": actual_v or expected_v,
                        "total_dmx_collisions": pd_cols,
                        "all_phases_nec_safe": pd_safe,
                        "carbon_savings_pct": pd_savings,
                        "green_certification_tier": actual_tier,
                    },
                ))

        # Verify VFX Shot Turnover & Vendor Bid Domain Calibration (PM-FEAT-049)
        vt_spec = getattr(bible, "master_vfx_turnover", None)
        if vt_spec is not None:
            expected_vt = get_domain_vfx_turnover_profile(bible)
            expected_handles = int(expected_vt.get("default_handles_frames", 8) or 8)
            actual_handles = int(getattr(vt_spec, "default_handles_frames", 0) or 0)
            vt_total = int(getattr(vt_spec, "total_vfx_shots", 0) or 0)
            vt_budget_ok = bool(getattr(vt_spec, "within_aicp_vfx_budget", False))
            vt_missing_refs = int(getattr(vt_spec, "missing_reference_plates_count", 0) or 0)
            vt_bid = float(getattr(vt_spec, "total_vendor_bid_usd", 0.0) or 0.0)
            if (
                vt_total < 1
                or not vt_budget_ok
                or actual_handles < 8
                or actual_handles != expected_handles
                or vt_missing_refs > 0
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_vfx_turnover_calibration",
                    message=(
                        f"MasterVfxTurnoverManifest misaligned for domain '{detected_domain}' "
                        f"(shots={vt_total}, within_aicp_vfx_budget={vt_budget_ok}, "
                        f"handles={actual_handles}f vs {expected_handles}f, missing_refs={vt_missing_refs})."
                    ),
                    suggested_fix="Calibrate master_vfx_turnover via get_domain_vfx_turnover_profile() within AICP VFX budget and >=8f handles.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_vfx_turnover_calibration",
                    message=(
                        f"VFX Shot Turnover & Vendor Bid calibrated for '{detected_domain}' "
                        f"(shots={vt_total}, handles=+{actual_handles}f, bid=${vt_bid:,.2f}, within_budget={vt_budget_ok})."
                    ),
                    details={
                        "domain": detected_domain,
                        "total_vfx_shots": vt_total,
                        "default_handles_frames": actual_handles,
                        "within_aicp_vfx_budget": vt_budget_ok,
                        "total_vendor_bid_usd": vt_bid,
                    },
                ))

        # Verify Production Insurance COI, Guild Fringe & Wrap Readiness (PM-FEAT-050)
        iw_spec = getattr(bible, "master_insurance_wrap", None)
        if iw_spec is not None:
            expected_iw = get_domain_insurance_wrap_profile(bible)
            expected_union = str(
                getattr(expected_iw.get("primary_union"), "value", expected_iw.get("primary_union", "")) or ""
            ).lower()
            iw_cois = list(getattr(iw_spec, "coi_policies", None) or [])
            iw_fringes = list(getattr(iw_spec, "guild_fringes", None) or [])
            iw_cleared = bool(getattr(iw_spec, "all_coi_eo_cleared", False))
            iw_blocks = int(getattr(iw_spec, "open_coi_blocks_count", 0) or 0)
            raw_ws = getattr(iw_spec, "wrap_status", WrapVarianceStatusEnum.WITHIN_CONTINGENCY)
            iw_status = str(getattr(raw_ws, "value", raw_ws) or "")
            iw_var_pct = float(getattr(iw_spec, "net_variance_pct", 0.0) or 0.0)
            iw_unions = {
                str(getattr(getattr(g, "union", None), "value", getattr(g, "union", "")) or "").lower()
                for g in iw_fringes
            }
            union_ok = (not expected_union) or (not iw_unions) or (expected_union in iw_unions)
            if (
                not iw_cois
                or not iw_cleared
                or iw_blocks > 0
                or iw_status == WrapVarianceStatusEnum.OVERRUN_HOLD.value
                or not union_ok
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_insurance_wrap_calibration",
                    message=(
                        f"MasterInsuranceWrapManifest failed production readiness for domain '{detected_domain}' "
                        f"(coi_cleared={iw_cleared}, open_blocks={iw_blocks}, wrap_status={iw_status}, "
                        f"expected_union={expected_union}, actual_unions={sorted(iw_unions)})."
                    ),
                    suggested_fix="Calibrate master_insurance_wrap via get_domain_insurance_wrap_profile() with cleared COI/E&O and no OVERRUN_HOLD.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_insurance_wrap_calibration",
                    message=(
                        f"Production Insurance COI, Guild Fringe & Wrap Readiness calibrated for '{detected_domain}' "
                        f"(coi_cleared={iw_cleared}, wrap_status={iw_status}, variance={iw_var_pct:+.2f}%)."
                    ),
                    details={
                        "domain": detected_domain,
                        "all_coi_eo_cleared": iw_cleared,
                        "open_coi_blocks_count": iw_blocks,
                        "wrap_status": iw_status,
                        "net_variance_pct": iw_var_pct,
                    },
                ))

        # Verify Online Editorial Conform & Multi-Channel Mezzanine Calibration (PM-FEAT-051)
        ec_spec = getattr(bible, "master_editorial_conform", None)
        if ec_spec is not None:
            expected_ec = get_domain_editorial_conform_profile(bible)
            expected_dests = {
                str(getattr(d, "value", d) or "").lower()
                for d in list(expected_ec.get("destinations") or [])
            }
            ec_locked = bool(getattr(ec_spec, "conform_locked", False))
            ec_drift = int(getattr(ec_spec, "max_drift_frames", 0) or 0)
            ec_profiles = list(getattr(ec_spec, "mezzanine_profiles", None) or [])
            actual_dests = {
                str(getattr(getattr(p, "destination", None), "value", getattr(p, "destination", "")) or "").lower()
                for p in ec_profiles
            }
            dests_ok = (not expected_dests) or bool(expected_dests & actual_dests)
            if not ec_locked or ec_drift != 0 or not ec_profiles or not dests_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_editorial_conform_calibration",
                    message=(
                        f"MasterEditorialConformManifest misaligned for domain '{detected_domain}' "
                        f"(conform_locked={ec_locked}, max_drift_frames={ec_drift}, "
                        f"profiles={len(ec_profiles)}, dests={sorted(actual_dests)})."
                    ),
                    suggested_fix="Calibrate master_editorial_conform via get_domain_editorial_conform_profile() with 0-frame drift.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_editorial_conform_calibration",
                    message=(
                        f"Editorial Conform & Channel Trafficking calibrated for '{detected_domain}' "
                        f"(ad_id={getattr(ec_spec, 'ad_id_root', '')}, conform_locked={ec_locked}, "
                        f"drift={ec_drift}f, profiles={len(ec_profiles)})."
                    ),
                    details={
                        "domain": detected_domain,
                        "conform_locked": ec_locked,
                        "max_drift_frames": ec_drift,
                        "mezzanine_profiles_count": len(ec_profiles),
                    },
                ))

        # Verify Brand Safety Guardrails & Revision Patch Calibration (PM-FEAT-052)
        br_spec = getattr(bible, "master_brand_revision", None)
        if br_spec is not None:
            expected_br = get_domain_brand_guardrail_profile(bible)
            expected_max_de = float(expected_br.get("max_delta_e", 3.5) or 3.5)
            br_score = float(getattr(br_spec, "brand_safety_score", 0.0) or 0.0)
            br_blocks = int(getattr(br_spec, "blocking_violations_count", 0) or 0)
            br_rules = list(getattr(br_spec, "brand_rules", None) or [])
            if br_blocks != 0 or br_score < 90.0 or not br_rules:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_brand_guardrail_calibration",
                    message=(
                        f"MasterBrandRevisionManifest failed brand safety readiness for domain '{detected_domain}' "
                        f"(blocking_violations_count={br_blocks}, brand_safety_score={br_score:.1f}, "
                        f"expected_max_delta_e={expected_max_de:.1f})."
                    ),
                    suggested_fix="Calibrate master_brand_revision via get_domain_brand_guardrail_profile() with 0 blocking violations.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_brand_guardrail_calibration",
                    message=(
                        f"Brand Safety Guardrails & Revision Patch calibrated for '{detected_domain}' "
                        f"(score={br_score:.1f}, blocking={br_blocks}, max_dE_target={expected_max_de:.1f})."
                    ),
                    details={
                        "domain": detected_domain,
                        "brand_safety_score": br_score,
                        "blocking_violations_count": br_blocks,
                        "brand_rules_count": len(br_rules),
                    },
                ))

        # Verify DCO Campaign Matrix & Compute Deduplication Calibration (PM-FEAT-053)
        dco_st = getattr(bible, "master_dco_matrix", None)
        if dco_st is not None:
            dco_prof_fn = getattr(_presets_mod, "get_domain_dco_matrix_profile", None)
            expected_dco = dco_prof_fn(bible) if callable(dco_prof_fn) else {}
            dco_cleared = bool(getattr(dco_st, "all_variants_cleared", False))
            dco_blocked = int(getattr(dco_st, "blocked_variants_count", 0) or 0)
            dco_vars = list(getattr(dco_st, "variants", None) or [])
            dco_dedup_pct = float(getattr(dco_st, "deduplicated_compute_savings_pct", 0.0) or 0.0)
            expected_platforms = {
                str(
                    getattr(
                        (p[0] if isinstance(p, (tuple, list)) and p else p),
                        "value",
                        (p[0] if isinstance(p, (tuple, list)) and p else p),
                    )
                    or ""
                ).lower()
                for p in list((expected_dco or {}).get("platforms") or [])
            }
            actual_platforms = {
                str(getattr(getattr(v, "platform", None), "value", getattr(v, "platform", "")) or "").lower()
                for v in dco_vars
            }
            plats_ok = (not expected_platforms) or bool(expected_platforms & actual_platforms)
            if not dco_cleared or dco_blocked != 0 or not dco_vars or not plats_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_dco_matrix_calibration",
                    message=(
                        f"MasterDcoCampaignMatrixManifest misaligned for domain '{detected_domain}' "
                        f"(cleared={dco_cleared}, blocked={dco_blocked}, variants={len(dco_vars)}, "
                        f"platforms={sorted(actual_platforms)})."
                    ),
                    suggested_fix="Calibrate master_dco_matrix via get_domain_dco_matrix_profile() with 0 blocked variants.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_dco_matrix_calibration",
                    message=(
                        f"DCO Campaign Matrix calibrated for '{detected_domain}' "
                        f"(variants={len(dco_vars)}, dedup_savings={dco_dedup_pct:.1f}%, cleared={dco_cleared})."
                    ),
                    details={
                        "domain": detected_domain,
                        "total_variants_count": len(dco_vars),
                        "deduplicated_compute_savings_pct": dco_dedup_pct,
                        "all_variants_cleared": dco_cleared,
                    },
                ))

        # Verify Pro Tools AAF/OMF Audio Turnover Calibration (PM-FEAT-054)
        at_st = getattr(bible, "master_audio_turnover", None)
        if at_st is not None:
            at_prof_fn = getattr(_presets_mod, "get_domain_audio_turnover_profile", None)
            expected_at = at_prof_fn(bible) if callable(at_prof_fn) else {}
            at_zero = bool(getattr(at_st, "zero_drift_verified", False))
            at_handles = int(getattr(at_st, "default_audio_handle_frames", 0) or 0)
            at_sr = int(getattr(at_st, "sample_rate_hz", 48000) or 48000)
            expected_sr = int((expected_at or {}).get("sample_rate_hz", at_sr) or at_sr)
            if not at_zero or at_handles < 120 or at_sr != expected_sr:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_audio_turnover_calibration",
                    message=(
                        f"MasterAudioTurnoverManifest misaligned for domain '{detected_domain}' "
                        f"(zero_drift={at_zero}, handles={at_handles}f, sr={at_sr}Hz vs expected {expected_sr}Hz)."
                    ),
                    suggested_fix="Calibrate master_audio_turnover via get_domain_audio_turnover_profile() with >=120f handles and zero drift.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_audio_turnover_calibration",
                    message=(
                        f"Pro Tools AAF/OMF Audio Turnover calibrated for '{detected_domain}' "
                        f"(sr={at_sr}Hz, handles=+{at_handles}f, zero_drift={at_zero})."
                    ),
                    details={
                        "domain": detected_domain,
                        "sample_rate_hz": at_sr,
                        "default_audio_handle_frames": at_handles,
                        "zero_drift_verified": at_zero,
                    },
                ))

        # Verify Camera, Grip & Electric Equipment Rental Calibration (PM-FEAT-055)
        eq_st = getattr(bible, "master_equipment_rental", None)
        if eq_st is not None:
            expected_eq = get_domain_equipment_rental_profile(bible)
            eq_vig = bool(getattr(eq_st, "all_vignette_clear", False))
            eq_mag = bool(getattr(eq_st, "all_mag_redundancy_ok", False))
            eq_spare = bool(getattr(eq_st, "all_spare_bodies_ok", False))
            eq_coi = bool(getattr(eq_st, "coi_cap_ok", False))
            eq_cost = float(getattr(eq_st, "total_rental_cost_usd", 0.0) or 0.0)
            eq_cap = float(getattr(eq_st, "aicp_section_e_cap_usd", 0.0) or 0.0)
            eq_cap_ok = (eq_cap <= 0.0) or (eq_cost <= eq_cap + 0.01)
            eq_stat = str(
                getattr(getattr(eq_st, "checkout_status", None), "value", getattr(eq_st, "checkout_status", "")) or ""
            ).lower()
            eq_lines = list(getattr(eq_st, "line_items", None) or [])
            if (
                not eq_lines
                or not eq_vig
                or not eq_mag
                or not eq_spare
                or not eq_coi
                or not eq_cap_ok
                or eq_stat != PrepCheckoutStatusEnum.CLEARED.value
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_equipment_rental_calibration",
                    message=(
                        f"MasterEquipmentRentalManifest misaligned for domain '{detected_domain}' "
                        f"(vignette={eq_vig}, mag={eq_mag}, spare={eq_spare}, coi={eq_coi}, "
                        f"cost=${eq_cost:,.2f} vs cap=${eq_cap:,.2f}, checkout_status={eq_stat})."
                    ),
                    suggested_fix="Calibrate master_equipment_rental via get_domain_equipment_rental_profile() within AICP Section E and COI limits.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_equipment_rental_calibration",
                    message=(
                        f"Camera & G&E Equipment Rental calibrated for '{detected_domain}' "
                        f"(prep_house={getattr(eq_st, 'prep_house_name', expected_eq.get('prep_house_name', ''))}, "
                        f"cost=${eq_cost:,.0f}/${eq_cap:,.0f}, checkout={eq_stat})."
                    ),
                    details={
                        "domain": detected_domain,
                        "prep_house_name": getattr(eq_st, "prep_house_name", ""),
                        "total_rental_cost_usd": eq_cost,
                        "aicp_section_e_cap_usd": eq_cap,
                        "coi_cap_ok": eq_coi,
                        "checkout_status": eq_stat,
                    },
                ))

        # Verify Casting Roster, HMU Continuity & SAG-AFTRA Residual Calibration (PM-FEAT-056)
        cast_st = getattr(bible, "master_casting_hmu", None)
        if cast_st is not None:
            expected_cast = get_domain_casting_hmu_profile(bible)
            cast_turn = bool(getattr(cast_st, "turnaround_ok", False))
            cast_c2pa = bool(getattr(cast_st, "all_c2pa_consented", False))
            cast_cost = float(getattr(cast_st, "total_casting_cost_usd", 0.0) or 0.0)
            cast_cap = float(getattr(cast_st, "aicp_section_h_cap_usd", 0.0) or 0.0)
            cast_cap_ok = (cast_cap <= 0.0) or (cast_cost <= cast_cap + 0.01)
            cast_dco_linked = int(getattr(cast_st, "dco_variants_linked", 0) or 0)
            cast_union = str(getattr(cast_st, "union_signatory", "") or "").upper()
            union_parity_ok = True
            iw_cast = getattr(bible, "master_insurance_wrap", None)
            iw_fringes_cast = list(getattr(iw_cast, "guild_fringes", None) or []) if iw_cast is not None else []
            if iw_fringes_cast:
                has_sag_fringe = any(
                    str(getattr(getattr(g, "union", None), "value", getattr(g, "union", "")) or "").upper() == "SAG_AFTRA_COMMERCIAL"
                    and bool(getattr(g, "signatory_active", True))
                    for g in iw_fringes_cast
                )
                union_parity_ok = ("SAG" in cast_union) if has_sag_fringe else ("NON_UNION" in cast_union or "NON-UNION" in cast_union)
            cast_contracts = list(getattr(cast_st, "contracts", None) or [])
            if (
                not cast_contracts
                or not cast_turn
                or not cast_c2pa
                or not cast_cap_ok
                or not union_parity_ok
                or cast_dco_linked <= 0
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_casting_hmu_calibration",
                    message=(
                        f"MasterCastingHmuManifest misaligned for domain '{detected_domain}' "
                        f"(turnaround_ok={cast_turn}, c2pa={cast_c2pa}, cost=${cast_cost:,.2f} vs cap=${cast_cap:,.2f}, "
                        f"union={cast_union}, union_parity={union_parity_ok}, dco_variants_linked={cast_dco_linked})."
                    ),
                    suggested_fix="Calibrate master_casting_hmu via get_domain_casting_hmu_profile() with union parity, C2PA consent, and AICP Section H compliance.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_casting_hmu_calibration",
                    message=(
                        f"Casting Roster, HMU & SAG-AFTRA Residuals calibrated for '{detected_domain}' "
                        f"(union={cast_union}, cost=${cast_cost:,.0f}/${cast_cap:,.0f}, dco_linked={cast_dco_linked}, "
                        f"expected_state={getattr(expected_cast.get('hmu_state'), 'value', expected_cast.get('hmu_state', ''))})."
                    ),
                    details={
                        "domain": detected_domain,
                        "union_signatory": getattr(cast_st, "union_signatory", ""),
                        "total_casting_cost_usd": cast_cost,
                        "aicp_section_h_cap_usd": cast_cap,
                        "dco_variants_linked": cast_dco_linked,
                        "turnaround_ok": cast_turn,
                        "all_c2pa_consented": cast_c2pa,
                    },
                ))

        # Verify Temporal Identity Lock & Multi-Clip Consistency QA Calibration (PM-FEAT-057)
        ti_st = getattr(bible, "master_temporal_identity", None)
        if ti_st is not None:
            expected_ti = get_domain_temporal_identity_profile(bible)
            ti_qa_st = bool(getattr(ti_st, "temporal_qa_passed", False))
            ti_sim_st = float(getattr(ti_st, "mean_identity_similarity", 0.0) or 0.0)
            ti_flick_st = float(getattr(ti_st, "max_flicker_index", 1.0) or 0.0)
            ti_res_st = float(getattr(ti_st, "estimated_retake_reserve_usd", 0.0) or 0.0)
            ti_anchors_st = list(getattr(ti_st, "anchor_budgets", None) or [])
            if not ti_anchors_st or not ti_qa_st or ti_sim_st < 0.85 or ti_flick_st > 0.25:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_temporal_identity_calibration",
                    message=(
                        f"MasterTemporalIdentityManifest misaligned for domain '{detected_domain}' "
                        f"(qa_passed={ti_qa_st}, mean_sim={ti_sim_st:.3f}, max_flicker={ti_flick_st:.3f}, "
                        f"anchors={len(ti_anchors_st)})."
                    ),
                    suggested_fix="Calibrate master_temporal_identity via get_domain_temporal_identity_profile() with mean_identity_similarity >= 0.85 and temporal_qa_passed=True.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_temporal_identity_calibration",
                    message=(
                        f"Temporal Identity Lock calibrated for '{detected_domain}' "
                        f"(mean_sim={ti_sim_st:.3f}, target>={expected_ti.get('min_cosine_sim', 0.88):.2f}, "
                        f"flicker={ti_flick_st:.3f}, reserve=${ti_res_st:,.2f})."
                    ),
                    details={
                        "domain": detected_domain,
                        "mean_identity_similarity": ti_sim_st,
                        "max_flicker_index": ti_flick_st,
                        "estimated_retake_reserve_usd": ti_res_st,
                        "temporal_qa_passed": ti_qa_st,
                    },
                ))

        # Verify Crew Payroll, Union Signatory & Walkie Comms Calibration (PM-FEAT-058)
        crew_st = getattr(bible, "master_crew_payroll_comms", None)
        if crew_st is not None:
            expected_crew = get_domain_crew_payroll_comms_profile(bible)
            crew_union_st = bool(getattr(crew_st, "union_signatory_parity_ok", False))
            crew_turn_st = bool(getattr(crew_st, "all_turnaround_ok", False))
            crew_emg_st = bool(getattr(crew_st, "emergency_channel_aligned", False))
            crew_cost_st = float(getattr(crew_st, "total_crew_payroll_usd", 0.0) or 0.0)
            crew_cap_st = float(getattr(crew_st, "aicp_section_b_cap_usd", 0.0) or 0.0)
            crew_cap_ok_st = (crew_cap_st <= 0.0) or (crew_cost_st <= crew_cap_st + 0.01)
            crew_memos_st = list(getattr(crew_st, "deal_memos", None) or [])
            if (
                not crew_memos_st
                or not crew_union_st
                or not crew_turn_st
                or not crew_emg_st
                or not crew_cap_ok_st
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_crew_payroll_calibration",
                    message=(
                        f"MasterCrewPayrollCommsManifest misaligned for domain '{detected_domain}' "
                        f"(union_parity={crew_union_st}, turnaround_ok={crew_turn_st}, emergency_aligned={crew_emg_st}, "
                        f"payroll=${crew_cost_st:,.2f} vs cap=${crew_cap_st:,.2f})."
                    ),
                    suggested_fix="Calibrate master_crew_payroll_comms via get_domain_crew_payroll_comms_profile() with union parity, turnaround, emergency comms, and AICP Section B compliance.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_crew_payroll_calibration",
                    message=(
                        f"Crew Payroll & Walkie Comms calibrated for '{detected_domain}' "
                        f"(mode={expected_crew.get('union_mode', 'union')}, headcount={len(crew_memos_st)}, "
                        f"payroll=${crew_cost_st:,.0f}/${crew_cap_st:,.0f}, turnaround_ok={crew_turn_st})."
                    ),
                    details={
                        "domain": detected_domain,
                        "headcount": len(crew_memos_st),
                        "total_crew_payroll_usd": crew_cost_st,
                        "aicp_section_b_cap_usd": crew_cap_st,
                        "union_signatory_parity_ok": crew_union_st,
                        "all_turnaround_ok": crew_turn_st,
                        "emergency_channel_aligned": crew_emg_st,
                    },
                ))

        # Verify Product Packshot Geometry Lock, OCR & PBR Look-Dev Calibration (PM-FEAT-059)
        pk_st = getattr(bible, "master_product_packshot", None)
        if pk_st is not None:
            expected_pk = get_domain_product_packshot_profile(bible)
            pk_ocr_st = bool(getattr(pk_st, "ocr_legibility_passed", False))
            pk_min_px_st = float(getattr(pk_st, "min_projected_label_px", 0.0) or 0.0)
            pk_drift_st = float(getattr(pk_st, "max_scale_drift_pct", 99.0) or 0.0)
            pk_drift_target = float(expected_pk.get("max_scale_drift_target_pct", 5.0) or 5.0)
            pk_skus_st = list(getattr(pk_st, "sku_catalog", None) or [])
            pk_shaders_st = list(getattr(pk_st, "pbr_shaders", None) or [])
            if (
                not pk_skus_st
                or not pk_shaders_st
                or not pk_ocr_st
                or pk_min_px_st < 18.0
                or pk_drift_st > pk_drift_target
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_product_packshot_calibration",
                    message=(
                        f"MasterProductPackshotManifest misaligned for domain '{detected_domain}' "
                        f"(ocr_passed={pk_ocr_st}, min_px={pk_min_px_st:.1f}px, max_drift={pk_drift_st:.2f}% "
                        f"vs target <= {pk_drift_target:.2f}%, skus={len(pk_skus_st)}, shaders={len(pk_shaders_st)})."
                    ),
                    suggested_fix="Calibrate master_product_packshot via get_domain_product_packshot_profile() with 18.0px OCR gate and domain drift ceiling.",
                ))
                score -= 1.5
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_product_packshot_calibration",
                    message=(
                        f"Product Packshot & PBR Look-Dev calibrated for '{detected_domain}' "
                        f"(skus={len(pk_skus_st)}, shaders={len(pk_shaders_st)}, min_px={pk_min_px_st:.1f}px, "
                        f"drift={pk_drift_st:.2f}% <= {pk_drift_target:.2f}%)."
                    ),
                    details={
                        "domain": detected_domain,
                        "sku_count": len(pk_skus_st),
                        "shader_count": len(pk_shaders_st),
                        "min_projected_label_px": pk_min_px_st,
                        "max_scale_drift_pct": pk_drift_st,
                        "max_scale_drift_target_pct": pk_drift_target,
                        "ocr_legibility_passed": pk_ocr_st,
                    },
                ))

        # Verify Commercial Cash-Flow Milestone, PO Encumbrance & Tax-Rebate Calibration (PM-FEAT-060)
        fin_st = getattr(bible, "master_production_finance", None)
        if fin_st is not None:
            expected_fin = get_domain_production_finance_profile(bible)
            fin_liq_st = bool(getattr(fin_st, "liquidity_positive", False))
            fin_trough_st = float(getattr(fin_st, "min_cash_trough_usd", -1.0) or 0.0)
            fin_po_st = float(getattr(fin_st, "total_po_committed_usd", 0.0) or 0.0)
            fin_aicp_st = float(getattr(fin_st, "aicp_grand_total_usd", 0.0) or 0.0)
            fin_margin_st = float(getattr(fin_st, "gross_margin_pct", 0.0) or 0.0)
            fin_margin_target = float(expected_fin.get("target_gross_margin_pct", 10.0) or 10.0)
            fin_cap_ok_st = (fin_aicp_st <= 0.0) or (fin_po_st <= fin_aicp_st + 0.01)
            fin_pos_st = list(getattr(fin_st, "po_ledger", None) or [])
            fin_ms_st = list(getattr(fin_st, "milestones", None) or [])
            if (
                not fin_pos_st
                or not fin_ms_st
                or not fin_liq_st
                or fin_trough_st < 0.0
                or not fin_cap_ok_st
                or fin_margin_st < fin_margin_target
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_production_finance_calibration",
                    message=(
                        f"MasterProductionFinanceManifest misaligned for domain '{detected_domain}' "
                        f"(liquidity_ok={fin_liq_st}, trough=${fin_trough_st:,.2f}, po=${fin_po_st:,.0f}/${fin_aicp_st:,.0f}, "
                        f"margin={fin_margin_st:.2f}% vs target >= {fin_margin_target:.2f}%)."
                    ),
                    suggested_fix="Calibrate master_production_finance via get_domain_production_finance_profile() with positive cash trough, AICP cap compliance, and margin target.",
                ))
                score -= 1.5
            else:
                fin_tax_st = getattr(fin_st, "tax_incentive", None)
                fin_jur_st = str(getattr(getattr(fin_tax_st, "jurisdiction", None), "value", getattr(fin_tax_st, "jurisdiction", "")) or "")
                fin_reb_st = float(getattr(fin_tax_st, "net_effective_rebate_usd", 0.0) or 0.0) if fin_tax_st else 0.0
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_production_finance_calibration",
                    message=(
                        f"Production Finance & Tax-Rebate calibrated for '{detected_domain}' "
                        f"(jur={fin_jur_st}, po=${fin_po_st:,.0f}/${fin_aicp_st:,.0f}, margin={fin_margin_st:.1f}%, "
                        f"trough=${fin_trough_st:,.0f}, net_rebate=${fin_reb_st:,.0f})."
                    ),
                    details={
                        "domain": detected_domain,
                        "jurisdiction": fin_jur_st,
                        "total_po_committed_usd": fin_po_st,
                        "aicp_grand_total_usd": fin_aicp_st,
                        "gross_margin_pct": fin_margin_st,
                        "min_cash_trough_usd": fin_trough_st,
                        "net_effective_rebate_usd": fin_reb_st,
                        "liquidity_positive": fin_liq_st,
                    },
                ))

        # Verify Stunt Rigging & Practical SFX Physics Domain Calibration (PM-FEAT-061)
        stunt_st = getattr(bible, "master_stunt_sfx", None)
        if stunt_st is not None:
            expected_stunt = get_domain_stunt_sfx_profile(bible)
            st_clr_st = bool(getattr(stunt_st, "all_physics_cleared", False))
            st_wll_st = _v231_float_or_fail(getattr(stunt_st, "min_wll_safety_factor", None), 0.0)
            st_haze_st = _v231_float_or_fail(getattr(stunt_st, "peak_haze_mg_m3", None), 99.0)
            st_stop_st = _v231_float_or_fail(getattr(stunt_st, "max_stopping_distance_m", None), 0.0)
            st_sync_st = _v231_float_or_fail(getattr(stunt_st, "max_sync_tolerance_ms", None), 999.0)
            st_coi_st = bool(getattr(stunt_st, "requires_stunt_coi_rider", False))
            st_expected_coi = bool(expected_stunt.get("requires_stunt_coi_rider", False))
            st_scs_st = list(getattr(stunt_st, "scene_specs", None) or [])
            st_rigs_st = list(getattr(stunt_st, "rigging_loads", None) or [])
            st_cues_st = list(getattr(stunt_st, "sfx_cues", None) or [])
            st_bad_sync_scenes_st = [
                getattr(sp, "scene_number", "?")
                for sp in st_scs_st
                if _v231_float_or_fail(getattr(sp, "sync_tolerance_ms", None), 999.0) > 20.0
            ]
            st_bad_sync_cues_st = [
                getattr(cu, "cue_id", "CUE")
                for cu in st_cues_st
                if _v231_float_or_fail(getattr(cu, "sync_tolerance_ms", None), 999.0) > 20.0
            ]
            st_notes_st = " ".join(
                [str(n) for n in list(getattr(stunt_st, "compliance_notes", None) or [])]
                + [str(getattr(sp, "notes", "") or "") for sp in st_scs_st]
                + [str(getattr(rg, "notes", "") or "") for rg in st_rigs_st]
                + [str(getattr(cu, "notes", "") or "") for cu in st_cues_st]
            )
            st_legacy_st = [
                pat.search(st_notes_st).group(0)
                for pat in FORBIDDEN_COUNCIL_MODEL_PATTERNS
                if pat.search(st_notes_st)
            ]
            if st_legacy_st:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="model_matrix_violation",
                    message=f"Legacy deprecated model string '{st_legacy_st[0]}' detected in master_stunt_sfx notes for '{detected_domain}'.",
                    suggested_fix="Purge all legacy model strings from stunt/SFX notes per 2026 Model Matrix Law.",
                ))
                score -= 3.0
            if (
                not st_scs_st
                or not st_rigs_st
                or not st_cues_st
                or not st_clr_st
                or st_wll_st < 10.0
                or st_haze_st > 5.0
                or st_sync_st > 20.0
                or bool(st_bad_sync_scenes_st)
                or bool(st_bad_sync_cues_st)
                or (st_expected_coi and not st_coi_st)
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_stunt_sfx_calibration",
                    message=(
                        f"MasterStuntSfxManifest misaligned for domain '{detected_domain}' "
                        f"(cleared={st_clr_st}, min_wll={st_wll_st:.2f}x, peak_haze={st_haze_st:.2f}mg/m3, "
                        f"max_sync={st_sync_st:.1f}ms, bad_sync_scenes={st_bad_sync_scenes_st}, "
                        f"bad_sync_cues={st_bad_sync_cues_st}, coi_rider={st_coi_st} vs expected={st_expected_coi}, rigs={len(st_rigs_st)})."
                    ),
                    suggested_fix="Calibrate master_stunt_sfx via get_domain_stunt_sfx_profile() with WLL >= 10.0x, OSHA haze <= 5.0 mg/m3, sync_tolerance <= 20.0ms, and all_physics_cleared=True.",
                ))
                score -= 1.5
            elif not st_legacy_st:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_stunt_sfx_calibration",
                    message=(
                        f"Stunt Rigging & Practical SFX Physics calibrated for '{detected_domain}' "
                        f"(rigs={len(st_rigs_st)}, min_wll={st_wll_st:.1f}x, max_stop={st_stop_st:.1f}m, "
                        f"peak_haze={st_haze_st:.2f}mg/m3, max_sync={st_sync_st:.1f}ms, coi_rider={st_coi_st})."
                    ),
                    details={
                        "domain": detected_domain,
                        "rig_count": len(st_rigs_st),
                        "min_wll_safety_factor": st_wll_st,
                        "max_stopping_distance_m": st_stop_st,
                        "peak_haze_mg_m3": st_haze_st,
                        "max_sync_tolerance_ms": st_sync_st,
                        "requires_stunt_coi_rider": st_coi_st,
                        "all_physics_cleared": st_clr_st,
                    },
                ))

        # Verify Creative Attention, Visual Saliency & ABCD Hook-Retention Calibration (PM-FEAT-062)
        attn_st = getattr(bible, "master_attention_saliency", None)
        if attn_st is not None:
            expected_attn = get_domain_attention_saliency_profile(bible)
            at_clr_st = bool(getattr(attn_st, "all_attention_cleared", False))
            at_hook_st = _v231_float_or_fail(getattr(attn_st, "hook_3s_score", None), 0.0)
            at_fix_st = _v231_float_or_fail(getattr(attn_st, "mean_brand_fixation_pct", None), 0.0)
            at_clut_st = _v231_float_or_fail(getattr(attn_st, "max_cognitive_clutter_idx", None), 100.0)
            at_sac_st = _v231_float_or_fail(getattr(attn_st, "max_saccade_jump_norm", None), 9.0)
            is_mode_b_st = getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            sac_cap_st = 0.25 if is_mode_b_st else 0.45
            at_scs_st = list(getattr(attn_st, "scene_specs", None) or [])
            at_pts_st = list(getattr(attn_st, "fixation_points", None) or [])
            at_notes_st = " ".join(
                [str(n) for n in list(getattr(attn_st, "optimization_notes", None) or [])]
                + [str(getattr(sp, "notes", "") or "") for sp in at_scs_st]
                + [str(getattr(fp, "label", "") or "") for fp in at_pts_st]
            )
            at_legacy_st = [
                pat.search(at_notes_st).group(0)
                for pat in FORBIDDEN_COUNCIL_MODEL_PATTERNS
                if pat.search(at_notes_st)
            ]
            if at_legacy_st:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.CRITICAL,
                    category="model_matrix_violation",
                    message=f"Legacy deprecated model string '{at_legacy_st[0]}' detected in master_attention_saliency notes for '{detected_domain}'.",
                    suggested_fix="Purge all legacy model strings from creative attention notes per 2026 Model Matrix Law.",
                ))
                score -= 3.0
            if (
                not at_scs_st
                or not at_pts_st
                or not at_clr_st
                or at_hook_st < 72.0
                or at_fix_st < 22.0
                or at_clut_st > 68.0
                or at_sac_st > sac_cap_st + 1e-6
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.HIGH,
                    category="domain_attention_saliency_calibration",
                    message=(
                        f"MasterAttentionSaliencyManifest misaligned for domain '{detected_domain}' "
                        f"(cleared={at_clr_st}, hook={at_hook_st:.1f}, brand_fix={at_fix_st:.1f}%, "
                        f"clutter={at_clut_st:.1f}, saccade={at_sac_st:.2f} vs cap {sac_cap_st:.2f})."
                    ),
                    suggested_fix="Calibrate master_attention_saliency via get_domain_attention_saliency_profile() with hook >= 72.0, brand fixation >= 22.0%, clutter <= 68.0, and all_attention_cleared=True.",
                ))
                score -= 1.5
            elif not at_legacy_st:
                at_plat_st = str(getattr(getattr(attn_st, "platform_benchmark", None), "value", getattr(attn_st, "platform_benchmark", "")) or "")
                at_abcd_st = float(getattr(getattr(attn_st, "abcd_scorecard", None), "composite_abcd_score", 0.0) or 0.0)
                _ = expected_attn
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_attention_saliency_calibration",
                    message=(
                        f"Creative Attention & Visual Saliency calibrated for '{detected_domain}' "
                        f"(platform={at_plat_st}, hook={at_hook_st:.1f}, brand_fix={at_fix_st:.1f}%, "
                        f"clutter={at_clut_st:.1f}, abcd={at_abcd_st:.1f})."
                    ),
                    details={
                        "domain": detected_domain,
                        "platform_benchmark": at_plat_st,
                        "hook_3s_score": at_hook_st,
                        "mean_brand_fixation_pct": at_fix_st,
                        "max_cognitive_clutter_idx": at_clut_st,
                        "max_saccade_jump_norm": at_sac_st,
                        "composite_abcd_score": at_abcd_st,
                        "all_attention_cleared": at_clr_st,
                    },
                ))

        # Verify domain cross-alignment across color/optical/reframe/QC specs
        explicit_arch = getattr(bible, "domain_archetype", None)
        if explicit_arch is not None:
            explicit_str = str(getattr(explicit_arch, "value", explicit_arch)).lower()
            if explicit_str == detected_domain:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="domain_cross_alignment",
                    message=f"Domain cross-alignment verified: explicit domain_archetype '{explicit_str}' matches strategic brief classification.",
                    details={"domain_archetype": explicit_str},
                ))

        score = max(0.0, min(25.0, round(score, 2)))
        summary = f"Strategist review completed with score {score}/25.0 (Domain: {detected_domain})."
        return PersonaReviewResult(
            persona=CouncilPersona.COUNCIL_STRATEGIST,
            score=score,
            findings=findings,
            summary=summary,
        )

    def _review_ux_designer(
        self,
        bible: Optional[MasterProductionBible],
        bundle: Optional[ProductionBundle],
        output_dir: Optional[Path] = None,
    ) -> PersonaReviewResult:
        """Evaluates viewBox geometry, SMPTE safe guides, and visual storyboard plate completeness."""
        findings: List[CouncilFinding] = []
        score = 25.0

        if bible is None or not bible.scenes:
            return PersonaReviewResult(
                persona=CouncilPersona.COUNCIL_UX_DESIGNER,
                score=0.0,
                findings=[],
                summary="UX Designer review failed: no scenes."
            )

        for scene in bible.scenes:
            svg = ""
            kf = getattr(scene, "keyframe_spec", None)
            if kf and hasattr(kf, "svg_markup") and kf.svg_markup:
                svg = kf.svg_markup or ""
            elif bundle and bundle.visual_plates:
                svg = bundle.visual_plates.get(f"scene_{scene.scene_index}", "")

            if svg:
                # If svg is a path to an SVG file, load the content
                if svg.endswith(".svg") or (len(svg) < 500 and Path(svg).is_file()):
                    try:
                        p = Path(svg)
                        if p.is_file():
                            svg = p.read_text(encoding="utf-8")
                    except Exception:
                        pass

                # Check viewBox attribute
                if not re.search(r'viewBox=["\']\s*0\s+0\s+\d+(\.\d+)?\s+\d+(\.\d+)?\s*["\']', svg):
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="viewbox_geometry",
                        message=f"Scene {scene.scene_index} SVG keyframe lacks standard valid viewBox attribute.",
                        suggested_fix="Render SVG keyframe with standard viewBox='0 0 1920 1080'."
                    ))
                    score -= 2.0

                # Check safe guides
                has_action_safe = "safe-guide-action" in svg or 'stroke-dasharray="8 6"' in svg or 'stroke-dasharray="6,6"' in svg
                has_title_safe = "safe-guide-title" in svg or 'stroke-dasharray="4 4"' in svg or 'stroke-dasharray="3,3"' in svg
                if not (has_action_safe and has_title_safe):
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="safe_guides",
                        message=f"Scene {scene.scene_index} SVG keyframe missing SMPTE action-safe or title-safe guide rects.",
                        suggested_fix="Enable show_safe_guides=True when rendering keyframe SVGs."
                    ))
                    score -= 1.5

        # Verify compiled storyboard HTML transport controls if present (or compile in temp dir for raw bible audits)
        html_path = (
            Path(bundle.storyboard_html_path)
            if (bundle and bundle.storyboard_html_path)
            else (Path(output_dir) / "storyboard_preview.html" if output_dir else None)
        )
        html_content: Optional[str] = None
        if html_path and html_path.is_file():
            try:
                html_content = html_path.read_text(encoding="utf-8")
            except Exception:
                html_content = None
        else:
            try:
                with tempfile.TemporaryDirectory() as tmp_compile_dir:
                    compile_target = bundle.model_copy(deep=True) if bundle is not None else bible
                    compiled_path = compile_storyboard_html(compile_target, output_dir=tmp_compile_dir)
                    if compiled_path and Path(compiled_path).is_file():
                        html_content = Path(compiled_path).read_text(encoding="utf-8")
            except Exception:
                html_content = None

        if html_content:
            try:
                if 'id="btn-play-animatic"' not in html_content or 'id="smpte-timecode"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.MEDIUM,
                        category="animatic_transport",
                        message="Compiled storyboard preview HTML lacks interactive play transport or SMPTE timecode display.",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-play-animatic and #smpte-timecode controls."
                    ))
                    score -= 2.0
                if 'id="btn-loop-animatic"' not in html_content or "jumpToBeat(" not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_transport",
                        message="Compiled storyboard preview HTML lacks continuous loop playback toggle button (#btn-loop-animatic) or jumpToBeat controls.",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-loop-animatic and jumpToBeat handlers."
                    ))
                    score -= 1.0
                if 'role="tablist"' not in html_content or "cinema-toast" not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_accessibility",
                        message="Compiled storyboard preview HTML lacks accessible tablist semantics or non-blocking cinema-toast container.",
                        suggested_fix="Ensure compile_storyboard_html generates role='tablist' and #cinema-toast elements."
                    ))
                    score -= 1.0
                if 'id="btn-viewfinder-animatic"' not in html_content and 'id="animatic-viewfinder-overlay"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_viewfinder",
                        message="Compiled storyboard preview HTML lacks optical viewfinder overlay or safe guide toggle (#btn-viewfinder-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-viewfinder-animatic and #animatic-viewfinder-overlay controls."
                    ))
                    score -= 1.0
                if 'id="btn-vp-stage-animatic"' not in html_content and 'id="animatic-vp-stage-modal"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_virtual_production",
                        message="Compiled storyboard preview HTML lacks virtual production stage modal (#animatic-vp-stage-modal).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-vp-stage-animatic and #animatic-vp-stage-modal controls."
                    ))
                    score -= 1.0
                if 'id="btn-moco-animatic"' not in html_content and 'id="animatic-moco-hud"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_moco_hud",
                        message="Compiled storyboard preview HTML lacks interactive MoCo kinematics HUD (#animatic-moco-hud / #btn-moco-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-moco-animatic and #animatic-moco-hud controls."
                    ))
                    score -= 1.0
                if 'id="btn-gaffer-animatic"' not in html_content and 'id="animatic-gaffer-hud"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_gaffer_hud",
                        message="Compiled storyboard preview HTML lacks interactive studio gaffer HUD (#animatic-gaffer-hud / #btn-gaffer-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-gaffer-animatic and #animatic-gaffer-hud controls."
                    ))
                    score -= 1.0

                if 'id="btn-dof-animatic"' not in html_content and 'id="animatic-dof-hud"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_dof_hud",
                        message="Compiled storyboard preview HTML lacks interactive optical DoF HUD (#animatic-dof-hud / #btn-dof-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-dof-animatic and #animatic-dof-hud controls."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_dof_hud",
                        message="Optical Depth-of-Field (DoF) interactive HUD verified in dark-room animatic (#btn-dof-animatic / #animatic-dof-hud [F]).",
                    ))

                if 'id="btn-dit-lut-animatic"' not in html_content and 'id="animatic-dit-lut-hud"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_dit_lut_hud",
                        message="Compiled storyboard preview HTML lacks interactive DIT 3D LUT HUD (#animatic-dit-lut-hud / #btn-dit-lut-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-dit-lut-animatic and #animatic-dit-lut-hud controls."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_dit_lut_hud",
                        message="DIT 3D LUT Color Science & Film Emulation Suite HUD verified in dark-room animatic (#btn-dit-lut-animatic / #animatic-dit-lut-hud [L]).",
                    ))

                if 'id="btn-spatial-animatic"' not in html_content and 'id="animatic-spatial-hud"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_spatial_audio_hud",
                        message="Compiled storyboard preview HTML lacks interactive spatial audio HUD (#animatic-spatial-hud / #btn-spatial-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-spatial-animatic and #animatic-spatial-hud controls."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_spatial_audio_hud",
                        message="Spatial Audio & 7.1.4 Binaural Soundfield HUD verified in dark-room animatic (#btn-spatial-animatic / #animatic-spatial-hud [S]).",
                    ))

                if 'id="btn-vfx-animatic"' not in html_content and 'id="animatic-vfx-hud"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_vfx_hud",
                        message="Compiled storyboard preview HTML lacks interactive multi-pass VFX compositing HUD (#animatic-vfx-hud / #btn-vfx-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-vfx-animatic and #animatic-vfx-hud controls."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_vfx_hud",
                        message="Advanced Multi-Pass VFX Compositing Manifest HUD verified in dark-room animatic (#btn-vfx-animatic / #animatic-vfx-hud [X]).",
                    ))

                if 'id="btn-hdr-animatic"' not in html_content and 'id="animatic-hdr-hud"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_hdr_hud",
                        message="Compiled storyboard preview HTML lacks interactive HDR Broadcast Color Volume HUD (#animatic-hdr-hud / #btn-hdr-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-hdr-animatic, #animatic-hdr-hud, and #hdr-waveform-canvas."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_hdr_hud",
                        message="HDR Broadcast Color Volume & Waveform Monitor HUD verified in dark-room animatic (#btn-hdr-animatic / #animatic-hdr-hud [H]).",
                    ))

                if 'id="btn-stripboard-animatic"' not in html_content and 'id="animatic-stripboard-hud"' not in html_content:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_stripboard_hud",
                        message="Compiled storyboard preview HTML lacks interactive 1st AD Stripboard Production Scheduler HUD (#animatic-stripboard-hud / #btn-stripboard-animatic).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-stripboard-animatic, #animatic-stripboard-hud, and #dood-talent-table."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_stripboard_hud",
                        message="1st AD Script Breakdown & Stripboard Production Console HUD verified in dark-room animatic (#btn-stripboard-animatic / #animatic-stripboard-hud [B]).",
                    ))

                if ('id="btn-film-animatic"' not in html_content and 'id="animatic-film-hud"' not in html_content) or (
                    'id="btn-download-film-dctl"' not in html_content or 'id="btn-download-film-ale"' not in html_content
                ):
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_film_hud",
                        message="Compiled storyboard preview HTML lacks interactive Film Stock Emulation HUD (#animatic-film-hud, #btn-film-animatic, #btn-download-film-dctl, #btn-download-film-ale).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-film-animatic, #animatic-film-hud, #btn-download-film-dctl, and #btn-download-film-ale."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_film_hud",
                        message="Physical Film Stock Emulation HUD verified in dark-room animatic (#btn-film-animatic / #animatic-film-hud [E], DCTL & ALE downloads).",
                    ))

                if ('id="btn-slate-animatic"' not in html_content and 'id="animatic-slate-hud"' not in html_content) or (
                    'id="btn-download-mhl-xml"' not in html_content or 'id="btn-download-sound-ale"' not in html_content or 'id="btn-download-slate-csv"' not in html_content
                ):
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_slate_hud",
                        message="Compiled storyboard preview HTML lacks interactive Digital Clapper Slate HUD (#animatic-slate-hud, #btn-slate-animatic, #btn-download-mhl-xml, #btn-download-sound-ale, #btn-download-slate-csv).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-slate-animatic, #animatic-slate-hud, #btn-download-mhl-xml, #btn-download-sound-ale, and #btn-download-slate-csv."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_slate_hud",
                        message="SMPTE 12M Digital Clapper Slate HUD verified in dark-room animatic (#btn-slate-animatic / #animatic-slate-hud [T], ASC-MHL, Sound ALE & Slate CSV downloads).",
                    ))

                if ('id="btn-drone-animatic"' not in html_content and 'id="animatic-drone-hud"' not in html_content) or (
                    'id="btn-download-drone-kml"' not in html_content or 'id="btn-download-drone-gpx"' not in html_content or 'id="btn-download-drone-csv"' not in html_content
                ):
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_drone_hud",
                        message="Compiled storyboard preview HTML lacks interactive Drone Flight Path HUD (#animatic-drone-hud, #btn-drone-animatic, #btn-download-drone-kml, #btn-download-drone-gpx, #btn-download-drone-csv).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-drone-animatic, #animatic-drone-hud, #btn-download-drone-kml, #btn-download-drone-gpx, and #btn-download-drone-csv."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_drone_hud",
                        message="Aerial Drone Flight Path HUD verified in dark-room animatic (#btn-drone-animatic / #animatic-drone-hud [D], KML, GPX & CSV downloads).",
                    ))

                if ('id="btn-aicp-animatic"' not in html_content and 'id="animatic-aicp-hud"' not in html_content) or (
                    'id="btn-download-aicp-csv"' not in html_content or 'id="btn-download-aicp-json"' not in html_content or 'id="btn-download-aicp-md"' not in html_content
                ):
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.LOW,
                        category="animatic_aicp_hud",
                        message="Compiled storyboard preview HTML lacks interactive AICP Commercial Production Bid HUD (#animatic-aicp-hud, #btn-aicp-animatic, #btn-download-aicp-csv, #btn-download-aicp-json, #btn-download-aicp-md).",
                        suggested_fix="Ensure compile_storyboard_html generates #btn-aicp-animatic, #animatic-aicp-hud, #btn-download-aicp-csv, #btn-download-aicp-json, and #btn-download-aicp-md."
                    ))
                    score -= 1.0
                else:
                    findings.append(CouncilFinding(
                        severity=CouncilFindingSeverity.INFO,
                        category="animatic_aicp_hud",
                        message="AICP Commercial Production Bid HUD verified in dark-room animatic (#btn-aicp-animatic / #animatic-aicp-hud [A], CSV, JSON & Markdown downloads).",
                    ))

                # Full compiled animatic controls & keybinding governance checks
                is_full_animatic_html = (
                    "addEventListener('keydown'" in html_content
                    or 'addEventListener("keydown"' in html_content
                    or "OMNI MOVIE DIRECTOR" in html_content
                )

                if is_full_animatic_html:
                    if 'id="btn-toggle-mixer"' not in html_content or 'id="animatic-audio-mixer"' not in html_content:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_audio_mixer",
                            message="Compiled storyboard preview HTML lacks interactive Audio Mixing Console (#btn-toggle-mixer / #animatic-audio-mixer).",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-toggle-mixer and #animatic-audio-mixer.",
                        ))
                        score -= 0.5
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_audio_mixer",
                            message="Interactive Audio Mixing Console verified (#btn-toggle-mixer / #animatic-audio-mixer [M]).",
                        ))

                    if 'id="btn-cc-animatic"' not in html_content or 'id="animatic-cc-hud"' not in html_content:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_cc_hud",
                            message="Compiled storyboard preview HTML lacks Closed Captions HUD (#btn-cc-animatic / #animatic-cc-hud).",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-cc-animatic and #animatic-cc-hud.",
                        ))
                        score -= 0.5
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_cc_hud",
                            message="Closed Captions HUD verified (#btn-cc-animatic / #animatic-cc-hud [C]).",
                        ))

                    if 'id="btn-export-bible"' not in html_content:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_export_bible",
                            message="Compiled storyboard preview HTML lacks Export Production Bible button (#btn-export-bible).",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-export-bible.",
                        ))
                        score -= 0.5
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_export_bible",
                            message="Export Production Bible JSON control verified (#btn-export-bible).",
                        ))

                    # PM-FEAT-021 Reframe HUD check
                    if 'id="btn-reframe-animatic"' not in html_content and 'id="animatic-reframe-hud"' not in html_content:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_reframe_hud",
                            message="Compiled storyboard preview HTML lacks Multi-Aspect Social Reframe HUD (#btn-reframe-animatic / #animatic-reframe-hud).",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-reframe-animatic and #animatic-reframe-hud [R].",
                        ))
                        score -= 0.5
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_reframe_hud",
                            message="Multi-Aspect Social Reframe HUD verified (#btn-reframe-animatic / #animatic-reframe-hud [R]).",
                        ))

                    # PM-FEAT-022 Broadcast QC HUD check
                    if 'id="btn-qc-animatic"' not in html_content and 'id="animatic-qc-hud"' not in html_content:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_qc_hud",
                            message="Compiled storyboard preview HTML lacks Broadcast Technical QC HUD (#btn-qc-animatic / #animatic-qc-hud).",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-qc-animatic and #animatic-qc-hud [Q].",
                        ))
                        score -= 0.5
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_qc_hud",
                            message="Broadcast Technical QC & Clearance HUD verified (#btn-qc-animatic / #animatic-qc-hud [Q]).",
                        ))

                    # PM-FEAT-023 180-Degree Blocking & Continuity HUD check
                    missing_blocking_ids = [
                        el_id
                        for el_id in ("animatic-blocking-hud", "btn-blocking-animatic", "blocking-floorplan-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_blocking_ids:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_blocking_hud",
                            message=f"Compiled storyboard preview HTML lacks 180-Degree Blocking HUD element(s): {', '.join('#' + i for i in missing_blocking_ids)}.",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-blocking-animatic, #animatic-blocking-hud, and #blocking-floorplan-svg [W].",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_blocking_hud",
                            message="180-Degree Blocking & Continuity Floorplan HUD verified (#btn-blocking-animatic / #animatic-blocking-hud / #blocking-floorplan-svg [W]).",
                        ))

                    # PM-FEAT-024 Client Review & Frame Pin Annotation HUD check
                    missing_review_ids = [
                        el_id
                        for el_id in ("animatic-review-hud", "btn-review-animatic", "review-pin-stage")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_review_ids:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_review_hud",
                            message=f"Compiled storyboard preview HTML lacks Client Review & Frame Pin HUD element(s): {', '.join('#' + i for i in missing_review_ids)}.",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-review-animatic, #animatic-review-hud, and #review-pin-stage [N].",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_review_hud",
                            message="Client Review & Frame Pin Annotation HUD verified (#btn-review-animatic / #animatic-review-hud / #review-pin-stage [N]).",
                        ))

                    # PM-FEAT-025 C2PA Content Credentials & Provenance HUD check
                    missing_c2pa_ids = [
                        el_id
                        for el_id in ("animatic-c2pa-hud", "btn-c2pa-animatic", "c2pa-lineage-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_c2pa_ids:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_c2pa_hud",
                            message=f"Compiled storyboard preview HTML lacks C2PA Content Credentials HUD element(s): {', '.join('#' + i for i in missing_c2pa_ids)}.",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-c2pa-animatic, #animatic-c2pa-hud, and #c2pa-lineage-svg [Y].",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_c2pa_hud",
                            message="C2PA Content Credentials & Provenance Lineage HUD verified (#btn-c2pa-animatic / #animatic-c2pa-hud / #c2pa-lineage-svg [Y]).",
                        ))

                    # PM-FEAT-026 On-Set Safety Risk & Exclusion Perimeter HUD check
                    missing_safety_ids = [
                        el_id
                        for el_id in ("animatic-safety-hud", "btn-safety-animatic", "safety-perimeter-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_safety_ids:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_safety_hud",
                            message=f"Compiled storyboard preview HTML lacks On-Set Safety JSA HUD element(s): {', '.join('#' + i for i in missing_safety_ids)}.",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-safety-animatic, #animatic-safety-hud, and #safety-perimeter-svg [Z].",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_safety_hud",
                            message="On-Set Safety Risk & Exclusion Perimeter HUD verified (#btn-safety-animatic / #animatic-safety-hud / #safety-perimeter-svg [Z]).",
                        ))

                    # PM-FEAT-027 Multi-Territory Localization & ADR Dubbing HUD check
                    missing_loc_ids = [
                        el_id
                        for el_id in ("animatic-localization-hud", "btn-localization-animatic", "localization-lipsync-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_loc_ids:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_localization_hud",
                            message=f"Compiled storyboard preview HTML lacks Localization & ADR HUD element(s): {', '.join('#' + i for i in missing_loc_ids)}.",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-localization-animatic, #animatic-localization-hud, and #localization-lipsync-svg [I].",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_localization_hud",
                            message="Localization & ADR Dubbing HUD verified (#btn-localization-animatic / #animatic-localization-hud / #localization-lipsync-svg [I]).",
                        ))

                    # PM-FEAT-028 Editorial J-Cut/L-Cut Spotting & Beat-Grid HUD check
                    missing_spot_ids = [
                        el_id
                        for el_id in ("animatic-spotting-hud", "btn-spotting-animatic", "spotting-timeline-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_spot_ids:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_spotting_hud",
                            message=f"Compiled storyboard preview HTML lacks Editorial Spotting & Beat-Grid HUD element(s): {', '.join('#' + i for i in missing_spot_ids)}.",
                            suggested_fix="Ensure compile_storyboard_html renders #btn-spotting-animatic, #animatic-spotting-hud, and #spotting-timeline-svg [J].",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_spotting_hud",
                            message="Editorial Spotting & Beat-Grid HUD verified (#btn-spotting-animatic / #animatic-spotting-hud / #spotting-timeline-svg [J]).",
                        ))

                    # PM-FEAT-029 S3D & Spatial Video HUD check
                    missing_s3d_ids = [
                        el_id
                        for el_id in ("modal-s3d-stereography", "btn-s3d-animatic")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_s3d_ids or "]" not in html_content:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_s3d_hud",
                            message=f"Compiled storyboard HTML lacks S3D/Spatial Video HUD element(s): {', '.join('#' + i for i in missing_s3d_ids)} or hotkey ']'.",
                            suggested_fix="Ensure compile_storyboard_html renders #modal-s3d-stereography, #btn-s3d-animatic, and hotkey ']'.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_s3d_hud",
                            message="S3D & Spatial Video HUD verified (#btn-s3d-animatic / #modal-s3d-stereography / hotkey ']').",
                        ))

                    # PM-FEAT-030 Accessibility AD HUD check
                    missing_ad_ids = [
                        el_id
                        for el_id in ("modal-accessibility-ad", "btn-ad-animatic", "ad-scrubber-ribbon")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_ad_ids or "[" not in html_content:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_accessibility_ad_hud",
                            message=f"Compiled storyboard HTML lacks Accessibility AD HUD element(s): {', '.join('#' + i for i in missing_ad_ids)} or hotkey '['.",
                            suggested_fix="Ensure compile_storyboard_html renders #modal-accessibility-ad, #btn-ad-animatic, #ad-scrubber-ribbon, and hotkey '['.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_accessibility_ad_hud",
                            message="Accessibility AD HUD verified (#btn-ad-animatic / #modal-accessibility-ad / #ad-scrubber-ribbon / hotkey '[').",
                        ))

                    # v2.16.0 Unified HUD Command Palette [/] check
                    missing_palette_ids = [
                        el_id
                        for el_id in ("modal-hud-command-palette", "btn-command-palette-animatic")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_palette_ids or "/" not in html_content:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_command_palette_hud",
                            message=f"Compiled storyboard HTML lacks Unified HUD Command Palette element(s): {', '.join('#' + i for i in missing_palette_ids)} or hotkey '/'.",
                            suggested_fix="Ensure compile_storyboard_html renders #modal-hud-command-palette, #btn-command-palette-animatic, and hotkey '/'.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_command_palette_hud",
                            message="Unified HUD Command Palette verified (#btn-command-palette-animatic / #modal-hud-command-palette / hotkey '/').",
                        ))

                    # PM-FEAT-031 Art & Wardrobe Continuity Locker [\] HUD check
                    missing_art_ids = [
                        el_id
                        for el_id in ("modal-art-wardrobe-continuity", "btn-art-dept-animatic")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_art_ids:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_art_wardrobe_hud",
                            message=f"Compiled storyboard HTML lacks Art & Wardrobe Continuity Locker HUD element(s): {', '.join('#' + i for i in missing_art_ids)}.",
                            suggested_fix="Ensure compile_storyboard_html renders #modal-art-wardrobe-continuity and #btn-art-dept-animatic [\\].",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_art_wardrobe_hud",
                            message="Art & Wardrobe Continuity Locker HUD verified (#btn-art-dept-animatic / #modal-art-wardrobe-continuity / hotkey '\\').",
                        ))

                    # PM-FEAT-032 Render Economics & Take-Variant Inspector [;] HUD check
                    missing_econ_ids = [
                        el_id
                        for el_id in ("modal-render-economics", "btn-economics-animatic")
                        if f'id="{el_id}"' not in html_content
                    ]
                    if missing_econ_ids:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_render_economics_hud",
                            message=f"Compiled storyboard HTML lacks Compute Economics & Take-Variant HUD element(s): {', '.join('#' + i for i in missing_econ_ids)}.",
                            suggested_fix="Ensure compile_storyboard_html renders #modal-render-economics and #btn-economics-animatic [;].",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_render_economics_hud",
                            message="Compute Economics & Take-Variant Inspector HUD verified (#btn-economics-animatic / #modal-render-economics / hotkey ';').",
                        ))

                    # PM-FEAT-033 Motion Graphics, Supers & End-Card Studio [=] HUD & Command Palette [/] check
                    missing_mgs_ids = [
                        el_id
                        for el_id in ("modal-motion-graphics-studio", "btn-motion-gfx-animatic")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_mgs_palette = ("motiongfx" in html_content and "toggleMotionGfxHUD" in html_content)
                    if missing_mgs_ids or not has_mgs_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_motion_graphics_hud",
                            message=(
                                f"Compiled storyboard HTML lacks Motion Graphics Studio HUD element(s): "
                                f"{', '.join('#' + i for i in missing_mgs_ids) or 'Command Palette / entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #modal-motion-graphics-studio, #btn-motion-gfx-animatic [=], and Command Palette [/] entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_motion_graphics_hud",
                            message="Motion Graphics, Supers & End-Card Studio HUD verified (#btn-motion-gfx-animatic / #modal-motion-graphics-studio / Command Palette '/' / hotkey '=').",
                        ))

                    # PM-FEAT-034 OpenTimelineIO (.otio) & Cross-Dept Coherence Matrix ['] HUD & Command Palette [/] check
                    missing_otio_ids = [
                        el_id
                        for el_id in ("modal-otio-coherence", "btn-otio-coherence-animatic")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_otio_palette = ("otiocoherence" in html_content and "toggleOtioCoherenceHUD" in html_content)
                    if missing_otio_ids or not has_otio_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_otio_coherence_hud",
                            message=(
                                f"Compiled storyboard HTML lacks OpenTimelineIO Coherence HUD element(s): "
                                f"{', '.join('#' + i for i in missing_otio_ids) or 'Command Palette / entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #modal-otio-coherence, #btn-otio-coherence-animatic ['], and Command Palette [/] entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_otio_coherence_hud",
                            message="OpenTimelineIO (.otio) & Cross-Dept Coherence Matrix HUD verified (#btn-otio-coherence-animatic / #modal-otio-coherence / Command Palette '/' / hotkey ''').",
                        ))

                    # PM-FEAT-035 Live-Render Jobs, Take A/B/C QA & Mode B Frame-Anchor [`] HUD & Command Palette [/] check
                    missing_rj_ids = [
                        el_id
                        for el_id in ("modal-render-jobs", "btn-render-jobs-animatic", "render-anchor-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_rj_palette = ("renderjobs" in html_content and "toggleRenderJobsHUD" in html_content)
                    if missing_rj_ids or not has_rj_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_render_jobs_hud",
                            message=(
                                f"Compiled storyboard HTML lacks Live-Render Jobs HUD element(s): "
                                f"{', '.join('#' + i for i in missing_rj_ids) or 'Command Palette / entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #modal-render-jobs, #btn-render-jobs-animatic [`], #render-anchor-svg, and Command Palette 'renderjobs' entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_render_jobs_hud",
                            message="Live-Render Jobs & Frame-Anchor HUD verified (#btn-render-jobs-animatic / #modal-render-jobs / #render-anchor-svg / Command Palette 'renderjobs').",
                        ))

                    # PM-FEAT-036 Director's Pitch Treatment & Lookbook [-] HUD & Command Palette [/] check
                    missing_pt_ids = [
                        el_id
                        for el_id in ("modal-pitch-treatment", "btn-treatment-animatic")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_pt_palette = (
                        "treatment" in html_content
                        and "togglePitchTreatmentHUD" in html_content
                        and "safeguides" in html_content
                    )
                    if missing_pt_ids or not has_pt_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_pitch_treatment_hud",
                            message=(
                                f"Compiled storyboard HTML lacks Director's Pitch Treatment HUD element(s): "
                                f"{', '.join('#' + i for i in missing_pt_ids) or 'Command Palette (treatment/safeguides) entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #modal-pitch-treatment, #btn-treatment-animatic [-], and Command Palette 'treatment' & 'safeguides' entries.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_pitch_treatment_hud",
                            message="Director's Pitch Treatment & Lookbook HUD verified (#btn-treatment-animatic / #modal-pitch-treatment / Command Palette 'treatment' & 'safeguides').",
                        ))

                    # PM-FEAT-037 SMPTE IMF & DCI Theatrical DCP HUD [}] & Command Palette [/] check
                    missing_imf_ids = [
                        el_id
                        for el_id in ("imfDcpModal", "btn-imf-dcp")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_imf_palette = ("'imfdcp'" in html_content or '"imfdcp"' in html_content) and "toggleImfDcpHUD" in html_content
                    if missing_imf_ids or not has_imf_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_imf_dcp_hud",
                            message=(
                                f"Compiled storyboard HTML lacks IMF/DCP HUD element(s): "
                                f"{', '.join('#' + i for i in missing_imf_ids) or 'Command Palette imfdcp entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #imfDcpModal, #btn-imf-dcp [}], and Command Palette 'imfdcp' entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_imf_dcp_hud",
                            message="IMF Package & Theatrical DCP HUD verified (#btn-imf-dcp / #imfDcpModal / Command Palette 'imfdcp').",
                        ))

                    # PM-FEAT-038 Voice Casting, Viseme Lip-Sync & Sidechain Ducking HUD [{] & Command Palette [/] check
                    missing_vd_ids = [
                        el_id
                        for el_id in ("voiceDuckingModal", "btn-voice-ducking", "v219-ducking-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_vd_palette = ("'voiceducking'" in html_content or '"voiceducking"' in html_content) and "toggleVoiceDuckingHUD" in html_content
                    if missing_vd_ids or not has_vd_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_voice_ducking_hud",
                            message=(
                                f"Compiled storyboard HTML lacks Voice Casting & Ducking HUD element(s): "
                                f"{', '.join('#' + i for i in missing_vd_ids) or 'Command Palette voiceducking entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #voiceDuckingModal, #btn-voice-ducking [{], #v219-ducking-svg, and Command Palette 'voiceducking' entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_voice_ducking_hud",
                            message="Voice Casting & Sidechain Ducking HUD verified (#btn-voice-ducking / #voiceDuckingModal / #v219-ducking-svg / Command Palette 'voiceducking').",
                        ))

                    # PM-FEAT-039 Colorist Scopes, CIEDE2000 & A/B Wipe HUD [+] & Command Palette [/] check
                    missing_cs_ids = [
                        el_id
                        for el_id in ("colorScopesModal", "btn-color-scopes", "v220-scopes-svg", "v220-ab-wipe-stage")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_cs_palette = ("'colorscopes'" in html_content or '"colorscopes"' in html_content) and "toggleColorScopesHUD" in html_content
                    if missing_cs_ids or not has_cs_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_color_scopes_hud",
                            message=(
                                f"Compiled storyboard HTML lacks Colorist Scopes HUD element(s): "
                                f"{', '.join('#' + i for i in missing_cs_ids) or 'Command Palette colorscopes entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #colorScopesModal, #btn-color-scopes [+], #v220-scopes-svg, #v220-ab-wipe-stage, and Command Palette 'colorscopes' entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_color_scopes_hud",
                            message="Colorist Scopes & A/B Wipe HUD verified (#btn-color-scopes / #colorScopesModal / #v220-scopes-svg / #v220-ab-wipe-stage / Command Palette 'colorscopes').",
                        ))

                    # PM-FEAT-040 RFC 8493 Archive Vault & Agency Handoff HUD [:] & Command Palette [/] check
                    missing_av_ids = [
                        el_id
                        for el_id in ("archiveVaultModal", "btn-archive-vault", "v220-vault-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_av_palette = ("'archivevault'" in html_content or '"archivevault"' in html_content) and "toggleArchiveVaultHUD" in html_content
                    if missing_av_ids or not has_av_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_archive_vault_hud",
                            message=(
                                f"Compiled storyboard HTML lacks Archive Vault HUD element(s): "
                                f"{', '.join('#' + i for i in missing_av_ids) or 'Command Palette archivevault entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #archiveVaultModal, #btn-archive-vault [:], #v220-vault-svg, and Command Palette 'archivevault' entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_archive_vault_hud",
                            message="RFC 8493 Archive Vault HUD verified (#btn-archive-vault / #archiveVaultModal / #v220-vault-svg / Command Palette 'archivevault').",
                        ))

                    # PM-FEAT-041 Location Scout, Solar Ephemeris & Power/Permit HUD [@] & Command Palette [/] check
                    missing_ls_ids = [
                        el_id
                        for el_id in ("locationScoutModal", "btn-location-scout", "v221-solar-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_ls_palette = ("'locationscout'" in html_content or '"locationscout"' in html_content) and "toggleLocationScoutHUD" in html_content
                    if missing_ls_ids or not has_ls_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_location_scout_hud",
                            message=(
                                f"Compiled storyboard HTML lacks Location Scout HUD element(s): "
                                f"{', '.join('#' + i for i in missing_ls_ids) or 'Command Palette locationscout entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #locationScoutModal, #btn-location-scout [@], #v221-solar-svg, and Command Palette 'locationscout' entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_location_scout_hud",
                            message="Location Scout & Solar Ephemeris HUD verified (#btn-location-scout / #locationScoutModal / #v221-solar-svg / Command Palette 'locationscout').",
                        ))

                    # PM-FEAT-042 ASWF OpenUSD (.usda) 3D Stage & Collision Gate HUD [~] & Command Palette [/] check
                    missing_usd_ids = [
                        el_id
                        for el_id in ("usdStageModal", "btn-usd-stage", "v221-usd-stage-svg")
                        if f'id="{el_id}"' not in html_content
                    ]
                    has_usd_palette = ("'usdstage'" in html_content or '"usdstage"' in html_content) and "toggleUsdStageHUD" in html_content
                    if missing_usd_ids or not has_usd_palette:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_usd_stage_hud",
                            message=(
                                f"Compiled storyboard HTML lacks OpenUSD Stage HUD element(s): "
                                f"{', '.join('#' + i for i in missing_usd_ids) or 'Command Palette usdstage entry'}."
                            ),
                            suggested_fix="Ensure compile_storyboard_html renders #usdStageModal, #btn-usd-stage [~], #v221-usd-stage-svg, and Command Palette 'usdstage' entry.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_usd_stage_hud",
                            message="ASWF OpenUSD 3D Stage & Collision Gate HUD verified (#btn-usd-stage / #usdStageModal / #v221-usd-stage-svg / Command Palette 'usdstage').",
                        ))

                    # PM-FEAT-043 VFX Matchmove & Brown-Conrady ST-Map HUD [#] check
                    has_mm_hud = (
                        'id="v222MatchmoveModal"' in html_content
                        and 'id="v222MatchmoveBtn"' in html_content
                        and 'id="v222-matchmove-svg"' in html_content
                        and "id: 'matchmove'" in html_content
                    )
                    if not has_mm_hud:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_vfx_matchmove_hud",
                            message="Compiled storyboard HTML lacks complete VFX Matchmove & ST-Map HUD controls (#v222MatchmoveModal, #v222MatchmoveBtn, #v222-matchmove-svg, Command Palette 'matchmove').",
                            suggested_fix="Ensure compile_storyboard_html renders #v222MatchmoveModal, #v222MatchmoveBtn [#], #v222-matchmove-svg, and Command Palette 'matchmove'.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_vfx_matchmove_hud",
                            message="VFX Matchmove & Brown-Conrady ST-Map HUD verified (#v222MatchmoveBtn / #v222MatchmoveModal / #v222-matchmove-svg / Command Palette 'matchmove').",
                        ))

                    # PM-FEAT-044 Prompt A/B & Attention-Budget Coherence HUD [%] check
                    has_ab_hud = (
                        'id="v222PromptABModal"' in html_content
                        and 'id="v222PromptABBtn"' in html_content
                        and 'id="v222-prompt-ab-svg"' in html_content
                        and "id: 'promptab'" in html_content
                    )
                    if not has_ab_hud:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_prompt_ab_hud",
                            message="Compiled storyboard HTML lacks complete Prompt A/B & Attention-Budget HUD controls (#v222PromptABModal, #v222PromptABBtn, #v222-prompt-ab-svg, Command Palette 'promptab').",
                            suggested_fix="Ensure compile_storyboard_html renders #v222PromptABModal, #v222PromptABBtn [%], #v222-prompt-ab-svg, and Command Palette 'promptab'.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_prompt_ab_hud",
                            message="Prompt A/B & Attention-Budget Coherence HUD verified (#v222PromptABBtn / #v222PromptABModal / #v222-prompt-ab-svg / Command Palette 'promptab').",
                        ))

                    # PM-FEAT-045 Script Supervisor, Lined Script & C2C Dailies Ledger HUD [^] check
                    has_ss_hud = (
                        'id="v223ScriptSupervisorModal"' in html_content
                        and 'id="btn-v223-script-supervisor"' in html_content
                        and 'id="v223-script-supervisor-svg"' in html_content
                        and "id: 'scriptsupervisor'" in html_content
                    )
                    if not has_ss_hud:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_script_supervisor_hud",
                            message="Compiled storyboard HTML lacks complete Script Supervisor & C2C Dailies HUD controls (#v223ScriptSupervisorModal, #btn-v223-script-supervisor, #v223-script-supervisor-svg, Command Palette 'scriptsupervisor').",
                            suggested_fix="Ensure compile_storyboard_html renders #v223ScriptSupervisorModal, #btn-v223-script-supervisor [^], #v223-script-supervisor-svg, and Command Palette 'scriptsupervisor'.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_script_supervisor_hud",
                            message="Script Supervisor & C2C Dailies HUD verified (#btn-v223-script-supervisor / #v223ScriptSupervisorModal / #v223-script-supervisor-svg / Command Palette 'scriptsupervisor').",
                        ))

                    # PM-FEAT-046 Foley Contact-Frame & International M&E QC HUD [&] check
                    has_fm_hud = (
                        'id="v223FoleyMeModal"' in html_content
                        and 'id="btn-v223-foley-me"' in html_content
                        and 'id="v223-foley-me-svg"' in html_content
                        and "id: 'foleyme'" in html_content
                    )
                    if not has_fm_hud:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_foley_me_hud",
                            message="Compiled storyboard HTML lacks complete Foley Contact-Frame & M&E QC HUD controls (#v223FoleyMeModal, #btn-v223-foley-me, #v223-foley-me-svg, Command Palette 'foleyme').",
                            suggested_fix="Ensure compile_storyboard_html renders #v223FoleyMeModal, #btn-v223-foley-me [&], #v223-foley-me-svg, and Command Palette 'foleyme'.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_foley_me_hud",
                            message="Foley Contact-Frame & International M&E QC HUD verified (#btn-v223-foley-me / #v223FoleyMeModal / #v223-foley-me-svg / Command Palette 'foleyme').",
                        ))

                    # PM-FEAT-047 Rights & Claims HUD check (validated when full animatic or v2.24 markers are present)
                    if 'id="btn-v223-script-supervisor"' in html_content or any(m in html_content for m in ("v224RightsClaimsModal", "btn-v224-rights-claims", "v224-rights-claims")):
                        has_rc_hud = (
                            'id="v224RightsClaimsModal"' in html_content
                            and 'id="btn-v224-rights-claims"' in html_content
                            and 'id="v224-rights-claims-svg"' in html_content
                            and "id: 'rightsclaims'" in html_content
                        )
                        if not has_rc_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_rights_claims_hud",
                                message="Compiled storyboard HTML lacks complete Rights & Claims HUD controls (#v224RightsClaimsModal, #btn-v224-rights-claims, #v224-rights-claims-svg, Command Palette 'rightsclaims').",
                                suggested_fix="Ensure compile_storyboard_html renders #v224RightsClaimsModal, #btn-v224-rights-claims [$], #v224-rights-claims-svg, and Command Palette 'rightsclaims'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_rights_claims_hud",
                                message="Rights, Legal Supers & Licensing HUD verified (#btn-v224-rights-claims / #v224RightsClaimsModal / #v224-rights-claims-svg / Command Palette 'rightsclaims').",
                            ))

                    # PM-FEAT-048 Power & DMX Sustainability HUD check (validated when full animatic or v2.24 markers are present)
                    if 'id="btn-v223-foley-me"' in html_content or any(m in html_content for m in ("v224PowerDmxModal", "btn-v224-power-dmx", "v224-power-dmx")):
                        has_pd_hud = (
                            'id="v224PowerDmxModal"' in html_content
                            and 'id="btn-v224-power-dmx"' in html_content
                            and 'id="v224-power-dmx-svg"' in html_content
                            and "id: 'powerdmx'" in html_content
                        )
                        if not has_pd_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_power_dmx_hud",
                                message="Compiled storyboard HTML lacks complete Power & DMX Sustainability HUD controls (#v224PowerDmxModal, #btn-v224-power-dmx, #v224-power-dmx-svg, Command Palette 'powerdmx').",
                                suggested_fix="Ensure compile_storyboard_html renders #v224PowerDmxModal, #btn-v224-power-dmx [*], #v224-power-dmx-svg, and Command Palette 'powerdmx'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_power_dmx_hud",
                                message="Set Power Load, DMX512 & Carbon Sustainability HUD verified (#btn-v224-power-dmx / #v224PowerDmxModal / #v224-power-dmx-svg / Command Palette 'powerdmx').",
                            ))

                    # PM-FEAT-049 VFX Shot Turnover & Plate Pull List HUD [!] check (validated when full animatic or v2.25 markers are present)
                    if 'id="btn-v224-rights-claims"' in html_content or any(m in html_content for m in ("v225VfxTurnoverModal", "btn-v225-vfx-turnover", "v225-vfx-timeline-svg")):
                        has_vt_hud = (
                            'id="v225VfxTurnoverModal"' in html_content
                            and 'id="btn-v225-vfx-turnover"' in html_content
                            and 'id="v225-vfx-timeline-svg"' in html_content
                            and "id: 'vfxturnover'" in html_content
                        )
                        if not has_vt_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_vfx_turnover_hud",
                                message="Compiled storyboard HTML lacks complete VFX Shot Turnover HUD controls (#v225VfxTurnoverModal, #btn-v225-vfx-turnover, #v225-vfx-timeline-svg, Command Palette 'vfxturnover').",
                                suggested_fix="Ensure compile_storyboard_html renders #v225VfxTurnoverModal, #btn-v225-vfx-turnover [!], #v225-vfx-timeline-svg, and Command Palette 'vfxturnover'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_vfx_turnover_hud",
                                message="VFX Shot Turnover & Plate Pull List HUD verified (#btn-v225-vfx-turnover / #v225VfxTurnoverModal / #v225-vfx-timeline-svg / Command Palette 'vfxturnover').",
                            ))

                    # PM-FEAT-050 Production Insurance COI, Guild Fringe & Wrap Variance HUD [_] check (validated when full animatic or v2.25 markers are present)
                    if 'id="btn-v224-power-dmx"' in html_content or any(m in html_content for m in ("v225InsuranceWrapModal", "btn-v225-insurance-wrap", "v225-wrap-variance-svg")):
                        has_iw_hud = (
                            'id="v225InsuranceWrapModal"' in html_content
                            and 'id="btn-v225-insurance-wrap"' in html_content
                            and 'id="v225-wrap-variance-svg"' in html_content
                            and "id: 'insurancewrap'" in html_content
                        )
                        if not has_iw_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_insurance_wrap_hud",
                                message="Compiled storyboard HTML lacks complete Insurance COI & Wrap Variance HUD controls (#v225InsuranceWrapModal, #btn-v225-insurance-wrap, #v225-wrap-variance-svg, Command Palette 'insurancewrap').",
                                suggested_fix="Ensure compile_storyboard_html renders #v225InsuranceWrapModal, #btn-v225-insurance-wrap [_], #v225-wrap-variance-svg, and Command Palette 'insurancewrap'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_insurance_wrap_hud",
                                message="Production Insurance COI, Guild Fringe & Wrap Variance HUD verified (#btn-v225-insurance-wrap / #v225InsuranceWrapModal / #v225-wrap-variance-svg / Command Palette 'insurancewrap').",
                            ))

                    # PM-FEAT-051 Online Editorial Conform & VAST 4.2 HUD [(] check (validated when full animatic or v2.26 markers are present)
                    if 'id="btn-v225-vfx-turnover"' in html_content or any(m in html_content for m in ("v226EditorialConformModal", "btn-v226-editorial-conform", "v226-conform-timeline-svg")):
                        has_ec_hud = (
                            'id="v226EditorialConformModal"' in html_content
                            and 'id="btn-v226-editorial-conform"' in html_content
                            and 'id="v226-conform-timeline-svg"' in html_content
                            and "id: 'editorialconform'" in html_content
                        )
                        if not has_ec_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_editorial_conform_hud",
                                message="Compiled storyboard HTML lacks complete Online Editorial Conform HUD controls (#v226EditorialConformModal, #btn-v226-editorial-conform, #v226-conform-timeline-svg, Command Palette 'editorialconform').",
                                suggested_fix="Ensure compile_storyboard_html renders #v226EditorialConformModal, #btn-v226-editorial-conform [(], #v226-conform-timeline-svg, and Command Palette 'editorialconform'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_editorial_conform_hud",
                                message="Online Editorial Conform & VAST 4.2 HUD verified (#btn-v226-editorial-conform / #v226EditorialConformModal / #v226-conform-timeline-svg / Command Palette 'editorialconform').",
                            ))

                    # PM-FEAT-052 Brand-Safety Guardrails & Revision Patch HUD [)] check (validated when full animatic or v2.26 markers are present)
                    if 'id="btn-v225-insurance-wrap"' in html_content or any(m in html_content for m in ("v226BrandRevisionModal", "btn-v226-brand-revision", "v226-brand-guard-svg")):
                        has_br_hud = (
                            'id="v226BrandRevisionModal"' in html_content
                            and 'id="btn-v226-brand-revision"' in html_content
                            and 'id="v226-brand-guard-svg"' in html_content
                            and "id: 'brandrevision'" in html_content
                        )
                        if not has_br_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_brand_revision_hud",
                                message="Compiled storyboard HTML lacks complete Brand-Safety & Revision Patch HUD controls (#v226BrandRevisionModal, #btn-v226-brand-revision, #v226-brand-guard-svg, Command Palette 'brandrevision').",
                                suggested_fix="Ensure compile_storyboard_html renders #v226BrandRevisionModal, #btn-v226-brand-revision [)], #v226-brand-guard-svg, and Command Palette 'brandrevision'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_brand_revision_hud",
                                message="Brand-Safety Guardrails & Revision Patch HUD verified (#btn-v226-brand-revision / #v226BrandRevisionModal / #v226-brand-guard-svg / Command Palette 'brandrevision').",
                            ))

                    # PM-FEAT-053 DCO Campaign Matrix & Variant Trafficking HUD ["] check
                    if 'id="btn-v226-editorial-conform"' in html_content or any(m in html_content for m in ("modal-dco-campaign-matrix", "btn-dco-matrix-animatic", "dco-permutation-svg")):
                        has_dco_hud = (
                            'id="modal-dco-campaign-matrix"' in html_content
                            and 'id="btn-dco-matrix-animatic"' in html_content
                            and 'id="dco-permutation-svg"' in html_content
                            and "id: 'dcomatrix'" in html_content
                        )
                        if not has_dco_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_dco_campaign_matrix_hud",
                                message="Compiled storyboard HTML lacks complete DCO Campaign Matrix HUD controls (#modal-dco-campaign-matrix, #btn-dco-matrix-animatic, #dco-permutation-svg, Command Palette 'dcomatrix').",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-dco-campaign-matrix, #btn-dco-matrix-animatic [\"], #dco-permutation-svg, and Command Palette 'dcomatrix'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_dco_campaign_matrix_hud",
                                message="DCO Campaign Matrix & Variant Trafficking HUD verified (#btn-dco-matrix-animatic / #modal-dco-campaign-matrix / #dco-permutation-svg / Command Palette 'dcomatrix').",
                            ))

                    # PM-FEAT-054 Audio AAF Turnover & Picture-Lock Recon HUD [|] check
                    if 'id="btn-v226-brand-revision"' in html_content or any(m in html_content for m in ("modal-audio-aaf-turnover", "btn-audio-turnover-animatic", "audio-turnover-recon-svg")):
                        has_at_hud = (
                            'id="modal-audio-aaf-turnover"' in html_content
                            and 'id="btn-audio-turnover-animatic"' in html_content
                            and 'id="audio-turnover-recon-svg"' in html_content
                            and "id: 'audioturnover'" in html_content
                        )
                        if not has_at_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_audio_aaf_turnover_hud",
                                message="Compiled storyboard HTML lacks complete Audio AAF Turnover HUD controls (#modal-audio-aaf-turnover, #btn-audio-turnover-animatic, #audio-turnover-recon-svg, Command Palette 'audioturnover').",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-audio-aaf-turnover, #btn-audio-turnover-animatic [|], #audio-turnover-recon-svg, and Command Palette 'audioturnover'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_audio_aaf_turnover_hud",
                                message="Audio AAF Turnover & Picture-Lock Recon HUD verified (#btn-audio-turnover-animatic / #modal-audio-aaf-turnover / #audio-turnover-recon-svg / Command Palette 'audioturnover').",
                            ))

                    # PM-FEAT-055 Camera & G&E Equipment Rental HUD [<] check
                    if 'id="btn-dco-matrix-animatic"' in html_content or any(m in html_content for m in ("modal-equipment-rental", "btn-equipment-rental-animatic", "equipment-truck-pack-svg")):
                        has_eq_hud = (
                            'id="modal-equipment-rental"' in html_content
                            and 'id="btn-equipment-rental-animatic"' in html_content
                            and 'id="equipment-truck-pack-svg"' in html_content
                            and "id: 'equipmentrental'" in html_content
                            and bool(re.search(r"""e\.key\s*===\s*(?:'<'|"<")""", html_content))
                        )
                        if not has_eq_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_equipment_rental_hud",
                                message="Compiled storyboard HTML lacks complete Equipment Rental & Truck-Pack HUD controls (#modal-equipment-rental, #btn-equipment-rental-animatic, #equipment-truck-pack-svg, Command Palette 'equipmentrental', '<' hotkey).",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-equipment-rental, #btn-equipment-rental-animatic [<], #equipment-truck-pack-svg, and Command Palette 'equipmentrental'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_equipment_rental_hud",
                                message="Camera & G&E Equipment Rental HUD verified (#btn-equipment-rental-animatic / #modal-equipment-rental / #equipment-truck-pack-svg / Command Palette 'equipmentrental' / [<]).",
                            ))

                    # PM-FEAT-056 Casting Roster, HMU & SAG-AFTRA Residuals HUD [>] check
                    if 'id="btn-audio-turnover-animatic"' in html_content or any(m in html_content for m in ("modal-casting-hmu", "btn-casting-hmu-animatic", "casting-hmu-timeline-svg")):
                        has_cast_hud = (
                            'id="modal-casting-hmu"' in html_content
                            and 'id="btn-casting-hmu-animatic"' in html_content
                            and 'id="casting-hmu-timeline-svg"' in html_content
                            and "id: 'castinghmu'" in html_content
                            and bool(re.search(r"""e\.key\s*===\s*(?:'>'|">")""", html_content))
                        )
                        if not has_cast_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_casting_hmu_hud",
                                message="Compiled storyboard HTML lacks complete Casting/HMU & SAG-AFTRA Residuals HUD controls (#modal-casting-hmu, #btn-casting-hmu-animatic, #casting-hmu-timeline-svg, Command Palette 'castinghmu', '>' hotkey).",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-casting-hmu, #btn-casting-hmu-animatic [>], #casting-hmu-timeline-svg, and Command Palette 'castinghmu'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_casting_hmu_hud",
                                message="Casting Roster, HMU & SAG-AFTRA Residuals HUD verified (#btn-casting-hmu-animatic / #modal-casting-hmu / #casting-hmu-timeline-svg / Command Palette 'castinghmu' / [>]).",
                            ))

                    # PM-FEAT-057 Temporal Identity & Drift QA HUD [F8] check
                    if 'id="btn-temporal-identity-animatic"' in html_content or any(m in html_content for m in ("modal-temporal-identity", "temporal-identity-drift-svg")):
                        has_ti_hud = (
                            'id="modal-temporal-identity"' in html_content
                            and 'id="btn-temporal-identity-animatic"' in html_content
                            and 'id="temporal-identity-drift-svg"' in html_content
                            and "id: 'temporalidentity'" in html_content
                            and bool(re.search(r"""e\.key\s*===\s*(?:'F8'|"F8")""", html_content))
                        )
                        if not has_ti_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_temporal_identity_hud",
                                message="Compiled storyboard HTML lacks complete Temporal Identity & Drift QA HUD controls (#modal-temporal-identity, #btn-temporal-identity-animatic, #temporal-identity-drift-svg, Command Palette 'temporalidentity', 'F8' hotkey).",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-temporal-identity, #btn-temporal-identity-animatic [F8], #temporal-identity-drift-svg, and Command Palette 'temporalidentity'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_temporal_identity_hud",
                                message="Temporal Identity & Drift QA HUD verified (#btn-temporal-identity-animatic / #modal-temporal-identity / #temporal-identity-drift-svg / Command Palette 'temporalidentity' / [F8]).",
                            ))

                    # PM-FEAT-058 Crew Roster, Overtime Waterfall & Walkie Comms HUD [F9] check
                    if 'id="btn-crew-payroll-animatic"' in html_content or any(m in html_content for m in ("modal-crew-payroll-comms", "crew-overtime-walkie-svg")):
                        has_crew_hud = (
                            'id="modal-crew-payroll-comms"' in html_content
                            and 'id="btn-crew-payroll-animatic"' in html_content
                            and 'id="crew-overtime-walkie-svg"' in html_content
                            and "id: 'crewpayroll'" in html_content
                            and bool(re.search(r"""e\.key\s*===\s*(?:'F9'|"F9")""", html_content))
                        )
                        if not has_crew_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_crew_payroll_hud",
                                message="Compiled storyboard HTML lacks complete Crew Payroll & Walkie Comms HUD controls (#modal-crew-payroll-comms, #btn-crew-payroll-animatic, #crew-overtime-walkie-svg, Command Palette 'crewpayroll', 'F9' hotkey).",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-crew-payroll-comms, #btn-crew-payroll-animatic [F9], #crew-overtime-walkie-svg, and Command Palette 'crewpayroll'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_crew_payroll_hud",
                                message="Crew Roster, Overtime Waterfall & Walkie Comms HUD verified (#btn-crew-payroll-animatic / #modal-crew-payroll-comms / #crew-overtime-walkie-svg / Command Palette 'crewpayroll' / [F9]).",
                            ))

                    # PM-FEAT-059 Product Packshot Scale, OCR & PBR LookDev HUD [F2] check
                    if 'id="btn-packshot-lookdev-animatic"' in html_content or any(m in html_content for m in ("modal-product-packshot", "packshot-scale-pbr-svg")):
                        has_pk_hud = (
                            'id="modal-product-packshot"' in html_content
                            and 'id="btn-packshot-lookdev-animatic"' in html_content
                            and 'id="packshot-scale-pbr-svg"' in html_content
                            and "id: 'packshotlookdev'" in html_content
                            and bool(re.search(r"""e\.key\s*===\s*(?:'F2'|"F2")""", html_content))
                        )
                        if not has_pk_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_product_packshot_hud",
                                message="Compiled storyboard HTML lacks complete Product Packshot Scale, OCR & PBR LookDev HUD controls (#modal-product-packshot, #btn-packshot-lookdev-animatic, #packshot-scale-pbr-svg, Command Palette 'packshotlookdev', 'F2' hotkey).",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-product-packshot, #btn-packshot-lookdev-animatic [F2], #packshot-scale-pbr-svg, and Command Palette 'packshotlookdev'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_product_packshot_hud",
                                message="Product Packshot Scale, OCR & PBR LookDev HUD verified (#btn-packshot-lookdev-animatic / #modal-product-packshot / #packshot-scale-pbr-svg / Command Palette 'packshotlookdev' / [F2]).",
                            ))

                    # PM-FEAT-060 Production Finance, 50/25/25 Cashflow & Tax-Incentive Rebate HUD [F4] check
                    if 'id="btn-production-finance-animatic"' in html_content or any(m in html_content for m in ("modal-production-finance", "finance-cashflow-rebate-svg")):
                        has_fin_hud = (
                            'id="modal-production-finance"' in html_content
                            and 'id="btn-production-finance-animatic"' in html_content
                            and 'id="finance-cashflow-rebate-svg"' in html_content
                            and "id: 'productionfinance'" in html_content
                            and bool(re.search(r"""e\.key\s*===\s*(?:'F4'|"F4")""", html_content))
                        )
                        if not has_fin_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_production_finance_hud",
                                message="Compiled storyboard HTML lacks complete Production Finance, Cashflow & Tax-Rebate HUD controls (#modal-production-finance, #btn-production-finance-animatic, #finance-cashflow-rebate-svg, Command Palette 'productionfinance', 'F4' hotkey).",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-production-finance, #btn-production-finance-animatic [F4], #finance-cashflow-rebate-svg, and Command Palette 'productionfinance'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_production_finance_hud",
                                message="Production Finance, 50/25/25 Cashflow & Tax-Rebate HUD verified (#btn-production-finance-animatic / #modal-production-finance / #finance-cashflow-rebate-svg / Command Palette 'productionfinance' / [F4]).",
                            ))

                    # PM-FEAT-061 Stunt Rigging, Practical SFX Physics & WLL HUD [F6] check
                    if 'id="btn-stunt-sfx-animatic"' in html_content or any(m in html_content for m in ("modal-stunt-sfx", "stunt-sfx-physics-svg")):
                        has_stunt_hud = (
                            'id="modal-stunt-sfx"' in html_content
                            and 'id="btn-stunt-sfx-animatic"' in html_content
                            and 'id="stunt-sfx-physics-svg"' in html_content
                            and "id: 'stuntsfx'" in html_content
                            and bool(re.search(r"""e\.key\s*===\s*(?:'F6'|"F6")""", html_content))
                        )
                        if not has_stunt_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_stunt_sfx_hud",
                                message="Compiled storyboard HTML lacks complete Stunt Rigging & Practical SFX Physics HUD controls (#modal-stunt-sfx, #btn-stunt-sfx-animatic, #stunt-sfx-physics-svg, Command Palette 'stuntsfx', 'F6' hotkey).",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-stunt-sfx, #btn-stunt-sfx-animatic [F6], #stunt-sfx-physics-svg, and Command Palette 'stuntsfx'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_stunt_sfx_hud",
                                message="Stunt Rigging, Practical SFX Physics & WLL HUD verified (#btn-stunt-sfx-animatic / #modal-stunt-sfx / #stunt-sfx-physics-svg / Command Palette 'stuntsfx' / [F6]).",
                            ))

                    # PM-FEAT-062 Creative Attention, Visual Saliency & ABCD Hook QA HUD [F7] check
                    if 'id="btn-attention-saliency-animatic"' in html_content or any(m in html_content for m in ("modal-attention-saliency", "attention-saliency-svg")):
                        has_attn_hud = (
                            'id="modal-attention-saliency"' in html_content
                            and 'id="btn-attention-saliency-animatic"' in html_content
                            and 'id="attention-saliency-svg"' in html_content
                            and "id: 'attentionsaliency'" in html_content
                            and bool(re.search(r"""e\.key\s*===\s*(?:'F7'|"F7")""", html_content))
                        )
                        if not has_attn_hud:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_attention_saliency_hud",
                                message="Compiled storyboard HTML lacks complete Creative Attention & Visual Saliency QA HUD controls (#modal-attention-saliency, #btn-attention-saliency-animatic, #attention-saliency-svg, Command Palette 'attentionsaliency', 'F7' hotkey).",
                                suggested_fix="Ensure compile_storyboard_html renders #modal-attention-saliency, #btn-attention-saliency-animatic [F7], #attention-saliency-svg, and Command Palette 'attentionsaliency'.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_attention_saliency_hud",
                                message="Creative Attention, Visual Saliency & ABCD Hook QA HUD verified (#btn-attention-saliency-animatic / #modal-attention-saliency / #attention-saliency-svg / Command Palette 'attentionsaliency' / [F7]).",
                            ))

                    # Cross-cutting departmental status badge & [?] Palette discoverability check (when full v2.28+ animatic markers exist)
                    if 'id="dept-group-camera"' in html_content and (
                        'id="btn-equipment-rental-animatic"' in html_content
                        or 'dept-status-badge' in html_content
                        or '[?] Palette' in html_content
                    ):
                        has_dept_badges = 'dept-status-badge' in html_content
                        has_palette_hint = '[?] Palette' in html_content
                        if not (has_dept_badges and has_palette_hint):
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_cross_cutting_badges_palette",
                                message=(
                                    f"Full animatic lacks cross-cutting UX markers "
                                    f"(dept-status-badge={has_dept_badges}, [?] Palette={has_palette_hint})."
                                ),
                                suggested_fix="Render .dept-status-badge status pills and [?] Palette hotkey hint in html_hud_v212.py.",
                            ))
                            score -= 0.5
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_cross_cutting_badges_palette",
                                message="Cross-cutting .dept-status-badge pills and [?] Palette discoverability hint verified in compiled animatic.",
                            ))

                    # Cross-cutting registerHudModal registry check (when present in HTML)
                    if "registerHudModal" in html_content:
                        has_reg_def = (
                            "function registerHudModal" in html_content
                            or "window.registerHudModal" in html_content
                        )
                        has_reg_call = bool(re.search(r"registerHudModal\s*\(", html_content))
                        if not (has_reg_def and has_reg_call):
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_register_hud_modal",
                                message="registerHudModal referenced in HTML without complete function definition and modal registration calls.",
                                suggested_fix="Define registerHudModal() and register active HUD modals cleanly.",
                            ))
                            score -= 0.5
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_register_hud_modal",
                                message="Cross-cutting registerHudModal registry verified in compiled animatic.",
                            ))

                    # Cross-cutting z-index modal layering check (when z-index rules are present in HTML)
                    if "z-index" in html_content:
                        style_blocks = re.findall(r"<style\b[^>]*>(.*?)</style>", html_content, re.DOTALL | re.IGNORECASE)
                        style_text = "\n".join(style_blocks)
                        modal_z_hits = re.findall(
                            r"(?:modal|hud|backdrop)[^\{]*\{[^\}]*z-index\s*:\s*(-?\d+)",
                            style_text,
                            re.IGNORECASE | re.DOTALL,
                        )
                        bad_modal_z = [int(z) for z in modal_z_hits if int(z) <= 0]
                        if bad_modal_z:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_zindex_layering",
                                message=f"Non-positive z-index value(s) detected on modal/HUD CSS layer(s): {bad_modal_z}.",
                                suggested_fix="Assign positive z-index (>= 1000) to modal backdrops and HUD overlays.",
                            ))
                            score -= 0.5
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_zindex_layering",
                                message="Cross-cutting modal/HUD CSS z-index layering verified positive.",
                            ))

                    # Departmental toolbar grouping check (#dept-group-camera, #dept-group-delivery)
                    missing_dept_groups = [
                        grp_id
                        for grp_id in ("dept-group-camera", "dept-group-delivery")
                        if f'id="{grp_id}"' not in html_content
                    ]
                    if missing_dept_groups:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.LOW,
                            category="animatic_departmental_toolbar",
                            message=f"Compiled storyboard preview HTML lacks departmental toolbar group(s): {', '.join('#' + g for g in missing_dept_groups)}.",
                            suggested_fix="Group departmental HUD toggles into #dept-group-camera and #dept-group-delivery.",
                        ))
                        score -= 0.5
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_departmental_toolbar",
                            message="Departmental toolbar grouping verified (#dept-group-camera, #dept-group-delivery).",
                        ))

                    # Zero blocking dialog calls check (alert/confirm/prompt)
                    script_blocks = re.findall(r"<script\b[^>]*>(.*?)</script>", html_content, re.DOTALL | re.IGNORECASE)
                    blocking_dialog_hits: list[str] = []
                    for sb in script_blocks:
                        blocking_dialog_hits.extend(
                            re.findall(r"(?<![.\w\$])(?:window\.)?(?:alert|confirm|prompt)\s*\(", sb)
                        )
                    if blocking_dialog_hits:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.MEDIUM,
                            category="animatic_blocking_dialogs",
                            message=f"Blocking JS dialog call(s) detected in compiled animatic: {', '.join(blocking_dialog_hits[:3])}.",
                            suggested_fix="Replace alert/confirm/prompt with non-blocking showToast() and inline dark-room HUD controls.",
                        ))
                        score -= 1.0
                    else:
                        findings.append(CouncilFinding(
                            severity=CouncilFindingSeverity.INFO,
                            category="animatic_blocking_dialogs",
                            message="Zero blocking JS dialog calls (alert/confirm/prompt) verified.",
                        ))

                    # Verify zero duplicate JS keydown hotkey bindings, W & N hotkeys, & Escape handler cleanup
                    kd_match = re.search(r"window\.addEventListener\(['\"]keydown['\"].*?^\s*\}\);", html_content, re.DOTALL | re.MULTILINE)
                    if kd_match:
                        kd_block = kd_match.group(0)
                        bound_literals = re.findall(r"e\.key\s*===\s*['\"]([^'\"]+)['\"]", kd_block)
                        seen_keys: set[str] = set()
                        dup_keys: list[str] = []
                        for k_lit in bound_literals:
                            if k_lit in seen_keys and k_lit not in dup_keys:
                                dup_keys.append(k_lit)
                            seen_keys.add(k_lit)
                        if dup_keys:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.MEDIUM,
                                category="animatic_hotkey_collision",
                                message=f"Duplicate JS keydown hotkey bindings detected: {', '.join(dup_keys)}.",
                                suggested_fix="Assign unique keyboard shortcuts per HUD toggle in html_compiler.py.",
                            ))
                            score -= 1.0
                        else:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.INFO,
                                category="animatic_hotkey_collision",
                                message=f"Zero duplicate JS keydown hotkey bindings verified across {len(seen_keys)} key checks.",
                            ))

                        for version_tag, category, hotkey_specs in REQUIRED_HUD_HOTKEYS:
                            missing_hk = [
                                key_label
                                for key_label, key_pattern, _ in hotkey_specs
                                if not re.search(key_pattern, kd_block)
                            ]
                            if missing_hk:
                                bind_desc = ", ".join(
                                    f"{key_label} ({hud_label})"
                                    for key_label, _, hud_label in hotkey_specs
                                )
                                findings.append(CouncilFinding(
                                    severity=CouncilFindingSeverity.LOW,
                                    category=category,
                                    message=(
                                        f"Global keydown handler ({version_tag}) missing required hotkey binding(s): "
                                        f"{', '.join(missing_hk)}."
                                    ),
                                    suggested_fix=f"Bind {bind_desc} in global keydown listener.",
                                ))
                                score -= 0.5
                            else:
                                verified_desc = ", ".join(
                                    f"{hud_label} [{key_label}]"
                                    for key_label, _, hud_label in hotkey_specs
                                )
                                findings.append(CouncilFinding(
                                    severity=CouncilFindingSeverity.INFO,
                                    category=category,
                                    message=f"{verified_desc} global keyboard hotkeys verified ({version_tag}).",
                                ))

                        esc_idx = kd_block.find("e.key === 'Escape'")
                        if esc_idx == -1:
                            esc_idx = kd_block.find('e.key === "Escape"')
                        esc_end = kd_block.find("return;", esc_idx) if esc_idx != -1 else -1
                        esc_slice = (
                            kd_block[esc_idx:esc_end]
                            if (esc_idx != -1 and esc_end != -1)
                            else (kd_block[esc_idx:] if esc_idx != -1 else "")
                        )
                        sec_body = _extract_js_function_body(html_content, "closeSecondaryOpenHUDs")
                        esc_combined = esc_slice + ("\n" + sec_body if (sec_body and "closeSecondaryOpenHUDs" in esc_slice) else "")
                        esc_panel_checks = (
                            ("animatic-audio-mixer", ("animatic-audio-mixer", "toggleMixer")),
                            ("animatic-reframe-hud", ("ReframeHUD", "animatic-reframe-hud")),
                            ("animatic-qc-hud", ("QcHUD", "QCHUD", "animatic-qc-hud")),
                            ("animatic-blocking-hud", ("BlockingHUD", "animatic-blocking-hud")),
                            ("animatic-review-hud", ("ReviewHUD", "animatic-review-hud")),
                            ("animatic-c2pa-hud", ("C2paHUD", "animatic-c2pa-hud")),
                            ("animatic-safety-hud", ("SafetyHUD", "animatic-safety-hud")),
                            ("animatic-localization-hud", ("LocalizationHUD", "animatic-localization-hud")),
                            ("animatic-spotting-hud", ("SpottingHUD", "animatic-spotting-hud")),
                            ("modal-s3d-stereography", ("S3dHUD", "isS3dHUDOpen", "modal-s3d-stereography")),
                            ("modal-accessibility-ad", ("AccessibilityAdHUD", "isAccessibilityAdHUDOpen", "modal-accessibility-ad")),
                            ("modal-hud-command-palette", ("HudCommandPalette", "isHudCommandPaletteOpen", "modal-hud-command-palette")),
                            ("modal-art-wardrobe-continuity", ("ArtWardrobeHUD", "isArtWardrobeHUDOpen", "modal-art-wardrobe-continuity")),
                            ("modal-render-economics", ("RenderEconomicsHUD", "isRenderEconomicsHUDOpen", "modal-render-economics")),
                            ("modal-motion-graphics-studio", ("MotionGfxHUD", "isMotionGfxHUDOpen", "modal-motion-graphics-studio")),
                            ("modal-otio-coherence", ("OtioCoherenceHUD", "isOtioCoherenceHUDOpen", "modal-otio-coherence")),
                            ("modal-render-jobs", ("RenderJobsHUD", "isRenderJobsHUDOpen", "modal-render-jobs")),
                            ("modal-pitch-treatment", ("PitchTreatmentHUD", "isPitchTreatmentHUDOpen", "modal-pitch-treatment")),
                            ("imfDcpModal", ("ImfDcpHUD", "isImfDcpHUDOpen", "imfDcpModal")),
                            ("voiceDuckingModal", ("VoiceDuckingHUD", "isVoiceDuckingHUDOpen", "voiceDuckingModal")),
                            ("colorScopesModal", ("ColorScopesHUD", "isColorScopesHUDOpen", "colorScopesModal")),
                            ("archiveVaultModal", ("ArchiveVaultHUD", "isArchiveVaultHUDOpen", "archiveVaultModal")),
                            ("locationScoutModal", ("LocationScoutHUD", "isLocationScoutHUDOpen", "locationScoutModal")),
                            ("usdStageModal", ("UsdStageHUD", "isUsdStageHUDOpen", "usdStageModal")),
                            ("v222MatchmoveModal", ("MatchmoveHUD", "V222MatchmoveHUD", "isMatchmoveHUDOpen", "isV222MatchmoveHUDOpen", "v222MatchmoveModal")),
                            ("v222PromptABModal", ("PromptABHUD", "V222PromptABHUD", "isPromptABHUDOpen", "isV222PromptABHUDOpen", "v222PromptABModal")),
                            ("v223ScriptSupervisorModal", ("v223ScriptSupervisorOpen", "toggleV223ScriptSupervisorHUD", "v223ScriptSupervisorModal")),
                            ("v223FoleyMeModal", ("v223FoleyMeOpen", "toggleV223FoleyMeHUD", "v223FoleyMeModal")),
                            ("v224RightsClaimsModal", ("v224RightsClaimsOpen", "isV224RightsClaimsOpen", "toggleV224RightsClaimsHUD", "v224RightsClaimsModal")),
                            ("v224PowerDmxModal", ("v224PowerDmxOpen", "isV224PowerDmxOpen", "toggleV224PowerDmxHUD", "v224PowerDmxModal")),
                            ("v225VfxTurnoverModal", ("_closeRegisteredHudModals", "v225VfxTurnoverOpen", "toggleV225VfxTurnoverHUD", "v225VfxTurnoverModal")),
                            ("v225InsuranceWrapModal", ("_closeRegisteredHudModals", "v225InsuranceWrapOpen", "toggleV225InsuranceWrapHUD", "v225InsuranceWrapModal")),
                            ("v226EditorialConformModal", ("_closeRegisteredHudModals", "v226EditorialConformOpen", "toggleV226EditorialConformHUD", "v226EditorialConformModal")),
                            ("v226BrandRevisionModal", ("_closeRegisteredHudModals", "v226BrandRevisionOpen", "toggleV226BrandRevisionHUD", "v226BrandRevisionModal")),
                            ("modal-dco-campaign-matrix", ("_closeRegisteredHudModals", "v227DcoMatrixOpen", "toggleV227DcoMatrixHUD", "modal-dco-campaign-matrix")),
                            ("modal-audio-aaf-turnover", ("_closeRegisteredHudModals", "v227AudioTurnoverOpen", "toggleV227AudioTurnoverHUD", "modal-audio-aaf-turnover")),
                            ("modal-equipment-rental", ("_closeRegisteredHudModals", "v228EquipmentRentalOpen", "toggleV228EquipmentRentalHUD", "modal-equipment-rental")),
                            ("modal-casting-hmu", ("_closeRegisteredHudModals", "v228CastingHmuOpen", "toggleV228CastingHmuHUD", "modal-casting-hmu")),
                            ("modal-temporal-identity", ("_closeRegisteredHudModals", "v229TemporalIdentityOpen", "toggleV229TemporalIdentityHUD", "modal-temporal-identity")),
                            ("modal-crew-payroll-comms", ("_closeRegisteredHudModals", "v229CrewPayrollOpen", "toggleV229CrewPayrollHUD", "modal-crew-payroll-comms")),
                            ("modal-product-packshot", ("_closeRegisteredHudModals", "v230PackshotLookdevOpen", "toggleV230PackshotLookdevHUD", "modal-product-packshot")),
                            ("modal-production-finance", ("_closeRegisteredHudModals", "v230ProductionFinanceOpen", "toggleV230ProductionFinanceHUD", "modal-production-finance")),
                            ("modal-stunt-sfx", ("_closeRegisteredHudModals", "v231StuntSfxOpen", "toggleV231StuntSfxHUD", "modal-stunt-sfx")),
                            ("modal-attention-saliency", ("_closeRegisteredHudModals", "v231AttentionSaliencyOpen", "toggleV231AttentionSaliencyHUD", "modal-attention-saliency")),
                        )
                        missing_esc: list[str] = [
                            panel_id
                            for panel_id, markers in esc_panel_checks
                            if panel_id in html_content and not any(m in esc_combined for m in markers)
                        ]
                        if missing_esc:
                            findings.append(CouncilFinding(
                                severity=CouncilFindingSeverity.LOW,
                                category="animatic_escape_dismissal",
                                message=f"Escape key handler does not dismiss open panels: {', '.join(missing_esc)}.",
                                suggested_fix="Add Escape dismissal logic for all v2.12-v2.17 HUDs and modals in global keydown handler.",
                            ))
                            score -= 0.5

                    # Verify real AICP bid values in HUD match bible.master_aicp_bid
                    aicp_bid = getattr(bible, "master_aicp_bid", None)
                    if aicp_bid is not None and 'id="aicp-grand-total-val"' in html_content:
                        expected_total = float(getattr(getattr(aicp_bid, "top_sheet", None), "grand_total", 0.0) or 0.0)
                        rendered_match = re.search(r'id="aicp-grand-total-val"[^>]*>\$?([0-9,]+\.\d{2})<', html_content)
                        if rendered_match and expected_total > 0:
                            rendered_total = float(rendered_match.group(1).replace(",", ""))
                            if abs(rendered_total - expected_total) > 1.0:
                                findings.append(CouncilFinding(
                                    severity=CouncilFindingSeverity.MEDIUM,
                                    category="animatic_aicp_real_data",
                                    message=f"AICP HUD displays ${rendered_total:,.2f} instead of bible master_aicp_bid total ${expected_total:,.2f}.",
                                    suggested_fix="Bind AICP HUD metrics directly to bible.master_aicp_bid.top_sheet.",
                                ))
                                score -= 1.0
                            else:
                                findings.append(CouncilFinding(
                                    severity=CouncilFindingSeverity.INFO,
                                    category="animatic_aicp_real_data",
                                    message=f"AICP HUD real-data binding verified (${rendered_total:,.2f} matches master_aicp_bid).",
                                ))

            except Exception:
                pass

        # Verify PM-FEAT-047 (legal super 1080p readability) & PM-FEAT-048 (DMX/NEC visual telemetry) on bible
        rc_ux = getattr(bible, "master_rights_claims", None)
        if rc_ux is not None:
            rc_blocked = int(getattr(rc_ux, "blocked_scenes_count", 0) or 0)
            rc_total = int(getattr(rc_ux, "total_claims_count", 0) or 0)
            rc_read = int(getattr(rc_ux, "readable_supers_count", 0) or 0)
            rc_px_ok = all(
                float(getattr(d, "rendered_px_1080p", 0.0) or 0.0) >= 30.0
                and bool(getattr(d, "readability_passed", False))
                for sc_c in list(getattr(rc_ux, "scene_clearances", None) or [])
                for d in list(getattr(sc_c, "disclaimers", None) or [])
            )
            if rc_blocked > 0 or rc_total <= 0 or rc_read < rc_total or not rc_px_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_legal_super_readability",
                    message=(
                        f"Legal disclaimer supers fail 1080p readability/hold UX gate "
                        f"(readable={rc_read}/{rc_total}, blocked={rc_blocked}, px_ok={rc_px_ok})."
                    ),
                    suggested_fix="Ensure legal super height >= 30.0px @ 1080p and hold duration >= Clearcast minimum.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_legal_super_readability",
                    message=f"Legal disclaimer super 1080p readability UX verified ({rc_read}/{rc_total} >= 30.0px, blocked={rc_blocked}).",
                ))

        pd_ux = getattr(bible, "master_power_dmx", None)
        if pd_ux is not None:
            pd_cols = int(getattr(pd_ux, "total_dmx_collisions", 0) or 0)
            pd_safe = bool(getattr(pd_ux, "all_phases_nec_safe", False))
            if pd_cols > 0 or not pd_safe:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_power_dmx_safety",
                    message=f"Set Power & DMX telemetry flagged issue (dmx_collisions={pd_cols}, nec_safe={pd_safe}).",
                    suggested_fix="Resolve DMX512 collisions and NEC 80% phase balance before production.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_power_dmx_safety",
                    message=f"Set Power & DMX telemetry verified (dmx_collisions={pd_cols}, nec_safe={pd_safe}).",
                ))

        # Verify PM-FEAT-049 (VFX Turnover Handles & Cap) & PM-FEAT-050 (COI/E&O & Wrap Variance) UX telemetry
        vt_ux = getattr(bible, "master_vfx_turnover", None)
        if vt_ux is not None:
            vt_handles = int(getattr(vt_ux, "default_handles_frames", 0) or 0)
            vt_missing_refs = int(getattr(vt_ux, "missing_reference_plates_count", 0) or 0)
            vt_budget_ok = bool(getattr(vt_ux, "within_aicp_vfx_budget", False))
            if vt_handles < 8 or vt_missing_refs > 0 or not vt_budget_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_vfx_turnover_readiness",
                    message=(
                        f"VFX Shot Turnover telemetry flagged issue (handles={vt_handles}f, "
                        f"missing_refs={vt_missing_refs}, within_aicp_vfx_budget={vt_budget_ok})."
                    ),
                    suggested_fix="Ensure >= 8f handles, complete reference plates, and vendor bid within AICP VFX cap.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_vfx_turnover_readiness",
                    message=f"VFX Shot Turnover telemetry verified (handles=+{vt_handles}f, missing_refs={vt_missing_refs}, within_budget={vt_budget_ok}).",
                ))

        iw_ux = getattr(bible, "master_insurance_wrap", None)
        if iw_ux is not None:
            iw_cleared = bool(getattr(iw_ux, "all_coi_eo_cleared", False))
            iw_blocks = int(getattr(iw_ux, "open_coi_blocks_count", 0) or 0)
            raw_ws = getattr(iw_ux, "wrap_status", WrapVarianceStatusEnum.WITHIN_CONTINGENCY)
            iw_status = str(getattr(raw_ws, "value", raw_ws) or "")
            if not iw_cleared or iw_blocks > 0 or iw_status == WrapVarianceStatusEnum.OVERRUN_HOLD.value:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_insurance_wrap_readiness",
                    message=(
                        f"Insurance COI & Wrap Variance telemetry flagged issue (coi_cleared={iw_cleared}, "
                        f"open_blocks={iw_blocks}, wrap_status={iw_status})."
                    ),
                    suggested_fix="Resolve open COI/E&O blocks and wrap cost overrun holds prior to shoot wrap.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_insurance_wrap_readiness",
                    message=f"Insurance COI & Wrap Variance telemetry verified (coi_cleared={iw_cleared}, wrap_status={iw_status}).",
                ))

        # Verify PM-FEAT-051 (Editorial Conform) & PM-FEAT-052 (Brand Safety Guardrails) UX telemetry
        ec_ux = getattr(bible, "master_editorial_conform", None)
        if ec_ux is not None:
            ec_locked = bool(getattr(ec_ux, "conform_locked", False))
            ec_drift = int(getattr(ec_ux, "max_drift_frames", 0) or 0)
            ec_profiles = list(getattr(ec_ux, "mezzanine_profiles", None) or [])
            if not ec_locked or ec_drift > 0 or not ec_profiles:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_editorial_conform_readiness",
                    message=(
                        f"Editorial Conform telemetry flagged issue (conform_locked={ec_locked}, "
                        f"max_drift_frames={ec_drift}, profiles={len(ec_profiles)})."
                    ),
                    suggested_fix="Lock editorial conform with 0-frame drift and complete multi-channel mezzanine profiles.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_editorial_conform_readiness",
                    message=(
                        f"Editorial Conform & Channel Trafficking telemetry verified "
                        f"(conform_locked={ec_locked}, drift={ec_drift}f, profiles={len(ec_profiles)})."
                    ),
                ))

        br_ux = getattr(bible, "master_brand_revision", None)
        if br_ux is not None:
            br_score = float(getattr(br_ux, "brand_safety_score", 0.0) or 0.0)
            br_blocks = int(getattr(br_ux, "blocking_violations_count", 0) or 0)
            if br_blocks > 0 or br_score < 90.0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_brand_revision_readiness",
                    message=(
                        f"Brand Safety & Revision telemetry flagged issue (brand_safety_score={br_score:.1f}, "
                        f"blocking_violations_count={br_blocks})."
                    ),
                    suggested_fix="Resolve blocking brand safety violations and restore brand_safety_score >= 90.0.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_brand_revision_readiness",
                    message=(
                        f"Brand Safety Guardrails & Revision telemetry verified "
                        f"(score={br_score:.1f}, blocking={br_blocks})."
                    ),
                ))

        # Verify PM-FEAT-053 (DCO Campaign Matrix) & PM-FEAT-054 (Audio AAF Turnover) UX telemetry
        dco_ux = getattr(bible, "master_dco_matrix", None)
        if dco_ux is not None:
            dco_cleared = bool(getattr(dco_ux, "all_variants_cleared", False))
            dco_blocked = int(getattr(dco_ux, "blocked_variants_count", 0) or 0)
            dco_total = int(getattr(dco_ux, "total_variants_count", 0) or 0)
            if not dco_cleared or dco_blocked > 0 or dco_total <= 0:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_dco_matrix_readiness",
                    message=(
                        f"DCO Campaign Matrix telemetry flagged issue (all_variants_cleared={dco_cleared}, "
                        f"blocked_variants_count={dco_blocked}, total_variants={dco_total})."
                    ),
                    suggested_fix="Clear all DCO variant holds and populate >= 1 trafficking variant.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_dco_matrix_readiness",
                    message=(
                        f"DCO Campaign Matrix & Variant Trafficking telemetry verified "
                        f"(variants={dco_total}, cleared={dco_cleared}, blocked={dco_blocked})."
                    ),
                ))

        at_ux = getattr(bible, "master_audio_turnover", None)
        if at_ux is not None:
            at_zero = bool(getattr(at_ux, "zero_drift_verified", False))
            at_handles = int(getattr(at_ux, "default_audio_handle_frames", 0) or 0)
            at_clips = int(getattr(at_ux, "total_bwf_clips", 0) or 0)
            if not at_zero or at_handles < 120:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_audio_turnover_readiness",
                    message=(
                        f"Audio AAF Turnover telemetry flagged issue (zero_drift_verified={at_zero}, "
                        f"default_audio_handle_frames={at_handles})."
                    ),
                    suggested_fix="Verify >=120f audio handles and zero-drift AAF/BWF turnover parity.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_audio_turnover_readiness",
                    message=(
                        f"Audio AAF Turnover & Picture-Lock Recon telemetry verified "
                        f"(handles=+{at_handles}f, zero_drift={at_zero}, bwf_clips={at_clips})."
                    ),
                ))

        # Verify PM-FEAT-055 (Equipment Rental & Truck-Pack) & PM-FEAT-056 (Casting/HMU & Turnaround) UX telemetry
        eq_ux = getattr(bible, "master_equipment_rental", None)
        if eq_ux is not None:
            eq_vig_ux = bool(getattr(eq_ux, "all_vignette_clear", False))
            eq_pkgs_ux = list(getattr(eq_ux, "scene_packages", None) or [])
            eq_pkg_vig_ok = all(bool(getattr(p, "vignette_clear", True)) for p in eq_pkgs_ux)
            eq_truck_pct = float(getattr(eq_ux, "truck_pack_utilization_pct", 0.0) or 0.0)
            eq_bays_ux = list(getattr(eq_ux, "truck_bays", None) or [])
            eq_bay_util_ok = all(float(getattr(b, "utilization_pct", 0.0) or 0.0) <= 100.0 for b in eq_bays_ux)
            if not eq_vig_ux or not eq_pkg_vig_ok or eq_truck_pct > 100.0 or not eq_bay_util_ok:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_equipment_rental_readiness",
                    message=(
                        f"Equipment Rental UX telemetry flagged issue (all_vignette_clear={eq_vig_ux}, "
                        f"pkg_vignette_ok={eq_pkg_vig_ok}, truck_pack_utilization_pct={eq_truck_pct:.1f}%)."
                    ),
                    suggested_fix="Ensure optical filter-tray vignette clearance and truck-bay payload utilization <= 100%.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_equipment_rental_readiness",
                    message=(
                        f"Equipment Rental & Truck-Pack UX telemetry verified "
                        f"(vignette_clear={eq_vig_ux}, truck_utilization={eq_truck_pct:.1f}% <= 100%, bays={len(eq_bays_ux)})."
                    ),
                ))

        cast_ux = getattr(bible, "master_casting_hmu", None)
        if cast_ux is not None:
            cast_turn_ux = bool(getattr(cast_ux, "turnaround_ok", False))
            cast_chair_ux = int(getattr(cast_ux, "hmu_max_chair_minutes", 0) or 0)
            cast_looks_ux = list(getattr(cast_ux, "hmu_looks", None) or [])
            cast_looks_turn_ok = all(
                bool(getattr(lk, "turnaround_ok", True)) and float(getattr(lk, "turnaround_hours", 12.0) or 0.0) >= 12.0
                for lk in cast_looks_ux
            )
            if not cast_turn_ux or not cast_looks_turn_ok or cast_chair_ux <= 0 or cast_chair_ux > 180:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_casting_hmu_readiness",
                    message=(
                        f"Casting/HMU UX telemetry flagged issue (turnaround_ok={cast_turn_ux}, "
                        f"looks_turnaround_ok={cast_looks_turn_ok}, hmu_max_chair_minutes={cast_chair_ux}m)."
                    ),
                    suggested_fix="Ensure >=12.0h turnaround across all HMU looks and 0 < hmu_max_chair_minutes <= 180.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_casting_hmu_readiness",
                    message=(
                        f"Casting/HMU Chair-Time & Turnaround UX telemetry verified "
                        f"(hmu_max_chair={cast_chair_ux}m, turnaround_ok={cast_turn_ux}, looks={len(cast_looks_ux)})."
                    ),
                ))

        # Verify PM-FEAT-057 (Temporal Identity & Drift QA) & PM-FEAT-058 (Crew Payroll & Walkie Comms) UX telemetry
        ti_ux = getattr(bible, "master_temporal_identity", None)
        if ti_ux is not None:
            ti_qa_ux = bool(getattr(ti_ux, "temporal_qa_passed", False))
            ti_sim_ux = float(getattr(ti_ux, "mean_identity_similarity", 0.0) or 0.0)
            ti_flick_ux = float(getattr(ti_ux, "max_flicker_index", 1.0) or 0.0)
            ti_anchors_ux = list(getattr(ti_ux, "anchor_budgets", None) or [])
            if not ti_qa_ux or ti_sim_ux < 0.85 or ti_flick_ux > 0.25 or not ti_anchors_ux:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_temporal_identity_readiness",
                    message=(
                        f"Temporal Identity UX telemetry flagged issue (qa_passed={ti_qa_ux}, "
                        f"mean_sim={ti_sim_ux:.3f}, max_flicker={ti_flick_ux:.3f}, anchors={len(ti_anchors_ux)})."
                    ),
                    suggested_fix="Ensure temporal_qa_passed=True, mean_identity_similarity >= 0.85, max_flicker_index <= 0.25, and bound anchors.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_temporal_identity_readiness",
                    message=(
                        f"Temporal Identity & Drift QA UX telemetry verified "
                        f"(mean_sim={ti_sim_ux:.3f}, max_flicker={ti_flick_ux:.3f}, anchors={len(ti_anchors_ux)})."
                    ),
                ))

        crew_ux = getattr(bible, "master_crew_payroll_comms", None)
        if crew_ux is not None:
            crew_turn_ux = bool(getattr(crew_ux, "all_turnaround_ok", False))
            crew_emg_ux = bool(getattr(crew_ux, "emergency_channel_aligned", False))
            crew_ch_ux = list(getattr(crew_ux, "walkie_channels", None) or [])
            crew_ot_ux = float(getattr(crew_ux, "overtime_share_pct", 0.0) or 0.0)
            if not crew_turn_ux or not crew_emg_ux or not crew_ch_ux:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_crew_payroll_comms_readiness",
                    message=(
                        f"Crew Payroll & Walkie Comms UX telemetry flagged issue (turnaround_ok={crew_turn_ux}, "
                        f"emergency_aligned={crew_emg_ux}, channels={len(crew_ch_ux)})."
                    ),
                    suggested_fix="Ensure crew turnaround_ok=True, emergency walkie channel alignment, and populated 16-ch grid.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_crew_payroll_comms_readiness",
                    message=(
                        f"Crew Overtime Waterfall & Walkie Comms UX telemetry verified "
                        f"(channels={len(crew_ch_ux)}, ot={crew_ot_ux:.1f}%, turnaround_ok={crew_turn_ux}, emg_aligned={crew_emg_ux})."
                    ),
                ))

        # Verify PM-FEAT-059 (Product Packshot Scale, OCR & PBR LookDev) & PM-FEAT-060 (Production Finance, Cashflow & Rebates) UX telemetry
        pk_ux = getattr(bible, "master_product_packshot", None)
        if pk_ux is not None:
            pk_ocr_ux = bool(getattr(pk_ux, "ocr_legibility_passed", False))
            pk_min_px_ux = float(getattr(pk_ux, "min_projected_label_px", 0.0) or 0.0)
            pk_drift_ux = float(getattr(pk_ux, "max_scale_drift_pct", 99.0) or 0.0)
            pk_skus_ux = list(getattr(pk_ux, "sku_catalog", None) or [])
            pk_shaders_ux = list(getattr(pk_ux, "pbr_shaders", None) or [])
            if not pk_ocr_ux or pk_min_px_ux < 18.0 or pk_drift_ux > 5.0 or not pk_skus_ux or not pk_shaders_ux:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_product_packshot_readiness",
                    message=(
                        f"Product Packshot Look-Dev UX telemetry flagged issue (ocr_passed={pk_ocr_ux}, "
                        f"min_px={pk_min_px_ux:.1f}px, max_drift={pk_drift_ux:.2f}%, skus={len(pk_skus_ux)}, shaders={len(pk_shaders_ux)})."
                    ),
                    suggested_fix="Ensure ocr_legibility_passed=True, min_projected_label_px >= 18.0, max_scale_drift_pct <= 5.0%, and populated SKUs/shaders.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_product_packshot_readiness",
                    message=(
                        f"Product Packshot Scale, OCR & PBR Look-Dev UX telemetry verified "
                        f"(skus={len(pk_skus_ux)}, shaders={len(pk_shaders_ux)}, min_px={pk_min_px_ux:.1f}px, max_drift={pk_drift_ux:.2f}%)."
                    ),
                ))

        fin_ux = getattr(bible, "master_production_finance", None)
        if fin_ux is not None:
            fin_liq_ux = bool(getattr(fin_ux, "liquidity_positive", False))
            fin_trough_ux = float(getattr(fin_ux, "min_cash_trough_usd", -1.0) or 0.0)
            fin_ms_ux = list(getattr(fin_ux, "milestones", None) or [])
            fin_pos_ux = list(getattr(fin_ux, "po_ledger", None) or [])
            if not fin_liq_ux or fin_trough_ux < 0.0 or not fin_ms_ux or not fin_pos_ux:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_production_finance_readiness",
                    message=(
                        f"Production Finance UX telemetry flagged issue (liquidity_ok={fin_liq_ux}, "
                        f"trough=${fin_trough_ux:,.2f}, milestones={len(fin_ms_ux)}, pos={len(fin_pos_ux)})."
                    ),
                    suggested_fix="Ensure liquidity_positive=True, min_cash_trough_usd >= 0.0, and populated 50/25/25 milestones and PO ledger.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_production_finance_readiness",
                    message=(
                        f"Production Finance, 50/25/25 Cashflow & Tax-Rebate UX telemetry verified "
                        f"(milestones={len(fin_ms_ux)}, pos={len(fin_pos_ux)}, trough=${fin_trough_ux:,.0f}, liquidity_ok={fin_liq_ux})."
                    ),
                ))

        # Verify PM-FEAT-061 (Stunt Rigging & Practical SFX Physics) & PM-FEAT-062 (Creative Attention & Visual Saliency) UX telemetry
        stunt_ux = getattr(bible, "master_stunt_sfx", None)
        if stunt_ux is not None:
            st_clr_ux = bool(getattr(stunt_ux, "all_physics_cleared", False))
            st_wll_ux = _v231_float_or_fail(getattr(stunt_ux, "min_wll_safety_factor", None), 0.0)
            st_haze_ux = _v231_float_or_fail(getattr(stunt_ux, "peak_haze_mg_m3", None), 99.0)
            st_sync_ux = _v231_float_or_fail(getattr(stunt_ux, "max_sync_tolerance_ms", None), 999.0)
            st_scs_ux = list(getattr(stunt_ux, "scene_specs", None) or [])
            st_rigs_ux = list(getattr(stunt_ux, "rigging_loads", None) or [])
            st_cues_ux = list(getattr(stunt_ux, "sfx_cues", None) or [])
            st_bad_sync_scenes_ux = [
                getattr(sp, "scene_number", "?")
                for sp in st_scs_ux
                if _v231_float_or_fail(getattr(sp, "sync_tolerance_ms", None), 999.0) > 20.0
            ]
            st_bad_sync_cues_ux = [
                getattr(cu, "cue_id", "CUE")
                for cu in st_cues_ux
                if _v231_float_or_fail(getattr(cu, "sync_tolerance_ms", None), 999.0) > 20.0
            ]
            if (
                not st_clr_ux
                or st_wll_ux < 10.0
                or st_haze_ux > 5.0
                or st_sync_ux > 20.0
                or bool(st_bad_sync_scenes_ux)
                or bool(st_bad_sync_cues_ux)
                or not st_rigs_ux
                or not st_cues_ux
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_stunt_sfx_readiness",
                    message=(
                        f"Stunt Rigging & Practical SFX UX telemetry flagged issue (cleared={st_clr_ux}, "
                        f"min_wll={st_wll_ux:.2f}x, peak_haze={st_haze_ux:.2f}mg/m3, max_sync={st_sync_ux:.1f}ms, "
                        f"bad_sync_scenes={st_bad_sync_scenes_ux}, bad_sync_cues={st_bad_sync_cues_ux}, rigs={len(st_rigs_ux)}, cues={len(st_cues_ux)})."
                    ),
                    suggested_fix="Ensure all_physics_cleared=True, min_wll_safety_factor >= 10.0x, peak_haze_mg_m3 <= 5.0, sync_tolerance_ms <= 20.0, and populated rigs/cues.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_stunt_sfx_readiness",
                    message=(
                        f"Stunt Rigging & Practical SFX Physics UX telemetry verified "
                        f"(rigs={len(st_rigs_ux)}, cues={len(st_cues_ux)}, min_wll={st_wll_ux:.1f}x, peak_haze={st_haze_ux:.2f}mg/m3, max_sync={st_sync_ux:.1f}ms)."
                    ),
                ))

        attn_ux = getattr(bible, "master_attention_saliency", None)
        if attn_ux is not None:
            at_clr_ux = bool(getattr(attn_ux, "all_attention_cleared", False))
            at_hook_ux = _v231_float_or_fail(getattr(attn_ux, "hook_3s_score", None), 0.0)
            at_fix_ux = _v231_float_or_fail(getattr(attn_ux, "mean_brand_fixation_pct", None), 0.0)
            at_clut_ux = _v231_float_or_fail(getattr(attn_ux, "max_cognitive_clutter_idx", None), 100.0)
            at_sac_ux = _v231_float_or_fail(getattr(attn_ux, "max_saccade_jump_norm", None), 9.0)
            at_sac_cap_ux = 0.25 if getattr(bible, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN else 0.45
            at_pts_ux = list(getattr(attn_ux, "fixation_points", None) or [])
            if (
                not at_clr_ux
                or at_hook_ux < 72.0
                or at_fix_ux < 22.0
                or at_clut_ux > 68.0
                or at_sac_ux > at_sac_cap_ux + 1e-6
                or not at_pts_ux
            ):
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.MEDIUM,
                    category="ux_attention_saliency_readiness",
                    message=(
                        f"Creative Attention & Visual Saliency UX telemetry flagged issue (cleared={at_clr_ux}, "
                        f"hook={at_hook_ux:.1f}, brand_fix={at_fix_ux:.1f}%, clutter={at_clut_ux:.1f}, "
                        f"saccade={at_sac_ux:.2f} vs cap {at_sac_cap_ux:.2f}, fixations={len(at_pts_ux)})."
                    ),
                    suggested_fix="Ensure all_attention_cleared=True, hook_3s_score >= 72.0, mean_brand_fixation_pct >= 22.0%, max_cognitive_clutter_idx <= 68.0, saccade within cap, and populated fixation hotspots.",
                ))
                score -= 1.0
            else:
                findings.append(CouncilFinding(
                    severity=CouncilFindingSeverity.INFO,
                    category="ux_attention_saliency_readiness",
                    message=(
                        f"Creative Attention, Visual Saliency & ABCD UX telemetry verified "
                        f"(fixations={len(at_pts_ux)}, hook={at_hook_ux:.1f}, brand_fix={at_fix_ux:.1f}%, clutter={at_clut_ux:.1f}, saccade={at_sac_ux:.2f})."
                    ),
                ))

        score = max(0.0, min(25.0, round(score, 2)))
        summary = f"UX Designer review completed with score {score}/25.0."
        return PersonaReviewResult(
            persona=CouncilPersona.COUNCIL_UX_DESIGNER,
            score=score,
            findings=findings,
            summary=summary,
        )

    def generate_markdown_report(self, report: ProductCouncilReport) -> str:
        """Formats the ProductCouncilReport as a publication-ready Markdown document."""
        status_badge = "PASSED" if report.passed else "FAILED"
        lines = [
            f"# Product Council Audit Report: {report.project_title}",
            "",
            f"**Version**: {report.version} | **Timestamp**: `{report.timestamp}`",
            f"**Overall Score**: **`{report.overall_score} / 100.0`** | **Status**: **{status_badge}**",
            f"**Critical Findings**: {report.critical_findings_count}",
            "",
            "## Persona Scorecard",
            "",
            "| Persona | Role | Score (/25) | Findings Count | Summary |",
            "| :--- | :--- | :---: | :---: | :--- |",
        ]

        role_map = {
            CouncilPersona.COUNCIL_FDE: "Forward Deployed Engineer (Schema & Delivery)",
            CouncilPersona.COUNCIL_AGENT_ENGINEER: "Agent Engineer (7-Point Prompts & Models)",
            CouncilPersona.COUNCIL_STRATEGIST: "Creative Strategist (Domain & Invariants)",
            CouncilPersona.COUNCIL_UX_DESIGNER: "UX & Visual Continuity (ViewBox & Safe Guides)",
        }

        for rev in report.reviews:
            role = role_map.get(rev.persona, rev.persona.value)
            lines.append(
                f"| `{rev.persona.value}` | {role} | **{rev.score:.1f}** | {len(rev.findings)} | {rev.summary} |"
            )

        lines.extend([
            "",
            "## Findings & Action Items",
            "",
        ])

        if not any(r.findings for r in report.reviews):
            lines.append("No findings or defects identified. All criteria met with highest honors.")
        else:
            for rev in report.reviews:
                if not rev.findings:
                    continue
                lines.append(f"### {rev.persona.value.upper()}")
                for f in rev.findings:
                    badge = f"[{f.severity.value.upper()}]"
                    lines.append(f"- {badge} **{f.category}**: {f.message}")
                    if f.suggested_fix:
                        lines.append(f"  - *Suggested Fix*: {f.suggested_fix}")
                lines.append("")

        if report.pm_recommendations:
            lines.extend([
                "## Senior Product Manager Roadmap & Feature Inspection",
                "",
                f"> **Persona (`{CouncilPersona.PRODUCT_MANAGER.value}`)**: *{report.pm_persona_prompt}*",
                "",
                "| ID | Priority | Status | Feature Title | Target Modules |",
                "| :--- | :---: | :---: | :--- | :--- |",
            ])
            for feat in report.pm_recommendations:
                mods = ", ".join(f"`{m}`" for m in feat.target_modules)
                lines.append(
                    f"| `{feat.feature_id}` | **{feat.priority}** | `{feat.status}` | **{feat.title}**: {feat.proposed_solution} | {mods} |"
                )
            lines.append("")

        if report.recommendations:
            lines.extend([
                "## Recommendations",
                "",
            ])
            for rec in report.recommendations:
                lines.append(f"1. {rec}")
            lines.append("")

        return "\n".join(lines)

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """ADK 2.0 Agent invocation hook."""
        bundle_or_bible = context.get("bundle") or context.get("bible")
        out_dir = context.get("output_dir")
        auto_heal = context.get("auto_heal", True)
        report = self.audit(bundle_or_bible, output_dir=out_dir, auto_heal=auto_heal)
        context["council_report"] = report
        return context
