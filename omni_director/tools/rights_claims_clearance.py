"""Commercial Rights, Legal Disclaimer Supers & Music/Talent Clearance Engine (PM-FEAT-047).

Provides deterministic Clearcast/FTC/NAD reading-speed hold-time math (3 words/sec + 1.0s
minimum 2.0s floor), 1080p frame-height readability gating (>= 30.0px), C2PA likeness
consent expiration alignment, music sync & master licensing schedules, [RIGHTS_CLAIMS: ...]
telemetry tokens, and JSON/CSV/Markdown compliance bundle exports.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    ClaimRiskTierEnum,
    ClearanceApprovalStatusEnum,
    LegalDisclaimerSuperSpec,
    LikenessConsentStatus,
    MasterProductionBible,
    MasterRightsClaimsManifest,
    MediaUsageTerritoryEnum,
    MusicRightsTypeEnum,
    MusicSyncLicenseSpec,
    ScenePromptSpec,
    SceneRightsClaimsSpec,
    TalentUsageRightSpec,
    __version__,
)

MIN_RENDERED_PX_1080P = 30.0
MIN_HOLD_FLOOR_SEC = 2.0

_FALLBACK_DOMAIN_RIGHTS_CLAIMS_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "regulatory_body": "FTC / NHTSA / Clearcast",
        "regulatory_framework": "FTC / Clearcast / NHTSA Safety",
        "risk_tier": ClaimRiskTierEnum.HIGH_REGULATED_SUBSTANTIATED,
        "claim_template": "Professional driver on closed course. Pre-production prototype shown.",
        "substantiation_doc_ref": "SUBST-AUTO-2026-01",
        "font_height_pct_frame": 3.0,
        "territories": [
            MediaUsageTerritoryEnum.GLOBAL_DIGITAL,
            MediaUsageTerritoryEnum.NORTH_AMERICA_BROADCAST,
            MediaUsageTerritoryEnum.EU_UK_CLEARCAST,
        ],
        "talent_role": "Precision Stunt Driver (Composite)",
        "union_status": "SAG-AFTRA Commercial / AI Likeness Cleared",
        "talent_buyout_usd": 4500.0,
        "talent_term_months": 24,
        "expiry_date": "2028-12-31",
        "music_rights_type": MusicRightsTypeEnum.ORIGINAL_COMMISSIONED_WORK_FOR_HIRE,
        "pro_society": "ASCAP",
        "sync_fee_usd": 2500.0,
        "master_fee_usd": 2500.0,
    },
    "culinary_asmr": {
        "regulatory_body": "FTC / FDA / ASA",
        "regulatory_framework": "FTC / FDA Serving & Nutrition",
        "risk_tier": ClaimRiskTierEnum.MODERATE_COMPARATIVE,
        "claim_template": "Dramatization. Serving suggestion only. Ingredients may vary.",
        "substantiation_doc_ref": "SUBST-CUL-2026-01",
        "font_height_pct_frame": 3.0,
        "territories": [
            MediaUsageTerritoryEnum.GLOBAL_DIGITAL,
            MediaUsageTerritoryEnum.NORTH_AMERICA_BROADCAST,
        ],
        "talent_role": "Hand Model / Culinary Stylist",
        "union_status": "Non-Union / AI Composite Disclosure",
        "talent_buyout_usd": 1800.0,
        "talent_term_months": 18,
        "expiry_date": "2028-06-30",
        "music_rights_type": MusicRightsTypeEnum.ORIGINAL_COMMISSIONED_WORK_FOR_HIRE,
        "pro_society": "BMI",
        "sync_fee_usd": 1200.0,
        "master_fee_usd": 1200.0,
    },
    "luxury_fashion": {
        "regulatory_body": "FTC / Clearcast / ARPP",
        "regulatory_framework": "Clearcast / ARPP Luxury Provenance",
        "risk_tier": ClaimRiskTierEnum.LOW_OBSERVATIONAL,
        "claim_template": "Limited atelier edition. Availability varies by flagship boutique.",
        "substantiation_doc_ref": "SUBST-LUX-2026-01",
        "font_height_pct_frame": 2.9,
        "territories": [
            MediaUsageTerritoryEnum.GLOBAL_DIGITAL,
            MediaUsageTerritoryEnum.EU_UK_CLEARCAST,
            MediaUsageTerritoryEnum.CINEMA_THEATRICAL,
        ],
        "talent_role": "Principal Editorial Muse",
        "union_status": "SAG-AFTRA / EU AI Act Art. 50 Cleared",
        "talent_buyout_usd": 6500.0,
        "talent_term_months": 12,
        "expiry_date": "2027-12-31",
        "music_rights_type": MusicRightsTypeEnum.SYNC_AND_MASTER_LICENSED,
        "pro_society": "PRS / SACEM",
        "sync_fee_usd": 3500.0,
        "master_fee_usd": 3500.0,
    },
    "kinetic_action": {
        "regulatory_body": "FTC / ASA / SAG-AFTRA",
        "regulatory_framework": "FTC / Clearcast Stunt & Performance",
        "risk_tier": ClaimRiskTierEnum.HIGH_REGULATED_SUBSTANTIATED,
        "claim_template": "Stunt professionals under supervised rigging. Do not attempt.",
        "substantiation_doc_ref": "SUBST-ACT-2026-01",
        "font_height_pct_frame": 3.1,
        "territories": [
            MediaUsageTerritoryEnum.GLOBAL_DIGITAL,
            MediaUsageTerritoryEnum.NORTH_AMERICA_BROADCAST,
            MediaUsageTerritoryEnum.APAC_SOCIAL_OTT,
        ],
        "talent_role": "Action Athlete / Stunt Performer",
        "union_status": "SAG-AFTRA Commercial Stunt Scale",
        "talent_buyout_usd": 5200.0,
        "talent_term_months": 24,
        "expiry_date": "2028-12-31",
        "music_rights_type": MusicRightsTypeEnum.ORIGINAL_COMMISSIONED_WORK_FOR_HIRE,
        "pro_society": "ASCAP",
        "sync_fee_usd": 2200.0,
        "master_fee_usd": 2200.0,
    },
    "tech_hardware": {
        "regulatory_body": "FTC / NAD / Clearcast",
        "regulatory_framework": "NAD / FTC Technical Benchmark",
        "risk_tier": ClaimRiskTierEnum.HIGH_REGULATED_SUBSTANTIATED,
        "claim_template": "Simulated UI sequence. Battery and speed vary by configuration.",
        "substantiation_doc_ref": "SUBST-TECH-2026-01",
        "font_height_pct_frame": 3.0,
        "territories": [
            MediaUsageTerritoryEnum.GLOBAL_DIGITAL,
            MediaUsageTerritoryEnum.NORTH_AMERICA_BROADCAST,
            MediaUsageTerritoryEnum.APAC_SOCIAL_OTT,
        ],
        "talent_role": "Studio Engineer Voiceover",
        "union_status": "Non-Union / AI Composite Disclosure",
        "talent_buyout_usd": 2000.0,
        "talent_term_months": 24,
        "expiry_date": "2028-12-31",
        "music_rights_type": MusicRightsTypeEnum.ORIGINAL_COMMISSIONED_WORK_FOR_HIRE,
        "pro_society": "BMI",
        "sync_fee_usd": 1800.0,
        "master_fee_usd": 1800.0,
    },
    "architectural_sanctuary": {
        "regulatory_body": "FTC / ASA / Clearcast",
        "regulatory_framework": "ASA / FTC Architectural Claims",
        "risk_tier": ClaimRiskTierEnum.LOW_OBSERVATIONAL,
        "claim_template": "Architectural staging shown. Dimensions and finishes illustrative.",
        "substantiation_doc_ref": "SUBST-ARCH-2026-01",
        "font_height_pct_frame": 3.0,
        "territories": [
            MediaUsageTerritoryEnum.GLOBAL_DIGITAL,
            MediaUsageTerritoryEnum.EU_UK_CLEARCAST,
        ],
        "talent_role": "Ambient Lifestyle Resident",
        "union_status": "Non-Union / AI Composite Disclosure",
        "talent_buyout_usd": 1500.0,
        "talent_term_months": 24,
        "expiry_date": "2028-12-31",
        "music_rights_type": MusicRightsTypeEnum.ROYALTY_FREE_PRODUCTION_LIBRARY,
        "pro_society": "ASCAP",
        "sync_fee_usd": 950.0,
        "master_fee_usd": 950.0,
    },
}


def compute_disclaimer_min_hold_sec(claim_text: str) -> Tuple[int, float]:
    """Computes Clearcast/FTC word count and minimum hold duration (max(2.0, words/3.0 + 1.0))."""
    words = [w for w in str(claim_text or "").strip().split() if w]
    word_count = len(words)
    required_min_hold_sec = round(max(MIN_HOLD_FLOOR_SEC, (word_count / 3.0) + 1.0), 2)
    return word_count, required_min_hold_sec


def evaluate_disclaimer_readability(
    spec_or_text: Union[LegalDisclaimerSuperSpec, str],
    allocated_hold_sec: Optional[float] = None,
    font_height_pct_frame: Optional[float] = None,
) -> LegalDisclaimerSuperSpec:
    """Evaluates 1080p pixel height (>= 30.0px) and hold duration (>= required_min_hold_sec)."""
    if isinstance(spec_or_text, LegalDisclaimerSuperSpec):
        base = spec_or_text.model_copy(deep=True)
        claim_text = base.claim_text
        alloc_hold = float(
            allocated_hold_sec if allocated_hold_sec is not None else base.allocated_hold_sec
        )
        font_pct = float(
            font_height_pct_frame
            if font_height_pct_frame is not None
            else base.font_height_pct_frame
        )
    else:
        claim_text = str(spec_or_text or "")
        alloc_hold = float(allocated_hold_sec if allocated_hold_sec is not None else 3.0)
        font_pct = float(font_height_pct_frame if font_height_pct_frame is not None else 3.0)
        base = LegalDisclaimerSuperSpec(
            super_id="SUP_01",
            scene_index=1,
            claim_text=claim_text,
            allocated_hold_sec=alloc_hold,
            font_height_pct_frame=font_pct,
        )

    word_count, req_min_hold = compute_disclaimer_min_hold_sec(claim_text)
    rendered_px_1080p = round(1080.0 * (font_pct / 100.0), 1)
    hold_ok = alloc_hold >= req_min_hold
    height_ok = rendered_px_1080p >= MIN_RENDERED_PX_1080P
    readability_passed = bool(hold_ok and height_ok)

    if not hold_ok:
        approval_status = ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD
    elif not height_ok:
        approval_status = ClearanceApprovalStatusEnum.PENDING_LEGAL_REVIEW
    else:
        approval_status = ClearanceApprovalStatusEnum.CLEARED

    base.word_count = word_count
    base.required_min_hold_sec = req_min_hold
    base.allocated_hold_sec = round(alloc_hold, 2)
    base.font_height_pct_frame = round(font_pct, 2)
    base.rendered_px_1080p = rendered_px_1080p
    base.readability_passed = readability_passed
    base.approval_status = approval_status
    return base


def _resolve_domain_profile(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = str(getattr(bible, "domain_archetype", "") or "architectural_sanctuary").strip().lower()
    if hasattr(getattr(bible, "domain_archetype", None), "value"):
        raw_arch = str(bible.domain_archetype.value).strip().lower()
    if raw_arch not in _FALLBACK_DOMAIN_RIGHTS_CLAIMS_PROFILES:
        corpus = f"{getattr(bible, 'project_title', '')} {getattr(bible, 'logline', '')}".lower()
        if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor")):
            raw_arch = "automotive_robotics"
        elif any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "asmr")):
            raw_arch = "culinary_asmr"
        elif any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch")):
            raw_arch = "luxury_fashion"
        elif any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint")):
            raw_arch = "kinetic_action"
        elif any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech")):
            raw_arch = "tech_hardware"
        else:
            raw_arch = "architectural_sanctuary"

    merged = dict(_FALLBACK_DOMAIN_RIGHTS_CLAIMS_PROFILES[raw_arch])
    merged["domain_archetype"] = raw_arch
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _parse_scene_duration_sec(
    scene: ScenePromptSpec,
    total_scenes: int,
    total_runtime: float,
) -> float:
    ts = str(getattr(scene, "timestamp_range", "") or "")
    mmss = re.findall(r"(\d{1,2}):(\d{2})", ts)
    if len(mmss) >= 2:
        t0 = int(mmss[0][0]) * 60 + int(mmss[0][1])
        t1 = int(mmss[1][0]) * 60 + int(mmss[1][1])
        if t1 > t0:
            return max(2.0, round(float(t1 - t0), 2))
    nums = [float(m.group(1)) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*s\b", ts, re.IGNORECASE)]
    if len(nums) >= 2 and nums[1] > nums[0]:
        return max(2.0, round(nums[1] - nums[0], 2))
    return max(2.0, round(float(total_runtime) / max(1, total_scenes), 2))


def _coerce_territories(raw: Any) -> List[MediaUsageTerritoryEnum]:
    out: List[MediaUsageTerritoryEnum] = []
    for item in (raw or [MediaUsageTerritoryEnum.GLOBAL_DIGITAL]):
        if isinstance(item, MediaUsageTerritoryEnum):
            out.append(item)
        else:
            s = str(item).strip().lower()
            matched = next((m for m in MediaUsageTerritoryEnum if m.value == s), None)
            if matched is not None:
                out.append(matched)
    return out or [MediaUsageTerritoryEnum.GLOBAL_DIGITAL]


def format_rights_claims_token(scene_spec: SceneRightsClaimsSpec) -> str:
    """Formats the machine-parseable [RIGHTS_CLAIMS: ...] telemetry token (PM-FEAT-047)."""
    disclaimers = list(getattr(scene_spec, "disclaimers", None) or [])
    min_hold = max((float(d.required_min_hold_sec) for d in disclaimers), default=2.0)
    alloc_hold = min((float(d.allocated_hold_sec) for d in disclaimers), default=3.0) if disclaimers else 3.0
    px_1080 = min((float(d.rendered_px_1080p) for d in disclaimers), default=32.4) if disclaimers else 32.4
    st_val = (
        scene_spec.clearance_status.value
        if hasattr(scene_spec.clearance_status, "value")
        else str(scene_spec.clearance_status)
    )
    return (
        f"[RIGHTS_CLAIMS: SC{scene_spec.scene_index:02d} | claims={len(disclaimers)} | "
        f"min_hold={min_hold:.2f}s | alloc_hold={alloc_hold:.2f}s | "
        f"px1080={px_1080:.1f}px | deficit={float(scene_spec.hold_time_deficit_sec):.2f}s | "
        f"cue={scene_spec.music_cue_id} | status={st_val}]"
    )


def _check_c2pa_consent_alignment(
    bible: MasterProductionBible,
    talent_role: str,
    talent_expiry_date: str,
) -> bool:
    c2pa = getattr(bible, "master_c2pa_provenance", None)
    if c2pa is None:
        return True
    if not getattr(c2pa, "all_likeness_consents_verified", True):
        return False
    records = list(
        getattr(c2pa, "talent_consents", None)
        or getattr(c2pa, "talent_likeness_records", None)
        or []
    )
    if not records:
        return True
    role_lower = talent_role.lower()
    for rec in records:
        st = getattr(rec, "consent_status", LikenessConsentStatus.ORIGINAL_COMPOSITE_PERSONA)
        if st in (LikenessConsentStatus.PENDING_CONSENT, LikenessConsentStatus.REVOKED):
            return False
        exp = getattr(rec, "expiration_date", None)
        char_name = str(getattr(rec, "character_name", "") or "").lower()
        if exp and (not char_name or char_name in role_lower or len(records) == 1):
            if str(exp) < str(talent_expiry_date):
                return False
    return True


def compile_rights_claims_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterRightsClaimsManifest:
    """Compiles MasterRightsClaimsManifest with Clearcast hold-time & C2PA consent alignment."""
    profile = _resolve_domain_profile(bible, domain_profile)
    arch = str(profile.get("domain_archetype", "architectural_sanctuary"))
    regulatory_body = str(profile.get("regulatory_body", "FTC / Clearcast / ASA"))
    regulatory_framework = str(profile.get("regulatory_framework", regulatory_body))
    territories = _coerce_territories(profile.get("territories"))
    font_pct = float(profile.get("font_height_pct_frame", 3.0))

    raw_risk = profile.get("risk_tier", ClaimRiskTierEnum.LOW_OBSERVATIONAL)
    if isinstance(raw_risk, ClaimRiskTierEnum):
        risk_tier = raw_risk
    else:
        risk_tier = next(
            (m for m in ClaimRiskTierEnum if m.value == str(raw_risk).lower()),
            ClaimRiskTierEnum.LOW_OBSERVATIONAL,
        )

    # Talent usage rights (derived from characters + C2PA likeness records)
    talent_rights: List[TalentUsageRightSpec] = []
    characters = list(getattr(bible, "characters", None) or [])
    base_buyout = float(profile.get("talent_buyout_usd", 1800.0))
    base_term = int(profile.get("talent_term_months", 24))
    base_expiry = str(profile.get("expiry_date", "2028-12-31"))
    union_status = str(profile.get("union_status", "Non-Union / AI Composite Disclosure"))

    if characters:
        for idx, ch in enumerate(characters, start=1):
            role_name = str(getattr(ch, "name", f"Principal {idx}") or f"Principal {idx}")
            aligned = _check_c2pa_consent_alignment(bible, role_name, base_expiry)
            talent_rights.append(
                TalentUsageRightSpec(
                    talent_role=role_name,
                    union_status=union_status,
                    territories=territories,
                    term_months=base_term,
                    expiry_date=base_expiry,
                    buyout_fee_usd=round(base_buyout if idx == 1 else base_buyout * 0.65, 2),
                    c2pa_consent_aligned=aligned,
                )
            )
    else:
        default_role = str(profile.get("talent_role", "Principal Subject"))
        talent_rights.append(
            TalentUsageRightSpec(
                talent_role=default_role,
                union_status=union_status,
                territories=territories,
                term_months=base_term,
                expiry_date=base_expiry,
                buyout_fee_usd=round(base_buyout, 2),
                c2pa_consent_aligned=_check_c2pa_consent_alignment(bible, default_role, base_expiry),
            )
        )

    # Music sync & master license
    master_bgm = getattr(bible, "master_bgm", None)
    cue_title = str(
        getattr(master_bgm, "genre_style", None)
        or getattr(master_bgm, "mood", None)
        or f"{getattr(bible, 'project_title', 'Omni')} Main Score"
    )[:64]
    raw_music_type = profile.get(
        "music_rights_type", MusicRightsTypeEnum.ORIGINAL_COMMISSIONED_WORK_FOR_HIRE
    )
    music_rights_type = (
        raw_music_type
        if isinstance(raw_music_type, MusicRightsTypeEnum)
        else next(
            (m for m in MusicRightsTypeEnum if m.value == str(raw_music_type).lower()),
            MusicRightsTypeEnum.ORIGINAL_COMMISSIONED_WORK_FOR_HIRE,
        )
    )
    music_licenses = [
        MusicSyncLicenseSpec(
            cue_id="CUE_01",
            cue_title=cue_title,
            rights_type=music_rights_type,
            master_owner="Omni Production Studio",
            publisher="Omni Score Publishing",
            pro_society=str(profile.get("pro_society", "ASCAP")),
            territories=territories,
            term_months=int(profile.get("talent_term_months", 24)),
            sync_fee_usd=round(float(profile.get("sync_fee_usd", 1500.0)), 2),
            master_fee_usd=round(float(profile.get("master_fee_usd", 1500.0)), 2),
            cleared=True,
        )
    ]

    # Endcard margin check from master_motion_graphics if present
    gfx = getattr(bible, "master_motion_graphics", None)
    endcard = getattr(gfx, "endcard", None) if gfx is not None else None
    endcard_tail_idx = int(getattr(endcard, "reserved_tail_scene_index", 0) or 0) if endcard else 0
    endcard_dur_sec = float(getattr(endcard, "duration_sec", 0.0) or 0.0) if endcard else 0.0

    scenes: List[ScenePromptSpec] = list(getattr(bible, "scenes", None) or [])
    total_scenes = max(1, len(scenes))
    total_runtime = float(getattr(bible, "total_runtime_seconds", 32) or 32)
    claim_template = str(
        profile.get("claim_template", "Dramatization. Illustrative product demonstration.")
    )
    subst_ref = str(profile.get("substantiation_doc_ref", "SUBST-2026-001"))

    scene_clearances: List[SceneRightsClaimsSpec] = []
    talent_refs = [t.talent_role for t in talent_rights]

    for idx, sc in enumerate(scenes, start=1):
        sc_idx = int(getattr(sc, "scene_index", idx) or idx)
        sc_title = str(getattr(sc, "scene_title", f"Scene {sc_idx}") or f"Scene {sc_idx}")
        sc_dur = _parse_scene_duration_sec(sc, total_scenes=total_scenes, total_runtime=total_runtime)
        avail_window = sc_dur
        if endcard is not None and (endcard_tail_idx == sc_idx or idx == len(scenes)):
            avail_window = max(2.2, round(sc_dur - endcard_dur_sec, 2))

        existing_sc = getattr(sc, "rights_claims_spec", None)
        raw_disclaimers = (
            list(getattr(existing_sc, "disclaimers", None) or [])
            if isinstance(existing_sc, SceneRightsClaimsSpec)
            else []
        )

        evaluated_disclaimers: List[LegalDisclaimerSuperSpec] = []
        if raw_disclaimers:
            for d in raw_disclaimers:
                evaluated_disclaimers.append(evaluate_disclaimer_readability(d))
        else:
            _, req_hold = compute_disclaimer_min_hold_sec(claim_template)
            alloc_hold = round(min(avail_window, max(req_hold + 0.5, 4.0)), 2)
            if alloc_hold < req_hold and avail_window >= req_hold:
                alloc_hold = req_hold
            super_spec = LegalDisclaimerSuperSpec(
                super_id=f"SUP_SC{sc_idx:02d}_01",
                scene_index=sc_idx,
                claim_text=claim_template,
                substantiation_doc_ref=subst_ref,
                risk_tier=risk_tier,
                allocated_hold_sec=alloc_hold,
                font_height_pct_frame=font_pct,
            )
            evaluated_disclaimers.append(evaluate_disclaimer_readability(super_spec))

        hold_deficit = round(
            sum(max(0.0, d.required_min_hold_sec - d.allocated_hold_sec) for d in evaluated_disclaimers),
            2,
        )
        if any(d.approval_status == ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD for d in evaluated_disclaimers):
            sc_status = ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD
        elif any(not d.readability_passed for d in evaluated_disclaimers):
            sc_status = ClearanceApprovalStatusEnum.PENDING_LEGAL_REVIEW
        else:
            sc_status = ClearanceApprovalStatusEnum.CLEARED

        sc_spec = SceneRightsClaimsSpec(
            scene_index=sc_idx,
            scene_title=sc_title,
            regulatory_framework=regulatory_framework,
            disclaimers=evaluated_disclaimers,
            talent_rights_refs=talent_refs,
            music_cue_id=music_licenses[0].cue_id if music_licenses else "CUE_01",
            hold_time_deficit_sec=hold_deficit,
            clearance_status=sc_status,
            rights_token="",
        )
        sc_spec.rights_token = format_rights_claims_token(sc_spec)
        scene_clearances.append(sc_spec)

    total_claims = sum(len(sc.disclaimers) for sc in scene_clearances)
    readable_supers = sum(1 for sc in scene_clearances for d in sc.disclaimers if d.readability_passed)
    blocked_scenes = sum(
        1 for sc in scene_clearances if sc.clearance_status == ClearanceApprovalStatusEnum.BLOCKED_INSUFFICIENT_HOLD
    )
    total_talent_usd = round(sum(t.buyout_fee_usd for t in talent_rights), 2)
    total_music_usd = round(sum(m.sync_fee_usd + m.master_fee_usd for m in music_licenses), 2)
    earliest_expiry = min((t.expiry_date for t in talent_rights if t.expiry_date), default="2027-12-31")

    compliance_token = (
        f"[RIGHTS_CLAIMS_MASTER: claims={total_claims} | readable={readable_supers}/{total_claims} | "
        f"blocked={blocked_scenes} | buyout=${total_talent_usd + total_music_usd:.0f} | "
        f"exp={earliest_expiry}]"
    )

    return MasterRightsClaimsManifest(
        project_title=str(getattr(bible, "project_title", "Omni Production") or "Omni Production"),
        manifest_version=__version__,
        domain_archetype=arch,
        regulatory_body=regulatory_body,
        total_claims_count=total_claims,
        readable_supers_count=readable_supers,
        blocked_scenes_count=blocked_scenes,
        total_talent_buyout_usd=total_talent_usd,
        total_music_licensing_usd=total_music_usd,
        earliest_expiry_date=earliest_expiry,
        talent_rights=talent_rights,
        music_licenses=music_licenses,
        scene_clearances=scene_clearances,
        compliance_token=compliance_token,
    )


def synthesize_default_rights_claims_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterRightsClaimsManifest:
    """Synthesizes default Commercial Rights, Legal Supers & Licensing Manifest (PM-FEAT-047)."""
    return compile_rights_claims_manifest(bible, domain_profile=domain_profile)


def _resolve_manifest(
    bible: MasterProductionBible,
    manifest: Optional[MasterRightsClaimsManifest],
) -> MasterRightsClaimsManifest:
    if isinstance(manifest, MasterRightsClaimsManifest):
        return manifest
    existing = getattr(bible, "master_rights_claims", None)
    if isinstance(existing, MasterRightsClaimsManifest) and existing.scene_clearances:
        return existing
    return compile_rights_claims_manifest(bible)


def export_rights_claims_json(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterRightsClaimsManifest] = None,
) -> Path:
    """Writes rights_claims_manifest.json to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    dest = out_path / "rights_claims_manifest.json"
    dest.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return dest


def export_legal_supers_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterRightsClaimsManifest] = None,
) -> Path:
    """Writes legal_supers_clearance.csv to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "super_id",
        "scene_index",
        "claim_text",
        "substantiation_doc_ref",
        "risk_tier",
        "word_count",
        "required_min_hold_sec",
        "allocated_hold_sec",
        "font_height_pct_frame",
        "rendered_px_1080p",
        "readability_passed",
        "approval_status",
    ])
    for sc in resolved.scene_clearances:
        for d in sc.disclaimers:
            writer.writerow([
                d.super_id,
                d.scene_index,
                d.claim_text,
                d.substantiation_doc_ref,
                d.risk_tier.value if hasattr(d.risk_tier, "value") else str(d.risk_tier),
                d.word_count,
                d.required_min_hold_sec,
                d.allocated_hold_sec,
                d.font_height_pct_frame,
                d.rendered_px_1080p,
                str(d.readability_passed).lower(),
                d.approval_status.value if hasattr(d.approval_status, "value") else str(d.approval_status),
            ])
    dest = out_path / "legal_supers_clearance.csv"
    dest.write_text(buf.getvalue(), encoding="utf-8")
    return dest


def export_music_talent_licensing_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterRightsClaimsManifest] = None,
) -> Path:
    """Writes music_talent_licensing_schedule.csv to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "record_type",
        "identifier_or_role",
        "union_or_rights_type",
        "territories",
        "term_months",
        "expiry_date",
        "fee_total_usd",
        "clearance_or_c2pa_aligned",
    ])
    for t in resolved.talent_rights:
        terrs = ";".join(x.value if hasattr(x, "value") else str(x) for x in t.territories)
        writer.writerow([
            "TALENT",
            t.talent_role,
            t.union_status,
            terrs,
            t.term_months,
            t.expiry_date,
            f"{t.buyout_fee_usd:.2f}",
            str(t.c2pa_consent_aligned).lower(),
        ])
    for m in resolved.music_licenses:
        terrs = ";".join(x.value if hasattr(x, "value") else str(x) for x in m.territories)
        mtype = m.rights_type.value if hasattr(m.rights_type, "value") else str(m.rights_type)
        writer.writerow([
            "MUSIC",
            f"{m.cue_id}:{m.cue_title}",
            f"{mtype} ({m.pro_society})",
            terrs,
            m.term_months,
            resolved.earliest_expiry_date,
            f"{m.sync_fee_usd + m.master_fee_usd:.2f}",
            str(m.cleared).lower(),
        ])
    dest = out_path / "music_talent_licensing_schedule.csv"
    dest.write_text(buf.getvalue(), encoding="utf-8")
    return dest


def export_bla_clearcast_report_md(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterRightsClaimsManifest] = None,
) -> Path:
    """Writes bla_clearcast_compliance_report.md to output_dir and returns the file path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    lines = [
        f"# Broadcast Legal & Clearcast Substantiation Report — {resolved.project_title}",
        "",
        f"- **Manifest Version**: `{resolved.manifest_version}`",
        f"- **Domain Archetype**: `{resolved.domain_archetype}`",
        f"- **Regulatory Body**: `{resolved.regulatory_body}`",
        f"- **Total Legal Claims**: `{resolved.total_claims_count}` (`{resolved.readable_supers_count}` readable >= 30.0px @ 1080p)",
        f"- **Blocked Scenes**: `{resolved.blocked_scenes_count}`",
        f"- **Total Talent Buyout / Music Licensing**: `${resolved.total_talent_buyout_usd:.2f}` / `${resolved.total_music_licensing_usd:.2f}`",
        f"- **Earliest Rights Expiry**: `{resolved.earliest_expiry_date}`",
        "",
        "## Per-Scene Legal Super Readability & Clearance Gate",
        "| Scene | Super ID | Words | Min Hold (s) | Alloc Hold (s) | 1080p Height (px) | Status |",
        "|---|---|---|---|---|---|---|",
    ]
    for sc in resolved.scene_clearances:
        for d in sc.disclaimers:
            st = d.approval_status.value if hasattr(d.approval_status, "value") else str(d.approval_status)
            lines.append(
                f"| SC{sc.scene_index:02d} ({sc.scene_title}) | `{d.super_id}` | {d.word_count} | "
                f"{d.required_min_hold_sec:.2f} | {d.allocated_hold_sec:.2f} | "
                f"{d.rendered_px_1080p:.1f} | `{st}` |"
            )
    lines.append("")
    dest = out_path / "bla_clearcast_compliance_report.md"
    dest.write_text("\n".join(lines), encoding="utf-8")
    return dest


def export_rights_claims_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterRightsClaimsManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-047 compliance deliverables to output_dir."""
    resolved = _resolve_manifest(bible, manifest)
    return {
        "rights_claims_manifest_json": export_rights_claims_json(bible, output_dir, resolved),
        "legal_supers_clearance_csv": export_legal_supers_csv(bible, output_dir, resolved),
        "music_talent_licensing_schedule_csv": export_music_talent_licensing_csv(
            bible, output_dir, resolved
        ),
        "bla_clearcast_compliance_report_md": export_bla_clearcast_report_md(
            bible, output_dir, resolved
        ),
    }


__all__ = [
    "MIN_RENDERED_PX_1080P",
    "MIN_HOLD_FLOOR_SEC",
    "compute_disclaimer_min_hold_sec",
    "evaluate_disclaimer_readability",
    "format_rights_claims_token",
    "compile_rights_claims_manifest",
    "synthesize_default_rights_claims_manifest",
    "export_rights_claims_json",
    "export_legal_supers_csv",
    "export_music_talent_licensing_csv",
    "export_bla_clearcast_report_md",
    "export_rights_claims_bundle",
]
