"""Modular v2.28.0 Dark-Room Cinema HUD Components (PM-FEAT-055 & PM-FEAT-056).

Provides Python 3.11+ builders for:
1. PM-FEAT-055: Camera, Grip & Electric (G&E) Equipment Rental, Prep Checkout & Truck-Pack HUD (#modal-equipment-rental, [<] hotkey)
2. PM-FEAT-056: Casting Roster, HMU Continuity & SAG-AFTRA Residual Ledger HUD (#modal-casting-hmu, [>] hotkey)
"""

from __future__ import annotations

import hashlib
import json
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> tags."""
    return re.sub(r"</(script)", r"<\/\1", json.dumps(payload), flags=re.IGNORECASE)


def _to_plain(obj: Any) -> Any:
    """Converts Pydantic models, enums, or nested objects into JSON-safe Python structures."""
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


def _get_field(obj: Any, key: str, default: Any = None) -> Any:
    """Safely extracts a field from a dict or object attribute."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _sha256_hex(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()


def _normalize_scene_list(bible: Any, scenes_payload: Any = None) -> List[Dict[str, Any]]:
    raw = scenes_payload if scenes_payload is not None else _get_field(bible, "scenes", [])
    plain = _to_plain(raw) or []
    if isinstance(plain, list) and plain:
        return [sc if isinstance(sc, dict) else {"scene_index": i + 1} for i, sc in enumerate(plain)]
    return [
        {"scene_index": 1, "scene_title": "Opening Hook Plate", "duration_seconds": 6.0},
        {"scene_index": 2, "scene_title": "Core Product Demonstration", "duration_seconds": 8.0},
        {"scene_index": 3, "scene_title": "Hero Closing End-Card", "duration_seconds": 6.0},
    ]


def _dept_label(dept_val: str) -> str:
    mapping = {
        "camera": "Camera",
        "grip": "Grip",
        "electric": "Electric",
        "specialty_rig": "Specialty Rig",
        "dit_media": "DIT & Media",
    }
    key = str(dept_val or "camera").strip().lower()
    return mapping.get(key, key.replace("_", " ").title())


def _filter_tray_label(tray_val: str) -> str:
    mapping = {
        "mattebox_4x565": '4×5.65" Mattebox',
        "mattebox_6x6": '6×6" Mattebox',
        "round_138mm": "138mm Round",
    }
    key = str(tray_val or "mattebox_4x565").strip().lower()
    return mapping.get(key, key.replace("_", " ").upper())


def _checkout_status_badge(status_val: str) -> tuple[str, str]:
    key = str(status_val or "cleared").strip().lower()
    if key == "cleared":
        return ("CLEARED", "v228-badge-pass")
    if key == "vignette_warning":
        return ("VIGNETTE WARNING", "v228-badge-warn")
    if key == "redundancy_hold":
        return ("REDUNDANCY HOLD", "v228-badge-fail")
    if key == "coi_cap_exceeded":
        return ("COI CAP EXCEEDED", "v228-badge-fail")
    return (key.upper().replace("_", " "), "v228-badge-info")


def _hmu_state_label(state_val: str) -> str:
    mapping = {
        "clean_base": "Clean Base",
        "beauty_shade_lock": "Beauty Shade Lock",
        "sweat_weathered": "Sweat / Weathered",
        "prosthetic_sfx": "Prosthetic SFX",
        "cleanroom_esd_zero": "Cleanroom ESD-Zero",
    }
    key = str(state_val or "clean_base").strip().lower()
    return mapping.get(key, key.replace("_", " ").title())


def _residual_status_badge(status_val: str) -> tuple[str, str]:
    key = str(status_val or "session_cleared").strip().lower()
    if key == "session_cleared":
        return ("SESSION CLEARED", "v228-badge-pass")
    if key == "holding_fee_active":
        return ("13-WK HOLDING ACTIVE", "v228-badge-info")
    if key == "dco_edit_surcharge":
        return ("DCO EDIT SURCHARGE", "v228-badge-warn")
    if key == "consent_gate_blocked":
        return ("CONSENT GATE BLOCKED", "v228-badge-fail")
    return (key.upper().replace("_", " "), "v228-badge-info")


def _hhmm_to_minutes(hhmm: str, default_min: int = 420) -> int:
    m = re.match(r"^\s*(\d{1,2}):(\d{2})\s*$", str(hhmm or ""))
    if not m:
        return default_min
    hh = max(0, min(23, int(m.group(1))))
    mm = max(0, min(59, int(m.group(2))))
    return hh * 60 + mm


def _extract_focal_length_mm(sc: Dict[str, Any], idx: int) -> float:
    pkg = _to_plain(
        sc.get("equipment_package_spec")
        or sc.get("equipment_rental_spec")
        or sc.get("equipment_package")
    ) or {}
    if pkg.get("focal_length_mm"):
        return float(pkg["focal_length_mm"])
    craft = _to_plain(sc.get("craft_camera")) or {}
    lens_str = str(craft.get("lens") or craft.get("focal_length") or "")
    m = re.search(r"(\d+(?:\.\d+)?)\s*mm", lens_str, flags=re.IGNORECASE)
    if m:
        return float(m.group(1))
    defaults = [24.0, 35.0, 50.0, 85.0]
    return defaults[idx % len(defaults)]


def synthesize_v228_equipment_rental_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_rental: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-055 MasterEquipmentRentalManifest state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_archetype = str(_get_field(bible, "domain_archetype", "general") or "general")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    scenes = _normalize_scene_list(bible, scenes_payload)
    scene_nums = [int(sc.get("scene_index", i + 1) or (i + 1)) for i, sc in enumerate(scenes)]

    raw_existing = (
        existing_rental
        if existing_rental is not None
        else (
            _get_field(bible, "master_equipment_rental", None)
            or _get_field(bible, "equipment_rental", None)
            or _get_field(bible, "equipment_rental_manifest", None)
        )
    )
    plain = _to_plain(raw_existing)

    default_line_items: List[Dict[str, Any]] = [
        {
            "line_id": "EQ-CAM-01",
            "department": "camera",
            "item_name": "ARRI ALEXA 35 Production Package (A-Cam + Primes)",
            "vendor_house": "Panavision / MBS Equipment",
            "quantity": 1,
            "daily_rate_usd": 2450.0,
            "three_day_week_cost_usd": 7350.0,
            "replacement_value_usd": 148000.0,
            "weight_kg": 46.5,
            "volume_m3": 0.48,
            "filter_tray_size": "mattebox_6x6",
            "is_spare_backup": False,
            "scene_numbers": list(scene_nums),
        },
        {
            "line_id": "EQ-CAM-02",
            "department": "camera",
            "item_name": "ARRI ALEXA 35 Spare Body & Hot-Swap Cage",
            "vendor_house": "Panavision / MBS Equipment",
            "quantity": 1,
            "daily_rate_usd": 1250.0,
            "three_day_week_cost_usd": 3750.0,
            "replacement_value_usd": 82000.0,
            "weight_kg": 14.0,
            "volume_m3": 0.16,
            "filter_tray_size": "mattebox_4x565",
            "is_spare_backup": True,
            "scene_numbers": list(scene_nums),
        },
        {
            "line_id": "EQ-GRIP-01",
            "department": "grip",
            "item_name": "5-Ton Grip Package + Chapman PeeWee IV Dolly & Track",
            "vendor_house": "MBS Equipment Co.",
            "quantity": 1,
            "daily_rate_usd": 1650.0,
            "three_day_week_cost_usd": 4950.0,
            "replacement_value_usd": 64000.0,
            "weight_kg": 860.0,
            "volume_m3": 8.4,
            "filter_tray_size": None,
            "is_spare_backup": False,
            "scene_numbers": list(scene_nums),
        },
        {
            "line_id": "EQ-ELEC-01",
            "department": "electric",
            "item_name": "ARRI SkyPanel X21 / Orbiter LED + 400A Distro Cart",
            "vendor_house": "MBS Equipment Co.",
            "quantity": 2,
            "daily_rate_usd": 1400.0,
            "three_day_week_cost_usd": 4200.0,
            "replacement_value_usd": 78000.0,
            "weight_kg": 540.0,
            "volume_m3": 5.8,
            "filter_tray_size": None,
            "is_spare_backup": False,
            "scene_numbers": list(scene_nums),
        },
        {
            "line_id": "EQ-RIG-01",
            "department": "specialty_rig",
            "item_name": "Technocrane 22ft / MoCo Stabilized Remote Head",
            "vendor_house": "Panavision Remote Systems",
            "quantity": 1,
            "daily_rate_usd": 2100.0,
            "three_day_week_cost_usd": 6300.0,
            "replacement_value_usd": 92000.0,
            "weight_kg": 385.0,
            "volume_m3": 4.2,
            "filter_tray_size": "mattebox_6x6",
            "is_spare_backup": False,
            "scene_numbers": scene_nums[: max(1, len(scene_nums) - 1)],
        },
        {
            "line_id": "EQ-DIT-01",
            "department": "dit_media",
            "item_name": "Codex Compact Drive 2TB Mag Vault (2.0x Redundancy) + DIT Cart",
            "vendor_house": "Panavision Digital Imaging",
            "quantity": 4,
            "daily_rate_usd": 850.0,
            "three_day_week_cost_usd": 2550.0,
            "replacement_value_usd": 28000.0,
            "weight_kg": 88.0,
            "volume_m3": 0.95,
            "filter_tray_size": None,
            "is_spare_backup": True,
            "scene_numbers": list(scene_nums),
        },
    ]

    default_truck_bays: List[Dict[str, Any]] = [
        {
            "bay_id": "BAY-CAM-01",
            "truck_role": "Camera & DIT Sprinter",
            "assigned_departments": ["camera", "dit_media"],
            "gross_weight_kg": 148.5,
            "max_payload_kg": 900.0,
            "volume_m3": 1.59,
            "max_volume_m3": 6.5,
            "utilization_pct": 24.5,
            "straps_hazmat_ok": True,
        },
        {
            "bay_id": "BAY-GE-02",
            "truck_role": "Grip & Electric 5-Ton",
            "assigned_departments": ["grip", "electric", "specialty_rig"],
            "gross_weight_kg": 1785.0,
            "max_payload_kg": 2500.0,
            "volume_m3": 18.4,
            "max_volume_m3": 28.0,
            "utilization_pct": 71.4,
            "straps_hazmat_ok": True,
        },
    ]

    default_scene_packages: List[Dict[str, Any]] = []
    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        sc_pkg = _to_plain(
            sc.get("equipment_package_spec")
            or sc.get("equipment_rental_spec")
            or sc.get("equipment_package")
        ) or {}
        focal_mm = round(_extract_focal_length_mm(sc, idx), 1)
        tray = str(sc_pkg.get("required_filter_tray") or ("mattebox_6x6" if focal_mm <= 24.0 else "mattebox_4x565"))
        vignette_clear = bool(sc_pkg.get("vignette_clear", True))
        spare_bodies = int(sc_pkg.get("spare_camera_bodies", 1) if sc_pkg.get("spare_camera_bodies") is not None else 1)
        mags_gb = float(sc_pkg.get("media_mags_gb", 2048.0) or 2048.0)
        req_red_gb = float(sc_pkg.get("required_redundancy_gb", 1024.0) or 1024.0)
        red_ratio = round(float(sc_pkg.get("redundancy_ratio", mags_gb / max(1.0, req_red_gb))), 2)
        pkg_weight = round(float(sc_pkg.get("package_weight_kg", 54.0 + (idx % 3) * 18.5)), 1)
        checkout_st = str(sc_pkg.get("checkout_status") or "cleared").lower()
        rental_cost = round(float(sc_pkg.get("rental_cost_usd", 4850.0)), 2)
        notes = str(sc_pkg.get("notes") or f"{focal_mm:.0f}mm optical gate verified · {_filter_tray_label(tray)}")
        default_scene_packages.append(
            {
                "scene_number": s_idx,
                "scene_title": s_title,
                "focal_length_mm": focal_mm,
                "anamorphic_squeeze": float(sc_pkg.get("anamorphic_squeeze", 1.0) or 1.0),
                "required_filter_tray": tray,
                "vignette_clear": vignette_clear,
                "spare_camera_bodies": spare_bodies,
                "media_mags_gb": mags_gb,
                "required_redundancy_gb": req_red_gb,
                "redundancy_ratio": red_ratio,
                "package_weight_kg": pkg_weight,
                "checkout_status": checkout_st,
                "rental_cost_usd": rental_cost,
                "notes": notes,
            }
        )

    scene_title_map = {
        int(sc.get("scene_index", i + 1) or (i + 1)): str(sc.get("scene_title") or f"Scene {i + 1}")
        for i, sc in enumerate(scenes)
    }

    if isinstance(plain, dict) and (
        plain.get("line_items")
        or plain.get("truck_bays")
        or plain.get("scene_packages")
        or plain.get("manifest_id")
    ):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_archetype)
        result.setdefault("project_slug", project_slug)
        result.setdefault("manifest_version", "2.28.0")
        result.setdefault("manifest_id", f"EQP-{project_slug.upper()[:10]}")
        result.setdefault("prep_house_name", "Panavision / MBS Equipment")
        result.setdefault("shoot_days", 3)
        result.setdefault("three_day_week_factor", 1.0)

        line_items = [dict(li) for li in (result.get("line_items") or default_line_items) if isinstance(li, dict)]
        for li in line_items:
            li["department"] = str(li.get("department") or "camera").lower()
            li.setdefault("vendor_house", result["prep_house_name"])
            li.setdefault("quantity", 1)
            li.setdefault("daily_rate_usd", 0.0)
            li.setdefault("three_day_week_cost_usd", round(float(li["daily_rate_usd"]) * 3.0, 2))
            li.setdefault("replacement_value_usd", 0.0)
            li.setdefault("weight_kg", 0.0)
            li.setdefault("volume_m3", 0.0)
            li.setdefault("is_spare_backup", False)
            li.setdefault("scene_numbers", list(scene_nums))
        result["line_items"] = line_items

        truck_bays = [dict(tb) for tb in (result.get("truck_bays") or default_truck_bays) if isinstance(tb, dict)]
        for tb in truck_bays:
            tb["assigned_departments"] = [str(d).lower() for d in (tb.get("assigned_departments") or ["camera"])]
            max_p = max(1.0, float(tb.get("max_payload_kg") or 2500.0))
            max_v = max(1.0, float(tb.get("max_volume_m3") or 28.0))
            w_pct = (float(tb.get("gross_weight_kg") or 0.0) / max_p) * 100.0
            v_pct = (float(tb.get("volume_m3") or 0.0) / max_v) * 100.0
            tb.setdefault("utilization_pct", round(max(w_pct, v_pct), 1))
            tb.setdefault("straps_hazmat_ok", True)
        result["truck_bays"] = truck_bays

        scene_packages = [dict(sp) for sp in (result.get("scene_packages") or default_scene_packages) if isinstance(sp, dict)]
        for idx, sp in enumerate(scene_packages):
            s_num = int(sp.get("scene_number", idx + 1) or (idx + 1))
            sp["scene_number"] = s_num
            sp.setdefault("scene_title", scene_title_map.get(s_num, f"Scene {s_num}"))
            sp.setdefault("focal_length_mm", 35.0)
            sp.setdefault("required_filter_tray", "mattebox_4x565")
            sp.setdefault("vignette_clear", True)
            sp.setdefault("spare_camera_bodies", 1)
            sp.setdefault("media_mags_gb", 2048.0)
            sp.setdefault("required_redundancy_gb", 1024.0)
            sp.setdefault("redundancy_ratio", round(float(sp["media_mags_gb"]) / max(1.0, float(sp["required_redundancy_gb"])), 2))
            sp.setdefault("package_weight_kg", 50.0)
            sp.setdefault("checkout_status", "cleared")
            sp.setdefault("rental_cost_usd", 0.0)
            sp.setdefault("notes", "")
        result["scene_packages"] = scene_packages

        result["total_line_items_count"] = int(result.get("total_line_items_count") or len(line_items))
        total_rental = float(
            result.get("total_rental_cost_usd")
            or sum(float(li.get("three_day_week_cost_usd") or 0.0) for li in line_items)
        )
        result["total_rental_cost_usd"] = round(total_rental, 2)
        result.setdefault("aicp_section_e_cap_usd", round(max(total_rental * 1.15, 32500.0), 2))
        total_repl = float(
            result.get("total_replacement_value_usd")
            or sum(float(li.get("replacement_value_usd") or 0.0) for li in line_items)
        )
        result["total_replacement_value_usd"] = round(total_repl, 2)
        coi_lim = float(result.get("coi_equipment_floater_limit_usd") or 500000.0)
        result["coi_equipment_floater_limit_usd"] = round(coi_lim, 2)
        result.setdefault("coi_cap_ok", total_repl <= coi_lim)
        result["total_weight_kg"] = round(
            float(result.get("total_weight_kg") or sum(float(li.get("weight_kg") or 0.0) for li in line_items)),
            1,
        )
        result["truck_stalls_allocated"] = int(result.get("truck_stalls_allocated") or len(truck_bays))
        avg_util = (
            sum(float(tb.get("utilization_pct") or 0.0) for tb in truck_bays) / float(max(1, len(truck_bays)))
        )
        result["truck_pack_utilization_pct"] = round(
            float(result.get("truck_pack_utilization_pct") or avg_util),
            1,
        )
        result.setdefault("all_vignette_clear", all(bool(sp.get("vignette_clear", True)) for sp in scene_packages))
        result.setdefault("all_mag_redundancy_ok", all(float(sp.get("redundancy_ratio", 2.0)) >= 2.0 for sp in scene_packages))
        result.setdefault("all_spare_bodies_ok", all(int(sp.get("spare_camera_bodies", 1)) >= 1 for sp in scene_packages))
        result["checkout_status"] = str(result.get("checkout_status") or "cleared").lower()
        result.setdefault("rental_token", f"EQP-{_sha256_hex(f'{project_slug}:eqp:{len(line_items)}')[:12].upper()}")
        return result

    total_rental = round(sum(float(li["three_day_week_cost_usd"]) for li in default_line_items), 2)
    total_repl = round(sum(float(li["replacement_value_usd"]) for li in default_line_items), 2)
    total_weight = round(sum(float(li["weight_kg"]) for li in default_line_items), 1)
    avg_util = round(sum(float(tb["utilization_pct"]) for tb in default_truck_bays) / float(len(default_truck_bays)), 1)
    return {
        "project_title": project_title,
        "domain_archetype": domain_archetype,
        "project_slug": project_slug,
        "manifest_version": "2.28.0",
        "manifest_id": f"EQP-{project_slug.upper()[:10]}",
        "prep_house_name": "Panavision / MBS Equipment",
        "shoot_days": 3,
        "three_day_week_factor": 1.0,
        "line_items": default_line_items,
        "truck_bays": default_truck_bays,
        "scene_packages": default_scene_packages,
        "total_line_items_count": len(default_line_items),
        "total_rental_cost_usd": total_rental,
        "aicp_section_e_cap_usd": round(max(total_rental * 1.15, 32500.0), 2),
        "total_replacement_value_usd": total_repl,
        "coi_equipment_floater_limit_usd": 500000.0,
        "coi_cap_ok": total_repl <= 500000.0,
        "total_weight_kg": total_weight,
        "truck_stalls_allocated": len(default_truck_bays),
        "truck_pack_utilization_pct": avg_util,
        "all_vignette_clear": True,
        "all_mag_redundancy_ok": True,
        "all_spare_bodies_ok": True,
        "checkout_status": "cleared",
        "rental_token": f"EQP-{_sha256_hex(f'{project_slug}:eqp:{len(default_line_items)}')[:12].upper()}",
    }


def synthesize_v228_casting_hmu_state(
    bible: Any,
    scenes_payload: Any = None,
    existing_casting: Any = None,
) -> Dict[str, Any]:
    """Extracts or deterministically synthesizes PM-FEAT-056 MasterCastingHmuManifest state."""
    project_title = str(_get_field(bible, "project_title", "Omni Production") or "Omni Production")
    domain_archetype = str(_get_field(bible, "domain_archetype", "general") or "general")
    project_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project_title.lower()).strip("_") or "omni_production"
    scenes = _normalize_scene_list(bible, scenes_payload)
    scene_nums = [int(sc.get("scene_index", i + 1) or (i + 1)) for i, sc in enumerate(scenes)]

    raw_existing = (
        existing_casting
        if existing_casting is not None
        else (
            _get_field(bible, "master_casting_hmu", None)
            or _get_field(bible, "casting_hmu", None)
            or _get_field(bible, "casting_hmu_manifest", None)
        )
    )
    plain = _to_plain(raw_existing)

    default_contracts: List[Dict[str, Any]] = [
        {
            "talent_id": "TAL-01",
            "character_or_role": "Lead Principal Performer",
            "contract_category": "principal_on_camera",
            "union_status": "SAG-AFTRA Commercial",
            "taft_hartley_required": False,
            "session_fee_usd": 783.10,
            "hazard_pay_usd": 0.0,
            "holding_fee_13wk_usd": 783.10,
            "dco_edit_multiplier": 1.25,
            "dco_residual_surcharge_usd": 391.55,
            "total_talent_cost_usd": 1957.75,
            "c2pa_consent_verified": True,
            "residual_status": "holding_fee_active",
            "scene_numbers": list(scene_nums),
        },
        {
            "talent_id": "TAL-02",
            "character_or_role": "Precision Hand / Product Specialist",
            "contract_category": "hand_body_model",
            "union_status": "SAG-AFTRA Commercial",
            "taft_hartley_required": False,
            "session_fee_usd": 620.00,
            "hazard_pay_usd": 0.0,
            "holding_fee_13wk_usd": 620.00,
            "dco_edit_multiplier": 1.15,
            "dco_residual_surcharge_usd": 248.00,
            "total_talent_cost_usd": 1488.00,
            "c2pa_consent_verified": True,
            "residual_status": "dco_edit_surcharge",
            "scene_numbers": scene_nums[1:] if len(scene_nums) > 1 else list(scene_nums),
        },
        {
            "talent_id": "TAL-03",
            "character_or_role": "Hero Narration / VO ADR Artist",
            "contract_category": "voice_over_adr",
            "union_status": "SAG-AFTRA Commercial",
            "taft_hartley_required": False,
            "session_fee_usd": 588.90,
            "hazard_pay_usd": 0.0,
            "holding_fee_13wk_usd": 588.90,
            "dco_edit_multiplier": 1.20,
            "dco_residual_surcharge_usd": 294.45,
            "total_talent_cost_usd": 1472.25,
            "c2pa_consent_verified": True,
            "residual_status": "session_cleared",
            "scene_numbers": list(scene_nums),
        },
    ]

    esd_mode = "tech" in domain_archetype.lower() or "robotics" in domain_archetype.lower()
    default_looks: List[Dict[str, Any]] = []
    default_scene_casting: List[Dict[str, Any]] = []

    call_offsets = [
        ("05:45", "07:00", 65, "beauty_shade_lock", "#D4A373"),
        ("06:15", "07:15", 45, "cleanroom_esd_zero" if esd_mode else "clean_base", "#E2C2A4"),
        ("06:45", "07:30", 30, "sweat_weathered", "#C68B59"),
    ]

    for idx, sc in enumerate(scenes):
        s_idx = int(sc.get("scene_index", idx + 1) or (idx + 1))
        s_title = str(sc.get("scene_title") or f"Scene {s_idx}")
        sc_cast = _to_plain(
            sc.get("casting_hmu_spec")
            or sc.get("casting_hmu")
            or sc.get("hmu_spec")
        ) or {}
        t_call, s_call, chair_m, hmu_st, shade_hex = call_offsets[idx % len(call_offsets)]
        look_a = {
            "look_id": f"HMU-SC{s_idx:02d}-T1",
            "talent_id": "TAL-01",
            "scene_number": s_idx,
            "hmu_state": hmu_st,
            "chair_time_minutes": chair_m,
            "set_call_hhmm": s_call,
            "talent_call_hhmm": t_call,
            "turnaround_hours": 12.5,
            "turnaround_ok": True,
            "shade_palette_hex": shade_hex,
            "delta_e_tolerance": 1.5,
            "esd_cleanroom_safe": esd_mode or True,
            "continuity_notes": f"Locked ΔE≤1.5 key-light shade continuity for {s_title}",
        }
        look_b = {
            "look_id": f"HMU-SC{s_idx:02d}-T2",
            "talent_id": "TAL-02",
            "scene_number": s_idx,
            "hmu_state": "cleanroom_esd_zero" if esd_mode else "clean_base",
            "chair_time_minutes": 25,
            "set_call_hhmm": s_call,
            "talent_call_hhmm": "06:30",
            "turnaround_hours": 12.0,
            "turnaround_ok": True,
            "shade_palette_hex": "#E6CCB2",
            "delta_e_tolerance": 1.8,
            "esd_cleanroom_safe": True,
            "continuity_notes": "Matte anti-specularity finish for macro product framing",
        }
        sc_looks = list(sc_cast.get("hmu_looks") or [look_a, look_b])
        default_looks.extend(sc_looks)
        t_ids = list(sc_cast.get("talent_ids") or ["TAL-01", "TAL-02", "TAL-03"])
        max_chair = int(sc_cast.get("max_chair_minutes") or max(int(lk.get("chair_time_minutes", 30)) for lk in sc_looks))
        earliest_call = str(sc_cast.get("earliest_talent_call_hhmm") or t_call)
        turn_ok = bool(sc_cast.get("turnaround_ok", True))
        c2pa_ok = bool(sc_cast.get("all_c2pa_consented", True))
        sc_cost = float(sc_cast.get("scene_talent_cost_usd", 1639.33) or 1639.33)
        res_st = str(sc_cast.get("residual_status") or "holding_fee_active").lower()
        default_scene_casting.append(
            {
                "scene_number": s_idx,
                "scene_title": s_title,
                "talent_ids": t_ids,
                "hmu_looks": sc_looks,
                "max_chair_minutes": max_chair,
                "earliest_talent_call_hhmm": earliest_call,
                "turnaround_ok": turn_ok,
                "all_c2pa_consented": c2pa_ok,
                "scene_talent_cost_usd": round(sc_cost, 2),
                "residual_status": res_st,
            }
        )

    scene_title_map = {
        int(sc.get("scene_index", i + 1) or (i + 1)): str(sc.get("scene_title") or f"Scene {i + 1}")
        for i, sc in enumerate(scenes)
    }

    if isinstance(plain, dict) and (
        plain.get("contracts")
        or plain.get("hmu_looks")
        or plain.get("scene_casting")
        or plain.get("manifest_id")
    ):
        result = dict(plain)
        result.setdefault("project_title", project_title)
        result.setdefault("domain_archetype", domain_archetype)
        result.setdefault("project_slug", project_slug)
        result.setdefault("manifest_version", "2.28.0")
        result.setdefault("manifest_id", f"CAST-{project_slug.upper()[:10]}")
        result.setdefault("union_signatory", "SAG-AFTRA Commercial")

        contracts = [dict(c) for c in (result.get("contracts") or default_contracts) if isinstance(c, dict)]
        for c in contracts:
            c["contract_category"] = str(c.get("contract_category") or "principal_on_camera").lower()
            c["residual_status"] = str(c.get("residual_status") or "session_cleared").lower()
            c.setdefault("union_status", result["union_signatory"])
            c.setdefault("taft_hartley_required", False)
            c.setdefault("session_fee_usd", 0.0)
            c.setdefault("hazard_pay_usd", 0.0)
            c.setdefault("holding_fee_13wk_usd", 0.0)
            c.setdefault("dco_edit_multiplier", 1.0)
            c.setdefault("dco_residual_surcharge_usd", 0.0)
            c.setdefault(
                "total_talent_cost_usd",
                round(
                    float(c["session_fee_usd"])
                    + float(c["hazard_pay_usd"])
                    + float(c["holding_fee_13wk_usd"])
                    + float(c["dco_residual_surcharge_usd"]),
                    2,
                ),
            )
            c.setdefault("c2pa_consent_verified", True)
            c.setdefault("scene_numbers", list(scene_nums))
        result["contracts"] = contracts

        hmu_looks = [dict(lk) for lk in (result.get("hmu_looks") or default_looks) if isinstance(lk, dict)]
        for lk in hmu_looks:
            lk["hmu_state"] = str(lk.get("hmu_state") or "clean_base").lower()
            lk.setdefault("chair_time_minutes", 45)
            lk.setdefault("set_call_hhmm", "07:00")
            lk.setdefault("talent_call_hhmm", "06:00")
            lk.setdefault("turnaround_hours", 12.0)
            lk.setdefault("turnaround_ok", float(lk.get("turnaround_hours", 12.0)) >= 12.0)
            lk.setdefault("shade_palette_hex", "#D4A373")
            lk.setdefault("delta_e_tolerance", 2.0)
            lk.setdefault("esd_cleanroom_safe", True)
            lk.setdefault("continuity_notes", "")
        result["hmu_looks"] = hmu_looks

        scene_casting = [dict(sc_c) for sc_c in (result.get("scene_casting") or default_scene_casting) if isinstance(sc_c, dict)]
        for idx, sc_c in enumerate(scene_casting):
            s_num = int(sc_c.get("scene_number", idx + 1) or (idx + 1))
            sc_c["scene_number"] = s_num
            sc_c.setdefault("scene_title", scene_title_map.get(s_num, f"Scene {s_num}"))
            sc_c.setdefault("talent_ids", [c.get("talent_id", "TAL-01") for c in contracts])
            sc_looks = [lk for lk in (sc_c.get("hmu_looks") or []) if isinstance(lk, dict)]
            if not sc_looks:
                sc_looks = [lk for lk in hmu_looks if int(lk.get("scene_number", 0)) == s_num]
            sc_c["hmu_looks"] = sc_looks
            max_ch = int(
                sc_c.get("max_chair_minutes")
                or (max(int(lk.get("chair_time_minutes", 0)) for lk in sc_looks) if sc_looks else 45)
            )
            sc_c["max_chair_minutes"] = max_ch
            if not sc_c.get("earliest_talent_call_hhmm"):
                sc_c["earliest_talent_call_hhmm"] = (
                    min((str(lk.get("talent_call_hhmm") or "06:00") for lk in sc_looks), key=lambda x: _hhmm_to_minutes(x))
                    if sc_looks
                    else "06:00"
                )
            sc_c.setdefault("turnaround_ok", all(bool(lk.get("turnaround_ok", True)) for lk in sc_looks) if sc_looks else True)
            sc_c.setdefault("all_c2pa_consented", all(bool(c.get("c2pa_consent_verified", True)) for c in contracts))
            sc_c.setdefault("scene_talent_cost_usd", 0.0)
            sc_c["residual_status"] = str(sc_c.get("residual_status") or "session_cleared").lower()
        result["scene_casting"] = scene_casting

        base_total = float(result.get("base_session_total_usd") or sum(float(c.get("session_fee_usd") or 0.0) + float(c.get("hazard_pay_usd") or 0.0) for c in contracts))
        holding_total = float(result.get("holding_fees_total_usd") or sum(float(c.get("holding_fee_13wk_usd") or 0.0) for c in contracts))
        dco_total = float(result.get("dco_residual_multiplier_usd") or sum(float(c.get("dco_residual_surcharge_usd") or 0.0) for c in contracts))
        grand_total = float(result.get("total_casting_cost_usd") or (base_total + holding_total + dco_total))
        result["base_session_total_usd"] = round(base_total, 2)
        result["holding_fees_total_usd"] = round(holding_total, 2)
        result["dco_residual_multiplier_usd"] = round(dco_total, 2)
        result["total_casting_cost_usd"] = round(grand_total, 2)
        result.setdefault("aicp_section_h_cap_usd", round(max(grand_total * 1.25, 6500.0), 2))
        result.setdefault("principals_count", sum(1 for c in contracts if c.get("contract_category") == "principal_on_camera"))
        result.setdefault("taft_hartley_count", sum(1 for c in contracts if bool(c.get("taft_hartley_required", False))))
        result.setdefault(
            "hmu_max_chair_minutes",
            max([int(lk.get("chair_time_minutes", 0)) for lk in hmu_looks] or [45]),
        )
        result.setdefault("dco_variants_linked", 6)
        result.setdefault("turnaround_ok", all(bool(sc_c.get("turnaround_ok", True)) for sc_c in scene_casting))
        result.setdefault("all_c2pa_consented", all(bool(c.get("c2pa_consent_verified", True)) for c in contracts))
        result["residual_status"] = str(result.get("residual_status") or "holding_fee_active").lower()
        result.setdefault("casting_hmu_token", f"CAST-{_sha256_hex(f'{project_slug}:cast:{len(contracts)}')[:12].upper()}")
        return result

    base_total = round(sum(float(c["session_fee_usd"]) + float(c["hazard_pay_usd"]) for c in default_contracts), 2)
    holding_total = round(sum(float(c["holding_fee_13wk_usd"]) for c in default_contracts), 2)
    dco_total = round(sum(float(c["dco_residual_surcharge_usd"]) for c in default_contracts), 2)
    grand_total = round(base_total + holding_total + dco_total, 2)
    return {
        "project_title": project_title,
        "domain_archetype": domain_archetype,
        "project_slug": project_slug,
        "manifest_version": "2.28.0",
        "manifest_id": f"CAST-{project_slug.upper()[:10]}",
        "union_signatory": "SAG-AFTRA Commercial",
        "contracts": default_contracts,
        "hmu_looks": default_looks,
        "scene_casting": default_scene_casting,
        "principals_count": sum(1 for c in default_contracts if c["contract_category"] == "principal_on_camera"),
        "taft_hartley_count": 0,
        "hmu_max_chair_minutes": max([int(lk["chair_time_minutes"]) for lk in default_looks] or [45]),
        "base_session_total_usd": base_total,
        "holding_fees_total_usd": holding_total,
        "dco_variants_linked": 6,
        "dco_residual_multiplier_usd": dco_total,
        "total_casting_cost_usd": grand_total,
        "aicp_section_h_cap_usd": round(max(grand_total * 1.25, 6500.0), 2),
        "turnaround_ok": True,
        "all_c2pa_consented": True,
        "residual_status": "holding_fee_active",
        "casting_hmu_token": f"CAST-{_sha256_hex(f'{project_slug}:cast:{len(default_contracts)}')[:12].upper()}",
    }


def build_v228_hud_css() -> str:
    """Builds scoped dark-room cinema CSS for #modal-equipment-rental and #modal-casting-hmu."""
    return """
    /* v2.28.0 G&E Equipment Rental & Truck-Pack (PM-FEAT-055) + Casting Roster, HMU & SAG-AFTRA Residuals (PM-FEAT-056) HUDs */
    #modal-equipment-rental,
    #modal-casting-hmu {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(7, 8, 11, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      z-index: 10120;
      align-items: center;
      justify-content: center;
      padding: 20px;
    }
    .v228-modal-card {
      background: #0E1017;
      color: #F8FAFC;
      border: 1px solid #38BDF8;
      border-radius: 10px;
      width: 100%;
      max-width: 1220px;
      max-height: 92vh;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.92);
    }
    .v228-modal-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px 20px;
      background: #141722;
      border-bottom: 1px solid #334155;
    }
    .v228-modal-title {
      margin: 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 16px;
      font-weight: 700;
      color: #F8FAFC;
    }
    .v228-modal-sub {
      display: block;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      color: #CBD5E1;
      margin-top: 2px;
    }
    .v228-close-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 8px 14px;
      background: #1E293B;
      color: #F8FAFC;
      border: 1px solid #475569;
      border-radius: 6px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .v228-close-btn:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    .v228-close-btn:focus-visible,
    .v228-dl-btn:focus-visible,
    .v228-pill-btn:focus-visible,
    .v228-select:focus-visible,
    .v228-input:focus-visible {
      outline: 2px solid #FACC15;
      outline-offset: 2px;
    }
    .v228-modal-body {
      padding: 18px 20px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    .v228-kpi-row {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 10px 14px;
    }
    .v228-badge-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v228-badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
    }
    .v228-badge-pass {
      background: #064E3B;
      color: #A7F3D0;
      border: 1px solid #10B981;
    }
    .v228-badge-info {
      background: #0C4A6E;
      color: #E0F2FE;
      border: 1px solid #38BDF8;
    }
    .v228-badge-warn {
      background: #78350F;
      color: #FDE68A;
      border: 1px solid #F59E0B;
    }
    .v228-badge-fail {
      background: #7F1D1D;
      color: #FECACA;
      border: 1px solid #EF4444;
    }
    .v228-code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      color: #E2E8F0;
    }
    .v228-sub {
      font-size: 11.5px;
      color: #CBD5E1;
    }
    .v228-section-title {
      margin: 4px 0 0;
      font-family: 'Space Grotesk', sans-serif;
      font-size: 13px;
      font-weight: 700;
      color: #BAE6FD;
    }
    .v228-svg-frame {
      background: #05070B;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .v228-svg-frame svg {
      width: 100%;
      height: auto;
      display: block;
      border-radius: 4px;
    }
    .v228-controls-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: #0B1120;
      border: 1px solid #334155;
      border-radius: 6px;
      padding: 10px 12px;
    }
    .v228-pill-group {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .v228-pill-btn {
      min-width: 44px;
      min-height: 44px;
      padding: 6px 12px;
      border-radius: 999px;
      background: #141722;
      color: #E2E8F0;
      border: 1px solid #475569;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }
    .v228-pill-btn:hover {
      border-color: #38BDF8;
      background: #1E293B;
    }
    .v228-pill-btn.active {
      background: #0369A1;
      color: #FFFFFF;
      border-color: #38BDF8;
    }
    .v228-panel {
      background: #141722;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      overflow-x: auto;
    }
    .v228-grid-2 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 12px;
    }
    .v228-swatch {
      display: inline-block;
      width: 12px;
      height: 12px;
      border-radius: 3px;
      border: 1px solid #CBD5E1;
      vertical-align: middle;
      margin-right: 6px;
    }
    .v228-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }
    .v228-table th,
    .v228-table td {
      border: 1px solid #334155;
      padding: 8px 10px;
      text-align: left;
      vertical-align: middle;
    }
    .v228-table th {
      background: #1E293B;
      color: #F8FAFC;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11px;
    }
    .v228-row-active {
      background: rgba(56, 189, 248, 0.14);
      outline: 1px solid #38BDF8;
    }
    .v228-actions-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: flex-end;
      align-items: center;
    }
    .v228-dl-btn {
      min-width: 44px;
      min-height: 44px;
      background: #0369A1;
      color: #FFFFFF;
      border: 1px solid #38BDF8;
      border-radius: 5px;
      padding: 8px 14px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 11.5px;
      font-weight: 700;
      cursor: pointer;
    }
    .v228-dl-btn:hover {
      background: #0284C7;
    }
    .v228-btn-secondary {
      background: #1E293B;
      border-color: #64748B;
    }
    .v228-btn-secondary:hover {
      background: #334155;
      border-color: #38BDF8;
    }
    @media (prefers-reduced-motion: reduce) {
      #modal-equipment-rental *,
      #modal-casting-hmu * {
        transition: none !important;
      }
    }
    """


def build_v228_hud_html(
    bible: Any,
    scenes_data: Any = None,
    equipment_state: Optional[Dict[str, Any]] = None,
    casting_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML modal markup for #modal-equipment-rental and #modal-casting-hmu."""
    if equipment_state is None:
        equipment_state = synthesize_v228_equipment_rental_state(bible, scenes_payload=scenes_data)
    if casting_state is None:
        casting_state = synthesize_v228_casting_hmu_state(bible, scenes_payload=scenes_data)

    # PM-FEAT-055: Equipment Rental, Prep Checkout & Truck-Pack Logistics
    eq_items = equipment_state.get("line_items") or []
    eq_scenes = equipment_state.get("scene_packages") or []
    eq_status_lbl, eq_status_cls = _checkout_status_badge(str(equipment_state.get("checkout_status", "cleared")))
    eq_vig_ok = bool(equipment_state.get("all_vignette_clear", True))
    eq_mag_ok = bool(equipment_state.get("all_mag_redundancy_ok", True))
    eq_spare_ok = bool(equipment_state.get("all_spare_bodies_ok", True))
    eq_coi_ok = bool(equipment_state.get("coi_cap_ok", True))

    po_rows: List[str] = []
    for li in eq_items:
        dept_raw = str(li.get("department", "camera")).lower()
        tray_raw = li.get("filter_tray_size")
        tray_txt = _filter_tray_label(str(tray_raw)) if tray_raw else "—"
        spare_tag = '<span class="v228-badge v228-badge-info">SPARE</span>' if li.get("is_spare_backup") else ""
        po_rows.append(
            f'<tr data-v228-eq-dept="{html_escape(dept_raw)}">'
            f'<td><strong class="v228-code">{html_escape(str(li.get("line_id", "")))}</strong>'
            f'<div class="v228-sub">{html_escape(_dept_label(dept_raw))} {spare_tag}</div></td>'
            f'<td><span class="v228-code">{html_escape(str(li.get("item_name", "")))}</span>'
            f'<div class="v228-sub">{html_escape(str(li.get("vendor_house", "")))} · Tray: {html_escape(tray_txt)}</div></td>'
            f'<td><code class="v228-code">{int(li.get("quantity", 1))}×</code></td>'
            f'<td><code class="v228-code">${float(li.get("three_day_week_cost_usd", 0.0)):,.2f}</code>'
            f'<div class="v228-sub">Repl: ${float(li.get("replacement_value_usd", 0.0)):,.0f}</div></td>'
            f'<td><code class="v228-code">{float(li.get("weight_kg", 0.0)):.1f} kg</code>'
            f'<div class="v228-sub">{float(li.get("volume_m3", 0.0)):.2f} m³</div></td>'
            f'</tr>'
        )
    po_tbody_html = "\n".join(po_rows)

    sc_eq_rows: List[str] = []
    for sp in eq_scenes:
        s_num = int(sp.get("scene_number", 1))
        st_lbl, st_cls = _checkout_status_badge(str(sp.get("checkout_status", "cleared")))
        tray_lbl = _filter_tray_label(str(sp.get("required_filter_tray", "mattebox_4x565")))
        vig_txt = "CLEAR" if sp.get("vignette_clear", True) else "VIGNETTE RISK"
        sc_eq_rows.append(
            f'<tr data-v228-eq-scene="{s_num}">'
            f'<td><strong class="v228-code">SC{s_num:02d}</strong>'
            f'<div class="v228-sub">{html_escape(str(sp.get("scene_title", "")))}</div></td>'
            f'<td><code class="v228-code">{float(sp.get("focal_length_mm", 35.0)):.0f}mm</code>'
            f'<div class="v228-sub">{html_escape(tray_lbl)} · {html_escape(vig_txt)}</div></td>'
            f'<td><code class="v228-code">{float(sp.get("media_mags_gb", 2048.0)):.0f} GB</code>'
            f'<div class="v228-sub">{float(sp.get("redundancy_ratio", 2.0)):.1f}× Redundancy · {int(sp.get("spare_camera_bodies", 1))} Spare</div></td>'
            f'<td><code class="v228-code">{float(sp.get("package_weight_kg", 0.0)):.1f} kg</code></td>'
            f'<td><span class="v228-badge {st_cls}">{html_escape(st_lbl)}</span></td>'
            f'</tr>'
        )
    sc_eq_tbody_html = "\n".join(sc_eq_rows)

    # PM-FEAT-056: Casting Roster, HMU Continuity & SAG-AFTRA Residual Ledger
    cast_contracts = casting_state.get("contracts") or []
    cast_scenes = casting_state.get("scene_casting") or []
    cast_status_lbl, cast_status_cls = _residual_status_badge(str(casting_state.get("residual_status", "holding_fee_active")))
    cast_turn_ok = bool(casting_state.get("turnaround_ok", True))
    cast_c2pa_ok = bool(casting_state.get("all_c2pa_consented", True))

    contract_rows: List[str] = []
    for ct in cast_contracts:
        r_lbl, r_cls = _residual_status_badge(str(ct.get("residual_status", "session_cleared")))
        c2pa_tag = "C2PA VERIFIED" if ct.get("c2pa_consent_verified", True) else "CONSENT PENDING"
        contract_rows.append(
            f'<tr>'
            f'<td><strong class="v228-code">{html_escape(str(ct.get("talent_id", "")))}</strong>'
            f'<div class="v228-sub">{html_escape(str(ct.get("character_or_role", "")))}</div></td>'
            f'<td><span class="v228-code">{html_escape(str(ct.get("union_status", "SAG-AFTRA Commercial")))}</span>'
            f'<div class="v228-sub">{html_escape(str(ct.get("contract_category", "")).replace("_", " ").title())} · {c2pa_tag}</div></td>'
            f'<td><code class="v228-code">${float(ct.get("session_fee_usd", 0.0)):,.2f}</code></td>'
            f'<td><code class="v228-code">${float(ct.get("holding_fee_13wk_usd", 0.0)):,.2f}</code>'
            f'<div class="v228-sub">DCO ×{float(ct.get("dco_edit_multiplier", 1.0)):.2f} (+${float(ct.get("dco_residual_surcharge_usd", 0.0)):,.2f})</div></td>'
            f'<td><strong class="v228-code">${float(ct.get("total_talent_cost_usd", 0.0)):,.2f}</strong>'
            f'<div><span class="v228-badge {r_cls}">{html_escape(r_lbl)}</span></div></td>'
            f'</tr>'
        )
    contract_tbody_html = "\n".join(contract_rows)

    sc_cast_rows: List[str] = []
    for sc_c in cast_scenes:
        s_num = int(sc_c.get("scene_number", 1))
        t_ids = ", ".join(str(x) for x in (sc_c.get("talent_ids") or []))
        looks = sc_c.get("hmu_looks") or []
        look_summaries: List[str] = []
        for lk in looks[:2]:
            hex_c = str(lk.get("shade_palette_hex") or "#D4A373")
            look_summaries.append(
                f'<span class="v228-swatch" style="background:{html_escape(hex_c)};" aria-hidden="true"></span>'
                f'{html_escape(str(lk.get("look_id", "")))} ({html_escape(_hmu_state_label(str(lk.get("hmu_state", "clean_base"))))})'
            )
        looks_html = "<br/>".join(look_summaries) if look_summaries else "Standard Base"
        turn_ok = bool(sc_c.get("turnaround_ok", True))
        c2pa_ok = bool(sc_c.get("all_c2pa_consented", True))
        gate_cls = "v228-badge-pass" if (turn_ok and c2pa_ok) else "v228-badge-warn"
        gate_txt = "12h OK · C2PA OK" if (turn_ok and c2pa_ok) else "CHECK GATE"
        sc_cast_rows.append(
            f'<tr data-v228-cast-scene="{s_num}">'
            f'<td><strong class="v228-code">SC{s_num:02d}</strong>'
            f'<div class="v228-sub">{html_escape(str(sc_c.get("scene_title", "")))}</div></td>'
            f'<td><code class="v228-code">{html_escape(t_ids)}</code></td>'
            f'<td><span class="v228-sub">{looks_html}</span></td>'
            f'<td><code class="v228-code">{html_escape(str(sc_c.get("earliest_talent_call_hhmm", "06:00")))}</code>'
            f'<div class="v228-sub">Max Chair: {int(sc_c.get("max_chair_minutes", 45))}m</div></td>'
            f'<td><span class="v228-badge {gate_cls}">{gate_txt}</span></td>'
            f'</tr>'
        )
    sc_cast_tbody_html = "\n".join(sc_cast_rows)

    return f"""
<!-- v2.28.0 PM-FEAT-055: Camera, Grip & Electric Equipment Rental, Prep Checkout & Truck-Pack HUD -->
<div id="modal-equipment-rental" role="dialog" aria-modal="true" aria-labelledby="v228EquipmentRentalTitle" tabindex="-1">
  <div class="v228-modal-card">
    <div class="v228-modal-header">
      <div>
        <h2 id="v228EquipmentRentalTitle" class="v228-modal-title">Camera, G&amp;E Equipment Rental, Prep Checkout &amp; Truck-Pack</h2>
        <span class="v228-modal-sub">{html_escape(str(equipment_state["project_title"]))} · {html_escape(str(equipment_state.get("prep_house_name", "Panavision / MBS Equipment")))} · 3-Day Week &amp; COI Floater Logistics [&lt;]</span>
      </div>
      <button type="button" class="v228-close-btn" id="v228EquipmentRentalCloseBtn" onclick="toggleV228EquipmentRentalHUD(false)" aria-label="Close Camera and G&amp;E Equipment Rental HUD">Close [Esc]</button>
    </div>
    <div class="v228-modal-body">
      <div class="v228-kpi-row">
        <div class="v228-badge-group">
          <span class="v228-badge {eq_status_cls}" id="v228-eq-checkout-badge">Prep Gate: {html_escape(eq_status_lbl)}</span>
          <span class="v228-badge {'v228-badge-pass' if eq_vig_ok else 'v228-badge-warn'}">Vignette Clear: {"PASS" if eq_vig_ok else "CHECK"}</span>
          <span class="v228-badge {'v228-badge-pass' if eq_mag_ok else 'v228-badge-fail'}">2.0× Mag Redundancy: {"VERIFIED" if eq_mag_ok else "HOLD"}</span>
          <span class="v228-badge {'v228-badge-pass' if eq_spare_ok else 'v228-badge-warn'}">Spare Bodies: {"READY" if eq_spare_ok else "MISSING"}</span>
          <span class="v228-badge {'v228-badge-pass' if eq_coi_ok else 'v228-badge-fail'}">COI Cap (${float(equipment_state.get("total_replacement_value_usd", 0.0)):,.0f} / ${float(equipment_state.get("coi_equipment_floater_limit_usd", 500000.0)):,.0f}): {"OK" if eq_coi_ok else "EXCEEDED"}</span>
        </div>
        <span class="v228-sub">Token: <strong class="v228-code">{html_escape(str(equipment_state.get("rental_token", "EQP-OMNI")))}</strong> · 3-Day Total: <strong class="v228-code">${float(equipment_state.get("total_rental_cost_usd", 0.0)):,.2f}</strong></span>
      </div>

      <div class="v228-controls-bar">
        <div class="v228-pill-group" role="group" aria-label="Filter Equipment Rental PO by Department">
          <button type="button" class="v228-pill-btn active" data-v228-dept-pill="all" aria-pressed="true" onclick="filterV228EquipmentDept('all')">All ({len(eq_items)})</button>
          <button type="button" class="v228-pill-btn" data-v228-dept-pill="camera" aria-pressed="false" onclick="filterV228EquipmentDept('camera')">Camera</button>
          <button type="button" class="v228-pill-btn" data-v228-dept-pill="grip" aria-pressed="false" onclick="filterV228EquipmentDept('grip')">Grip</button>
          <button type="button" class="v228-pill-btn" data-v228-dept-pill="electric" aria-pressed="false" onclick="filterV228EquipmentDept('electric')">Electric</button>
          <button type="button" class="v228-pill-btn" data-v228-dept-pill="specialty_rig" aria-pressed="false" onclick="filterV228EquipmentDept('specialty_rig')">Specialty Rig</button>
          <button type="button" class="v228-pill-btn" data-v228-dept-pill="dit_media" aria-pressed="false" onclick="filterV228EquipmentDept('dit_media')">DIT &amp; Media</button>
        </div>
        <span class="v228-code" id="v228-eq-readout" aria-live="polite">Truck Pack {float(equipment_state.get("truck_pack_utilization_pct", 0.0)):.1f}% · Playhead Sync Ready</span>
      </div>

      <h3 class="v228-section-title">Truck-Pack Bay Weight/Volume Utilization, Prep Checkout Gates &amp; Active Scene Package</h3>
      <div class="v228-svg-frame">
        <svg id="equipment-truck-pack-svg" viewBox="0 0 920 260" role="img" aria-label="Camera, Grip, and Electric Truck Bay Weight and Cubic Volume Utilization and Prep Checkout Gate Telemetry"></svg>
      </div>

      <div class="v228-grid-2">
        <div class="v228-panel">
          <h3 class="v228-section-title">Department Rental Purchase Order (PO)</h3>
          <table class="v228-table" aria-label="Equipment Rental PO Line Items">
            <thead>
              <tr>
                <th>Line / Dept</th>
                <th>Equipment Package &amp; Tray</th>
                <th>Qty</th>
                <th>3-Day Cost / Repl</th>
                <th>Weight / Vol</th>
              </tr>
            </thead>
            <tbody id="v228-eq-po-tbody">
              {po_tbody_html}
            </tbody>
          </table>
        </div>

        <div class="v228-panel">
          <h3 class="v228-section-title">Per-Scene Equipment Package &amp; Optical Gate (Playhead Synced)</h3>
          <table class="v228-table" aria-label="Per-Scene Equipment Package Specifications">
            <thead>
              <tr>
                <th>Scene</th>
                <th>Focal / Tray / Vignette</th>
                <th>Mags &amp; Redundancy</th>
                <th>Pkg Mass</th>
                <th>Prep Gate</th>
              </tr>
            </thead>
            <tbody id="v228-eq-scenes-tbody">
              {sc_eq_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v228-actions-row">
        <button type="button" class="v228-dl-btn" id="btn-dl-v228-eq-csv" onclick="downloadV228EquipmentPoCsv()">⤓ camera_ge_rental_po.csv</button>
        <button type="button" class="v228-dl-btn v228-btn-secondary" id="btn-dl-v228-eq-md" onclick="downloadV228PrepChecklistMd()">⤓ prep_house_checkout_checklist.md</button>
      </div>
    </div>
  </div>
</div>

<!-- v2.28.0 PM-FEAT-056: Casting Roster, HMU Continuity & SAG-AFTRA Residual Ledger HUD -->
<div id="modal-casting-hmu" role="dialog" aria-modal="true" aria-labelledby="v228CastingHmuTitle" tabindex="-1">
  <div class="v228-modal-card">
    <div class="v228-modal-header">
      <div>
        <h2 id="v228CastingHmuTitle" class="v228-modal-title">Casting Roster, HMU Continuity &amp; SAG-AFTRA Residual Ledger</h2>
        <span class="v228-modal-sub">{html_escape(str(casting_state["project_title"]))} · {html_escape(str(casting_state.get("union_signatory", "SAG-AFTRA Commercial")))} · 12h Turnaround Lock &amp; 13-Wk Holding / DCO Residuals [&gt;]</span>
      </div>
      <button type="button" class="v228-close-btn" id="v228CastingHmuCloseBtn" onclick="toggleV228CastingHmuHUD(false)" aria-label="Close Casting Roster, HMU Continuity and SAG-AFTRA Residual Ledger HUD">Close [Esc]</button>
    </div>
    <div class="v228-modal-body">
      <div class="v228-kpi-row">
        <div class="v228-badge-group">
          <span class="v228-badge {cast_status_cls}" id="v228-cast-status-badge">{html_escape(cast_status_lbl)}</span>
          <span class="v228-badge {'v228-badge-pass' if cast_turn_ok else 'v228-badge-fail'}">12h Turnaround Lock: {"VERIFIED" if cast_turn_ok else "VIOLATION"}</span>
          <span class="v228-badge {'v228-badge-pass' if cast_c2pa_ok else 'v228-badge-fail'}">C2PA Talent Consent: {"100% VERIFIED" if cast_c2pa_ok else "BLOCKED"}</span>
          <span class="v228-badge v228-badge-info">Max HMU Chair: {int(casting_state.get("hmu_max_chair_minutes", 45))}m · {int(casting_state.get("dco_variants_linked", 6))} DCO Edits</span>
        </div>
        <span class="v228-sub">Token: <strong class="v228-code">{html_escape(str(casting_state.get("casting_hmu_token", "CAST-OMNI")))}</strong> · Total: <strong class="v228-code">${float(casting_state.get("total_casting_cost_usd", 0.0)):,.2f}</strong></span>
      </div>

      <div class="v228-controls-bar">
        <span class="v228-code" id="v228-cast-readout" aria-live="polite">HMU Call Offset Gantt &amp; 13-Week Holding / DCO Edit Residual Breakdown · Playhead Sync Ready</span>
        <span class="v228-sub">AICP Sec H Cap: <strong class="v228-code">${float(casting_state.get("aicp_section_h_cap_usd", 0.0)):,.2f}</strong></span>
      </div>

      <h3 class="v228-section-title">HMU Chair-Time Call Offset Gantt (Talent Call → Set Call, 12h Turnaround) &amp; Residual Breakdown</h3>
      <div class="v228-svg-frame">
        <svg id="casting-hmu-timeline-svg" viewBox="0 0 920 270" role="img" aria-label="HMU Chair-Time Call Offset Gantt Chart with 12-hour Turnaround Lock and 13-Week Holding plus DCO Edit Residual Breakdown"></svg>
      </div>

      <div class="v228-grid-2">
        <div class="v228-panel">
          <h3 class="v228-section-title">SAG-AFTRA Session, 13-Week Holding &amp; DCO Residual Ledger</h3>
          <table class="v228-table" aria-label="SAG-AFTRA Talent Session and Residual Ledger">
            <thead>
              <tr>
                <th>Talent / Role</th>
                <th>Union &amp; C2PA</th>
                <th>Session</th>
                <th>13-Wk Holding &amp; DCO</th>
                <th>Total / Status</th>
              </tr>
            </thead>
            <tbody id="v228-cast-contracts-tbody">
              {contract_tbody_html}
            </tbody>
          </table>
        </div>

        <div class="v228-panel">
          <h3 class="v228-section-title">Per-Scene Casting &amp; HMU Continuity Schedule (Playhead Synced)</h3>
          <table class="v228-table" aria-label="Per-Scene Casting and HMU Continuity Table">
            <thead>
              <tr>
                <th>Scene</th>
                <th>Talent IDs</th>
                <th>HMU Looks &amp; Shade</th>
                <th>Call / Chair</th>
                <th>Turnaround / C2PA</th>
              </tr>
            </thead>
            <tbody id="v228-cast-scenes-tbody">
              {sc_cast_tbody_html}
            </tbody>
          </table>
        </div>
      </div>

      <div class="v228-actions-row">
        <button type="button" class="v228-dl-btn" id="btn-dl-v228-cast-csv" onclick="downloadV228SagLedgerCsv()">⤓ sag_session_residual_ledger.csv</button>
        <button type="button" class="v228-dl-btn v228-btn-secondary" id="btn-dl-v228-cast-md" onclick="downloadV228HmuBibleMd()">⤓ hmu_continuity_bible.md</button>
      </div>
    </div>
  </div>
</div>
"""


def build_v228_hud_js(
    bible: Any,
    scenes_data: Any = None,
    equipment_state: Optional[Dict[str, Any]] = None,
    casting_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds interactive JS state, SVG renderers, department filters, playhead sync, and Blob downloads for v2.28.0."""
    if equipment_state is None:
        equipment_state = synthesize_v228_equipment_rental_state(bible, scenes_payload=scenes_data)
    if casting_state is None:
        casting_state = synthesize_v228_casting_hmu_state(bible, scenes_payload=scenes_data)

    eq_json = _escape_json_for_script(equipment_state)
    cast_json = _escape_json_for_script(casting_state)

    js_template = """
    // v2.28.0 G&E Equipment Rental & Truck-Pack (PM-FEAT-055) + Casting Roster, HMU & SAG-AFTRA Residuals (PM-FEAT-056)
    const V228_EQUIPMENT_STATE = __EQUIPMENT_JSON__;
    const V228_CASTING_STATE = __CASTING_JSON__;
    window.V228_EQUIPMENT_STATE = V228_EQUIPMENT_STATE;
    window.V228_CASTING_STATE = V228_CASTING_STATE;

    let v228EquipmentRentalOpen = false;
    window.v228EquipmentRentalOpen = false;
    let lastV228EquipmentOpener = null;

    let v228CastingHmuOpen = false;
    window.v228CastingHmuOpen = false;
    let lastV228CastingOpener = null;

    let _v228Initialized = false;
    let _v228ActivePlayheadScene = 1;
    let _v228ActiveDeptFilter = 'all';

    const _v228CmdEquipment = { id: 'equipmentrental', name: 'Equipment Rental & Truck-Pack Logistics', dept: 'Camera', key: '<', fn: 'toggleV228EquipmentRentalHUD' };
    const _v228CmdCasting = { id: 'castinghmu', name: 'Casting Roster, HMU & SAG-AFTRA Residuals', dept: 'Prep', key: '>', fn: 'toggleV228CastingHmuHUD' };

    function _v228RegisterCommands() {
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand(_v228CmdEquipment);
        window.registerHudCommand(_v228CmdCasting);
      } else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'equipmentrental')) V216_HUD_COMMANDS.push(_v228CmdEquipment);
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'castinghmu')) V216_HUD_COMMANDS.push(_v228CmdCasting);
      }
    }
    _v228RegisterCommands();

    function _v228ShowToast(msg, type) {
      if (typeof window.showToast === 'function') {
        window.showToast(msg, type);
        return;
      }
      if (typeof showToast === 'function') {
        showToast(msg, type);
        return;
      }
      const toast = document.createElement('div');
      toast.className = 'cinema-toast show';
      toast.textContent = msg;
      toast.style.position = 'fixed';
      toast.style.bottom = '20px';
      toast.style.right = '20px';
      toast.style.background = '#0F172A';
      toast.style.color = '#F8FAFC';
      toast.style.padding = '10px 16px';
      toast.style.borderRadius = '6px';
      toast.style.border = '1px solid #38BDF8';
      toast.style.zIndex = '10200';
      document.body.appendChild(toast);
      setTimeout(() => toast.remove(), 2600);
    }

    function _v228DownloadBlob(content, mime, filename, toastMsg) {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      _v228ShowToast(toastMsg);
    }

    function _v228SvgEl(tag, attrs) {
      const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.keys(attrs || {}).forEach((k) => el.setAttribute(k, String(attrs[k])));
      return el;
    }

    function _v228CsvCell(val) {
      const s = String(val == null ? '' : val);
      return '"' + s.replace(/"/g, '""') + '"';
    }

    function _v228HhmmToMinutes(hhmm, fallback) {
      const m = String(hhmm || '').match(/(\\d{1,2}):(\\d{2})/);
      if (!m) return fallback;
      return (Number(m[1]) * 60) + Number(m[2]);
    }

    function _v228TrapFocus(modal, onEscape) {
      if (!modal || modal.dataset.v228FocusBound) return;
      modal.dataset.v228FocusBound = '1';
      modal.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
          e.stopPropagation();
          onEscape();
          return;
        }
        if (e.key !== 'Tab') return;
        if (typeof _handleModalTabFocusTrap === 'function') return;
        const focusables = modal.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])');
        if (!focusables.length) return;
        const firstEl = focusables[0];
        const lastEl = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === firstEl) {
          lastEl.focus();
          e.preventDefault();
        } else if (!e.shiftKey && document.activeElement === lastEl) {
          firstEl.focus();
          e.preventDefault();
        }
      });
    }

    window.filterV228EquipmentDept = function(dept) {
      _v228ActiveDeptFilter = String(dept || 'all').toLowerCase();
      document.querySelectorAll('[data-v228-dept-pill]').forEach((btn) => {
        const isMatch = btn.getAttribute('data-v228-dept-pill') === _v228ActiveDeptFilter;
        btn.classList.toggle('active', isMatch);
        btn.setAttribute('aria-pressed', isMatch ? 'true' : 'false');
      });
      let visibleCount = 0;
      document.querySelectorAll('#v228-eq-po-tbody tr[data-v228-eq-dept]').forEach((tr) => {
        const d = tr.getAttribute('data-v228-eq-dept');
        const show = _v228ActiveDeptFilter === 'all' || d === _v228ActiveDeptFilter;
        tr.style.display = show ? '' : 'none';
        if (show) visibleCount += 1;
      });
      window.renderV228EquipmentSvg(_v228ActivePlayheadScene);
      const readout = document.getElementById('v228-eq-readout');
      if (readout) {
        readout.textContent = 'Filter: ' + _v228ActiveDeptFilter.toUpperCase() + ' (' + visibleCount + ' PO lines) · SC' + String(_v228ActivePlayheadScene).padStart(2, '0') + ' Active';
      }
    };

    window.renderV228EquipmentSvg = function(activeSceneIdx) {
      const svg = document.getElementById('equipment-truck-pack-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const sIdx = Number(activeSceneIdx || _v228ActivePlayheadScene || 1);
      const bays = V228_EQUIPMENT_STATE.truck_bays || [];
      const pkgs = V228_EQUIPMENT_STATE.scene_packages || [];
      const items = V228_EQUIPMENT_STATE.line_items || [];
      const activePkg = pkgs.find((p) => Number(p.scene_number) === sIdx) || pkgs[0] || {};

      document.querySelectorAll('#v228-eq-scenes-tbody tr[data-v228-eq-scene]').forEach((tr) => {
        tr.classList.toggle('v228-row-active', Number(tr.getAttribute('data-v228-eq-scene')) === sIdx);
      });

      const W = 920;
      const H = 260;
      svg.appendChild(_v228SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      // Left Panel: Truck Bay Weight & Cubic Volume Utilization
      svg.appendChild(_v228SvgEl('rect', { x: 14, y: 14, width: 520, height: 212, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrL = _v228SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdrL.textContent = 'TRUCK-PACK BAY WEIGHT & CUBIC VOLUME UTILIZATION (%)';
      svg.appendChild(hdrL);

      bays.slice(0, 3).forEach((bay, idx) => {
        const y0 = 48 + idx * 78;
        const depts = (bay.assigned_departments || []).map((d) => String(d).toLowerCase());
        const highlighted = _v228ActiveDeptFilter === 'all' || depts.includes(_v228ActiveDeptFilter);
        const wPct = Math.min(100, Math.round((Number(bay.gross_weight_kg || 0) / Math.max(1, Number(bay.max_payload_kg || 2500))) * 1000) / 10);
        const vPct = Math.min(100, Math.round((Number(bay.volume_m3 || 0) / Math.max(1, Number(bay.max_volume_m3 || 28))) * 1000) / 10);
        const utilPct = Math.min(100, Number(bay.utilization_pct || Math.max(wPct, vPct)));
        const barCol = utilPct >= 90 ? '#EF4444' : (utilPct >= 75 ? '#F59E0B' : '#10B981');

        svg.appendChild(_v228SvgEl('rect', {
          x: 26, y: y0, width: 496, height: 68, rx: 5,
          fill: '#141722', stroke: highlighted ? '#38BDF8' : '#334155',
          'stroke-width': highlighted ? 1.5 : 1, opacity: highlighted ? 1 : 0.45
        }));
        const bTitle = _v228SvgEl('text', { x: 36, y: y0 + 17, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700 });
        bTitle.textContent = String(bay.bay_id || 'BAY') + ' · ' + String(bay.truck_role || 'Production Truck') + ' (' + utilPct.toFixed(1) + '%)';
        svg.appendChild(bTitle);

        const hazTxt = _v228SvgEl('text', { x: 510, y: y0 + 17, fill: bay.straps_hazmat_ok !== false ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9, 'text-anchor': 'end', 'font-weight': 700 });
        hazTxt.textContent = bay.straps_hazmat_ok !== false ? 'STRAPS & HAZMAT OK' : 'LOAD CHECK';
        svg.appendChild(hazTxt);

        // Weight bar
        const wLbl = _v228SvgEl('text', { x: 36, y: y0 + 36, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.8 });
        wLbl.textContent = 'Mass: ' + Number(bay.gross_weight_kg || 0).toFixed(0) + ' / ' + Number(bay.max_payload_kg || 2500).toFixed(0) + ' kg (' + wPct.toFixed(1) + '%)';
        svg.appendChild(wLbl);
        svg.appendChild(_v228SvgEl('rect', { x: 240, y: y0 + 27, width: 265, height: 10, rx: 3, fill: '#1E293B' }));
        svg.appendChild(_v228SvgEl('rect', { x: 240, y: y0 + 27, width: Math.max(4, (wPct / 100) * 265).toFixed(1), height: 10, rx: 3, fill: barCol }));

        // Volume bar
        const vLbl = _v228SvgEl('text', { x: 36, y: y0 + 55, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.8 });
        vLbl.textContent = 'Cube: ' + Number(bay.volume_m3 || 0).toFixed(2) + ' / ' + Number(bay.max_volume_m3 || 28).toFixed(1) + ' m³ (' + vPct.toFixed(1) + '%)';
        svg.appendChild(vLbl);
        svg.appendChild(_v228SvgEl('rect', { x: 240, y: y0 + 46, width: 265, height: 10, rx: 3, fill: '#1E293B' }));
        svg.appendChild(_v228SvgEl('rect', { x: 240, y: y0 + 46, width: Math.max(4, (vPct / 100) * 265).toFixed(1), height: 10, rx: 3, fill: '#38BDF8' }));
      });

      // Right Panel: Prep Checkout Gates + Active Scene Package Callout
      svg.appendChild(_v228SvgEl('rect', { x: 548, y: 14, width: 358, height: 212, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrR = _v228SvgEl('text', { x: 562, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdrR.textContent = 'PREP CHECKOUT GATES & SC' + String(sIdx).padStart(2, '0') + ' PACKAGE';
      svg.appendChild(hdrR);

      const gates = [
        { label: 'VIGNETTE CLEAR', ok: Boolean(V228_EQUIPMENT_STATE.all_vignette_clear !== false) },
        { label: '2.0x MAG REDUNDANCY', ok: Boolean(V228_EQUIPMENT_STATE.all_mag_redundancy_ok !== false) },
        { label: 'SPARE CAM BODIES', ok: Boolean(V228_EQUIPMENT_STATE.all_spare_bodies_ok !== false) },
        { label: 'COI FLOATER CAP', ok: Boolean(V228_EQUIPMENT_STATE.coi_cap_ok !== false) }
      ];
      gates.forEach((g, gi) => {
        const gx = 562 + (gi % 2) * 168;
        const gy = 48 + Math.floor(gi / 2) * 32;
        svg.appendChild(_v228SvgEl('rect', {
          x: gx, y: gy, width: 158, height: 24, rx: 4,
          fill: g.ok ? '#064E3B' : '#7F1D1D',
          stroke: g.ok ? '#10B981' : '#EF4444', 'stroke-width': 1
        }));
        const gt = _v228SvgEl('text', { x: gx + 8, y: gy + 15.5, fill: g.ok ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'font-weight': 700 });
        gt.textContent = (g.ok ? '✓ ' : '✕ ') + g.label;
        svg.appendChild(gt);
      });

      // Active Scene Package Box
      svg.appendChild(_v228SvgEl('rect', { x: 562, y: 120, width: 330, height: 92, rx: 5, fill: '#141722', stroke: '#FACC15', 'stroke-width': 1.4 }));
      const scHdr = _v228SvgEl('text', { x: 574, y: 139, fill: '#FACC15', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10, 'font-weight': 700 });
      scHdr.textContent = 'ACTIVE PLAYHEAD: SC' + String(sIdx).padStart(2, '0') + ' — ' + String(activePkg.scene_title || 'Scene ' + sIdx).slice(0, 26);
      svg.appendChild(scHdr);

      const line1 = _v228SvgEl('text', { x: 574, y: 158, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.2 });
      line1.textContent = 'Lens: ' + Number(activePkg.focal_length_mm || 35).toFixed(0) + 'mm · Tray: ' + String(activePkg.required_filter_tray || 'mattebox_4x565');
      svg.appendChild(line1);

      const line2 = _v228SvgEl('text', { x: 574, y: 176, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.2 });
      line2.textContent = 'Mags: ' + Number(activePkg.media_mags_gb || 2048).toFixed(0) + ' GB (' + Number(activePkg.redundancy_ratio || 2.0).toFixed(1) + 'x) · Mass: ' + Number(activePkg.package_weight_kg || 50).toFixed(1) + ' kg';
      svg.appendChild(line2);

      const line3 = _v228SvgEl('text', { x: 574, y: 196, fill: '#A7F3D0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.2, 'font-weight': 700 });
      line3.textContent = 'Checkout: ' + String(activePkg.checkout_status || 'cleared').toUpperCase() + ' · PO Items: ' + items.filter((i) => _v228ActiveDeptFilter === 'all' || i.department === _v228ActiveDeptFilter).length;
      svg.appendChild(line3);

      const leg = _v228SvgEl('text', { x: 16, y: 245, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
      leg.textContent = 'Truck Stalls: ' + Number(V228_EQUIPMENT_STATE.truck_stalls_allocated || bays.length) + ' · Gross Mass: ' + Number(V228_EQUIPMENT_STATE.total_weight_kg || 0).toFixed(1) + ' kg · AICP Sec E Cap: $' + Number(V228_EQUIPMENT_STATE.aicp_section_e_cap_usd || 0).toLocaleString();
      svg.appendChild(leg);
    };

    window.syncV228EquipmentPlayhead = function(sceneIdx) {
      const sIdx = Number(sceneIdx || _v228ActivePlayheadScene || 1);
      const pkgs = V228_EQUIPMENT_STATE.scene_packages || [];
      const activePkg = pkgs.find((p) => Number(p.scene_number) === sIdx) || pkgs[0];
      window.renderV228EquipmentSvg(sIdx);
      const readout = document.getElementById('v228-eq-readout');
      if (readout && activePkg) {
        readout.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Active · ' + Number(activePkg.focal_length_mm || 35).toFixed(0) + 'mm · ' + String(activePkg.required_filter_tray || 'mattebox_4x565') + ' · ' + Number(activePkg.media_mags_gb || 2048).toFixed(0) + 'GB · ' + String(activePkg.checkout_status || 'cleared').toUpperCase();
      }
    };

    window.toggleV228EquipmentRentalHUD = function(forceOpen) {
      const modal = document.getElementById('modal-equipment-rental');
      const btn = document.getElementById('btn-equipment-rental-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v228EquipmentRentalOpen;
      if (!shouldOpen && !v228EquipmentRentalOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('equipmentrental');
        if (v228CastingHmuOpen) window.toggleV228CastingHmuHUD(false);
      }
      v228EquipmentRentalOpen = shouldOpen;
      window.v228EquipmentRentalOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV228EquipmentOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV228EquipmentPlayhead(_v228ActivePlayheadScene);
        const closeBtn = document.getElementById('v228EquipmentRentalCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v228ShowToast('🎥 Camera & G&E Equipment Rental HUD: ACTIVE [<]');
      } else {
        modal.style.display = 'none';
        if (lastV228EquipmentOpener && typeof lastV228EquipmentOpener.focus === 'function') lastV228EquipmentOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV228EquipmentPoCsv = function() {
      const items = V228_EQUIPMENT_STATE.line_items || [];
      const filtered = items.filter((li) => _v228ActiveDeptFilter === 'all' || String(li.department || '').toLowerCase() === _v228ActiveDeptFilter);
      const rows = [['Line_ID', 'Department', 'Item_Name', 'Vendor_House', 'Qty', 'Daily_Rate_USD', 'Three_Day_Week_USD', 'Replacement_Value_USD', 'Weight_KG', 'Volume_M3', 'Filter_Tray', 'Is_Spare', 'Scenes']];
      filtered.forEach((li) => {
        rows.push([
          li.line_id || '', li.department || '', li.item_name || '', li.vendor_house || '',
          li.quantity || 1, li.daily_rate_usd || 0, li.three_day_week_cost_usd || 0,
          li.replacement_value_usd || 0, li.weight_kg || 0, li.volume_m3 || 0,
          li.filter_tray_size || 'none', Boolean(li.is_spare_backup), (li.scene_numbers || []).join(';')
        ]);
      });
      _v228DownloadBlob(
        rows.map((r) => r.map(_v228CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'camera_ge_rental_po.csv',
        'Downloaded camera_ge_rental_po.csv'
      );
    };

    window.downloadV228PrepChecklistMd = function() {
      const st = V228_EQUIPMENT_STATE;
      const lines = [
        '# Prep-House Checkout & Truck-Pack Checklist: ' + (st.project_title || 'Omni Production'),
        '',
        '- **Prep House**: `' + (st.prep_house_name || 'Panavision / MBS Equipment') + '`',
        '- **Checkout Gate Status**: `' + String(st.checkout_status || 'cleared').toUpperCase() + '`',
        '- **Vignette Clear**: `' + String(st.all_vignette_clear !== false) + '` · **2.0x Mag Redundancy**: `' + String(st.all_mag_redundancy_ok !== false) + '` · **Spare Bodies**: `' + String(st.all_spare_bodies_ok !== false) + '`',
        '- **COI Equipment Floater Cap**: `$' + Number(st.total_replacement_value_usd || 0).toLocaleString() + ' / $' + Number(st.coi_equipment_floater_limit_usd || 500000).toLocaleString() + '` (`' + (st.coi_cap_ok !== false ? 'OK' : 'EXCEEDED') + '`)',
        '',
        '## Per-Scene Equipment & Optical Tray Gate',
        '| Scene | Focal Length | Filter Tray | Vignette Clear | Mags (GB) | Redundancy | Spare Bodies | Status |',
        '|---|---|---|---|---|---|---|---|'
      ];
      (st.scene_packages || []).forEach((sp) => {
        lines.push('| SC' + String(sp.scene_number).padStart(2, '0') + ' | ' + Number(sp.focal_length_mm || 35).toFixed(0) + 'mm | `' + (sp.required_filter_tray || 'mattebox_4x565') + '` | `' + String(sp.vignette_clear !== false) + '` | ' + Number(sp.media_mags_gb || 0).toFixed(0) + ' | ' + Number(sp.redundancy_ratio || 2.0).toFixed(1) + 'x | ' + Number(sp.spare_camera_bodies || 1) + ' | `' + String(sp.checkout_status || 'cleared').toUpperCase() + '` |');
      });
      _v228DownloadBlob(
        lines.join('\\n') + '\\n',
        'text/markdown;charset=utf-8;',
        'prep_house_checkout_checklist.md',
        'Downloaded prep_house_checkout_checklist.md'
      );
    };

    window.renderV228CastingHmuSvg = function(activeSceneIdx) {
      const svg = document.getElementById('casting-hmu-timeline-svg');
      if (!svg) return;
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      const sIdx = Number(activeSceneIdx || _v228ActivePlayheadScene || 1);
      const sceneCasting = V228_CASTING_STATE.scene_casting || [];
      const activeSc = sceneCasting.find((sc) => Number(sc.scene_number) === sIdx) || sceneCasting[0] || {};
      const looks = (activeSc.hmu_looks && activeSc.hmu_looks.length)
        ? activeSc.hmu_looks
        : (V228_CASTING_STATE.hmu_looks || []).filter((lk) => Number(lk.scene_number) === sIdx);
      const displayLooks = looks.length ? looks : (V228_CASTING_STATE.hmu_looks || []).slice(0, 3);

      document.querySelectorAll('#v228-cast-scenes-tbody tr[data-v228-cast-scene]').forEach((tr) => {
        tr.classList.toggle('v228-row-active', Number(tr.getAttribute('data-v228-cast-scene')) === sIdx);
      });

      const W = 920;
      const H = 270;
      svg.appendChild(_v228SvgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#05070B' }));

      // Left Panel: HMU Chair-Time Call Offset Gantt & 12h Turnaround Lock
      svg.appendChild(_v228SvgEl('rect', { x: 14, y: 14, width: 540, height: 222, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrL = _v228SvgEl('text', { x: 26, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdrL.textContent = 'HMU CHAIR-TIME CALL OFFSET GANTT (SC' + String(sIdx).padStart(2, '0') + ' · 12h TURNAROUND LOCK)';
      svg.appendChild(hdrL);

      const axisStartMin = 300; // 05:00
      const axisSpanMin = 210;  // 05:00 -> 08:30
      const ganttX = 164;
      const ganttW = 365;
      ['05:00', '06:00', '07:00', '08:00'].forEach((tMark) => {
        const xm = ganttX + ((_v228HhmmToMinutes(tMark, 360) - axisStartMin) / axisSpanMin) * ganttW;
        svg.appendChild(_v228SvgEl('line', { x1: xm.toFixed(1), y1: 44, x2: xm.toFixed(1), y2: 214, stroke: '#1E293B', 'stroke-width': 1 }));
        const mt = _v228SvgEl('text', { x: xm.toFixed(1), y: 226, fill: '#94A3B8', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.5, 'text-anchor': 'middle' });
        mt.textContent = tMark;
        svg.appendChild(mt);
      });

      displayLooks.slice(0, 4).forEach((lk, li) => {
        const y0 = 52 + li * 40;
        const callMin = _v228HhmmToMinutes(lk.talent_call_hhmm, 360);
        const setMin = Math.max(callMin + 15, _v228HhmmToMinutes(lk.set_call_hhmm, callMin + Number(lk.chair_time_minutes || 45)));
        const barX = ganttX + Math.max(0, Math.min(1, (callMin - axisStartMin) / axisSpanMin)) * ganttW;
        const barEnd = ganttX + Math.max(0, Math.min(1, (setMin - axisStartMin) / axisSpanMin)) * ganttW;
        const barW = Math.max(24, barEnd - barX);

        svg.appendChild(_v228SvgEl('rect', { x: 26, y: y0 + 2, width: 14, height: 22, rx: 3, fill: String(lk.shade_palette_hex || '#D4A373'), stroke: '#CBD5E1', 'stroke-width': 0.8 }));
        const lbl = _v228SvgEl('text', { x: 46, y: y0 + 16, fill: '#F8FAFC', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.8, 'font-weight': 700 });
        lbl.textContent = String(lk.talent_id || 'TAL') + ' · ' + String(lk.look_id || 'HMU');
        svg.appendChild(lbl);

        const turnOk = lk.turnaround_ok !== false && Number(lk.turnaround_hours || 12) >= 12.0;
        svg.appendChild(_v228SvgEl('rect', {
          x: barX.toFixed(1), y: y0 + 2, width: barW.toFixed(1), height: 22, rx: 4,
          fill: turnOk ? '#0369A1' : '#7F1D1D', stroke: turnOk ? '#38BDF8' : '#EF4444', 'stroke-width': 1.2
        }));
        const bTxt = _v228SvgEl('text', { x: (barX + 6).toFixed(1), y: y0 + 16, fill: '#FFFFFF', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.3, 'font-weight': 700 });
        bTxt.textContent = String(lk.talent_call_hhmm || '06:00') + '→' + String(lk.set_call_hhmm || '07:00') + ' (' + Number(lk.chair_time_minutes || 45) + 'm · ' + Number(lk.turnaround_hours || 12).toFixed(1) + 'h)';
        svg.appendChild(bTxt);
      });

      // Right Panel: 13-Week Holding & DCO Edit Residual Breakdown
      svg.appendChild(_v228SvgEl('rect', { x: 568, y: 14, width: 338, height: 222, rx: 6, fill: '#0B1120', stroke: '#334155', 'stroke-width': 1.2 }));
      const hdrR = _v228SvgEl('text', { x: 582, y: 34, fill: '#BAE6FD', 'font-family': 'JetBrains Mono, monospace', 'font-size': 10.5, 'font-weight': 700 });
      hdrR.textContent = '13-WK HOLDING & DCO RESIDUAL BREAKDOWN';
      svg.appendChild(hdrR);

      const baseUsd = Number(V228_CASTING_STATE.base_session_total_usd || 0);
      const holdUsd = Number(V228_CASTING_STATE.holding_fees_total_usd || 0);
      const dcoUsd = Number(V228_CASTING_STATE.dco_residual_multiplier_usd || 0);
      const totalUsd = Math.max(1, Number(V228_CASTING_STATE.total_casting_cost_usd || (baseUsd + holdUsd + dcoUsd)));
      const capUsd = Math.max(totalUsd, Number(V228_CASTING_STATE.aicp_section_h_cap_usd || totalUsd));

      const buckets = [
        { label: 'Session Base Fees', val: baseUsd, color: '#38BDF8' },
        { label: '13-Wk Holding Fees', val: holdUsd, color: '#10B981' },
        { label: 'DCO Edit Surcharges', val: dcoUsd, color: '#F59E0B' }
      ];
      buckets.forEach((bk, bi) => {
        const by = 54 + bi * 42;
        const pct = Math.min(100, (bk.val / totalUsd) * 100);
        const bt = _v228SvgEl('text', { x: 582, y: by, fill: '#E2E8F0', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.2, 'font-weight': 700 });
        bt.textContent = bk.label + ': $' + bk.val.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' (' + pct.toFixed(1) + '%)';
        svg.appendChild(bt);
        svg.appendChild(_v228SvgEl('rect', { x: 582, y: by + 8, width: 308, height: 14, rx: 3, fill: '#1E293B' }));
        svg.appendChild(_v228SvgEl('rect', { x: 582, y: by + 8, width: Math.max(6, (pct / 100) * 308).toFixed(1), height: 14, rx: 3, fill: bk.color }));
      });

      svg.appendChild(_v228SvgEl('rect', { x: 582, y: 184, width: 308, height: 40, rx: 5, fill: '#141722', stroke: '#FACC15', 'stroke-width': 1.2 }));
      const totTxt = _v228SvgEl('text', { x: 592, y: 201, fill: '#FACC15', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9.5, 'font-weight': 700 });
      totTxt.textContent = 'Total Ledger: $' + totalUsd.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' / Cap $' + capUsd.toLocaleString();
      svg.appendChild(totTxt);

      const c2paTxt = _v228SvgEl('text', { x: 592, y: 216, fill: V228_CASTING_STATE.all_c2pa_consented !== false ? '#A7F3D0' : '#FECACA', 'font-family': 'JetBrains Mono, monospace', 'font-size': 8.8 });
      c2paTxt.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Earliest Call: ' + String(activeSc.earliest_talent_call_hhmm || '06:00') + ' · C2PA: ' + (activeSc.all_c2pa_consented !== false ? 'VERIFIED' : 'BLOCKED');
      svg.appendChild(c2paTxt);

      const leg = _v228SvgEl('text', { x: 16, y: 254, fill: '#CBD5E1', 'font-family': 'JetBrains Mono, monospace', 'font-size': 9 });
      leg.textContent = 'Swatch: Locked ΔE Shade · Blue Bar: HMU Chair Offset (12h+ Turnaround) · Residuals: Base + 13-Wk Holding + DCO Edits';
      svg.appendChild(leg);
    };

    window.syncV228CastingPlayhead = function(sceneIdx) {
      const sIdx = Number(sceneIdx || _v228ActivePlayheadScene || 1);
      const sceneCasting = V228_CASTING_STATE.scene_casting || [];
      const activeSc = sceneCasting.find((sc) => Number(sc.scene_number) === sIdx) || sceneCasting[0];
      window.renderV228CastingHmuSvg(sIdx);
      const readout = document.getElementById('v228-cast-readout');
      if (readout && activeSc) {
        readout.textContent = 'SC' + String(sIdx).padStart(2, '0') + ' Active · Talent: ' + (activeSc.talent_ids || []).join(', ') + ' · Call ' + String(activeSc.earliest_talent_call_hhmm || '06:00') + ' · Max Chair ' + Number(activeSc.max_chair_minutes || 45) + 'm · ' + (activeSc.turnaround_ok !== false ? '12h OK' : 'TURNAROUND ALERT');
      }
    };

    window.toggleV228CastingHmuHUD = function(forceOpen) {
      const modal = document.getElementById('modal-casting-hmu');
      const btn = document.getElementById('btn-casting-hmu-animatic');
      if (!modal) return;
      const shouldOpen = forceOpen !== undefined ? Boolean(forceOpen) : !v228CastingHmuOpen;
      if (!shouldOpen && !v228CastingHmuOpen) return;
      const openerEl = document.activeElement;
      if (shouldOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('castinghmu');
        if (v228EquipmentRentalOpen) window.toggleV228EquipmentRentalHUD(false);
      }
      v228CastingHmuOpen = shouldOpen;
      window.v228CastingHmuOpen = shouldOpen;
      if (btn) {
        btn.classList.toggle('active', shouldOpen);
        btn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      }
      if (shouldOpen) {
        lastV228CastingOpener = openerEl;
        modal.style.display = 'flex';
        window.syncV228CastingPlayhead(_v228ActivePlayheadScene);
        const closeBtn = document.getElementById('v228CastingHmuCloseBtn');
        if (closeBtn) closeBtn.focus();
        _v228ShowToast('🎭 Casting Roster, HMU & SAG-AFTRA Residuals HUD: ACTIVE [>]');
      } else {
        modal.style.display = 'none';
        if (lastV228CastingOpener && typeof lastV228CastingOpener.focus === 'function') lastV228CastingOpener.focus();
        else if (btn && typeof btn.focus === 'function') btn.focus();
      }
    };

    window.downloadV228SagLedgerCsv = function() {
      const contracts = V228_CASTING_STATE.contracts || [];
      const rows = [['Talent_ID', 'Character_Or_Role', 'Category', 'Union_Status', 'Taft_Hartley', 'Session_Fee_USD', 'Hazard_Pay_USD', 'Holding_13Wk_USD', 'DCO_Edit_Multiplier', 'DCO_Residual_Surcharge_USD', 'Total_Talent_Cost_USD', 'C2PA_Consent_Verified', 'Residual_Status', 'Scenes']];
      contracts.forEach((ct) => {
        rows.push([
          ct.talent_id || '', ct.character_or_role || '', ct.contract_category || '',
          ct.union_status || '', Boolean(ct.taft_hartley_required),
          ct.session_fee_usd || 0, ct.hazard_pay_usd || 0, ct.holding_fee_13wk_usd || 0,
          ct.dco_edit_multiplier || 1.0, ct.dco_residual_surcharge_usd || 0,
          ct.total_talent_cost_usd || 0, Boolean(ct.c2pa_consent_verified !== false),
          ct.residual_status || 'session_cleared', (ct.scene_numbers || []).join(';')
        ]);
      });
      _v228DownloadBlob(
        rows.map((r) => r.map(_v228CsvCell).join(',')).join('\\n') + '\\n',
        'text/csv;charset=utf-8;',
        'sag_session_residual_ledger.csv',
        'Downloaded sag_session_residual_ledger.csv'
      );
    };

    window.downloadV228HmuBibleMd = function() {
      const st = V228_CASTING_STATE;
      const lines = [
        '# HMU Continuity Bible & Call Sheet Offset: ' + (st.project_title || 'Omni Production'),
        '',
        '- **Union Signatory**: `' + (st.union_signatory || 'SAG-AFTRA Commercial') + '`',
        '- **12h Turnaround Verified**: `' + String(st.turnaround_ok !== false) + '` · **C2PA Talent Consent**: `' + String(st.all_c2pa_consented !== false) + '`',
        '- **Max HMU Chair Time**: `' + Number(st.hmu_max_chair_minutes || 45) + ' min`',
        '',
        '## Per-Scene HMU Continuity Looks',
        '| Look ID | Talent | Scene | HMU State | Talent Call | Set Call | Chair (m) | Turnaround (h) | Shade Hex | Notes |',
        '|---|---|---|---|---|---|---|---|---|---|'
      ];
      (st.hmu_looks || []).forEach((lk) => {
        lines.push('| `' + (lk.look_id || '') + '` | `' + (lk.talent_id || '') + '` | SC' + String(lk.scene_number || 1).padStart(2, '0') + ' | `' + (lk.hmu_state || 'clean_base') + '` | ' + (lk.talent_call_hhmm || '06:00') + ' | ' + (lk.set_call_hhmm || '07:00') + ' | ' + Number(lk.chair_time_minutes || 45) + ' | ' + Number(lk.turnaround_hours || 12).toFixed(1) + 'h | `' + (lk.shade_palette_hex || '#D4A373') + '` | ' + String(lk.continuity_notes || '').replace(/\\|/g, '/') + ' |');
      });
      _v228DownloadBlob(
        lines.join('\\n') + '\\n',
        'text/markdown;charset=utf-8;',
        'hmu_continuity_bible.md',
        'Downloaded hmu_continuity_bible.md'
      );
    };

    window.initV228HUDs = function() {
      if (_v228Initialized) return;
      _v228Initialized = true;
      const eqModal = document.getElementById('modal-equipment-rental');
      const castModal = document.getElementById('modal-casting-hmu');
      _v228TrapFocus(eqModal, () => toggleV228EquipmentRentalHUD(false));
      _v228TrapFocus(castModal, () => toggleV228CastingHmuHUD(false));
      if (eqModal) {
        eqModal.addEventListener('click', (e) => {
          if (e.target === eqModal) toggleV228EquipmentRentalHUD(false);
        });
      }
      if (castModal) {
        castModal.addEventListener('click', (e) => {
          if (e.target === castModal) toggleV228CastingHmuHUD(false);
        });
      }
      _v228RegisterCommands();
      if (typeof window.registerHudModal === 'function') {
        window.registerHudModal({
          id: 'equipmentrental',
          toggleFn: window.toggleV228EquipmentRentalHUD,
          closeFn: () => window.toggleV228EquipmentRentalHUD(false),
          isOpenFn: () => Boolean(window.v228EquipmentRentalOpen)
        });
        window.registerHudModal({
          id: 'castinghmu',
          toggleFn: window.toggleV228CastingHmuHUD,
          closeFn: () => window.toggleV228CastingHmuHUD(false),
          isOpenFn: () => Boolean(window.v228CastingHmuOpen)
        });
      }
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? evt.sceneIndex : evt);
        if (sIdx && !Number.isNaN(sIdx)) _v228ActivePlayheadScene = sIdx;
        if (window.v228EquipmentRentalOpen) {
          window.syncV228EquipmentPlayhead(_v228ActivePlayheadScene);
        }
        if (window.v228CastingHmuOpen) {
          window.syncV228CastingPlayhead(_v228ActivePlayheadScene);
        }
      });
      window.renderV228EquipmentSvg(1);
      window.renderV228CastingHmuSvg(1);
    };

    document.addEventListener('DOMContentLoaded', () => {
      if (typeof initV228HUDs === 'function') initV228HUDs();
    });
    """

    return (
        js_template
        .replace("__EQUIPMENT_JSON__", eq_json)
        .replace("__CASTING_JSON__", cast_json)
    )


def build_v228_hud_bundle(
    bible: Any,
    scenes_payload: Any = None,
    output_dir: Optional[Any] = None,
) -> Dict[str, str]:
    """Builds Dark-Room Cinema v2.28.0 HUD bundle returning css, html, js, buttons, modals_html, scripts_html, and individual buttons."""
    _ = output_dir
    equipment_state = synthesize_v228_equipment_rental_state(bible, scenes_payload=scenes_payload)
    casting_state = synthesize_v228_casting_hmu_state(bible, scenes_payload=scenes_payload)

    btn_equipment_rental = (
        '            <button type="button" class="btn-dit-lut" id="btn-equipment-rental-animatic" '
        'onclick="toggleV228EquipmentRentalHUD()" '
        'aria-label="Camera, Grip and Electric Equipment Rental, Prep Checkout and Truck-Pack HUD [&lt;]" '
        'aria-expanded="false" aria-controls="modal-equipment-rental" '
        'title="Camera &amp; G&amp;E Equipment Rental (&lt;)">\n'
        '              🎥 G&amp;E Rental [&lt;]\n'
        '            </button>'
    )
    btn_casting_hmu = (
        '            <button type="button" class="btn-dof" id="btn-casting-hmu-animatic" '
        'onclick="toggleV228CastingHmuHUD()" '
        'aria-label="Casting Roster, HMU Continuity and SAG-AFTRA Residual Ledger HUD [&gt;]" '
        'aria-expanded="false" aria-controls="modal-casting-hmu" '
        'title="Casting Roster, HMU &amp; SAG Residuals (&gt;)">\n'
        '              🎭 Casting &amp; HMU [&gt;]\n'
        '            </button>'
    )

    modals_html = build_v228_hud_html(
        bible,
        scenes_data=scenes_payload,
        equipment_state=equipment_state,
        casting_state=casting_state,
    )
    scripts_html = build_v228_hud_js(
        bible,
        scenes_data=scenes_payload,
        equipment_state=equipment_state,
        casting_state=casting_state,
    )

    return {
        "css": build_v228_hud_css(),
        "html": modals_html,
        "js": scripts_html,
        "buttons": btn_equipment_rental + "\n" + btn_casting_hmu,
        "modals_html": modals_html,
        "scripts_html": scripts_html,
        "btn_equipment_rental": btn_equipment_rental,
        "btn_casting_hmu": btn_casting_hmu,
    }


__all__ = [
    "synthesize_v228_equipment_rental_state",
    "synthesize_v228_casting_hmu_state",
    "build_v228_hud_css",
    "build_v228_hud_html",
    "build_v228_hud_js",
    "build_v228_hud_bundle",
]
