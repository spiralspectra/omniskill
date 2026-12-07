"""Below-the-Line Crew Deal Memos, Overtime/Turnaround & Walkie/IFB Comms Engine (PM-FEAT-058).

Synthesizes per-department crew deal memos, 10h base + 1.5x/2.0x Golden Time overtime math,
meal-penalty exposure, 10h+ turnaround gates, and 7-8 channel Walkie/IFB RF plans with
CTCSS privacy codes cross-checked against MasterAicpBidSpec (Section B),
MasterInsuranceWrapManifest (union signatory parity), MasterSafetyRiskSpec (emergency radio
channel alignment), and MasterScriptSupervisorManifest (DPR call/wrap & meal cadence).
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    CommsChannelScopeEnum,
    CrewDealMemoSpec,
    CrewUnionLocalEnum,
    MasterCrewPayrollCommsManifest,
    MasterProductionBible,
    OvertimeTierEnum,
    SceneCrewCommsSpec,
    ScenePromptSpec,
    WalkieChannelAssignmentSpec,
)

MIN_CREW_TURNAROUND_HOURS: float = 10.0
BASE_SHIFT_HOURS: float = 10.0
MEAL_PENALTY_THRESHOLD_HOURS: float = 6.0

_FALLBACK_DOMAIN_CREW_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "shoot_days": 3,
        "call_hhmm": "06:30",
        "wrap_hhmm": "18:00",
        "hours_since_meal": 5.2,
        "aicp_section_b_fallback_usd": 65700.0,
        "union_mode": "union",
        "include_dga": True,
        "crew_roster": [
            ("CRW-01", "1st Assistant Director (1st AD)", "Production", "dga", 1650.0),
            ("CRW-02", "Director of Photography", "Camera", "iatse_600", 3800.0),
            ("CRW-03", "1st Assistant Camera (Focus Puller)", "Camera", "iatse_600", 1150.0),
            ("CRW-04", "2nd Assistant Camera / Loader", "Camera", "iatse_600", 780.0),
            ("CRW-05", "Digital Imaging Technician (DIT)", "Camera", "iatse_600", 1250.0),
            ("CRW-06", "Chief Lighting Technician (Gaffer)", "Electric", "iatse_728", 1150.0),
            ("CRW-07", "Best Boy Electric & Lamp Op", "Electric", "iatse_728", 920.0),
            ("CRW-08", "Key Grip", "Grip", "iatse_80", 1120.0),
            ("CRW-09", "Precision Rigging Grip / Russian Arm Tech", "Grip", "iatse_80", 1450.0),
            ("CRW-10", "Production Sound Mixer", "Sound", "iatse_695", 1200.0),
            ("CRW-11", "Heavy Lift Cinema Drone RPIC", "Aerial", "iatse_600", 2100.0),
            ("CRW-12", "Set Medic / Safety Officer", "Safety", "iatse_80", 850.0),
        ],
    },
    "culinary_asmr": {
        "shoot_days": 1,
        "call_hhmm": "07:00",
        "wrap_hhmm": "18:30",
        "hours_since_meal": 5.0,
        "aicp_section_b_fallback_usd": 32000.0,
        "union_mode": "non_union",
        "include_dga": False,
        "crew_roster": [
            ("CRW-01", "1st Assistant Director / Floor Coord", "Production", "non_union", 1450.0),
            ("CRW-02", "Director of Photography (Macro Tabletop)", "Camera", "non_union", 4200.0),
            ("CRW-03", "1st AC (Macro Probe Focus)", "Camera", "non_union", 1450.0),
            ("CRW-04", "Master Food Stylist", "Art/Food", "non_union", 3600.0),
            ("CRW-05", "Culinary Prep Chef", "Art/Food", "non_union", 1900.0),
            ("CRW-06", "Gaffer (Tabletop Fiber Optic)", "Electric", "non_union", 1800.0),
            ("CRW-07", "Key Grip & Bolt Cinebot Tech", "Grip", "non_union", 2400.0),
            ("CRW-08", "Binaural ASMR Sound Recordist", "Sound", "non_union", 2250.0),
            ("CRW-09", "DIT / ASC CDL Color Specialist", "Camera", "non_union", 1850.0),
            ("CRW-10", "Micro-Rig Cablecam Operator", "Grip", "non_union", 3200.0),
        ],
    },
    "luxury_fashion": {
        "shoot_days": 2,
        "call_hhmm": "07:30",
        "wrap_hhmm": "19:00",
        "hours_since_meal": 5.3,
        "aicp_section_b_fallback_usd": 68000.0,
        "union_mode": "union",
        "include_dga": True,
        "crew_roster": [
            ("CRW-01", "1st Assistant Director", "Production", "dga", 2100.0),
            ("CRW-02", "Director of Photography", "Camera", "iatse_600", 6200.0),
            ("CRW-03", "Steadicam Ultra2 Operator", "Camera", "iatse_600", 2800.0),
            ("CRW-04", "1st AC Focus Puller", "Camera", "iatse_600", 1600.0),
            ("CRW-05", "Haute Couture Wardrobe Stylist Lead", "Wardrobe", "iatse_706", 4200.0),
            ("CRW-06", "Key Hair & Beauty Makeup Artist", "HMU", "iatse_706", 3800.0),
            ("CRW-07", "Chief Lighting Technician (Gaffer)", "Electric", "iatse_728", 2400.0),
            ("CRW-08", "Best Boy Electric", "Electric", "iatse_728", 1250.0),
            ("CRW-09", "Key Grip / Technocrane Op", "Grip", "iatse_80", 2350.0),
            ("CRW-10", "DIT / Film Emulation Tech", "Camera", "iatse_600", 1900.0),
            ("CRW-11", "Production Sound / Playback Op", "Sound", "iatse_695", 1550.0),
        ],
    },
    "kinetic_action": {
        "shoot_days": 2,
        "call_hhmm": "06:00",
        "wrap_hhmm": "18:00",
        "hours_since_meal": 5.4,
        "aicp_section_b_fallback_usd": 60200.0,
        "union_mode": "union",
        "include_dga": True,
        "crew_roster": [
            ("CRW-01", "1st Assistant Director", "Production", "dga", 1850.0),
            ("CRW-02", "Director of Photography", "Camera", "iatse_600", 4800.0),
            ("CRW-03", "FPV Cinelifter Drone Pilot (Dual Unit)", "Aerial", "iatse_600", 3900.0),
            ("CRW-04", "Stunt Rigging & Wire Safety Lead", "Stunt/Grip", "iatse_80", 3400.0),
            ("CRW-05", "1st AC / High-Speed Optical Tech", "Camera", "iatse_600", 1800.0),
            ("CRW-06", "Gaffer (High-Speed Sun Guns)", "Electric", "iatse_728", 2100.0),
            ("CRW-07", "Best Boy Electric", "Electric", "iatse_728", 1150.0),
            ("CRW-08", "Key Grip / CableCam Rigger", "Grip", "iatse_80", 2100.0),
            ("CRW-09", "Production Sound Mixer", "Sound", "iatse_695", 1450.0),
            ("CRW-10", "DIT / Dual-RAID Offload Tech", "Camera", "iatse_600", 1450.0),
        ],
    },
    "tech_hardware": {
        "shoot_days": 2,
        "call_hhmm": "08:00",
        "wrap_hhmm": "18:30",
        "hours_since_meal": 4.8,
        "aicp_section_b_fallback_usd": 45000.0,
        "union_mode": "union",
        "include_dga": True,
        "crew_roster": [
            ("CRW-01", "1st Assistant Director (Cleanroom)", "Production", "dga", 1650.0),
            ("CRW-02", "Director of Photography (Macro Tech)", "Camera", "iatse_600", 4400.0),
            ("CRW-03", "Bolt Jr+ Cinebot MoCo Operator", "Camera/MoCo", "iatse_600", 3800.0),
            ("CRW-04", "1st AC (Microscopic DoF)", "Camera", "iatse_600", 1650.0),
            ("CRW-05", "Gaffer (Anti-Reflective LED)", "Electric", "iatse_728", 1950.0),
            ("CRW-06", "Key Grip (Cleanroom Track)", "Grip", "iatse_80", 1850.0),
            ("CRW-07", "DIT / Semiconductor Telemetry", "Camera", "iatse_600", 1750.0),
            ("CRW-08", "Production Sound Mixer (Micro ASMR)", "Sound", "iatse_695", 1500.0),
        ],
    },
    "architectural_sanctuary": {
        "shoot_days": 2,
        "call_hhmm": "07:00",
        "wrap_hhmm": "18:00",
        "hours_since_meal": 5.0,
        "aicp_section_b_fallback_usd": 38000.0,
        "union_mode": "union",
        "include_dga": False,
        "crew_roster": [
            ("CRW-01", "1st Assistant Director", "Production", "iatse_80", 1450.0),
            ("CRW-02", "Director of Photography", "Camera", "iatse_600", 4200.0),
            ("CRW-03", "1st AC (Tilt-Shift Geometry)", "Camera", "iatse_600", 1600.0),
            ("CRW-04", "Gaffer (Natural Light & BESS)", "Electric", "iatse_728", 1550.0),
            ("CRW-05", "Key Grip & Hydraulic Dolly Op", "Grip", "iatse_80", 1550.0),
            ("CRW-06", "Aerial Drone RPIC (Part 107)", "Aerial", "iatse_600", 2200.0),
            ("CRW-07", "DIT / ACES Colorist", "Camera", "iatse_600", 1600.0),
            ("CRW-08", "Production Sound / RIR Recordist", "Sound", "iatse_695", 1300.0),
        ],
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
    """Safely resolves an Enum member by exact name, exact value, or substring match."""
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


def _resolve_domain_key(bible: Any, domain_profile: Optional[Dict[str, Any]] = None) -> str:
    raw = None
    if domain_profile:
        raw = domain_profile.get("domain_archetype")
    if not raw:
        raw = _get(bible, "domain_archetype", None) or _get(bible, "commercial_domain", None)
    arch_str = str(_to_plain(raw) or "").strip().lower()
    if arch_str in _FALLBACK_DOMAIN_CREW_PROFILES:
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
    merged = dict(_FALLBACK_DOMAIN_CREW_PROFILES[arch])
    merged["crew_roster"] = list(_FALLBACK_DOMAIN_CREW_PROFILES[arch]["crew_roster"])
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


def _compute_shift_and_turnaround(call_hhmm: str, wrap_hhmm: str) -> Tuple[float, float]:
    call_min = _parse_hhmm_minutes(call_hhmm, 420)
    wrap_min = _parse_hhmm_minutes(wrap_hhmm, 1080)
    shift_min = wrap_min - call_min
    if shift_min <= 0:
        shift_min += 24 * 60
    shift_h = round(shift_min / 60.0, 2)
    turnaround_h = round(max(0.0, 24.0 - shift_h), 2)
    return shift_h, turnaround_h


def _extract_aicp_section_b_and_days(
    bible: Any,
    fallback_cap: float,
    fallback_days: int,
) -> Tuple[float, int]:
    aicp_bid = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    if aicp_bid is None:
        return round(float(fallback_cap), 2), max(1, int(fallback_days))
    days = int(_get(aicp_bid, "shoot_days_count", None) or _get(aicp_bid, "shoot_days", None) or fallback_days)
    days = max(1, days)
    top_sheet = _get(aicp_bid, "top_sheet", None)
    sec_totals = _get(top_sheet, "section_totals", None)
    if isinstance(sec_totals, dict) and float(sec_totals.get("B", 0.0) or 0.0) > 0:
        return round(float(sec_totals["B"]), 2), days
    line_items = list(_get(aicp_bid, "line_items", None) or [])
    raw_sum = sum(
        float(_get(li, "total_cost_usd", 0.0) or 0.0)
        for li in line_items
        if str(_to_plain(_get(li, "section", _get(li, "section_code", ""))) or "").upper() == "B"
    )
    return (round(raw_sum, 2) if raw_sum > 0 else round(float(fallback_cap), 2)), days


def _extract_dpr_telemetry(
    bible: Any,
    profile: Dict[str, Any],
    explicit_override: Dict[str, Any],
) -> Tuple[str, str, float, bool]:
    sup = _get(bible, "master_script_supervisor", None) or _get(bible, "script_supervisor", None)
    dpr = _get(sup, "dpr", None) if sup is not None else None
    call_hhmm = str(explicit_override.get("call_hhmm") or (_get(dpr, "call_time_hhmm", "") if dpr is not None else "") or profile["call_hhmm"])
    wrap_hhmm = str(explicit_override.get("wrap_hhmm") or (_get(dpr, "projected_wrap_hhmm", "") if dpr is not None else "") or profile["wrap_hhmm"])
    hours_since_meal = float(
        explicit_override["hours_since_meal"]
        if "hours_since_meal" in explicit_override
        else (_get(dpr, "hours_since_meal", None) if dpr is not None else None) or profile["hours_since_meal"]
    )
    meal_triggered = bool(
        explicit_override["meal_penalty_triggered"]
        if "meal_penalty_triggered" in explicit_override
        else (_get(dpr, "meal_penalty_triggered", False) if dpr is not None else False)
    )
    meal_risk = meal_triggered or (hours_since_meal > MEAL_PENALTY_THRESHOLD_HOURS)
    return call_hhmm, wrap_hhmm, round(hours_since_meal, 2), meal_risk


def _extract_insurance_union_posture(bible: Any, profile: Dict[str, Any]) -> Tuple[bool, bool, bool]:
    """Returns (has_union_crew_signatory, has_dga_signatory, has_insurance_wrap)."""
    iw = _get(bible, "master_insurance_wrap", None) or _get(bible, "insurance_wrap", None)
    if iw is not None:
        fringes = list(_get(iw, "guild_fringes", None) or [])
        if fringes:
            active_unions = {
                str(_to_plain(_get(f, "union", "")) or "").upper()
                for f in fringes
                if bool(_get(f, "signatory_active", True))
            }
            has_iatse = any("IATSE" in u for u in active_unions)
            has_dga = any("DGA" in u for u in active_unions)
            if active_unions == {"NON_UNION_COMMERCIAL"} or (not has_iatse and not has_dga):
                return False, False, True
            return True, has_dga, True
    is_union = str(profile.get("union_mode", "union")).lower() != "non_union"
    return is_union, bool(profile.get("include_dga", is_union)), False


def _extract_safety_emergency_channel(bible: Any) -> Tuple[int, str]:
    safety = _get(bible, "master_safety_risk", None) or _get(bible, "safety_risk", None)
    standby = _get(safety, "standby_emergency", None) if safety is not None else None
    raw_label = str(_get(standby, "emergency_radio_channel", "") or "").strip()
    if raw_label:
        m = re.search(r"(\d{1,2})", raw_label)
        if m:
            ch_num = max(1, min(16, int(m.group(1))))
            return ch_num, raw_label
        return 9, raw_label
    return 9, "CH-09 SAFETY"


def _resolve_union_local(
    local_hint: str,
    is_union: bool,
    has_dga: bool,
    force_local: Optional[str] = None,
) -> CrewUnionLocalEnum:
    if force_local:
        return _pick_enum(CrewUnionLocalEnum, force_local)
    if not is_union:
        return CrewUnionLocalEnum.NON_UNION
    low = local_hint.lower()
    if "dga" in low and not has_dga:
        return CrewUnionLocalEnum.IATSE_LOCAL_80
    if "dga" in low:
        return CrewUnionLocalEnum.DGA_COMMERCIAL
    if "600" in low:
        return CrewUnionLocalEnum.IATSE_LOCAL_600
    if "728" in low:
        return CrewUnionLocalEnum.IATSE_LOCAL_728
    if "80" in low:
        return CrewUnionLocalEnum.IATSE_LOCAL_80
    if "695" in low:
        return CrewUnionLocalEnum.IATSE_LOCAL_695
    if "706" in low:
        return CrewUnionLocalEnum.IATSE_LOCAL_706
    return CrewUnionLocalEnum.IATSE_LOCAL_600


def _compute_overtime(
    hourly_rate: float,
    scheduled_hours: float,
) -> Tuple[OvertimeTierEnum, float]:
    if scheduled_hours <= BASE_SHIFT_HOURS:
        return OvertimeTierEnum.STRAIGHT_8H, 0.0
    if scheduled_hours <= 12.0:
        ot_hours = scheduled_hours - BASE_SHIFT_HOURS
        ot_usd = round(ot_hours * hourly_rate * 1.5, 2)
        return OvertimeTierEnum.TIME_HALF_10H, ot_usd
    if scheduled_hours <= 14.0:
        tier1_usd = 2.0 * hourly_rate * 1.5
        double_hours = scheduled_hours - 12.0
        ot_usd = round(tier1_usd + double_hours * hourly_rate * 2.0, 2)
        return OvertimeTierEnum.DOUBLE_TIME_12H, ot_usd
    tier1_usd = 2.0 * hourly_rate * 1.5
    tier2_usd = 2.0 * hourly_rate * 2.0
    golden_hours = scheduled_hours - 14.0
    ot_usd = round(tier1_usd + tier2_usd + golden_hours * hourly_rate * 2.5, 2)
    return OvertimeTierEnum.GOLDEN_TIME_14H, ot_usd


def _build_walkie_channels(
    emergency_ch: int,
    emergency_label: str,
    arch: str,
) -> List[WalkieChannelAssignmentSpec]:
    base_channels: List[Tuple[int, str, CommsChannelScopeEnum, str, List[str], bool]] = [
        (1, "Production Main / AD Coordination", CommsChannelScopeEnum.AD_COORDINATION, "CTCSS 103.5 Hz", ["1st AD", "Line Producer", "2nd AD", "Script Supervisor"], False),
        (2, "Camera Dept & Video Village", CommsChannelScopeEnum.CAMERA_DIT, "CTCSS 110.9 Hz", ["DP", "1st AC", "2nd AC", "DIT"], False),
        (3, "Grip, Rigging & Dolly / Crane", CommsChannelScopeEnum.GRIP_RIGGING, "CTCSS 118.8 Hz", ["Key Grip", "Rigging Grips", "Dolly/Crane Op"], False),
        (4, "Electric, Lighting & DMX512", CommsChannelScopeEnum.ELECTRIC_DIMMER, "CTCSS 127.3 Hz", ["Gaffer", "Best Boy Electric", "DMX Board Op"], False),
        (5, "Art, Props, Wardrobe & HMU", CommsChannelScopeEnum.ART_HMU, "CTCSS 136.5 Hz", ["Stylist", "Key HMU", "Prop Master"], False),
        (6, "Transpo, Aerial Drone & Basecamp", CommsChannelScopeEnum.OPEN_PRODUCTION, "CTCSS 146.2 Hz", ["Transpo Captain", "Drone RPIC", "Basecamp PA"], False),
        (7, "Sound Mixer & Comtek IFB Feed", CommsChannelScopeEnum.OPEN_PRODUCTION, "CTCSS 156.7 Hz", ["Sound Mixer", "Boom Op", "Client IFB Feed"], False),
    ]

    channels: List[WalkieChannelAssignmentSpec] = []
    replaced_emergency = False
    for ch_num, lbl, scope_enum, ctcss, users, is_emg in base_channels:
        if ch_num == emergency_ch:
            channels.append(
                WalkieChannelAssignmentSpec(
                    channel_number=ch_num,
                    label=f"{emergency_label} — Medic / Fire / E-Stop Priority",
                    scope=CommsChannelScopeEnum.SAFETY_EMERGENCY,
                    ctcss_privacy_code="CSQ OPEN (Priority Override)",
                    primary_users=["1st AD", "Set Medic / EMT-P", "Unit Safety Officer", "Stunt Coordinator"],
                    emergency_override=True,
                )
            )
            replaced_emergency = True
        else:
            channels.append(
                WalkieChannelAssignmentSpec(
                    channel_number=ch_num,
                    label=f"{lbl} ({arch.replace('_', ' ').title()})",
                    scope=scope_enum,
                    ctcss_privacy_code=ctcss,
                    primary_users=users,
                    emergency_override=is_emg,
                )
            )

    if not replaced_emergency:
        channels.append(
            WalkieChannelAssignmentSpec(
                channel_number=emergency_ch,
                label=f"{emergency_label} — Medic / Fire / E-Stop Priority",
                scope=CommsChannelScopeEnum.SAFETY_EMERGENCY,
                ctcss_privacy_code="CSQ OPEN (Priority Override)",
                primary_users=["1st AD", "Set Medic / EMT-P", "Unit Safety Officer", "E-Stop Marshals"],
                emergency_override=True,
            )
        )
    channels.sort(key=lambda c: c.channel_number)
    return channels


def format_crew_comms_token(scene: Any, bible: Optional[MasterProductionBible] = None) -> str:
    """Formats the machine-parseable [CREW_COMMS: ...] telemetry token (PM-FEAT-058)."""
    if isinstance(scene, SceneCrewCommsSpec):
        turn_str = "ok" if scene.turnaround_ok else "violation"
        ot_pct = 0.0
        if bible is not None:
            manifest = _get(bible, "master_crew_payroll_comms", None)
            if isinstance(manifest, MasterCrewPayrollCommsManifest):
                ot_pct = manifest.overtime_share_pct
        ch_count = 8
        if bible is not None:
            manifest = _get(bible, "master_crew_payroll_comms", None)
            if isinstance(manifest, MasterCrewPayrollCommsManifest):
                ch_count = len(manifest.walkie_channels)
        return (
            f"[CREW_COMMS: SC{scene.scene_number:02d} | "
            f"headcount={len(scene.active_crew_ids)} | "
            f"ot={ot_pct:.1f}% | ch={ch_count} | turnaround={turn_str}]"
        )

    if isinstance(scene, MasterCrewPayrollCommsManifest):
        if scene.crew_comms_token:
            return scene.crew_comms_token
        turn_str = "ok" if scene.all_turnaround_ok else "violation"
        return (
            f"[CREW_COMMS: id={scene.manifest_id} | headcount={scene.headcount} | "
            f"payroll=${scene.total_crew_payroll_usd:,.2f}/${scene.aicp_section_b_cap_usd:,.2f} | "
            f"ot={scene.overtime_share_pct:.1f}% | ch={len(scene.walkie_channels)} | "
            f"turnaround={turn_str}]"
        )

    if isinstance(scene, MasterProductionBible):
        existing = _get(scene, "master_crew_payroll_comms", None) or _get(scene, "crew_payroll_comms_manifest", None)
        manifest = existing if isinstance(existing, MasterCrewPayrollCommsManifest) else compile_crew_payroll_comms_manifest(scene)
        return format_crew_comms_token(manifest)

    sc_spec = _get(scene, "crew_comms_spec", None) or _get(scene, "crew_payroll_comms_spec", None)
    if isinstance(sc_spec, SceneCrewCommsSpec):
        return format_crew_comms_token(sc_spec, bible=bible)

    sc_idx = int(_get(scene, "scene_index", 1) or 1)
    if bible is not None:
        existing = _get(bible, "master_crew_payroll_comms", None)
        manifest = existing if isinstance(existing, MasterCrewPayrollCommsManifest) else compile_crew_payroll_comms_manifest(bible)
        matched = next((s for s in manifest.scene_crew if s.scene_number == sc_idx), None)
        if matched is not None:
            return format_crew_comms_token(matched, bible=bible)

    return f"[CREW_COMMS: SC{sc_idx:02d} | headcount=10 | ot=10.0% | ch=8 | turnaround=ok]"


def compile_crew_payroll_comms_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterCrewPayrollCommsManifest:
    """Compiles MasterCrewPayrollCommsManifest across AICP Section B, Insurance Wrap, Safety Risk & DPR (PM-FEAT-058)."""
    explicit_override = dict(domain_profile or {})
    profile = _resolve_profile(bible, domain_profile)
    arch = str(profile["domain_archetype"])
    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")

    aicp_cap, shoot_days = _extract_aicp_section_b_and_days(
        bible,
        float(profile["aicp_section_b_fallback_usd"]),
        int(profile["shoot_days"]),
    )
    if "aicp_section_b_cap_usd" in explicit_override:
        aicp_cap = float(explicit_override["aicp_section_b_cap_usd"])
    if "shoot_days" in explicit_override:
        shoot_days = max(1, int(explicit_override["shoot_days"]))

    call_hhmm, wrap_hhmm, _, meal_penalty_risk = _extract_dpr_telemetry(bible, profile, explicit_override)
    scheduled_hours, turnaround_hours = _compute_shift_and_turnaround(call_hhmm, wrap_hhmm)
    if "scheduled_hours" in explicit_override:
        scheduled_hours = float(explicit_override["scheduled_hours"])
        turnaround_hours = round(max(0.0, 24.0 - scheduled_hours), 2)
    if "turnaround_hours" in explicit_override:
        turnaround_hours = float(explicit_override["turnaround_hours"])
    turnaround_ok = turnaround_hours >= MIN_CREW_TURNAROUND_HOURS

    is_union_ins, has_dga_ins, has_ins = _extract_insurance_union_posture(bible, profile)
    force_local = explicit_override.get("force_union_local")
    if has_ins:
        eff_union = is_union_ins
    else:
        eff_union = bool(explicit_override.get("union_mode", "union" if is_union_ins else "non_union") != "non_union")

    roster = list(profile["crew_roster"])
    raw_memos: List[CrewDealMemoSpec] = []
    for cid, role, dept, local_hint, base_rate in roster:
        ulocal = _resolve_union_local(local_hint, eff_union, has_dga_ins, force_local=force_local)
        hourly = round(base_rate / BASE_SHIFT_HOURS, 2)
        ot_tier, ot_usd = _compute_overtime(hourly, scheduled_hours)
        meal_usd = float(explicit_override.get("meal_penalty_usd", 50.0 if meal_penalty_risk else 0.0))
        day_cost = round(base_rate + ot_usd + meal_usd, 2)
        raw_memos.append(
            CrewDealMemoSpec(
                crew_id=cid,
                role_title=role,
                department=dept,
                union_local=ulocal,
                base_10h_rate_usd=round(base_rate, 2),
                hourly_rate_usd=hourly,
                scheduled_hours=round(scheduled_hours, 2),
                overtime_tier=ot_tier,
                overtime_usd=ot_usd,
                meal_penalty_usd=round(meal_usd, 2),
                turnaround_hours=round(turnaround_hours, 2),
                turnaround_ok=turnaround_ok,
                total_day_cost_usd=day_cost,
            )
        )

    # Calibrate default day rates cleanly within AICP Section B cap across shoot_days
    raw_total_payroll = round(sum(m.total_day_cost_usd for m in raw_memos) * shoot_days, 2)
    if "crew_roster" not in explicit_override and aicp_cap > 0.0 and raw_total_payroll > aicp_cap:
        scale = (aicp_cap * 0.94) / raw_total_payroll
        calibrated: List[CrewDealMemoSpec] = []
        for m in raw_memos:
            new_base = round(m.base_10h_rate_usd * scale, 2)
            new_hourly = round(new_base / BASE_SHIFT_HOURS, 2)
            ot_tier, new_ot = _compute_overtime(new_hourly, m.scheduled_hours)
            new_day_cost = round(new_base + new_ot + m.meal_penalty_usd, 2)
            calibrated.append(
                CrewDealMemoSpec(
                    crew_id=m.crew_id,
                    role_title=m.role_title,
                    department=m.department,
                    union_local=m.union_local,
                    base_10h_rate_usd=new_base,
                    hourly_rate_usd=new_hourly,
                    scheduled_hours=m.scheduled_hours,
                    overtime_tier=ot_tier,
                    overtime_usd=new_ot,
                    meal_penalty_usd=m.meal_penalty_usd,
                    turnaround_hours=m.turnaround_hours,
                    turnaround_ok=m.turnaround_ok,
                    total_day_cost_usd=new_day_cost,
                )
            )
        deal_memos = calibrated
    else:
        deal_memos = raw_memos

    one_day_cost = round(sum(m.total_day_cost_usd for m in deal_memos), 2)
    total_payroll_usd = round(one_day_cost * shoot_days, 2)
    total_ot_usd = round(sum(m.overtime_usd for m in deal_memos) * shoot_days, 2)
    overtime_share_pct = round((total_ot_usd / max(1.0, total_payroll_usd)) * 100.0, 2)

    # Check union signatory parity against MasterInsuranceWrapManifest
    if has_ins:
        has_non_union_memo = any(
            "non" in str(_to_plain(m.union_local) or "").lower() for m in deal_memos
        )
        has_union_memo = any(
            "non" not in str(_to_plain(m.union_local) or "").lower() for m in deal_memos
        )
        union_signatory_parity_ok = (has_union_memo and not has_non_union_memo) if is_union_ins else (has_non_union_memo and not has_union_memo)
    else:
        union_signatory_parity_ok = True

    safety_emg_ch, safety_emg_label = _extract_safety_emergency_channel(bible)
    walkie_emg_ch = int(explicit_override.get("emergency_channel_number", safety_emg_ch))
    walkie_channels = _build_walkie_channels(walkie_emg_ch, safety_emg_label, arch)
    emergency_channel_aligned = any(
        c.emergency_override and c.channel_number == safety_emg_ch
        for c in walkie_channels
    )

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

    all_crew_ids = [m.crew_id for m in deal_memos]
    scene_crew: List[SceneCrewCommsSpec] = []
    for idx, sc in enumerate(scenes, start=1):
        sc_num = int(_get(sc, "scene_index", idx) or idx)
        scene_crew.append(
            SceneCrewCommsSpec(
                scene_number=sc_num,
                active_crew_ids=list(all_crew_ids),
                call_hhmm=call_hhmm,
                wrap_hhmm=wrap_hhmm,
                projected_shoot_hours=round(scheduled_hours, 2),
                crew_day_cost_usd=one_day_cost,
                meal_penalty_risk=meal_penalty_risk,
                turnaround_ok=turnaround_ok,
            )
        )

    all_turnaround_ok = all(m.turnaround_ok for m in deal_memos) and all(sc.turnaround_ok for sc in scene_crew)

    slug = re.sub(r"[^a-zA-Z0-9]+", "-", title.lower()).strip("-")
    digest = hashlib.sha256(f"{slug}:{arch}:{len(deal_memos)}:{total_payroll_usd}".encode("utf-8")).hexdigest()[:8].upper()
    manifest_id = f"CRW-{arch[:4].upper()}-{digest}"

    turn_str = "ok" if all_turnaround_ok else "violation"
    master_token = (
        f"[CREW_COMMS: id={manifest_id} | headcount={len(deal_memos)} | "
        f"payroll=${total_payroll_usd:,.2f}/${aicp_cap:,.2f} | "
        f"ot={overtime_share_pct:.1f}% | ch={len(walkie_channels)} | "
        f"union_parity={union_signatory_parity_ok} | emg_ch={safety_emg_ch} | turnaround={turn_str}]"
    )

    return MasterCrewPayrollCommsManifest(
        manifest_id=manifest_id,
        project_title=title,
        domain_archetype=arch,
        headcount=len(deal_memos),
        union_signatory_parity_ok=union_signatory_parity_ok,
        total_crew_payroll_usd=total_payroll_usd,
        overtime_share_pct=overtime_share_pct,
        aicp_section_b_cap_usd=round(aicp_cap, 2),
        all_turnaround_ok=all_turnaround_ok,
        emergency_channel_aligned=emergency_channel_aligned,
        walkie_channels=walkie_channels,
        deal_memos=deal_memos,
        scene_crew=scene_crew,
        crew_comms_token=master_token,
    )


synthesize_crew_payroll_comms_manifest = compile_crew_payroll_comms_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterCrewPayrollCommsManifest] = None,
) -> MasterCrewPayrollCommsManifest:
    if isinstance(manifest, MasterCrewPayrollCommsManifest):
        return manifest
    if isinstance(bible, MasterCrewPayrollCommsManifest):
        return bible
    existing = _get(bible, "master_crew_payroll_comms", None) or _get(bible, "crew_payroll_comms_manifest", None)
    if isinstance(existing, MasterCrewPayrollCommsManifest) and existing.deal_memos:
        return existing
    return compile_crew_payroll_comms_manifest(bible)


def export_crew_payroll_comms_json(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterCrewPayrollCommsManifest] = None,
) -> Path:
    """Exports MasterCrewPayrollCommsManifest to crew_payroll_comms_manifest.json."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    out_path = out_dir / "crew_payroll_comms_manifest.json"
    out_path.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return out_path


def export_crew_deal_memos_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterCrewPayrollCommsManifest] = None,
) -> Path:
    """Exports crew deal memos & overtime table to crew_deal_memos_overtime.csv."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "manifest_id",
        "crew_id",
        "role_title",
        "department",
        "union_local",
        "base_10h_rate_usd",
        "hourly_rate_usd",
        "scheduled_hours",
        "overtime_tier",
        "overtime_usd",
        "meal_penalty_usd",
        "turnaround_hours",
        "turnaround_ok",
        "total_day_cost_usd",
    ])
    for m in resolved.deal_memos:
        ul = m.union_local.value if hasattr(m.union_local, "value") else str(m.union_local)
        ot = m.overtime_tier.value if hasattr(m.overtime_tier, "value") else str(m.overtime_tier)
        writer.writerow([
            resolved.manifest_id,
            m.crew_id,
            m.role_title,
            m.department,
            ul,
            f"{m.base_10h_rate_usd:.2f}",
            f"{m.hourly_rate_usd:.2f}",
            f"{m.scheduled_hours:.2f}",
            ot,
            f"{m.overtime_usd:.2f}",
            f"{m.meal_penalty_usd:.2f}",
            f"{m.turnaround_hours:.2f}",
            m.turnaround_ok,
            f"{m.total_day_cost_usd:.2f}",
        ])

    out_path = out_dir / "crew_deal_memos_overtime.csv"
    out_path.write_text(buf.getvalue(), encoding="utf-8")
    return out_path


def export_walkie_ifb_channel_plan_csv(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterCrewPayrollCommsManifest] = None,
) -> Path:
    """Exports Walkie & IFB radio channel frequency/CTCSS plan to walkie_ifb_channel_plan.csv."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "manifest_id",
        "channel_number",
        "label",
        "scope",
        "ctcss_privacy_code",
        "primary_users",
        "emergency_override",
    ])
    for ch in resolved.walkie_channels:
        sc = ch.scope.value if hasattr(ch.scope, "value") else str(ch.scope)
        writer.writerow([
            resolved.manifest_id,
            ch.channel_number,
            ch.label,
            sc,
            ch.ctcss_privacy_code,
            "; ".join(ch.primary_users),
            ch.emergency_override,
        ])

    out_path = out_dir / "walkie_ifb_channel_plan.csv"
    out_path.write_text(buf.getvalue(), encoding="utf-8")
    return out_path


def export_crew_wrap_payroll_summary_md(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterCrewPayrollCommsManifest] = None,
) -> Path:
    """Exports wrap payroll, overtime & walkie comms summary Markdown to crew_wrap_payroll_summary.md."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    lines: List[str] = [
        f"# Crew Payroll, Overtime & Walkie/IFB Comms Summary — `{resolved.manifest_id}`",
        "",
        f"- **Project**: {resolved.project_title}",
        f"- **Domain Archetype**: `{resolved.domain_archetype}`",
        f"- **Headcount**: `{resolved.headcount}` BTL crew",
        f"- **Total Crew Payroll vs AICP Section B Cap**: `${resolved.total_crew_payroll_usd:,.2f}` / `${resolved.aicp_section_b_cap_usd:,.2f}`",
        f"- **Overtime Share**: `{resolved.overtime_share_pct:.1f}%`",
        f"- **Union Signatory Parity**: `{resolved.union_signatory_parity_ok}` | **Turnaround >= 10h**: `{resolved.all_turnaround_ok}` | **Emergency Channel Aligned**: `{resolved.emergency_channel_aligned}`",
        f"- **Telemetry Token**: `{resolved.crew_comms_token}`",
        "",
        "## Crew Deal Memos & Overtime Breakdown",
        "| Crew ID | Role | Dept | Local | Base 10h | Hours | OT Tier | OT ($) | Meal ($) | Turnaround | Day Total |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for m in resolved.deal_memos:
        ul = m.union_local.value if hasattr(m.union_local, "value") else str(m.union_local)
        ot = m.overtime_tier.value if hasattr(m.overtime_tier, "value") else str(m.overtime_tier)
        lines.append(
            f"| `{m.crew_id}` | {m.role_title} | {m.department} | `{ul}` | "
            f"${m.base_10h_rate_usd:,.2f} | {m.scheduled_hours:.1f}h | `{ot}` | "
            f"${m.overtime_usd:,.2f} | ${m.meal_penalty_usd:,.2f} | {m.turnaround_hours:.1f}h (`{m.turnaround_ok}`) | "
            f"${m.total_day_cost_usd:,.2f} |"
        )

    lines.extend([
        "",
        "## Walkie & IFB Channel Assignment Plan",
        "| Channel | Label | Scope | CTCSS Code | Primary Users | Emergency Override |",
        "|---|---|---|---|---|---|",
    ])
    for ch in resolved.walkie_channels:
        sc = ch.scope.value if hasattr(ch.scope, "value") else str(ch.scope)
        lines.append(
            f"| CH-{ch.channel_number:02d} | {ch.label} | `{sc}` | `{ch.ctcss_privacy_code}` | "
            f"{', '.join(ch.primary_users)} | `{ch.emergency_override}` |"
        )
    lines.append("")

    out_path = out_dir / "crew_wrap_payroll_summary.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def export_crew_payroll_comms_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterCrewPayrollCommsManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-058 crew payroll & walkie comms deliverables to output_dir."""
    resolved = _resolve_manifest(bible, manifest)
    return {
        "crew_json": export_crew_payroll_comms_json(bible, output_dir, manifest=resolved),
        "deal_memos_csv": export_crew_deal_memos_csv(bible, output_dir, manifest=resolved),
        "walkie_plan_csv": export_walkie_ifb_channel_plan_csv(bible, output_dir, manifest=resolved),
        "crew_summary_md": export_crew_wrap_payroll_summary_md(bible, output_dir, manifest=resolved),
    }


__all__ = [
    "format_crew_comms_token",
    "compile_crew_payroll_comms_manifest",
    "synthesize_crew_payroll_comms_manifest",
    "export_crew_payroll_comms_json",
    "export_crew_deal_memos_csv",
    "export_walkie_ifb_channel_plan_csv",
    "export_crew_wrap_payroll_summary_md",
    "export_crew_payroll_comms_bundle",
]
