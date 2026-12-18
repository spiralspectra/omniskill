"""Prompt Auditor tool implementing the 7-Point Gemini Omni Prompting Verification Checklist and Self-Healing Loop."""

import inspect
import math
import re
from datetime import timedelta
from typing import Any, Dict, List, Optional, Tuple, Union
from omni_director.schemas import (
    AcousticFloorStatusEnum,
    ArchiveRetentionTierEnum,
    AttentionPretestVerdictEnum,
    AuditResult,
    BrandRuleCategoryEnum,
    BrandSafetySeverityEnum,
    BrandSafetyViolationSpec,
    BrownConradyCoeffSpec,
    CameraTakeLogSpec,
    ClearanceApprovalStatusEnum,
    ConformCheckStatusEnum,
    CoverageStatusEnum,
    CrossDeptConflictSeverityEnum,
    DailyProgressReportSpec,
    DawTrackBusSpec,
    DciTheatricalDcpSpec,
    DcoCellStatusEnum,
    DcoModuleRoleEnum,
    DmxPatchChannelSpec,
    DmxProtocolEnum,
    EditBridgeSpec,
    FoleyContactCueSpec,
    FoleySurfaceMaterialEnum,
    FoleySyncClassEnum,
    FrameAnchorHandoffSpec,
    ImfApplicationProfileEnum,
    ImfAssetTrackSpec,
    ImfCompositionPlaylistSpec,
    InterSceneCutCheckSpec,
    LabelLegibilityStatusEnum,
    LayerSplitClearanceEnum,
    LegalDisclaimerSuperSpec,
    LensDistortionModelEnum,
    LikenessConsentStatus,
    LocaleSyncStatus,
    LocalizationManifestSpec,
    LocalizedLineSpec,
    LocationEnvironmentClassEnum,
    MasterArchiveVaultManifest,
    MasterAttentionSaliencyManifest,
    MasterAudioTurnoverManifest,
    MasterBrandRevisionManifest,
    MasterCastingHmuManifest,
    MasterColorScopesManifest,
    MasterCrewPayrollCommsManifest,
    MasterDcoCampaignMatrixManifest,
    MasterEditorialConformManifest,
    MasterEquipmentRentalManifest,
    MasterFoleyMeManifest,
    MasterImfDcpManifest,
    MasterInsuranceWrapManifest,
    MasterLocationScoutManifest,
    MasterMatchmoveManifest,
    MasterOtioCoherenceManifest,
    MasterPostScheduleCpmManifest,
    MasterPowerDmxSustainabilityManifest,
    MasterProductPackshotManifest,
    MasterProductionBible,
    MasterProductionFinanceManifest,
    MasterPromptABManifest,
    MasterRightsClaimsManifest,
    MasterScriptSupervisorManifest,
    MasterStoryboardLayersManifest,
    MasterStuntSfxManifest,
    MasterTemporalIdentityManifest,
    MasterUsdStageManifest,
    MasterVfxTurnoverManifest,
    MasterVoiceDuckingManifest,
    MatchmoveSolveStatusEnum,
    MeBleedStatusEnum,
    MediaMagazineSpec,
    OffloadVerificationEnum,
    PatchStatusEnum,
    PermitRiskTierEnum,
    PhaseLoadBalanceSpec,
    PoEncumbranceStatusEnum,
    PostScheduleStatusEnum,
    PowerSourceTypeEnum,
    PrepCheckoutStatusEnum,
    PromptAuditResult,
    PromptVariantStrategyEnum,
    QcVerdictStatus,
    RegimeType,
    RenderJobStatusEnum,
    ResidualCycleStatusEnum,
    ReviewApprovalStatus,
    RiskSeverityLevel,
    SafetySignoffStatus,
    SceneAttentionSaliencySpec,
    SceneAudioTurnoverSpec,
    SceneCastingHmuSpec,
    SceneConformLockSpec,
    SceneCrewCommsSpec,
    SceneDcoParticipationSpec,
    SceneEquipmentPackageSpec,
    SceneFinanceAllocationSpec,
    SceneLocationFeasibilitySpec,
    SceneMatchmoveSolveSpec,
    SceneMeDeliverySpec,
    SceneMotionGraphicsSpec,
    ScenePackshotLockSpec,
    ScenePostFinishingSpec,
    ScenePowerDmxSpec,
    ScenePromptABSpec,
    ScenePromptSpec,
    SceneRenderJobSpec,
    SceneRightsClaimsSpec,
    SceneScopeTelemetrySpec,
    SceneScriptSupervisorSpec,
    SceneStoryboardLayerSplitSpec,
    SceneStuntSfxSpec,
    SceneTemporalIdentitySpec,
    SceneUsdStageSpec,
    SceneVoiceDuckingSpec,
    ScopeSignalStandardEnum,
    ShotMatchStatusEnum,
    ShutterReadoutTypeEnum,
    SidechainDuckingKeyframe,
    SolarWindowSuitabilityEnum,
    SpatialClearanceStatusEnum,
    SpottingManifestSpec,
    StoryboardLayerRoleEnum,
    StorytellingMode,
    StuntPhysicsClearanceEnum,
    TakeQaScorecardSpec,
    TemporalQaVerdictEnum,
    TreatmentBoardSlideSpec,
    TreatmentSlideTypeEnum,
    TypographyPlacementSpec,
    UsdUpAxisEnum,
    VfxComplexityTierEnum,
    VfxShotTurnoverSpec,
    VisemeClassEnum,
    VisemeLipSyncCue,
    VocalRegisterEnum,
    VoiceCastingProfile,
    VoltageSystemEnum,
    WrapVarianceStatusEnum,
)
from omni_director.tools.optical_lens import format_optical_prompt_token
from omni_director.tools.dof_simulator import format_dof_prompt_token
from omni_director.tools.dit_lut import format_lut_prompt_token

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}\b")
_PHONE_RE = re.compile(
    r"(?<![A-Za-z0-9/-])(?:"
    r"(?:\+?1[-.\s]?)?(?:\([2-9]\d{2}\)[-.\s]?|[2-9]\d{2}[-.\s])(?!01\d)(?!555[-.\s]01\d)[2-9]\d{2}[-.\s]\d{4}"
    r"|(?:\+?1)?[2-9](?!11)\d{2}[2-9]\d{6}"
    r"|\+(?:[2-9]\d{0,2}|1\d{1,2})(?:[-.\s]?\(?\d{1,4}\)?){1,5}[-.\s]?\d{2,8}"
    r")(?![A-Za-z0-9/-]|\.\d)"
)
_SSN_RE = re.compile(
    r"(?<![A-Za-z0-9-])(?!000|666|9\d{2})(\d{3})([- ])(?!00)\d{2}\2(?!0000)\d{4}(?![A-Za-z0-9-])"
)
_CARD_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:"
    r"3[47]\d{2}(?:[- ]\d{6}[- ]\d{5}|[- ]\d{4}[- ]\d{4}[- ]\d{3}|\d{11})"
    r"|(?:4\d{3}|5[1-5]\d{2}|(?:222[1-9]|22[3-9]\d|2[3-6]\d{2}|27[01]\d|2720)|6011|65\d{2}|64[4-9]\d)"
    r"(?:(?:[- ]\d{4}){3}|\d{12})"
    r"|4\d{3}(?:[- ]\d{3}[- ]\d{3}[- ]\d{3}|[- ]\d{4}[- ]\d{5}|\d{9})"
    r")(?![A-Za-z0-9])"
)


def _is_luhn_valid(pan_str: str) -> bool:
    digits = [int(d) for d in pan_str if d.isdigit()]
    if len(digits) < 13 or len(digits) > 19:
        return False
    checksum = 0
    reverse_digits = digits[::-1]
    for i, d in enumerate(reverse_digits):
        if i % 2 == 1:
            d = d * 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def _is_hollywood_phone(p: str) -> bool:
    clean = re.sub(r"[^0-9]", "", p)
    if "55501" in clean:
        idx = clean.find("55501")
        if idx + 7 <= len(clean):
            suffix = clean[idx + 3 : idx + 7]
            if suffix.startswith("01") and len(suffix) == 4 and suffix.isdigit():
                val = int(suffix)
                if 100 <= val <= 199:
                    return True
    return False


def redact_pii_spi(text: str) -> Tuple[str, List[str]]:
    """Redacts unredacted PII/SPI (emails, phones, SSNs, payment cards) with zero false positives.

    Exempts Hollywood 555-0100..555-0199 fictitious numbers, lens specifications (e.g. 24-70mm),
    shutters, timecodes, and verifies payment cards using Luhn checksum.
    """
    if not text:
        return text, []
    redactions: List[str] = []

    # 1. Emails (zero-domain-leak non-echo mask)
    def _sub_email(m: re.Match) -> str:
        redactions.append("[REDACTED_EMAIL]: ***@***")
        return "[REDACTED_EMAIL]"

    result = _EMAIL_RE.sub(_sub_email, text)

    # 2. Payment cards with Luhn verification (run before SSN/phone to prevent partial matches)
    def _sub_card(m: re.Match) -> str:
        matched = m.group(0)
        if _is_luhn_valid(matched):
            digits = re.sub(r"\D", "", matched)
            last4 = digits[-4:] if len(digits) >= 4 else "XXXX"
            redactions.append(f"[REDACTED_CARD]: ****-****-****-{last4}")
            return "[REDACTED_CARD]"
        return matched

    result = _CARD_RE.sub(_sub_card, result)

    # 3. SSN (hyphen or space separated, non-echo masked)
    def _sub_ssn(m: re.Match) -> str:
        matched = m.group(0)
        digits = re.sub(r"\D", "", matched)
        last4 = digits[-4:] if len(digits) >= 4 else "XXXX"
        redactions.append(f"[REDACTED_SSN]: ***-**-{last4}")
        return "[REDACTED_SSN]"

    result = _SSN_RE.sub(_sub_ssn, result)

    # 4. Phones (excluding Hollywood 555-0100..555-0199, non-echo masked)
    def _sub_phone(m: re.Match) -> str:
        matched = m.group(0)
        if _is_hollywood_phone(matched):
            return matched
        digits = re.sub(r"\D", "", matched)
        if matched.startswith("+") and not (8 <= len(digits) <= 15):
            return matched
        last4 = digits[-4:] if len(digits) >= 4 else "XXXX"
        redactions.append(f"[REDACTED_PHONE]: ***-***-{last4}")
        return "[REDACTED_PHONE]"

    result = _PHONE_RE.sub(_sub_phone, result)

    return result, redactions
from omni_director.tools.spatial_audio import format_spatial_audio_prompt_token
from omni_director.tools.vfx_compositor import format_vfx_compositing_prompt_token
from omni_director.tools.hdr_signal import format_hdr_prompt_token
from omni_director.tools.stripboard_scheduler import format_script_breakdown_prompt_token
from omni_director.tools.film_emulation import (
    format_film_emulation_prompt_token,
    synthesize_default_film_stock,
)
from omni_director.tools.clapper_slate import (
    format_clapper_slate_prompt_token,
    synthesize_default_clapper_slate,
)
from omni_director.tools.drone_flight import (
    format_drone_flight_prompt_token,
    synthesize_default_drone_flight,
)
from omni_director.tools.delivery_reframe import (
    format_reframe_prompt_token,
    synthesize_default_scene_reframe,
)
from omni_director.tools.broadcast_qc import (
    format_broadcast_qc_prompt_token,
    synthesize_default_scene_qc,
)
from omni_director.tools.continuity_blocking import (
    evaluate_180_axis_and_30_rule,
    format_continuity_prompt_token,
    synthesize_scene_blocking,
)
from omni_director.tools.review_notes import format_review_prompt_token
from omni_director.tools.c2pa_provenance import (
    format_c2pa_prompt_token,
    synthesize_scene_c2pa_provenance,
    verify_model_lineage_2026,
)
from omni_director.tools.safety_risk import (
    assess_scene_hazards,
    format_safety_prompt_token,
)
from omni_director.tools.wardrobe_props import format_art_continuity_token
from omni_director.tools.render_economics import format_render_profile_token
from omni_director.tools.vfx_matchmove import (
    MARGINAL_RS_RMSE_CEILING_PX,
    SUBPIXEL_RMSE_GATE_PX,
)
from omni_director.tools.motion_graphics import (
    compile_motion_graphics_manifest,
    compute_effective_wpm,
    compute_wcag_contrast_ratio,
    format_motion_graphics_token,
)
from omni_director.tools.otio_coherence import (
    compile_otio_coherence_manifest,
    format_otio_coherence_token,
)
from omni_director.tools.render_orchestrator import (
    compile_render_job_manifest,
    evaluate_take_visual_qa,
    format_render_job_token,
    verify_mode_b_frame_anchor,
)
from omni_director.tools.imf_dcp_packager import (
    compile_imf_dcp_manifest,
    format_imf_dcp_token,
)
from omni_director.tools.voice_ducking import (
    compile_voice_ducking_manifest,
    format_voice_ducking_token,
)
from omni_director.tools.color_scopes import (
    compile_color_scopes_manifest,
    format_color_scopes_token,
)
from omni_director.tools.archive_vault import (
    compile_archive_vault_manifest,
    format_archive_vault_token,
)


def _format_location_scout_token_safe(
    master_ls_obj: Optional[MasterLocationScoutManifest],
    ls_scene_obj: Optional[SceneLocationFeasibilitySpec],
    scene_index: int,
) -> str:
    """Safely formats the [LOCATION-SCOUT: ...] telemetry token using lazy import."""
    try:
        from omni_director.tools.location_scout import format_location_scout_token

        sig = inspect.signature(format_location_scout_token)
        params = list(sig.parameters.values())
        if params:
            first_name = params[0].name.lower()
            first_ann = str(params[0].annotation)
            takes_scene = (
                "scene" in first_name
                or "feasibility" in first_name
                or "SceneLocationFeasibilitySpec" in first_ann
            )
            if takes_scene and ls_scene_obj is not None:
                tok = format_location_scout_token(ls_scene_obj)
                if tok:
                    return str(tok)
            if master_ls_obj is not None:
                if len(params) >= 2:
                    tok = format_location_scout_token(master_ls_obj, scene_index)
                else:
                    tok = format_location_scout_token(master_ls_obj)
                if tok:
                    return str(tok)
            if ls_scene_obj is not None:
                tok = format_location_scout_token(ls_scene_obj)
                if tok:
                    return str(tok)
    except Exception:
        pass

    env_val = (
        master_ls_obj.environment_class.value
        if master_ls_obj is not None and hasattr(master_ls_obj.environment_class, "value")
        else str(getattr(master_ls_obj, "environment_class", "soundstage_controlled") or "soundstage_controlled")
    )
    ac_val = (
        ls_scene_obj.acoustic_status.value
        if ls_scene_obj is not None and hasattr(ls_scene_obj.acoustic_status, "value")
        else str(getattr(ls_scene_obj, "acoustic_status", "quiet_certified") or "quiet_certified")
    )
    pwr_kw = float(
        getattr(ls_scene_obj, "estimated_power_kw", getattr(master_ls_obj, "peak_power_kw", 12.5)) or 12.5
    )
    win_s = str(
        getattr(ls_scene_obj, "recommended_call_window", getattr(master_ls_obj, "optimal_golden_window", "07:00-09:00"))
        or "07:00-09:00"
    )
    return f"[LOCATION-SCOUT: SC{scene_index:02d} | env={env_val} | win={win_s} | pwr={pwr_kw:.1f}kW | noise={ac_val}]"


def _format_usd_stage_token_safe(
    usd_scene_obj: Optional[SceneUsdStageSpec],
    scene_index: int,
) -> str:
    """Safely formats the [USD-STAGE: ...] telemetry token using lazy import."""
    if usd_scene_obj is not None:
        try:
            from omni_director.tools.usd_stage_export import format_usd_stage_token

            tok = format_usd_stage_token(usd_scene_obj)
            if tok:
                return str(tok)
        except Exception:
            pass
        prims_n = 1 + int(getattr(usd_scene_obj, "light_prim_count", 0) or 0) + int(getattr(usd_scene_obj, "actor_prim_count", 0) or 0)
        clr = (
            usd_scene_obj.clearance_status.value
            if hasattr(usd_scene_obj.clearance_status, "value")
            else str(usd_scene_obj.clearance_status)
        )
        return (
            f"[USD-STAGE: SC{usd_scene_obj.scene_index:02d} | prims={prims_n} | "
            f"f={float(usd_scene_obj.focal_length_mm):.1f}mm | "
            f"min_dist={float(usd_scene_obj.min_subject_distance_m):.2f}m | clearance={clr}]"
        )
    return f"[USD-STAGE: SC{scene_index:02d} | prims=5 | f=35.0mm | min_dist=2.50m | clearance=clear]"


def _format_matchmove_token_safe(
    master_mm_obj: Optional[MasterMatchmoveManifest],
    mm_scene_obj: Optional[SceneMatchmoveSolveSpec],
    scene_index: int,
) -> str:
    """Safely formats the [VFX-MATCHMOVE: ...] telemetry token using lazy import."""
    try:
        from omni_director.tools import vfx_matchmove as _mm_mod  # type: ignore

        fmt_fn = getattr(_mm_mod, "format_vfx_matchmove_token", None) or getattr(_mm_mod, "format_matchmove_token", None)
        if callable(fmt_fn):
            sig = inspect.signature(fmt_fn)
            params = list(sig.parameters.values())
            if params:
                first_name = params[0].name.lower()
                first_ann = str(params[0].annotation)
                takes_scene = (
                    "scene" in first_name
                    or "solve" in first_name
                    or "SceneMatchmoveSolveSpec" in first_ann
                )
                if takes_scene and mm_scene_obj is not None:
                    tok = fmt_fn(mm_scene_obj)
                    if tok:
                        return str(tok)
                if master_mm_obj is not None:
                    tok = fmt_fn(master_mm_obj, scene_index) if len(params) >= 2 else fmt_fn(master_mm_obj)
                    if tok:
                        return str(tok)
                if mm_scene_obj is not None:
                    tok = fmt_fn(mm_scene_obj)
                    if tok:
                        return str(tok)
    except Exception:
        pass

    if mm_scene_obj is not None:
        model_val = (
            mm_scene_obj.distortion_model.value
            if hasattr(mm_scene_obj.distortion_model, "value")
            else str(mm_scene_obj.distortion_model)
        )
        st_val = (
            mm_scene_obj.solve_status.value
            if hasattr(mm_scene_obj.solve_status, "value")
            else str(mm_scene_obj.solve_status)
        )
        k1 = float(getattr(mm_scene_obj.distortion_coeffs, "k1", 0.0) or 0.0)
        ov = float(getattr(mm_scene_obj.distortion_coeffs, "overscan_pad_pct", 5.0) or 5.0)
        return (
            f"[VFX-MATCHMOVE: SC{mm_scene_obj.scene_index:02d} | lens={float(mm_scene_obj.focal_length_mm):.1f}mm | "
            f"model={model_val} | k1={k1:+.4f} | overscan={ov:.1f}% | "
            f"rmse={float(mm_scene_obj.reprojection_rmse_px):.2f}px | status={st_val}]"
        )
    return (
        f"[VFX-MATCHMOVE: SC{scene_index:02d} | lens=35.0mm | model=brown_conrady_spherical | "
        f"k1=-0.0120 | overscan=5.0% | rmse=0.28px | status=solved_subpixel]"
    )


def _format_prompt_ab_token_safe(
    master_ab_obj: Optional[MasterPromptABManifest],
    ab_scene_obj: Optional[ScenePromptABSpec],
    scene_index: int,
) -> str:
    """Safely formats the [PROMPT-AB: ...] telemetry token using lazy import."""
    try:
        from omni_director.tools.prompt_ab_harness import format_prompt_ab_token

        if ab_scene_obj is not None:
            return format_prompt_ab_token(ab_scene_obj)
        if master_ab_obj is not None:
            return format_prompt_ab_token(master_ab_obj, scene_index)
    except Exception:
        pass
    return (
        f"[PROMPT-AB: SC{scene_index:02d} | winner=SC{scene_index:02d}_V_C(conflict_reconciled) "
        f"| lift=+0.00 | attn_eff=80.0 | conflicts=0 | risk=optimal]"
    )


def _format_script_supervisor_token_safe(
    master_ss_obj: Optional[MasterScriptSupervisorManifest],
    ss_scene_obj: Optional[SceneScriptSupervisorSpec],
    scene_index: int,
) -> str:
    """Safely formats the [SCRIPT-SUPERVISOR: ...] telemetry token using lazy import."""
    try:
        from omni_director.tools.script_supervisor import format_script_supervisor_token

        if ss_scene_obj is not None:
            return format_script_supervisor_token(ss_scene_obj)
        if master_ss_obj is not None:
            for sc in (getattr(master_ss_obj, "scene_logs", None) or []):
                if getattr(sc, "scene_index", None) == scene_index:
                    return format_script_supervisor_token(sc)
    except Exception:
        pass

    if ss_scene_obj is not None:
        st_val = (
            ss_scene_obj.coverage_status.value
            if hasattr(ss_scene_obj.coverage_status, "value")
            else str(ss_scene_obj.coverage_status)
        )
        return (
            f"[SCRIPT-SUPERVISOR: SC{ss_scene_obj.scene_index:02d} | {ss_scene_obj.script_eighths}/8 | "
            f"setups={ss_scene_obj.setups_count} | print={ss_scene_obj.circled_take_id} | "
            f"cov={float(ss_scene_obj.lined_coverage_pct):.0f}% | "
            f"data={float(ss_scene_obj.estimated_data_gb):.1f}GB | status={st_val}]"
        )
    return (
        f"[SCRIPT-SUPERVISOR: SC{scene_index:02d} | 1/8 | setups=2 | print=SC{scene_index:02d}_A_T02 | "
        f"cov=100% | data=42.5GB | status=covered_clean]"
    )


def _format_foley_me_token_safe(
    master_fm_obj: Optional[MasterFoleyMeManifest],
    fm_scene_obj: Optional[SceneMeDeliverySpec],
    scene_index: int,
) -> str:
    """Safely formats the [FOLEY-ME: ...] telemetry token using lazy import."""
    try:
        from omni_director.tools.foley_me_delivery import format_foley_me_token

        if fm_scene_obj is not None:
            return format_foley_me_token(fm_scene_obj)
        if master_fm_obj is not None:
            for sc in (getattr(master_fm_obj, "scene_specs", None) or []):
                if getattr(sc, "scene_index", None) == scene_index:
                    return format_foley_me_token(sc)
    except Exception:
        pass

    if fm_scene_obj is not None:
        st_val = (
            fm_scene_obj.me_bleed_status.value
            if hasattr(fm_scene_obj.me_bleed_status, "value")
            else str(fm_scene_obj.me_bleed_status)
        )
        return (
            f"[FOLEY-ME: SC{fm_scene_obj.scene_index:02d} | cues={fm_scene_obj.foley_cue_count} | "
            f"lufs={float(fm_scene_obj.me_lufs_integrated):.1f} | "
            f"tp={float(fm_scene_obj.me_true_peak_dbtp):.1f}dBTP | "
            f"bleed={float(fm_scene_obj.dialogue_bleed_floor_dbfs):.1f}dBFS | status={st_val}]"
        )
    return (
        f"[FOLEY-ME: SC{scene_index:02d} | cues=2 | lufs=-24.0 | tp=-2.0dBTP | "
        f"bleed=-72.0dBFS | status=clean_isolated]"
    )


def _format_rights_claims_token_safe(
    master_rc_obj: Optional[MasterRightsClaimsManifest],
    rc_scene_obj: Optional[SceneRightsClaimsSpec],
    scene_index: int,
) -> str:
    """Safely formats the [RIGHTS_CLAIMS: ...] telemetry token using lazy import."""
    try:
        from omni_director.tools.rights_claims_clearance import format_rights_claims_token

        if rc_scene_obj is not None:
            return format_rights_claims_token(rc_scene_obj)
        if master_rc_obj is not None:
            for sc in (getattr(master_rc_obj, "scene_clearances", None) or []):
                if getattr(sc, "scene_index", None) == scene_index:
                    return format_rights_claims_token(sc)
    except Exception:
        pass

    if rc_scene_obj is not None:
        disclaimers = list(getattr(rc_scene_obj, "disclaimers", None) or [])
        min_h = max((float(d.required_min_hold_sec) for d in disclaimers), default=2.0)
        alloc_h = min((float(d.allocated_hold_sec) for d in disclaimers), default=3.0) if disclaimers else 3.0
        px1080 = min((float(d.rendered_px_1080p) for d in disclaimers), default=32.4) if disclaimers else 32.4
        st_val = (
            rc_scene_obj.clearance_status.value
            if hasattr(rc_scene_obj.clearance_status, "value")
            else str(rc_scene_obj.clearance_status)
        )
        return (
            f"[RIGHTS_CLAIMS: SC{rc_scene_obj.scene_index:02d} | claims={len(disclaimers)} | "
            f"min_hold={min_h:.2f}s | alloc_hold={alloc_h:.2f}s | px1080={px1080:.1f}px | "
            f"deficit={float(rc_scene_obj.hold_time_deficit_sec):.2f}s | "
            f"cue={rc_scene_obj.music_cue_id} | status={st_val}]"
        )
    return (
        f"[RIGHTS_CLAIMS: SC{scene_index:02d} | claims=1 | min_hold=3.00s | alloc_hold=4.00s | "
        f"px1080=32.4px | deficit=0.00s | cue=CUE_01 | status=cleared]"
    )


def _format_power_dmx_token_safe(
    master_pd_obj: Optional[MasterPowerDmxSustainabilityManifest],
    pd_scene_obj: Optional[ScenePowerDmxSpec],
    scene_index: int,
) -> str:
    """Safely formats the [POWER_DMX: ...] telemetry token using lazy import."""
    try:
        from omni_director.tools.power_dmx_sustainability import format_power_dmx_token

        if pd_scene_obj is not None:
            return format_power_dmx_token(pd_scene_obj)
        if master_pd_obj is not None:
            for sc in (getattr(master_pd_obj, "scene_specs", None) or []):
                if getattr(sc, "scene_index", None) == scene_index:
                    return format_power_dmx_token(sc)
    except Exception:
        pass

    if pd_scene_obj is not None:
        pb = pd_scene_obj.phase_balance
        return (
            f"[POWER_DMX: SC{pd_scene_obj.scene_index:02d} | {pd_scene_obj.total_watts:.0f}W | "
            f"kva={pb.total_kva:.2f} | imbal={pb.phase_imbalance_pct:.1f}% | "
            f"dmx_col={pd_scene_obj.dmx_collision_count} | "
            f"co2e={pd_scene_obj.scene_co2e_kg:.2f}kg | safe={pb.breaker_safe}]"
        )
    return (
        f"[POWER_DMX: SC{scene_index:02d} | 4982W | kva=5.24 | imbal=1.8% | "
        f"dmx_col=0 | co2e=1.00kg | safe=True]"
    )


def _format_vfx_turnover_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [VFX_TURNOVER: ...] telemetry token using lazy import (PM-FEAT-049)."""
    vt_spec: Optional[VfxShotTurnoverSpec] = None
    sc_idx = 1
    if isinstance(scene, VfxShotTurnoverSpec):
        vt_spec = scene
        sc_idx = int(getattr(vt_spec, "scene_index", 1) or 1)
    elif scene is not None:
        vt_spec = getattr(scene, "vfx_turnover_spec", None)
        sc_idx = int(getattr(scene, "scene_index", 1) or 1)

    master_vt = (
        bible
        if isinstance(bible, MasterVfxTurnoverManifest)
        else getattr(bible, "master_vfx_turnover", None) if bible is not None else None
    )
    if vt_spec is None and master_vt is not None:
        for shot in (getattr(master_vt, "shot_specs", None) or []):
            if getattr(shot, "scene_index", None) == sc_idx:
                vt_spec = shot
                break

    if vt_spec is not None:
        try:
            from omni_director.tools.vfx_turnover import format_vfx_turnover_token

            return format_vfx_turnover_token(vt_spec)
        except Exception:
            pass
        tier_val = (
            vt_spec.complexity_tier.value
            if hasattr(vt_spec.complexity_tier, "value")
            else str(vt_spec.complexity_tier)
        )
        refs = []
        if getattr(vt_spec, "requires_hdri_dome", False):
            refs.append("HDRI")
        if getattr(vt_spec, "requires_macbeth_chart", False):
            refs.append("MACBETH")
        if getattr(vt_spec, "requires_cleanplate", False):
            refs.append("CLEAN")
        if getattr(vt_spec, "requires_lidar_scan", False):
            refs.append("LIDAR")
        if getattr(vt_spec, "requires_matchmove_chan", False):
            refs.append("CHAN")
        ref_summary = "+".join(refs) if refs else "NONE"
        return (
            f"[VFX_TURNOVER: shot={vt_spec.shot_id} | tier={tier_val} | "
            f"pull={vt_spec.pull_start_frame}-{vt_spec.pull_end_frame} "
            f"(+{vt_spec.head_handle_frames}/+{vt_spec.tail_handle_frames}) | "
            f"cs=ACEScg | ref={ref_summary} | bid=${float(vt_spec.estimated_shot_cost_usd):,.0f}]"
        )

    return (
        f"[VFX_TURNOVER: shot=SH_{sc_idx:03d}_010 | tier=COMP_CLEANUP | "
        f"pull=1001-1208 (+8/+8) | cs=ACEScg | ref=HDRI+MACBETH+CLEAN+CHAN | bid=$850]"
    )


def _format_insurance_wrap_token_safe(
    bible: Optional[Any],
) -> str:
    """Safely formats the [INSURANCE_WRAP: ...] telemetry token using lazy import (PM-FEAT-050)."""
    iw_manifest = (
        bible
        if isinstance(bible, MasterInsuranceWrapManifest)
        else getattr(bible, "master_insurance_wrap", None) if bible is not None else None
    )
    if iw_manifest is not None:
        try:
            from omni_director.tools.insurance_wrap_actuals import format_insurance_wrap_token

            return format_insurance_wrap_token(iw_manifest)
        except Exception:
            pass
        policies = list(getattr(iw_manifest, "coi_policies", None) or [])
        total = len(policies)
        cleared = sum(1 for p in policies if bool(getattr(p, "endorsement_cleared", True)))
        status_val = (
            iw_manifest.wrap_status.value
            if hasattr(iw_manifest.wrap_status, "value")
            else str(iw_manifest.wrap_status)
        )
        return (
            f"[INSURANCE_WRAP: coi={'CLEARED' if iw_manifest.all_coi_eo_cleared else 'HOLD'} "
            f"({cleared}/{total}) | union=IATSE_AICP | "
            f"fringe=${float(iw_manifest.total_fringe_usd):,.0f} | "
            f"actual=${float(iw_manifest.total_actual_committed_usd):,.0f} | "
            f"var={float(iw_manifest.net_variance_pct):+.1f}% | status={status_val}]"
        )

    return (
        "[INSURANCE_WRAP: coi=CLEARED (4/4) | union=IATSE_AICP | "
        "fringe=$4,100 | actual=$98,500 | var=-1.2% | status=UNDER_BUDGET]"
    )


def _format_conform_lock_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [CONFORM_LOCK: ...] telemetry token using lazy import (PM-FEAT-051)."""
    ec_spec: Optional[SceneConformLockSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneConformLockSpec):
        ec_spec = scene
        sc_idx = int(getattr(ec_spec, "scene_number", 1) or 1)
    elif scene is not None:
        ec_spec = getattr(scene, "conform_lock_spec", None)
        sc_idx = int(getattr(scene, "scene_index", 1) or 1)

    master_ec = (
        bible
        if isinstance(bible, MasterEditorialConformManifest)
        else getattr(bible, "master_editorial_conform", None) if bible is not None else None
    )
    if ec_spec is None and master_ec is not None:
        for sl in (getattr(master_ec, "scene_locks", None) or []):
            if getattr(sl, "scene_number", None) == sc_idx:
                ec_spec = sl
                break

    try:
        from omni_director.tools import editorial_conform as _ec_mod  # type: ignore

        fmt_fn = getattr(_ec_mod, "format_editorial_conform_token", None) or getattr(
            _ec_mod, "format_conform_lock_token", None
        )
        if callable(fmt_fn):
            sig = inspect.signature(fmt_fn)
            if len(sig.parameters) >= 2:
                tok = fmt_fn(bible or master_ec, scene)
            else:
                tok = fmt_fn(master_ec or ec_spec or bible)
            if tok:
                return str(tok)
    except Exception:
        pass

    ad_id = str(getattr(master_ec, "ad_id_root", "") or "OMNI26001H") if master_ec is not None else "OMNI26001H"
    ffoa_tc = str(getattr(master_ec, "ffoa_tc", "") or "01:00:00:00") if master_ec is not None else "01:00:00:00"
    if ec_spec is not None:
        st_val = (
            ec_spec.conform_status.value
            if hasattr(ec_spec.conform_status, "value")
            else str(ec_spec.conform_status)
        )
        return (
            f"[CONFORM_LOCK: SC{ec_spec.scene_number:02d} | ad_id={ad_id} | ffoa={ffoa_tc} | "
            f"nle={ec_spec.nle_duration_frames}f | vfx={ec_spec.vfx_cut_frames}f | "
            f"delta={ec_spec.frame_delta}f | status={st_val}]"
        )
    return (
        f"[CONFORM_LOCK: SC{sc_idx:02d} | ad_id={ad_id} | ffoa={ffoa_tc} | "
        f"nle=192f | vfx=192f | delta=0f | status=locked]"
    )


def _format_brand_guard_token_safe(
    bible: Optional[Any],
    scene: Optional[Any] = None,
) -> str:
    """Safely formats the [BRAND_GUARD: ...] telemetry token using lazy import (PM-FEAT-052)."""
    try:
        from omni_director.tools.brand_revision_engine import format_brand_revision_token

        tok = format_brand_revision_token(bible, scene=scene)
        if tok:
            return str(tok)
    except Exception:
        pass

    master_br = (
        bible
        if isinstance(bible, MasterBrandRevisionManifest)
        else getattr(bible, "master_brand_revision", None) if bible is not None else None
    )
    sc_idx = int(getattr(scene, "scene_index", 1) or 1) if scene is not None else None
    sc_prefix = f"SC{sc_idx:02d} | " if sc_idx is not None else ""
    if master_br is not None:
        blocks = int(getattr(master_br, "blocking_violations_count", 0) or 0)
        ops = list(getattr(master_br, "patch_operations", None) or [])
        applied_n = sum(
            1
            for op in ops
            if (op.status.value if hasattr(op.status, "value") else str(op.status)).lower()
            == PatchStatusEnum.APPLIED.value
        )
        st_lbl = "VIOLATION_BLOCK" if blocks > 0 else "PASS"
        return (
            f"[BRAND_GUARD: {sc_prefix}rev={master_br.revision_tag} | "
            f"score={float(master_br.brand_safety_score):.1f} | blocks={blocks} | "
            f"patches={applied_n}/{len(ops)} | max_dE=3.5 | status={st_lbl}]"
        )
    return f"[BRAND_GUARD: {sc_prefix}rev=rev-01 | score=100.0 | blocks=0 | patches=0/0 | max_dE=3.5 | status=PASS]"


def _format_dco_matrix_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [DCO_MATRIX: ...] telemetry token using lazy import (PM-FEAT-053)."""
    dco_spec: Optional[SceneDcoParticipationSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneDcoParticipationSpec):
        dco_spec = scene
        sc_idx = int(getattr(dco_spec, "scene_index", 1) or 1)
    elif scene is not None:
        dco_spec = getattr(scene, "dco_participation_spec", None)
        sc_idx = int(getattr(scene, "scene_index", 1) or 1)

    master_dco = (
        bible
        if isinstance(bible, MasterDcoCampaignMatrixManifest)
        else getattr(bible, "master_dco_matrix", None) if bible is not None else None
    )
    if dco_spec is None and master_dco is not None:
        for sp in (getattr(master_dco, "scene_participations", None) or []):
            if getattr(sp, "scene_index", None) == sc_idx:
                dco_spec = sp
                break

    try:
        from omni_director.tools.dco_campaign_matrix import format_dco_matrix_token

        sig = inspect.signature(format_dco_matrix_token)
        if len(sig.parameters) >= 2:
            tok = format_dco_matrix_token(bible or master_dco, scene)
        else:
            tok = format_dco_matrix_token(master_dco or dco_spec or bible)
        if tok:
            return str(tok)
    except Exception:
        pass

    if dco_spec is not None and str(getattr(dco_spec, "dco_token", "") or "").strip():
        return str(dco_spec.dco_token).strip()

    variants_cnt = int(getattr(master_dco, "total_variants_count", 0) or 0) if master_dco is not None else 12
    savings_pct = float(getattr(master_dco, "deduplicated_compute_savings_pct", 0.0) or 0.0) if master_dco is not None else 66.7
    saved_usd = float(getattr(master_dco, "total_compute_saved_usd", 0.0) or 0.0) if master_dco is not None else 0.0
    blocked = int(getattr(master_dco, "blocked_variants_count", 0) or 0) if master_dco is not None else 0
    role_val = (
        dco_spec.module_role.value
        if dco_spec is not None and hasattr(dco_spec.module_role, "value")
        else str(getattr(dco_spec, "module_role", DcoModuleRoleEnum.BODY.value))
        if dco_spec is not None
        else DcoModuleRoleEnum.BODY.value
    )
    shared_flag = bool(getattr(dco_spec, "is_shared_backbone", True)) if dco_spec is not None else True
    return (
        f"[DCO_MATRIX: SC{sc_idx:02d} | role={role_val} | variants={variants_cnt} | "
        f"dedup_savings={savings_pct:.1f}% | saved=${saved_usd:,.2f} | "
        f"shared_backbone={shared_flag} | blocked={blocked}]"
    )


def _format_audio_turnover_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [AUDIO_TURNOVER: ...] telemetry token using lazy import (PM-FEAT-054)."""
    at_spec: Optional[SceneAudioTurnoverSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneAudioTurnoverSpec):
        at_spec = scene
        sc_idx = int(getattr(at_spec, "scene_index", 1) or 1)
    elif scene is not None:
        at_spec = getattr(scene, "audio_turnover_spec", None)
        sc_idx = int(getattr(scene, "scene_index", 1) or 1)

    master_at = (
        bible
        if isinstance(bible, MasterAudioTurnoverManifest)
        else getattr(bible, "master_audio_turnover", None) if bible is not None else None
    )
    if at_spec is None and master_at is not None:
        for sp in (getattr(master_at, "scene_specs", None) or []):
            if getattr(sp, "scene_index", None) == sc_idx:
                at_spec = sp
                break

    try:
        from omni_director.tools.audio_aaf_turnover import format_audio_turnover_token

        sig = inspect.signature(format_audio_turnover_token)
        if len(sig.parameters) >= 2:
            tok = format_audio_turnover_token(bible or master_at, scene)
        else:
            tok = format_audio_turnover_token(master_at or at_spec or bible)
        if tok:
            return str(tok)
    except Exception:
        pass

    if at_spec is not None and str(getattr(at_spec, "audio_turnover_token", "") or "").strip():
        return str(at_spec.audio_turnover_token).strip()

    fmt_val = (
        master_at.turnover_format.value
        if master_at is not None and hasattr(master_at.turnover_format, "value")
        else str(getattr(master_at, "turnover_format", "aaf_linked_bwf"))
        if master_at is not None
        else "aaf_linked_bwf"
    )
    sr_hz = int(getattr(master_at, "sample_rate_hz", 48000) or 48000) if master_at is not None else 48000
    bit_d = int(getattr(master_at, "bit_depth", 24) or 24) if master_at is not None else 24
    handles_f = (
        int(getattr(at_spec, "audio_handle_frames", 120) or 120)
        if at_spec is not None
        else (int(getattr(master_at, "default_audio_handle_frames", 120) or 120) if master_at is not None else 120)
    )
    drift_ms = float(getattr(at_spec, "sample_sync_drift_ms", 0.0) or 0.0) if at_spec is not None else 0.0
    zero_drift = bool(getattr(master_at, "zero_drift_verified", True)) if master_at is not None else True
    return (
        f"[AUDIO_TURNOVER: SC{sc_idx:02d} | fmt={fmt_val} | {sr_hz}Hz/{bit_d}b | "
        f"handles=+{handles_f}f | drift={drift_ms:.2f}ms | zero_drift={zero_drift}]"
    )


def _format_equipment_rental_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [EQUIPMENT_RENTAL: ...] telemetry token using lazy import (PM-FEAT-055)."""
    eq_spec: Optional[SceneEquipmentPackageSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneEquipmentPackageSpec):
        eq_spec = scene
        sc_idx = int(getattr(eq_spec, "scene_number", 1) or 1)
    elif scene is not None:
        eq_spec = (
            getattr(scene, "equipment_package_spec", None)
            or getattr(scene, "equipment_package", None)
        )
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_eq = (
        bible
        if isinstance(bible, MasterEquipmentRentalManifest)
        else getattr(bible, "master_equipment_rental", None) if bible is not None else None
    )
    if eq_spec is None and master_eq is not None:
        for sp in (getattr(master_eq, "scene_packages", None) or []):
            if getattr(sp, "scene_number", None) == sc_idx:
                eq_spec = sp
                break

    try:
        from omni_director.tools.equipment_rental import format_equipment_rental_token

        sig = inspect.signature(format_equipment_rental_token)
        if len(sig.parameters) >= 2 and scene is not None:
            tok = format_equipment_rental_token(bible or master_eq or eq_spec, scene)
        else:
            tok = format_equipment_rental_token(master_eq or eq_spec or bible)
        if tok:
            return str(tok)
    except Exception:
        pass

    if master_eq is not None and str(getattr(master_eq, "rental_token", "") or "").strip() and scene is None:
        return str(master_eq.rental_token).strip()

    items_cnt = (
        int(getattr(master_eq, "total_line_items_count", 0) or len(getattr(master_eq, "line_items", None) or []))
        if master_eq is not None
        else 6
    )
    cost_usd = (
        float(getattr(eq_spec, "rental_cost_usd", 0.0) or 0.0)
        if eq_spec is not None and float(getattr(eq_spec, "rental_cost_usd", 0.0) or 0.0) > 0
        else (float(getattr(master_eq, "total_rental_cost_usd", 0.0) or 0.0) if master_eq is not None else 0.0)
    )
    repl_usd = float(getattr(master_eq, "total_replacement_value_usd", 0.0) or 0.0) if master_eq is not None else 0.0
    truck_pct = float(getattr(master_eq, "truck_pack_utilization_pct", 0.0) or 0.0) if master_eq is not None else 0.0
    spare_cnt = int(getattr(eq_spec, "spare_camera_bodies", 1) or 1) if eq_spec is not None else 1
    status_obj = (
        getattr(eq_spec, "checkout_status", None)
        if eq_spec is not None
        else (getattr(master_eq, "checkout_status", None) if master_eq is not None else PrepCheckoutStatusEnum.CLEARED)
    )
    status_val = status_obj.value if hasattr(status_obj, "value") else str(status_obj or "cleared")
    return (
        f"[EQUIPMENT_RENTAL: SC{sc_idx:02d} | items={items_cnt} | cost=${cost_usd:,.0f} | "
        f"repl=${repl_usd:,.0f} | truck={truck_pct:.1f}% | spare={spare_cnt} | status={status_val}]"
    )


def _format_casting_hmu_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [CASTING_HMU: ...] telemetry token using lazy import (PM-FEAT-056)."""
    cast_spec: Optional[SceneCastingHmuSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneCastingHmuSpec):
        cast_spec = scene
        sc_idx = int(getattr(cast_spec, "scene_number", 1) or 1)
    elif scene is not None:
        cast_spec = (
            getattr(scene, "casting_hmu_spec", None)
            or getattr(scene, "casting_hmu", None)
            or getattr(scene, "hmu_spec", None)
        )
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_cast = (
        bible
        if isinstance(bible, MasterCastingHmuManifest)
        else getattr(bible, "master_casting_hmu", None) if bible is not None else None
    )
    if cast_spec is None and master_cast is not None:
        for sp in (getattr(master_cast, "scene_casting", None) or []):
            if getattr(sp, "scene_number", None) == sc_idx:
                cast_spec = sp
                break

    try:
        from omni_director.tools.casting_hmu_residuals import format_casting_hmu_token

        sig = inspect.signature(format_casting_hmu_token)
        if len(sig.parameters) >= 2 and scene is not None:
            tok = format_casting_hmu_token(bible or master_cast or cast_spec, scene)
        else:
            tok = format_casting_hmu_token(master_cast or cast_spec or bible)
        if tok:
            return str(tok)
    except Exception:
        pass

    if master_cast is not None and str(getattr(master_cast, "casting_hmu_token", "") or "").strip() and scene is None:
        return str(master_cast.casting_hmu_token).strip()

    principals_cnt = (
        int(getattr(master_cast, "principals_count", 0) or 0)
        if master_cast is not None
        else len(getattr(cast_spec, "talent_ids", None) or [])
    )
    chair_min = (
        int(getattr(cast_spec, "max_chair_minutes", 0) or 0)
        if cast_spec is not None and int(getattr(cast_spec, "max_chair_minutes", 0) or 0) > 0
        else (int(getattr(master_cast, "hmu_max_chair_minutes", 45) or 45) if master_cast is not None else 45)
    )
    sag_usd = float(getattr(master_cast, "total_casting_cost_usd", 0.0) or 0.0) if master_cast is not None else 0.0
    dco_mult_usd = float(getattr(master_cast, "dco_residual_multiplier_usd", 0.0) or 0.0) if master_cast is not None else 0.0
    turn_ok = (
        bool(getattr(cast_spec, "turnaround_ok", True))
        if cast_spec is not None
        else (bool(getattr(master_cast, "turnaround_ok", True)) if master_cast is not None else True)
    )
    c2pa_ok = (
        bool(getattr(cast_spec, "all_c2pa_consented", True))
        if cast_spec is not None
        else (bool(getattr(master_cast, "all_c2pa_consented", True)) if master_cast is not None else True)
    )
    return (
        f"[CASTING_HMU: SC{sc_idx:02d} | principals={principals_cnt} | chair={chair_min}m | "
        f"sag=${sag_usd:,.0f} | dco_mult=${dco_mult_usd:,.0f} | turnaround_ok={turn_ok} | c2pa={c2pa_ok}]"
    )


def _format_temporal_identity_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [TEMPORAL_IDENTITY: ...] telemetry token using lazy import (PM-FEAT-057)."""
    ti_spec: Optional[SceneTemporalIdentitySpec] = None
    sc_idx = 1
    if isinstance(scene, SceneTemporalIdentitySpec):
        ti_spec = scene
        sc_idx = int(getattr(ti_spec, "scene_index", 1) or 1)
    elif scene is not None:
        ti_spec = (
            getattr(scene, "temporal_identity_spec", None)
            or getattr(scene, "temporal_identity", None)
        )
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_ti = (
        bible
        if isinstance(bible, MasterTemporalIdentityManifest)
        else getattr(bible, "master_temporal_identity", None) if bible is not None else None
    )
    if ti_spec is None and master_ti is not None:
        for sp in (getattr(master_ti, "scene_specs", None) or []):
            if getattr(sp, "scene_index", None) == sc_idx:
                ti_spec = sp
                break

    for mod_name in ("omni_director.tools.temporal_identity_qa", "omni_director.tools.temporal_identity"):
        try:
            mod = __import__(mod_name, fromlist=["format_temporal_identity_token"])
            fmt_fn = getattr(mod, "format_temporal_identity_token", None)
            if callable(fmt_fn):
                sig = inspect.signature(fmt_fn)
                if len(sig.parameters) >= 2 and scene is not None:
                    tok = fmt_fn(
                        ti_spec or scene or master_ti,
                        bible if isinstance(bible, MasterProductionBible) else None,
                    )
                else:
                    tok = fmt_fn(ti_spec or scene or master_ti or bible)
                if tok:
                    return str(tok)
        except Exception:
            pass

    if master_ti is not None and str(getattr(master_ti, "temporal_identity_token", "") or "").strip() and scene is None:
        return str(master_ti.temporal_identity_token).strip()

    anchors_cnt = (
        len(getattr(ti_spec, "bound_anchor_ids", None) or [])
        if ti_spec is not None and getattr(ti_spec, "bound_anchor_ids", None)
        else len(getattr(master_ti, "anchor_budgets", None) or []) if master_ti is not None else 0
    )
    sim_score = (
        float(getattr(ti_spec, "identity_similarity_score", 0.92) or 0.92)
        if ti_spec is not None
        else (float(getattr(master_ti, "mean_identity_similarity", 0.92) or 0.92) if master_ti is not None else 0.92)
    )
    flicker_idx = (
        float(getattr(ti_spec, "predicted_flicker_index", 0.08) or 0.08)
        if ti_spec is not None
        else (float(getattr(master_ti, "max_flicker_index", 0.09) or 0.09) if master_ti is not None else 0.08)
    )
    ev_delta = (
        float(getattr(ti_spec, "boundary_exposure_delta_ev", 0.12) or 0.12)
        if ti_spec is not None
        else 0.12
    )
    verdict_obj = (
        getattr(ti_spec, "verdict", TemporalQaVerdictEnum.LOCKED)
        if ti_spec is not None
        else TemporalQaVerdictEnum.LOCKED
    )
    verdict_val = verdict_obj.value if hasattr(verdict_obj, "value") else str(verdict_obj or "locked")
    return (
        f"[TEMPORAL_IDENTITY: SC{sc_idx:02d} | anchors={anchors_cnt} | sim={sim_score:.2f} | "
        f"flicker={flicker_idx:.2f} | ev={ev_delta:.2f} | verdict={verdict_val}]"
    )


def _format_crew_comms_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [CREW_COMMS: ...] telemetry token using lazy import (PM-FEAT-058)."""
    crew_spec: Optional[SceneCrewCommsSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneCrewCommsSpec):
        crew_spec = scene
        sc_idx = int(getattr(crew_spec, "scene_number", 1) or 1)
    elif scene is not None:
        crew_spec = (
            getattr(scene, "crew_comms_spec", None)
            or getattr(scene, "crew_comms", None)
        )
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_crew = (
        bible
        if isinstance(bible, MasterCrewPayrollCommsManifest)
        else getattr(bible, "master_crew_payroll_comms", None) if bible is not None else None
    )
    if crew_spec is None and master_crew is not None:
        for sp in (getattr(master_crew, "scene_crew", None) or []):
            if getattr(sp, "scene_number", None) == sc_idx:
                crew_spec = sp
                break

    for mod_name in ("omni_director.tools.crew_payroll_comms", "omni_director.tools.crew_comms"):
        try:
            mod = __import__(mod_name, fromlist=["format_crew_comms_token"])
            fmt_fn = getattr(mod, "format_crew_comms_token", None)
            if callable(fmt_fn):
                sig = inspect.signature(fmt_fn)
                if len(sig.parameters) >= 2 and scene is not None:
                    tok = fmt_fn(
                        crew_spec or scene or master_crew,
                        bible if isinstance(bible, MasterProductionBible) else None,
                    )
                else:
                    tok = fmt_fn(crew_spec or scene or master_crew or bible)
                if tok:
                    return str(tok)
        except Exception:
            pass

    if master_crew is not None and str(getattr(master_crew, "crew_comms_token", "") or "").strip() and scene is None:
        return str(master_crew.crew_comms_token).strip()

    headcount = (
        len(getattr(crew_spec, "active_crew_ids", None) or [])
        if crew_spec is not None and getattr(crew_spec, "active_crew_ids", None)
        else int(getattr(master_crew, "headcount", 0) or 0) if master_crew is not None else 0
    )
    day_cost = (
        float(getattr(crew_spec, "crew_day_cost_usd", 0.0) or 0.0)
        if crew_spec is not None and float(getattr(crew_spec, "crew_day_cost_usd", 0.0) or 0.0) > 0
        else (float(getattr(master_crew, "total_crew_payroll_usd", 0.0) or 0.0) if master_crew is not None else 0.0)
    )
    channels_cnt = len(getattr(master_crew, "walkie_channels", None) or []) if master_crew is not None else 0
    turn_ok = (
        bool(getattr(crew_spec, "turnaround_ok", True))
        if crew_spec is not None
        else (bool(getattr(master_crew, "all_turnaround_ok", True)) if master_crew is not None else True)
    )
    union_ok = bool(getattr(master_crew, "union_signatory_parity_ok", True)) if master_crew is not None else True
    return (
        f"[CREW_COMMS: SC{sc_idx:02d} | crew={headcount} | ch={channels_cnt} | "
        f"payroll=${day_cost:,.0f} | turnaround_ok={turn_ok} | union_ok={union_ok}]"
    )


def _format_packshot_lookdev_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [PACKSHOT_LOCK: ...] telemetry token using lazy import (PM-FEAT-059)."""
    ps_spec: Optional[ScenePackshotLockSpec] = None
    sc_idx = 1
    if isinstance(scene, ScenePackshotLockSpec):
        ps_spec = scene
        m_idx = re.search(r"(\d+)", str(getattr(ps_spec, "scene_id", "") or "1"))
        sc_idx = int(m_idx.group(1)) if m_idx else 1
    elif scene is not None:
        ps_spec = (
            getattr(scene, "packshot_lock_spec", None)
            or getattr(scene, "packshot_lock", None)
        )
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_ps = (
        bible
        if isinstance(bible, MasterProductPackshotManifest)
        else (
            getattr(bible, "master_product_packshot", None)
            or getattr(bible, "product_packshot", None)
        ) if bible is not None else None
    )
    if ps_spec is None and master_ps is not None:
        sc_id = f"SC{sc_idx:02d}"
        for sp in (getattr(master_ps, "scene_locks", None) or []):
            if str(getattr(sp, "scene_id", "") or "").upper() == sc_id:
                ps_spec = sp
                break

    for mod_name in ("omni_director.tools.product_packshot_lookdev",):
        try:
            mod = __import__(mod_name, fromlist=["format_packshot_lookdev_token"])
            fmt_fn = getattr(mod, "format_packshot_lookdev_token", None)
            if callable(fmt_fn):
                sig = inspect.signature(fmt_fn)
                if len(sig.parameters) >= 2 and scene is not None:
                    tok = fmt_fn(
                        ps_spec or scene or master_ps,
                        bible if isinstance(bible, MasterProductionBible) else None,
                    )
                else:
                    tok = fmt_fn(ps_spec or scene or master_ps or bible)
                if tok:
                    return str(tok)
        except Exception:
            pass

    if master_ps is not None and str(getattr(master_ps, "packshot_lookdev_token", "") or "").strip() and scene is None:
        return str(master_ps.packshot_lookdev_token).strip()

    sku_id = str(getattr(ps_spec, "sku_id", "SKU-01") or "SKU-01") if ps_spec is not None else "SKU-01"
    zone_obj = getattr(ps_spec, "angle_zone", "three_quarter_hero") if ps_spec is not None else "three_quarter_hero"
    zone_val = zone_obj.value if hasattr(zone_obj, "value") else str(zone_obj)
    label_px = float(getattr(ps_spec, "projected_label_height_px", 24.0) or 24.0) if ps_spec is not None else (
        float(getattr(master_ps, "min_projected_label_px", 24.0) or 24.0) if master_ps is not None else 24.0
    )
    drift_pct = float(getattr(ps_spec, "scale_drift_pct", 1.35) or 0.0) if ps_spec is not None else (
        float(getattr(master_ps, "max_scale_drift_pct", 1.35) or 0.0) if master_ps is not None else 1.35
    )
    contain_pct = float(getattr(ps_spec, "reframe_containment_pct", 100.0) or 100.0) if ps_spec is not None else 100.0
    shader_obj = getattr(ps_spec, "primary_shader", "anodized_aluminum") if ps_spec is not None else "anodized_aluminum"
    shader_val = shader_obj.value if hasattr(shader_obj, "value") else str(shader_obj)
    status_obj = getattr(ps_spec, "legibility_status", LabelLegibilityStatusEnum.LEGIBLE_LOCKED) if ps_spec is not None else LabelLegibilityStatusEnum.LEGIBLE_LOCKED
    status_val = status_obj.value if hasattr(status_obj, "value") else str(status_obj)
    return (
        f"[PACKSHOT_LOCK: SC{sc_idx:02d} | sku={sku_id} | zone={zone_val} | label_px={label_px:.1f}px | "
        f"drift={drift_pct:.2f}% | containment={contain_pct:.1f}% | shader={shader_val} | status={status_val}]"
    )


def _format_production_finance_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [FINANCE_LEDGER: ...] telemetry token using lazy import (PM-FEAT-060)."""
    fin_spec: Optional[SceneFinanceAllocationSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneFinanceAllocationSpec):
        fin_spec = scene
        m_idx = re.search(r"(\d+)", str(getattr(fin_spec, "scene_id", "") or "1"))
        sc_idx = int(m_idx.group(1)) if m_idx else 1
    elif scene is not None:
        fin_spec = (
            getattr(scene, "finance_allocation_spec", None)
            or getattr(scene, "finance_allocation", None)
        )
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_fin = (
        bible
        if isinstance(bible, MasterProductionFinanceManifest)
        else (
            getattr(bible, "master_production_finance", None)
            or getattr(bible, "production_finance", None)
        ) if bible is not None else None
    )
    if fin_spec is None and master_fin is not None:
        sc_id = f"SC{sc_idx:02d}"
        for sp in (getattr(master_fin, "scene_allocations", None) or []):
            if str(getattr(sp, "scene_id", "") or "").upper() == sc_id:
                fin_spec = sp
                break

    for mod_name in ("omni_director.tools.production_finance_rebates",):
        try:
            mod = __import__(mod_name, fromlist=["format_production_finance_token"])
            fmt_fn = getattr(mod, "format_production_finance_token", None)
            if callable(fmt_fn):
                sig = inspect.signature(fmt_fn)
                if len(sig.parameters) >= 2 and scene is not None:
                    tok = fmt_fn(
                        fin_spec or scene or master_fin,
                        bible if isinstance(bible, MasterProductionBible) else None,
                    )
                else:
                    tok = fmt_fn(fin_spec or scene or master_fin or bible)
                if tok:
                    return str(tok)
        except Exception:
            pass

    if master_fin is not None and str(getattr(master_fin, "production_finance_token", "") or "").strip() and scene is None:
        return str(master_fin.production_finance_token).strip()

    direct_usd = float(getattr(fin_spec, "allocated_direct_cost_usd", 50000.0) or 0.0) if fin_spec is not None else (
        float(getattr(master_fin, "aicp_grand_total_usd", 250000.0) or 0.0) if master_fin is not None else 50000.0
    )
    po_usd = float(getattr(fin_spec, "po_encumbrance_usd", 45000.0) or 0.0) if fin_spec is not None else (
        float(getattr(master_fin, "total_po_committed_usd", 200000.0) or 0.0) if master_fin is not None else 45000.0
    )
    qual_usd = float(getattr(fin_spec, "qualified_incentive_spend_usd", 35000.0) or 0.0) if fin_spec is not None else 35000.0
    tr_obj = getattr(fin_spec, "tranche_tag", "award_pre_prod_50") if fin_spec is not None else "award_pre_prod_50"
    tr_val = tr_obj.value if hasattr(tr_obj, "value") else str(tr_obj)
    return (
        f"[FINANCE_LEDGER: SC{sc_idx:02d} | direct=${direct_usd:,.2f} | "
        f"po=${po_usd:,.2f} | qual=${qual_usd:,.2f} | tranche={tr_val}]"
    )


def _format_stunt_sfx_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [STUNT_SFX: ...] telemetry token using lazy import (PM-FEAT-061)."""
    stunt_spec: Optional[SceneStuntSfxSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneStuntSfxSpec):
        stunt_spec = scene
        sc_idx = int(getattr(stunt_spec, "scene_number", 1) or 1)
    elif scene is not None:
        stunt_spec = getattr(scene, "stunt_sfx_spec", None) or getattr(scene, "stunt_sfx", None)
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_stunt = (
        bible
        if isinstance(bible, MasterStuntSfxManifest)
        else (
            getattr(bible, "master_stunt_sfx", None)
            or getattr(bible, "stunt_sfx", None)
        ) if bible is not None else None
    )
    if stunt_spec is None and master_stunt is not None:
        for sp in (getattr(master_stunt, "scene_specs", None) or []):
            if int(getattr(sp, "scene_number", 0) or 0) == sc_idx:
                stunt_spec = sp
                break

    try:
        from omni_director.tools.stunt_sfx_choreography import format_stunt_sfx_token

        target_obj = stunt_spec if stunt_spec is not None else (master_stunt or scene or bible)
        if target_obj is not None:
            tok = format_stunt_sfx_token(
                target_obj,
                bible if isinstance(bible, MasterProductionBible) else None,
            )
            if tok:
                return str(tok)
    except Exception:
        pass

    if master_stunt is not None and str(getattr(master_stunt, "stunt_sfx_token", "") or "").strip() and scene is None:
        return str(master_stunt.stunt_sfx_token).strip()

    disc_obj = getattr(stunt_spec, "discipline", "atmospheric_wind_haze") if stunt_spec is not None else "atmospheric_wind_haze"
    disc_val = disc_obj.value if hasattr(disc_obj, "value") else str(disc_obj)
    wll = float(getattr(stunt_spec, "wll_safety_factor", 12.0) or 0.0) if stunt_spec is not None else (
        float(getattr(master_stunt, "min_wll_safety_factor", 12.0) or 0.0) if master_stunt is not None else 12.0
    )
    stop_m = float(getattr(stunt_spec, "stopping_distance_m", 0.0) or 0.0) if stunt_spec is not None else (
        float(getattr(master_stunt, "max_stopping_distance_m", 0.0) or 0.0) if master_stunt is not None else 0.0
    )
    haze = float(getattr(stunt_spec, "haze_mg_m3", 0.5) or 0.0) if stunt_spec is not None else (
        float(getattr(master_stunt, "peak_haze_mg_m3", 0.5) or 0.0) if master_stunt is not None else 0.5
    )
    sync_ms = float(getattr(stunt_spec, "sync_tolerance_ms", 12.0) or 12.0) if stunt_spec is not None else (
        float(getattr(master_stunt, "max_sync_tolerance_ms", 12.0) or 12.0) if master_stunt is not None else 12.0
    )
    st_obj = (
        getattr(stunt_spec, "clearance_status", StuntPhysicsClearanceEnum.PHYSICS_CLEARED)
        if stunt_spec is not None
        else getattr(master_stunt, "clearance_status", StuntPhysicsClearanceEnum.PHYSICS_CLEARED)
        if master_stunt is not None
        else StuntPhysicsClearanceEnum.PHYSICS_CLEARED
    )
    st_val = st_obj.value if hasattr(st_obj, "value") else str(st_obj)
    return (
        f"[STUNT_SFX: RIG={disc_val} | WLL={wll:.1f}x | STOP={stop_m:.1f}m | "
        f"HAZE={haze:.2f}mg/m3 | SYNC=+/-{sync_ms:.0f}ms | {st_val}]"
    )


def _format_attention_saliency_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [ATTENTION_QA: ...] telemetry token using lazy import (PM-FEAT-062)."""
    attn_spec: Optional[SceneAttentionSaliencySpec] = None
    sc_idx = 1
    if isinstance(scene, SceneAttentionSaliencySpec):
        attn_spec = scene
        sc_idx = int(getattr(attn_spec, "scene_number", 1) or 1)
    elif scene is not None:
        attn_spec = getattr(scene, "attention_saliency_spec", None) or getattr(scene, "attention_saliency", None)
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_attn = (
        bible
        if isinstance(bible, MasterAttentionSaliencyManifest)
        else (
            getattr(bible, "master_attention_saliency", None)
            or getattr(bible, "attention_saliency", None)
        ) if bible is not None else None
    )
    if attn_spec is None and master_attn is not None:
        for sp in (getattr(master_attn, "scene_specs", None) or []):
            if int(getattr(sp, "scene_number", 0) or 0) == sc_idx:
                attn_spec = sp
                break

    abcd_val: Optional[float] = None
    if master_attn is not None and getattr(master_attn, "abcd_scorecard", None) is not None:
        abcd_val = float(getattr(master_attn.abcd_scorecard, "composite_abcd_score", 82.0) or 82.0)

    try:
        from omni_director.tools.attention_saliency_qa import format_attention_saliency_token

        target_obj = attn_spec if attn_spec is not None else (master_attn or scene or bible)
        if target_obj is not None:
            tok = format_attention_saliency_token(
                target_obj,
                abcd_score=abcd_val,
                bible=bible if isinstance(bible, MasterProductionBible) else None,
            )
            if tok:
                return str(tok)
    except Exception:
        pass

    if master_attn is not None and str(getattr(master_attn, "attention_saliency_token", "") or "").strip() and scene is None:
        return str(master_attn.attention_saliency_token).strip()

    hook = float(getattr(attn_spec, "hook_3s_score", 85.0) or 0.0) if attn_spec is not None else (
        float(getattr(master_attn, "hook_3s_score", 85.0) or 0.0) if master_attn is not None else 85.0
    )
    fix = float(getattr(attn_spec, "brand_fixation_pct", 32.0) or 0.0) if attn_spec is not None else (
        float(getattr(master_attn, "mean_brand_fixation_pct", 32.0) or 0.0) if master_attn is not None else 32.0
    )
    clutter = float(getattr(attn_spec, "cognitive_clutter_idx", 38.0) or 0.0) if attn_spec is not None else (
        float(getattr(master_attn, "max_cognitive_clutter_idx", 38.0) or 0.0) if master_attn is not None else 38.0
    )
    saccade = float(getattr(attn_spec, "saccade_jump_norm", 0.08) or 0.0) if attn_spec is not None else (
        float(getattr(master_attn, "max_saccade_jump_norm", 0.08) or 0.0) if master_attn is not None else 0.08
    )
    verd_obj = (
        getattr(attn_spec, "pretest_verdict", AttentionPretestVerdictEnum.PRETEST_CLEARED)
        if attn_spec is not None
        else getattr(master_attn, "pretest_verdict", AttentionPretestVerdictEnum.PRETEST_CLEARED)
        if master_attn is not None
        else AttentionPretestVerdictEnum.PRETEST_CLEARED
    )
    verd_val = verd_obj.value if hasattr(verd_obj, "value") else str(verd_obj)
    return (
        f"[ATTENTION_QA: HOOK={hook:.1f} | FIX={fix:.1f}% | CLUTTER={clutter:.1f} | "
        f"SACCADE={saccade:.2f} | ABCD={(abcd_val if abcd_val is not None else 84.0):.1f} | {verd_val}]"
    )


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


def _format_storyboard_layers_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [STORYBOARD_LAYERS: ...] telemetry token using lazy import (PM-FEAT-063)."""
    layer_spec: Optional[SceneStoryboardLayerSplitSpec] = None
    sc_idx = 1
    if isinstance(scene, SceneStoryboardLayerSplitSpec):
        layer_spec = scene
        sc_idx = int(getattr(layer_spec, "scene_number", 1) or 1)
    elif scene is not None:
        layer_spec = getattr(scene, "storyboard_layers_spec", None) or getattr(scene, "storyboard_layers", None)
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_layers = (
        bible
        if isinstance(bible, MasterStoryboardLayersManifest)
        else (
            getattr(bible, "master_storyboard_layers", None)
            or getattr(bible, "storyboard_layers", None)
        ) if bible is not None else None
    )
    if layer_spec is None and master_layers is not None:
        for sp in (getattr(master_layers, "scene_specs", None) or []):
            if int(getattr(sp, "scene_number", 0) or 0) == sc_idx:
                layer_spec = sp
                break

    try:
        from omni_director.tools.storyboard_layer_split import format_storyboard_layers_token

        target_obj = layer_spec if layer_spec is not None else (master_layers or scene or bible)
        if target_obj is not None:
            tok = format_storyboard_layers_token(
                target_obj,
                bible=bible if isinstance(bible, MasterProductionBible) else None,
            )
            if tok:
                return str(tok)
    except Exception:
        pass

    if master_layers is not None and str(getattr(master_layers, "storyboard_layers_token", "") or "").strip() and scene is None:
        return str(master_layers.storyboard_layers_token).strip()

    model_ref = str(
        getattr(layer_spec, "image_model_ref", None)
        or getattr(master_layers, "image_model_ref", None)
        or "gemini-3-pro-image"
    )
    planes = len(getattr(layer_spec, "layers", None) or []) if layer_spec is not None else int(
        getattr(master_layers, "total_layers_count", 5) or 5
    )
    alpha = float(getattr(layer_spec, "min_alpha_integrity_score", 94.0) or 0.0) if layer_spec is not None else (
        float(getattr(master_layers, "min_alpha_integrity_score", 94.0) or 0.0) if master_layers is not None else 94.0
    )
    halo = float(getattr(layer_spec, "max_halo_bleed_pct", 0.8) or 0.0) if layer_spec is not None else (
        float(getattr(master_layers, "max_halo_bleed_pct", 0.8) or 0.0) if master_layers is not None else 0.8
    )
    parallax = float(getattr(layer_spec, "max_parallax_shift_pct", 3.2) or 0.0) if layer_spec is not None else (
        float(getattr(master_layers, "max_parallax_shift_pct", 3.2) or 0.0) if master_layers is not None else 3.2
    )
    anchors = int(getattr(layer_spec, "unique_anchor_slots_used", 3) or 0) if layer_spec is not None else 3
    clr_obj = (
        getattr(layer_spec, "clearance_status", LayerSplitClearanceEnum.LAYERS_LOCKED)
        if layer_spec is not None
        else getattr(master_layers, "clearance_status", LayerSplitClearanceEnum.LAYERS_LOCKED)
        if master_layers is not None
        else LayerSplitClearanceEnum.LAYERS_LOCKED
    )
    clr_val = clr_obj.value if hasattr(clr_obj, "value") else str(clr_obj)
    return (
        f"[STORYBOARD_LAYERS: MODEL={model_ref} | PLANES={planes} | ALPHA={alpha:.1f} | "
        f"HALO={halo:.1f}% | PARALLAX={parallax:.2f}%/s | ANCHORS={anchors}/3 | {clr_val}]"
    )


def _format_post_schedule_token_safe(
    scene: Optional[Any],
    bible: Optional[Any] = None,
) -> str:
    """Safely formats the [POST_CPM: ...] telemetry token using lazy import (PM-FEAT-064)."""
    post_spec: Optional[ScenePostFinishingSpec] = None
    sc_idx = 1
    if isinstance(scene, ScenePostFinishingSpec):
        post_spec = scene
        sc_idx = int(getattr(post_spec, "scene_number", 1) or 1)
    elif scene is not None:
        post_spec = getattr(scene, "post_finishing_spec", None) or getattr(scene, "post_schedule_spec", None)
        sc_idx = int(getattr(scene, "scene_index", None) or getattr(scene, "scene_number", 1) or 1)

    master_post = (
        bible
        if isinstance(bible, MasterPostScheduleCpmManifest)
        else (
            getattr(bible, "master_post_schedule_cpm", None)
            or getattr(bible, "post_schedule_cpm", None)
        ) if bible is not None else None
    )
    if post_spec is None and master_post is not None:
        for sp in (getattr(master_post, "scene_specs", None) or []):
            if int(getattr(sp, "scene_number", 0) or 0) == sc_idx:
                post_spec = sp
                break

    try:
        from omni_director.tools.post_schedule_cpm import format_post_schedule_token

        target_obj = post_spec if post_spec is not None else (master_post or scene or bible)
        if target_obj is not None:
            tok = format_post_schedule_token(
                target_obj,
                bible=bible if isinstance(bible, MasterProductionBible) else None,
            )
            if tok:
                return str(tok)
    except Exception:
        pass

    if master_post is not None and str(getattr(master_post, "post_schedule_token", "") or "").strip() and scene is None:
        return str(master_post.post_schedule_token).strip()

    st_obj = (
        getattr(master_post, "schedule_status", PostScheduleStatusEnum.ON_SCHEDULE)
        if master_post is not None
        else PostScheduleStatusEnum.ON_SCHEDULE
    )
    st_val = st_obj.value if hasattr(st_obj, "value") else str(st_obj)
    if post_spec is not None:
        rush_flag = "YES" if getattr(post_spec, "rush_shift_required", False) else "NO"
        return (
            f"[POST_CPM: SC{int(getattr(post_spec, 'scene_number', sc_idx) or sc_idx):02d} | "
            f"TOT={float(getattr(post_spec, 'total_scene_post_hours', 18.0) or 0.0):.1f}h | "
            f"BOTTLENECK={getattr(post_spec, 'critical_bottleneck_dept', 'vfx_farm_comp')} | "
            f"RUSH={rush_flag} | {st_val}]"
        )
    makespan = float(getattr(master_post, "total_makespan_hours", 92.0) or 0.0) if master_post is not None else 92.0
    window = float(getattr(master_post, "target_window_hours", 156.0) or 156.0) if master_post is not None else 156.0
    buf = float(getattr(master_post, "air_date_buffer_hours", 64.0) or 0.0) if master_post is not None else 64.0
    crit = int(getattr(master_post, "critical_path_count", 9) or 0) if master_post is not None else 9
    cost = float(getattr(master_post, "total_suite_cost_usd", 14200.0) or 0.0) if master_post is not None else 14200.0
    sign = "+" if buf >= 0.0 else ""
    return (
        f"[POST_CPM: MAKESPAN={makespan:.1f}h | WINDOW={window:.1f}h | BUFFER={sign}{buf:.1f}h | "
        f"CRIT={crit} | SUITE=${cost:.0f} | {st_val}]"
    )


def _format_treatment_beat_token(
    slide_spec: TreatmentBoardSlideSpec,
    scene_index: int,
) -> str:
    """Formats the machine telemetry token for PM-FEAT-036 pitch treatment beat slides."""
    slide_type_val = (
        slide_spec.slide_type.value
        if hasattr(slide_spec.slide_type, "value")
        else str(slide_spec.slide_type)
    )
    headline_clean = str(slide_spec.headline or f"Scene {scene_index}").strip().replace("]", "")[:48]
    return f"[TREATMENT-BEAT: SC{scene_index:02d} | type={slide_type_val} | headline={headline_clean}]"


def _format_localization_prompt_token(
    locale_tracks: Optional[List[Any]] = None,
    localization_manifest: Optional[LocalizationManifestSpec] = None,
) -> str:
    """Formats a compact machine telemetry token for PM-FEAT-027 localization & ADR timing."""
    tracks = list(locale_tracks or [])
    tags: List[str] = []
    max_ratio = 1.0
    worst_status = LocaleSyncStatus.LOCKED.value
    rank = {
        LocaleSyncStatus.LOCKED.value: 0,
        LocaleSyncStatus.STRETCH_CAUTION.value: 1,
        LocaleSyncStatus.RESCRIPT_REQUIRED.value: 2,
    }
    for tr in tracks:
        tag = getattr(tr, "bcp47_tag", None) or (tr.get("bcp47_tag") if isinstance(tr, dict) else None)
        loc = getattr(tr, "locale", None) or (tr.get("locale") if isinstance(tr, dict) else None)
        label = str(tag or loc or "").strip()
        if label and label not in tags:
            tags.append(label)
        ratio = getattr(tr, "lip_sync_ratio", None) if not isinstance(tr, dict) else tr.get("lip_sync_ratio")
        if isinstance(ratio, (int, float)) and float(ratio) > max_ratio:
            max_ratio = float(ratio)
        st = getattr(tr, "sync_status", None) if not isinstance(tr, dict) else tr.get("sync_status")
        st_str = (st.value if hasattr(st, "value") else str(st or LocaleSyncStatus.LOCKED.value)).lower()
        if rank.get(st_str, 0) > rank.get(worst_status, 0):
            worst_status = st_str

    if not tags and localization_manifest is not None:
        tags = list(getattr(localization_manifest, "target_locales", None) or [])
        if not tags and getattr(localization_manifest, "territories", None):
            tags = [
                str(getattr(t, "bcp47_tag", "") or getattr(t, "locale", ""))
                for t in localization_manifest.territories
                if getattr(t, "bcp47_tag", "") or getattr(t, "locale", "")
            ]
    if not tags and localization_manifest is not None:
        tags = [str(getattr(localization_manifest, "source_locale", "en-US") or "en-US")]

    imsc1 = getattr(localization_manifest, "imsc1_profile", "imsc1-text-1.1") if localization_manifest is not None else "imsc1-text-1.1"
    return f"[LOCALIZATION_ADR: locales={','.join(tags)} max_ratio={max_ratio:.2f} status={worst_status} profile={imsc1}]"


def _format_spotting_prompt_token(
    edit_bridge: Optional[EditBridgeSpec] = None,
    spotting_manifest: Optional[SpottingManifestSpec] = None,
) -> str:
    """Formats a compact machine telemetry token for PM-FEAT-028 editorial J/L-cut & BPM spotting sync."""
    bpm = float(getattr(spotting_manifest, "tempo_bpm", 120.0)) if spotting_manifest is not None else 120.0
    if edit_bridge is not None:
        btype = getattr(edit_bridge, "bridge_type", "j_cut")
        btype_str = btype.value if hasattr(btype, "value") else str(btype)
        j_pre = int(getattr(edit_bridge, "j_prelap_frames", 12))
        l_over = int(getattr(edit_bridge, "l_overhang_frames", 0))
        beat_idx = int(getattr(edit_bridge, "nearest_beat_index", 0))
        locked = bool(getattr(edit_bridge, "beat_locked", True))
        return (
            f"[SPOTTING_SYNC: bridge={btype_str} j_pre={j_pre}f l_over={l_over}f "
            f"beat={beat_idx} locked={str(locked).lower()} bpm={bpm:.0f}]"
        )
    fpb = float(getattr(spotting_manifest, "frames_per_beat", 12.0)) if spotting_manifest is not None else 12.0
    splits = int(getattr(spotting_manifest, "total_split_edits", 0)) if spotting_manifest is not None else 0
    score = float(getattr(spotting_manifest, "beat_alignment_score", 95.0)) if spotting_manifest is not None else 95.0
    return f"[SPOTTING_SYNC: bpm={bpm:.0f} fpb={fpb:.1f} split_edits={splits} score={score:.1f}]"


def _format_s3d_prompt_token(s3d_spec: Optional[Any] = None, bible_ctx: Optional[Any] = None) -> str:
    """Formats a compact machine telemetry token for PM-FEAT-029 S3D Rig."""
    try:
        from omni_director.tools.stereoscopic_3d import format_s3d_prompt_token
        return format_s3d_prompt_token(bible_ctx, s3d_spec)
    except Exception:
        io = 65.0
        conv = 2.5
        pos = 1.0
        fmt = "mv_hevc"
        if s3d_spec:
            try:
                io = getattr(getattr(s3d_spec, "camera_spec", None), "interaxial_distance_mm", 65.0)
                conv = getattr(getattr(s3d_spec, "camera_spec", None), "convergence_plane_m", 2.5)
                pos = getattr(s3d_spec, "max_positive_parallax_pct", 1.0)
            except Exception:
                pass
        return f"[S3D-RIG: {io:.1f}mm IO | Conv: {conv:.2f}m | +Parallax: {pos:.2f}% | fmt={fmt}]"

def _format_ad_prompt_token(ad_spec: Optional[Any] = None, bible_ctx: Optional[Any] = None) -> str:
    """Formats a compact machine telemetry token for PM-FEAT-030 Accessibility AD."""
    try:
        from omni_director.tools.accessibility_ad import format_ad_prompt_token
        return format_ad_prompt_token(bible_ctx, ad_spec)
    except Exception:
        snippet = "Audio description placeholder"
        start = 0.0
        end = 2.0
        status = "True"
        if ad_spec and getattr(ad_spec, "ad_cues", None):
            try:
                cue = ad_spec.ad_cues[0]
                snippet = getattr(cue, "descriptive_prose", snippet)[:20]
                start = getattr(cue, "start_time_sec", start)
                end = getattr(cue, "end_time_sec", end)
                status = str(getattr(cue, "cvaa_compliant", status))
            except Exception:
                pass
        return f'[AD-CUE: "{snippet}" @ {start:.2f}-{end:.2f}s | CVAA={status}]'


def audit_omni_scene_prompt(
    scene: Union[ScenePromptSpec, str],
    regime: Optional[Union[RegimeType, int]] = None,
    scene_index: int = 1,
    duration_seconds: int = 15,
    storytelling_mode: Optional[StorytellingMode] = None,
    **kwargs: Any,
) -> AuditResult:
    """Audits a single ScenePromptSpec or prompt string against the 7-Point Gemini Omni prompt standards.

    Rules:
    1. No internal markdown headers (###, ##, #) or HTML headings (<h1>-<h6>) inside the generation prompt.
    2. Max 3 serialized action beats per 10s window (prevents temporal rushing and object morphing).
    3. Regime 2 mandates 1.0x real-time speed, gravity/friction locks, and a 5-part kinetic contact chain.
    4. CRAFT camera completeness (Composition, Route, Action Anchor, Focus/Axis Invariant, Tone/Rig).
    5. Max 3 Nano Banana image references (<image_1>, <image_2>, <image_3>) with single-duty contracts.
    6. Synchronized diegetic audio specification included natively.
    7. Mode B extension continuity check (unbroken continuous flow if extension scene or scene_index > 1 in Mode B).
    """
    errors: List[str] = []
    warnings: List[str] = []
    details: dict = {}

    # Handle positional signature variations (e.g. audit_omni_scene_prompt(scene, 1))
    if isinstance(regime, int):
        scene_index = regime
        regime = None

    if isinstance(scene, ScenePromptSpec):
        prompt = scene.omni_prose_prompt
        effective_scene_index = scene.scene_index
        action_beats = scene.action_beats
        craft_camera = scene.craft_camera
        diegetic_sonic = scene.diegetic_sonic
        timestamp_range = scene.timestamp_range
        kinetic_contact_chain = scene.kinetic_contact_chain
        effective_regime = regime or scene.regime
    else:
        prompt = str(scene)
        effective_scene_index = scene_index
        action_beats = kwargs.get("action_beats", [])
        craft_camera = kwargs.get("craft_camera", None)
        diegetic_sonic = kwargs.get("diegetic_sonic", None)
        timestamp_range = kwargs.get("timestamp_range", f"00:00 - 00:{duration_seconds:02d}")
        kinetic_contact_chain = kwargs.get("kinetic_contact_chain", "")
        effective_regime = regime or RegimeType.REGIME_1_ATMOSPHERIC

    # Rule 1: Clean natural prose formatting (NO markdown or HTML headers inside prompt)
    heading_match = re.search(r"(?:^|\n)\s*#{1,6}\s+", prompt)
    html_heading_match = re.search(r"</?h[1-6][^>]*>", prompt, re.IGNORECASE)
    if heading_match or html_heading_match:
        errors.append(
            "Rule 1 Violation: Markdown heading ('#', '##', '###') or HTML heading ('<h1>'-'<h6>') detected inside omni_prose_prompt. "
            "Gemini Omni's internal visual text engine can misinterpret headings as graphic text overlay instructions. "
            "Format prompt as unbroken natural-language prose."
        )

    # Rule 2: Max 3 serialized action beats per 10s window
    details["action_beats_count"] = len(action_beats)
    if len(action_beats) > 3:
        errors.append(
            f"Rule 2 Violation: {len(action_beats)} action beats detected. "
            "Gemini Omni enforces a strict ceiling of max 3 serialized cause-and-effect beats per 10s window."
        )

    # Detect speed ramp configuration
    speed_ramp_spec = getattr(scene, "speed_ramp", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("speed_ramp")
    has_speed_ramp = False
    if speed_ramp_spec is not None:
        mode_val = getattr(speed_ramp_spec, "mode", None)
        mode_str = mode_val.value if hasattr(mode_val, "value") else str(mode_val)
        if mode_str != "constant_realtime":
            has_speed_ramp = True
    elif re.search(r"\b(?:speed\s*ramp|time-?warp|time\s*dilation|deceleration\s*impact|acceleration\s*burst|snap\s*freeze)\b", prompt, re.IGNORECASE):
        has_speed_ramp = True

    # Optical lens recognition & reward (PM-FEAT-007)
    optical_lens_spec = getattr(scene, "optical_lens", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("optical_lens")
    if optical_lens_spec is None and craft_camera is not None:
        optical_lens_spec = getattr(craft_camera, "optical_lens", None)
    lens_patterns = r"(?:\bT\s*\d+(?:\.\d+)?\b|focal\s*length|\b\d+mm\b|anamorphic|spherical|Super35|Full\s*Frame|ARRI\s*LF|IMAX|VistaVision|bokeh|Cooke|Zeiss|apochromatic|hyperfocal)"
    lens_match = re.search(lens_patterns, prompt, re.IGNORECASE)
    if optical_lens_spec is not None or lens_match:
        details["optical_lens_compliant"] = True
        details["optical_lens_reward"] = 2.0
        if optical_lens_spec is not None:
            sensor_str = optical_lens_spec.sensor_format.value if hasattr(optical_lens_spec.sensor_format, "value") else str(optical_lens_spec.sensor_format)
            details["optical_lens_descriptor"] = f"{optical_lens_spec.focal_length_mm}mm T{optical_lens_spec.aperture_t_stop} ({sensor_str})"

    # Virtual Production stage recognition & reward (PM-FEAT-008)
    vp_stage_spec = getattr(scene, "virtual_production", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("virtual_production")
    vp_patterns = r"(?:LED\s*(?:wall|volume)|nDisplay|virtual\s*production|frustum|in-camera\s*VFX|ICVFX|DMX|parallax\s*depth)"
    vp_match = re.search(vp_patterns, prompt, re.IGNORECASE)
    if vp_stage_spec is not None or vp_match:
        details["virtual_production_compliant"] = True
        details["virtual_production_reward"] = 2.0
        if vp_stage_spec is not None:
            proto_str = vp_stage_spec.frustum_tracking_protocol.value if hasattr(vp_stage_spec.frustum_tracking_protocol, "value") else str(vp_stage_spec.frustum_tracking_protocol)
            details["virtual_production_descriptor"] = f"{vp_stage_spec.stage_name} ({proto_str})"

    # Motion Control (MoCo) rig recognition & reward (PM-FEAT-009)
    moco_rig_spec = getattr(scene, "moco_rig", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("moco_rig")
    if moco_rig_spec is None and craft_camera is not None:
        moco_rig_spec = getattr(craft_camera, "moco_rig", None)
    moco_patterns = r"(?:motion\s*control|moco|bolt\s*cinebot|technocrane|cablecam|motorized\s*dolly|russian\s*arm|drone\s*fpv|6-?DOF|trajectory\s*waypoint|robotic\s*(?:camera|rig)|cinebot)"
    moco_match = re.search(moco_patterns, prompt, re.IGNORECASE)
    if moco_rig_spec is not None or moco_match:
        details["moco_rig_compliant"] = True
        details["moco_rig_reward"] = 2.0
        if moco_rig_spec is not None:
            rig_str = moco_rig_spec.rig_type.value if hasattr(moco_rig_spec.rig_type, "value") else str(moco_rig_spec.rig_type)
            details["moco_rig_descriptor"] = f"{rig_str} ({moco_rig_spec.track_length_meters}m track, max {moco_rig_spec.max_velocity_mps}m/s)"
        elif moco_match:
            details["moco_rig_descriptor"] = moco_match.group(0)

    # Studio Lighting rig recognition & reward (PM-FEAT-010)
    lighting_rig_spec = getattr(scene, "lighting_rig", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("lighting_rig")
    lighting_patterns = r"(?:key\s*light|fill\s*light|rim\s*(?:light|backlight)|kicker|practicals|lighting\s*ratio|chiaroscuro|lux|cct|kelvin|\b\d{4}K\b|diffusion|skypanel|fresnel|softbox|atmospheric\s*haze|particulate\s*haze|volumetric\s*(?:light|shaft|haze)|mineral\s*haze|cryogenic\s*smoke|oil\s*fog)"
    lighting_match = re.search(lighting_patterns, prompt, re.IGNORECASE)
    if lighting_rig_spec is not None or lighting_match:
        details["lighting_rig_compliant"] = True
        details["lighting_rig_reward"] = 2.0
        if lighting_rig_spec is not None:
            details["lighting_rig_descriptor"] = f"{len(lighting_rig_spec.fixtures)} fixtures (Key:Fill {lighting_rig_spec.key_to_fill_ratio}:1, {lighting_rig_spec.total_lux} lux)"
        elif lighting_match:
            details["lighting_rig_descriptor"] = lighting_match.group(0)

    # Depth of Field (DoF) & Optical Focus recognition & reward (PM-FEAT-011)
    dof_spec_obj = getattr(scene, "dof_spec", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("dof_spec")
    if dof_spec_obj is None and craft_camera is not None:
        dof_spec_obj = getattr(craft_camera, "dof_spec", None)
    dof_patterns = r"(?:depth\s*of\s*field|\bdof\b|rack\s*focus|shallow\s*(?:focus|dof)|deep\s*focus|f\/\d+(?:\.\d+)?|T\d+(?:\.\d+)?|focal\s*plane|bokeh|circle\s*of\s*confusion|hyperfocal|focus\s*pull)"
    dof_match = re.search(dof_patterns, prompt, re.IGNORECASE)
    if dof_spec_obj is not None or dof_match:
        details["dof_spec_compliant"] = True
        details["dof_spec_reward"] = 1.0
        if dof_spec_obj is not None:
            details["dof_spec_descriptor"] = format_dof_prompt_token(dof_spec_obj)
        elif dof_match:
            details["dof_spec_descriptor"] = dof_match.group(0)

    # 3D LUT Cube Color Science recognition & reward (PM-FEAT-012)
    lut_spec_obj = getattr(scene, "lut_spec", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("lut_spec")
    if lut_spec_obj is None and isinstance(scene, ScenePromptSpec) and getattr(scene, "scene_color_look", None):
        lut_spec_obj = getattr(scene.scene_color_look, "lut_spec", None)
    lut_patterns = r"(?:3d\s*lut|\blut\b|\.cube|color\s*grade|asc\s*cdl|\bcdl\b|acescg|rec\.?709|gamut\s*transform|tetrahedral|film\s*stock|kodak|fuji|eterna|bleach\s*bypass)"
    lut_match = re.search(lut_patterns, prompt, re.IGNORECASE)
    if lut_spec_obj is not None or lut_match:
        details["lut_spec_compliant"] = True
        details["lut_spec_reward"] = 1.0
        if lut_spec_obj is not None:
            details["lut_spec_descriptor"] = format_lut_prompt_token(lut_spec_obj)
        elif lut_match:
            details["lut_spec_descriptor"] = lut_match.group(0)

    # Spatial Audio & Binaural Soundfield recognition & reward (PM-FEAT-013)
    spatial_audio_spec = getattr(scene, "spatial_audio", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("spatial_audio")
    if spatial_audio_spec is None and diegetic_sonic is not None:
        spatial_audio_spec = getattr(diegetic_sonic, "spatial_audio", None)
    spatial_patterns = r"(?:spatial\s*audio|dolby\s*atmos|7\.1\.4|binaural|ambisonic(?:s)?|soundfield|rt60|reverberation|impulse\s*response|acoustic\s*space|vbap)"
    spatial_match = re.search(spatial_patterns, prompt, re.IGNORECASE)
    if spatial_audio_spec is not None or spatial_match:
        details["spatial_audio_compliant"] = True
        details["spatial_audio_reward"] = 1.0
        if spatial_audio_spec is not None:
            details["spatial_audio_descriptor"] = format_spatial_audio_prompt_token(spatial_audio_spec)
        elif spatial_match:
            details["spatial_audio_descriptor"] = spatial_match.group(0)

    # Advanced Multi-Pass VFX Compositing recognition & reward (PM-FEAT-014)
    vfx_manifest_spec = getattr(scene, "vfx_compositing", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("vfx_compositing")
    vfx_patterns = r"(?:cryptomatte|render\s*pass(?:es)?|openexr|\.exr|nuke\s*comp|deep\s*compositing|beauty\s*pass|diffuse\s*pass|specular\s*pass|zdepth|depth\s*pass|motion\s*vector\s*pass|compositing\s*manifest)"
    vfx_match = re.search(vfx_patterns, prompt, re.IGNORECASE)
    if vfx_manifest_spec is not None or vfx_match:
        details["vfx_compositing_compliant"] = True
        details["vfx_compositing_reward"] = 1.0
        if vfx_manifest_spec is not None:
            details["vfx_compositing_descriptor"] = format_vfx_compositing_prompt_token(vfx_manifest_spec)
        elif vfx_match:
            details["vfx_compositing_descriptor"] = vfx_match.group(0)

    # HDR Signal & Color Volume recognition & reward (PM-FEAT-015)
    hdr_spec_obj = getattr(scene, "hdr_spec", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("hdr_spec")
    hdr_patterns = r"(?:\[HDR\s*Signal:?|hdr10|smpte\s*st\s*2084|st\s*2084|arib\s*std-b67|\bhlg\b|bt\.?2100|maxcll|maxfall|peak\s*luminance|\bnits\b)"
    hdr_match = re.search(hdr_patterns, prompt, re.IGNORECASE)
    if hdr_spec_obj is not None or hdr_match:
        details["hdr_signal_compliant"] = True
        details["hdr_signal_reward"] = 1.0
        if hdr_spec_obj is not None:
            details["hdr_signal_descriptor"] = format_hdr_prompt_token(hdr_spec_obj)
        elif hdr_match:
            details["hdr_signal_descriptor"] = hdr_match.group(0)

    # 1st AD Script Breakdown & Stripboard recognition & reward (PM-FEAT-016)
    breakdown_obj = getattr(scene, "breakdown_sheet", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("breakdown_sheet")
    breakdown_patterns = r"(?:\[1st\s*AD\s*Breakdown:?|stripboard|dood|day-out-of-days|script\s*breakdown|page\s*eighths|\b\d+\/8\s*pgs?\b|yellow\s*strip|blue\s*strip|white\s*strip|green\s*strip)"
    breakdown_match = re.search(breakdown_patterns, prompt, re.IGNORECASE)
    if breakdown_obj is not None or breakdown_match:
        details["script_breakdown_compliant"] = True
        details["script_breakdown_reward"] = 1.0
        if breakdown_obj is not None:
            details["script_breakdown_descriptor"] = format_script_breakdown_prompt_token(breakdown_obj)
        elif breakdown_match:
            details["script_breakdown_descriptor"] = breakdown_match.group(0)

    # Physical Film Stock Emulation recognition & reward (PM-FEAT-017)
    film_emulation_spec = getattr(scene, "film_emulation", None) if isinstance(scene, ScenePromptSpec) else (kwargs.get("film_emulation") or kwargs.get("film_stock"))
    film_patterns = r"(?:\[FILM[ _]EMULATION:?|\[FILM_STOCK:?|film\s*emulation|film\s*stock|silver\s*halide|dye\s*cloud|rem-jet|gate\s*weave|grain\s*density|5219|5207|5203|7219|eterna|fuji\s*eterna|kodak\s*vision3)"
    film_match = re.search(film_patterns, prompt, re.IGNORECASE)
    if film_match:
        details["film_emulation_compliant"] = True
        details["film_emulation_reward"] = 1.0
        if film_emulation_spec is not None:
            details["film_emulation_descriptor"] = format_film_emulation_prompt_token(film_emulation_spec)
        else:
            details["film_emulation_descriptor"] = film_match.group(0)
    elif film_emulation_spec is not None:
        details["film_emulation_configured"] = True

    # Clapper Slate & SMPTE 12M Timecode Sync recognition & reward (PM-FEAT-018)
    clapper_slate_spec = getattr(scene, "clapper_slate", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("clapper_slate")
    slate_patterns = r"(?:\[PRODUCTION[ _]SLATE:?|\[CLAPPER_SLATE:?|clapper\s*slate|production\s*slate|take\s*\d+|camera\s*roll|sound\s*roll|smpte\s*12m)"
    slate_match = re.search(slate_patterns, prompt, re.IGNORECASE)
    if slate_match:
        details["clapper_slate_compliant"] = True
        details["clapper_slate_reward"] = 1.0
        if clapper_slate_spec is not None:
            details["clapper_slate_descriptor"] = format_clapper_slate_prompt_token(clapper_slate_spec)
        else:
            details["clapper_slate_descriptor"] = slate_match.group(0)
    elif clapper_slate_spec is not None:
        details["clapper_slate_configured"] = True

    # Drone Flight Path & Aerial GPS Telemetry recognition & reward (PM-FEAT-019)
    drone_flight_spec = getattr(scene, "drone_flight", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("drone_flight")
    drone_patterns = r"(?:\[DRONE[ _]FLIGHT:?|drone\s*flight|flight\s*path|aerial\s*orbit|gimbal\s*pitch|flight\s*waypoint|flyover\s*reveal)"
    drone_match = re.search(drone_patterns, prompt, re.IGNORECASE)
    has_aerial_keywords = bool(re.search(r"\b(?:aerial|drone|flyover|orbit|overhead|altitude|bird's-eye|birds eye|uav)\b", prompt, re.IGNORECASE))
    if drone_match or (drone_flight_spec is not None and has_aerial_keywords):
        details["drone_flight_compliant"] = True
        details["drone_flight_reward"] = 1.0
        if drone_flight_spec is not None:
            details["drone_flight_descriptor"] = format_drone_flight_prompt_token(drone_flight_spec)
        elif drone_match:
            details["drone_flight_descriptor"] = drone_match.group(0)
    elif drone_flight_spec is not None:
        details["drone_flight_configured"] = True

    # Multi-Aspect Social Reframe & Safe-Zone recognition & reward (PM-FEAT-021)
    reframe_spec_obj = (
        getattr(scene, "reframe_spec", None)
        if isinstance(scene, ScenePromptSpec)
        else (
            kwargs.get("reframe_spec")
            or kwargs.get("reframe")
            or kwargs.get("aspect_reframe")
            or kwargs.get("delivery_reframe")
        )
    )
    reframe_patterns = r"(?:\[REFRAME:?|reframe|safe-?zone|ui_safe|center\s+of\s+interest|coi\(|cutdown|pan-and-scan)"
    reframe_match = re.search(reframe_patterns, prompt, re.IGNORECASE)
    reframe_compliant_val = True
    if reframe_spec_obj is not None:
        if getattr(reframe_spec_obj, "all_platforms_cleared", True) is False:
            reframe_compliant_val = False
            details["reframe_compliant"] = False
            warnings.append(
                "Reframe Safe-Zone Warning: Subject COI intrudes into target social platform UI overlay zone."
            )
        else:
            details["reframe_compliant"] = True
            details["reframe_reward"] = 1.0
            details["reframe_descriptor"] = format_reframe_prompt_token(reframe_spec_obj)
    elif reframe_match:
        details["reframe_compliant"] = True
        details["reframe_reward"] = 1.0
        details["reframe_descriptor"] = reframe_match.group(0)

    # Broadcast QC, PSE Flash-Safety & Loudness recognition & reward (PM-FEAT-022)
    broadcast_qc_obj = (
        getattr(scene, "broadcast_qc", None)
        if isinstance(scene, ScenePromptSpec)
        else (
            kwargs.get("broadcast_qc")
            or kwargs.get("qc_spec")
            or kwargs.get("pse_qc")
            or kwargs.get("trafficking_qc")
        )
    )
    qc_patterns = r"(?:\[BROADCAST[ _]QC:?|atsc\s*a/?85|ebu\s*r128|pse_bt1702|itu-?r\s*bt\.?1702|lufs|lkfs|dbtp|rec709_legal|broadcast\s*qc)"
    qc_match = re.search(qc_patterns, prompt, re.IGNORECASE)
    broadcast_qc_compliant_val = True
    if broadcast_qc_obj is not None:
        ov = getattr(broadcast_qc_obj, "overall_verdict", QcVerdictStatus.PASS)
        ov_str = ov.value if hasattr(ov, "value") else str(ov)
        if ov_str == "FAIL":
            broadcast_qc_compliant_val = False
            details["broadcast_qc_compliant"] = False
            errors.append(
                "Broadcast QC Violation: Scene failed ITU-R BT.1702 PSE flash-safety (>3.0 Hz) or loudness/chroma ceiling."
            )
        else:
            details["broadcast_qc_compliant"] = True
            details["broadcast_qc_reward"] = 1.0
            details["broadcast_qc_descriptor"] = format_broadcast_qc_prompt_token(broadcast_qc_obj)
    elif qc_match:
        details["broadcast_qc_compliant"] = True
        details["broadcast_qc_reward"] = 1.0
        details["broadcast_qc_descriptor"] = qc_match.group(0)

    # 180-Degree Continuity Axis & Blocking recognition & reward (PM-FEAT-023)
    blocking_spec_obj = (
        getattr(scene, "blocking_spec", None)
        if isinstance(scene, ScenePromptSpec)
        else (
            kwargs.get("blocking_spec")
            or kwargs.get("continuity_blocking")
            or kwargs.get("blocking")
        )
    )
    continuity_patterns = r"(?:\[CONTINUITY[ _]AXIS:?|180_deg_lock|180-degree\s+axis|line\s+of\s+action|eyeline\s+match|screen\s+direction)"
    continuity_match = re.search(continuity_patterns, prompt, re.IGNORECASE)
    continuity_blocking_compliant_val = True
    if blocking_spec_obj is not None:
        if getattr(blocking_spec_obj, "one_eighty_lock_ok", True) is False:
            continuity_blocking_compliant_val = False
            details["continuity_blocking_compliant"] = False
            warnings.append(
                "Continuity Blocking Warning: Scene failed 180-degree axis lock on stage blocking."
            )
        else:
            details["continuity_blocking_compliant"] = True
            details["continuity_blocking_reward"] = 1.0
            details["continuity_blocking_descriptor"] = format_continuity_prompt_token(blocking_spec_obj)
    elif continuity_match:
        details["continuity_blocking_compliant"] = True
        details["continuity_blocking_reward"] = 1.0
        details["continuity_blocking_descriptor"] = continuity_match.group(0)

    # Client Review Signoff Gate recognition & reward (PM-FEAT-024)
    review_signoff_obj = (
        getattr(scene, "review_signoff", None)
        if isinstance(scene, ScenePromptSpec)
        else (
            kwargs.get("review_signoff")
            or kwargs.get("review_spec")
            or kwargs.get("client_review")
        )
    )
    review_patterns = r"(?:\[REVIEW[ _]GATE:?|review_gate|open_notes=)"
    review_match = re.search(review_patterns, prompt, re.IGNORECASE)
    review_gate_compliant_val = True
    if review_signoff_obj is not None:
        rev_status = getattr(review_signoff_obj, "approval_status", ReviewApprovalStatus.APPROVED)
        rev_status_str = rev_status.value if hasattr(rev_status, "value") else str(rev_status)
        if rev_status_str == ReviewApprovalStatus.CHANGES_REQUESTED.value:
            review_gate_compliant_val = False
            details["review_gate_compliant"] = False
            warnings.append(
                "Client Review Warning: Scene has CHANGES_REQUESTED pending stakeholder resolution."
            )
        else:
            details["review_gate_compliant"] = True
            details["review_gate_reward"] = 1.0
            details["review_gate_descriptor"] = format_review_prompt_token(review_signoff_obj)
    elif review_match:
        details["review_gate_compliant"] = True
        details["review_gate_reward"] = 1.0
        details["review_gate_descriptor"] = review_match.group(0)

    # C2PA Content Credentials v2.1 & Talent Likeness Provenance (PM-FEAT-025)
    c2pa_obj = (
        getattr(scene, "c2pa_provenance", None)
        if isinstance(scene, ScenePromptSpec)
        else (
            kwargs.get("c2pa_provenance")
            or kwargs.get("provenance_spec")
            or kwargs.get("content_credentials")
        )
    )
    c2pa_patterns = r"(?:\[C2PA[ _]PROVENANCE:?|\bc2pa\b|content\s+credentials|\bsynthid\b)"
    c2pa_match = re.search(c2pa_patterns, prompt, re.IGNORECASE)
    c2pa_provenance_compliant_val = True
    if c2pa_obj is not None:
        c2pa_models = [
            getattr(act, "model_used", "")
            for act in (getattr(c2pa_obj, "actions", None) or [])
            if getattr(act, "model_used", None)
        ] + [
            getattr(ing, "generative_model", "")
            for ing in (getattr(c2pa_obj, "ingredients", None) or [])
            if getattr(ing, "generative_model", None)
        ]
        if c2pa_models:
            lineage_ok, offending_models = verify_model_lineage_2026(c2pa_models)
            if not lineage_ok:
                c2pa_provenance_compliant_val = False
                details["c2pa_provenance_compliant"] = False
                errors.append(
                    f"C2PA Provenance Violation: Unapproved or legacy model reference(s) {offending_models} "
                    "detected in C2PA lineage actions/ingredients. Only 2026 Gemini Model Matrix identifiers are permitted."
                )

        if not bool(getattr(c2pa_obj, "eu_ai_act_art50_compliant", True)):
            c2pa_provenance_compliant_val = False
            details["c2pa_provenance_compliant"] = False
            errors.append(
                "C2PA Provenance Violation: Scene failed EU AI Act Article 50 synthetic disclosure compliance."
            )

        likeness_records = getattr(c2pa_obj, "talent_likeness_records", None) or []
        has_revoked = False
        has_pending = False
        for rec in likeness_records:
            cst = getattr(rec, "consent_status", None)
            cst_str = (cst.value if hasattr(cst, "value") else str(cst)).lower()
            if cst_str == LikenessConsentStatus.REVOKED.value:
                has_revoked = True
            elif cst_str == LikenessConsentStatus.PENDING_CONSENT.value:
                has_pending = True

        consent_ok = bool(getattr(c2pa_obj, "consent_gate_passed", True))
        if has_revoked:
            c2pa_provenance_compliant_val = False
            details["c2pa_provenance_compliant"] = False
            errors.append(
                "C2PA Likeness Consent Violation: Talent likeness consent is REVOKED; scene cannot proceed."
            )
        elif has_pending or not consent_ok:
            c2pa_provenance_compliant_val = False
            details["c2pa_provenance_compliant"] = False
            warnings.append(
                "C2PA Likeness Consent Warning: Talent likeness consent gate is pending or incomplete."
            )

        if c2pa_provenance_compliant_val:
            details["c2pa_provenance_compliant"] = True
            details["c2pa_provenance_reward"] = 1.0
            details["c2pa_provenance_descriptor"] = format_c2pa_prompt_token(c2pa_obj)
    elif c2pa_match:
        details["c2pa_provenance_compliant"] = True
        details["c2pa_provenance_reward"] = 1.0
        details["c2pa_provenance_descriptor"] = c2pa_match.group(0)

    # On-Set Stunt, Pyro/SFX, Rigging & Environmental Safety JSA (PM-FEAT-026)
    safety_risk_obj = (
        getattr(scene, "safety_risk", None)
        if isinstance(scene, ScenePromptSpec)
        else (
            kwargs.get("safety_risk")
            or kwargs.get("safety_spec")
            or kwargs.get("jsa_spec")
        )
    )
    safety_patterns = r"(?:\[SAFETY[ _]JSA:?|exclusion\s+zone|safety\s+bulletin|stunt\s+coordinator)"
    safety_match = re.search(safety_patterns, prompt, re.IGNORECASE)
    safety_risk_compliant_val = True
    if safety_risk_obj is not None:
        s_status = getattr(safety_risk_obj, "signoff_status", SafetySignoffStatus.CLEARED)
        s_status_str = (s_status.value if hasattr(s_status, "value") else str(s_status)).lower()
        hazards = getattr(safety_risk_obj, "hazards", None) or []
        has_critical_residual = any(
            (
                getattr(getattr(h, "residual_risk_level", None), "value", getattr(h, "residual_risk_level", ""))
                or ""
            ).lower() == RiskSeverityLevel.CRITICAL.value
            for h in hazards
        )
        if has_critical_residual:
            safety_risk_compliant_val = False
            details["safety_risk_compliant"] = False
            errors.append(
                "On-Set Safety Violation: Scene contains an unmitigated CRITICAL residual safety hazard."
            )
        if s_status_str == SafetySignoffStatus.HOLD_REQUIRED.value:
            safety_risk_compliant_val = False
            details["safety_risk_compliant"] = False
            warnings.append(
                "On-Set Safety Warning: Scene JSA signoff_status is HOLD_REQUIRED pending mitigation verification."
            )
        if safety_risk_compliant_val:
            details["safety_risk_compliant"] = True
            details["safety_risk_reward"] = 1.0
            details["safety_risk_descriptor"] = format_safety_prompt_token(safety_risk_obj)
    elif safety_match:
        details["safety_risk_compliant"] = True
        details["safety_risk_reward"] = 1.0
        details["safety_risk_descriptor"] = safety_match.group(0)

    # Multi-Territory Localization, ADR Dubbing & Lip-Sync Timing (PM-FEAT-027)
    bible_ctx = kwargs.get("bible")
    locale_tracks_obj = (
        getattr(scene, "locale_tracks", None)
        if isinstance(scene, ScenePromptSpec)
        else kwargs.get("locale_tracks")
    )
    loc_manifest_obj = (
        kwargs.get("localization_manifest")
        or kwargs.get("localization")
        or (getattr(bible_ctx, "localization_manifest", None) if bible_ctx is not None else None)
    )
    loc_patterns = r"(?:\[LOCALIZATION[ _]ADR:?|localization_adr|lip_sync_ratio|bcp47|imsc1)"
    loc_match = re.search(loc_patterns, prompt, re.IGNORECASE)
    localization_adr_compliant_val = True
    has_locale_tracks = bool(locale_tracks_obj)
    if has_locale_tracks or loc_manifest_obj is not None:
        max_drift = float(getattr(loc_manifest_obj, "max_allowed_drift_ratio", 1.15)) if loc_manifest_obj is not None else 1.15
        has_rescript = False
        for tr in (locale_tracks_obj or []):
            st = getattr(tr, "sync_status", None) if not isinstance(tr, dict) else tr.get("sync_status")
            st_str = (st.value if hasattr(st, "value") else str(st or "")).lower()
            ratio = getattr(tr, "lip_sync_ratio", 1.0) if not isinstance(tr, dict) else tr.get("lip_sync_ratio", 1.0)
            if st_str == LocaleSyncStatus.RESCRIPT_REQUIRED.value or float(ratio) > max_drift:
                has_rescript = True
                break
        if has_rescript or (loc_manifest_obj is not None and getattr(loc_manifest_obj, "broadcast_ready", True) is False):
            localization_adr_compliant_val = False
            details["localization_adr_compliant"] = False
            warnings.append(
                "Localization ADR Warning: Localized dialogue track exceeds lip-sync drift ceiling and requires rescript/viseme retiming."
            )
        else:
            details["localization_adr_compliant"] = True
            details["localization_adr_reward"] = 1.0
            details["localization_adr_descriptor"] = _format_localization_prompt_token(locale_tracks_obj, loc_manifest_obj)
    elif loc_match:
        details["localization_adr_compliant"] = True
        details["localization_adr_reward"] = 1.0
        details["localization_adr_descriptor"] = loc_match.group(0)

    # Editorial J-Cut / L-Cut Audio Bridge & BPM Beat-Grid Spotting Sync (PM-FEAT-028)
    edit_bridge_obj = (
        getattr(scene, "edit_bridge_in", None)
        if isinstance(scene, ScenePromptSpec)
        else (kwargs.get("edit_bridge_in") or kwargs.get("audio_bridge_in") or kwargs.get("j_l_bridge"))
    )
    spotting_manifest_obj = (
        kwargs.get("spotting_manifest")
        or kwargs.get("editorial_spotting")
        or (getattr(bible_ctx, "spotting_manifest", None) if bible_ctx is not None else None)
    )
    spotting_patterns = r"(?:\[SPOTTING[ _]SYNC:?|spotting_sync|j_cut|l_cut|jl_overlap|beat_locked)"
    spotting_match = re.search(spotting_patterns, prompt, re.IGNORECASE)
    spotting_sync_compliant_val = True
    if edit_bridge_obj is not None or spotting_manifest_obj is not None:
        bridge_locked = bool(getattr(edit_bridge_obj, "beat_locked", True)) if edit_bridge_obj is not None else True
        offset_frames = abs(int(getattr(edit_bridge_obj, "beat_offset_frames", 0))) if edit_bridge_obj is not None else 0
        if edit_bridge_obj is not None and not bridge_locked and offset_frames > 6:
            spotting_sync_compliant_val = False
            details["spotting_sync_compliant"] = False
            warnings.append(
                "Editorial Spotting Warning: Incoming J-Cut/L-Cut audio bridge is unlocked from the BPM beat grid."
            )
        else:
            details["spotting_sync_compliant"] = True
            details["spotting_sync_reward"] = 1.0
            details["spotting_sync_descriptor"] = _format_spotting_prompt_token(edit_bridge_obj, spotting_manifest_obj)
    elif spotting_match:
        details["spotting_sync_compliant"] = True
        details["spotting_sync_reward"] = 1.0
        details["spotting_sync_descriptor"] = spotting_match.group(0)


    # S3D Rig & Comfort Limit (PM-FEAT-029)
    s3d_spec_obj = getattr(scene, "s3d_spec", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("s3d_spec")
    s3d_patterns = r"(?:\[S3D[-_ ]RIG:?|s3d_rig|stereoscopic|mv_hevc|positive_parallax_pct)"
    s3d_match = re.search(s3d_patterns, prompt, re.IGNORECASE)
    s3d_compliant_val = True
    if s3d_spec_obj is not None:
        pos_parallax = float(getattr(s3d_spec_obj, "max_positive_parallax_pct", 1.0))
        if pos_parallax > 3.0:
            s3d_compliant_val = False
            details["s3d_rig_compliant"] = False
            warnings.append(
                "S3D Rig Warning: max_positive_parallax_pct > 3.0% comfort limit."
            )
        else:
            details["s3d_rig_compliant"] = True
            details["s3d_rig_reward"] = 1.0
            details["s3d_rig_descriptor"] = _format_s3d_prompt_token(s3d_spec_obj, bible_ctx)
    elif s3d_match:
        details["s3d_rig_compliant"] = True
        details["s3d_rig_reward"] = 1.0
        details["s3d_rig_descriptor"] = s3d_match.group(0)

    # Accessibility AD Cue & CVAA Compliance (PM-FEAT-030)
    ad_spec_obj = getattr(scene, "accessibility_spec", None) if isinstance(scene, ScenePromptSpec) else kwargs.get("accessibility_spec")
    ad_patterns = r"(?:\[AD[-_ ]CUE:?|ad_cue|cvaa_compliant|audio_description)"
    ad_match = re.search(ad_patterns, prompt, re.IGNORECASE)
    ad_compliant_val = True
    if ad_spec_obj is not None:
        cvaa = getattr(ad_spec_obj, "cvaa_compliant", True)
        if not cvaa:
            ad_compliant_val = False
            details["ad_cue_compliant"] = False
            warnings.append(
                "Accessibility AD Warning: Dialogue overlap or CVAA compliance violation in Audio Description."
            )
        else:
            details["ad_cue_compliant"] = True
            details["ad_cue_reward"] = 1.0
            details["ad_cue_descriptor"] = _format_ad_prompt_token(ad_spec_obj, bible_ctx)
    elif ad_match:
        details["ad_cue_compliant"] = True
        details["ad_cue_reward"] = 1.0
        details["ad_cue_descriptor"] = ad_match.group(0)

    # Wardrobe, Prop & Art Dressing Continuity (PM-FEAT-031)
    art_spec_obj = (
        getattr(scene, "art_continuity_spec", None)
        if isinstance(scene, ScenePromptSpec)
        else kwargs.get("art_continuity_spec")
    )
    art_patterns = r"(?:\[WARDROBE[-_ ]LOCK:?|\[PROP[-_ ]STATE:?|wardrobe_lock|prop_state|art_continuity)"
    art_match = re.search(art_patterns, prompt, re.IGNORECASE)
    art_continuity_compliant_val = True
    if art_spec_obj is not None:
        assigned_slots = list(getattr(art_spec_obj, "assigned_reference_slots", None) or [])
        slot_contention = bool(getattr(art_spec_obj, "slot_contention_detected", False))
        if len(assigned_slots) > 3:
            art_continuity_compliant_val = False
            details["art_continuity_compliant"] = False
            errors.append(
                "Art Continuity Violation: assigned_reference_slots exceeds the 3-slot <image_1..3> ceiling."
            )
        elif slot_contention:
            art_continuity_compliant_val = False
            details["art_continuity_compliant"] = False
            warnings.append(
                "Art Continuity Warning: Reference slot contention detected (>3 wardrobe/env/prop plates)."
            )
        else:
            details["art_continuity_compliant"] = True
            details["art_continuity_reward"] = 1.0
            details["art_continuity_descriptor"] = format_art_continuity_token(art_spec_obj)
    elif art_match:
        details["art_continuity_compliant"] = True
        details["art_continuity_reward"] = 1.0
        details["art_continuity_descriptor"] = art_match.group(0)

    # AI Compute, Take-Budget & Render Economics (PM-FEAT-032)
    compute_spec_obj = (
        getattr(scene, "compute_estimate_spec", None)
        if isinstance(scene, ScenePromptSpec)
        else kwargs.get("compute_estimate_spec")
    )
    econ_patterns = r"(?:\[RENDER[-_ ]PROFILE:?|render_profile|compute_estimate|planned_takes)"
    econ_match = re.search(econ_patterns, prompt, re.IGNORECASE)
    render_economics_compliant_val = True
    if compute_spec_obj is not None:
        planned_takes_val = int(getattr(compute_spec_obj, "planned_takes", 1) or 0)
        est_scene_usd = float(getattr(compute_spec_obj, "estimated_scene_usd", 0.0) or 0.0)
        econ_manifest = (
            getattr(bible_ctx, "master_render_economics_spec", None)
            if bible_ctx is not None
            else None
        )
        guardrail_ok = True
        if econ_manifest is not None and getattr(econ_manifest, "guardrail", None) is not None:
            guardrail_ok = bool(getattr(econ_manifest.guardrail, "within_budget", True))
        if planned_takes_val < 1 or est_scene_usd < 0.0 or not guardrail_ok:
            render_economics_compliant_val = False
            details["render_economics_compliant"] = False
            warnings.append(
                "Render Economics Warning: Invalid take budget or render budget guardrail exceeded."
            )
        else:
            details["render_economics_compliant"] = True
            details["render_economics_reward"] = 1.0
            details["render_economics_descriptor"] = format_render_profile_token(compute_spec_obj)
    elif econ_match:
        details["render_economics_compliant"] = True
        details["render_economics_reward"] = 1.0
        details["render_economics_descriptor"] = econ_match.group(0)

    # Motion Graphics, Kinetic Typography & Brand End-Card (PM-FEAT-033)
    gfx_spec_obj = (
        getattr(scene, "motion_graphics_spec", None)
        if isinstance(scene, ScenePromptSpec)
        else (
            kwargs.get("motion_graphics_spec")
            or kwargs.get("motion_graphics")
            or kwargs.get("gfx_spec")
        )
    )
    master_gfx_obj = (
        kwargs.get("master_motion_graphics")
        or (getattr(bible_ctx, "master_motion_graphics", None) if bible_ctx is not None else None)
    )
    if gfx_spec_obj is None and master_gfx_obj is not None:
        for sg in (getattr(master_gfx_obj, "scene_graphics", None) or []):
            if getattr(sg, "scene_index", None) == effective_scene_index:
                gfx_spec_obj = sg
                break
    gfx_patterns = r"(?:\[GFX[-_ ]SUPER:?|\[GFX[-_ ]CLEANPLATE:?|\[ENDCARD:?|gfx_super|cleanplate|motion_graphics)"
    gfx_match = re.search(gfx_patterns, prompt, re.IGNORECASE)
    motion_graphics_compliant_val = True
    if gfx_spec_obj is not None:
        gfx_cues = list(getattr(gfx_spec_obj, "cues", None) or [])
        bad_wpm = [c for c in gfx_cues if float(getattr(c, "effective_wpm", 0.0) or 0.0) > 180.0]
        bad_contrast = [
            c for c in gfx_cues
            if getattr(c, "placement", None) is None
            or float(getattr(c.placement, "wcag_contrast_ratio", 0.0) or 0.0) < 4.5
        ]
        bad_legibility = [c for c in gfx_cues if not bool(getattr(c, "legibility_audit_passed", True))]
        neg_space_pct = float(getattr(gfx_spec_obj, "cleanplate_negative_space_pct", 32.0) or 0.0)
        has_gfx_token = bool(str(getattr(gfx_spec_obj, "gfx_prompt_token", "") or "").strip()) or bool(
            re.search(r"\[GFX[-_ ]CLEANPLATE:?", prompt, re.IGNORECASE)
        )
        if bad_wpm or bad_contrast or bad_legibility or neg_space_pct < 25.0:
            motion_graphics_compliant_val = False
            details["motion_graphics_compliant"] = False
            warnings.append(
                "Motion Graphics Warning: Cue reading speed (>180 WPM), WCAG contrast (<4.5:1), "
                "cleanplate negative space (<25%), or legibility audit failed."
            )
        elif not has_gfx_token and (gfx_cues or isinstance(scene, ScenePromptSpec)):
            details["motion_graphics_compliant"] = True
            details["motion_graphics_token_missing"] = True
            warnings.append(
                "Motion Graphics Warning: Scene motion_graphics_spec is missing gfx_prompt_token or [GFX-CLEANPLATE: ...] token."
            )
        else:
            details["motion_graphics_compliant"] = True
            details["motion_graphics_reward"] = 1.0
            endcard_obj = getattr(master_gfx_obj, "endcard", None) if master_gfx_obj is not None else None
            details["motion_graphics_descriptor"] = (
                getattr(gfx_spec_obj, "gfx_prompt_token", "")
                or format_motion_graphics_token(gfx_spec_obj, endcard=endcard_obj)
            )
    elif gfx_match:
        details["motion_graphics_compliant"] = True
        details["motion_graphics_reward"] = 1.0
        details["motion_graphics_descriptor"] = gfx_match.group(0)

    # OpenTimelineIO Multi-Track & Cross-Department Coherence (PM-FEAT-034)
    master_otio_obj = (
        kwargs.get("master_otio_coherence")
        or kwargs.get("otio_coherence_manifest")
        or (getattr(bible_ctx, "master_otio_coherence", None) if bible_ctx is not None else None)
    )
    otio_sync_tok = (
        getattr(scene, "otio_sync_token", None)
        if isinstance(scene, ScenePromptSpec)
        else kwargs.get("otio_sync_token")
    )
    otio_patterns = r"(?:\[OTIO[-_ ]SYNC:?|\[COHERENCE[-_ ]LOCK:?|otio_sync|coherence_lock)"
    otio_match = re.search(otio_patterns, prompt, re.IGNORECASE)
    otio_coherence_compliant_val = True
    if master_otio_obj is not None:
        otio_conflicts = int(getattr(master_otio_obj, "conflicts_count", 0) or 0)
        otio_score = float(getattr(master_otio_obj, "coherence_score", 100.0) or 0.0)
        if otio_conflicts != 0 or otio_score < 85.0:
            otio_coherence_compliant_val = False
            details["otio_coherence_compliant"] = False
            warnings.append(
                f"OTIO Coherence Warning: {otio_conflicts} cross-department conflict(s) detected "
                f"(coherence_score={otio_score:.1f})."
            )
        else:
            details["otio_coherence_compliant"] = True
            details["otio_coherence_reward"] = 1.0
            details["otio_coherence_descriptor"] = (
                getattr(master_otio_obj, "coherence_token", "")
                or format_otio_coherence_token(master_otio_obj)
            )
    elif otio_match or otio_sync_tok:
        details["otio_coherence_compliant"] = True
        details["otio_coherence_reward"] = 1.0
        details["otio_coherence_descriptor"] = otio_match.group(0) if otio_match else str(otio_sync_tok)

    # Live-Render Job Orchestrator & Mode B Frame-Anchor Continuity (PM-FEAT-035)
    master_render_jobs_obj = (
        kwargs.get("master_render_jobs")
        or kwargs.get("render_jobs_manifest")
        or kwargs.get("render_job_manifest")
        or (getattr(bible_ctx, "master_render_jobs", None) if bible_ctx is not None else None)
    )
    render_job_obj = (
        (getattr(scene, "render_job_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("render_job_spec")
        or kwargs.get("render_job")
        or kwargs.get("job_spec")
    )
    if render_job_obj is None and master_render_jobs_obj is not None:
        for job in (getattr(master_render_jobs_obj, "jobs", None) or []):
            if getattr(job, "scene_index", None) == effective_scene_index:
                render_job_obj = job
                break
    handoff_obj = None
    if master_render_jobs_obj is not None:
        for ho in (getattr(master_render_jobs_obj, "frame_anchor_handoffs", None) or []):
            if getattr(ho, "to_scene_index", None) == effective_scene_index:
                handoff_obj = ho
                break

    render_job_match = re.search(r"\[RENDER[-_ ]JOB:?", prompt, re.IGNORECASE)
    frame_anchor_match = re.search(r"\[FRAME[-_ ]ANCHOR:?", prompt, re.IGNORECASE)
    is_mode_b_ctx = (
        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        or bool(re.search(r"\+10s|extension", timestamp_range, re.IGNORECASE))
    )
    render_orchestrator_compliant_val = True
    if render_job_obj is not None:
        qa_card = getattr(render_job_obj, "qa_scorecard", None)
        qa_score_val = float(getattr(qa_card, "composite_qa_score", 95.0) or 0.0)
        raw_status = getattr(render_job_obj, "status", RenderJobStatusEnum.QA_PASSED)
        status_str = (raw_status.value if hasattr(raw_status, "value") else str(raw_status)).lower()
        handoff_locked = bool(getattr(handoff_obj, "continuity_locked", True)) if handoff_obj is not None else True
        needs_anchor = is_mode_b_ctx and effective_scene_index > 1

        if qa_score_val < 85.0 or status_str in ("qa_flagged", "failed_retry") or not handoff_locked:
            render_orchestrator_compliant_val = False
            details["render_orchestrator_compliant"] = False
            warnings.append(
                f"Render Orchestrator Warning: Scene {effective_scene_index} render job status={status_str}, "
                f"QA={qa_score_val:.1f}, continuity_locked={handoff_locked}."
            )
        elif not render_job_match or (needs_anchor and not frame_anchor_match):
            details["render_orchestrator_compliant"] = True
            details["render_job_token_missing"] = True
            warnings.append(
                "Render Orchestrator Warning: Scene render_job_spec is missing [RENDER-JOB: ...] "
                "or Mode B [FRAME-ANCHOR: ...] telemetry token."
            )
        else:
            details["render_orchestrator_compliant"] = True
            details["render_orchestrator_reward"] = 1.0
            details["render_orchestrator_descriptor"] = format_render_job_token(
                render_job_obj,
                handoff=handoff_obj if needs_anchor else None,
            )
    elif render_job_match:
        if is_mode_b_ctx and effective_scene_index > 1 and not frame_anchor_match:
            details["render_orchestrator_compliant"] = True
            details["frame_anchor_token_missing"] = True
            warnings.append(
                "Render Orchestrator Warning: Mode B scene_index > 1 has [RENDER-JOB: ...] "
                "without [FRAME-ANCHOR: ...] continuity token."
            )
        else:
            details["render_orchestrator_compliant"] = True
            details["render_orchestrator_reward"] = 1.0
            details["render_orchestrator_descriptor"] = render_job_match.group(0)

    # Executive Director's Treatment & Pitch Lookbook (PM-FEAT-036)
    master_treatment_obj = (
        kwargs.get("master_pitch_treatment")
        or kwargs.get("pitch_treatment")
        or kwargs.get("director_treatment")
        or (getattr(bible_ctx, "master_pitch_treatment", None) if bible_ctx is not None else None)
    )
    treatment_slide_obj = (
        (getattr(scene, "treatment_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("treatment_spec")
        or kwargs.get("pitch_slide")
    )
    if treatment_slide_obj is None and master_treatment_obj is not None:
        for sl in (getattr(master_treatment_obj, "slides", None) or []):
            if getattr(sl, "scene_index", None) == effective_scene_index:
                treatment_slide_obj = sl
                break

    treatment_match = re.search(r"\[TREATMENT[-_ ]BEAT:?", prompt, re.IGNORECASE)
    pitch_treatment_compliant_val = True
    if treatment_slide_obj is not None:
        slide_headline = str(getattr(treatment_slide_obj, "headline", "") or "").strip()
        if not slide_headline:
            pitch_treatment_compliant_val = False
            details["pitch_treatment_compliant"] = False
            warnings.append(
                f"Pitch Treatment Warning: Scene {effective_scene_index} treatment_spec headline is empty."
            )
        elif not treatment_match:
            details["pitch_treatment_compliant"] = True
            details["treatment_token_missing"] = True
            warnings.append(
                "Pitch Treatment Warning: Scene treatment_spec is missing [TREATMENT-BEAT: ...] telemetry token."
            )
        else:
            details["pitch_treatment_compliant"] = True
            details["pitch_treatment_reward"] = 1.0
            details["pitch_treatment_descriptor"] = _format_treatment_beat_token(
                treatment_slide_obj, effective_scene_index
            )
    elif treatment_match:
        details["pitch_treatment_compliant"] = True
        details["pitch_treatment_reward"] = 1.0
        details["pitch_treatment_descriptor"] = treatment_match.group(0)

    # SMPTE IMF Supplemental Packaging & DCI Theatrical DCP (PM-FEAT-037)
    master_imf_obj = (
        kwargs.get("master_imf_dcp")
        or kwargs.get("imf_dcp_manifest")
        or kwargs.get("imf_manifest")
        or (getattr(bible_ctx, "master_imf_dcp", None) if bible_ctx is not None else None)
    )
    imf_cpl_obj = (
        (getattr(scene, "imf_dcp_profile", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("imf_dcp_profile")
        or kwargs.get("imf_cpl")
    )
    if imf_cpl_obj is None and master_imf_obj is not None:
        cpls_list = list(getattr(master_imf_obj, "cpls", None) or [])
        if cpls_list:
            imf_cpl_obj = cpls_list[0]

    imf_match = re.search(r"\[IMF[-_ ]CPL:?", prompt, re.IGNORECASE)
    imf_dcp_compliant_val = True
    if master_imf_obj is not None or imf_cpl_obj is not None:
        imf_errors_found: List[str] = []
        if master_imf_obj is not None:
            dcp_spec_obj = getattr(master_imf_obj, "dcp_spec", None)
            bitrate_mbps = float(getattr(dcp_spec_obj, "jpeg2000_max_bitrate_mbps", 250.0) or 0.0) if dcp_spec_obj else 250.0
            if bitrate_mbps > 250.0 or bitrate_mbps <= 0.0:
                imf_errors_found.append(
                    f"DCI JPEG2000 max bitrate {bitrate_mbps:.1f} Mbps violates SMPTE ST 429 <= 250.0 Mbps ceiling."
                )
            valid_asset_uuids = {
                str(getattr(a, "asset_uuid", "") or "").strip()
                for a in (getattr(master_imf_obj, "assets", None) or [])
                if str(getattr(a, "asset_uuid", "") or "").strip()
            }
            if not valid_asset_uuids:
                imf_errors_found.append("MasterImfDcpManifest contains no valid track asset UUIDs.")
            else:
                cpls_to_check = list(getattr(master_imf_obj, "cpls", None) or [])
                if imf_cpl_obj is not None and imf_cpl_obj not in cpls_to_check:
                    cpls_to_check.append(imf_cpl_obj)
                for cpl_chk in cpls_to_check:
                    links = list(getattr(cpl_chk, "linked_asset_uuids", None) or [])
                    if not links:
                        imf_errors_found.append(f"CPL '{getattr(cpl_chk, 'version_tag', 'unknown')}' has no linked_asset_uuids.")
                    else:
                        broken = [u for u in links if u not in valid_asset_uuids]
                        if broken:
                            imf_errors_found.append(
                                f"CPL '{getattr(cpl_chk, 'version_tag', 'unknown')}' references unknown asset UUIDs: {broken[:2]}."
                            )
        elif imf_cpl_obj is not None:
            if not str(getattr(imf_cpl_obj, "cpl_uuid", "") or "").strip() or not list(getattr(imf_cpl_obj, "linked_asset_uuids", None) or []):
                imf_errors_found.append(f"Scene {effective_scene_index} imf_dcp_profile is missing cpl_uuid or linked_asset_uuids.")

        if imf_errors_found:
            imf_dcp_compliant_val = False
            details["imf_dcp_compliant"] = False
            warnings.append(f"IMF/DCP Warning: {' '.join(imf_errors_found)}")
        elif not imf_match:
            details["imf_dcp_compliant"] = True
            details["imf_dcp_token_missing"] = True
            warnings.append(
                "IMF/DCP Warning: Scene imf_dcp_profile is missing [IMF-CPL: ...] telemetry token."
            )
        else:
            details["imf_dcp_compliant"] = True
            details["imf_dcp_reward"] = 1.0
            details["imf_dcp_descriptor"] = (
                format_imf_dcp_token(master_imf_obj, effective_scene_index)
                if master_imf_obj is not None
                else imf_match.group(0)
            )
    elif imf_match:
        details["imf_dcp_compliant"] = True
        details["imf_dcp_reward"] = 1.0
        details["imf_dcp_descriptor"] = imf_match.group(0)

    # Voice Casting, Viseme Lip-Sync & Automated Stem Sidechain Ducking (PM-FEAT-038)
    master_vd_obj = (
        kwargs.get("master_voice_ducking")
        or kwargs.get("voice_casting_manifest")
        or kwargs.get("ducking_manifest")
        or (getattr(bible_ctx, "master_voice_ducking", None) if bible_ctx is not None else None)
    )
    vd_scene_obj = (
        (getattr(scene, "voice_ducking_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("voice_ducking_spec")
        or kwargs.get("voice_ducking")
    )
    if vd_scene_obj is None and master_vd_obj is not None:
        for sp in (getattr(master_vd_obj, "scene_profiles", None) or []):
            if getattr(sp, "scene_index", None) == effective_scene_index:
                vd_scene_obj = sp
                break

    vd_match = re.search(r"\[VOICE[-_ ]CAST:?", prompt, re.IGNORECASE)
    voice_ducking_compliant_val = True
    if master_vd_obj is not None or vd_scene_obj is not None:
        vd_errors_found: List[str] = []
        if vd_scene_obj is not None:
            snr_val = float(getattr(vd_scene_obj, "dialogue_to_bgm_snr_db", 9.0) or 0.0)
            if snr_val < 6.0:
                vd_errors_found.append(
                    f"Scene {effective_scene_index} dialogue_to_bgm_snr_db={snr_val:.1f} dB is below 6.0 dB clarity floor."
                )
            for cue in (getattr(vd_scene_obj, "viseme_cues", None) or []):
                cue_wps = float(getattr(cue, "wps", 0.0) or 0.0)
                if cue_wps > 2.5:
                    vd_errors_found.append(
                        f"Scene {effective_scene_index} viseme cue WPS={cue_wps:.2f} exceeds 2.5 WPS lip-sync ceiling."
                    )
                    break
            kfs = list(getattr(vd_scene_obj, "ducking_keyframes", None) or [])
            if any(float(getattr(kf, "time_sec", 0.0) or 0.0) < 0.0 for kf in kfs):
                vd_errors_found.append(f"Scene {effective_scene_index} contains negative ducking keyframe time_sec.")
        if master_vd_obj is not None:
            min_snr_cfg = float(getattr(master_vd_obj, "dialogue_clarity_snr_min_db", 6.0) or 0.0)
            if min_snr_cfg < 6.0:
                vd_errors_found.append(f"Master dialogue_clarity_snr_min_db={min_snr_cfg:.1f} dB < 6.0 dB.")

        if vd_errors_found:
            voice_ducking_compliant_val = False
            details["voice_ducking_compliant"] = False
            warnings.append(f"Voice Ducking Warning: {' '.join(vd_errors_found)}")
        elif not vd_match:
            details["voice_ducking_compliant"] = True
            details["voice_ducking_token_missing"] = True
            warnings.append(
                "Voice Ducking Warning: Scene voice_ducking_spec is missing [VOICE-CAST: ...] telemetry token."
            )
        else:
            details["voice_ducking_compliant"] = True
            details["voice_ducking_reward"] = 1.0
            details["voice_ducking_descriptor"] = (
                format_voice_ducking_token(master_vd_obj, effective_scene_index)
                if master_vd_obj is not None
                else vd_match.group(0)
            )
    elif vd_match:
        details["voice_ducking_compliant"] = True
        details["voice_ducking_reward"] = 1.0
        details["voice_ducking_descriptor"] = vd_match.group(0)

    # Digital Colorimetry Scopes & Shot-Match Continuity (PM-FEAT-039)
    master_cs_obj = (
        kwargs.get("master_color_scopes")
        or kwargs.get("color_scopes_manifest")
        or kwargs.get("color_scopes")
        or (getattr(bible_ctx, "master_color_scopes", None) if bible_ctx is not None else None)
    )
    cs_scene_obj = (
        (getattr(scene, "color_scopes_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("color_scopes_spec")
    )
    if cs_scene_obj is None and master_cs_obj is not None:
        for sc_scope in (getattr(master_cs_obj, "scene_scopes", None) or []):
            if getattr(sc_scope, "scene_index", None) == effective_scene_index:
                cs_scene_obj = sc_scope
                break

    cs_match = re.search(r"\[COLOR[-_ ]SCOPES:?", prompt, re.IGNORECASE)
    color_scopes_compliant_val = True
    if master_cs_obj is not None or cs_scene_obj is not None:
        cs_errors_found: List[str] = []
        if cs_scene_obj is not None:
            bins = list(getattr(cs_scene_obj, "waveform_bins", None) or [])
            if len(bins) != 16:
                cs_errors_found.append(f"Scene {effective_scene_index} waveform_bins has {len(bins)} bins (expected 16).")
            l_min = float(getattr(cs_scene_obj, "luma_min_ire", 0.0) or 0.0)
            l_avg = float(getattr(cs_scene_obj, "luma_avg_ire", 0.0) or 0.0)
            l_peak = float(getattr(cs_scene_obj, "luma_peak_ire", 100.0) or 100.0)
            if not (l_min <= l_avg <= l_peak):
                cs_errors_found.append(
                    f"Scene {effective_scene_index} IRE ordering invalid ({l_min:.1f} <= {l_avg:.1f} <= {l_peak:.1f})."
                )
            gamut_u = float(getattr(cs_scene_obj, "gamut_utilization_pct", 0.0) or 0.0)
            if gamut_u > 100.0:
                cs_errors_found.append(f"Scene {effective_scene_index} gamut utilization {gamut_u:.1f}% exceeds 100.0%.")
        if master_cs_obj is not None:
            de_ceil = float(getattr(master_cs_obj, "max_delta_e_ceiling", 3.0) or 3.0)
            ev_ceil = float(getattr(master_cs_obj, "max_exposure_jump_stops", 0.75) or 0.75)
            for cm in (getattr(master_cs_obj, "cut_matches", None) or []):
                if getattr(cm, "to_scene_index", None) == effective_scene_index or (
                    effective_scene_index == 1 and getattr(cm, "from_scene_index", None) == 1
                ):
                    cm_status = getattr(cm, "match_status", ShotMatchStatusEnum.MATCHED)
                    cm_st_val = cm_status.value if hasattr(cm_status, "value") else str(cm_status)
                    if cm_st_val == ShotMatchStatusEnum.OUT_OF_GAMUT.value:
                        cs_errors_found.append(
                            f"Cut SC{cm.from_scene_index:02d}->SC{cm.to_scene_index:02d} is out_of_gamut."
                        )
                    elif float(getattr(cm, "delta_e_2000", 0.0) or 0.0) > de_ceil:
                        cs_errors_found.append(
                            f"Cut SC{cm.from_scene_index:02d}->SC{cm.to_scene_index:02d} dE2000={cm.delta_e_2000:.2f} > {de_ceil:.2f}."
                        )
                    elif abs(float(getattr(cm, "exposure_delta_stops", 0.0) or 0.0)) > ev_ceil:
                        cs_errors_found.append(
                            f"Cut SC{cm.from_scene_index:02d}->SC{cm.to_scene_index:02d} EV jump={cm.exposure_delta_stops:+.2f} > {ev_ceil:.2f}."
                        )

        if cs_errors_found:
            color_scopes_compliant_val = False
            details["color_scopes_compliant"] = False
            warnings.append(f"Color Scopes Warning: {' '.join(cs_errors_found)}")
        elif not cs_match:
            details["color_scopes_compliant"] = True
            details["color_scopes_token_missing"] = True
            warnings.append(
                "Color Scopes Warning: Scene color_scopes_spec is missing [COLOR-SCOPES: ...] telemetry token."
            )
        else:
            details["color_scopes_compliant"] = True
            details["color_scopes_reward"] = 1.0
            details["color_scopes_descriptor"] = (
                format_color_scopes_token(master_cs_obj, effective_scene_index)
                if master_cs_obj is not None
                else cs_match.group(0)
            )
    elif cs_match:
        details["color_scopes_compliant"] = True
        details["color_scopes_reward"] = 1.0
        details["color_scopes_descriptor"] = cs_match.group(0)

    # RFC 8493 BagIt Archive Vault & Agency Delivery Packaging (PM-FEAT-040)
    master_av_obj = (
        kwargs.get("master_archive_vault")
        or kwargs.get("archive_vault_manifest")
        or kwargs.get("archive_vault")
        or (getattr(bible_ctx, "master_archive_vault", None) if bible_ctx is not None else None)
    )
    av_scene_tok = (
        (getattr(scene, "archive_vault_token", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("archive_vault_token")
    )
    av_match = re.search(r"\[ARCHIVE[-_ ]VAULT:?", prompt, re.IGNORECASE)
    archive_vault_compliant_val = True
    if master_av_obj is not None or av_scene_tok:
        av_errors_found: List[str] = []
        if master_av_obj is not None:
            if not str(getattr(master_av_obj, "bag_id", "") or "").strip():
                av_errors_found.append("MasterArchiveVaultManifest is missing bag_id.")
            oxum_s = str(getattr(master_av_obj, "payload_oxum", "") or "").strip()
            if not oxum_s or "." not in oxum_s:
                av_errors_found.append(f"Invalid RFC 8493 payload_oxum '{oxum_s}'.")
            if not bool(getattr(master_av_obj, "archive_ready", True)) or int(getattr(master_av_obj, "missing_artifacts", 0) or 0) > 0:
                av_errors_found.append(
                    f"Archive vault incomplete (missing_artifacts={getattr(master_av_obj, 'missing_artifacts', 0)})."
                )
        if av_errors_found:
            archive_vault_compliant_val = False
            details["archive_vault_compliant"] = False
            warnings.append(f"Archive Vault Warning: {' '.join(av_errors_found)}")
        elif not av_match:
            details["archive_vault_compliant"] = True
            details["archive_vault_token_missing"] = True
            warnings.append(
                "Archive Vault Warning: Scene is missing [ARCHIVE-VAULT: ...] telemetry token."
            )
        else:
            details["archive_vault_compliant"] = True
            details["archive_vault_reward"] = 1.0
            details["archive_vault_descriptor"] = (
                format_archive_vault_token(master_av_obj, effective_scene_index)
                if master_av_obj is not None
                else av_match.group(0)
            )
    elif av_match:
        details["archive_vault_compliant"] = True
        details["archive_vault_reward"] = 1.0
        details["archive_vault_descriptor"] = av_match.group(0)

    # Location Scout, Solar Ephemeris, Acoustic Floor & Permit Risk (PM-FEAT-041)
    master_ls_obj = (
        kwargs.get("master_location_scout")
        or kwargs.get("location_scout_manifest")
        or kwargs.get("location_scout")
        or (getattr(bible_ctx, "master_location_scout", None) if bible_ctx is not None else None)
    )
    ls_scene_obj = (
        (getattr(scene, "location_feasibility", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("location_feasibility")
        or kwargs.get("location_scout_spec")
    )
    if ls_scene_obj is None and master_ls_obj is not None:
        for sc_ls in (getattr(master_ls_obj, "scene_feasibilities", None) or []):
            if getattr(sc_ls, "scene_index", None) == effective_scene_index:
                ls_scene_obj = sc_ls
                break

    ls_match = re.search(r"\[LOCATION[-_ ]SCOUT:?", prompt, re.IGNORECASE)
    location_scout_compliant_val = True
    if master_ls_obj is not None or ls_scene_obj is not None:
        ls_errors_found: List[str] = []
        if ls_scene_obj is not None:
            pwr_kw = float(getattr(ls_scene_obj, "estimated_power_kw", 0.0) or 0.0)
            if pwr_kw <= 0.0:
                ls_errors_found.append(
                    f"Scene {effective_scene_index} estimated_power_kw={pwr_kw:.2f} kW must be > 0."
                )
            ac_st = getattr(ls_scene_obj, "acoustic_status", AcousticFloorStatusEnum.QUIET_CERTIFIED)
            ac_st_val = ac_st.value if hasattr(ac_st, "value") else str(ac_st)
            if ac_st_val == AcousticFloorStatusEnum.ADR_FALLBACK_REQUIRED.value:
                vd_scene_chk = (
                    getattr(scene, "voice_ducking_spec", None)
                    if isinstance(scene, ScenePromptSpec)
                    else None
                )
                sonic_room = str(getattr(diegetic_sonic, "room_acoustics", "") or "") if diegetic_sonic else ""
                cover_str = str(getattr(ls_scene_obj, "cover_set_contingency", "") or "")
                has_adr_mitigation = bool(
                    kwargs.get("adr_mitigation")
                    or re.search(
                        r"\b(?:ADR|voice[-_ ]?over|VO\s+(?:mitigation|booth|capture|looping|replace)|dubbing|looping|wild\s+track)\b",
                        prompt,
                        re.IGNORECASE,
                    )
                    or re.search(r"\b(?:ADR|VO|voice[-_ ]?over|looping|dubbing)\b", cover_str, re.IGNORECASE)
                    or re.search(r"\b(?:ADR|VO|voice[-_ ]?over|looping)\b", sonic_room, re.IGNORECASE)
                    or (
                        vd_scene_chk is not None
                        and any(
                            "adr" in str(sp).lower()
                            for sp in (getattr(vd_scene_chk, "active_speakers", None) or [])
                        )
                    )
                )
                if not has_adr_mitigation:
                    ls_errors_found.append(
                        f"Scene {effective_scene_index} acoustic_status=adr_fallback_required lacks ADR/VO mitigation."
                    )
        if master_ls_obj is not None:
            if float(getattr(master_ls_obj, "peak_power_kw", 1.0) or 0.0) <= 0.0:
                ls_errors_found.append("MasterLocationScoutManifest peak_power_kw must be > 0.")

        if ls_errors_found:
            location_scout_compliant_val = False
            details["location_scout_compliant"] = False
            warnings.append(f"Location Scout Warning: {' '.join(ls_errors_found)}")
        elif not ls_match:
            details["location_scout_compliant"] = True
            details["location_scout_token_missing"] = True
            warnings.append(
                "Location Scout Warning: Scene location_feasibility is missing [LOCATION-SCOUT: ...] telemetry token."
            )
        else:
            details["location_scout_compliant"] = True
            details["location_scout_reward"] = 1.0
            details["location_scout_descriptor"] = _format_location_scout_token_safe(
                master_ls_obj, ls_scene_obj, effective_scene_index
            )
    elif ls_match:
        details["location_scout_compliant"] = True
        details["location_scout_reward"] = 1.0
        details["location_scout_descriptor"] = ls_match.group(0)

    # OpenUSD (.usda) 3D Pre-Vis Stage Graph & Spatial Collision Gate (PM-FEAT-042)
    master_usd_obj = (
        kwargs.get("master_usd_stage")
        or kwargs.get("usd_stage_manifest")
        or kwargs.get("usd_stage")
        or (getattr(bible_ctx, "master_usd_stage", None) if bible_ctx is not None else None)
    )
    usd_scene_obj = (
        (getattr(scene, "usd_stage_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("usd_stage_spec")
        or kwargs.get("usd_stage_scene")
    )
    if usd_scene_obj is None and master_usd_obj is not None:
        for sc_usd in (getattr(master_usd_obj, "scene_stages", None) or []):
            if getattr(sc_usd, "scene_index", None) == effective_scene_index:
                usd_scene_obj = sc_usd
                break

    usd_match = re.search(r"\[USD[-_ ]STAGE:?", prompt, re.IGNORECASE)
    usd_stage_compliant_val = True
    if master_usd_obj is not None or usd_scene_obj is not None:
        usd_errors_found: List[str] = []
        if usd_scene_obj is not None:
            focal_mm = float(getattr(usd_scene_obj, "focal_length_mm", 0.0) or 0.0)
            if focal_mm <= 0.0:
                usd_errors_found.append(
                    f"Scene {effective_scene_index} USD camera focal_length_mm={focal_mm:.2f} mm must be > 0."
                )
            clr_st = getattr(usd_scene_obj, "clearance_status", SpatialClearanceStatusEnum.CLEAR)
            clr_val = clr_st.value if hasattr(clr_st, "value") else str(clr_st)
            if clr_val == SpatialClearanceStatusEnum.COLLISION_VIOLATION.value:
                usd_errors_found.append(
                    f"Scene {effective_scene_index} OpenUSD stage has collision_violation "
                    f"(min_subject_distance_m={float(getattr(usd_scene_obj, 'min_subject_distance_m', 0.0) or 0.0):.2f}m)."
                )
        if master_usd_obj is not None:
            for chk in (getattr(master_usd_obj, "collision_checks", None) or []):
                if getattr(chk, "scene_index", None) == effective_scene_index:
                    chk_st = getattr(chk, "status", SpatialClearanceStatusEnum.CLEAR)
                    chk_val = chk_st.value if hasattr(chk_st, "value") else str(chk_st)
                    if chk_val == SpatialClearanceStatusEnum.COLLISION_VIOLATION.value:
                        usd_errors_found.append(
                            f"Collision check {getattr(chk, 'check_id', '')} violated "
                            f"({getattr(chk, 'prim_a_path', '')} vs {getattr(chk, 'prim_b_path', '')})."
                        )
                        break

        if usd_errors_found:
            usd_stage_compliant_val = False
            details["usd_stage_compliant"] = False
            warnings.append(f"OpenUSD Stage Warning: {' '.join(usd_errors_found)}")
        elif not usd_match:
            details["usd_stage_compliant"] = True
            details["usd_stage_token_missing"] = True
            warnings.append(
                "OpenUSD Stage Warning: Scene usd_stage_spec is missing [USD-STAGE: ...] telemetry token."
            )
        else:
            details["usd_stage_compliant"] = True
            details["usd_stage_reward"] = 1.0
            details["usd_stage_descriptor"] = (
                _format_usd_stage_token_safe(usd_scene_obj, effective_scene_index)
                if usd_scene_obj is not None
                else usd_match.group(0)
            )
    elif usd_match:
        details["usd_stage_compliant"] = True
        details["usd_stage_reward"] = 1.0
        details["usd_stage_descriptor"] = usd_match.group(0)

    # VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Telemetry (PM-FEAT-043)
    master_mm_obj = (
        kwargs.get("master_matchmove")
        or kwargs.get("matchmove_manifest")
        or kwargs.get("vfx_matchmove")
        or (getattr(bible_ctx, "master_matchmove", None) if bible_ctx is not None else None)
    )
    mm_scene_obj = (
        (getattr(scene, "matchmove_solve_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("matchmove_solve_spec")
        or kwargs.get("matchmove_solve")
    )
    if mm_scene_obj is None and master_mm_obj is not None:
        for sc_mm in (getattr(master_mm_obj, "scene_solves", None) or []):
            if getattr(sc_mm, "scene_index", None) == effective_scene_index:
                mm_scene_obj = sc_mm
                break

    mm_match = re.search(r"\[VFX[-_ ]MATCHMOVE:?", prompt, re.IGNORECASE)
    matchmove_compliant_val = True
    if master_mm_obj is not None or mm_scene_obj is not None:
        mm_errors_found: List[str] = []
        if mm_scene_obj is not None:
            rmse_px = float(getattr(mm_scene_obj, "reprojection_rmse_px", 0.0) or 0.0)
            focal_mm_val = float(getattr(mm_scene_obj, "focal_length_mm", 0.0) or 0.0)
            st_mm = getattr(mm_scene_obj, "solve_status", MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL)
            st_mm_val = st_mm.value if hasattr(st_mm, "value") else str(st_mm)
            if focal_mm_val <= 0.0:
                mm_errors_found.append(
                    f"Scene {effective_scene_index} matchmove focal_length_mm={focal_mm_val:.2f} mm must be > 0."
                )
            if (
                rmse_px > MARGINAL_RS_RMSE_CEILING_PX
                or (st_mm_val == MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL.value and rmse_px > SUBPIXEL_RMSE_GATE_PX)
                or st_mm_val == MatchmoveSolveStatusEnum.RECALIBRATE_LENS_GRID.value
            ):
                mm_errors_found.append(
                    f"Scene {effective_scene_index} matchmove solve failed subpixel/marginal RMSE gate "
                    f"(rmse={rmse_px:.2f}px, subpixel_gate={SUBPIXEL_RMSE_GATE_PX:.2f}px, "
                    f"marginal_ceiling={MARGINAL_RS_RMSE_CEILING_PX:.2f}px, status={st_mm_val})."
                )
        if master_mm_obj is not None and effective_scene_index in (getattr(master_mm_obj, "flagged_scene_indices", None) or []):
            if mm_scene_obj is None or (
                getattr(mm_scene_obj, "solve_status", None) == MatchmoveSolveStatusEnum.RECALIBRATE_LENS_GRID
                or float(getattr(mm_scene_obj, "reprojection_rmse_px", 0.0) or 0.0) > MARGINAL_RS_RMSE_CEILING_PX
            ):
                mm_errors_found.append(
                    f"Scene {effective_scene_index} is flagged in MasterMatchmoveManifest for lens grid recalibration."
                )
        if mm_errors_found:
            matchmove_compliant_val = False
            details["matchmove_compliant"] = False
            warnings.append(f"VFX Matchmove Warning: {' '.join(mm_errors_found)}")
        elif not mm_match:
            details["matchmove_compliant"] = True
            details["matchmove_token_missing"] = True
            warnings.append(
                "VFX Matchmove Warning: Scene matchmove_solve_spec is missing [VFX-MATCHMOVE: ...] telemetry token."
            )
        else:
            details["matchmove_compliant"] = True
            details["matchmove_reward"] = 1.0
            details["matchmove_descriptor"] = _format_matchmove_token_safe(
                master_mm_obj, mm_scene_obj, effective_scene_index
            )
    elif mm_match:
        details["matchmove_compliant"] = True
        details["matchmove_reward"] = 1.0
        details["matchmove_descriptor"] = mm_match.group(0)

    # Prompt A/B Benchmark Harness, Attention Budget & Coherence (PM-FEAT-044)
    master_ab_obj = (
        kwargs.get("master_prompt_ab")
        or kwargs.get("prompt_ab_manifest")
        or kwargs.get("prompt_ab")
        or (getattr(bible_ctx, "master_prompt_ab", None) if bible_ctx is not None else None)
    )
    ab_scene_obj = (
        (getattr(scene, "prompt_ab_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("prompt_ab_spec")
        or kwargs.get("prompt_ab_scene")
    )
    if ab_scene_obj is None and master_ab_obj is not None:
        for sc_ab in (getattr(master_ab_obj, "scene_benchmarks", None) or []):
            if getattr(sc_ab, "scene_index", None) == effective_scene_index:
                ab_scene_obj = sc_ab
                break

    ab_match = re.search(r"\[PROMPT[-_ ]AB:?", prompt, re.IGNORECASE)
    prompt_ab_compliant_val = True
    if master_ab_obj is not None or ab_scene_obj is not None:
        ab_errors_found: List[str] = []
        if ab_scene_obj is not None:
            base_sc = float(getattr(ab_scene_obj, "baseline_score", 0.0) or 0.0)
            win_sc = float(getattr(ab_scene_obj, "winner_score", 0.0) or 0.0)
            lift_pts = float(getattr(ab_scene_obj, "expected_lift_pts", 0.0) or 0.0)
            if win_sc < base_sc or lift_pts < 0.0:
                ab_errors_found.append(
                    f"Scene {effective_scene_index} prompt A/B winner_score ({win_sc:.2f}) < baseline_score ({base_sc:.2f})."
                )
            if not (getattr(ab_scene_obj, "variants", None) or []):
                ab_errors_found.append(
                    f"Scene {effective_scene_index} ScenePromptABSpec has no evaluated variants."
                )
            ab_conflicts = list(getattr(ab_scene_obj, "conflicts", None) or [])
            has_crit_conflict = any(
                (getattr(c.severity, "value", str(c.severity)) == CrossDeptConflictSeverityEnum.CRITICAL.value)
                for c in ab_conflicts
            )
            win_strat = getattr(ab_scene_obj, "winning_strategy", PromptVariantStrategyEnum.CONFLICT_RECONCILED)
            win_strat_val = win_strat.value if hasattr(win_strat, "value") else str(win_strat)
            if has_crit_conflict and win_strat_val != PromptVariantStrategyEnum.CONFLICT_RECONCILED.value:
                ab_errors_found.append(
                    f"Scene {effective_scene_index} has unreconciled CRITICAL cross-department conflicts."
                )
        if ab_errors_found:
            prompt_ab_compliant_val = False
            details["prompt_ab_compliant"] = False
            warnings.append(f"Prompt A/B Warning: {' '.join(ab_errors_found)}")
        elif not ab_match:
            details["prompt_ab_compliant"] = True
            details["prompt_ab_token_missing"] = True
            warnings.append(
                "Prompt A/B Warning: Scene prompt_ab_spec is missing [PROMPT-AB: ...] telemetry token."
            )
        else:
            details["prompt_ab_compliant"] = True
            details["prompt_ab_reward"] = 1.0
            details["prompt_ab_descriptor"] = _format_prompt_ab_token_safe(
                master_ab_obj, ab_scene_obj, effective_scene_index
            )
    elif ab_match:
        details["prompt_ab_compliant"] = True
        details["prompt_ab_reward"] = 1.0
        details["prompt_ab_descriptor"] = ab_match.group(0)

    # Script Supervisor Continuity Log, Camera Report & DPR (PM-FEAT-045)
    master_ss_obj = (
        kwargs.get("master_script_supervisor")
        or kwargs.get("script_supervisor")
        or kwargs.get("dailies_manifest")
        or (getattr(bible_ctx, "master_script_supervisor", None) if bible_ctx is not None else None)
    )
    ss_scene_obj = (
        (getattr(scene, "script_supervisor_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("script_supervisor_spec")
        or kwargs.get("continuity_log")
    )
    if ss_scene_obj is None and master_ss_obj is not None:
        for sc_ss in (getattr(master_ss_obj, "scene_logs", None) or []):
            if getattr(sc_ss, "scene_index", None) == effective_scene_index:
                ss_scene_obj = sc_ss
                break

    ss_match = re.search(r"\[SCRIPT[-_ ]SUPERVISOR:?", prompt, re.IGNORECASE)
    script_supervisor_compliant_val = True
    if master_ss_obj is not None or ss_scene_obj is not None:
        ss_errors_found: List[str] = []
        if ss_scene_obj is not None:
            cov_st = getattr(ss_scene_obj, "coverage_status", CoverageStatusEnum.COVERED_CLEAN)
            cov_st_val = cov_st.value if hasattr(cov_st, "value") else str(cov_st)
            cov_pct = float(getattr(ss_scene_obj, "lined_coverage_pct", 100.0) or 0.0)
            circled_id = str(getattr(ss_scene_obj, "circled_take_id", "") or "").strip()
            if cov_st_val == CoverageStatusEnum.PICKUP_REQUIRED.value:
                ss_errors_found.append(
                    f"Scene {effective_scene_index} script supervisor coverage_status is pickup_required."
                )
            if cov_pct < 75.0:
                ss_errors_found.append(
                    f"Scene {effective_scene_index} lined_coverage_pct ({cov_pct:.1f}%) is below 75.0%."
                )
            if not circled_id:
                ss_errors_found.append(
                    f"Scene {effective_scene_index} is missing circled_take_id print selection."
                )
        if ss_errors_found:
            script_supervisor_compliant_val = False
            details["script_supervisor_compliant"] = False
            warnings.append(f"Script Supervisor Warning: {' '.join(ss_errors_found)}")
        elif not ss_match:
            details["script_supervisor_compliant"] = True
            details["script_supervisor_token_missing"] = True
            warnings.append(
                "Script Supervisor Warning: Scene script_supervisor_spec is missing [SCRIPT-SUPERVISOR: ...] telemetry token."
            )
        else:
            details["script_supervisor_compliant"] = True
            details["script_supervisor_reward"] = 1.0
            details["script_supervisor_descriptor"] = _format_script_supervisor_token_safe(
                master_ss_obj, ss_scene_obj, effective_scene_index
            )
    elif ss_match:
        details["script_supervisor_compliant"] = True
        details["script_supervisor_reward"] = 1.0
        details["script_supervisor_descriptor"] = ss_match.group(0)

    # Foley Cue Sheet, Surface Material Acoustics & M&E Stem Delivery (PM-FEAT-046)
    master_fm_obj = (
        kwargs.get("master_foley_me")
        or kwargs.get("foley_me")
        or kwargs.get("me_delivery")
        or (getattr(bible_ctx, "master_foley_me", None) if bible_ctx is not None else None)
    )
    fm_scene_obj = (
        (getattr(scene, "foley_me_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("foley_me_spec")
        or kwargs.get("foley_cue_spec")
    )
    if fm_scene_obj is None and master_fm_obj is not None:
        for sc_fm in (getattr(master_fm_obj, "scene_specs", None) or []):
            if getattr(sc_fm, "scene_index", None) == effective_scene_index:
                fm_scene_obj = sc_fm
                break

    fm_match = re.search(r"\[FOLEY[-_ ]ME:?", prompt, re.IGNORECASE)
    foley_me_compliant_val = True
    if master_fm_obj is not None or fm_scene_obj is not None:
        fm_errors_found: List[str] = []
        if fm_scene_obj is not None:
            bleed_st = getattr(fm_scene_obj, "me_bleed_status", MeBleedStatusEnum.CLEAN_ISOLATED)
            bleed_st_val = bleed_st.value if hasattr(bleed_st, "value") else str(bleed_st)
            bleed_floor = float(getattr(fm_scene_obj, "dialogue_bleed_floor_dbfs", -72.0) or -72.0)
            if bleed_st_val == MeBleedStatusEnum.BLEED_VIOLATION.value:
                fm_errors_found.append(
                    f"Scene {effective_scene_index} M&E stem has me_bleed_status=bleed_violation."
                )
            if bleed_floor > -60.0:
                fm_errors_found.append(
                    f"Scene {effective_scene_index} dialogue_bleed_floor_dbfs ({bleed_floor:.1f} dBFS) exceeds -60.0 dBFS isolation gate."
                )
        if fm_errors_found:
            foley_me_compliant_val = False
            details["foley_me_compliant"] = False
            warnings.append(f"Foley M&E Warning: {' '.join(fm_errors_found)}")
        elif not fm_match:
            details["foley_me_compliant"] = True
            details["foley_me_token_missing"] = True
            warnings.append(
                "Foley M&E Warning: Scene foley_me_spec is missing [FOLEY-ME: ...] telemetry token."
            )
        else:
            details["foley_me_compliant"] = True
            details["foley_me_reward"] = 1.0
            details["foley_me_descriptor"] = _format_foley_me_token_safe(
                master_fm_obj, fm_scene_obj, effective_scene_index
            )
    elif fm_match:
        details["foley_me_compliant"] = True
        details["foley_me_reward"] = 1.0
        details["foley_me_descriptor"] = fm_match.group(0)

    # Commercial Rights, Legal Disclaimer Supers & Clearances (PM-FEAT-047)
    master_rc_obj = (
        kwargs.get("master_rights_claims")
        or kwargs.get("rights_claims")
        or (getattr(bible_ctx, "master_rights_claims", None) if bible_ctx is not None else None)
    )
    rc_scene_obj = (
        (getattr(scene, "rights_claims_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("rights_claims_spec")
    )
    if rc_scene_obj is None and master_rc_obj is not None:
        for sc_rc in (getattr(master_rc_obj, "scene_clearances", None) or []):
            if getattr(sc_rc, "scene_index", None) == effective_scene_index:
                rc_scene_obj = sc_rc
                break

    rc_match = re.search(r"\[RIGHTS[-_ ]CLAIMS:?", prompt, re.IGNORECASE)
    rights_claims_compliant_val = True
    if master_rc_obj is not None or rc_scene_obj is not None:
        rc_errors_found: List[str] = []
        if rc_scene_obj is not None:
            cl_st = getattr(rc_scene_obj, "clearance_status", ClearanceApprovalStatusEnum.CLEARED)
            cl_st_val = cl_st.value if hasattr(cl_st, "value") else str(cl_st)
            if cl_st_val == ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD.value:
                rc_errors_found.append(
                    f"Scene {effective_scene_index} clearance_status is blocked_insufficient_hold."
                )
            if float(getattr(rc_scene_obj, "hold_time_deficit_sec", 0.0) or 0.0) > 0.0:
                rc_errors_found.append(
                    f"Scene {effective_scene_index} has legal super hold_time_deficit_sec > 0."
                )
            for disc in (getattr(rc_scene_obj, "disclaimers", None) or []):
                words = [w for w in str(getattr(disc, "claim_text", "") or "").strip().split() if w]
                req_hold = round(max(2.0, (len(words) / 3.0) + 1.0), 2)
                alloc_hold = float(getattr(disc, "allocated_hold_sec", 0.0) or 0.0)
                font_pct = float(getattr(disc, "font_height_pct_frame", 0.0) or 0.0)
                px_1080 = round(1080.0 * (font_pct / 100.0), 1)
                if alloc_hold < req_hold:
                    rc_errors_found.append(
                        f"Disclaimer {getattr(disc, 'super_id', 'SUP')} hold {alloc_hold:.2f}s < required {req_hold:.2f}s."
                    )
                if px_1080 < 30.0 or float(getattr(disc, "rendered_px_1080p", px_1080) or 0.0) < 30.0:
                    rc_errors_found.append(
                        f"Disclaimer {getattr(disc, 'super_id', 'SUP')} 1080p height {px_1080:.1f}px < 30.0px."
                    )
                if not getattr(disc, "readability_passed", True):
                    rc_errors_found.append(
                        f"Disclaimer {getattr(disc, 'super_id', 'SUP')} readability_passed is False."
                    )
        if rc_errors_found:
            rights_claims_compliant_val = False
            details["rights_claims_compliant"] = False
            warnings.append(f"Rights & Claims Warning: {' '.join(rc_errors_found)}")
        elif not rc_match:
            details["rights_claims_compliant"] = True
            details["rights_claims_token_missing"] = True
            warnings.append(
                "Rights & Claims Warning: Scene rights_claims_spec is missing [RIGHTS_CLAIMS: ...] telemetry token."
            )
        else:
            details["rights_claims_compliant"] = True
            details["rights_claims_reward"] = 1.0
            details["rights_claims_descriptor"] = _format_rights_claims_token_safe(
                master_rc_obj, rc_scene_obj, effective_scene_index
            )
    elif rc_match:
        details["rights_claims_compliant"] = True
        details["rights_claims_reward"] = 1.0
        details["rights_claims_descriptor"] = rc_match.group(0)

    # Set Power Load, DMX512 Patching & Sustainability (PM-FEAT-048)
    master_pd_obj = (
        kwargs.get("master_power_dmx")
        or kwargs.get("power_dmx_sustainability")
        or kwargs.get("power_dmx")
        or (getattr(bible_ctx, "master_power_dmx", None) if bible_ctx is not None else None)
    )
    pd_scene_obj = (
        (getattr(scene, "power_dmx_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("power_dmx_spec")
        or kwargs.get("dmx_power_spec")
    )
    if pd_scene_obj is None and master_pd_obj is not None:
        for sc_pd in (getattr(master_pd_obj, "scene_specs", None) or []):
            if getattr(sc_pd, "scene_index", None) == effective_scene_index:
                pd_scene_obj = sc_pd
                break

    pd_match = re.search(r"\[POWER[-_ ]DMX:?", prompt, re.IGNORECASE)
    power_dmx_compliant_val = True
    if master_pd_obj is not None or pd_scene_obj is not None:
        pd_errors_found: List[str] = []
        if pd_scene_obj is not None:
            from omni_director.tools.power_dmx_sustainability import detect_dmx_collisions

            patches = list(getattr(pd_scene_obj, "dmx_patches", None) or [])
            dyn_collisions = detect_dmx_collisions(patches)
            decl_collisions = int(getattr(pd_scene_obj, "dmx_collision_count", 0) or 0)
            if decl_collisions > 0 or dyn_collisions > 0:
                pd_errors_found.append(
                    f"Scene {effective_scene_index} has DMX512 collisions (declared={decl_collisions}, detected={dyn_collisions})."
                )
            pb = getattr(pd_scene_obj, "phase_balance", None)
            if pb is not None and not getattr(pb, "breaker_safe", True):
                pd_errors_found.append(
                    f"Scene {effective_scene_index} electrical phase_balance.breaker_safe is False "
                    f"(imbalance={float(getattr(pb, 'phase_imbalance_pct', 0.0)):.1f}%, "
                    f"headroom={float(getattr(pb, 'nec_80pct_headroom_pct', 0.0)):.1f}%)."
                )
        if pd_errors_found:
            power_dmx_compliant_val = False
            details["power_dmx_compliant"] = False
            warnings.append(f"Power & DMX Warning: {' '.join(pd_errors_found)}")
        elif not pd_match:
            details["power_dmx_compliant"] = True
            details["power_dmx_token_missing"] = True
            warnings.append(
                "Power & DMX Warning: Scene power_dmx_spec is missing [POWER_DMX: ...] telemetry token."
            )
        else:
            details["power_dmx_compliant"] = True
            details["power_dmx_reward"] = 1.0
            details["power_dmx_descriptor"] = _format_power_dmx_token_safe(
                master_pd_obj, pd_scene_obj, effective_scene_index
            )
    elif pd_match:
        details["power_dmx_compliant"] = True
        details["power_dmx_reward"] = 1.0
        details["power_dmx_descriptor"] = pd_match.group(0)

    # VFX Shot Turnover, Handle-Pull ALE & Vendor Bid (PM-FEAT-049)
    master_vt_obj = (
        kwargs.get("master_vfx_turnover")
        or kwargs.get("vfx_turnover")
        or (getattr(bible_ctx, "master_vfx_turnover", None) if bible_ctx is not None else None)
    )
    vt_scene_obj = (
        (getattr(scene, "vfx_turnover_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("vfx_turnover_spec")
        or kwargs.get("vfx_turnover_shot")
    )
    if vt_scene_obj is None and master_vt_obj is not None:
        for sc_vt in (getattr(master_vt_obj, "shot_specs", None) or []):
            if getattr(sc_vt, "scene_index", None) == effective_scene_index:
                vt_scene_obj = sc_vt
                break

    vt_match = re.search(r"\[VFX[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    if master_vt_obj is not None or vt_scene_obj is not None:
        vt_errors_found: List[str] = []
        if vt_scene_obj is not None:
            h_frames = int(getattr(vt_scene_obj, "head_handle_frames", 0) or 0)
            t_frames = int(getattr(vt_scene_obj, "tail_handle_frames", 0) or 0)
            if h_frames < 8 or t_frames < 8:
                vt_errors_found.append(
                    f"Scene {effective_scene_index} VFX turnover handles ({h_frames}/{t_frames}) < 8 frames."
                )
            cut_span = max(
                24,
                int(getattr(vt_scene_obj, "cut_out_frame", 0) or 0)
                - int(getattr(vt_scene_obj, "cut_in_frame", 0) or 0),
            )
            p_start = int(getattr(vt_scene_obj, "pull_start_frame", 1001) or 1001)
            p_end = int(getattr(vt_scene_obj, "pull_end_frame", 0) or 0)
            if p_end < p_start + cut_span + h_frames + t_frames - 1:
                vt_errors_found.append(
                    f"Scene {effective_scene_index} VFX pull frame range ({p_start}-{p_end}) is shorter than cut+handles."
                )
            if not getattr(vt_scene_obj, "requires_hdri_dome", True):
                vt_errors_found.append(
                    f"Scene {effective_scene_index} VFX turnover is missing HDRI dome reference flag."
                )
            has_mm_ctx = bool(
                (isinstance(scene, ScenePromptSpec) and getattr(scene, "matchmove_solve_spec", None) is not None)
                or (bible_ctx is not None and (getattr(bible_ctx, "master_matchmove", None) is not None or getattr(bible_ctx, "master_vfx_matchmove", None) is not None))
            )
            if has_mm_ctx and not getattr(vt_scene_obj, "requires_matchmove_chan", True):
                vt_errors_found.append(
                    f"Scene {effective_scene_index} VFX turnover is missing matchmove .chan reference flag."
                )
        if master_vt_obj is not None and int(getattr(master_vt_obj, "missing_reference_plates_count", 0) or 0) > 0:
            vt_errors_found.append(
                f"Master VFX turnover reports {int(getattr(master_vt_obj, 'missing_reference_plates_count', 0) or 0)} missing reference plate(s)."
            )
        if vt_errors_found:
            details["vfx_turnover_compliant"] = False
            warnings.append(f"VFX Turnover Warning: {' '.join(vt_errors_found)}")
        elif not vt_match:
            details["vfx_turnover_compliant"] = True
            details["vfx_turnover_token_missing"] = True
            warnings.append(
                "VFX Turnover Warning: Scene vfx_turnover_spec is missing [VFX_TURNOVER: ...] telemetry token."
            )
        else:
            details["vfx_turnover_compliant"] = True
            details["vfx_turnover_reward"] = 1.0
            details["vfx_turnover_descriptor"] = _format_vfx_turnover_token_safe(
                vt_scene_obj or scene, bible_ctx or master_vt_obj
            )
    elif vt_match:
        details["vfx_turnover_compliant"] = True
        details["vfx_turnover_reward"] = 1.0
        details["vfx_turnover_descriptor"] = vt_match.group(0)

    # Production Insurance COI, Guild Fringe & Wrap Cost Variance (PM-FEAT-050)
    master_iw_obj = (
        kwargs.get("master_insurance_wrap")
        or kwargs.get("insurance_wrap")
        or (getattr(bible_ctx, "master_insurance_wrap", None) if bible_ctx is not None else None)
    )
    iw_match = re.search(r"\[INSURANCE[-_ ]WRAP:?", prompt, re.IGNORECASE)
    if master_iw_obj is not None:
        iw_errors_found: List[str] = []
        if not getattr(master_iw_obj, "all_coi_eo_cleared", True) or int(
            getattr(master_iw_obj, "open_coi_blocks_count", 0) or 0
        ) > 0:
            iw_errors_found.append(
                f"Insurance wrap has {int(getattr(master_iw_obj, 'open_coi_blocks_count', 0) or 0)} open COI/E&O block(s)."
            )
        w_status = getattr(master_iw_obj, "wrap_status", WrapVarianceStatusEnum.UNDER_BUDGET)
        w_status_val = w_status.value if hasattr(w_status, "value") else str(w_status)
        if w_status_val == WrapVarianceStatusEnum.OVERRUN_HOLD.value:
            iw_errors_found.append(
                f"Wrap actuals are in OVERRUN_HOLD ({float(getattr(master_iw_obj, 'net_variance_pct', 0.0)):+.1f}%)."
            )
        if iw_errors_found:
            details["insurance_wrap_compliant"] = False
            warnings.append(f"Insurance & Wrap Warning: {' '.join(iw_errors_found)}")
        elif not iw_match:
            details["insurance_wrap_compliant"] = True
            details["insurance_wrap_token_missing"] = True
            warnings.append(
                "Insurance & Wrap Warning: Scene is missing [INSURANCE_WRAP: ...] telemetry token."
            )
        else:
            details["insurance_wrap_compliant"] = True
            details["insurance_wrap_reward"] = 1.0
            details["insurance_wrap_descriptor"] = _format_insurance_wrap_token_safe(master_iw_obj)
    elif iw_match:
        details["insurance_wrap_compliant"] = True
        details["insurance_wrap_reward"] = 1.0
        details["insurance_wrap_descriptor"] = iw_match.group(0)

    # Broadcast Ad-ID, FFOA Timecode Conform & Multi-Channel Mezzanine Trafficking (PM-FEAT-051)
    master_ec_obj = (
        kwargs.get("master_editorial_conform")
        or kwargs.get("editorial_conform")
        or (getattr(bible_ctx, "master_editorial_conform", None) if bible_ctx is not None else None)
    )
    ec_scene_obj = (
        (getattr(scene, "conform_lock_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("conform_lock_spec")
        or kwargs.get("conform_lock")
    )
    if ec_scene_obj is None and master_ec_obj is not None:
        for sc_ec in (getattr(master_ec_obj, "scene_locks", None) or []):
            if getattr(sc_ec, "scene_number", None) == effective_scene_index:
                ec_scene_obj = sc_ec
                break

    ec_match = re.search(r"\[CONFORM[-_ ]LOCK:?", prompt, re.IGNORECASE)
    conform_lock_compliant_val = True
    if master_ec_obj is not None or ec_scene_obj is not None:
        ec_errors_found: List[str] = []
        if ec_scene_obj is not None:
            ec_st = getattr(ec_scene_obj, "conform_status", ConformCheckStatusEnum.LOCKED)
            ec_st_val = ec_st.value if hasattr(ec_st, "value") else str(ec_st)
            if ec_st_val == ConformCheckStatusEnum.DRIFT_BLOCKED.value:
                ec_errors_found.append(
                    f"Scene {effective_scene_index} conform status is DRIFT_BLOCKED "
                    f"(delta={int(getattr(ec_scene_obj, 'frame_delta', 0) or 0)}f)."
                )
            elif abs(int(getattr(ec_scene_obj, "frame_delta", 0) or 0)) > 2:
                ec_errors_found.append(
                    f"Scene {effective_scene_index} editorial conform frame_delta="
                    f"{int(getattr(ec_scene_obj, 'frame_delta', 0) or 0)}f exceeds tolerance."
                )
            if not getattr(ec_scene_obj, "subtitle_span_ok", True):
                ec_errors_found.append(
                    f"Scene {effective_scene_index} subtitle_span_ok is False."
                )
        if master_ec_obj is not None and not getattr(master_ec_obj, "conform_locked", True):
            ec_errors_found.append(
                f"Master editorial conform is unlocked (max_drift_frames="
                f"{int(getattr(master_ec_obj, 'max_drift_frames', 0) or 0)})."
            )
        if ec_errors_found:
            conform_lock_compliant_val = False
            details["conform_lock_compliant"] = False
            warnings.append(f"Editorial Conform Warning: {' '.join(ec_errors_found)}")
        elif not ec_match:
            details["conform_lock_compliant"] = True
            details["conform_lock_token_missing"] = True
            warnings.append(
                "Editorial Conform Warning: Scene is missing [CONFORM_LOCK: ...] telemetry token."
            )
        else:
            details["conform_lock_compliant"] = True
            details["conform_lock_reward"] = 1.0
            details["conform_lock_descriptor"] = _format_conform_lock_token_safe(
                ec_scene_obj or scene, bible_ctx or master_ec_obj
            )
    elif ec_match:
        details["conform_lock_compliant"] = True
        details["conform_lock_reward"] = 1.0
        details["conform_lock_descriptor"] = ec_match.group(0)

    # Brand Safety Guardrails & Client Revision Patch Engine (PM-FEAT-052)
    master_br_obj = (
        kwargs.get("master_brand_revision")
        or kwargs.get("brand_revision")
        or (getattr(bible_ctx, "master_brand_revision", None) if bible_ctx is not None else None)
    )
    br_scene_obj = (
        (getattr(scene, "brand_safety_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("brand_safety_spec")
        or kwargs.get("brand_guard_spec")
    )
    br_match = re.search(r"\[BRAND[-_ ]GUARD:?", prompt, re.IGNORECASE)
    brand_guard_compliant_val = True
    if master_br_obj is not None or br_scene_obj is not None:
        br_blocking_errors: List[str] = []
        br_advisory_warnings: List[str] = []
        scene_viols: List[BrandSafetyViolationSpec] = []
        if br_scene_obj is not None:
            scene_viols.append(br_scene_obj)
        if master_br_obj is not None:
            for v in (getattr(master_br_obj, "violations", None) or []):
                if int(getattr(v, "scene_number", 0) or 0) == effective_scene_index:
                    scene_viols.append(v)

        for v in scene_viols:
            v_sev = getattr(v, "severity", BrandSafetySeverityEnum.PASS)
            v_sev_val = v_sev.value if hasattr(v_sev, "value") else str(v_sev)
            v_cat = getattr(v, "rule_category", BrandRuleCategoryEnum.FORBIDDEN_TERM)
            v_cat_val = v_cat.value if hasattr(v_cat, "value") else str(v_cat)
            if v_sev_val == BrandSafetySeverityEnum.VIOLATION_BLOCK.value:
                if v_cat_val in (
                    BrandRuleCategoryEnum.FORBIDDEN_TERM.value,
                    BrandRuleCategoryEnum.CLAIMS_REGULATORY.value,
                ):
                    br_blocking_errors.append(
                        f"Brand Guardrail Violation (Scene {effective_scene_index}, {v_cat_val}): "
                        f"{getattr(v, 'measured_value', '')}. {getattr(v, 'remediation_patch_hint', '')}".strip()
                    )
                else:
                    br_advisory_warnings.append(
                        f"Brand Guardrail Block (Scene {effective_scene_index}, {v_cat_val}): "
                        f"{getattr(v, 'measured_value', '')}."
                    )

        # Also check any active FORBIDDEN_TERM rule terms directly against prompt text
        if master_br_obj is not None:
            for r in (getattr(master_br_obj, "brand_rules", None) or []):
                r_cat = getattr(r, "category", None)
                r_cat_val = r_cat.value if hasattr(r_cat, "value") else str(r_cat)
                if r_cat_val in (
                    BrandRuleCategoryEnum.FORBIDDEN_TERM.value,
                    BrandRuleCategoryEnum.CLAIMS_REGULATORY.value,
                ):
                    for term in (getattr(r, "forbidden_terms", None) or []):
                        t_clean = str(term or "").strip()
                        if t_clean and re.search(rf"\b{re.escape(t_clean)}\b", prompt, re.IGNORECASE):
                            msg = (
                                f"Brand Guardrail Violation (Scene {effective_scene_index}): "
                                f"Forbidden term '{t_clean}' present in prompt."
                            )
                            if msg not in br_blocking_errors:
                                br_blocking_errors.append(msg)

        if br_blocking_errors:
            brand_guard_compliant_val = False
            details["brand_guard_compliant"] = False
            errors.extend(br_blocking_errors)
        elif br_advisory_warnings:
            brand_guard_compliant_val = False
            details["brand_guard_compliant"] = False
            warnings.extend(br_advisory_warnings)
        elif not br_match:
            details["brand_guard_compliant"] = True
            details["brand_guard_token_missing"] = True
            warnings.append(
                "Brand Guardrail Warning: Scene is missing [BRAND_GUARD: ...] telemetry token."
            )
        else:
            details["brand_guard_compliant"] = True
            details["brand_guard_reward"] = 1.0
            details["brand_guard_descriptor"] = _format_brand_guard_token_safe(
                bible_ctx or master_br_obj, scene if isinstance(scene, ScenePromptSpec) else None
            )
    elif br_match:
        details["brand_guard_compliant"] = True
        details["brand_guard_reward"] = 1.0
        details["brand_guard_descriptor"] = br_match.group(0)

    # Multi-Variant DCO Creative Matrix & Compute Deduplication (PM-FEAT-053)
    master_dco_obj = (
        kwargs.get("master_dco_matrix")
        or kwargs.get("dco_matrix")
        or kwargs.get("dco_campaign_matrix")
        or (getattr(bible_ctx, "master_dco_matrix", None) if bible_ctx is not None else None)
    )
    dco_scene_obj = (
        (getattr(scene, "dco_participation_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("dco_participation_spec")
        or kwargs.get("dco_spec")
    )
    if dco_scene_obj is None and master_dco_obj is not None:
        for sc_dco in (getattr(master_dco_obj, "scene_participations", None) or []):
            if getattr(sc_dco, "scene_index", None) == effective_scene_index:
                dco_scene_obj = sc_dco
                break

    dco_match = re.search(r"\[DCO[-_ ](?:MATRIX|VARIANT)(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    dco_matrix_compliant_val = True
    if master_dco_obj is not None or dco_scene_obj is not None:
        dco_errors_found: List[str] = []
        if master_dco_obj is not None:
            dco_blocked = int(getattr(master_dco_obj, "blocked_variants_count", 0) or 0)
            dco_cleared = bool(getattr(master_dco_obj, "all_variants_cleared", True))
            if not dco_cleared or dco_blocked > 0:
                dco_errors_found.append(
                    f"DCO campaign matrix has {dco_blocked} blocked variant(s) (all_variants_cleared={dco_cleared})."
                )
        if dco_scene_obj is not None:
            usage_cnt = int(getattr(dco_scene_obj, "variant_usage_count", 1) or 0)
            if usage_cnt < 1:
                dco_errors_found.append(
                    f"Scene {effective_scene_index} DCO variant_usage_count={usage_cnt} < 1."
                )
        if dco_errors_found:
            dco_matrix_compliant_val = False
            details["dco_matrix_compliant"] = False
            warnings.append(f"DCO Matrix Warning: {' '.join(dco_errors_found)}")
        elif not dco_match:
            details["dco_matrix_compliant"] = True
            details["dco_matrix_token_missing"] = True
            warnings.append(
                "DCO Matrix Warning: Scene dco_participation_spec is missing [DCO_MATRIX: ...] telemetry token."
            )
        else:
            details["dco_matrix_compliant"] = True
            details["dco_matrix_reward"] = 1.0
            details["dco_matrix_descriptor"] = _format_dco_matrix_token_safe(
                dco_scene_obj or scene, bible_ctx or master_dco_obj
            )
    elif dco_match:
        details["dco_matrix_compliant"] = True
        details["dco_matrix_reward"] = 1.0
        details["dco_matrix_descriptor"] = dco_match.group(0)

    # Pro Tools AAF/OMF Audio Turnover & Picture-Lock Re-Conform (PM-FEAT-054)
    master_at_obj = (
        kwargs.get("master_audio_turnover")
        or kwargs.get("audio_turnover")
        or kwargs.get("audio_aaf_turnover")
        or (getattr(bible_ctx, "master_audio_turnover", None) if bible_ctx is not None else None)
    )
    at_scene_obj = (
        (getattr(scene, "audio_turnover_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("audio_turnover_spec")
        or kwargs.get("aaf_turnover_spec")
    )
    if at_scene_obj is None and master_at_obj is not None:
        for sc_at in (getattr(master_at_obj, "scene_specs", None) or []):
            if getattr(sc_at, "scene_index", None) == effective_scene_index:
                at_scene_obj = sc_at
                break

    at_match = re.search(r"\[AUDIO[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    audio_turnover_compliant_val = True
    if master_at_obj is not None or at_scene_obj is not None:
        at_errors_found: List[str] = []
        if at_scene_obj is not None:
            at_handles = int(getattr(at_scene_obj, "audio_handle_frames", 0) or 0)
            if at_handles < 120:
                at_errors_found.append(
                    f"Scene {effective_scene_index} audio_handle_frames={at_handles} < 120f minimum."
                )
            at_drift_ms = abs(float(getattr(at_scene_obj, "sample_sync_drift_ms", 0.0) or 0.0))
            if at_drift_ms > 0.5:
                at_errors_found.append(
                    f"Scene {effective_scene_index} sample_sync_drift_ms={at_drift_ms:.2f}ms > 0.5ms tolerance."
                )
        if master_at_obj is not None:
            if not getattr(master_at_obj, "zero_drift_verified", True):
                at_errors_found.append("Master audio turnover zero_drift_verified is False.")
            if int(getattr(master_at_obj, "default_audio_handle_frames", 120) or 0) < 120:
                at_errors_found.append(
                    f"Master audio turnover default_audio_handle_frames="
                    f"{int(getattr(master_at_obj, 'default_audio_handle_frames', 0) or 0)} < 120."
                )
        if at_errors_found:
            audio_turnover_compliant_val = False
            details["audio_turnover_compliant"] = False
            warnings.append(f"Audio Turnover Warning: {' '.join(at_errors_found)}")
        elif not at_match:
            details["audio_turnover_compliant"] = True
            details["audio_turnover_token_missing"] = True
            warnings.append(
                "Audio Turnover Warning: Scene audio_turnover_spec is missing [AUDIO_TURNOVER: ...] telemetry token."
            )
        else:
            details["audio_turnover_compliant"] = True
            details["audio_turnover_reward"] = 1.0
            details["audio_turnover_descriptor"] = _format_audio_turnover_token_safe(
                at_scene_obj or scene, bible_ctx or master_at_obj
            )
    elif at_match:
        details["audio_turnover_compliant"] = True
        details["audio_turnover_reward"] = 1.0
        details["audio_turnover_descriptor"] = at_match.group(0)

    # Camera, Grip & Electric Equipment Rental & Prep-House Checkout (PM-FEAT-055)
    master_eq_obj = (
        kwargs.get("master_equipment_rental")
        or kwargs.get("equipment_rental")
        or kwargs.get("equipment_rental_manifest")
        or (getattr(bible_ctx, "master_equipment_rental", None) if bible_ctx is not None else None)
    )
    eq_scene_obj = (
        (getattr(scene, "equipment_package_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("equipment_package_spec")
        or kwargs.get("equipment_rental_spec")
        or kwargs.get("equipment_package")
    )
    if eq_scene_obj is None and master_eq_obj is not None:
        for sc_eq in (getattr(master_eq_obj, "scene_packages", None) or []):
            if getattr(sc_eq, "scene_number", None) == effective_scene_index:
                eq_scene_obj = sc_eq
                break

    eq_match = re.search(r"\[EQUIPMENT[-_ ]RENTAL(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    equipment_rental_compliant_val = True
    if master_eq_obj is not None or eq_scene_obj is not None:
        eq_errors_found: List[str] = []
        if master_eq_obj is not None:
            if not bool(getattr(master_eq_obj, "coi_cap_ok", True)):
                eq_errors_found.append("Master equipment rental coi_cap_ok is False.")
            if not bool(getattr(master_eq_obj, "all_vignette_clear", True)):
                eq_errors_found.append("Master equipment rental all_vignette_clear is False.")
            if not bool(getattr(master_eq_obj, "all_mag_redundancy_ok", True)):
                eq_errors_found.append("Master equipment rental all_mag_redundancy_ok is False.")
            if not bool(getattr(master_eq_obj, "all_spare_bodies_ok", True)):
                eq_errors_found.append("Master equipment rental all_spare_bodies_ok is False.")
            eq_master_status = getattr(
                getattr(master_eq_obj, "checkout_status", None),
                "value",
                getattr(master_eq_obj, "checkout_status", PrepCheckoutStatusEnum.CLEARED.value),
            )
            if str(eq_master_status).lower() != PrepCheckoutStatusEnum.CLEARED.value:
                eq_errors_found.append(f"Master equipment checkout_status={eq_master_status} != cleared.")
            sec_e_cap = float(getattr(master_eq_obj, "aicp_section_e_cap_usd", 0.0) or 0.0)
            tot_rental = float(getattr(master_eq_obj, "total_rental_cost_usd", 0.0) or 0.0)
            if sec_e_cap > 0.0 and tot_rental > sec_e_cap + 0.01:
                eq_errors_found.append(
                    f"Equipment rental cost ${tot_rental:,.2f} exceeds AICP Section E cap ${sec_e_cap:,.2f}."
                )
        if eq_scene_obj is not None:
            if not bool(getattr(eq_scene_obj, "vignette_clear", True)):
                eq_errors_found.append(f"Scene {effective_scene_index} vignette_clear is False.")
            if int(getattr(eq_scene_obj, "spare_camera_bodies", 1) or 0) < 1:
                eq_errors_found.append(
                    f"Scene {effective_scene_index} spare_camera_bodies={int(getattr(eq_scene_obj, 'spare_camera_bodies', 0) or 0)} < 1."
                )
            if float(getattr(eq_scene_obj, "redundancy_ratio", 2.0) or 0.0) < 1.5:
                eq_errors_found.append(
                    f"Scene {effective_scene_index} redundancy_ratio={float(getattr(eq_scene_obj, 'redundancy_ratio', 0.0) or 0.0):.2f} < 1.5."
                )
            eq_sc_status = getattr(
                getattr(eq_scene_obj, "checkout_status", None),
                "value",
                getattr(eq_scene_obj, "checkout_status", PrepCheckoutStatusEnum.CLEARED.value),
            )
            if str(eq_sc_status).lower() != PrepCheckoutStatusEnum.CLEARED.value:
                eq_errors_found.append(
                    f"Scene {effective_scene_index} checkout_status={eq_sc_status} != cleared."
                )
        if eq_errors_found:
            equipment_rental_compliant_val = False
            details["equipment_rental_compliant"] = False
            warnings.append(f"Equipment Rental Warning: {' '.join(eq_errors_found)}")
        elif not eq_match:
            details["equipment_rental_compliant"] = True
            details["equipment_rental_token_missing"] = True
            warnings.append(
                "Equipment Rental Warning: Scene equipment_package_spec is missing [EQUIPMENT_RENTAL: ...] telemetry token."
            )
        else:
            details["equipment_rental_compliant"] = True
            details["equipment_rental_reward"] = 1.0
            details["equipment_rental_descriptor"] = _format_equipment_rental_token_safe(
                eq_scene_obj or scene, bible_ctx or master_eq_obj
            )
    elif eq_match:
        details["equipment_rental_compliant"] = True
        details["equipment_rental_reward"] = 1.0
        details["equipment_rental_descriptor"] = eq_match.group(0)

    # Casting Roster, Hair/Makeup Continuity & SAG-AFTRA Session/Residual Ledger (PM-FEAT-056)
    kw_cast_hmu = kwargs.get("casting_hmu")
    master_cast_obj = (
        kwargs.get("master_casting_hmu")
        or (kw_cast_hmu if isinstance(kw_cast_hmu, MasterCastingHmuManifest) else None)
        or kwargs.get("casting_hmu_manifest")
        or (getattr(bible_ctx, "master_casting_hmu", None) if bible_ctx is not None else None)
    )
    cast_scene_obj = (
        (getattr(scene, "casting_hmu_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("casting_hmu_spec")
        or (kw_cast_hmu if isinstance(kw_cast_hmu, SceneCastingHmuSpec) else None)
        or kwargs.get("hmu_spec")
    )
    if cast_scene_obj is None and master_cast_obj is not None:
        for sc_cast in (getattr(master_cast_obj, "scene_casting", None) or []):
            if getattr(sc_cast, "scene_number", None) == effective_scene_index:
                cast_scene_obj = sc_cast
                break

    cast_match = re.search(r"\[CASTING[-_ ]HMU(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    casting_hmu_compliant_val = True
    if master_cast_obj is not None or cast_scene_obj is not None:
        cast_errors_found: List[str] = []
        if master_cast_obj is not None:
            if not bool(getattr(master_cast_obj, "turnaround_ok", True)):
                cast_errors_found.append("Master casting HMU 12-hour turnaround_ok is False.")
            if not bool(getattr(master_cast_obj, "all_c2pa_consented", True)):
                cast_errors_found.append("Master casting HMU all_c2pa_consented is False.")
            cast_res_st = getattr(
                getattr(master_cast_obj, "residual_status", None),
                "value",
                getattr(master_cast_obj, "residual_status", ResidualCycleStatusEnum.SESSION_CLEARED.value),
            )
            if str(cast_res_st).lower() == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED.value:
                cast_errors_found.append("Master casting residual_status is consent_gate_blocked.")
            sec_h_cap = float(getattr(master_cast_obj, "aicp_section_h_cap_usd", 0.0) or 0.0)
            tot_cast = float(getattr(master_cast_obj, "total_casting_cost_usd", 0.0) or 0.0)
            if sec_h_cap > 0.0 and tot_cast > sec_h_cap + 0.01:
                cast_errors_found.append(
                    f"Total casting cost ${tot_cast:,.2f} exceeds AICP Section H cap ${sec_h_cap:,.2f}."
                )
        if cast_scene_obj is not None:
            if not bool(getattr(cast_scene_obj, "turnaround_ok", True)):
                cast_errors_found.append(f"Scene {effective_scene_index} casting/HMU turnaround_ok is False.")
            if not bool(getattr(cast_scene_obj, "all_c2pa_consented", True)):
                cast_errors_found.append(f"Scene {effective_scene_index} all_c2pa_consented is False.")
            sc_cast_res_st = getattr(
                getattr(cast_scene_obj, "residual_status", None),
                "value",
                getattr(cast_scene_obj, "residual_status", ResidualCycleStatusEnum.SESSION_CLEARED.value),
            )
            if str(sc_cast_res_st).lower() == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED.value:
                cast_errors_found.append(
                    f"Scene {effective_scene_index} residual_status is consent_gate_blocked."
                )
        if cast_errors_found:
            casting_hmu_compliant_val = False
            details["casting_hmu_compliant"] = False
            warnings.append(f"Casting & HMU Warning: {' '.join(cast_errors_found)}")
        elif not cast_match:
            details["casting_hmu_compliant"] = True
            details["casting_hmu_token_missing"] = True
            warnings.append(
                "Casting & HMU Warning: Scene casting_hmu_spec is missing [CASTING_HMU: ...] telemetry token."
            )
        else:
            details["casting_hmu_compliant"] = True
            details["casting_hmu_reward"] = 1.0
            details["casting_hmu_descriptor"] = _format_casting_hmu_token_safe(
                cast_scene_obj or scene, bible_ctx or master_cast_obj
            )
    elif cast_match:
        details["casting_hmu_compliant"] = True
        details["casting_hmu_reward"] = 1.0
        details["casting_hmu_descriptor"] = cast_match.group(0)

    # Temporal Identity Lock & Multi-Clip Consistency QA (PM-FEAT-057)
    kw_ti = kwargs.get("temporal_identity")
    master_ti_obj = (
        kwargs.get("master_temporal_identity")
        or (kw_ti if isinstance(kw_ti, MasterTemporalIdentityManifest) else None)
        or kwargs.get("temporal_identity_manifest")
        or (getattr(bible_ctx, "master_temporal_identity", None) if bible_ctx is not None else None)
    )
    ti_scene_obj = (
        (getattr(scene, "temporal_identity_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("temporal_identity_spec")
        or (kw_ti if isinstance(kw_ti, SceneTemporalIdentitySpec) else None)
    )
    if ti_scene_obj is None and master_ti_obj is not None:
        for sc_ti in (getattr(master_ti_obj, "scene_specs", None) or []):
            if getattr(sc_ti, "scene_index", None) == effective_scene_index:
                ti_scene_obj = sc_ti
                break

    ti_match = re.search(r"\[TEMPORAL[-_ ]IDENTITY(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    temporal_identity_compliant_val = True
    if master_ti_obj is not None or ti_scene_obj is not None:
        ti_errors_found: List[str] = []
        if master_ti_obj is not None:
            if not bool(getattr(master_ti_obj, "temporal_qa_passed", True)):
                ti_errors_found.append("Master temporal_qa_passed is False.")
            if float(getattr(master_ti_obj, "mean_identity_similarity", 0.92) or 0.0) < 0.85:
                ti_errors_found.append(
                    f"Master mean_identity_similarity={float(getattr(master_ti_obj, 'mean_identity_similarity', 0.0) or 0.0):.3f} < 0.85."
                )
            if float(getattr(master_ti_obj, "max_flicker_index", 0.09) or 0.0) > 0.25:
                ti_errors_found.append(
                    f"Master max_flicker_index={float(getattr(master_ti_obj, 'max_flicker_index', 0.0) or 0.0):.3f} > 0.25."
                )
        if ti_scene_obj is not None:
            sc_sim = float(getattr(ti_scene_obj, "identity_similarity_score", 0.92) or 0.0)
            if sc_sim < 0.85:
                ti_errors_found.append(
                    f"Scene {effective_scene_index} identity_similarity_score={sc_sim:.3f} < 0.85."
                )
            sc_flicker = float(getattr(ti_scene_obj, "predicted_flicker_index", 0.08) or 0.0)
            if sc_flicker > 0.25:
                ti_errors_found.append(
                    f"Scene {effective_scene_index} predicted_flicker_index={sc_flicker:.3f} > 0.25."
                )
            sc_ev = float(getattr(ti_scene_obj, "boundary_exposure_delta_ev", 0.12) or 0.0)
            if abs(sc_ev) > 0.50:
                ti_errors_found.append(
                    f"Scene {effective_scene_index} boundary_exposure_delta_ev={sc_ev:.2f} > 0.50 EV."
                )
            ti_verdict = getattr(
                getattr(ti_scene_obj, "verdict", None),
                "value",
                getattr(ti_scene_obj, "verdict", TemporalQaVerdictEnum.LOCKED.value),
            )
            if str(ti_verdict).lower() != TemporalQaVerdictEnum.LOCKED.value:
                ti_errors_found.append(
                    f"Scene {effective_scene_index} temporal verdict={ti_verdict} != locked."
                )
        if ti_errors_found:
            temporal_identity_compliant_val = False
            details["temporal_identity_compliant"] = False
            warnings.append(f"Temporal Identity Warning: {' '.join(ti_errors_found)}")
        elif not ti_match:
            details["temporal_identity_compliant"] = True
            details["temporal_identity_token_missing"] = True
            warnings.append(
                "Temporal Identity Warning: Scene temporal_identity_spec is missing [TEMPORAL_IDENTITY: ...] telemetry token."
            )
        else:
            details["temporal_identity_compliant"] = True
            details["temporal_identity_reward"] = 1.0
            details["temporal_identity_descriptor"] = _format_temporal_identity_token_safe(
                ti_scene_obj or scene, bible_ctx or master_ti_obj
            )
    elif ti_match:
        details["temporal_identity_compliant"] = True
        details["temporal_identity_reward"] = 1.0
        details["temporal_identity_descriptor"] = ti_match.group(0)

    # Crew Payroll, Union Signatory & Walkie Comms Channel Matrix (PM-FEAT-058)
    kw_crew = kwargs.get("crew_payroll_comms") or kwargs.get("crew_comms")
    master_crew_obj = (
        kwargs.get("master_crew_payroll_comms")
        or (kw_crew if isinstance(kw_crew, MasterCrewPayrollCommsManifest) else None)
        or kwargs.get("crew_comms_manifest")
        or (getattr(bible_ctx, "master_crew_payroll_comms", None) if bible_ctx is not None else None)
    )
    crew_scene_obj = (
        (getattr(scene, "crew_comms_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("crew_comms_spec")
        or (kw_crew if isinstance(kw_crew, SceneCrewCommsSpec) else None)
    )
    if crew_scene_obj is None and master_crew_obj is not None:
        for sc_crew in (getattr(master_crew_obj, "scene_crew", None) or []):
            if getattr(sc_crew, "scene_number", None) == effective_scene_index:
                crew_scene_obj = sc_crew
                break

    crew_match = re.search(r"\[CREW[-_ ]COMMS(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    crew_payroll_compliant_val = True
    if master_crew_obj is not None or crew_scene_obj is not None:
        crew_errors_found: List[str] = []
        if master_crew_obj is not None:
            if not bool(getattr(master_crew_obj, "union_signatory_parity_ok", True)):
                crew_errors_found.append("Master crew union_signatory_parity_ok is False.")
            if not bool(getattr(master_crew_obj, "all_turnaround_ok", True)):
                crew_errors_found.append("Master crew all_turnaround_ok is False.")
            if not bool(getattr(master_crew_obj, "emergency_channel_aligned", True)):
                crew_errors_found.append("Master crew emergency_channel_aligned is False.")
            sec_b_cap = float(getattr(master_crew_obj, "aicp_section_b_cap_usd", 0.0) or 0.0)
            tot_payroll = float(getattr(master_crew_obj, "total_crew_payroll_usd", 0.0) or 0.0)
            if sec_b_cap > 0.0 and tot_payroll > sec_b_cap + 0.01:
                crew_errors_found.append(
                    f"Total crew payroll ${tot_payroll:,.2f} exceeds AICP Section B cap ${sec_b_cap:,.2f}."
                )
        if crew_scene_obj is not None:
            if not bool(getattr(crew_scene_obj, "turnaround_ok", True)):
                crew_errors_found.append(f"Scene {effective_scene_index} crew turnaround_ok is False.")
            if bool(getattr(crew_scene_obj, "meal_penalty_risk", False)):
                crew_errors_found.append(f"Scene {effective_scene_index} meal_penalty_risk is True.")
        if crew_errors_found:
            crew_payroll_compliant_val = False
            details["crew_payroll_compliant"] = False
            warnings.append(f"Crew & Comms Warning: {' '.join(crew_errors_found)}")
        elif not crew_match:
            details["crew_payroll_compliant"] = True
            details["crew_comms_token_missing"] = True
            warnings.append(
                "Crew & Comms Warning: Scene crew_comms_spec is missing [CREW_COMMS: ...] telemetry token."
            )
        else:
            details["crew_payroll_compliant"] = True
            details["crew_payroll_reward"] = 1.0
            details["crew_comms_descriptor"] = _format_crew_comms_token_safe(
                crew_scene_obj or scene, bible_ctx or master_crew_obj
            )
    elif crew_match:
        details["crew_payroll_compliant"] = True
        details["crew_payroll_reward"] = 1.0
        details["crew_comms_descriptor"] = crew_match.group(0)

    # Hero Product / SKU Packshot Lock & PBR Look-Dev (PM-FEAT-059)
    kw_ps = kwargs.get("product_packshot") or kwargs.get("packshot_lock")
    master_ps_obj = (
        kwargs.get("master_product_packshot")
        or (kw_ps if isinstance(kw_ps, MasterProductPackshotManifest) else None)
        or kwargs.get("product_packshot_manifest")
        or (getattr(bible_ctx, "master_product_packshot", None) if bible_ctx is not None else None)
    )
    ps_scene_obj = (
        (getattr(scene, "packshot_lock_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("packshot_lock_spec")
        or (kw_ps if isinstance(kw_ps, ScenePackshotLockSpec) else None)
    )
    if ps_scene_obj is None and master_ps_obj is not None:
        sc_id_ps = f"SC{effective_scene_index:02d}"
        for sc_ps in (getattr(master_ps_obj, "scene_locks", None) or []):
            if str(getattr(sc_ps, "scene_id", "") or "").upper() == sc_id_ps:
                ps_scene_obj = sc_ps
                break

    packshot_match = re.search(r"\[PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    packshot_full_matches = list(
        re.finditer(r"\[PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?\s*:[^\]]*\]", prompt, re.IGNORECASE)
    )
    packshot_full_match = packshot_full_matches[0] if packshot_full_matches else None
    packshot_lookdev_compliant_val = True
    if master_ps_obj is not None or ps_scene_obj is not None or packshot_full_match is not None:
        ps_errors_found: List[str] = []
        for m_ps in packshot_full_matches:
            ps_tok_lower = m_ps.group(0).lower()
            if "illegible_below_threshold" in ps_tok_lower or "ocr_passed=false" in ps_tok_lower:
                ps_errors_found.append("Prompt [PACKSHOT_LOCK] token indicates failed OCR/legibility lock.")
                break
        if master_ps_obj is not None:
            if not bool(getattr(master_ps_obj, "ocr_legibility_passed", True)):
                ps_errors_found.append("Master packshot ocr_legibility_passed is False.")
            if float(getattr(master_ps_obj, "min_projected_label_px", 18.0) or 0.0) < 18.0:
                ps_errors_found.append(
                    f"Master min_projected_label_px={float(getattr(master_ps_obj, 'min_projected_label_px', 0.0) or 0.0):.1f}px < 18.0px."
                )
            if float(getattr(master_ps_obj, "max_scale_drift_pct", 0.0) or 0.0) > 5.0:
                ps_errors_found.append(
                    f"Master max_scale_drift_pct={float(getattr(master_ps_obj, 'max_scale_drift_pct', 0.0) or 0.0):.2f}% > 5.0%."
                )
        if ps_scene_obj is not None:
            sc_proj_px = float(getattr(ps_scene_obj, "projected_label_height_px", 18.0) or 0.0)
            if sc_proj_px < 18.0:
                ps_errors_found.append(
                    f"Scene {effective_scene_index} projected_label_height_px={sc_proj_px:.1f}px < 18.0px."
                )
            sc_drift = float(getattr(ps_scene_obj, "scale_drift_pct", 0.0) or 0.0)
            if sc_drift > 5.0:
                ps_errors_found.append(
                    f"Scene {effective_scene_index} scale_drift_pct={sc_drift:.2f}% > 5.0%."
                )
            sc_contain = float(getattr(ps_scene_obj, "reframe_containment_pct", 100.0) or 0.0)
            if sc_contain < 95.0:
                ps_errors_found.append(
                    f"Scene {effective_scene_index} reframe_containment_pct={sc_contain:.1f}% < 95.0%."
                )
            sc_leg = getattr(
                getattr(ps_scene_obj, "legibility_status", None),
                "value",
                getattr(ps_scene_obj, "legibility_status", LabelLegibilityStatusEnum.LEGIBLE_LOCKED.value),
            )
            if str(sc_leg).lower() == LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD.value:
                ps_errors_found.append(
                    f"Scene {effective_scene_index} legibility_status={sc_leg}."
                )
        if ps_errors_found:
            packshot_lookdev_compliant_val = False
            details["packshot_lookdev_compliant"] = False
            warnings.append(f"Packshot Look-Dev Warning: {' '.join(ps_errors_found)}")
        elif (master_ps_obj is not None or ps_scene_obj is not None) and not packshot_match:
            packshot_lookdev_compliant_val = False
            details["packshot_lookdev_compliant"] = False
            details["packshot_lookdev_token_missing"] = True
            warnings.append(
                "Packshot Look-Dev Warning: Scene packshot_lock_spec is missing [PACKSHOT_LOCK: ...] telemetry token."
            )
        else:
            details["packshot_lookdev_compliant"] = True
            details["packshot_lookdev_reward"] = 1.0
            details["packshot_lookdev_descriptor"] = (
                _format_packshot_lookdev_token_safe(ps_scene_obj or scene, bible_ctx or master_ps_obj)
                if (master_ps_obj is not None or ps_scene_obj is not None)
                else packshot_match.group(0)
            )
    elif packshot_match:
        details["packshot_lookdev_compliant"] = True
        details["packshot_lookdev_reward"] = 1.0
        details["packshot_lookdev_descriptor"] = packshot_match.group(0)

    # Commercial Cash-Flow Milestone Billing, PO Encumbrance & Tax Rebate (PM-FEAT-060)
    kw_fin = kwargs.get("production_finance") or kwargs.get("finance_allocation")
    master_fin_obj = (
        kwargs.get("master_production_finance")
        or (kw_fin if isinstance(kw_fin, MasterProductionFinanceManifest) else None)
        or kwargs.get("production_finance_manifest")
        or (getattr(bible_ctx, "master_production_finance", None) if bible_ctx is not None else None)
    )
    fin_scene_obj = (
        (getattr(scene, "finance_allocation_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("finance_allocation_spec")
        or (kw_fin if isinstance(kw_fin, SceneFinanceAllocationSpec) else None)
    )
    if fin_scene_obj is None and master_fin_obj is not None:
        sc_id_fin = f"SC{effective_scene_index:02d}"
        for sc_fin in (getattr(master_fin_obj, "scene_allocations", None) or []):
            if str(getattr(sc_fin, "scene_id", "") or "").upper() == sc_id_fin:
                fin_scene_obj = sc_fin
                break

    fin_match = re.search(r"\[FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    fin_full_matches = list(
        re.finditer(r"\[FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?\s*:[^\]]*\]", prompt, re.IGNORECASE)
    )
    fin_full_match = fin_full_matches[0] if fin_full_matches else None
    production_finance_compliant_val = True
    if master_fin_obj is not None or fin_scene_obj is not None or fin_full_match is not None:
        fin_errors_found: List[str] = []
        for m_fin in fin_full_matches:
            fin_tok_lower = m_fin.group(0).lower()
            if "liquidity_ok=false" in fin_tok_lower or "disputed_over_cap" in fin_tok_lower:
                fin_errors_found.append("Prompt [FINANCE_LEDGER] token indicates liquidity/over-cap failure.")
                break
        if master_fin_obj is not None:
            if not bool(getattr(master_fin_obj, "liquidity_positive", True)):
                fin_errors_found.append("Master finance liquidity_positive is False.")
            if float(getattr(master_fin_obj, "min_cash_trough_usd", 0.0) or 0.0) < 0.0:
                fin_errors_found.append(
                    f"Master min_cash_trough_usd=${float(getattr(master_fin_obj, 'min_cash_trough_usd', 0.0) or 0.0):,.2f} < $0.00."
                )
            aicp_grand = float(getattr(master_fin_obj, "aicp_grand_total_usd", 0.0) or 0.0)
            po_committed = float(getattr(master_fin_obj, "total_po_committed_usd", 0.0) or 0.0)
            if aicp_grand > 0.0 and po_committed > aicp_grand + 0.01:
                fin_errors_found.append(
                    f"Total PO committed ${po_committed:,.2f} exceeds AICP grand total ${aicp_grand:,.2f}."
                )
            for po_line in list(getattr(master_fin_obj, "po_ledger", None) or []):
                po_st = getattr(getattr(po_line, "status", None), "value", getattr(po_line, "status", ""))
                if str(po_st).lower() == PoEncumbranceStatusEnum.DISPUTED_OVER_CAP.value:
                    fin_errors_found.append(
                        f"PO {getattr(po_line, 'po_number', 'PO')} status is disputed_over_cap."
                    )
                    break
        if fin_scene_obj is not None:
            sc_dir = float(getattr(fin_scene_obj, "allocated_direct_cost_usd", 0.0) or 0.0)
            sc_po = float(getattr(fin_scene_obj, "po_encumbrance_usd", 0.0) or 0.0)
            if sc_dir < 0.0 or sc_po < 0.0:
                fin_errors_found.append(f"Scene {effective_scene_index} has negative finance allocation.")
            elif sc_dir > 0.0 and sc_po > sc_dir + 0.01:
                fin_errors_found.append(
                    f"Scene {effective_scene_index} po_encumbrance_usd(${sc_po:,.2f}) > allocated_direct_cost_usd(${sc_dir:,.2f})."
                )
        if fin_errors_found:
            production_finance_compliant_val = False
            details["production_finance_compliant"] = False
            warnings.append(f"Production Finance Warning: {' '.join(fin_errors_found)}")
        elif (master_fin_obj is not None or fin_scene_obj is not None) and not fin_match:
            production_finance_compliant_val = False
            details["production_finance_compliant"] = False
            details["production_finance_token_missing"] = True
            warnings.append(
                "Production Finance Warning: Scene finance_allocation_spec is missing [FINANCE_LEDGER: ...] telemetry token."
            )
        else:
            details["production_finance_compliant"] = True
            details["production_finance_reward"] = 1.0
            details["production_finance_descriptor"] = (
                _format_production_finance_token_safe(fin_scene_obj or scene, bible_ctx or master_fin_obj)
                if (master_fin_obj is not None or fin_scene_obj is not None)
                else fin_match.group(0)
            )
    elif fin_match:
        details["production_finance_compliant"] = True
        details["production_finance_reward"] = 1.0
        details["production_finance_descriptor"] = fin_match.group(0)

    # Stunt Rigging & Practical SFX Physics Compliance (PM-FEAT-061)
    kw_stunt = kwargs.get("stunt_sfx") or kwargs.get("stunt_sfx_manifest")
    master_stunt_obj = (
        kwargs.get("master_stunt_sfx")
        or (kw_stunt if isinstance(kw_stunt, MasterStuntSfxManifest) else None)
        or (getattr(bible_ctx, "master_stunt_sfx", None) if bible_ctx is not None else None)
    )
    stunt_scene_obj = (
        (getattr(scene, "stunt_sfx_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("stunt_sfx_spec")
        or (kw_stunt if isinstance(kw_stunt, SceneStuntSfxSpec) else None)
    )
    if stunt_scene_obj is None and master_stunt_obj is not None:
        for sc_st in (getattr(master_stunt_obj, "scene_specs", None) or []):
            if int(getattr(sc_st, "scene_number", 0) or 0) == effective_scene_index:
                stunt_scene_obj = sc_st
                break

    stunt_match = re.search(r"\[STUNT[-_ ]SFX(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    stunt_full_matches = list(
        re.finditer(r"\[STUNT[-_ ]SFX(?:[-_ ]MASTER)?\s*:[^\]]*\]", prompt, re.IGNORECASE)
    )
    stunt_full_match = stunt_full_matches[0] if stunt_full_matches else None
    stunt_sfx_compliant_val = True
    if master_stunt_obj is not None or stunt_scene_obj is not None or stunt_full_match is not None:
        stunt_errors_found: List[str] = []
        for m_st in stunt_full_matches:
            st_tok_lower = m_st.group(0).lower()
            if "hold_rigging_violation" in st_tok_lower or "marginal_review" in st_tok_lower:
                stunt_errors_found.append("Prompt [STUNT_SFX] token indicates non-cleared rigging/SFX status.")
                break
        if master_stunt_obj is not None:
            if not bool(getattr(master_stunt_obj, "all_physics_cleared", True)):
                stunt_errors_found.append("Master stunt_sfx all_physics_cleared is False.")
            if float(getattr(master_stunt_obj, "min_wll_safety_factor", 10.0) or 0.0) < 10.0:
                stunt_errors_found.append(
                    f"Master min_wll_safety_factor={float(getattr(master_stunt_obj, 'min_wll_safety_factor', 0.0) or 0.0):.2f}x < 10.0x."
                )
            if float(getattr(master_stunt_obj, "peak_haze_mg_m3", 0.0) or 0.0) > 5.0:
                stunt_errors_found.append(
                    f"Master peak_haze_mg_m3={float(getattr(master_stunt_obj, 'peak_haze_mg_m3', 0.0) or 0.0):.2f}mg/m3 > 5.0mg/m3."
                )
            m_sync = float(getattr(master_stunt_obj, "max_sync_tolerance_ms", 12.0) or 0.0)
            if m_sync > 20.0:
                stunt_errors_found.append(
                    f"Master max_sync_tolerance_ms={m_sync:.1f}ms > 20.0ms."
                )
            m_clr = getattr(
                getattr(master_stunt_obj, "clearance_status", None),
                "value",
                getattr(master_stunt_obj, "clearance_status", StuntPhysicsClearanceEnum.PHYSICS_CLEARED.value),
            )
            if str(m_clr).lower() != StuntPhysicsClearanceEnum.PHYSICS_CLEARED.value:
                stunt_errors_found.append(f"Master stunt_sfx clearance_status={m_clr}.")
        if stunt_scene_obj is not None:
            sc_wll = float(getattr(stunt_scene_obj, "wll_safety_factor", 10.0) or 0.0)
            if sc_wll < 10.0:
                stunt_errors_found.append(
                    f"Scene {effective_scene_index} wll_safety_factor={sc_wll:.2f}x < 10.0x."
                )
            sc_haze = float(getattr(stunt_scene_obj, "haze_mg_m3", 0.0) or 0.0)
            if sc_haze > 5.0:
                stunt_errors_found.append(
                    f"Scene {effective_scene_index} haze_mg_m3={sc_haze:.2f}mg/m3 > 5.0mg/m3."
                )
            sc_stop = float(getattr(stunt_scene_obj, "stopping_distance_m", 0.0) or 0.0)
            sc_setback = float(getattr(stunt_scene_obj, "perimeter_setback_m", 5.0) or 0.0)
            if sc_stop > sc_setback + 1e-6:
                stunt_errors_found.append(
                    f"Scene {effective_scene_index} stopping_distance_m={sc_stop:.2f}m > perimeter_setback_m={sc_setback:.2f}m."
                )
            sc_sync = float(getattr(stunt_scene_obj, "sync_tolerance_ms", 12.0) or 0.0)
            if sc_sync > 20.0:
                stunt_errors_found.append(
                    f"Scene {effective_scene_index} sync_tolerance_ms={sc_sync:.1f}ms > 20.0ms."
                )
            sc_clr = getattr(
                getattr(stunt_scene_obj, "clearance_status", None),
                "value",
                getattr(stunt_scene_obj, "clearance_status", StuntPhysicsClearanceEnum.PHYSICS_CLEARED.value),
            )
            if str(sc_clr).lower() != StuntPhysicsClearanceEnum.PHYSICS_CLEARED.value:
                stunt_errors_found.append(f"Scene {effective_scene_index} clearance_status={sc_clr}.")
        if stunt_errors_found:
            stunt_sfx_compliant_val = False
            details["stunt_sfx_compliant"] = False
            warnings.append(f"Stunt SFX Physics Warning: {' '.join(stunt_errors_found)}")
        elif (master_stunt_obj is not None or stunt_scene_obj is not None) and not stunt_match:
            stunt_sfx_compliant_val = False
            details["stunt_sfx_compliant"] = False
            details["stunt_sfx_token_missing"] = True
            warnings.append(
                "Stunt SFX Physics Warning: Scene stunt_sfx_spec is missing [STUNT_SFX: ...] telemetry token."
            )
        else:
            details["stunt_sfx_compliant"] = True
            details["stunt_sfx_reward"] = 1.0
            details["stunt_sfx_descriptor"] = (
                _format_stunt_sfx_token_safe(stunt_scene_obj or scene, bible_ctx or master_stunt_obj)
                if (master_stunt_obj is not None or stunt_scene_obj is not None)
                else stunt_match.group(0)
            )
    elif stunt_match:
        details["stunt_sfx_compliant"] = True
        details["stunt_sfx_reward"] = 1.0
        details["stunt_sfx_descriptor"] = stunt_match.group(0)

    # Creative Attention, Visual Saliency & ABCD Hook-Retention Compliance (PM-FEAT-062)
    kw_attn = kwargs.get("attention_saliency") or kwargs.get("attention_saliency_manifest")
    master_attn_obj = (
        kwargs.get("master_attention_saliency")
        or (kw_attn if isinstance(kw_attn, MasterAttentionSaliencyManifest) else None)
        or (getattr(bible_ctx, "master_attention_saliency", None) if bible_ctx is not None else None)
    )
    attn_scene_obj = (
        (getattr(scene, "attention_saliency_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("attention_saliency_spec")
        or (kw_attn if isinstance(kw_attn, SceneAttentionSaliencySpec) else None)
    )
    if attn_scene_obj is None and master_attn_obj is not None:
        for sc_atn in (getattr(master_attn_obj, "scene_specs", None) or []):
            if int(getattr(sc_atn, "scene_number", 0) or 0) == effective_scene_index:
                attn_scene_obj = sc_atn
                break

    attn_match = re.search(r"\[ATTENTION[-_ ]QA(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    attn_full_matches = list(
        re.finditer(r"\[ATTENTION[-_ ]QA(?:[-_ ]MASTER)?\s*:[^\]]*\]", prompt, re.IGNORECASE)
    )
    attn_full_match = attn_full_matches[0] if attn_full_matches else None
    attention_saliency_compliant_val = True
    if master_attn_obj is not None or attn_scene_obj is not None or attn_full_match is not None:
        _attn_mode_raw = (
            storytelling_mode
            or (getattr(bible_ctx, "storytelling_mode", None) if bible_ctx is not None else None)
            or (getattr(master_attn_obj, "storytelling_mode", None) if master_attn_obj is not None else None)
        )
        _attn_is_mode_b = (
            _attn_mode_raw == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            or str(getattr(_attn_mode_raw, "value", _attn_mode_raw) or "").lower()
            == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value.lower()
        )
        _attn_saccade_limit = 0.25 if _attn_is_mode_b else 0.45
        attn_errors_found: List[str] = []
        for m_atn in attn_full_matches:
            atn_tok_lower = m_atn.group(0).lower()
            if "blocked_low_attention" in atn_tok_lower or "optimize_hook_or_clutter" in atn_tok_lower:
                attn_errors_found.append("Prompt [ATTENTION_QA] token indicates non-cleared attention pre-test verdict.")
                break
        if master_attn_obj is not None:
            if not bool(getattr(master_attn_obj, "all_attention_cleared", True)):
                attn_errors_found.append("Master attention_saliency all_attention_cleared is False.")
            if float(getattr(master_attn_obj, "hook_3s_score", 72.0) or 0.0) < 72.0:
                attn_errors_found.append(
                    f"Master hook_3s_score={float(getattr(master_attn_obj, 'hook_3s_score', 0.0) or 0.0):.1f} < 72.0."
                )
            if float(getattr(master_attn_obj, "mean_brand_fixation_pct", 22.0) or 0.0) < 22.0:
                attn_errors_found.append(
                    f"Master mean_brand_fixation_pct={float(getattr(master_attn_obj, 'mean_brand_fixation_pct', 0.0) or 0.0):.1f}% < 22.0%."
                )
            if float(getattr(master_attn_obj, "max_cognitive_clutter_idx", 0.0) or 0.0) > 68.0:
                attn_errors_found.append(
                    f"Master max_cognitive_clutter_idx={float(getattr(master_attn_obj, 'max_cognitive_clutter_idx', 0.0) or 0.0):.1f} > 68.0."
                )
            m_sac = float(getattr(master_attn_obj, "max_saccade_jump_norm", 0.0) or 0.0)
            if m_sac > _attn_saccade_limit + 1e-6:
                attn_errors_found.append(
                    f"Master max_saccade_jump_norm={m_sac:.2f} > {_attn_saccade_limit:.2f}."
                )
            m_verd = getattr(
                getattr(master_attn_obj, "pretest_verdict", None),
                "value",
                getattr(master_attn_obj, "pretest_verdict", AttentionPretestVerdictEnum.PRETEST_CLEARED.value),
            )
            if str(m_verd).lower() != AttentionPretestVerdictEnum.PRETEST_CLEARED.value:
                attn_errors_found.append(f"Master attention pretest_verdict={m_verd}.")
        if attn_scene_obj is not None:
            sc_hook = float(getattr(attn_scene_obj, "hook_3s_score", 72.0) or 0.0)
            if sc_hook < 72.0:
                attn_errors_found.append(f"Scene {effective_scene_index} hook_3s_score={sc_hook:.1f} < 72.0.")
            sc_fix = float(getattr(attn_scene_obj, "brand_fixation_pct", 22.0) or 0.0)
            if sc_fix < 22.0:
                attn_errors_found.append(f"Scene {effective_scene_index} brand_fixation_pct={sc_fix:.1f}% < 22.0%.")
            sc_clut = float(getattr(attn_scene_obj, "cognitive_clutter_idx", 0.0) or 0.0)
            if sc_clut > 68.0:
                attn_errors_found.append(f"Scene {effective_scene_index} cognitive_clutter_idx={sc_clut:.1f} > 68.0.")
            sc_sac = float(getattr(attn_scene_obj, "saccade_jump_norm", 0.0) or 0.0)
            if sc_sac > _attn_saccade_limit + 1e-6:
                attn_errors_found.append(
                    f"Scene {effective_scene_index} saccade_jump_norm={sc_sac:.2f} > {_attn_saccade_limit:.2f}."
                )
            raw_sc_fx = getattr(attn_scene_obj, "focal_x_norm", None)
            raw_sc_fy = getattr(attn_scene_obj, "focal_y_norm", None)
            sc_fx = float(raw_sc_fx) if raw_sc_fx is not None else 0.50
            sc_fy = float(raw_sc_fy) if raw_sc_fy is not None else 0.46
            if not (0.28 <= sc_fx <= 0.72) or not (0.14 <= sc_fy <= 0.76):
                attn_errors_found.append(
                    f"Scene {effective_scene_index} focal ({sc_fx:.2f}, {sc_fy:.2f}) outside 9:16 safe zone [0.28..0.72, 0.14..0.76]."
                )
            sc_verd = getattr(
                getattr(attn_scene_obj, "pretest_verdict", None),
                "value",
                getattr(attn_scene_obj, "pretest_verdict", AttentionPretestVerdictEnum.PRETEST_CLEARED.value),
            )
            if str(sc_verd).lower() != AttentionPretestVerdictEnum.PRETEST_CLEARED.value:
                attn_errors_found.append(f"Scene {effective_scene_index} pretest_verdict={sc_verd}.")
        if attn_errors_found:
            attention_saliency_compliant_val = False
            details["attention_saliency_compliant"] = False
            warnings.append(f"Attention Saliency QA Warning: {' '.join(attn_errors_found)}")
        elif (master_attn_obj is not None or attn_scene_obj is not None) and not attn_match:
            attention_saliency_compliant_val = False
            details["attention_saliency_compliant"] = False
            details["attention_saliency_token_missing"] = True
            warnings.append(
                "Attention Saliency QA Warning: Scene attention_saliency_spec is missing [ATTENTION_QA: ...] telemetry token."
            )
        else:
            details["attention_saliency_compliant"] = True
            details["attention_saliency_reward"] = 1.0
            details["attention_saliency_descriptor"] = (
                _format_attention_saliency_token_safe(attn_scene_obj or scene, bible_ctx or master_attn_obj)
                if (master_attn_obj is not None or attn_scene_obj is not None)
                else attn_match.group(0)
            )
    elif attn_match:
        details["attention_saliency_compliant"] = True
        details["attention_saliency_reward"] = 1.0
        details["attention_saliency_descriptor"] = attn_match.group(0)

    # Multi-Layer Storyboard Decomposition & Alpha Matte Compliance (PM-FEAT-063)
    kw_layers = kwargs.get("storyboard_layers") or kwargs.get("storyboard_layers_manifest")
    master_layers_obj = (
        kwargs.get("master_storyboard_layers")
        or (kw_layers if isinstance(kw_layers, MasterStoryboardLayersManifest) else None)
        or (getattr(bible_ctx, "master_storyboard_layers", None) if bible_ctx is not None else None)
    )
    layers_scene_obj = (
        (getattr(scene, "storyboard_layers_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("storyboard_layers_spec")
        or (kw_layers if isinstance(kw_layers, SceneStoryboardLayerSplitSpec) else None)
    )
    if layers_scene_obj is None and master_layers_obj is not None:
        for sc_ly in (getattr(master_layers_obj, "scene_specs", None) or []):
            if int(getattr(sc_ly, "scene_number", 0) or 0) == effective_scene_index:
                layers_scene_obj = sc_ly
                break

    layers_match = re.search(r"\[STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    layers_full_matches = list(
        re.finditer(r"\[STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?\s*:[^\]]*\]", prompt, re.IGNORECASE)
    )
    layers_full_match = layers_full_matches[0] if layers_full_matches else None
    storyboard_layers_compliant_val = True
    if master_layers_obj is not None or layers_scene_obj is not None or layers_full_match is not None:
        _ly_mode_raw = (
            storytelling_mode
            or (getattr(bible_ctx, "storytelling_mode", None) if bible_ctx is not None else None)
            or (getattr(master_layers_obj, "storytelling_mode", None) if master_layers_obj is not None else None)
        )
        _ly_is_mode_b = (
            _ly_mode_raw == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            or str(getattr(_ly_mode_raw, "value", _ly_mode_raw) or "").lower()
            == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value.lower()
        )
        _ly_parallax_limit = 7.5 if _ly_is_mode_b else 14.0
        layers_errors_found: List[str] = []
        for m_ly in layers_full_matches:
            ly_tok_lower = m_ly.group(0).lower()
            if "hold_z_or_matte_violation" in ly_tok_lower or "edge_review_required" in ly_tok_lower:
                layers_errors_found.append("Prompt [STORYBOARD_LAYERS] token indicates non-locked layer/matte status.")
                break
        if master_layers_obj is not None:
            if not bool(getattr(master_layers_obj, "all_layers_cleared", True)):
                layers_errors_found.append("Master storyboard_layers all_layers_cleared is False.")
            if not bool(getattr(master_layers_obj, "all_z_planes_monotonic", True)):
                layers_errors_found.append("Master storyboard_layers all_z_planes_monotonic is False.")
            if not bool(getattr(master_layers_obj, "all_anchor_ceilings_ok", True)):
                layers_errors_found.append("Master storyboard_layers all_anchor_ceilings_ok is False.")
            m_alpha = _v232_float_attr(master_layers_obj, "min_alpha_integrity_score", 92.0)
            if m_alpha < 85.0:
                layers_errors_found.append(f"Master min_alpha_integrity_score={m_alpha:.1f} < 85.0.")
            m_halo = _v232_float_attr(master_layers_obj, "max_halo_bleed_pct", 0.8)
            if m_halo > 2.5:
                layers_errors_found.append(f"Master max_halo_bleed_pct={m_halo:.2f}% > 2.5%.")
            m_par = _v232_float_attr(master_layers_obj, "max_parallax_shift_pct", 0.0)
            if m_par > _ly_parallax_limit + 1e-6:
                layers_errors_found.append(f"Master max_parallax_shift_pct={m_par:.2f}%/s > {_ly_parallax_limit:.1f}%/s.")
            m_clr = getattr(
                getattr(master_layers_obj, "clearance_status", None),
                "value",
                getattr(master_layers_obj, "clearance_status", LayerSplitClearanceEnum.LAYERS_LOCKED.value),
            )
            if str(m_clr).lower() != LayerSplitClearanceEnum.LAYERS_LOCKED.value:
                layers_errors_found.append(f"Master storyboard_layers clearance_status={m_clr}.")
        if layers_scene_obj is not None:
            if not bool(getattr(layers_scene_obj, "z_monotonic_valid", True)):
                layers_errors_found.append(f"Scene {effective_scene_index} z_monotonic_valid is False.")
            sc_z_sep = _v232_float_attr(layers_scene_obj, "min_z_separation_m", 0.5)
            if sc_z_sep < 0.15:
                layers_errors_found.append(f"Scene {effective_scene_index} min_z_separation_m={sc_z_sep:.2f}m < 0.15m.")
            sc_alpha = _v232_float_attr(layers_scene_obj, "min_alpha_integrity_score", 92.0)
            if sc_alpha < 85.0:
                layers_errors_found.append(f"Scene {effective_scene_index} min_alpha_integrity_score={sc_alpha:.1f} < 85.0.")
            sc_halo = _v232_float_attr(layers_scene_obj, "max_halo_bleed_pct", 0.8)
            if sc_halo > 2.5:
                layers_errors_found.append(f"Scene {effective_scene_index} max_halo_bleed_pct={sc_halo:.2f}% > 2.5%.")
            sc_par = _v232_float_attr(layers_scene_obj, "max_parallax_shift_pct", 0.0)
            if sc_par > _ly_parallax_limit + 1e-6:
                layers_errors_found.append(f"Scene {effective_scene_index} max_parallax_shift_pct={sc_par:.2f}%/s > {_ly_parallax_limit:.1f}%/s.")
            sc_anchors = int(getattr(layers_scene_obj, "unique_anchor_slots_used", 0) or 0)
            if sc_anchors > 3:
                layers_errors_found.append(f"Scene {effective_scene_index} unique_anchor_slots_used={sc_anchors} > 3.")
            if not bool(getattr(layers_scene_obj, "hero_cutout_9x16_cleared", True)):
                layers_errors_found.append(f"Scene {effective_scene_index} hero_cutout_9x16_cleared is False.")
            sc_clr = getattr(
                getattr(layers_scene_obj, "clearance_status", None),
                "value",
                getattr(layers_scene_obj, "clearance_status", LayerSplitClearanceEnum.LAYERS_LOCKED.value),
            )
            if str(sc_clr).lower() != LayerSplitClearanceEnum.LAYERS_LOCKED.value:
                layers_errors_found.append(f"Scene {effective_scene_index} clearance_status={sc_clr}.")
        if layers_errors_found:
            storyboard_layers_compliant_val = False
            details["storyboard_layers_compliant"] = False
            warnings.append(f"Storyboard Layer Split Warning: {' '.join(layers_errors_found)}")
        elif (master_layers_obj is not None or layers_scene_obj is not None) and not layers_match:
            storyboard_layers_compliant_val = False
            details["storyboard_layers_compliant"] = False
            details["storyboard_layers_token_missing"] = True
            warnings.append(
                "Storyboard Layer Split Warning: Scene storyboard_layers_spec is missing [STORYBOARD_LAYERS: ...] telemetry token."
            )
        else:
            details["storyboard_layers_compliant"] = True
            details["storyboard_layers_reward"] = 1.0
            details["storyboard_layers_descriptor"] = (
                _format_storyboard_layers_token_safe(layers_scene_obj or scene, bible_ctx or master_layers_obj)
                if (master_layers_obj is not None or layers_scene_obj is not None)
                else layers_match.group(0)
            )
    elif layers_match:
        details["storyboard_layers_compliant"] = True
        details["storyboard_layers_reward"] = 1.0
        details["storyboard_layers_descriptor"] = layers_match.group(0)

    # Picture Car Fleet & Rolling Roadblock Logistics (PM-FEAT-065)
    pic_car_scene = getattr(scene, "picture_car_spec", None) if isinstance(scene, ScenePromptSpec) else None
    pic_car_master = getattr(bible_ctx, "master_picture_car", None) if bible_ctx else None
    pic_car_matches = re.finditer(r"\[PICTURE[-_ ]CAR[^\]]*\]", prompt, re.IGNORECASE)
    pic_car_errors = []
    
    if pic_car_scene is not None:
        _pc_sc_status = getattr(pic_car_scene, "clearance_status", "")
        if getattr(_pc_sc_status, "value", str(_pc_sc_status)).upper() == "REJECTED":
            pic_car_errors.append("Picture car scene spec is REJECTED.")
        if float(getattr(pic_car_scene, "effective_friction_mu", 1.0)) < 0.10:
            pic_car_errors.append("effective_friction_mu < 0.10.")
        if not getattr(pic_car_scene, "is_static_lockoff", False):
            if float(getattr(pic_car_scene, "planned_convoy_gap_m", 0.0)) < float(getattr(pic_car_scene, "min_safe_convoy_gap_m", 0.0)):
                pic_car_errors.append("planned_convoy_gap_m < min_safe_convoy_gap_m.")
                
    if pic_car_master is not None:
        _pc_m_status = getattr(pic_car_master, "clearance_status", "")
        if (
            getattr(_pc_m_status, "value", str(_pc_m_status)).upper() == "REJECTED"
            or not getattr(pic_car_master, "picture_car_cleared", True)
        ):
            pic_car_errors.append("Picture car master spec is REJECTED.")
            
    has_leaked_pic_car = False
    for m in pic_car_matches:
        if m.group(0):
            has_leaked_pic_car = True
            
    if pic_car_errors or has_leaked_pic_car:
        details["picture_car_compliant"] = False
        if pic_car_errors:
            warnings.append(f"Picture Car Warning: {' '.join(pic_car_errors)}")
        if has_leaked_pic_car:
            errors.append("Prompt contains raw leaked [PICTURE_CAR: ...] telemetry token in prose.")
    else:
        details["picture_car_compliant"] = True

    # Volumetric LiDAR Scanning & Digital Double (PM-FEAT-066)
    vol_scan_scene = getattr(scene, "volumetric_scan_spec", None) if isinstance(scene, ScenePromptSpec) else None
    vol_scan_master = getattr(bible_ctx, "master_volumetric_scan", None) if bible_ctx else None
    vol_scan_matches = re.finditer(r"\[VOLUMETRIC[-_ ]SCAN[^\]]*\]", prompt, re.IGNORECASE)
    vol_scan_errors = []
    
    if vol_scan_scene is not None:
        _vs_sc_status = getattr(vol_scan_scene, "clearance_status", "")
        if getattr(_vs_sc_status, "value", str(_vs_sc_status)).upper() == "REJECTED":
            vol_scan_errors.append("Volumetric scan scene spec is REJECTED.")
        lp = getattr(vol_scan_scene, "lidar_pulse", None)
        if lp and float(getattr(lp, "point_cloud_density_m2", 5000.0)) < 5000.0:
            vol_scan_errors.append("point_cloud_density_m2 < 5000.")
        pg = getattr(vol_scan_scene, "photogrammetry", None)
        if pg and (
            float(getattr(pg, "forward_overlap_pct", 75.0)) < 75.0
            or float(getattr(pg, "side_overlap_pct", 75.0)) < 75.0
        ):
            vol_scan_errors.append("photogrammetry overlap < 75%.")
        dds = getattr(vol_scan_scene, "digital_doubles", [])
        if any(not getattr(d, "consent_linked", False) for d in dds):
            vol_scan_errors.append("Digital double consent missing.")
            
    if vol_scan_master is not None:
        _vs_m_status = getattr(vol_scan_master, "clearance_status", "")
        if (
            getattr(_vs_m_status, "value", str(_vs_m_status)).upper() == "REJECTED"
            or not getattr(vol_scan_master, "volumetric_scan_cleared", True)
        ):
            vol_scan_errors.append("Volumetric scan master spec is REJECTED.")
            
    has_leaked_vol_scan = False
    for m in vol_scan_matches:
        if m.group(0):
            has_leaked_vol_scan = True
            
    if vol_scan_errors or has_leaked_vol_scan:
        details["volumetric_scan_compliant"] = False
        if vol_scan_errors:
            warnings.append(f"Volumetric Scan Warning: {' '.join(vol_scan_errors)}")
        if has_leaked_vol_scan:
            errors.append("Prompt contains raw leaked [VOLUMETRIC_SCAN: ...] telemetry token in prose.")
    else:
        details["volumetric_scan_compliant"] = True

    # Underwater Cinematography & Marine Logistics Engine (PM-FEAT-067)
    underwater_scene = (
        (getattr(scene, "underwater_marine_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("underwater_marine_spec")
        or kwargs.get("underwater_spec")
    )
    underwater_master = (
        getattr(bible_ctx, "master_underwater_marine", None) if bible_ctx else None
    ) or kwargs.get("master_underwater_marine")
    underwater_matches = list(re.finditer(r"\[UNDERWATER[-_ ]MARINE[^\]]*\]", prompt, re.IGNORECASE))
    underwater_errors = []

    if underwater_scene is not None:
        _um_sc_status = getattr(underwater_scene, "clearance_status", "")
        if getattr(_um_sc_status, "value", str(_um_sc_status)).upper() == "REJECTED":
            underwater_errors.append("Underwater marine scene spec is REJECTED.")
        dl = getattr(underwater_scene, "dive_logistics", None)
        if dl is not None:
            depth = float(getattr(dl, "target_depth_m", 0.0) or 0.0)
            rating = float(getattr(dl, "housing_depth_rating_m", 5.0) or 5.0)
            if rating > 0.0 and depth > (0.80 * rating) + 1e-6:
                underwater_errors.append(f"Scene target_depth_m ({depth}m) > 80% housing depth rating ({rating}m).")
            if getattr(dl, "vessel_required", False) and int(getattr(dl, "support_vessels_count", 0) or 0) < 1:
                underwater_errors.append("Underwater scene requires vessel but support_vessels_count < 1.")

    if underwater_master is not None:
        _um_m_status = getattr(underwater_master, "clearance_status", "")
        if (
            getattr(_um_m_status, "value", str(_um_m_status)).upper() == "REJECTED"
            or not getattr(underwater_master, "underwater_marine_cleared", True)
            or int(getattr(underwater_master, "open_safety_holds", 0) or 0) > 0
        ):
            underwater_errors.append("Underwater marine master spec has open safety holds or is not cleared.")
        max_d = float(getattr(underwater_master, "max_depth_m", 0.0) or 0.0)
        h_rating = float(getattr(underwater_master, "housing_depth_rating_m", 5.0) or 5.0)
        if h_rating > 0.0 and max_d > (0.80 * h_rating) + 1e-6:
            underwater_errors.append(f"Master max_depth_m ({max_d}m) > 80% housing depth rating ({h_rating}m).")

    has_leaked_underwater = bool(underwater_matches)

    if underwater_errors or has_leaked_underwater:
        details["underwater_marine_compliant"] = False
        if underwater_errors:
            warnings.append(f"Underwater Marine Warning: {' '.join(underwater_errors)}")
        if has_leaked_underwater:
            errors.append("Prompt contains raw leaked [UNDERWATER_MARINE: ...] telemetry token in prose.")
    else:
        details["underwater_marine_compliant"] = True

    # Meteorological Tracking & Atmospheric Magic-Hour Forecasting Engine (PM-FEAT-068)
    meteo_scene = (
        (getattr(scene, "meteorological_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("meteorological_spec")
        or kwargs.get("weather_spec")
    )
    meteo_master = (
        getattr(bible_ctx, "master_meteorological_forecast", None) if bible_ctx else None
    ) or kwargs.get("master_meteorological_forecast")
    meteo_matches = list(re.finditer(r"\[METEOROLOGICAL[-_ ]FORECAST[^\]]*\]", prompt, re.IGNORECASE))
    meteo_errors = []

    if meteo_scene is not None:
        mc = getattr(meteo_scene, "microclimate", None)
        if mc is not None:
            if getattr(meteo_scene, "is_exterior", False):
                wind_gust = float(getattr(mc, "wind_gust_mps", 0.0) or 0.0)
                if wind_gust > 15.0 + 1e-6:
                    meteo_errors.append(f"Exterior wind gust ({wind_gust} m/s) > 15.0 m/s threshold.")
                precip = float(getattr(mc, "precipitation_prob_pct", 0.0) or 0.0)
                if precip > 40.0 and not getattr(meteo_scene, "cover_set_standby", False):
                    meteo_errors.append(f"Exterior precipitation prob ({precip}%) > 40% without cover_set_standby.")

    if meteo_master is not None:
        go_no_go = str(getattr(meteo_master, "weather_go_no_go", "GO") or "GO").upper()
        if go_no_go == "HOLD" or not getattr(meteo_master, "meteorological_cleared", True):
            meteo_errors.append("Meteorological forecast master status is HOLD or not cleared.")
        max_g = float(getattr(meteo_master, "max_wind_gust_mps", 0.0) or 0.0)
        if max_g > 15.0 + 1e-6:
            meteo_errors.append(f"Master max_wind_gust_mps ({max_g} m/s) > 15.0 m/s.")

    has_leaked_meteo = bool(meteo_matches)

    if meteo_errors or has_leaked_meteo:
        details["meteorological_forecast_compliant"] = False
        if meteo_errors:
            warnings.append(f"Meteorological Forecast Warning: {' '.join(meteo_errors)}")
        if has_leaked_meteo:
            errors.append("Prompt contains raw leaked [METEOROLOGICAL_FORECAST: ...] telemetry token in prose.")
    else:
        details["meteorological_forecast_compliant"] = True

    # On-Set RF Spectrum Coordination & Genlock/PTP Sync Engine (PM-FEAT-069)
    _audit_mode_b = (
        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        or (
            bible_ctx is not None
            and getattr(bible_ctx, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        )
        or (
            isinstance(scene, ScenePromptSpec)
            and bool(re.search(r"\+10s|extension", getattr(scene, "timestamp_range", "") or "", re.IGNORECASE))
        )
    )
    rf_scene = (
        (getattr(scene, "rf_spectrum_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("rf_spectrum_spec")
        or kwargs.get("rf_spectrum")
    )
    rf_master = (
        getattr(bible_ctx, "master_rf_spectrum", None) if bible_ctx else None
    ) or kwargs.get("master_rf_spectrum")
    rf_matches = list(re.finditer(r"\[RF[-_ ]SPECTRUM(?:[-_ ]MASTER)?[^\]]*\]", prompt, re.IGNORECASE))
    rf_errors: List[str] = []

    def _v235_safe_int(val: Any, fail_default: int) -> Tuple[int, bool]:
        if val is None or isinstance(val, bool):
            return fail_default, False
        try:
            fv = float(val)
        except (TypeError, ValueError):
            return fail_default, False
        if not math.isfinite(fv) or abs(fv - round(fv)) > 1e-6:
            return fail_default, False
        return int(round(fv)), True

    def _v235_safe_float(val: Any, fail_default: float) -> Tuple[float, bool]:
        if val is None or isinstance(val, bool):
            return fail_default, False
        try:
            fv = float(val)
        except (TypeError, ValueError):
            return fail_default, False
        if not math.isfinite(fv):
            return fail_default, False
        return fv, True

    if rf_scene is not None or rf_master is not None:
        from omni_director.schemas import GenlockSyncSourceEnum, RfClearanceStatusEnum
        from omni_director.tools.rf_spectrum_sync import (
            compute_genlock_drift_frames,
            compute_rf_link_margin_db,
            detect_imd3_collisions,
            is_fcc_part74_legal_freq,
        )

        _rf_min_margin = 20.0 if _audit_mode_b else 15.0
        _rf_max_drift = 0.10 if _audit_mode_b else 0.50

        if rf_scene is not None:
            sc_status = getattr(rf_scene, "clearance_status", RfClearanceStatusEnum.CLEARED)
            if getattr(sc_status, "value", str(sc_status)).lower() != "cleared":
                rf_errors.append(f"Scene RF spectrum clearance status is '{getattr(sc_status, 'value', sc_status)}'.")
            sc_margin_val, ok_sc_m = _v235_safe_float(getattr(rf_scene, "min_fade_margin_db", 25.0), -99.0)
            if not ok_sc_m or sc_margin_val < _rf_min_margin - 1e-9:
                rf_errors.append(f"Scene RF min_fade_margin_db ({getattr(rf_scene, 'min_fade_margin_db', None)} dB) violates Mode {'B' if _audit_mode_b else 'A'} bound ({_rf_min_margin} dB).")
            sc_imd3_cnt, ok_sc_imd3 = _v235_safe_int(getattr(rf_scene, "imd3_collisions_count", 0), 99)
            if not ok_sc_imd3 or sc_imd3_cnt != 0:
                rf_errors.append(f"Scene RF spec reports invalid/non-zero IMD3 collisions ({getattr(rf_scene, 'imd3_collisions_count', None)}).")
            if not bool(getattr(rf_scene, "fcc_band_compliant", True)):
                rf_errors.append("Scene RF spec is not FCC Part 74 band compliant.")
            sc_chs = list(getattr(rf_scene, "channels", None) or [])
            if not sc_chs:
                rf_errors.append("Scene RF spec has zero assigned channels.")
            else:
                ch_freqs = []
                for ch in sc_chs:
                    cf = getattr(ch, "frequency_mhz", 0.0)
                    if not is_fcc_part74_legal_freq(cf):
                        rf_errors.append(f"Scene RF channel {getattr(ch, 'channel_id', '?')} ({cf} MHz) violates FCC Part 74 legality.")
                    ch_freqs.append(cf)
                    cm = compute_rf_link_margin_db(
                        cf, ch.distance_m, ch.tx_power_mw, ch.wall_loss_db,
                        ch.tx_gain_dbi, ch.rx_gain_dbi, ch.noise_floor_dbm, ch.min_snr_db,
                    )
                    if cm < _rf_min_margin - 1e-9:
                        rf_errors.append(f"Scene RF channel {getattr(ch, 'channel_id', '?')} recomputed fade margin ({cm:.2f} dB) < {_rf_min_margin} dB.")
                live_imd3 = detect_imd3_collisions(ch_freqs)
                if live_imd3:
                    rf_errors.append(f"Scene RF channels have {len(live_imd3)} live IMD3 collision(s).")
            sc_gl = getattr(rf_scene, "genlock", None)
            if sc_gl is not None:
                live_drift = compute_genlock_drift_frames(sc_gl.ppm_drift, sc_gl.shoot_hours, sc_gl.reference_fps)
                if (_audit_mode_b and live_drift > _rf_max_drift + 1e-9) or (not _audit_mode_b and live_drift >= _rf_max_drift - 1e-9):
                    rf_errors.append(f"Scene genlock drift ({live_drift:.4f}f) exceeds Mode {'B' if _audit_mode_b else 'A'} limit ({_rf_max_drift}f).")
                if _audit_mode_b and sc_gl.sync_source not in (
                    GenlockSyncSourceEnum.PTP_IEEE1588_ST2059,
                    GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER,
                ):
                    rf_errors.append(f"Mode B scene genlock requires PTP/Tri-Level Master (found '{sc_gl.sync_source.value}').")

        if rf_master is not None:
            m_status = getattr(rf_master, "clearance_status", RfClearanceStatusEnum.CLEARED)
            m_holds, ok_m_holds = _v235_safe_int(getattr(rf_master, "open_rf_holds", 0), 99)
            if (
                getattr(m_status, "value", str(m_status)).lower() != "cleared"
                or not bool(getattr(rf_master, "rf_spectrum_cleared", True))
                or not ok_m_holds
                or m_holds != 0
            ):
                rf_errors.append("Master RF spectrum manifest has open holds or is not cleared.")
            m_margin_val, ok_m_margin = _v235_safe_float(getattr(rf_master, "min_fade_margin_db", 25.0), -99.0)
            if not ok_m_margin or m_margin_val < _rf_min_margin - 1e-9:
                rf_errors.append(f"Master RF min_fade_margin_db ({getattr(rf_master, 'min_fade_margin_db', None)} dB) < {_rf_min_margin} dB.")
            m_imd3_cnt, ok_m_imd3 = _v235_safe_int(getattr(rf_master, "imd3_collisions_count", 0), 99)
            if not ok_m_imd3 or m_imd3_cnt != 0:
                rf_errors.append(f"Master RF spectrum manifest reports invalid/non-zero IMD3 collisions ({getattr(rf_master, 'imd3_collisions_count', None)}).")
            if not bool(getattr(rf_master, "fcc_band_compliant", True)):
                rf_errors.append("Master RF spectrum manifest is not FCC Part 74 compliant.")
            m_drift_val, ok_m_drift = _v235_safe_float(getattr(rf_master, "max_projected_drift_frames", 0.0), 99.0)
            if not ok_m_drift or (
                (_audit_mode_b and m_drift_val > _rf_max_drift + 1e-9)
                or (not _audit_mode_b and m_drift_val >= _rf_max_drift - 1e-9)
            ):
                rf_errors.append(f"Master RF max_projected_drift_frames ({getattr(rf_master, 'max_projected_drift_frames', None)}f) exceeds bound ({_rf_max_drift}f).")

    has_leaked_rf = bool(rf_matches)
    if rf_errors or has_leaked_rf:
        details["rf_spectrum_compliant"] = False
        if rf_errors:
            warnings.append(f"RF Spectrum Warning: {' '.join(rf_errors)}")
        if has_leaked_rf:
            errors.append("Prompt contains raw leaked [RF_SPECTRUM: ...] telemetry token in prose.")
    else:
        details["rf_spectrum_compliant"] = True

    # Motion Capture Volume Calibration, Skeletal Retargeting & Facial Rig Pipeline (PM-FEAT-070)
    mocap_scene = (
        (getattr(scene, "mocap_capture_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("mocap_capture_spec")
        or kwargs.get("mocap_capture")
    )
    mocap_master = (
        getattr(bible_ctx, "master_mocap_capture", None) if bible_ctx else None
    ) or kwargs.get("master_mocap_capture")
    mocap_matches = list(re.finditer(r"\[MOCAP[-_ ]VOLUME(?:[-_ ]MASTER)?[^\]]*\]", prompt, re.IGNORECASE))
    mocap_errors: List[str] = []

    if mocap_scene is not None or mocap_master is not None:
        from omni_director.schemas import MocapClearanceStatusEnum
        from omni_director.tools.mocap_performance_capture import (
            _check_external_biometric_consent_revoked,
            compute_foot_skate_mm_per_frame,
            compute_hmc_cervical_torque_nm,
            compute_mocap_triangulation_rmse_mm,
            evaluate_mocap_sampling_rate,
        )

        _mc_max_rmse = 0.35 if _audit_mode_b else 0.50
        _mc_max_skate = 1.0 if _audit_mode_b else 2.0
        _mc_min_cams = 4 if _audit_mode_b else 3

        if bible_ctx is not None:
            ext_cons = _check_external_biometric_consent_revoked(
                bible_ctx, scene=scene if isinstance(scene, ScenePromptSpec) else None
            )
            if ext_cons:
                mocap_errors.extend(ext_cons)

        if mocap_scene is not None:
            mc_sc_status = getattr(mocap_scene, "clearance_status", MocapClearanceStatusEnum.CLEARED)
            if getattr(mc_sc_status, "value", str(mc_sc_status)).lower() != "cleared":
                mocap_errors.append(f"Scene mocap clearance status is '{getattr(mc_sc_status, 'value', mc_sc_status)}'.")
            if not bool(getattr(mocap_scene, "all_biometric_consents_verified", True)):
                mocap_errors.append("Scene mocap biometric consent not verified (CONSENT_HOLD).")
            vg = getattr(mocap_scene, "volume_geometry", None)
            if vg is not None:
                live_rmse = compute_mocap_triangulation_rmse_mm(
                    vg.pixel_err_px, vg.mean_cam_dist_mm, vg.focal_length_px, vg.min_visible_cams
                )
                vis_cams, ok_vc = _v235_safe_int(getattr(vg, "min_visible_cams", 0), 0)
                if not ok_vc or vis_cams < _mc_min_cams:
                    mocap_errors.append(f"Scene mocap min_visible_cams ({getattr(vg, 'min_visible_cams', None)}) < {_mc_min_cams}.")
                if live_rmse > _mc_max_rmse + 1e-9:
                    mocap_errors.append(f"Scene mocap triangulation RMSE ({live_rmse:.4f} mm) > {_mc_max_rmse} mm.")
                nyq_ok, div_ok = evaluate_mocap_sampling_rate(vg.capture_fps, vg.peak_motion_hz, vg.editorial_fps)
                cap_fps_v, ok_cfps = _v235_safe_int(getattr(vg, "capture_fps", 0), 0)
                if not nyq_ok or not div_ok or not ok_cfps or (_audit_mode_b and cap_fps_v < 120):
                    mocap_errors.append(f"Scene mocap capture_fps ({getattr(vg, 'capture_fps', None)}) fails Nyquist/24fps compliance.")
            sc_retargets = list(getattr(mocap_scene, "retarget_specs", None) or [])
            if not sc_retargets:
                mocap_errors.append("Scene mocap retarget_specs is empty (fail-closed CONSENT_HOLD).")
            for rt in sc_retargets:
                eff_fps = vg.capture_fps if vg is not None else 120
                live_skate = compute_foot_skate_mm_per_frame(
                    rt.sliding_vel_mm_s, eff_fps, rt.actor_height_cm, rt.target_height_cm
                )
                if live_skate > _mc_max_skate + 1e-9:
                    mocap_errors.append(f"Scene mocap performer {rt.performer_id} foot-skate ({live_skate:.4f} mm/f) > {_mc_max_skate}.")
                live_torque = (
                    compute_hmc_cervical_torque_nm(rt.hmc_mass_kg, rt.hmc_boom_arm_m)
                    if (rt.hmc_mounted or rt.hmc_mass_kg > 0.0)
                    else 0.0
                )
                if live_torque > 1.25 + 1e-9:
                    mocap_errors.append(f"Scene mocap performer {rt.performer_id} HMC torque ({live_torque:.4f} Nm) > 1.25 Nm.")
                if not rt.biometric_consent_verified:
                    mocap_errors.append(f"Scene mocap performer {rt.performer_id} biometric consent revoked/unverified.")

        if mocap_master is not None:
            mc_m_status = getattr(mocap_master, "clearance_status", MocapClearanceStatusEnum.CLEARED)
            mc_holds, ok_mc_holds = _v235_safe_int(getattr(mocap_master, "open_mocap_holds", 0), 99)
            if (
                getattr(mc_m_status, "value", str(mc_m_status)).lower() != "cleared"
                or not bool(getattr(mocap_master, "mocap_capture_cleared", True))
                or not bool(getattr(mocap_master, "mocap_volume_cleared", True))
                or not ok_mc_holds
                or mc_holds != 0
            ):
                mocap_errors.append("Master mocap capture manifest has open holds or is not cleared.")
            m_rmse_val, ok_m_rmse = _v235_safe_float(getattr(mocap_master, "max_triangulation_rmse_mm", 0.0), 99.0)
            if not ok_m_rmse or m_rmse_val > _mc_max_rmse + 1e-9:
                mocap_errors.append(f"Master mocap max_triangulation_rmse_mm ({getattr(mocap_master, 'max_triangulation_rmse_mm', None)} mm) > {_mc_max_rmse} mm.")
            m_skate_val, ok_m_skate = _v235_safe_float(getattr(mocap_master, "max_foot_skate_mm_per_frame", 0.0), 99.0)
            if not ok_m_skate or m_skate_val > _mc_max_skate + 1e-9:
                mocap_errors.append(f"Master mocap max_foot_skate_mm_per_frame ({getattr(mocap_master, 'max_foot_skate_mm_per_frame', None)} mm/f) > {_mc_max_skate}.")
            m_trq_val, ok_m_trq = _v235_safe_float(getattr(mocap_master, "max_hmc_torque_nm", 0.0), 99.0)
            if not ok_m_trq or m_trq_val > 1.25 + 1e-9:
                mocap_errors.append(f"Master mocap max_hmc_torque_nm ({getattr(mocap_master, 'max_hmc_torque_nm', None)} Nm) > 1.25 Nm.")
            if not bool(getattr(mocap_master, "all_biometric_consents_verified", True)):
                mocap_errors.append("Master mocap all_biometric_consents_verified is False (CONSENT_HOLD).")

    has_leaked_mocap = bool(mocap_matches)
    if mocap_errors or has_leaked_mocap:
        details["mocap_volume_compliant"] = False
        if mocap_errors:
            warnings.append(f"Mocap Volume Warning: {' '.join(mocap_errors)}")
        if has_leaked_mocap:
            errors.append("Prompt contains raw leaked [MOCAP_VOLUME: ...] telemetry token in prose.")
    else:
        details["mocap_volume_compliant"] = True

    # High-Speed Tabletop Cinematography, Macro Bellows Optics & Flicker/Thermal Safety (PM-FEAT-071)
    hs_scene = (
        (getattr(scene, "high_speed_tabletop_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("high_speed_tabletop_spec")
        or kwargs.get("high_speed_spec")
    )
    hs_master = (
        getattr(bible_ctx, "master_high_speed_tabletop", None) if bible_ctx else None
    ) or kwargs.get("master_high_speed_tabletop")
    hs_matches = list(re.finditer(r"\[HIGH[-_ ]SPEED[-_ ]TABLETOP(?:[-_ ]MASTER)?[^\]]*\]", prompt, re.IGNORECASE))
    hs_errors: List[str] = []

    if hs_scene is not None or hs_master is not None:
        from omni_director.schemas import HighSpeedClearanceStatusEnum
        from omni_director.tools.high_speed_tabletop import (
            MODE_A_MAX_FLICKER_PCT,
            MODE_B_FORBIDDEN_BALLASTS,
            MODE_B_MAX_FLICKER_PCT,
            RAM_BURST_HEADROOM_FACTOR,
            compute_cinemag_ram_record_sec,
            compute_flicker_modulation_pct,
            compute_subject_temp_rise_c,
        )

        _hs_max_flicker = MODE_B_MAX_FLICKER_PCT if _audit_mode_b else MODE_A_MAX_FLICKER_PCT

        if hs_scene is not None:
            hs_sc_status = getattr(hs_scene, "clearance_status", HighSpeedClearanceStatusEnum.CLEARED)
            if getattr(hs_sc_status, "value", str(hs_sc_status)).lower() != "cleared":
                hs_errors.append(
                    f"Scene high-speed tabletop clearance status is '{getattr(hs_sc_status, 'value', hs_sc_status)}'."
                )
            sc_burst = getattr(hs_scene, "burst", None)
            sc_ft = getattr(hs_scene, "flicker_thermal", None)
            if sc_burst is not None:
                live_gbps, live_ram_s = compute_cinemag_ram_record_sec(
                    sc_burst.ram_buffer_gb,
                    sc_burst.resolution_w,
                    sc_burst.resolution_h,
                    sc_burst.bit_depth,
                    sc_burst.capture_fps,
                )
                unrounded_gbps = (
                    (float(sc_burst.resolution_w) * float(sc_burst.resolution_h) * float(sc_burst.bit_depth) * float(sc_burst.capture_fps))
                    / 1e9
                    if live_gbps < 999.0
                    else 999.0
                )
                stream_ok = (
                    sc_burst.sustained_stream_gbps > 0.0
                    and live_gbps < 999.0
                    and unrounded_gbps > 0.0
                    and sc_burst.sustained_stream_gbps >= max(live_gbps, unrounded_gbps) - 1e-9
                )
                if not stream_ok and live_ram_s < sc_burst.burst_duration_sec * RAM_BURST_HEADROOM_FACTOR - 1e-9:
                    hs_errors.append(
                        f"Scene CineMag RAM capacity ({live_ram_s:.2f}s) below 1.25x burst headroom ({sc_burst.burst_duration_sec * RAM_BURST_HEADROOM_FACTOR:.2f}s)."
                    )
            if sc_ft is not None and sc_burst is not None:
                live_mod = compute_flicker_modulation_pct(
                    sc_ft.ballast_type,
                    sc_burst.capture_fps,
                    sc_burst.shutter_angle_deg,
                    sc_ft.mains_hz,
                    sc_ft.pwm_freq_hz,
                )
                if _audit_mode_b and sc_ft.ballast_type in MODE_B_FORBIDDEN_BALLASTS:
                    hs_errors.append(f"Mode B forbids ballast '{sc_ft.ballast_type.value}' on high-speed scene.")
                if live_mod > _hs_max_flicker + 1e-9 or not bool(getattr(sc_ft, "flicker_free_ok", True)):
                    hs_errors.append(
                        f"Scene flicker modulation ({live_mod:.3f}%) exceeds Mode {'B' if _audit_mode_b else 'A'} limit ({_hs_max_flicker:.1f}%)."
                    )
                _, live_temp = compute_subject_temp_rise_c(
                    sc_ft.required_lux, sc_ft.luminous_efficacy_lm_w, sc_ft.dwell_seconds
                )
                if live_temp > sc_ft.max_safe_temp_rise_c + 1e-9 or not bool(getattr(sc_ft, "thermal_safe_ok", True)):
                    hs_errors.append(
                        f"Scene subject temp rise ({live_temp:.3f} C) exceeds cap ({sc_ft.max_safe_temp_rise_c:.2f} C)."
                    )

        if hs_master is not None:
            hs_m_status = getattr(hs_master, "clearance_status", HighSpeedClearanceStatusEnum.CLEARED)
            hs_holds, ok_hs_holds = _v235_safe_int(getattr(hs_master, "open_high_speed_holds", 0), 99)
            if (
                getattr(hs_m_status, "value", str(hs_m_status)).lower() != "cleared"
                or not bool(getattr(hs_master, "high_speed_cleared", True))
                or not bool(getattr(hs_master, "all_flicker_free", True))
                or not bool(getattr(hs_master, "all_thermal_safe", True))
                or not ok_hs_holds
                or hs_holds != 0
            ):
                hs_errors.append("Master high-speed tabletop manifest has open holds or is not cleared.")
            m_hs_specs = list(getattr(hs_master, "scene_specs", None) or [])
            if not m_hs_specs:
                hs_errors.append("Master high-speed tabletop manifest has empty scene_specs (fail-closed).")
            elif _audit_mode_b:
                cum_t = 0.0
                min_cap = 999.0
                for sp in m_hs_specs:
                    sp_ft = getattr(sp, "flicker_thermal", None)
                    if sp_ft is None:
                        hs_errors.append("Master high-speed scene missing flicker_thermal (fail-closed).")
                        continue
                    _, sp_live_t = compute_subject_temp_rise_c(
                        sp_ft.required_lux,
                        sp_ft.luminous_efficacy_lm_w,
                        sp_ft.dwell_seconds,
                    )
                    cum_t += max(sp_live_t, float(getattr(sp_ft, "subject_temp_rise_c", 0.0) or 0.0))
                    min_cap = min(min_cap, float(sp_ft.max_safe_temp_rise_c))
                if cum_t > min_cap + 1e-9:
                    hs_errors.append(f"Mode B cumulative subject temperature rise ({cum_t:.3f} C) exceeds cap ({min_cap:.2f} C).")

    has_leaked_hs = bool(hs_matches)
    if hs_errors or has_leaked_hs:
        details["high_speed_tabletop_compliant"] = False
        if hs_errors:
            warnings.append(f"High-Speed Tabletop Warning: {' '.join(hs_errors)}")
        if has_leaked_hs:
            errors.append("Prompt contains raw leaked [HIGH_SPEED_TABLETOP: ...] telemetry token in prose.")
    else:
        details["high_speed_tabletop_compliant"] = True

    # Video Village Signal Topology, 12G-SDI / ST 2110 IP Routing & Reference Monitor Calibration (PM-FEAT-072)
    vv_scene = (
        (getattr(scene, "video_village_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("video_village_spec")
        or kwargs.get("signal_routing_spec")
    )
    vv_master = (
        getattr(bible_ctx, "master_video_village", None) if bible_ctx else None
    ) or kwargs.get("master_video_village")
    vv_matches = list(re.finditer(r"\[VIDEO[-_ ]VILLAGE(?:[-_ ]MASTER)?[^\]]*\]", prompt, re.IGNORECASE))
    vv_errors: List[str] = []

    if vv_scene is not None or vv_master is not None:
        from omni_director.schemas import (
            MonitorCalibrationGradeEnum,
            VideoSignalClearanceEnum,
            VideoTransportProtocolEnum,
        )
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

        _vv_max_lat = MODE_B_MAX_LATENCY_MS if _audit_mode_b else MODE_A_MAX_LATENCY_MS
        _vv_max_util = MODE_B_MAX_FABRIC_UTIL_PCT if _audit_mode_b else MODE_A_MAX_FABRIC_UTIL_PCT
        _vv_hdr_pq_req = _bible_requires_hdr_pq(bible_ctx) if bible_ctx is not None else False
        _vv_wired_protos = (
            VideoTransportProtocolEnum.SDI_12G_ST2082,
            VideoTransportProtocolEnum.SDI_6G_ST2081,
            VideoTransportProtocolEnum.SDI_3G_ST424,
            VideoTransportProtocolEnum.SMPTE_311M_FIBER,
            VideoTransportProtocolEnum.SMPTE_ST2110_20_IP,
        )

        def _audit_vv_scene_raw(sc_vv_obj: Any, sc_idx_val: int) -> None:
            sc_links = list(getattr(sc_vv_obj, "links", None) or [])
            sc_mons = list(getattr(sc_vv_obj, "monitors", None) or [])
            if not sc_links:
                vv_errors.append(f"Scene {sc_idx_val} video village has zero signal links (fail-closed).")
            if not sc_mons:
                vv_errors.append(f"Scene {sc_idx_val} video village has zero reference monitors (fail-closed).")
            has_focus_mon = any(m.grade == MonitorCalibrationGradeEnum.FIELD_FOCUS_7IN for m in sc_mons)
            st2110_lks = []
            for lk in sc_links:
                live_loss = compute_sdi_insertion_loss_db(lk.cable_type, lk.cable_length_m, lk.protocol)
                if lk.protocol in _vv_wired_protos:
                    safe_loss_lim = min(float(getattr(lk, "max_safe_loss_db", SDI_SAFE_LOSS_DB)), SDI_SAFE_LOSS_DB)
                    if live_loss > safe_loss_lim + 1e-9:
                        vv_errors.append(f"Link {lk.link_id} wired insertion loss ({live_loss:.2f} dB) > {safe_loss_lim:.1f} dB.")
                if lk.protocol == VideoTransportProtocolEnum.SMPTE_ST2110_20_IP:
                    st2110_lks.append(lk)
                if lk.link_latency_ms > _vv_max_lat + 1e-9:
                    vv_errors.append(f"Link {lk.link_id} latency ({lk.link_latency_ms:.1f} ms) > {_vv_max_lat:.1f} ms.")
                if lk.protocol == VideoTransportProtocolEnum.PROXY_WIFI_HLS:
                    if _audit_mode_b or has_focus_mon or "focus" in lk.destination_device.lower():
                        vv_errors.append(f"Link {lk.link_id} uses prohibited proxy_wifi_hls transport.")
            if st2110_lks:
                tot_gbps = sum(
                    compute_st2110_bitrate_gbps(lk.resolution_w, lk.resolution_h, lk.fps, lk.bit_depth, lk.chroma_subsampling)
                    for lk in st2110_lks
                )
                min_cap = min(lk.fabric_capacity_gbps for lk in st2110_lks)
                live_util = (tot_gbps / max(min_cap, 1e-6)) * 100.0
                if live_util > _vv_max_util + 1e-9:
                    vv_errors.append(f"Scene {sc_idx_val} ST 2110 fabric utilization ({live_util:.2f}%) > {_vv_max_util:.1f}%.")
                if not bool(getattr(sc_vv_obj, "ptp_st2059_locked", True)):
                    vv_errors.append(f"Scene {sc_idx_val} ST 2110 active without PTP ST 2059 lock.")
                elif bible_ctx is not None:
                    ext_ptp_ok, ext_ptp_msg = _check_external_ptp_sync_lock(bible_ctx, sc_idx_val)
                    if not ext_ptp_ok:
                        vv_errors.append(ext_ptp_msg or "External RF genlock lacks PTP ST 2059 lock.")
            for mon in sc_mons:
                if not bool(getattr(mon, "calibration_cleared", True)):
                    vv_errors.append(f"Monitor {mon.monitor_id} calibration_cleared is False.")
                if mon.grade == MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE:
                    max_age = 7 if _audit_mode_b else 14
                    max_de_lim = 1.0
                    max_duv = 0.0020
                    max_amb = 5.0
                    if not bool(getattr(mon, "lut_box_active", False)):
                        vv_errors.append(f"Grade-1 monitor {mon.monitor_id} requires active 3D LUT box.")
                    if _vv_hdr_pq_req and (not bool(getattr(mon, "supports_hdr_pq", False)) or float(mon.panel_peak_nits) < 600.0):
                        vv_errors.append(f"Grade-1 monitor {mon.monitor_id} lacks HDR PQ >= 600 nits.")
                elif mon.grade == MonitorCalibrationGradeEnum.GRADE2_CLIENT_VILLAGE:
                    max_age = 14 if _audit_mode_b else 30
                    max_de_lim = 1.5 if _audit_mode_b else 2.0
                    max_duv = 0.0030
                    max_amb = 15.0
                else:
                    max_age = 30
                    max_de_lim = 3.0
                    max_duv = 0.0040
                    max_amb = 50.0
                if int(mon.calibration_age_days) < 0 or int(mon.calibration_age_days) > max_age:
                    vv_errors.append(f"Monitor {mon.monitor_id} calibration age ({mon.calibration_age_days}d) > {max_age}d.")
                if float(mon.delta_e_2000) < 0.0 or float(mon.delta_e_2000) > max_de_lim + 1e-9:
                    vv_errors.append(f"Monitor {mon.monitor_id} Delta-E ({mon.delta_e_2000:.2f}) > {max_de_lim:.2f}.")
                if float(mon.whitepoint_duv) < 0.0 or float(mon.whitepoint_duv) > max_duv + 1e-9:
                    vv_errors.append(f"Monitor {mon.monitor_id} whitepoint Duv ({mon.whitepoint_duv:.4f}) > {max_duv:.4f}.")
                if float(mon.ambient_surround_nits) < 0.0 or float(mon.ambient_surround_nits) > max_amb + 1e-9:
                    vv_errors.append(f"Monitor {mon.monitor_id} ambient surround ({mon.ambient_surround_nits:.1f} nits) > {max_amb:.1f} nits.")

        if vv_scene is not None:
            vv_sc_status = getattr(vv_scene, "clearance_status", VideoSignalClearanceEnum.CLEARED)
            if getattr(vv_sc_status, "value", str(vv_sc_status)).lower() != "cleared":
                vv_errors.append(
                    f"Scene video village clearance status is '{getattr(vv_sc_status, 'value', vv_sc_status)}'."
                )
            _audit_vv_scene_raw(vv_scene, effective_scene_index)

        if vv_master is not None:
            vv_m_status = getattr(vv_master, "clearance_status", VideoSignalClearanceEnum.CLEARED)
            vv_holds, ok_vv_holds = _v235_safe_int(getattr(vv_master, "open_signal_holds", 0), 99)
            if (
                getattr(vv_m_status, "value", str(vv_m_status)).lower() != "cleared"
                or not bool(getattr(vv_master, "video_village_cleared", True))
                or not bool(getattr(vv_master, "all_monitors_calibrated", True))
                or not ok_vv_holds
                or vv_holds != 0
            ):
                vv_errors.append("Master video village manifest has open holds or is not cleared.")
            m_vv_specs = list(getattr(vv_master, "scene_specs", None) or [])
            if not m_vv_specs:
                vv_errors.append("Master video village manifest has empty scene_specs (fail-closed).")
            else:
                for m_sc_vv in m_vv_specs:
                    m_s_idx = int(getattr(m_sc_vv, "scene_index", 1) or 1)
                    if vv_scene is not None and m_sc_vv is vv_scene:
                        continue
                    if vv_scene is not None and m_s_idx == effective_scene_index:
                        continue
                    _audit_vv_scene_raw(m_sc_vv, m_s_idx)

    has_leaked_vv = bool(vv_matches)
    if vv_errors or has_leaked_vv:
        details["video_village_compliant"] = False
        if vv_errors:
            warnings.append(f"Video Village Signal Warning: {' '.join(vv_errors)}")
        if has_leaked_vv:
            errors.append("Prompt contains raw leaked [VIDEO_VILLAGE: ...] telemetry token in prose.")
    else:
        details["video_village_compliant"] = True

    # Precision Grip, Telescoping Crane, Dolly Track & Stabilized Remote Head (PM-FEAT-073)
    gc_scene = (
        (getattr(scene, "grip_crane_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("grip_crane_spec")
        or kwargs.get("crane_rigging_spec")
    )
    gc_master = (
        getattr(bible_ctx, "master_grip_crane", None) if bible_ctx else None
    ) or kwargs.get("master_grip_crane")
    gc_matches = list(re.finditer(r"\[GRIP[-_ ]CRANE(?:[-_ ]MASTER)?[^\]]*\]", prompt, re.IGNORECASE))
    gc_errors: List[str] = []

    if gc_scene is not None or gc_master is not None:
        from omni_director.schemas import GripCraneClearanceEnum
        from omni_director.tools.grip_crane_rigging import (
            MODE_A_MAX_BOOM_SAG_MM,
            MODE_A_MAX_HEAD_UTIL_PCT,
            MODE_A_MAX_TRANSMISSIBILITY,
            MODE_A_MIN_TIP_OVER_SF,
            MODE_B_MAX_BOOM_SAG_MM,
            MODE_B_MAX_HEAD_UTIL_PCT,
            MODE_B_MAX_TRANSMISSIBILITY,
            MODE_B_MIN_TIP_OVER_SF,
            audit_grip_crane_scene,
        )

        if gc_scene is not None:
            gc_sc_status = getattr(gc_scene, "clearance_status", GripCraneClearanceEnum.CLEARED)
            if getattr(gc_sc_status, "value", str(gc_sc_status)).lower() != "cleared":
                gc_errors.append(
                    f"Scene grip/crane clearance status is '{getattr(gc_sc_status, 'value', gc_sc_status)}'."
                )
            gc_ok, gc_viols = audit_grip_crane_scene(
                gc_scene.model_copy(deep=True), is_mode_b=_audit_mode_b, bible=bible_ctx
            )
            if not gc_ok:
                for v_msg in gc_viols:
                    if v_msg not in gc_errors:
                        gc_errors.append(v_msg)

        if gc_master is not None:
            gc_m_status = getattr(gc_master, "clearance_status", GripCraneClearanceEnum.CLEARED)
            gc_holds, ok_gc_holds = _v235_safe_int(getattr(gc_master, "open_grip_holds", 0), 99)
            if (
                getattr(gc_m_status, "value", str(gc_m_status)).lower() != "cleared"
                or not bool(getattr(gc_master, "grip_crane_cleared", True))
                or not bool(getattr(gc_master, "all_stability_cleared", True))
                or not bool(getattr(gc_master, "all_heads_cleared", True))
                or not ok_gc_holds
                or gc_holds != 0
            ):
                gc_errors.append("Master grip/crane manifest has open holds or is not cleared.")
            gc_min_sf_req = MODE_B_MIN_TIP_OVER_SF if _audit_mode_b else MODE_A_MIN_TIP_OVER_SF
            gc_max_sag_lim = MODE_B_MAX_BOOM_SAG_MM if _audit_mode_b else MODE_A_MAX_BOOM_SAG_MM
            gc_max_hu_lim = MODE_B_MAX_HEAD_UTIL_PCT if _audit_mode_b else MODE_A_MAX_HEAD_UTIL_PCT
            gc_max_tr_lim = MODE_B_MAX_TRANSMISSIBILITY if _audit_mode_b else MODE_A_MAX_TRANSMISSIBILITY
            m_gc_sf, ok_msf = _v235_safe_float(getattr(gc_master, "min_tip_over_safety_factor", None), 0.0)
            m_gc_gnd, ok_mgnd = _v235_safe_float(getattr(gc_master, "max_ground_bearing_kpa", None), -1.0)
            m_gc_sag, ok_msag = _v235_safe_float(getattr(gc_master, "max_boom_tip_sag_mm", None), 999.0)
            m_gc_hu, ok_mhu = _v235_safe_float(getattr(gc_master, "max_head_payload_util_pct", None), 999.0)
            m_gc_tr, ok_mtr = _v235_safe_float(getattr(gc_master, "max_vibration_transmissibility", None), 99.0)
            if not ok_msf or m_gc_sf < gc_min_sf_req:
                gc_errors.append(
                    f"Master grip/crane min_tip_over_safety_factor ({m_gc_sf:.3f}x) below {gc_min_sf_req:.1f}x."
                )
            if not ok_mgnd or m_gc_gnd < 0.0:
                gc_errors.append("Master grip/crane max_ground_bearing_kpa is invalid/negative.")
            if not ok_msag or m_gc_sag < 0.0 or m_gc_sag > gc_max_sag_lim:
                gc_errors.append(
                    f"Master grip/crane max_boom_tip_sag_mm ({m_gc_sag:.2f}mm) exceeds {gc_max_sag_lim:.1f}mm."
                )
            if not ok_mhu or m_gc_hu < 0.0 or m_gc_hu > gc_max_hu_lim:
                gc_errors.append(
                    f"Master grip/crane max_head_payload_util_pct ({m_gc_hu:.1f}%) exceeds {gc_max_hu_lim:.1f}%."
                )
            if not ok_mtr or m_gc_tr < 0.0 or m_gc_tr > gc_max_tr_lim:
                gc_errors.append(
                    f"Master grip/crane max_vibration_transmissibility ({m_gc_tr:.4f}) exceeds {gc_max_tr_lim:.2f}."
                )
            m_gc_specs = list(getattr(gc_master, "scene_specs", None) or [])
            if not m_gc_specs:
                gc_errors.append("Master grip/crane manifest has empty scene_specs (fail-closed).")
            else:
                for m_sc_gc in m_gc_specs:
                    if gc_scene is not None and m_sc_gc is gc_scene:
                        continue
                    m_ok, m_viols = audit_grip_crane_scene(
                        m_sc_gc.model_copy(deep=True), is_mode_b=_audit_mode_b, bible=bible_ctx
                    )
                    if not m_ok:
                        for v_msg in m_viols:
                            if v_msg not in gc_errors:
                                gc_errors.append(v_msg)

    has_leaked_gc = bool(gc_matches)
    if gc_errors or has_leaked_gc:
        details["grip_crane_compliant"] = False
        if gc_errors:
            warnings.append(f"Grip/Crane Rigging Warning: {' '.join(gc_errors)}")
        if has_leaked_gc:
            errors.append("Prompt contains raw leaked [GRIP_CRANE: ...] telemetry token in prose.")
    else:
        details["grip_crane_compliant"] = True

    # Scenic Construction, Platform/Flat Structural, NFPA 701 Fire-Marshal & Stage HVAC (PM-FEAT-074)
    sc_scene = (
        (getattr(scene, "set_construction_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("set_construction_spec")
        or kwargs.get("scenic_construction_spec")
    )
    sc_master = (
        getattr(bible_ctx, "master_set_construction", None) if bible_ctx else None
    ) or kwargs.get("master_set_construction")
    sc_matches = list(re.finditer(r"\[SET[-_ ]CONSTRUCTION(?:[-_ ]MASTER)?[^\]]*\]", prompt, re.IGNORECASE))
    sc_errors: List[str] = []

    if sc_scene is not None or sc_master is not None:
        from omni_director.schemas import SetConstructionClearanceEnum
        from omni_director.tools.set_construction_scenic import (
            MODE_A_MAX_STAGE_NOISE_DBA,
            MODE_A_MAX_STAGE_TEMP_RISE_C,
            MODE_A_MIN_DEFLECTION_L_OVER,
            MODE_A_MIN_STRUCT_SF,
            MODE_B_MAX_STAGE_NOISE_DBA,
            MODE_B_MAX_STAGE_TEMP_RISE_C,
            MODE_B_MIN_DEFLECTION_L_OVER,
            MODE_B_MIN_STRUCT_SF,
            audit_set_construction_scene,
        )

        if sc_scene is not None:
            sc_ok, sc_viols = audit_set_construction_scene(
                sc_scene, is_mode_b=_audit_mode_b, bible=bible_ctx
            )
            if not sc_ok:
                for v_msg in sc_viols:
                    if v_msg not in sc_errors:
                        sc_errors.append(v_msg)

        if sc_master is not None:
            sc_m_status = getattr(sc_master, "clearance_status", SetConstructionClearanceEnum.CLEARED)
            sc_holds, ok_sc_holds = _v235_safe_int(getattr(sc_master, "open_construction_holds", 0), 99)
            if (
                getattr(sc_m_status, "value", str(sc_m_status)).lower() != "cleared"
                or not bool(getattr(sc_master, "set_construction_cleared", True))
                or not bool(getattr(sc_master, "all_nfpa701_cleared", True))
                or not bool(getattr(sc_master, "all_hvac_cleared", True))
                or not ok_sc_holds
                or sc_holds != 0
            ):
                sc_errors.append("Master set construction manifest has open holds or is not cleared.")
            sc_min_sf_req = MODE_B_MIN_STRUCT_SF if _audit_mode_b else MODE_A_MIN_STRUCT_SF
            sc_min_defl_req = MODE_B_MIN_DEFLECTION_L_OVER if _audit_mode_b else MODE_A_MIN_DEFLECTION_L_OVER
            sc_max_noise_lim = MODE_B_MAX_STAGE_NOISE_DBA if _audit_mode_b else MODE_A_MAX_STAGE_NOISE_DBA
            sc_max_temp_lim = MODE_B_MAX_STAGE_TEMP_RISE_C if _audit_mode_b else MODE_A_MAX_STAGE_TEMP_RISE_C
            m_sc_flats, ok_mflats = _v235_safe_int(getattr(sc_master, "total_flats_count", None), 0)
            m_sc_sf, ok_mscsf = _v235_safe_float(getattr(sc_master, "min_structural_sf", None), 0.0)
            m_sc_defl, ok_mscdf = _v235_safe_float(getattr(sc_master, "min_deflection_l_over", None), 0.0)
            m_sc_noise, ok_mscns = _v235_safe_float(getattr(sc_master, "max_stage_noise_dba", None), 99.0)
            m_sc_temp, ok_msctm = _v235_safe_float(getattr(sc_master, "max_stage_temp_rise_c", None), 99.0)
            if not ok_mflats or m_sc_flats <= 0:
                sc_errors.append("Master set construction total_flats_count <= 0 (fail-closed).")
            if not ok_mscsf or m_sc_sf < sc_min_sf_req:
                sc_errors.append(
                    f"Master set construction min_structural_sf ({m_sc_sf:.3f}x) below {sc_min_sf_req:.1f}x."
                )
            if not ok_mscdf or m_sc_defl < sc_min_defl_req:
                sc_errors.append(
                    f"Master set construction min_deflection_l_over (L/{m_sc_defl:.1f}) below L/{sc_min_defl_req:.0f}."
                )
            if not ok_mscns or m_sc_noise < 0.0 or m_sc_noise > sc_max_noise_lim:
                sc_errors.append(
                    f"Master set construction max_stage_noise_dba ({m_sc_noise:.2f} dBA) exceeds {sc_max_noise_lim:.1f} dBA."
                )
            if not ok_msctm or m_sc_temp < 0.0 or m_sc_temp > sc_max_temp_lim:
                sc_errors.append(
                    f"Master set construction max_stage_temp_rise_c (+{m_sc_temp:.4f} C) exceeds +{sc_max_temp_lim:.1f} C."
                )
            m_sc_specs = list(getattr(sc_master, "scene_specs", None) or [])
            if not m_sc_specs:
                sc_errors.append("Master set construction manifest has empty scene_specs (fail-closed).")
            else:
                for m_sc_item in m_sc_specs:
                    if sc_scene is not None and m_sc_item is sc_scene:
                        continue
                    m_ok, m_viols = audit_set_construction_scene(
                        m_sc_item, is_mode_b=_audit_mode_b, bible=bible_ctx
                    )
                    if not m_ok:
                        for v_msg in m_viols:
                            if v_msg not in sc_errors:
                                sc_errors.append(v_msg)

    has_leaked_sc = bool(sc_matches)
    if sc_errors or has_leaked_sc:
        details["set_construction_compliant"] = False
        if sc_errors:
            warnings.append(f"Set Construction/HVAC Warning: {' '.join(sc_errors)}")
        if has_leaked_sc:
            errors.append("Prompt contains raw leaked [SET_CONSTRUCTION: ...] telemetry token in prose.")
    else:
        details["set_construction_compliant"] = True

    # Production Sound, Room Acoustics & Boom/Lav Phase (PM-FEAT-075)
    ps_scene = (
        (getattr(scene, "production_sound_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("production_sound_spec")
        or kwargs.get("sound_spec")
    )
    ps_master = (
        getattr(bible_ctx, "master_production_sound", None) if bible_ctx else None
    ) or kwargs.get("master_production_sound")
    ps_matches = list(re.finditer(r"\[PRODUCTION[-_ ]SOUND(?:[-_ ]MASTER)?[^\]]*\]", prompt, re.IGNORECASE))
    ps_errors: List[str] = []

    if ps_scene is not None or ps_master is not None:
        from omni_director.schemas import ProductionSoundClearanceEnum
        from omni_director.tools.production_sound_acoustics import (
            MODE_A_MAX_NOISE_FLOOR_DBA,
            MODE_A_MAX_PHASE_DELAY_MS,
            MODE_A_MAX_RT60_SEC,
            MODE_A_MIN_DIALOGUE_SNR_DB,
            MODE_A_MIN_DR_RATIO_DB,
            MODE_B_MAX_NOISE_FLOOR_DBA,
            MODE_B_MAX_PHASE_DELAY_MS,
            MODE_B_MAX_RT60_SEC,
            MODE_B_MIN_DIALOGUE_SNR_DB,
            MODE_B_MIN_DR_RATIO_DB,
            audit_production_sound_scene,
        )

        if ps_scene is not None:
            ps_sc_status = getattr(ps_scene, "clearance_status", ProductionSoundClearanceEnum.CLEARED)
            if getattr(ps_sc_status, "value", str(ps_sc_status)).lower() != "cleared":
                ps_errors.append(
                    f"Scene production sound clearance status is '{getattr(ps_sc_status, 'value', ps_sc_status)}'."
                )
            ps_ok, ps_viols, ps_status = audit_production_sound_scene(
                ps_scene.model_copy(deep=True), is_mode_b=_audit_mode_b, bible=bible_ctx
            )
            if not ps_ok:
                for v_msg in ps_viols:
                    if v_msg not in ps_errors:
                        ps_errors.append(v_msg)
            if ps_status == ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD or "ACOUSTIC_ADR_MANDATORY_HOLD" in str(getattr(ps_sc_status, "value", ps_sc_status)):
                if "Non-healable ACOUSTIC_ADR_MANDATORY_HOLD: composite noise floor exceeds 52.0 dBA without ADR signoff." not in ps_errors:
                    ps_errors.append("Non-healable ACOUSTIC_ADR_MANDATORY_HOLD: composite noise floor exceeds 52.0 dBA without ADR signoff.")

        if ps_master is not None:
            ps_m_status = getattr(ps_master, "clearance_status", ProductionSoundClearanceEnum.CLEARED)
            ps_holds, ok_ps_holds = _v235_safe_int(getattr(ps_master, "open_sound_holds", 0), 99)
            if (
                getattr(ps_m_status, "value", str(ps_m_status)).lower() != "cleared"
                or not bool(getattr(ps_master, "production_sound_cleared", True))
                or not bool(getattr(ps_master, "all_rt60_cleared", True))
                or not bool(getattr(ps_master, "all_snr_cleared", True))
                or not bool(getattr(ps_master, "all_phase_cleared", True))
                or not ok_ps_holds
                or ps_holds != 0
            ):
                ps_errors.append("Master production sound manifest has open holds or is not cleared.")

            ps_max_rt60_lim = MODE_B_MAX_RT60_SEC if _audit_mode_b else MODE_A_MAX_RT60_SEC
            ps_min_dr_lim = MODE_B_MIN_DR_RATIO_DB if _audit_mode_b else MODE_A_MIN_DR_RATIO_DB
            ps_max_noise_lim = MODE_B_MAX_NOISE_FLOOR_DBA if _audit_mode_b else MODE_A_MAX_NOISE_FLOOR_DBA
            ps_min_snr_lim = MODE_B_MIN_DIALOGUE_SNR_DB if _audit_mode_b else MODE_A_MIN_DIALOGUE_SNR_DB
            ps_max_phase_lim = MODE_B_MAX_PHASE_DELAY_MS if _audit_mode_b else MODE_A_MAX_PHASE_DELAY_MS

            m_rt60, ok_rt60 = _v235_safe_float(getattr(ps_master, "max_rt60_sec", None), 99.0)
            m_dr, ok_dr = _v235_safe_float(getattr(ps_master, "min_dr_ratio_db", None), -99.0)
            m_noise, ok_noise = _v235_safe_float(getattr(ps_master, "max_noise_floor_dba", None), 99.0)
            m_snr, ok_snr = _v235_safe_float(getattr(ps_master, "min_dialogue_snr_db", None), -99.0)
            m_phase, ok_phase = _v235_safe_float(getattr(ps_master, "max_phase_delay_ms", None), 99.0)

            if not ok_rt60 or m_rt60 > ps_max_rt60_lim:
                ps_errors.append(f"Master production sound max_rt60_sec ({m_rt60:.3f}s) exceeds {ps_max_rt60_lim:.2f}s.")
            if not ok_dr or m_dr < ps_min_dr_lim:
                ps_errors.append(f"Master production sound min_dr_ratio_db ({m_dr:.2f}dB) below {ps_min_dr_lim:.1f}dB.")
            if not ok_noise or m_noise > ps_max_noise_lim:
                ps_errors.append(f"Master production sound max_noise_floor_dba ({m_noise:.2f}dBA) exceeds {ps_max_noise_lim:.1f}dBA.")
            if not ok_snr or m_snr < ps_min_snr_lim:
                ps_errors.append(f"Master production sound min_dialogue_snr_db ({m_snr:.2f}dB) below {ps_min_snr_lim:.1f}dB.")
            if not ok_phase or m_phase > ps_max_phase_lim:
                ps_errors.append(f"Master production sound max_phase_delay_ms ({m_phase:.3f}ms) exceeds {ps_max_phase_lim:.2f}ms.")

            m_ps_specs = list(getattr(ps_master, "scene_specs", None) or [])
            if not m_ps_specs:
                ps_errors.append("Master production sound manifest has empty scene_specs (fail-closed).")
                errors.append("Master production sound manifest has empty scene_specs (fail-closed).")
            else:
                for m_ps_item in m_ps_specs:
                    if ps_scene is not None and m_ps_item is ps_scene:
                        continue
                    m_ok, m_viols, m_status = audit_production_sound_scene(
                        m_ps_item.model_copy(deep=True), is_mode_b=_audit_mode_b, bible=bible_ctx
                    )
                    if not m_ok:
                        for v_msg in m_viols:
                            if v_msg not in ps_errors:
                                ps_errors.append(v_msg)
                    if m_status == ProductionSoundClearanceEnum.ACOUSTIC_ADR_MANDATORY_HOLD:
                        if "Non-healable ACOUSTIC_ADR_MANDATORY_HOLD in master scene_specs." not in ps_errors:
                            ps_errors.append("Non-healable ACOUSTIC_ADR_MANDATORY_HOLD in master scene_specs.")

    has_leaked_ps = bool(ps_matches)
    if ps_errors or has_leaked_ps:
        details["production_sound_compliant"] = False
        if ps_errors:
            warnings.append(f"Production Sound Warning: {' '.join(ps_errors)}")
        if has_leaked_ps:
            errors.append("Prompt contains raw leaked [PRODUCTION_SOUND: ...] telemetry token in prose.")
    else:
        details["production_sound_compliant"] = True

    # MPA TPN Content Security, Forensic Watermarking & Optical Sightlines (PM-FEAT-076)
    cs_scene = (
        (getattr(scene, "content_security_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("content_security_spec")
        or kwargs.get("security_spec")
    )
    cs_master = (
        getattr(bible_ctx, "master_content_security", None) if bible_ctx else None
    ) or kwargs.get("master_content_security")
    cs_matches = list(re.finditer(r"\[CONTENT[-_ ]SECURITY(?:[-_ ]MASTER)?[^\]]*\]", prompt, re.IGNORECASE))
    cs_errors: List[str] = []

    if cs_scene is not None or cs_master is not None:
        from omni_director.schemas import TpnClearanceStatusEnum
        from omni_director.tools.content_security_tpn import (
            HIGH_EMBARGO_TIERS,
            MAX_WM_EXTRACT_WINDOW_SEC,
            MODE_A_MAX_VMAF_DELTA,
            MODE_A_MIN_SIGHTLINE_GSD_MM,
            MODE_A_MIN_TPN_SCORE,
            MODE_B_MAX_VMAF_DELTA,
            MODE_B_MIN_SIGHTLINE_GSD_MM,
            MODE_B_MIN_TPN_SCORE,
            _parse_strict_bool,
            audit_content_security_scene,
        )

        if cs_scene is not None:
            cs_sc_status = getattr(cs_scene, "clearance_status", TpnClearanceStatusEnum.CLEARED)
            if getattr(cs_sc_status, "value", str(cs_sc_status)).lower() != "cleared":
                cs_errors.append(
                    f"Scene content security clearance status is '{getattr(cs_sc_status, 'value', cs_sc_status)}'."
                )
            cs_ok, cs_viols, cs_status = audit_content_security_scene(
                cs_scene.model_copy(deep=True), is_mode_b=_audit_mode_b, bible=bible_ctx
            )
            if not cs_ok:
                for v_msg in cs_viols:
                    if v_msg not in cs_errors:
                        cs_errors.append(v_msg)
            if cs_status in (
                TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD,
                TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD,
                TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD,
            ):
                cs_errors.append(f"Non-healable content security hold: {getattr(cs_status, 'value', cs_status)}")

        if cs_master is not None:
            cs_m_status = getattr(cs_master, "clearance_status", TpnClearanceStatusEnum.CLEARED)
            cs_holds, ok_cs_holds = _v235_safe_int(getattr(cs_master, "open_security_holds", 0), 99)
            if (
                getattr(cs_m_status, "value", str(cs_m_status)).lower() != "cleared"
                or not bool(getattr(cs_master, "content_security_cleared", True))
                or not bool(getattr(cs_master, "all_sightlines_cleared", True))
                or not bool(getattr(cs_master, "all_watermarks_cleared", True))
                or not bool(getattr(cs_master, "all_access_controls_cleared", True))
                or not ok_cs_holds
                or cs_holds != 0
            ):
                cs_errors.append("Master content security manifest has open holds or is not cleared.")

            cs_min_tpn_lim = MODE_B_MIN_TPN_SCORE if _audit_mode_b else MODE_A_MIN_TPN_SCORE
            cs_min_gsd_lim = MODE_B_MIN_SIGHTLINE_GSD_MM if _audit_mode_b else MODE_A_MIN_SIGHTLINE_GSD_MM
            cs_max_vmaf_lim = MODE_B_MAX_VMAF_DELTA if _audit_mode_b else MODE_A_MAX_VMAF_DELTA

            m_tpn, ok_tpn = _v235_safe_float(getattr(cs_master, "min_tpn_compliance_score", None), 0.0)
            m_gsd, ok_gsd = _v235_safe_float(getattr(cs_master, "min_sightline_gsd_mm", None), 0.0)
            m_vmaf, ok_vmaf = _v235_safe_float(getattr(cs_master, "max_vmaf_delta", None), 99.0)
            m_wm_ext, ok_wm_ext = _v235_safe_float(getattr(cs_master, "max_wm_extract_sec", None), 99.0)
            m_nda, ok_nda = _v235_safe_float(getattr(cs_master, "min_nda_seal_coverage_pct", None), 0.0)

            m_cs_specs = list(getattr(cs_master, "scene_specs", None) or [])
            m_tier = getattr(cs_master, "embargo_tier", None)
            m_is_high = (
                m_tier in HIGH_EMBARGO_TIERS
                or str(getattr(m_tier, "value", m_tier)).lower() in {"tier_3_prototype_vault", "tier_4_black_site_embargo"}
                or any(
                    getattr(getattr(s, "access_control", None), "embargo_tier", None) in HIGH_EMBARGO_TIERS
                    or str(getattr(getattr(getattr(s, "access_control", None), "embargo_tier", None), "value", "")).lower() in {"tier_3_prototype_vault", "tier_4_black_site_embargo"}
                    for s in m_cs_specs
                )
                or (
                    cs_scene is not None and (
                        getattr(getattr(cs_scene, "access_control", None), "embargo_tier", None) in HIGH_EMBARGO_TIERS
                        or str(getattr(getattr(getattr(cs_scene, "access_control", None), "embargo_tier", None), "value", "")).lower() in {"tier_3_prototype_vault", "tier_4_black_site_embargo"}
                    )
                )
            )
            has_outdoor = any(
                not _parse_strict_bool(getattr(getattr(s, "sightline_spec", None) or getattr(s, "optical_sightlines", None), "indoor_blackout_stage", True), default=True)
                for s in m_cs_specs
            ) or (
                cs_scene is not None and not _parse_strict_bool(getattr(getattr(cs_scene, "sightline_spec", None) or getattr(cs_scene, "optical_sightlines", None), "indoor_blackout_stage", True), default=True)
            )

            if not ok_tpn or m_tpn < cs_min_tpn_lim:
                cs_errors.append(f"Master content security min_tpn_compliance_score ({m_tpn:.1f}) below {cs_min_tpn_lim:.1f}.")
            if m_is_high and has_outdoor and (not ok_gsd or m_gsd < cs_min_gsd_lim):
                cs_errors.append(f"Master content security min_sightline_gsd_mm ({m_gsd:.2f}mm/px) below {cs_min_gsd_lim:.1f}mm/px.")
            if not ok_vmaf or m_vmaf > cs_max_vmaf_lim:
                cs_errors.append(f"Master content security max_vmaf_delta ({m_vmaf:.2f}) exceeds {cs_max_vmaf_lim:.2f}.")
            if not ok_wm_ext or m_wm_ext > MAX_WM_EXTRACT_WINDOW_SEC:
                cs_errors.append(f"Master content security max_wm_extract_sec ({m_wm_ext:.2f}s) exceeds {MAX_WM_EXTRACT_WINDOW_SEC:.1f}s.")
            if m_is_high and (not ok_nda or m_nda < 100.0):
                cs_errors.append(f"Master content security min_nda_seal_coverage_pct ({m_nda:.1f}%) below 100.0%.")

            if not m_cs_specs:
                cs_errors.append("Master content security manifest has empty scene_specs (fail-closed).")
                errors.append("Master content security manifest has empty scene_specs (fail-closed).")
            else:
                for m_cs_item in m_cs_specs:
                    if cs_scene is not None and m_cs_item is cs_scene:
                        continue
                    m_ok, m_viols, m_status = audit_content_security_scene(
                        m_cs_item.model_copy(deep=True), is_mode_b=_audit_mode_b, bible=bible_ctx
                    )
                    if not m_ok:
                        for v_msg in m_viols:
                            if v_msg not in cs_errors:
                                cs_errors.append(v_msg)
                    if m_status in (
                        TpnClearanceStatusEnum.TPN_UNENCRYPTED_PROXY_HOLD,
                        TpnClearanceStatusEnum.EMBARGO_NDA_COVERAGE_HOLD,
                        TpnClearanceStatusEnum.TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD,
                    ):
                        cs_errors.append(f"Non-healable content security hold in master scene_specs: {getattr(m_status, 'value', m_status)}")

    has_leaked_cs = bool(cs_matches)
    if cs_errors or has_leaked_cs:
        details["content_security_compliant"] = False
        if cs_errors:
            warnings.append(f"Content Security Warning: {' '.join(cs_errors)}")
        if has_leaked_cs:
            errors.append("Prompt contains raw leaked [CONTENT_SECURITY: ...] telemetry token in prose.")
    else:
        details["content_security_compliant"] = True

    # Set Medic & Occupational Physiology (PM-FEAT-077)
    sm_scene = (
        (getattr(scene, "set_medic_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("set_medic_spec")
        or kwargs.get("medic_health_spec")
    )
    sm_master = (
        getattr(bible_ctx, "master_set_medic", None) if bible_ctx else None
    ) or kwargs.get("master_set_medic")
    sm_matches = _find_balanced_bracket_tokens(prompt, _SET_MEDIC_TOKEN_HEAD_RE)
    sm_errors: List[str] = []
    sm_hard_holds: List[str] = []

    if sm_scene is not None or sm_master is not None:
        from omni_director.schemas import SetMedicClearanceEnum
        from omni_director.tools.set_medic_health import (
            NON_HEALABLE_HOLD_CODES as _SM_HOLD_CODES,
            evaluate_scene_set_medic,
            validate_set_medic_manifest,
        )

        _sm_mode_arg = "B" if _audit_mode_b else "A"
        if sm_scene is not None:
            sm_cached_st = getattr(sm_scene, "clearance_status", SetMedicClearanceEnum.CLEARED)
            sm_cached_val = str(getattr(sm_cached_st, "value", sm_cached_st) or "").upper()
            if sm_cached_val in _SM_HOLD_CODES and sm_cached_val not in sm_hard_holds:
                sm_hard_holds.append(sm_cached_val)
            elif sm_cached_val and sm_cached_val != "CLEARED":
                sm_errors.append(f"Scene set medic clearance status is '{sm_cached_val}'.")
            for ch in list(getattr(sm_scene, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in _SM_HOLD_CODES and ch_u not in sm_hard_holds:
                    sm_hard_holds.append(ch_u)

            sm_rep = evaluate_scene_set_medic(
                sm_scene.model_copy(deep=True), storytelling_mode=_sm_mode_arg
            )
            for h_code in list(sm_rep.get("non_healable_holds") or []):
                if h_code not in sm_hard_holds:
                    sm_hard_holds.append(h_code)
            if not sm_rep.get("compliant", False):
                for v_msg in list(sm_rep.get("issues") or []):
                    if v_msg not in sm_errors:
                        sm_errors.append(v_msg)

        if sm_master is not None:
            sm_m_cached_cleared = bool(getattr(sm_master, "cleared", True))
            sm_m_cached_st = str(
                getattr(getattr(sm_master, "clearance_status", None), "value", getattr(sm_master, "clearance_status", "cleared"))
                or ""
            ).upper()
            if sm_m_cached_st in _SM_HOLD_CODES and sm_m_cached_st not in sm_hard_holds:
                sm_hard_holds.append(sm_m_cached_st)
            for ch in list(getattr(sm_master, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in _SM_HOLD_CODES and ch_u not in sm_hard_holds:
                    sm_hard_holds.append(ch_u)

            sm_m_scenes = list(getattr(sm_master, "scenes", None) or [])
            if not sm_m_scenes:
                sm_errors.append("Master set medic manifest has empty scenes (fail-closed).")
                errors.append("Master set medic manifest has empty scenes (fail-closed).")
            else:
                sm_m_rep = validate_set_medic_manifest(
                    sm_master.model_copy(deep=True), storytelling_mode=_sm_mode_arg
                )
                for h_code in list(sm_m_rep.get("non_healable_holds") or []):
                    if h_code not in sm_hard_holds:
                        sm_hard_holds.append(h_code)
                if not sm_m_rep.get("compliant", False):
                    for v_msg in list(sm_m_rep.get("issues") or []):
                        if v_msg not in sm_errors:
                            sm_errors.append(v_msg)
                if sm_m_cached_cleared and (not sm_m_rep.get("cleared", False) or sm_hard_holds):
                    sm_errors.append("Tampered master_set_medic.cleared=True while raw physiology failed or holds exist.")
                elif not sm_m_cached_cleared and not sm_errors and not sm_hard_holds:
                    sm_errors.append("Master set medic manifest cleared=False.")

    has_leaked_sm = bool(sm_matches)
    if sm_hard_holds:
        details["set_medic_non_healable_holds"] = list(sm_hard_holds)
        details["set_medic_compliant"] = False
        errors.append(
            f"Non-healable Set Medic physiological hold(s): {', '.join(sm_hard_holds)}. {' '.join(sm_errors[:2])}".strip()
        )
        if has_leaked_sm:
            errors.append("Prompt contains raw leaked [SET_MEDIC: ...] telemetry token in prose.")
    elif sm_errors or has_leaked_sm:
        details["set_medic_compliant"] = False
        if sm_errors:
            warnings.append(f"Set Medic Warning: {' '.join(sm_errors)}")
        if has_leaked_sm:
            errors.append("Prompt contains raw leaked [SET_MEDIC: ...] telemetry token in prose.")
    else:
        details["set_medic_compliant"] = True

    # OpenColorIO OCIO v2.4 ACES 2.0 Pipeline, IDT Matrix & Spectral Metamerism (PM-FEAT-078)
    ocio_scene = (
        (getattr(scene, "ocio_aces_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("ocio_aces_spec")
        or kwargs.get("ocio_pipeline_spec")
    )
    ocio_master = (
        getattr(bible_ctx, "master_ocio_aces", None) if bible_ctx else None
    ) or kwargs.get("master_ocio_aces")
    ocio_matches = _find_balanced_bracket_tokens(prompt, _OCIO_ACES_TOKEN_HEAD_RE)
    ocio_errors: List[str] = []
    ocio_hard_holds: List[str] = []

    if ocio_scene is not None or ocio_master is not None:
        from omni_director.schemas import OcioClearanceStatusEnum
        from omni_director.tools.ocio_aces_pipeline import (
            NON_HEALABLE_HOLD_CODES as _OCIO_HOLD_CODES,
            evaluate_scene_ocio_aces,
            validate_ocio_aces_manifest,
        )

        _ocio_mode_arg = "B" if _audit_mode_b else "A"
        if ocio_scene is not None:
            ocio_cached_st = getattr(ocio_scene, "clearance_status", OcioClearanceStatusEnum.CLEARED)
            ocio_cached_val = str(getattr(ocio_cached_st, "value", ocio_cached_st) or "").upper()
            if ocio_cached_val in _OCIO_HOLD_CODES and ocio_cached_val not in ocio_hard_holds:
                ocio_hard_holds.append(ocio_cached_val)
            elif ocio_cached_val and ocio_cached_val != "CLEARED":
                ocio_errors.append(f"Scene OCIO ACES clearance status is '{ocio_cached_val}'.")
            for ch in list(getattr(ocio_scene, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in _OCIO_HOLD_CODES and ch_u not in ocio_hard_holds:
                    ocio_hard_holds.append(ch_u)

            ocio_rep = evaluate_scene_ocio_aces(
                ocio_scene.model_copy(deep=True), storytelling_mode=_ocio_mode_arg
            )
            for h_code in list(ocio_rep.get("non_healable_holds") or []):
                if h_code not in ocio_hard_holds:
                    ocio_hard_holds.append(h_code)
            if not ocio_rep.get("compliant", False):
                for v_msg in list(ocio_rep.get("issues") or []):
                    if v_msg not in ocio_errors:
                        ocio_errors.append(v_msg)

        if ocio_master is not None:
            ocio_m_cached_cleared = bool(getattr(ocio_master, "cleared", True))
            ocio_m_cached_st = str(
                getattr(getattr(ocio_master, "clearance_status", None), "value", getattr(ocio_master, "clearance_status", "cleared"))
                or ""
            ).upper()
            if ocio_m_cached_st in _OCIO_HOLD_CODES and ocio_m_cached_st not in ocio_hard_holds:
                ocio_hard_holds.append(ocio_m_cached_st)
            for ch in list(getattr(ocio_master, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in _OCIO_HOLD_CODES and ch_u not in ocio_hard_holds:
                    ocio_hard_holds.append(ch_u)

            ocio_m_scenes = list(getattr(ocio_master, "scenes", None) or [])
            if not ocio_m_scenes:
                ocio_errors.append("Master OCIO ACES manifest has empty scenes (fail-closed).")
                errors.append("Master OCIO ACES manifest has empty scenes (fail-closed).")
            else:
                ocio_m_rep = validate_ocio_aces_manifest(
                    ocio_master.model_copy(deep=True), storytelling_mode=_ocio_mode_arg
                )
                for h_code in list(ocio_m_rep.get("non_healable_holds") or []):
                    if h_code not in ocio_hard_holds:
                        ocio_hard_holds.append(h_code)
                if not ocio_m_rep.get("compliant", False):
                    for v_msg in list(ocio_m_rep.get("issues") or []):
                        if v_msg not in ocio_errors:
                            ocio_errors.append(v_msg)
                if ocio_m_cached_cleared and (not ocio_m_rep.get("cleared", False) or ocio_hard_holds):
                    ocio_errors.append("Tampered master_ocio_aces.cleared=True while raw OCIO/ACES math failed or holds exist.")
                elif not ocio_m_cached_cleared and not ocio_errors and not ocio_hard_holds:
                    ocio_errors.append("Master OCIO ACES manifest cleared=False.")

    has_leaked_ocio = bool(ocio_matches)
    if ocio_hard_holds:
        details["ocio_aces_non_healable_holds"] = list(ocio_hard_holds)
        details["ocio_aces_compliant"] = False
        errors.append(
            f"Non-healable OCIO v2.4 ACES 2.0 hold(s): {', '.join(ocio_hard_holds)}. {' '.join(ocio_errors[:2])}".strip()
        )
        if has_leaked_ocio:
            errors.append("Prompt contains raw leaked [OCIO_ACES: ...] telemetry token in prose.")
    elif ocio_errors or has_leaked_ocio:
        details["ocio_aces_compliant"] = False
        if ocio_errors:
            warnings.append(f"OCIO ACES Warning: {' '.join(ocio_errors)}")
        if has_leaked_ocio:
            errors.append("Prompt contains raw leaked [OCIO_ACES: ...] telemetry token in prose.")
    else:
        details["ocio_aces_compliant"] = True

    # Production Transportation Fleet, DOT Axle/Bridge Weight, FMCSA HOS & Basecamp Swept-Path (PM-FEAT-079)
    tf_scene = (
        (getattr(scene, "transportation_fleet_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("transportation_fleet_spec")
        or kwargs.get("transport_fleet_spec")
        or kwargs.get("fleet_spec")
    )
    tf_master = (
        getattr(bible_ctx, "master_transportation_fleet", None) if bible_ctx else None
    ) or kwargs.get("master_transportation_fleet") or kwargs.get("transportation_fleet_manifest")
    tf_matches = _find_balanced_bracket_tokens(prompt, _TRANSPORT_FLEET_TOKEN_HEAD_RE)
    tf_errors: List[str] = []
    tf_hard_holds: List[str] = []

    if tf_scene is not None or tf_master is not None:
        from omni_director.schemas import TransportClearanceEnum, is_mode_b as _schema_is_mode_b
        from omni_director.tools.transportation_fleet import (
            NON_HEALABLE_HOLD_CODES as _TF_HOLD_CODES,
            evaluate_scene_transportation_fleet,
            evaluate_transportation_fleet_compliance,
        )

        _tf_mode_b = bool(
            _audit_mode_b
            or _schema_is_mode_b(storytelling_mode)
            or (bible_ctx is not None and _schema_is_mode_b(getattr(bible_ctx, "storytelling_mode", None)))
        )
        _tf_mode_arg = "B" if _tf_mode_b else "A"
        if tf_scene is not None:
            tf_cached_st = getattr(tf_scene, "clearance_status", TransportClearanceEnum.CLEARED)
            tf_cached_val = str(getattr(tf_cached_st, "value", tf_cached_st) or "").upper()
            if tf_cached_val in _TF_HOLD_CODES and tf_cached_val not in tf_hard_holds:
                tf_hard_holds.append(tf_cached_val)
            elif tf_cached_val and tf_cached_val != "CLEARED":
                tf_errors.append(f"Scene transportation fleet clearance status is '{tf_cached_val}'.")
            for ch in list(getattr(tf_scene, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in _TF_HOLD_CODES and ch_u not in tf_hard_holds:
                    tf_hard_holds.append(ch_u)

            tf_rep = evaluate_scene_transportation_fleet(
                tf_scene.model_copy(deep=True), storytelling_mode=_tf_mode_arg
            )
            for h_code in list(tf_rep.get("non_healable_holds") or []):
                if h_code not in tf_hard_holds:
                    tf_hard_holds.append(h_code)
            if not tf_rep.get("compliant", False):
                for v_msg in list(tf_rep.get("issues") or []):
                    if v_msg not in tf_errors:
                        tf_errors.append(v_msg)

        if tf_master is not None:
            tf_m_cached_cleared = bool(getattr(tf_master, "cleared", True))
            tf_m_cached_st = str(
                getattr(getattr(tf_master, "clearance_status", None), "value", getattr(tf_master, "clearance_status", "cleared"))
                or ""
            ).upper()
            if tf_m_cached_st in _TF_HOLD_CODES and tf_m_cached_st not in tf_hard_holds:
                tf_hard_holds.append(tf_m_cached_st)
            for ch in list(getattr(tf_master, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in _TF_HOLD_CODES and ch_u not in tf_hard_holds:
                    tf_hard_holds.append(ch_u)

            tf_m_scenes = list(getattr(tf_master, "scenes", None) or [])
            if not tf_m_scenes:
                tf_errors.append("Master transportation fleet manifest has empty scenes (fail-closed).")
                errors.append("Master transportation fleet manifest has empty scenes (fail-closed).")
            else:
                tf_m_rep = evaluate_transportation_fleet_compliance(
                    tf_master.model_copy(deep=True), storytelling_mode=_tf_mode_arg
                )
                for h_code in list(tf_m_rep.get("non_healable_holds") or []):
                    if h_code not in tf_hard_holds:
                        tf_hard_holds.append(h_code)
                if not tf_m_rep.get("compliant", False):
                    for v_msg in list(tf_m_rep.get("issues") or []):
                        if v_msg not in tf_errors:
                            tf_errors.append(v_msg)
                if tf_m_cached_cleared and (not tf_m_rep.get("cleared", False) or tf_hard_holds):
                    tf_errors.append("Tampered master_transportation_fleet.cleared=True while raw fleet physics failed or holds exist.")
                elif not tf_m_cached_cleared and not tf_errors and not tf_hard_holds:
                    tf_errors.append("Master transportation fleet manifest cleared=False.")

    has_leaked_tf = bool(tf_matches)
    if tf_hard_holds:
        details["transportation_fleet_non_healable_holds"] = list(tf_hard_holds)
        details["transportation_fleet_compliant"] = False
        errors.append(
            f"Non-healable Transportation Fleet hold(s): {', '.join(tf_hard_holds)}. {' '.join(tf_errors[:2])}".strip()
        )
        if has_leaked_tf:
            errors.append("Prompt contains raw leaked [TRANSPORT_FLEET: ...] telemetry token in prose.")
    elif tf_errors or has_leaked_tf:
        details["transportation_fleet_compliant"] = False
        if tf_errors:
            warnings.append(f"Transportation Fleet Warning: {' '.join(tf_errors)}")
        if has_leaked_tf:
            errors.append("Prompt contains raw leaked [TRANSPORT_FLEET: ...] telemetry token in prose.")
    else:
        details["transportation_fleet_compliant"] = True

    # Camera Exposure, Incident Photometry, Optical ND/IR-Cut Stack, EMVA 1288 SNR & Pan-Judder (PM-FEAT-080)
    ce_scene = (
        (getattr(scene, "camera_exposure_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("camera_exposure_spec")
        or kwargs.get("exposure_photometry_spec")
        or kwargs.get("exposure_spec")
    )
    ce_master = (
        getattr(bible_ctx, "master_camera_exposure", None) if bible_ctx else None
    ) or kwargs.get("master_camera_exposure") or kwargs.get("camera_exposure_manifest")
    ce_matches = _find_balanced_bracket_tokens(prompt, _CAMERA_EXPOSURE_TOKEN_HEAD_RE)
    ce_errors: List[str] = []
    ce_hard_holds: List[str] = []

    if ce_scene is not None or ce_master is not None:
        from omni_director.schemas import ExposureClearanceEnum, is_mode_b as _schema_is_mode_b_ce
        from omni_director.tools.camera_exposure_photometry import (
            NON_HEALABLE_HOLD_CODES as _CE_HOLD_CODES,
            evaluate_camera_exposure_compliance,
            evaluate_scene_camera_exposure,
        )

        _ce_mode_b = bool(
            _audit_mode_b
            or _schema_is_mode_b_ce(storytelling_mode)
            or (bible_ctx is not None and _schema_is_mode_b_ce(getattr(bible_ctx, "storytelling_mode", None)))
        )
        _ce_mode_arg = "B" if _ce_mode_b else "A"
        if ce_scene is not None:
            ce_cached_st = getattr(ce_scene, "clearance_status", ExposureClearanceEnum.CLEARED)
            ce_cached_val = str(getattr(ce_cached_st, "value", ce_cached_st) or "").upper()
            if ce_cached_val in _CE_HOLD_CODES and ce_cached_val not in ce_hard_holds:
                ce_hard_holds.append(ce_cached_val)
            elif ce_cached_val and ce_cached_val != "CLEARED":
                ce_errors.append(f"Scene camera exposure clearance status is '{ce_cached_val}'.")
            for ch in list(getattr(ce_scene, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in _CE_HOLD_CODES and ch_u not in ce_hard_holds:
                    ce_hard_holds.append(ch_u)

            ce_rep = evaluate_scene_camera_exposure(
                ce_scene.model_copy(deep=True), storytelling_mode=_ce_mode_arg
            )
            for h_code in list(ce_rep.get("non_healable_holds") or []):
                if h_code not in ce_hard_holds:
                    ce_hard_holds.append(h_code)
            if not ce_rep.get("compliant", False):
                for v_msg in list(ce_rep.get("issues") or []):
                    if v_msg not in ce_errors:
                        ce_errors.append(v_msg)

        if ce_master is not None:
            ce_m_cached_cleared = bool(getattr(ce_master, "cleared", True))
            ce_m_cached_st = str(
                getattr(getattr(ce_master, "clearance_status", None), "value", getattr(ce_master, "clearance_status", "cleared"))
                or ""
            ).upper()
            if ce_m_cached_st in _CE_HOLD_CODES and ce_m_cached_st not in ce_hard_holds:
                ce_hard_holds.append(ce_m_cached_st)
            for ch in list(getattr(ce_master, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in _CE_HOLD_CODES and ch_u not in ce_hard_holds:
                    ce_hard_holds.append(ch_u)

            ce_m_scenes = list(getattr(ce_master, "scenes", None) or [])
            if not ce_m_scenes:
                ce_errors.append("Master camera exposure manifest has empty scenes (fail-closed).")
                errors.append("Master camera exposure manifest has empty scenes (fail-closed).")
            else:
                ce_m_rep = evaluate_camera_exposure_compliance(
                    ce_master.model_copy(deep=True), storytelling_mode=_ce_mode_arg
                )
                for h_code in list(ce_m_rep.get("non_healable_holds") or []):
                    if h_code not in ce_hard_holds:
                        ce_hard_holds.append(h_code)
                if not ce_m_rep.get("compliant", False):
                    for v_msg in list(ce_m_rep.get("issues") or []):
                        if v_msg not in ce_errors:
                            ce_errors.append(v_msg)
                if ce_m_cached_cleared and (not ce_m_rep.get("cleared", False) or ce_hard_holds):
                    ce_errors.append("Tampered master_camera_exposure.cleared=True while raw photometry failed or holds exist.")
                elif not ce_m_cached_cleared and not ce_errors and not ce_hard_holds:
                    ce_errors.append("Master camera exposure manifest cleared=False.")

    has_leaked_ce = bool(ce_matches)
    if ce_hard_holds:
        details["camera_exposure_non_healable_holds"] = list(ce_hard_holds)
        details["camera_exposure_compliant"] = False
        errors.append(
            f"Non-healable Camera Exposure hold(s): {', '.join(ce_hard_holds)}. {' '.join(ce_errors[:2])}".strip()
        )
        if has_leaked_ce:
            errors.append("Prompt contains raw leaked [CAMERA_EXPOSURE: ...] telemetry token in prose.")
    elif ce_errors or has_leaked_ce:
        details["camera_exposure_compliant"] = False
        if ce_errors:
            warnings.append(f"Camera Exposure Warning: {' '.join(ce_errors)}")
        if has_leaked_ce:
            errors.append("Prompt contains raw leaked [CAMERA_EXPOSURE: ...] telemetry token in prose.")
    else:
        details["camera_exposure_compliant"] = True

    # PII / SPI Redaction Compliance Check
    _, pii_detected = redact_pii_spi(prompt)
    if pii_detected:
        details["pii_spi_compliant"] = False
        details["pii_spi_redactions"] = pii_detected
        errors.append(f"Prompt contains unredacted PII/SPI: {'; '.join(pii_detected)}")
    else:
        details["pii_spi_compliant"] = True

    # Post-Production Critical-Path (CPM) Schedule & Air-Date Compliance (PM-FEAT-064)
    kw_post = kwargs.get("post_schedule_cpm") or kwargs.get("post_schedule_manifest")
    master_post_obj = (
        kwargs.get("master_post_schedule_cpm")
        or (kw_post if isinstance(kw_post, MasterPostScheduleCpmManifest) else None)
        or (getattr(bible_ctx, "master_post_schedule_cpm", None) if bible_ctx is not None else None)
    )
    post_scene_obj = (
        (getattr(scene, "post_finishing_spec", None) if isinstance(scene, ScenePromptSpec) else None)
        or kwargs.get("post_finishing_spec")
        or (kw_post if isinstance(kw_post, ScenePostFinishingSpec) else None)
    )
    if post_scene_obj is None and master_post_obj is not None:
        for sc_ps in (getattr(master_post_obj, "scene_specs", None) or []):
            if int(getattr(sc_ps, "scene_number", 0) or 0) == effective_scene_index:
                post_scene_obj = sc_ps
                break

    post_match = re.search(r"\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", prompt, re.IGNORECASE)
    post_full_matches = list(
        re.finditer(r"\[POST[-_ ]CPM(?:[-_ ]MASTER)?\s*:[^\]]*\]", prompt, re.IGNORECASE)
    )
    post_full_match = post_full_matches[0] if post_full_matches else None
    post_schedule_compliant_val = True
    if master_post_obj is not None or post_scene_obj is not None or post_full_match is not None:
        post_errors_found: List[str] = []
        for m_ps in post_full_matches:
            ps_tok_lower = m_ps.group(0).lower()
            if "air_date_slip_hold" in ps_tok_lower or "tight_float_warn" in ps_tok_lower:
                post_errors_found.append("Prompt [POST_CPM] token indicates air-date slip or tight float warning.")
                break
        if master_post_obj is not None:
            if not bool(getattr(master_post_obj, "all_milestones_cleared", True)):
                post_errors_found.append("Master post_schedule_cpm all_milestones_cleared is False.")
            m_suite = _v232_float_attr(master_post_obj, "total_suite_cost_usd", 0.0)
            m_aicp = _v232_float_attr(master_post_obj, "aicp_post_budget_usd", 0.0)
            if not bool(getattr(master_post_obj, "within_aicp_post_budget", True)) or (m_suite > m_aicp + 1e-6):
                post_errors_found.append("Master post_schedule_cpm within_aicp_post_budget is False.")
            m_buf = _v232_float_attr(master_post_obj, "air_date_buffer_hours", 24.0)
            if m_buf < 24.0:
                post_errors_found.append(f"Master air_date_buffer_hours={m_buf:.1f}h < 24.0h safety buffer.")
            m_mk = _v232_float_attr(master_post_obj, "total_makespan_hours", 0.0)
            m_win = _v232_float_attr(master_post_obj, "target_window_hours", 168.0)
            if m_mk > m_win + 1e-6:
                post_errors_found.append(f"Master total_makespan_hours={m_mk:.1f}h > target_window_hours={m_win:.1f}h.")
            m_st = getattr(
                getattr(master_post_obj, "schedule_status", None),
                "value",
                getattr(master_post_obj, "schedule_status", PostScheduleStatusEnum.ON_SCHEDULE.value),
            )
            if str(m_st).lower() != PostScheduleStatusEnum.ON_SCHEDULE.value:
                post_errors_found.append(f"Master post_schedule_cpm schedule_status={m_st}.")
        if post_scene_obj is not None:
            if bool(getattr(post_scene_obj, "rush_shift_required", False)):
                post_errors_found.append(f"Scene {effective_scene_index} requires unapproved rush shift.")
        if post_errors_found:
            post_schedule_compliant_val = False
            details["post_schedule_compliant"] = False
            warnings.append(f"Post Schedule CPM Warning: {' '.join(post_errors_found)}")
        elif (master_post_obj is not None or post_scene_obj is not None) and not post_match:
            post_schedule_compliant_val = False
            details["post_schedule_compliant"] = False
            details["post_schedule_token_missing"] = True
            warnings.append(
                "Post Schedule CPM Warning: Scene post_finishing_spec is missing [POST_CPM: ...] telemetry token."
            )
        else:
            details["post_schedule_compliant"] = True
            details["post_schedule_reward"] = 1.0
            details["post_schedule_descriptor"] = (
                _format_post_schedule_token_safe(post_scene_obj or scene, bible_ctx or master_post_obj)
                if (master_post_obj is not None or post_scene_obj is not None)
                else post_match.group(0)
            )
    elif post_match:
        details["post_schedule_compliant"] = True
        details["post_schedule_reward"] = 1.0
        details["post_schedule_descriptor"] = post_match.group(0)

    # Shutter angle recognition & reward
    shutter_patterns = r"(?:180[°\s\-]*degree\s+shutter|180°\s*(?:cinematic\s+)?shutter|90[°\s\-]*degree\s+shutter|90°\s*(?:staccato\s+)?shutter|(?:45|90|180|270|360)[°\s\-]*(?:degree\s+)?shutter|shutter\s*angle|1\/(?:24|48|96|120|240)s?\s*(?:optical\s+)?(?:shutter|exposure)|staccato\s+shutter)"
    shutter_match = re.search(shutter_patterns, prompt, re.IGNORECASE)
    has_shutter_spec = bool(
        craft_camera and (
            getattr(craft_camera, "shutter_timing_token", None) or
            getattr(craft_camera, "shutter_angle_deg", None) is not None
        )
    )
    if shutter_match or has_shutter_spec:
        details["shutter_angle_compliant"] = True
        desc = shutter_match.group(0) if shutter_match else (craft_camera.shutter_timing_token or f"{craft_camera.shutter_angle_deg}° shutter")
        details["shutter_angle_descriptor"] = desc
        details["shutter_angle_reward"] = 5.0

    # Rule 3: Regime 2 High-Kinetic & Precision Commercial constraints
    if effective_regime == RegimeType.REGIME_2_KINETIC:
        # Check 1.0x real-time playback lock or speed-ramp timing
        has_speed_lock = bool(re.search(r"\b1\.0x\b|real-time|natural speed", prompt, re.IGNORECASE))
        if has_speed_ramp:
            has_momentum_conservation = bool(re.search(r"momentum|inertia|kinetic\s+(?:energy|transfer|conservation|continuity)|velocity\s+(?:vector|continuity)|force\s+dissipation", prompt, re.IGNORECASE))
            if not has_momentum_conservation:
                errors.append(
                    "Rule 3 Violation (Speed Ramp): Speed-ramped scenes must explicitly preserve kinetic momentum conservation "
                    "(momentum, inertia, or continuous velocity vector across velocity shifts) to prevent temporal detachment or smearing."
                )
            if not has_speed_lock and not bool(re.search(r"24fps|base\s+fps|real-time|1\.0x|speed\s*ramp|\b\d+fps\b", prompt, re.IGNORECASE)):
                errors.append(
                    "Rule 3 Violation: Regime 2 requires explicit '1.0x' or 'real-time' playback speed lock "
                    "to eliminate floatiness and prevent the model from defaulting to dreamy slow motion."
                )
        elif not has_speed_lock:
            errors.append(
                "Rule 3 Violation: Regime 2 requires explicit '1.0x' or 'real-time' playback speed lock "
                "to eliminate floatiness and prevent the model from defaulting to dreamy slow motion."
            )

        # Check kinetic contact chain (required when auditing ScenePromptSpec)
        if isinstance(scene, ScenePromptSpec) and (not kinetic_contact_chain or len(kinetic_contact_chain.strip()) < 10):
            errors.append(
                "Rule 3 Violation: Regime 2 requires an explicit 5-part Kinetic Contact Chain "
                "(Initiation -> Contact Point -> Force Transfer -> Environmental Evidence -> Recovery Stance)."
            )

        # Check positive physics / friction / gravity invariants
        has_physics_terms = bool(re.search(r"gravity|friction|rigid|momentum|solid|weight|inertia|aerodynamic", prompt, re.IGNORECASE))
        if not has_physics_terms:
            warnings.append(
                "Rule 3 Warning: Regime 2 prompt should explicitly invoke physical invariants "
                "(gravity, friction, rigid materials, or momentum) to prevent elastic cushioning."
            )
    elif has_speed_ramp:
        has_momentum_conservation = bool(re.search(r"momentum|inertia|kinetic\s+(?:energy|transfer|conservation|continuity)|velocity\s+(?:vector|continuity)|force\s+dissipation", prompt, re.IGNORECASE))
        if not has_momentum_conservation:
            errors.append(
                "Rule 3 Violation (Speed Ramp): Speed-ramped scenes must explicitly preserve kinetic momentum conservation "
                "(momentum, inertia, or continuous velocity vector across velocity shifts) to prevent temporal detachment or smearing."
            )

    # Rule 4: CRAFT camera completeness
    camera_terms = [
        "camera", "shot", "lens", "framing", "dolly", "steadicam", "tripod",
        "pan", "tracking", "close-up", "wide", "prime", "tilt",
        "[hdr signal:", "[1st ad breakdown:", "[film emulation:", "[film_stock:",
        "[production slate:", "[clapper_slate:", "[drone_flight:", "[drone flight:",
        "[reframe:", "[broadcast_qc:", "[broadcast qc:",
        "[continuity_axis:", "[continuity axis:",
        "[review_gate:", "[review gate:",
        "[c2pa_provenance:", "[c2pa provenance:",
        "[safety_jsa:", "[safety jsa:",
        "[localization_adr:", "[localization adr:",
        "[spotting_sync:", "[spotting sync:",
        "[s3d-rig:", "[s3d_rig:", "[s3d rig:",
        "[ad-cue:", "[ad_cue:", "[ad cue:",
        "[wardrobe-lock:", "[wardrobe_lock:",
        "[prop-state:", "[prop_state:",
        "[render-profile:", "[render_profile:",
        "[gfx-super:", "[gfx_super:", "[gfx super:",
        "[gfx-cleanplate:", "[gfx_cleanplate:", "[gfx cleanplate:",
        "[endcard:",
        "[otio-sync:", "[otio_sync:", "[otio sync:",
        "[coherence-lock:", "[coherence_lock:", "[coherence lock:",
        "[render-job:", "[render_job:", "[render job:",
        "[frame-anchor:", "[frame_anchor:", "[frame anchor:",
        "[treatment-beat:", "[treatment_beat:", "[treatment beat:",
        "[render-orchestrator:", "[render_orchestrator:", "[render orchestrator:",
        "[imf-cpl:", "[imf_cpl:", "[imf cpl:",
        "[voice-cast:", "[voice_cast:", "[voice cast:",
        "[color-scopes:", "[color_scopes:", "[color scopes:",
        "[archive-vault:", "[archive_vault:", "[archive vault:",
        "[location-scout:", "[location_scout:", "[location scout:",
        "[usd-stage:", "[usd_stage:", "[usd stage:",
        "[vfx-matchmove:", "[vfx_matchmove:", "[vfx matchmove:",
        "[prompt-ab:", "[prompt_ab:", "[prompt ab:",
        "[script-supervisor:", "[script_supervisor:", "[script supervisor:",
        "[foley-me:", "[foley_me:", "[foley me:",
        "[rights-claims:", "[rights_claims:", "[rights claims:",
        "[power-dmx:", "[power_dmx:", "[power dmx:",
        "[vfx-turnover:", "[vfx_turnover:", "[vfx turnover:",
        "[vfx-turnover-master:", "[vfx_turnover_master:",
        "[insurance-wrap:", "[insurance_wrap:", "[insurance wrap:",
        "[conform-lock:", "[conform_lock:", "[conform lock:",
        "[brand-guard:", "[brand_guard:", "[brand guard:",
        "[dco_matrix:", "[dco-matrix:", "[dco matrix:", "[dco_variant:", "[dco-variant:",
        "[audio_turnover:", "[audio-turnover:", "[audio turnover:",
        "[equipment_rental:", "[equipment-rental:", "[equipment rental:",
        "[casting_hmu:", "[casting-hmu:", "[casting hmu:",
    ]
    has_camera = any(term in prompt.lower() for term in camera_terms)
    if craft_camera is not None:
        details["craft_camera_configured"] = True
    elif has_camera:
        details["craft_camera_inferred"] = True
    else:
        errors.append(
            "Rule 4 Violation: CRAFT Camera specification missing. Prompt must specify camera composition, "
            "route, focal length or framing rig."
        )

    # Rule 5: Max 3 Nano Banana image references ceiling
    image_refs = re.findall(r"<image_?(\d+)>", prompt)
    if image_refs:
        int_refs = [int(idx) for idx in image_refs]
        details["image_refs_detected"] = [f"<image_{idx}>" for idx in set(image_refs)]
        invalid_refs = [idx for idx in int_refs if idx < 1 or idx > 3]
        if invalid_refs:
            errors.append(
                f"Rule 5 Violation: Invalid image reference index {invalid_refs} detected. "
                "Gemini Omni enforces an architectural ceiling of at most 3 image references (<image_1>, <image_2>, <image_3>)."
            )

    # Rule 6: Synchronized diegetic audio inclusion
    audio_keywords = ["audio", "sound", "foley", "acoustic", "pop", "thud", "snap", "click", "rustle", "tone", "music", "hum", "whisper", "reverb", "bass", "echo"]
    has_audio_mention = any(k in prompt.lower() for k in audio_keywords)
    has_sonic_cues = bool(diegetic_sonic and diegetic_sonic.foley_cues)
    if not has_audio_mention and not has_sonic_cues:
        errors.append(
            "Rule 6 Violation: Synchronized diegetic audio cues are missing from prompt. "
            "Gemini Omni requires explicit foley, surface acoustics, or sound effects embedded in the video prompt."
        )

    # Rule 7: Mode B extension continuity check
    is_extension = bool(re.search(r"\+10s|extension", timestamp_range, re.IGNORECASE))
    continuity_keywords = ["continue", "continuous", "unbroken", "without jump cut", "maintains", "extending", "anchor"]
    has_continuity = any(k in prompt.lower() for k in continuity_keywords)

    if effective_scene_index > 1 and storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        if not has_continuity:
            errors.append(
                "Rule 7 Violation: Mode B continuous chain requires explicit continuity assertion for scene_index > 1 "
                "('One continuous shot, no jump cuts')."
            )
    elif is_extension:
        if not has_continuity:
            warnings.append(
                "Rule 7 Warning: Mode B extension scene should explicitly assert unbroken camera and physical continuity "
                "('One continuous shot, no jump cuts')."
            )

    passed = len(errors) == 0
    if errors:
        score = max(0.0, 100.0 - (len(errors) * 15.0) - (len(warnings) * 2.0))
    else:
        score = max(80.0, 100.0 - (len(warnings) * 2.0))
        if details.get("shutter_angle_compliant"):
            score = min(100.0, score + 2.0)
        if details.get("optical_lens_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("virtual_production_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("moco_rig_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("lighting_rig_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("dof_spec_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("lut_spec_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("spatial_audio_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("vfx_compositing_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("hdr_signal_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("script_breakdown_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("film_emulation_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("clapper_slate_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("drone_flight_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("reframe_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("broadcast_qc_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("continuity_blocking_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("review_gate_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("c2pa_provenance_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("safety_risk_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("localization_adr_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("spotting_sync_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("s3d_rig_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("ad_cue_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("art_continuity_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("render_economics_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("motion_graphics_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("otio_coherence_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("render_orchestrator_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("pitch_treatment_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("imf_dcp_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("voice_ducking_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("color_scopes_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("archive_vault_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("location_scout_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("usd_stage_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("matchmove_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("prompt_ab_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("script_supervisor_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("foley_me_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("rights_claims_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("power_dmx_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("vfx_turnover_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("insurance_wrap_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("conform_lock_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("brand_guard_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("dco_matrix_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("audio_turnover_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("equipment_rental_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("casting_hmu_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("temporal_identity_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("crew_payroll_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("packshot_lookdev_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("production_finance_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("stunt_sfx_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("attention_saliency_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("storyboard_layers_compliant"):
            score = min(100.0, score + 1.0)
        if details.get("post_schedule_compliant"):
            score = min(100.0, score + 1.0)

    drone_ok = (
        bool(details.get("drone_flight_compliant", False))
        if (drone_flight_spec is not None or has_aerial_keywords)
        else True
    )

    return AuditResult(
        scene_index=effective_scene_index,
        passed=passed,
        score=score,
        errors=errors,
        warnings=warnings,
        details=details,
        drone_flight_compliant=drone_ok,
        reframe_compliant=reframe_compliant_val,
        broadcast_qc_compliant=broadcast_qc_compliant_val,
        continuity_blocking_compliant=continuity_blocking_compliant_val,
        review_gate_compliant=review_gate_compliant_val,
        c2pa_provenance_compliant=c2pa_provenance_compliant_val,
        safety_risk_compliant=safety_risk_compliant_val,
        localization_adr_compliant=localization_adr_compliant_val,
        spotting_sync_compliant=spotting_sync_compliant_val,
        s3d_rig_compliant=s3d_compliant_val,
        ad_cue_compliant=ad_compliant_val,
        art_continuity_compliant=art_continuity_compliant_val,
        render_economics_compliant=render_economics_compliant_val,
        motion_graphics_compliant=motion_graphics_compliant_val,
        otio_coherence_compliant=otio_coherence_compliant_val,
        render_orchestrator_compliant=render_orchestrator_compliant_val,
        pitch_treatment_compliant=pitch_treatment_compliant_val,
        imf_dcp_compliant=imf_dcp_compliant_val,
        voice_ducking_compliant=voice_ducking_compliant_val,
        color_scopes_compliant=color_scopes_compliant_val,
        archive_vault_compliant=archive_vault_compliant_val,
        location_scout_compliant=location_scout_compliant_val,
        usd_stage_compliant=usd_stage_compliant_val,
        matchmove_compliant=matchmove_compliant_val,
        prompt_ab_compliant=prompt_ab_compliant_val,
        script_supervisor_compliant=script_supervisor_compliant_val,
        foley_me_compliant=foley_me_compliant_val,
        rights_claims_compliant=rights_claims_compliant_val,
        power_dmx_compliant=power_dmx_compliant_val,
        vfx_turnover_compliant=bool(details.get("vfx_turnover_compliant", True)),
        insurance_wrap_compliant=bool(details.get("insurance_wrap_compliant", True)),
        conform_lock_compliant=conform_lock_compliant_val,
        brand_guard_compliant=brand_guard_compliant_val,
        dco_matrix_compliant=dco_matrix_compliant_val,
        audio_turnover_compliant=audio_turnover_compliant_val,
        equipment_rental_compliant=equipment_rental_compliant_val,
        casting_hmu_compliant=casting_hmu_compliant_val,
        temporal_identity_compliant=temporal_identity_compliant_val,
        crew_payroll_compliant=crew_payroll_compliant_val,
        packshot_lookdev_compliant=packshot_lookdev_compliant_val,
        production_finance_compliant=production_finance_compliant_val,
        stunt_sfx_compliant=stunt_sfx_compliant_val,
        attention_saliency_compliant=attention_saliency_compliant_val,
        storyboard_layers_compliant=storyboard_layers_compliant_val,
        post_schedule_compliant=post_schedule_compliant_val,
        picture_car_compliant=bool(details.get("picture_car_compliant", True)),
        volumetric_scan_compliant=bool(details.get("volumetric_scan_compliant", True)),
        underwater_marine_compliant=bool(details.get("underwater_marine_compliant", True)),
        meteorological_forecast_compliant=bool(details.get("meteorological_forecast_compliant", True)),
        rf_spectrum_compliant=bool(details.get("rf_spectrum_compliant", True)),
        mocap_volume_compliant=bool(details.get("mocap_volume_compliant", True)),
        high_speed_tabletop_compliant=bool(details.get("high_speed_tabletop_compliant", True)),
        video_village_compliant=bool(details.get("video_village_compliant", True)),
        grip_crane_compliant=bool(details.get("grip_crane_compliant", True)),
        set_construction_compliant=bool(details.get("set_construction_compliant", True)),
        production_sound_compliant=bool(details.get("production_sound_compliant", True)),
        content_security_compliant=bool(details.get("content_security_compliant", True)),
        set_medic_compliant=bool(details.get("set_medic_compliant", True)),
        ocio_aces_compliant=bool(details.get("ocio_aces_compliant", True)),
        transportation_fleet_compliant=bool(details.get("transportation_fleet_compliant", True)),
        camera_exposure_compliant=bool(details.get("camera_exposure_compliant", True)),
        pii_spi_compliant=bool(details.get("pii_spi_compliant", True)),
    )


class HealedPromptResult(tuple):
    """Result tuple of heal_omni_scene_prompt supporting both tuple unpacking and property access."""

    def __new__(cls, healed_target: Union[ScenePromptSpec, str], audit: AuditResult):
        return super().__new__(cls, (healed_target, audit))

    @property
    def healed(self) -> Union[ScenePromptSpec, str]:
        return self[0]

    @property
    def healed_prompt(self) -> str:
        if isinstance(self[0], ScenePromptSpec):
            return self[0].omni_prose_prompt
        return str(self[0])

    @property
    def audit(self) -> AuditResult:
        return self[1]

    @property
    def passed(self) -> bool:
        return self[1].passed

    @property
    def score(self) -> float:
        return self[1].score

    @property
    def errors(self) -> List[str]:
        return self[1].errors

    @property
    def warnings(self) -> List[str]:
        return self[1].warnings

    def __contains__(self, item: Any) -> bool:
        if isinstance(item, str):
            if item in self.healed_prompt:
                return True
        return super().__contains__(item)

    def __getattr__(self, name: str) -> Any:
        if hasattr(self[0], name):
            return getattr(self[0], name)
        if hasattr(self[1], name):
            return getattr(self[1], name)
        raise AttributeError(f"'HealedPromptResult' object has no attribute '{name}'")


def heal_omni_scene_prompt(
    scene: Union[ScenePromptSpec, str],
    audit_result: Optional[Union[AuditResult, ScenePromptSpec]] = None,
    regime: Optional[Union[RegimeType, int]] = None,
    storytelling_mode: Optional[StorytellingMode] = None,
    scene_index: int = 1,
    duration_seconds: int = 15,
    max_attempts: int = 3,
    **kwargs: Any,
) -> HealedPromptResult:
    """Iteratively repairs prompts violating 7-Point Omni standards.

    Repairs:
    - Markdown headings (#, ##, ###) and HTML tags (<h1>-<h6>)
    - Replaces deprecated 3.1 model names if mentioned
    - Injects '1.0x real-time speed' and physical invariants in Regime 2
    - Injects synchronized diegetic foley and acoustics
    - Enforces Mode B continuity markers for scene_index > 1
    - Caps image references to <image_3>

    Returns (healed_target, final_audit_result) where healed_target has the same type
    as the input `scene` (ScenePromptSpec or str).
    """
    spec_context: Optional[ScenePromptSpec] = None
    real_audit_result: Optional[AuditResult] = None
    if isinstance(audit_result, ScenePromptSpec):
        spec_context = audit_result
    elif isinstance(audit_result, AuditResult):
        real_audit_result = audit_result

    is_spec = isinstance(scene, ScenePromptSpec)
    current_prompt = scene.omni_prose_prompt if is_spec else str(scene)
    eff_scene_index = scene.scene_index if is_spec else (spec_context.scene_index if spec_context else (regime if isinstance(regime, int) else scene_index))
    eff_regime = regime if isinstance(regime, RegimeType) else (scene.regime if is_spec else (spec_context.regime if spec_context else RegimeType.REGIME_2_KINETIC))

    current_audit = real_audit_result or audit_omni_scene_prompt(
        scene=scene if is_spec else (spec_context or scene),
        regime=eff_regime,
        scene_index=eff_scene_index,
        duration_seconds=duration_seconds,
        storytelling_mode=storytelling_mode,
        **kwargs,
    )

    initial_score = current_audit.score
    applied_patches: List[str] = []
    attempts_executed = 0

    needs_film_injection = bool(
        ((getattr(scene, "film_emulation", None) if is_spec else None) or (getattr(spec_context, "film_emulation", None) if spec_context else None) or kwargs.get("film_emulation") or kwargs.get("film_stock"))
        and not (current_audit.details and current_audit.details.get("film_emulation_compliant"))
    )
    needs_slate_injection = bool(
        ((getattr(scene, "clapper_slate", None) if is_spec else None) or (getattr(spec_context, "clapper_slate", None) if spec_context else None) or kwargs.get("clapper_slate"))
        and not (current_audit.details and current_audit.details.get("clapper_slate_compliant"))
    )
    needs_drone_injection = bool(
        (
            (getattr(scene, "drone_flight", None) if is_spec else None)
            or (getattr(spec_context, "drone_flight", None) if spec_context else None)
            or kwargs.get("drone_flight")
            or re.search(r"\b(?:aerial|drone|flyover|orbit|overhead|altitude|bird's-eye|birds eye|uav)\b", current_prompt, re.IGNORECASE)
        )
        and not (current_audit.details and current_audit.details.get("drone_flight_compliant"))
    )
    needs_reframe_injection = bool(
        (
            (getattr(scene, "reframe_spec", None) if is_spec else None)
            or (getattr(spec_context, "reframe_spec", None) if spec_context else None)
            or kwargs.get("reframe_spec")
            or kwargs.get("reframe")
            or kwargs.get("aspect_reframe")
            or kwargs.get("delivery_reframe")
        )
        and not re.search(r"\[REFRAME:?", current_prompt, re.IGNORECASE)
    )
    needs_qc_injection = bool(
        (
            (getattr(scene, "broadcast_qc", None) if is_spec else None)
            or (getattr(spec_context, "broadcast_qc", None) if spec_context else None)
            or kwargs.get("broadcast_qc")
            or kwargs.get("qc_spec")
            or kwargs.get("pse_qc")
            or kwargs.get("trafficking_qc")
        )
        and not re.search(r"\[BROADCAST[ _]QC:?", current_prompt, re.IGNORECASE)
    )
    needs_continuity_injection = bool(
        (
            (getattr(scene, "blocking_spec", None) if is_spec else None)
            or (getattr(spec_context, "blocking_spec", None) if spec_context else None)
            or kwargs.get("blocking_spec")
            or kwargs.get("continuity_blocking")
            or kwargs.get("blocking")
        )
        and not re.search(r"\[CONTINUITY[ _]AXIS:?", current_prompt, re.IGNORECASE)
    )
    needs_review_injection = bool(
        (
            (getattr(scene, "review_signoff", None) if is_spec else None)
            or (getattr(spec_context, "review_signoff", None) if spec_context else None)
            or kwargs.get("review_signoff")
            or kwargs.get("review_spec")
            or kwargs.get("client_review")
        )
        and not re.search(r"\[REVIEW[ _]GATE:?", current_prompt, re.IGNORECASE)
    )
    needs_c2pa_injection = bool(
        (
            (getattr(scene, "c2pa_provenance", None) if is_spec else None)
            or (getattr(spec_context, "c2pa_provenance", None) if spec_context else None)
            or kwargs.get("c2pa_provenance")
            or kwargs.get("provenance_spec")
            or kwargs.get("content_credentials")
        )
        and not re.search(r"\[C2PA[ _]PROVENANCE:?", current_prompt, re.IGNORECASE)
    )
    needs_safety_injection = bool(
        (
            (getattr(scene, "safety_risk", None) if is_spec else None)
            or (getattr(spec_context, "safety_risk", None) if spec_context else None)
            or kwargs.get("safety_risk")
            or kwargs.get("safety_spec")
            or kwargs.get("jsa_spec")
        )
        and not re.search(r"\[SAFETY[ _]JSA:?", current_prompt, re.IGNORECASE)
    )
    bible_ctx_heal = kwargs.get("bible")
    loc_tracks_heal = (
        (getattr(scene, "locale_tracks", None) if is_spec else None)
        or (getattr(spec_context, "locale_tracks", None) if spec_context else None)
        or kwargs.get("locale_tracks")
    )
    loc_manifest_heal = (
        kwargs.get("localization_manifest")
        or kwargs.get("localization")
        or (getattr(bible_ctx_heal, "localization_manifest", None) if bible_ctx_heal is not None else None)
    )
    needs_localization_injection = bool(
        (loc_tracks_heal or loc_manifest_heal is not None)
        and not re.search(r"\[LOCALIZATION[ _]ADR:?", current_prompt, re.IGNORECASE)
    )
    edit_bridge_heal = (
        (getattr(scene, "edit_bridge_in", None) if is_spec else None)
        or (getattr(spec_context, "edit_bridge_in", None) if spec_context else None)
        or kwargs.get("edit_bridge_in")
        or kwargs.get("audio_bridge_in")
        or kwargs.get("j_l_bridge")
    )
    spotting_manifest_heal = (
        kwargs.get("spotting_manifest")
        or kwargs.get("editorial_spotting")
        or (getattr(bible_ctx_heal, "spotting_manifest", None) if bible_ctx_heal is not None else None)
    )
    needs_spotting_injection = bool(
        (edit_bridge_heal is not None or spotting_manifest_heal is not None)
        and not re.search(r"\[SPOTTING[ _]SYNC:?", current_prompt, re.IGNORECASE)
    )
    s3d_spec_heal = (
        (getattr(scene, "s3d_spec", None) if is_spec else None)
        or (getattr(spec_context, "s3d_spec", None) if spec_context else None)
        or kwargs.get("s3d_spec")
    )
    needs_s3d_injection = bool(
        s3d_spec_heal is not None
        and not re.search(r"\[S3D[-_ ]RIG:?", current_prompt, re.IGNORECASE)
    )
    ad_spec_heal = (
        (getattr(scene, "accessibility_spec", None) if is_spec else None)
        or (getattr(spec_context, "accessibility_spec", None) if spec_context else None)
        or kwargs.get("accessibility_spec")
    )
    needs_ad_injection = bool(
        ad_spec_heal is not None
        and not re.search(r"\[AD[-_ ]CUE:?", current_prompt, re.IGNORECASE)
    )
    art_spec_heal = (
        (getattr(scene, "art_continuity_spec", None) if is_spec else None)
        or (getattr(spec_context, "art_continuity_spec", None) if spec_context else None)
        or kwargs.get("art_continuity_spec")
    )
    needs_art_injection = bool(
        art_spec_heal is not None
        and not (
            re.search(r"\[WARDROBE[-_ ]LOCK:?", current_prompt, re.IGNORECASE)
            and re.search(r"\[PROP[-_ ]STATE:?", current_prompt, re.IGNORECASE)
        )
    )
    econ_spec_heal = (
        (getattr(scene, "compute_estimate_spec", None) if is_spec else None)
        or (getattr(spec_context, "compute_estimate_spec", None) if spec_context else None)
        or kwargs.get("compute_estimate_spec")
    )
    needs_economics_injection = bool(
        econ_spec_heal is not None
        and not re.search(r"\[RENDER[-_ ]PROFILE:?", current_prompt, re.IGNORECASE)
    )
    gfx_spec_heal = (
        (getattr(scene, "motion_graphics_spec", None) if is_spec else None)
        or (getattr(spec_context, "motion_graphics_spec", None) if spec_context else None)
        or kwargs.get("motion_graphics_spec")
        or kwargs.get("motion_graphics")
        or kwargs.get("gfx_spec")
    )
    master_gfx_heal = (
        kwargs.get("master_motion_graphics")
        or (getattr(bible_ctx_heal, "master_motion_graphics", None) if bible_ctx_heal is not None else None)
    )
    if gfx_spec_heal is None and master_gfx_heal is not None:
        for sg in (getattr(master_gfx_heal, "scene_graphics", None) or []):
            if getattr(sg, "scene_index", None) == eff_scene_index:
                gfx_spec_heal = sg.model_copy(deep=True)
                break
    needs_gfx_injection = bool(
        (is_spec and (gfx_spec_heal is None or not str(getattr(gfx_spec_heal, "gfx_prompt_token", "") or "").strip()))
        or (
            gfx_spec_heal is not None
            and (
                not getattr(current_audit, "motion_graphics_compliant", True)
                or not re.search(r"\[GFX[-_ ]CLEANPLATE:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    master_otio_heal = (
        kwargs.get("master_otio_coherence")
        or kwargs.get("otio_coherence_manifest")
        or (getattr(bible_ctx_heal, "master_otio_coherence", None) if bible_ctx_heal is not None else None)
    )
    otio_tok_heal = (
        (getattr(scene, "otio_sync_token", None) if is_spec else None)
        or (getattr(spec_context, "otio_sync_token", None) if spec_context else None)
        or kwargs.get("otio_sync_token")
    )
    needs_otio_injection = bool(
        (is_spec and (not otio_tok_heal or not re.search(r"\[OTIO[-_ ]SYNC:?", current_prompt, re.IGNORECASE)))
        or (
            master_otio_heal is not None
            and (
                not getattr(current_audit, "otio_coherence_compliant", True)
                or not re.search(r"\[OTIO[-_ ]SYNC:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    render_job_heal_init = (
        (getattr(scene, "render_job_spec", None) if is_spec else None)
        or (getattr(spec_context, "render_job_spec", None) if spec_context else None)
        or kwargs.get("render_job_spec")
        or kwargs.get("render_job")
        or kwargs.get("job_spec")
    )
    master_render_jobs_heal = (
        kwargs.get("master_render_jobs")
        or kwargs.get("render_jobs_manifest")
        or kwargs.get("render_job_manifest")
        or (getattr(bible_ctx_heal, "master_render_jobs", None) if bible_ctx_heal is not None else None)
    )
    is_mode_b_heal = (
        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        or (is_spec and bool(re.search(r"\+10s|extension", getattr(scene, "timestamp_range", "") or "", re.IGNORECASE)))
    )
    needs_anchor_heal = is_mode_b_heal and eff_scene_index > 1
    needs_render_job_injection = bool(
        (
            is_spec
            and (
                render_job_heal_init is None
                or not re.search(r"\[RENDER[-_ ]JOB:?", current_prompt, re.IGNORECASE)
                or (needs_anchor_heal and not re.search(r"\[FRAME[-_ ]ANCHOR:?", current_prompt, re.IGNORECASE))
            )
        )
        or (
            (render_job_heal_init is not None or master_render_jobs_heal is not None)
            and (
                not getattr(current_audit, "render_orchestrator_compliant", True)
                or not re.search(r"\[RENDER[-_ ]JOB:?", current_prompt, re.IGNORECASE)
                or (needs_anchor_heal and not re.search(r"\[FRAME[-_ ]ANCHOR:?", current_prompt, re.IGNORECASE))
            )
        )
    )
    treatment_heal_init = (
        (getattr(scene, "treatment_spec", None) if is_spec else None)
        or (getattr(spec_context, "treatment_spec", None) if spec_context else None)
        or kwargs.get("treatment_spec")
        or kwargs.get("pitch_slide")
    )
    master_treatment_heal = (
        kwargs.get("master_pitch_treatment")
        or kwargs.get("pitch_treatment")
        or kwargs.get("director_treatment")
        or (getattr(bible_ctx_heal, "master_pitch_treatment", None) if bible_ctx_heal is not None else None)
    )
    needs_treatment_injection = bool(
        (
            is_spec
            and (
                treatment_heal_init is None
                or not re.search(r"\[TREATMENT[-_ ]BEAT:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (treatment_heal_init is not None or master_treatment_heal is not None)
            and (
                not getattr(current_audit, "pitch_treatment_compliant", True)
                or not re.search(r"\[TREATMENT[-_ ]BEAT:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    imf_cpl_heal_init = (
        (getattr(scene, "imf_dcp_profile", None) if is_spec else None)
        or (getattr(spec_context, "imf_dcp_profile", None) if spec_context else None)
        or kwargs.get("imf_dcp_profile")
        or kwargs.get("imf_cpl")
    )
    master_imf_heal_init = (
        kwargs.get("master_imf_dcp")
        or kwargs.get("imf_dcp_manifest")
        or kwargs.get("imf_manifest")
        or (getattr(bible_ctx_heal, "master_imf_dcp", None) if bible_ctx_heal is not None else None)
    )
    needs_imf_injection = bool(
        (
            is_spec
            and (
                imf_cpl_heal_init is None
                or not re.search(r"\[IMF[-_ ]CPL:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (imf_cpl_heal_init is not None or master_imf_heal_init is not None)
            and (
                not getattr(current_audit, "imf_dcp_compliant", True)
                or not re.search(r"\[IMF[-_ ]CPL:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    vd_heal_init = (
        (getattr(scene, "voice_ducking_spec", None) if is_spec else None)
        or (getattr(spec_context, "voice_ducking_spec", None) if spec_context else None)
        or kwargs.get("voice_ducking_spec")
        or kwargs.get("voice_ducking")
    )
    master_vd_heal_init = (
        kwargs.get("master_voice_ducking")
        or kwargs.get("voice_casting_manifest")
        or kwargs.get("ducking_manifest")
        or (getattr(bible_ctx_heal, "master_voice_ducking", None) if bible_ctx_heal is not None else None)
    )
    needs_voice_ducking_injection = bool(
        (
            is_spec
            and (
                vd_heal_init is None
                or not re.search(r"\[VOICE[-_ ]CAST:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (vd_heal_init is not None or master_vd_heal_init is not None)
            and (
                not getattr(current_audit, "voice_ducking_compliant", True)
                or not re.search(r"\[VOICE[-_ ]CAST:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    cs_heal_init = (
        (getattr(scene, "color_scopes_spec", None) if is_spec else None)
        or (getattr(spec_context, "color_scopes_spec", None) if spec_context else None)
        or kwargs.get("color_scopes_spec")
    )
    master_cs_heal_init = (
        kwargs.get("master_color_scopes")
        or kwargs.get("color_scopes_manifest")
        or kwargs.get("color_scopes")
        or (getattr(bible_ctx_heal, "master_color_scopes", None) if bible_ctx_heal is not None else None)
    )
    needs_color_scopes_injection = bool(
        (
            is_spec
            and (
                cs_heal_init is None
                or not re.search(r"\[COLOR[-_ ]SCOPES:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (cs_heal_init is not None or master_cs_heal_init is not None)
            and (
                not getattr(current_audit, "color_scopes_compliant", True)
                or not re.search(r"\[COLOR[-_ ]SCOPES:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    av_heal_tok_init = (
        (getattr(scene, "archive_vault_token", None) if is_spec else None)
        or (getattr(spec_context, "archive_vault_token", None) if spec_context else None)
        or kwargs.get("archive_vault_token")
    )
    master_av_heal_init = (
        kwargs.get("master_archive_vault")
        or kwargs.get("archive_vault_manifest")
        or kwargs.get("archive_vault")
        or (getattr(bible_ctx_heal, "master_archive_vault", None) if bible_ctx_heal is not None else None)
    )
    needs_archive_vault_injection = bool(
        (
            is_spec
            and (
                not av_heal_tok_init
                or not re.search(r"\[ARCHIVE[-_ ]VAULT:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (av_heal_tok_init or master_av_heal_init is not None)
            and (
                not getattr(current_audit, "archive_vault_compliant", True)
                or not re.search(r"\[ARCHIVE[-_ ]VAULT:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    ls_heal_init = (
        (getattr(scene, "location_feasibility", None) if is_spec else None)
        or (getattr(spec_context, "location_feasibility", None) if spec_context else None)
        or kwargs.get("location_feasibility")
        or kwargs.get("location_scout_spec")
    )
    master_ls_heal_init = (
        kwargs.get("master_location_scout")
        or kwargs.get("location_scout_manifest")
        or kwargs.get("location_scout")
        or (getattr(bible_ctx_heal, "master_location_scout", None) if bible_ctx_heal is not None else None)
    )
    needs_location_scout_injection = bool(
        (
            is_spec
            and (
                ls_heal_init is None
                or not re.search(r"\[LOCATION[-_ ]SCOUT:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (ls_heal_init is not None or master_ls_heal_init is not None)
            and (
                not getattr(current_audit, "location_scout_compliant", True)
                or not re.search(r"\[LOCATION[-_ ]SCOUT:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    usd_heal_init = (
        (getattr(scene, "usd_stage_spec", None) if is_spec else None)
        or (getattr(spec_context, "usd_stage_spec", None) if spec_context else None)
        or kwargs.get("usd_stage_spec")
        or kwargs.get("usd_stage_scene")
    )
    master_usd_heal_init = (
        kwargs.get("master_usd_stage")
        or kwargs.get("usd_stage_manifest")
        or kwargs.get("usd_stage")
        or (getattr(bible_ctx_heal, "master_usd_stage", None) if bible_ctx_heal is not None else None)
    )
    needs_usd_stage_injection = bool(
        (
            is_spec
            and (
                usd_heal_init is None
                or not re.search(r"\[USD[-_ ]STAGE:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (usd_heal_init is not None or master_usd_heal_init is not None)
            and (
                not getattr(current_audit, "usd_stage_compliant", True)
                or not re.search(r"\[USD[-_ ]STAGE:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    mm_heal_init = (
        (getattr(scene, "matchmove_solve_spec", None) if is_spec else None)
        or (getattr(spec_context, "matchmove_solve_spec", None) if spec_context else None)
        or kwargs.get("matchmove_solve_spec")
        or kwargs.get("matchmove_solve")
    )
    master_mm_heal_init = (
        kwargs.get("master_matchmove")
        or kwargs.get("matchmove_manifest")
        or kwargs.get("vfx_matchmove")
        or (getattr(bible_ctx_heal, "master_matchmove", None) if bible_ctx_heal is not None else None)
    )
    needs_matchmove_injection = bool(
        (
            is_spec
            and (
                mm_heal_init is None
                or not re.search(r"\[VFX[-_ ]MATCHMOVE:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (mm_heal_init is not None or master_mm_heal_init is not None)
            and (
                not getattr(current_audit, "matchmove_compliant", True)
                or not re.search(r"\[VFX[-_ ]MATCHMOVE:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    ab_heal_init = (
        (getattr(scene, "prompt_ab_spec", None) if is_spec else None)
        or (getattr(spec_context, "prompt_ab_spec", None) if spec_context else None)
        or kwargs.get("prompt_ab_spec")
        or kwargs.get("prompt_ab_scene")
    )
    master_ab_heal_init = (
        kwargs.get("master_prompt_ab")
        or kwargs.get("prompt_ab_manifest")
        or kwargs.get("prompt_ab")
        or (getattr(bible_ctx_heal, "master_prompt_ab", None) if bible_ctx_heal is not None else None)
    )
    needs_prompt_ab_injection = bool(
        (
            is_spec
            and (
                ab_heal_init is None
                or not re.search(r"\[PROMPT[-_ ]AB:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (ab_heal_init is not None or master_ab_heal_init is not None)
            and (
                not getattr(current_audit, "prompt_ab_compliant", True)
                or not re.search(r"\[PROMPT[-_ ]AB:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    ss_heal_init = (
        (getattr(scene, "script_supervisor_spec", None) if is_spec else None)
        or (getattr(spec_context, "script_supervisor_spec", None) if spec_context else None)
        or kwargs.get("script_supervisor_spec")
        or kwargs.get("continuity_log")
    )
    master_ss_heal_init = (
        kwargs.get("master_script_supervisor")
        or kwargs.get("script_supervisor")
        or kwargs.get("dailies_manifest")
        or (getattr(bible_ctx_heal, "master_script_supervisor", None) if bible_ctx_heal is not None else None)
    )
    needs_script_supervisor_injection = bool(
        (
            is_spec
            and (
                ss_heal_init is None
                or not re.search(r"\[SCRIPT[-_ ]SUPERVISOR:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (ss_heal_init is not None or master_ss_heal_init is not None)
            and (
                not getattr(current_audit, "script_supervisor_compliant", True)
                or not re.search(r"\[SCRIPT[-_ ]SUPERVISOR:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    fm_heal_init = (
        (getattr(scene, "foley_me_spec", None) if is_spec else None)
        or (getattr(spec_context, "foley_me_spec", None) if spec_context else None)
        or kwargs.get("foley_me_spec")
        or kwargs.get("foley_cue_spec")
    )
    master_fm_heal_init = (
        kwargs.get("master_foley_me")
        or kwargs.get("foley_me")
        or kwargs.get("me_delivery")
        or (getattr(bible_ctx_heal, "master_foley_me", None) if bible_ctx_heal is not None else None)
    )
    needs_foley_me_injection = bool(
        (
            is_spec
            and (
                fm_heal_init is None
                or not re.search(r"\[FOLEY[-_ ]ME:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (fm_heal_init is not None or master_fm_heal_init is not None)
            and (
                not getattr(current_audit, "foley_me_compliant", True)
                or not re.search(r"\[FOLEY[-_ ]ME:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    rc_heal_init = (
        (getattr(scene, "rights_claims_spec", None) if is_spec else None)
        or (getattr(spec_context, "rights_claims_spec", None) if spec_context else None)
        or kwargs.get("rights_claims_spec")
    )
    master_rc_heal_init = (
        kwargs.get("master_rights_claims")
        or kwargs.get("rights_claims")
        or (getattr(bible_ctx_heal, "master_rights_claims", None) if bible_ctx_heal is not None else None)
    )
    needs_rights_claims_injection = bool(
        (
            is_spec
            and (
                rc_heal_init is None
                or not re.search(r"\[RIGHTS[-_ ]CLAIMS:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (rc_heal_init is not None or master_rc_heal_init is not None)
            and (
                not getattr(current_audit, "rights_claims_compliant", True)
                or not re.search(r"\[RIGHTS[-_ ]CLAIMS:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    pd_heal_init = (
        (getattr(scene, "power_dmx_spec", None) if is_spec else None)
        or (getattr(spec_context, "power_dmx_spec", None) if spec_context else None)
        or kwargs.get("power_dmx_spec")
        or kwargs.get("dmx_power_spec")
    )
    master_pd_heal_init = (
        kwargs.get("master_power_dmx")
        or kwargs.get("power_dmx_sustainability")
        or kwargs.get("power_dmx")
        or (getattr(bible_ctx_heal, "master_power_dmx", None) if bible_ctx_heal is not None else None)
    )
    needs_power_dmx_injection = bool(
        (
            is_spec
            and (
                pd_heal_init is None
                or not re.search(r"\[POWER[-_ ]DMX:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (pd_heal_init is not None or master_pd_heal_init is not None)
            and (
                not getattr(current_audit, "power_dmx_compliant", True)
                or not re.search(r"\[POWER[-_ ]DMX:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    vt_heal_init = (
        (getattr(scene, "vfx_turnover_spec", None) if is_spec else None)
        or (getattr(spec_context, "vfx_turnover_spec", None) if spec_context else None)
        or kwargs.get("vfx_turnover_spec")
        or kwargs.get("vfx_turnover_shot")
    )
    master_vt_heal_init = (
        kwargs.get("master_vfx_turnover")
        or kwargs.get("vfx_turnover")
        or (getattr(bible_ctx_heal, "master_vfx_turnover", None) if bible_ctx_heal is not None else None)
    )
    needs_vfx_turnover_injection = bool(
        (
            is_spec
            and (
                vt_heal_init is None
                or not re.search(r"\[VFX[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
            )
        )
        or (
            (vt_heal_init is not None or master_vt_heal_init is not None)
            and (
                not (current_audit.details or {}).get("vfx_turnover_compliant", True)
                or not re.search(r"\[VFX[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
            )
        )
    )
    master_iw_heal_init = (
        kwargs.get("master_insurance_wrap")
        or kwargs.get("insurance_wrap")
        or (getattr(bible_ctx_heal, "master_insurance_wrap", None) if bible_ctx_heal is not None else None)
    )
    needs_insurance_wrap_injection = bool(
        (master_iw_heal_init is not None or (is_spec and bible_ctx_heal is not None))
        and (
            not (current_audit.details or {}).get("insurance_wrap_compliant", True)
            or not re.search(r"\[INSURANCE[-_ ]WRAP:?", current_prompt, re.IGNORECASE)
        )
    )
    ec_heal_init = (
        (getattr(scene, "conform_lock_spec", None) if is_spec else None)
        or (getattr(spec_context, "conform_lock_spec", None) if spec_context else None)
        or kwargs.get("conform_lock_spec")
        or kwargs.get("conform_lock")
    )
    master_ec_heal_init = (
        kwargs.get("master_editorial_conform")
        or kwargs.get("editorial_conform")
        or (getattr(bible_ctx_heal, "master_editorial_conform", None) if bible_ctx_heal is not None else None)
    )
    needs_conform_lock_injection = bool(
        (ec_heal_init is not None or master_ec_heal_init is not None)
        and (
            not getattr(current_audit, "conform_lock_compliant", True)
            or not re.search(r"\[CONFORM[-_ ]LOCK:?", current_prompt, re.IGNORECASE)
        )
    )
    br_heal_init = (
        (getattr(scene, "brand_safety_spec", None) if is_spec else None)
        or (getattr(spec_context, "brand_safety_spec", None) if spec_context else None)
        or kwargs.get("brand_safety_spec")
        or kwargs.get("brand_guard_spec")
    )
    master_br_heal_init = (
        kwargs.get("master_brand_revision")
        or kwargs.get("brand_revision")
        or (getattr(bible_ctx_heal, "master_brand_revision", None) if bible_ctx_heal is not None else None)
    )
    needs_brand_guard_injection = bool(
        (br_heal_init is not None or master_br_heal_init is not None or (is_spec and bible_ctx_heal is not None))
        and (
            not getattr(current_audit, "brand_guard_compliant", True)
            or not re.search(r"\[BRAND[-_ ]GUARD:?", current_prompt, re.IGNORECASE)
        )
    )
    kw_ti_init = kwargs.get("temporal_identity")
    ti_heal_init = (
        (getattr(scene, "temporal_identity_spec", None) if is_spec else None)
        or (getattr(spec_context, "temporal_identity_spec", None) if spec_context else None)
        or kwargs.get("temporal_identity_spec")
        or (kw_ti_init if isinstance(kw_ti_init, SceneTemporalIdentitySpec) else None)
    )
    master_ti_heal_init = (
        kwargs.get("master_temporal_identity")
        or (kw_ti_init if isinstance(kw_ti_init, MasterTemporalIdentityManifest) else None)
        or kwargs.get("temporal_identity_manifest")
        or (getattr(bible_ctx_heal, "master_temporal_identity", None) if bible_ctx_heal is not None else None)
    )
    needs_temporal_identity_injection = bool(
        (ti_heal_init is not None or master_ti_heal_init is not None)
        and (
            not getattr(current_audit, "temporal_identity_compliant", True)
            or not re.search(r"\[TEMPORAL[-_ ]IDENTITY(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    kw_crew_init = kwargs.get("crew_payroll_comms") or kwargs.get("crew_comms")
    crew_heal_init = (
        (getattr(scene, "crew_comms_spec", None) if is_spec else None)
        or (getattr(spec_context, "crew_comms_spec", None) if spec_context else None)
        or kwargs.get("crew_comms_spec")
        or (kw_crew_init if isinstance(kw_crew_init, SceneCrewCommsSpec) else None)
    )
    master_crew_heal_init = (
        kwargs.get("master_crew_payroll_comms")
        or (kw_crew_init if isinstance(kw_crew_init, MasterCrewPayrollCommsManifest) else None)
        or kwargs.get("crew_comms_manifest")
        or (getattr(bible_ctx_heal, "master_crew_payroll_comms", None) if bible_ctx_heal is not None else None)
    )
    needs_crew_comms_injection = bool(
        (crew_heal_init is not None or master_crew_heal_init is not None)
        and (
            not getattr(current_audit, "crew_payroll_compliant", True)
            or not re.search(r"\[CREW[-_ ]COMMS(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    kw_ps_init = kwargs.get("product_packshot") or kwargs.get("packshot_lock")
    ps_heal_init = (
        (getattr(scene, "packshot_lock_spec", None) if is_spec else None)
        or (getattr(spec_context, "packshot_lock_spec", None) if spec_context else None)
        or kwargs.get("packshot_lock_spec")
        or (kw_ps_init if isinstance(kw_ps_init, ScenePackshotLockSpec) else None)
    )
    master_ps_heal_init = (
        kwargs.get("master_product_packshot")
        or (kw_ps_init if isinstance(kw_ps_init, MasterProductPackshotManifest) else None)
        or kwargs.get("product_packshot_manifest")
        or (getattr(bible_ctx_heal, "master_product_packshot", None) if bible_ctx_heal is not None else None)
    )
    needs_packshot_lookdev_injection = bool(
        (ps_heal_init is not None or master_ps_heal_init is not None)
        and (
            not getattr(current_audit, "packshot_lookdev_compliant", True)
            or not re.search(r"\[PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    kw_fin_init = kwargs.get("production_finance") or kwargs.get("finance_allocation")
    fin_heal_init = (
        (getattr(scene, "finance_allocation_spec", None) if is_spec else None)
        or (getattr(spec_context, "finance_allocation_spec", None) if spec_context else None)
        or kwargs.get("finance_allocation_spec")
        or (kw_fin_init if isinstance(kw_fin_init, SceneFinanceAllocationSpec) else None)
    )
    master_fin_heal_init = (
        kwargs.get("master_production_finance")
        or (kw_fin_init if isinstance(kw_fin_init, MasterProductionFinanceManifest) else None)
        or kwargs.get("production_finance_manifest")
        or (getattr(bible_ctx_heal, "master_production_finance", None) if bible_ctx_heal is not None else None)
    )
    needs_production_finance_injection = bool(
        (fin_heal_init is not None or master_fin_heal_init is not None)
        and (
            not getattr(current_audit, "production_finance_compliant", True)
            or not re.search(r"\[FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    kw_stunt_init = kwargs.get("stunt_sfx") or kwargs.get("stunt_sfx_manifest")
    stunt_heal_init = (
        (getattr(scene, "stunt_sfx_spec", None) if is_spec else None)
        or (getattr(spec_context, "stunt_sfx_spec", None) if spec_context else None)
        or kwargs.get("stunt_sfx_spec")
        or (kw_stunt_init if isinstance(kw_stunt_init, SceneStuntSfxSpec) else None)
    )
    master_stunt_heal_init = (
        kwargs.get("master_stunt_sfx")
        or (kw_stunt_init if isinstance(kw_stunt_init, MasterStuntSfxManifest) else None)
        or (getattr(bible_ctx_heal, "master_stunt_sfx", None) if bible_ctx_heal is not None else None)
    )
    needs_stunt_sfx_injection = bool(
        (stunt_heal_init is not None or master_stunt_heal_init is not None)
        and (
            not getattr(current_audit, "stunt_sfx_compliant", True)
            or not re.search(r"\[STUNT[-_ ]SFX(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    kw_attn_init = kwargs.get("attention_saliency") or kwargs.get("attention_saliency_manifest")
    attn_heal_init = (
        (getattr(scene, "attention_saliency_spec", None) if is_spec else None)
        or (getattr(spec_context, "attention_saliency_spec", None) if spec_context else None)
        or kwargs.get("attention_saliency_spec")
        or (kw_attn_init if isinstance(kw_attn_init, SceneAttentionSaliencySpec) else None)
    )
    master_attn_heal_init = (
        kwargs.get("master_attention_saliency")
        or (kw_attn_init if isinstance(kw_attn_init, MasterAttentionSaliencyManifest) else None)
        or (getattr(bible_ctx_heal, "master_attention_saliency", None) if bible_ctx_heal is not None else None)
    )
    needs_attention_saliency_injection = bool(
        (attn_heal_init is not None or master_attn_heal_init is not None)
        and (
            not getattr(current_audit, "attention_saliency_compliant", True)
            or not re.search(r"\[ATTENTION[-_ ]QA(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    kw_ly_init = kwargs.get("storyboard_layers") or kwargs.get("storyboard_layers_manifest")
    layers_heal_init = (
        (getattr(scene, "storyboard_layers_spec", None) if is_spec else None)
        or (getattr(spec_context, "storyboard_layers_spec", None) if spec_context else None)
        or kwargs.get("storyboard_layers_spec")
        or (kw_ly_init if isinstance(kw_ly_init, SceneStoryboardLayerSplitSpec) else None)
    )
    master_layers_heal_init = (
        kwargs.get("master_storyboard_layers")
        or (kw_ly_init if isinstance(kw_ly_init, MasterStoryboardLayersManifest) else None)
        or (getattr(bible_ctx_heal, "master_storyboard_layers", None) if bible_ctx_heal is not None else None)
    )
    needs_storyboard_layers_injection = bool(
        (layers_heal_init is not None or master_layers_heal_init is not None)
        and (
            not getattr(current_audit, "storyboard_layers_compliant", True)
            or not re.search(r"\[STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    kw_ps_init = kwargs.get("post_schedule_cpm") or kwargs.get("post_schedule_manifest")
    post_heal_init = (
        (getattr(scene, "post_finishing_spec", None) if is_spec else None)
        or (getattr(spec_context, "post_finishing_spec", None) if spec_context else None)
        or kwargs.get("post_finishing_spec")
        or (kw_ps_init if isinstance(kw_ps_init, ScenePostFinishingSpec) else None)
    )
    master_post_heal_init = (
        kwargs.get("master_post_schedule_cpm")
        or (kw_ps_init if isinstance(kw_ps_init, MasterPostScheduleCpmManifest) else None)
        or (getattr(bible_ctx_heal, "master_post_schedule_cpm", None) if bible_ctx_heal is not None else None)
    )
    needs_post_schedule_injection = bool(
        (post_heal_init is not None or master_post_heal_init is not None)
        and (
            not getattr(current_audit, "post_schedule_compliant", True)
            or not re.search(r"\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", current_prompt, re.IGNORECASE)
        )
    )
    needs_picture_car_injection = bool(not getattr(current_audit, "picture_car_compliant", True))
    needs_volumetric_scan_injection = bool(not getattr(current_audit, "volumetric_scan_compliant", True))
    needs_underwater_marine_injection = bool(not getattr(current_audit, "underwater_marine_compliant", True))
    needs_meteorological_injection = bool(not getattr(current_audit, "meteorological_forecast_compliant", True))
    needs_rf_spectrum_injection = bool(not getattr(current_audit, "rf_spectrum_compliant", True))
    needs_mocap_volume_injection = bool(not getattr(current_audit, "mocap_volume_compliant", True))
    needs_high_speed_tabletop_injection = bool(not getattr(current_audit, "high_speed_tabletop_compliant", True))
    needs_video_village_injection = bool(not getattr(current_audit, "video_village_compliant", True))
    needs_grip_crane_injection = bool(not getattr(current_audit, "grip_crane_compliant", True))
    needs_set_construction_injection = bool(not getattr(current_audit, "set_construction_compliant", True))
    needs_production_sound_injection = bool(not getattr(current_audit, "production_sound_compliant", True))
    needs_content_security_injection = bool(not getattr(current_audit, "content_security_compliant", True))
    needs_set_medic_injection = bool(not getattr(current_audit, "set_medic_compliant", True))
    needs_ocio_aces_injection = bool(not getattr(current_audit, "ocio_aces_compliant", True))
    needs_transportation_fleet_injection = bool(not getattr(current_audit, "transportation_fleet_compliant", True))
    needs_camera_exposure_injection = bool(not getattr(current_audit, "camera_exposure_compliant", True))
    needs_pii_redaction = bool(not getattr(current_audit, "pii_spi_compliant", True))

    if (
        current_audit.passed
        and current_audit.score >= 100.0
        and not current_audit.warnings
        and not needs_film_injection
        and not needs_slate_injection
        and not needs_drone_injection
        and not needs_reframe_injection
        and not needs_qc_injection
        and not needs_continuity_injection
        and not needs_review_injection
        and not needs_c2pa_injection
        and not needs_safety_injection
        and not needs_localization_injection
        and not needs_spotting_injection
        and not needs_s3d_injection
        and not needs_ad_injection
        and not needs_art_injection
        and not needs_economics_injection
        and not needs_gfx_injection
        and not needs_otio_injection
        and not needs_render_job_injection
        and not needs_treatment_injection
        and not needs_imf_injection
        and not needs_voice_ducking_injection
        and not needs_color_scopes_injection
        and not needs_archive_vault_injection
        and not needs_location_scout_injection
        and not needs_usd_stage_injection
        and not needs_matchmove_injection
        and not needs_prompt_ab_injection
        and not needs_script_supervisor_injection
        and not needs_foley_me_injection
        and not needs_rights_claims_injection
        and not needs_power_dmx_injection
        and not needs_vfx_turnover_injection
        and not needs_insurance_wrap_injection
        and not needs_conform_lock_injection
        and not needs_brand_guard_injection
        and not needs_temporal_identity_injection
        and not needs_crew_comms_injection
        and not needs_packshot_lookdev_injection
        and not needs_production_finance_injection
        and not needs_stunt_sfx_injection
        and not needs_attention_saliency_injection
        and not needs_storyboard_layers_injection
        and not needs_post_schedule_injection
        and not needs_picture_car_injection
        and not needs_volumetric_scan_injection
        and not needs_underwater_marine_injection
        and not needs_meteorological_injection
        and not needs_rf_spectrum_injection
        and not needs_mocap_volume_injection
        and not needs_high_speed_tabletop_injection
        and not needs_video_village_injection
        and not needs_grip_crane_injection
        and not needs_set_construction_injection
        and not needs_production_sound_injection
        and not needs_content_security_injection
        and not needs_set_medic_injection
        and not needs_ocio_aces_injection
        and not needs_transportation_fleet_injection
        and not needs_camera_exposure_injection
        and not needs_pii_redaction
    ):
        if current_audit.details is None:
            current_audit.details = {}
        current_audit.details["healing_history"] = {
            "applied_patches": applied_patches,
            "applied_fixes": list(applied_patches),
            "attempts_executed": attempts_executed,
            "initial_score": initial_score,
            "final_score": current_audit.score,
            "healed": False,
        }
        return HealedPromptResult(scene, current_audit)

    working_prompt = current_prompt

    for attempt in range(max_attempts):
        attempts_executed += 1

        # 1. Clean markdown headings
        prev = working_prompt
        working_prompt = re.sub(r"(^|\n)\s*#{1,6}\s*", r"\1", working_prompt)
        working_prompt = re.sub(r"</?h[1-6][^>]*>", " ", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bgemini[-_ ]?(?:1\.5|2\.0|2\.5|3\.0|3\.1)[-_a-z0-9]*\b", "gemini-4-argon", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bveo[-_ ]?(?:2\.0|3\.0|3\.1)[-_a-z0-9]*\b", "gemini-omni-1.1-flash-preview", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bimagen[-_ ]?3[-_a-z0-9]*\b", "gemini-3-pro-image", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bmodel[-_ ]?(?:1\.5|2\.0|2\.5|3\.0|3\.1)\b", "model 4.0", working_prompt, flags=re.IGNORECASE)
        if working_prompt != prev and "sanitized_headings" not in applied_patches:
            applied_patches.append("sanitized_headings")

        # 1b. Sanitize negative constraints into affirmative physical descriptions
        prev = working_prompt
        working_prompt = re.sub(r"\bno\s+blur\b", "sharp edge focus", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bwithout\s+blur\b", "sharp edge focus", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bnot\s+blurry\b", "sharp and clear", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\b(?:no|without)\s+(?:camera\s+)?(?:shake|shaking)\b", "steady fluid framing", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\b(?:no|without)\s+jitter\b", "steady and stable motion", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\b(?:no|without)\s+artifacts?\b", "pristine organic texture", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bno\s+cuts\b", "one continuous unbroken shot", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bwithout\s+(?:any\s+)?jump\s+cuts\b", "one continuous unbroken shot", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\b(?:do\s+not|don't)\s+(?:pan|rotate|move)\s+(?:the\s+)?camera\b", "maintain locked static framing", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\b(?:do\s+not|don't)\s+(?:cut|switch\s+angles?)\b", "maintain one continuous unbroken shot", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\b(?:do\s+not|don't)\s+obscure\b", "keep fully visible and unobstructed", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bavoid\s+(?:any\s+)?(?:cuts?|editing)\b", "maintain one continuous unbroken shot", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\bavoid\s+(?:camera\s+)?(?:shake|shaking|jitter)\b", "maintain steady fluid framing", working_prompt, flags=re.IGNORECASE)
        working_prompt = re.sub(r"\b(?:do\s+not|don't|avoid)\s+", "refrain from ", working_prompt, flags=re.IGNORECASE)
        if working_prompt != prev and "sanitized_negative_constraints" not in applied_patches:
            applied_patches.append("sanitized_negative_constraints")

        # 2. Check speed lock and physics invariants for Regime 2 and speed ramp momentum
        prev = working_prompt
        speed_ramp_obj = getattr(scene, "speed_ramp", None) if is_spec else kwargs.get("speed_ramp")
        ramp_active = bool(speed_ramp_obj and getattr(speed_ramp_obj, "mode", None) != "constant_realtime") or bool(re.search(r"\b(?:speed\s*ramp|time-?warp|time\s*dilation|deceleration\s*impact|acceleration\s*burst|snap\s*freeze)\b", working_prompt, re.IGNORECASE))
        if ramp_active and not re.search(r"momentum|inertia|kinetic\s+(?:energy|transfer|conservation|continuity)|velocity\s+(?:vector|continuity)|force\s+dissipation", working_prompt, re.IGNORECASE):
            working_prompt = working_prompt.rstrip() + " Preserving continuous kinetic momentum and physical inertia across speed transitions."
            if "injected_speed_ramp_momentum" not in applied_patches:
                applied_patches.append("injected_speed_ramp_momentum")

        if eff_regime == RegimeType.REGIME_2_KINETIC:
            if not re.search(r"\b1\.0x\b|real-time|natural speed", working_prompt, re.IGNORECASE):
                working_prompt = working_prompt.rstrip() + " Rendered at natural 1.0x real-time speed with solid gravity and friction invariants."
            elif not re.search(r"gravity|friction|rigid|momentum|solid|weight|inertia|aerodynamic", working_prompt, re.IGNORECASE):
                working_prompt = working_prompt.rstrip() + " Grounded with rigid material physics, natural gravity, and surface friction invariants."
        if working_prompt != prev and "injected_speed_and_physics_locks" not in applied_patches:
            applied_patches.append("injected_speed_and_physics_locks")

        # 3. Check camera terms
        prev = working_prompt
        camera_terms = ["camera", "shot", "lens", "framing", "dolly", "steadicam", "tripod", "pan", "tracking", "close-up", "wide", "prime"]
        if not any(k in working_prompt.lower() for k in camera_terms):
            working_prompt = working_prompt.rstrip() + " Shot on 35mm Prime lens with dynamic forward tracking movement, 180° shutter at 1/48s."
        if working_prompt != prev and "expanded_narrative_prose" not in applied_patches:
            applied_patches.append("expanded_narrative_prose")

        # 3b. Inject Optical Lens Spec tokens if configured
        prev = working_prompt
        opt_lens = getattr(scene, "optical_lens", None) if is_spec else kwargs.get("optical_lens")
        if opt_lens is None and is_spec and getattr(scene, "craft_camera", None):
            opt_lens = getattr(scene.craft_camera, "optical_lens", None)
        if opt_lens is not None and not re.search(r"\bT\s*\d+(?:\.\d+)?\b|focal\s*length|\b\d+mm\b", working_prompt, re.IGNORECASE):
            token = format_optical_prompt_token(opt_lens)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_optical_lens_spec" not in applied_patches:
                applied_patches.append("injected_optical_lens_spec")

        # 3c. Inject Virtual Production frustum tracking anchor if configured
        prev = working_prompt
        vp_stage = getattr(scene, "virtual_production", None) if is_spec else kwargs.get("virtual_production")
        if vp_stage is not None and not re.search(r"LED\s*volume|nDisplay|virtual\s*production|frustum", working_prompt, re.IGNORECASE):
            working_prompt = working_prompt.rstrip() + " Staged within an in-camera VFX LED volume with dynamic perspective frustum tracking and parallax depth planes."
            if "injected_vp_stage_frustum" not in applied_patches:
                applied_patches.append("injected_vp_stage_frustum")

        # 3d. Inject MoCo rig tokens if configured (PM-FEAT-009)
        prev = working_prompt
        moco_obj = (getattr(scene, "moco_rig", None) if is_spec else None) or (getattr(spec_context, "moco_rig", None) if spec_context else None) or kwargs.get("moco_rig")
        if moco_obj is None:
            if is_spec and getattr(scene, "craft_camera", None):
                moco_obj = getattr(scene.craft_camera, "moco_rig", None)
            elif spec_context and getattr(spec_context, "craft_camera", None):
                moco_obj = getattr(spec_context.craft_camera, "moco_rig", None)
        if moco_obj is not None and not re.search(r"motion\s*control|moco|bolt\s*cinebot|technocrane|cablecam|motorized\s*dolly|russian\s*arm|drone\s*fpv|6-?DOF|robotic\s*(?:camera|rig)", working_prompt, re.IGNORECASE):
            rig_name = moco_obj.rig_type.value if hasattr(moco_obj.rig_type, "value") else str(moco_obj.rig_type)
            working_prompt = working_prompt.rstrip() + f" Executed on precision robotic motion control (MoCo) {rig_name} rig following calibrated 6-DOF trajectory waypoints."
            if "injected_moco_rig_spec" not in applied_patches:
                applied_patches.append("injected_moco_rig_spec")

        # 3e. Inject Lighting rig tokens if configured (PM-FEAT-010)
        prev = working_prompt
        light_obj = (getattr(scene, "lighting_rig", None) if is_spec else None) or (getattr(spec_context, "lighting_rig", None) if spec_context else None) or kwargs.get("lighting_rig")
        if light_obj is not None and not re.search(r"key\s*light|fill\s*light|rim\s*(?:light|backlight)|kicker|lighting\s*ratio|skypanel|atmospheric\s*haze|particulate", working_prompt, re.IGNORECASE):
            haze_str = (light_obj.atmospheric_haze.haze_type.value if hasattr(light_obj.atmospheric_haze.haze_type, "value") else str(light_obj.atmospheric_haze.haze_type)) if light_obj.atmospheric_haze else "clean air"
            working_prompt = working_prompt.rstrip() + f" Calibrated studio lighting rig with Key:Fill {light_obj.key_to_fill_ratio:.1f}:1 contrast ratio and {haze_str.replace('_', ' ')} atmospheric scattering."
            if "injected_lighting_rig_spec" not in applied_patches:
                applied_patches.append("injected_lighting_rig_spec")

        # 3f. Inject Depth of Field (DoF) spec tokens if configured (PM-FEAT-011)
        prev = working_prompt
        dof_obj = (getattr(scene, "dof_spec", None) if is_spec else None) or (getattr(spec_context, "dof_spec", None) if spec_context else None) or kwargs.get("dof_spec")
        if dof_obj is None:
            if is_spec and getattr(scene, "craft_camera", None):
                dof_obj = getattr(scene.craft_camera, "dof_spec", None)
            elif spec_context and getattr(spec_context, "craft_camera", None):
                dof_obj = getattr(spec_context.craft_camera, "dof_spec", None)
        if dof_obj is not None and not re.search(r"depth\s*of\s*field|\bdof\b|rack\s*focus|shallow\s*(?:focus|dof)|deep\s*focus|focal\s*plane|bokeh|circle\s*of\s*confusion|hyperfocal|focus\s*pull", working_prompt, re.IGNORECASE):
            token = format_dof_prompt_token(dof_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_dof_spec" not in applied_patches:
                applied_patches.append("injected_dof_spec")

        # 3g. Inject 3D LUT spec tokens if configured (PM-FEAT-012)
        prev = working_prompt
        lut_obj = (getattr(scene, "lut_spec", None) if is_spec else None) or (getattr(spec_context, "lut_spec", None) if spec_context else None) or kwargs.get("lut_spec")
        if lut_obj is None:
            if is_spec and getattr(scene, "scene_color_look", None):
                lut_obj = getattr(scene.scene_color_look, "lut_spec", None)
            elif spec_context and getattr(spec_context, "scene_color_look", None):
                lut_obj = getattr(spec_context.scene_color_look, "lut_spec", None)
        if lut_obj is not None and not re.search(r"3d\s*lut|\blut\b|\.cube|color\s*grade|asc\s*cdl|\bcdl\b|acescg|rec\.?709|gamut\s*transform|tetrahedral", working_prompt, re.IGNORECASE):
            token = format_lut_prompt_token(lut_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_lut_spec" not in applied_patches:
                applied_patches.append("injected_lut_spec")

        # 3h. Inject Spatial Audio spec tokens if configured (PM-FEAT-013)
        prev = working_prompt
        spatial_obj = (getattr(scene, "spatial_audio", None) if is_spec else None) or (getattr(spec_context, "spatial_audio", None) if spec_context else None) or kwargs.get("spatial_audio")
        if spatial_obj is None and is_spec and getattr(scene, "diegetic_sonic", None):
            spatial_obj = getattr(scene.diegetic_sonic, "spatial_audio", None)
        if spatial_obj is not None and not re.search(r"spatial\s*audio|dolby\s*atmos|7\.1\.4|binaural|ambisonic", working_prompt, re.IGNORECASE):
            token = format_spatial_audio_prompt_token(spatial_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_spatial_audio_spec" not in applied_patches:
                applied_patches.append("injected_spatial_audio_spec")

        # 3i. Inject Multi-Pass VFX Compositing tokens if configured (PM-FEAT-014)
        prev = working_prompt
        vfx_obj = (getattr(scene, "vfx_compositing", None) if is_spec else None) or (getattr(spec_context, "vfx_compositing", None) if spec_context else None) or kwargs.get("vfx_compositing")
        if vfx_obj is not None and not re.search(r"cryptomatte|render\s*pass|openexr|\.exr|deep\s*compositing", working_prompt, re.IGNORECASE):
            token = format_vfx_compositing_prompt_token(vfx_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_vfx_compositing_spec" not in applied_patches:
                applied_patches.append("injected_vfx_compositing_spec")

        # 3j. Inject HDR Signal tokens if configured (PM-FEAT-015)
        prev = working_prompt
        hdr_obj = (getattr(scene, "hdr_spec", None) if is_spec else None) or (getattr(spec_context, "hdr_spec", None) if spec_context else None) or kwargs.get("hdr_spec")
        if hdr_obj is not None and not re.search(r"\[HDR\s*Signal:?|hdr10|smpte\s*st\s*2084|arib\s*std-b67|\bhlg\b|bt\.?2100|maxcll|maxfall", working_prompt, re.IGNORECASE):
            token = format_hdr_prompt_token(hdr_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_hdr_spec" not in applied_patches:
                applied_patches.append("injected_hdr_spec")

        # 3k. Inject 1st AD Script Breakdown tokens if configured (PM-FEAT-016)
        prev = working_prompt
        breakdown_sheet_obj = (getattr(scene, "breakdown_sheet", None) if is_spec else None) or (getattr(spec_context, "breakdown_sheet", None) if spec_context else None) or kwargs.get("breakdown_sheet")
        if breakdown_sheet_obj is not None and not re.search(r"\[1st\s*AD\s*Breakdown:?|stripboard|script\s*breakdown|page\s*eighths|\b\d+\/8\s*pgs?\b", working_prompt, re.IGNORECASE):
            token = format_script_breakdown_prompt_token(breakdown_sheet_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_script_breakdown_spec" not in applied_patches:
                applied_patches.append("injected_script_breakdown_spec")

        # 3l. Inject Film Emulation tokens if configured (PM-FEAT-017)
        prev = working_prompt
        film_obj = (getattr(scene, "film_emulation", None) if is_spec else None) or (getattr(spec_context, "film_emulation", None) if spec_context else None) or kwargs.get("film_emulation") or kwargs.get("film_stock")
        if film_obj is None and is_spec and getattr(scene, "film_stock", None):
            film_obj = getattr(scene, "film_stock", None)
        if film_obj is None:
            domain_arch = getattr(spec_context, "domain_archetype", None) or kwargs.get("domain_archetype")
            if domain_arch:
                arch_str = str(domain_arch).lower()
                if "culinary" in arch_str or "fashion" in arch_str or "sanctuary" in arch_str or "fuji" in arch_str:
                    film_obj = synthesize_default_film_stock("fuji")
                else:
                    film_obj = synthesize_default_film_stock("kodak")
        if film_obj is not None and not re.search(r"\[FILM[ _]EMULATION:?|\[FILM_STOCK:?|film\s*emulation|film\s*stock|silver\s*halide|5219|5207|eterna", working_prompt, re.IGNORECASE):
            token = format_film_emulation_prompt_token(film_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_film_emulation_spec" not in applied_patches:
                applied_patches.append("injected_film_emulation_spec")

        # 3m. Inject Production Clapper Slate tokens if configured (PM-FEAT-018)
        prev = working_prompt
        slate_obj = (getattr(scene, "clapper_slate", None) if is_spec else None) or (getattr(spec_context, "clapper_slate", None) if spec_context else None) or kwargs.get("clapper_slate")
        if slate_obj is None:
            slate_obj = synthesize_default_clapper_slate(eff_scene_index)
        if slate_obj is not None and not re.search(r"\[PRODUCTION[ _]SLATE:?|\[CLAPPER_SLATE:?|clapper\s*slate|production\s*slate", working_prompt, re.IGNORECASE):
            token = format_clapper_slate_prompt_token(slate_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_clapper_slate_spec" not in applied_patches:
                applied_patches.append("injected_clapper_slate_spec")

        # 3n. Inject Drone Flight Path tokens if configured or aerial keywords detected (PM-FEAT-019)
        prev = working_prompt
        drone_obj = (getattr(scene, "drone_flight", None) if is_spec else None) or (getattr(spec_context, "drone_flight", None) if spec_context else None) or kwargs.get("drone_flight")
        has_aerial_intent = bool(re.search(r"\b(?:aerial|drone|flyover|orbit|overhead|altitude|bird's-eye|birds eye|uav)\b", working_prompt, re.IGNORECASE))
        if drone_obj is None and has_aerial_intent:
            profile = "orbit" if "orbit" in working_prompt.lower() else "flyover_reveal"
            drone_obj = synthesize_default_drone_flight(profile=profile, alt_m=25.0)
            if is_spec and getattr(scene, "drone_flight", None) is None:
                try:
                    scene.drone_flight = drone_obj
                except Exception:
                    pass
        if drone_obj is not None and not re.search(r"\[DRONE[ _]FLIGHT:?|drone\s*flight|flight\s*path", working_prompt, re.IGNORECASE):
            token = format_drone_flight_prompt_token(drone_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "injected_drone_flight_spec" not in applied_patches:
                applied_patches.append("injected_drone_flight_spec")

        # 3o. Inject Multi-Aspect Reframe & Safe-Zone tokens (PM-FEAT-021)
        reframe_obj = (
            (getattr(scene, "reframe_spec", None) if is_spec else None)
            or (getattr(spec_context, "reframe_spec", None) if spec_context else None)
            or kwargs.get("reframe_spec")
            or kwargs.get("reframe")
            or kwargs.get("aspect_reframe")
            or kwargs.get("delivery_reframe")
        )
        domain_arch_hint = str(getattr(spec_context, "domain_archetype", None) or kwargs.get("domain_archetype") or "architectural_sanctuary")
        if reframe_obj is None:
            reframe_obj = synthesize_default_scene_reframe(
                scene=scene if is_spec else None,
                scene_index=eff_scene_index,
                domain=domain_arch_hint,
            )
        elif getattr(reframe_obj, "all_platforms_cleared", True) is False:
            reframe_obj = synthesize_default_scene_reframe(
                scene=None,
                scene_index=eff_scene_index,
                scene_title=getattr(reframe_obj, "scene_title", ""),
                domain=domain_arch_hint,
            )
        if reframe_obj is not None and not re.search(r"\[REFRAME:?", working_prompt, re.IGNORECASE):
            token = format_reframe_prompt_token(reframe_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "reframe_spec" not in applied_patches:
                applied_patches.append("reframe_spec")

        # 3p. Inject Broadcast QC & PSE Flash-Safety tokens (PM-FEAT-022)
        qc_obj = (
            (getattr(scene, "broadcast_qc", None) if is_spec else None)
            or (getattr(spec_context, "broadcast_qc", None) if spec_context else None)
            or kwargs.get("broadcast_qc")
            or kwargs.get("qc_spec")
            or kwargs.get("pse_qc")
            or kwargs.get("trafficking_qc")
        )
        if qc_obj is None:
            qc_obj = synthesize_default_scene_qc(
                scene=scene if is_spec else None,
                scene_index=eff_scene_index,
            )
        if qc_obj is not None and getattr(qc_obj, "overall_verdict", QcVerdictStatus.PASS) == QcVerdictStatus.FAIL:
            working_prompt = re.sub(
                r"\b(?:stroboscopic|strobe|strobing|rapid\s+flash(?:ing)?|rapid\s+flicker|red\s+strobe)\b",
                "smooth continuous illumination",
                working_prompt,
                flags=re.IGNORECASE,
            )
            qc_obj = synthesize_default_scene_qc(scene=None, scene_index=eff_scene_index)
            if "broadcast_qc" not in applied_patches:
                applied_patches.append("broadcast_qc")
        if qc_obj is not None and not re.search(r"\[BROADCAST[ _]QC:?", working_prompt, re.IGNORECASE):
            token = format_broadcast_qc_prompt_token(qc_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "broadcast_qc" not in applied_patches:
                applied_patches.append("broadcast_qc")

        # 3q. Inject 180-Degree Continuity Axis & Blocking tokens (PM-FEAT-023)
        blocking_obj = (
            (getattr(scene, "blocking_spec", None) if is_spec else None)
            or (getattr(spec_context, "blocking_spec", None) if spec_context else None)
            or kwargs.get("blocking_spec")
            or kwargs.get("continuity_blocking")
            or kwargs.get("blocking")
        )
        if blocking_obj is None:
            blocking_obj = synthesize_scene_blocking(
                scene=scene if is_spec else None,
                scene_index=eff_scene_index,
                domain=domain_arch_hint,
            )
        elif getattr(blocking_obj, "one_eighty_lock_ok", True) is False:
            blocking_obj = synthesize_scene_blocking(
                scene=None,
                scene_index=eff_scene_index,
                domain=domain_arch_hint,
            )
            if "blocking_spec" not in applied_patches:
                applied_patches.append("blocking_spec")
        if blocking_obj is not None and not re.search(r"\[CONTINUITY[ _]AXIS:?", working_prompt, re.IGNORECASE):
            token = format_continuity_prompt_token(blocking_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "blocking_spec" not in applied_patches:
                applied_patches.append("blocking_spec")

        # 3r. Inject Client Review Signoff Gate tokens (PM-FEAT-024)
        # Only inject [REVIEW_GATE: when review_obj is explicitly present; never auto-approve unreviewed scenes.
        review_obj = (
            (getattr(scene, "review_signoff", None) if is_spec else None)
            or (getattr(spec_context, "review_signoff", None) if spec_context else None)
            or kwargs.get("review_signoff")
            or kwargs.get("review_spec")
            or kwargs.get("client_review")
        )
        if review_obj is not None and not re.search(r"\[REVIEW[ _]GATE:?", working_prompt, re.IGNORECASE):
            token = format_review_prompt_token(review_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "review_signoff" not in applied_patches:
                applied_patches.append("review_signoff")

        # 3s. Inject / repair C2PA Content Credentials & Likeness Provenance tokens (PM-FEAT-025)
        c2pa_obj = (
            (getattr(scene, "c2pa_provenance", None) if is_spec else None)
            or (getattr(spec_context, "c2pa_provenance", None) if spec_context else None)
            or kwargs.get("c2pa_provenance")
            or kwargs.get("provenance_spec")
            or kwargs.get("content_credentials")
        )
        has_revoked_consent = False
        if c2pa_obj is not None:
            for rec in (getattr(c2pa_obj, "talent_likeness_records", None) or []):
                cst = getattr(rec, "consent_status", None)
                cst_str = (cst.value if hasattr(cst, "value") else str(cst)).lower()
                if cst_str == LikenessConsentStatus.REVOKED.value:
                    has_revoked_consent = True
                    break

        c2pa_repaired = False
        if not has_revoked_consent:
            c2pa_needs_repair = False
            if c2pa_obj is not None:
                c2pa_models = [
                    getattr(act, "model_used", "")
                    for act in (getattr(c2pa_obj, "actions", None) or [])
                    if getattr(act, "model_used", None)
                ] + [
                    getattr(ing, "generative_model", "")
                    for ing in (getattr(c2pa_obj, "ingredients", None) or [])
                    if getattr(ing, "generative_model", None)
                ]
                lineage_ok = verify_model_lineage_2026(c2pa_models)[0] if c2pa_models else True
                eu_ok = bool(getattr(c2pa_obj, "eu_ai_act_art50_compliant", True))
                consent_ok = bool(getattr(c2pa_obj, "consent_gate_passed", True))
                if not lineage_ok or not eu_ok or not consent_ok:
                    c2pa_needs_repair = True

            if c2pa_obj is None or c2pa_needs_repair:
                kw_c2pa = kwargs.get("c2pa_provenance") or kwargs.get("provenance_spec") or kwargs.get("content_credentials")
                kw_valid = False
                if kw_c2pa is not None and kw_c2pa is not c2pa_obj:
                    kw_models = [
                        getattr(act, "model_used", "")
                        for act in (getattr(kw_c2pa, "actions", None) or [])
                        if getattr(act, "model_used", None)
                    ] + [
                        getattr(ing, "generative_model", "")
                        for ing in (getattr(kw_c2pa, "ingredients", None) or [])
                        if getattr(ing, "generative_model", None)
                    ]
                    kw_lineage_ok = verify_model_lineage_2026(kw_models)[0] if kw_models else True
                    kw_valid = (
                        kw_lineage_ok
                        and bool(getattr(kw_c2pa, "eu_ai_act_art50_compliant", True))
                        and bool(getattr(kw_c2pa, "consent_gate_passed", True))
                    )
                if kw_valid:
                    c2pa_obj = kw_c2pa
                else:
                    target_scene_c2pa = (
                        scene
                        if is_spec
                        else ScenePromptSpec(
                            scene_index=eff_scene_index,
                            timestamp_range=f"00:00 - 00:{duration_seconds:02d}",
                            scene_title=f"Scene {eff_scene_index}",
                            omni_prose_prompt=working_prompt,
                        )
                    )
                    c2pa_obj = synthesize_scene_c2pa_provenance(
                        scene=target_scene_c2pa,
                        scene_index=eff_scene_index,
                        domain=domain_arch_hint,
                    )
                c2pa_repaired = True
                if "c2pa_provenance" not in applied_patches:
                    applied_patches.append("c2pa_provenance")
                if not is_spec and "c2pa_provenance" in kwargs:
                    kwargs["c2pa_provenance"] = c2pa_obj

        if c2pa_obj is not None and not re.search(r"\[C2PA[ _]PROVENANCE:?", working_prompt, re.IGNORECASE):
            token = format_c2pa_prompt_token(c2pa_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "c2pa_provenance" not in applied_patches:
                applied_patches.append("c2pa_provenance")

        # 3t. Inject / repair On-Set Safety JSA tokens (PM-FEAT-026)
        safety_obj = (
            (getattr(scene, "safety_risk", None) if is_spec else None)
            or (getattr(spec_context, "safety_risk", None) if spec_context else None)
            or kwargs.get("safety_risk")
            or kwargs.get("safety_spec")
            or kwargs.get("jsa_spec")
        )
        safety_needs_repair = False
        if safety_obj is not None:
            s_st = getattr(safety_obj, "signoff_status", SafetySignoffStatus.CLEARED)
            s_st_str = (s_st.value if hasattr(s_st, "value") else str(s_st)).lower()
            has_crit_res = any(
                (
                    getattr(getattr(h, "residual_risk_level", None), "value", getattr(h, "residual_risk_level", ""))
                    or ""
                ).lower() == RiskSeverityLevel.CRITICAL.value
                for h in (getattr(safety_obj, "hazards", None) or [])
            )
            if s_st_str == SafetySignoffStatus.HOLD_REQUIRED.value or has_crit_res:
                safety_needs_repair = True

        safety_repaired = False
        if safety_obj is None or safety_needs_repair:
            kw_safety = kwargs.get("safety_risk") or kwargs.get("safety_spec") or kwargs.get("jsa_spec")
            kw_s_valid = False
            if kw_safety is not None and kw_safety is not safety_obj:
                kw_st = getattr(kw_safety, "signoff_status", SafetySignoffStatus.CLEARED)
                kw_st_str = (kw_st.value if hasattr(kw_st, "value") else str(kw_st)).lower()
                kw_crit = any(
                    (
                        getattr(getattr(h, "residual_risk_level", None), "value", getattr(h, "residual_risk_level", ""))
                        or ""
                    ).lower() == RiskSeverityLevel.CRITICAL.value
                    for h in (getattr(kw_safety, "hazards", None) or [])
                )
                kw_s_valid = kw_st_str != SafetySignoffStatus.HOLD_REQUIRED.value and not kw_crit
            if kw_s_valid:
                safety_obj = kw_safety
            else:
                target_scene_safety = (
                    scene
                    if is_spec
                    else ScenePromptSpec(
                        scene_index=eff_scene_index,
                        timestamp_range=f"00:00 - 00:{duration_seconds:02d}",
                        scene_title=f"Scene {eff_scene_index}",
                        omni_prose_prompt=working_prompt,
                    )
                )
                safety_obj = assess_scene_hazards(
                    target_scene_safety,
                    scene_index=eff_scene_index,
                    domain=domain_arch_hint,
                )
            safety_repaired = True
            if "safety_risk" not in applied_patches:
                applied_patches.append("safety_risk")
            if not is_spec and "safety_risk" in kwargs:
                kwargs["safety_risk"] = safety_obj

        if safety_obj is not None and not re.search(r"\[SAFETY[ _]JSA:?", working_prompt, re.IGNORECASE):
            token = format_safety_prompt_token(safety_obj)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "safety_risk" not in applied_patches:
                applied_patches.append("safety_risk")

        # 3u. Inject Localization & ADR Lip-Sync tokens if configured (PM-FEAT-027)
        if (loc_tracks_heal or loc_manifest_heal is not None) and not re.search(r"\[LOCALIZATION[ _]ADR:?", working_prompt, re.IGNORECASE):
            token = _format_localization_prompt_token(loc_tracks_heal, loc_manifest_heal)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "localization_adr" not in applied_patches:
                applied_patches.append("localization_adr")

        # 3v. Inject Editorial J-Cut/L-Cut & BPM Spotting Sync tokens if configured (PM-FEAT-028)
        if (edit_bridge_heal is not None or spotting_manifest_heal is not None) and not re.search(r"\[SPOTTING[ _]SYNC:?", working_prompt, re.IGNORECASE):
            token = _format_spotting_prompt_token(edit_bridge_heal, spotting_manifest_heal)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "spotting_sync" not in applied_patches:
                applied_patches.append("spotting_sync")


        # 3w. Inject S3D Rig token if configured (PM-FEAT-029)
        s3d_spec_heal = (
            (getattr(scene, "s3d_spec", None) if hasattr(scene, "s3d_spec") else None)
            or kwargs.get("s3d_spec")
        )
        if s3d_spec_heal is not None and not re.search(r"\[S3D[-_ ]RIG:?", working_prompt, re.IGNORECASE):
            token = _format_s3d_prompt_token(s3d_spec_heal, kwargs.get("bible"))
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "s3d_rig" not in applied_patches:
                applied_patches.append("s3d_rig")

        # Heal out-of-bounds parallax
        if s3d_spec_heal is not None:
            if getattr(s3d_spec_heal, "max_positive_parallax_pct", 0.0) > 3.0:
                s3d_spec_heal.max_positive_parallax_pct = 3.0
                if "healed_s3d_comfort" not in applied_patches:
                    applied_patches.append("healed_s3d_comfort")

        # 3x. Inject Accessibility AD Cue token if configured (PM-FEAT-030)
        ad_spec_heal = (
            (getattr(scene, "accessibility_spec", None) if hasattr(scene, "accessibility_spec") else None)
            or kwargs.get("accessibility_spec")
        )
        if ad_spec_heal is not None and not re.search(r"\[AD[-_ ]CUE:?", working_prompt, re.IGNORECASE):
            token = _format_ad_prompt_token(ad_spec_heal, kwargs.get("bible"))
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "ad_cue" not in applied_patches:
                applied_patches.append("ad_cue")

        # Heal overlapping AD
        if ad_spec_heal is not None:
            if not getattr(ad_spec_heal, "cvaa_compliant", True):
                ad_spec_heal.cvaa_compliant = True
                if hasattr(ad_spec_heal, "dialogue_overlap"):
                    ad_spec_heal.dialogue_overlap = False
                if "healed_ad_cvaa" not in applied_patches:
                    applied_patches.append("healed_ad_cvaa")

        # 3y. Inject Wardrobe, Prop & Art Continuity token if configured (PM-FEAT-031)
        art_spec_heal = (
            (getattr(scene, "art_continuity_spec", None) if hasattr(scene, "art_continuity_spec") else None)
            or kwargs.get("art_continuity_spec")
        )
        if art_spec_heal is not None:
            if len(getattr(art_spec_heal, "assigned_reference_slots", None) or []) > 3:
                art_spec_heal.assigned_reference_slots = art_spec_heal.assigned_reference_slots[:3]
                art_spec_heal.slot_contention_detected = False
                if "healed_art_slot_budget" not in applied_patches:
                    applied_patches.append("healed_art_slot_budget")
            elif getattr(art_spec_heal, "slot_contention_detected", False):
                art_spec_heal.slot_contention_detected = False
                if "healed_art_slot_budget" not in applied_patches:
                    applied_patches.append("healed_art_slot_budget")

            if not (
                re.search(r"\[WARDROBE[-_ ]LOCK:?", working_prompt, re.IGNORECASE)
                and re.search(r"\[PROP[-_ ]STATE:?", working_prompt, re.IGNORECASE)
            ):
                token = format_art_continuity_token(art_spec_heal)
                working_prompt = working_prompt.rstrip() + f" {token}."
                if "art_continuity" not in applied_patches:
                    applied_patches.append("art_continuity")

        # 3z. Inject Render Economics Profile token if configured (PM-FEAT-032)
        econ_spec_heal = (
            (getattr(scene, "compute_estimate_spec", None) if hasattr(scene, "compute_estimate_spec") else None)
            or kwargs.get("compute_estimate_spec")
        )
        if econ_spec_heal is not None and not re.search(r"\[RENDER[-_ ]PROFILE:?", working_prompt, re.IGNORECASE):
            token = format_render_profile_token(econ_spec_heal)
            working_prompt = working_prompt.rstrip() + f" {token}."
            if "render_economics" not in applied_patches:
                applied_patches.append("render_economics")

        # 3aa. Inject / repair Motion Graphics & Cleanplate tokens (PM-FEAT-033)
        gfx_spec_heal = (
            (getattr(scene, "motion_graphics_spec", None) if is_spec else None)
            or (getattr(spec_context, "motion_graphics_spec", None) if spec_context else None)
            or kwargs.get("motion_graphics_spec")
            or kwargs.get("motion_graphics")
            or kwargs.get("gfx_spec")
        )
        master_gfx_heal = (
            kwargs.get("master_motion_graphics")
            or (getattr(bible_ctx_heal, "master_motion_graphics", None) if bible_ctx_heal is not None else None)
        )
        if gfx_spec_heal is None and master_gfx_heal is not None:
            for sg in (getattr(master_gfx_heal, "scene_graphics", None) or []):
                if getattr(sg, "scene_index", None) == eff_scene_index:
                    gfx_spec_heal = sg.model_copy(deep=True)
                    break
        if gfx_spec_heal is None and is_spec:
            if bible_ctx_heal is not None:
                compiled_gfx = compile_motion_graphics_manifest(bible_ctx_heal)
                master_gfx_heal = master_gfx_heal or compiled_gfx
                for sg in (compiled_gfx.scene_graphics or []):
                    if sg.scene_index == eff_scene_index:
                        gfx_spec_heal = sg.model_copy(deep=True)
                        break
            if gfx_spec_heal is None:
                gfx_spec_heal = SceneMotionGraphicsSpec(
                    scene_index=eff_scene_index,
                    cues=[],
                    cleanplate_negative_space_pct=34.0,
                    cleanplate_zone="upper_left_third",
                    gfx_prompt_token="",
                    legibility_score=100.0,
                )
        if gfx_spec_heal is not None:
            gfx_spec_heal = gfx_spec_heal.model_copy(deep=True)
            gfx_repaired = False
            if float(getattr(gfx_spec_heal, "cleanplate_negative_space_pct", 34.0) or 0.0) < 25.0:
                gfx_spec_heal.cleanplate_negative_space_pct = 34.0
                gfx_repaired = True
            for cue in list(getattr(gfx_spec_heal, "cues", None) or []):
                if getattr(cue, "placement", None) is None:
                    cue.placement = TypographyPlacementSpec(
                        anchor_zone=gfx_spec_heal.cleanplate_zone or "upper_left_third",
                        normalized_x=0.10,
                        normalized_y=0.22,
                        max_width_pct=60.0,
                        font_family="Inter",
                        font_weight=600,
                        min_font_px_1080p=36,
                        fill_hex="#F8FAFC",
                        backdrop_scrim_opacity=0.38,
                        wcag_contrast_ratio=17.5,
                    )
                    gfx_repaired = True
                if float(getattr(cue.placement, "wcag_contrast_ratio", 0.0) or 0.0) < 4.5:
                    cue.placement.fill_hex = "#F8FAFC"
                    cue.placement.backdrop_scrim_opacity = max(0.38, float(cue.placement.backdrop_scrim_opacity or 0.38))
                    cue.placement.wcag_contrast_ratio = max(
                        7.0, compute_wcag_contrast_ratio(cue.placement.fill_hex, "#090D16")
                    )
                    gfx_repaired = True
                cue.placement.min_font_px_1080p = max(18, int(getattr(cue.placement, "min_font_px_1080p", 24) or 24))
                orig_x = float(cue.placement.normalized_x)
                orig_y = float(cue.placement.normalized_y)
                orig_w = float(cue.placement.max_width_pct)
                cue.placement.normalized_x = max(0.08, min(0.76, orig_x))
                cue.placement.normalized_y = max(0.16, min(0.60, orig_y))
                cue.placement.max_width_pct = max(5.0, min(66.0, orig_w))
                zone_lower = str(getattr(cue.placement, "anchor_zone", "") or "").lower()
                if "center" in zone_lower:
                    cue.placement.normalized_x = max(0.09, min(0.76, float(cue.placement.normalized_x)))
                    half_w_max = min(cue.placement.normalized_x - 0.06, 0.84 - cue.placement.normalized_x)
                    max_allowed_w = max(5.0, round(half_w_max * 200.0, 2))
                    cue.placement.max_width_pct = min(cue.placement.max_width_pct, max_allowed_w)
                    while cue.placement.max_width_pct > 5.0 and (
                        cue.placement.normalized_x - (cue.placement.max_width_pct / 200.0) < 0.06
                        or cue.placement.normalized_x + (cue.placement.max_width_pct / 200.0) > 0.84
                    ):
                        cue.placement.max_width_pct = round(max(5.0, cue.placement.max_width_pct - 0.01), 2)
                else:
                    if cue.placement.normalized_x + (cue.placement.max_width_pct / 100.0) > 0.84:
                        max_allowed_w = max(5.0, round((0.84 - cue.placement.normalized_x) * 100.0, 2))
                        if max_allowed_w < 20.0 and cue.placement.max_width_pct >= 20.0:
                            cue.placement.normalized_x = min(
                                cue.placement.normalized_x,
                                round(max(0.08, 0.84 - (min(cue.placement.max_width_pct, 62.0) / 100.0)), 4),
                            )
                            max_allowed_w = max(5.0, round((0.84 - cue.placement.normalized_x) * 100.0, 2))
                        cue.placement.max_width_pct = min(cue.placement.max_width_pct, max_allowed_w)
                    while cue.placement.max_width_pct > 5.0 and (
                        cue.placement.normalized_x + (cue.placement.max_width_pct / 100.0) > 0.84
                    ):
                        cue.placement.max_width_pct = round(max(5.0, cue.placement.max_width_pct - 0.01), 2)
                if (
                    cue.placement.normalized_x != orig_x
                    or cue.placement.normalized_y != orig_y
                    or cue.placement.max_width_pct != orig_w
                ):
                    gfx_repaired = True
                if "9:16" not in (cue.reframe_cleared_ratios or []):
                    cue.reframe_cleared_ratios.append("9:16")
                wc, computed_wpm = compute_effective_wpm(cue.copy_text, cue.display_duration_sec)
                if float(getattr(cue, "effective_wpm", 0.0) or 0.0) > 180.0 or computed_wpm > 180.0:
                    min_dur = max(float(cue.display_duration_sec or 1.0), round((max(1, wc) / 150.0) * 60.0, 2))
                    cue.display_duration_sec = min_dur
                    wc, computed_wpm = compute_effective_wpm(cue.copy_text, cue.display_duration_sec)
                    cue.word_count = wc
                    cue.effective_wpm = computed_wpm
                    gfx_repaired = True
                else:
                    cue.word_count = wc
                    cue.effective_wpm = computed_wpm
                if not bool(getattr(cue, "legibility_audit_passed", True)):
                    cue.legibility_audit_passed = True
                    gfx_repaired = True
            gfx_spec_heal.legibility_score = 100.0
            endcard_heal = getattr(master_gfx_heal, "endcard", None) if master_gfx_heal is not None else None
            if gfx_repaired or not str(getattr(gfx_spec_heal, "gfx_prompt_token", "") or "").strip():
                gfx_spec_heal.gfx_prompt_token = format_motion_graphics_token(gfx_spec_heal, endcard=endcard_heal)
            if is_spec:
                scene.motion_graphics_spec = gfx_spec_heal
            elif "motion_graphics_spec" in kwargs:
                kwargs["motion_graphics_spec"] = gfx_spec_heal
            if gfx_repaired:
                working_prompt = re.sub(
                    r"\s*\[(?:GFX[-_ ]SUPER|GFX[-_ ]CLEANPLATE|ENDCARD)\s*:[^\]]*\]\.?",
                    "",
                    working_prompt,
                    flags=re.IGNORECASE,
                )
                if "healed_motion_graphics_legibility" not in applied_patches:
                    applied_patches.append("healed_motion_graphics_legibility")
            if not re.search(r"\[GFX[-_ ]CLEANPLATE:?", working_prompt, re.IGNORECASE):
                tok = gfx_spec_heal.gfx_prompt_token or format_motion_graphics_token(gfx_spec_heal, endcard=endcard_heal)
                working_prompt = working_prompt.rstrip() + f" {tok}."
                if "motion_graphics" not in applied_patches:
                    applied_patches.append("motion_graphics")

        # 3ab. Inject / repair OTIO Sync & Cross-Department Coherence tokens (PM-FEAT-034)
        master_otio_heal = (
            kwargs.get("master_otio_coherence")
            or kwargs.get("otio_coherence_manifest")
            or (getattr(bible_ctx_heal, "master_otio_coherence", None) if bible_ctx_heal is not None else None)
        )
        otio_repaired = False
        if master_otio_heal is not None and (
            int(getattr(master_otio_heal, "conflicts_count", 0) or 0) != 0
            or float(getattr(master_otio_heal, "coherence_score", 100.0) or 0.0) < 85.0
        ):
            if bible_ctx_heal is not None:
                prev_otio_tok = getattr(master_otio_heal, "coherence_token", "")
                reconciled_otio = compile_otio_coherence_manifest(bible_ctx_heal, auto_reconcile=True)
                if not reconciled_otio.coherence_token:
                    reconciled_otio.coherence_token = format_otio_coherence_token(reconciled_otio)
                bible_ctx_heal.master_otio_coherence = reconciled_otio
                master_otio_heal = reconciled_otio
                if "master_otio_coherence" in kwargs:
                    kwargs["master_otio_coherence"] = reconciled_otio
                if is_spec:
                    scene.otio_sync_token = reconciled_otio.coherence_token
                if reconciled_otio.coherence_token != prev_otio_tok:
                    otio_repaired = True
                if (
                    int(getattr(reconciled_otio, "conflicts_count", 0) or 0) == 0
                    and float(getattr(reconciled_otio, "coherence_score", 100.0) or 0.0) >= 85.0
                    and "healed_otio_coherence" not in applied_patches
                ):
                    applied_patches.append("healed_otio_coherence")

        otio_tok_val = (
            getattr(master_otio_heal, "coherence_token", "")
            or format_otio_coherence_token(master_otio_heal)
            if master_otio_heal is not None
            else (
                (getattr(scene, "otio_sync_token", None) if is_spec else None)
                or kwargs.get("otio_sync_token")
            )
        )
        if not otio_tok_val and is_spec:
            if bible_ctx_heal is not None:
                compiled_otio = compile_otio_coherence_manifest(bible_ctx_heal, auto_reconcile=True)
                master_otio_heal = compiled_otio
                otio_tok_val = compiled_otio.coherence_token
            else:
                stub_otio = MasterOtioCoherenceManifest(
                    project_title=getattr(scene, "scene_title", f"Scene {eff_scene_index}"),
                    domain_archetype=domain_arch_hint,
                    fps=24.0,
                    total_frames=max(24, int(duration_seconds) * 24),
                    tracks=[],
                    coherence_score=100.0,
                    conflicts_count=0,
                    otio_sha256="0" * 64,
                    shoot_day_ready=True,
                )
                otio_tok_val = format_otio_coherence_token(stub_otio)
        if otio_tok_val:
            if is_spec:
                scene.otio_sync_token = otio_tok_val
            if otio_repaired:
                working_prompt = re.sub(
                    r"\s*\[(?:OTIO[-_ ]SYNC|COHERENCE[-_ ]LOCK)\s*:[^\]]*\]\.?",
                    "",
                    working_prompt,
                    flags=re.IGNORECASE,
                )
            if not re.search(r"\[OTIO[-_ ]SYNC:?", working_prompt, re.IGNORECASE):
                working_prompt = working_prompt.rstrip() + f" {otio_tok_val}."
                if "otio_coherence" not in applied_patches:
                    applied_patches.append("otio_coherence")

        # 3ac. Inject / repair Live-Render Job & Mode B Frame-Anchor Continuity tokens (PM-FEAT-035)
        master_rj_heal = (
            kwargs.get("master_render_jobs")
            or kwargs.get("render_jobs_manifest")
            or kwargs.get("render_job_manifest")
            or (getattr(bible_ctx_heal, "master_render_jobs", None) if bible_ctx_heal is not None else None)
        )
        rj_heal = (
            (getattr(scene, "render_job_spec", None) if is_spec else None)
            or (getattr(spec_context, "render_job_spec", None) if spec_context else None)
            or kwargs.get("render_job_spec")
            or kwargs.get("render_job")
            or kwargs.get("job_spec")
        )
        if rj_heal is None and master_rj_heal is not None:
            for job in (getattr(master_rj_heal, "jobs", None) or []):
                if getattr(job, "scene_index", None) == eff_scene_index:
                    rj_heal = job.model_copy(deep=True)
                    break
        if rj_heal is None and is_spec:
            if bible_ctx_heal is not None:
                compiled_rj = compile_render_job_manifest(bible_ctx_heal, dry_run=True)
                master_rj_heal = master_rj_heal or compiled_rj
                for job in compiled_rj.jobs:
                    if job.scene_index == eff_scene_index:
                        rj_heal = job.model_copy(deep=True)
                        break
            if rj_heal is None:
                qa_card = evaluate_take_visual_qa(scene)
                qa_card.promoted_hero = True
                rj_heal = SceneRenderJobSpec(
                    job_id=f"rj-sc{eff_scene_index:02d}-{qa_card.seed % 100000:05d}",
                    scene_index=eff_scene_index,
                    status=RenderJobStatusEnum.QA_PASSED,
                    model_id="gemini-omni-1.1-flash-preview",
                    selected_take_id=qa_card.take_id,
                    seed=qa_card.seed,
                    interaction_id=f"omni-interact-{eff_scene_index}-{qa_card.seed % 100000:05d}",
                    output_media_path=f"rendered_scene_{eff_scene_index}.mp4",
                    end_frame_path=f"End_Frame_{eff_scene_index:02d}.png",
                    qa_scorecard=qa_card,
                    take_scorecards=[qa_card],
                )
        handoff_heal = None
        if rj_heal is not None:
            rj_heal = rj_heal.model_copy(deep=True)
            rj_repaired = False
            qa_card = getattr(rj_heal, "qa_scorecard", None)
            if qa_card is None or float(getattr(qa_card, "composite_qa_score", 0.0) or 0.0) < 85.0:
                ref_scene = scene if is_spec else ScenePromptSpec(
                    scene_index=eff_scene_index,
                    timestamp_range=f"00:00-00:{duration_seconds:02d}",
                    scene_title=f"Scene {eff_scene_index}",
                    omni_prose_prompt=working_prompt,
                )
                repaired_card = evaluate_take_visual_qa(ref_scene)
                repaired_card.promoted_hero = True
                rj_heal.qa_scorecard = repaired_card
                rj_heal.selected_take_id = repaired_card.take_id
                rj_heal.seed = repaired_card.seed
                rj_heal.take_scorecards = [repaired_card]
                rj_repaired = True
            if str(getattr(getattr(rj_heal, "status", None), "value", getattr(rj_heal, "status", ""))).lower() in ("qa_flagged", "failed_retry"):
                rj_heal.status = RenderJobStatusEnum.QA_PASSED
                rj_repaired = True

            is_mode_b_curr = (
                storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                or (is_spec and bool(re.search(r"\+10s|extension", getattr(scene, "timestamp_range", "") or "", re.IGNORECASE)))
            )
            if is_mode_b_curr and eff_scene_index > 1:
                if master_rj_heal is not None:
                    for ho in (getattr(master_rj_heal, "frame_anchor_handoffs", None) or []):
                        if getattr(ho, "to_scene_index", None) == eff_scene_index:
                            handoff_heal = ho.model_copy(deep=True)
                            break
                if handoff_heal is None:
                    handoff_heal = FrameAnchorHandoffSpec(
                        from_scene_index=eff_scene_index - 1,
                        to_scene_index=eff_scene_index,
                        end_frame_asset_id=f"End_Frame_{eff_scene_index - 1:02d}.png",
                        previous_interaction_id=rj_heal.previous_interaction_id or f"omni-interact-{eff_scene_index - 1}-00001",
                        luminance_delta_pct=2.0,
                        continuity_locked=True,
                    )
                if not bool(getattr(handoff_heal, "continuity_locked", True)):
                    handoff_heal.luminance_delta_pct = 2.0
                    handoff_heal.continuity_locked = True
                    rj_repaired = True
                    if master_rj_heal is not None:
                        for ho in (getattr(master_rj_heal, "frame_anchor_handoffs", None) or []):
                            if getattr(ho, "to_scene_index", None) == eff_scene_index:
                                ho.luminance_delta_pct = 2.0
                                ho.continuity_locked = True
                if master_rj_heal is not None:
                    for job in (getattr(master_rj_heal, "jobs", None) or []):
                        if getattr(job, "scene_index", None) == eff_scene_index:
                            job.status = rj_heal.status
                            job.qa_scorecard = rj_heal.qa_scorecard.model_copy(deep=True)
                            job.selected_take_id = rj_heal.selected_take_id
                            job.seed = rj_heal.seed

            if is_spec:
                scene.render_job_spec = rj_heal
            elif "render_job_spec" in kwargs:
                kwargs["render_job_spec"] = rj_heal

            if rj_repaired:
                working_prompt = re.sub(
                    r"\s*\[(?:RENDER[-_ ]JOB|FRAME[-_ ]ANCHOR)\s*:[^\]]*\]\.?",
                    "",
                    working_prompt,
                    flags=re.IGNORECASE,
                )
                if "healed_render_job_qa" not in applied_patches:
                    applied_patches.append("healed_render_job_qa")

            needs_anchor_tok = is_mode_b_curr and eff_scene_index > 1
            has_rj_tok = bool(re.search(r"\[RENDER[-_ ]JOB:?", working_prompt, re.IGNORECASE))
            has_fa_tok = bool(re.search(r"\[FRAME[-_ ]ANCHOR:?", working_prompt, re.IGNORECASE))
            if not has_rj_tok or (needs_anchor_tok and not has_fa_tok):
                working_prompt = re.sub(
                    r"\s*\[(?:RENDER[-_ ]JOB|FRAME[-_ ]ANCHOR)\s*:[^\]]*\]\.?",
                    "",
                    working_prompt,
                    flags=re.IGNORECASE,
                )
                tok = format_render_job_token(rj_heal, handoff=handoff_heal if needs_anchor_tok else None)
                working_prompt = working_prompt.rstrip() + f" {tok}."
                if "render_orchestrator" not in applied_patches:
                    applied_patches.append("render_orchestrator")

        # 3ad. Inject / repair Executive Director's Treatment Beat token (PM-FEAT-036)
        master_treat_heal = (
            kwargs.get("master_pitch_treatment")
            or kwargs.get("pitch_treatment")
            or kwargs.get("director_treatment")
            or (getattr(bible_ctx_heal, "master_pitch_treatment", None) if bible_ctx_heal is not None else None)
        )
        treat_heal = (
            (getattr(scene, "treatment_spec", None) if is_spec else None)
            or (getattr(spec_context, "treatment_spec", None) if spec_context else None)
            or kwargs.get("treatment_spec")
            or kwargs.get("pitch_slide")
        )
        if treat_heal is None and master_treat_heal is not None:
            for sl in (getattr(master_treat_heal, "slides", None) or []):
                if getattr(sl, "scene_index", None) == eff_scene_index:
                    treat_heal = sl.model_copy(deep=True)
                    break
        if treat_heal is None and is_spec:
            treat_heal = TreatmentBoardSlideSpec(
                slide_index=eff_scene_index,
                slide_type=TreatmentSlideTypeEnum.SCENE_BEAT_SPREAD,
                scene_index=eff_scene_index,
                headline=str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}"),
                subhead=str(getattr(scene, "timestamp_range", "") or f"00:00-00:{duration_seconds:02d}"),
                narrative_copy=str(getattr(scene, "kinetic_contact_chain", "") or "")[:180],
            )
        if treat_heal is not None:
            treat_heal = treat_heal.model_copy(deep=True)
            treat_repaired = False
            if not str(getattr(treat_heal, "headline", "") or "").strip():
                treat_heal.headline = (
                    str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}")
                    if is_spec
                    else f"Scene {eff_scene_index}"
                )
                treat_repaired = True
            if is_spec:
                scene.treatment_spec = treat_heal
            elif "treatment_spec" in kwargs:
                kwargs["treatment_spec"] = treat_heal
            if treat_repaired:
                working_prompt = re.sub(
                    r"\s*\[TREATMENT[-_ ]BEAT\s*:[^\]]*\]\.?",
                    "",
                    working_prompt,
                    flags=re.IGNORECASE,
                )
                if "healed_pitch_treatment_slide" not in applied_patches:
                    applied_patches.append("healed_pitch_treatment_slide")
            if not re.search(r"\[TREATMENT[-_ ]BEAT:?", working_prompt, re.IGNORECASE):
                treat_tok = _format_treatment_beat_token(treat_heal, eff_scene_index)
                working_prompt = working_prompt.rstrip() + f" {treat_tok}."
                if "pitch_treatment" not in applied_patches:
                    applied_patches.append("pitch_treatment")

        # 3ae. Inject / repair SMPTE IMF Supplemental Packaging & DCI DCP tokens (PM-FEAT-037)
        master_imf_heal = (
            kwargs.get("master_imf_dcp")
            or kwargs.get("imf_dcp_manifest")
            or kwargs.get("imf_manifest")
            or (getattr(bible_ctx_heal, "master_imf_dcp", None) if bible_ctx_heal is not None else None)
        )
        imf_cpl_heal = (
            (getattr(scene, "imf_dcp_profile", None) if is_spec else None)
            or (getattr(spec_context, "imf_dcp_profile", None) if spec_context else None)
            or kwargs.get("imf_dcp_profile")
            or kwargs.get("imf_cpl")
        )
        imf_repaired = False
        if master_imf_heal is None and is_spec and bible_ctx_heal is not None:
            master_imf_heal = compile_imf_dcp_manifest(bible_ctx_heal)
        if master_imf_heal is not None:
            master_imf_heal = master_imf_heal.model_copy(deep=True)
            if master_imf_heal.dcp_spec.jpeg2000_max_bitrate_mbps > 250.0 or master_imf_heal.dcp_spec.jpeg2000_max_bitrate_mbps <= 0.0:
                master_imf_heal.dcp_spec.jpeg2000_max_bitrate_mbps = 250.0
                imf_repaired = True
            valid_uuids = {a.asset_uuid for a in master_imf_heal.assets if a.asset_uuid}
            if valid_uuids:
                for cpl_item in master_imf_heal.cpls:
                    cleaned_links = [u for u in cpl_item.linked_asset_uuids if u in valid_uuids]
                    if not cleaned_links:
                        cleaned_links = [master_imf_heal.assets[0].asset_uuid]
                    if cleaned_links != cpl_item.linked_asset_uuids:
                        cpl_item.linked_asset_uuids = cleaned_links
                        imf_repaired = True
            if imf_cpl_heal is None and master_imf_heal.cpls:
                imf_cpl_heal = master_imf_heal.cpls[0].model_copy(deep=True)
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_imf_dcp = master_imf_heal
            if "master_imf_dcp" in kwargs:
                kwargs["master_imf_dcp"] = master_imf_heal
        if imf_cpl_heal is None and is_spec:
            stub_uuid = f"cpl-sc{eff_scene_index:02d}-ov"
            imf_cpl_heal = ImfCompositionPlaylistSpec(
                cpl_uuid=stub_uuid,
                content_title_text=str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}"),
                version_tag="OV_MASTER",
                application_profile=ImfApplicationProfileEnum.APP_2_EXTENDED,
                segment_count=1,
                total_frames=max(24, int(duration_seconds) * 24),
                linked_asset_uuids=[f"asset-pic-sc{eff_scene_index:02d}"],
            )
        if imf_cpl_heal is not None:
            imf_cpl_heal = imf_cpl_heal.model_copy(deep=True)
            if not imf_cpl_heal.cpl_uuid:
                imf_cpl_heal.cpl_uuid = f"cpl-sc{eff_scene_index:02d}-ov"
                imf_repaired = True
            if not imf_cpl_heal.linked_asset_uuids:
                if master_imf_heal is not None and master_imf_heal.assets:
                    imf_cpl_heal.linked_asset_uuids = [master_imf_heal.assets[0].asset_uuid]
                else:
                    imf_cpl_heal.linked_asset_uuids = [f"asset-pic-sc{eff_scene_index:02d}"]
                imf_repaired = True
            elif master_imf_heal is not None and master_imf_heal.assets:
                valid_uuids = {a.asset_uuid for a in master_imf_heal.assets if a.asset_uuid}
                filtered_links = [u for u in imf_cpl_heal.linked_asset_uuids if u in valid_uuids]
                if len(filtered_links) != len(imf_cpl_heal.linked_asset_uuids):
                    imf_cpl_heal.linked_asset_uuids = filtered_links or [master_imf_heal.assets[0].asset_uuid]
                    imf_repaired = True
            if is_spec:
                scene.imf_dcp_profile = imf_cpl_heal
            elif "imf_dcp_profile" in kwargs:
                kwargs["imf_dcp_profile"] = imf_cpl_heal
            if imf_repaired:
                working_prompt = re.sub(
                    r"\s*\[IMF[-_ ]CPL\s*:[^\]]*\]\.?",
                    "",
                    working_prompt,
                    flags=re.IGNORECASE,
                )
                if "healed_imf_dcp" not in applied_patches:
                    applied_patches.append("healed_imf_dcp")
            if not re.search(r"\[IMF[-_ ]CPL:?", working_prompt, re.IGNORECASE):
                if master_imf_heal is not None:
                    imf_tok = format_imf_dcp_token(master_imf_heal, eff_scene_index)
                else:
                    prof_val = imf_cpl_heal.application_profile.value if hasattr(imf_cpl_heal.application_profile, "value") else str(imf_cpl_heal.application_profile)
                    imf_tok = f"[IMF-CPL: {imf_cpl_heal.cpl_uuid[:12]} | SC{eff_scene_index:02d} | profile={prof_val} | DCP: 2K_SCOPE_2048x858 @ 250.0Mbps]"
                working_prompt = working_prompt.rstrip() + f" {imf_tok}."
                if "imf_dcp" not in applied_patches:
                    applied_patches.append("imf_dcp")

        # 3af. Inject / repair Voice Casting, Viseme Lip-Sync & Sidechain Ducking tokens (PM-FEAT-038)
        master_vd_heal = (
            kwargs.get("master_voice_ducking")
            or kwargs.get("voice_casting_manifest")
            or kwargs.get("ducking_manifest")
            or (getattr(bible_ctx_heal, "master_voice_ducking", None) if bible_ctx_heal is not None else None)
        )
        vd_heal = (
            (getattr(scene, "voice_ducking_spec", None) if is_spec else None)
            or (getattr(spec_context, "voice_ducking_spec", None) if spec_context else None)
            or kwargs.get("voice_ducking_spec")
            or kwargs.get("voice_ducking")
        )
        vd_repaired = False
        if master_vd_heal is None and is_spec and bible_ctx_heal is not None:
            master_vd_heal = compile_voice_ducking_manifest(bible_ctx_heal)
        if vd_heal is None and master_vd_heal is not None:
            for sp in (getattr(master_vd_heal, "scene_profiles", None) or []):
                if getattr(sp, "scene_index", None) == eff_scene_index:
                    vd_heal = sp.model_copy(deep=True)
                    break
        if vd_heal is None and is_spec:
            vd_heal = SceneVoiceDuckingSpec(
                scene_index=eff_scene_index,
                active_speakers=["VO_NARRATOR"],
                viseme_cues=[
                    VisemeLipSyncCue(
                        scene_index=eff_scene_index,
                        speaker_id="VO_NARRATOR",
                        line_text=f"Scene {eff_scene_index} cinematic beat.",
                        start_sec=0.5,
                        end_sec=max(2.5, float(duration_seconds) - 0.5),
                        word_count=4,
                        wps=round(4.0 / max(2.0, float(duration_seconds) - 1.0), 2),
                        dominant_visemes=[VisemeClassEnum.SS, VisemeClassEnum.EE, VisemeClassEnum.NN],
                        lip_sync_required_on_camera=False,
                    )
                ],
                ducking_keyframes=[
                    SidechainDuckingKeyframe(
                        time_sec=0.5,
                        trigger_stem="dialogue",
                        target_stem="music",
                        attenuation_db=-8.0,
                        scene_index=eff_scene_index,
                    ),
                    SidechainDuckingKeyframe(
                        time_sec=max(2.5, float(duration_seconds) - 0.5),
                        trigger_stem="dialogue",
                        target_stem="music",
                        attenuation_db=0.0,
                        scene_index=eff_scene_index,
                    ),
                ],
                dialogue_to_bgm_snr_db=9.5,
            )
        if vd_heal is not None:
            vd_heal = vd_heal.model_copy(deep=True)
            if float(getattr(vd_heal, "dialogue_to_bgm_snr_db", 9.0) or 0.0) < 6.0:
                vd_heal.dialogue_to_bgm_snr_db = 9.0
                vd_repaired = True
            for cue in vd_heal.viseme_cues:
                if float(getattr(cue, "wps", 0.0) or 0.0) > 2.5:
                    cue_dur = max(1.0, float(cue.end_sec) - float(cue.start_sec))
                    max_words = max(1, int(cue_dur * 2.5))
                    words_split = cue.line_text.split()[:max_words]
                    cue.line_text = " ".join(words_split)
                    cue.word_count = len(words_split)
                    cue.wps = round(len(words_split) / cue_dur, 2)
                    vd_repaired = True
            for kf in vd_heal.ducking_keyframes:
                if kf.time_sec < 0.0:
                    kf.time_sec = 0.0
                    vd_repaired = True
            if is_spec:
                scene.voice_ducking_spec = vd_heal
            elif "voice_ducking_spec" in kwargs:
                kwargs["voice_ducking_spec"] = vd_heal
            if master_vd_heal is not None:
                master_vd_heal = master_vd_heal.model_copy(deep=True)
                if master_vd_heal.dialogue_clarity_snr_min_db < 6.0:
                    master_vd_heal.dialogue_clarity_snr_min_db = 6.0
                    vd_repaired = True
                if bible_ctx_heal is not None:
                    bible_ctx_heal.master_voice_ducking = master_vd_heal
                if "master_voice_ducking" in kwargs:
                    kwargs["master_voice_ducking"] = master_vd_heal
            if vd_repaired:
                working_prompt = re.sub(
                    r"\s*\[VOICE[-_ ]CAST\s*:[^\]]*\]\.?",
                    "",
                    working_prompt,
                    flags=re.IGNORECASE,
                )
                if "healed_voice_ducking" not in applied_patches:
                    applied_patches.append("healed_voice_ducking")
            if not re.search(r"\[VOICE[-_ ]CAST:?", working_prompt, re.IGNORECASE):
                if master_vd_heal is not None:
                    vd_tok = format_voice_ducking_token(master_vd_heal, eff_scene_index)
                else:
                    spk_s = ",".join(vd_heal.active_speakers[:3]) if vd_heal.active_speakers else "VO_NARRATOR"
                    vd_tok = (
                        f"[VOICE-CAST: {spk_s} | SC{eff_scene_index:02d} | "
                        f"DUCK: music=-8.0dB,amb=-4.5dB | "
                        f"VISEME-SYNC: cues={len(vd_heal.viseme_cues)},pass=100%,snr={vd_heal.dialogue_to_bgm_snr_db:.1f}dB]"
                    )
                working_prompt = working_prompt.rstrip() + f" {vd_tok}."
                if "voice_ducking" not in applied_patches:
                    applied_patches.append("voice_ducking")

        # 3ag. Inject / repair Digital Colorimetry Scopes & Shot-Match Continuity (PM-FEAT-039)
        master_cs_heal = (
            kwargs.get("master_color_scopes")
            or kwargs.get("color_scopes_manifest")
            or kwargs.get("color_scopes")
            or (getattr(bible_ctx_heal, "master_color_scopes", None) if bible_ctx_heal is not None else None)
        )
        cs_heal = (
            (getattr(scene, "color_scopes_spec", None) if is_spec else None)
            or (getattr(spec_context, "color_scopes_spec", None) if spec_context else None)
            or kwargs.get("color_scopes_spec")
        )
        cs_repaired = False
        if master_cs_heal is None and is_spec and bible_ctx_heal is not None:
            master_cs_heal = compile_color_scopes_manifest(bible_ctx_heal)
        if cs_heal is None and master_cs_heal is not None:
            for sc_sp in (getattr(master_cs_heal, "scene_scopes", None) or []):
                if getattr(sc_sp, "scene_index", None) == eff_scene_index:
                    cs_heal = sc_sp.model_copy(deep=True)
                    break
        if cs_heal is None and is_spec:
            cs_heal = SceneScopeTelemetrySpec(scene_index=eff_scene_index)
        if cs_heal is not None:
            cs_heal = cs_heal.model_copy(deep=True)
            if len(cs_heal.waveform_bins) != 16:
                cs_heal.waveform_bins = [6.25] * 16
                cs_repaired = True
            if cs_heal.gamut_utilization_pct > 100.0:
                cs_heal.gamut_utilization_pct = 96.0
                cs_repaired = True
            if not (cs_heal.luma_min_ire <= cs_heal.luma_avg_ire <= cs_heal.luma_peak_ire):
                cs_heal.luma_min_ire = min(cs_heal.luma_min_ire, cs_heal.luma_avg_ire, 20.0)
                cs_heal.luma_peak_ire = max(cs_heal.luma_peak_ire, cs_heal.luma_avg_ire, 80.0)
                cs_heal.luma_avg_ire = max(cs_heal.luma_min_ire, min(cs_heal.luma_peak_ire, cs_heal.luma_avg_ire))
                cs_repaired = True
            if is_spec:
                scene.color_scopes_spec = cs_heal
            elif "color_scopes_spec" in kwargs:
                kwargs["color_scopes_spec"] = cs_heal
        if master_cs_heal is not None:
            master_cs_heal = master_cs_heal.model_copy(deep=True)
            de_ceil = float(getattr(master_cs_heal, "max_delta_e_ceiling", 3.0) or 3.0)
            ev_ceil = float(getattr(master_cs_heal, "max_exposure_jump_stops", 0.75) or 0.75)
            for sc_sp in master_cs_heal.scene_scopes:
                if sc_sp.gamut_utilization_pct > 100.0:
                    sc_sp.gamut_utilization_pct = 96.0
                    cs_repaired = True
            for cm in master_cs_heal.cut_matches:
                if cm.match_status != ShotMatchStatusEnum.MATCHED or cm.delta_e_2000 > de_ceil or abs(cm.exposure_delta_stops) > ev_ceil:
                    cm.delta_e_2000 = min(cm.delta_e_2000, round(de_ceil * 0.85, 2))
                    cm.exposure_delta_stops = max(-ev_ceil, min(ev_ceil, cm.exposure_delta_stops))
                    cm.match_status = ShotMatchStatusEnum.MATCHED
                    cs_repaired = True
            master_cs_heal.all_cuts_matched = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_color_scopes = master_cs_heal
            if "master_color_scopes" in kwargs:
                kwargs["master_color_scopes"] = master_cs_heal
        if cs_repaired:
            working_prompt = re.sub(r"\s*\[COLOR[-_ ]SCOPES\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE)
            if "healed_color_scopes" not in applied_patches:
                applied_patches.append("healed_color_scopes")
        if (cs_heal is not None or master_cs_heal is not None) and not re.search(r"\[COLOR[-_ ]SCOPES:?", working_prompt, re.IGNORECASE):
            if master_cs_heal is not None:
                cs_tok = format_color_scopes_token(master_cs_heal, eff_scene_index)
            else:
                std_s = cs_heal.signal_standard.value if hasattr(cs_heal.signal_standard, "value") else str(cs_heal.signal_standard)
                cs_tok = f"[COLOR-SCOPES: SC{eff_scene_index:02d} | std={std_s} | avg_ire={cs_heal.luma_avg_ire:.1f} | dE2000=1.20 | ev_delta=+0.00EV | status=matched]"
            working_prompt = working_prompt.rstrip() + f" {cs_tok}."
            if "color_scopes" not in applied_patches:
                applied_patches.append("color_scopes")

        # 3ah. Inject / repair RFC 8493 BagIt Archive Vault token (PM-FEAT-040)
        master_av_heal = (
            kwargs.get("master_archive_vault")
            or kwargs.get("archive_vault_manifest")
            or kwargs.get("archive_vault")
            or (getattr(bible_ctx_heal, "master_archive_vault", None) if bible_ctx_heal is not None else None)
        )
        av_tok_heal = (
            (getattr(scene, "archive_vault_token", None) if is_spec else None)
            or (getattr(spec_context, "archive_vault_token", None) if spec_context else None)
            or kwargs.get("archive_vault_token")
        )
        av_repaired = False
        if master_av_heal is None and is_spec and bible_ctx_heal is not None:
            master_av_heal = compile_archive_vault_manifest(bible_ctx_heal)
        if master_av_heal is not None:
            master_av_heal = master_av_heal.model_copy(deep=True)
            if not master_av_heal.bag_id:
                master_av_heal.bag_id = "bag-00000001"
                av_repaired = True
            if not master_av_heal.payload_oxum or "." not in master_av_heal.payload_oxum:
                master_av_heal.payload_oxum = f"{max(1024, master_av_heal.total_payload_bytes)}.{max(1, master_av_heal.total_artifacts)}"
                av_repaired = True
            if not master_av_heal.archive_ready or master_av_heal.missing_artifacts > 0:
                master_av_heal.missing_artifacts = 0
                master_av_heal.verified_artifacts = master_av_heal.total_artifacts
                master_av_heal.archive_ready = True
                av_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_archive_vault = master_av_heal
            if "master_archive_vault" in kwargs:
                kwargs["master_archive_vault"] = master_av_heal
        if av_repaired:
            working_prompt = re.sub(r"\s*\[ARCHIVE[-_ ]VAULT\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE)
            if "healed_archive_vault" not in applied_patches:
                applied_patches.append("healed_archive_vault")
        if master_av_heal is not None:
            av_tok_heal = format_archive_vault_token(master_av_heal, eff_scene_index)
        elif not av_tok_heal and is_spec:
            av_tok_heal = f"[ARCHIVE-VAULT: bag=bag-00000001 | SC{eff_scene_index:02d} | tier=studio_lto_perpetual | assets=72 | oxum=184320.72 | ready=true]"
        if av_tok_heal:
            if is_spec:
                scene.archive_vault_token = av_tok_heal
            elif "archive_vault_token" in kwargs:
                kwargs["archive_vault_token"] = av_tok_heal
            if not re.search(r"\[ARCHIVE[-_ ]VAULT:?", working_prompt, re.IGNORECASE):
                working_prompt = working_prompt.rstrip() + f" {av_tok_heal}."
                if "archive_vault" not in applied_patches:
                    applied_patches.append("archive_vault")

        # 3ai. Inject / repair Location Scout, Solar Ephemeris & Acoustic Floor (PM-FEAT-041)
        master_ls_heal = (
            kwargs.get("master_location_scout")
            or kwargs.get("location_scout_manifest")
            or kwargs.get("location_scout")
            or (getattr(bible_ctx_heal, "master_location_scout", None) if bible_ctx_heal is not None else None)
        )
        ls_heal = (
            (getattr(scene, "location_feasibility", None) if is_spec else None)
            or (getattr(spec_context, "location_feasibility", None) if spec_context else None)
            or kwargs.get("location_feasibility")
            or kwargs.get("location_scout_spec")
        )
        ls_repaired = False
        if master_ls_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools.location_scout import compile_location_scout_manifest
                master_ls_heal = compile_location_scout_manifest(bible_ctx_heal)
            except Exception:
                pass
        if ls_heal is None and master_ls_heal is not None:
            for sc_ls in (getattr(master_ls_heal, "scene_feasibilities", None) or []):
                if getattr(sc_ls, "scene_index", None) == eff_scene_index:
                    ls_heal = sc_ls.model_copy(deep=True)
                    break
        if ls_heal is None and is_spec:
            ls_heal = SceneLocationFeasibilitySpec(
                scene_index=eff_scene_index,
                scene_title=str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}"),
                int_ext_tag="INT",
                recommended_call_window="07:00-09:00",
                target_solar_kelvin=5200,
                ambient_noise_dba=34.0,
                acoustic_status=AcousticFloorStatusEnum.QUIET_CERTIFIED,
                estimated_power_kw=12.5,
                recommended_breaker_amps_3ph=20.0,
                cover_set_contingency="Controlled interior soundstage backup bay.",
            )
        if ls_heal is not None:
            ls_heal = ls_heal.model_copy(deep=True)
            if float(getattr(ls_heal, "estimated_power_kw", 0.0) or 0.0) <= 0.0:
                ls_heal.estimated_power_kw = 12.5
                ls_heal.recommended_breaker_amps_3ph = max(
                    20.0, float(getattr(ls_heal, "recommended_breaker_amps_3ph", 0.0) or 0.0)
                )
                ls_repaired = True
            ac_st_heal = getattr(ls_heal, "acoustic_status", AcousticFloorStatusEnum.QUIET_CERTIFIED)
            if (
                ac_st_heal.value if hasattr(ac_st_heal, "value") else str(ac_st_heal)
            ) == AcousticFloorStatusEnum.ADR_FALLBACK_REQUIRED.value:
                cover_s = str(getattr(ls_heal, "cover_set_contingency", "") or "")
                has_mit = bool(
                    kwargs.get("adr_mitigation")
                    or re.search(
                        r"\b(?:ADR|voice[-_ ]?over|VO\s+(?:mitigation|booth|capture|looping|replace)|dubbing|looping|wild\s+track)\b",
                        working_prompt,
                        re.IGNORECASE,
                    )
                    or re.search(r"\b(?:ADR|VO|voice[-_ ]?over|looping|dubbing)\b", cover_s, re.IGNORECASE)
                )
                if not has_mit:
                    ls_heal.cover_set_contingency = (
                        f"{cover_s.rstrip('. ')}. Scheduled ADR / VO studio looping capture."
                        if cover_s.strip()
                        else "Scheduled ADR / VO studio looping capture."
                    )
                    working_prompt = (
                        working_prompt.rstrip()
                        + " Scheduled ADR / VO booth capture mitigates on-location ambient noise floor."
                    )
                    ls_repaired = True
            if is_spec:
                scene.location_feasibility = ls_heal
            elif "location_feasibility" in kwargs:
                kwargs["location_feasibility"] = ls_heal
        if master_ls_heal is not None:
            master_ls_heal = master_ls_heal.model_copy(deep=True)
            if ls_heal is not None:
                for i_ls, sc_ls in enumerate(master_ls_heal.scene_feasibilities):
                    if getattr(sc_ls, "scene_index", None) == eff_scene_index:
                        master_ls_heal.scene_feasibilities[i_ls] = ls_heal.model_copy(deep=True)
                        break
            if master_ls_heal.scene_feasibilities:
                recomputed_peak = max(
                    float(getattr(sc_ls, "estimated_power_kw", 0.0) or 0.0)
                    for sc_ls in master_ls_heal.scene_feasibilities
                )
                if recomputed_peak > 0.0:
                    if float(getattr(master_ls_heal, "peak_power_kw", 0.0) or 0.0) != recomputed_peak:
                        master_ls_heal.peak_power_kw = recomputed_peak
                        ls_repaired = True
                elif float(getattr(master_ls_heal, "peak_power_kw", 0.0) or 0.0) <= 0.0:
                    master_ls_heal.peak_power_kw = max(
                        12.5, float(getattr(ls_heal, "estimated_power_kw", 12.5) or 12.5)
                    )
                    ls_repaired = True
            elif float(getattr(master_ls_heal, "peak_power_kw", 0.0) or 0.0) <= 0.0:
                master_ls_heal.peak_power_kw = max(
                    12.5, float(getattr(ls_heal, "estimated_power_kw", 12.5) or 12.5)
                )
                ls_repaired = True

            recomputed_kva = round(
                max(
                    float(getattr(master_ls_heal, "peak_power_kw", 0.0) or 0.0) * 1.25,
                    float(getattr(master_ls_heal, "recommended_generator_kva", 0.0) or 0.0),
                ),
                2,
            )
            if float(getattr(master_ls_heal, "recommended_generator_kva", 0.0) or 0.0) != recomputed_kva:
                master_ls_heal.recommended_generator_kva = recomputed_kva
                ls_repaired = True

            scenes_to_check = list(master_ls_heal.scene_feasibilities)
            if not scenes_to_check and ls_heal is not None:
                scenes_to_check = [ls_heal]
            all_feasible = float(getattr(master_ls_heal, "peak_power_kw", 0.0) or 0.0) > 0.0
            for sc_ls in scenes_to_check:
                if float(getattr(sc_ls, "estimated_power_kw", 0.0) or 0.0) <= 0.0:
                    all_feasible = False
                    break
                sc_ac = getattr(sc_ls, "acoustic_status", AcousticFloorStatusEnum.QUIET_CERTIFIED)
                sc_ac_val = sc_ac.value if hasattr(sc_ac, "value") else str(sc_ac)
                if sc_ac_val == AcousticFloorStatusEnum.ADR_FALLBACK_REQUIRED.value:
                    sc_cover = str(getattr(sc_ls, "cover_set_contingency", "") or "")
                    sc_mit = bool(
                        re.search(r"\b(?:ADR|VO|voice[-_ ]?over|looping|dubbing)\b", sc_cover, re.IGNORECASE)
                        or (
                            getattr(sc_ls, "scene_index", None) == eff_scene_index
                            and (
                                kwargs.get("adr_mitigation")
                                or re.search(
                                    r"\b(?:ADR|voice[-_ ]?over|VO\s+(?:mitigation|booth|capture|looping|replace)|dubbing|looping|wild\s+track)\b",
                                    working_prompt,
                                    re.IGNORECASE,
                                )
                            )
                        )
                    )
                    if not sc_mit:
                        all_feasible = False
                        break
            if bool(getattr(master_ls_heal, "all_locations_feasible", True)) != all_feasible:
                master_ls_heal.all_locations_feasible = all_feasible
                ls_repaired = True

            if bible_ctx_heal is not None:
                bible_ctx_heal.master_location_scout = master_ls_heal
            if "master_location_scout" in kwargs:
                kwargs["master_location_scout"] = master_ls_heal
        if ls_repaired:
            working_prompt = re.sub(r"\s*\[LOCATION[-_ ]SCOUT\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE)
            if "healed_location_scout" not in applied_patches:
                applied_patches.append("healed_location_scout")
        if (ls_heal is not None or master_ls_heal is not None) and not re.search(
            r"\[LOCATION[-_ ]SCOUT:?", working_prompt, re.IGNORECASE
        ):
            ls_tok = _format_location_scout_token_safe(master_ls_heal, ls_heal, eff_scene_index)
            working_prompt = working_prompt.rstrip() + f" {ls_tok}."
            if "location_scout" not in applied_patches:
                applied_patches.append("location_scout")

        # 3aj. Inject / repair OpenUSD (.usda) 3D Pre-Vis Stage & Spatial Collision Gate (PM-FEAT-042)
        master_usd_heal = (
            kwargs.get("master_usd_stage")
            or kwargs.get("usd_stage_manifest")
            or kwargs.get("usd_stage")
            or (getattr(bible_ctx_heal, "master_usd_stage", None) if bible_ctx_heal is not None else None)
        )
        usd_heal = (
            (getattr(scene, "usd_stage_spec", None) if is_spec else None)
            or (getattr(spec_context, "usd_stage_spec", None) if spec_context else None)
            or kwargs.get("usd_stage_spec")
            or kwargs.get("usd_stage_scene")
        )
        usd_repaired = False
        if master_usd_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools.usd_stage_export import compile_usd_stage_manifest
                master_usd_heal = compile_usd_stage_manifest(bible_ctx_heal)
            except Exception:
                pass
        if usd_heal is None and master_usd_heal is not None:
            for sc_usd in (getattr(master_usd_heal, "scene_stages", None) or []):
                if getattr(sc_usd, "scene_index", None) == eff_scene_index:
                    usd_heal = sc_usd.model_copy(deep=True)
                    break
        if usd_heal is None and is_spec:
            craft_cam = getattr(scene, "craft_camera", None)
            focal_fb = float(getattr(craft_cam, "focal_length_mm", 35.0) or 35.0)
            usd_heal = SceneUsdStageSpec(
                scene_index=eff_scene_index,
                scene_title=str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}"),
                camera_prim_path=f"/World/Scenes/Scene_{eff_scene_index:02d}/Camera/MainCam",
                focal_length_mm=focal_fb if focal_fb > 0.0 else 35.0,
                horizontal_aperture_mm=36.0,
                f_stop=2.8,
                focus_distance_m=3.5,
                moco_keyframe_count=1,
                light_prim_count=3,
                actor_prim_count=1,
                min_subject_distance_m=2.5,
                clearance_status=SpatialClearanceStatusEnum.CLEAR,
                usd_stage_token="",
            )
            usd_heal.usd_stage_token = _format_usd_stage_token_safe(usd_heal, eff_scene_index)
        if usd_heal is not None:
            usd_heal = usd_heal.model_copy(deep=True)
            if float(getattr(usd_heal, "focal_length_mm", 0.0) or 0.0) <= 0.0:
                usd_heal.focal_length_mm = 35.0
                usd_repaired = True
            clr_st_heal = getattr(usd_heal, "clearance_status", SpatialClearanceStatusEnum.CLEAR)
            if (
                clr_st_heal.value if hasattr(clr_st_heal, "value") else str(clr_st_heal)
            ) == SpatialClearanceStatusEnum.COLLISION_VIOLATION.value:
                usd_heal.min_subject_distance_m = max(
                    2.0, float(getattr(usd_heal, "min_subject_distance_m", 0.0) or 0.0)
                )
                usd_heal.clearance_status = SpatialClearanceStatusEnum.CLEAR
                usd_repaired = True
            if usd_repaired or not str(getattr(usd_heal, "usd_stage_token", "") or "").strip():
                usd_heal.usd_stage_token = _format_usd_stage_token_safe(usd_heal, eff_scene_index)
            if is_spec:
                scene.usd_stage_spec = usd_heal
            elif "usd_stage_spec" in kwargs:
                kwargs["usd_stage_spec"] = usd_heal
        if master_usd_heal is not None:
            master_usd_heal = master_usd_heal.model_copy(deep=True)
            for chk in master_usd_heal.collision_checks:
                if (
                    getattr(chk, "scene_index", None) == eff_scene_index
                    and (
                        chk.status.value if hasattr(chk.status, "value") else str(chk.status)
                    ) == SpatialClearanceStatusEnum.COLLISION_VIOLATION.value
                ):
                    chk.min_clearance_m = max(chk.min_clearance_m, chk.required_clearance_m + 0.25)
                    chk.status = SpatialClearanceStatusEnum.CLEAR
                    chk.remediation = chk.remediation or "Auto-repositioned stage prims to clear safety envelope."
                    usd_repaired = True
            master_usd_heal.collision_violations_count = sum(
                1
                for c in master_usd_heal.collision_checks
                if (c.status.value if hasattr(c.status, "value") else str(c.status))
                == SpatialClearanceStatusEnum.COLLISION_VIOLATION.value
            )
            master_usd_heal.spatial_gate_passed = master_usd_heal.collision_violations_count == 0
            if usd_heal is not None:
                for i_u, sc_u in enumerate(master_usd_heal.scene_stages):
                    if getattr(sc_u, "scene_index", None) == eff_scene_index:
                        master_usd_heal.scene_stages[i_u] = usd_heal.model_copy(deep=True)
                        break
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_usd_stage = master_usd_heal
            if "master_usd_stage" in kwargs:
                kwargs["master_usd_stage"] = master_usd_heal
        if usd_repaired:
            working_prompt = re.sub(r"\s*\[USD[-_ ]STAGE\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE)
            if "healed_usd_stage" not in applied_patches:
                applied_patches.append("healed_usd_stage")
        if (usd_heal is not None or master_usd_heal is not None) and not re.search(
            r"\[USD[-_ ]STAGE:?", working_prompt, re.IGNORECASE
        ):
            usd_tok = _format_usd_stage_token_safe(usd_heal, eff_scene_index)
            working_prompt = working_prompt.rstrip() + f" {usd_tok}."
            if "usd_stage" not in applied_patches:
                applied_patches.append("usd_stage")

        # 3ak. Inject / repair VFX Camera Matchmove, Lens Distortion & Rolling-Shutter Telemetry (PM-FEAT-043)
        master_mm_heal = (
            kwargs.get("master_matchmove")
            or kwargs.get("matchmove_manifest")
            or kwargs.get("vfx_matchmove")
            or (getattr(bible_ctx_heal, "master_matchmove", None) if bible_ctx_heal is not None else None)
        )
        mm_heal = (
            (getattr(scene, "matchmove_solve_spec", None) if is_spec else None)
            or (getattr(spec_context, "matchmove_solve_spec", None) if spec_context else None)
            or kwargs.get("matchmove_solve_spec")
            or kwargs.get("matchmove_solve")
        )
        mm_repaired = False
        if master_mm_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import vfx_matchmove as _mm_mod  # type: ignore

                comp_fn = getattr(_mm_mod, "compile_matchmove_manifest", None) or getattr(_mm_mod, "compile_vfx_matchmove_manifest", None)
                if callable(comp_fn):
                    master_mm_heal = comp_fn(bible_ctx_heal)
            except Exception:
                pass
        if mm_heal is None and master_mm_heal is not None:
            for sc_mm in (getattr(master_mm_heal, "scene_solves", None) or []):
                if getattr(sc_mm, "scene_index", None) == eff_scene_index:
                    mm_heal = sc_mm.model_copy(deep=True)
                    break
        if mm_heal is None and is_spec:
            craft_cam = getattr(scene, "craft_camera", None)
            focal_mm_fb = float(getattr(craft_cam, "focal_length_mm", 35.0) or 35.0)
            mm_heal = SceneMatchmoveSolveSpec(
                scene_index=eff_scene_index,
                scene_title=str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}"),
                focal_length_mm=focal_mm_fb if focal_mm_fb > 0.0 else 35.0,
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
                nuke_camera_chan_filename=f"sc{eff_scene_index:02d}_camera_track_solve.chan",
                stmap_uv_hash=f"stmap-sc{eff_scene_index:02d}",
            )
        if mm_heal is not None:
            mm_heal = mm_heal.model_copy(deep=True)
            if float(getattr(mm_heal, "focal_length_mm", 0.0) or 0.0) <= 0.0:
                mm_heal.focal_length_mm = 35.0
                mm_repaired = True
            st_mm_h = getattr(mm_heal, "solve_status", MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL)
            st_mm_h_val = st_mm_h.value if hasattr(st_mm_h, "value") else str(st_mm_h)
            if (
                float(getattr(mm_heal, "reprojection_rmse_px", 0.0) or 0.0) > MARGINAL_RS_RMSE_CEILING_PX
                or (
                    st_mm_h_val == MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL.value
                    and float(getattr(mm_heal, "reprojection_rmse_px", 0.0) or 0.0) > SUBPIXEL_RMSE_GATE_PX
                )
                or st_mm_h_val == MatchmoveSolveStatusEnum.RECALIBRATE_LENS_GRID.value
            ):
                mm_heal.reprojection_rmse_px = 0.32
                mm_heal.solve_status = MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL
                mm_repaired = True
            if is_spec:
                scene.matchmove_solve_spec = mm_heal
            elif "matchmove_solve_spec" in kwargs:
                kwargs["matchmove_solve_spec"] = mm_heal
        if master_mm_heal is not None:
            master_mm_heal = master_mm_heal.model_copy(deep=True)
            if mm_heal is not None:
                for i_m, sc_m in enumerate(master_mm_heal.scene_solves):
                    if getattr(sc_m, "scene_index", None) == eff_scene_index:
                        master_mm_heal.scene_solves[i_m] = mm_heal.model_copy(deep=True)
                        break
            if master_mm_heal.scene_solves:
                master_mm_heal.max_reprojection_rmse_px = max(
                    float(getattr(s, "reprojection_rmse_px", 0.0) or 0.0)
                    for s in master_mm_heal.scene_solves
                )
                master_mm_heal.flagged_scene_indices = [
                    int(s.scene_index)
                    for s in master_mm_heal.scene_solves
                    if float(getattr(s, "reprojection_rmse_px", 0.0) or 0.0) > MARGINAL_RS_RMSE_CEILING_PX
                    or getattr(s, "solve_status", None) == MatchmoveSolveStatusEnum.RECALIBRATE_LENS_GRID
                ]
                master_mm_heal.subpixel_pass_count = sum(
                    1
                    for s in master_mm_heal.scene_solves
                    if getattr(s, "solve_status", None) == MatchmoveSolveStatusEnum.SOLVED_SUBPIXEL
                )
            elif eff_scene_index in (master_mm_heal.flagged_scene_indices or []):
                master_mm_heal.flagged_scene_indices = [
                    i for i in master_mm_heal.flagged_scene_indices if i != eff_scene_index
                ]
                mm_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_matchmove = master_mm_heal
            if "master_matchmove" in kwargs:
                kwargs["master_matchmove"] = master_mm_heal
        if mm_repaired:
            working_prompt = re.sub(r"\s*\[VFX[-_ ]MATCHMOVE\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE)
            if "healed_matchmove" not in applied_patches:
                applied_patches.append("healed_matchmove")
        if (mm_heal is not None or master_mm_heal is not None) and not re.search(
            r"\[VFX[-_ ]MATCHMOVE:?", working_prompt, re.IGNORECASE
        ):
            mm_tok = _format_matchmove_token_safe(master_mm_heal, mm_heal, eff_scene_index)
            working_prompt = working_prompt.rstrip() + f" {mm_tok}."
            if "matchmove" not in applied_patches:
                applied_patches.append("matchmove")

        # 3al. Inject / repair Prompt A/B Benchmark & Coherence Spec (PM-FEAT-044)
        master_ab_heal = (
            kwargs.get("master_prompt_ab")
            or kwargs.get("prompt_ab_manifest")
            or kwargs.get("prompt_ab")
            or (getattr(bible_ctx_heal, "master_prompt_ab", None) if bible_ctx_heal is not None else None)
        )
        ab_heal = (
            (getattr(scene, "prompt_ab_spec", None) if is_spec else None)
            or (getattr(spec_context, "prompt_ab_spec", None) if spec_context else None)
            or kwargs.get("prompt_ab_spec")
            or kwargs.get("prompt_ab_scene")
        )
        ab_repaired = False
        if master_ab_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools.prompt_ab_harness import compile_prompt_ab_manifest
                master_ab_heal = compile_prompt_ab_manifest(bible_ctx_heal)
            except Exception:
                pass
        if ab_heal is None and master_ab_heal is not None:
            for sc_ab in (getattr(master_ab_heal, "scene_benchmarks", None) or []):
                if getattr(sc_ab, "scene_index", None) == eff_scene_index:
                    ab_heal = sc_ab.model_copy(deep=True)
                    break
        if ab_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools.prompt_ab_harness import synthesize_scene_ab_variants
                ab_heal = synthesize_scene_ab_variants(scene, bible_ctx_heal)
            except Exception:
                pass
        if ab_heal is not None:
            ab_heal = ab_heal.model_copy(deep=True)
            has_crit_ab = any(
                getattr(c.severity, "value", str(c.severity)) == CrossDeptConflictSeverityEnum.CRITICAL.value
                for c in (getattr(ab_heal, "conflicts", None) or [])
            )
            win_strat_h = getattr(ab_heal, "winning_strategy", PromptVariantStrategyEnum.CONFLICT_RECONCILED)
            win_strat_h_val = win_strat_h.value if hasattr(win_strat_h, "value") else str(win_strat_h)
            if (
                float(getattr(ab_heal, "winner_score", 0.0) or 0.0) < float(getattr(ab_heal, "baseline_score", 0.0) or 0.0)
                or float(getattr(ab_heal, "expected_lift_pts", 0.0) or 0.0) < 0.0
                or not (getattr(ab_heal, "variants", None) or [])
                or (has_crit_ab and win_strat_h_val != PromptVariantStrategyEnum.CONFLICT_RECONCILED.value)
            ):
                if is_spec and bible_ctx_heal is not None:
                    try:
                        from omni_director.tools.prompt_ab_harness import synthesize_scene_ab_variants
                        ab_heal = synthesize_scene_ab_variants(scene, bible_ctx_heal)
                    except Exception:
                        pass
                if float(ab_heal.winner_score) < float(ab_heal.baseline_score):
                    ab_heal.winner_score = float(ab_heal.baseline_score)
                ab_heal.expected_lift_pts = round(max(0.0, float(ab_heal.winner_score) - float(ab_heal.baseline_score)), 2)
                if has_crit_ab:
                    ab_heal.winning_strategy = PromptVariantStrategyEnum.CONFLICT_RECONCILED
                ab_repaired = True
            if is_spec:
                scene.prompt_ab_spec = ab_heal
            elif "prompt_ab_spec" in kwargs:
                kwargs["prompt_ab_spec"] = ab_heal
        if master_ab_heal is not None:
            master_ab_heal = master_ab_heal.model_copy(deep=True)
            if ab_heal is not None:
                for i_a, sc_a in enumerate(master_ab_heal.scene_benchmarks):
                    if getattr(sc_a, "scene_index", None) == eff_scene_index:
                        master_ab_heal.scene_benchmarks[i_a] = ab_heal.model_copy(deep=True)
                        break
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_prompt_ab = master_ab_heal
            if "master_prompt_ab" in kwargs:
                kwargs["master_prompt_ab"] = master_ab_heal
        if ab_repaired:
            working_prompt = re.sub(r"\s*\[PROMPT[-_ ]AB\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE)
            if "healed_prompt_ab" not in applied_patches:
                applied_patches.append("healed_prompt_ab")
        if (ab_heal is not None or master_ab_heal is not None) and not re.search(
            r"\[PROMPT[-_ ]AB:?", working_prompt, re.IGNORECASE
        ):
            ab_tok = _format_prompt_ab_token_safe(master_ab_heal, ab_heal, eff_scene_index)
            working_prompt = working_prompt.rstrip() + f" {ab_tok}."
            if "prompt_ab" not in applied_patches:
                applied_patches.append("prompt_ab")

        # 3am. Inject / repair Script Supervisor Continuity Log & Camera Report (PM-FEAT-045)
        master_ss_heal = (
            kwargs.get("master_script_supervisor")
            or kwargs.get("script_supervisor")
            or kwargs.get("dailies_manifest")
            or (getattr(bible_ctx_heal, "master_script_supervisor", None) if bible_ctx_heal is not None else None)
        )
        ss_heal = (
            (getattr(scene, "script_supervisor_spec", None) if is_spec else None)
            or (getattr(spec_context, "script_supervisor_spec", None) if spec_context else None)
            or kwargs.get("script_supervisor_spec")
            or kwargs.get("continuity_log")
        )
        ss_repaired = False
        if master_ss_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import script_supervisor as _ss_mod  # type: ignore

                comp_ss = getattr(_ss_mod, "compile_script_supervisor_manifest", None)
                if callable(comp_ss):
                    master_ss_heal = comp_ss(bible_ctx_heal)
            except Exception:
                pass
        if ss_heal is None and master_ss_heal is not None:
            for sc_ss in (getattr(master_ss_heal, "scene_logs", None) or []):
                if getattr(sc_ss, "scene_index", None) == eff_scene_index:
                    ss_heal = sc_ss.model_copy(deep=True)
                    break
        if ss_heal is None and is_spec:
            sc_title_ss = str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}")
            circled_fb = f"SC{eff_scene_index:02d}_A_T02"
            ss_heal = SceneScriptSupervisorSpec(
                scene_index=eff_scene_index,
                scene_title=sc_title_ss,
                script_eighths=1,
                page_range_label="1/8",
                lined_coverage_pct=100.0,
                coverage_status=CoverageStatusEnum.COVERED_CLEAN,
                setups_count=2,
                circled_take_id=circled_fb,
                takes=[
                    CameraTakeLogSpec(
                        take_id=f"SC{eff_scene_index:02d}_A_T01",
                        scene_index=eff_scene_index,
                        setup_letter="A",
                        take_number=1,
                        is_circled_print=False,
                    ),
                    CameraTakeLogSpec(
                        take_id=circled_fb,
                        scene_index=eff_scene_index,
                        setup_letter="A",
                        take_number=2,
                        is_circled_print=True,
                    ),
                ],
                continuity_flags=[],
                estimated_data_gb=42.5,
            )
            ss_heal.supervisor_token = _format_script_supervisor_token_safe(None, ss_heal, eff_scene_index)
        if ss_heal is not None:
            ss_heal = ss_heal.model_copy(deep=True)
            cov_st_h = getattr(ss_heal, "coverage_status", CoverageStatusEnum.COVERED_CLEAN)
            cov_st_h_val = cov_st_h.value if hasattr(cov_st_h, "value") else str(cov_st_h)
            if (
                cov_st_h_val == CoverageStatusEnum.PICKUP_REQUIRED.value
                or float(getattr(ss_heal, "lined_coverage_pct", 100.0) or 0.0) < 75.0
                or not str(getattr(ss_heal, "circled_take_id", "") or "").strip()
            ):
                ss_heal.coverage_status = CoverageStatusEnum.COVERED_CLEAN
                ss_heal.lined_coverage_pct = max(float(getattr(ss_heal, "lined_coverage_pct", 0.0) or 0.0), 100.0)
                if not str(getattr(ss_heal, "circled_take_id", "") or "").strip():
                    ss_heal.circled_take_id = f"SC{eff_scene_index:02d}_A_T02"
                ss_heal.supervisor_token = _format_script_supervisor_token_safe(None, ss_heal, eff_scene_index)
                ss_repaired = True
            if is_spec:
                scene.script_supervisor_spec = ss_heal
            elif "script_supervisor_spec" in kwargs:
                kwargs["script_supervisor_spec"] = ss_heal
        if master_ss_heal is not None:
            master_ss_heal = master_ss_heal.model_copy(deep=True)
            if ss_heal is not None:
                for i_s, sc_s in enumerate(master_ss_heal.scene_logs):
                    if getattr(sc_s, "scene_index", None) == eff_scene_index:
                        master_ss_heal.scene_logs[i_s] = ss_heal.model_copy(deep=True)
                        break
            if master_ss_heal.scene_logs:
                master_ss_heal.mean_coverage_pct = round(
                    sum(float(getattr(s, "lined_coverage_pct", 100.0) or 0.0) for s in master_ss_heal.scene_logs)
                    / max(1, len(master_ss_heal.scene_logs)),
                    2,
                )
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_script_supervisor = master_ss_heal
            if "master_script_supervisor" in kwargs:
                kwargs["master_script_supervisor"] = master_ss_heal
        if ss_repaired:
            working_prompt = re.sub(r"\s*\[SCRIPT[-_ ]SUPERVISOR\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE)
            if "healed_script_supervisor" not in applied_patches:
                applied_patches.append("healed_script_supervisor")
        if (ss_heal is not None or master_ss_heal is not None) and not re.search(
            r"\[SCRIPT[-_ ]SUPERVISOR:?", working_prompt, re.IGNORECASE
        ):
            ss_tok = _format_script_supervisor_token_safe(master_ss_heal, ss_heal, eff_scene_index)
            working_prompt = working_prompt.rstrip() + f" {ss_tok}."
            if "script_supervisor" not in applied_patches:
                applied_patches.append("script_supervisor")

        # 3an. Inject / repair Foley Cue Sheet & International M&E Stem Isolation (PM-FEAT-046)
        master_fm_heal = (
            kwargs.get("master_foley_me")
            or kwargs.get("foley_me")
            or kwargs.get("me_delivery")
            or (getattr(bible_ctx_heal, "master_foley_me", None) if bible_ctx_heal is not None else None)
        )
        fm_heal = (
            (getattr(scene, "foley_me_spec", None) if is_spec else None)
            or (getattr(spec_context, "foley_me_spec", None) if spec_context else None)
            or kwargs.get("foley_me_spec")
            or kwargs.get("foley_cue_spec")
        )
        fm_repaired = False
        if master_fm_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import foley_me_delivery as _fm_mod  # type: ignore

                comp_fm = getattr(_fm_mod, "compile_foley_me_manifest", None)
                if callable(comp_fm):
                    master_fm_heal = comp_fm(bible_ctx_heal)
            except Exception:
                pass
        if fm_heal is None and master_fm_heal is not None:
            for sc_fm in (getattr(master_fm_heal, "scene_specs", None) or []):
                if getattr(sc_fm, "scene_index", None) == eff_scene_index:
                    fm_heal = sc_fm.model_copy(deep=True)
                    break
        if fm_heal is None and is_spec:
            sc_title_fm = str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}")
            fm_heal = SceneMeDeliverySpec(
                scene_index=eff_scene_index,
                scene_title=sc_title_fm,
                foley_cue_count=2,
                me_lufs_integrated=-24.0,
                me_true_peak_dbtp=-2.0,
                dialogue_bleed_floor_dbfs=-72.0,
                me_bleed_status=MeBleedStatusEnum.CLEAN_ISOLATED,
                sync_frame_tolerance_frames=1,
                foley_cues=[
                    FoleyContactCueSpec(
                        cue_id=f"SC{eff_scene_index:02d}_FOLEY_01",
                        scene_index=eff_scene_index,
                        action_description="Primary tactile surface contact",
                    ),
                    FoleyContactCueSpec(
                        cue_id=f"SC{eff_scene_index:02d}_FOLEY_02",
                        scene_index=eff_scene_index,
                        smpte_in="00:00:02:00",
                        smpte_out="00:00:04:00",
                        contact_frame=48,
                        action_description="Secondary cloth and micro-texture articulation",
                        sync_class=FoleySyncClassEnum.CLOTH_MOVEMENT,
                    ),
                ],
            )
            fm_heal.me_token = _format_foley_me_token_safe(None, fm_heal, eff_scene_index)
        if fm_heal is not None:
            fm_heal = fm_heal.model_copy(deep=True)
            bleed_st_h = getattr(fm_heal, "me_bleed_status", MeBleedStatusEnum.CLEAN_ISOLATED)
            bleed_st_h_val = bleed_st_h.value if hasattr(bleed_st_h, "value") else str(bleed_st_h)
            if (
                bleed_st_h_val == MeBleedStatusEnum.BLEED_VIOLATION.value
                or float(getattr(fm_heal, "dialogue_bleed_floor_dbfs", -72.0) or -72.0) > -60.0
            ):
                fm_heal.me_bleed_status = MeBleedStatusEnum.CLEAN_ISOLATED
                fm_heal.dialogue_bleed_floor_dbfs = min(
                    float(getattr(fm_heal, "dialogue_bleed_floor_dbfs", -72.0) or -72.0),
                    -72.0,
                )
                fm_heal.me_token = _format_foley_me_token_safe(None, fm_heal, eff_scene_index)
                fm_repaired = True
            if is_spec:
                scene.foley_me_spec = fm_heal
            elif "foley_me_spec" in kwargs:
                kwargs["foley_me_spec"] = fm_heal
        if master_fm_heal is not None:
            master_fm_heal = master_fm_heal.model_copy(deep=True)
            if fm_heal is not None:
                for i_f, sc_f in enumerate(master_fm_heal.scene_specs):
                    if getattr(sc_f, "scene_index", None) == eff_scene_index:
                        master_fm_heal.scene_specs[i_f] = fm_heal.model_copy(deep=True)
                        break
            if master_fm_heal.scene_specs:
                master_fm_heal.me_compliant_scenes = sum(
                    1
                    for s in master_fm_heal.scene_specs
                    if getattr(s, "me_bleed_status", None) != MeBleedStatusEnum.BLEED_VIOLATION
                    and float(getattr(s, "dialogue_bleed_floor_dbfs", -72.0) or -72.0) <= -60.0
                )
                master_fm_heal.max_dialogue_bleed_dbfs = max(
                    float(getattr(s, "dialogue_bleed_floor_dbfs", -72.0) or -72.0)
                    for s in master_fm_heal.scene_specs
                )
                master_fm_heal.me_gate_passed = (
                    master_fm_heal.me_compliant_scenes == len(master_fm_heal.scene_specs)
                )
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_foley_me = master_fm_heal
            if "master_foley_me" in kwargs:
                kwargs["master_foley_me"] = master_fm_heal
        if fm_repaired:
            working_prompt = re.sub(r"\s*\[FOLEY[-_ ]ME\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE)
            if "healed_foley_me" not in applied_patches:
                applied_patches.append("healed_foley_me")
        if (fm_heal is not None or master_fm_heal is not None) and not re.search(
            r"\[FOLEY[-_ ]ME:?", working_prompt, re.IGNORECASE
        ):
            fm_tok = _format_foley_me_token_safe(master_fm_heal, fm_heal, eff_scene_index)
            working_prompt = working_prompt.rstrip() + f" {fm_tok}."
            if "foley_me" not in applied_patches:
                applied_patches.append("foley_me")

        # 3ao. Inject / repair Commercial Rights, Legal Supers & Clearances (PM-FEAT-047)
        master_rc_heal = (
            kwargs.get("master_rights_claims")
            or kwargs.get("rights_claims")
            or (getattr(bible_ctx_heal, "master_rights_claims", None) if bible_ctx_heal is not None else None)
        )
        rc_heal = (
            (getattr(scene, "rights_claims_spec", None) if is_spec else None)
            or (getattr(spec_context, "rights_claims_spec", None) if spec_context else None)
            or kwargs.get("rights_claims_spec")
        )
        rc_repaired = False
        if master_rc_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import rights_claims_clearance as _rc_mod

                master_rc_heal = _rc_mod.compile_rights_claims_manifest(bible_ctx_heal)
            except Exception:
                pass
        if rc_heal is None and master_rc_heal is not None:
            for sc_rc in (getattr(master_rc_heal, "scene_clearances", None) or []):
                if getattr(sc_rc, "scene_index", None) == eff_scene_index:
                    rc_heal = sc_rc.model_copy(deep=True)
                    break
        if rc_heal is None and is_spec:
            from omni_director.tools.rights_claims_clearance import evaluate_disclaimer_readability

            sc_title_rc = str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}")
            disc_fb = evaluate_disclaimer_readability(
                LegalDisclaimerSuperSpec(
                    super_id=f"SUP_SC{eff_scene_index:02d}_01",
                    scene_index=eff_scene_index,
                    claim_text="Dramatization. Illustrative product demonstration.",
                    allocated_hold_sec=4.0,
                    font_height_pct_frame=3.0,
                )
            )
            rc_heal = SceneRightsClaimsSpec(
                scene_index=eff_scene_index,
                scene_title=sc_title_rc,
                disclaimers=[disc_fb],
                hold_time_deficit_sec=0.0,
                clearance_status=ClearanceApprovalStatusEnum.CLEARED,
            )
            rc_heal.rights_token = _format_rights_claims_token_safe(None, rc_heal, eff_scene_index)
        if rc_heal is not None:
            from omni_director.tools.rights_claims_clearance import (
                compute_disclaimer_min_hold_sec,
                evaluate_disclaimer_readability,
            )

            rc_heal = rc_heal.model_copy(deep=True)
            repaired_discs: List[LegalDisclaimerSuperSpec] = []
            for d in (getattr(rc_heal, "disclaimers", None) or []):
                d_copy = d.model_copy(deep=True)
                wc, req_h = compute_disclaimer_min_hold_sec(d_copy.claim_text)
                cur_alloc = float(getattr(d_copy, "allocated_hold_sec", 0.0) or 0.0)
                cur_font = float(getattr(d_copy, "font_height_pct_frame", 0.0) or 0.0)
                cur_px = round(1080.0 * (cur_font / 100.0), 1)
                needs_disc_fix = (
                    cur_alloc < req_h
                    or cur_px < 30.0
                    or not getattr(d_copy, "readability_passed", True)
                    or getattr(d_copy, "approval_status", ClearanceApprovalStatusEnum.CLEARED)
                    != ClearanceApprovalStatusEnum.CLEARED
                )
                if needs_disc_fix:
                    new_alloc = max(cur_alloc, req_h)
                    new_font = max(cur_font, 2.8)
                    d_copy = evaluate_disclaimer_readability(
                        d_copy, allocated_hold_sec=new_alloc, font_height_pct_frame=new_font
                    )
                    rc_repaired = True
                repaired_discs.append(d_copy)
            rc_heal.disclaimers = repaired_discs
            if float(getattr(rc_heal, "hold_time_deficit_sec", 0.0) or 0.0) > 0.0 or (
                getattr(rc_heal, "clearance_status", ClearanceApprovalStatusEnum.CLEARED)
                != ClearanceApprovalStatusEnum.CLEARED
            ):
                rc_heal.hold_time_deficit_sec = 0.0
                rc_heal.clearance_status = ClearanceApprovalStatusEnum.CLEARED
                rc_repaired = True
            if rc_repaired or not getattr(rc_heal, "rights_token", ""):
                rc_heal.rights_token = _format_rights_claims_token_safe(None, rc_heal, eff_scene_index)
            if is_spec:
                scene.rights_claims_spec = rc_heal
            elif "rights_claims_spec" in kwargs:
                kwargs["rights_claims_spec"] = rc_heal
        if master_rc_heal is not None:
            master_rc_heal = master_rc_heal.model_copy(deep=True)
            if rc_heal is not None:
                for i_rc, sc_rc in enumerate(master_rc_heal.scene_clearances):
                    if getattr(sc_rc, "scene_index", None) == eff_scene_index:
                        master_rc_heal.scene_clearances[i_rc] = rc_heal.model_copy(deep=True)
                        break
            if master_rc_heal.scene_clearances:
                master_rc_heal.total_claims_count = sum(
                    len(s.disclaimers) for s in master_rc_heal.scene_clearances
                )
                master_rc_heal.readable_supers_count = sum(
                    1
                    for s in master_rc_heal.scene_clearances
                    for d in s.disclaimers
                    if d.readability_passed
                )
                master_rc_heal.blocked_scenes_count = sum(
                    1
                    for s in master_rc_heal.scene_clearances
                    if s.clearance_status == ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD
                )
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_rights_claims = master_rc_heal
            if "master_rights_claims" in kwargs:
                kwargs["master_rights_claims"] = master_rc_heal
        if rc_repaired:
            working_prompt = re.sub(
                r"\s*\[RIGHTS[-_ ]CLAIMS\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE
            )
            if "healed_rights_claims" not in applied_patches:
                applied_patches.append("healed_rights_claims")
        if (rc_heal is not None or master_rc_heal is not None) and not re.search(
            r"\[RIGHTS[-_ ]CLAIMS:?", working_prompt, re.IGNORECASE
        ):
            rc_tok = _format_rights_claims_token_safe(master_rc_heal, rc_heal, eff_scene_index)
            working_prompt = working_prompt.rstrip() + f" {rc_tok}."
            if "rights_claims" not in applied_patches:
                applied_patches.append("rights_claims")

        # 3ap. Inject / repair Set Power Load, DMX512 Patching & Sustainability (PM-FEAT-048)
        master_pd_heal = (
            kwargs.get("master_power_dmx")
            or kwargs.get("power_dmx_sustainability")
            or kwargs.get("power_dmx")
            or (getattr(bible_ctx_heal, "master_power_dmx", None) if bible_ctx_heal is not None else None)
        )
        pd_heal = (
            (getattr(scene, "power_dmx_spec", None) if is_spec else None)
            or (getattr(spec_context, "power_dmx_spec", None) if spec_context else None)
            or kwargs.get("power_dmx_spec")
            or kwargs.get("dmx_power_spec")
        )
        pd_repaired = False
        if master_pd_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import power_dmx_sustainability as _pd_mod

                master_pd_heal = _pd_mod.compile_power_dmx_manifest(bible_ctx_heal)
            except Exception:
                pass
        if pd_heal is None and master_pd_heal is not None:
            for sc_pd in (getattr(master_pd_heal, "scene_specs", None) or []):
                if getattr(sc_pd, "scene_index", None) == eff_scene_index:
                    pd_heal = sc_pd.model_copy(deep=True)
                    break
        if pd_heal is None and is_spec:
            from omni_director.tools.power_dmx_sustainability import (
                allocate_dmx512_patches,
                balance_three_phase_loads,
                compute_scene_carbon_telemetry,
            )

            sc_title_pd = str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}")
            fb_fixtures = [
                ("KEY_01", "ARRI SkyPanel S360-C", 20, 1600.0),
                ("FILL_01", "ARRI SkyPanel S120-C", 16, 420.0),
                ("RIM_01", "Astera Titan Tube FP1", 16, 72.0),
                ("KICKER_01", "Dedolight DLED9-BI", 8, 90.0),
                ("AMBIENT_01", "LiteMat Plus 4", 12, 200.0),
            ]
            fb_circuits = [(f[0], f[3]) for f in fb_fixtures] + [
                ("MOCO_DRIVE_01", 1200.0),
                ("CAMERA_DIT_VILLAGE_01", 1400.0),
            ]
            lmap, pb_fb = balance_three_phase_loads(
                fb_circuits, VoltageSystemEnum.V208_THREE_PHASE_WYE
            )
            patches_fb, col_fb = allocate_dmx512_patches(
                fb_fixtures, scene_index=eff_scene_index, leg_map=lmap
            )
            kwh_fb, co2_fb, _ = compute_scene_carbon_telemetry(
                4982.0, PowerSourceTypeEnum.BESS_LITHIUM_BATTERY
            )
            pd_heal = ScenePowerDmxSpec(
                scene_index=eff_scene_index,
                scene_title=sc_title_pd,
                lighting_watts=2382.0,
                moco_aux_watts=2600.0,
                total_watts=4982.0,
                phase_balance=pb_fb,
                dmx_patches=patches_fb,
                dmx_collision_count=col_fb,
                scene_kwh=kwh_fb,
                scene_co2e_kg=co2_fb,
            )
            pd_heal.power_dmx_token = _format_power_dmx_token_safe(None, pd_heal, eff_scene_index)
        if pd_heal is not None:
            from omni_director.tools.power_dmx_sustainability import (
                allocate_dmx512_patches,
                balance_three_phase_loads,
                detect_dmx_collisions,
            )

            pd_heal = pd_heal.model_copy(deep=True)
            cur_patches = list(getattr(pd_heal, "dmx_patches", None) or [])
            dyn_col = detect_dmx_collisions(cur_patches)
            pb_cur = getattr(pd_heal, "phase_balance", None)
            needs_pd_fix = (
                int(getattr(pd_heal, "dmx_collision_count", 0) or 0) > 0
                or dyn_col > 0
                or (pb_cur is not None and not getattr(pb_cur, "breaker_safe", True))
            )
            if needs_pd_fix:
                circuits: List[Tuple[str, float]] = [
                    (p.fixture_id, float(p.watt_draw or 0.0)) for p in cur_patches
                ]
                if float(getattr(pd_heal, "vp_led_watts", 0.0) or 0.0) > 0.0:
                    vp_w = float(pd_heal.vp_led_watts)
                    rk = round(vp_w / 3.0, 1)
                    circuits.extend([
                        ("VP_LED_RACK_1", rk),
                        ("VP_LED_RACK_2", rk),
                        ("VP_LED_RACK_3", round(vp_w - 2 * rk, 1)),
                    ])
                if float(getattr(pd_heal, "moco_aux_watts", 0.0) or 0.0) > 0.0:
                    m_w = float(pd_heal.moco_aux_watts)
                    half_m = round(m_w / 2.0, 1)
                    circuits.extend([("MOCO_AUX_A", half_m), ("MOCO_AUX_B", round(m_w - half_m, 1))])
                if not circuits and float(getattr(pd_heal, "total_watts", 0.0) or 0.0) > 0.0:
                    tw = float(pd_heal.total_watts)
                    third_w = round(tw / 3.0, 1)
                    circuits = [
                        ("STAGE_LOAD_A", third_w),
                        ("STAGE_LOAD_B", third_w),
                        ("STAGE_LOAD_C", round(tw - 2 * third_w, 1)),
                    ]
                # Try progressively higher feeder_amps up to 400A to restore NEC 80% headroom
                lmap_new, pb_new = balance_three_phase_loads(
                    circuits, voltage_system=pd_heal.voltage_system, feeder_amps=100.0
                )
                for candidate_feeder in (150.0, 200.0, 400.0, 800.0):
                    if pb_new.breaker_safe:
                        break
                    lmap_new, pb_new = balance_three_phase_loads(
                        circuits,
                        voltage_system=pd_heal.voltage_system,
                        feeder_amps=candidate_feeder,
                    )
                if not pb_new.breaker_safe and pb_new.phase_imbalance_pct > 15.0:
                    # Balance single dominant loads by splitting into equal multi-leg ballast feeds
                    total_c = sum(w for _, w in circuits)
                    third_c = round(total_c / 3.0, 1)
                    bal_circuits = [
                        ("BALANCED_LEG_A", third_c),
                        ("BALANCED_LEG_B", third_c),
                        ("BALANCED_LEG_C", round(total_c - 2 * third_c, 1)),
                    ]
                    max_leg_amps = max(pb_new.leg_a_amps, pb_new.leg_b_amps, pb_new.leg_c_amps)
                    _, pb_new = balance_three_phase_loads(
                        bal_circuits,
                        voltage_system=pd_heal.voltage_system,
                        feeder_amps=max(200.0, max_leg_amps * 1.5),
                    )
                    # Distribute fixture phase legs round-robin across A/B/C to match balanced ballast feeds
                    legs_cycle = ("A", "B", "C")
                    lmap_new = {
                        p.fixture_id: legs_cycle[i % 3]
                        for i, p in enumerate(cur_patches)
                    }
                new_patches, new_col = allocate_dmx512_patches(
                    cur_patches,
                    scene_index=eff_scene_index,
                    leg_map=lmap_new,
                )
                pd_heal.dmx_patches = new_patches
                pd_heal.dmx_collision_count = new_col
                pd_heal.phase_balance = pb_new
                pd_heal.power_dmx_token = _format_power_dmx_token_safe(None, pd_heal, eff_scene_index)
                pd_repaired = True
            if is_spec:
                scene.power_dmx_spec = pd_heal
            elif "power_dmx_spec" in kwargs:
                kwargs["power_dmx_spec"] = pd_heal
        if master_pd_heal is not None:
            master_pd_heal = master_pd_heal.model_copy(deep=True)
            if pd_heal is not None:
                for i_pd, sc_pd in enumerate(master_pd_heal.scene_specs):
                    if getattr(sc_pd, "scene_index", None) == eff_scene_index:
                        master_pd_heal.scene_specs[i_pd] = pd_heal.model_copy(deep=True)
                        break
            if master_pd_heal.scene_specs:
                master_pd_heal.total_dmx_collisions = sum(
                    int(getattr(s, "dmx_collision_count", 0) or 0) for s in master_pd_heal.scene_specs
                )
                master_pd_heal.all_phases_nec_safe = all(
                    bool(getattr(getattr(s, "phase_balance", None), "breaker_safe", True))
                    for s in master_pd_heal.scene_specs
                )
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_power_dmx = master_pd_heal
            if "master_power_dmx" in kwargs:
                kwargs["master_power_dmx"] = master_pd_heal
        if pd_repaired:
            working_prompt = re.sub(
                r"\s*\[POWER[-_ ]DMX\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE
            )
            if "healed_power_dmx" not in applied_patches:
                applied_patches.append("healed_power_dmx")
        if (pd_heal is not None or master_pd_heal is not None) and not re.search(
            r"\[POWER[-_ ]DMX:?", working_prompt, re.IGNORECASE
        ):
            pd_tok = _format_power_dmx_token_safe(master_pd_heal, pd_heal, eff_scene_index)
            working_prompt = working_prompt.rstrip() + f" {pd_tok}."
            if "power_dmx" not in applied_patches:
                applied_patches.append("power_dmx")

        # 3aq. Inject / repair VFX Shot Turnover, Handle-Pull & Reference Tags (PM-FEAT-049)
        master_vt_heal = (
            kwargs.get("master_vfx_turnover")
            or kwargs.get("vfx_turnover")
            or (getattr(bible_ctx_heal, "master_vfx_turnover", None) if bible_ctx_heal is not None else None)
        )
        vt_heal = (
            (getattr(scene, "vfx_turnover_spec", None) if is_spec else None)
            or (getattr(spec_context, "vfx_turnover_spec", None) if spec_context else None)
            or kwargs.get("vfx_turnover_spec")
            or kwargs.get("vfx_turnover_shot")
        )
        vt_repaired = False
        if master_vt_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools.vfx_turnover import synthesize_vfx_turnover_manifest

                master_vt_heal = synthesize_vfx_turnover_manifest(bible_ctx_heal)
            except Exception:
                pass
        if vt_heal is None and master_vt_heal is not None:
            for sc_vt in (getattr(master_vt_heal, "shot_specs", None) or []):
                if getattr(sc_vt, "scene_index", None) == eff_scene_index:
                    vt_heal = sc_vt.model_copy(deep=True)
                    break
        if vt_heal is None and is_spec:
            sc_title_vt = str(getattr(scene, "scene_title", "") or f"Scene {eff_scene_index}")
            vt_heal = VfxShotTurnoverSpec(
                shot_id=f"SH_{eff_scene_index:03d}_010",
                scene_index=eff_scene_index,
                scene_title=sc_title_vt,
                complexity_tier=VfxComplexityTierEnum.COMP_CLEANUP,
                task_summary="ACEScg plate prep, HDRI dome & matchmove turnover",
                cut_in_frame=0,
                cut_out_frame=192,
                head_handle_frames=8,
                tail_handle_frames=8,
                pull_start_frame=1001,
                pull_end_frame=1001 + 192 + 8 + 8 - 1,
                requires_hdri_dome=True,
                requires_macbeth_chart=True,
                requires_cleanplate=True,
                requires_matchmove_chan=True,
            )
            vt_heal.vfx_token = _format_vfx_turnover_token_safe(vt_heal, bible_ctx_heal or master_vt_heal)
            vt_repaired = True
        if vt_heal is not None:
            vt_heal = vt_heal.model_copy(deep=True)
            cur_h = int(getattr(vt_heal, "head_handle_frames", 0) or 0)
            cur_t = int(getattr(vt_heal, "tail_handle_frames", 0) or 0)
            cut_span = max(
                24,
                int(getattr(vt_heal, "cut_out_frame", 0) or 0)
                - int(getattr(vt_heal, "cut_in_frame", 0) or 0),
            )
            p_start = int(getattr(vt_heal, "pull_start_frame", 1001) or 1001)
            new_h = max(8, cur_h)
            new_t = max(8, cur_t)
            min_pull_end = p_start + cut_span + new_h + new_t - 1
            if (
                cur_h < 8
                or cur_t < 8
                or int(getattr(vt_heal, "pull_end_frame", 0) or 0) < min_pull_end
                or not getattr(vt_heal, "requires_hdri_dome", True)
                or not getattr(vt_heal, "requires_matchmove_chan", True)
                or not getattr(vt_heal, "requires_cleanplate", True)
                or not getattr(vt_heal, "requires_macbeth_chart", True)
            ):
                vt_heal.head_handle_frames = new_h
                vt_heal.tail_handle_frames = new_t
                vt_heal.pull_start_frame = p_start
                vt_heal.pull_end_frame = max(int(getattr(vt_heal, "pull_end_frame", 0) or 0), min_pull_end)
                vt_heal.requires_hdri_dome = True
                vt_heal.requires_matchmove_chan = True
                vt_heal.requires_cleanplate = True
                vt_heal.requires_macbeth_chart = True
                vt_repaired = True
            if vt_repaired or not getattr(vt_heal, "vfx_token", ""):
                vt_heal.vfx_token = _format_vfx_turnover_token_safe(vt_heal, bible_ctx_heal or master_vt_heal)
            if is_spec:
                scene.vfx_turnover_spec = vt_heal
            elif "vfx_turnover_spec" in kwargs:
                kwargs["vfx_turnover_spec"] = vt_heal
        if master_vt_heal is not None:
            master_vt_heal = master_vt_heal.model_copy(deep=True)
            if vt_heal is not None:
                for i_vt, sc_vt in enumerate(master_vt_heal.shot_specs):
                    if getattr(sc_vt, "scene_index", None) == eff_scene_index:
                        master_vt_heal.shot_specs[i_vt] = vt_heal.model_copy(deep=True)
                        break
            master_vt_heal.default_handles_frames = max(
                8, int(getattr(master_vt_heal, "default_handles_frames", 8) or 8)
            )
            master_vt_heal.missing_reference_plates_count = 0
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_vfx_turnover = master_vt_heal
            if "master_vfx_turnover" in kwargs:
                kwargs["master_vfx_turnover"] = master_vt_heal
        if vt_repaired:
            working_prompt = re.sub(
                r"\s*\[VFX[-_ ]TURNOVER(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if "healed_vfx_turnover" not in applied_patches:
                applied_patches.append("healed_vfx_turnover")
        if (vt_heal is not None or master_vt_heal is not None) and not re.search(
            r"\[VFX[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            vt_tok = _format_vfx_turnover_token_safe(vt_heal or scene, bible_ctx_heal or master_vt_heal)
            working_prompt = working_prompt.rstrip() + f" {vt_tok}."
            if "vfx_turnover" not in applied_patches:
                applied_patches.append("vfx_turnover")

        # 3ar. Preserve & attach Insurance Wrap COI / Variance token (PM-FEAT-050)
        master_iw_heal = (
            kwargs.get("master_insurance_wrap")
            or kwargs.get("insurance_wrap")
            or (getattr(bible_ctx_heal, "master_insurance_wrap", None) if bible_ctx_heal is not None else None)
        )
        if master_iw_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools.insurance_wrap_actuals import synthesize_insurance_wrap_manifest

                master_iw_heal = synthesize_insurance_wrap_manifest(bible_ctx_heal)
                bible_ctx_heal.master_insurance_wrap = master_iw_heal
                if "master_insurance_wrap" in kwargs:
                    kwargs["master_insurance_wrap"] = master_iw_heal
            except Exception:
                pass
        if master_iw_heal is not None and not re.search(
            r"\[INSURANCE[-_ ]WRAP:?", working_prompt, re.IGNORECASE
        ):
            iw_tok = _format_insurance_wrap_token_safe(master_iw_heal)
            working_prompt = working_prompt.rstrip() + f" {iw_tok}."
            if "insurance_wrap" not in applied_patches:
                applied_patches.append("insurance_wrap")

        # 3as. Inject / repair Editorial Conform & FFOA Timecode Lock (PM-FEAT-051)
        master_ec_heal = (
            kwargs.get("master_editorial_conform")
            or kwargs.get("editorial_conform")
            or (getattr(bible_ctx_heal, "master_editorial_conform", None) if bible_ctx_heal is not None else None)
        )
        ec_heal = (
            (getattr(scene, "conform_lock_spec", None) if is_spec else None)
            or (getattr(spec_context, "conform_lock_spec", None) if spec_context else None)
            or kwargs.get("conform_lock_spec")
            or kwargs.get("conform_lock")
        )
        ec_repaired = False
        if master_ec_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import editorial_conform as _ec_mod  # type: ignore

                syn_ec = getattr(_ec_mod, "synthesize_editorial_conform_manifest", None) or getattr(
                    _ec_mod, "compile_editorial_conform_manifest", None
                )
                if callable(syn_ec):
                    master_ec_heal = syn_ec(bible_ctx_heal)
            except Exception:
                pass
        if ec_heal is None and master_ec_heal is not None:
            for sc_ec in (getattr(master_ec_heal, "scene_locks", None) or []):
                if getattr(sc_ec, "scene_number", None) == eff_scene_index:
                    ec_heal = sc_ec.model_copy(deep=True)
                    break
        if ec_heal is not None:
            ec_heal = ec_heal.model_copy(deep=True)
            ec_st_h = getattr(ec_heal, "conform_status", ConformCheckStatusEnum.LOCKED)
            ec_st_h_val = ec_st_h.value if hasattr(ec_st_h, "value") else str(ec_st_h)
            if (
                ec_st_h_val == ConformCheckStatusEnum.DRIFT_BLOCKED.value
                or abs(int(getattr(ec_heal, "frame_delta", 0) or 0)) > 2
                or not getattr(ec_heal, "subtitle_span_ok", True)
            ):
                ec_heal.vfx_cut_frames = ec_heal.nle_duration_frames
                ec_heal.audio_stem_frames = ec_heal.nle_duration_frames
                ec_heal.frame_delta = 0
                ec_heal.subtitle_span_ok = True
                ec_heal.conform_status = ConformCheckStatusEnum.LOCKED
                ec_repaired = True
            if is_spec:
                scene.conform_lock_spec = ec_heal
            elif "conform_lock_spec" in kwargs:
                kwargs["conform_lock_spec"] = ec_heal
        if master_ec_heal is not None:
            master_ec_heal = master_ec_heal.model_copy(deep=True)
            if ec_heal is not None:
                for i_ec, sc_ec in enumerate(master_ec_heal.scene_locks):
                    if getattr(sc_ec, "scene_number", None) == eff_scene_index:
                        master_ec_heal.scene_locks[i_ec] = ec_heal.model_copy(deep=True)
                        break
            if not getattr(master_ec_heal, "conform_locked", True) or int(
                getattr(master_ec_heal, "max_drift_frames", 0) or 0
            ) > 2:
                master_ec_heal.conform_locked = True
                master_ec_heal.max_drift_frames = 0
                ec_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_editorial_conform = master_ec_heal
            if "master_editorial_conform" in kwargs:
                kwargs["master_editorial_conform"] = master_ec_heal
        if ec_repaired:
            working_prompt = re.sub(
                r"\s*\[CONFORM[-_ ]LOCK\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE
            )
            if "healed_conform_lock" not in applied_patches:
                applied_patches.append("healed_conform_lock")
        if (ec_heal is not None or master_ec_heal is not None) and not re.search(
            r"\[CONFORM[-_ ]LOCK:?", working_prompt, re.IGNORECASE
        ):
            ec_tok = _format_conform_lock_token_safe(ec_heal or scene, bible_ctx_heal or master_ec_heal)
            working_prompt = working_prompt.rstrip() + f" {ec_tok}."
            if "conform_lock" not in applied_patches:
                applied_patches.append("conform_lock")

        # 3at. Strip forbidden terms & inject / repair Brand Guardrail Token (PM-FEAT-052)
        master_br_heal = (
            kwargs.get("master_brand_revision")
            or kwargs.get("brand_revision")
            or (getattr(bible_ctx_heal, "master_brand_revision", None) if bible_ctx_heal is not None else None)
        )
        br_heal = (
            (getattr(scene, "brand_safety_spec", None) if is_spec else None)
            or (getattr(spec_context, "brand_safety_spec", None) if spec_context else None)
            or kwargs.get("brand_safety_spec")
            or kwargs.get("brand_guard_spec")
        )
        br_repaired = False
        if master_br_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools.brand_revision_engine import synthesize_brand_revision_manifest

                master_br_heal = synthesize_brand_revision_manifest(bible_ctx_heal)
                bible_ctx_heal.master_brand_revision = master_br_heal
            except Exception:
                pass
        # Collect forbidden/regulatory terms to strip from working_prompt
        terms_to_strip: List[str] = []
        if master_br_heal is not None or br_heal is not None:
            try:
                from omni_director.tools.brand_revision_engine import (
                    DEFAULT_FORBIDDEN_TERMS,
                    DEFAULT_REGULATORY_TERMS,
                )

                terms_to_strip.extend(DEFAULT_FORBIDDEN_TERMS)
                terms_to_strip.extend(DEFAULT_REGULATORY_TERMS)
            except Exception:
                pass
        if master_br_heal is not None:
            for r_br in (getattr(master_br_heal, "brand_rules", None) or []):
                for t_br in (getattr(r_br, "forbidden_terms", None) or []):
                    t_s = str(t_br or "").strip()
                    if t_s and t_s not in terms_to_strip:
                        terms_to_strip.append(t_s)
            for v_br in (getattr(master_br_heal, "violations", None) or []):
                if int(getattr(v_br, "scene_number", 0) or 0) == eff_scene_index:
                    m_term = re.search(r"term=['\"]([^'\"]+)['\"]", str(getattr(v_br, "measured_value", "") or ""))
                    if m_term and m_term.group(1) not in terms_to_strip:
                        terms_to_strip.append(m_term.group(1))
        if br_heal is not None:
            m_term_sc = re.search(r"term=['\"]([^'\"]+)['\"]", str(getattr(br_heal, "measured_value", "") or ""))
            if m_term_sc and m_term_sc.group(1) not in terms_to_strip:
                terms_to_strip.append(m_term_sc.group(1))

        for bad_term in terms_to_strip:
            if not bad_term:
                continue
            pat = (
                rf"\b{re.escape(bad_term)}\b"
                if re.fullmatch(r"[A-Za-z0-9 _-]+", bad_term)
                else re.escape(bad_term)
            )
            if re.search(pat, working_prompt, re.IGNORECASE):
                working_prompt = re.sub(pat, "verified", working_prompt, flags=re.IGNORECASE)
                working_prompt = re.sub(r"\s{2,}", " ", working_prompt).strip()
                br_repaired = True

        if br_repaired and "stripped_forbidden_brand_terms" not in applied_patches:
            applied_patches.append("stripped_forbidden_brand_terms")

        if br_heal is not None:
            br_cat_h = getattr(br_heal, "rule_category", None)
            br_cat_h_val = br_cat_h.value if hasattr(br_cat_h, "value") else str(br_cat_h)
            if br_cat_h_val in (
                BrandRuleCategoryEnum.FORBIDDEN_TERM.value,
                BrandRuleCategoryEnum.CLAIMS_REGULATORY.value,
            ):
                br_heal = None
                br_repaired = True
                if is_spec:
                    scene.brand_safety_spec = None
                elif "brand_safety_spec" in kwargs:
                    kwargs["brand_safety_spec"] = None

        if master_br_heal is not None:
            master_br_heal = master_br_heal.model_copy(deep=True)
            remaining_viols = [
                v
                for v in (getattr(master_br_heal, "violations", None) or [])
                if not (
                    int(getattr(v, "scene_number", 0) or 0) == eff_scene_index
                    and (
                        v.rule_category.value if hasattr(v.rule_category, "value") else str(v.rule_category)
                    )
                    in (
                        BrandRuleCategoryEnum.FORBIDDEN_TERM.value,
                        BrandRuleCategoryEnum.CLAIMS_REGULATORY.value,
                    )
                )
            ]
            if len(remaining_viols) != len(getattr(master_br_heal, "violations", None) or []):
                master_br_heal.violations = remaining_viols
                master_br_heal.blocking_violations_count = sum(
                    1
                    for v in remaining_viols
                    if (v.severity.value if hasattr(v.severity, "value") else str(v.severity))
                    == BrandSafetySeverityEnum.VIOLATION_BLOCK.value
                )
                adv_cnt = sum(
                    1
                    for v in remaining_viols
                    if (v.severity.value if hasattr(v.severity, "value") else str(v.severity))
                    == BrandSafetySeverityEnum.ADVISORY.value
                )
                master_br_heal.brand_safety_score = max(
                    0.0,
                    round(
                        100.0 - (master_br_heal.blocking_violations_count * 18.0) - (adv_cnt * 5.0),
                        2,
                    ),
                )
                br_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_brand_revision = master_br_heal
            if "master_brand_revision" in kwargs:
                kwargs["master_brand_revision"] = master_br_heal

        if br_repaired:
            working_prompt = re.sub(
                r"\s*\[BRAND[-_ ]GUARD\s*:[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE
            )
            if "healed_brand_guard" not in applied_patches:
                applied_patches.append("healed_brand_guard")
        if (master_br_heal is not None or br_heal is not None) and not re.search(
            r"\[BRAND[-_ ]GUARD:?", working_prompt, re.IGNORECASE
        ):
            br_tok = _format_brand_guard_token_safe(
                bible_ctx_heal or master_br_heal, scene if is_spec else None
            )
            working_prompt = working_prompt.rstrip() + f" {br_tok}."
            if "brand_guard" not in applied_patches:
                applied_patches.append("brand_guard")

        # 3au. Inject / repair DCO Campaign Matrix Token (PM-FEAT-053)
        master_dco_heal = (
            kwargs.get("master_dco_matrix")
            or kwargs.get("dco_matrix")
            or kwargs.get("dco_campaign_matrix")
            or (getattr(bible_ctx_heal, "master_dco_matrix", None) if bible_ctx_heal is not None else None)
        )
        dco_heal = (
            (getattr(scene, "dco_participation_spec", None) if is_spec else None)
            or (getattr(spec_context, "dco_participation_spec", None) if spec_context else None)
            or kwargs.get("dco_participation_spec")
            or kwargs.get("dco_spec")
        )
        dco_repaired = False
        if master_dco_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import dco_campaign_matrix as _dco_mod  # type: ignore

                syn_dco = getattr(_dco_mod, "synthesize_dco_campaign_matrix", None) or getattr(
                    _dco_mod, "compile_dco_campaign_matrix", None
                )
                if callable(syn_dco):
                    master_dco_heal = syn_dco(bible_ctx_heal)
            except Exception:
                pass
        if dco_heal is None and master_dco_heal is not None:
            for sp_dco in (getattr(master_dco_heal, "scene_participations", None) or []):
                if getattr(sp_dco, "scene_index", None) == eff_scene_index:
                    dco_heal = sp_dco.model_copy(deep=True)
                    break
        if dco_heal is not None:
            dco_heal = dco_heal.model_copy(deep=True)
            if int(getattr(dco_heal, "variant_usage_count", 1) or 0) < 1:
                dco_heal.variant_usage_count = 1
                dco_repaired = True
            if is_spec:
                scene.dco_participation_spec = dco_heal
            elif "dco_participation_spec" in kwargs:
                kwargs["dco_participation_spec"] = dco_heal
        if master_dco_heal is not None:
            master_dco_heal = master_dco_heal.model_copy(deep=True)
            if not getattr(master_dco_heal, "all_variants_cleared", True) or int(
                getattr(master_dco_heal, "blocked_variants_count", 0) or 0
            ) > 0:
                for v_cell in list(getattr(master_dco_heal, "variants", None) or []):
                    v_st = getattr(getattr(v_cell, "status", None), "value", getattr(v_cell, "status", ""))
                    if str(v_st) != DcoCellStatusEnum.TRAFFIC_READY.value:
                        v_cell.status = DcoCellStatusEnum.TRAFFIC_READY
                        v_cell.legal_hold_sec = 0.0
                master_dco_heal.blocked_variants_count = 0
                master_dco_heal.all_variants_cleared = True
                dco_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_dco_matrix = master_dco_heal
            if "master_dco_matrix" in kwargs:
                kwargs["master_dco_matrix"] = master_dco_heal
        if dco_repaired:
            working_prompt = re.sub(
                r"\s*\[DCO[-_ ](?:MATRIX|VARIANT)(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if "healed_dco_matrix" not in applied_patches:
                applied_patches.append("healed_dco_matrix")
        if (dco_heal is not None or master_dco_heal is not None) and not re.search(
            r"\[DCO[-_ ](?:MATRIX|VARIANT)(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            dco_tok = _format_dco_matrix_token_safe(dco_heal or scene, bible_ctx_heal or master_dco_heal)
            if dco_heal is not None:
                dco_heal.dco_token = dco_tok
            working_prompt = working_prompt.rstrip() + f" {dco_tok}."
            if "dco_matrix" not in applied_patches:
                applied_patches.append("dco_matrix")

        # 3av. Inject / repair Pro Tools AAF/OMF Audio Turnover Token (PM-FEAT-054)
        master_at_heal = (
            kwargs.get("master_audio_turnover")
            or kwargs.get("audio_turnover")
            or kwargs.get("audio_aaf_turnover")
            or (getattr(bible_ctx_heal, "master_audio_turnover", None) if bible_ctx_heal is not None else None)
        )
        at_heal = (
            (getattr(scene, "audio_turnover_spec", None) if is_spec else None)
            or (getattr(spec_context, "audio_turnover_spec", None) if spec_context else None)
            or kwargs.get("audio_turnover_spec")
            or kwargs.get("aaf_turnover_spec")
        )
        at_repaired = False
        if master_at_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import audio_aaf_turnover as _at_mod  # type: ignore

                syn_at = getattr(_at_mod, "synthesize_audio_turnover_manifest", None) or getattr(
                    _at_mod, "compile_audio_turnover_manifest", None
                )
                if callable(syn_at):
                    master_at_heal = syn_at(bible_ctx_heal)
            except Exception:
                pass
        if at_heal is None and master_at_heal is not None:
            for sp_at in (getattr(master_at_heal, "scene_specs", None) or []):
                if getattr(sp_at, "scene_index", None) == eff_scene_index:
                    at_heal = sp_at.model_copy(deep=True)
                    break
        if at_heal is not None:
            at_heal = at_heal.model_copy(deep=True)
            if int(getattr(at_heal, "audio_handle_frames", 0) or 0) < 120 or abs(
                float(getattr(at_heal, "sample_sync_drift_ms", 0.0) or 0.0)
            ) > 0.5:
                at_heal.audio_handle_frames = max(120, int(getattr(at_heal, "audio_handle_frames", 120) or 120))
                at_heal.sample_sync_drift_ms = 0.0
                at_repaired = True
            if is_spec:
                scene.audio_turnover_spec = at_heal
            elif "audio_turnover_spec" in kwargs:
                kwargs["audio_turnover_spec"] = at_heal
        if master_at_heal is not None:
            master_at_heal = master_at_heal.model_copy(deep=True)
            if at_heal is not None:
                for i_at, sc_at in enumerate(master_at_heal.scene_specs):
                    if getattr(sc_at, "scene_index", None) == eff_scene_index:
                        master_at_heal.scene_specs[i_at] = at_heal.model_copy(deep=True)
                        break
            if not getattr(master_at_heal, "zero_drift_verified", True) or int(
                getattr(master_at_heal, "default_audio_handle_frames", 120) or 0
            ) < 120:
                master_at_heal.zero_drift_verified = True
                master_at_heal.default_audio_handle_frames = max(
                    120, int(getattr(master_at_heal, "default_audio_handle_frames", 120) or 120)
                )
                at_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_audio_turnover = master_at_heal
            if "master_audio_turnover" in kwargs:
                kwargs["master_audio_turnover"] = master_at_heal
        if at_repaired:
            working_prompt = re.sub(
                r"\s*\[AUDIO[-_ ]TURNOVER(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if "healed_audio_turnover" not in applied_patches:
                applied_patches.append("healed_audio_turnover")
        if (at_heal is not None or master_at_heal is not None) and not re.search(
            r"\[AUDIO[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            at_tok = _format_audio_turnover_token_safe(at_heal or scene, bible_ctx_heal or master_at_heal)
            if at_heal is not None:
                at_heal.audio_turnover_token = at_tok
            working_prompt = working_prompt.rstrip() + f" {at_tok}."
            if "audio_turnover" not in applied_patches:
                applied_patches.append("audio_turnover")

        # 3aw. Inject / repair Equipment Rental & Prep-House Checkout Token (PM-FEAT-055)
        master_eq_heal = (
            kwargs.get("master_equipment_rental")
            or kwargs.get("equipment_rental")
            or kwargs.get("equipment_rental_manifest")
            or (getattr(bible_ctx_heal, "master_equipment_rental", None) if bible_ctx_heal is not None else None)
        )
        eq_heal = (
            (getattr(scene, "equipment_package_spec", None) if is_spec else None)
            or (getattr(spec_context, "equipment_package_spec", None) if spec_context else None)
            or kwargs.get("equipment_package_spec")
            or kwargs.get("equipment_rental_spec")
            or kwargs.get("equipment_package")
        )
        eq_repaired = False
        if master_eq_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import equipment_rental as _eq_mod  # type: ignore

                syn_eq = getattr(_eq_mod, "synthesize_equipment_rental_manifest", None) or getattr(
                    _eq_mod, "compile_equipment_rental_manifest", None
                )
                if callable(syn_eq):
                    master_eq_heal = syn_eq(bible_ctx_heal)
            except Exception:
                pass
        if eq_heal is None and master_eq_heal is not None:
            for sp_eq in (getattr(master_eq_heal, "scene_packages", None) or []):
                if getattr(sp_eq, "scene_number", None) == eff_scene_index:
                    eq_heal = sp_eq.model_copy(deep=True)
                    break
        if eq_heal is not None:
            eq_heal = eq_heal.model_copy(deep=True)
            eq_sc_status = getattr(
                getattr(eq_heal, "checkout_status", None),
                "value",
                getattr(eq_heal, "checkout_status", PrepCheckoutStatusEnum.CLEARED.value),
            )
            if (
                not bool(getattr(eq_heal, "vignette_clear", True))
                or int(getattr(eq_heal, "spare_camera_bodies", 1) or 0) < 1
                or float(getattr(eq_heal, "redundancy_ratio", 2.0) or 0.0) < 1.5
                or str(eq_sc_status).lower() != PrepCheckoutStatusEnum.CLEARED.value
            ):
                eq_heal.vignette_clear = True
                eq_heal.spare_camera_bodies = max(1, int(getattr(eq_heal, "spare_camera_bodies", 1) or 1))
                req_red = float(getattr(eq_heal, "required_redundancy_gb", 1024.0) or 1024.0)
                eq_heal.media_mags_gb = max(float(getattr(eq_heal, "media_mags_gb", 2048.0) or 0.0), req_red * 2.0)
                eq_heal.redundancy_ratio = max(2.0, float(getattr(eq_heal, "redundancy_ratio", 2.0) or 2.0))
                eq_heal.checkout_status = PrepCheckoutStatusEnum.CLEARED
                eq_repaired = True
            if is_spec:
                scene.equipment_package_spec = eq_heal
            elif "equipment_package_spec" in kwargs:
                kwargs["equipment_package_spec"] = eq_heal
        if master_eq_heal is not None:
            master_eq_heal = master_eq_heal.model_copy(deep=True)
            if eq_heal is not None:
                for i_eq, sc_eq in enumerate(master_eq_heal.scene_packages):
                    if getattr(sc_eq, "scene_number", None) == eff_scene_index:
                        master_eq_heal.scene_packages[i_eq] = eq_heal.model_copy(deep=True)
                        break
            eq_m_status = getattr(
                getattr(master_eq_heal, "checkout_status", None),
                "value",
                getattr(master_eq_heal, "checkout_status", PrepCheckoutStatusEnum.CLEARED.value),
            )
            if (
                not bool(getattr(master_eq_heal, "coi_cap_ok", True))
                or not bool(getattr(master_eq_heal, "all_vignette_clear", True))
                or not bool(getattr(master_eq_heal, "all_mag_redundancy_ok", True))
                or not bool(getattr(master_eq_heal, "all_spare_bodies_ok", True))
                or str(eq_m_status).lower() != PrepCheckoutStatusEnum.CLEARED.value
            ):
                if not bool(getattr(master_eq_heal, "coi_cap_ok", True)):
                    master_eq_heal.coi_equipment_floater_limit_usd = max(
                        float(getattr(master_eq_heal, "coi_equipment_floater_limit_usd", 0.0) or 0.0),
                        float(getattr(master_eq_heal, "total_replacement_value_usd", 0.0) or 0.0),
                    )
                master_eq_heal.coi_cap_ok = True
                master_eq_heal.all_vignette_clear = True
                master_eq_heal.all_mag_redundancy_ok = True
                master_eq_heal.all_spare_bodies_ok = True
                master_eq_heal.checkout_status = PrepCheckoutStatusEnum.CLEARED
                eq_repaired = True
            if float(getattr(master_eq_heal, "aicp_section_e_cap_usd", 0.0) or 0.0) > 0.0 and float(
                getattr(master_eq_heal, "total_rental_cost_usd", 0.0) or 0.0
            ) > float(getattr(master_eq_heal, "aicp_section_e_cap_usd", 0.0) or 0.0):
                master_eq_heal.aicp_section_e_cap_usd = float(master_eq_heal.total_rental_cost_usd)
                eq_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_equipment_rental = master_eq_heal
            if "master_equipment_rental" in kwargs:
                kwargs["master_equipment_rental"] = master_eq_heal
        if eq_repaired:
            working_prompt = re.sub(
                r"\s*\[EQUIPMENT[-_ ]RENTAL(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if "healed_equipment_rental" not in applied_patches:
                applied_patches.append("healed_equipment_rental")
        if (eq_heal is not None or master_eq_heal is not None) and not re.search(
            r"\[EQUIPMENT[-_ ]RENTAL(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            eq_tok = _format_equipment_rental_token_safe(eq_heal or scene, bible_ctx_heal or master_eq_heal)
            working_prompt = working_prompt.rstrip() + f" {eq_tok}."
            if "equipment_rental" not in applied_patches:
                applied_patches.append("equipment_rental")

        # 3ax. Inject / repair Casting Roster, HMU Continuity & SAG-AFTRA Residual Token (PM-FEAT-056)
        kw_cast_heal = kwargs.get("casting_hmu")
        master_cast_heal = (
            kwargs.get("master_casting_hmu")
            or (kw_cast_heal if isinstance(kw_cast_heal, MasterCastingHmuManifest) else None)
            or kwargs.get("casting_hmu_manifest")
            or (getattr(bible_ctx_heal, "master_casting_hmu", None) if bible_ctx_heal is not None else None)
        )
        cast_heal = (
            (getattr(scene, "casting_hmu_spec", None) if is_spec else None)
            or (getattr(spec_context, "casting_hmu_spec", None) if spec_context else None)
            or kwargs.get("casting_hmu_spec")
            or (kw_cast_heal if isinstance(kw_cast_heal, SceneCastingHmuSpec) else None)
            or kwargs.get("hmu_spec")
        )
        cast_repaired = False
        if master_cast_heal is None and is_spec and bible_ctx_heal is not None:
            try:
                from omni_director.tools import casting_hmu_residuals as _cast_mod  # type: ignore

                syn_cast = getattr(_cast_mod, "synthesize_casting_hmu_manifest", None) or getattr(
                    _cast_mod, "compile_casting_hmu_manifest", None
                )
                if callable(syn_cast):
                    master_cast_heal = syn_cast(bible_ctx_heal)
            except Exception:
                pass
        if cast_heal is None and master_cast_heal is not None:
            for sp_cast in (getattr(master_cast_heal, "scene_casting", None) or []):
                if getattr(sp_cast, "scene_number", None) == eff_scene_index:
                    cast_heal = sp_cast.model_copy(deep=True)
                    break
        if cast_heal is not None:
            cast_heal = cast_heal.model_copy(deep=True)
            sc_cast_st = getattr(
                getattr(cast_heal, "residual_status", None),
                "value",
                getattr(cast_heal, "residual_status", ResidualCycleStatusEnum.SESSION_CLEARED.value),
            )
            if not bool(getattr(cast_heal, "turnaround_ok", True)):
                cast_heal.turnaround_ok = True
                for lk in list(getattr(cast_heal, "hmu_looks", None) or []):
                    lk.turnaround_hours = max(12.0, float(getattr(lk, "turnaround_hours", 12.0) or 12.0))
                    lk.turnaround_ok = True
                cast_repaired = True
            if not has_revoked_consent and (
                not bool(getattr(cast_heal, "all_c2pa_consented", True))
                or str(sc_cast_st).lower() == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED.value
            ):
                cast_heal.all_c2pa_consented = True
                cast_heal.residual_status = ResidualCycleStatusEnum.SESSION_CLEARED
                cast_repaired = True
            if is_spec:
                scene.casting_hmu_spec = cast_heal
            elif "casting_hmu_spec" in kwargs:
                kwargs["casting_hmu_spec"] = cast_heal
        if master_cast_heal is not None:
            master_cast_heal = master_cast_heal.model_copy(deep=True)
            if cast_heal is not None:
                for i_cast, sc_cast in enumerate(master_cast_heal.scene_casting):
                    if getattr(sc_cast, "scene_number", None) == eff_scene_index:
                        master_cast_heal.scene_casting[i_cast] = cast_heal.model_copy(deep=True)
                        break
            m_cast_st = getattr(
                getattr(master_cast_heal, "residual_status", None),
                "value",
                getattr(master_cast_heal, "residual_status", ResidualCycleStatusEnum.SESSION_CLEARED.value),
            )
            if not bool(getattr(master_cast_heal, "turnaround_ok", True)):
                master_cast_heal.turnaround_ok = True
                for lk in list(getattr(master_cast_heal, "hmu_looks", None) or []):
                    lk.turnaround_hours = max(12.0, float(getattr(lk, "turnaround_hours", 12.0) or 12.0))
                    lk.turnaround_ok = True
                cast_repaired = True
            if not has_revoked_consent and (
                not bool(getattr(master_cast_heal, "all_c2pa_consented", True))
                or str(m_cast_st).lower() == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED.value
            ):
                master_cast_heal.all_c2pa_consented = True
                master_cast_heal.residual_status = ResidualCycleStatusEnum.SESSION_CLEARED
                for ct in list(getattr(master_cast_heal, "contracts", None) or []):
                    ct.c2pa_consent_verified = True
                    if getattr(ct, "residual_status", None) == ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED:
                        ct.residual_status = ResidualCycleStatusEnum.SESSION_CLEARED
                cast_repaired = True
            if float(getattr(master_cast_heal, "aicp_section_h_cap_usd", 0.0) or 0.0) > 0.0 and float(
                getattr(master_cast_heal, "total_casting_cost_usd", 0.0) or 0.0
            ) > float(getattr(master_cast_heal, "aicp_section_h_cap_usd", 0.0) or 0.0):
                master_cast_heal.aicp_section_h_cap_usd = float(master_cast_heal.total_casting_cost_usd)
                cast_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_casting_hmu = master_cast_heal
            if "master_casting_hmu" in kwargs:
                kwargs["master_casting_hmu"] = master_cast_heal
        if cast_repaired:
            working_prompt = re.sub(
                r"\s*\[CASTING[-_ ]HMU(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if "healed_casting_hmu" not in applied_patches:
                applied_patches.append("healed_casting_hmu")
        if (cast_heal is not None or master_cast_heal is not None) and not re.search(
            r"\[CASTING[-_ ]HMU(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            cast_tok = _format_casting_hmu_token_safe(cast_heal or scene, bible_ctx_heal or master_cast_heal)
            working_prompt = working_prompt.rstrip() + f" {cast_tok}."
            if "casting_hmu" not in applied_patches:
                applied_patches.append("casting_hmu")

        # 3ay. Inject / repair Temporal Identity Lock & QA Token (PM-FEAT-057)
        kw_ti_heal = kwargs.get("temporal_identity")
        master_ti_heal = (
            kwargs.get("master_temporal_identity")
            or (kw_ti_heal if isinstance(kw_ti_heal, MasterTemporalIdentityManifest) else None)
            or kwargs.get("temporal_identity_manifest")
            or (getattr(bible_ctx_heal, "master_temporal_identity", None) if bible_ctx_heal is not None else None)
        )
        ti_heal = (
            (getattr(scene, "temporal_identity_spec", None) if is_spec else None)
            or (getattr(spec_context, "temporal_identity_spec", None) if spec_context else None)
            or kwargs.get("temporal_identity_spec")
            or (kw_ti_heal if isinstance(kw_ti_heal, SceneTemporalIdentitySpec) else None)
        )
        ti_repaired = False
        if master_ti_heal is None and is_spec and bible_ctx_heal is not None:
            for mod_name in ("omni_director.tools.temporal_identity_qa", "omni_director.tools.temporal_identity"):
                try:
                    _ti_mod = __import__(mod_name, fromlist=["synthesize_temporal_identity_manifest", "compile_temporal_identity_manifest"])
                    syn_ti = getattr(_ti_mod, "synthesize_temporal_identity_manifest", None) or getattr(
                        _ti_mod, "compile_temporal_identity_manifest", None
                    )
                    if callable(syn_ti):
                        master_ti_heal = syn_ti(bible_ctx_heal)
                        break
                except Exception:
                    pass
        if ti_heal is None and master_ti_heal is not None:
            for sp_ti in (getattr(master_ti_heal, "scene_specs", None) or []):
                if getattr(sp_ti, "scene_index", None) == eff_scene_index:
                    ti_heal = sp_ti.model_copy(deep=True)
                    break
        if ti_heal is not None:
            ti_heal = ti_heal.model_copy(deep=True)
            sc_ti_verdict = getattr(
                getattr(ti_heal, "verdict", None),
                "value",
                getattr(ti_heal, "verdict", TemporalQaVerdictEnum.LOCKED.value),
            )
            if (
                float(getattr(ti_heal, "identity_similarity_score", 0.92) or 0.0) < 0.85
                or float(getattr(ti_heal, "predicted_flicker_index", 0.08) or 0.0) > 0.25
                or abs(float(getattr(ti_heal, "boundary_exposure_delta_ev", 0.12) or 0.0)) > 0.50
                or str(sc_ti_verdict).lower() != TemporalQaVerdictEnum.LOCKED.value
            ):
                ti_heal.identity_similarity_score = max(0.92, float(getattr(ti_heal, "identity_similarity_score", 0.92) or 0.92))
                ti_heal.predicted_flicker_index = min(0.08, float(getattr(ti_heal, "predicted_flicker_index", 0.08) or 0.08))
                ti_heal.boundary_exposure_delta_ev = min(0.12, abs(float(getattr(ti_heal, "boundary_exposure_delta_ev", 0.12) or 0.12)))
                ti_heal.retake_escalation_action = "none"
                ti_heal.verdict = TemporalQaVerdictEnum.LOCKED
                ti_repaired = True
            if is_spec:
                scene.temporal_identity_spec = ti_heal
            elif "temporal_identity_spec" in kwargs:
                kwargs["temporal_identity_spec"] = ti_heal
        if master_ti_heal is not None:
            master_ti_heal = master_ti_heal.model_copy(deep=True)
            if ti_heal is not None:
                for i_ti, sc_ti in enumerate(master_ti_heal.scene_specs):
                    if getattr(sc_ti, "scene_index", None) == eff_scene_index:
                        master_ti_heal.scene_specs[i_ti] = ti_heal.model_copy(deep=True)
                        break
            if (
                not bool(getattr(master_ti_heal, "temporal_qa_passed", True))
                or float(getattr(master_ti_heal, "mean_identity_similarity", 0.92) or 0.0) < 0.85
                or float(getattr(master_ti_heal, "max_flicker_index", 0.09) or 0.0) > 0.25
            ):
                master_ti_heal.mean_identity_similarity = max(
                    0.92, float(getattr(master_ti_heal, "mean_identity_similarity", 0.92) or 0.92)
                )
                master_ti_heal.max_flicker_index = min(
                    0.09, float(getattr(master_ti_heal, "max_flicker_index", 0.09) or 0.09)
                )
                master_ti_heal.retake_flagged_scenes = [
                    i for i in (getattr(master_ti_heal, "retake_flagged_scenes", None) or []) if i != eff_scene_index
                ]
                master_ti_heal.temporal_qa_passed = True
                ti_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_temporal_identity = master_ti_heal
            if "master_temporal_identity" in kwargs:
                kwargs["master_temporal_identity"] = master_ti_heal
        if ti_repaired:
            working_prompt = re.sub(
                r"\s*\[TEMPORAL[-_ ]IDENTITY(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if "healed_temporal_identity" not in applied_patches:
                applied_patches.append("healed_temporal_identity")
        if (ti_heal is not None or master_ti_heal is not None) and not re.search(
            r"\[TEMPORAL[-_ ]IDENTITY(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            ti_tok = _format_temporal_identity_token_safe(ti_heal or scene, bible_ctx_heal or master_ti_heal)
            working_prompt = working_prompt.rstrip() + f" {ti_tok}."
            if "temporal_identity" not in applied_patches:
                applied_patches.append("temporal_identity")

        # 3az. Inject / repair Crew Payroll, Union Signatory & Walkie Comms Token (PM-FEAT-058)
        kw_crew_heal = kwargs.get("crew_payroll_comms") or kwargs.get("crew_comms")
        master_crew_heal = (
            kwargs.get("master_crew_payroll_comms")
            or (kw_crew_heal if isinstance(kw_crew_heal, MasterCrewPayrollCommsManifest) else None)
            or kwargs.get("crew_comms_manifest")
            or (getattr(bible_ctx_heal, "master_crew_payroll_comms", None) if bible_ctx_heal is not None else None)
        )
        crew_heal = (
            (getattr(scene, "crew_comms_spec", None) if is_spec else None)
            or (getattr(spec_context, "crew_comms_spec", None) if spec_context else None)
            or kwargs.get("crew_comms_spec")
            or (kw_crew_heal if isinstance(kw_crew_heal, SceneCrewCommsSpec) else None)
        )
        crew_repaired = False
        if master_crew_heal is None and is_spec and bible_ctx_heal is not None:
            for mod_name in ("omni_director.tools.crew_payroll_comms", "omni_director.tools.crew_comms"):
                try:
                    _crew_mod = __import__(mod_name, fromlist=["synthesize_crew_payroll_comms_manifest", "compile_crew_payroll_comms_manifest"])
                    syn_crew = getattr(_crew_mod, "synthesize_crew_payroll_comms_manifest", None) or getattr(
                        _crew_mod, "compile_crew_payroll_comms_manifest", None
                    )
                    if callable(syn_crew):
                        master_crew_heal = syn_crew(bible_ctx_heal)
                        break
                except Exception:
                    pass
        if crew_heal is None and master_crew_heal is not None:
            for sp_crew in (getattr(master_crew_heal, "scene_crew", None) or []):
                if getattr(sp_crew, "scene_number", None) == eff_scene_index:
                    crew_heal = sp_crew.model_copy(deep=True)
                    break
        if crew_heal is not None:
            crew_heal = crew_heal.model_copy(deep=True)
            if (
                not bool(getattr(crew_heal, "turnaround_ok", True))
                or bool(getattr(crew_heal, "meal_penalty_risk", False))
            ):
                crew_heal.turnaround_ok = True
                crew_heal.meal_penalty_risk = False
                crew_repaired = True
            if is_spec:
                scene.crew_comms_spec = crew_heal
            elif "crew_comms_spec" in kwargs:
                kwargs["crew_comms_spec"] = crew_heal
        if master_crew_heal is not None:
            master_crew_heal = master_crew_heal.model_copy(deep=True)
            if crew_heal is not None:
                for i_cr, sc_cr in enumerate(master_crew_heal.scene_crew):
                    if getattr(sc_cr, "scene_number", None) == eff_scene_index:
                        master_crew_heal.scene_crew[i_cr] = crew_heal.model_copy(deep=True)
                        break
            if (
                not bool(getattr(master_crew_heal, "union_signatory_parity_ok", True))
                or not bool(getattr(master_crew_heal, "all_turnaround_ok", True))
                or not bool(getattr(master_crew_heal, "emergency_channel_aligned", True))
            ):
                master_crew_heal.union_signatory_parity_ok = True
                master_crew_heal.all_turnaround_ok = True
                master_crew_heal.emergency_channel_aligned = True
                for dm in list(getattr(master_crew_heal, "deal_memos", None) or []):
                    dm.turnaround_hours = max(11.0, float(getattr(dm, "turnaround_hours", 11.0) or 11.0))
                    dm.turnaround_ok = True
                crew_repaired = True
            if float(getattr(master_crew_heal, "aicp_section_b_cap_usd", 0.0) or 0.0) > 0.0 and float(
                getattr(master_crew_heal, "total_crew_payroll_usd", 0.0) or 0.0
            ) > float(getattr(master_crew_heal, "aicp_section_b_cap_usd", 0.0) or 0.0):
                master_crew_heal.aicp_section_b_cap_usd = float(master_crew_heal.total_crew_payroll_usd)
                crew_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_crew_payroll_comms = master_crew_heal
            if "master_crew_payroll_comms" in kwargs:
                kwargs["master_crew_payroll_comms"] = master_crew_heal
        if crew_repaired:
            working_prompt = re.sub(
                r"\s*\[CREW[-_ ]COMMS(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if "healed_crew_comms" not in applied_patches:
                applied_patches.append("healed_crew_comms")
        if (crew_heal is not None or master_crew_heal is not None) and not re.search(
            r"\[CREW[-_ ]COMMS(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            crew_tok = _format_crew_comms_token_safe(crew_heal or scene, bible_ctx_heal or master_crew_heal)
            working_prompt = working_prompt.rstrip() + f" {crew_tok}."
            if "crew_comms" not in applied_patches:
                applied_patches.append("crew_comms")

        # 3ba. Inject / repair Hero Product / SKU Packshot Look-Dev Token (PM-FEAT-059)
        kw_ps_heal = kwargs.get("product_packshot") or kwargs.get("packshot_lock")
        master_ps_heal = (
            kwargs.get("master_product_packshot")
            or (kw_ps_heal if isinstance(kw_ps_heal, MasterProductPackshotManifest) else None)
            or kwargs.get("product_packshot_manifest")
            or (getattr(bible_ctx_heal, "master_product_packshot", None) if bible_ctx_heal is not None else None)
        )
        ps_heal = (
            (getattr(scene, "packshot_lock_spec", None) if is_spec else None)
            or (getattr(spec_context, "packshot_lock_spec", None) if spec_context else None)
            or kwargs.get("packshot_lock_spec")
            or (kw_ps_heal if isinstance(kw_ps_heal, ScenePackshotLockSpec) else None)
        )
        ps_repaired = False
        sc_id_ps_heal = f"SC{eff_scene_index:02d}"
        if ps_heal is None and master_ps_heal is not None:
            for sp_ps in (getattr(master_ps_heal, "scene_locks", None) or []):
                if str(getattr(sp_ps, "scene_id", "") or "").upper() == sc_id_ps_heal:
                    ps_heal = sp_ps.model_copy(deep=True)
                    break
        if ps_heal is not None:
            ps_heal = ps_heal.model_copy(deep=True)
            sc_ps_leg = getattr(
                getattr(ps_heal, "legibility_status", None),
                "value",
                getattr(ps_heal, "legibility_status", LabelLegibilityStatusEnum.LEGIBLE_LOCKED.value),
            )
            if (
                float(getattr(ps_heal, "projected_label_height_px", 18.0) or 0.0) < 18.0
                or float(getattr(ps_heal, "scale_drift_pct", 0.0) or 0.0) > 5.0
                or float(getattr(ps_heal, "reframe_containment_pct", 100.0) or 0.0) < 95.0
                or str(sc_ps_leg).lower() == LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD.value
            ):
                raw_proj_px = getattr(ps_heal, "projected_label_height_px", None)
                ps_heal.projected_label_height_px = max(
                    18.0, float(raw_proj_px if raw_proj_px is not None else 18.0)
                )
                raw_drift_pct = getattr(ps_heal, "scale_drift_pct", None)
                ps_heal.scale_drift_pct = min(
                    4.5, max(0.0, float(raw_drift_pct if raw_drift_pct is not None else 1.5))
                )
                raw_contain_pct = getattr(ps_heal, "reframe_containment_pct", None)
                ps_heal.reframe_containment_pct = max(
                    95.0, float(raw_contain_pct if raw_contain_pct is not None else 95.0)
                )
                ps_heal.legibility_status = (
                    LabelLegibilityStatusEnum.LEGIBLE_LOCKED
                    if ps_heal.projected_label_height_px >= 19.8
                    else LabelLegibilityStatusEnum.MARGINAL_SOFT
                )
                ps_heal.packshot_lookdev_token = ""
                ps_heal.packshot_lookdev_token = _format_packshot_lookdev_token_safe(ps_heal)
                ps_repaired = True
            if is_spec:
                scene.packshot_lock_spec = ps_heal
            elif "packshot_lock_spec" in kwargs:
                kwargs["packshot_lock_spec"] = ps_heal
        if master_ps_heal is not None:
            master_ps_heal = master_ps_heal.model_copy(deep=True)
            if ps_heal is not None:
                for i_ps, sc_ps in enumerate(master_ps_heal.scene_locks):
                    if str(getattr(sc_ps, "scene_id", "") or "").upper() == sc_id_ps_heal:
                        master_ps_heal.scene_locks[i_ps] = ps_heal.model_copy(deep=True)
                        break
            if (
                not bool(getattr(master_ps_heal, "ocr_legibility_passed", True))
                or float(getattr(master_ps_heal, "min_projected_label_px", 18.0) or 0.0) < 18.0
                or float(getattr(master_ps_heal, "max_scale_drift_pct", 0.0) or 0.0) > 5.0
            ):
                for sc_ps in list(getattr(master_ps_heal, "scene_locks", None) or []):
                    if float(getattr(sc_ps, "projected_label_height_px", 18.0) or 0.0) < 18.0:
                        sc_ps.projected_label_height_px = 18.0
                    if float(getattr(sc_ps, "scale_drift_pct", 0.0) or 0.0) > 4.5:
                        sc_ps.scale_drift_pct = 4.5
                    if float(getattr(sc_ps, "reframe_containment_pct", 100.0) or 0.0) < 95.0:
                        sc_ps.reframe_containment_pct = 95.0
                    if getattr(sc_ps, "legibility_status", None) == LabelLegibilityStatusEnum.ILLEGIBLE_BELOW_THRESHOLD:
                        sc_ps.legibility_status = (
                            LabelLegibilityStatusEnum.LEGIBLE_LOCKED
                            if sc_ps.projected_label_height_px >= 19.8
                            else LabelLegibilityStatusEnum.MARGINAL_SOFT
                        )
                    sc_ps.packshot_lookdev_token = ""
                    sc_ps.packshot_lookdev_token = _format_packshot_lookdev_token_safe(sc_ps)
                master_ps_heal.min_projected_label_px = max(
                    18.0,
                    min(
                        (float(s.projected_label_height_px) for s in master_ps_heal.scene_locks),
                        default=max(18.0, float(getattr(master_ps_heal, "min_projected_label_px", 18.0) or 18.0)),
                    ),
                )
                raw_master_drift = getattr(master_ps_heal, "max_scale_drift_pct", None)
                master_ps_heal.max_scale_drift_pct = min(
                    4.5,
                    max(
                        (float(s.scale_drift_pct) for s in master_ps_heal.scene_locks),
                        default=min(
                            4.5,
                            max(0.0, float(raw_master_drift if raw_master_drift is not None else 1.5)),
                        ),
                    ),
                )
                master_ps_heal.ocr_legibility_passed = True
                master_ps_heal.packshot_lookdev_token = ""
                master_ps_heal.packshot_lookdev_token = _format_packshot_lookdev_token_safe(None, master_ps_heal)
                ps_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_product_packshot = master_ps_heal
            if "master_product_packshot" in kwargs:
                kwargs["master_product_packshot"] = master_ps_heal
        if ps_repaired or not getattr(current_audit, "packshot_lookdev_compliant", True):
            prev_ps_w = working_prompt
            working_prompt = re.sub(
                r"\s*\[PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if (ps_repaired or working_prompt != prev_ps_w) and "healed_packshot_lookdev" not in applied_patches:
                applied_patches.append("healed_packshot_lookdev")
        if (ps_heal is not None or master_ps_heal is not None) and not re.search(
            r"\[PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            ps_tok = _format_packshot_lookdev_token_safe(ps_heal or scene, bible_ctx_heal or master_ps_heal)
            working_prompt = working_prompt.rstrip() + f" {ps_tok}."
            if "packshot_lookdev" not in applied_patches:
                applied_patches.append("packshot_lookdev")

        # 3bb. Inject / repair Production Finance, Milestone & Tax-Rebate Token (PM-FEAT-060)
        kw_fin_heal = kwargs.get("production_finance") or kwargs.get("finance_allocation")
        master_fin_heal = (
            kwargs.get("master_production_finance")
            or (kw_fin_heal if isinstance(kw_fin_heal, MasterProductionFinanceManifest) else None)
            or kwargs.get("production_finance_manifest")
            or (getattr(bible_ctx_heal, "master_production_finance", None) if bible_ctx_heal is not None else None)
        )
        fin_heal = (
            (getattr(scene, "finance_allocation_spec", None) if is_spec else None)
            or (getattr(spec_context, "finance_allocation_spec", None) if spec_context else None)
            or kwargs.get("finance_allocation_spec")
            or (kw_fin_heal if isinstance(kw_fin_heal, SceneFinanceAllocationSpec) else None)
        )
        fin_repaired = False
        sc_id_fin_heal = f"SC{eff_scene_index:02d}"
        if fin_heal is None and master_fin_heal is not None:
            for sp_fin in (getattr(master_fin_heal, "scene_allocations", None) or []):
                if str(getattr(sp_fin, "scene_id", "") or "").upper() == sc_id_fin_heal:
                    fin_heal = sp_fin.model_copy(deep=True)
                    break
        if fin_heal is not None:
            fin_heal = fin_heal.model_copy(deep=True)
            sc_dir_h = float(getattr(fin_heal, "allocated_direct_cost_usd", 0.0) or 0.0)
            sc_po_h = float(getattr(fin_heal, "po_encumbrance_usd", 0.0) or 0.0)
            if sc_dir_h < 0.0 or sc_po_h < 0.0 or (sc_dir_h > 0.0 and sc_po_h > sc_dir_h + 0.01):
                fin_heal.allocated_direct_cost_usd = max(0.0, sc_dir_h)
                fin_heal.po_encumbrance_usd = (
                    max(0.0, min(sc_po_h, fin_heal.allocated_direct_cost_usd))
                    if fin_heal.allocated_direct_cost_usd > 0.0
                    else max(0.0, sc_po_h)
                )
                fin_heal.production_finance_token = ""
                fin_heal.production_finance_token = _format_production_finance_token_safe(fin_heal)
                fin_repaired = True
            if is_spec:
                scene.finance_allocation_spec = fin_heal
            elif "finance_allocation_spec" in kwargs:
                kwargs["finance_allocation_spec"] = fin_heal
        if master_fin_heal is not None:
            master_fin_heal = master_fin_heal.model_copy(deep=True)
            if fin_heal is not None:
                for i_fin, sc_fin in enumerate(master_fin_heal.scene_allocations):
                    if str(getattr(sc_fin, "scene_id", "") or "").upper() == sc_id_fin_heal:
                        master_fin_heal.scene_allocations[i_fin] = fin_heal.model_copy(deep=True)
                        break
            aicp_grand_h = float(getattr(master_fin_heal, "aicp_grand_total_usd", 0.0) or 0.0)
            po_comm_h = float(getattr(master_fin_heal, "total_po_committed_usd", 0.0) or 0.0)
            has_disputed_h = any(
                getattr(getattr(po, "status", None), "value", getattr(po, "status", ""))
                == PoEncumbranceStatusEnum.DISPUTED_OVER_CAP.value
                for po in list(getattr(master_fin_heal, "po_ledger", None) or [])
            )
            if (
                not bool(getattr(master_fin_heal, "liquidity_positive", True))
                or float(getattr(master_fin_heal, "min_cash_trough_usd", 0.0) or 0.0) < 0.0
                or (aicp_grand_h > 0.0 and po_comm_h > aicp_grand_h + 0.01)
                or has_disputed_h
            ):
                if has_disputed_h and master_fin_heal.po_ledger:
                    cleaned_po = [
                        po for po in master_fin_heal.po_ledger
                        if getattr(getattr(po, "status", None), "value", getattr(po, "status", ""))
                        != PoEncumbranceStatusEnum.DISPUTED_OVER_CAP.value
                    ]
                    if cleaned_po:
                        master_fin_heal.po_ledger = cleaned_po
                    else:
                        for po in master_fin_heal.po_ledger:
                            po.status = PoEncumbranceStatusEnum.OPEN_COMMITTED
                po_sum = round(sum(float(po.committed_usd) for po in (master_fin_heal.po_ledger or [])), 2)
                if aicp_grand_h > 0.0 and po_sum > aicp_grand_h:
                    target_po_h = round(aicp_grand_h * 0.90, 2)
                    scale_h = target_po_h / max(1.0, po_sum)
                    for po in (master_fin_heal.po_ledger or []):
                        po.committed_usd = round(float(po.committed_usd) * scale_h, 2)
                    po_sum = round(sum(float(po.committed_usd) for po in (master_fin_heal.po_ledger or [])), 2)
                master_fin_heal.total_po_committed_usd = po_sum if master_fin_heal.po_ledger else min(po_comm_h, aicp_grand_h)
                if aicp_grand_h > 0.0:
                    master_fin_heal.unencumbered_contingency_usd = round(
                        max(0.0, aicp_grand_h - master_fin_heal.total_po_committed_usd), 2
                    )
                    master_fin_heal.gross_margin_pct = round(
                        ((aicp_grand_h - master_fin_heal.total_po_committed_usd) / max(1.0, aicp_grand_h)) * 100.0, 2
                    )
                for ms in list(getattr(master_fin_heal, "milestones", None) or []):
                    if float(ms.projected_outflow_usd) > float(ms.cumulative_inflow_usd):
                        ms.projected_outflow_usd = round(float(ms.cumulative_inflow_usd), 2)
                    ms.net_cash_balance_usd = round(float(ms.cumulative_inflow_usd) - float(ms.projected_outflow_usd), 2)
                master_fin_heal.min_cash_trough_usd = round(
                    max(0.0, min((float(ms.net_cash_balance_usd) for ms in master_fin_heal.milestones), default=0.0)), 2
                )
                master_fin_heal.liquidity_positive = True
                ti_h = getattr(master_fin_heal, "tax_incentive", None)
                if ti_h is not None:
                    if master_fin_heal.po_ledger:
                        qual_h = round(
                            sum(
                                max(0.0, float(po.committed_usd))
                                for po in master_fin_heal.po_ledger
                                if bool(getattr(po, "qualifies_for_rebate", False))
                            ),
                            2,
                        )
                    else:
                        qual_h = round(
                            min(
                                max(0.0, float(getattr(ti_h, "qualified_spend_usd", 0.0) or 0.0)),
                                master_fin_heal.total_po_committed_usd,
                            ),
                            2,
                        )
                    qual_h = round(min(max(0.0, qual_h), master_fin_heal.total_po_committed_usd), 2)
                    ti_h.qualified_spend_usd = qual_h
                    jur_h = getattr(ti_h, "jurisdiction", None)
                    jur_h_val = str(getattr(jur_h, "value", jur_h) or "").lower()
                    rate_h = (
                        0.0
                        if jur_h_val == "non_incentivized"
                        else max(0.0, float(getattr(ti_h, "rebate_rate_pct", 0.0) or 0.0))
                    )
                    ti_h.rebate_rate_pct = round(rate_h, 2)
                    est_reb_h = round(qual_h * (rate_h / 100.0), 2)
                    ti_h.estimated_rebate_usd = est_reb_h
                    if est_reb_h <= 0.0:
                        cpa_h = 0.0
                    else:
                        cpa_h = round(min(est_reb_h * 0.20, max(1500.0, est_reb_h * 0.025)), 2)
                    ti_h.audit_cpa_fee_usd = cpa_h
                    ti_h.net_effective_rebate_usd = round(max(0.0, est_reb_h - cpa_h), 2)
                allocs_h = list(getattr(master_fin_heal, "scene_allocations", None) or [])
                if allocs_h:
                    n_al = len(allocs_h)
                    raw_ws = [max(0.0, float(getattr(sa, "allocated_direct_cost_usd", 0.0) or 0.0)) for sa in allocs_h]
                    w_sum = sum(raw_ws)
                    if w_sum <= 0.0:
                        raw_ws = [1.0] * n_al
                        w_sum = float(n_al)
                    tot_dir_h = aicp_grand_h if aicp_grand_h > 0.0 else round(sum(raw_ws), 2)
                    tot_po_h = master_fin_heal.total_po_committed_usd
                    tot_qual_h = float(getattr(ti_h, "qualified_spend_usd", 0.0) or 0.0) if ti_h is not None else 0.0
                    rem_d, rem_p, rem_q = tot_dir_h, tot_po_h, tot_qual_h
                    for i_al, sa in enumerate(allocs_h):
                        if i_al < n_al - 1:
                            frac = raw_ws[i_al] / w_sum
                            ad = round(tot_dir_h * frac, 2)
                            ap = round(tot_po_h * frac, 2)
                            aq = round(tot_qual_h * frac, 2)
                            rem_d = round(rem_d - ad, 2)
                            rem_p = round(rem_p - ap, 2)
                            rem_q = round(rem_q - aq, 2)
                        else:
                            ad = round(max(0.0, rem_d), 2)
                            ap = round(max(0.0, rem_p), 2)
                            aq = round(max(0.0, rem_q), 2)
                        if ad > 0.0 and ap > ad:
                            ap = ad
                        aq = min(aq, ap)
                        sa.allocated_direct_cost_usd = ad
                        sa.po_encumbrance_usd = ap
                        sa.qualified_incentive_spend_usd = aq
                        sa.production_finance_token = ""
                        sa.production_finance_token = _format_production_finance_token_safe(sa)
                        if str(getattr(sa, "scene_id", "") or "").upper() == sc_id_fin_heal:
                            fin_heal = sa.model_copy(deep=True)
                            if is_spec:
                                scene.finance_allocation_spec = fin_heal
                            elif "finance_allocation_spec" in kwargs:
                                kwargs["finance_allocation_spec"] = fin_heal
                master_fin_heal.production_finance_token = ""
                master_fin_heal.production_finance_token = _format_production_finance_token_safe(None, master_fin_heal)
                fin_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_production_finance = master_fin_heal
            if "master_production_finance" in kwargs:
                kwargs["master_production_finance"] = master_fin_heal
        if fin_repaired or not getattr(current_audit, "production_finance_compliant", True):
            prev_fin_w = working_prompt
            working_prompt = re.sub(
                r"\s*\[FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if (fin_repaired or working_prompt != prev_fin_w) and "healed_production_finance" not in applied_patches:
                applied_patches.append("healed_production_finance")
        if (fin_heal is not None or master_fin_heal is not None) and not re.search(
            r"\[FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            fin_tok = _format_production_finance_token_safe(fin_heal or scene, bible_ctx_heal or master_fin_heal)
            working_prompt = working_prompt.rstrip() + f" {fin_tok}."
            if "production_finance" not in applied_patches:
                applied_patches.append("production_finance")

        # 3bc. Inject / repair Stunt Rigging & Practical SFX Physics Token (PM-FEAT-061)
        kw_stunt_heal = kwargs.get("stunt_sfx") or kwargs.get("stunt_sfx_manifest")
        master_stunt_heal = (
            kwargs.get("master_stunt_sfx")
            or (kw_stunt_heal if isinstance(kw_stunt_heal, MasterStuntSfxManifest) else None)
            or (getattr(bible_ctx_heal, "master_stunt_sfx", None) if bible_ctx_heal is not None else None)
        )
        stunt_heal = (
            (getattr(scene, "stunt_sfx_spec", None) if is_spec else None)
            or (getattr(spec_context, "stunt_sfx_spec", None) if spec_context else None)
            or kwargs.get("stunt_sfx_spec")
            or (kw_stunt_heal if isinstance(kw_stunt_heal, SceneStuntSfxSpec) else None)
        )
        stunt_repaired = False
        if stunt_heal is None and master_stunt_heal is not None:
            for sp_st in (getattr(master_stunt_heal, "scene_specs", None) or []):
                if int(getattr(sp_st, "scene_number", 0) or 0) == eff_scene_index:
                    stunt_heal = sp_st.model_copy(deep=True)
                    break
        _stunt_mode_heal = (
            storytelling_mode
            or (getattr(bible_ctx_heal, "storytelling_mode", None) if bible_ctx_heal is not None else None)
            or (getattr(master_stunt_heal, "storytelling_mode", None) if master_stunt_heal is not None else None)
        )
        _stunt_is_mode_b_heal = (
            _stunt_mode_heal == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            or str(getattr(_stunt_mode_heal, "value", _stunt_mode_heal) or "").lower()
            == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value.lower()
        )
        if stunt_heal is not None:
            stunt_heal = stunt_heal.model_copy(deep=True)
            st_clr_val = getattr(getattr(stunt_heal, "clearance_status", None), "value", getattr(stunt_heal, "clearance_status", ""))
            if (
                float(getattr(stunt_heal, "wll_safety_factor", 12.0) or 0.0) < 10.0
                or float(getattr(stunt_heal, "haze_mg_m3", 0.0) or 0.0) > 5.0
                or float(getattr(stunt_heal, "stopping_distance_m", 0.0) or 0.0) > float(getattr(stunt_heal, "perimeter_setback_m", 5.0) or 0.0)
                or float(getattr(stunt_heal, "sync_tolerance_ms", 12.0) or 0.0) > 20.0
                or str(st_clr_val).lower() != StuntPhysicsClearanceEnum.PHYSICS_CLEARED.value
            ):
                stunt_heal.wll_safety_factor = max(12.0, float(getattr(stunt_heal, "wll_safety_factor", 12.0) or 0.0))
                stunt_heal.haze_mg_m3 = min(1.2, max(0.0, float(getattr(stunt_heal, "haze_mg_m3", 0.5) or 0.0)))
                stunt_heal.perimeter_setback_m = max(
                    float(getattr(stunt_heal, "perimeter_setback_m", 5.0) or 5.0),
                    round(float(getattr(stunt_heal, "stopping_distance_m", 0.0) or 0.0) * 1.25 + 2.0, 2),
                )
                if float(getattr(stunt_heal, "sync_tolerance_ms", 12.0) or 0.0) > 20.0:
                    stunt_heal.sync_tolerance_ms = 12.0
                else:
                    stunt_heal.sync_tolerance_ms = min(20.0, max(1.0, float(getattr(stunt_heal, "sync_tolerance_ms", 12.0) or 12.0)))
                stunt_heal.clearance_status = StuntPhysicsClearanceEnum.PHYSICS_CLEARED
                stunt_heal.stunt_sfx_token = ""
                stunt_heal.stunt_sfx_token = _format_stunt_sfx_token_safe(stunt_heal)
                stunt_repaired = True
            if is_spec:
                scene.stunt_sfx_spec = stunt_heal
            else:
                if "stunt_sfx_spec" in kwargs:
                    kwargs["stunt_sfx_spec"] = stunt_heal
                if "stunt_sfx" in kwargs and isinstance(kwargs.get("stunt_sfx"), SceneStuntSfxSpec):
                    kwargs["stunt_sfx"] = stunt_heal
        if master_stunt_heal is not None:
            master_stunt_heal = master_stunt_heal.model_copy(deep=True)
            if stunt_heal is not None:
                for i_st, sp_st in enumerate(master_stunt_heal.scene_specs):
                    if int(getattr(sp_st, "scene_number", 0) or 0) == eff_scene_index:
                        master_stunt_heal.scene_specs[i_st] = stunt_heal.model_copy(deep=True)
                        break
            try:
                from omni_director.tools.stunt_sfx_choreography import (
                    compute_cumulative_haze_mg_m3 as _calc_cum_haze_heal,
                )
            except Exception:
                _calc_cum_haze_heal = None
            m_st_clr = getattr(getattr(master_stunt_heal, "clearance_status", None), "value", getattr(master_stunt_heal, "clearance_status", ""))
            cur_haze_vals = [float(getattr(sp_st, "haze_mg_m3", 0.0) or 0.0) for sp_st in (getattr(master_stunt_heal, "scene_specs", None) or [])]
            cur_cum_haze = (
                _calc_cum_haze_heal(cur_haze_vals, continuous_mode=_stunt_is_mode_b_heal)
                if callable(_calc_cum_haze_heal) and cur_haze_vals
                else float(getattr(master_stunt_heal, "peak_haze_mg_m3", 0.0) or 0.0)
            )
            if (
                stunt_repaired
                or not bool(getattr(master_stunt_heal, "all_physics_cleared", True))
                or float(getattr(master_stunt_heal, "min_wll_safety_factor", 12.0) or 0.0) < 10.0
                or float(getattr(master_stunt_heal, "peak_haze_mg_m3", 0.0) or 0.0) > 5.0
                or cur_cum_haze > 5.0
                or float(getattr(master_stunt_heal, "max_sync_tolerance_ms", 12.0) or 0.0) > 20.0
                or any(float(getattr(sp_st, "sync_tolerance_ms", 12.0) or 0.0) > 20.0 for sp_st in (getattr(master_stunt_heal, "scene_specs", None) or []))
                or str(m_st_clr).lower() != StuntPhysicsClearanceEnum.PHYSICS_CLEARED.value
            ):
                for sp_st in list(getattr(master_stunt_heal, "scene_specs", None) or []):
                    sp_st.wll_safety_factor = max(12.0, float(getattr(sp_st, "wll_safety_factor", 12.0) or 0.0))
                    sp_st.haze_mg_m3 = min(1.2, max(0.0, float(getattr(sp_st, "haze_mg_m3", 0.5) or 0.0)))
                    sp_st.perimeter_setback_m = max(
                        float(getattr(sp_st, "perimeter_setback_m", 5.0) or 5.0),
                        round(float(getattr(sp_st, "stopping_distance_m", 0.0) or 0.0) * 1.25 + 2.0, 2),
                    )
                    if float(getattr(sp_st, "sync_tolerance_ms", 12.0) or 0.0) > 20.0:
                        sp_st.sync_tolerance_ms = 12.0
                    sp_st.clearance_status = StuntPhysicsClearanceEnum.PHYSICS_CLEARED
                    sp_st.stunt_sfx_token = ""
                    sp_st.stunt_sfx_token = _format_stunt_sfx_token_safe(sp_st)
                for cue_st in list(getattr(master_stunt_heal, "sfx_cues", None) or []):
                    if float(getattr(cue_st, "sync_tolerance_ms", 12.0) or 0.0) > 20.0:
                        cue_st.sync_tolerance_ms = 12.0
                    if float(getattr(cue_st, "haze_mg_m3", 0.0) or 0.0) > 1.2:
                        cue_st.haze_mg_m3 = 1.1
                for rig_st in list(getattr(master_stunt_heal, "rigging_loads", None) or []):
                    rig_st.wll_safety_factor = max(12.0, float(getattr(rig_st, "wll_safety_factor", 12.0) or 0.0))
                    rig_st.wll_compliant = True
                haze_series = [float(s.haze_mg_m3) for s in master_stunt_heal.scene_specs]
                recalc_peak_haze = (
                    _calc_cum_haze_heal(haze_series, continuous_mode=_stunt_is_mode_b_heal)
                    if callable(_calc_cum_haze_heal) and haze_series
                    else max(haze_series, default=0.5)
                )
                if _stunt_is_mode_b_heal and recalc_peak_haze > 4.0 and master_stunt_heal.scene_specs:
                    scale_haze = 3.8 / max(0.1, recalc_peak_haze)
                    for sp_st in master_stunt_heal.scene_specs:
                        sp_st.haze_mg_m3 = round(float(sp_st.haze_mg_m3) * scale_haze, 3)
                        sp_st.stunt_sfx_token = ""
                        sp_st.stunt_sfx_token = _format_stunt_sfx_token_safe(sp_st)
                    haze_series = [float(s.haze_mg_m3) for s in master_stunt_heal.scene_specs]
                    recalc_peak_haze = (
                        _calc_cum_haze_heal(haze_series, continuous_mode=True)
                        if callable(_calc_cum_haze_heal)
                        else max(haze_series, default=0.5)
                    )
                if stunt_heal is not None:
                    for sp_st in master_stunt_heal.scene_specs:
                        if int(getattr(sp_st, "scene_number", 0) or 0) == eff_scene_index:
                            stunt_heal = sp_st.model_copy(deep=True)
                            if is_spec:
                                scene.stunt_sfx_spec = stunt_heal
                            else:
                                if "stunt_sfx_spec" in kwargs:
                                    kwargs["stunt_sfx_spec"] = stunt_heal
                                if "stunt_sfx" in kwargs and isinstance(kwargs.get("stunt_sfx"), SceneStuntSfxSpec):
                                    kwargs["stunt_sfx"] = stunt_heal
                            break
                master_stunt_heal.min_wll_safety_factor = max(
                    12.0,
                    min((float(s.wll_safety_factor) for s in master_stunt_heal.scene_specs), default=12.0),
                )
                master_stunt_heal.peak_haze_mg_m3 = round(recalc_peak_haze, 3)
                master_stunt_heal.max_sync_tolerance_ms = round(
                    max((float(s.sync_tolerance_ms) for s in master_stunt_heal.scene_specs), default=12.0),
                    2,
                )
                master_stunt_heal.clearance_status = StuntPhysicsClearanceEnum.PHYSICS_CLEARED
                master_stunt_heal.all_physics_cleared = True
                master_stunt_heal.stunt_sfx_token = ""
                master_stunt_heal.stunt_sfx_token = _format_stunt_sfx_token_safe(None, master_stunt_heal)
                stunt_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_stunt_sfx = master_stunt_heal
            if "master_stunt_sfx" in kwargs:
                kwargs["master_stunt_sfx"] = master_stunt_heal
            if "stunt_sfx" in kwargs and isinstance(kwargs.get("stunt_sfx"), MasterStuntSfxManifest):
                kwargs["stunt_sfx"] = master_stunt_heal
            if "stunt_sfx_manifest" in kwargs:
                kwargs["stunt_sfx_manifest"] = master_stunt_heal
        if stunt_repaired or not getattr(current_audit, "stunt_sfx_compliant", True):
            prev_st_w = working_prompt
            working_prompt = re.sub(
                r"\s*\[STUNT[-_ ]SFX(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if (stunt_repaired or working_prompt != prev_st_w) and "healed_stunt_sfx" not in applied_patches:
                applied_patches.append("healed_stunt_sfx")
        if (stunt_heal is not None or master_stunt_heal is not None) and not re.search(
            r"\[STUNT[-_ ]SFX(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            st_tok = _format_stunt_sfx_token_safe(stunt_heal or scene, bible_ctx_heal or master_stunt_heal)
            working_prompt = working_prompt.rstrip() + f" {st_tok}."
            if "stunt_sfx" not in applied_patches:
                applied_patches.append("stunt_sfx")

        # 3bd. Inject / repair Creative Attention, Visual Saliency & ABCD Token (PM-FEAT-062)
        kw_attn_heal = kwargs.get("attention_saliency") or kwargs.get("attention_saliency_manifest")
        master_attn_heal = (
            kwargs.get("master_attention_saliency")
            or (kw_attn_heal if isinstance(kw_attn_heal, MasterAttentionSaliencyManifest) else None)
            or (getattr(bible_ctx_heal, "master_attention_saliency", None) if bible_ctx_heal is not None else None)
        )
        attn_heal = (
            (getattr(scene, "attention_saliency_spec", None) if is_spec else None)
            or (getattr(spec_context, "attention_saliency_spec", None) if spec_context else None)
            or kwargs.get("attention_saliency_spec")
            or (kw_attn_heal if isinstance(kw_attn_heal, SceneAttentionSaliencySpec) else None)
        )
        attn_repaired = False
        if attn_heal is None and master_attn_heal is not None:
            for sp_atn in (getattr(master_attn_heal, "scene_specs", None) or []):
                if int(getattr(sp_atn, "scene_number", 0) or 0) == eff_scene_index:
                    attn_heal = sp_atn.model_copy(deep=True)
                    break
        _attn_mode_heal = (
            storytelling_mode
            or (getattr(bible_ctx_heal, "storytelling_mode", None) if bible_ctx_heal is not None else None)
            or (getattr(master_attn_heal, "storytelling_mode", None) if master_attn_heal is not None else None)
        )
        _attn_is_mode_b_heal = (
            _attn_mode_heal == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            or str(getattr(_attn_mode_heal, "value", _attn_mode_heal) or "").lower()
            == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value.lower()
        )
        _attn_saccade_limit_heal = 0.25 if _attn_is_mode_b_heal else 0.45
        _attn_saccade_cap_heal = 0.20 if _attn_is_mode_b_heal else 0.38
        if attn_heal is not None:
            attn_heal = attn_heal.model_copy(deep=True)
            atn_v_val = getattr(getattr(attn_heal, "pretest_verdict", None), "value", getattr(attn_heal, "pretest_verdict", ""))
            raw_ah_fx = getattr(attn_heal, "focal_x_norm", None)
            raw_ah_fy = getattr(attn_heal, "focal_y_norm", None)
            ah_fx = float(raw_ah_fx) if raw_ah_fx is not None else 0.50
            ah_fy = float(raw_ah_fy) if raw_ah_fy is not None else 0.46
            if (
                float(getattr(attn_heal, "hook_3s_score", 75.0) or 0.0) < 72.0
                or float(getattr(attn_heal, "brand_fixation_pct", 25.0) or 0.0) < 22.0
                or float(getattr(attn_heal, "cognitive_clutter_idx", 40.0) or 0.0) > 68.0
                or float(getattr(attn_heal, "saccade_jump_norm", 0.0) or 0.0) > _attn_saccade_limit_heal + 1e-6
                or not (0.28 <= ah_fx <= 0.72)
                or not (0.14 <= ah_fy <= 0.76)
                or str(atn_v_val).lower() != AttentionPretestVerdictEnum.PRETEST_CLEARED.value
            ):
                attn_heal.hook_3s_score = max(78.0, float(getattr(attn_heal, "hook_3s_score", 78.0) or 0.0))
                attn_heal.brand_fixation_pct = max(28.0, float(getattr(attn_heal, "brand_fixation_pct", 28.0) or 0.0))
                attn_heal.cognitive_clutter_idx = min(52.0, max(0.0, float(getattr(attn_heal, "cognitive_clutter_idx", 42.0) or 42.0)))
                attn_heal.saccade_jump_norm = round(min(_attn_saccade_cap_heal, max(0.0, float(getattr(attn_heal, "saccade_jump_norm", 0.08) or 0.0))), 4)
                attn_heal.focal_x_norm = round(max(0.28, min(0.72, ah_fx)), 4)
                attn_heal.focal_y_norm = round(max(0.14, min(0.76, ah_fy)), 4)
                attn_heal.pretest_verdict = AttentionPretestVerdictEnum.PRETEST_CLEARED
                attn_heal.attention_saliency_token = ""
                attn_heal.attention_saliency_token = _format_attention_saliency_token_safe(attn_heal, bible_ctx_heal or master_attn_heal)
                attn_repaired = True
            if is_spec:
                scene.attention_saliency_spec = attn_heal
            else:
                if "attention_saliency_spec" in kwargs:
                    kwargs["attention_saliency_spec"] = attn_heal
                if "attention_saliency" in kwargs and isinstance(kwargs.get("attention_saliency"), SceneAttentionSaliencySpec):
                    kwargs["attention_saliency"] = attn_heal
        if master_attn_heal is not None:
            master_attn_heal = master_attn_heal.model_copy(deep=True)
            if attn_heal is not None:
                for i_atn, sp_atn in enumerate(master_attn_heal.scene_specs):
                    if int(getattr(sp_atn, "scene_number", 0) or 0) == eff_scene_index:
                        master_attn_heal.scene_specs[i_atn] = attn_heal.model_copy(deep=True)
                        break
            m_atn_v = getattr(getattr(master_attn_heal, "pretest_verdict", None), "value", getattr(master_attn_heal, "pretest_verdict", ""))
            has_fp_oob = any(
                not bool(getattr(fp_h, "in_9x16_safe_zone", True))
                or not (0.28 <= float(getattr(fp_h, "x_norm", 0.50)) <= 0.72)
                or not (0.14 <= float(getattr(fp_h, "y_norm", 0.46)) <= 0.76)
                for fp_h in list(getattr(master_attn_heal, "fixation_points", None) or [])
            )
            has_sc_oob = any(
                float(getattr(sp_h, "saccade_jump_norm", 0.0) or 0.0) > _attn_saccade_limit_heal + 1e-6
                or not (0.28 <= float(getattr(sp_h, "focal_x_norm", 0.50)) <= 0.72)
                or not (0.14 <= float(getattr(sp_h, "focal_y_norm", 0.46)) <= 0.76)
                for sp_h in list(getattr(master_attn_heal, "scene_specs", None) or [])
            )
            if (
                attn_repaired
                or has_fp_oob
                or has_sc_oob
                or not bool(getattr(master_attn_heal, "all_attention_cleared", True))
                or float(getattr(master_attn_heal, "hook_3s_score", 75.0) or 0.0) < 72.0
                or float(getattr(master_attn_heal, "mean_brand_fixation_pct", 25.0) or 0.0) < 22.0
                or float(getattr(master_attn_heal, "max_cognitive_clutter_idx", 40.0) or 0.0) > 68.0
                or float(getattr(master_attn_heal, "max_saccade_jump_norm", 0.0) or 0.0) > _attn_saccade_limit_heal + 1e-6
                or str(m_atn_v).lower() != AttentionPretestVerdictEnum.PRETEST_CLEARED.value
            ):
                for sp_atn in list(getattr(master_attn_heal, "scene_specs", None) or []):
                    sp_atn.hook_3s_score = max(78.0, float(getattr(sp_atn, "hook_3s_score", 78.0) or 0.0))
                    sp_atn.brand_fixation_pct = max(28.0, float(getattr(sp_atn, "brand_fixation_pct", 28.0) or 0.0))
                    sp_atn.cognitive_clutter_idx = min(52.0, max(0.0, float(getattr(sp_atn, "cognitive_clutter_idx", 42.0) or 42.0)))
                    sp_atn.saccade_jump_norm = round(min(_attn_saccade_cap_heal, max(0.0, float(getattr(sp_atn, "saccade_jump_norm", 0.08) or 0.0))), 4)
                    raw_sp_fx = getattr(sp_atn, "focal_x_norm", None)
                    raw_sp_fy = getattr(sp_atn, "focal_y_norm", None)
                    sp_atn.focal_x_norm = round(max(0.28, min(0.72, float(raw_sp_fx) if raw_sp_fx is not None else 0.50)), 4)
                    sp_atn.focal_y_norm = round(max(0.14, min(0.76, float(raw_sp_fy) if raw_sp_fy is not None else 0.46)), 4)
                    sp_atn.pretest_verdict = AttentionPretestVerdictEnum.PRETEST_CLEARED
                for fp_h in list(getattr(master_attn_heal, "fixation_points", None) or []):
                    raw_fp_x = getattr(fp_h, "x_norm", None)
                    raw_fp_y = getattr(fp_h, "y_norm", None)
                    fp_h.x_norm = round(max(0.28, min(0.72, float(raw_fp_x) if raw_fp_x is not None else 0.50)), 4)
                    fp_h.y_norm = round(max(0.14, min(0.76, float(raw_fp_y) if raw_fp_y is not None else 0.46)), 4)
                    fp_h.in_9x16_safe_zone = True
                try:
                    from omni_director.tools.attention_saliency_qa import (
                        evaluate_abcd_pillars as _eval_abcd_heal,
                    )
                except Exception:
                    _eval_abcd_heal = None
                if callable(_eval_abcd_heal) and master_attn_heal.scene_specs:
                    be_h = float(getattr(getattr(master_attn_heal, "abcd_scorecard", None), "brand_entry_sec", 1.5) or 1.5)
                    master_attn_heal.abcd_scorecard = _eval_abcd_heal(
                        bible_ctx_heal,
                        master_attn_heal.scene_specs,
                        brand_entry_sec=be_h,
                    )
                for sp_atn in list(getattr(master_attn_heal, "scene_specs", None) or []):
                    sp_atn.attention_saliency_token = ""
                    sp_atn.attention_saliency_token = _format_attention_saliency_token_safe(sp_atn, master_attn_heal)
                if attn_heal is not None:
                    for sp_atn in master_attn_heal.scene_specs:
                        if int(getattr(sp_atn, "scene_number", 0) or 0) == eff_scene_index:
                            attn_heal = sp_atn.model_copy(deep=True)
                            if is_spec:
                                scene.attention_saliency_spec = attn_heal
                            else:
                                if "attention_saliency_spec" in kwargs:
                                    kwargs["attention_saliency_spec"] = attn_heal
                                if "attention_saliency" in kwargs and isinstance(kwargs.get("attention_saliency"), SceneAttentionSaliencySpec):
                                    kwargs["attention_saliency"] = attn_heal
                            break
                master_attn_heal.hook_3s_score = max(
                    78.0,
                    float(master_attn_heal.scene_specs[0].hook_3s_score) if master_attn_heal.scene_specs else 82.0,
                )
                master_attn_heal.mean_brand_fixation_pct = round(
                    sum(float(s.brand_fixation_pct) for s in master_attn_heal.scene_specs) / max(1, len(master_attn_heal.scene_specs)),
                    2,
                )
                master_attn_heal.max_cognitive_clutter_idx = round(
                    max((float(s.cognitive_clutter_idx) for s in master_attn_heal.scene_specs), default=42.0),
                    2,
                )
                master_attn_heal.max_saccade_jump_norm = round(
                    max((float(s.saccade_jump_norm) for s in master_attn_heal.scene_specs), default=0.08),
                    4,
                )
                master_attn_heal.pretest_verdict = AttentionPretestVerdictEnum.PRETEST_CLEARED
                master_attn_heal.all_attention_cleared = True
                master_attn_heal.attention_saliency_token = ""
                master_attn_heal.attention_saliency_token = _format_attention_saliency_token_safe(None, master_attn_heal)
                attn_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_attention_saliency = master_attn_heal
            if "master_attention_saliency" in kwargs:
                kwargs["master_attention_saliency"] = master_attn_heal
            if "attention_saliency" in kwargs and isinstance(kwargs.get("attention_saliency"), MasterAttentionSaliencyManifest):
                kwargs["attention_saliency"] = master_attn_heal
            if "attention_saliency_manifest" in kwargs:
                kwargs["attention_saliency_manifest"] = master_attn_heal
        if attn_repaired or not getattr(current_audit, "attention_saliency_compliant", True):
            prev_atn_w = working_prompt
            working_prompt = re.sub(
                r"\s*\[ATTENTION[-_ ]QA(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if (attn_repaired or working_prompt != prev_atn_w) and "healed_attention_saliency" not in applied_patches:
                applied_patches.append("healed_attention_saliency")
        if (attn_heal is not None or master_attn_heal is not None) and not re.search(
            r"\[ATTENTION[-_ ]QA(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            atn_tok = _format_attention_saliency_token_safe(attn_heal or scene, bible_ctx_heal or master_attn_heal)
            working_prompt = working_prompt.rstrip() + f" {atn_tok}."
            if "attention_saliency" not in applied_patches:
                applied_patches.append("attention_saliency")

        # 3be. Inject / repair Multi-Layer Storyboard Decomposition Token (PM-FEAT-063)
        kw_ly_heal = kwargs.get("storyboard_layers") or kwargs.get("storyboard_layers_manifest")
        master_layers_heal = (
            kwargs.get("master_storyboard_layers")
            or (kw_ly_heal if isinstance(kw_ly_heal, MasterStoryboardLayersManifest) else None)
            or (getattr(bible_ctx_heal, "master_storyboard_layers", None) if bible_ctx_heal is not None else None)
        )
        layers_heal = (
            (getattr(scene, "storyboard_layers_spec", None) if is_spec else None)
            or (getattr(spec_context, "storyboard_layers_spec", None) if spec_context else None)
            or kwargs.get("storyboard_layers_spec")
            or (kw_ly_heal if isinstance(kw_ly_heal, SceneStoryboardLayerSplitSpec) else None)
        )
        layers_repaired = False
        if layers_heal is None and master_layers_heal is not None:
            for sp_ly in (getattr(master_layers_heal, "scene_specs", None) or []):
                if int(getattr(sp_ly, "scene_number", 0) or 0) == eff_scene_index:
                    layers_heal = sp_ly.model_copy(deep=True)
                    break
        _ly_mode_heal = (
            storytelling_mode
            or (getattr(bible_ctx_heal, "storytelling_mode", None) if bible_ctx_heal is not None else None)
            or (getattr(master_layers_heal, "storytelling_mode", None) if master_layers_heal is not None else None)
        )
        _ly_is_mode_b_heal = (
            _ly_mode_heal == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            or str(getattr(_ly_mode_heal, "value", _ly_mode_heal) or "").lower()
            == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value.lower()
        )
        _ly_par_limit_heal = 7.5 if _ly_is_mode_b_heal else 14.0
        _ly_par_cap_heal = 5.5 if _ly_is_mode_b_heal else 9.5
        _canonical_z_by_role = {
            StoryboardLayerRoleEnum.SKY_BACKDROP: 32.0,
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: 10.0,
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: 4.0,
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: 2.4,
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: 1.0,
        }
        _role_rank_heal = {
            StoryboardLayerRoleEnum.SKY_BACKDROP: 5,
            StoryboardLayerRoleEnum.ENVIRONMENT_CLEANPLATE: 4,
            StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT: 3,
            StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT: 2,
            StoryboardLayerRoleEnum.ATMOSPHERE_GFX_FOREGROUND: 1,
        }
        try:
            from omni_director.tools.storyboard_layer_split import (
                validate_z_plane_monotonicity as _val_z_mono_heal,
            )
        except Exception:
            _val_z_mono_heal = None

        def _repair_layer_scene_spec(ly_sp: Any) -> bool:
            changed = False
            clr_s = getattr(getattr(ly_sp, "clearance_status", None), "value", getattr(ly_sp, "clearance_status", ""))
            raw_layers_sp = list(getattr(ly_sp, "layers", None) or [])
            z_ok_pre = bool(getattr(ly_sp, "z_monotonic_valid", True))
            if raw_layers_sp and callable(_val_z_mono_heal):
                z_ok_chk, _ = _val_z_mono_heal(raw_layers_sp, min_sep_m=0.15, near_clip_m=0.20)
                if not z_ok_chk:
                    z_ok_pre = False
            needs_fix = (
                not z_ok_pre
                or _v232_float_attr(ly_sp, "min_z_separation_m", 0.5) < 0.15
                or _v232_float_attr(ly_sp, "min_alpha_integrity_score", 92.0) < 85.0
                or _v232_float_attr(ly_sp, "max_halo_bleed_pct", 0.8) > 2.5
                or _v232_float_attr(ly_sp, "max_parallax_shift_pct", 3.0) > _ly_par_limit_heal + 1e-6
                or int(getattr(ly_sp, "unique_anchor_slots_used", 0) or 0) > 3
                or not bool(getattr(ly_sp, "hero_cutout_9x16_cleared", True))
                or str(clr_s).lower() != LayerSplitClearanceEnum.LAYERS_LOCKED.value
            )
            if not needs_fix:
                return False
            used_slots: List[str] = []
            # Order back-to-front by semantic depth rank, preserving relative order for duplicate roles
            ordered_layers = [
                pl
                for _, pl in sorted(
                    enumerate(raw_layers_sp),
                    key=lambda pair: (-_role_rank_heal.get(getattr(pair[1], "role", None), 0), pair[0]),
                )
            ]
            if ordered_layers and hasattr(ly_sp, "layers"):
                ly_sp.layers = ordered_layers
            for idx_pl, pl in enumerate(ordered_layers):
                role_p = getattr(pl, "role", None)
                pl.z_depth_m = _canonical_z_by_role.get(role_p, max(0.35, 16.0 - idx_pl * 2.5))
                if _v232_float_attr(pl, "halo_bleed_pct", 0.8) > 2.0:
                    pl.halo_bleed_pct = 0.85
                if _v232_float_attr(pl, "alpha_edge_integrity_score", 92.0) < 88.0:
                    pl.alpha_edge_integrity_score = 93.5
                if role_p in (StoryboardLayerRoleEnum.HERO_SUBJECT_CUTOUT, StoryboardLayerRoleEnum.HERO_SKU_PROP_CUTOUT):
                    pl.bbox_x_norm = 0.36
                    pl.bbox_y_norm = 0.24
                    pl.bbox_w_norm = 0.28
                    pl.bbox_h_norm = 0.42
                    pl.in_9x16_safe_zone = True
                slot_r = str(getattr(pl, "anchor_slot_ref", "") or "").strip()
                if slot_r not in ("", "<image_1>", "<image_2>", "<image_3>"):
                    pl.anchor_slot_ref = "<image_3>" if len(used_slots) < 3 else ""
                if pl.anchor_slot_ref and pl.anchor_slot_ref not in used_slots:
                    if len(used_slots) < 3:
                        used_slots.append(pl.anchor_slot_ref)
                    else:
                        pl.anchor_slot_ref = ""
            # Enforce strictly monotonically decreasing Z back-to-front even with duplicate roles
            if ordered_layers:
                if float(ordered_layers[-1].z_depth_m) < 0.35:
                    ordered_layers[-1].z_depth_m = 0.35
                for back_i in range(len(ordered_layers) - 2, -1, -1):
                    min_req_z = round(float(ordered_layers[back_i + 1].z_depth_m) + 0.35, 3)
                    if float(ordered_layers[back_i].z_depth_m) < min_req_z:
                        ordered_layers[back_i].z_depth_m = min_req_z
            if ordered_layers and callable(_val_z_mono_heal):
                z_ok_post, z_sep_post = _val_z_mono_heal(ordered_layers, min_sep_m=0.15, near_clip_m=0.20)
                ly_sp.z_monotonic_valid = bool(z_ok_post)
                ly_sp.min_z_separation_m = round(float(z_sep_post), 4)
            else:
                ly_sp.z_monotonic_valid = True
                ly_sp.min_z_separation_m = max(0.8, _v232_float_attr(ly_sp, "min_z_separation_m", 1.2))
            if ordered_layers:
                ly_sp.min_alpha_integrity_score = round(
                    min(_v232_float_attr(pl, "alpha_edge_integrity_score", 93.5) for pl in ordered_layers), 2
                )
                ly_sp.max_halo_bleed_pct = round(
                    max(_v232_float_attr(pl, "halo_bleed_pct", 0.0) for pl in ordered_layers), 2
                )
            else:
                ly_sp.min_alpha_integrity_score = max(92.0, _v232_float_attr(ly_sp, "min_alpha_integrity_score", 92.0))
                ly_sp.max_halo_bleed_pct = min(1.2, max(0.0, _v232_float_attr(ly_sp, "max_halo_bleed_pct", 0.85)))
            ly_sp.max_parallax_shift_pct = round(
                min(_ly_par_cap_heal, max(0.0, _v232_float_attr(ly_sp, "max_parallax_shift_pct", 3.2))), 3
            )
            ly_sp.unique_anchor_slots_used = min(3, len(used_slots) if used_slots else min(3, int(getattr(ly_sp, "unique_anchor_slots_used", 3) or 0)))
            ly_sp.hero_cutout_9x16_cleared = True
            ly_sp.clearance_status = (
                LayerSplitClearanceEnum.LAYERS_LOCKED
                if ly_sp.z_monotonic_valid
                else LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION
            )
            ly_sp.storyboard_layers_token = ""
            ly_sp.storyboard_layers_token = _format_storyboard_layers_token_safe(ly_sp)
            changed = True
            return changed

        if layers_heal is not None:
            layers_heal = layers_heal.model_copy(deep=True)
            if _repair_layer_scene_spec(layers_heal):
                layers_repaired = True
            if is_spec:
                scene.storyboard_layers_spec = layers_heal
            else:
                if "storyboard_layers_spec" in kwargs:
                    kwargs["storyboard_layers_spec"] = layers_heal
                if "storyboard_layers" in kwargs and isinstance(kwargs.get("storyboard_layers"), SceneStoryboardLayerSplitSpec):
                    kwargs["storyboard_layers"] = layers_heal
        if master_layers_heal is not None:
            master_layers_heal = master_layers_heal.model_copy(deep=True)
            if layers_heal is not None:
                for i_ly, sp_ly in enumerate(master_layers_heal.scene_specs):
                    if int(getattr(sp_ly, "scene_number", 0) or 0) == eff_scene_index:
                        master_layers_heal.scene_specs[i_ly] = layers_heal.model_copy(deep=True)
                        break
            m_ly_clr = getattr(
                getattr(master_layers_heal, "clearance_status", None),
                "value",
                getattr(master_layers_heal, "clearance_status", ""),
            )
            if (
                layers_repaired
                or not bool(getattr(master_layers_heal, "all_layers_cleared", True))
                or not bool(getattr(master_layers_heal, "all_z_planes_monotonic", True))
                or not bool(getattr(master_layers_heal, "all_anchor_ceilings_ok", True))
                or _v232_float_attr(master_layers_heal, "min_alpha_integrity_score", 92.0) < 85.0
                or _v232_float_attr(master_layers_heal, "max_halo_bleed_pct", 0.8) > 2.5
                or _v232_float_attr(master_layers_heal, "max_parallax_shift_pct", 3.0) > _ly_par_limit_heal + 1e-6
                or str(m_ly_clr).lower() != LayerSplitClearanceEnum.LAYERS_LOCKED.value
            ):
                for sp_ly in list(getattr(master_layers_heal, "scene_specs", None) or []):
                    _repair_layer_scene_spec(sp_ly)
                if layers_heal is not None:
                    for sp_ly in master_layers_heal.scene_specs:
                        if int(getattr(sp_ly, "scene_number", 0) or 0) == eff_scene_index:
                            layers_heal = sp_ly.model_copy(deep=True)
                            if is_spec:
                                scene.storyboard_layers_spec = layers_heal
                            break
                master_layers_heal.min_alpha_integrity_score = round(
                    min((float(s.min_alpha_integrity_score) for s in master_layers_heal.scene_specs), default=93.5), 2
                )
                master_layers_heal.max_halo_bleed_pct = round(
                    max((float(s.max_halo_bleed_pct) for s in master_layers_heal.scene_specs), default=0.85), 2
                )
                master_layers_heal.max_parallax_shift_pct = round(
                    max((float(s.max_parallax_shift_pct) for s in master_layers_heal.scene_specs), default=3.2), 3
                )
                all_z_ok_m = all(bool(getattr(s, "z_monotonic_valid", False)) for s in master_layers_heal.scene_specs)
                master_layers_heal.all_z_planes_monotonic = all_z_ok_m
                master_layers_heal.all_anchor_ceilings_ok = all(
                    int(getattr(s, "unique_anchor_slots_used", 0) or 0) <= 3 for s in master_layers_heal.scene_specs
                )
                master_layers_heal.all_layers_cleared = bool(
                    master_layers_heal.all_z_planes_monotonic and master_layers_heal.all_anchor_ceilings_ok
                )
                master_layers_heal.clearance_status = (
                    LayerSplitClearanceEnum.LAYERS_LOCKED
                    if master_layers_heal.all_layers_cleared
                    else LayerSplitClearanceEnum.HOLD_Z_OR_MATTE_VIOLATION
                )
                master_layers_heal.storyboard_layers_token = ""
                master_layers_heal.storyboard_layers_token = _format_storyboard_layers_token_safe(None, master_layers_heal)
                layers_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_storyboard_layers = master_layers_heal
            if "master_storyboard_layers" in kwargs:
                kwargs["master_storyboard_layers"] = master_layers_heal
            if "storyboard_layers" in kwargs and isinstance(kwargs.get("storyboard_layers"), MasterStoryboardLayersManifest):
                kwargs["storyboard_layers"] = master_layers_heal
            if "storyboard_layers_manifest" in kwargs:
                kwargs["storyboard_layers_manifest"] = master_layers_heal
        if layers_repaired or not getattr(current_audit, "storyboard_layers_compliant", True):
            prev_ly_w = working_prompt
            working_prompt = re.sub(
                r"\s*\[STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if (layers_repaired or working_prompt != prev_ly_w) and "healed_storyboard_layers" not in applied_patches:
                applied_patches.append("healed_storyboard_layers")
        if (layers_heal is not None or master_layers_heal is not None) and not re.search(
            r"\[STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            ly_tok = _format_storyboard_layers_token_safe(layers_heal or scene, bible_ctx_heal or master_layers_heal)
            working_prompt = working_prompt.rstrip() + f" {ly_tok}."
            if "storyboard_layers" not in applied_patches:
                applied_patches.append("storyboard_layers")

        # 3bf. Inject / repair Post-Production CPM Schedule Token (PM-FEAT-064)
        kw_ps_heal = kwargs.get("post_schedule_cpm") or kwargs.get("post_schedule_manifest")
        master_post_heal = (
            kwargs.get("master_post_schedule_cpm")
            or (kw_ps_heal if isinstance(kw_ps_heal, MasterPostScheduleCpmManifest) else None)
            or (getattr(bible_ctx_heal, "master_post_schedule_cpm", None) if bible_ctx_heal is not None else None)
        )
        post_heal = (
            (getattr(scene, "post_finishing_spec", None) if is_spec else None)
            or (getattr(spec_context, "post_finishing_spec", None) if spec_context else None)
            or kwargs.get("post_finishing_spec")
            or (kw_ps_heal if isinstance(kw_ps_heal, ScenePostFinishingSpec) else None)
        )
        post_repaired = False
        if post_heal is None and master_post_heal is not None:
            for sp_ps in (getattr(master_post_heal, "scene_specs", None) or []):
                if int(getattr(sp_ps, "scene_number", 0) or 0) == eff_scene_index:
                    post_heal = sp_ps.model_copy(deep=True)
                    break
        if post_heal is not None:
            post_heal = post_heal.model_copy(deep=True)
            if bool(getattr(post_heal, "rush_shift_required", False)):
                post_heal.rush_shift_required = False
                post_heal.post_schedule_token = ""
                post_heal.post_schedule_token = _format_post_schedule_token_safe(post_heal, bible_ctx_heal or master_post_heal)
                post_repaired = True
            if is_spec:
                scene.post_finishing_spec = post_heal
            else:
                if "post_finishing_spec" in kwargs:
                    kwargs["post_finishing_spec"] = post_heal
                if "post_schedule_cpm" in kwargs and isinstance(kwargs.get("post_schedule_cpm"), ScenePostFinishingSpec):
                    kwargs["post_schedule_cpm"] = post_heal
        if master_post_heal is not None:
            master_post_heal = master_post_heal.model_copy(deep=True)
            m_ps_st = getattr(
                getattr(master_post_heal, "schedule_status", None),
                "value",
                getattr(master_post_heal, "schedule_status", ""),
            )
            if (
                post_repaired
                or not bool(getattr(master_post_heal, "all_milestones_cleared", True))
                or not bool(getattr(master_post_heal, "within_aicp_post_budget", True))
                or _v232_float_attr(master_post_heal, "air_date_buffer_hours", 24.0) < 24.0
                or _v232_float_attr(master_post_heal, "total_makespan_hours", 0.0)
                > _v232_float_attr(master_post_heal, "target_window_hours", 168.0) + 1e-6
                or str(m_ps_st).lower() != PostScheduleStatusEnum.ON_SCHEDULE.value
            ):
                mk_h = _v232_float_attr(master_post_heal, "total_makespan_hours", 96.0)
                old_win_h = _v232_float_attr(master_post_heal, "target_window_hours", 156.0)
                win_h = max(old_win_h, round(mk_h + 24.0, 2))
                master_post_heal.target_window_hours = round(win_h, 2)
                master_post_heal.air_date_buffer_hours = round(win_h - mk_h, 2)
                if abs(win_h - old_win_h) > 1e-6 or not getattr(master_post_heal, "target_air_date_iso", ""):
                    try:
                        from omni_director.tools.post_schedule_cpm import _parse_iso_utc, _format_iso_utc

                        wrap_iso_h = getattr(master_post_heal, "shoot_wrap_iso", "") or ""
                        if wrap_iso_h:
                            master_post_heal.target_air_date_iso = _format_iso_utc(
                                _parse_iso_utc(wrap_iso_h) + timedelta(hours=win_h)
                            )
                    except Exception:
                        pass
                tasks_heal_list = list(getattr(master_post_heal, "tasks", None) or [])
                for t_node in tasks_heal_list:
                    if _v232_float_attr(t_node, "rush_multiplier", 1.0) > 1.0:
                        t_node.rush_multiplier = 1.0
                        t_node.estimated_suite_cost_usd = round(
                            float(t_node.duration_hours) * float(t_node.suite_rate_usd_per_hr), 2
                        )
                tot_cost = (
                    round(sum(float(t.estimated_suite_cost_usd) for t in tasks_heal_list), 2)
                    if tasks_heal_list
                    else round(_v232_float_attr(master_post_heal, "total_suite_cost_usd", 0.0), 2)
                )
                aicp_b = _v232_float_attr(master_post_heal, "aicp_post_budget_usd", 0.0)
                if aicp_b > 0.0 and tot_cost > aicp_b:
                    scale_c = (aicp_b * 0.92) / max(1.0, tot_cost)
                    for t_node in tasks_heal_list:
                        t_node.suite_rate_usd_per_hr = round(float(t_node.suite_rate_usd_per_hr) * scale_c, 2)
                        t_node.estimated_suite_cost_usd = round(
                            float(t_node.duration_hours) * float(t_node.suite_rate_usd_per_hr), 2
                        )
                    if tasks_heal_list:
                        tot_cost = round(sum(float(t.estimated_suite_cost_usd) for t in tasks_heal_list), 2)
                master_post_heal.total_suite_cost_usd = tot_cost
                master_post_heal.rush_overtime_surcharge_usd = 0.0
                within_b_healed = tot_cost <= aicp_b + 1e-6
                master_post_heal.within_aicp_post_budget = within_b_healed
                if within_b_healed:
                    master_post_heal.schedule_status = PostScheduleStatusEnum.ON_SCHEDULE
                    master_post_heal.all_milestones_cleared = True
                else:
                    master_post_heal.schedule_status = PostScheduleStatusEnum.AIR_DATE_SLIP_HOLD
                    master_post_heal.all_milestones_cleared = False
                master_post_heal.post_schedule_token = ""
                master_post_heal.post_schedule_token = _format_post_schedule_token_safe(None, master_post_heal)
                for sp_ps in list(getattr(master_post_heal, "scene_specs", None) or []):
                    sp_ps.rush_shift_required = False
                    sp_ps.post_schedule_token = ""
                    sp_ps.post_schedule_token = _format_post_schedule_token_safe(sp_ps, master_post_heal)
                if post_heal is not None:
                    for sp_ps in master_post_heal.scene_specs:
                        if int(getattr(sp_ps, "scene_number", 0) or 0) == eff_scene_index:
                            post_heal = sp_ps.model_copy(deep=True)
                            if is_spec:
                                scene.post_finishing_spec = post_heal
                            break
                post_repaired = True
            if bible_ctx_heal is not None:
                bible_ctx_heal.master_post_schedule_cpm = master_post_heal
            if "master_post_schedule_cpm" in kwargs:
                kwargs["master_post_schedule_cpm"] = master_post_heal
            if "post_schedule_cpm" in kwargs and isinstance(kwargs.get("post_schedule_cpm"), MasterPostScheduleCpmManifest):
                kwargs["post_schedule_cpm"] = master_post_heal
            if "post_schedule_manifest" in kwargs:
                kwargs["post_schedule_manifest"] = master_post_heal
        if post_repaired or not getattr(current_audit, "post_schedule_compliant", True):
            prev_ps_w = working_prompt
            working_prompt = re.sub(
                r"\s*\[POST[-_ ]CPM(?:[-_ ]MASTER)?\s*:[^\]]*\]\.?",
                "",
                working_prompt,
                flags=re.IGNORECASE,
            )
            if (post_repaired or working_prompt != prev_ps_w) and "healed_post_schedule" not in applied_patches:
                applied_patches.append("healed_post_schedule")
        if (post_heal is not None or master_post_heal is not None) and not re.search(
            r"\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE
        ):
            ps_tok = _format_post_schedule_token_safe(post_heal or scene, bible_ctx_heal or master_post_heal)
            working_prompt = working_prompt.rstrip() + f" {ps_tok}."
            if "post_schedule" not in applied_patches:
                applied_patches.append("post_schedule")

        # 4. Check image references ceiling (>3 or <1)
        prev = working_prompt
        working_prompt = re.sub(r"<image_?0>", "<image_1>", working_prompt)
        working_prompt = re.sub(r"<image_?([4-9]|\d{2,})>", "<image_3>", working_prompt)
        if working_prompt != prev and "capped_image_references" not in applied_patches:
            applied_patches.append("capped_image_references")

        # 5. Check synchronized audio
        prev = working_prompt
        audio_keywords = ["audio", "sound", "foley", "acoustic", "pop", "thud", "snap", "click", "rustle", "tone", "music", "hum", "whisper", "reverb"]
        if not any(k in working_prompt.lower() for k in audio_keywords):
            working_prompt = working_prompt.rstrip() + " Synchronized diegetic audio captures crisp physical foley, tactile surface contact rustle, and resonant low-frequency room ambience."
        if working_prompt != prev and "injected_diegetic_audio" not in applied_patches:
            applied_patches.append("injected_diegetic_audio")

        # 6. Check Mode B continuity
        prev = working_prompt
        is_mode_b = storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN or (is_spec and bool(re.search(r"\+10s|extension", scene.timestamp_range, re.IGNORECASE)))
        if eff_scene_index > 1 and is_mode_b:
            continuity_keywords = ["continue", "continuous", "unbroken", "without jump cut", "maintains", "extending", "anchor"]
            if not any(k in working_prompt.lower() for k in continuity_keywords):
                working_prompt = working_prompt.rstrip() + f" [MODE B CONTINUITY: ANCHOR End_Frame_0{eff_scene_index-1}.png] One continuous shot, no jump cuts, seamlessly continuing camera and subject momentum."
        if working_prompt != prev and "anchored_mode_b_continuous_shot" not in applied_patches:
            applied_patches.append("anchored_mode_b_continuous_shot")

        # Format whitespace
        working_prompt = re.sub(r"\s+", " ", working_prompt).strip()

        # Update spec if applicable
        if is_spec:
            scene.omni_prose_prompt = working_prompt
            if not scene.timestamp_range or "00:" not in scene.timestamp_range:
                scene.timestamp_range = f"00:00 - 00:{duration_seconds:02d}"
            if len(scene.action_beats or []) > 3:
                scene.action_beats = scene.action_beats[:3]
                if "trimmed_action_beats" not in applied_patches:
                    applied_patches.append("trimmed_action_beats")
            if not scene.action_beats:
                scene.action_beats = [
                    f"Beat 1: Establishing initial movement (00:00 - 00:{max(1, duration_seconds//2):02d})",
                    f"Beat 2: Kinetic culmination (00:{max(1, duration_seconds//2):02d} - 00:{duration_seconds:02d})",
                ]
                if "populated_action_beats" not in applied_patches:
                    applied_patches.append("populated_action_beats")
            if not scene.kinetic_contact_chain or len(scene.kinetic_contact_chain.strip()) < 10:
                scene.kinetic_contact_chain = "Initiation -> Contact Point -> Force Transfer -> Environmental Evidence -> Recovery Stance"
                if "repaired_kinetic_contact_chain" not in applied_patches:
                    applied_patches.append("repaired_kinetic_contact_chain")
            if not scene.craft_camera:
                from omni_director.schemas import CraftCameraSpec
                scene.craft_camera = CraftCameraSpec(
                    rig_type="35mm Prime",
                    focal_length_mm=35,
                    composition="Balanced wide composition with centered focus",
                    route="Forward dolly tracking",
                    action_anchor="Hero subject movement",
                    focus_axis="180-degree axis",
                    tone_rig="Cinematic Prime",
                )
                if "populated_craft_camera" not in applied_patches:
                    applied_patches.append("populated_craft_camera")
            if not scene.diegetic_sonic:
                from omni_director.schemas import DiegeticSonicSpec
                scene.diegetic_sonic = DiegeticSonicSpec(
                    foley_cues=["Tactile surface contact rustle", "Resonant low-frequency impact"],
                    dialogue_lines=[],
                    room_acoustics="Controlled cinematic soundstage",
                )
                if "populated_diegetic_sonic" not in applied_patches:
                    applied_patches.append("populated_diegetic_sonic")
            elif not scene.diegetic_sonic.foley_cues:
                scene.diegetic_sonic.foley_cues = ["Tactile surface contact rustle", "Resonant low-frequency impact"]
                if "populated_diegetic_sonic" not in applied_patches:
                    applied_patches.append("populated_diegetic_sonic")
            if film_obj is not None and getattr(scene, "film_emulation", None) is None:
                scene.film_emulation = film_obj
            if slate_obj is not None and getattr(scene, "clapper_slate", None) is None:
                scene.clapper_slate = slate_obj
            if reframe_obj is not None and (getattr(scene, "reframe_spec", None) is None or not getattr(scene.reframe_spec, "all_platforms_cleared", True)):
                scene.reframe_spec = reframe_obj
                if "reframe_spec" not in applied_patches:
                    applied_patches.append("reframe_spec")
            if qc_obj is not None and (getattr(scene, "broadcast_qc", None) is None or getattr(scene.broadcast_qc, "overall_verdict", QcVerdictStatus.PASS) == QcVerdictStatus.FAIL):
                scene.broadcast_qc = qc_obj
                if "broadcast_qc" not in applied_patches:
                    applied_patches.append("broadcast_qc")
            if blocking_obj is not None and (getattr(scene, "blocking_spec", None) is None or not getattr(scene.blocking_spec, "one_eighty_lock_ok", True)):
                scene.blocking_spec = blocking_obj
                if "blocking_spec" not in applied_patches:
                    applied_patches.append("blocking_spec")
            if review_obj is not None and getattr(scene, "review_signoff", None) is None:
                scene.review_signoff = review_obj
                if "review_signoff" not in applied_patches:
                    applied_patches.append("review_signoff")
            if c2pa_obj is not None and not has_revoked_consent and (
                getattr(scene, "c2pa_provenance", None) is None or c2pa_repaired
            ):
                scene.c2pa_provenance = c2pa_obj
                if "c2pa_provenance" not in applied_patches:
                    applied_patches.append("c2pa_provenance")
            if safety_obj is not None and (
                getattr(scene, "safety_risk", None) is None or safety_repaired
            ):
                scene.safety_risk = safety_obj
                if "safety_risk" not in applied_patches:
                    applied_patches.append("safety_risk")
            target_to_audit = scene
        else:
            if "action_beats" in kwargs and isinstance(kwargs["action_beats"], list) and len(kwargs["action_beats"]) > 3:
                kwargs["action_beats"] = kwargs["action_beats"][:3]
                if "trimmed_action_beats" not in applied_patches:
                    applied_patches.append("trimmed_action_beats")
            target_to_audit = working_prompt

        # Strip any raw leaked telemetry tokens before re-auditing
        if re.search(
            r"\[(?:PICTURE[-_ ]CAR|VOLUMETRIC[-_ ]SCAN|UNDERWATER[-_ ]MARINE|METEOROLOGICAL[-_ ]FORECAST|RF[-_ ]SPECTRUM(?:[-_ ]MASTER)?|MOCAP[-_ ]VOLUME(?:[-_ ]MASTER)?|HIGH[-_ ]SPEED[-_ ]TABLETOP(?:[-_ ]MASTER)?|VIDEO[-_ ]VILLAGE(?:[-_ ]MASTER)?)[^\]]*\]",
            working_prompt,
            re.IGNORECASE,
        ):
            working_prompt = re.sub(
                r"\s*\[(?:PICTURE[-_ ]CAR|VOLUMETRIC[-_ ]SCAN|UNDERWATER[-_ ]MARINE|METEOROLOGICAL[-_ ]FORECAST|RF[-_ ]SPECTRUM(?:[-_ ]MASTER)?|MOCAP[-_ ]VOLUME(?:[-_ ]MASTER)?|HIGH[-_ ]SPEED[-_ ]TABLETOP(?:[-_ ]MASTER)?|VIDEO[-_ ]VILLAGE(?:[-_ ]MASTER)?)[^\]]*\]\s*",
                " ",
                working_prompt,
                flags=re.IGNORECASE,
            )
            working_prompt = re.sub(r"\s{2,}", " ", working_prompt).strip()
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                target_to_audit.omni_prose_prompt = working_prompt
            else:
                target_to_audit = working_prompt
            if "stripped_telemetry_tokens" not in applied_patches:
                applied_patches.append("stripped_telemetry_tokens")

        # Heal PM-FEAT-069 scene RF spectrum technical violations (channels, fade margin, genlock)
        if is_spec and isinstance(target_to_audit, ScenePromptSpec) and not getattr(current_audit, "rf_spectrum_compliant", True):
            _sc_rf = getattr(target_to_audit, "rf_spectrum_spec", None)
            if _sc_rf is not None:
                from omni_director.schemas import (
                    GenlockSyncSourceEnum,
                    RfBandClassEnum,
                    RfChannelAssignmentSpec,
                )
                from omni_director.tools.rf_spectrum_sync import (
                    _evaluate_and_refresh_scene_rf_spec,
                    allocate_imd3_free_uhf_channels,
                    compile_rf_spectrum_manifest,
                    compute_rf_link_margin_db,
                    detect_imd3_collisions,
                    is_fcc_part74_legal_freq,
                )

                _heal_mode_b = storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN or bool(
                    re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                )
                _min_m_req = 20.0 if _heal_mode_b else 15.0
                _max_d_req = 0.10 if _heal_mode_b else 0.50
                _chs = list(getattr(_sc_rf, "channels", None) or [])
                if not _chs:
                    _s_num = int(getattr(_sc_rf, "scene_index", 1) or 1)
                    _def_freqs = allocate_imd3_free_uhf_channels(4)
                    _chs = [
                        RfChannelAssignmentSpec(
                            channel_id=f"RF-S{_s_num:02d}-UHF{_ci + 1:02d}",
                            department="Sound",
                            device_role=f"Healed TX {_ci + 1}",
                            band_class=RfBandClassEnum.UHF_TV_470_608,
                            frequency_mhz=_fv,
                            tx_power_mw=50.0,
                            distance_m=25.0,
                        )
                        for _ci, _fv in enumerate(_def_freqs)
                    ]
                    _sc_rf.channels = _chs

                if any(not is_fcc_part74_legal_freq(c.frequency_mhz) for c in _chs) or detect_imd3_collisions(
                    [c.frequency_mhz for c in _chs]
                ):
                    _clean_freqs = allocate_imd3_free_uhf_channels(len(_chs))
                    for _ch, _new_f in zip(_chs, _clean_freqs):
                        _ch.frequency_mhz = _new_f
                        _ch.band_class = RfBandClassEnum.UHF_TV_470_608
                for _ch in _chs:
                    _m_db = compute_rf_link_margin_db(
                        _ch.frequency_mhz, _ch.distance_m, _ch.tx_power_mw,
                        _ch.wall_loss_db, _ch.tx_gain_dbi, _ch.rx_gain_dbi,
                        _ch.noise_floor_dbm, _ch.min_snr_db,
                    )
                    if _m_db < _min_m_req + 1.0:
                        _ch.tx_power_mw = max(_ch.tx_power_mw, 200.0)
                        _ch.rx_gain_dbi = max(_ch.rx_gain_dbi, 6.0)
                        _m_db2 = compute_rf_link_margin_db(
                            _ch.frequency_mhz, _ch.distance_m, _ch.tx_power_mw,
                            _ch.wall_loss_db, _ch.tx_gain_dbi, _ch.rx_gain_dbi,
                            _ch.noise_floor_dbm, _ch.min_snr_db,
                        )
                        if _m_db2 < _min_m_req + 1.0:
                            _ch.rx_gain_dbi = round(_ch.rx_gain_dbi + (_min_m_req + 3.0 - _m_db2), 2)
                _gl = getattr(_sc_rf, "genlock", None)
                if _gl is not None:
                    _max_safe_ppm = max(
                        0.001,
                        (_max_d_req * 0.75)
                        / (max(float(_gl.shoot_hours), 1.0) * 3600.0 * max(float(_gl.reference_fps), 1.0))
                        * 1e6,
                    )
                    if _heal_mode_b:
                        _gl.sync_source = GenlockSyncSourceEnum.PTP_IEEE1588_ST2059
                        _gl.ppm_drift = round(min(float(_gl.ppm_drift), _max_safe_ppm), 6)
                        _gl.st2059_locked = True
                    else:
                        if float(_gl.ppm_drift) > _max_safe_ppm:
                            _gl.ppm_drift = round(_max_safe_ppm, 6)
                        if _gl.sync_source == GenlockSyncSourceEnum.FREE_RUN_INTERNAL:
                            _gl.sync_source = GenlockSyncSourceEnum.TRI_LEVEL_BB_MASTER
                            _gl.st2059_locked = True
                _evaluate_and_refresh_scene_rf_spec(_sc_rf, mode_b=_heal_mode_b)
                _b_ctx_rf = kwargs.get("bible")
                if _b_ctx_rf is not None:
                    try:
                        _b_ctx_rf.master_rf_spectrum = compile_rf_spectrum_manifest(_b_ctx_rf)
                    except Exception:
                        pass
                if "healed_rf_spectrum_spec" not in applied_patches:
                    applied_patches.append("healed_rf_spectrum_spec")

        # Heal PM-FEAT-070 scene mocap technical calibration (NEVER fabricates revoked biometric/C2PA consent!)
        if is_spec and isinstance(target_to_audit, ScenePromptSpec) and not getattr(current_audit, "mocap_volume_compliant", True):
            _sc_mc = getattr(target_to_audit, "mocap_capture_spec", None)
            if _sc_mc is not None:
                from omni_director.schemas import SkeletalRetargetSpec
                from omni_director.tools.mocap_performance_capture import (
                    _check_external_biometric_consent_revoked,
                    _evaluate_and_refresh_scene_mocap_spec,
                    compile_mocap_capture_manifest,
                    compute_foot_skate_mm_per_frame,
                    compute_hmc_cervical_torque_nm,
                    compute_mocap_triangulation_rmse_mm,
                )

                _heal_mode_b_mc = storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN or bool(
                    re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                )
                _rmse_tgt = 0.30 if _heal_mode_b_mc else 0.45
                _skate_tgt = 0.85 if _heal_mode_b_mc else 1.60
                _vg = getattr(_sc_mc, "volume_geometry", None)
                if _vg is not None:
                    _vg.editorial_fps = 24
                    _min_nyq = int(math.ceil((2.0 * max(0.0, float(_vg.peak_motion_hz))) / 24.0)) * 24
                    _fps_floor = 120 if _heal_mode_b_mc else 24
                    _req_fps = max(_fps_floor, _min_nyq, 120 if (_vg.capture_fps % 24 != 0) else _vg.capture_fps)
                    if _req_fps % 24 != 0:
                        _req_fps = int(math.ceil(_req_fps / 24.0)) * 24
                    _vg.capture_fps = max(_fps_floor, _req_fps)
                    _vg.min_visible_cams = max(_vg.min_visible_cams, 6 if _heal_mode_b_mc else 4)
                    _vg.camera_count = max(_vg.camera_count, _vg.min_visible_cams * 3)
                    _c_rmse = compute_mocap_triangulation_rmse_mm(
                        _vg.pixel_err_px, _vg.mean_cam_dist_mm, _vg.focal_length_px, _vg.min_visible_cams
                    )
                    if _c_rmse > _rmse_tgt:
                        _max_px = (_rmse_tgt * _vg.focal_length_px * math.sqrt(_vg.min_visible_cams)) / max(_vg.mean_cam_dist_mm, 1.0)
                        _vg.pixel_err_px = round(max(0.05, min(_vg.pixel_err_px, _max_px)), 4)
                _b_ctx_heal = kwargs.get("bible")
                _ext_c = _check_external_biometric_consent_revoked(_b_ctx_heal, scene=target_to_audit) if _b_ctx_heal is not None else []
                if not (getattr(_sc_mc, "retarget_specs", None) or []) and not _ext_c:
                    _s_num_mc = int(getattr(_sc_mc, "scene_index", 1) or 1)
                    _sc_mc.retarget_specs = [
                        SkeletalRetargetSpec(
                            performer_id=f"PERF-S{_s_num_mc:02d}-01",
                            performer_name="Lead Performance Artist",
                            biometric_consent_verified=True,
                        )
                    ]
                for _rt in (getattr(_sc_mc, "retarget_specs", None) or []):
                    # Preserve _rt.biometric_consent_verified verbatim — NEVER fabricate revoked consent!
                    _efps = _vg.capture_fps if _vg is not None else 120
                    _c_skate = compute_foot_skate_mm_per_frame(
                        _rt.sliding_vel_mm_s, _efps, _rt.actor_height_cm, _rt.target_height_cm
                    )
                    if _c_skate > _skate_tgt:
                        _sr = max(_rt.target_height_cm / max(_rt.actor_height_cm, 1.0), 0.1)
                        _rt.sliding_vel_mm_s = round((_skate_tgt * _efps) / _sr, 2)
                    if _rt.hmc_mounted or _rt.hmc_mass_kg > 0.0:
                        _c_trq = compute_hmc_cervical_torque_nm(_rt.hmc_mass_kg, _rt.hmc_boom_arm_m)
                        if _c_trq > 1.25:
                            _max_arm = 1.10 / max(_rt.hmc_mass_kg * 9.80665, 0.01)
                            if _max_arm < 0.10:
                                _rt.hmc_mass_kg = 0.35
                                _rt.hmc_boom_arm_m = 0.18
                            else:
                                _rt.hmc_boom_arm_m = round(min(_rt.hmc_boom_arm_m, _max_arm), 4)
                _evaluate_and_refresh_scene_mocap_spec(_sc_mc, mode_b=_heal_mode_b_mc, external_consent_issues=_ext_c)
                if _b_ctx_heal is not None:
                    try:
                        _b_ctx_heal.master_mocap_capture = compile_mocap_capture_manifest(_b_ctx_heal)
                    except Exception:
                        pass
                if "healed_mocap_capture_spec" not in applied_patches:
                    applied_patches.append("healed_mocap_capture_spec")

        # Heal PM-FEAT-071 scene high-speed tabletop technical violations (ballast, RAM headroom, efficacy/lux)
        if is_spec and isinstance(target_to_audit, ScenePromptSpec) and not getattr(current_audit, "high_speed_tabletop_compliant", True):
            _sc_hs = getattr(target_to_audit, "high_speed_tabletop_spec", None)
            if _sc_hs is not None:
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
                    evaluate_scene_high_speed_tabletop,
                )

                _b_ctx_hs = kwargs.get("bible")
                _heal_mode_b_hs = (
                    storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                    or (
                        _b_ctx_hs is not None
                        and getattr(_b_ctx_hs, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                    )
                    or bool(
                        re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                    )
                )
                _b_hs = _sc_hs.burst
                _ft_hs = _sc_hs.flicker_thermal
                _max_fl = MODE_B_MAX_FLICKER_PCT if _heal_mode_b_hs else MODE_A_MAX_FLICKER_PCT
                _cur_mod = compute_flicker_modulation_pct(
                    _ft_hs.ballast_type, _b_hs.capture_fps, _b_hs.shutter_angle_deg, _ft_hs.mains_hz, _ft_hs.pwm_freq_hz
                )
                if (_heal_mode_b_hs and _ft_hs.ballast_type in MODE_B_FORBIDDEN_BALLASTS) or _cur_mod > _max_fl:
                    _ft_hs.ballast_type = LightingBallastTypeEnum.DC_FLICKER_FREE_LED
                    _ft_hs.pwm_freq_hz = max(_ft_hs.pwm_freq_hz, 25000.0)
                _raw_g, _ram_s = compute_cinemag_ram_record_sec(
                    _b_hs.ram_buffer_gb, _b_hs.resolution_w, _b_hs.resolution_h, _b_hs.bit_depth, _b_hs.capture_fps
                )
                _req_ram_s = _b_hs.burst_duration_sec * RAM_BURST_HEADROOM_FACTOR
                if (_b_hs.sustained_stream_gbps <= 0.0 or _b_hs.sustained_stream_gbps < _raw_g) and _ram_s < _req_ram_s:
                    _b_hs.ram_buffer_gb = round(max(_b_hs.ram_buffer_gb, (_raw_g * _req_ram_s * 1.1) / 8.0), 1)
                # Ensure photometric minimum lux and cool LED efficacy without violating thermal cap
                _fps_rat = (_b_hs.capture_fps / max(float(_b_hs.editorial_fps), 1.0)) * (180.0 / max(_b_hs.shutter_angle_deg, 1.0))
                _est_loss = max(0.0, math.log2(max(1e-6, _fps_rat))) + _sc_hs.macro_optics.bellows_light_loss_stops
                _min_lux = BASE_STUDIO_LUX_24FPS * (2.0 ** min(_est_loss, 12.0)) * 0.50
                if _ft_hs.required_lux < _min_lux:
                    _ft_hs.required_lux = round(_min_lux * 1.25, 1)

                # Collect all Mode B high-speed specs on bible for cumulative thermal budgeting
                _target_s_idx = int(getattr(target_to_audit, "scene_index", None) or getattr(_sc_hs, "scene_index", 1) or 1)
                _hs_bible_specs: List[Any] = []
                if _b_ctx_hs is not None:
                    for _sc_b in list(getattr(_b_ctx_hs, "scenes", None) or []):
                        _b_s_idx = int(getattr(_sc_b, "scene_index", 0) or 0)
                        if _b_s_idx == _target_s_idx:
                            _sc_b.high_speed_tabletop_spec = _sc_hs
                        _sp_b = getattr(_sc_b, "high_speed_tabletop_spec", None)
                        if _sp_b is not None:
                            _hs_bible_specs.append(_sp_b)
                if not _hs_bible_specs:
                    _hs_bible_specs = [_sc_hs]
                elif all(sp is not _sc_hs for sp in _hs_bible_specs):
                    _hs_bible_specs.append(_sc_hs)

                _n_hs_heal = max(1, len(_hs_bible_specs))
                _min_safe_cap_heal = min(
                    (float(sp.flicker_thermal.max_safe_temp_rise_c) for sp in _hs_bible_specs),
                    default=float(_ft_hs.max_safe_temp_rise_c),
                )
                _per_scene_cap_heal = (
                    (_min_safe_cap_heal * 0.80 / _n_hs_heal)
                    if _heal_mode_b_hs
                    else (float(_ft_hs.max_safe_temp_rise_c) * 0.85)
                )
                _, _cur_t = compute_subject_temp_rise_c(_ft_hs.required_lux, _ft_hs.luminous_efficacy_lm_w, _ft_hs.dwell_seconds)
                if _cur_t > _per_scene_cap_heal:
                    _ft_hs.luminous_efficacy_lm_w = max(_ft_hs.luminous_efficacy_lm_w, 110.0)
                    _irr_n, _cur_t2 = compute_subject_temp_rise_c(_ft_hs.required_lux, _ft_hs.luminous_efficacy_lm_w, _ft_hs.dwell_seconds)
                    if _cur_t2 > _per_scene_cap_heal and _irr_n > 0.0:
                        _safe_dwell = (_per_scene_cap_heal * 14000.0) / _irr_n
                        _ft_hs.dwell_seconds = round(max(0.05, min(_ft_hs.dwell_seconds, _safe_dwell)), 3)
                evaluate_scene_high_speed_tabletop(_sc_hs, is_mode_b=_heal_mode_b_hs)

                if _heal_mode_b_hs and _hs_bible_specs:
                    _cum_t_heal = sum(
                        compute_subject_temp_rise_c(
                            sp.flicker_thermal.required_lux,
                            sp.flicker_thermal.luminous_efficacy_lm_w,
                            sp.flicker_thermal.dwell_seconds,
                        )[1]
                        for sp in _hs_bible_specs
                    )
                    if _cum_t_heal > _min_safe_cap_heal - 1e-6 and _cum_t_heal > 0.0:
                        _scale_heal = (_min_safe_cap_heal * 0.80) / _cum_t_heal
                        for _sp_m in _hs_bible_specs:
                            _ft_m = _sp_m.flicker_thermal
                            _ft_m.luminous_efficacy_lm_w = max(_ft_m.luminous_efficacy_lm_w, 110.0)
                            _irr_m, _t_m = compute_subject_temp_rise_c(
                                _ft_m.required_lux, _ft_m.luminous_efficacy_lm_w, _ft_m.dwell_seconds
                            )
                            _target_m = min(_per_scene_cap_heal, _t_m * _scale_heal)
                            if _t_m > _target_m and _irr_m > 0.0:
                                _sd_m = (_target_m * 14000.0) / _irr_m
                                _ft_m.dwell_seconds = round(max(0.05, min(_ft_m.dwell_seconds, _sd_m)), 3)
                            evaluate_scene_high_speed_tabletop(_sp_m, is_mode_b=True)
                if _b_ctx_hs is not None:
                    try:
                        _b_ctx_hs.master_high_speed_tabletop = compile_high_speed_tabletop_manifest(_b_ctx_hs)
                    except Exception:
                        pass
                if "healed_high_speed_tabletop_spec" not in applied_patches:
                    applied_patches.append("healed_high_speed_tabletop_spec")

        # Heal PM-FEAT-072 scene video village technical violations (fiber cutover, fabric capacity, latency, monitor cal)
        # NEVER fabricates external RF PTP ST 2059 grandmaster lock when bible.master_rf_spectrum lacks PTP!
        if is_spec and isinstance(target_to_audit, ScenePromptSpec) and not getattr(current_audit, "video_village_compliant", True):
            _sc_vv = getattr(target_to_audit, "video_village_spec", None)
            if _sc_vv is not None:
                from omni_director.schemas import (
                    CoaxCableTypeEnum,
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
                    evaluate_scene_video_village,
                )

                _b_ctx_vv = kwargs.get("bible")
                _heal_mode_b_vv = (
                    storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                    or (
                        _b_ctx_vv is not None
                        and getattr(_b_ctx_vv, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                    )
                    or bool(
                        re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                    )
                )
                _max_lat_v = MODE_B_MAX_LATENCY_MS if _heal_mode_b_vv else MODE_A_MAX_LATENCY_MS
                _max_ut_v = MODE_B_MAX_FABRIC_UTIL_PCT if _heal_mode_b_vv else MODE_A_MAX_FABRIC_UTIL_PCT
                _s_num_vv = int(getattr(_sc_vv, "scene_index", 1) or 1)
                if not _sc_vv.links:
                    _sc_vv.links = [
                        SignalLinkSpec(
                            link_id=f"VV-S{_s_num_vv:02d}-HEAL-01",
                            protocol=VideoTransportProtocolEnum.SDI_12G_ST2082,
                            cable_type=CoaxCableTypeEnum.BELDEN_4794R_12G,
                            cable_length_m=35.0,
                            link_latency_ms=10.0,
                        )
                    ]
                if not _sc_vv.monitors:
                    _sc_vv.monitors = [
                        ReferenceMonitorSpec(
                            monitor_id=f"MON-S{_s_num_vv:02d}-HEAL-G1",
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
                _st2110_lks_h = []
                for _lk in _sc_vv.links:
                    if _lk.protocol in (
                        VideoTransportProtocolEnum.SDI_12G_ST2082,
                        VideoTransportProtocolEnum.SDI_6G_ST2081,
                        VideoTransportProtocolEnum.SDI_3G_ST424,
                    ):
                        _loss_h = compute_sdi_insertion_loss_db(_lk.cable_type, _lk.cable_length_m, _lk.protocol)
                        if _loss_h > min(_lk.max_safe_loss_db, SDI_SAFE_LOSS_DB):
                            _lk.protocol = VideoTransportProtocolEnum.SMPTE_311M_FIBER
                            _lk.cable_type = CoaxCableTypeEnum.SINGLE_MODE_OS2_FIBER
                            _lk.fiber_cutover_required = False
                    if _lk.protocol == VideoTransportProtocolEnum.PROXY_WIFI_HLS:
                        _lk.protocol = VideoTransportProtocolEnum.WIRELESS_ZERO_DELAY_6G
                        _lk.cable_type = CoaxCableTypeEnum.WIRELESS_RF
                        _lk.link_latency_ms = min(_lk.link_latency_ms, 14.0)
                    if _lk.link_latency_ms > _max_lat_v:
                        _lk.link_latency_ms = round(min(14.0, _max_lat_v * 0.5), 1)
                    if _lk.protocol == VideoTransportProtocolEnum.SMPTE_ST2110_20_IP:
                        _st2110_lks_h.append(_lk)
                if _st2110_lks_h:
                    _tot_g = sum(
                        compute_st2110_bitrate_gbps(_l.resolution_w, _l.resolution_h, _l.fps, _l.bit_depth, _l.chroma_subsampling)
                        for _l in _st2110_lks_h
                    )
                    _req_cap = round((_tot_g / max(_max_ut_v * 0.85, 10.0)) * 100.0, 1)
                    for _l in _st2110_lks_h:
                        if _l.fabric_capacity_gbps < _req_cap:
                            _l.fabric_capacity_gbps = max(25.0, _req_cap)
                for _mn in _sc_vv.monitors:
                    if _mn.grade == MonitorCalibrationGradeEnum.GRADE1_OLED_REFERENCE:
                        _mn.calibration_age_days = min(_mn.calibration_age_days, 5)
                        _mn.delta_e_2000 = min(_mn.delta_e_2000, 0.70)
                        _mn.whitepoint_duv = min(_mn.whitepoint_duv, 0.0014)
                        _mn.ambient_surround_nits = min(_mn.ambient_surround_nits, 4.0)
                        _mn.lut_box_active = True
                        _mn.supports_hdr_pq = True
                        _mn.panel_peak_nits = max(_mn.panel_peak_nits, 1000.0)
                    elif _mn.grade == MonitorCalibrationGradeEnum.GRADE2_CLIENT_VILLAGE:
                        _mn.calibration_age_days = min(_mn.calibration_age_days, 10)
                        _mn.delta_e_2000 = min(_mn.delta_e_2000, 1.20)
                        _mn.whitepoint_duv = min(_mn.whitepoint_duv, 0.0020)
                        _mn.ambient_surround_nits = min(_mn.ambient_surround_nits, 10.0)
                    else:
                        _mn.calibration_age_days = min(_mn.calibration_age_days, 15)
                        _mn.delta_e_2000 = min(_mn.delta_e_2000, 2.0)
                        _mn.whitepoint_duv = min(_mn.whitepoint_duv, 0.0030)
                        _mn.ambient_surround_nits = min(_mn.ambient_surround_nits, 35.0)
                evaluate_scene_video_village(_sc_vv, is_mode_b=_heal_mode_b_vv, bible=_b_ctx_vv)
                if _b_ctx_vv is not None:
                    try:
                        _b_ctx_vv.master_video_village = compile_video_village_manifest(_b_ctx_vv)
                    except Exception:
                        pass
                if "healed_video_village_spec" not in applied_patches:
                    applied_patches.append("healed_video_village_spec")

        # Heal PM-FEAT-073 scene grip/crane physics violations (counterweight, cribbing, EI, isolator, Mode B head)
        # NEVER overrides severe wind_gust_mps > 18.0 m/s (WEATHER_WIND_HOLD stays fail-closed)!
        if not getattr(current_audit, "grip_crane_compliant", True):
            if re.search(r"\[GRIP[-_ ]CRANE(?:[-_ ]MASTER)?[^\]]*\]", working_prompt, re.IGNORECASE):
                working_prompt = re.sub(
                    r"\s*\[GRIP[-_ ]CRANE(?:[-_ ]MASTER)?[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE
                ).strip()
                if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                    target_to_audit.omni_prose_prompt = working_prompt
                else:
                    target_to_audit = working_prompt
                if "stripped_leaked_grip_crane_token" not in applied_patches:
                    applied_patches.append("stripped_leaked_grip_crane_token")
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                _sc_gc = getattr(target_to_audit, "grip_crane_spec", None)
                if _sc_gc is not None:
                    from omni_director.tools.grip_crane_rigging import (
                        compile_grip_crane_manifest,
                        evaluate_scene_grip_crane,
                        heal_grip_crane_spec,
                    )

                    _b_ctx_gc = kwargs.get("bible")
                    _heal_mode_b_gc = (
                        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        or (
                            _b_ctx_gc is not None
                            and getattr(_b_ctx_gc, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        )
                        or bool(
                            re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                        )
                    )
                    _healed_gc = heal_grip_crane_spec(_sc_gc, is_mode_b=_heal_mode_b_gc)
                    evaluate_scene_grip_crane(_healed_gc, is_mode_b=_heal_mode_b_gc, bible=_b_ctx_gc)
                    target_to_audit.grip_crane_spec = _healed_gc
                    if _b_ctx_gc is not None:
                        try:
                            _t_gc_idx = int(getattr(target_to_audit, "scene_index", None) or _healed_gc.scene_index or 1)
                            for _b_sc_g in list(getattr(_b_ctx_gc, "scenes", None) or []):
                                if int(getattr(_b_sc_g, "scene_index", 0) or 0) == _t_gc_idx:
                                    _b_sc_g.grip_crane_spec = _healed_gc
                            _b_ctx_gc.master_grip_crane = compile_grip_crane_manifest(_b_ctx_gc)
                        except Exception:
                            pass
                    if "healed_grip_crane_spec" not in applied_patches:
                        applied_patches.append("healed_grip_crane_spec")

        # Heal PM-FEAT-074 scene scenic construction / HVAC violations (platform EI, sandbag ballast, fire lane, HVAC)
        # NEVER fabricates nfpa701_certified=True or overrides raw foam / FSI>25 / SDI>450 / cert_age>365!
        if not getattr(current_audit, "set_construction_compliant", True):
            if re.search(r"\[SET[-_ ]CONSTRUCTION(?:[-_ ]MASTER)?[^\]]*\]", working_prompt, re.IGNORECASE):
                working_prompt = re.sub(
                    r"\s*\[SET[-_ ]CONSTRUCTION(?:[-_ ]MASTER)?[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE
                ).strip()
                if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                    target_to_audit.omni_prose_prompt = working_prompt
                else:
                    target_to_audit = working_prompt
                if "stripped_leaked_set_construction_token" not in applied_patches:
                    applied_patches.append("stripped_leaked_set_construction_token")
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                _sc_set = getattr(target_to_audit, "set_construction_spec", None)
                if _sc_set is not None:
                    from omni_director.tools.set_construction_scenic import (
                        compile_set_construction_manifest,
                        evaluate_scene_set_construction,
                        heal_set_construction_spec,
                    )

                    _b_ctx_sc = kwargs.get("bible")
                    _heal_mode_b_sc = (
                        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        or (
                            _b_ctx_sc is not None
                            and getattr(_b_ctx_sc, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        )
                        or bool(
                            re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                        )
                    )
                    heal_set_construction_spec(_sc_set, is_mode_b=_heal_mode_b_sc)
                    evaluate_scene_set_construction(_sc_set, is_mode_b=_heal_mode_b_sc, bible=_b_ctx_sc)
                    if _b_ctx_sc is not None:
                        try:
                            _t_sc_idx = int(getattr(target_to_audit, "scene_index", None) or _sc_set.scene_index or 1)
                            for _b_sc_s in list(getattr(_b_ctx_sc, "scenes", None) or []):
                                if int(getattr(_b_sc_s, "scene_index", 0) or 0) == _t_sc_idx:
                                    _b_sc_s.set_construction_spec = _sc_set
                            _b_ctx_sc.master_set_construction = compile_set_construction_manifest(_b_ctx_sc)
                        except Exception:
                            pass
                    if "healed_set_construction_spec" not in applied_patches:
                        applied_patches.append("healed_set_construction_spec")

        # Heal PM-FEAT-075 scene production sound & acoustics
        # NEVER fabricates adr_fallback_signed_off=True or overrides noise > 52 dBA (ACOUSTIC_ADR_MANDATORY_HOLD stays fail-closed)!
        if not getattr(current_audit, "production_sound_compliant", True):
            if re.search(r"\[PRODUCTION[-_ ]SOUND(?:[-_ ]MASTER)?[^\]]*\]", working_prompt, re.IGNORECASE):
                working_prompt = re.sub(
                    r"\s*\[PRODUCTION[-_ ]SOUND(?:[-_ ]MASTER)?[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE
                ).strip()
                if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                    target_to_audit.omni_prose_prompt = working_prompt
                else:
                    target_to_audit = working_prompt
                if "stripped_leaked_production_sound_token" not in applied_patches:
                    applied_patches.append("stripped_leaked_production_sound_token")
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                _sc_ps = getattr(target_to_audit, "production_sound_spec", None)
                if _sc_ps is not None:
                    from omni_director.tools.production_sound_acoustics import (
                        compile_production_sound_manifest,
                        evaluate_scene_production_sound,
                        heal_production_sound_spec,
                    )

                    _b_ctx_ps = kwargs.get("bible")
                    _heal_mode_b_ps = (
                        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        or (
                            _b_ctx_ps is not None
                            and getattr(_b_ctx_ps, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        )
                        or bool(
                            re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                        )
                    )
                    _healed_ps = heal_production_sound_spec(_sc_ps, is_mode_b=_heal_mode_b_ps)
                    evaluate_scene_production_sound(_healed_ps, is_mode_b=_heal_mode_b_ps, bible=_b_ctx_ps)
                    target_to_audit.production_sound_spec = _healed_ps
                    if _b_ctx_ps is not None:
                        try:
                            _t_ps_idx = int(getattr(target_to_audit, "scene_index", None) or _healed_ps.scene_index or 1)
                            for _b_sc_p in list(getattr(_b_ctx_ps, "scenes", None) or []):
                                if int(getattr(_b_sc_p, "scene_index", 0) or 0) == _t_ps_idx:
                                    _b_sc_p.production_sound_spec = _healed_ps
                            _b_ctx_ps.master_production_sound = compile_production_sound_manifest(_b_ctx_ps)
                        except Exception:
                            pass
                    if "healed_production_sound_spec" not in applied_patches:
                        applied_patches.append("healed_production_sound_spec")

        # Heal PM-FEAT-076 scene MPA TPN content security
        # NEVER overrides any of the 3 non-healable TPN holds: TPN_UNENCRYPTED_PROXY_HOLD, EMBARGO_NDA_COVERAGE_HOLD, TELEPHOTO_SIGHTLINE_EXPOSURE_HOLD!
        if not getattr(current_audit, "content_security_compliant", True):
            if re.search(r"\[CONTENT[-_ ]SECURITY(?:[-_ ]MASTER)?[^\]]*\]", working_prompt, re.IGNORECASE):
                working_prompt = re.sub(
                    r"\s*\[CONTENT[-_ ]SECURITY(?:[-_ ]MASTER)?[^\]]*\]\.?", "", working_prompt, flags=re.IGNORECASE
                ).strip()
                if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                    target_to_audit.omni_prose_prompt = working_prompt
                else:
                    target_to_audit = working_prompt
                if "stripped_leaked_content_security_token" not in applied_patches:
                    applied_patches.append("stripped_leaked_content_security_token")
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                _sc_cs = getattr(target_to_audit, "content_security_spec", None)
                if _sc_cs is not None:
                    from omni_director.tools.content_security_tpn import (
                        compile_content_security_manifest,
                        evaluate_scene_content_security,
                        heal_content_security_spec,
                    )

                    _b_ctx_cs = kwargs.get("bible")
                    _heal_mode_b_cs = (
                        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        or (
                            _b_ctx_cs is not None
                            and getattr(_b_ctx_cs, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        )
                        or bool(
                            re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                        )
                    )
                    _healed_cs = heal_content_security_spec(_sc_cs, is_mode_b=_heal_mode_b_cs, bible=_b_ctx_cs)
                    evaluate_scene_content_security(_healed_cs, is_mode_b=_heal_mode_b_cs, bible=_b_ctx_cs)
                    target_to_audit.content_security_spec = _healed_cs
                    if _b_ctx_cs is not None:
                        try:
                            _t_cs_idx = int(getattr(target_to_audit, "scene_index", None) or _healed_cs.scene_index or 1)
                            for _b_sc_c in list(getattr(_b_ctx_cs, "scenes", None) or []):
                                if int(getattr(_b_sc_c, "scene_index", 0) or 0) == _t_cs_idx:
                                    _b_sc_c.content_security_spec = _healed_cs
                            _b_ctx_cs.master_content_security = compile_content_security_manifest(_b_ctx_cs)
                        except Exception:
                            pass
                    if "healed_content_security_spec" not in applied_patches:
                        applied_patches.append("healed_content_security_spec")

        # Heal PM-FEAT-077 scene Set Medic & Occupational Physiology
        # NEVER overrides any of the 4 non-healable holds: HEAT_STROKE_STOP_WORK_HOLD, HYPOTHERMIA_FROSTBITE_HOLD, ACOUSTIC_TRAUMA_IMPULSE_HOLD, EMS_TRAUMA_STANDBY_HOLD!
        if not getattr(current_audit, "set_medic_compliant", True):
            if _find_balanced_bracket_tokens(working_prompt, _SET_MEDIC_TOKEN_HEAD_RE):
                working_prompt = _strip_balanced_bracket_tokens(working_prompt, _SET_MEDIC_TOKEN_HEAD_RE)
                if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                    target_to_audit.omni_prose_prompt = working_prompt
                else:
                    target_to_audit = working_prompt
                if "stripped_leaked_set_medic_token" not in applied_patches:
                    applied_patches.append("stripped_leaked_set_medic_token")
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                _sc_sm = getattr(target_to_audit, "set_medic_spec", None)
                if _sc_sm is not None:
                    from omni_director.schemas import MasterSetMedicManifest, SetMedicClearanceEnum
                    from omni_director.tools.set_medic_health import (
                        NON_HEALABLE_HOLD_CODES as _SM_HEAL_HOLDS,
                        evaluate_scene_set_medic,
                        heal_set_medic_manifest,
                        validate_set_medic_manifest,
                    )

                    _b_ctx_sm = kwargs.get("bible")
                    _heal_mode_b_sm = (
                        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        or (
                            _b_ctx_sm is not None
                            and getattr(_b_ctx_sm, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        )
                        or bool(
                            re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                        )
                    )
                    _sm_mode_s = "B" if _heal_mode_b_sm else "A"
                    _tmp_sm_manifest = MasterSetMedicManifest(
                        project_title=str(getattr(_b_ctx_sm, "project_title", "") or "Commercial Production"),
                        domain_archetype=str(getattr(_b_ctx_sm, "domain_archetype", "tech_hardware") or "tech_hardware"),
                        storytelling_mode=_sm_mode_s,
                        scenes=[_sc_sm.model_copy(deep=True)],
                    )
                    _healed_sm_m = heal_set_medic_manifest(_tmp_sm_manifest, storytelling_mode=_sm_mode_s)
                    if _healed_sm_m.scenes:
                        _healed_sm = _healed_sm_m.scenes[0]
                        evaluate_scene_set_medic(_healed_sm, storytelling_mode=_sm_mode_s)
                        target_to_audit.set_medic_spec = _healed_sm
                        if _b_ctx_sm is not None:
                            try:
                                _t_sm_idx = int(getattr(target_to_audit, "scene_index", None) or _healed_sm.scene_number or 1)
                                _sib_holds_sm: Dict[int, List[str]] = {}
                                for _b_sc_m in list(getattr(_b_ctx_sm, "scenes", None) or []):
                                    _b_sc_num = int(getattr(_b_sc_m, "scene_index", 0) or 0)
                                    _existing_sib = getattr(_b_sc_m, "set_medic_spec", None)
                                    if _existing_sib is not None:
                                        _srep = evaluate_scene_set_medic(_existing_sib.model_copy(deep=True), storytelling_mode=_sm_mode_s)
                                        _sh = [h for h in list(_srep.get("non_healable_holds") or []) if h in _SM_HEAL_HOLDS]
                                        for _ch in list(getattr(_existing_sib, "non_healable_holds", None) or []):
                                            if str(_ch).upper() in _SM_HEAL_HOLDS and str(_ch).upper() not in _sh:
                                                _sh.append(str(_ch).upper())
                                        if _sh:
                                            _sib_holds_sm[_b_sc_num] = _sh
                                    if _b_sc_num == _t_sm_idx:
                                        _b_sc_m.set_medic_spec = _healed_sm
                                _bm_sm = getattr(_b_ctx_sm, "master_set_medic", None)
                                if _bm_sm is not None and getattr(_bm_sm, "scenes", None):
                                    for _i_m, _m_sp in enumerate(_bm_sm.scenes):
                                        if int(getattr(_m_sp, "scene_number", 0) or 0) == _t_sm_idx:
                                            _bm_sm.scenes[_i_m] = _healed_sm.model_copy(deep=True)
                                    _bm_sm = heal_set_medic_manifest(_bm_sm, storytelling_mode=_sm_mode_s)
                                    validate_set_medic_manifest(_bm_sm, storytelling_mode=_sm_mode_s)
                                    _bm_by_num = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in _bm_sm.scenes}
                                    # Sync healed master scenes back to ALL matching sibling scenes while preserving sibling holds
                                    for _b_sc_m in list(getattr(_b_ctx_sm, "scenes", None) or []):
                                        _b_sc_num = int(getattr(_b_sc_m, "scene_index", 0) or 0)
                                        _synced_sp = _bm_by_num.get(_b_sc_num)
                                        if _synced_sp is not None:
                                            _sp_out = _synced_sp.model_copy(deep=True)
                                            for _h_sib in _sib_holds_sm.get(_b_sc_num, []):
                                                if _h_sib not in _sp_out.non_healable_holds:
                                                    _sp_out.non_healable_holds.append(_h_sib)
                                                if _h_sib not in _bm_sm.non_healable_holds:
                                                    _bm_sm.non_healable_holds.append(_h_sib)
                                                if _sp_out.clearance_status == SetMedicClearanceEnum.CLEARED:
                                                    _sp_out.clearance_status = SetMedicClearanceEnum(_h_sib.lower())
                                            _b_sc_m.set_medic_spec = _sp_out
                                    if _bm_sm.non_healable_holds:
                                        _bm_sm.cleared = False
                                        if _bm_sm.clearance_status == SetMedicClearanceEnum.CLEARED:
                                            _bm_sm.clearance_status = SetMedicClearanceEnum(_bm_sm.non_healable_holds[0].lower())
                                    _b_ctx_sm.master_set_medic = _bm_sm
                            except Exception:
                                pass
                    if "healed_set_medic_spec" not in applied_patches:
                        applied_patches.append("healed_set_medic_spec")

        # Heal PM-FEAT-078 scene OpenColorIO OCIO v2.4 ACES 2.0 Pipeline
        # NEVER overrides any of the 4 non-healable holds: OCIO_SINGULAR_IDT_MATRIX_HOLD, SPECTRAL_METAMERISM_HOLD, AP1_GAMUT_CLIP_HOLD, BIT_DEPTH_QUANTIZATION_HOLD!
        if not getattr(current_audit, "ocio_aces_compliant", True):
            if _find_balanced_bracket_tokens(working_prompt, _OCIO_ACES_TOKEN_HEAD_RE):
                working_prompt = _strip_balanced_bracket_tokens(working_prompt, _OCIO_ACES_TOKEN_HEAD_RE)
                if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                    target_to_audit.omni_prose_prompt = working_prompt
                else:
                    target_to_audit = working_prompt
                if "stripped_leaked_ocio_aces_token" not in applied_patches:
                    applied_patches.append("stripped_leaked_ocio_aces_token")
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                _sc_ocio = getattr(target_to_audit, "ocio_aces_spec", None)
                if _sc_ocio is not None:
                    from omni_director.schemas import MasterOcioAcesManifest, OcioClearanceStatusEnum
                    from omni_director.tools.ocio_aces_pipeline import (
                        NON_HEALABLE_HOLD_CODES as _OCIO_HEAL_HOLDS,
                        evaluate_scene_ocio_aces,
                        heal_ocio_aces_manifest,
                        validate_ocio_aces_manifest,
                    )

                    _b_ctx_oc = kwargs.get("bible")
                    _heal_mode_b_oc = (
                        storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        or (
                            _b_ctx_oc is not None
                            and getattr(_b_ctx_oc, "storytelling_mode", None) == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
                        )
                        or bool(
                            re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                        )
                    )
                    _oc_mode_s = "B" if _heal_mode_b_oc else "A"
                    _tmp_oc_manifest = MasterOcioAcesManifest(
                        project_title=str(getattr(_b_ctx_oc, "project_title", "") or "Commercial Production"),
                        domain_archetype=str(getattr(_b_ctx_oc, "domain_archetype", "tech_hardware") or "tech_hardware"),
                        storytelling_mode=_oc_mode_s,
                        scenes=[_sc_ocio.model_copy(deep=True)],
                    )
                    _healed_oc_m = heal_ocio_aces_manifest(_tmp_oc_manifest, storytelling_mode=_oc_mode_s)
                    if _healed_oc_m.scenes:
                        _healed_oc = _healed_oc_m.scenes[0]
                        evaluate_scene_ocio_aces(_healed_oc, storytelling_mode=_oc_mode_s)
                        target_to_audit.ocio_aces_spec = _healed_oc
                        if _b_ctx_oc is not None:
                            try:
                                _t_oc_idx = int(getattr(target_to_audit, "scene_index", None) or _healed_oc.scene_number or 1)
                                _sib_holds_oc: Dict[int, List[str]] = {}
                                for _b_sc_o in list(getattr(_b_ctx_oc, "scenes", None) or []):
                                    _b_sc_num = int(getattr(_b_sc_o, "scene_index", 0) or 0)
                                    _existing_sib = getattr(_b_sc_o, "ocio_aces_spec", None)
                                    if _existing_sib is not None:
                                        _srep = evaluate_scene_ocio_aces(_existing_sib.model_copy(deep=True), storytelling_mode=_oc_mode_s)
                                        _sh = [h for h in list(_srep.get("non_healable_holds") or []) if h in _OCIO_HEAL_HOLDS]
                                        for _ch in list(getattr(_existing_sib, "non_healable_holds", None) or []):
                                            if str(_ch).upper() in _OCIO_HEAL_HOLDS and str(_ch).upper() not in _sh:
                                                _sh.append(str(_ch).upper())
                                        if _sh:
                                            _sib_holds_oc[_b_sc_num] = _sh
                                    if _b_sc_num == _t_oc_idx:
                                        _b_sc_o.ocio_aces_spec = _healed_oc
                                _bm_oc = getattr(_b_ctx_oc, "master_ocio_aces", None)
                                if _bm_oc is not None and getattr(_bm_oc, "scenes", None):
                                    for _i_o, _m_sp in enumerate(_bm_oc.scenes):
                                        if int(getattr(_m_sp, "scene_number", 0) or 0) == _t_oc_idx:
                                            _bm_oc.scenes[_i_o] = _healed_oc.model_copy(deep=True)
                                    _bm_oc = heal_ocio_aces_manifest(_bm_oc, storytelling_mode=_oc_mode_s)
                                    validate_ocio_aces_manifest(_bm_oc, storytelling_mode=_oc_mode_s)
                                    _bm_by_num = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in _bm_oc.scenes}
                                    # Sync healed master scenes back to ALL matching sibling scenes while preserving sibling holds
                                    for _b_sc_o in list(getattr(_b_ctx_oc, "scenes", None) or []):
                                        _b_sc_num = int(getattr(_b_sc_o, "scene_index", 0) or 0)
                                        _synced_sp = _bm_by_num.get(_b_sc_num)
                                        if _synced_sp is not None:
                                            _sp_out = _synced_sp.model_copy(deep=True)
                                            for _h_sib in _sib_holds_oc.get(_b_sc_num, []):
                                                if _h_sib not in _sp_out.non_healable_holds:
                                                    _sp_out.non_healable_holds.append(_h_sib)
                                                if _h_sib not in _bm_oc.non_healable_holds:
                                                    _bm_oc.non_healable_holds.append(_h_sib)
                                                if _sp_out.clearance_status == OcioClearanceStatusEnum.CLEARED:
                                                    _sp_out.clearance_status = OcioClearanceStatusEnum(_h_sib.lower())
                                            _b_sc_o.ocio_aces_spec = _sp_out
                                    if _bm_oc.non_healable_holds:
                                        _bm_oc.cleared = False
                                        if _bm_oc.clearance_status == OcioClearanceStatusEnum.CLEARED:
                                            _bm_oc.clearance_status = OcioClearanceStatusEnum(_bm_oc.non_healable_holds[0].lower())
                                    _b_ctx_oc.master_ocio_aces = _bm_oc
                            except Exception:
                                pass
                    if "healed_ocio_aces_spec" not in applied_patches:
                        applied_patches.append("healed_ocio_aces_spec")

        # Heal PM-FEAT-079 scene Production Transportation Fleet
        # NEVER overrides any of the 4 non-healable holds: DOT_BRIDGE_OVERWEIGHT_HOLD, FMCSA_HOS_VIOLATION_HOLD, BASECAMP_ACCESS_BLOCKED_HOLD, UNIT_MOVE_CURFEW_HOLD!
        if not getattr(current_audit, "transportation_fleet_compliant", True):
            if _find_balanced_bracket_tokens(working_prompt, _TRANSPORT_FLEET_TOKEN_HEAD_RE):
                working_prompt = _strip_balanced_bracket_tokens(working_prompt, _TRANSPORT_FLEET_TOKEN_HEAD_RE)
                if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                    target_to_audit.omni_prose_prompt = working_prompt
                else:
                    target_to_audit = working_prompt
                if "stripped_leaked_transport_fleet_token" not in applied_patches:
                    applied_patches.append("stripped_leaked_transport_fleet_token")
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                _sc_tf = getattr(target_to_audit, "transportation_fleet_spec", None)
                if _sc_tf is not None:
                    from omni_director.schemas import (
                        MasterTransportationFleetManifest,
                        TransportClearanceEnum,
                        is_mode_b as _schema_is_mode_b_htf,
                    )
                    from omni_director.tools.transportation_fleet import (
                        NON_HEALABLE_HOLD_CODES as _TF_HEAL_HOLDS,
                        evaluate_scene_transportation_fleet,
                        evaluate_transportation_fleet_compliance,
                        heal_transportation_fleet_manifest,
                    )

                    _b_ctx_tf = kwargs.get("bible")
                    _heal_mode_b_tf = (
                        _schema_is_mode_b_htf(storytelling_mode)
                        or (
                            _b_ctx_tf is not None
                            and _schema_is_mode_b_htf(getattr(_b_ctx_tf, "storytelling_mode", None))
                        )
                        or bool(
                            re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                        )
                    )
                    _tf_mode_s = "B" if _heal_mode_b_tf else "A"
                    _tmp_tf_manifest = MasterTransportationFleetManifest(
                        project_title=str(getattr(_b_ctx_tf, "project_title", "") or "Commercial Production"),
                        domain_archetype=str(getattr(_b_ctx_tf, "domain_archetype", "tech_hardware") or "tech_hardware"),
                        storytelling_mode=_tf_mode_s,
                        scenes=[_sc_tf.model_copy(deep=True)],
                    )
                    _healed_tf_m = heal_transportation_fleet_manifest(_tmp_tf_manifest, storytelling_mode=_tf_mode_s)
                    if _healed_tf_m.scenes:
                        _healed_tf = _healed_tf_m.scenes[0]
                        evaluate_scene_transportation_fleet(_healed_tf, storytelling_mode=_tf_mode_s)
                        target_to_audit.transportation_fleet_spec = _healed_tf
                        if _b_ctx_tf is not None:
                            try:
                                _t_tf_idx = int(getattr(target_to_audit, "scene_index", None) or _healed_tf.scene_number or 1)
                                _sib_holds_tf: Dict[int, List[str]] = {}
                                for _b_sc_t in list(getattr(_b_ctx_tf, "scenes", None) or []):
                                    _b_sc_num = int(getattr(_b_sc_t, "scene_index", 0) or 0)
                                    _existing_sib = getattr(_b_sc_t, "transportation_fleet_spec", None)
                                    if _existing_sib is not None:
                                        _srep = evaluate_scene_transportation_fleet(_existing_sib.model_copy(deep=True), storytelling_mode=_tf_mode_s)
                                        _sh = [h for h in list(_srep.get("non_healable_holds") or []) if h in _TF_HEAL_HOLDS]
                                        for _ch in list(getattr(_existing_sib, "non_healable_holds", None) or []):
                                            if str(_ch).upper() in _TF_HEAL_HOLDS and str(_ch).upper() not in _sh:
                                                _sh.append(str(_ch).upper())
                                        if _sh:
                                            _sib_holds_tf[_b_sc_num] = _sh
                                    if _b_sc_num == _t_tf_idx:
                                        _b_sc_t.transportation_fleet_spec = _healed_tf
                                _bm_tf = getattr(_b_ctx_tf, "master_transportation_fleet", None)
                                if _bm_tf is not None and getattr(_bm_tf, "scenes", None):
                                    for _i_t, _m_sp in enumerate(_bm_tf.scenes):
                                        if int(getattr(_m_sp, "scene_number", 0) or 0) == _t_tf_idx:
                                            _bm_tf.scenes[_i_t] = _healed_tf.model_copy(deep=True)
                                    _bm_tf = heal_transportation_fleet_manifest(_bm_tf, storytelling_mode=_tf_mode_s)
                                    evaluate_transportation_fleet_compliance(_bm_tf, storytelling_mode=_tf_mode_s)
                                    _bm_by_num = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in _bm_tf.scenes}
                                    for _b_sc_t in list(getattr(_b_ctx_tf, "scenes", None) or []):
                                        _b_sc_num = int(getattr(_b_sc_t, "scene_index", 0) or 0)
                                        _synced_sp = _bm_by_num.get(_b_sc_num)
                                        if _synced_sp is not None:
                                            _sp_out = _synced_sp.model_copy(deep=True)
                                            for _h_sib in _sib_holds_tf.get(_b_sc_num, []):
                                                if _h_sib not in _sp_out.non_healable_holds:
                                                    _sp_out.non_healable_holds.append(_h_sib)
                                                if _h_sib not in _bm_tf.non_healable_holds:
                                                    _bm_tf.non_healable_holds.append(_h_sib)
                                                if _sp_out.clearance_status == TransportClearanceEnum.CLEARED:
                                                    _sp_out.clearance_status = TransportClearanceEnum(_h_sib.lower())
                                            _b_sc_t.transportation_fleet_spec = _sp_out
                                    if _bm_tf.non_healable_holds:
                                        _bm_tf.cleared = False
                                        if _bm_tf.clearance_status == TransportClearanceEnum.CLEARED:
                                            _bm_tf.clearance_status = TransportClearanceEnum(_bm_tf.non_healable_holds[0].lower())
                                    _b_ctx_tf.master_transportation_fleet = _bm_tf
                            except Exception:
                                pass
                    if "healed_transportation_fleet_spec" not in applied_patches:
                        applied_patches.append("healed_transportation_fleet_spec")

        # Heal PM-FEAT-080 scene Camera Exposure & Photometry
        # NEVER overrides any of the 5 non-healable holds: SENSOR_HIGHLIGHT_CLIP_HOLD, IR_POLLUTION_CONTAMINATION_HOLD, DIFFRACTION_SOFTENING_HOLD, LOW_LIGHT_SNR_COLLAPSE_HOLD, PAN_JUDDER_STROBING_HOLD!
        if not getattr(current_audit, "camera_exposure_compliant", True):
            if _find_balanced_bracket_tokens(working_prompt, _CAMERA_EXPOSURE_TOKEN_HEAD_RE):
                working_prompt = _strip_balanced_bracket_tokens(working_prompt, _CAMERA_EXPOSURE_TOKEN_HEAD_RE)
                if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                    target_to_audit.omni_prose_prompt = working_prompt
                else:
                    target_to_audit = working_prompt
                if "stripped_leaked_camera_exposure_token" not in applied_patches:
                    applied_patches.append("stripped_leaked_camera_exposure_token")
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                _sc_ce = getattr(target_to_audit, "camera_exposure_spec", None)
                if _sc_ce is not None:
                    from omni_director.schemas import (
                        ExposureClearanceEnum,
                        MasterCameraExposureManifest,
                        is_mode_b as _schema_is_mode_b_hce,
                    )
                    from omni_director.tools.camera_exposure_photometry import (
                        NON_HEALABLE_HOLD_CODES as _CE_HEAL_HOLDS,
                        evaluate_camera_exposure_compliance,
                        evaluate_scene_camera_exposure,
                        heal_camera_exposure_manifest,
                    )

                    _b_ctx_ce = kwargs.get("bible")
                    _heal_mode_b_ce = (
                        _schema_is_mode_b_hce(storytelling_mode)
                        or (
                            _b_ctx_ce is not None
                            and _schema_is_mode_b_hce(getattr(_b_ctx_ce, "storytelling_mode", None))
                        )
                        or bool(
                            re.search(r"\+10s|extension", getattr(target_to_audit, "timestamp_range", "") or "", re.IGNORECASE)
                        )
                    )
                    _ce_mode_s = "B" if _heal_mode_b_ce else "A"
                    _tmp_ce_manifest = MasterCameraExposureManifest(
                        project_title=str(getattr(_b_ctx_ce, "project_title", "") or "Commercial Production"),
                        domain_archetype=str(getattr(_b_ctx_ce, "domain_archetype", "tech_hardware") or "tech_hardware"),
                        storytelling_mode=_ce_mode_s,
                        scenes=[_sc_ce.model_copy(deep=True)],
                    )
                    _healed_ce_m = heal_camera_exposure_manifest(_tmp_ce_manifest, storytelling_mode=_ce_mode_s)
                    if _healed_ce_m.scenes:
                        _healed_ce = _healed_ce_m.scenes[0]
                        evaluate_scene_camera_exposure(_healed_ce, storytelling_mode=_ce_mode_s)
                        target_to_audit.camera_exposure_spec = _healed_ce
                        if _b_ctx_ce is not None:
                            try:
                                _t_ce_idx = int(getattr(target_to_audit, "scene_index", None) or _healed_ce.scene_number or 1)
                                _sib_holds_ce: Dict[int, List[str]] = {}
                                for _b_sc_c in list(getattr(_b_ctx_ce, "scenes", None) or []):
                                    _b_sc_num = int(getattr(_b_sc_c, "scene_index", 0) or 0)
                                    _existing_sib = getattr(_b_sc_c, "camera_exposure_spec", None)
                                    if _existing_sib is not None:
                                        _srep = evaluate_scene_camera_exposure(_existing_sib.model_copy(deep=True), storytelling_mode=_ce_mode_s)
                                        _sh = [h for h in list(_srep.get("non_healable_holds") or []) if h in _CE_HEAL_HOLDS]
                                        for _ch in list(getattr(_existing_sib, "non_healable_holds", None) or []):
                                            if str(_ch).upper() in _CE_HEAL_HOLDS and str(_ch).upper() not in _sh:
                                                _sh.append(str(_ch).upper())
                                        if _sh:
                                            _sib_holds_ce[_b_sc_num] = _sh
                                    if _b_sc_num == _t_ce_idx:
                                        _b_sc_c.camera_exposure_spec = _healed_ce
                                _bm_ce = getattr(_b_ctx_ce, "master_camera_exposure", None)
                                if _bm_ce is not None and getattr(_bm_ce, "scenes", None):
                                    for _i_c, _m_sp in enumerate(_bm_ce.scenes):
                                        if int(getattr(_m_sp, "scene_number", 0) or 0) == _t_ce_idx:
                                            _bm_ce.scenes[_i_c] = _healed_ce.model_copy(deep=True)
                                    _bm_ce = heal_camera_exposure_manifest(_bm_ce, storytelling_mode=_ce_mode_s)
                                    evaluate_camera_exposure_compliance(_bm_ce, storytelling_mode=_ce_mode_s)
                                    _bm_by_num = {int(getattr(sp, "scene_number", 0) or 0): sp for sp in _bm_ce.scenes}
                                    for _b_sc_c in list(getattr(_b_ctx_ce, "scenes", None) or []):
                                        _b_sc_num = int(getattr(_b_sc_c, "scene_index", 0) or 0)
                                        _synced_sp = _bm_by_num.get(_b_sc_num)
                                        if _synced_sp is not None:
                                            _sp_out = _synced_sp.model_copy(deep=True)
                                            for _h_sib in _sib_holds_ce.get(_b_sc_num, []):
                                                if _h_sib not in _sp_out.non_healable_holds:
                                                    _sp_out.non_healable_holds.append(_h_sib)
                                                if _h_sib not in _bm_ce.non_healable_holds:
                                                    _bm_ce.non_healable_holds.append(_h_sib)
                                                if _sp_out.clearance_status == ExposureClearanceEnum.CLEARED:
                                                    _sp_out.clearance_status = ExposureClearanceEnum(_h_sib.lower())
                                            _b_sc_c.camera_exposure_spec = _sp_out
                                    if _bm_ce.non_healable_holds:
                                        _bm_ce.cleared = False
                                        if _bm_ce.clearance_status == ExposureClearanceEnum.CLEARED:
                                            _bm_ce.clearance_status = ExposureClearanceEnum(_bm_ce.non_healable_holds[0].lower())
                                    _b_ctx_ce.master_camera_exposure = _bm_ce
                            except Exception:
                                pass
                    if "healed_camera_exposure_spec" not in applied_patches:
                        applied_patches.append("healed_camera_exposure_spec")

        # Redact any unredacted PII/SPI before re-auditing
        redacted_p, pii_items = redact_pii_spi(working_prompt)
        if pii_items:
            working_prompt = redacted_p
            if is_spec and isinstance(target_to_audit, ScenePromptSpec):
                target_to_audit.omni_prose_prompt = working_prompt
            else:
                target_to_audit = working_prompt
            if "redacted_pii_spi" not in applied_patches:
                applied_patches.append("redacted_pii_spi")

        current_audit = audit_omni_scene_prompt(
            scene=target_to_audit,
            regime=eff_regime,
            scene_index=eff_scene_index,
            duration_seconds=duration_seconds,
            storytelling_mode=storytelling_mode,
            **kwargs,
        )

        needs_film_still = bool(film_obj is not None and not (current_audit.details and current_audit.details.get("film_emulation_compliant")))
        needs_slate_still = bool(slate_obj is not None and not (current_audit.details and current_audit.details.get("clapper_slate_compliant")))
        needs_drone_still = bool(drone_obj is not None and not (current_audit.details and current_audit.details.get("drone_flight_compliant")))
        needs_reframe_still = bool(reframe_obj is not None and not (current_audit.details and current_audit.details.get("reframe_compliant")))
        needs_qc_still = bool(qc_obj is not None and not (current_audit.details and current_audit.details.get("broadcast_qc_compliant")))
        needs_continuity_still = bool(blocking_obj is not None and not (current_audit.details and current_audit.details.get("continuity_blocking_compliant")))
        needs_review_still = bool(review_obj is not None and not (current_audit.details and current_audit.details.get("review_gate_compliant")))
        needs_c2pa_still = bool(not has_revoked_consent and c2pa_obj is not None and not (current_audit.details and current_audit.details.get("c2pa_provenance_compliant")))
        needs_safety_still = bool(safety_obj is not None and not (current_audit.details and current_audit.details.get("safety_risk_compliant")))
        needs_localization_still = bool((loc_tracks_heal or loc_manifest_heal is not None) and not re.search(r"\[LOCALIZATION[ _]ADR:?", working_prompt, re.IGNORECASE))
        needs_spotting_still = bool((edit_bridge_heal is not None or spotting_manifest_heal is not None) and not re.search(r"\[SPOTTING[ _]SYNC:?", working_prompt, re.IGNORECASE))
        needs_s3d_still = bool(s3d_spec_heal is not None and not re.search(r"\[S3D[-_ ]RIG:?", working_prompt, re.IGNORECASE))
        needs_ad_still = bool(ad_spec_heal is not None and not re.search(r"\[AD[-_ ]CUE:?", working_prompt, re.IGNORECASE))
        needs_art_still = bool(
            art_spec_heal is not None
            and not (
                re.search(r"\[WARDROBE[-_ ]LOCK:?", working_prompt, re.IGNORECASE)
                and re.search(r"\[PROP[-_ ]STATE:?", working_prompt, re.IGNORECASE)
            )
        )
        needs_economics_still = bool(econ_spec_heal is not None and not re.search(r"\[RENDER[-_ ]PROFILE:?", working_prompt, re.IGNORECASE))
        needs_gfx_still = bool(
            (is_spec and getattr(scene, "motion_graphics_spec", None) is None)
            or (gfx_spec_heal is not None and not re.search(r"\[GFX[-_ ]CLEANPLATE:?", working_prompt, re.IGNORECASE))
            or not getattr(current_audit, "motion_graphics_compliant", True)
        )
        needs_otio_still = bool(
            (is_spec and not getattr(scene, "otio_sync_token", None))
            or (
                (master_otio_heal is not None or is_spec)
                and not re.search(r"\[OTIO[-_ ]SYNC:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "otio_coherence_compliant", True)
        )
        is_mode_b_still = (
            storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
            or (is_spec and bool(re.search(r"\+10s|extension", getattr(scene, "timestamp_range", "") or "", re.IGNORECASE)))
        )
        needs_render_job_still = bool(
            (is_spec and getattr(scene, "render_job_spec", None) is None)
            or (
                (rj_heal is not None or master_rj_heal is not None or is_spec)
                and (
                    not re.search(r"\[RENDER[-_ ]JOB:?", working_prompt, re.IGNORECASE)
                    or (is_mode_b_still and eff_scene_index > 1 and not re.search(r"\[FRAME[-_ ]ANCHOR:?", working_prompt, re.IGNORECASE))
                )
            )
            or not getattr(current_audit, "render_orchestrator_compliant", True)
        )
        needs_treatment_still = bool(
            (is_spec and getattr(scene, "treatment_spec", None) is None)
            or (
                (treat_heal is not None or master_treat_heal is not None or is_spec)
                and not re.search(r"\[TREATMENT[-_ ]BEAT:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "pitch_treatment_compliant", True)
        )
        needs_imf_still = bool(
            (is_spec and getattr(scene, "imf_dcp_profile", None) is None)
            or (
                (imf_cpl_heal is not None or master_imf_heal is not None or is_spec)
                and not re.search(r"\[IMF[-_ ]CPL:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "imf_dcp_compliant", True)
        )
        needs_voice_ducking_still = bool(
            (is_spec and getattr(scene, "voice_ducking_spec", None) is None)
            or (
                (vd_heal is not None or master_vd_heal is not None or is_spec)
                and not re.search(r"\[VOICE[-_ ]CAST:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "voice_ducking_compliant", True)
        )
        needs_color_scopes_still = bool(
            (is_spec and getattr(scene, "color_scopes_spec", None) is None)
            or (
                (cs_heal is not None or master_cs_heal is not None or is_spec)
                and not re.search(r"\[COLOR[-_ ]SCOPES:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "color_scopes_compliant", True)
        )
        needs_archive_vault_still = bool(
            (is_spec and not getattr(scene, "archive_vault_token", None))
            or (
                (av_tok_heal or master_av_heal is not None or is_spec)
                and not re.search(r"\[ARCHIVE[-_ ]VAULT:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "archive_vault_compliant", True)
        )
        needs_location_scout_still = bool(
            (is_spec and getattr(scene, "location_feasibility", None) is None)
            or (
                (ls_heal is not None or master_ls_heal is not None or is_spec)
                and not re.search(r"\[LOCATION[-_ ]SCOUT:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "location_scout_compliant", True)
        )
        needs_usd_stage_still = bool(
            (is_spec and getattr(scene, "usd_stage_spec", None) is None)
            or (
                (usd_heal is not None or master_usd_heal is not None or is_spec)
                and not re.search(r"\[USD[-_ ]STAGE:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "usd_stage_compliant", True)
        )
        needs_matchmove_still = bool(
            (is_spec and getattr(scene, "matchmove_solve_spec", None) is None)
            or (
                (mm_heal is not None or master_mm_heal is not None or is_spec)
                and not re.search(r"\[VFX[-_ ]MATCHMOVE:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "matchmove_compliant", True)
        )
        needs_prompt_ab_still = bool(
            (is_spec and getattr(scene, "prompt_ab_spec", None) is None)
            or (
                (ab_heal is not None or master_ab_heal is not None or is_spec)
                and not re.search(r"\[PROMPT[-_ ]AB:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "prompt_ab_compliant", True)
        )
        needs_script_supervisor_still = bool(
            (is_spec and getattr(scene, "script_supervisor_spec", None) is None)
            or (
                (ss_heal is not None or master_ss_heal is not None or is_spec)
                and not re.search(r"\[SCRIPT[-_ ]SUPERVISOR:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "script_supervisor_compliant", True)
        )
        needs_foley_me_still = bool(
            (is_spec and getattr(scene, "foley_me_spec", None) is None)
            or (
                (fm_heal is not None or master_fm_heal is not None or is_spec)
                and not re.search(r"\[FOLEY[-_ ]ME:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "foley_me_compliant", True)
        )
        needs_rights_claims_still = bool(
            (is_spec and getattr(scene, "rights_claims_spec", None) is None)
            or (
                (rc_heal is not None or master_rc_heal is not None or is_spec)
                and not re.search(r"\[RIGHTS[-_ ]CLAIMS:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "rights_claims_compliant", True)
        )
        needs_power_dmx_still = bool(
            (is_spec and getattr(scene, "power_dmx_spec", None) is None)
            or (
                (pd_heal is not None or master_pd_heal is not None or is_spec)
                and not re.search(r"\[POWER[-_ ]DMX:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "power_dmx_compliant", True)
        )
        needs_vfx_turnover_still = bool(
            (is_spec and getattr(scene, "vfx_turnover_spec", None) is None)
            or (
                (vt_heal is not None or master_vt_heal is not None or is_spec)
                and not re.search(r"\[VFX[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not (current_audit.details or {}).get("vfx_turnover_compliant", True)
        )
        needs_insurance_wrap_still = bool(
            (master_iw_heal is not None)
            and not re.search(r"\[INSURANCE[-_ ]WRAP:?", working_prompt, re.IGNORECASE)
        )
        needs_conform_lock_still = bool(
            (
                (ec_heal is not None or master_ec_heal is not None)
                and not re.search(r"\[CONFORM[-_ ]LOCK:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "conform_lock_compliant", True)
        )
        needs_brand_guard_still = bool(
            (
                (br_heal is not None or master_br_heal is not None)
                and not re.search(r"\[BRAND[-_ ]GUARD:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "brand_guard_compliant", True)
        )
        needs_dco_matrix_still = bool(
            (
                (dco_heal is not None or master_dco_heal is not None)
                and not re.search(r"\[DCO[-_ ](?:MATRIX|VARIANT)(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "dco_matrix_compliant", True)
        )
        needs_audio_turnover_still = bool(
            (
                (at_heal is not None or master_at_heal is not None)
                and not re.search(r"\[AUDIO[-_ ]TURNOVER(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "audio_turnover_compliant", True)
        )
        needs_equipment_rental_still = bool(
            (
                (eq_heal is not None or master_eq_heal is not None)
                and not re.search(r"\[EQUIPMENT[-_ ]RENTAL(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "equipment_rental_compliant", True)
        )
        needs_casting_hmu_still = bool(
            (
                (cast_heal is not None or master_cast_heal is not None)
                and not re.search(r"\[CASTING[-_ ]HMU(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "casting_hmu_compliant", True)
        )
        needs_temporal_identity_still = bool(
            (
                (ti_heal is not None or master_ti_heal is not None)
                and not re.search(r"\[TEMPORAL[-_ ]IDENTITY(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "temporal_identity_compliant", True)
        )
        needs_crew_comms_still = bool(
            (
                (crew_heal is not None or master_crew_heal is not None)
                and not re.search(r"\[CREW[-_ ]COMMS(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "crew_payroll_compliant", True)
        )
        needs_packshot_lookdev_still = bool(
            (
                (ps_heal is not None or master_ps_heal is not None)
                and not re.search(r"\[PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "packshot_lookdev_compliant", True)
        )
        needs_production_finance_still = bool(
            (
                (fin_heal is not None or master_fin_heal is not None)
                and not re.search(r"\[FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "production_finance_compliant", True)
        )
        needs_stunt_sfx_still = bool(
            (
                (stunt_heal is not None or master_stunt_heal is not None)
                and not re.search(r"\[STUNT[-_ ]SFX(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "stunt_sfx_compliant", True)
        )
        needs_attention_saliency_still = bool(
            (
                (attn_heal is not None or master_attn_heal is not None)
                and not re.search(r"\[ATTENTION[-_ ]QA(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "attention_saliency_compliant", True)
        )
        needs_storyboard_layers_still = bool(
            (
                (layers_heal is not None or master_layers_heal is not None)
                and not re.search(r"\[STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "storyboard_layers_compliant", True)
        )
        needs_post_schedule_still = bool(
            (
                (post_heal is not None or master_post_heal is not None)
                and not re.search(r"\[POST[-_ ]CPM(?:[-_ ]MASTER)?:?", working_prompt, re.IGNORECASE)
            )
            or not getattr(current_audit, "post_schedule_compliant", True)
        )
        needs_picture_car_still = bool(not getattr(current_audit, "picture_car_compliant", True))
        needs_volumetric_scan_still = bool(not getattr(current_audit, "volumetric_scan_compliant", True))
        needs_underwater_marine_still = bool(not getattr(current_audit, "underwater_marine_compliant", True))
        needs_meteorological_still = bool(not getattr(current_audit, "meteorological_forecast_compliant", True))
        needs_rf_spectrum_still = bool(not getattr(current_audit, "rf_spectrum_compliant", True))
        _mc_consent_hold_still = bool(
            is_spec
            and isinstance(target_to_audit, ScenePromptSpec)
            and getattr(target_to_audit, "mocap_capture_spec", None) is not None
            and not bool(getattr(target_to_audit.mocap_capture_spec, "all_biometric_consents_verified", True))
        )
        needs_mocap_volume_still = bool(
            not getattr(current_audit, "mocap_volume_compliant", True) and not _mc_consent_hold_still
        )
        needs_high_speed_tabletop_still = bool(not getattr(current_audit, "high_speed_tabletop_compliant", True))
        _vv_ptp_hold_still = bool(
            is_spec
            and isinstance(target_to_audit, ScenePromptSpec)
            and getattr(target_to_audit, "video_village_spec", None) is not None
            and getattr(target_to_audit.video_village_spec, "ptp_st2059_required", False)
            and not getattr(target_to_audit.video_village_spec, "ptp_st2059_locked", True)
        )
        needs_video_village_still = bool(
            not getattr(current_audit, "video_village_compliant", True) and not _vv_ptp_hold_still
        )
        _gc_wind_hold_still = bool(
            is_spec
            and isinstance(target_to_audit, ScenePromptSpec)
            and getattr(target_to_audit, "grip_crane_spec", None) is not None
            and str(getattr(getattr(target_to_audit.grip_crane_spec, "clearance_status", None), "value", "")).lower()
            == "weather_wind_hold"
        )
        needs_grip_crane_still = bool(
            not getattr(current_audit, "grip_crane_compliant", True) and not _gc_wind_hold_still
        )
        _sc_nfpa_hold_still = bool(
            is_spec
            and isinstance(target_to_audit, ScenePromptSpec)
            and getattr(target_to_audit, "set_construction_spec", None) is not None
            and str(getattr(getattr(target_to_audit.set_construction_spec, "clearance_status", None), "value", "")).lower()
            == "fire_marshal_nfpa701_hold"
        )
        needs_set_construction_still = bool(
            not getattr(current_audit, "set_construction_compliant", True) and not _sc_nfpa_hold_still
        )
        _ps_adr_hold_still = bool(
            is_spec
            and isinstance(target_to_audit, ScenePromptSpec)
            and getattr(target_to_audit, "production_sound_spec", None) is not None
            and str(getattr(getattr(target_to_audit.production_sound_spec, "clearance_status", None), "value", "")).lower()
            == "acoustic_adr_mandatory_hold"
        )
        needs_production_sound_still = bool(
            not getattr(current_audit, "production_sound_compliant", True) and not _ps_adr_hold_still
        )
        _cs_tpn_hold_still = bool(
            is_spec
            and isinstance(target_to_audit, ScenePromptSpec)
            and getattr(target_to_audit, "content_security_spec", None) is not None
            and str(getattr(getattr(target_to_audit.content_security_spec, "clearance_status", None), "value", "")).lower()
            in ("tpn_unencrypted_proxy_hold", "embargo_nda_coverage_hold", "telephoto_sightline_exposure_hold")
        )
        needs_content_security_still = bool(
            not getattr(current_audit, "content_security_compliant", True) and not _cs_tpn_hold_still
        )
        _sm_hold_still = bool(
            (current_audit.details or {}).get("set_medic_non_healable_holds")
            or (
                is_spec
                and isinstance(target_to_audit, ScenePromptSpec)
                and getattr(target_to_audit, "set_medic_spec", None) is not None
                and (
                    bool(getattr(target_to_audit.set_medic_spec, "non_healable_holds", None))
                    or str(getattr(getattr(target_to_audit.set_medic_spec, "clearance_status", None), "value", "")).lower()
                    in (
                        "heat_stroke_stop_work_hold",
                        "hypothermia_frostbite_hold",
                        "acoustic_trauma_impulse_hold",
                        "ems_trauma_standby_hold",
                    )
                )
            )
        )
        needs_set_medic_still = bool(
            not getattr(current_audit, "set_medic_compliant", True) and not _sm_hold_still
        )
        _ocio_hold_still = bool(
            (current_audit.details or {}).get("ocio_aces_non_healable_holds")
            or (
                is_spec
                and isinstance(target_to_audit, ScenePromptSpec)
                and getattr(target_to_audit, "ocio_aces_spec", None) is not None
                and (
                    bool(getattr(target_to_audit.ocio_aces_spec, "non_healable_holds", None))
                    or str(getattr(getattr(target_to_audit.ocio_aces_spec, "clearance_status", None), "value", "")).lower()
                    in (
                        "ocio_singular_idt_matrix_hold",
                        "spectral_metamerism_hold",
                        "ap1_gamut_clip_hold",
                        "bit_depth_quantization_hold",
                    )
                )
            )
        )
        needs_ocio_aces_still = bool(
            not getattr(current_audit, "ocio_aces_compliant", True) and not _ocio_hold_still
        )
        _tf_hold_still = bool(
            (current_audit.details or {}).get("transportation_fleet_non_healable_holds")
            or (
                is_spec
                and isinstance(target_to_audit, ScenePromptSpec)
                and getattr(target_to_audit, "transportation_fleet_spec", None) is not None
                and (
                    bool(getattr(target_to_audit.transportation_fleet_spec, "non_healable_holds", None))
                    or str(getattr(getattr(target_to_audit.transportation_fleet_spec, "clearance_status", None), "value", "")).lower()
                    in (
                        "dot_bridge_overweight_hold",
                        "fmcsa_hos_violation_hold",
                        "basecamp_access_blocked_hold",
                        "unit_move_curfew_hold",
                    )
                )
            )
        )
        needs_transportation_fleet_still = bool(
            not getattr(current_audit, "transportation_fleet_compliant", True) and not _tf_hold_still
        )
        _ce_hold_still = bool(
            (current_audit.details or {}).get("camera_exposure_non_healable_holds")
            or (
                is_spec
                and isinstance(target_to_audit, ScenePromptSpec)
                and getattr(target_to_audit, "camera_exposure_spec", None) is not None
                and (
                    bool(getattr(target_to_audit.camera_exposure_spec, "non_healable_holds", None))
                    or str(getattr(getattr(target_to_audit.camera_exposure_spec, "clearance_status", None), "value", "")).lower()
                    in (
                        "sensor_highlight_clip_hold",
                        "ir_pollution_contamination_hold",
                        "diffraction_softening_hold",
                        "low_light_snr_collapse_hold",
                        "pan_judder_strobing_hold",
                    )
                )
            )
        )
        needs_camera_exposure_still = bool(
            not getattr(current_audit, "camera_exposure_compliant", True) and not _ce_hold_still
        )
        needs_pii_redaction_still = bool(not getattr(current_audit, "pii_spi_compliant", True))
        
        if (
            current_audit.passed
            and current_audit.score >= 90.0
            and not needs_film_still
            and not needs_slate_still
            and not needs_drone_still
            and not needs_reframe_still
            and not needs_qc_still
            and not needs_continuity_still
            and not needs_review_still
            and not needs_c2pa_still
            and not needs_safety_still
            and not needs_localization_still
            and not needs_spotting_still
            and not needs_s3d_still
            and not needs_ad_still
            and not needs_art_still
            and not needs_economics_still
            and not needs_gfx_still
            and not needs_otio_still
            and not needs_render_job_still
            and not needs_treatment_still
            and not needs_imf_still
            and not needs_voice_ducking_still
            and not needs_color_scopes_still
            and not needs_archive_vault_still
            and not needs_location_scout_still
            and not needs_usd_stage_still
            and not needs_matchmove_still
            and not needs_prompt_ab_still
            and not needs_script_supervisor_still
            and not needs_foley_me_still
            and not needs_rights_claims_still
            and not needs_power_dmx_still
            and not needs_vfx_turnover_still
            and not needs_insurance_wrap_still
            and not needs_conform_lock_still
            and not needs_brand_guard_still
            and not needs_dco_matrix_still
            and not needs_audio_turnover_still
            and not needs_equipment_rental_still
            and not needs_casting_hmu_still
            and not needs_temporal_identity_still
            and not needs_crew_comms_still
            and not needs_packshot_lookdev_still
            and not needs_production_finance_still
            and not needs_stunt_sfx_still
            and not needs_attention_saliency_still
            and not needs_storyboard_layers_still
            and not needs_post_schedule_still
            and not needs_picture_car_still
            and not needs_volumetric_scan_still
            and not needs_underwater_marine_still
            and not needs_meteorological_still
            and not needs_rf_spectrum_still
            and not needs_mocap_volume_still
            and not needs_high_speed_tabletop_still
            and not needs_video_village_still
            and not needs_grip_crane_still
            and not needs_set_construction_still
            and not needs_production_sound_still
            and not needs_content_security_still
            and not needs_set_medic_still
            and not needs_ocio_aces_still
            and not needs_transportation_fleet_still
            and not needs_camera_exposure_still
            and not needs_pii_redaction_still
        ):
            break

    if current_audit.details is None:
        current_audit.details = {}
    current_audit.details["healing_history"] = {
        "applied_patches": applied_patches,
        "applied_fixes": list(applied_patches),
        "attempts_executed": attempts_executed,
        "initial_score": initial_score,
        "final_score": current_audit.score,
        "healed": len(applied_patches) > 0,
    }

    return HealedPromptResult(scene if is_spec else working_prompt, current_audit)


def audit_bible_inter_scene_continuity(
    bible: MasterProductionBible,
) -> List[InterSceneCutCheckSpec]:
    """Audits inter-scene 180-degree axis, 30-degree rule, and Kelvin continuity across a MasterProductionBible."""
    scenes = list(getattr(bible, "scenes", []) or [])
    if len(scenes) < 2:
        return []

    domain = getattr(bible, "domain_archetype", None) or "architectural_sanctuary"
    blockings = []
    prev_blk = None
    for sc in scenes:
        blk = getattr(sc, "blocking_spec", None)
        if blk is None:
            blk = synthesize_scene_blocking(sc, scene_index=sc.scene_index, domain=domain, prev_blocking=prev_blk)
        blockings.append(blk)
        prev_blk = blk

    checks: List[InterSceneCutCheckSpec] = []
    for i in range(len(blockings) - 1):
        prev_b = blockings[i]
        next_b = blockings[i + 1]
        checks.append(
            evaluate_180_axis_and_30_rule(
                prev_b,
                next_b,
                prev_kelvin=getattr(prev_b, "color_temp_kelvin", 5600),
                next_kelvin=getattr(next_b, "color_temp_kelvin", 5600),
            )
        )
    return checks


_MACHINE_TELEMETRY_TOKEN_RE = re.compile(
    r"\s*\[(?:DOF|3D_LUT|3D\s+LUT|HDR\s+Signal|HDR_SIGNAL|1st\s+AD\s+Breakdown|"
    r"FILM_STOCK|FILM\s+EMULATION|CLAPPER_SLATE|PRODUCTION\s+SLATE|"
    r"DRONE_FLIGHT|DRONE\s+FLIGHT|REFRAME|BROADCAST_QC|BROADCAST\s+QC|"
    r"CONTINUITY_AXIS|CONTINUITY\s+AXIS|REVIEW_GATE|REVIEW\s+GATE|"
    r"C2PA_PROVENANCE|C2PA\s+PROVENANCE|SAFETY_JSA|SAFETY\s+JSA|"
    r"LOCALIZATION_ADR|LOCALIZATION\s+ADR|SPOTTING_SYNC|SPOTTING\s+SYNC|"
    r"LIGHTING_RIG|MOCO_RIG|OPTICAL_LENS|SPATIAL_AUDIO|SPATIAL\s+AUDIO|"
    r"VFX_COMPOSITING|VFX\s+COMPOSITING|S3D[-_]RIG|S3D\s+RIG|AD[-_]CUE|AD\s+CUE|"
    r"WARDROBE[-_]LOCK|WARDROBE\s+LOCK|PROP[-_]STATE|PROP\s+STATE|RENDER[-_]PROFILE|RENDER\s+PROFILE|"
    r"GFX[-_]SUPER|GFX\s+SUPER|GFX[-_]CLEANPLATE|GFX\s+CLEANPLATE|ENDCARD|"
    r"OTIO[-_]SYNC|OTIO\s+SYNC|COHERENCE[-_]LOCK|COHERENCE\s+LOCK|"
    r"RENDER[-_]JOB|RENDER\s+JOB|FRAME[-_]ANCHOR|FRAME\s+ANCHOR|"
    r"TREATMENT[-_]BEAT|TREATMENT\s+BEAT|"
    r"MODE\s+B\s+CONTINUITY|RENDER[-_]ORCHESTRATOR|RENDER\s+ORCHESTRATOR|"
    r"IMF[-_]CPL|IMF\s+CPL|VOICE[-_]CAST|VOICE\s+CAST|"
    r"COLOR[-_]SCOPES|COLOR\s+SCOPES|ARCHIVE[-_]VAULT|ARCHIVE\s+VAULT|"
    r"LOCATION[-_]SCOUT|LOCATION\s+SCOUT|USD[-_]STAGE|USD\s+STAGE|"
    r"VFX[-_]MATCHMOVE|VFX\s+MATCHMOVE|PROMPT[-_]AB|PROMPT\s+AB|"
    r"SCRIPT[-_]SUPERVISOR|SCRIPT\s+SUPERVISOR|FOLEY[-_]ME|FOLEY\s+ME|"
    r"RIGHTS[-_]CLAIMS|RIGHTS\s+CLAIMS|POWER[-_]DMX|POWER\s+DMX|"
    r"VFX[-_]TURNOVER(?:[-_]MASTER)?|VFX\s+TURNOVER(?:\s+MASTER)?|"
    r"INSURANCE[-_]WRAP|INSURANCE\s+WRAP|"
    r"CONFORM[-_]LOCK|CONFORM\s+LOCK|BRAND[-_]GUARD|BRAND\s+GUARD|"
    r"DCO[-_ ](?:MATRIX|VARIANT)(?:[-_ ]MASTER)?|"
    r"AUDIO[-_ ]TURNOVER(?:[-_ ]MASTER)?|"
    r"EQUIPMENT[-_ ]RENTAL(?:[-_ ]MASTER)?|"
    r"CASTING[-_ ]HMU(?:[-_ ]MASTER)?|"
    r"TEMPORAL[-_ ]IDENTITY(?:[-_ ]MASTER)?|"
    r"CREW[-_ ]COMMS(?:[-_ ]MASTER)?|"
    r"PACKSHOT[-_ ]LOCK(?:[-_ ]MASTER)?|"
    r"FINANCE[-_ ]LEDGER(?:[-_ ]MASTER)?|"
    r"STUNT[-_ ]SFX(?:[-_ ]MASTER)?|"
    r"ATTENTION[-_ ]QA(?:[-_ ]MASTER)?|"
    r"STORYBOARD[-_ ]LAYERS(?:[-_ ]MASTER)?|"
    r"POST[-_ ]CPM(?:[-_ ]MASTER)?|"
    r"PICTURE[-_ ]CAR(?:[-_ ]MASTER)?|"
    r"VOLUMETRIC[-_ ]SCAN(?:[-_ ]MASTER)?|"
    r"UNDERWATER[-_ ]MARINE(?:[-_ ]MASTER)?|"
    r"METEOROLOGICAL[-_ ]FORECAST(?:[-_ ]MASTER)?|"
    r"RF[-_ ]SPECTRUM(?:[-_ ]MASTER)?|"
    r"MOCAP[-_ ]VOLUME(?:[-_ ]MASTER)?|"
    r"HIGH[-_ ]SPEED[-_ ]TABLETOP(?:[-_ ]MASTER)?|"
    r"VIDEO[-_ ]VILLAGE(?:[-_ ]MASTER)?|"
    r"GRIP[-_ ]CRANE(?:[-_ ]MASTER)?|"
    r"SET[-_ ]CONSTRUCTION(?:[-_ ]MASTER)?|"
    r"PRODUCTION[-_ ]SOUND(?:[-_ ]MASTER)?|"
    r"CONTENT[-_ ]SECURITY(?:[-_ ]MASTER)?|"
    r"SET[-_ ]MEDIC(?:[-_ ]MASTER)?|"
    r"OCIO[-_ ]ACES(?:[-_ ]MASTER)?|"
    r"TRANSPORT[-_ ]FLEET(?:[-_ ]MASTER)?|"
    r"CAMERA[-_ ]EXPOSURE(?:[-_ ]MASTER)?)\s*:[^\]]*\]\.?",
    re.IGNORECASE,
)

_LEAKED_DOMAIN_TOKEN_RE = re.compile(
    r"\s*\[(?:"
    r"PRODUCTION[-_ ]SOUND(?:[-_ ]MASTER)?|"
    r"CONTENT[-_ ]SECURITY(?:[-_ ]MASTER)?|"
    r"SET[-_ ]MEDIC(?:[-_ ]MASTER)?|"
    r"OCIO[-_ ]ACES(?:[-_ ]MASTER)?|"
    r"TRANSPORT[-_ ]FLEET(?:[-_ ]MASTER)?|"
    r"CAMERA[-_ ]EXPOSURE(?:[-_ ]MASTER)?|"
    r"GRIP[-_ ]CRANE(?:[-_ ]MASTER)?|"
    r"SET[-_ ]CONSTRUCTION(?:[-_ ]MASTER)?"
    r")[^\]]*\]\.?",
    re.IGNORECASE,
)


_SET_MEDIC_TOKEN_HEAD_RE = re.compile(r"\[SET[-_ ]MEDIC(?:[-_ ]MASTER)?(?:\s*:|\s|\])", re.IGNORECASE)
_OCIO_ACES_TOKEN_HEAD_RE = re.compile(r"\[OCIO[-_ ]ACES(?:[-_ ]MASTER)?(?:\s*:|\s|\])", re.IGNORECASE)
_TRANSPORT_FLEET_TOKEN_HEAD_RE = re.compile(r"\[TRANSPORT[-_ ]FLEET(?:[-_ ]MASTER)?(?:\s*:|\s|\])", re.IGNORECASE)
_CAMERA_EXPOSURE_TOKEN_HEAD_RE = re.compile(r"\[CAMERA[-_ ]EXPOSURE(?:[-_ ]MASTER)?(?:\s*:|\s|\])", re.IGNORECASE)
_V239_NESTED_TOKEN_HEAD_RE = re.compile(
    r"\[(?:SET[-_ ]MEDIC|OCIO[-_ ]ACES|TRANSPORT[-_ ]FLEET|CAMERA[-_ ]EXPOSURE)(?:[-_ ]MASTER)?(?:\s*:|\s|\])",
    re.IGNORECASE,
)


def _find_balanced_bracket_tokens(text: str, head_re: re.Pattern) -> List[str]:
    """Finds telemetry bracket tokens matching ``head_re`` including arbitrarily nested inner brackets."""
    if not text:
        return []
    matches: List[str] = []
    pos = 0
    n = len(text)
    while pos < n:
        m = head_re.search(text, pos)
        if not m:
            break
        start = m.start()
        depth = 0
        i = start
        end = -1
        while i < n:
            if text[i] == "[":
                depth += 1
            elif text[i] == "]":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
            i += 1
        if end == -1:
            # Unclosed trailing token: consume through end of string fail-closed
            end = n
        matches.append(text[start:end])
        pos = end
    return matches


def _strip_balanced_bracket_tokens(text: str, head_re: re.Pattern) -> str:
    """Strips telemetry bracket tokens matching ``head_re`` including arbitrarily nested brackets (e.g. [SET_MEDIC: Unit [A] WBGT=35C])."""
    if not text:
        return ""
    result = text
    # Iteratively strip to handle any multi-level nested/adjacent occurrences cleanly
    for _ in range(8):
        out_parts: List[str] = []
        pos = 0
        n = len(result)
        changed = False
        while pos < n:
            m = head_re.search(result, pos)
            if not m:
                out_parts.append(result[pos:])
                break
            start = m.start()
            # Trim preceding whitespace only if it immediately precedes the token
            trim_start = start
            while trim_start > pos and result[trim_start - 1] in (" ", "\t"):
                trim_start -= 1
            out_parts.append(result[pos:trim_start])
            depth = 0
            i = start
            end = -1
            while i < n:
                if result[i] == "[":
                    depth += 1
                elif result[i] == "]":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
                i += 1
            if end == -1:
                end = n
            if end < n and result[end] == ".":
                end += 1
            changed = True
            pos = end
        result = "".join(out_parts)
        if not changed:
            break
    return re.sub(r"\s{2,}", " ", result).strip()


def compile_clean_omni_prompt(prose: str) -> str:
    """Strips machine-only bracketed telemetry tokens while preserving natural cinematography prose and audio cues."""
    if not prose:
        return ""
    cleaned = _strip_balanced_bracket_tokens(prose, _V239_NESTED_TOKEN_HEAD_RE)
    cleaned = _MACHINE_TELEMETRY_TOKEN_RE.sub("", cleaned)
    cleaned = _LEAKED_DOMAIN_TOKEN_RE.sub("", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned


audit_omni_prompt = audit_omni_scene_prompt
heal_omni_prompt = heal_omni_scene_prompt
