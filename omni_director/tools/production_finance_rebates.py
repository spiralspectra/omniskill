"""Commercial Cash-Flow Milestone Billing (50/25/25), PO Encumbrance Ledger & Film Tax-Incentive Rebate Engine (PM-FEAT-060).

Deterministically reconciles upstream production cost centers (`master_aicp_bid`,
`master_equipment_rental`, `master_crew_payroll_comms`, `master_casting_hmu`,
`master_vfx_turnover`, `master_render_economics_spec`, and `master_location_scout`)
to guarantee:
- Total committed PO encumbrances never exceed `aicp_grand_total_usd` unless explicitly forced.
- 50/25/25 commercial agency milestone billing maintains positive cumulative liquidity (`min_cash_trough_usd >= 0.0`).
- Jurisdiction-calibrated film/commercial tax-incentive rebate & CPA audit fee modeling.
- QuickBooks Desktop/Online compatible `.iif` (`!TRNS` / `!SPL` / `!ENDTRNS`) cashflow ledger export.
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import io
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    BillingMilestoneSpec,
    MasterProductionBible,
    MasterProductionFinanceManifest,
    MilestoneTrancheEnum,
    PoEncumbranceLineSpec,
    PoEncumbranceStatusEnum,
    SceneFinanceAllocationSpec,
    ScenePromptSpec,
    TaxIncentiveEstimateSpec,
    TaxIncentiveJurisdictionEnum,
)

_JURISDICTION_REBATE_RATES: Dict[TaxIncentiveJurisdictionEnum, Tuple[float, str]] = {
    TaxIncentiveJurisdictionEnum.US_CA_FILM_CREDIT: (20.0, "California Film & TV / Commercial Credit (20.0%)"),
    TaxIncentiveJurisdictionEnum.US_GA_ENTERTAINMENT: (20.0, "Georgia Entertainment Industry Investment Credit (20.0%)"),
    TaxIncentiveJurisdictionEnum.US_NY_COMMERCIAL: (20.0, "New York Commercial Production Tax Credit (20.0%)"),
    TaxIncentiveJurisdictionEnum.UK_AVEC_EXPENDITURE: (25.5, "UK Audio-Visual Expenditure Credit (AVEC 25.5%)"),
    TaxIncentiveJurisdictionEnum.CA_ON_OPSTC: (21.5, "Ontario Production Services Tax Credit (OPSTC 21.5%)"),
    TaxIncentiveJurisdictionEnum.NON_INCENTIVIZED: (0.0, "Non-Incentivized Jurisdiction (0.0%)"),
}

_FALLBACK_DOMAIN_FINANCE_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "aicp_grand_total_usd": 365000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 65700.0,
        "equipment_fallback_usd": 46240.0,
        "casting_fallback_usd": 13650.0,
        "location_fallback_usd": 48500.0,
        "vfx_fallback_usd": 18400.0,
        "post_compute_fallback_usd": 34200.0,
        "insurance_misc_fallback_usd": 24800.0,
        "default_jurisdiction": TaxIncentiveJurisdictionEnum.US_CA_FILM_CREDIT,
    },
    "culinary_asmr": {
        "aicp_grand_total_usd": 205000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 35535.0,
        "equipment_fallback_usd": 23120.0,
        "casting_fallback_usd": 4200.0,
        "location_fallback_usd": 24500.0,
        "vfx_fallback_usd": 4500.0,
        "post_compute_fallback_usd": 21800.0,
        "insurance_misc_fallback_usd": 14900.0,
        "default_jurisdiction": TaxIncentiveJurisdictionEnum.US_CA_FILM_CREDIT,
    },
    "luxury_fashion": {
        "aicp_grand_total_usd": 375000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 73867.5,
        "equipment_fallback_usd": 36550.0,
        "casting_fallback_usd": 13250.0,
        "location_fallback_usd": 52000.0,
        "vfx_fallback_usd": 14500.0,
        "post_compute_fallback_usd": 36800.0,
        "insurance_misc_fallback_usd": 26500.0,
        "default_jurisdiction": TaxIncentiveJurisdictionEnum.US_NY_COMMERCIAL,
    },
    "kinetic_action": {
        "aicp_grand_total_usd": 366000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 62400.0,
        "equipment_fallback_usd": 46240.0,
        "casting_fallback_usd": 13650.0,
        "location_fallback_usd": 44000.0,
        "vfx_fallback_usd": 16200.0,
        "post_compute_fallback_usd": 32400.0,
        "insurance_misc_fallback_usd": 25900.0,
        "default_jurisdiction": TaxIncentiveJurisdictionEnum.US_GA_ENTERTAINMENT,
    },
    "tech_hardware": {
        "aicp_grand_total_usd": 285000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 45000.0,
        "equipment_fallback_usd": 34800.0,
        "casting_fallback_usd": 6800.0,
        "location_fallback_usd": 36000.0,
        "vfx_fallback_usd": 22500.0,
        "post_compute_fallback_usd": 29500.0,
        "insurance_misc_fallback_usd": 19400.0,
        "default_jurisdiction": TaxIncentiveJurisdictionEnum.US_CA_FILM_CREDIT,
    },
    "architectural_sanctuary": {
        "aicp_grand_total_usd": 240000.0,
        "contingency_pct": 10.0,
        "crew_fallback_usd": 38000.0,
        "equipment_fallback_usd": 26500.0,
        "casting_fallback_usd": 5400.0,
        "location_fallback_usd": 32000.0,
        "vfx_fallback_usd": 7800.0,
        "post_compute_fallback_usd": 24000.0,
        "insurance_misc_fallback_usd": 17200.0,
        "default_jurisdiction": TaxIncentiveJurisdictionEnum.CA_ON_OPSTC,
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


def _pick_enum(enum_cls: Any, *candidates: str) -> Any:
    members = list(enum_cls)
    if not members:
        return candidates[0] if candidates else ""
    by_name = {m.name.lower(): m for m in members}
    by_val = {str(m.value).lower(): m for m in members}
    for cand in candidates:
        key = str(cand).strip().lower()
        if key in by_name:
            return by_name[key]
        if key in by_val:
            return by_val[key]
    for cand in candidates:
        key = str(cand).strip().lower()
        for m in members:
            if key in m.name.lower() or key in str(m.value).lower():
                return m
    return members[0]


def _safe_float(
    val: Any,
    default: float = 0.0,
    min_val: Optional[float] = None,
    max_val: Optional[float] = None,
) -> float:
    try:
        f = float(val)
    except (TypeError, ValueError):
        f = float(default)
    if not math.isfinite(f):
        f = float(default)
    if min_val is not None and f < min_val:
        f = float(min_val)
    if max_val is not None and f > max_val:
        f = float(max_val)
    return f


def _pos_float(val: Any, default: float, min_val: float = 0.01) -> float:
    try:
        f = float(val)
    except (TypeError, ValueError):
        return max(min_val, float(default))
    if not math.isfinite(f) or f <= 0.0:
        return max(min_val, float(default))
    return max(min_val, f)


def _clean_iif_field(val: Any, max_len: Optional[int] = None) -> str:
    cleaned = re.sub(r"[\t\r\n]+", " ", str(val or "")).strip()
    return cleaned[:max_len] if max_len is not None else cleaned


def _resolve_out_file(out_path: Union[str, Path], default_filename: str) -> Path:
    p = Path(out_path)
    expected_suffix = Path(default_filename).suffix.lower()
    if p.exists() and p.is_dir():
        p.mkdir(parents=True, exist_ok=True)
        return p / default_filename
    if p.exists() and p.is_file():
        return p
    if not p.suffix or (expected_suffix and p.suffix.lower() != expected_suffix):
        p.mkdir(parents=True, exist_ok=True)
        return p / default_filename
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _resolve_domain_key(bible: Any, domain_profile: Optional[Dict[str, Any]] = None) -> str:
    raw = domain_profile.get("domain_archetype") if domain_profile else None
    if not raw:
        raw = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw) or "").strip().lower()
    if arch_str in _FALLBACK_DOMAIN_FINANCE_PROFILES:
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
    merged = dict(_FALLBACK_DOMAIN_FINANCE_PROFILES[arch])
    merged["domain_archetype"] = arch
    if domain_profile:
        merged.update(domain_profile)
    return merged


def infer_tax_jurisdiction(
    loc_text: str,
    default: Optional[TaxIncentiveJurisdictionEnum] = None,
) -> Optional[TaxIncentiveJurisdictionEnum]:
    """Infers TaxIncentiveJurisdictionEnum from location/title/logline text with word-boundary safety."""
    text = str(loc_text or "").lower()
    if "non_incentivized" in text or "non-incentivized" in text:
        return TaxIncentiveJurisdictionEnum.NON_INCENTIVIZED
    if (
        any(k in text for k in ("london", "pinewood", "united kingdom", "england"))
        or re.search(r"\buk\b", text)
    ):
        return TaxIncentiveJurisdictionEnum.UK_AVEC_EXPENDITURE
    if any(k in text for k in ("atlanta", "georgia", "savannah")):
        return TaxIncentiveJurisdictionEnum.US_GA_ENTERTAINMENT
    if any(k in text for k in ("new york", "nyc", "brooklyn", "manhattan", "soho")):
        return TaxIncentiveJurisdictionEnum.US_NY_COMMERCIAL
    if any(k in text for k in ("toronto", "ontario", "ottawa")):
        return TaxIncentiveJurisdictionEnum.CA_ON_OPSTC
    if any(k in text for k in ("los angeles", "california", "burbank", "hollywood", ", ca")):
        return TaxIncentiveJurisdictionEnum.US_CA_FILM_CREDIT
    return default


def _resolve_jurisdiction(
    bible: Any,
    profile: Dict[str, Any],
    explicit_override: Dict[str, Any],
) -> TaxIncentiveJurisdictionEnum:
    if "jurisdiction" in explicit_override and explicit_override["jurisdiction"] is not None:
        raw_j = explicit_override["jurisdiction"]
        if isinstance(raw_j, TaxIncentiveJurisdictionEnum):
            return raw_j
        return _pick_enum(TaxIncentiveJurisdictionEnum, str(raw_j))

    loc = _get(bible, "master_location_scout", None) or _get(bible, "location_scout", None)
    aicp = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    loc_text = " ".join([
        str(_get(loc, "location_name", "") or ""),
        str(_get(aicp, "shoot_location", "") or ""),
        str(_get(bible, "project_title", "") or ""),
        str(_get(bible, "logline", "") or ""),
    ])

    default_j_raw = profile.get("default_jurisdiction", TaxIncentiveJurisdictionEnum.US_CA_FILM_CREDIT)
    default_j = (
        default_j_raw
        if isinstance(default_j_raw, TaxIncentiveJurisdictionEnum)
        else _pick_enum(TaxIncentiveJurisdictionEnum, str(default_j_raw))
    )
    inferred = infer_tax_jurisdiction(loc_text, default=default_j)
    return inferred if inferred is not None else default_j


def _extract_aicp_totals(bible: Any, profile: Dict[str, Any]) -> Tuple[float, float, float, Dict[str, float]]:
    """Returns (grand_total_usd, contingency_usd, production_fee_usd, section_totals)."""
    aicp = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    fallback_total = _pos_float(profile.get("aicp_grand_total_usd", 240000.0), 240000.0, min_val=1.0)
    if aicp is None:
        cont_pct = _safe_float(profile.get("contingency_pct", 10.0), 10.0, min_val=0.0, max_val=50.0)
        cont = round(fallback_total * (cont_pct / 100.0), 2)
        fee = round(fallback_total * 0.14, 2)
        return round(fallback_total, 2), cont, fee, {}

    top = _get(aicp, "top_sheet", None)
    sec_raw = _get(top, "section_totals", None) if top is not None else None
    sec_totals = (
        {str(k).upper(): _safe_float(v, 0.0, min_val=0.0) for k, v in sec_raw.items()}
        if isinstance(sec_raw, dict)
        else {}
    )

    raw_grand = (
        (_get(top, "grand_total_bid_usd", 0.0) if top is not None else 0.0)
        or (_get(top, "grand_total", 0.0) if top is not None else 0.0)
        or _get(aicp, "grand_total", 0.0)
        or fallback_total
    )
    grand = _pos_float(raw_grand, fallback_total, min_val=1.0)

    raw_cont = (
        (_get(top, "contingency_usd", 0.0) if top is not None else 0.0)
        or (_get(top, "total_contingency", 0.0) if top is not None else 0.0)
        or round(grand * 0.085, 2)
    )
    cont = _safe_float(raw_cont, round(grand * 0.085, 2), min_val=0.0)
    raw_fee = (
        (_get(top, "production_fee_usd", 0.0) if top is not None else 0.0)
        or (_get(top, "total_markup", 0.0) if top is not None else 0.0)
        or round(grand * 0.14, 2)
    )
    fee = _safe_float(raw_fee, round(grand * 0.14, 2), min_val=0.0)
    return round(grand, 2), round(cont, 2), round(fee, 2), sec_totals


def _build_reconciled_po_ledger(
    bible: Any,
    profile: Dict[str, Any],
    aicp_grand_total_usd: float,
    contingency_usd: float,
    section_totals: Dict[str, float],
    jurisdiction: TaxIncentiveJurisdictionEnum,
    explicit_override: Dict[str, Any],
) -> List[PoEncumbranceLineSpec]:
    if "po_ledger" in explicit_override and explicit_override["po_ledger"]:
        out: List[PoEncumbranceLineSpec] = []
        for item in explicit_override["po_ledger"]:
            if isinstance(item, PoEncumbranceLineSpec):
                out.append(item)
            elif isinstance(item, dict):
                st = item.get("status", PoEncumbranceStatusEnum.OPEN_COMMITTED)
                st_enum = st if isinstance(st, PoEncumbranceStatusEnum) else _pick_enum(PoEncumbranceStatusEnum, str(st))
                out.append(
                    PoEncumbranceLineSpec(
                        po_number=str(item.get("po_number", f"PO-{len(out)+1:03d}")),
                        vendor_department=str(item.get("vendor_department", "Production Vendor")),
                        aicp_section_ref=str(item.get("aicp_section_ref", "B")),
                        committed_usd=round(_safe_float(item.get("committed_usd", 0.0), 0.0, min_val=0.0), 2),
                        payment_terms=str(item.get("payment_terms", "Net 30")),
                        status=st_enum,
                        qualifies_for_rebate=bool(item.get("qualifies_for_rebate", True)),
                    )
                )
        return out

    crew_mod = _get(bible, "master_crew_payroll_comms", None) or _get(bible, "crew_payroll_comms", None)
    equip_mod = _get(bible, "master_equipment_rental", None) or _get(bible, "equipment_rental", None)
    cast_mod = _get(bible, "master_casting_hmu", None) or _get(bible, "casting_hmu", None)
    vfx_mod = _get(bible, "master_vfx_turnover", None) or _get(bible, "vfx_turnover", None)
    econ_mod = _get(bible, "master_render_economics_spec", None) or _get(bible, "render_economics_manifest", None)
    loc_mod = _get(bible, "master_location_scout", None) or _get(bible, "location_scout", None)

    crew_usd = _pos_float(_get(crew_mod, "total_crew_payroll_usd", 0.0) or section_totals.get("B", 0.0), _pos_float(profile.get("crew_fallback_usd", 38000.0), 38000.0))
    equip_usd = _pos_float(_get(equip_mod, "total_rental_cost_usd", 0.0) or section_totals.get("E", 0.0), _pos_float(profile.get("equipment_fallback_usd", 26500.0), 26500.0))
    cast_usd = _pos_float(_get(cast_mod, "total_casting_cost_usd", 0.0) or section_totals.get("H", 0.0), _pos_float(profile.get("casting_fallback_usd", 5400.0), 5400.0))
    vfx_usd = _pos_float(_get(vfx_mod, "total_vendor_bid_usd", 0.0) or section_totals.get("K", 0.0), _pos_float(profile.get("vfx_fallback_usd", 7800.0), 7800.0))

    guard = _get(econ_mod, "guardrail", None) if econ_mod is not None else None
    ai_compute_usd = _safe_float(_get(guard, "estimated_total_usd", 0.0) or 22.0, 22.0, min_val=0.0)

    loc_sec_d = _safe_float(section_totals.get("D", 0.0), 0.0, min_val=0.0)
    if loc_sec_d <= 0.0:
        loc_base = _pos_float(profile.get("location_fallback_usd", 32000.0), 32000.0)
        if loc_mod is not None and bool(_get(loc_mod, "weather_cover_set_ready", False)):
            loc_base = round(loc_base * 1.04, 2)
        loc_sec_d = loc_base

    editorial_j = _pos_float(section_totals.get("J", 0.0), _pos_float(profile.get("post_compute_fallback_usd", 24000.0), 24000.0))
    post_ai_usd = round(editorial_j + ai_compute_usd, 2)

    ins_m = _safe_float(section_totals.get("M", 0.0), 0.0, min_val=0.0) + _safe_float(section_totals.get("G", 0.0), 0.0, min_val=0.0)
    if ins_m <= 0.0:
        ins_m = _pos_float(profile.get("insurance_misc_fallback_usd", 17200.0), 17200.0)

    incentivized = jurisdiction != TaxIncentiveJurisdictionEnum.NON_INCENTIVIZED

    raw_specs: List[Tuple[str, str, str, float, str, PoEncumbranceStatusEnum, bool]] = [
        ("PO-101-CRW", "Crew Payroll & Union Signatory", "B", crew_usd, "Weekly Payroll / Net 7", PoEncumbranceStatusEnum.PARTIAL_DRAWN, incentivized),
        ("PO-102-EQP", "Camera, Grip & Electric Rental", "E", equip_usd, "Prep Checkout 50% / Net 15", PoEncumbranceStatusEnum.OPEN_COMMITTED, incentivized),
        ("PO-103-LOC", "Location Stage, Permits & Basecamp", "D", loc_sec_d, "Due on Hold / Net 15", PoEncumbranceStatusEnum.LIQUIDATED_PAID, incentivized),
        ("PO-104-CST", "Casting, Talent & HMU Department", "H", cast_usd, "Session Wrap / Net 15", PoEncumbranceStatusEnum.OPEN_COMMITTED, incentivized),
        ("PO-105-VFX", "VFX Turnover & Finishing Vendor", "K", vfx_usd, "50% Turnover / 50% Final EXR", PoEncumbranceStatusEnum.OPEN_COMMITTED, incentivized),
        ("PO-106-PST", "Editorial, Sound & Gemini Omni Compute", "J", post_ai_usd, "Net 30 Final Master", PoEncumbranceStatusEnum.OPEN_COMMITTED, False),
        ("PO-107-INS", "Production Insurance COI & Direct Misc", "G/M", ins_m, "Bind Prior to Shoot", PoEncumbranceStatusEnum.LIQUIDATED_PAID, False),
    ]

    extra_po_usd = _safe_float(explicit_override.get("force_over_cap_usd", 0.0) or 0.0, 0.0, min_val=0.0)
    if extra_po_usd > 0.0:
        raw_specs.append((
            "PO-999-OVR",
            "Unapproved Change Order Over-Cap",
            "G",
            extra_po_usd,
            "Disputed / Hold",
            PoEncumbranceStatusEnum.DISPUTED_OVER_CAP,
            False,
        ))

    raw_sum = round(sum(row[3] for row in raw_specs), 2)
    # Keep PO commitments strictly within (AICP grand total - contingency reserve) unless over-cap forced
    target_cap = round(max(1.0, aicp_grand_total_usd - max(contingency_usd, aicp_grand_total_usd * 0.08)), 2)
    scale = 1.0
    if extra_po_usd <= 0.0 and raw_sum > target_cap:
        scale = (target_cap * 0.96) / raw_sum

    ledger: List[PoEncumbranceLineSpec] = []
    running_sum = 0.0
    for idx, (po_num, dept, sec, amt, terms, status, reb) in enumerate(raw_specs):
        scaled_amt = round(amt * scale, 2)
        if extra_po_usd <= 0.0 and scale < 1.0 and idx == len(raw_specs) - 1:
            # Ensure calibrated total never drifts over target_cap from rounding
            max_last = round(max(0.0, target_cap - running_sum), 2)
            scaled_amt = min(scaled_amt, max_last)
        running_sum = round(running_sum + scaled_amt, 2)
        ledger.append(
            PoEncumbranceLineSpec(
                po_number=po_num,
                vendor_department=dept,
                aicp_section_ref=sec,
                committed_usd=scaled_amt,
                payment_terms=terms,
                status=status,
                qualifies_for_rebate=reb,
            )
        )
    return ledger


def _build_milestones(
    aicp_grand_total_usd: float,
    total_po_committed_usd: float,
) -> List[BillingMilestoneSpec]:
    inv_50 = round(aicp_grand_total_usd * 0.50, 2)
    inv_25_rough = round(aicp_grand_total_usd * 0.25, 2)
    inv_25_final = round(aicp_grand_total_usd - inv_50 - inv_25_rough, 2)

    out_1 = round(total_po_committed_usd * 0.40, 2)
    out_2 = round(total_po_committed_usd * 0.72, 2)
    out_3 = round(total_po_committed_usd, 2)

    cum_1 = inv_50
    cum_2 = round(inv_50 + inv_25_rough, 2)
    cum_3 = round(aicp_grand_total_usd, 2)

    return [
        BillingMilestoneSpec(
            tranche=MilestoneTrancheEnum.AWARD_PRE_PROD_50,
            share_pct=50.0,
            invoice_amount_usd=inv_50,
            due_offset_days=0,
            cumulative_inflow_usd=cum_1,
            projected_outflow_usd=out_1,
            net_cash_balance_usd=round(cum_1 - out_1, 2),
        ),
        BillingMilestoneSpec(
            tranche=MilestoneTrancheEnum.ROUGH_CUT_25,
            share_pct=25.0,
            invoice_amount_usd=inv_25_rough,
            due_offset_days=18,
            cumulative_inflow_usd=cum_2,
            projected_outflow_usd=out_2,
            net_cash_balance_usd=round(cum_2 - out_2, 2),
        ),
        BillingMilestoneSpec(
            tranche=MilestoneTrancheEnum.FINAL_MASTER_25,
            share_pct=25.0,
            invoice_amount_usd=inv_25_final,
            due_offset_days=35,
            cumulative_inflow_usd=cum_3,
            projected_outflow_usd=out_3,
            net_cash_balance_usd=round(cum_3 - out_3, 2),
        ),
    ]


def _build_tax_incentive(
    jurisdiction: TaxIncentiveJurisdictionEnum,
    po_ledger: List[PoEncumbranceLineSpec],
    explicit_override: Dict[str, Any],
) -> TaxIncentiveEstimateSpec:
    qualified_spend = round(sum(max(0.0, _safe_float(po.committed_usd, 0.0)) for po in po_ledger if po.qualifies_for_rebate), 2)
    default_rate, _ = _JURISDICTION_REBATE_RATES[jurisdiction]
    rate_pct = _safe_float(explicit_override.get("rebate_rate_pct", default_rate), default_rate, min_val=0.0, max_val=100.0)
    if jurisdiction == TaxIncentiveJurisdictionEnum.NON_INCENTIVIZED:
        rate_pct = 0.0
    est_rebate = round(qualified_spend * (rate_pct / 100.0), 2)
    if est_rebate <= 0.0:
        cpa_fee = 0.0
    elif "audit_cpa_fee_usd" in explicit_override and explicit_override["audit_cpa_fee_usd"] is not None:
        cpa_fee = round(max(0.0, _safe_float(explicit_override["audit_cpa_fee_usd"], 0.0)), 2)
    else:
        cpa_fee = round(min(est_rebate * 0.20, max(1500.0, est_rebate * 0.025)), 2)
    net_rebate = round(max(0.0, est_rebate - cpa_fee), 2)
    return TaxIncentiveEstimateSpec(
        jurisdiction=jurisdiction,
        qualified_spend_usd=qualified_spend,
        rebate_rate_pct=round(rate_pct, 2),
        estimated_rebate_usd=est_rebate,
        audit_cpa_fee_usd=cpa_fee,
        net_effective_rebate_usd=net_rebate,
    )


def format_production_finance_token(scene: Any, bible: Optional[MasterProductionBible] = None) -> str:
    """Formats the machine-parseable [FINANCE_LEDGER: ...] telemetry token (PM-FEAT-060)."""
    if isinstance(scene, SceneFinanceAllocationSpec):
        if scene.production_finance_token:
            return scene.production_finance_token
        tr_val = scene.tranche_tag.value if hasattr(scene.tranche_tag, "value") else str(scene.tranche_tag)
        return (
            f"[FINANCE_LEDGER: {scene.scene_id} | direct=${scene.allocated_direct_cost_usd:,.2f} | "
            f"po=${scene.po_encumbrance_usd:,.2f} | qual=${scene.qualified_incentive_spend_usd:,.2f} | "
            f"tranche={tr_val}]"
        )

    if isinstance(scene, MasterProductionFinanceManifest):
        if scene.production_finance_token:
            return scene.production_finance_token
        jur = scene.tax_incentive.jurisdiction.value if hasattr(scene.tax_incentive.jurisdiction, "value") else str(scene.tax_incentive.jurisdiction)
        return (
            f"[FINANCE_LEDGER: aicp=${scene.aicp_grand_total_usd:,.2f} | "
            f"po=${scene.total_po_committed_usd:,.2f} | "
            f"trough=${scene.min_cash_trough_usd:,.2f} | "
            f"rebate_net=${scene.tax_incentive.net_effective_rebate_usd:,.2f} ({jur}) | "
            f"liquidity_ok={scene.liquidity_positive}]"
        )

    if isinstance(scene, MasterProductionBible):
        existing = _get(scene, "master_production_finance", None) or _get(scene, "production_finance", None)
        manifest = existing if isinstance(existing, MasterProductionFinanceManifest) else compile_production_finance_manifest(scene)
        return format_production_finance_token(manifest)

    sc_spec = _get(scene, "finance_allocation_spec", None) or _get(scene, "finance_allocation", None)
    if isinstance(sc_spec, SceneFinanceAllocationSpec):
        return format_production_finance_token(sc_spec)

    sc_idx = int(_get(scene, "scene_index", 1) or 1)
    if bible is not None:
        existing = _get(bible, "master_production_finance", None)
        manifest = existing if isinstance(existing, MasterProductionFinanceManifest) else compile_production_finance_manifest(bible)
        sc_id = f"SC{sc_idx:02d}"
        matched = next((s for s in manifest.scene_allocations if s.scene_id == sc_id), None)
        if matched is not None:
            return format_production_finance_token(matched)

    return f"[FINANCE_LEDGER: SC{sc_idx:02d} | direct=$50,000.00 | po=$45,000.00 | tranche=award_pre_prod_50]"


def compile_production_finance_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterProductionFinanceManifest:
    """Compiles MasterProductionFinanceManifest across AICP bid, PO ledger, 50/25/25 cashflow & tax rebate (PM-FEAT-060)."""
    explicit_override = dict(domain_profile or {})
    profile = _resolve_profile(bible, domain_profile)
    arch = str(profile["domain_archetype"])
    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")

    aicp_grand_total_usd, contingency_usd, _, section_totals = _extract_aicp_totals(bible, profile)
    if "aicp_grand_total_usd" in explicit_override and explicit_override["aicp_grand_total_usd"] is not None:
        ov_grand = _safe_float(explicit_override["aicp_grand_total_usd"], -1.0)
        if ov_grand > 0.0:
            aicp_grand_total_usd = round(ov_grand, 2)

    jurisdiction = _resolve_jurisdiction(bible, profile, explicit_override)
    po_ledger = _build_reconciled_po_ledger(
        bible=bible,
        profile=profile,
        aicp_grand_total_usd=aicp_grand_total_usd,
        contingency_usd=contingency_usd,
        section_totals=section_totals,
        jurisdiction=jurisdiction,
        explicit_override=explicit_override,
    )

    total_po_committed_usd = round(sum(po.committed_usd for po in po_ledger), 2)
    unencumbered_contingency_usd = round(max(0.0, aicp_grand_total_usd - total_po_committed_usd), 2)
    gross_margin_pct = round(
        ((aicp_grand_total_usd - total_po_committed_usd) / max(1.0, aicp_grand_total_usd)) * 100.0,
        2,
    )

    milestones = _build_milestones(aicp_grand_total_usd, total_po_committed_usd)
    min_cash_trough_usd = round(min((m.net_cash_balance_usd for m in milestones), default=0.0), 2)
    has_disputed_over_cap = any(po.status == PoEncumbranceStatusEnum.DISPUTED_OVER_CAP for po in po_ledger)
    liquidity_positive = (
        min_cash_trough_usd >= 0.0
        and total_po_committed_usd <= aicp_grand_total_usd
        and not has_disputed_over_cap
    )

    tax_incentive = _build_tax_incentive(jurisdiction, po_ledger, explicit_override)

    scenes = list(_get(bible, "scenes", None) or [])
    if not scenes:
        scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Primary Scene",
                omni_prose_prompt=f"{title} unit shoot.",
            )
        ]

    tranches_cycle = [
        MilestoneTrancheEnum.AWARD_PRE_PROD_50,
        MilestoneTrancheEnum.AWARD_PRE_PROD_50,
        MilestoneTrancheEnum.ROUGH_CUT_25,
        MilestoneTrancheEnum.FINAL_MASTER_25,
    ]
    n_scenes = len(scenes)
    weights: List[float] = []
    for idx, sc in enumerate(scenes, start=1):
        seed_w = 1.0 + ((int(hashlib.sha256(f"{title}:{arch}:{idx}".encode("utf-8")).hexdigest()[:4], 16) % 5) - 2) * 0.06
        weights.append(max(0.75, seed_w))
    weight_sum = sum(weights) or float(n_scenes)

    scene_allocations: List[SceneFinanceAllocationSpec] = []
    rem_direct = aicp_grand_total_usd
    rem_po = total_po_committed_usd
    rem_qual = tax_incentive.qualified_spend_usd
    for idx, sc in enumerate(scenes, start=1):
        sc_idx = int(_get(sc, "scene_index", idx) or idx)
        sc_id = f"SC{sc_idx:02d}"
        frac = weights[idx - 1] / weight_sum
        if idx < n_scenes:
            alloc_direct = round(aicp_grand_total_usd * frac, 2)
            alloc_po = round(total_po_committed_usd * frac, 2)
            alloc_qual = round(tax_incentive.qualified_spend_usd * frac, 2)
            rem_direct = round(rem_direct - alloc_direct, 2)
            rem_po = round(rem_po - alloc_po, 2)
            rem_qual = round(rem_qual - alloc_qual, 2)
        else:
            alloc_direct = round(max(0.0, rem_direct), 2)
            alloc_po = round(max(0.0, rem_po), 2)
            alloc_qual = round(max(0.0, rem_qual), 2)

        tranche_tag = tranches_cycle[(idx - 1) % len(tranches_cycle)]
        gate_note = (
            f"PO encumbered ${alloc_po:,.2f} vs direct ${alloc_direct:,.2f}; "
            f"qualified rebate spend ${alloc_qual:,.2f} under {jurisdiction.value}."
        )
        sc_alloc = SceneFinanceAllocationSpec(
            scene_id=sc_id,
            allocated_direct_cost_usd=alloc_direct,
            po_encumbrance_usd=alloc_po,
            qualified_incentive_spend_usd=alloc_qual,
            tranche_tag=tranche_tag,
            finance_gate_note=gate_note,
            production_finance_token="",
        )
        sc_alloc.production_finance_token = format_production_finance_token(sc_alloc)
        scene_allocations.append(sc_alloc)

    master_token = (
        f"[FINANCE_LEDGER: arch={arch} | aicp=${aicp_grand_total_usd:,.2f} | "
        f"po=${total_po_committed_usd:,.2f} | trough=${min_cash_trough_usd:,.2f} | "
        f"rebate_net=${tax_incentive.net_effective_rebate_usd:,.2f} ({jurisdiction.value}) | "
        f"liquidity_ok={liquidity_positive}]"
    )

    return MasterProductionFinanceManifest(
        production_finance_token=master_token,
        aicp_grand_total_usd=aicp_grand_total_usd,
        total_po_committed_usd=total_po_committed_usd,
        unencumbered_contingency_usd=unencumbered_contingency_usd,
        gross_margin_pct=gross_margin_pct,
        min_cash_trough_usd=min_cash_trough_usd,
        liquidity_positive=liquidity_positive,
        milestones=milestones,
        po_ledger=po_ledger,
        tax_incentive=tax_incentive,
        scene_allocations=scene_allocations,
    )


synthesize_production_finance_manifest = compile_production_finance_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterProductionFinanceManifest] = None,
) -> MasterProductionFinanceManifest:
    if isinstance(manifest, MasterProductionFinanceManifest):
        return manifest
    if isinstance(bible, MasterProductionFinanceManifest):
        return bible
    existing = _get(bible, "master_production_finance", None) or _get(bible, "production_finance", None)
    if isinstance(existing, MasterProductionFinanceManifest) and existing.milestones:
        return existing
    return compile_production_finance_manifest(bible)


def export_production_finance_json(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductionFinanceManifest] = None,
) -> Path:
    """Exports MasterProductionFinanceManifest to production_finance_manifest.json."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "production_finance_manifest.json")
    target.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return target


def export_po_encumbrance_ledger_csv(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductionFinanceManifest] = None,
) -> Path:
    """Exports PO encumbrance ledger to po_encumbrance_ledger.csv."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "po_encumbrance_ledger.csv")

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "po_number",
        "vendor_department",
        "aicp_section_ref",
        "committed_usd",
        "payment_terms",
        "status",
        "qualifies_for_rebate",
    ])
    for po in resolved.po_ledger:
        st = po.status.value if hasattr(po.status, "value") else str(po.status)
        writer.writerow([
            po.po_number,
            po.vendor_department,
            po.aicp_section_ref,
            f"{po.committed_usd:.2f}",
            po.payment_terms,
            st,
            po.qualifies_for_rebate,
        ])

    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def export_milestone_invoice_schedule_csv(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductionFinanceManifest] = None,
) -> Path:
    """Exports 50/25/25 milestone billing & net cashflow schedule to milestone_invoice_schedule.csv."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "milestone_invoice_schedule.csv")

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "tranche",
        "share_pct",
        "invoice_amount_usd",
        "due_offset_days",
        "cumulative_inflow_usd",
        "projected_outflow_usd",
        "net_cash_balance_usd",
    ])
    for ms in resolved.milestones:
        tr = ms.tranche.value if hasattr(ms.tranche, "value") else str(ms.tranche)
        writer.writerow([
            tr,
            f"{ms.share_pct:.1f}",
            f"{ms.invoice_amount_usd:.2f}",
            ms.due_offset_days,
            f"{ms.cumulative_inflow_usd:.2f}",
            f"{ms.projected_outflow_usd:.2f}",
            f"{ms.net_cash_balance_usd:.2f}",
        ])

    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def export_cashflow_ledger_iif(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductionFinanceManifest] = None,
) -> Path:
    """Exports QuickBooks-compatible tab-separated IIF (`!TRNS` / `!SPL` / `!ENDTRNS`) ledger."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "cashflow_ledger_qbo.iif")
    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    clean_class = _clean_iif_field(title, max_len=40)

    lines: List[str] = [
        "!TRNS\tTRNSID\tTRNSTYPE\tDATE\tACCNT\tNAME\tCLASS\tAMOUNT\tDOCNUM\tMEMO",
        "!SPL\tSPLID\tTRNSTYPE\tDATE\tACCNT\tNAME\tCLASS\tAMOUNT\tDOCNUM\tMEMO",
        "!ENDTRNS",
    ]

    # Milestone Accounts Receivable invoices (balanced double-entry)
    for idx, ms in enumerate(resolved.milestones, start=1):
        tr = _clean_iif_field(ms.tranche.value if hasattr(ms.tranche, "value") else str(ms.tranche))
        due_date = datetime.date(2026, 1, 1) + datetime.timedelta(days=max(0, int(ms.due_offset_days)))
        date_str = due_date.strftime("%m/%d/%Y")
        docnum = f"INV-OMNI-{idx:02d}"
        amt = _safe_float(ms.invoice_amount_usd, 0.0)
        lines.append(
            f"TRNS\t{idx}\tINVOICE\t{date_str}\tAccounts Receivable\tAgency Client\t{clean_class}\t{amt:.2f}\t{docnum}\tMilestone {tr} ({ms.share_pct:.0f}%)"
        )
        lines.append(
            f"SPL\t{idx * 10}\tINVOICE\t{date_str}\tCommercial Production Revenue\tAgency Client\t{clean_class}\t{-amt:.2f}\t{docnum}\tMilestone {tr}"
        )
        lines.append("ENDTRNS")

    # PO Encumbrance Accounts Payable bills (balanced double-entry)
    for p_idx, po in enumerate(resolved.po_ledger, start=100):
        date_str = "01/05/2026"
        dept_clean = _clean_iif_field(po.vendor_department, max_len=40)
        po_num_clean = _clean_iif_field(po.po_number)
        sec_clean = _clean_iif_field(po.aicp_section_ref)
        terms_clean = _clean_iif_field(po.payment_terms)
        amt = _safe_float(po.committed_usd, 0.0)
        lines.append(
            f"TRNS\t{p_idx}\tBILL\t{date_str}\tAccounts Payable\t{dept_clean}\t{clean_class}\t{-amt:.2f}\t{po_num_clean}\tAICP Sec {sec_clean} ({terms_clean})"
        )
        lines.append(
            f"SPL\t{p_idx * 10}\tBILL\t{date_str}\tProduction Cost Encumbrance\t{dept_clean}\t{clean_class}\t{amt:.2f}\t{po_num_clean}\tRebate Eligible={po.qualifies_for_rebate}"
        )
        lines.append("ENDTRNS")

    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def export_tax_incentive_rebate_markdown(
    bible: MasterProductionBible,
    out_path: Union[str, Path],
    manifest: Optional[MasterProductionFinanceManifest] = None,
) -> Path:
    """Exports Cash-Flow Liquidity, PO Encumbrance & Tax-Incentive Rebate report to Markdown."""
    resolved = _resolve_manifest(bible, manifest)
    target = _resolve_out_file(out_path, "tax_incentive_rebate_report.md")
    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    ti = resolved.tax_incentive
    jur_val = ti.jurisdiction.value if hasattr(ti.jurisdiction, "value") else str(ti.jurisdiction)
    _, jur_label = _JURISDICTION_REBATE_RATES.get(ti.jurisdiction, (ti.rebate_rate_pct, jur_val))

    lines: List[str] = [
        f"# Production Cash-Flow, PO Encumbrance & Tax-Incentive Rebate Report — {title}",
        "",
        f"- **Telemetry Token**: `{resolved.production_finance_token}`",
        f"- **AICP Grand Total**: `${resolved.aicp_grand_total_usd:,.2f}`",
        f"- **Total PO Encumbered**: `${resolved.total_po_committed_usd:,.2f}`",
        f"- **Unencumbered Contingency / Reserve**: `${resolved.unencumbered_contingency_usd:,.2f}`",
        f"- **Projected Gross Margin**: `{resolved.gross_margin_pct:.2f}%`",
        f"- **Minimum Cash Trough**: `${resolved.min_cash_trough_usd:,.2f}` (`liquidity_positive={resolved.liquidity_positive}`)",
        "",
        "## Tax-Incentive Jurisdiction & Net Rebate Estimate",
        f"- **Jurisdiction**: `{jur_val}` — {jur_label}",
        f"- **Qualified Production Spend**: `${ti.qualified_spend_usd:,.2f}`",
        f"- **Headline Rebate Rate**: `{ti.rebate_rate_pct:.2f}%`",
        f"- **Estimated Gross Rebate**: `${ti.estimated_rebate_usd:,.2f}`",
        f"- **CPA Audit / Filing Fee**: `${ti.audit_cpa_fee_usd:,.2f}`",
        f"- **Net Effective Rebate**: `${ti.net_effective_rebate_usd:,.2f}`",
        "",
        "## Commercial 50/25/25 Milestone Cash-Flow Schedule",
        "| Tranche | Share % | Invoice USD | Due Offset | Cumulative Inflow | Projected Outflow | Net Cash Balance |",
        "|---|---|---|---|---|---|---|",
    ]
    for ms in resolved.milestones:
        tr = ms.tranche.value if hasattr(ms.tranche, "value") else str(ms.tranche)
        lines.append(
            f"| `{tr}` | {ms.share_pct:.0f}% | ${ms.invoice_amount_usd:,.2f} | +{ms.due_offset_days}d | "
            f"${ms.cumulative_inflow_usd:,.2f} | ${ms.projected_outflow_usd:,.2f} | ${ms.net_cash_balance_usd:,.2f} |"
        )

    lines.extend([
        "",
        "## PO Encumbrance Ledger",
        "| PO # | Vendor Department | AICP Sec | Committed USD | Payment Terms | Status | Rebate Eligible |",
        "|---|---|---|---|---|---|---|",
    ])
    for po in resolved.po_ledger:
        st = po.status.value if hasattr(po.status, "value") else str(po.status)
        lines.append(
            f"| `{po.po_number}` | {po.vendor_department} | `{po.aicp_section_ref}` | "
            f"${po.committed_usd:,.2f} | {po.payment_terms} | `{st}` | `{po.qualifies_for_rebate}` |"
        )

    lines.extend([
        "",
        "## Per-Scene Financial & Incentive Allocation",
        "| Scene | Direct Cost | PO Encumbrance | Qualified Spend | Milestone Tranche |",
        "|---|---|---|---|---|",
    ])
    for sa in resolved.scene_allocations:
        tr = sa.tranche_tag.value if hasattr(sa.tranche_tag, "value") else str(sa.tranche_tag)
        lines.append(
            f"| {sa.scene_id} | ${sa.allocated_direct_cost_usd:,.2f} | ${sa.po_encumbrance_usd:,.2f} | "
            f"${sa.qualified_incentive_spend_usd:,.2f} | `{tr}` |"
        )
    lines.append("")

    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def export_production_finance_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterProductionFinanceManifest] = None,
) -> Dict[str, Path]:
    """Exports all 5 PM-FEAT-060 production finance & tax-rebate deliverables to output_dir."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    return {
        "finance_json": export_production_finance_json(bible, out_dir / "production_finance_manifest.json", manifest=resolved),
        "po_ledger_csv": export_po_encumbrance_ledger_csv(bible, out_dir / "po_encumbrance_ledger.csv", manifest=resolved),
        "milestone_schedule_csv": export_milestone_invoice_schedule_csv(bible, out_dir / "milestone_invoice_schedule.csv", manifest=resolved),
        "cashflow_iif": export_cashflow_ledger_iif(bible, out_dir / "cashflow_ledger_qbo.iif", manifest=resolved),
        "tax_rebate_md": export_tax_incentive_rebate_markdown(bible, out_dir / "tax_incentive_rebate_report.md", manifest=resolved),
    }


__all__ = [
    "infer_tax_jurisdiction",
    "format_production_finance_token",
    "compile_production_finance_manifest",
    "synthesize_production_finance_manifest",
    "export_production_finance_json",
    "export_po_encumbrance_ledger_csv",
    "export_milestone_invoice_schedule_csv",
    "export_cashflow_ledger_iif",
    "export_tax_incentive_rebate_markdown",
    "export_production_finance_bundle",
]
