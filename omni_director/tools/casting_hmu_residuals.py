"""Casting Roster, Hair/Makeup/Prosthetics Continuity & SAG-AFTRA Session/Residual Ledger Engine (PM-FEAT-056).

Synthesizes union-aligned talent session contracts, 13-week holding & DCO edit residual
multipliers, HMU chair-time call offsets, 12.0h turnaround compliance, Mode B continuous
HMU progression, and C2PA likeness consent gates cross-checked against AICP Section H,
Insurance Wrap Actuals, Script Supervisor, DCO Campaign Matrix, Rights Claims, and C2PA Provenance.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    GuildSignatoryUnionEnum,
    HmuContinuityStateEnum,
    HmuLookContinuitySpec,
    MasterCastingHmuManifest,
    MasterProductionBible,
    ResidualCycleStatusEnum,
    SceneCastingHmuSpec,
    StorytellingMode,
    TalentContractCategoryEnum,
    TalentSessionContractSpec,
)

MIN_TURNAROUND_HOURS: float = 12.0

_FALLBACK_DOMAIN_CASTING_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "union_signatory": GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value,
        "fallback_role": "Precision Pursuit Driver (Principal)",
        "fallback_category": TalentContractCategoryEnum.STUNT_PERFORMER,
        "set_call_hhmm": "06:30",
        "projected_wrap_hhmm": "18:00",
        "chair_time_minutes": 30,
        "hmu_state": HmuContinuityStateEnum.PROSTHETIC_SFX,
        "shade_palette_hex": "#C8A98E",
        "delta_e_tolerance": 2.0,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Nomex Collar Matte + Helmet Impression Guard & Anti-Fog Visor Prep",
        "aicp_section_h_cap_usd": 7800.0,
        "raw_section_h_target_usd": 7400.0,
        "hazard_pay_usd": 750.0,
        "holding_fee_rate": 0.20,
        "rights_expiry_date": "2028-12-31",
    },
    "culinary_asmr": {
        "union_signatory": GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value,
        "fallback_role": "Culinary Hand Model & Chef Stylist",
        "fallback_category": TalentContractCategoryEnum.HAND_BODY_MODEL,
        "set_call_hhmm": "07:00",
        "projected_wrap_hhmm": "18:30",
        "chair_time_minutes": 20,
        "hmu_state": HmuContinuityStateEnum.CLEAN_BASE,
        "shade_palette_hex": "#E0B899",
        "delta_e_tolerance": 1.8,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Macro-Safe Cuticle & Forearm Matte Prep (Food-Safe Barrier)",
        "aicp_section_h_cap_usd": 3000.0,
        "raw_section_h_target_usd": 2820.0,
        "hazard_pay_usd": 0.0,
        "holding_fee_rate": 0.10,
        "rights_expiry_date": "2028-06-30",
    },
    "luxury_fashion": {
        "union_signatory": GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value,
        "fallback_role": "Editorial Runway Principal Model",
        "fallback_category": TalentContractCategoryEnum.PRINCIPAL_ON_CAMERA,
        "set_call_hhmm": "07:30",
        "projected_wrap_hhmm": "19:00",
        "chair_time_minutes": 60,
        "hmu_state": HmuContinuityStateEnum.BEAUTY_SHADE_LOCK,
        "shade_palette_hex": "#D4A373",
        "delta_e_tolerance": 1.5,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Holographic Emerald/Gold Editorial Eye + Crimson Lip Sealer",
        "aicp_section_h_cap_usd": 14000.0,
        "raw_section_h_target_usd": 13250.0,
        "hazard_pay_usd": 0.0,
        "holding_fee_rate": 0.20,
        "rights_expiry_date": "2027-12-31",
    },
    "kinetic_action": {
        "union_signatory": GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value,
        "fallback_role": "Stunt Athlete / Material Lab Double",
        "fallback_category": TalentContractCategoryEnum.STUNT_PERFORMER,
        "set_call_hhmm": "06:00",
        "projected_wrap_hhmm": "18:00",
        "chair_time_minutes": 45,
        "hmu_state": HmuContinuityStateEnum.SWEAT_WEATHERED,
        "shade_palette_hex": "#B88B6A",
        "delta_e_tolerance": 2.0,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Sweat-Resistant Mineral Matte + Silicone Impact/Harness Guard",
        "aicp_section_h_cap_usd": 14400.0,
        "raw_section_h_target_usd": 13650.0,
        "hazard_pay_usd": 1400.0,
        "holding_fee_rate": 0.20,
        "rights_expiry_date": "2028-12-31",
    },
    "tech_hardware": {
        "union_signatory": GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value,
        "fallback_role": "Cleanroom Systems Engineer (VO/Hand)",
        "fallback_category": TalentContractCategoryEnum.HAND_BODY_MODEL,
        "set_call_hhmm": "08:00",
        "projected_wrap_hhmm": "18:30",
        "chair_time_minutes": 25,
        "hmu_state": HmuContinuityStateEnum.CLEANROOM_ESD_ZERO,
        "shade_palette_hex": "#DEC2AA",
        "delta_e_tolerance": 1.5,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "ESD Cleanroom Zero-Lint Skin & Antistatic Hair Seal",
        "aicp_section_h_cap_usd": 4000.0,
        "raw_section_h_target_usd": 3720.0,
        "hazard_pay_usd": 0.0,
        "holding_fee_rate": 0.10,
        "rights_expiry_date": "2028-12-31",
    },
    "architectural_sanctuary": {
        "union_signatory": GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value,
        "fallback_role": "Ambient Spatial Resident / Double",
        "fallback_category": TalentContractCategoryEnum.HAND_BODY_MODEL,
        "set_call_hhmm": "07:00",
        "projected_wrap_hhmm": "18:00",
        "chair_time_minutes": 25,
        "hmu_state": HmuContinuityStateEnum.CLEAN_BASE,
        "shade_palette_hex": "#E2C6AE",
        "delta_e_tolerance": 2.0,
        "esd_cleanroom_safe": True,
        "hmu_signature_look": "Natural Daylight No-Makeup Matte Fidelity",
        "aicp_section_h_cap_usd": 4000.0,
        "raw_section_h_target_usd": 3720.0,
        "hazard_pay_usd": 0.0,
        "holding_fee_rate": 0.10,
        "rights_expiry_date": "2028-12-31",
    },
}


def _to_plain(obj: Any) -> Any:
    if obj is None:
        return None
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if hasattr(obj, "value"):
        return obj.value
    if isinstance(obj, dict):
        return {str(k): _to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_plain(v) for v in obj]
    return obj


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _resolve_domain_key(bible: Any, domain_profile: Optional[Dict[str, Any]] = None) -> str:
    raw = None
    if domain_profile:
        raw = domain_profile.get("domain_archetype")
    if not raw:
        raw = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw) or "").strip().lower()
    if arch_str in _FALLBACK_DOMAIN_CASTING_PROFILES:
        return arch_str
    corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
    if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor", "hypercar")):
        return "automotive_robotics"
    if any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "matcha")):
        return "culinary_asmr"
    if any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch", "sephora")):
        return "luxury_fashion"
    if any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint", "kinetic")):
        return "kinetic_action"
    if any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech", "silicon")):
        return "tech_hardware"
    return "architectural_sanctuary"


def _resolve_profile(bible: Any, domain_profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    arch = _resolve_domain_key(bible, domain_profile)
    merged = dict(_FALLBACK_DOMAIN_CASTING_PROFILES[arch])
    merged["domain_archetype"] = arch
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _parse_hhmm_minutes(hhmm: str, default_minutes: int = 420) -> int:
    m = re.match(r"^\s*(\d{1,2}):(\d{2})\s*$", str(hhmm or ""))
    if not m:
        return default_minutes
    hh = int(m.group(1)) % 24
    mm = int(m.group(2)) % 60
    return hh * 60 + mm


def _format_minutes_hhmm(total_minutes: int) -> str:
    mins = total_minutes % (24 * 60)
    return f"{mins // 60:02d}:{mins % 60:02d}"


def _subtract_minutes_hhmm(set_call_hhmm: str, chair_minutes: int) -> str:
    base_min = _parse_hhmm_minutes(set_call_hhmm, 420)
    return _format_minutes_hhmm(base_min - max(0, int(chair_minutes)))


def _compute_turnaround_hours(set_call_hhmm: str, projected_wrap_hhmm: str) -> float:
    call_min = _parse_hhmm_minutes(set_call_hhmm, 420)
    wrap_min = _parse_hhmm_minutes(projected_wrap_hhmm, 1080)
    shift_min = wrap_min - call_min
    if shift_min <= 0:
        shift_min += 24 * 60
    return round(max(0.0, (24 * 60 - shift_min) / 60.0), 2)


def _resolve_union_signatory(bible: Any, profile: Dict[str, Any]) -> str:
    iw = _get(bible, "master_insurance_wrap", None) or _get(bible, "insurance_wrap", None)
    if iw is not None:
        fringes = list(_get(iw, "guild_fringes", None) or [])
        if fringes:
            has_sag = any(
                str(_to_plain(_get(f, "union", "")) or "").upper() == GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value
                and bool(_get(f, "signatory_active", True))
                for f in fringes
            )
            return (
                GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value
                if has_sag
                else GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value
            )
    raw = str(profile.get("union_signatory", GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value))
    if "SAG" in raw.upper():
        return GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value
    return GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value


def _extract_aicp_section_h_cap(bible: Any, fallback_cap: float) -> float:
    aicp_bid = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    if aicp_bid is None:
        return round(float(fallback_cap), 2)
    top_sheet = _get(aicp_bid, "top_sheet", None)
    sec_totals = _get(top_sheet, "section_totals", None)
    if isinstance(sec_totals, dict) and float(sec_totals.get("H", 0.0) or 0.0) > 0:
        return round(float(sec_totals["H"]), 2)
    line_items = list(_get(aicp_bid, "line_items", None) or [])
    raw_sum = sum(
        float(_get(li, "total_cost_usd", 0.0) or 0.0)
        for li in line_items
        if str(_to_plain(_get(li, "section", _get(li, "section_code", ""))) or "").upper() == "H"
    )
    return round(raw_sum, 2) if raw_sum > 0 else round(float(fallback_cap), 2)


def _extract_dco_variants_count(bible: Any, explicit_override: Dict[str, Any]) -> int:
    if "dco_variants_linked" in explicit_override:
        return max(0, int(explicit_override["dco_variants_linked"]))
    dco = _get(bible, "master_dco_matrix", None) or _get(bible, "dco_matrix", None)
    if dco is not None:
        cnt = _get(dco, "total_variants_count", None)
        if cnt is not None and int(cnt) >= 0:
            return int(cnt)
        variants = list(_get(dco, "variants", None) or [])
        if variants:
            return len(variants)
    return 12


def _extract_c2pa_consent_status(bible: Any, explicit_override: Dict[str, Any]) -> bool:
    if "c2pa_consent_verified" in explicit_override:
        return bool(explicit_override["c2pa_consent_verified"])

    c2pa = _get(bible, "master_c2pa_provenance", None) or _get(bible, "c2pa_provenance", None)
    if c2pa is not None:
        if not bool(_get(c2pa, "all_likeness_consents_verified", True)):
            return False
        for rec in list(_get(c2pa, "talent_likeness_records", None) or []):
            status = str(_to_plain(_get(rec, "consent_status", "")) or "").lower()
            if status in ("pending_consent", "revoked"):
                return False

    for sc in list(_get(bible, "scenes", None) or []):
        sc_c2pa = _get(sc, "c2pa_provenance", None)
        if sc_c2pa is not None and not bool(_get(sc_c2pa, "consent_gate_passed", True)):
            return False

    rights = _get(bible, "master_rights_claims", None) or _get(bible, "rights_claims", None)
    if rights is not None:
        for tr in list(_get(rights, "talent_rights", None) or []):
            if not bool(_get(tr, "c2pa_consent_aligned", True)):
                return False
    return True


def _extract_call_wrap_times(bible: Any, profile: Dict[str, Any], explicit_override: Dict[str, Any]) -> Tuple[str, str]:
    set_call = str(explicit_override.get("set_call_hhmm") or "")
    wrap_time = str(explicit_override.get("projected_wrap_hhmm") or "")
    sup = _get(bible, "master_script_supervisor", None) or _get(bible, "script_supervisor", None)
    dpr = _get(sup, "dpr", None) if sup is not None else None
    if not set_call and dpr is not None:
        set_call = str(_get(dpr, "call_time_hhmm", "") or "")
    if not wrap_time and dpr is not None:
        wrap_time = str(_get(dpr, "projected_wrap_hhmm", "") or "")
    if not set_call:
        strip = _get(bible, "master_stripboard", None)
        if strip is not None:
            set_call = str(_get(strip, "crew_call_hhmm", "") or "")
    return (
        set_call or str(profile["set_call_hhmm"]),
        wrap_time or str(profile["projected_wrap_hhmm"]),
    )


def _infer_talent_category(role_name: str, default_cat: TalentContractCategoryEnum) -> TalentContractCategoryEnum:
    low = role_name.lower()
    if any(k in low for k in ("stunt", "driver", "athlete", "acrobat", "parkour", "pilot")):
        return TalentContractCategoryEnum.STUNT_PERFORMER
    if any(k in low for k in ("hand", "double", "body", "chef", "engineer", "stylist")):
        return TalentContractCategoryEnum.HAND_BODY_MODEL
    if any(k in low for k in ("voice", "narrator", "vo ", "adr")):
        return TalentContractCategoryEnum.VOICE_OVER_ADR
    if any(k in low for k in ("extra", "background", "crowd")):
        return TalentContractCategoryEnum.BACKGROUND_EXTRAS
    return default_cat


def _resolve_hmu_state(
    arch: str,
    scene_idx: int,
    total_scenes: int,
    is_mode_b: bool,
    profile: Dict[str, Any],
) -> Tuple[HmuContinuityStateEnum, str]:
    base_state = profile["hmu_state"]
    sig_look = str(profile["hmu_signature_look"])
    if not isinstance(base_state, HmuContinuityStateEnum):
        base_state = HmuContinuityStateEnum(str(base_state))

    if is_mode_b and arch == "luxury_fashion":
        if scene_idx == 1:
            return (
                HmuContinuityStateEnum.BEAUTY_SHADE_LOCK,
                f"SC01 baseline rain_drizzle_sheen lock; {sig_look}; delta-E <= 1.5",
            )
        if scene_idx < total_scenes:
            return (
                HmuContinuityStateEnum.BEAUTY_SHADE_LOCK,
                f"Motivated continuous transition from SC{scene_idx - 1:02d}: rain_drizzle_sheen -> flagship_beauty_touchup (0 unmotivated breaks)",
            )
        return (
            HmuContinuityStateEnum.BEAUTY_SHADE_LOCK,
            f"Motivated continuous transition from SC{scene_idx - 1:02d}: flagship_beauty_touchup -> runway_glow_lock (0 unmotivated breaks)",
        )

    if is_mode_b:
        if scene_idx == 1:
            return base_state, f"Mode B SC01 baseline continuity lock; {sig_look}"
        return (
            base_state,
            f"Motivated continuous transition from SC{scene_idx - 1:02d} -> SC{scene_idx:02d}; {sig_look} (0 unmotivated breaks)",
        )

    return base_state, f"SC{scene_idx:02d} continuity locked; {sig_look}"


def format_casting_hmu_token(target: Any) -> str:
    """Formats the machine-parseable [CASTING_HMU: ...] telemetry token (PM-FEAT-056)."""
    if isinstance(target, SceneCastingHmuSpec):
        status = (
            target.residual_status.value
            if hasattr(target.residual_status, "value")
            else str(target.residual_status)
        )
        return (
            f"[CASTING_HMU: SC{target.scene_number:02d} | "
            f"talent={len(target.talent_ids)} | "
            f"earliest_call={target.earliest_talent_call_hhmm} | "
            f"max_chair={target.max_chair_minutes}m | "
            f"turnaround_ok={target.turnaround_ok} | "
            f"c2pa={target.all_c2pa_consented} | "
            f"cost=${target.scene_talent_cost_usd:,.2f} | status={status}]"
        )

    if isinstance(target, MasterCastingHmuManifest):
        manifest = target
    else:
        existing = _get(target, "master_casting_hmu", None) or _get(target, "casting_hmu", None)
        if isinstance(existing, MasterCastingHmuManifest):
            manifest = existing
        else:
            manifest = synthesize_casting_hmu_manifest(target)

    if manifest.casting_hmu_token and isinstance(target, MasterCastingHmuManifest):
        return manifest.casting_hmu_token

    status = (
        manifest.residual_status.value
        if hasattr(manifest.residual_status, "value")
        else str(manifest.residual_status)
    )
    return (
        f"[CASTING_HMU: id={manifest.manifest_id} | union={manifest.union_signatory} | "
        f"principals={manifest.principals_count} | chair_max={manifest.hmu_max_chair_minutes}m | "
        f"dco_variants={manifest.dco_variants_linked} | "
        f"cost=${manifest.total_casting_cost_usd:,.2f}/${manifest.aicp_section_h_cap_usd:,.2f} | "
        f"turnaround_ok={manifest.turnaround_ok} | c2pa={manifest.all_c2pa_consented} | "
        f"status={status}]"
    )


def synthesize_casting_hmu_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterCastingHmuManifest:
    """Synthesizes MasterCastingHmuManifest with HMU chair offsets, 12h turnaround, DCO residuals & C2PA consent (PM-FEAT-056)."""
    explicit_override = domain_profile or {}
    profile = _resolve_profile(bible, domain_profile)
    arch = str(profile["domain_archetype"])
    union_signatory = _resolve_union_signatory(bible, profile)
    is_sag = union_signatory == GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL.value

    scenes = list(_get(bible, "scenes", None) or [])
    scene_count = max(1, len(scenes))
    scene_numbers = [
        int(_get(sc, "scene_index", idx) or idx)
        for idx, sc in enumerate(scenes, start=1)
    ] or [1]

    mode_val = str(_to_plain(_get(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)) or "").lower()
    is_mode_b = "mode_b" in mode_val or "continuous" in mode_val

    set_call_hhmm, projected_wrap_hhmm = _extract_call_wrap_times(bible, profile, explicit_override)
    turnaround_hours = float(
        explicit_override.get("turnaround_hours")
        if "turnaround_hours" in explicit_override
        else _compute_turnaround_hours(set_call_hhmm, projected_wrap_hhmm)
    )
    turnaround_ok = turnaround_hours >= MIN_TURNAROUND_HOURS

    chair_minutes = max(0, int(explicit_override.get("chair_time_minutes", profile["chair_time_minutes"])))
    talent_call_hhmm = _subtract_minutes_hhmm(set_call_hhmm, chair_minutes)

    dco_variants_linked = _extract_dco_variants_count(bible, explicit_override)
    dco_edit_multiplier = float(
        explicit_override.get(
            "dco_edit_multiplier",
            round(1.0 + 0.015 * min(dco_variants_linked, 20), 4),
        )
    )
    holding_rate = float(explicit_override.get("holding_fee_rate", profile["holding_fee_rate"]))
    aicp_cap = float(
        explicit_override.get("aicp_section_h_cap_usd")
        or _extract_aicp_section_h_cap(
            bible,
            profile.get("aicp_section_h_fallback_usd", profile["aicp_section_h_cap_usd"]),
        )
    )

    # Calibrate total target cleanly within both raw & top-sheet AICP Section H caps
    raw_target = float(explicit_override.get("raw_section_h_target_usd", profile["raw_section_h_target_usd"]))
    if "raw_section_h_target_usd" not in explicit_override and aicp_cap > 0:
        raw_target = min(raw_target, round(aicp_cap * 0.96, 2))

    # Resolve characters (gracefully handle zero-character showcases like ikea_asmr_2_0 & kinetic_fabric_2_0)
    characters = list(_get(bible, "characters", None) or [])
    performers: List[Tuple[str, TalentContractCategoryEnum, bool]] = []
    if characters:
        for ch in characters:
            cname = str(_get(ch, "name", "") or "").strip() or "Principal Performer"
            sil = str(_get(ch, "silhouette", "") or "")
            cat = _infer_talent_category(f"{cname} {sil}", profile["fallback_category"])
            performers.append((cname, cat, False))
    else:
        performers.append((str(profile["fallback_role"]), profile["fallback_category"], False))

    n_perf = len(performers)
    c2pa_consent_ok = _extract_c2pa_consent_status(bible, explicit_override)

    # Distribute budget across performers so sum(total_talent_cost_usd) <= raw_target <= aicp_section_h_cap_usd
    base_hazard = float(explicit_override.get("hazard_pay_usd", profile.get("hazard_pay_usd", 0.0)))
    if not any(cat == TalentContractCategoryEnum.STUNT_PERFORMER for _, cat, _ in performers):
        base_hazard = 0.0

    # session * (1 + holding_rate + (dco_edit_multiplier - 1)) + hazard == raw_target
    overhead_factor = 1.0 + holding_rate + max(0.0, dco_edit_multiplier - 1.0)
    total_session_pool = max(100.0, round((raw_target - base_hazard) / max(1.0, overhead_factor), 2))
    if "session_fee_usd" in explicit_override:
        explicit_session = float(explicit_override["session_fee_usd"])
        total_session_pool = explicit_session * n_perf

    contracts: List[TalentSessionContractSpec] = []
    for idx, (role_name, cat, th_req) in enumerate(performers, start=1):
        tid = f"TAL-{idx:02d}"
        weight = (1.15 if idx == 1 else 0.85) if n_perf == 2 else 1.0
        norm_div = 2.0 if n_perf == 2 else float(n_perf)
        sess_fee = round((total_session_pool * weight) / norm_div, 2)
        haz_fee = round(base_hazard if (cat == TalentContractCategoryEnum.STUNT_PERFORMER and idx == 1) else 0.0, 2)
        hold_fee = round(sess_fee * holding_rate, 2)
        dco_surcharge = round(sess_fee * max(0.0, dco_edit_multiplier - 1.0), 2)
        tot_cost = round(sess_fee + haz_fee + hold_fee + dco_surcharge, 2)

        if not c2pa_consent_ok:
            res_stat = ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED
        else:
            res_stat = ResidualCycleStatusEnum.SESSION_CLEARED

        contracts.append(
            TalentSessionContractSpec(
                talent_id=tid,
                character_or_role=role_name,
                contract_category=cat,
                union_status="SAG-AFTRA Commercial" if is_sag else "Non-Union Commercial",
                taft_hartley_required=th_req,
                session_fee_usd=sess_fee,
                hazard_pay_usd=haz_fee,
                holding_fee_13wk_usd=hold_fee,
                dco_edit_multiplier=round(dco_edit_multiplier, 4),
                dco_residual_surcharge_usd=dco_surcharge,
                total_talent_cost_usd=tot_cost,
                c2pa_consent_verified=c2pa_consent_ok,
                residual_status=res_stat,
                scene_numbers=list(scene_numbers),
            )
        )

    base_session_total = round(sum(c.session_fee_usd + c.hazard_pay_usd for c in contracts), 2)
    holding_fees_total = round(sum(c.holding_fee_13wk_usd for c in contracts), 2)
    dco_residual_total = round(sum(c.dco_residual_surcharge_usd for c in contracts), 2)
    total_casting_cost = round(sum(c.total_talent_cost_usd for c in contracts), 2)

    all_hmu_looks: List[HmuLookContinuitySpec] = []
    scene_casting: List[SceneCastingHmuSpec] = []
    per_scene_cost = round(total_casting_cost / scene_count, 2)

    for idx, sc_num in enumerate(scene_numbers, start=1):
        hmu_state, cont_note = _resolve_hmu_state(
            arch=arch,
            scene_idx=idx,
            total_scenes=scene_count,
            is_mode_b=is_mode_b,
            profile=profile,
        )
        sc_looks: List[HmuLookContinuitySpec] = []
        for c in contracts:
            look = HmuLookContinuitySpec(
                look_id=f"HMU-SC{sc_num:02d}-{c.talent_id}",
                talent_id=c.talent_id,
                scene_number=sc_num,
                hmu_state=hmu_state,
                chair_time_minutes=chair_minutes,
                set_call_hhmm=set_call_hhmm,
                talent_call_hhmm=talent_call_hhmm,
                turnaround_hours=turnaround_hours,
                turnaround_ok=turnaround_ok,
                shade_palette_hex=str(profile["shade_palette_hex"]),
                delta_e_tolerance=float(profile["delta_e_tolerance"]),
                esd_cleanroom_safe=bool(profile["esd_cleanroom_safe"]),
                continuity_notes=cont_note,
            )
            sc_looks.append(look)
            all_hmu_looks.append(look)

        sc_status = (
            ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED
            if not c2pa_consent_ok
            else ResidualCycleStatusEnum.SESSION_CLEARED
        )
        scene_casting.append(
            SceneCastingHmuSpec(
                scene_number=sc_num,
                talent_ids=[c.talent_id for c in contracts],
                hmu_looks=sc_looks,
                max_chair_minutes=chair_minutes,
                earliest_talent_call_hhmm=talent_call_hhmm,
                turnaround_ok=turnaround_ok,
                all_c2pa_consented=c2pa_consent_ok,
                scene_talent_cost_usd=per_scene_cost,
                residual_status=sc_status,
            )
        )

    principals_count = sum(
        1
        for c in contracts
        if c.contract_category
        in (
            TalentContractCategoryEnum.PRINCIPAL_ON_CAMERA,
            TalentContractCategoryEnum.STUNT_PERFORMER,
            TalentContractCategoryEnum.HAND_BODY_MODEL,
        )
    )
    taft_hartley_count = sum(1 for c in contracts if c.taft_hartley_required)

    if not c2pa_consent_ok:
        overall_status = ResidualCycleStatusEnum.CONSENT_GATE_BLOCKED
    elif total_casting_cost > aicp_cap and aicp_cap > 0:
        overall_status = ResidualCycleStatusEnum.DCO_EDIT_SURCHARGE
    else:
        overall_status = ResidualCycleStatusEnum.SESSION_CLEARED

    title_slug = re.sub(r"[^a-zA-Z0-9]+", "-", str(_get(bible, "project_title", "omni") or "omni").lower()).strip("-")
    digest = hashlib.sha256(f"{title_slug}:{arch}:{len(contracts)}:{dco_variants_linked}".encode("utf-8")).hexdigest()[:8].upper()
    manifest_id = f"CAST-{arch[:4].upper()}-{digest}"

    manifest = MasterCastingHmuManifest(
        manifest_id=manifest_id,
        domain_archetype=arch,
        union_signatory=union_signatory,
        contracts=contracts,
        hmu_looks=all_hmu_looks,
        scene_casting=scene_casting,
        principals_count=principals_count,
        taft_hartley_count=taft_hartley_count,
        hmu_max_chair_minutes=chair_minutes,
        base_session_total_usd=base_session_total,
        holding_fees_total_usd=holding_fees_total,
        dco_variants_linked=dco_variants_linked,
        dco_residual_multiplier_usd=dco_residual_total,
        total_casting_cost_usd=total_casting_cost,
        aicp_section_h_cap_usd=round(aicp_cap, 2),
        turnaround_ok=turnaround_ok,
        all_c2pa_consented=c2pa_consent_ok,
        residual_status=overall_status,
        casting_hmu_token="",
    )
    manifest.casting_hmu_token = format_casting_hmu_token(manifest)
    return manifest


compile_casting_hmu_manifest = synthesize_casting_hmu_manifest
synthesize_default_casting_hmu = synthesize_casting_hmu_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterCastingHmuManifest] = None,
) -> MasterCastingHmuManifest:
    if isinstance(manifest, MasterCastingHmuManifest):
        return manifest
    if isinstance(bible, MasterCastingHmuManifest):
        return bible
    existing = _get(bible, "master_casting_hmu", None) or _get(bible, "casting_hmu", None)
    if isinstance(existing, MasterCastingHmuManifest) and existing.contracts:
        return existing
    return synthesize_casting_hmu_manifest(bible)


def export_casting_hmu_json(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterCastingHmuManifest] = None,
) -> Path:
    """Exports MasterCastingHmuManifest to casting_hmu_manifest.json and returns Path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    out_path = out_dir / "casting_hmu_manifest.json"
    out_path.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return out_path


def export_sag_session_residuals_csv(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterCastingHmuManifest] = None,
) -> Path:
    """Exports SAG-AFTRA / commercial session, holding & DCO residual ledger to sag_session_residual_ledger.csv."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "manifest_id",
        "talent_id",
        "character_or_role",
        "contract_category",
        "union_status",
        "taft_hartley_required",
        "session_fee_usd",
        "hazard_pay_usd",
        "holding_fee_13wk_usd",
        "dco_edit_multiplier",
        "dco_residual_surcharge_usd",
        "total_talent_cost_usd",
        "c2pa_consent_verified",
        "residual_status",
        "scene_numbers",
    ])
    for c in resolved.contracts:
        cat = c.contract_category.value if hasattr(c.contract_category, "value") else str(c.contract_category)
        stat = c.residual_status.value if hasattr(c.residual_status, "value") else str(c.residual_status)
        writer.writerow([
            resolved.manifest_id,
            c.talent_id,
            c.character_or_role,
            cat,
            c.union_status,
            c.taft_hartley_required,
            f"{c.session_fee_usd:.2f}",
            f"{c.hazard_pay_usd:.2f}",
            f"{c.holding_fee_13wk_usd:.2f}",
            f"{c.dco_edit_multiplier:.4f}",
            f"{c.dco_residual_surcharge_usd:.2f}",
            f"{c.total_talent_cost_usd:.2f}",
            c.c2pa_consent_verified,
            stat,
            ";".join(str(s) for s in c.scene_numbers),
        ])

    out_path = out_dir / "sag_session_residual_ledger.csv"
    out_path.write_text(buf.getvalue(), encoding="utf-8")
    return out_path


def export_hmu_continuity_bible_md(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterCastingHmuManifest] = None,
) -> Path:
    """Exports HMU & prosthetics continuity bible Markdown to hmu_continuity_bible.md."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    status_str = (
        resolved.residual_status.value
        if hasattr(resolved.residual_status, "value")
        else str(resolved.residual_status)
    )

    lines: List[str] = [
        f"# Casting Roster, HMU Continuity & Residual Ledger — `{resolved.manifest_id}`",
        "",
        f"- **Domain Archetype**: `{resolved.domain_archetype}`",
        f"- **Union Signatory**: `{resolved.union_signatory}`",
        f"- **Principals / Taft-Hartley**: `{resolved.principals_count}` / `{resolved.taft_hartley_count}`",
        f"- **Max HMU Chair Time**: `{resolved.hmu_max_chair_minutes} min`",
        f"- **Session + Holding + DCO Residual Total**: `${resolved.total_casting_cost_usd:,.2f}` (AICP Sec H Cap `${resolved.aicp_section_h_cap_usd:,.2f}`)",
        f"- **DCO Variants Linked**: `{resolved.dco_variants_linked}` (`+${resolved.dco_residual_multiplier_usd:,.2f}` edit surcharge)",
        f"- **Turnaround >= 12.0h**: `{resolved.turnaround_ok}` | **C2PA Likeness Consented**: `{resolved.all_c2pa_consented}` | **Status**: `{status_str}`",
        f"- **Telemetry Token**: `{resolved.casting_hmu_token}`",
        "",
        "## Hair, Makeup & Prosthetics Continuity Matrix",
        "| Look ID | Scene | Talent | HMU State | Chair (min) | Talent Call -> Set Call | Turnaround (h) | Shade Hex (dE) | ESD Safe | Continuity Notes |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for lk in resolved.hmu_looks:
        st_val = lk.hmu_state.value if hasattr(lk.hmu_state, "value") else str(lk.hmu_state)
        lines.append(
            f"| `{lk.look_id}` | SC{lk.scene_number:02d} | `{lk.talent_id}` | `{st_val}` | "
            f"{lk.chair_time_minutes}m | `{lk.talent_call_hhmm}` -> `{lk.set_call_hhmm}` | "
            f"{lk.turnaround_hours:.1f}h (`{lk.turnaround_ok}`) | `{lk.shade_palette_hex}` ({lk.delta_e_tolerance:.1f}) | "
            f"`{lk.esd_cleanroom_safe}` | {lk.continuity_notes} |"
        )
    lines.append("")

    out_path = out_dir / "hmu_continuity_bible.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def export_talent_call_times_csv(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterCastingHmuManifest] = None,
) -> Path:
    """Exports per-scene talent HMU call times & turnaround schedule to talent_call_times_schedule.csv."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "manifest_id",
        "scene_number",
        "talent_id",
        "look_id",
        "hmu_state",
        "chair_time_minutes",
        "talent_call_hhmm",
        "set_call_hhmm",
        "turnaround_hours",
        "turnaround_ok",
        "esd_cleanroom_safe",
    ])
    for lk in resolved.hmu_looks:
        st_val = lk.hmu_state.value if hasattr(lk.hmu_state, "value") else str(lk.hmu_state)
        writer.writerow([
            resolved.manifest_id,
            lk.scene_number,
            lk.talent_id,
            lk.look_id,
            st_val,
            lk.chair_time_minutes,
            lk.talent_call_hhmm,
            lk.set_call_hhmm,
            f"{lk.turnaround_hours:.2f}",
            lk.turnaround_ok,
            lk.esd_cleanroom_safe,
        ])

    out_path = out_dir / "talent_call_times_schedule.csv"
    out_path.write_text(buf.getvalue(), encoding="utf-8")
    return out_path


def export_casting_hmu_bundle(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterCastingHmuManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-056 casting, HMU continuity, and SAG residual deliverables to output_dir."""
    resolved = _resolve_manifest(bible, manifest)
    return {
        "casting_hmu_json": export_casting_hmu_json(bible, output_dir, manifest=resolved),
        "sag_residuals_csv": export_sag_session_residuals_csv(bible, output_dir, manifest=resolved),
        "hmu_bible_md": export_hmu_continuity_bible_md(bible, output_dir, manifest=resolved),
        "talent_calls_csv": export_talent_call_times_csv(bible, output_dir, manifest=resolved),
    }


__all__ = [
    "format_casting_hmu_token",
    "synthesize_casting_hmu_manifest",
    "compile_casting_hmu_manifest",
    "synthesize_default_casting_hmu",
    "export_casting_hmu_json",
    "export_sag_session_residuals_csv",
    "export_hmu_continuity_bible_md",
    "export_talent_call_times_csv",
    "export_casting_hmu_bundle",
]
