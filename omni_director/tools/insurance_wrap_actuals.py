"""Production Insurance COI, Guild Fringe & Wrap Cost Variance Engine (PM-FEAT-050).

Cross-references AICP commercial bids, VFX vendor turnovers, render compute economics,
rights/music/talent buyouts, JSA safety holds, drone flight FAA Part 107 compliance,
location permits, script supervisor DPR meal-penalty/overtime logs, and C2PA likeness
provenance to compile COI endorsement gates, guild fringe calculations, 7-category
budget-vs-actual wrap reconciliation, [INSURANCE_WRAP: ...] telemetry tokens, and
JSON/CSV/Markdown compliance bundle exports.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    CoiPolicyRequirement,
    GuildFringeBreakdown,
    GuildSignatoryUnionEnum,
    InsuranceCoverageTypeEnum,
    MasterInsuranceWrapManifest,
    MasterProductionBible,
    WrapCostVarianceLine,
    WrapVarianceStatusEnum,
    __version__,
)
from omni_director.tools.vfx_turnover import synthesize_vfx_turnover_manifest

VARIANCE_CATEGORIES: Tuple[str, ...] = (
    "AICP_BASE_PRODUCTION",
    "GUILD_FRINGES",
    "VFX_VENDOR_TURNOVER",
    "RIGHTS_TALENT_MUSIC_BUYOUT",
    "RENDER_AI_COMPUTE",
    "INSURANCE_COI_EO",
    "DPR_DELAY_CONTINGENCY",
)

_FALLBACK_DOMAIN_WRAP_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "include_dga": True,
        "include_sag": True,
        "include_drone_uav": True,
        "include_stunt_pyro": True,
        "gl_limit_usd": 5_000_000.0,
        "gl_premium_usd": 2150.0,
        "equip_limit_usd": 2_000_000.0,
        "equip_premium_usd": 1350.0,
        "eo_limit_usd": 3_000_000.0,
        "eo_premium_usd": 1250.0,
        "base_prod_drift_pct": -1.2,
        "contingency_buffer_pct": 10.0,
    },
    "culinary_asmr": {
        "primary_union": GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL,
        "include_dga": False,
        "include_sag": False,
        "include_drone_uav": False,
        "include_stunt_pyro": False,
        "gl_limit_usd": 2_000_000.0,
        "gl_premium_usd": 1250.0,
        "equip_limit_usd": 1_000_000.0,
        "equip_premium_usd": 850.0,
        "eo_limit_usd": 2_000_000.0,
        "eo_premium_usd": 950.0,
        "base_prod_drift_pct": -1.8,
        "contingency_buffer_pct": 10.0,
    },
    "luxury_fashion": {
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "include_dga": True,
        "include_sag": True,
        "include_drone_uav": False,
        "include_stunt_pyro": False,
        "gl_limit_usd": 3_000_000.0,
        "gl_premium_usd": 1650.0,
        "equip_limit_usd": 1_500_000.0,
        "equip_premium_usd": 1150.0,
        "eo_limit_usd": 3_000_000.0,
        "eo_premium_usd": 1200.0,
        "base_prod_drift_pct": -0.8,
        "contingency_buffer_pct": 10.0,
    },
    "kinetic_action": {
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "include_dga": True,
        "include_sag": True,
        "include_drone_uav": True,
        "include_stunt_pyro": True,
        "gl_limit_usd": 5_000_000.0,
        "gl_premium_usd": 2250.0,
        "equip_limit_usd": 2_000_000.0,
        "equip_premium_usd": 1400.0,
        "eo_limit_usd": 3_000_000.0,
        "eo_premium_usd": 1250.0,
        "base_prod_drift_pct": -0.5,
        "contingency_buffer_pct": 10.0,
    },
    "tech_hardware": {
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "include_dga": True,
        "include_sag": False,
        "include_drone_uav": False,
        "include_stunt_pyro": False,
        "gl_limit_usd": 2_000_000.0,
        "gl_premium_usd": 1450.0,
        "equip_limit_usd": 1_500_000.0,
        "equip_premium_usd": 1050.0,
        "eo_limit_usd": 3_000_000.0,
        "eo_premium_usd": 1150.0,
        "base_prod_drift_pct": -1.5,
        "contingency_buffer_pct": 10.0,
    },
    "architectural_sanctuary": {
        "primary_union": GuildSignatoryUnionEnum.IATSE_AICP,
        "include_dga": False,
        "include_sag": False,
        "include_drone_uav": False,
        "include_stunt_pyro": False,
        "gl_limit_usd": 2_000_000.0,
        "gl_premium_usd": 1350.0,
        "equip_limit_usd": 1_250_000.0,
        "equip_premium_usd": 920.0,
        "eo_limit_usd": 2_000_000.0,
        "eo_premium_usd": 1000.0,
        "base_prod_drift_pct": -1.4,
        "contingency_buffer_pct": 10.0,
    },
}


def _to_plain(obj: Any) -> Any:
    """Recursively converts Pydantic models and enums into plain Python objects."""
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
    """Safely extracts a field from a dict or object attribute."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _resolve_domain_profile(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    raw_arch = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw_arch) or "").strip().lower()
    if arch_str not in _FALLBACK_DOMAIN_WRAP_PROFILES:
        corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
        if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor")):
            arch_str = "automotive_robotics"
        elif any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "asmr")):
            arch_str = "culinary_asmr"
        elif any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch")):
            arch_str = "luxury_fashion"
        elif any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint")):
            arch_str = "kinetic_action"
        elif any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech")):
            arch_str = "tech_hardware"
        else:
            arch_str = "architectural_sanctuary"

    merged = dict(_FALLBACK_DOMAIN_WRAP_PROFILES[arch_str])
    merged["domain_key"] = arch_str
    if domain_profile:
        merged.update(domain_profile)
    return merged


def _resolve_primary_union_label(manifest: MasterInsuranceWrapManifest) -> str:
    fringes = list(getattr(manifest, "guild_fringes", None) or [])
    active = [f for f in fringes if getattr(f, "signatory_active", True)]
    candidates = active or fringes
    if not candidates:
        return GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL.value
    top = max(candidates, key=lambda f: float(getattr(f, "gross_scale_wages_usd", 0.0) or 0.0))
    return top.union.value if hasattr(top.union, "value") else str(top.union)


def format_insurance_wrap_token(manifest: MasterInsuranceWrapManifest) -> str:
    """Formats the machine-parseable [INSURANCE_WRAP: ...] telemetry token (PM-FEAT-050)."""
    policies = list(getattr(manifest, "coi_policies", None) or [])
    total = len(policies)
    cleared = sum(1 for p in policies if bool(getattr(p, "endorsement_cleared", True)))
    primary_union = _resolve_primary_union_label(manifest)
    status_val = (
        manifest.wrap_status.value
        if hasattr(manifest.wrap_status, "value")
        else str(manifest.wrap_status)
    )
    return (
        f"[INSURANCE_WRAP: coi={'CLEARED' if manifest.all_coi_eo_cleared else 'HOLD'} "
        f"({cleared}/{total}) | union={primary_union} | "
        f"fringe=${manifest.total_fringe_usd:,.0f} | "
        f"actual=${manifest.total_actual_committed_usd:,.0f} | "
        f"var={manifest.net_variance_pct:+.1f}% | status={status_val}]"
    )


def _has_drone_activity(bible: Any, profile: Dict[str, Any]) -> Tuple[bool, bool, str]:
    """Returns (drone_active, faa_part_107_ok, block_reason)."""
    master_drone = _get(bible, "master_drone_flight", None) or _get(bible, "master_drone_spec", None) or _get(bible, "drone_flight", None)
    scene_drones = [
        _get(sc, "drone_flight", None)
        for sc in list(_get(bible, "scenes", None) or [])
        if _get(sc, "drone_flight", None) is not None
    ]
    drones = ([master_drone] if master_drone is not None else []) + scene_drones
    if not drones and not bool(profile.get("include_drone_uav", False)):
        return False, True, ""
    for d in drones:
        p107 = _get(d, "part_107_compliant", None)
        if p107 is None:
            p107 = _get(d, "faa_part_107_compliant", True)
        if not bool(p107):
            return True, False, "FAA Part 107 UAV compliance unverified on drone flight path"
    return True, True, ""


def _has_stunt_pyro_activity(bible: Any, profile: Dict[str, Any]) -> Tuple[bool, bool, str]:
    """Returns (stunt_pyro_required, jsa_cleared, block_reason)."""
    safety = _get(bible, "master_safety_risk", None) or _get(bible, "safety_risk", None)
    required = bool(profile.get("include_stunt_pyro", False))
    if safety is not None:
        open_holds = int(_get(safety, "open_holds_count", 0) or 0)
        all_mit = bool(_get(safety, "all_hazards_mitigated", True))
        signoff = str(_to_plain(_get(safety, "signoff_status", "cleared")) or "cleared").lower()
        overall_lvl = str(_to_plain(_get(safety, "overall_risk_level", "low")) or "low").lower()
        scene_specs = list(_get(safety, "scene_safety_specs", None) or [])
        stunt_or_pyro = any(
            bool(_get(ss, "stunt_coordinator_required", False))
            or bool(_get(ss, "pyro_permit_required", False))
            for ss in scene_specs
        )
        if stunt_or_pyro or overall_lvl in ("high", "critical"):
            required = True
        if open_holds > 0 or not all_mit or signoff == "hold_required":
            return True, False, f"Open JSA safety hold ({open_holds} unresolved hold(s))"
    return required, True, ""


def _build_coi_policies(
    bible: Any,
    profile: Dict[str, Any],
) -> List[CoiPolicyRequirement]:
    loc_scout = _get(bible, "master_location_scout", None) or _get(bible, "location_scout", None)
    loc_name = str(_get(loc_scout, "location_name", "Studio Soundstage & Exterior Set") or "Studio Soundstage & Exterior Set")
    loc_feasible = bool(_get(loc_scout, "all_locations_feasible", True)) if loc_scout is not None else True

    c2pa = _get(bible, "master_c2pa_provenance", None) or _get(bible, "c2pa_provenance", None)
    c2pa_ok = bool(_get(c2pa, "all_likeness_consents_verified", True)) if c2pa is not None else True

    rights = _get(bible, "master_rights_claims", None) or _get(bible, "rights_claims", None)
    rights_blocked = int(_get(rights, "blocked_scenes_count", 0) or 0) if rights is not None else 0

    blocked_overrides = set(str(x).upper() for x in (profile.get("coi_blocks") or []))

    policies: List[CoiPolicyRequirement] = []

    gl_cleared = loc_feasible and ("GENERAL_LIABILITY" not in blocked_overrides)
    gl_reason = "" if loc_feasible else "Location scout feasibility or municipal permit pending"
    if "GENERAL_LIABILITY" in blocked_overrides and not gl_reason:
        gl_reason = "General Liability endorsement held per underwriting override"
    policies.append(
        CoiPolicyRequirement(
            policy_type=InsuranceCoverageTypeEnum.GENERAL_LIABILITY,
            required_limit_usd=float(profile.get("gl_limit_usd", 2_000_000.0)),
            premium_estimate_usd=float(profile.get("gl_premium_usd", 1450.0)),
            additional_insured_entity=f"{loc_name} / Municipal Film Office",
            linked_risk_source="master_location_scout",
            endorsement_cleared=gl_cleared,
            blocking_reason=gl_reason,
        )
    )

    eq_cleared = "EQUIPMENT_FLOATER" not in blocked_overrides
    policies.append(
        CoiPolicyRequirement(
            policy_type=InsuranceCoverageTypeEnum.EQUIPMENT_FLOATER,
            required_limit_usd=float(profile.get("equip_limit_usd", 1_500_000.0)),
            premium_estimate_usd=float(profile.get("equip_premium_usd", 1050.0)),
            additional_insured_entity="Camera, Grip & Lighting Vendor House",
            linked_risk_source="master_aicp_bid (Section E)",
            endorsement_cleared=eq_cleared,
            blocking_reason="" if eq_cleared else "Equipment Floater loss-payee certificate missing",
        )
    )

    drone_active, drone_ok, drone_reason = _has_drone_activity(bible, profile)
    if drone_active:
        d_cleared = drone_ok and ("AVIATION_DRONE_UAV" not in blocked_overrides)
        policies.append(
            CoiPolicyRequirement(
                policy_type=InsuranceCoverageTypeEnum.AVIATION_DRONE_UAV,
                required_limit_usd=5_000_000.0,
                premium_estimate_usd=850.0,
                additional_insured_entity="FAA Part 107 Flight Operations & Property Owner",
                linked_risk_source="master_drone_flight",
                endorsement_cleared=d_cleared,
                blocking_reason=drone_reason or ("" if d_cleared else "Aviation UAV hull/liability endorsement held"),
            )
        )

    stunt_active, stunt_ok, stunt_reason = _has_stunt_pyro_activity(bible, profile)
    if stunt_active:
        s_cleared = stunt_ok and ("STUNT_PYRO_ENDORSEMENT" not in blocked_overrides)
        policies.append(
            CoiPolicyRequirement(
                policy_type=InsuranceCoverageTypeEnum.STUNT_PYRO_ENDORSEMENT,
                required_limit_usd=5_000_000.0,
                premium_estimate_usd=1250.0,
                additional_insured_entity="Stunt Coordinator & Fire Marshal Authority",
                linked_risk_source="master_safety_risk",
                endorsement_cleared=s_cleared,
                blocking_reason=stunt_reason or ("" if s_cleared else "Stunt/Pyro JSA endorsement held"),
            )
        )

    eo_cleared = c2pa_ok and (rights_blocked == 0) and ("ERRORS_AND_OMISSIONS_EO" not in blocked_overrides)
    eo_reasons: List[str] = []
    if not c2pa_ok:
        eo_reasons.append("C2PA likeness consent unverified")
    if rights_blocked > 0:
        eo_reasons.append(f"{rights_blocked} scene(s) blocked on Clearcast/legal clearance")
    if "ERRORS_AND_OMISSIONS_EO" in blocked_overrides and not eo_reasons:
        eo_reasons.append("E&O clearance certificate held")
    policies.append(
        CoiPolicyRequirement(
            policy_type=InsuranceCoverageTypeEnum.ERRORS_AND_OMISSIONS_EO,
            required_limit_usd=float(profile.get("eo_limit_usd", 3_000_000.0)),
            premium_estimate_usd=float(profile.get("eo_premium_usd", 1150.0)),
            additional_insured_entity="Agency of Record & Broadcast Clearcast Network",
            linked_risk_source="master_c2pa_provenance + master_rights_claims",
            endorsement_cleared=eo_cleared,
            blocking_reason="; ".join(eo_reasons),
        )
    )

    return policies


def _extract_aicp_section_totals(aicp_bid: Any) -> Dict[str, float]:
    if aicp_bid is None:
        return {}
    top_sheet = _get(aicp_bid, "top_sheet", None)
    raw = _get(top_sheet, "section_totals", None)
    if isinstance(raw, dict) and raw:
        return {str(k).upper(): float(v or 0.0) for k, v in raw.items()}
    totals: Dict[str, float] = {}
    for li in list(_get(aicp_bid, "line_items", None) or []):
        sec = str(_get(li, "section_code", _to_plain(_get(li, "section", ""))) or "").upper()
        cost = float(_get(li, "total_cost_usd", _get(li, "total", 0.0)) or 0.0)
        if sec:
            totals[sec] = round(totals.get(sec, 0.0) + cost, 2)
    return totals


def _extract_section_base_wages(aicp_bid: Any, section_code: str, fallback: float) -> float:
    if aicp_bid is None:
        return fallback
    items = list(_get(aicp_bid, "line_items", None) or [])
    wages = sum(
        float(_get(li, "subtotal", 0.0) or 0.0)
        for li in items
        if str(_get(li, "section_code", _to_plain(_get(li, "section", ""))) or "").upper() == section_code.upper()
        and (str(_get(li, "category", "")).lower() == "labor" or section_code.upper() in ("A", "B", "H"))
    )
    return round(wages, 2) if wages > 0 else fallback


def _build_guild_fringes(
    bible: Any,
    aicp_bid: Any,
    profile: Dict[str, Any],
) -> Tuple[List[GuildFringeBreakdown], float, int]:
    """Computes signatory union P&H + payroll tax fringes and DPR overtime exposure."""
    script_sup = _get(bible, "master_script_supervisor", None) or _get(bible, "script_supervisor", None)
    dpr = _get(script_sup, "dpr", None) if script_sup is not None else None
    meal_risk_count = int(_get(script_sup, "meal_penalty_risk_count", 0) or 0) if script_sup is not None else 0
    meal_triggered = bool(_get(dpr, "meal_penalty_triggered", False)) if dpr is not None else False
    if meal_triggered and meal_risk_count == 0:
        meal_risk_count = 1

    ot_hours_base = float(profile.get("overtime_exposure_hours", 0.0) or 0.0)
    if meal_risk_count > 0:
        ot_hours_base = max(ot_hours_base, float(meal_risk_count * 1.5))

    sec_a_wages = _extract_section_base_wages(aicp_bid, "A", 18000.0)
    sec_b_wages = _extract_section_base_wages(aicp_bid, "B", 16000.0)
    sec_h_wages = _extract_section_base_wages(aicp_bid, "H", 4200.0)

    fringes: List[GuildFringeBreakdown] = []

    if bool(profile.get("include_dga", False)):
        ph_pct = 18.5
        tax_pct = 10.5
        ot_hrs = round(ot_hours_base * 0.5, 2)
        total = round(sec_a_wages * ((ph_pct + tax_pct) / 100.0) + ot_hrs * 180.0, 2)
        fringes.append(
            GuildFringeBreakdown(
                union=GuildSignatoryUnionEnum.DGA_COMMERCIAL,
                signatory_active=True,
                gross_scale_wages_usd=sec_a_wages,
                pension_health_rate_pct=ph_pct,
                payroll_tax_fringe_pct=tax_pct,
                overtime_exposure_hours=ot_hrs,
                fringe_total_usd=total,
            )
        )

    primary_union = profile.get("primary_union", GuildSignatoryUnionEnum.IATSE_AICP)
    if primary_union == GuildSignatoryUnionEnum.IATSE_AICP or bool(profile.get("include_iatse", True)):
        iatse_active = primary_union == GuildSignatoryUnionEnum.IATSE_AICP
        ph_pct = 15.0 if iatse_active else 0.0
        tax_pct = 8.5 if iatse_active else 10.5
        ot_hrs = round(ot_hours_base, 2)
        total = round(sec_b_wages * ((ph_pct + tax_pct) / 100.0) + ot_hrs * 165.0, 2)
        fringes.append(
            GuildFringeBreakdown(
                union=GuildSignatoryUnionEnum.IATSE_AICP if iatse_active else GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL,
                signatory_active=True,
                gross_scale_wages_usd=sec_b_wages,
                pension_health_rate_pct=ph_pct,
                payroll_tax_fringe_pct=tax_pct,
                overtime_exposure_hours=ot_hrs,
                fringe_total_usd=total,
            )
        )

    if bool(profile.get("include_sag", False)):
        ph_pct = 19.0
        tax_pct = 9.5
        ot_hrs = round(ot_hours_base * 0.5, 2)
        total = round(sec_h_wages * ((ph_pct + tax_pct) / 100.0) + ot_hrs * 125.0, 2)
        fringes.append(
            GuildFringeBreakdown(
                union=GuildSignatoryUnionEnum.SAG_AFTRA_COMMERCIAL,
                signatory_active=True,
                gross_scale_wages_usd=sec_h_wages,
                pension_health_rate_pct=ph_pct,
                payroll_tax_fringe_pct=tax_pct,
                overtime_exposure_hours=ot_hrs,
                fringe_total_usd=total,
            )
        )
    elif primary_union != GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL:
        fringes.append(
            GuildFringeBreakdown(
                union=GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL,
                signatory_active=True,
                gross_scale_wages_usd=round(sec_h_wages * 0.6, 2),
                pension_health_rate_pct=0.0,
                payroll_tax_fringe_pct=11.0,
                overtime_exposure_hours=0.0,
                fringe_total_usd=round(sec_h_wages * 0.6 * 0.11, 2),
            )
        )

    if not fringes:
        # Statutory employer payroll taxes & workers' comp on non-union crew base (e.g., culinary_asmr)
        tax_pct = float(profile.get("fringe_rate_pct", 10.5) or 10.5)
        crew_wages = round(sec_a_wages + sec_b_wages, 2)
        ot_hrs = round(ot_hours_base, 2)
        total = round(crew_wages * (tax_pct / 100.0) + ot_hrs * 120.0, 2)
        fringes.append(
            GuildFringeBreakdown(
                union=GuildSignatoryUnionEnum.NON_UNION_COMMERCIAL,
                signatory_active=True,
                gross_scale_wages_usd=crew_wages,
                pension_health_rate_pct=0.0,
                payroll_tax_fringe_pct=tax_pct,
                overtime_exposure_hours=ot_hrs,
                fringe_total_usd=total,
            )
        )

    total_fringe = round(sum(f.fringe_total_usd for f in fringes), 2)
    return fringes, total_fringe, meal_risk_count


def _variance_line(
    category: str,
    budgeted_usd: float,
    actual_committed_usd: float,
    owner: str,
) -> WrapCostVarianceLine:
    b = round(max(0.0, budgeted_usd), 2)
    a = round(max(0.0, actual_committed_usd), 2)
    var = round(a - b, 2)
    var_pct = round((var / b * 100.0) if b > 0 else (100.0 if a > 0 else 0.0), 2)
    return WrapCostVarianceLine(
        category=category,
        budgeted_usd=b,
        actual_committed_usd=a,
        variance_usd=var,
        variance_pct=var_pct,
        owner=owner,
    )


def synthesize_insurance_wrap_manifest(
    bible: Any,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterInsuranceWrapManifest:
    """Synthesizes COI clearances, guild fringes, and 7-category wrap variance (PM-FEAT-050)."""
    profile = _resolve_domain_profile(bible, domain_profile)
    domain_key = str(profile["domain_key"])

    aicp_bid = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    sec_totals = _extract_aicp_section_totals(aicp_bid)
    top_sheet = _get(aicp_bid, "top_sheet", None) if aicp_bid is not None else None

    vfx_turnover = _get(bible, "master_vfx_turnover", None) or _get(bible, "vfx_turnover", None)
    if vfx_turnover is None:
        vfx_turnover = synthesize_vfx_turnover_manifest(bible)

    render_econ = _get(bible, "master_render_economics_spec", None) or _get(bible, "render_economics_manifest", None)
    rights = _get(bible, "master_rights_claims", None) or _get(bible, "rights_claims", None)

    coi_policies = _build_coi_policies(bible, profile)
    open_coi_blocks = sum(1 for p in coi_policies if not p.endorsement_cleared)
    all_coi_cleared = open_coi_blocks == 0

    guild_fringes, total_fringe_usd, meal_risk_count = _build_guild_fringes(bible, aicp_bid, profile)

    actual_mult = float(profile.get("actual_cost_multiplier", 1.0) or 1.0)
    base_drift_pct = float(profile.get("base_prod_drift_pct", -1.2))

    # 1. AICP_BASE_PRODUCTION (Sections A-G + I + J + L net of labor fringes)
    if sec_totals:
        raw_base = sum(sec_totals.get(c, 0.0) for c in ("A", "B", "C", "D", "E", "F", "G", "I", "J", "L"))
        aicp_fringes_ref = float(_get(top_sheet, "total_fringes", 0.0) or 0.0)
        base_budget = round(max(10000.0, raw_base - aicp_fringes_ref), 2)
    else:
        base_budget = 78500.0
    base_actual = round(base_budget * (1.0 + base_drift_pct / 100.0) * actual_mult, 2)

    # 2. GUILD_FRINGES
    fringe_budget = float(_get(top_sheet, "total_fringes", 0.0) or 0.0)
    if fringe_budget <= 0.0:
        fringe_budget = round(max(total_fringe_usd * 1.04, 1500.0), 2)
    fringe_actual = round(total_fringe_usd * actual_mult, 2)

    # 3. VFX_VENDOR_TURNOVER
    vfx_budget = float(_get(vfx_turnover, "aicp_vfx_allocation_usd", 6200.0) or 6200.0)
    vfx_actual = round(float(_get(vfx_turnover, "total_vendor_bid_usd", 0.0) or 0.0) * actual_mult, 2)

    # 4. RIGHTS_TALENT_MUSIC_BUYOUT
    rights_talent = float(_get(rights, "total_talent_buyout_usd", 0.0) or 0.0) if rights is not None else 0.0
    rights_music = float(_get(rights, "total_music_licensing_usd", 0.0) or 0.0) if rights is not None else 0.0
    rights_actual_base = round(rights_talent + rights_music, 2) if rights is not None else 6200.0
    sec_h_total = sec_totals.get("H", 0.0)
    rights_budget = round(max(sec_h_total, rights_actual_base * 1.03, 5000.0), 2)
    rights_actual = round(rights_actual_base * actual_mult, 2)

    # 5. RENDER_AI_COMPUTE
    guardrail = _get(render_econ, "guardrail", None) if render_econ is not None else None
    render_budget = float(_get(guardrail, "max_render_budget_usd", 50.0) or 50.0)
    render_actual = round(float(_get(render_econ, "dry_run_billable_usd", 0.0) or 0.0) * actual_mult, 2)

    # 6. INSURANCE_COI_EO
    coi_premiums = round(sum(p.premium_estimate_usd for p in coi_policies), 2)
    ins_budget = float(_get(top_sheet, "total_insurance", 0.0) or 0.0)
    if ins_budget <= 0.0:
        ins_budget = round(max(coi_premiums * 1.04, 3000.0), 2)
    ins_actual = round(coi_premiums * actual_mult, 2)

    # 7. DPR_DELAY_CONTINGENCY
    cont_budget = float(_get(top_sheet, "contingency_usd", 0.0) or 0.0)
    if cont_budget <= 0.0:
        cont_budget = round((base_budget + fringe_budget + vfx_budget) * 0.10, 2)
    dpr_delay_extra = float(profile.get("dpr_delay_cost_usd", 0.0) or 0.0)
    dpr_actual = round((meal_risk_count * 950.0) + (open_coi_blocks * 1200.0) + dpr_delay_extra, 2)

    variance_lines: List[WrapCostVarianceLine] = [
        _variance_line("AICP_BASE_PRODUCTION", base_budget, base_actual, "Line Producer"),
        _variance_line("GUILD_FRINGES", fringe_budget, fringe_actual, "Payroll Accountant"),
        _variance_line("VFX_VENDOR_TURNOVER", vfx_budget, vfx_actual, "VFX Producer"),
        _variance_line("RIGHTS_TALENT_MUSIC_BUYOUT", rights_budget, rights_actual, "Business Affairs"),
        _variance_line("RENDER_AI_COMPUTE", render_budget, render_actual, "AI Technical Director"),
        _variance_line("INSURANCE_COI_EO", ins_budget, ins_actual, "Production Risk / Broker"),
        _variance_line("DPR_DELAY_CONTINGENCY", cont_budget, dpr_actual, "1st AD / UPM"),
    ]

    total_budgeted = round(sum(v.budgeted_usd for v in variance_lines), 2)
    total_actual = round(sum(v.actual_committed_usd for v in variance_lines), 2)
    net_var_usd = round(total_actual - total_budgeted, 2)
    net_var_pct = round((net_var_usd / total_budgeted * 100.0) if total_budgeted > 0 else 0.0, 2)
    contingency_buffer_pct = float(profile.get("contingency_buffer_pct", 10.0))

    if net_var_usd <= 0.0:
        wrap_status = WrapVarianceStatusEnum.UNDER_BUDGET
    elif net_var_pct <= contingency_buffer_pct:
        wrap_status = WrapVarianceStatusEnum.WITHIN_CONTINGENCY
    else:
        wrap_status = WrapVarianceStatusEnum.OVERRUN_HOLD

    manifest = MasterInsuranceWrapManifest(
        project_title=str(_get(bible, "project_title", "Omni Production") or "Omni Production"),
        manifest_version=__version__,
        domain_key=domain_key,
        coi_policies=coi_policies,
        all_coi_eo_cleared=all_coi_cleared,
        open_coi_blocks_count=open_coi_blocks,
        guild_fringes=guild_fringes,
        total_fringe_usd=total_fringe_usd,
        variance_lines=variance_lines,
        total_budgeted_usd=total_budgeted,
        total_actual_committed_usd=total_actual,
        net_variance_usd=net_var_usd,
        net_variance_pct=net_var_pct,
        contingency_buffer_pct=contingency_buffer_pct,
        wrap_status=wrap_status,
        wrap_compliance_token="",
    )
    manifest.wrap_compliance_token = format_insurance_wrap_token(manifest)
    return manifest


compile_insurance_wrap_manifest = synthesize_insurance_wrap_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterInsuranceWrapManifest],
) -> MasterInsuranceWrapManifest:
    if isinstance(manifest, MasterInsuranceWrapManifest):
        return manifest
    existing = _get(bible, "master_insurance_wrap", None)
    if isinstance(existing, MasterInsuranceWrapManifest) and existing.variance_lines:
        return existing
    return synthesize_insurance_wrap_manifest(bible)


def export_insurance_wrap_json(manifest: MasterInsuranceWrapManifest) -> str:
    """Serializes MasterInsuranceWrapManifest to formatted JSON string."""
    return manifest.model_dump_json(indent=2)


def export_wrap_actuals_variance_csv(manifest: MasterInsuranceWrapManifest) -> str:
    """Exports the 7-category AICP budget vs actual committed wrap variance CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "category",
        "owner",
        "budgeted_usd",
        "actual_committed_usd",
        "variance_usd",
        "variance_pct",
    ])
    for line in manifest.variance_lines:
        writer.writerow([
            line.category,
            line.owner,
            f"{line.budgeted_usd:.2f}",
            f"{line.actual_committed_usd:.2f}",
            f"{line.variance_usd:.2f}",
            f"{line.variance_pct:+.2f}",
        ])
    writer.writerow([
        "TOTAL",
        "Executive Producer",
        f"{manifest.total_budgeted_usd:.2f}",
        f"{manifest.total_actual_committed_usd:.2f}",
        f"{manifest.net_variance_usd:.2f}",
        f"{manifest.net_variance_pct:+.2f}",
    ])
    return buf.getvalue()


def export_guild_fringe_coi_checklist_md(manifest: MasterInsuranceWrapManifest) -> str:
    """Exports Markdown COI endorsement clearance & guild fringe wrap reconciliation report."""
    status_val = (
        manifest.wrap_status.value
        if hasattr(manifest.wrap_status, "value")
        else str(manifest.wrap_status)
    )
    lines: List[str] = [
        f"# Production Insurance COI, Guild Fringe & Wrap Variance Report — {manifest.project_title}",
        "",
        f"- **Manifest Version**: `{manifest.manifest_version}`",
        f"- **Domain Archetype**: `{manifest.domain_key}`",
        f"- **All COI / E&O Endorsements Cleared**: `{manifest.all_coi_eo_cleared}` (`{manifest.open_coi_blocks_count}` open block(s))",
        f"- **Total Guild Fringes**: `${manifest.total_fringe_usd:,.2f}`",
        f"- **Total Budgeted vs Actual Committed**: `${manifest.total_budgeted_usd:,.2f}` vs `${manifest.total_actual_committed_usd:,.2f}`",
        f"- **Net Wrap Variance**: `${manifest.net_variance_usd:+,.2f}` (`{manifest.net_variance_pct:+.2f}%`, Contingency Buffer `{manifest.contingency_buffer_pct:.1f}%`)",
        f"- **Wrap Status**: `{status_val}`",
        "",
        "## Certificate of Insurance (COI) & Endorsement Gate",
        "| Policy Coverage | Limit (USD) | Est. Premium | Additional Insured | Linked Risk Source | Cleared | Blocking Reason |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in manifest.coi_policies:
        ptype = p.policy_type.value if hasattr(p.policy_type, "value") else str(p.policy_type)
        lines.append(
            f"| `{ptype}` | `${p.required_limit_usd:,.0f}` | `${p.premium_estimate_usd:,.2f}` | "
            f"{p.additional_insured_entity} | `{p.linked_risk_source}` | "
            f"`{'CLEARED' if p.endorsement_cleared else 'HOLD'}` | {p.blocking_reason or '-'} |"
        )

    lines.extend([
        "",
        "## Guild & Signatory Union Fringe Breakdown",
        "| Union / Signatory | Active | Gross Scale Wages | P&H % | Payroll Tax % | OT Exposure (hrs) | Total Fringe (USD) |",
        "|---|---|---|---|---|---|---|",
    ])
    for f in manifest.guild_fringes:
        uval = f.union.value if hasattr(f.union, "value") else str(f.union)
        lines.append(
            f"| `{uval}` | `{f.signatory_active}` | `${f.gross_scale_wages_usd:,.2f}` | "
            f"{f.pension_health_rate_pct:.1f}% | {f.payroll_tax_fringe_pct:.1f}% | "
            f"{f.overtime_exposure_hours:.1f} | `${f.fringe_total_usd:,.2f}` |"
        )

    lines.extend([
        "",
        "## 7-Category Wrap Actuals vs AICP Budget Variance",
        "| Category | Owner | Budgeted (USD) | Actual Committed (USD) | Variance (USD) | Variance % |",
        "|---|---|---|---|---|---|",
    ])
    for v in manifest.variance_lines:
        lines.append(
            f"| `{v.category}` | {v.owner} | `${v.budgeted_usd:,.2f}` | `${v.actual_committed_usd:,.2f}` | "
            f"`${v.variance_usd:+,.2f}` | `{v.variance_pct:+.2f}%` |"
        )
    lines.append("")
    return "\n".join(lines)


def export_insurance_wrap_bundle(
    bible: Any,
    output_dir: Union[str, Path],
    manifest: Optional[MasterInsuranceWrapManifest] = None,
) -> Dict[str, Path]:
    """Exports all 3 PM-FEAT-050 insurance, guild fringe, and wrap variance deliverables."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    json_path = out_path / "insurance_wrap_manifest.json"
    csv_path = out_path / "wrap_actuals_variance.csv"
    md_path = out_path / "guild_fringe_coi_checklist.md"

    json_path.write_text(export_insurance_wrap_json(resolved), encoding="utf-8")
    csv_path.write_text(export_wrap_actuals_variance_csv(resolved), encoding="utf-8")
    md_path.write_text(export_guild_fringe_coi_checklist_md(resolved), encoding="utf-8")

    return {
        "insurance_wrap_json": json_path,
        "wrap_actuals_csv": csv_path,
        "coi_fringe_md": md_path,
    }


__all__ = [
    "VARIANCE_CATEGORIES",
    "format_insurance_wrap_token",
    "synthesize_insurance_wrap_manifest",
    "compile_insurance_wrap_manifest",
    "export_insurance_wrap_json",
    "export_wrap_actuals_variance_csv",
    "export_guild_fringe_coi_checklist_md",
    "export_insurance_wrap_bundle",
]
