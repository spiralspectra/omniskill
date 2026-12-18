"""Modular Dark-Room Cinema HUD Components for PM-FEAT-079 (Production Transportation, Fleet Axle/HOS & Basecamp Logistics)
and PM-FEAT-080 (Camera Exposure, Incident Photometry & EMVA 1288 SNR).
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, Iterable, List, Optional

from omni_director.schemas import MasterProductionBible, __version__, is_mode_b, neutralize_csv_cell
from omni_director.tools.camera_exposure_photometry import (
    HARD_IR_POLLUTION_ND_OD,
    HARD_MAX_CLIP_STOPS,
    HARD_MAX_LOCKED_AIRY_RATIO,
    HARD_MAX_LOCKED_DELTA_EV,
    HARD_MAX_LOCKED_PAN_JUDDER_RATIO,
    HARD_MIN_DR_STOPS,
    HARD_MIN_SNR_DB,
    MODE_A_MAX_ABS_DELTA_EV,
    MODE_A_MAX_AIRY_RATIO,
    MODE_A_MAX_CLIP_STOPS,
    MODE_A_MAX_PAN_JUDDER_RATIO,
    MODE_A_MIN_DR_STOPS,
    MODE_A_MIN_SNR_DB,
    MODE_B_MAX_ABS_DELTA_EV,
    MODE_B_MAX_AIRY_RATIO,
    MODE_B_MAX_CLIP_STOPS,
    MODE_B_MAX_INTER_SCENE_EV_JUMP,
    MODE_B_MAX_PAN_JUDDER_RATIO,
    MODE_B_MIN_DR_STOPS,
    MODE_B_MIN_SNR_DB,
    synthesize_camera_exposure_manifest,
)
from omni_director.tools.transportation_fleet import (
    FEDERAL_BRIDGE_MAX_LB,
    FMCSA_MAX_7DAY_HOURS,
    FMCSA_MAX_DRIVING_HOURS,
    FMCSA_MAX_ON_DUTY_HOURS,
    FMCSA_MIN_REST_HOURS,
    HARD_MAX_CURB_OVERFLOW_FACTOR,
    HARD_MAX_GVWR_PCT,
    HARD_MIN_HORIZONTAL_CLEARANCE_M,
    HARD_MIN_RANGE_RESERVE_PCT,
    HARD_MIN_VERTICAL_CLEARANCE_M,
    LB_TO_KG,
    MODE_A_MAX_CURB_UTIL_PCT,
    MODE_A_MAX_DRIVING_HOURS,
    MODE_A_MAX_GVWR_PCT,
    MODE_A_MAX_ON_DUTY_HOURS,
    MODE_A_MIN_HORIZONTAL_CLEARANCE_M,
    MODE_A_MIN_RANGE_RESERVE_PCT,
    MODE_A_MIN_REST_HOURS,
    MODE_A_MIN_VERTICAL_CLEARANCE_M,
    MODE_B_MAX_CURB_UTIL_PCT,
    MODE_B_MAX_DRIVING_HOURS,
    MODE_B_MAX_GVWR_PCT,
    MODE_B_MAX_ON_DUTY_HOURS,
    MODE_B_MIN_HORIZONTAL_CLEARANCE_M,
    MODE_B_MIN_RANGE_RESERVE_PCT,
    MODE_B_MIN_REST_HOURS,
    MODE_B_MIN_VERTICAL_CLEARANCE_M,
    SINGLE_AXLE_LIMIT_KG,
    TANDEM_AXLE_LIMIT_KG,
    synthesize_transportation_fleet_manifest,
)

__version__ = __version__

_MISSING = object()


def _strict_bool(val: Any, default: bool = False) -> bool:
    """Strictly parses boolean values, treating 'false', '0', 'no', 'off', '' as False."""
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        if not math.isfinite(val):
            return default
        return bool(val != 0)
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in ("false", "0", "no", "off", "", "none", "null"):
            return False
        if norm in ("true", "1", "yes", "on"):
            return True
        return default
    return bool(val)


def _sanitize_csv_cell(value: Any) -> str:
    """Delegates to canonical schemas.neutralize_csv_cell for CSV formula neutralization."""
    return neutralize_csv_cell(value)


def _safe_float(value: Any, default: float = 0.0) -> float:
    """Preserves exact 0.0 values while replacing None/bool/NaN/Inf with finite default."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return f if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


def _finite_int(value: Any, default: int = 0) -> int:
    """Converts value safely to int, preserving 0 while falling back on None/bool/non-finite."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return int(round(f)) if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


def _first_present(obj: Any, keys: Iterable[str], default: Any = None) -> Any:
    """Returns the first non-None attribute/key present on obj, strictly preserving 0, 0.0, and False."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        for k in keys:
            if k in obj and obj[k] is not None:
                return obj[k]
        return default
    for k in keys:
        val = getattr(obj, k, _MISSING)
        if val is not _MISSING and val is not None:
            return val
    return default


def _enum_val(val: Any, default: str = "") -> str:
    """Extracts raw value from Enum instances or returns string representation."""
    if val is None:
        return default
    return str(getattr(val, "value", val))


def _is_mode_b(mode: Any) -> bool:
    """Returns True when storytelling mode is Mode B (Continuous Extension / Oner) via canonical schemas.is_mode_b."""
    return bool(is_mode_b(mode))


def _str_list(val: Any) -> List[str]:
    """Normalizes list/tuple/string into a clean list of strings."""
    if val is None:
        return []
    if isinstance(val, str):
        return [val] if val.strip() else []
    if isinstance(val, (list, tuple, set)):
        return [str(item) for item in val if item is not None and str(item).strip()]
    return [str(val)]


def _unwrap_bible(bible_or_bundle: Any) -> Any:
    """Accepts either a ProductionBundle, MasterProductionBible, or dict."""
    if bible_or_bundle is None:
        return None
    if isinstance(bible_or_bundle, dict):
        return bible_or_bundle.get("bible", bible_or_bundle)
    inner = getattr(bible_or_bundle, "bible", None)
    return inner if inner is not None else bible_or_bundle


def _sanitize_json_value(obj: Any) -> Any:
    """Recursively replaces non-finite floats (NaN/Inf) with finite 0.0."""
    if isinstance(obj, float):
        return 0.0 if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {str(k): _sanitize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json_value(v) for v in obj]
    return obj


def _escape_json_for_script(payload: Any) -> str:
    """Serializes JSON safely for embedding inside HTML <script> blocks using single-pass regex."""
    serialized = json.dumps(_sanitize_json_value(payload), allow_nan=False)
    subs = {
        "<": r"\u003c",
        ">": r"\u003e",
        "&": r"\u0026",
        "\u2028": r"\u2028",
        "\u2029": r"\u2029",
    }
    return re.sub(r"[<>&  ]", lambda m: subs[m.group(0)], serialized)


# ---------------------------------------------------------------------------
# PM-FEAT-079: Transportation & Basecamp Fleet Normalization (Exact schemas.py Parity)
# ---------------------------------------------------------------------------


def _normalize_vehicle_spec(v: Any) -> Dict[str, Any]:
    """Normalizes vehicle load spec matching FleetVehicleLoadSpec, strictly preserving finite 0.0 values."""
    if v is None:
        return {
            "vehicle_id": "TRK-01",
            "vehicle_class": "grip_10ton",
            "propulsion": "hvo_renewable_diesel",
            "gvwr_kg": 15000.0,
            "curb_weight_kg": 7500.0,
            "payload_kg": 4200.0,
            "gross_weight_kg": 11700.0,
            "gvwr_utilization_pct": 78.0,
            "axle_count": 3,
            "outer_axle_spacing_ft": 24.0,
            "is_tandem_axle": True,
            "bridge_limit_kg": 24493.99,
            "max_axle_load_kg": 7800.0,
            "axle_limit_kg": TANDEM_AXLE_LIMIT_KG,
            "bridge_margin_kg": 12793.99,
            "oversize_permit_approved": False,
            "length_m": 10.2,
            "width_m": 2.55,
            "height_m": 3.85,
            "wheelbase_m": 6.2,
            "front_overhang_m": 1.4,
            "min_turning_radius_m": 9.5,
            "stall_lon": -118.3287,
            "stall_lat": 34.0928,
            "overweight_hold": False,
            "is_clean_propulsion": True,
        }
    vid = str(_first_present(v, ("vehicle_id",), "TRK-01"))
    vcls = _enum_val(_first_present(v, ("vehicle_class",), "grip_10ton"), "grip_10ton")
    prop = _enum_val(_first_present(v, ("propulsion",), "hvo_renewable_diesel"), "hvo_renewable_diesel")
    gvwr = _safe_float(_first_present(v, ("gvwr_kg",), 15000.0), 15000.0)
    curb = _safe_float(_first_present(v, ("curb_weight_kg", "tare_weight_kg"), 7500.0), 7500.0)
    payload = _safe_float(_first_present(v, ("payload_kg", "cargo_payload_kg"), 4200.0), 4200.0)
    gross = _safe_float(_first_present(v, ("gross_weight_kg",), curb + payload), curb + payload)
    util = _safe_float(_first_present(v, ("gvwr_utilization_pct",), (gross / gvwr * 100.0) if gvwr > 0 else 0.0), (gross / gvwr * 100.0) if gvwr > 0 else 0.0)
    axles = _finite_int(_first_present(v, ("axle_count",), 3), 3)
    spacing = _safe_float(_first_present(v, ("outer_axle_spacing_ft",), 24.0), 24.0)
    tandem = _strict_bool(_first_present(v, ("is_tandem_axle",), True), default=True)
    bridge_limit = _safe_float(_first_present(v, ("bridge_limit_kg", "bridge_formula_weight_limit_kg"), 24493.99), 24493.99)
    max_axle = _safe_float(_first_present(v, ("max_axle_load_kg", "drive_axle_load_kg"), 7800.0), 7800.0)
    axle_limit = TANDEM_AXLE_LIMIT_KG if tandem else SINGLE_AXLE_LIMIT_KG
    bridge_margin = bridge_limit - gross
    permit = _strict_bool(_first_present(v, ("oversize_permit_approved",), False), default=False)
    length = _safe_float(_first_present(v, ("length_m",), 10.2), 10.2)
    width = _safe_float(_first_present(v, ("width_m",), 2.55), 2.55)
    height = _safe_float(_first_present(v, ("height_m",), 3.85), 3.85)
    wheelbase = _safe_float(_first_present(v, ("wheelbase_m",), 6.2), 6.2)
    front_overhang = _safe_float(_first_present(v, ("front_overhang_m",), 1.4), 1.4)
    turning_radius = _safe_float(_first_present(v, ("min_turning_radius_m",), 9.5), 9.5)
    stall_lon = _safe_float(_first_present(v, ("stall_lon",), -118.3287), -118.3287)
    stall_lat = _safe_float(_first_present(v, ("stall_lat",), 34.0928), 34.0928)
    overweight = _strict_bool(_first_present(v, ("overweight_hold", "axle_overweight"), (gross > gvwr) or (bridge_margin < 0.0) or (max_axle > axle_limit)), default=False)
    is_clean = prop in ("battery_electric_ev", "hvo_renewable_diesel")

    return {
        "vehicle_id": vid,
        "vehicle_class": vcls,
        "propulsion": prop,
        "gvwr_kg": round(gvwr, 2),
        "curb_weight_kg": round(curb, 2),
        "payload_kg": round(payload, 2),
        "gross_weight_kg": round(gross, 2),
        "gvwr_utilization_pct": round(util, 2),
        "axle_count": axles,
        "outer_axle_spacing_ft": round(spacing, 2),
        "is_tandem_axle": tandem,
        "bridge_limit_kg": round(bridge_limit, 2),
        "max_axle_load_kg": round(max_axle, 2),
        "axle_limit_kg": round(axle_limit, 2),
        "bridge_margin_kg": round(bridge_margin, 2),
        "oversize_permit_approved": permit,
        "length_m": round(length, 2),
        "width_m": round(width, 2),
        "height_m": round(height, 2),
        "wheelbase_m": round(wheelbase, 2),
        "front_overhang_m": round(front_overhang, 2),
        "min_turning_radius_m": round(turning_radius, 2),
        "stall_lon": round(stall_lon, 6),
        "stall_lat": round(stall_lat, 6),
        "overweight_hold": overweight,
        "is_clean_propulsion": is_clean,
    }


def _normalize_hos_spec(hos: Any) -> Dict[str, Any]:
    """Normalizes driver HOS shift spec matching DriverHosShiftSpec."""
    if hos is None:
        return {
            "driver_id": "DRV-01",
            "cdl_class": "Class A",
            "driving_hours_today": 6.5,
            "on_duty_hours_today": 10.0,
            "off_duty_rest_hours": 11.5,
            "rolling_7day_hours": 46.0,
            "relief_driver_assigned": False,
            "hos_compliant": True,
            "hos_hold": False,
        }
    did = str(_first_present(hos, ("driver_id",), "DRV-01"))
    cdl = str(_first_present(hos, ("cdl_class",), "Class A"))
    drv = _safe_float(_first_present(hos, ("driving_hours_today", "driving_hours"), 6.5), 6.5)
    ond = _safe_float(_first_present(hos, ("on_duty_hours_today", "total_on_duty_hours"), 10.0), 10.0)
    rst = _safe_float(_first_present(hos, ("off_duty_rest_hours", "rest_duration_hours"), 11.5), 11.5)
    r7 = _safe_float(_first_present(hos, ("rolling_7day_hours", "cycle_7day_hours"), 46.0), 46.0)
    relief = _strict_bool(_first_present(hos, ("relief_driver_assigned",), False), default=False)
    comp = _strict_bool(_first_present(hos, ("hos_compliant", "fmcsa_compliant"), True), default=True)
    hold = _strict_bool(_first_present(hos, ("hos_hold",), not comp or drv > FMCSA_MAX_DRIVING_HOURS or ond > FMCSA_MAX_ON_DUTY_HOURS or rst < FMCSA_MIN_REST_HOURS or r7 > FMCSA_MAX_7DAY_HOURS), default=False)

    return {
        "driver_id": did,
        "cdl_class": cdl,
        "driving_hours_today": round(drv, 2),
        "on_duty_hours_today": round(ond, 2),
        "off_duty_rest_hours": round(rst, 2),
        "rolling_7day_hours": round(r7, 2),
        "relief_driver_assigned": relief,
        "hos_compliant": comp,
        "hos_hold": hold,
    }


_normalize_driver_hos_spec = _normalize_hos_spec


def _normalize_basecamp_spec(bc: Any) -> Dict[str, Any]:
    """Normalizes basecamp swept path and curb footprint spec matching BasecampSweptPathSpec."""
    if bc is None:
        return {
            "basecamp_name": "Primary Studio Lot Basecamp",
            "center_lon": -118.3287,
            "center_lat": 34.0928,
            "corridor_width_m": 9.5,
            "overhead_clearance_m": 4.6,
            "allocated_curb_m": 85.0,
            "overflow_lot_secured": False,
            "design_vehicle_min_turning_radius_m": 9.5,
            "design_vehicle_width_m": 2.55,
            "design_vehicle_wheelbase_m": 6.2,
            "design_vehicle_front_overhang_m": 1.4,
            "design_vehicle_height_m": 3.85,
            "min_turning_radius_m": 9.5,
            "vehicle_width_m": 2.55,
            "wheelbase_m": 6.2,
            "front_overhang_m": 1.4,
            "vehicle_height_m": 3.85,
            "outer_swept_radius_m": 12.13,
            "inner_swept_radius_m": 7.20,
            "swept_path_width_m": 4.93,
            "horizontal_clearance_margin_m": 4.57,
            "vertical_clearance_margin_m": 0.75,
            "required_curb_m": 48.0,
            "curb_utilization_pct": 56.47,
            "access_hold": False,
        }
    bname = str(_first_present(bc, ("basecamp_name", "location_id"), "Primary Studio Lot Basecamp"))
    clon = _safe_float(_first_present(bc, ("center_lon",), -118.3287), -118.3287)
    clat = _safe_float(_first_present(bc, ("center_lat",), 34.0928), 34.0928)
    corr = _safe_float(_first_present(bc, ("corridor_width_m", "access_road_width_m"), 9.5), 9.5)
    ovhd = _safe_float(_first_present(bc, ("overhead_clearance_m", "vertical_clearance_m"), 4.6), 4.6)
    curb_alloc = _safe_float(_first_present(bc, ("allocated_curb_m", "available_curb_m"), 85.0), 85.0)
    overflow = _strict_bool(_first_present(bc, ("overflow_lot_secured",), False), default=False)

    tr = _safe_float(_first_present(bc, ("design_vehicle_min_turning_radius_m", "min_turning_radius_m", "turning_radius_m"), 9.5), 9.5)
    vw = _safe_float(_first_present(bc, ("design_vehicle_width_m", "vehicle_width_m"), 2.55), 2.55)
    wb = _safe_float(_first_present(bc, ("design_vehicle_wheelbase_m", "wheelbase_m"), 6.2), 6.2)
    fo = _safe_float(_first_present(bc, ("design_vehicle_front_overhang_m", "front_overhang_m"), 1.4), 1.4)
    vh = _safe_float(_first_present(bc, ("design_vehicle_height_m", "vehicle_height_m"), 3.85), 3.85)

    outer_r = _safe_float(_first_present(bc, ("outer_swept_radius_m",), math.sqrt((tr + vw)**2 + (wb + fo)**2) if tr > 0 else 12.13), 12.13)
    inner_r = _safe_float(_first_present(bc, ("inner_swept_radius_m",), math.sqrt(max(0.0, tr**2 - wb**2)) if tr > wb else 7.20), 7.20)
    swept = _safe_float(_first_present(bc, ("swept_path_width_m", "swept_path_clearance_m"), outer_r - inner_r), outer_r - inner_r)
    horiz_margin = _safe_float(_first_present(bc, ("horizontal_clearance_margin_m",), corr - swept), corr - swept)
    vert_margin = _safe_float(_first_present(bc, ("vertical_clearance_margin_m",), ovhd - vh), ovhd - vh)
    req_curb = _safe_float(_first_present(bc, ("required_curb_m", "total_curb_linear_m"), 48.0), 48.0)
    curb_util = _safe_float(_first_present(bc, ("curb_utilization_pct",), (req_curb / curb_alloc * 100.0) if curb_alloc > 0 else 0.0), (req_curb / curb_alloc * 100.0) if curb_alloc > 0 else 0.0)
    access_hold = _strict_bool(_first_present(bc, ("access_hold",), (horiz_margin < 0.0) or (vert_margin < 0.0) or (curb_util > 100.0 and not overflow)), default=False)

    return {
        "basecamp_name": bname,
        "center_lon": round(clon, 6),
        "center_lat": round(clat, 6),
        "corridor_width_m": round(corr, 2),
        "overhead_clearance_m": round(ovhd, 2),
        "allocated_curb_m": round(curb_alloc, 2),
        "overflow_lot_secured": overflow,
        "design_vehicle_min_turning_radius_m": round(tr, 2),
        "design_vehicle_width_m": round(vw, 2),
        "design_vehicle_wheelbase_m": round(wb, 2),
        "design_vehicle_front_overhang_m": round(fo, 2),
        "design_vehicle_height_m": round(vh, 2),
        "min_turning_radius_m": round(tr, 2),
        "vehicle_width_m": round(vw, 2),
        "wheelbase_m": round(wb, 2),
        "front_overhang_m": round(fo, 2),
        "vehicle_height_m": round(vh, 2),
        "outer_swept_radius_m": round(outer_r, 2),
        "inner_swept_radius_m": round(inner_r, 2),
        "swept_path_width_m": round(swept, 2),
        "horizontal_clearance_margin_m": round(horiz_margin, 2),
        "vertical_clearance_margin_m": round(vert_margin, 2),
        "required_curb_m": round(req_curb, 2),
        "curb_utilization_pct": round(curb_util, 2),
        "access_hold": access_hold,
    }


def _normalize_unit_move_spec(um: Any) -> Dict[str, Any]:
    """Normalizes unit move & energy propulsion spec matching UnitMoveEnergySpec."""
    if um is None:
        return {
            "origin_name": "Stage Basecamp Alpha",
            "destination_name": "Hero Exterior Set",
            "origin_lon": -118.3287,
            "origin_lat": 34.0928,
            "dest_lon": -118.2437,
            "dest_lat": 34.0522,
            "distance_km": 18.0,
            "avg_convoy_speed_kmh": 42.0,
            "staging_buffer_min": 20.0,
            "unit_move_total_min": 45.71,
            "curfew_window_min": 90.0,
            "hard_curfew_locked": True,
            "propulsion": "hvo_renewable_diesel",
            "fuel_liters_consumed": 14.0,
            "ev_energy_kwh": 42.0,
            "grid_carbon_intensity_kg_per_kwh": 0.22,
            "hybrid_ev_share_pct": 45.0,
            "tank_or_battery_range_km": 260.0,
            "range_reserve_pct": 93.08,
            "fleet_co2e_kg": 7.56,
            "curfew_hold": False,
        }
    orig = str(_first_present(um, ("origin_name", "origin_label"), "Stage Basecamp Alpha"))
    dest = str(_first_present(um, ("destination_name", "destination_label"), "Hero Exterior Set"))
    olon = _safe_float(_first_present(um, ("origin_lon",), -118.3287), -118.3287)
    olat = _safe_float(_first_present(um, ("origin_lat",), 34.0928), 34.0928)
    dlon = _safe_float(_first_present(um, ("dest_lon",), -118.2437), -118.2437)
    dlat = _safe_float(_first_present(um, ("dest_lat",), 34.0522), 34.0522)
    dist = _safe_float(_first_present(um, ("distance_km",), 18.0), 18.0)
    speed = _safe_float(_first_present(um, ("avg_convoy_speed_kmh",), 42.0), 42.0)
    staging = _safe_float(_first_present(um, ("staging_buffer_min",), 20.0), 20.0)
    calc_total = ((dist / speed * 60.0) if speed > 0 else 0.0) + staging
    total_min = _safe_float(_first_present(um, ("unit_move_total_min", "estimated_travel_min"), calc_total), calc_total)
    curfew_win = _safe_float(_first_present(um, ("curfew_window_min",), 90.0), 90.0)
    curfew_locked = _strict_bool(_first_present(um, ("hard_curfew_locked",), True), default=True)
    prop = _enum_val(_first_present(um, ("propulsion",), "hvo_renewable_diesel"), "hvo_renewable_diesel")
    fuel = _safe_float(_first_present(um, ("fuel_liters_consumed", "hvo_consumption_liters", "diesel_consumption_liters"), 14.0), 14.0)
    ev_kwh = _safe_float(_first_present(um, ("ev_energy_kwh", "electric_kwh"), 42.0), 42.0)
    grid_ci = _safe_float(_first_present(um, ("grid_carbon_intensity_kg_per_kwh",), 0.22), 0.22)
    ev_share = _safe_float(_first_present(um, ("hybrid_ev_share_pct",), 45.0), 45.0)
    range_km = _safe_float(_first_present(um, ("tank_or_battery_range_km",), 260.0), 260.0)
    reserve = _safe_float(_first_present(um, ("range_reserve_pct",), ((range_km - dist) / range_km * 100.0) if range_km > 0 else 90.0), 90.0)
    co2e = _safe_float(_first_present(um, ("fleet_co2e_kg", "total_co2e_kg"), 7.56), 7.56)
    curf_hold = _strict_bool(_first_present(um, ("curfew_hold",), (total_min > curfew_win) or (reserve < HARD_MIN_RANGE_RESERVE_PCT)), default=False)

    return {
        "origin_name": orig,
        "destination_name": dest,
        "origin_lon": round(olon, 6),
        "origin_lat": round(olat, 6),
        "dest_lon": round(dlon, 6),
        "dest_lat": round(dlat, 6),
        "distance_km": round(dist, 2),
        "avg_convoy_speed_kmh": round(speed, 2),
        "staging_buffer_min": round(staging, 2),
        "unit_move_total_min": round(total_min, 2),
        "curfew_window_min": round(curfew_win, 2),
        "hard_curfew_locked": curfew_locked,
        "propulsion": prop,
        "fuel_liters_consumed": round(fuel, 2),
        "ev_energy_kwh": round(ev_kwh, 2),
        "grid_carbon_intensity_kg_per_kwh": round(grid_ci, 3),
        "hybrid_ev_share_pct": round(ev_share, 2),
        "tank_or_battery_range_km": round(range_km, 2),
        "range_reserve_pct": round(reserve, 2),
        "fleet_co2e_kg": round(co2e, 2),
        "curfew_hold": curf_hold,
    }


# ---------------------------------------------------------------------------
# PM-FEAT-080: Camera Exposure & Photometry Normalization (Exact schemas.py Parity)
# ---------------------------------------------------------------------------


def _normalize_photometry_spec(p: Any) -> Dict[str, Any]:
    """Normalizes incident photometry spec matching IncidentPhotometrySpec."""
    if p is None:
        return {
            "incident_lux": 1000.0,
            "t_stop": 2.8,
            "ei_iso": 800.0,
            "fps": 24.0,
            "shutter_angle_deg": 180.0,
            "shutter_time_s": 0.020833,
            "required_lux": 117.6,
            "effective_lux": 125.89,
            "delta_ev_stops": 0.10,
            "ideal_nd_od": 0.93,
            "sensor_highlight_stops": 8.0,
            "peak_specular_stops_above_mid": 6.5,
            "effective_highlight_headroom_stops": 7.90,
            "highlight_clip_stops": 0.0,
            "aperture_locked": False,
            "nd_slot_available": True,
            "clip_hold": False,
        }
    lux = _safe_float(_first_present(p, ("incident_lux",), 1000.0), 1000.0)
    tstop = _safe_float(_first_present(p, ("t_stop",), 2.8), 2.8)
    iso = _safe_float(_first_present(p, ("ei_iso",), 800.0), 800.0)
    fps = _safe_float(_first_present(p, ("fps",), 24.0), 24.0)
    shutter_deg = _safe_float(_first_present(p, ("shutter_angle_deg",), 180.0), 180.0)
    shutter_s = _safe_float(_first_present(p, ("shutter_time_s",), (shutter_deg / 360.0 / fps) if fps > 0 else 0.020833), 0.020833)
    req_lux = _safe_float(_first_present(p, ("required_lux",), 117.6), 117.6)
    eff_lux = _safe_float(_first_present(p, ("effective_lux",), 125.89), 125.89)
    delta_ev = _safe_float(_first_present(p, ("delta_ev_stops", "delta_ev"), 0.10), 0.10)
    ideal_nd = _safe_float(_first_present(p, ("ideal_nd_od",), 0.93), 0.93)
    sensor_hl = _safe_float(_first_present(p, ("sensor_highlight_stops",), 8.0), 8.0)
    peak_spec = _safe_float(_first_present(p, ("peak_specular_stops_above_mid",), 6.5), 6.5)
    eff_headroom = _safe_float(_first_present(p, ("effective_highlight_headroom_stops",), 7.90), 7.90)
    hl_clip = _safe_float(_first_present(p, ("highlight_clip_stops",), 0.0), 0.0)
    aperture_locked = _strict_bool(_first_present(p, ("aperture_locked",), False), default=False)
    nd_avail = _strict_bool(_first_present(p, ("nd_slot_available",), True), default=True)
    clip_hold = _strict_bool(_first_present(p, ("clip_hold",), (hl_clip > 0.0) or (eff_headroom < peak_spec)), default=False)

    return {
        "incident_lux": round(lux, 2),
        "t_stop": round(tstop, 2),
        "ei_iso": round(iso, 1),
        "fps": round(fps, 2),
        "shutter_angle_deg": round(shutter_deg, 1),
        "shutter_time_s": round(shutter_s, 6),
        "required_lux": round(req_lux, 2),
        "effective_lux": round(eff_lux, 2),
        "delta_ev_stops": round(delta_ev, 3),
        "ideal_nd_od": round(ideal_nd, 2),
        "sensor_highlight_stops": round(sensor_hl, 2),
        "peak_specular_stops_above_mid": round(peak_spec, 2),
        "effective_highlight_headroom_stops": round(eff_headroom, 2),
        "highlight_clip_stops": round(hl_clip, 2),
        "aperture_locked": aperture_locked,
        "nd_slot_available": nd_avail,
        "clip_hold": clip_hold,
    }


def _normalize_nd_stack_spec(nd: Any) -> Dict[str, Any]:
    """Normalizes optical ND stack & IR pollution spec matching OpticalNdStackSpec."""
    if nd is None:
        return {
            "nd_filtration_type": "fsnd_full_spectrum",
            "nd_optical_density": 0.9,
            "polarizer_optical_density": 0.0,
            "pola_optical_density": 0.0,
            "total_optical_density": 0.9,
            "ir_cut_filter_present": True,
            "filter_tray_size": "4x5.65 Panavision",
            "pixel_pitch_um": 6.07,
            "airy_disk_um": 3.758,
            "airy_to_pitch_ratio": 0.619,
            "ir_pollution_risk": False,
            "ir_pollution_hold": False,
            "diffraction_hold": False,
        }
    ftype = _enum_val(_first_present(nd, ("nd_filtration_type", "filtration_type"), "fsnd_full_spectrum"), "fsnd_full_spectrum")
    nd_od = _safe_float(_first_present(nd, ("nd_optical_density", "optical_density"), 0.9), 0.9)
    pola_od = _safe_float(_first_present(nd, ("polarizer_optical_density", "pola_optical_density"), 0.0), 0.0)
    total_od = _safe_float(_first_present(nd, ("total_optical_density",), nd_od + pola_od), nd_od + pola_od)
    ir_cut = _strict_bool(_first_present(nd, ("ir_cut_filter_present", "ir_pollution_attenuated"), True), default=True)
    tray = str(_first_present(nd, ("filter_tray_size",), "4x5.65 Panavision"))
    pitch = _safe_float(_first_present(nd, ("pixel_pitch_um",), 6.07), 6.07)
    airy = _safe_float(_first_present(nd, ("airy_disk_um",), 3.758), 3.758)
    ratio = _safe_float(_first_present(nd, ("airy_to_pitch_ratio",), (airy / pitch) if pitch > 0 else 0.619), 0.619)
    ir_risk = _strict_bool(_first_present(nd, ("ir_pollution_risk",), (total_od >= HARD_IR_POLLUTION_ND_OD and not ir_cut)), default=False)
    ir_hold = _strict_bool(_first_present(nd, ("ir_pollution_hold",), ir_risk or (total_od >= HARD_IR_POLLUTION_ND_OD and not ir_cut)), default=False)
    diff_hold = _strict_bool(_first_present(nd, ("diffraction_hold",), ratio > MODE_A_MAX_AIRY_RATIO), default=False)

    return {
        "nd_filtration_type": ftype,
        "nd_optical_density": round(nd_od, 2),
        "polarizer_optical_density": round(pola_od, 2),
        "pola_optical_density": round(pola_od, 2),
        "total_optical_density": round(total_od, 2),
        "ir_cut_filter_present": ir_cut,
        "filter_tray_size": tray,
        "pixel_pitch_um": round(pitch, 2),
        "airy_disk_um": round(airy, 3),
        "airy_to_pitch_ratio": round(ratio, 3),
        "ir_pollution_risk": ir_risk,
        "ir_pollution_hold": ir_hold,
        "diffraction_hold": diff_hold,
    }


def _normalize_emva_spec(s: Any, clip_from_photo: float = 0.0) -> Dict[str, Any]:
    """Normalizes EMVA 1288 sensor SNR matching SensorEmvaSnrSpec."""
    if s is None:
        return {
            "sensor_profile": "arri_alexa_35_s35",
            "native_base_ei": 800.0,
            "full_well_capacity_e": 48000.0,
            "quantum_efficiency": 0.65,
            "read_noise_e": 2.1,
            "effective_gain": 1.0,
            "mid_gray_electrons": 5616.0,
            "effective_read_noise_e": 2.1,
            "snr_18_db": 37.49,
            "dynamic_range_stops": 14.48,
            "highlight_clip_stops": round(clip_from_photo, 2),
            "snr_collapse_hold": False,
        }
    profile = _enum_val(_first_present(s, ("sensor_profile", "sensor_model"), "arri_alexa_35_s35"), "arri_alexa_35_s35")
    base_ei = _safe_float(_first_present(s, ("native_base_ei", "native_iso"), 800.0), 800.0)
    fwc = _safe_float(_first_present(s, ("full_well_capacity_e",), 48000.0), 48000.0)
    qe = _safe_float(_first_present(s, ("quantum_efficiency",), 0.65), 0.65)
    rn = _safe_float(_first_present(s, ("read_noise_e",), 2.1), 2.1)
    gain = _safe_float(_first_present(s, ("effective_gain",), 1.0), 1.0)
    mg_e = _safe_float(_first_present(s, ("mid_gray_electrons",), 5616.0), 5616.0)
    eff_rn = _safe_float(_first_present(s, ("effective_read_noise_e",), rn), rn)
    snr = _safe_float(_first_present(s, ("snr_18_db", "snr_18_pct_db"), 37.49), 37.49)
    dr = _safe_float(_first_present(s, ("dynamic_range_stops",), 14.48), 14.48)
    real_clip = _safe_float(_first_present(s, ("highlight_clip_stops",), clip_from_photo), clip_from_photo)
    collapse_hold = _strict_bool(_first_present(s, ("snr_collapse_hold",), snr < HARD_MIN_SNR_DB or dr < HARD_MIN_DR_STOPS), default=False)

    return {
        "sensor_profile": profile,
        "native_base_ei": round(base_ei, 1),
        "full_well_capacity_e": round(fwc, 1),
        "quantum_efficiency": round(qe, 3),
        "read_noise_e": round(rn, 2),
        "effective_gain": round(gain, 2),
        "mid_gray_electrons": round(mg_e, 1),
        "effective_read_noise_e": round(eff_rn, 2),
        "snr_18_db": round(snr, 2),
        "dynamic_range_stops": round(dr, 2),
        "highlight_clip_stops": round(real_clip, 2),
        "snr_collapse_hold": collapse_hold,
    }


_normalize_sensor_snr_spec = _normalize_emva_spec


def _normalize_pan_spec(m: Any) -> Dict[str, Any]:
    """Normalizes ASC pan-judder motion spec matching PanJudderMotionSpec."""
    if m is None:
        return {
            "hfov_deg": 44.0,
            "sensor_width_px": 4608,
            "pan_deg_per_sec": 4.0,
            "critical_pan_period_s": 7.0,
            "max_safe_pan_deg_per_sec": 6.29,
            "max_pan_deg_per_sec": 6.29,
            "pan_judder_ratio": 0.636,
            "motion_blur_px": 8.73,
            "motion_blur_arc_px": 8.73,
            "camera_move_locked": False,
            "pan_judder_hold": False,
        }
    fov = _safe_float(_first_present(m, ("hfov_deg", "h_fov_deg"), 44.0), 44.0)
    px = _finite_int(_first_present(m, ("sensor_width_px",), 4608), 4608)
    spd = _safe_float(_first_present(m, ("pan_deg_per_sec", "pan_speed_deg_per_s"), 4.0), 4.0)
    period = _safe_float(_first_present(m, ("critical_pan_period_s",), 7.0), 7.0)
    max_safe = _safe_float(_first_present(m, ("max_safe_pan_deg_per_sec", "max_pan_deg_per_sec"), fov / period if period > 0 else 6.29), 6.29)
    judder = _safe_float(_first_present(m, ("pan_judder_ratio", "asc_pan_judder_ratio"), (spd / max_safe) if max_safe > 0 else 0.636), 0.636)
    blur = _safe_float(_first_present(m, ("motion_blur_px", "motion_blur_arc_px"), 8.73), 8.73)
    locked = _strict_bool(_first_present(m, ("camera_move_locked",), False), default=False)
    jhold = _strict_bool(_first_present(m, ("pan_judder_hold",), judder > MODE_A_MAX_PAN_JUDDER_RATIO), default=False)

    return {
        "hfov_deg": round(fov, 1),
        "sensor_width_px": px,
        "pan_deg_per_sec": round(spd, 2),
        "critical_pan_period_s": round(period, 2),
        "max_safe_pan_deg_per_sec": round(max_safe, 2),
        "max_pan_deg_per_sec": round(max_safe, 2),
        "pan_judder_ratio": round(judder, 3),
        "motion_blur_px": round(blur, 2),
        "motion_blur_arc_px": round(blur, 2),
        "camera_move_locked": locked,
        "pan_judder_hold": jhold,
    }


_normalize_pan_motion_spec = _normalize_pan_spec


# ---------------------------------------------------------------------------
# State Synthesis
# ---------------------------------------------------------------------------


def synthesize_v240_transportation_fleet_state(bible_or_bundle: Any) -> Dict[str, Any]:
    """Synthesizes structured telemetry state for PM-FEAT-079 MasterTransportationFleetManifest."""
    bible = _unwrap_bible(bible_or_bundle)
    manifest = getattr(bible, "master_transportation_fleet", None)
    manifest_present = manifest is not None
    if not manifest_present and bible is not None:
        try:
            manifest = synthesize_transportation_fleet_manifest(bible)
            manifest_present = manifest is not None
        except Exception:
            manifest = None
            manifest_present = False

    storytelling_mode = str(
        _first_present(manifest, ("storytelling_mode",), _first_present(bible, ("storytelling_mode",), "A"))
        if manifest is not None
        else _first_present(bible, ("storytelling_mode",), "A"),
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"

    # Fail-closed rule: If manifest was provided, strictly use its scenes (do not fall back to bible.scenes)
    if manifest_present:
        raw_scenes = list(_first_present(manifest, ("scenes",), []) or [])
    else:
        raw_scenes = list(_first_present(bible, ("scenes",), []) or [])

    scenes_payload: List[Dict[str, Any]] = []
    if raw_scenes:
        for i, sc in enumerate(raw_scenes, start=1):
            sc_num = _finite_int(_first_present(sc, ("scene_number", "scene_index", "scene"), i), i)
            sc_title = str(_first_present(sc, ("scene_title", "title"), f"Scene {sc_num}"))
            sc_mode = str(_first_present(sc, ("storytelling_mode",), mode_label))
            raw_v = _first_present(sc, ("vehicles",), [])
            vehicles = [_normalize_vehicle_spec(v) for v in (raw_v or [])] if raw_v else []
            hos = _normalize_hos_spec(_first_present(sc, ("driver_hos",), None))
            bc = _normalize_basecamp_spec(_first_present(sc, ("basecamp",), None))
            um = _normalize_unit_move_spec(_first_present(sc, ("unit_move",), None))
            holds = _str_list(_first_present(sc, ("non_healable_holds",), []))
            status = _enum_val(_first_present(sc, ("clearance_status",), "cleared" if not holds else "remediation_required"), "cleared")
            max_gvwr = max([v["gvwr_utilization_pct"] for v in vehicles], default=0.0)
            min_bridge = min([v["bridge_margin_kg"] for v in vehicles], default=0.0)
            scenes_payload.append({
                "scene_number": sc_num,
                "scene_index": sc_num,
                "scene_title": sc_title,
                "storytelling_mode": "B" if _is_mode_b(sc_mode) else "A",
                "vehicles": vehicles,
                "driver_hos": hos,
                "basecamp": bc,
                "unit_move": um,
                "max_gvwr_utilization_pct": max_gvwr,
                "min_bridge_margin_kg": min_bridge,
                "clearance_status": status,
                "non_healable_holds": holds,
            })

    all_veh = [v for s in scenes_payload for v in s.get("vehicles", [])]
    clean_veh = sum(1 for v in all_veh if v.get("is_clean_propulsion", False))
    calc_clean_share = (100.0 * clean_veh / len(all_veh)) if all_veh else 0.0
    clean_share = _safe_float(_first_present(manifest, ("ev_hvo_fleet_share_pct",), calc_clean_share), calc_clean_share)
    total_vehicles = _finite_int(_first_present(manifest, ("total_vehicles",), len(all_veh)), len(all_veh))

    max_gvwr = _safe_float(_first_present(manifest, ("max_gvwr_utilization_pct",), max([s["max_gvwr_utilization_pct"] for s in scenes_payload], default=0.0)), max([s["max_gvwr_utilization_pct"] for s in scenes_payload], default=0.0))
    max_onduty = _safe_float(_first_present(manifest, ("max_driver_on_duty_hours",), max([s["driver_hos"]["on_duty_hours_today"] for s in scenes_payload], default=0.0)), max([s["driver_hos"]["on_duty_hours_today"] for s in scenes_payload], default=0.0))
    min_rest = _safe_float(_first_present(manifest, ("min_driver_rest_hours",), min([s["driver_hos"]["off_duty_rest_hours"] for s in scenes_payload], default=12.0)), min([s["driver_hos"]["off_duty_rest_hours"] for s in scenes_payload], default=12.0))
    min_horiz = _safe_float(_first_present(manifest, ("min_horizontal_clearance_m",), min([s["basecamp"]["horizontal_clearance_margin_m"] for s in scenes_payload], default=4.57)), min([s["basecamp"]["horizontal_clearance_margin_m"] for s in scenes_payload], default=4.57))
    max_curb = _safe_float(_first_present(manifest, ("max_curb_utilization_pct",), max([s["basecamp"]["curb_utilization_pct"] for s in scenes_payload], default=56.47)), max([s["basecamp"]["curb_utilization_pct"] for s in scenes_payload], default=56.47))
    co2e_total = _safe_float(_first_present(manifest, ("total_fleet_co2e_kg",), sum(s["unit_move"]["fleet_co2e_kg"] for s in scenes_payload)), sum(s["unit_move"]["fleet_co2e_kg"] for s in scenes_payload))

    manifest_cleared = _strict_bool(_first_present(manifest, ("cleared", "transportation_fleet_cleared"), False), default=False) if manifest_present else False
    scenes_all_cleared = bool(scenes_payload) and all(
        s.get("clearance_status") == "cleared" and len(s.get("non_healable_holds", [])) == 0 and len(s.get("vehicles", [])) > 0
        for s in scenes_payload
    )
    cleared = manifest_present and scenes_all_cleared and manifest_cleared
    clearance_status = "cleared" if cleared else "remediation_required"
    if not manifest_present:
        summary = "Fail-closed: Transportation fleet manifest is not present."
    elif not scenes_payload:
        summary = "Fail-closed: Transportation fleet manifest has zero populated scenes."
    elif not all(len(s.get("vehicles", [])) > 0 for s in scenes_payload):
        summary = "Fail-closed: One or more scenes contain zero assigned fleet vehicles."
    elif not scenes_all_cleared:
        summary = "Fail-closed: Non-healable holds or remediation required on scene fleet specs."
    elif not manifest_cleared:
        summary = "Fail-closed: Manifest root cleared flag is False."
    else:
        summary = str(_first_present(manifest, ("summary",), "Production transportation fleet adheres to Federal Bridge Formula B and FMCSA HOS regulations."))

    thresholds = {
        "mode_a_max_gvwr_pct": MODE_A_MAX_GVWR_PCT,
        "mode_b_max_gvwr_pct": MODE_B_MAX_GVWR_PCT,
        "mode_a_max_on_duty_hours": MODE_A_MAX_ON_DUTY_HOURS,
        "mode_b_max_on_duty_hours": MODE_B_MAX_ON_DUTY_HOURS,
        "mode_a_min_rest_hours": MODE_A_MIN_REST_HOURS,
        "mode_b_min_rest_hours": MODE_B_MIN_REST_HOURS,
        "fmcsa_max_7day_hours": FMCSA_MAX_7DAY_HOURS,
        "mode_a_min_horizontal_clearance_m": MODE_A_MIN_HORIZONTAL_CLEARANCE_M,
        "mode_b_min_horizontal_clearance_m": MODE_B_MIN_HORIZONTAL_CLEARANCE_M,
        "single_axle_limit_kg": SINGLE_AXLE_LIMIT_KG,
        "tandem_axle_limit_kg": TANDEM_AXLE_LIMIT_KG,
        "max_gvwr_gate_pct": MODE_B_MAX_GVWR_PCT if mode_b else MODE_A_MAX_GVWR_PCT,
        "max_on_duty_gate_hours": MODE_B_MAX_ON_DUTY_HOURS if mode_b else MODE_A_MAX_ON_DUTY_HOURS,
        "min_rest_gate_hours": MODE_B_MIN_REST_HOURS if mode_b else MODE_A_MIN_REST_HOURS,
        "min_horiz_clearance_gate_m": MODE_B_MIN_HORIZONTAL_CLEARANCE_M if mode_b else MODE_A_MIN_HORIZONTAL_CLEARANCE_M,
    }

    return {
        "project_title": str(_first_present(bible, ("project_title", "title"), "Omni Production")),
        "storytelling_mode": mode_label,
        "scenes": scenes_payload,
        "total_vehicles": total_vehicles,
        "max_gvwr_utilization_pct": max_gvwr,
        "max_driver_on_duty_hours": max_onduty,
        "min_driver_rest_hours": min_rest,
        "min_horizontal_clearance_m": min_horiz,
        "max_curb_utilization_pct": max_curb,
        "total_fleet_co2e_kg": co2e_total,
        "ev_hvo_fleet_share_pct": clean_share,
        "cleared": cleared,
        "clearance_status": clearance_status,
        "summary": summary,
        "thresholds": thresholds,
    }


def synthesize_v240_camera_exposure_state(bible_or_bundle: Any) -> Dict[str, Any]:
    """Synthesizes structured telemetry state for PM-FEAT-080 MasterCameraExposureManifest."""
    bible = _unwrap_bible(bible_or_bundle)
    manifest = getattr(bible, "master_camera_exposure", None)
    manifest_present = manifest is not None
    if not manifest_present and bible is not None:
        try:
            manifest = synthesize_camera_exposure_manifest(bible)
            manifest_present = manifest is not None
        except Exception:
            manifest = None
            manifest_present = False

    storytelling_mode = str(
        _first_present(manifest, ("storytelling_mode",), _first_present(bible, ("storytelling_mode",), "A"))
        if manifest is not None
        else _first_present(bible, ("storytelling_mode",), "A"),
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"

    # Fail-closed rule: If manifest was provided, strictly use its scenes (do not fall back to bible.scenes)
    if manifest_present:
        raw_scenes = list(_first_present(manifest, ("scenes",), []) or [])
    else:
        raw_scenes = list(_first_present(bible, ("scenes",), []) or [])

    scenes_payload: List[Dict[str, Any]] = []
    if raw_scenes:
        for i, sc in enumerate(raw_scenes, start=1):
            sc_num = _finite_int(_first_present(sc, ("scene_number", "scene_index", "scene"), i), i)
            sc_title = str(_first_present(sc, ("scene_title", "title"), f"Scene {sc_num}"))
            sc_mode = str(_first_present(sc, ("storytelling_mode",), mode_label))
            photo = _normalize_photometry_spec(_first_present(sc, ("photometry",), None))
            nd = _normalize_nd_stack_spec(_first_present(sc, ("nd_stack",), None))
            snr = _normalize_emva_spec(_first_present(sc, ("sensor_snr",), None), clip_from_photo=photo["highlight_clip_stops"])
            pan = _normalize_pan_spec(_first_present(sc, ("pan_motion",), None))
            jump = _safe_float(_first_present(sc, ("inter_scene_ev_jump_stops",), 0.0), 0.0)
            holds = _str_list(_first_present(sc, ("non_healable_holds",), []))
            status = _enum_val(_first_present(sc, ("clearance_status",), "cleared" if not holds else "remediation_required"), "cleared")
            scenes_payload.append({
                "scene_number": sc_num,
                "scene_index": sc_num,
                "scene_title": sc_title,
                "storytelling_mode": "B" if _is_mode_b(sc_mode) else "A",
                "photometry": photo,
                "nd_stack": nd,
                "sensor_snr": snr,
                "pan_motion": pan,
                "inter_scene_ev_jump_stops": jump,
                "clearance_status": status,
                "non_healable_holds": holds,
            })

    max_dev = _safe_float(_first_present(manifest, ("max_abs_delta_ev",), max([abs(s["photometry"]["delta_ev_stops"]) for s in scenes_payload], default=0.10)), max([abs(s["photometry"]["delta_ev_stops"]) for s in scenes_payload], default=0.10))
    max_clip = _safe_float(_first_present(manifest, ("max_highlight_clip_stops",), max([s["photometry"]["highlight_clip_stops"] for s in scenes_payload], default=0.0)), max([s["photometry"]["highlight_clip_stops"] for s in scenes_payload], default=0.0))
    min_snr = _safe_float(_first_present(manifest, ("min_snr_18_db",), min([s["sensor_snr"]["snr_18_db"] for s in scenes_payload], default=37.49)), min([s["sensor_snr"]["snr_18_db"] for s in scenes_payload], default=37.49))
    min_dr = _safe_float(_first_present(manifest, ("min_dynamic_range_stops",), min([s["sensor_snr"]["dynamic_range_stops"] for s in scenes_payload], default=14.48)), min([s["sensor_snr"]["dynamic_range_stops"] for s in scenes_payload], default=14.48))
    max_judder = _safe_float(_first_present(manifest, ("max_pan_judder_ratio",), max([s["pan_motion"]["pan_judder_ratio"] for s in scenes_payload], default=0.636)), max([s["pan_motion"]["pan_judder_ratio"] for s in scenes_payload], default=0.636))
    max_nd = _safe_float(_first_present(manifest, ("max_nd_optical_density",), max([s["nd_stack"]["total_optical_density"] for s in scenes_payload], default=0.9)), max([s["nd_stack"]["total_optical_density"] for s in scenes_payload], default=0.9))

    manifest_cleared = _strict_bool(_first_present(manifest, ("cleared", "camera_exposure_cleared"), False), default=False) if manifest_present else False
    scenes_all_cleared = bool(scenes_payload) and all(
        s.get("clearance_status") == "cleared" and len(s.get("non_healable_holds", [])) == 0
        for s in scenes_payload
    )
    cleared = manifest_present and scenes_all_cleared and manifest_cleared
    clearance_status = "cleared" if cleared else "remediation_required"
    if not manifest_present:
        summary = "Fail-closed: Camera exposure manifest is not present."
    elif not scenes_payload:
        summary = "Fail-closed: Camera exposure manifest has zero populated scenes."
    elif not scenes_all_cleared:
        summary = "Fail-closed: Non-healable holds or remediation required on scene exposure specs."
    elif not manifest_cleared:
        summary = "Fail-closed: Manifest root cleared flag is False."
    else:
        summary = str(_first_present(manifest, ("summary",), "Sensor exposure calibrated to incident light, EMVA 1288 SNR latitude, and ASC pan-judder gates."))

    thresholds = {
        "mode_a_max_abs_delta_ev": MODE_A_MAX_ABS_DELTA_EV,
        "mode_b_max_abs_delta_ev": MODE_B_MAX_ABS_DELTA_EV,
        "mode_a_max_clip_stops": MODE_A_MAX_CLIP_STOPS,
        "mode_b_max_clip_stops": MODE_B_MAX_CLIP_STOPS,
        "mode_a_min_snr_db": MODE_A_MIN_SNR_DB,
        "mode_b_min_snr_db": MODE_B_MIN_SNR_DB,
        "mode_a_min_dr_stops": MODE_A_MIN_DR_STOPS,
        "mode_b_min_dr_stops": MODE_B_MIN_DR_STOPS,
        "mode_a_max_airy_ratio": MODE_A_MAX_AIRY_RATIO,
        "mode_b_max_airy_ratio": MODE_B_MAX_AIRY_RATIO,
        "mode_a_max_pan_judder_ratio": MODE_A_MAX_PAN_JUDDER_RATIO,
        "mode_b_max_pan_judder_ratio": MODE_B_MAX_PAN_JUDDER_RATIO,
        "max_abs_delta_ev_gate": MODE_B_MAX_ABS_DELTA_EV if mode_b else MODE_A_MAX_ABS_DELTA_EV,
        "max_clip_stops_gate": MODE_B_MAX_CLIP_STOPS if mode_b else MODE_A_MAX_CLIP_STOPS,
        "min_snr_18_gate_db": MODE_B_MIN_SNR_DB if mode_b else MODE_A_MIN_SNR_DB,
        "min_dr_gate_stops": MODE_B_MIN_DR_STOPS if mode_b else MODE_A_MIN_DR_STOPS,
        "max_airy_gate_ratio": MODE_B_MAX_AIRY_RATIO if mode_b else MODE_A_MAX_AIRY_RATIO,
        "max_pan_judder_gate_ratio": MODE_B_MAX_PAN_JUDDER_RATIO if mode_b else MODE_A_MAX_PAN_JUDDER_RATIO,
    }

    return {
        "project_title": str(_first_present(bible, ("project_title", "title"), "Omni Production")),
        "storytelling_mode": mode_label,
        "scenes": scenes_payload,
        "max_abs_delta_ev": max_dev,
        "max_highlight_clip_stops": max_clip,
        "min_snr_18_db": min_snr,
        "min_dynamic_range_stops": min_dr,
        "max_pan_judder_ratio": max_judder,
        "max_nd_optical_density": max_nd,
        "cleared": cleared,
        "clearance_status": clearance_status,
        "summary": summary,
        "thresholds": thresholds,
    }


# ---------------------------------------------------------------------------
# CSS Styling
# ---------------------------------------------------------------------------


def build_v240_hud_css() -> str:
    """Returns CSS styles for PM-FEAT-079 and PM-FEAT-080 modals."""
    return """
    /* Transportation & Camera Exposure HUD Styling */
    .v240-dialog {
      background: #0f172a;
      color: #e2e8f0;
      border: 1px solid #334155;
      border-radius: 8px;
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5), 0 10px 10px -5px rgba(0, 0, 0, 0.4);
      width: 960px;
      max-width: 95vw;
      max-height: 90vh;
      overflow-y: auto;
      padding: 24px;
      display: flex;
      flex-direction: column;
      gap: 16px;
      margin: auto;
    }
    .v240-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid #1e293b;
      padding-bottom: 12px;
    }
    .v240-title {
      font-size: 18px;
      font-weight: 600;
      margin: 0;
      color: #38bdf8;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .v240-meta-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      font-size: 12px;
      font-family: var(--font-mono, monospace);
    }
    .v240-pill {
      background: #1e293b;
      color: #cbd5e1;
      padding: 4px 8px;
      border-radius: 4px;
      border: 1px solid #334155;
    }
    .v240-pill.ok {
      background: rgba(16, 185, 129, 0.15);
      color: #34d399;
      border-color: rgba(16, 185, 129, 0.3);
    }
    .v240-pill.warn {
      background: rgba(245, 158, 11, 0.15);
      color: #fbbf24;
      border-color: rgba(245, 158, 11, 0.3);
    }
    .v240-pill.bad {
      background: rgba(239, 68, 68, 0.15);
      color: #f87171;
      border-color: rgba(239, 68, 68, 0.3);
    }
    .v240-svg-wrap {
      background: #020617;
      border: 1px solid #1e293b;
      border-radius: 6px;
      padding: 12px;
      min-height: 280px;
    }
    .v240-svg-wrap svg {
      display: block;
      width: 100%;
      height: auto;
    }
    .v240-notes-box {
      font-size: 13px;
      line-height: 1.5;
      background: #1e293b;
      padding: 12px;
      border-radius: 6px;
      border-left: 4px solid #38bdf8;
      color: #cbd5e1;
    }
    .v240-actions {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 4px;
    }
    .v240-btn-group {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .v240-btn {
      background: #1e293b;
      color: #f8fafc;
      border: 1px solid #475569;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: 500;
      border-radius: 4px;
      cursor: pointer;
      transition: all 0.15s ease;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .v240-btn:hover {
      background: #334155;
      border-color: #64748b;
    }
    .v240-btn:focus-visible {
      outline: 2px solid #38bdf8;
      outline-offset: 2px;
    }
    .v240-scene-select {
      background: #0f172a;
      color: #f8fafc;
      border: 1px solid #475569;
      padding: 6px 10px;
      font-size: 12px;
      border-radius: 4px;
      font-family: var(--font-mono, monospace);
    }
    .v240-live-status {
      font-size: 11px;
      color: #94a3b8;
      font-family: var(--font-mono, monospace);
    }
    """


# ---------------------------------------------------------------------------
# HTML Markup Builders
# ---------------------------------------------------------------------------


def build_v240_hud_html(tf_state: Dict[str, Any], ce_state: Dict[str, Any]) -> str:
    """Generates WCAG 2.2 AA compliant modal dialogs for Transportation Fleet and Camera Exposure."""
    tf_status = html_escape(str(tf_state.get("clearance_status", "cleared")).upper(), quote=True)
    tf_cleared = bool(tf_state.get("cleared", True))
    tf_cls = "ok" if tf_cleared else "bad"
    tf_mode = html_escape(str(tf_state.get("storytelling_mode", "A")), quote=True)
    tf_gvwr = _safe_float(tf_state.get("max_gvwr_utilization_pct", 0.0), 0.0)
    tf_gvwr_gate = _safe_float(tf_state.get("thresholds", {}).get("max_gvwr_gate_pct", 95.0), 95.0)
    tf_gvwr_cls = "ok" if tf_gvwr <= tf_gvwr_gate else ("warn" if tf_gvwr <= 100.0 else "bad")
    tf_onduty = _safe_float(tf_state.get("max_driver_on_duty_hours", 0.0), 0.0)
    tf_onduty_gate = _safe_float(tf_state.get("thresholds", {}).get("max_on_duty_gate_hours", 13.0), 13.0)
    tf_onduty_cls = "ok" if tf_onduty <= tf_onduty_gate else ("warn" if tf_onduty <= 14.0 else "bad")
    tf_rest = _safe_float(tf_state.get("min_driver_rest_hours", 0.0), 0.0)
    tf_rest_gate = _safe_float(tf_state.get("thresholds", {}).get("min_rest_gate_hours", 10.5), 10.5)
    tf_rest_cls = "ok" if tf_rest >= tf_rest_gate else "bad"
    tf_horiz = _safe_float(tf_state.get("min_horizontal_clearance_m", 0.0), 0.0)
    tf_horiz_gate = _safe_float(tf_state.get("thresholds", {}).get("min_horiz_clearance_gate_m", 1.0), 1.0)
    tf_horiz_cls = "ok" if tf_horiz >= tf_horiz_gate else "bad"
    tf_is_mode_b = _is_mode_b(tf_state.get("storytelling_mode", "A"))
    tf_curb = _safe_float(tf_state.get("max_curb_utilization_pct", 0.0), 0.0)
    tf_curb_gate = 85.0 if tf_is_mode_b else 95.0
    tf_curb_cls = "ok" if tf_curb <= tf_curb_gate else ("warn" if tf_curb <= 100.0 else "bad")
    tf_co2e = _safe_float(tf_state.get("total_fleet_co2e_kg", 0.0), 0.0)
    tf_vehicles = _finite_int(tf_state.get("total_vehicles", 0), 0)
    tf_summary = html_escape(str(tf_state.get("summary", "")), quote=True)

    tf_scenes = tf_state.get("scenes", []) or []
    tf_opts = "".join(
        f'<option value="{_finite_int(s.get("scene_number", s.get("scene_index", i)), i)}">'
        f'Scene {_finite_int(s.get("scene_number", s.get("scene_index", i)), i)} '
        f'({html_escape(str(s.get("scene_title", "")), quote=True)} &middot; '
        f'{html_escape(str((s.get("basecamp") or {}).get("basecamp_name", "Basecamp")), quote=True)})'
        f'</option>'
        for i, s in enumerate(tf_scenes, start=1)
    ) or '<option value="1">Scene 1 (Primary Basecamp)</option>'

    ce_status = html_escape(str(ce_state.get("clearance_status", "cleared")).upper(), quote=True)
    ce_cleared = bool(ce_state.get("cleared", True))
    ce_cls = "ok" if ce_cleared else "bad"
    ce_mode = html_escape(str(ce_state.get("storytelling_mode", "A")), quote=True)
    ce_dev = _safe_float(ce_state.get("max_abs_delta_ev", 0.0), 0.0)
    ce_dev_gate = _safe_float(ce_state.get("thresholds", {}).get("max_abs_delta_ev_gate", 0.50), 0.50)
    ce_dev_cls = "ok" if abs(ce_dev) <= ce_dev_gate else "bad"
    ce_clip = _safe_float(ce_state.get("max_highlight_clip_stops", 0.0), 0.0)
    ce_clip_gate = _safe_float(ce_state.get("thresholds", {}).get("max_clip_stops_gate", 0.50), 0.50)
    ce_clip_cls = "ok" if ce_clip <= ce_clip_gate else "bad"
    ce_snr = _safe_float(ce_state.get("min_snr_18_db", 0.0), 0.0)
    ce_snr_gate = _safe_float(ce_state.get("thresholds", {}).get("min_snr_18_gate_db", 32.0), 32.0)
    ce_snr_cls = "ok" if ce_snr >= ce_snr_gate else "bad"
    ce_dr = _safe_float(ce_state.get("min_dynamic_range_stops", 0.0), 0.0)
    ce_dr_gate = _safe_float(ce_state.get("thresholds", {}).get("min_dr_gate_stops", 12.0), 12.0)
    ce_dr_cls = "ok" if ce_dr >= ce_dr_gate else "bad"
    ce_judder = _safe_float(ce_state.get("max_pan_judder_ratio", 0.0), 0.0)
    ce_judder_gate = _safe_float(ce_state.get("thresholds", {}).get("max_pan_judder_gate_ratio", 1.00), 1.00)
    ce_judder_cls = "ok" if ce_judder <= ce_judder_gate else "bad"
    ce_nd = _safe_float(ce_state.get("max_nd_optical_density", 0.0), 0.0)
    ce_summary = html_escape(str(ce_state.get("summary", "")), quote=True)

    ce_scenes = ce_state.get("scenes", []) or []
    ce_opts = "".join(
        f'<option value="{_finite_int(s.get("scene_number", s.get("scene_index", i)), i)}">'
        f'Scene {_finite_int(s.get("scene_number", s.get("scene_index", i)), i)} '
        f'({html_escape(str(s.get("scene_title", "")), quote=True)} &middot; '
        f'&Delta;EV {_safe_float((s.get("photometry") or {}).get("delta_ev_stops", 0.0), 0.0):+.2f} &middot; '
        f'SNR {_safe_float((s.get("sensor_snr") or {}).get("snr_18_db", 0.0), 0.0):.1f}dB)'
        f'</option>'
        for i, s in enumerate(ce_scenes, start=1)
    ) or '<option value="1">Scene 1 (Calibrated Exposure)</option>'

    return f"""
    <!-- PM-FEAT-079 Transportation & Basecamp Fleet Modal [Alt+Shift+F5] -->
    <div id="modal-transportation-fleet" role="dialog" aria-modal="true" aria-labelledby="v240-tf-title" aria-hidden="true" class="hud-modal" tabindex="-1">
      <div class="v240-dialog" role="document" tabindex="0">
        <div class="v240-header">
          <h2 id="v240-tf-title" class="v240-title">Production Transportation, Fleet Axle/HOS &amp; Basecamp Logistics HUD <span style="font-size:12px;font-weight:normal;color:#94a3b8;">[Alt+Shift+F5]</span></h2>
          <button type="button" class="v240-btn" onclick="closeAllV240HUDs(true)" aria-label="Close Transportation Fleet HUD">&times; Close</button>
        </div>
        <div class="v240-meta-row">
          <span class="v240-pill {tf_cls}">Status: {tf_status}</span>
          <span class="v240-pill">Mode: {tf_mode}</span>
          <span class="v240-pill">Fleet: {tf_vehicles} vehicles</span>
          <span class="v240-pill {tf_gvwr_cls}">GVWR Util: {tf_gvwr:.1f}% (gate &le;{tf_gvwr_gate:.1f}%)</span>
          <span class="v240-pill {tf_onduty_cls}">Max On-Duty: {tf_onduty:.1f}h (gate &le;{tf_onduty_gate:.1f}h)</span>
          <span class="v240-pill {tf_rest_cls}">Min Rest: {tf_rest:.1f}h (gate &ge;{tf_rest_gate:.1f}h)</span>
          <span class="v240-pill {tf_horiz_cls}">Horiz Margin: {tf_horiz:.2f}m (gate &ge;{tf_horiz_gate:.2f}m)</span>
          <span class="v240-pill {tf_curb_cls}">Curb Util: {tf_curb:.1f}% (gate &le;{tf_curb_gate:.1f}%)</span>
          <span class="v240-pill">CO2e: {tf_co2e:.1f} kg</span>
        </div>
        <div class="v240-svg-wrap">
          <svg id="transportation-fleet-svg" viewBox="0 0 920 280" role="img" aria-label="Production Transportation Fleet GVWR, Federal Bridge Formula, FMCSA HOS, and Swept-Path Turning Telemetry">
            <rect width="920" height="280" fill="#0b0e15" rx="8" />
            <text x="460" y="140" fill="#64748b" font-family="monospace" font-size="14" text-anchor="middle">Hydrating Transportation Fleet Telemetry...</text>
          </svg>
        </div>
        <div class="v240-notes-box">
          <strong>Fleet Logistics &amp; Regulatory Notes:</strong> {tf_summary}
        </div>
        <div class="v240-actions">
          <div class="v240-btn-group">
            <label for="v240-tf-scene-select" style="font-size:12px;font-family:var(--font-mono, monospace);align-self:center;">Scene:</label>
            <select id="v240-tf-scene-select" class="v240-scene-select" onchange="renderV240TransportationFleetSVG(this.value)">
              {tf_opts}
            </select>
          </div>
          <div class="v240-btn-group">
            <button type="button" class="v240-btn" onclick="window.downloadV240FleetHosAxleCSV()">Download Fleet Axle/HOS CSV</button>
            <button type="button" class="v240-btn" onclick="window.downloadV240BasecampRouteGeoJSON()">Download Route GeoJSON</button>
            <button type="button" class="v240-btn" onclick="window.downloadV240TransportationFleetJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v240-tf-live-status" class="v240-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>

    <!-- PM-FEAT-080 Camera Exposure & Photometry Modal [Alt+Shift+F6] -->
    <div id="modal-camera-exposure-photometry" role="dialog" aria-modal="true" aria-labelledby="v240-ce-title" aria-hidden="true" class="hud-modal" tabindex="-1">
      <div class="v240-dialog" role="document" tabindex="0">
        <div class="v240-header">
          <h2 id="v240-ce-title" class="v240-title">Camera Exposure, Incident Photometry &amp; EMVA 1288 SNR HUD <span style="font-size:12px;font-weight:normal;color:#94a3b8;">[Alt+Shift+F6]</span></h2>
          <button type="button" class="v240-btn" onclick="closeAllV240HUDs(true)" aria-label="Close Camera Exposure HUD">&times; Close</button>
        </div>
        <div class="v240-meta-row">
          <span class="v240-pill {ce_cls}">Status: {ce_status}</span>
          <span class="v240-pill">Mode: {ce_mode}</span>
          <span class="v240-pill {ce_dev_cls}">Max &Delta;EV: {ce_dev:+.2f} (gate &le;{ce_dev_gate:.2f})</span>
          <span class="v240-pill {ce_clip_cls}">Clip: {ce_clip:.1f} stops (gate &le;{ce_clip_gate:.1f})</span>
          <span class="v240-pill {ce_snr_cls}">Min SNR: {ce_snr:.1f} dB (gate &ge;{ce_snr_gate:.1f})</span>
          <span class="v240-pill {ce_dr_cls}">DR: {ce_dr:.1f} stops (gate &ge;{ce_dr_gate:.1f})</span>
          <span class="v240-pill {ce_judder_cls}">Judder: {ce_judder:.2f} (gate &le;{ce_judder_gate:.2f})</span>
          <span class="v240-pill">Max ND: {ce_nd:.2f} OD</span>
        </div>
        <div class="v240-svg-wrap">
          <svg id="camera-exposure-snr-svg" viewBox="0 0 920 280" role="img" aria-label="Camera Exposure Incident Photometry, EMVA 1288 SNR, Airy Diffraction, and ASC Pan-Judder Telemetry">
            <rect width="920" height="280" fill="#0b0e15" rx="8" />
            <text x="460" y="140" fill="#64748b" font-family="monospace" font-size="14" text-anchor="middle">Hydrating Camera Exposure Telemetry...</text>
          </svg>
        </div>
        <div class="v240-notes-box">
          <strong>Cinematography Exposure Compliance Notes:</strong> {ce_summary}
        </div>
        <div class="v240-actions">
          <div class="v240-btn-group">
            <label for="v240-ce-scene-select" style="font-size:12px;font-family:var(--font-mono, monospace);align-self:center;">Scene:</label>
            <select id="v240-ce-scene-select" class="v240-scene-select" onchange="renderV240CameraExposureSVG(this.value)">
              {ce_opts}
            </select>
          </div>
          <div class="v240-btn-group">
            <button type="button" class="v240-btn" onclick="window.downloadV240SensorExposureSnrCSV()">Download Sensor SNR CSV</button>
            <button type="button" class="v240-btn" onclick="window.downloadV240MatteboxFilterPackCSV()">Download Filter Pack CSV</button>
            <button type="button" class="v240-btn" onclick="window.downloadV240CameraExposureJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v240-ce-live-status" class="v240-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>
    """


# ---------------------------------------------------------------------------
# JavaScript Engine & Playhead Sync
# ---------------------------------------------------------------------------


def build_v240_hud_js(tf_state: Dict[str, Any], ce_state: Dict[str, Any]) -> str:
    """Generates playhead-synchronized JavaScript logic for PM-FEAT-079 and PM-FEAT-080."""
    tf_json = _escape_json_for_script(tf_state)
    ce_json = _escape_json_for_script(ce_state)

    return f"""
    // Transportation Fleet & Camera Exposure Photometry Engine
    window.v240TransportationFleetData = {tf_json};
    window.v240CameraExposureData = {ce_json};
    window.v240TransportationFleetOpen = false;
    window.v240CameraExposureOpen = false;
    window.v240ActiveScene = 1;

    function _v240Finite(v, d) {{
      return (typeof v === 'number' && Number.isFinite(v)) ? v : (d !== undefined ? d : 0.0);
    }}
    const _v240Num = _v240Finite;

    function _v240Esc(s) {{
      return String(s == null ? '' : s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }}

    function _v240IsModeB(modeStr) {{
      if (typeof modeStr !== 'string') return false;
      const norm = modeStr.toUpperCase().replace(/[^A-Z0-9]+/g, ' ').trim();
      if (!norm) return false;
      if (/\\b(?:HYBRID|OWNER|TONER|CORONER)\\b/.test(norm)) return false;
      return /^MODE\\s+B\\b/.test(norm) || norm === 'B' || /\\b(?:CONTINUOUS|EXTENSION|ONER)\\b/.test(norm);
    }}

    function _v240IsInsideV240Modal(el) {{
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(el.closest('#modal-transportation-fleet, #modal-camera-exposure-photometry'));
    }}

    function _v240IsInsideAnyModal(el) {{
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(
        el.closest(
          '.hud-modal, [role="dialog"], [aria-modal="true"], #modal-transportation-fleet, #modal-camera-exposure-photometry'
        )
      );
    }}

    function _v240IsUsableFocusTarget(el) {{
      if (!el || typeof el.focus !== 'function') return false;
      if (typeof el.isConnected === 'boolean' && !el.isConnected) return false;
      if (el.disabled || el.getAttribute('aria-hidden') === 'true') return false;
      if (_v240IsInsideAnyModal(el)) return false;
      return true;
    }}

    function _v240CaptureOpenerFocus(btnId) {{
      const ae = document.activeElement;
      if (_v240IsUsableFocusTarget(ae)) {{
        window.__v240LastActiveElement = ae;
        return;
      }}
      const btn = document.getElementById(btnId);
      if (_v240IsUsableFocusTarget(btn)) {{
        window.__v240LastActiveElement = btn;
      }}
    }}

    function _v240RestoreOpenerFocus(btnId) {{
      const cand = window.__v240LastActiveElement;
      window.__v240LastActiveElement = null;
      if (_v240IsUsableFocusTarget(cand)) {{
        cand.focus();
        return;
      }}
      const btn = document.getElementById(btnId);
      if (_v240IsUsableFocusTarget(btn)) {{
        btn.focus();
      }}
    }}

    function _v240SyncLauncherBtn(btnId, isOpen) {{
      const btn = document.getElementById(btnId);
      if (!btn) return;
      btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      btn.classList.toggle('active', isOpen);
    }}

    function _v240Announce(msg, liveId) {{
      const live = document.getElementById(liveId);
      if (live) live.textContent = msg;
    }}

    function _v240Notify(msg, liveId) {{
      if (liveId) _v240Announce(msg, liveId);
      if (typeof window.showToast === 'function') {{
        window.showToast(msg);
      }} else if (typeof window.cinemaToast === 'function') {{
        window.cinemaToast(msg);
      }} else {{
        const toast = document.createElement('div');
        toast.className = 'cinema-toast';
        toast.textContent = msg;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 2200);
      }}
    }}

    function _v240FindScene(scenes, targetNum) {{
      if (!Array.isArray(scenes) || !scenes.length) return null;
      let match = scenes.find((s) => s.scene_number === targetNum || s.scene_index === targetNum);
      if (!match && targetNum > 0 && targetNum <= scenes.length) {{
        match = scenes[targetNum - 1];
      }}
      return match || scenes[0];
    }}

    function _v240SyncSelect(selectId, sceneNum) {{
      const sel = document.getElementById(selectId);
      if (sel) sel.value = String(sceneNum);
    }}

    // -------------------------------------------------------------------------
    // Modal Toggles & Global Close
    // -------------------------------------------------------------------------

    function toggleV240TransportationFleetHUD(forceOpen, restoreFocus) {{
      const modal = document.getElementById('modal-transportation-fleet');
      if (!modal) return;
      const willOpen = typeof forceOpen === 'boolean' ? forceOpen : !window.v240TransportationFleetOpen;
      if (willOpen && !window.v240TransportationFleetOpen) {{
        if (typeof closeSecondaryOpenHUDs === 'function') {{
          closeSecondaryOpenHUDs('modal-transportation-fleet');
        }}
        closeAllV240HUDs('modal-transportation-fleet', false);
        _v240CaptureOpenerFocus('btn-transportation-fleet-animatic');
        window.v240TransportationFleetOpen = true;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        _v240SyncLauncherBtn('btn-transportation-fleet-animatic', true);
        renderV240TransportationFleetSVG(window.v240ActiveScene || 1);
        const dlg = modal.querySelector('.v240-dialog') || modal.querySelector('button, [tabindex="0"], select');
        if (dlg) dlg.focus();
      }} else if (!willOpen && window.v240TransportationFleetOpen) {{
        window.v240TransportationFleetOpen = false;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        _v240SyncLauncherBtn('btn-transportation-fleet-animatic', false);
        if (restoreFocus !== false && !isV240HUDOpen()) {{
          _v240RestoreOpenerFocus('btn-transportation-fleet-animatic');
        }}
      }}
    }}

    function toggleV240CameraExposureHUD(forceOpen, restoreFocus) {{
      const modal = document.getElementById('modal-camera-exposure-photometry');
      if (!modal) return;
      const willOpen = typeof forceOpen === 'boolean' ? forceOpen : !window.v240CameraExposureOpen;
      if (willOpen && !window.v240CameraExposureOpen) {{
        if (typeof closeSecondaryOpenHUDs === 'function') {{
          closeSecondaryOpenHUDs('modal-camera-exposure-photometry');
        }}
        closeAllV240HUDs('modal-camera-exposure-photometry', false);
        _v240CaptureOpenerFocus('btn-camera-exposure-animatic');
        window.v240CameraExposureOpen = true;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        _v240SyncLauncherBtn('btn-camera-exposure-animatic', true);
        renderV240CameraExposureSVG(window.v240ActiveScene || 1);
        const dlg = modal.querySelector('.v240-dialog') || modal.querySelector('button, [tabindex="0"], select');
        if (dlg) dlg.focus();
      }} else if (!willOpen && window.v240CameraExposureOpen) {{
        window.v240CameraExposureOpen = false;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        _v240SyncLauncherBtn('btn-camera-exposure-animatic', false);
        if (restoreFocus !== false && !isV240HUDOpen()) {{
          _v240RestoreOpenerFocus('btn-camera-exposure-animatic');
        }}
      }}
    }}

    function isV240HUDOpen() {{
      return Boolean(window.v240TransportationFleetOpen || window.v240CameraExposureOpen);
    }}

    function closeAllV240HUDs(exceptOrRestore, restoreFocus) {{
      let except = '';
      let shouldRestore = true;
      if (typeof exceptOrRestore === 'boolean') {{
        shouldRestore = exceptOrRestore;
      }} else {{
        except = exceptOrRestore || '';
        shouldRestore = restoreFocus !== false;
      }}
      let closedFallbackBtn = '';
      const isExceptTf = (except === 'transportation_fleet' || except === 'transportationfleet' || except === 'modal-transportation-fleet');
      const isExceptCe = (except === 'camera_exposure' || except === 'cameraexposurephotometry' || except === 'modal-camera-exposure-photometry');

      if (!isExceptTf && window.v240TransportationFleetOpen) {{
        closedFallbackBtn = 'btn-transportation-fleet-animatic';
        toggleV240TransportationFleetHUD(false, false);
      }}
      if (!isExceptCe && window.v240CameraExposureOpen) {{
        closedFallbackBtn = 'btn-camera-exposure-animatic';
        toggleV240CameraExposureHUD(false, false);
      }}
      if (shouldRestore && closedFallbackBtn) {{
        _v240RestoreOpenerFocus(closedFallbackBtn);
      }}
    }}

    window.toggleV240TransportationFleetHUD = toggleV240TransportationFleetHUD;
    window.openV240TransportationFleetHUD = function() {{ toggleV240TransportationFleetHUD(true); }};
    window.closeV240TransportationFleetHUD = function() {{ toggleV240TransportationFleetHUD(false); }};

    window.toggleV240CameraExposureHUD = toggleV240CameraExposureHUD;
    window.openV240CameraExposureHUD = function() {{ toggleV240CameraExposureHUD(true); }};
    window.closeV240CameraExposureHUD = function() {{ toggleV240CameraExposureHUD(false); }};

    window.isV240HUDOpen = isV240HUDOpen;
    window.isV240HudOpen = isV240HUDOpen;
    window.closeAllV240HUDs = closeAllV240HUDs;

    // -------------------------------------------------------------------------
    // SVG Visual Telemetry Renderers
    // -------------------------------------------------------------------------

    function renderV240TransportationFleetSVG(sceneNum) {{
      const svg = document.getElementById('transportation-fleet-svg');
      if (!svg) return;
      const data = window.v240TransportationFleetData || {{}};
      const scenes = data.scenes || [];
      const targetNum = sceneNum != null ? Number(sceneNum) : (window.v240ActiveScene || 1);
      const scene = _v240FindScene(scenes, targetNum);

      // Fail-closed empty warning check
      if (!scene || !scenes.length) {{
        svg.innerHTML = `
          <rect width="920" height="280" fill="#0b0e15" rx="8" />
          <text x="460" y="130" fill="#ef4444" font-family="monospace" font-size="14" font-weight="bold" text-anchor="middle">TRANSPORTATION FLEET MANIFEST UNPOPULATED / EMPTY SCENES</text>
          <text x="460" y="160" fill="#94a3b8" font-family="monospace" font-size="12" text-anchor="middle">FAIL-CLOSED REMEDIATION REQUIRED: Fleet vehicle load specs or basecamp route data missing</text>
        `;
        return;
      }}
      _v240SyncSelect('v240-tf-scene-select', targetNum);

      const vehicles = scene.vehicles || [];
      if (!vehicles.length) {{
        svg.innerHTML = `
          <rect width="920" height="280" fill="#0b0e15" rx="8" />
          <text x="460" y="125" fill="#ef4444" font-family="monospace" font-size="14" font-weight="bold" text-anchor="middle">EMPTY FLEET / DOT_BRIDGE_OVERWEIGHT_HOLD</text>
          <text x="460" y="155" fill="#f87171" font-family="monospace" font-size="12" text-anchor="middle">FAIL-CLOSED: Scene ${{targetNum}} has 0 assigned vehicles in load manifest</text>
        `;
        return;
      }}

      // Select worst-case vehicle across all vehicles in scene
      let worstVehicle = vehicles[0] || {{}};
      for (let i = 1; i < vehicles.length; i++) {{
        const cand = vehicles[i];
        if (cand.overweight_hold && !worstVehicle.overweight_hold) {{
          worstVehicle = cand;
        }} else if (Boolean(cand.overweight_hold) === Boolean(worstVehicle.overweight_hold)) {{
          const candGvwr = _v240Finite(cand.gvwr_utilization_pct, 0);
          const worstGvwr = _v240Finite(worstVehicle.gvwr_utilization_pct, 0);
          if (candGvwr > worstGvwr) {{
            worstVehicle = cand;
          }} else if (candGvwr === worstGvwr) {{
            const candMargin = _v240Finite(cand.bridge_margin_kg, 0);
            const worstMargin = _v240Finite(worstVehicle.bridge_margin_kg, 0);
            if (candMargin < worstMargin) {{
              worstVehicle = cand;
            }}
          }}
        }}
      }}
      const v0 = worstVehicle;

      const modeB = _v240IsModeB(scene.storytelling_mode || data.storytelling_mode);
      const th = data.thresholds || {{}};
      const gvwrGate = _v240Finite(th.max_gvwr_gate_pct, modeB ? 90.0 : 95.0);
      const drvGate = _v240Finite(th.max_driving_gate_hours, modeB ? 10.0 : 11.0);
      const ondutyGate = _v240Finite(th.max_on_duty_gate_hours, modeB ? 12.0 : 13.0);
      const restGate = _v240Finite(th.min_rest_gate_hours, modeB ? 11.0 : 10.5);
      const horizGate = _v240Finite(th.min_horiz_clearance_gate_m, modeB ? 1.5 : 1.0);
      const curbGate = _v240Finite(th.max_curb_gate_pct, modeB ? 85.0 : 95.0);

      const gvwr = _v240Finite(v0.gvwr_utilization_pct != null ? v0.gvwr_utilization_pct : scene.max_gvwr_utilization_pct, 78.0);
      const grossKg = _v240Finite(v0.gross_weight_kg, 11700.0);
      const gvwrKg = _v240Finite(v0.gvwr_kg, 15000.0);
      const bridgeMargin = _v240Finite(v0.bridge_margin_kg, 12793.99);
      const bridgeMarginStr = (bridgeMargin >= 0 ? '+' : '') + bridgeMargin.toFixed(0) + ' kg';
      const gvwrColor = gvwr <= gvwrGate ? '#10b981' : (gvwr <= 100.0 ? '#f59e0b' : '#ef4444');

      const hos = scene.driver_hos || {{}};
      const drvHours = _v240Finite(hos.driving_hours_today, 6.5);
      const ondutyHours = _v240Finite(hos.on_duty_hours_today, 10.0);
      const restHours = _v240Finite(hos.off_duty_rest_hours, 11.5);
      const rollHours = _v240Finite(hos.rolling_7day_hours, 46.0);
      const drvColor = drvHours <= drvGate ? '#10b981' : (drvHours <= 11.0 ? '#f59e0b' : '#ef4444');
      const ondutyColor = ondutyHours <= ondutyGate ? '#10b981' : (ondutyHours <= 14.0 ? '#f59e0b' : '#ef4444');
      const restColor = restHours >= restGate ? '#10b981' : '#ef4444';
      const rollColor = rollHours <= 70.0 ? '#10b981' : '#ef4444';

      const bc = scene.basecamp || {{}};
      const bname = _v240Esc(bc.basecamp_name || 'Primary Studio Lot Basecamp');
      const sweptWidth = _v240Finite(bc.swept_path_width_m, 4.93);
      const corrWidth = _v240Finite(bc.corridor_width_m, 9.5);
      const horizMargin = _v240Finite(bc.horizontal_clearance_margin_m, 4.57);
      const curbUtil = _v240Finite(bc.curb_utilization_pct, 56.47);
      const horizColor = horizMargin >= horizGate ? '#10b981' : '#ef4444';
      const curbColor = curbUtil <= curbGate ? '#10b981' : (curbUtil <= 100.0 ? '#f59e0b' : '#ef4444');

      const um = scene.unit_move || {{}};
      const moveDist = _v240Finite(um.distance_km, 18.0);
      const moveMin = _v240Finite(um.unit_move_total_min, 45.71);
      const curfewMin = _v240Finite(um.curfew_window_min, 90.0);
      const co2e = _v240Finite(um.fleet_co2e_kg, 7.56);
      const curfewColor = moveMin <= curfewMin ? '#10b981' : '#ef4444';

      // SVG Layout: 3 Columns (GVWR/Bridge, HOS Gauges, Swept-Path/Basecamp)
      svg.innerHTML = `
        <rect width="920" height="280" fill="#0b0e15" rx="8" />
        <g font-family="monospace" font-size="11" fill="#94a3b8">
          <!-- Col 1: GVWR & Federal Bridge Formula B -->
          <text x="30" y="32" font-size="12" font-weight="bold" fill="#38bdf8">GVWR &amp; FEDERAL BRIDGE B</text>
          <text x="30" y="52">Vehicle: <tspan fill="#f8fafc">${{_v240Esc(v0.vehicle_id || 'TRK-01')}} (${{_v240Esc(v0.vehicle_class || 'grip_10ton')}})</tspan></text>
          <text x="30" y="70">Gross: <tspan fill="#f8fafc">${{grossKg.toFixed(0)}} kg</tspan> / GVWR: <tspan fill="#f8fafc">${{gvwrKg.toFixed(0)}} kg</tspan></text>
          
          <!-- Bar -->
          <rect x="30" y="80" width="240" height="18" fill="#1e293b" rx="3" />
          <rect x="30" y="80" width="${{Math.min(240, Math.max(0, (gvwr / 120.0) * 240))}}" height="18" fill="${{gvwrColor}}" rx="3" />
          <line x1="${{30 + (gvwrGate / 120.0) * 240}}" y1="76" x2="${{30 + (gvwrGate / 120.0) * 240}}" y2="102" stroke="#f59e0b" stroke-width="2" stroke-dasharray="2,2" />
          <text x="280" y="93" fill="${{gvwrColor}}" font-weight="bold">${{gvwr.toFixed(1)}}%</text>

          <text x="30" y="120">Bridge Margin: <tspan fill="${{bridgeMargin >= 0 ? '#10b981' : '#ef4444'}}" font-weight="bold">${{bridgeMarginStr}}</tspan></text>
          <text x="30" y="138">Max Axle: <tspan fill="#f8fafc">${{_v240Finite(v0.max_axle_load_kg, 7800).toFixed(0)}} kg</tspan> (limit ${{_v240Finite(v0.axle_limit_kg, 15422).toFixed(0)}} kg)</text>
          <text x="30" y="156">Clean Propulsion: <tspan fill="${{v0.is_clean_propulsion ? '#10b981' : '#f59e0b'}}">${{_v240Esc(v0.propulsion || 'hvo_renewable_diesel')}}</tspan></text>
          <text x="30" y="174">Vehicles in Scene: <tspan fill="#38bdf8">${{vehicles.length}}</tspan></text>

          <!-- Col 2: FMCSA Hours of Service -->
          <text x="340" y="32" font-size="12" font-weight="bold" fill="#38bdf8">FMCSA 49 CFR &sect;395 HOURS OF SERVICE</text>
          <text x="340" y="50">Driver: <tspan fill="#f8fafc">${{_v240Esc(hos.driver_id || 'DRV-01')}} (${{_v240Esc(hos.cdl_class || 'Class A')}})</tspan></text>
          
          <text x="340" y="68">Driving: <tspan fill="${{drvColor}}">${{drvHours.toFixed(1)}}h</tspan> (gate &le;${{drvGate.toFixed(1)}}h)</text>
          <rect x="340" y="73" width="220" height="9" fill="#1e293b" rx="2" />
          <rect x="340" y="73" width="${{Math.min(220, Math.max(0, (drvHours / 14.0) * 220))}}" height="9" fill="${{drvColor}}" rx="2" />
          <line x1="${{340 + (drvGate / 14.0) * 220}}" y1="70" x2="${{340 + (drvGate / 14.0) * 220}}" y2="85" stroke="#f59e0b" stroke-width="2" />

          <text x="340" y="100">On-Duty: <tspan fill="${{ondutyColor}}">${{ondutyHours.toFixed(1)}}h</tspan> (gate &le;${{ondutyGate.toFixed(1)}}h)</text>
          <rect x="340" y="105" width="220" height="9" fill="#1e293b" rx="2" />
          <rect x="340" y="105" width="${{Math.min(220, Math.max(0, (ondutyHours / 16.0) * 220))}}" height="9" fill="${{ondutyColor}}" rx="2" />
          <line x1="${{340 + (ondutyGate / 16.0) * 220}}" y1="102" x2="${{340 + (ondutyGate / 16.0) * 220}}" y2="117" stroke="#f59e0b" stroke-width="2" />

          <text x="340" y="132">Rest: <tspan fill="${{restColor}}">${{restHours.toFixed(1)}}h</tspan> (gate &ge;${{restGate.toFixed(1)}}h)</text>
          <rect x="340" y="137" width="220" height="9" fill="#1e293b" rx="2" />
          <rect x="340" y="137" width="${{Math.min(220, Math.max(0, (restHours / 16.0) * 220))}}" height="9" fill="${{restColor}}" rx="2" />

          <text x="340" y="162">7-Day Rolling: <tspan fill="${{rollColor}}">${{rollHours.toFixed(1)}}h</tspan> / 70.0h</text>
          <rect x="340" y="167" width="220" height="9" fill="#1e293b" rx="2" />
          <rect x="340" y="167" width="${{Math.min(220, Math.max(0, (rollHours / 80.0) * 220))}}" height="9" fill="${{rollColor}}" rx="2" />

          <text x="340" y="194">HOS Compliance: <tspan fill="${{hos.hos_compliant ? '#10b981' : '#ef4444'}}" font-weight="bold">${{hos.hos_compliant ? 'CLEARED' : 'NON-COMPLIANT HOLD'}}</tspan></text>

          <!-- Col 3: Basecamp Swept-Path & Unit Move -->
          <text x="640" y="32" font-size="12" font-weight="bold" fill="#38bdf8">BASECAMP SWEPT-PATH &amp; MOVE</text>
          <text x="640" y="52">Basecamp: <tspan fill="#f8fafc">${{bname}}</tspan></text>
          <text x="640" y="70">Swept Path: <tspan fill="#f8fafc">${{sweptWidth.toFixed(2)}}m</tspan> / Corridor: <tspan fill="#f8fafc">${{corrWidth.toFixed(2)}}m</tspan></text>
          <text x="640" y="88">Horiz Margin: <tspan fill="${{horizColor}}" font-weight="bold">${{horizMargin.toFixed(2)}}m</tspan> (gate &ge;${{horizGate.toFixed(2)}}m)</text>
          
          <text x="640" y="110">Curb Util: <tspan fill="${{curbColor}}">${{curbUtil.toFixed(1)}}%</tspan> (gate &le;${{curbGate.toFixed(0)}}% &middot; ${{_v240Finite(bc.required_curb_m, 48).toFixed(0)}}m / ${{_v240Finite(bc.allocated_curb_m, 85).toFixed(0)}}m)</text>
          <rect x="640" y="116" width="240" height="12" fill="#1e293b" rx="2" />
          <rect x="640" y="116" width="${{Math.min(240, Math.max(0, (curbUtil / 120.0) * 240))}}" height="12" fill="${{curbColor}}" rx="2" />

          <text x="640" y="148">Unit Move: <tspan fill="#f8fafc">${{moveDist.toFixed(1)}} km</tspan> in <tspan fill="${{curfewColor}}">${{moveMin.toFixed(1)}} min</tspan></text>
          <text x="640" y="166">Curfew Window: <tspan fill="#f8fafc">${{curfewMin.toFixed(0)}} min</tspan> (CO2e: <tspan fill="#34d399">${{co2e.toFixed(2)}} kg</tspan>)</text>
          <text x="640" y="184">Range Reserve: <tspan fill="#34d399">${{_v240Finite(um.range_reserve_pct, 93).toFixed(1)}}%</tspan></text>
        </g>
      `;
    }}
    window.renderV240TransportationFleetSVG = renderV240TransportationFleetSVG;

    function renderV240CameraExposureSVG(sceneNum) {{
      const svg = document.getElementById('camera-exposure-snr-svg');
      if (!svg) return;
      const data = window.v240CameraExposureData || {{}};
      const scenes = data.scenes || [];
      const targetNum = sceneNum != null ? Number(sceneNum) : (window.v240ActiveScene || 1);
      const scene = _v240FindScene(scenes, targetNum);

      // Fail-closed empty warning check
      if (!scene || !scenes.length) {{
        svg.innerHTML = `
          <rect width="920" height="280" fill="#0b0e15" rx="8" />
          <text x="460" y="130" fill="#ef4444" font-family="monospace" font-size="14" font-weight="bold" text-anchor="middle">CAMERA EXPOSURE MANIFEST UNPOPULATED / EMPTY SCENES</text>
          <text x="460" y="160" fill="#94a3b8" font-family="monospace" font-size="12" text-anchor="middle">FAIL-CLOSED REMEDIATION REQUIRED: Incident photometry or sensor SNR profile missing</text>
        `;
        return;
      }}
      _v240SyncSelect('v240-ce-scene-select', targetNum);

      const modeB = _v240IsModeB(scene.storytelling_mode || data.storytelling_mode);
      const th = data.thresholds || {{}};
      const devGate = _v240Finite(th.max_abs_delta_ev_gate, modeB ? 0.25 : 0.50);
      const clipGate = _v240Finite(th.max_clip_stops_gate, modeB ? 0.20 : 0.50);
      const snrGate = _v240Finite(th.min_snr_18_gate_db, modeB ? 35.0 : 32.0);
      const drGate = _v240Finite(th.min_dr_gate_stops, modeB ? 13.5 : 12.0);
      const airyGate = _v240Finite(th.max_airy_gate_ratio, modeB ? 1.50 : 1.80);
      const judderGate = _v240Finite(th.max_pan_judder_gate_ratio, modeB ? 0.85 : 1.00);

      const p = scene.photometry || {{}};
      const deltaEv = _v240Finite(p.delta_ev_stops, 0.10);
      const absDev = Math.abs(deltaEv);
      const incLux = _v240Finite(p.incident_lux, 1000.0);
      const reqLux = _v240Finite(p.required_lux, 117.6);
      const tstop = _v240Finite(p.t_stop, 2.8);
      const iso = _v240Finite(p.ei_iso, 800.0);
      const fps = _v240Finite(p.fps, 24.0);
      const shutterDeg = _v240Finite(p.shutter_angle_deg, 180.0);
      const clipStops = _v240Finite(p.highlight_clip_stops, 0.0);
      const headroomStops = _v240Finite(p.effective_highlight_headroom_stops, 7.90);
      const devColor = absDev <= devGate ? '#10b981' : '#ef4444';
      const clipColor = clipStops <= clipGate ? '#10b981' : '#ef4444';

      const snr = scene.sensor_snr || {{}};
      const sensorProfile = _v240Esc(snr.sensor_profile || 'arri_alexa_35_s35');
      const snrDb = _v240Finite(snr.snr_18_db, 37.49);
      const drStops = _v240Finite(snr.dynamic_range_stops, 14.48);
      const snrColor = snrDb >= snrGate ? '#10b981' : '#ef4444';
      const drColor = drStops >= drGate ? '#10b981' : '#ef4444';

      const nd = scene.nd_stack || {{}};
      const ndOd = _v240Finite(nd.total_optical_density, 0.9);
      const ndType = _v240Esc(nd.nd_filtration_type || 'fsnd_full_spectrum');
      const airyRatio = _v240Finite(nd.airy_to_pitch_ratio, 0.619);
      const airyColor = airyRatio <= airyGate ? '#10b981' : '#ef4444';

      const pan = scene.pan_motion || {{}};
      const panSpeed = _v240Finite(pan.pan_deg_per_sec, 4.0);
      const maxPanSpeed = _v240Finite(pan.max_safe_pan_deg_per_sec, 6.29);
      const judderRatio = _v240Finite(pan.pan_judder_ratio, 0.636);
      const blurPx = _v240Finite(pan.motion_blur_px, 8.73);
      const judderColor = judderRatio <= judderGate ? '#10b981' : '#ef4444';

      // SVG Layout: 3 Columns (Incident Photometry, EMVA 1288 SNR/DR, Airy & ASC Judder)
      svg.innerHTML = `
        <rect width="920" height="280" fill="#0b0e15" rx="8" />
        <g font-family="monospace" font-size="11" fill="#94a3b8">
          <!-- Col 1: Photometry & Exposure EV -->
          <text x="30" y="32" font-size="12" font-weight="bold" fill="#38bdf8">INCIDENT PHOTOMETRY &amp; EV GATES</text>
          <text x="30" y="52">Sensor: <tspan fill="#f8fafc">${{sensorProfile}}</tspan></text>
          <text x="30" y="70">Exposure: <tspan fill="#f8fafc">T${{tstop.toFixed(1)}} @ ISO ${{iso.toFixed(0)}} (${{fps.toFixed(1)}}fps / ${{shutterDeg.toFixed(0)}}&deg;)</tspan></text>
          <text x="30" y="88">Incident: <tspan fill="#f8fafc">${{incLux.toFixed(0)}} lux</tspan> (req: ${{reqLux.toFixed(0)}} lux)</text>

          <text x="30" y="112">&Delta;EV Error: <tspan fill="${{devColor}}" font-weight="bold">${{deltaEv >= 0 ? '+' : ''}}${{deltaEv.toFixed(2)}} stops</tspan> (gate &le;${{devGate.toFixed(2)}})</text>
          <rect x="30" y="118" width="240" height="14" fill="#1e293b" rx="2" />
          <rect x="30" y="118" width="${{Math.min(240, Math.max(0, (absDev / 1.0) * 240))}}" height="14" fill="${{devColor}}" rx="2" />
          <line x1="${{30 + (devGate / 1.0) * 240}}" y1="114" x2="${{30 + (devGate / 1.0) * 240}}" y2="136" stroke="#f59e0b" stroke-width="2" />

          <text x="30" y="152">ND Filtration: <tspan fill="#f8fafc">${{ndType}} (OD ${{ndOd.toFixed(1)}})</tspan></text>
          <text x="30" y="170">IR-Cut Present: <tspan fill="${{nd.ir_cut_filter_present ? '#10b981' : '#ef4444'}}">${{nd.ir_cut_filter_present ? 'YES (Attenuated)' : 'NO (Pollution Risk)'}}</tspan></text>

          <!-- Col 2: EMVA 1288 SNR & Dynamic Range -->
          <text x="340" y="32" font-size="12" font-weight="bold" fill="#38bdf8">EMVA 1288 SNR &amp; DYNAMIC RANGE</text>
          <text x="340" y="52">SNR @ 18% Gray: <tspan fill="${{snrColor}}" font-weight="bold">${{snrDb.toFixed(1)}} dB</tspan> (gate &ge;${{snrGate.toFixed(1)}} dB)</text>
          <rect x="340" y="58" width="220" height="12" fill="#1e293b" rx="2" />
          <rect x="340" y="58" width="${{Math.min(220, Math.max(0, (snrDb / 50.0) * 220))}}" height="12" fill="${{snrColor}}" rx="2" />
          <line x1="${{340 + (snrGate / 50.0) * 220}}" y1="55" x2="${{340 + (snrGate / 50.0) * 220}}" y2="73" stroke="#38bdf8" stroke-width="2" />

          <text x="340" y="90">Dynamic Range: <tspan fill="${{drColor}}" font-weight="bold">${{drStops.toFixed(1)}} stops</tspan> (gate &ge;${{drGate.toFixed(1)}} stops)</text>
          <rect x="340" y="96" width="220" height="12" fill="#1e293b" rx="2" />
          <rect x="340" y="96" width="${{Math.min(220, Math.max(0, (drStops / 18.0) * 220))}}" height="12" fill="${{drColor}}" rx="2" />
          <line x1="${{340 + (drGate / 18.0) * 220}}" y1="93" x2="${{340 + (drGate / 18.0) * 220}}" y2="111" stroke="#38bdf8" stroke-width="2" />

          <text x="340" y="128">Highlight Headroom: <tspan fill="#34d399">${{headroomStops.toFixed(2)}} stops</tspan></text>
          <text x="340" y="146">Highlight Clip: <tspan fill="${{clipColor}}" font-weight="bold">${{clipStops.toFixed(2)}} stops</tspan> (gate &le;${{clipGate.toFixed(2)}} stops)</text>
          <text x="340" y="164">Full Well: <tspan fill="#f8fafc">${{_v240Finite(snr.full_well_capacity_e, 48000).toFixed(0)}} e-</tspan> &middot; Read Noise: <tspan fill="#f8fafc">${{_v240Finite(snr.read_noise_e, 2.1).toFixed(1)}} e-</tspan></text>

          <!-- Col 3: Airy Diffraction & ASC Pan-Judder -->
          <text x="640" y="32" font-size="12" font-weight="bold" fill="#38bdf8">DIFFRACTION &amp; ASC PAN-JUDDER</text>
          <text x="640" y="52">Pixel Pitch: <tspan fill="#f8fafc">${{_v240Finite(nd.pixel_pitch_um, 6.07).toFixed(2)}} &mu;m</tspan> &middot; Airy Disk: <tspan fill="#f8fafc">${{_v240Finite(nd.airy_disk_um, 3.758).toFixed(2)}} &mu;m</tspan></text>
          
          <text x="640" y="72">Airy/Pitch Ratio: <tspan fill="${{airyColor}}" font-weight="bold">${{airyRatio.toFixed(3)}}</tspan> (gate &le;${{airyGate.toFixed(2)}})</text>
          <rect x="640" y="78" width="240" height="12" fill="#1e293b" rx="2" />
          <rect x="640" y="78" width="${{Math.min(240, Math.max(0, (airyRatio / 2.5) * 240))}}" height="12" fill="${{airyColor}}" rx="2" />
          <line x1="${{640 + (airyGate / 2.5) * 240}}" y1="75" x2="${{640 + (airyGate / 2.5) * 240}}" y2="93" stroke="#f59e0b" stroke-width="2" />

          <text x="640" y="110">Pan Speed: <tspan fill="#f8fafc">${{panSpeed.toFixed(1)}}&deg;/s</tspan> (max safe: ${{maxPanSpeed.toFixed(1)}}&deg;/s)</text>
          <text x="640" y="128">Judder Ratio: <tspan fill="${{judderColor}}" font-weight="bold">${{judderRatio.toFixed(3)}}</tspan> (gate &le;${{judderGate.toFixed(2)}})</text>
          <rect x="640" y="134" width="240" height="12" fill="#1e293b" rx="2" />
          <rect x="640" y="134" width="${{Math.min(240, Math.max(0, (judderRatio / 1.5) * 240))}}" height="12" fill="${{judderColor}}" rx="2" />
          <line x1="${{640 + (judderGate / 1.5) * 240}}" y1="131" x2="${{640 + (judderGate / 1.5) * 240}}" y2="149" stroke="#f59e0b" stroke-width="2" />

          <text x="640" y="164">Motion Blur: <tspan fill="#f8fafc">${{blurPx.toFixed(1)}} px</tspan></text>
        </g>
      `;
    }}
    window.renderV240CameraExposureSVG = renderV240CameraExposureSVG;

    // -------------------------------------------------------------------------
    // Downloads & Neutralized CSV Export
    // -------------------------------------------------------------------------

    function sanitizeCsvV240(val) {{
      const raw = String(val == null ? '' : val);
      const trimmed = raw.replace(/^[\\s\\x00-\\x20\\u00a0\\u1680\\u2000-\\u200f\\u2028\\u2029\\u202f\\u205f\\u2060\\u3000\\ufeff]+/, '');
      const needsPrefix =
        (trimmed.length > 0 && (trimmed[0] === '=' || trimmed[0] === '+' || trimmed[0] === '-' || trimmed[0] === '@')) ||
        raw.startsWith('\\t') ||
        raw.startsWith('\\r') ||
        raw.startsWith('\\n');
      const safe = needsPrefix ? ("'" + raw) : raw;
      if (/[",\\r\\n]/.test(safe)) {{
        return '"' + safe.replace(/"/g, '""') + '"';
      }}
      return safe;
    }}
    window.sanitizeCsvV240 = sanitizeCsvV240;

    function _v240DownloadBlob(filename, content, type) {{
      try {{
        const blob = new Blob([content], {{ type: type || 'text/plain;charset=utf-8' }});
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }} catch (err) {{
        console.error('Download failed:', err);
      }}
    }}

    window.downloadV240TransportationFleetJSON = function() {{
      _v240DownloadBlob('transportation_fleet_manifest.json', JSON.stringify(window.v240TransportationFleetData || {{}}, null, 2), 'application/json;charset=utf-8');
      _v240Notify('Exported transportation_fleet_manifest.json', 'v240-tf-live-status');
    }};

    window.downloadV240BasecampRouteGeoJSON = function() {{
      const data = window.v240TransportationFleetData || {{}};
      const scenes = data.scenes || [];
      const features = [];

      function clampLon(l) {{ return Math.max(-180.0, Math.min(180.0, _v240Finite(l, 0.0))); }}
      function clampLat(l) {{ return Math.max(-90.0, Math.min(90.0, _v240Finite(l, 0.0))); }}

      scenes.forEach((sc, idx) => {{
        const sNum = sc.scene_number || idx + 1;
        const bc = sc.basecamp || {{}};
        const um = sc.unit_move || {{}};
        const vehicles = sc.vehicles || [];

        // 1. Basecamp polygon feature (closed ring >= 4 coordinates)
        const cLon = clampLon(bc.center_lon != null ? bc.center_lon : -118.3287);
        const cLat = clampLat(bc.center_lat != null ? bc.center_lat : 34.0928);
        const d = 0.002;
        features.push({{
          type: 'Feature',
          properties: {{
            feature_type: 'basecamp_polygon',
            scene_number: sNum,
            scene_title: sc.scene_title || '',
            basecamp_name: bc.basecamp_name || 'Primary Studio Lot Basecamp',
            allocated_curb_m: _v240Finite(bc.allocated_curb_m, 85.0),
            required_curb_m: _v240Finite(bc.required_curb_m, 48.0),
            curb_utilization_pct: _v240Finite(bc.curb_utilization_pct, 56.47)
          }},
          geometry: {{
            type: 'Polygon',
            coordinates: [
              [
                [clampLon(cLon - d), clampLat(cLat - d)],
                [clampLon(cLon + d), clampLat(cLat - d)],
                [clampLon(cLon + d), clampLat(cLat + d)],
                [clampLon(cLon - d), clampLat(cLat + d)],
                [clampLon(cLon - d), clampLat(cLat - d)]
              ]
            ]
          }}
        }});

        // 2. Vehicle stall Points for ALL vehicles in scene
        vehicles.forEach((v) => {{
          const sLon = clampLon(v.stall_lon != null ? v.stall_lon : cLon);
          const sLat = clampLat(v.stall_lat != null ? v.stall_lat : cLat);
          features.push({{
            type: 'Feature',
            properties: {{
              feature_type: 'vehicle_stall',
              scene_number: sNum,
              vehicle_id: v.vehicle_id || 'TRK-01',
              vehicle_class: v.vehicle_class || 'grip_10ton',
              propulsion: v.propulsion || 'hvo_renewable_diesel',
              gvwr_kg: _v240Finite(v.gvwr_kg, 0.0),
              gross_weight_kg: _v240Finite(v.gross_weight_kg, 0.0),
              bridge_margin_kg: _v240Finite(v.bridge_margin_kg, 0.0)
            }},
            geometry: {{
              type: 'Point',
              coordinates: [sLon, sLat]
            }}
          }});
        }});

        // 3. Unit-move LineString route (>= 2 coordinates)
        const oLon = clampLon(um.origin_lon != null ? um.origin_lon : cLon);
        const oLat = clampLat(um.origin_lat != null ? um.origin_lat : cLat);
        const dLon = clampLon(um.dest_lon != null ? um.dest_lon : -118.2437);
        const dLat = clampLat(um.dest_lat != null ? um.dest_lat : 34.0522);
        features.push({{
          type: 'Feature',
          properties: {{
            feature_type: 'unit_move_route',
            scene_number: sNum,
            origin: um.origin_name || 'Basecamp',
            destination: um.destination_name || 'Hero Set',
            distance_km: _v240Finite(um.distance_km, 18.0),
            unit_move_total_min: _v240Finite(um.unit_move_total_min, 45.71),
            curfew_window_min: _v240Finite(um.curfew_window_min, 90.0),
            fleet_co2e_kg: _v240Finite(um.fleet_co2e_kg, 7.56)
          }},
          geometry: {{
            type: 'LineString',
            coordinates: [
              [oLon, oLat],
              [dLon, dLat]
            ]
          }}
        }});
      }});

      const geojson = {{
        type: 'FeatureCollection',
        properties: {{
          project_title: data.project_title || 'Omni Production',
          storytelling_mode: data.storytelling_mode || 'A',
          total_fleet_co2e_kg: _v240Finite(data.total_fleet_co2e_kg, 0.0)
        }},
        features: features
      }};
      _v240DownloadBlob('basecamp_fleet_route.geojson', JSON.stringify(geojson, null, 2), 'application/geo+json;charset=utf-8');
      _v240Notify('Exported basecamp_fleet_route.geojson', 'v240-tf-live-status');
    }};

    window.downloadV240FleetHosAxleCSV = function() {{
      const scenes = (window.v240TransportationFleetData && window.v240TransportationFleetData.scenes) || [];
      const header = [
        'Scene', 'SceneTitle', 'Mode', 'VehicleID', 'VehicleClass', 'Propulsion',
        'GVWR_kg', 'CurbWeight_kg', 'Payload_kg', 'GrossWeight_kg', 'GVWR_UtilPct',
        'AxleCount', 'OuterAxleSpacing_ft', 'IsTandem', 'MaxAxleLoad_kg', 'BridgeLimit_kg',
        'BridgeMargin_kg', 'DriverID', 'CDL_Class', 'DriveHoursToday', 'OnDutyHoursToday',
        'RestHours', 'Rolling7DayHours', 'HOS_Compliant', 'BasecampName', 'CorridorWidth_m',
        'OverheadClearance_m', 'SweptPathWidth_m', 'HorizClearanceMargin_m', 'VertClearanceMargin_m',
        'AllocatedCurb_m', 'RequiredCurb_m', 'CurbUtilPct', 'OriginName', 'DestinationName',
        'MoveDist_km', 'MoveMin', 'CurfewWindowMin', 'RangeReservePct', 'FleetCO2e_kg',
        'Status', 'Holds'
      ];
      const rows = [header.map(sanitizeCsvV240).join(',')];

      scenes.forEach((s, idx) => {{
        const sNum = s.scene_number != null ? s.scene_number : idx + 1;
        const hos = s.driver_hos || {{}};
        const bc = s.basecamp || {{}};
        const um = s.unit_move || {{}};
        const vehicles = (s.vehicles && s.vehicles.length) ? s.vehicles : [{{}}];

        // Iterate over ALL vehicles in scene
        vehicles.forEach((v) => {{
          rows.push([
            sNum,
            s.scene_title || '',
            s.storytelling_mode || '',
            v.vehicle_id || '',
            v.vehicle_class || '',
            v.propulsion || '',
            v.gvwr_kg != null ? v.gvwr_kg : '',
            v.curb_weight_kg != null ? v.curb_weight_kg : '',
            v.payload_kg != null ? v.payload_kg : '',
            v.gross_weight_kg != null ? v.gross_weight_kg : '',
            v.gvwr_utilization_pct != null ? v.gvwr_utilization_pct : '',
            v.axle_count != null ? v.axle_count : '',
            v.outer_axle_spacing_ft != null ? v.outer_axle_spacing_ft : '',
            v.is_tandem_axle != null ? (v.is_tandem_axle ? 'TRUE' : 'FALSE') : '',
            v.max_axle_load_kg != null ? v.max_axle_load_kg : '',
            v.bridge_limit_kg != null ? v.bridge_limit_kg : '',
            v.bridge_margin_kg != null ? v.bridge_margin_kg : '',
            hos.driver_id || '',
            hos.cdl_class || '',
            hos.driving_hours_today != null ? hos.driving_hours_today : '',
            hos.on_duty_hours_today != null ? hos.on_duty_hours_today : '',
            hos.off_duty_rest_hours != null ? hos.off_duty_rest_hours : '',
            hos.rolling_7day_hours != null ? hos.rolling_7day_hours : '',
            hos.hos_compliant != null ? (hos.hos_compliant ? 'TRUE' : 'FALSE') : '',
            bc.basecamp_name || '',
            bc.corridor_width_m != null ? bc.corridor_width_m : '',
            bc.overhead_clearance_m != null ? bc.overhead_clearance_m : '',
            bc.swept_path_width_m != null ? bc.swept_path_width_m : '',
            bc.horizontal_clearance_margin_m != null ? bc.horizontal_clearance_margin_m : '',
            bc.vertical_clearance_margin_m != null ? bc.vertical_clearance_margin_m : '',
            bc.allocated_curb_m != null ? bc.allocated_curb_m : '',
            bc.required_curb_m != null ? bc.required_curb_m : '',
            bc.curb_utilization_pct != null ? bc.curb_utilization_pct : '',
            um.origin_name || '',
            um.destination_name || '',
            um.distance_km != null ? um.distance_km : '',
            um.unit_move_total_min != null ? um.unit_move_total_min : '',
            um.curfew_window_min != null ? um.curfew_window_min : '',
            um.range_reserve_pct != null ? um.range_reserve_pct : '',
            um.fleet_co2e_kg != null ? um.fleet_co2e_kg : '',
            s.clearance_status || '',
            (s.non_healable_holds || []).join(';')
          ].map(sanitizeCsvV240).join(','));
        }});
      }});

      _v240DownloadBlob('fleet_hos_axle_ledger.csv', rows.join('\\n'), 'text/csv;charset=utf-8');
      _v240Notify('Exported fleet_hos_axle_ledger.csv', 'v240-tf-live-status');
    }};

    window.downloadV240CameraExposureJSON = function() {{
      _v240DownloadBlob('camera_exposure_manifest.json', JSON.stringify(window.v240CameraExposureData || {{}}, null, 2), 'application/json;charset=utf-8');
      _v240Notify('Exported camera_exposure_manifest.json', 'v240-ce-live-status');
    }};

    window.downloadV240SensorExposureSnrCSV = function() {{
      const scenes = (window.v240CameraExposureData && window.v240CameraExposureData.scenes) || [];
      const header = [
        'Scene', 'SceneTitle', 'Mode', 'SensorProfile', 'NativeEI', 'FullWell_e',
        'QE', 'ReadNoise_e', 'EffectiveGain', 'MidGray_e', 'SNR18_dB',
        'DynamicRange_Stops', 'IncidentLux', 'TStop', 'EI_ISO', 'FPS',
        'ShutterAngle_deg', 'DeltaEV_Stops', 'SensorHighlight_Stops', 'HighlightHeadroom_Stops',
        'HighlightClip_Stops', 'IdealND_OD', 'HFOV_deg', 'SensorWidth_px',
        'PanSpeed_deg_s', 'MaxSafePanSpeed_deg_s', 'PanJudderRatio', 'MotionBlur_px',
        'Status', 'Holds'
      ];
      const rows = [header.map(sanitizeCsvV240).join(',')];

      scenes.forEach((s, idx) => {{
        const p = s.photometry || {{}};
        const snr = s.sensor_snr || {{}};
        const pan = s.pan_motion || {{}};
        rows.push([
          s.scene_number != null ? s.scene_number : idx + 1,
          s.scene_title || '',
          s.storytelling_mode || '',
          snr.sensor_profile || '',
          snr.native_base_ei != null ? snr.native_base_ei : '',
          snr.full_well_capacity_e != null ? snr.full_well_capacity_e : '',
          snr.quantum_efficiency != null ? snr.quantum_efficiency : '',
          snr.read_noise_e != null ? snr.read_noise_e : '',
          snr.effective_gain != null ? snr.effective_gain : '',
          snr.mid_gray_electrons != null ? snr.mid_gray_electrons : '',
          snr.snr_18_db != null ? snr.snr_18_db : '',
          snr.dynamic_range_stops != null ? snr.dynamic_range_stops : '',
          p.incident_lux != null ? p.incident_lux : '',
          p.t_stop != null ? p.t_stop : '',
          p.ei_iso != null ? p.ei_iso : '',
          p.fps != null ? p.fps : '',
          p.shutter_angle_deg != null ? p.shutter_angle_deg : '',
          p.delta_ev_stops != null ? p.delta_ev_stops : '',
          p.sensor_highlight_stops != null ? p.sensor_highlight_stops : '',
          p.effective_highlight_headroom_stops != null ? p.effective_highlight_headroom_stops : '',
          p.highlight_clip_stops != null ? p.highlight_clip_stops : '',
          p.ideal_nd_od != null ? p.ideal_nd_od : '',
          pan.hfov_deg != null ? pan.hfov_deg : '',
          pan.sensor_width_px != null ? pan.sensor_width_px : '',
          pan.pan_deg_per_sec != null ? pan.pan_deg_per_sec : '',
          pan.max_safe_pan_deg_per_sec != null ? pan.max_safe_pan_deg_per_sec : '',
          pan.pan_judder_ratio != null ? pan.pan_judder_ratio : '',
          pan.motion_blur_px != null ? pan.motion_blur_px : '',
          s.clearance_status || '',
          (s.non_healable_holds || []).join(';')
        ].map(sanitizeCsvV240).join(','));
      }});

      _v240DownloadBlob('sensor_exposure_snr_ledger.csv', rows.join('\\n'), 'text/csv;charset=utf-8');
      _v240Notify('Exported sensor_exposure_snr_ledger.csv', 'v240-ce-live-status');
    }};

    window.downloadV240MatteboxFilterPackCSV = function() {{
      const scenes = (window.v240CameraExposureData && window.v240CameraExposureData.scenes) || [];
      const header = [
        'Scene', 'SceneTitle', 'Mode', 'NDFiltrationType', 'ND_OpticalDensity',
        'Polarizer_OD', 'Total_OD', 'IRCutPresent', 'FilterTraySize',
        'PixelPitch_um', 'AiryDisk_um', 'AiryToPitchRatio', 'IRPollutionRisk',
        'Status', 'Holds'
      ];
      const rows = [header.map(sanitizeCsvV240).join(',')];

      scenes.forEach((s, idx) => {{
        const nd = s.nd_stack || {{}};
        rows.push([
          s.scene_number != null ? s.scene_number : idx + 1,
          s.scene_title || '',
          s.storytelling_mode || '',
          nd.nd_filtration_type || '',
          nd.nd_optical_density != null ? nd.nd_optical_density : '',
          nd.polarizer_optical_density != null ? nd.polarizer_optical_density : '',
          nd.total_optical_density != null ? nd.total_optical_density : '',
          nd.ir_cut_filter_present != null ? (nd.ir_cut_filter_present ? 'TRUE' : 'FALSE') : '',
          nd.filter_tray_size || '',
          nd.pixel_pitch_um != null ? nd.pixel_pitch_um : '',
          nd.airy_disk_um != null ? nd.airy_disk_um : '',
          nd.airy_to_pitch_ratio != null ? nd.airy_to_pitch_ratio : '',
          nd.ir_pollution_risk != null ? (nd.ir_pollution_risk ? 'TRUE' : 'FALSE') : '',
          s.clearance_status || '',
          (s.non_healable_holds || []).join(';')
        ].map(sanitizeCsvV240).join(','));
      }});

      _v240DownloadBlob('mattebox_filter_pack_order.csv', rows.join('\\n'), 'text/csv;charset=utf-8');
      _v240Notify('Exported mattebox_filter_pack_order.csv', 'v240-ce-live-status');
    }};

    // -------------------------------------------------------------------------
    // HUD Lifecycle & Hotkey Binding
    // -------------------------------------------------------------------------

    function initV240HUDs() {{
      if (window._v240Initialized || window.__v240HudsInitialized) return;
      window._v240Initialized = true;
      window.__v240HudsInitialized = true;

      renderV240TransportationFleetSVG(1);
      renderV240CameraExposureSVG(1);

      const tfModal = document.getElementById('modal-transportation-fleet');
      if (tfModal && typeof tfModal.addEventListener === 'function') {{
        tfModal.addEventListener('click', (e) => {{
          if (e.target === tfModal) toggleV240TransportationFleetHUD(false, true);
        }});
      }}
      const ceModal = document.getElementById('modal-camera-exposure-photometry');
      if (ceModal && typeof ceModal.addEventListener === 'function') {{
        ceModal.addEventListener('click', (e) => {{
          if (e.target === ceModal) toggleV240CameraExposureHUD(false, true);
        }});
      }}

      const modalEntries = [
        {{
          id: 'modal-transportation-fleet',
          open: () => toggleV240TransportationFleetHUD(true),
          close: (restoreFocus) => toggleV240TransportationFleetHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v240TransportationFleetOpen),
          toggleFn: toggleV240TransportationFleetHUD,
          closeFn: (restoreFocus) => toggleV240TransportationFleetHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v240TransportationFleetOpen)
        }},
        {{
          id: 'modal-camera-exposure-photometry',
          open: () => toggleV240CameraExposureHUD(true),
          close: (restoreFocus) => toggleV240CameraExposureHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v240CameraExposureOpen),
          toggleFn: toggleV240CameraExposureHUD,
          closeFn: (restoreFocus) => toggleV240CameraExposureHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v240CameraExposureOpen)
        }}
      ];

      if (typeof window.registerHudModal === 'function') {{
        modalEntries.forEach((m) => window.registerHudModal(m));
      }} else {{
        window.__omniHudModals = window.__omniHudModals || [];
        modalEntries.forEach((m) => {{
          const idx = window.__omniHudModals.findIndex((e) => e && e.id === m.id);
          if (idx >= 0) window.__omniHudModals[idx] = m;
          else window.__omniHudModals.push(m);
        }});
      }}

      if (typeof window.registerHudCommand === 'function') {{
        window.registerHudCommand({{
          id: 'transportationfleet',
          name: 'Production Transportation, Fleet Axle/HOS & Basecamp Logistics HUD',
          label: 'Production Transportation, Fleet Axle/HOS & Basecamp Logistics HUD',
          key: 'Alt+Shift+F5',
          shortcut: 'Alt+Shift+F5',
          hotkey: 'Alt+Shift+F5',
          category: 'Prep & Logistics',
          dept: 'Prep',
          fn: 'toggleV240TransportationFleetHUD',
          action: () => toggleV240TransportationFleetHUD()
        }});
        window.registerHudCommand({{
          id: 'cameraexposurephotometry',
          name: 'Camera Exposure, Incident Photometry & EMVA 1288 SNR HUD',
          label: 'Camera Exposure, Incident Photometry & EMVA 1288 SNR HUD',
          key: 'Alt+Shift+F6',
          shortcut: 'Alt+Shift+F6',
          hotkey: 'Alt+Shift+F6',
          category: 'Camera & Lighting',
          dept: 'Camera',
          fn: 'toggleV240CameraExposureHUD',
          action: () => toggleV240CameraExposureHUD()
        }});
      }} else if (typeof V216_HUD_COMMANDS !== 'undefined' && Array.isArray(V216_HUD_COMMANDS)) {{
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'transportationfleet')) {{
          V216_HUD_COMMANDS.push({{
            id: 'transportationfleet',
            name: 'Production Transportation, Fleet Axle/HOS & Basecamp Logistics HUD',
            dept: 'Prep',
            key: 'Alt+Shift+F5',
            fn: 'toggleV240TransportationFleetHUD'
          }});
        }}
        if (!V216_HUD_COMMANDS.some((c) => c.id === 'cameraexposurephotometry')) {{
          V216_HUD_COMMANDS.push({{
            id: 'cameraexposurephotometry',
            name: 'Camera Exposure, Incident Photometry & EMVA 1288 SNR HUD',
            dept: 'Camera',
            key: 'Alt+Shift+F6',
            fn: 'toggleV240CameraExposureHUD'
          }});
        }}
      }}

      const hotkeyEntries = [
        {{
          key: 'F5',
          shiftKey: true,
          altKey: true,
          label: 'Production Transportation, Fleet Axle/HOS & Basecamp Logistics HUD',
          fn: 'toggleV240TransportationFleetHUD'
        }},
        {{
          key: 'F6',
          shiftKey: true,
          altKey: true,
          label: 'Camera Exposure, Incident Photometry & EMVA 1288 SNR HUD',
          fn: 'toggleV240CameraExposureHUD'
        }}
      ];

      if (typeof window.registerHudHotkey === 'function') {{
        hotkeyEntries.forEach((h) => window.registerHudHotkey(h));
      }} else {{
        window.__OMNI_HOTKEY_REGISTRY__ = window.__OMNI_HOTKEY_REGISTRY__ || [];
        hotkeyEntries.forEach((entry) => {{
          const idx = window.__OMNI_HOTKEY_REGISTRY__.findIndex((h) => (
            h && h.key === entry.key && Boolean(h.shiftKey) === Boolean(entry.shiftKey) && Boolean(h.altKey) === Boolean(entry.altKey)
          ));
          if (idx >= 0) window.__OMNI_HOTKEY_REGISTRY__[idx] = entry;
          else window.__OMNI_HOTKEY_REGISTRY__.push(entry);
        }});
      }}

      // Playhead synchronization via centralized array
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {{
        const sNum = Number(
          evt && typeof evt === 'object'
            ? (evt.sceneNumber != null ? evt.sceneNumber : (evt.sceneIndex != null ? evt.sceneIndex : evt.scene))
            : evt
        );
        if (Number.isFinite(sNum) && sNum > 0) {{
          window.v240ActiveScene = sNum;
          if (window.v240TransportationFleetOpen) {{
            renderV240TransportationFleetSVG(sNum);
          }}
          if (window.v240CameraExposureOpen) {{
            renderV240CameraExposureSVG(sNum);
          }}
        }}
      }});

      // Escape key listener for modal closure
      document.addEventListener('keydown', (e) => {{
        if (e.key === 'Escape' && isV240HUDOpen()) {{
          closeAllV240HUDs(true);
          e.stopPropagation();
        }}
      }});
    }}
    window.initV240HUDs = initV240HUDs;
    if (document.readyState === 'loading') {{
      document.addEventListener('DOMContentLoaded', initV240HUDs);
    }} else {{
      initV240HUDs();
    }}
    """


# ---------------------------------------------------------------------------
# Bundle Compilation & Asset Registry
# ---------------------------------------------------------------------------


def build_v240_hud_assets(bible_or_bundle: Any = None) -> Dict[str, Any]:
    """Compiles complete Dark-Room Cinema HUD components and launchers."""
    tf_state = synthesize_v240_transportation_fleet_state(bible_or_bundle)
    ce_state = synthesize_v240_camera_exposure_state(bible_or_bundle)

    btn_tf = (
        '<button type="button" id="btn-transportation-fleet-animatic" class="dept-tray-btn" '
        'onclick="toggleV240TransportationFleetHUD()" '
        'aria-expanded="false" aria-haspopup="dialog" aria-controls="modal-transportation-fleet" '
        'title="Production Transportation, Fleet Axle/HOS &amp; Basecamp Logistics HUD [Alt+Shift+F5]">'
        'Fleet &amp; Basecamp'
        '</button>'
    )

    btn_ce = (
        '<button type="button" id="btn-camera-exposure-animatic" class="dept-tray-btn" '
        'onclick="toggleV240CameraExposureHUD()" '
        'aria-expanded="false" aria-haspopup="dialog" aria-controls="modal-camera-exposure-photometry" '
        'title="Camera Exposure, Incident Photometry &amp; EMVA 1288 SNR HUD [Alt+Shift+F6]">'
        'Exposure &amp; SNR'
        '</button>'
    )

    css_content = build_v240_hud_css()
    html_content = build_v240_hud_html(tf_state, ce_state)
    js_content = build_v240_hud_js(tf_state, ce_state)

    return {
        "css": css_content,
        "html": html_content,
        "modals_html": html_content,
        "js": js_content,
        "scripts_html": js_content,
        "launcher_transportation_fleet": btn_tf,
        "launcher_camera_exposure": btn_ce,
        "btn_transportation_fleet": btn_tf,
        "btn_camera_exposure": btn_ce,
        "toolbar_buttons": btn_tf + "\n" + btn_ce,
    }


compile_v240_hud_styles = build_v240_hud_css
compile_v240_hud_markup = build_v240_hud_html
compile_v240_hud_html = build_v240_hud_html
compile_v240_hud_script = build_v240_hud_js
compile_v240_hud_bundle = build_v240_hud_assets
build_v240_hud_bundle = build_v240_hud_assets

__all__ = [
    "synthesize_v240_transportation_fleet_state",
    "synthesize_v240_camera_exposure_state",
    "build_v240_hud_css",
    "build_v240_hud_html",
    "build_v240_hud_js",
    "build_v240_hud_assets",
    "build_v240_hud_bundle",
    "compile_v240_hud_styles",
    "compile_v240_hud_markup",
    "compile_v240_hud_html",
    "compile_v240_hud_script",
    "compile_v240_hud_bundle",
]
