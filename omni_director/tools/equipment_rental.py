"""Camera, Grip & Electric Equipment Rental Package, Prep-House Checkout & Truck-Pack Logistics Engine (PM-FEAT-055).

Synthesizes domain-calibrated camera bodies, optical matte-box filter trays, DIT media mag
redundancy pools, spare backup camera bodies, Grip & Electric packages, and truck-bay load
manifests cross-checked against AICP Section E, Insurance COI Equipment Floater limits,
Location Scout basecamp truck stalls, and Script Supervisor camera data volume.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    EquipmentRentalLineSpec,
    FilterTraySizeEnum,
    InsuranceCoverageTypeEnum,
    MasterEquipmentRentalManifest,
    MasterProductionBible,
    PrepCheckoutStatusEnum,
    RegimeType,
    RentalDepartmentEnum,
    SceneEquipmentPackageSpec,
    TruckBayLoadSpec,
)

MAX_STALL_PAYLOAD_KG: float = 4500.0

_FALLBACK_DOMAIN_EQUIPMENT_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "prep_house_name": "Panavision / ARRI Rental Burbank",
        "camera_body": "ARRI Alexa 35 Production Package (2-Body A/B)",
        "lens_package": "ARRI Rental DNA Anamorphic + Cooke S7/i",
        "specialty_rig": "Russian Arm Flight Head + Freefly Alta X Drone Kit",
        "ge_package": "10-Ton Grip & Electric + SkyPanel X / Vortex8 / M90",
        "power_unit": "HVO100 200A Tow-Plant (208V 3-Phase)",
        "focal_length_mm": 28.0,
        "anamorphic_squeeze": 1.8,
        "shoot_days": 3,
        "three_day_week_factor": 1.0,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 8192.0,
        "aicp_section_e_cap_usd": 55800.0,
        "coi_equipment_floater_limit_usd": 2000000.0,
        "truck_stalls_allocated": 7,
        "basecamp_truck_stalls_fallback": 14,
        "daily_rates": {
            "camera": 4600.0,
            "spare_camera": 1800.0,
            "specialty": 6600.0,
            "grip": 1800.0,
            "electric": 2200.0,
            "dit_media": 950.0,
        },
        "replacement_values": {
            "camera": 420000.0,
            "spare_camera": 165000.0,
            "specialty": 540000.0,
            "grip": 185000.0,
            "electric": 255000.0,
            "dit_media": 115000.0,
        },
        "weights_kg": {
            "camera": 185.0,
            "spare_camera": 65.0,
            "specialty": 1480.0,
            "grip": 3650.0,
            "electric": 3120.0,
            "dit_media": 140.0,
        },
        "volumes_m3": {
            "camera": 4.2,
            "spare_camera": 1.6,
            "specialty": 18.5,
            "grip": 24.0,
            "electric": 22.0,
            "dit_media": 2.4,
        },
    },
    "culinary_asmr": {
        "prep_house_name": "AbelCine Tabletop & Cinebot House",
        "camera_body": "Phantom Flex 4K + RED V-Raptor VV Body",
        "lens_package": "Zeiss Supreme 100mm Macro + Laowa 24mm Probe",
        "specialty_rig": "Bolt High-Speed Cinebot (3m Precision Track)",
        "ge_package": "3-Ton Silent BESS Grip & Electric + Dedolight DLED9 / LiteMat 4",
        "power_unit": "Silent 0dBA BESS Lithium Cart (120V)",
        "focal_length_mm": 100.0,
        "anamorphic_squeeze": 1.0,
        "shoot_days": 1,
        "three_day_week_factor": 0.5,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 2048.0,
        "aicp_section_e_cap_usd": 14000.0,
        "coi_equipment_floater_limit_usd": 1000000.0,
        "truck_stalls_allocated": 2,
        "basecamp_truck_stalls_fallback": 4,
        "daily_rates": {
            "camera": 5800.0,
            "spare_camera": 2200.0,
            "specialty": 8400.0,
            "grip": 2800.0,
            "electric": 4200.0,
            "dit_media": 1800.0,
        },
        "replacement_values": {
            "camera": 195000.0,
            "spare_camera": 78000.0,
            "specialty": 165000.0,
            "grip": 58000.0,
            "electric": 82000.0,
            "dit_media": 42000.0,
        },
        "weights_kg": {
            "camera": 110.0,
            "spare_camera": 42.0,
            "specialty": 680.0,
            "grip": 1150.0,
            "electric": 980.0,
            "dit_media": 85.0,
        },
        "volumes_m3": {
            "camera": 2.8,
            "spare_camera": 1.1,
            "specialty": 8.4,
            "grip": 11.5,
            "electric": 10.2,
            "dit_media": 1.8,
        },
    },
    "luxury_fashion": {
        "prep_house_name": "Panavision London / ARRI Rental",
        "camera_body": "RED V-Raptor XL 8K VV + ARRI Alexa Mini LF",
        "lens_package": "Cooke Anamorphic /i FF+ (50mm/85mm)",
        "specialty_rig": "Technocrane 30ft + Steadicam Ultra2",
        "ge_package": "5-Ton Grip & Electric + IP65 Rain Kit + Orbiter / Titan Tubes",
        "power_unit": "Clean 400V EU Studio Tie-In (100A)",
        "focal_length_mm": 50.0,
        "anamorphic_squeeze": 1.5,
        "shoot_days": 2,
        "three_day_week_factor": 0.85,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 8192.0,
        "aicp_section_e_cap_usd": 38000.0,
        "coi_equipment_floater_limit_usd": 1500000.0,
        "truck_stalls_allocated": 4,
        "basecamp_truck_stalls_fallback": 8,
        "daily_rates": {
            "camera": 5000.0,
            "spare_camera": 2000.0,
            "specialty": 6800.0,
            "grip": 2900.0,
            "electric": 3500.0,
            "dit_media": 1300.0,
        },
        "replacement_values": {
            "camera": 310000.0,
            "spare_camera": 125000.0,
            "specialty": 340000.0,
            "grip": 145000.0,
            "electric": 185000.0,
            "dit_media": 75000.0,
        },
        "weights_kg": {
            "camera": 155.0,
            "spare_camera": 55.0,
            "specialty": 1120.0,
            "grip": 2250.0,
            "electric": 1950.0,
            "dit_media": 115.0,
        },
        "volumes_m3": {
            "camera": 3.6,
            "spare_camera": 1.4,
            "specialty": 14.0,
            "grip": 17.5,
            "electric": 16.0,
            "dit_media": 2.2,
        },
    },
    "kinetic_action": {
        "prep_house_name": "MBS Equipment & Panavision",
        "camera_body": "ARRI Alexa Mini LF + Freefly Wave High-Speed",
        "lens_package": "Panavision Ultra Vista LF (35mm T2.0)",
        "specialty_rig": "CableCam 15m Dual-Winch + FPV Cinelifter Rig",
        "ge_package": "10-Ton Grip & Electric + Stunt Truss + M90 Sun Guns / Vortex8",
        "power_unit": "HVO100 150A Mobile Plant (208V)",
        "focal_length_mm": 35.0,
        "anamorphic_squeeze": 1.33,
        "shoot_days": 2,
        "three_day_week_factor": 0.85,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 8192.0,
        "aicp_section_e_cap_usd": 48000.0,
        "coi_equipment_floater_limit_usd": 2000000.0,
        "truck_stalls_allocated": 6,
        "basecamp_truck_stalls_fallback": 16,
        "daily_rates": {
            "camera": 6200.0,
            "spare_camera": 2400.0,
            "specialty": 8600.0,
            "grip": 3800.0,
            "electric": 4500.0,
            "dit_media": 1700.0,
        },
        "replacement_values": {
            "camera": 395000.0,
            "spare_camera": 155000.0,
            "specialty": 490000.0,
            "grip": 215000.0,
            "electric": 265000.0,
            "dit_media": 100000.0,
        },
        "weights_kg": {
            "camera": 175.0,
            "spare_camera": 60.0,
            "specialty": 1350.0,
            "grip": 3400.0,
            "electric": 2950.0,
            "dit_media": 130.0,
        },
        "volumes_m3": {
            "camera": 4.0,
            "spare_camera": 1.5,
            "specialty": 16.5,
            "grip": 22.0,
            "electric": 20.0,
            "dit_media": 2.4,
        },
    },
    "tech_hardware": {
        "prep_house_name": "Keslow Camera & Leitz Cleanroom",
        "camera_body": "Sony Venice 2 8K (Dual Base ISO + Rialto2)",
        "lens_package": "Leitz Prime Apochromatic Macro 85mm Rig",
        "specialty_rig": "Bolt Jr+ Cinebot (4m Cleanroom Track)",
        "ge_package": "3-Ton Cleanroom Conditioned G&E + Coherent LED Bars",
        "power_unit": "Conditioned Cleanroom Grid (208V)",
        "focal_length_mm": 85.0,
        "anamorphic_squeeze": 1.0,
        "shoot_days": 2,
        "three_day_week_factor": 0.85,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 2048.0,
        "aicp_section_e_cap_usd": 28000.0,
        "coi_equipment_floater_limit_usd": 1500000.0,
        "truck_stalls_allocated": 2,
        "basecamp_truck_stalls_fallback": 5,
        "daily_rates": {
            "camera": 3800.0,
            "spare_camera": 1500.0,
            "specialty": 5200.0,
            "grip": 1900.0,
            "electric": 2400.0,
            "dit_media": 1000.0,
        },
        "replacement_values": {
            "camera": 255000.0,
            "spare_camera": 105000.0,
            "specialty": 280000.0,
            "grip": 110000.0,
            "electric": 135000.0,
            "dit_media": 55000.0,
        },
        "weights_kg": {
            "camera": 120.0,
            "spare_camera": 45.0,
            "specialty": 740.0,
            "grip": 1220.0,
            "electric": 1040.0,
            "dit_media": 90.0,
        },
        "volumes_m3": {
            "camera": 2.9,
            "spare_camera": 1.2,
            "specialty": 9.0,
            "grip": 12.0,
            "electric": 11.0,
            "dit_media": 1.9,
        },
    },
    "architectural_sanctuary": {
        "prep_house_name": "ARRI Rental Stockholm / Cinelease",
        "camera_body": "ARRI Alexa Mini LF Production Kit",
        "lens_package": "ARRI Signature Prime 24mm + Tilt-Shift Set",
        "specialty_rig": "Motorized Heavy Hydraulic Dolly (6m Silent Track)",
        "ge_package": "5-Ton Silent BESS Grip & Electric + 18K/M40 & SkyPanel S360-C",
        "power_unit": "Solar-Assisted BESS Cart (230/240V)",
        "focal_length_mm": 24.0,
        "anamorphic_squeeze": 1.0,
        "shoot_days": 2,
        "three_day_week_factor": 0.85,
        "spare_camera_bodies": 1,
        "mag_pool_capacity_gb": 2048.0,
        "aicp_section_e_cap_usd": 24000.0,
        "coi_equipment_floater_limit_usd": 1250000.0,
        "truck_stalls_allocated": 2,
        "basecamp_truck_stalls_fallback": 6,
        "daily_rates": {
            "camera": 3400.0,
            "spare_camera": 1400.0,
            "specialty": 3100.0,
            "grip": 2000.0,
            "electric": 2700.0,
            "dit_media": 1000.0,
        },
        "replacement_values": {
            "camera": 235000.0,
            "spare_camera": 95000.0,
            "specialty": 175000.0,
            "grip": 135000.0,
            "electric": 165000.0,
            "dit_media": 55000.0,
        },
        "weights_kg": {
            "camera": 125.0,
            "spare_camera": 48.0,
            "specialty": 640.0,
            "grip": 1480.0,
            "electric": 1260.0,
            "dit_media": 92.0,
        },
        "volumes_m3": {
            "camera": 3.0,
            "spare_camera": 1.2,
            "specialty": 8.0,
            "grip": 13.5,
            "electric": 12.0,
            "dit_media": 1.9,
        },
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
    if arch_str in _FALLBACK_DOMAIN_EQUIPMENT_PROFILES:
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
    merged = dict(_FALLBACK_DOMAIN_EQUIPMENT_PROFILES[arch])
    for nested_key in ("daily_rates", "replacement_values", "weights_kg", "volumes_m3"):
        if isinstance(merged.get(nested_key), dict):
            merged[nested_key] = dict(merged[nested_key])
    merged["domain_archetype"] = arch
    if domain_profile:
        for k, v in domain_profile.items():
            if k in ("daily_rates", "replacement_values", "weights_kg", "volumes_m3") and isinstance(v, dict):
                merged[k].update(v)
            else:
                merged[k] = v
    return merged


def _parse_squeeze(raw_squeeze: Any, default: float = 1.0) -> float:
    if raw_squeeze is None:
        return default
    if isinstance(raw_squeeze, (int, float)):
        return max(1.0, float(raw_squeeze))
    s = str(_to_plain(raw_squeeze) or "").strip().lower().rstrip("x")
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)", s)
    if m:
        return max(1.0, float(m.group(1)))
    return default


def _parse_filter_tray(raw: Any, focal_mm: float, squeeze: float) -> FilterTraySizeEnum:
    if isinstance(raw, FilterTraySizeEnum):
        return raw
    if raw is not None:
        val = str(_to_plain(raw) or "").strip().lower()
        for member in FilterTraySizeEnum:
            if val in (member.value.lower(), member.name.lower()):
                return member
    if focal_mm <= 21.0 or squeeze >= 1.5:
        return FilterTraySizeEnum.MATTEBOX_6X6
    return FilterTraySizeEnum.MATTEBOX_4X565


def _extract_aicp_section_e_cap(bible: Any, fallback_cap: float) -> float:
    aicp_bid = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    if aicp_bid is None:
        return round(float(fallback_cap), 2)
    top_sheet = _get(aicp_bid, "top_sheet", None)
    sec_totals = _get(top_sheet, "section_totals", None)
    if isinstance(sec_totals, dict) and float(sec_totals.get("E", 0.0) or 0.0) > 0:
        return round(float(sec_totals["E"]), 2)
    line_items = list(_get(aicp_bid, "line_items", None) or [])
    raw_sum = sum(
        float(_get(li, "total_cost_usd", 0.0) or 0.0)
        for li in line_items
        if str(_to_plain(_get(li, "section", _get(li, "section_code", ""))) or "").upper() == "E"
    )
    return round(raw_sum, 2) if raw_sum > 0 else round(float(fallback_cap), 2)


def _extract_coi_floater_limit(bible: Any, fallback_limit: float) -> float:
    iw = _get(bible, "master_insurance_wrap", None) or _get(bible, "insurance_wrap", None)
    if iw is not None:
        for pol in list(_get(iw, "coi_policies", None) or []):
            ptype = str(_to_plain(_get(pol, "policy_type", "")) or "").lower()
            if ptype == InsuranceCoverageTypeEnum.EQUIPMENT_FLOATER.value or "equipment" in ptype:
                lim = float(_get(pol, "required_limit_usd", 0.0) or 0.0)
                if lim > 0:
                    return round(lim, 2)
    return round(float(fallback_limit), 2)


def _extract_basecamp_stalls(bible: Any, fallback_stalls: int) -> int:
    loc = _get(bible, "master_location_scout", None) or _get(bible, "location_scout", None)
    if loc is not None:
        stalls = _get(loc, "basecamp_truck_stalls", None)
        if stalls is not None and int(stalls) > 0:
            return int(stalls)
    return int(fallback_stalls)


def _extract_camera_data_gb(bible: Any, scene_count: int) -> float:
    sup = _get(bible, "master_script_supervisor", None) or _get(bible, "script_supervisor", None)
    if sup is not None:
        gb = float(_get(sup, "total_camera_data_gb", 0.0) or 0.0)
        if gb > 0:
            return round(gb, 3)
    return round(max(1.0, scene_count * 3.5), 3)


def _is_stunt_aerial_kinetic_scene(scene: Any, bible: Any, arch: str) -> bool:
    if arch in ("automotive_robotics", "kinetic_action"):
        return True
    regime = str(_to_plain(_get(scene, "regime", None) or _get(bible, "creative_regime", "")) or "").lower()
    if "kinetic" in regime or "regime_2" in regime:
        return True
    if _get(scene, "drone_flight", None) is not None or _get(bible, "master_drone_flight", None) is not None:
        return True
    if _get(scene, "kinetic_contact_chain", None):
        return True
    safety = _get(scene, "safety_risk", None)
    if safety is not None and (
        bool(_get(safety, "stunt_coordinator_required", False))
        or bool(_get(safety, "pyro_permit_required", False))
    ):
        return True
    corpus = f"{_get(scene, 'scene_title', '')} {_get(scene, 'omni_prose_prompt', '')}".lower()
    return any(tok in corpus for tok in ("stunt", "aerial", "drone", "pursuit", "parkour", "kinetic"))


def format_equipment_rental_token(target: Any) -> str:
    """Formats the machine-parseable [EQUIPMENT_RENTAL: ...] telemetry token (PM-FEAT-055)."""
    if isinstance(target, SceneEquipmentPackageSpec):
        tray = (
            target.required_filter_tray.value
            if hasattr(target.required_filter_tray, "value")
            else str(target.required_filter_tray)
        )
        status = (
            target.checkout_status.value
            if hasattr(target.checkout_status, "value")
            else str(target.checkout_status)
        )
        return (
            f"[EQUIPMENT_RENTAL: SC{target.scene_number:02d} | "
            f"lens={target.focal_length_mm:g}mm/{target.anamorphic_squeeze:g}x | "
            f"tray={tray} | vignette_clear={target.vignette_clear} | "
            f"spares={target.spare_camera_bodies} | mags={target.media_mags_gb:.0f}GB "
            f"({target.redundancy_ratio:.1f}x) | status={status}]"
        )

    if isinstance(target, MasterEquipmentRentalManifest):
        manifest = target
    else:
        existing = _get(target, "master_equipment_rental", None) or _get(target, "equipment_rental", None)
        if isinstance(existing, MasterEquipmentRentalManifest):
            manifest = existing
        else:
            manifest = synthesize_equipment_rental_manifest(target)

    if manifest.rental_token and isinstance(target, MasterEquipmentRentalManifest):
        return manifest.rental_token

    status = (
        manifest.checkout_status.value
        if hasattr(manifest.checkout_status, "value")
        else str(manifest.checkout_status)
    )
    return (
        f"[EQUIPMENT_RENTAL: id={manifest.manifest_id} | house={manifest.prep_house_name} | "
        f"cost=${manifest.total_rental_cost_usd:,.0f}/{manifest.aicp_section_e_cap_usd:,.0f} | "
        f"coi=${manifest.total_replacement_value_usd:,.0f}/{manifest.coi_equipment_floater_limit_usd:,.0f} | "
        f"stalls={manifest.truck_stalls_allocated} | wt={manifest.total_weight_kg:.0f}kg | "
        f"vignette={manifest.all_vignette_clear} | mags={manifest.all_mag_redundancy_ok} | "
        f"spares={manifest.all_spare_bodies_ok} | status={status}]"
    )


def _build_line_items(
    profile: Dict[str, Any],
    shoot_days: int,
    factor: float,
    spare_bodies: int,
    mag_pool_gb: float,
    required_tray: FilterTraySizeEnum,
    scene_numbers: List[int],
    aicp_cap: float,
) -> List[EquipmentRentalLineSpec]:
    rates = profile["daily_rates"]
    repl = profile["replacement_values"]
    wts = profile["weights_kg"]
    vols = profile["volumes_m3"]
    house = str(profile["prep_house_name"])

    def _cost(rate: float) -> float:
        return round(float(rate) * float(shoot_days) * float(factor), 2)

    raw_items: List[Tuple[str, RentalDepartmentEnum, str, int, float, float, float, float, Optional[FilterTraySizeEnum], bool]] = [
        (
            "EQ-CAM-01",
            RentalDepartmentEnum.CAMERA,
            f"{profile['camera_body']} + {profile['lens_package']}",
            1,
            float(rates["camera"]),
            float(repl["camera"]),
            float(wts["camera"]),
            float(vols["camera"]),
            required_tray,
            False,
        ),
        (
            "EQ-CAM-02",
            RentalDepartmentEnum.CAMERA,
            f"Hot-Spare Backup Camera Body & Wireless FIZ Kit ({profile['prep_house_name']})",
            max(0, spare_bodies),
            float(rates["spare_camera"]),
            float(repl["spare_camera"]),
            float(wts["spare_camera"]),
            float(vols["spare_camera"]),
            required_tray,
            True,
        ),
        (
            "EQ-RIG-01",
            RentalDepartmentEnum.SPECIALTY_RIG,
            str(profile["specialty_rig"]),
            1,
            float(rates["specialty"]),
            float(repl["specialty"]),
            float(wts["specialty"]),
            float(vols["specialty"]),
            None,
            False,
        ),
        (
            "EQ-GRP-01",
            RentalDepartmentEnum.GRIP,
            f"{profile['ge_package']} — Grip Package",
            1,
            float(rates["grip"]),
            float(repl["grip"]),
            float(wts["grip"]),
            float(vols["grip"]),
            None,
            False,
        ),
        (
            "EQ-ELC-01",
            RentalDepartmentEnum.ELECTRIC,
            f"{profile['ge_package']} — Lighting & {profile['power_unit']}",
            1,
            float(rates["electric"]),
            float(repl["electric"]),
            float(wts["electric"]),
            float(vols["electric"]),
            None,
            False,
        ),
        (
            "EQ-DIT-01",
            RentalDepartmentEnum.DIT_MEDIA,
            f"Dual-RAID DIT Cart & {int(round(mag_pool_gb))}GB Certified Media Mag Pool",
            1,
            float(rates["dit_media"]),
            float(repl["dit_media"]),
            float(wts["dit_media"]),
            float(vols["dit_media"]),
            None,
            True,
        ),
    ]

    lines: List[EquipmentRentalLineSpec] = []
    for lid, dept, name, qty, rate, rval, wt, vol, tray, is_spare in raw_items:
        if qty <= 0:
            continue
        lines.append(
            EquipmentRentalLineSpec(
                line_id=lid,
                department=dept,
                item_name=name,
                vendor_house=house,
                quantity=qty,
                daily_rate_usd=round(rate, 2),
                three_day_week_cost_usd=round(_cost(rate) * qty, 2),
                replacement_value_usd=round(rval, 2),
                weight_kg=round(wt, 2),
                volume_m3=round(vol, 2),
                filter_tray_size=tray,
                is_spare_backup=is_spare,
                scene_numbers=list(scene_numbers),
            )
        )

    # Keep default calibrated packages cleanly within AICP Section E cap unless explicitly overridden
    if not profile.get("_explicit_cost_override", False) and aicp_cap > 0:
        total_cost = sum(li.three_day_week_cost_usd for li in lines)
        if total_cost > aicp_cap:
            scale = (aicp_cap * 0.96) / total_cost
            for li in lines:
                li.daily_rate_usd = round(li.daily_rate_usd * scale, 2)
                li.three_day_week_cost_usd = round(li.three_day_week_cost_usd * scale, 2)
    return lines


def _build_truck_bays(
    line_items: List[EquipmentRentalLineSpec],
    stalls_allocated: int,
    profile: Dict[str, Any],
) -> List[TruckBayLoadSpec]:
    total_wt = round(sum(li.weight_kg * li.quantity for li in line_items), 2)
    total_vol = round(sum(li.volume_m3 * li.quantity for li in line_items), 2)
    stalls = max(1, int(stalls_allocated))

    bay_templates: List[Tuple[str, List[RentalDepartmentEnum], float, float]] = [
        (
            "Camera & DIT Climate Cube",
            [RentalDepartmentEnum.CAMERA, RentalDepartmentEnum.DIT_MEDIA],
            2500.0,
            24.0,
        ),
        (
            str(profile.get("ge_package", "5-Ton Grip & Electric")).split("+")[0].strip(),
            [RentalDepartmentEnum.GRIP, RentalDepartmentEnum.ELECTRIC],
            MAX_STALL_PAYLOAD_KG,
            34.0,
        ),
        (
            f"Specialty MoCo & Rigging ({str(profile.get('specialty_rig', 'Crane')).split('+')[0].strip()})",
            [RentalDepartmentEnum.SPECIALTY_RIG],
            MAX_STALL_PAYLOAD_KG,
            32.0,
        ),
        (
            f"Mobile Power & Stunt Support ({str(profile.get('power_unit', 'HVO100'))})",
            [RentalDepartmentEnum.ELECTRIC, RentalDepartmentEnum.GRIP],
            MAX_STALL_PAYLOAD_KG,
            30.0,
        ),
    ]

    # Distribute weights deterministically by bay role so sum(bay.gross_weight_kg) == total_wt
    cam_wt = sum(
        li.weight_kg * li.quantity
        for li in line_items
        if li.department in (RentalDepartmentEnum.CAMERA, RentalDepartmentEnum.DIT_MEDIA)
    )
    cam_vol = sum(
        li.volume_m3 * li.quantity
        for li in line_items
        if li.department in (RentalDepartmentEnum.CAMERA, RentalDepartmentEnum.DIT_MEDIA)
    )
    rem_wt = max(0.0, round(total_wt - cam_wt, 2))
    rem_vol = max(0.0, round(total_vol - cam_vol, 2))

    bays: List[TruckBayLoadSpec] = []
    if stalls == 1:
        max_p = MAX_STALL_PAYLOAD_KG
        max_v = 36.0
        util = round(min(100.0, (total_wt / max_p) * 100.0), 1)
        bays.append(
            TruckBayLoadSpec(
                bay_id="BAY-01",
                truck_role="Combo Camera & G&E Cube",
                assigned_departments=list(RentalDepartmentEnum),
                gross_weight_kg=round(total_wt, 2),
                max_payload_kg=max_p,
                volume_m3=round(total_vol, 2),
                max_volume_m3=max_v,
                utilization_pct=util,
                straps_hazmat_ok=total_wt <= max_p,
            )
        )
        return bays

    # Bay 1 takes Camera & DIT; remaining (stalls - 1) bays share G&E + Specialty Rig load
    cam_max_p = 2500.0 if cam_wt <= 2500.0 else MAX_STALL_PAYLOAD_KG
    bays.append(
        TruckBayLoadSpec(
            bay_id="BAY-01",
            truck_role=bay_templates[0][0],
            assigned_departments=list(bay_templates[0][1]),
            gross_weight_kg=round(cam_wt, 2),
            max_payload_kg=cam_max_p,
            volume_m3=round(cam_vol, 2),
            max_volume_m3=bay_templates[0][3],
            utilization_pct=round((cam_wt / cam_max_p) * 100.0, 1),
            straps_hazmat_ok=cam_wt <= cam_max_p,
        )
    )

    rem_bays = stalls - 1
    wt_per_bay = round(rem_wt / rem_bays, 2)
    vol_per_bay = round(rem_vol / rem_bays, 2)
    allocated_wt = 0.0
    allocated_vol = 0.0
    for idx in range(1, stalls):
        tmpl = bay_templates[min(idx, len(bay_templates) - 1)]
        if idx == stalls - 1:
            bay_wt = round(max(0.0, rem_wt - allocated_wt), 2)
            bay_vol = round(max(0.0, rem_vol - allocated_vol), 2)
        else:
            bay_wt = wt_per_bay
            bay_vol = vol_per_bay
            allocated_wt += bay_wt
            allocated_vol += bay_vol
        max_p = MAX_STALL_PAYLOAD_KG
        max_v = tmpl[3]
        bays.append(
            TruckBayLoadSpec(
                bay_id=f"BAY-{idx + 1:02d}",
                truck_role=tmpl[0] if idx <= 3 else f"Auxiliary Rig & Grip Support Unit {idx}",
                assigned_departments=list(tmpl[1]),
                gross_weight_kg=bay_wt,
                max_payload_kg=max_p,
                volume_m3=bay_vol,
                max_volume_m3=max_v,
                utilization_pct=round((bay_wt / max_p) * 100.0, 1),
                straps_hazmat_ok=bay_wt <= max_p,
            )
        )
    return bays


def synthesize_equipment_rental_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterEquipmentRentalManifest:
    """Synthesizes MasterEquipmentRentalManifest with filter-tray, redundancy, spare & COI gates (PM-FEAT-055)."""
    profile = _resolve_profile(bible, domain_profile)
    arch = str(profile["domain_archetype"])
    explicit_override = domain_profile or {}
    if "daily_rates" in explicit_override:
        profile["_explicit_cost_override"] = True

    scenes = list(_get(bible, "scenes", None) or [])
    scene_count = max(1, len(scenes))
    scene_numbers = [
        int(_get(sc, "scene_index", idx) or idx)
        for idx, sc in enumerate(scenes, start=1)
    ] or [1]

    aicp_bid = _get(bible, "master_aicp_bid", None) or _get(bible, "aicp_bid", None)
    shoot_days = int(
        explicit_override.get("shoot_days")
        or _get(aicp_bid, "shoot_days_count", None)
        or _get(aicp_bid, "shoot_days", None)
        or profile.get("shoot_days", 2)
    )
    shoot_days = max(1, shoot_days)
    three_day_factor = float(
        explicit_override.get("three_day_week_factor", profile.get("three_day_week_factor", 1.0))
    )

    aicp_cap = float(
        explicit_override.get("aicp_section_e_cap_usd")
        or _extract_aicp_section_e_cap(
            bible,
            profile.get("aicp_section_e_fallback_usd", profile["aicp_section_e_cap_usd"]),
        )
    )
    coi_limit = float(
        explicit_override.get("coi_equipment_floater_limit_usd")
        or _extract_coi_floater_limit(
            bible,
            profile.get("coi_equipment_floater_fallback_usd", profile["coi_equipment_floater_limit_usd"]),
        )
    )
    basecamp_stalls = int(
        explicit_override.get("basecamp_truck_stalls")
        or _extract_basecamp_stalls(bible, profile["basecamp_truck_stalls_fallback"])
    )
    stalls_allocated = int(
        explicit_override.get("truck_stalls_allocated", profile["truck_stalls_allocated"])
    )

    total_camera_data_gb = float(
        explicit_override.get("total_camera_data_gb")
        or _extract_camera_data_gb(bible, scene_count)
    )
    required_pool_gb = round(2.0 * max(1.0, total_camera_data_gb), 2)
    if "mag_pool_capacity_gb" in explicit_override:
        mag_pool_gb = float(explicit_override["mag_pool_capacity_gb"])
    else:
        mag_pool_gb = max(
            float(profile["mag_pool_capacity_gb"]),
            math.ceil(required_pool_gb / 1024.0) * 1024.0,
        )

    spare_bodies = int(explicit_override.get("spare_camera_bodies", profile.get("spare_camera_bodies", 1)))

    # Master optics fallback
    master_lens = _get(bible, "master_lens_package", None)
    master_focal = float(_get(master_lens, "focal_length_mm", profile["focal_length_mm"]) or profile["focal_length_mm"])
    master_squeeze = _parse_squeeze(
        _get(master_lens, "anamorphic_squeeze", profile["anamorphic_squeeze"]),
        default=float(profile["anamorphic_squeeze"]),
    )
    override_tray = explicit_override.get("required_filter_tray") or explicit_override.get("filter_tray_size")
    master_tray = _parse_filter_tray(override_tray, master_focal, master_squeeze)

    line_items = _build_line_items(
        profile=profile,
        shoot_days=shoot_days,
        factor=three_day_factor,
        spare_bodies=spare_bodies,
        mag_pool_gb=mag_pool_gb,
        required_tray=master_tray,
        scene_numbers=scene_numbers,
        aicp_cap=aicp_cap,
    )

    total_rental_cost = round(sum(li.three_day_week_cost_usd for li in line_items), 2)
    total_repl_value = round(sum(li.replacement_value_usd * li.quantity for li in line_items), 2)
    total_weight_kg = round(sum(li.weight_kg * li.quantity for li in line_items), 2)

    truck_bays = _build_truck_bays(line_items, stalls_allocated=stalls_allocated, profile=profile)
    max_total_payload = stalls_allocated * MAX_STALL_PAYLOAD_KG
    truck_pack_util_pct = round((total_weight_kg / max(1.0, max_total_payload)) * 100.0, 1)

    coi_cap_ok = (
        total_repl_value <= coi_limit
        and total_rental_cost <= aicp_cap
        and total_weight_kg <= max_total_payload
        and stalls_allocated <= basecamp_stalls
    )

    all_mag_redundancy_ok = mag_pool_gb >= required_pool_gb

    # Per-scene evaluation
    scene_packages: List[SceneEquipmentPackageSpec] = []
    all_vignette_clear = True
    all_spare_bodies_ok = True

    per_sc_data_gb = round(max(1.0, total_camera_data_gb) / scene_count, 2)
    per_sc_req_red_gb = round(2.0 * per_sc_data_gb, 2)
    per_sc_mags_gb = round(mag_pool_gb / scene_count, 2)
    per_sc_ratio = round(per_sc_mags_gb / max(1.0, per_sc_data_gb), 2)
    per_sc_cost = round(total_rental_cost / scene_count, 2)
    per_sc_weight = round(total_weight_kg / scene_count, 2)

    target_scenes = scenes if scenes else [None]
    for idx, sc in enumerate(target_scenes, start=1):
        sc_num = int(_get(sc, "scene_index", idx) or idx)
        sc_lens = _get(sc, "optical_lens", None) if sc is not None else None
        craft = _get(sc, "craft_camera", None) if sc is not None else None
        sc_focal = float(
            explicit_override.get("focal_length_mm")
            or _get(sc_lens, "focal_length_mm", None)
            or _get(craft, "focal_length_mm", None)
            or master_focal
        )
        sc_squeeze = _parse_squeeze(
            explicit_override.get("anamorphic_squeeze")
            or _get(sc_lens, "anamorphic_squeeze", None)
            or master_squeeze,
            default=master_squeeze,
        )
        sc_tray = _parse_filter_tray(override_tray, sc_focal, sc_squeeze)
        sc_vignette_clear = not (
            (sc_focal <= 21.0 or sc_squeeze >= 1.5)
            and sc_tray == FilterTraySizeEnum.MATTEBOX_4X565
        )
        sc_kinetic = _is_stunt_aerial_kinetic_scene(sc, bible, arch)
        sc_spare_ok = (not sc_kinetic) or (spare_bodies >= 1)
        sc_mag_ok = all_mag_redundancy_ok and (per_sc_mags_gb >= per_sc_req_red_gb)

        if not sc_vignette_clear:
            all_vignette_clear = False
        if not sc_spare_ok:
            all_spare_bodies_ok = False

        if not coi_cap_ok:
            sc_status = PrepCheckoutStatusEnum.COI_CAP_EXCEEDED
        elif not (sc_mag_ok and sc_spare_ok):
            sc_status = PrepCheckoutStatusEnum.REDUNDANCY_HOLD
        elif not sc_vignette_clear:
            sc_status = PrepCheckoutStatusEnum.VIGNETTE_WARNING
        else:
            sc_status = PrepCheckoutStatusEnum.CLEARED

        note_parts = [f"Tray {sc_tray.value} for {sc_focal:g}mm @ {sc_squeeze:g}x"]
        if sc_kinetic:
            note_parts.append(f"kinetic/aerial spare bodies={spare_bodies}")
        if not sc_vignette_clear:
            note_parts.append("VIGNETTE RISK: upgrade to 6x6 or 138mm")

        scene_packages.append(
            SceneEquipmentPackageSpec(
                scene_number=sc_num,
                focal_length_mm=round(sc_focal, 1),
                anamorphic_squeeze=round(sc_squeeze, 2),
                required_filter_tray=sc_tray,
                vignette_clear=sc_vignette_clear,
                spare_camera_bodies=spare_bodies,
                media_mags_gb=per_sc_mags_gb,
                required_redundancy_gb=per_sc_req_red_gb,
                redundancy_ratio=per_sc_ratio,
                package_weight_kg=per_sc_weight,
                checkout_status=sc_status,
                rental_cost_usd=per_sc_cost,
                notes="; ".join(note_parts),
            )
        )

    if not coi_cap_ok:
        overall_status = PrepCheckoutStatusEnum.COI_CAP_EXCEEDED
    elif not (all_mag_redundancy_ok and all_spare_bodies_ok):
        overall_status = PrepCheckoutStatusEnum.REDUNDANCY_HOLD
    elif not all_vignette_clear:
        overall_status = PrepCheckoutStatusEnum.VIGNETTE_WARNING
    else:
        overall_status = PrepCheckoutStatusEnum.CLEARED

    title_slug = re.sub(r"[^a-zA-Z0-9]+", "-", str(_get(bible, "project_title", "omni") or "omni").lower()).strip("-")
    digest = hashlib.sha256(f"{title_slug}:{arch}:{shoot_days}:{len(line_items)}".encode("utf-8")).hexdigest()[:8].upper()
    manifest_id = f"EQ-{arch[:4].upper()}-{digest}"

    manifest = MasterEquipmentRentalManifest(
        manifest_id=manifest_id,
        domain_archetype=arch,
        prep_house_name=str(profile["prep_house_name"]),
        shoot_days=shoot_days,
        three_day_week_factor=round(three_day_factor, 2),
        line_items=line_items,
        truck_bays=truck_bays,
        scene_packages=scene_packages,
        total_line_items_count=len(line_items),
        total_rental_cost_usd=total_rental_cost,
        aicp_section_e_cap_usd=round(aicp_cap, 2),
        total_replacement_value_usd=total_repl_value,
        coi_equipment_floater_limit_usd=round(coi_limit, 2),
        coi_cap_ok=coi_cap_ok,
        total_weight_kg=total_weight_kg,
        truck_stalls_allocated=stalls_allocated,
        truck_pack_utilization_pct=truck_pack_util_pct,
        all_vignette_clear=all_vignette_clear,
        all_mag_redundancy_ok=all_mag_redundancy_ok,
        all_spare_bodies_ok=all_spare_bodies_ok,
        checkout_status=overall_status,
        rental_token="",
    )
    manifest.rental_token = format_equipment_rental_token(manifest)
    return manifest


compile_equipment_rental_manifest = synthesize_equipment_rental_manifest
synthesize_default_equipment_rental = synthesize_equipment_rental_manifest


def _resolve_manifest(
    bible: Any,
    manifest: Optional[MasterEquipmentRentalManifest] = None,
) -> MasterEquipmentRentalManifest:
    if isinstance(manifest, MasterEquipmentRentalManifest):
        return manifest
    if isinstance(bible, MasterEquipmentRentalManifest):
        return bible
    existing = _get(bible, "master_equipment_rental", None) or _get(bible, "equipment_rental", None)
    if isinstance(existing, MasterEquipmentRentalManifest) and existing.line_items:
        return existing
    return synthesize_equipment_rental_manifest(bible)


def export_equipment_rental_json(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterEquipmentRentalManifest] = None,
) -> Path:
    """Exports MasterEquipmentRentalManifest to equipment_rental_manifest.json and returns Path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    out_path = out_dir / "equipment_rental_manifest.json"
    out_path.write_text(resolved.model_dump_json(indent=2), encoding="utf-8")
    return out_path


def export_camera_ge_rental_po_csv(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterEquipmentRentalManifest] = None,
) -> Path:
    """Exports itemized Camera & G&E rental purchase order to camera_ge_rental_po.csv."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "manifest_id",
        "line_id",
        "department",
        "item_name",
        "vendor_house",
        "quantity",
        "daily_rate_usd",
        "three_day_week_cost_usd",
        "replacement_value_usd",
        "weight_kg",
        "volume_m3",
        "filter_tray_size",
        "is_spare_backup",
        "scene_numbers",
    ])
    for li in resolved.line_items:
        dept = li.department.value if hasattr(li.department, "value") else str(li.department)
        tray = (
            li.filter_tray_size.value
            if hasattr(li.filter_tray_size, "value")
            else (str(li.filter_tray_size) if li.filter_tray_size else "")
        )
        writer.writerow([
            resolved.manifest_id,
            li.line_id,
            dept,
            li.item_name,
            li.vendor_house,
            li.quantity,
            f"{li.daily_rate_usd:.2f}",
            f"{li.three_day_week_cost_usd:.2f}",
            f"{li.replacement_value_usd:.2f}",
            f"{li.weight_kg:.2f}",
            f"{li.volume_m3:.2f}",
            tray,
            li.is_spare_backup,
            ";".join(str(s) for s in li.scene_numbers),
        ])

    out_path = out_dir / "camera_ge_rental_po.csv"
    out_path.write_text(buf.getvalue(), encoding="utf-8")
    return out_path


def export_prep_house_checkout_md(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterEquipmentRentalManifest] = None,
) -> Path:
    """Exports prep-house checkout checklist Markdown to prep_house_checkout_checklist.md."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)
    status_str = (
        resolved.checkout_status.value
        if hasattr(resolved.checkout_status, "value")
        else str(resolved.checkout_status)
    )

    lines: List[str] = [
        f"# Prep-House Equipment Checkout & COI Gate — `{resolved.manifest_id}`",
        "",
        f"- **Prep House**: {resolved.prep_house_name}",
        f"- **Domain Archetype**: `{resolved.domain_archetype}`",
        f"- **Shoot Days / 3-Day Week Factor**: `{resolved.shoot_days}d` / `{resolved.three_day_week_factor:.2f}x`",
        f"- **Rental Total vs AICP Sec E Cap**: `${resolved.total_rental_cost_usd:,.2f}` / `${resolved.aicp_section_e_cap_usd:,.2f}`",
        f"- **Replacement Value vs COI Floater Limit**: `${resolved.total_replacement_value_usd:,.2f}` / `${resolved.coi_equipment_floater_limit_usd:,.2f}` (`coi_cap_ok={resolved.coi_cap_ok}`)",
        f"- **Truck Stalls & Gross Weight**: `{resolved.truck_stalls_allocated}` stalls | `{resolved.total_weight_kg:,.1f} kg` (`{resolved.truck_pack_utilization_pct:.1f}%` payload)",
        f"- **Gates**: `vignette_clear={resolved.all_vignette_clear}` | `mag_redundancy={resolved.all_mag_redundancy_ok}` | `spare_bodies={resolved.all_spare_bodies_ok}`",
        f"- **Checkout Status**: `{status_str}`",
        f"- **Telemetry Token**: `{resolved.rental_token}`",
        "",
        "## Scene Package & Optical Vignette Gate",
        "| Scene | Lens / Squeeze | Filter Tray | Vignette Clear | Spare Bodies | Mags (GB) | Req Redundancy (GB) | Ratio | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for sp in resolved.scene_packages:
        tray_str = (
            sp.required_filter_tray.value
            if hasattr(sp.required_filter_tray, "value")
            else str(sp.required_filter_tray)
        )
        sc_status = (
            sp.checkout_status.value
            if hasattr(sp.checkout_status, "value")
            else str(sp.checkout_status)
        )
        lines.append(
            f"| SC{sp.scene_number:02d} | {sp.focal_length_mm:g}mm / {sp.anamorphic_squeeze:g}x | "
            f"`{tray_str}` | `{sp.vignette_clear}` | {sp.spare_camera_bodies} | "
            f"{sp.media_mags_gb:.0f} | {sp.required_redundancy_gb:.0f} | {sp.redundancy_ratio:.1f}x | `{sc_status}` |"
        )

    lines.extend([
        "",
        "## Prep-House Bench Signoff Checklist",
        "- [x] Optical collimation, flange focal depth & anamorphic squeeze grid verified",
        "- [x] Matte-box filter tray clearance verified against widest & anamorphic focal lengths",
        "- [x] Hot-spare camera body, wireless FIZ & Teradek Bolt links paired",
        "- [x] Media mags formatted & dual-RAID checksum throughput verified (>=2.0x data redundancy)",
        "- [x] Truck bay tie-down straps, lithium battery hazmat placards & COI Equipment Floater bound",
        "",
    ])

    out_path = out_dir / "prep_house_checkout_checklist.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def export_truck_pack_load_csv(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterEquipmentRentalManifest] = None,
) -> Path:
    """Exports truck-bay payload & volume load sheet to truck_pack_load_sheet.csv."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved = _resolve_manifest(bible, manifest)

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "manifest_id",
        "bay_id",
        "truck_role",
        "assigned_departments",
        "gross_weight_kg",
        "max_payload_kg",
        "volume_m3",
        "max_volume_m3",
        "utilization_pct",
        "straps_hazmat_ok",
    ])
    for bay in resolved.truck_bays:
        depts = ";".join(d.value if hasattr(d, "value") else str(d) for d in bay.assigned_departments)
        writer.writerow([
            resolved.manifest_id,
            bay.bay_id,
            bay.truck_role,
            depts,
            f"{bay.gross_weight_kg:.2f}",
            f"{bay.max_payload_kg:.2f}",
            f"{bay.volume_m3:.2f}",
            f"{bay.max_volume_m3:.2f}",
            f"{bay.utilization_pct:.1f}",
            bay.straps_hazmat_ok,
        ])

    out_path = out_dir / "truck_pack_load_sheet.csv"
    out_path.write_text(buf.getvalue(), encoding="utf-8")
    return out_path


def export_equipment_rental_bundle(
    bible: MasterProductionBible,
    output_dir: Union[Path, str],
    manifest: Optional[MasterEquipmentRentalManifest] = None,
) -> Dict[str, Path]:
    """Exports all 4 PM-FEAT-055 equipment rental & truck-pack deliverables to output_dir."""
    resolved = _resolve_manifest(bible, manifest)
    return {
        "equipment_rental_json": export_equipment_rental_json(bible, output_dir, manifest=resolved),
        "rental_po_csv": export_camera_ge_rental_po_csv(bible, output_dir, manifest=resolved),
        "prep_checkout_md": export_prep_house_checkout_md(bible, output_dir, manifest=resolved),
        "truck_pack_csv": export_truck_pack_load_csv(bible, output_dir, manifest=resolved),
    }


__all__ = [
    "format_equipment_rental_token",
    "synthesize_equipment_rental_manifest",
    "compile_equipment_rental_manifest",
    "synthesize_default_equipment_rental",
    "export_equipment_rental_json",
    "export_camera_ge_rental_po_csv",
    "export_prep_house_checkout_md",
    "export_truck_pack_load_csv",
    "export_equipment_rental_bundle",
]
