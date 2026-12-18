"""PM-FEAT-079: Production Transportation, Fleet Axle/DOT Bridge Weight, FMCSA HOS & Basecamp Swept-Path Engine.

Deterministic fail-closed transportation logistics and commercial motor-vehicle safety engine:
1. Federal Bridge Gross Weight Formula & Axle Load Governance:
   - Federal Bridge Formula: W_lb = min(80000.0, 500.0 * ((L * N) / (N - 1) + 12 * N + 36)), converted * 0.45359237.
   - Single axle limit = 9071.85 kg (20,000 lb); Tandem axle group limit = 15422.14 kg (34,000 lb).
   - Mode A GVWR utilization <= 95.0%; Mode B <= 90.0%.
   - Non-healable hard hold: DOT_BRIDGE_OVERWEIGHT_HOLD (gvwr_utilization_pct > 100.0 OR gross_weight_kg > bridge_limit_kg
     OR max_axle_load_kg > axle_limit_kg when oversize_permit_approved == False, OR empty vehicles list).
2. FMCSA Hours of Service (49 CFR Part 395) Driver Compliance:
   - Non-waivable federal hard caps: driving <= 11.0h, on_duty <= 14.0h, off_duty_rest >= 10.0h, rolling_7day <= 70.0h.
   - Mode A operational caps: driving <= 10.0h, on_duty <= 13.0h, rest >= 10.5h.
   - Mode B operational caps: driving <= 9.0h, on_duty <= 12.0h, rest >= 11.0h.
   - Non-healable hard hold: FMCSA_HOS_VIOLATION_HOLD on any federal ceiling breach.
3. Basecamp Ackermann Swept-Path Geometry & Curb Footprint:
   - R_outer = sqrt((R_min + w)^2 + L_oh^2); R_inner = sqrt(max(0.0, R_min^2 - L_wb^2));
     swept_path_width_m = R_outer - R_inner.
   - Horizontal clearance margin >= 1.0 m (Mode A) / >= 1.5 m (Mode B); vertical >= 0.30 m (Mode A) / >= 0.45 m (Mode B).
   - Curb footprint = sum(length_m + 2.5); utilization <= 95.0% (Mode A) / <= 85.0% (Mode B).
   - Non-healable hard hold: BASECAMP_ACCESS_BLOCKED_HOLD (horizontal < 0.0 m OR vertical < 0.15 m
     OR (required_curb_m > allocated_curb_m * 1.15 and overflow_lot_secured == False)).
4. Unit-Move Curfew, Range Reserve & Fleet Carbon Accounting:
   - CO2e factors: tier4_diesel=2.68 kg/L, hvo_renewable_diesel=0.54 kg/L, battery_electric_ev=kwh * grid_intensity,
     hybrid_diesel_ev=weighted split.
   - Range reserve >= 25.0% (Mode A) / >= 35.0% (Mode B).
   - Non-healable hard hold: UNIT_MOVE_CURFEW_HOLD ((unit_move_total_min > curfew_window_min and hard_curfew_locked)
     OR range_reserve_pct < 10.0).
5. RFC 7946 GeoJSON basecamp/route export, formula-neutralized CSV ledger, JSON manifest & Transportation Captain brief.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from omni_director.schemas import (
    BasecampSweptPathSpec,
    DriverHosShiftSpec,
    FleetPropulsionEnum,
    FleetVehicleClassEnum,
    FleetVehicleLoadSpec,
    MasterProductionBible,
    MasterTransportationFleetManifest,
    SceneTransportationFleetSpec,
    StorytellingMode,
    TransportClearanceEnum,
    UnitMoveEnergySpec,
    is_mode_b,
    neutralize_csv_cell,
)

# ---------------------------------------------------------------------------
# Strict DOT / FMCSA / Ackermann / Carbon Governance Constants
# ---------------------------------------------------------------------------
LB_TO_KG: float = 0.45359237
FEDERAL_BRIDGE_MAX_LB: float = 80000.0
SINGLE_AXLE_LIMIT_KG: float = 9071.85
TANDEM_AXLE_LIMIT_KG: float = 15422.14

MODE_A_MAX_GVWR_PCT: float = 95.0
MODE_B_MAX_GVWR_PCT: float = 90.0
HARD_MAX_GVWR_PCT: float = 100.0

FMCSA_MAX_DRIVING_HOURS: float = 11.0
FMCSA_MAX_ON_DUTY_HOURS: float = 14.0
FMCSA_MIN_REST_HOURS: float = 10.0
FMCSA_MAX_7DAY_HOURS: float = 70.0

MODE_A_MAX_DRIVING_HOURS: float = 10.0
MODE_A_MAX_ON_DUTY_HOURS: float = 13.0
MODE_A_MIN_REST_HOURS: float = 10.5

MODE_B_MAX_DRIVING_HOURS: float = 9.0
MODE_B_MAX_ON_DUTY_HOURS: float = 12.0
MODE_B_MIN_REST_HOURS: float = 11.0

HARD_MIN_HORIZONTAL_CLEARANCE_M: float = 0.0
HARD_MIN_VERTICAL_CLEARANCE_M: float = 0.15
HARD_MAX_CURB_OVERFLOW_FACTOR: float = 1.15
VEHICLE_CURB_GAP_M: float = 2.5

MODE_A_MIN_HORIZONTAL_CLEARANCE_M: float = 1.0
MODE_B_MIN_HORIZONTAL_CLEARANCE_M: float = 1.5
MODE_A_MIN_VERTICAL_CLEARANCE_M: float = 0.30
MODE_B_MIN_VERTICAL_CLEARANCE_M: float = 0.45
MODE_A_MAX_CURB_UTIL_PCT: float = 95.0
MODE_B_MAX_CURB_UTIL_PCT: float = 85.0

HARD_MIN_RANGE_RESERVE_PCT: float = 10.0
MODE_A_MIN_RANGE_RESERVE_PCT: float = 25.0
MODE_B_MIN_RANGE_RESERVE_PCT: float = 35.0

CO2E_TIER4_DIESEL_KG_PER_L: float = 2.68
CO2E_HVO_RENEWABLE_KG_PER_L: float = 0.54

_MODE_A_EXACT = frozenset({"A", "MODE_A", "MODE A", "MONTAGE", "STANDARD", "MULTI_CAMERA", "MULTI-CAMERA"})

HOLD_PRIORITY_ORDER: Tuple[str, ...] = (
    "DOT_BRIDGE_OVERWEIGHT_HOLD",
    "FMCSA_HOS_VIOLATION_HOLD",
    "BASECAMP_ACCESS_BLOCKED_HOLD",
    "UNIT_MOVE_CURFEW_HOLD",
)

NON_HEALABLE_HOLD_CODES = frozenset(HOLD_PRIORITY_ORDER)


# ---------------------------------------------------------------------------
# Fail-Closed Primitive Parsers & Mode Normalization
# ---------------------------------------------------------------------------
def _safe_finite_float(val: Any) -> Tuple[float, bool]:
    """Fail-closed finite float parser rejecting None, bool, NaN, and +/-Inf."""
    if val is None or isinstance(val, bool):
        return 0.0, False
    try:
        f = float(val)
    except (ValueError, TypeError):
        return 0.0, False
    if not math.isfinite(f):
        return 0.0, False
    return f, True


def _safe_int(
    val: Any,
    min_val: Optional[int] = None,
    max_val: Optional[int] = None,
) -> Tuple[int, bool]:
    """Fail-closed integer parser rejecting None, bool, NaN, +/-Inf, and fractional floats."""
    f, ok = _safe_finite_float(val)
    if not ok or abs(f - round(f)) > 1e-6:
        return 0, False
    i = int(round(f))
    if min_val is not None and i < min_val:
        return 0, False
    if max_val is not None and i > max_val:
        return 0, False
    return i, True


def _parse_strict_bool(
    val: Any,
    default: bool = False,
    default_on_invalid: Optional[bool] = None,
) -> bool:
    """Fail-closed strict boolean parser rejecting arbitrary truthy strings like 'false' or '0'."""
    invalid_ret = default if default_on_invalid is None else default_on_invalid
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if not math.isfinite(val):
            return invalid_ret
        if val == 1:
            return True
        if val == 0:
            return False
        return invalid_ret
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in ("true", "1", "yes", "on"):
            return True
        if norm in ("false", "0", "no", "off"):
            return False
        return invalid_ret
    return invalid_ret


def _resolve_domain_str(domain_or_bible: Any) -> str:
    if domain_or_bible is None:
        return "tech_hardware"
    if isinstance(domain_or_bible, str):
        s = domain_or_bible.strip().lower()
        return "tech_hardware" if s in ("", "general") else s
    domain = getattr(domain_or_bible, "domain_archetype", None) or "tech_hardware"
    s = (domain.value if hasattr(domain, "value") else str(domain)).strip().lower()
    return "tech_hardware" if s in ("", "general") else s


def normalize_storytelling_mode(bible_or_mode: Any) -> str:
    """Normalizes storytelling mode to 'A' or 'B' using canonical is_mode_b."""
    if bible_or_mode is None:
        return "A"
    if isinstance(bible_or_mode, bool):
        return "B"
    mode = getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
    if mode is None:
        return "A"
    if isinstance(mode, bool):
        return "B"
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN or is_mode_b(mode):
        return "B"
    if mode == StorytellingMode.MODE_A_PARALLEL_CUT:
        return "A"
    raw_val = getattr(mode, "value", mode)
    if not isinstance(raw_val, str):
        return "B"
    mode_str = raw_val.strip().upper()
    if not mode_str:
        return "A"
    if mode_str in _MODE_A_EXACT or mode_str.startswith("MODE A") or mode_str.startswith("MODE_A"):
        return "A"
    return "B"


def _is_mode_b(raw_mode: Any) -> bool:
    return is_mode_b(getattr(raw_mode, "storytelling_mode", raw_mode) if hasattr(raw_mode, "storytelling_mode") else raw_mode)


def _parse_vehicle_class(val: Any) -> Tuple[Optional[FleetVehicleClassEnum], bool]:
    if isinstance(val, FleetVehicleClassEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for item in FleetVehicleClassEnum:
            if item.value == norm or item.name.lower() == norm:
                return item, True
    return None, False


def _parse_propulsion(val: Any) -> Tuple[Optional[FleetPropulsionEnum], bool]:
    if isinstance(val, FleetPropulsionEnum):
        return val, True
    if isinstance(val, str):
        norm = val.strip().lower()
        for item in FleetPropulsionEnum:
            if item.value == norm or item.name.lower() == norm:
                return item, True
    return None, False


def _safe_lon_lat(lon: Any, lat: Any, default_lon: float = -118.3287, default_lat: float = 34.0928) -> Tuple[float, float]:
    """Validates and clamps WGS84 longitude [-180, 180] and latitude [-90, 90] for RFC 7946 GeoJSON."""
    lo, ok_lo = _safe_finite_float(lon)
    la, ok_la = _safe_finite_float(lat)
    safe_lo = max(-180.0, min(180.0, lo)) if ok_lo else default_lon
    safe_la = max(-90.0, min(90.0, la)) if ok_la else default_lat
    return round(safe_lo, 6), round(safe_la, 6)


# ---------------------------------------------------------------------------
# Pure Fail-Closed Transportation Physics Functions
# ---------------------------------------------------------------------------
def _compute_bridge_weight_limit_raw(axle_count: Any, outer_axle_spacing_ft: Any) -> Tuple[float, bool]:
    n, ok_n = _safe_int(axle_count, min_val=2, max_val=20)
    l_ft, ok_l = _safe_finite_float(outer_axle_spacing_ft)
    if not (ok_n and ok_l) or n < 2 or l_ft <= 0.0 or l_ft > 200.0:
        return 0.0, False
    w_lb = min(FEDERAL_BRIDGE_MAX_LB, 500.0 * (((l_ft * float(n)) / float(n - 1)) + 12.0 * float(n) + 36.0))
    w_kg = w_lb * LB_TO_KG
    if not math.isfinite(w_kg) or w_kg <= 0.0:
        return 0.0, False
    return w_kg, True


def compute_bridge_weight_limit_kg(axle_count: Any, outer_axle_spacing_ft: Any) -> float:
    """Computes Federal Bridge Gross Weight Formula limit in kg.

    W_lb = min(80000.0, 500.0 * ((L * N) / (N - 1) + 12 * N + 36)), converted * 0.45359237.
    Fails closed to 0.0 on invalid axle_count (< 2, bool, None, NaN) or outer_axle_spacing_ft (<= 0).
    """
    w_kg, ok = _compute_bridge_weight_limit_raw(axle_count, outer_axle_spacing_ft)
    if not ok:
        return 0.0
    return round(w_kg, 2)


def compute_vehicle_axle_metrics(
    gvwr_kg: Any,
    curb_weight_kg: Any,
    payload_kg: Any,
    axle_count: Any,
    outer_axle_spacing_ft: Any,
    is_tandem_axle: Any = True,
    max_axle_load_kg: Any = None,
    oversize_permit_approved: Any = False,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Computes vehicle gross weight, GVWR utilization, Federal Bridge Formula limit & axle compliance.

    Non-healable DOT_BRIDGE_OVERWEIGHT_HOLD triggers when oversize_permit_approved == False AND any of:
    - gvwr_utilization_pct > 100.0
    - gross_weight_kg > bridge_limit_kg
    - max_axle_load_kg > axle_limit_kg (9071.85 kg single / 15422.14 kg tandem)
    or when any physical input is invalid/non-finite.
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    mode_max_gvwr = MODE_B_MAX_GVWR_PCT if eff_mode == "B" else MODE_A_MAX_GVWR_PCT

    gvwr, ok_gvwr = _safe_finite_float(gvwr_kg)
    curb, ok_curb = _safe_finite_float(curb_weight_kg)
    payload, ok_pay = _safe_finite_float(payload_kg)
    bridge_kg, ok_bridge = _compute_bridge_weight_limit_raw(axle_count, outer_axle_spacing_ft)
    tandem = _parse_strict_bool(is_tandem_axle, default=True, default_on_invalid=False)
    permit = _parse_strict_bool(oversize_permit_approved, default=False, default_on_invalid=False)
    axle_limit = TANDEM_AXLE_LIMIT_KG if tandem else SINGLE_AXLE_LIMIT_KG

    if not (ok_gvwr and ok_curb and ok_pay and ok_bridge) or gvwr <= 0.0 or curb < 0.0 or payload < 0.0:
        return {
            "valid": False,
            "gross_weight_kg": 999999.0,
            "gvwr_utilization_pct": 999.0,
            "bridge_limit_kg": 0.0,
            "bridge_margin_kg": -999999.0,
            "axle_limit_kg": axle_limit,
            "max_axle_load_kg": 999999.0,
            "oversize_permit_approved": permit,
            "hard_hold": True,
            "hold_code": "DOT_BRIDGE_OVERWEIGHT_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Invalid or non-finite vehicle weight / axle parameters; fail-closed DOT_BRIDGE_OVERWEIGHT_HOLD."],
        }

    gross = curb + payload
    gvwr_util = 100.0 * (gross / gvwr)
    n_axles, _ = _safe_int(axle_count, min_val=2)
    min_physical_axle = min(gross, gross * (2.0 / float(n_axles))) if tandem else (gross / float(n_axles))

    if max_axle_load_kg is None:
        eff_axle_load = min_physical_axle
    else:
        supplied_axle, ok_axle = _safe_finite_float(max_axle_load_kg)
        if not ok_axle or supplied_axle < 0.0:
            return {
                "valid": False,
                "gross_weight_kg": round(gross, 2),
                "gvwr_utilization_pct": round(gvwr_util, 2),
                "bridge_limit_kg": round(bridge_kg, 2),
                "bridge_margin_kg": round(bridge_kg - gross, 2),
                "axle_limit_kg": axle_limit,
                "max_axle_load_kg": 999999.0,
                "oversize_permit_approved": permit,
                "hard_hold": True,
                "hold_code": "DOT_BRIDGE_OVERWEIGHT_HOLD",
                "advisory": False,
                "compliant": False,
                "issues": ["Invalid or negative max_axle_load_kg; fail-closed DOT_BRIDGE_OVERWEIGHT_HOLD."],
            }
        # Enforce physical conservation-of-mass pigeonhole lower bound so under-reported axle loads cannot bypass DOT caps
        eff_axle_load = max(supplied_axle, min_physical_axle)

    bridge_margin = bridge_kg - gross
    issues: List[str] = []
    overweight_breach = (
        (gvwr_util > HARD_MAX_GVWR_PCT)
        or (gross > bridge_kg)
        or (eff_axle_load > axle_limit)
    )
    hard_hold = overweight_breach and (not permit)
    advisory = False

    if hard_hold:
        if gvwr_util > HARD_MAX_GVWR_PCT:
            issues.append(
                f"Vehicle GVWR utilization {gvwr_util:.1f}% exceeds 100.0% legal ceiling without oversize permit."
            )
        if gross > bridge_kg:
            issues.append(
                f"Vehicle gross weight {gross:.1f} kg exceeds Federal Bridge Formula limit {bridge_kg:.1f} kg without permit."
            )
        if eff_axle_load > axle_limit:
            issues.append(
                f"Vehicle max axle load {eff_axle_load:.1f} kg exceeds DOT {'tandem' if tandem else 'single'} "
                f"limit {axle_limit:.2f} kg without permit."
            )
    elif gvwr_util > mode_max_gvwr:
        advisory = True
        issues.append(
            f"Vehicle GVWR utilization {gvwr_util:.1f}% exceeds Mode {eff_mode} operational ceiling ({mode_max_gvwr:.1f}%)."
        )

    return {
        "valid": True,
        "gross_weight_kg": round(gross, 2),
        "gvwr_utilization_pct": round(gvwr_util, 2),
        "bridge_limit_kg": round(bridge_kg, 2),
        "bridge_margin_kg": round(bridge_margin, 2),
        "axle_limit_kg": axle_limit,
        "max_axle_load_kg": round(eff_axle_load, 2),
        "oversize_permit_approved": permit,
        "hard_hold": hard_hold,
        "hold_code": "DOT_BRIDGE_OVERWEIGHT_HOLD" if hard_hold else None,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


def evaluate_fmcsa_hos_compliance(
    driving_hours_today: Any,
    on_duty_hours_today: Any,
    off_duty_rest_hours: Any,
    rolling_7day_hours: Any,
    storytelling_mode: Any = "A",
    relief_driver_assigned: Any = False,
) -> Dict[str, Any]:
    """Evaluates FMCSA 49 CFR Part 395 driver Hours of Service compliance.

    Federal hard caps (non-waivable FMCSA_HOS_VIOLATION_HOLD):
    driving <= 11.0h, on_duty <= 14.0h, rest >= 10.0h, rolling_7day <= 70.0h.
    Mode A operational caps: driving <= 10.0h, on_duty <= 13.0h, rest >= 10.5h.
    Mode B operational caps: driving <= 9.0h, on_duty <= 12.0h, rest >= 11.0h.
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    is_b = eff_mode == "B"
    mode_max_drv = MODE_B_MAX_DRIVING_HOURS if is_b else MODE_A_MAX_DRIVING_HOURS
    mode_max_duty = MODE_B_MAX_ON_DUTY_HOURS if is_b else MODE_A_MAX_ON_DUTY_HOURS
    mode_min_rest = MODE_B_MIN_REST_HOURS if is_b else MODE_A_MIN_REST_HOURS

    drv, ok_drv = _safe_finite_float(driving_hours_today)
    duty, ok_duty = _safe_finite_float(on_duty_hours_today)
    rest, ok_rest = _safe_finite_float(off_duty_rest_hours)
    roll7, ok_7 = _safe_finite_float(rolling_7day_hours)
    relief = _parse_strict_bool(relief_driver_assigned, default=False, default_on_invalid=False)

    if not (ok_drv and ok_duty and ok_rest and ok_7) or drv < 0.0 or duty < 0.0 or rest < 0.0 or roll7 < 0.0:
        return {
            "valid": False,
            "hard_hold": True,
            "hold_code": "FMCSA_HOS_VIOLATION_HOLD",
            "advisory": False,
            "compliant": False,
            "relief_driver_assigned": relief,
            "issues": ["Invalid or negative FMCSA HOS shift hours; fail-closed FMCSA_HOS_VIOLATION_HOLD."],
        }

    issues: List[str] = []
    hard_hold = False
    advisory = False

    if duty < drv - 1e-6:
        hard_hold = True
        issues.append(
            f"Contradictory FMCSA HOS shift log: on-duty hours ({duty:.2f}h) cannot be less than driving hours ({drv:.2f}h)."
        )
    if roll7 < duty - 1e-6:
        hard_hold = True
        issues.append(
            f"Contradictory FMCSA HOS shift log: rolling 7-day hours ({roll7:.2f}h) cannot be less than today's on-duty hours ({duty:.2f}h)."
        )
    if drv > FMCSA_MAX_DRIVING_HOURS:
        hard_hold = True
        issues.append(f"Driver hours {drv:.2f}h exceeds FMCSA federal 11.0h driving cap.")
    if duty > FMCSA_MAX_ON_DUTY_HOURS:
        hard_hold = True
        issues.append(f"On-duty window {duty:.2f}h exceeds FMCSA federal 14.0h cap.")
    if rest < FMCSA_MIN_REST_HOURS:
        hard_hold = True
        issues.append(f"Off-duty rest {rest:.2f}h is below FMCSA federal 10.0h minimum.")
    if roll7 > FMCSA_MAX_7DAY_HOURS:
        hard_hold = True
        issues.append(f"Rolling 7-day hours {roll7:.2f}h exceeds FMCSA federal 70.0h cap.")

    if not hard_hold:
        if drv > mode_max_drv:
            advisory = True
            issues.append(
                f"Driving hours {drv:.2f}h exceeds Mode {eff_mode} ceiling ({mode_max_drv:.1f}h)."
            )
        if duty > mode_max_duty:
            advisory = True
            issues.append(
                f"On-duty hours {duty:.2f}h exceeds Mode {eff_mode} ceiling ({mode_max_duty:.1f}h)."
            )
        if rest < mode_min_rest:
            advisory = True
            issues.append(
                f"Off-duty rest {rest:.2f}h is below Mode {eff_mode} floor ({mode_min_rest:.1f}h)."
            )

    return {
        "valid": True,
        "driving_hours_today": round(drv, 2),
        "on_duty_hours_today": round(duty, 2),
        "off_duty_rest_hours": round(rest, 2),
        "rolling_7day_hours": round(roll7, 2),
        "relief_driver_assigned": relief,
        "hard_hold": hard_hold,
        "hold_code": "FMCSA_HOS_VIOLATION_HOLD" if hard_hold else None,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


def compute_swept_path_clearance_m(
    min_turning_radius_m: Any,
    vehicle_width_m: Any,
    wheelbase_m: Any,
    front_overhang_m: Any,
    corridor_width_m: Any,
    overhead_clearance_m: Any,
    vehicle_height_m: Any,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Computes Ackermann swept-path turning envelope and horizontal/vertical basecamp clearances.

    R_outer = sqrt((R_min + w)^2 + L_oh^2)
    R_inner = sqrt(max(0.0, R_min^2 - L_wb^2))
    swept_path_width_m = R_outer - R_inner
    Non-healable BASECAMP_ACCESS_BLOCKED_HOLD if horizontal < 0.0 m OR vertical < 0.15 m.
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    is_b = eff_mode == "B"
    min_horiz = MODE_B_MIN_HORIZONTAL_CLEARANCE_M if is_b else MODE_A_MIN_HORIZONTAL_CLEARANCE_M
    min_vert = MODE_B_MIN_VERTICAL_CLEARANCE_M if is_b else MODE_A_MIN_VERTICAL_CLEARANCE_M

    r_min, ok_r = _safe_finite_float(min_turning_radius_m)
    w, ok_w = _safe_finite_float(vehicle_width_m)
    l_wb, ok_wb = _safe_finite_float(wheelbase_m)
    l_oh, ok_oh = _safe_finite_float(front_overhang_m)
    corr, ok_c = _safe_finite_float(corridor_width_m)
    ovh, ok_ov = _safe_finite_float(overhead_clearance_m)
    vh, ok_vh = _safe_finite_float(vehicle_height_m)

    if (
        not (ok_r and ok_w and ok_wb and ok_oh and ok_c and ok_ov and ok_vh)
        or r_min <= 0.0
        or w <= 0.0
        or l_wb <= 0.0
        or l_oh < 0.0
        or corr <= 0.0
        or ovh <= 0.0
        or vh <= 0.0
    ):
        return {
            "valid": False,
            "outer_swept_radius_m": 99.0,
            "inner_swept_radius_m": 0.0,
            "swept_path_width_m": 99.0,
            "horizontal_clearance_margin_m": -99.0,
            "vertical_clearance_margin_m": -99.0,
            "hard_hold": True,
            "hold_code": "BASECAMP_ACCESS_BLOCKED_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Invalid or non-positive Ackermann swept-path parameters; fail-closed BASECAMP_ACCESS_BLOCKED_HOLD."],
        }

    r_outer = math.sqrt(((r_min + w) ** 2) + (l_oh ** 2))
    r_inner = math.sqrt(max(0.0, (r_min ** 2) - (l_wb ** 2)))
    swept_w = r_outer - r_inner
    horiz_margin = corr - swept_w
    vert_margin = ovh - vh

    issues: List[str] = []
    hard_hold = False
    advisory = False

    if horiz_margin < HARD_MIN_HORIZONTAL_CLEARANCE_M:
        hard_hold = True
        issues.append(
            f"Basecamp corridor width {corr:.2f}m cannot accommodate Ackermann swept path {swept_w:.2f}m "
            f"(margin {horiz_margin:.2f}m < 0.0m)."
        )
    elif horiz_margin < min_horiz:
        advisory = True
        issues.append(
            f"Horizontal swept-path margin {horiz_margin:.2f}m below Mode {eff_mode} minimum ({min_horiz:.2f}m)."
        )

    if vert_margin < HARD_MIN_VERTICAL_CLEARANCE_M:
        hard_hold = True
        issues.append(
            f"Overhead vertical clearance margin {vert_margin:.2f}m is below hard bridge-strike floor "
            f"({HARD_MIN_VERTICAL_CLEARANCE_M:.2f}m)."
        )
    elif vert_margin < min_vert:
        advisory = True
        issues.append(
            f"Vertical clearance margin {vert_margin:.2f}m below Mode {eff_mode} minimum ({min_vert:.2f}m)."
        )

    return {
        "valid": True,
        "outer_swept_radius_m": round(r_outer, 3),
        "inner_swept_radius_m": round(r_inner, 3),
        "swept_path_width_m": round(swept_w, 3),
        "horizontal_clearance_margin_m": round(horiz_margin, 3),
        "vertical_clearance_margin_m": round(vert_margin, 3),
        "hard_hold": hard_hold,
        "hold_code": "BASECAMP_ACCESS_BLOCKED_HOLD" if hard_hold else None,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


def compute_basecamp_curb_footprint_m(
    vehicle_lengths_m: Sequence[Any],
    allocated_curb_m: Any,
    overflow_lot_secured: Any = False,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Computes total basecamp linear curb footprint sum(length_m + 2.5) and utilization %.

    Non-healable BASECAMP_ACCESS_BLOCKED_HOLD if required_curb_m > allocated_curb_m * 1.15
    and overflow_lot_secured == False (or invalid inputs).
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    max_curb_pct = MODE_B_MAX_CURB_UTIL_PCT if eff_mode == "B" else MODE_A_MAX_CURB_UTIL_PCT

    alloc, ok_alloc = _safe_finite_float(allocated_curb_m)
    overflow = _parse_strict_bool(overflow_lot_secured, default=False, default_on_invalid=False)

    if not isinstance(vehicle_lengths_m, (list, tuple)) or len(vehicle_lengths_m) == 0 or not ok_alloc or alloc <= 0.0:
        return {
            "valid": False,
            "required_curb_m": 9999.0,
            "curb_utilization_pct": 999.0,
            "overflow_lot_secured": overflow,
            "hard_hold": True,
            "hold_code": "BASECAMP_ACCESS_BLOCKED_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Empty vehicle list or non-positive allocated_curb_m; fail-closed BASECAMP_ACCESS_BLOCKED_HOLD."],
        }

    req_curb = 0.0
    for raw_len in vehicle_lengths_m:
        v_len, ok_len = _safe_finite_float(raw_len)
        if not ok_len or v_len <= 0.0:
            return {
                "valid": False,
                "required_curb_m": 9999.0,
                "curb_utilization_pct": 999.0,
                "overflow_lot_secured": overflow,
                "hard_hold": True,
                "hold_code": "BASECAMP_ACCESS_BLOCKED_HOLD",
                "advisory": False,
                "compliant": False,
                "issues": ["Invalid or non-positive vehicle length in basecamp curb calculation."],
            }
        req_curb += v_len + VEHICLE_CURB_GAP_M

    util_pct = 100.0 * (req_curb / alloc)
    issues: List[str] = []
    hard_hold = False
    advisory = False

    if req_curb > (alloc * HARD_MAX_CURB_OVERFLOW_FACTOR) and not overflow:
        hard_hold = True
        issues.append(
            f"Required basecamp curb {req_curb:.1f}m exceeds 115% of allocated {alloc:.1f}m without overflow lot."
        )
    elif util_pct > max_curb_pct and not overflow:
        advisory = True
        issues.append(
            f"Basecamp curb utilization {util_pct:.1f}% exceeds Mode {eff_mode} ceiling ({max_curb_pct:.1f}%)."
        )

    return {
        "valid": True,
        "required_curb_m": round(req_curb, 2),
        "curb_utilization_pct": round(util_pct, 2),
        "overflow_lot_secured": overflow,
        "hard_hold": hard_hold,
        "hold_code": "BASECAMP_ACCESS_BLOCKED_HOLD" if hard_hold else None,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


def compute_unit_move_and_energy_metrics(
    distance_km: Any,
    avg_convoy_speed_kmh: Any,
    staging_buffer_min: Any,
    curfew_window_min: Any,
    hard_curfew_locked: Any = True,
    propulsion: Any = "hvo_renewable_diesel",
    fuel_liters_consumed: Any = 0.0,
    ev_energy_kwh: Any = 0.0,
    grid_carbon_intensity_kg_per_kwh: Any = 0.22,
    hybrid_ev_share_pct: Any = 50.0,
    tank_or_battery_range_km: Any = 250.0,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Computes unit-move transit+staging time, fuel/EV range reserve, and fleet CO2e emissions.

    CO2e factors:
    - tier4_diesel: fuel_liters_consumed * 2.68 kg/L
    - hvo_renewable_diesel: fuel_liters_consumed * 0.54 kg/L
    - battery_electric_ev: ev_energy_kwh * grid_carbon_intensity_kg_per_kwh
    - hybrid_diesel_ev: (1 - ev_share) * (fuel_liters * 2.68) + ev_share * (ev_kwh * grid_intensity)

    Non-healable UNIT_MOVE_CURFEW_HOLD triggers if:
    (unit_move_total_min > curfew_window_min and hard_curfew_locked == True) OR range_reserve_pct < 10.0.
    """
    eff_mode = normalize_storytelling_mode(storytelling_mode)
    min_reserve = MODE_B_MIN_RANGE_RESERVE_PCT if eff_mode == "B" else MODE_A_MIN_RANGE_RESERVE_PCT

    dist, ok_d = _safe_finite_float(distance_km)
    spd, ok_s = _safe_finite_float(avg_convoy_speed_kmh)
    buf, ok_b = _safe_finite_float(staging_buffer_min)
    curf, ok_c = _safe_finite_float(curfew_window_min)
    fuel, ok_f = _safe_finite_float(fuel_liters_consumed)
    kwh, ok_k = _safe_finite_float(ev_energy_kwh)
    grid, ok_g = _safe_finite_float(grid_carbon_intensity_kg_per_kwh)
    h_share, ok_hs = _safe_finite_float(hybrid_ev_share_pct)
    rng, ok_rng = _safe_finite_float(tank_or_battery_range_km)
    prop_enum, ok_prop = _parse_propulsion(propulsion)
    curfew_locked = _parse_strict_bool(hard_curfew_locked, default=True, default_on_invalid=True)

    if (
        not (ok_d and ok_s and ok_b and ok_c and ok_f and ok_k and ok_g and ok_hs and ok_rng and ok_prop)
        or prop_enum is None
        or dist < 0.0
        or spd <= 0.0
        or buf < 0.0
        or curf <= 0.0
        or fuel < 0.0
        or kwh < 0.0
        or grid < 0.0
        or h_share < 0.0
        or h_share > 100.0
        or rng <= 0.0
    ):
        return {
            "valid": False,
            "unit_move_total_min": 9999.0,
            "range_reserve_pct": 0.0,
            "fleet_co2e_kg": 9999.0,
            "hard_hold": True,
            "hold_code": "UNIT_MOVE_CURFEW_HOLD",
            "advisory": False,
            "compliant": False,
            "issues": ["Invalid or out-of-range unit-move / energy parameters; fail-closed UNIT_MOVE_CURFEW_HOLD."],
        }

    travel_min = (dist / spd) * 60.0
    total_min = travel_min + buf
    reserve_pct = max(0.0, 100.0 * (1.0 - (dist / rng)))

    if prop_enum == FleetPropulsionEnum.TIER4_DIESEL:
        co2e = fuel * CO2E_TIER4_DIESEL_KG_PER_L
    elif prop_enum == FleetPropulsionEnum.HVO_RENEWABLE_DIESEL:
        co2e = fuel * CO2E_HVO_RENEWABLE_KG_PER_L
    elif prop_enum == FleetPropulsionEnum.BATTERY_ELECTRIC_EV:
        co2e = kwh * grid
    else:
        ev_w = h_share / 100.0
        co2e = ((1.0 - ev_w) * (fuel * CO2E_TIER4_DIESEL_KG_PER_L)) + (ev_w * (kwh * grid))

    issues: List[str] = []
    hard_hold = False
    advisory = False

    if total_min > curf and curfew_locked:
        hard_hold = True
        issues.append(
            f"Unit move duration {total_min:.1f} min exceeds hard-locked curfew window ({curf:.1f} min)."
        )
    elif total_min > curf:
        advisory = True
        issues.append(
            f"Unit move duration {total_min:.1f} min exceeds soft curfew window ({curf:.1f} min)."
        )

    if reserve_pct < HARD_MIN_RANGE_RESERVE_PCT:
        hard_hold = True
        issues.append(
            f"Fleet fuel/EV range reserve {reserve_pct:.1f}% is below hard minimum ({HARD_MIN_RANGE_RESERVE_PCT:.1f}%)."
        )
    elif reserve_pct < min_reserve:
        advisory = True
        issues.append(
            f"Fleet range reserve {reserve_pct:.1f}% is below Mode {eff_mode} reserve floor ({min_reserve:.1f}%)."
        )

    return {
        "valid": True,
        "travel_min": round(travel_min, 2),
        "unit_move_total_min": round(total_min, 2),
        "range_reserve_pct": round(reserve_pct, 2),
        "fleet_co2e_kg": round(co2e, 2),
        "hard_curfew_locked": curfew_locked,
        "hard_hold": hard_hold,
        "hold_code": "UNIT_MOVE_CURFEW_HOLD" if hard_hold else None,
        "advisory": advisory,
        "compliant": (not hard_hold) and (not advisory),
        "issues": issues,
    }


# ---------------------------------------------------------------------------
# Prompt Token Formatter
# ---------------------------------------------------------------------------
def format_transportation_fleet_prompt_block(
    spec_or_manifest: Union[SceneTransportationFleetSpec, MasterTransportationFleetManifest, None],
) -> str:
    """Formats deterministic prompt block [TRANSPORT_FLEET: ...] for a scene spec or master manifest."""
    if spec_or_manifest is None:
        return "[TRANSPORT_FLEET: unconfigured]"
    if isinstance(spec_or_manifest, MasterTransportationFleetManifest):
        m = spec_or_manifest
        st_val = m.clearance_status.value if hasattr(m.clearance_status, "value") else str(m.clearance_status)
        return (
            f"[TRANSPORT_FLEET: Vehicles={int(m.total_vehicles)} | "
            f"MaxGVWR={float(m.max_gvwr_utilization_pct):.1f}% | "
            f"HOS={float(m.max_driver_on_duty_hours):.1f}h/{float(m.min_driver_rest_hours):.1f}hRest | "
            f"Curb={float(m.max_curb_utilization_pct):.1f}% | "
            f"Move={float(m.max_unit_move_min):.1f}min | "
            f"CO2e={float(m.total_fleet_co2e_kg):.1f}kg | "
            f"Status={st_val.upper()}]"
        )
    s = spec_or_manifest
    st_val = s.clearance_status.value if hasattr(s.clearance_status, "value") else str(s.clearance_status)
    return (
        f"[TRANSPORT_FLEET: Vehicles={len(s.vehicles)} | "
        f"MaxGVWR={float(s.max_gvwr_utilization_pct):.1f}% | "
        f"HOS={float(s.driver_hos.driving_hours_today):.1f}hDrv/{float(s.driver_hos.off_duty_rest_hours):.1f}hRest | "
        f"SweptMargin={float(s.basecamp.horizontal_clearance_margin_m):.2f}m | "
        f"Move={float(s.unit_move.unit_move_total_min):.1f}min | "
        f"CO2e={float(s.unit_move.fleet_co2e_kg):.1f}kg | "
        f"Status={st_val.upper()}]"
    )


build_transportation_fleet_prompt_token = format_transportation_fleet_prompt_block
render_transportation_fleet_prompt_token = format_transportation_fleet_prompt_block


# ---------------------------------------------------------------------------
# Calibrated Commercial Domain Fleet Profiles
# ---------------------------------------------------------------------------
def _make_vehicle_templates(domain: str) -> List[Dict[str, Any]]:
    base_coords: Dict[str, Tuple[float, float]] = {
        "automotive_robotics": (-118.2437, 34.0522),
        "culinary_asmr": (-73.9857, 40.7484),
        "luxury_fashion": (2.3522, 48.8566),
        "kinetic_action": (-118.3287, 34.0928),
        "tech_hardware": (-122.0841, 37.4220),
        "architectural_sanctuary": (-111.7610, 34.8697),
    }
    lon, lat = base_coords.get(domain, (-118.3287, 34.0928))
    if domain in ("automotive_robotics", "kinetic_action"):
        return [
            {
                "vehicle_id": "TRK-GRIP-01",
                "vehicle_class": FleetVehicleClassEnum.GRIP_10TON,
                "propulsion": FleetPropulsionEnum.HVO_RENEWABLE_DIESEL,
                "gvwr_kg": 15000.0,
                "curb_weight_kg": 7400.0,
                "payload_kg": 4300.0,
                "axle_count": 3,
                "outer_axle_spacing_ft": 24.0,
                "is_tandem_axle": True,
                "max_axle_load_kg": 7800.0,
                "length_m": 10.2,
                "width_m": 2.55,
                "height_m": 3.85,
                "wheelbase_m": 6.2,
                "front_overhang_m": 1.4,
                "min_turning_radius_m": 9.5,
                "stall_lon": lon,
                "stall_lat": lat,
            },
            {
                "vehicle_id": "TRK-ELEC-02",
                "vehicle_class": FleetVehicleClassEnum.ELECTRIC_10TON,
                "propulsion": FleetPropulsionEnum.HYBRID_DIESEL_EV,
                "gvwr_kg": 15000.0,
                "curb_weight_kg": 7600.0,
                "payload_kg": 4100.0,
                "axle_count": 3,
                "outer_axle_spacing_ft": 24.0,
                "is_tandem_axle": True,
                "max_axle_load_kg": 7900.0,
                "length_m": 10.0,
                "width_m": 2.55,
                "height_m": 3.85,
                "wheelbase_m": 6.1,
                "front_overhang_m": 1.4,
                "min_turning_radius_m": 9.4,
                "stall_lon": lon + 0.0002,
                "stall_lat": lat,
            },
            {
                "vehicle_id": "TRK-CAM-03",
                "vehicle_class": FleetVehicleClassEnum.CAMERA_CUBE,
                "propulsion": FleetPropulsionEnum.BATTERY_ELECTRIC_EV,
                "gvwr_kg": 8800.0,
                "curb_weight_kg": 4600.0,
                "payload_kg": 2200.0,
                "axle_count": 2,
                "outer_axle_spacing_ft": 16.0,
                "is_tandem_axle": False,
                "max_axle_load_kg": 4100.0,
                "length_m": 7.2,
                "width_m": 2.35,
                "height_m": 3.35,
                "wheelbase_m": 4.4,
                "front_overhang_m": 1.1,
                "min_turning_radius_m": 7.8,
                "stall_lon": lon + 0.0004,
                "stall_lat": lat,
            },
            {
                "vehicle_id": "TRK-BESS-04",
                "vehicle_class": FleetVehicleClassEnum.MOBILE_BESS_EV,
                "propulsion": FleetPropulsionEnum.BATTERY_ELECTRIC_EV,
                "gvwr_kg": 12000.0,
                "curb_weight_kg": 6400.0,
                "payload_kg": 3100.0,
                "axle_count": 2,
                "outer_axle_spacing_ft": 18.0,
                "is_tandem_axle": False,
                "max_axle_load_kg": 5600.0,
                "length_m": 8.0,
                "width_m": 2.45,
                "height_m": 3.55,
                "wheelbase_m": 5.0,
                "front_overhang_m": 1.2,
                "min_turning_radius_m": 8.4,
                "stall_lon": lon + 0.0006,
                "stall_lat": lat,
            },
        ]
    return [
        {
            "vehicle_id": "TRK-CAM-01",
            "vehicle_class": FleetVehicleClassEnum.CAMERA_CUBE,
            "propulsion": FleetPropulsionEnum.BATTERY_ELECTRIC_EV,
            "gvwr_kg": 8800.0,
            "curb_weight_kg": 4500.0,
            "payload_kg": 2100.0,
            "axle_count": 2,
            "outer_axle_spacing_ft": 16.0,
            "is_tandem_axle": False,
            "max_axle_load_kg": 4000.0,
            "length_m": 7.2,
            "width_m": 2.35,
            "height_m": 3.35,
            "wheelbase_m": 4.4,
            "front_overhang_m": 1.1,
            "min_turning_radius_m": 7.8,
            "stall_lon": lon,
            "stall_lat": lat,
        },
        {
            "vehicle_id": "TRK-GRIP-02",
            "vehicle_class": FleetVehicleClassEnum.GRIP_10TON,
            "propulsion": FleetPropulsionEnum.HVO_RENEWABLE_DIESEL,
            "gvwr_kg": 15000.0,
            "curb_weight_kg": 7300.0,
            "payload_kg": 3900.0,
            "axle_count": 3,
            "outer_axle_spacing_ft": 24.0,
            "is_tandem_axle": True,
            "max_axle_load_kg": 7400.0,
            "length_m": 9.8,
            "width_m": 2.50,
            "height_m": 3.75,
            "wheelbase_m": 6.0,
            "front_overhang_m": 1.35,
            "min_turning_radius_m": 9.2,
            "stall_lon": lon + 0.0002,
            "stall_lat": lat,
        },
        {
            "vehicle_id": "TRK-TALENT-03",
            "vehicle_class": FleetVehicleClassEnum.STAR_WAGON_TALENT,
            "propulsion": FleetPropulsionEnum.HYBRID_DIESEL_EV,
            "gvwr_kg": 11800.0,
            "curb_weight_kg": 6600.0,
            "payload_kg": 2100.0,
            "axle_count": 2,
            "outer_axle_spacing_ft": 18.0,
            "is_tandem_axle": False,
            "max_axle_load_kg": 5200.0,
            "length_m": 8.6,
            "width_m": 2.48,
            "height_m": 3.60,
            "wheelbase_m": 5.3,
            "front_overhang_m": 1.25,
            "min_turning_radius_m": 8.6,
            "stall_lon": lon + 0.0004,
            "stall_lat": lat,
        },
        {
            "vehicle_id": "TRK-VAN-04",
            "vehicle_class": FleetVehicleClassEnum.CARGO_SPRINTER,
            "propulsion": FleetPropulsionEnum.BATTERY_ELECTRIC_EV,
            "gvwr_kg": 4990.0,
            "curb_weight_kg": 2650.0,
            "payload_kg": 1100.0,
            "axle_count": 2,
            "outer_axle_spacing_ft": 14.0,
            "is_tandem_axle": False,
            "max_axle_load_kg": 2300.0,
            "length_m": 6.9,
            "width_m": 2.02,
            "height_m": 2.85,
            "wheelbase_m": 4.3,
            "front_overhang_m": 0.95,
            "min_turning_radius_m": 7.1,
            "stall_lon": lon + 0.0006,
            "stall_lat": lat,
        },
    ]


_DEFAULT_DOMAIN_FLEET_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "basecamp_name": "Proving Grounds Paddock Basecamp",
        "center_lon": -118.2437,
        "center_lat": 34.0522,
        "dest_lon": -118.1810,
        "dest_lat": 34.0785,
        "corridor_width_m": 10.5,
        "overhead_clearance_m": 4.8,
        "allocated_curb_m": 95.0,
        "driving_hours_today": 6.5,
        "on_duty_hours_today": 10.0,
        "off_duty_rest_hours": 11.5,
        "rolling_7day_hours": 46.0,
        "distance_km": 22.0,
        "avg_convoy_speed_kmh": 48.0,
        "staging_buffer_min": 20.0,
        "curfew_window_min": 95.0,
        "hard_curfew_locked": True,
        "propulsion": FleetPropulsionEnum.HVO_RENEWABLE_DIESEL,
        "fuel_liters_consumed": 18.0,
        "ev_energy_kwh": 54.0,
        "grid_carbon_intensity_kg_per_kwh": 0.22,
        "hybrid_ev_share_pct": 50.0,
        "tank_or_battery_range_km": 280.0,
    },
    "culinary_asmr": {
        "basecamp_name": "Midtown Stage Loading Dock Basecamp",
        "center_lon": -73.9857,
        "center_lat": 40.7484,
        "dest_lon": -73.9620,
        "dest_lat": 40.7615,
        "corridor_width_m": 8.8,
        "overhead_clearance_m": 4.5,
        "allocated_curb_m": 78.0,
        "driving_hours_today": 5.0,
        "on_duty_hours_today": 9.0,
        "off_duty_rest_hours": 12.0,
        "rolling_7day_hours": 38.0,
        "distance_km": 11.0,
        "avg_convoy_speed_kmh": 34.0,
        "staging_buffer_min": 18.0,
        "curfew_window_min": 80.0,
        "hard_curfew_locked": True,
        "propulsion": FleetPropulsionEnum.BATTERY_ELECTRIC_EV,
        "fuel_liters_consumed": 6.0,
        "ev_energy_kwh": 32.0,
        "grid_carbon_intensity_kg_per_kwh": 0.24,
        "hybrid_ev_share_pct": 60.0,
        "tank_or_battery_range_km": 240.0,
    },
    "luxury_fashion": {
        "basecamp_name": "Atelier Courtyard Production Basecamp",
        "center_lon": 2.3522,
        "center_lat": 48.8566,
        "dest_lon": 2.3125,
        "dest_lat": 48.8698,
        "corridor_width_m": 8.6,
        "overhead_clearance_m": 4.55,
        "allocated_curb_m": 80.0,
        "driving_hours_today": 5.5,
        "on_duty_hours_today": 9.5,
        "off_duty_rest_hours": 11.5,
        "rolling_7day_hours": 40.0,
        "distance_km": 12.0,
        "avg_convoy_speed_kmh": 36.0,
        "staging_buffer_min": 20.0,
        "curfew_window_min": 85.0,
        "hard_curfew_locked": True,
        "propulsion": FleetPropulsionEnum.BATTERY_ELECTRIC_EV,
        "fuel_liters_consumed": 5.0,
        "ev_energy_kwh": 36.0,
        "grid_carbon_intensity_kg_per_kwh": 0.08,
        "hybrid_ev_share_pct": 70.0,
        "tank_or_battery_range_km": 250.0,
    },
    "kinetic_action": {
        "basecamp_name": "Backlot Stunt Staging Basecamp",
        "center_lon": -118.3287,
        "center_lat": 34.0928,
        "dest_lon": -118.2750,
        "dest_lat": 34.1220,
        "corridor_width_m": 10.2,
        "overhead_clearance_m": 4.75,
        "allocated_curb_m": 96.0,
        "driving_hours_today": 6.8,
        "on_duty_hours_today": 10.2,
        "off_duty_rest_hours": 11.5,
        "rolling_7day_hours": 48.0,
        "distance_km": 19.0,
        "avg_convoy_speed_kmh": 44.0,
        "staging_buffer_min": 20.0,
        "curfew_window_min": 90.0,
        "hard_curfew_locked": True,
        "propulsion": FleetPropulsionEnum.HVO_RENEWABLE_DIESEL,
        "fuel_liters_consumed": 16.0,
        "ev_energy_kwh": 48.0,
        "grid_carbon_intensity_kg_per_kwh": 0.22,
        "hybrid_ev_share_pct": 50.0,
        "tank_or_battery_range_km": 270.0,
    },
    "tech_hardware": {
        "basecamp_name": "Campus Innovation Stage Basecamp",
        "center_lon": -122.0841,
        "center_lat": 37.4220,
        "dest_lon": -122.0322,
        "dest_lat": 37.3861,
        "corridor_width_m": 9.5,
        "overhead_clearance_m": 4.7,
        "allocated_curb_m": 85.0,
        "driving_hours_today": 5.5,
        "on_duty_hours_today": 9.2,
        "off_duty_rest_hours": 12.0,
        "rolling_7day_hours": 39.0,
        "distance_km": 14.0,
        "avg_convoy_speed_kmh": 42.0,
        "staging_buffer_min": 18.0,
        "curfew_window_min": 85.0,
        "hard_curfew_locked": True,
        "propulsion": FleetPropulsionEnum.BATTERY_ELECTRIC_EV,
        "fuel_liters_consumed": 4.0,
        "ev_energy_kwh": 40.0,
        "grid_carbon_intensity_kg_per_kwh": 0.18,
        "hybrid_ev_share_pct": 75.0,
        "tank_or_battery_range_km": 280.0,
    },
    "architectural_sanctuary": {
        "basecamp_name": "Canyon Pavilion Basecamp Lot",
        "center_lon": -111.7610,
        "center_lat": 34.8697,
        "dest_lon": -111.7120,
        "dest_lat": 34.9012,
        "corridor_width_m": 9.2,
        "overhead_clearance_m": 4.65,
        "allocated_curb_m": 82.0,
        "driving_hours_today": 6.0,
        "on_duty_hours_today": 9.8,
        "off_duty_rest_hours": 11.5,
        "rolling_7day_hours": 42.0,
        "distance_km": 18.0,
        "avg_convoy_speed_kmh": 45.0,
        "staging_buffer_min": 18.0,
        "curfew_window_min": 90.0,
        "hard_curfew_locked": True,
        "propulsion": FleetPropulsionEnum.HVO_RENEWABLE_DIESEL,
        "fuel_liters_consumed": 12.0,
        "ev_energy_kwh": 38.0,
        "grid_carbon_intensity_kg_per_kwh": 0.25,
        "hybrid_ev_share_pct": 55.0,
        "tank_or_battery_range_km": 265.0,
    },
}


def get_domain_transportation_fleet_profile(domain_or_bible: Any = "tech_hardware") -> Dict[str, Any]:
    """Returns calibrated transportation fleet profile for a commercial domain archetype."""
    dom = _resolve_domain_str(domain_or_bible)
    prof = dict(_DEFAULT_DOMAIN_FLEET_PROFILES.get(dom, _DEFAULT_DOMAIN_FLEET_PROFILES["tech_hardware"]))
    prof["vehicles"] = _make_vehicle_templates(dom)
    return prof


# ---------------------------------------------------------------------------
# Fail-Closed Scene Evaluation, Manifest Validation & Safe Self-Healing
# ---------------------------------------------------------------------------
def evaluate_scene_transportation_fleet(
    scene_spec: SceneTransportationFleetSpec,
    storytelling_mode: Any = "A",
) -> Dict[str, Any]:
    """Evaluates a SceneTransportationFleetSpec from raw physics (never trusts cached derived fields)."""
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(scene_spec, "storytelling_mode", "A")
    )
    issues: List[str] = []
    non_healable_holds: List[str] = []
    remediation_notes: List[str] = []

    vehicles = list(scene_spec.vehicles or [])
    max_gvwr_util = 0.0
    max_axle = 0.0
    min_bridge_margin = 999999.0

    # 1. Vehicle Axle & DOT Bridge Weight
    if not vehicles:
        non_healable_holds.append("DOT_BRIDGE_OVERWEIGHT_HOLD")
        issues.append(
            f"Scene S{scene_spec.scene_number:02d} has an empty transportation vehicles list; "
            "fail-closed DOT_BRIDGE_OVERWEIGHT_HOLD."
        )
        max_gvwr_util = 999.0
        max_axle = 999999.0
        min_bridge_margin = -999999.0
    else:
        for v in vehicles:
            _, ok_vc = _parse_vehicle_class(v.vehicle_class)
            _, ok_vp = _parse_propulsion(v.propulsion)
            if not ok_vc:
                issues.append(f"Scene S{scene_spec.scene_number:02d} vehicle {v.vehicle_id} has unrecognized class ({v.vehicle_class}).")
            if not ok_vp:
                issues.append(f"Scene S{scene_spec.scene_number:02d} vehicle {v.vehicle_id} has unrecognized propulsion ({v.propulsion}).")

            v_rep = compute_vehicle_axle_metrics(
                gvwr_kg=v.gvwr_kg,
                curb_weight_kg=v.curb_weight_kg,
                payload_kg=v.payload_kg,
                axle_count=v.axle_count,
                outer_axle_spacing_ft=v.outer_axle_spacing_ft,
                is_tandem_axle=v.is_tandem_axle,
                max_axle_load_kg=v.max_axle_load_kg,
                oversize_permit_approved=v.oversize_permit_approved,
                storytelling_mode=eff_mode,
            )
            v.gross_weight_kg = v_rep["gross_weight_kg"]
            v.bridge_limit_kg = v_rep["bridge_limit_kg"]
            v.gvwr_utilization_pct = v_rep["gvwr_utilization_pct"]
            v.max_axle_load_kg = v_rep["max_axle_load_kg"]

            max_gvwr_util = max(max_gvwr_util, v_rep["gvwr_utilization_pct"])
            max_axle = max(max_axle, v_rep["max_axle_load_kg"])
            min_bridge_margin = min(min_bridge_margin, v_rep["bridge_margin_kg"])

            if v_rep["hard_hold"]:
                non_healable_holds.append("DOT_BRIDGE_OVERWEIGHT_HOLD")
            for msg in v_rep["issues"]:
                issues.append(f"Scene S{scene_spec.scene_number:02d} [{v.vehicle_id}] {msg}")
            if v_rep["advisory"] and not v_rep["hard_hold"]:
                remediation_notes.append(
                    f"Redistribute payload on {v.vehicle_id} to bring GVWR utilization within Mode {eff_mode} ceiling."
                )

    scene_spec.max_gvwr_utilization_pct = round(max_gvwr_util, 2)
    scene_spec.max_axle_load_kg = round(max_axle, 2)
    scene_spec.min_bridge_margin_kg = round(0.0 if min_bridge_margin == 999999.0 else min_bridge_margin, 2)

    # 2. FMCSA Driver HOS
    hos = scene_spec.driver_hos
    hos_rep = evaluate_fmcsa_hos_compliance(
        driving_hours_today=hos.driving_hours_today,
        on_duty_hours_today=hos.on_duty_hours_today,
        off_duty_rest_hours=hos.off_duty_rest_hours,
        rolling_7day_hours=hos.rolling_7day_hours,
        storytelling_mode=eff_mode,
        relief_driver_assigned=hos.relief_driver_assigned,
    )
    hos.hos_compliant = bool(hos_rep["compliant"])
    if hos_rep["hard_hold"]:
        non_healable_holds.append("FMCSA_HOS_VIOLATION_HOLD")
    for msg in hos_rep["issues"]:
        issues.append(f"Scene S{scene_spec.scene_number:02d} [{hos.driver_id}] {msg}")
    if hos_rep["advisory"] and not hos_rep["hard_hold"]:
        remediation_notes.append(
            f"Dispatch relief CDL driver for {hos.driver_id} to maintain Mode {eff_mode} HOS buffer."
        )

    # 3. Basecamp Ackermann Swept Path & Curb Footprint
    bc = scene_spec.basecamp
    # Evaluate design vehicle AND worst-case vehicle in scene.vehicles so neither can hide a collision
    swept_candidates: List[Dict[str, Any]] = [
        compute_swept_path_clearance_m(
            min_turning_radius_m=bc.design_vehicle_min_turning_radius_m,
            vehicle_width_m=bc.design_vehicle_width_m,
            wheelbase_m=bc.design_vehicle_wheelbase_m,
            front_overhang_m=bc.design_vehicle_front_overhang_m,
            corridor_width_m=bc.corridor_width_m,
            overhead_clearance_m=bc.overhead_clearance_m,
            vehicle_height_m=bc.design_vehicle_height_m,
            storytelling_mode=eff_mode,
        )
    ]
    for v in vehicles:
        swept_candidates.append(
            compute_swept_path_clearance_m(
                min_turning_radius_m=v.min_turning_radius_m,
                vehicle_width_m=v.width_m,
                wheelbase_m=v.wheelbase_m,
                front_overhang_m=v.front_overhang_m,
                corridor_width_m=bc.corridor_width_m,
                overhead_clearance_m=bc.overhead_clearance_m,
                vehicle_height_m=v.height_m,
                storytelling_mode=eff_mode,
            )
        )
    worst_swept = min(
        swept_candidates,
        key=lambda r: (0 if r["hard_hold"] else 1, min(r["horizontal_clearance_margin_m"], r["vertical_clearance_margin_m"])),
    )
    bc.outer_swept_radius_m = worst_swept["outer_swept_radius_m"]
    bc.inner_swept_radius_m = worst_swept["inner_swept_radius_m"]
    bc.swept_path_width_m = worst_swept["swept_path_width_m"]
    bc.horizontal_clearance_margin_m = min(r["horizontal_clearance_margin_m"] for r in swept_candidates)
    bc.vertical_clearance_margin_m = min(r["vertical_clearance_margin_m"] for r in swept_candidates)

    if any(r["hard_hold"] for r in swept_candidates):
        non_healable_holds.append("BASECAMP_ACCESS_BLOCKED_HOLD")
    seen_swept_msgs: set[str] = set()
    for r in swept_candidates:
        for msg in r["issues"]:
            if msg not in seen_swept_msgs:
                seen_swept_msgs.add(msg)
                issues.append(f"Scene S{scene_spec.scene_number:02d} {msg}")
        if r["advisory"] and not r["hard_hold"]:
            note = "Assign traffic spotters and verify swept-path turning cones at basecamp entry."
            if note not in remediation_notes:
                remediation_notes.append(note)

    curb_rep = compute_basecamp_curb_footprint_m(
        vehicle_lengths_m=[v.length_m for v in vehicles],
        allocated_curb_m=bc.allocated_curb_m,
        overflow_lot_secured=bc.overflow_lot_secured,
        storytelling_mode=eff_mode,
    )
    bc.required_curb_m = curb_rep["required_curb_m"]
    bc.curb_utilization_pct = curb_rep["curb_utilization_pct"]
    if curb_rep["hard_hold"]:
        non_healable_holds.append("BASECAMP_ACCESS_BLOCKED_HOLD")
    for msg in curb_rep["issues"]:
        issues.append(f"Scene S{scene_spec.scene_number:02d} {msg}")
    if curb_rep["advisory"] and not curb_rep["hard_hold"]:
        remediation_notes.append("Secure nearby overflow lot or expand municipal curb posting permit.")

    # 4. Unit Move Curfew, Range Reserve & Carbon
    um = scene_spec.unit_move
    um_rep = compute_unit_move_and_energy_metrics(
        distance_km=um.distance_km,
        avg_convoy_speed_kmh=um.avg_convoy_speed_kmh,
        staging_buffer_min=um.staging_buffer_min,
        curfew_window_min=um.curfew_window_min,
        hard_curfew_locked=um.hard_curfew_locked,
        propulsion=um.propulsion,
        fuel_liters_consumed=um.fuel_liters_consumed,
        ev_energy_kwh=um.ev_energy_kwh,
        grid_carbon_intensity_kg_per_kwh=um.grid_carbon_intensity_kg_per_kwh,
        hybrid_ev_share_pct=um.hybrid_ev_share_pct,
        tank_or_battery_range_km=um.tank_or_battery_range_km,
        storytelling_mode=eff_mode,
    )
    um.unit_move_total_min = um_rep["unit_move_total_min"]
    um.range_reserve_pct = um_rep["range_reserve_pct"]
    um.fleet_co2e_kg = um_rep["fleet_co2e_kg"]

    if um_rep["hard_hold"]:
        non_healable_holds.append("UNIT_MOVE_CURFEW_HOLD")
    for msg in um_rep["issues"]:
        issues.append(f"Scene S{scene_spec.scene_number:02d} {msg}")
    if um_rep["advisory"] and not um_rep["hard_hold"]:
        remediation_notes.append("Stage mobile HVO/EV recharge support and optimize unit-move dispatch buffer.")

    # Priority-ordered non-healable holds
    dedup_holds = [h for h in HOLD_PRIORITY_ORDER if h in non_healable_holds]

    if "DOT_BRIDGE_OVERWEIGHT_HOLD" in dedup_holds:
        clearance = TransportClearanceEnum.DOT_BRIDGE_OVERWEIGHT_HOLD
    elif "FMCSA_HOS_VIOLATION_HOLD" in dedup_holds:
        clearance = TransportClearanceEnum.FMCSA_HOS_VIOLATION_HOLD
    elif "BASECAMP_ACCESS_BLOCKED_HOLD" in dedup_holds:
        clearance = TransportClearanceEnum.BASECAMP_ACCESS_BLOCKED_HOLD
    elif "UNIT_MOVE_CURFEW_HOLD" in dedup_holds:
        clearance = TransportClearanceEnum.UNIT_MOVE_CURFEW_HOLD
    elif issues:
        clearance = TransportClearanceEnum.ADVISORY_HOLD
    else:
        clearance = TransportClearanceEnum.CLEARED

    compliant = (clearance == TransportClearanceEnum.CLEARED) and (len(issues) == 0) and (len(dedup_holds) == 0)

    scene_spec.storytelling_mode = eff_mode
    scene_spec.clearance_status = clearance
    scene_spec.non_healable_holds = list(dedup_holds)
    scene_spec.remediation_notes = list(remediation_notes)
    scene_spec.prompt_token = format_transportation_fleet_prompt_block(scene_spec)

    clean_prop_count = sum(
        1
        for v in vehicles
        if v.propulsion in (FleetPropulsionEnum.BATTERY_ELECTRIC_EV, FleetPropulsionEnum.HVO_RENEWABLE_DIESEL)
    )

    return {
        "scene_number": scene_spec.scene_number,
        "scene_title": scene_spec.scene_title,
        "storytelling_mode": eff_mode,
        "compliant": compliant,
        "cleared": compliant,
        "clearance_status": clearance,
        "issues": list(issues),
        "non_healable_holds": list(dedup_holds),
        "remediation_notes": list(remediation_notes),
        "vehicle_count": len(vehicles),
        "clean_propulsion_count": clean_prop_count,
        "max_gvwr_utilization_pct": scene_spec.max_gvwr_utilization_pct,
        "max_axle_load_kg": scene_spec.max_axle_load_kg,
        "min_bridge_margin_kg": scene_spec.min_bridge_margin_kg,
        "on_duty_hours_today": float(hos.on_duty_hours_today),
        "off_duty_rest_hours": float(hos.off_duty_rest_hours),
        "horizontal_clearance_margin_m": bc.horizontal_clearance_margin_m,
        "vertical_clearance_margin_m": bc.vertical_clearance_margin_m,
        "curb_utilization_pct": bc.curb_utilization_pct,
        "unit_move_total_min": um.unit_move_total_min,
        "range_reserve_pct": um.range_reserve_pct,
        "fleet_co2e_kg": um.fleet_co2e_kg,
        "prompt_token": scene_spec.prompt_token,
    }


def evaluate_transportation_fleet_compliance(
    manifest: MasterTransportationFleetManifest,
    storytelling_mode: Optional[Any] = None,
) -> Dict[str, Any]:
    """Recomputes every scene from raw DOT/FMCSA/Ackermann/carbon physics and returns audit dict."""
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(manifest, "storytelling_mode", "A")
    )

    if not manifest.scenes:
        manifest.storytelling_mode = eff_mode
        manifest.cleared = False
        manifest.clearance_status = TransportClearanceEnum.ADVISORY_HOLD
        manifest.non_healable_holds = []
        manifest.violations = [
            "Empty transportation fleet scenes list: cannot clear manifest without evaluated scenes."
        ]
        manifest.summary = "Transportation Fleet manifest FAIL-CLOSED (0 scenes evaluated)."
        return {
            "compliant": False,
            "cleared": False,
            "storytelling_mode": eff_mode,
            "clearance_status": TransportClearanceEnum.ADVISORY_HOLD,
            "issues": list(manifest.violations),
            "non_healable_holds": [],
            "scene_reports": [],
        }

    scene_reports: List[Dict[str, Any]] = []
    all_issues: List[str] = []
    agg_holds: List[str] = []
    statuses: set[TransportClearanceEnum] = set()

    for sc in manifest.scenes:
        rep = evaluate_scene_transportation_fleet(sc, storytelling_mode=eff_mode)
        scene_reports.append(rep)
        all_issues.extend(rep["issues"])
        for h in rep["non_healable_holds"]:
            if h not in agg_holds:
                agg_holds.append(h)
        statuses.add(rep["clearance_status"])

    ordered_holds = [h for h in HOLD_PRIORITY_ORDER if h in agg_holds]

    if TransportClearanceEnum.DOT_BRIDGE_OVERWEIGHT_HOLD in statuses:
        overall_status = TransportClearanceEnum.DOT_BRIDGE_OVERWEIGHT_HOLD
    elif TransportClearanceEnum.FMCSA_HOS_VIOLATION_HOLD in statuses:
        overall_status = TransportClearanceEnum.FMCSA_HOS_VIOLATION_HOLD
    elif TransportClearanceEnum.BASECAMP_ACCESS_BLOCKED_HOLD in statuses:
        overall_status = TransportClearanceEnum.BASECAMP_ACCESS_BLOCKED_HOLD
    elif TransportClearanceEnum.UNIT_MOVE_CURFEW_HOLD in statuses:
        overall_status = TransportClearanceEnum.UNIT_MOVE_CURFEW_HOLD
    elif all_issues:
        overall_status = TransportClearanceEnum.ADVISORY_HOLD
    else:
        overall_status = TransportClearanceEnum.CLEARED

    total_v = sum(r["vehicle_count"] for r in scene_reports)
    clean_v = sum(r["clean_propulsion_count"] for r in scene_reports)
    max_gvwr = max((r["max_gvwr_utilization_pct"] for r in scene_reports), default=0.0)
    max_duty = max((r["on_duty_hours_today"] for r in scene_reports), default=0.0)
    min_rest = min((r["off_duty_rest_hours"] for r in scene_reports), default=12.0)
    min_horiz = min((r["horizontal_clearance_margin_m"] for r in scene_reports), default=0.0)
    min_vert = min((r["vertical_clearance_margin_m"] for r in scene_reports), default=0.0)
    max_curb = max((r["curb_utilization_pct"] for r in scene_reports), default=0.0)
    max_move = max((r["unit_move_total_min"] for r in scene_reports), default=0.0)
    min_res = min((r["range_reserve_pct"] for r in scene_reports), default=0.0)
    total_co2 = sum(r["fleet_co2e_kg"] for r in scene_reports)
    ev_hvo_pct = (100.0 * clean_v / float(total_v)) if total_v > 0 else 0.0

    cleared = (overall_status == TransportClearanceEnum.CLEARED) and (len(all_issues) == 0) and (len(ordered_holds) == 0)

    manifest.storytelling_mode = eff_mode
    manifest.total_vehicles = total_v
    manifest.max_gvwr_utilization_pct = round(max_gvwr, 2)
    manifest.max_driver_on_duty_hours = round(max_duty, 2)
    manifest.min_driver_rest_hours = round(min_rest, 2)
    manifest.min_horizontal_clearance_m = round(min_horiz, 3)
    manifest.min_vertical_clearance_m = round(min_vert, 3)
    manifest.max_curb_utilization_pct = round(max_curb, 2)
    manifest.max_unit_move_min = round(max_move, 2)
    manifest.min_range_reserve_pct = round(min_res, 2)
    manifest.total_fleet_co2e_kg = round(total_co2, 2)
    manifest.ev_hvo_fleet_share_pct = round(ev_hvo_pct, 1)
    manifest.cleared = cleared
    manifest.clearance_status = overall_status
    manifest.non_healable_holds = list(ordered_holds)
    manifest.violations = list(all_issues)

    if not manifest.transportation_fleet_token:
        seed = (
            f"{manifest.project_title}|{manifest.domain_archetype}|{eff_mode}|"
            f"{len(manifest.scenes)}|{total_v}|{max_gvwr:.1f}|{total_co2:.2f}"
        )
        manifest.transportation_fleet_token = f"TRN-{hashlib.sha1(seed.encode('utf-8')).hexdigest()[:10].upper()}"

    manifest.prompt_token = format_transportation_fleet_prompt_block(manifest)
    manifest.summary = (
        f"Transportation Fleet ({eff_mode}): {len(manifest.scenes)} scenes | Vehicles={total_v} | "
        f"Max GVWR={max_gvwr:.1f}% | HOS={max_duty:.1f}h/{min_rest:.1f}hRest | "
        f"Curb={max_curb:.1f}% | Move={max_move:.1f}min | CO2e={total_co2:.1f}kg | "
        f"Status={overall_status.value.upper()}"
    )

    return {
        "compliant": cleared,
        "cleared": cleared,
        "storytelling_mode": eff_mode,
        "clearance_status": overall_status,
        "issues": list(all_issues),
        "non_healable_holds": list(ordered_holds),
        "scene_reports": scene_reports,
        "total_vehicles": manifest.total_vehicles,
        "max_gvwr_utilization_pct": manifest.max_gvwr_utilization_pct,
        "max_driver_on_duty_hours": manifest.max_driver_on_duty_hours,
        "min_driver_rest_hours": manifest.min_driver_rest_hours,
        "min_horizontal_clearance_m": manifest.min_horizontal_clearance_m,
        "min_vertical_clearance_m": manifest.min_vertical_clearance_m,
        "max_curb_utilization_pct": manifest.max_curb_utilization_pct,
        "max_unit_move_min": manifest.max_unit_move_min,
        "min_range_reserve_pct": manifest.min_range_reserve_pct,
        "total_fleet_co2e_kg": manifest.total_fleet_co2e_kg,
        "ev_hvo_fleet_share_pct": manifest.ev_hvo_fleet_share_pct,
    }


validate_transportation_fleet_manifest = evaluate_transportation_fleet_compliance


def heal_transportation_fleet_manifest(
    manifest: MasterTransportationFleetManifest,
    storytelling_mode: Optional[Any] = None,
) -> MasterTransportationFleetManifest:
    """Safely remediates advisory transportation issues while STRICTLY preserving all 4 non-healable holds.

    Positional index-keyed hold tracking guarantees duplicate scene_number entries never clobber holds.
    Non-healable holds (NEVER masked, waived, or forged):
    - DOT_BRIDGE_OVERWEIGHT_HOLD (never flips oversize_permit_approved or reduces overloaded truck weight)
    - FMCSA_HOS_VIOLATION_HOLD (never reduces driver hours once federal ceiling breached)
    - BASECAMP_ACCESS_BLOCKED_HOLD (never flips overflow_lot_secured or widens blocked corridor/bridge)
    - UNIT_MOVE_CURFEW_HOLD (never unlocks hard_curfew_locked or fakes curfew/range below 10%)
    """
    eff_mode = normalize_storytelling_mode(
        storytelling_mode if storytelling_mode is not None else getattr(manifest, "storytelling_mode", "A")
    )
    is_b = eff_mode == "B"
    mode_max_gvwr = MODE_B_MAX_GVWR_PCT if is_b else MODE_A_MAX_GVWR_PCT
    mode_max_drv = MODE_B_MAX_DRIVING_HOURS if is_b else MODE_A_MAX_DRIVING_HOURS
    mode_max_duty = MODE_B_MAX_ON_DUTY_HOURS if is_b else MODE_A_MAX_ON_DUTY_HOURS
    mode_min_rest = MODE_B_MIN_REST_HOURS if is_b else MODE_A_MIN_REST_HOURS
    mode_max_curb = MODE_B_MAX_CURB_UTIL_PCT if is_b else MODE_A_MAX_CURB_UTIL_PCT
    mode_min_res = MODE_B_MIN_RANGE_RESERVE_PCT if is_b else MODE_A_MIN_RANGE_RESERVE_PCT

    healed = manifest.model_copy(deep=True)
    initial_holds_by_idx: Dict[int, List[str]] = {}

    for idx, sc in enumerate(healed.scenes):
        pre_rep = evaluate_scene_transportation_fleet(sc, storytelling_mode=eff_mode)
        orig_holds = list(pre_rep["non_healable_holds"])
        initial_holds_by_idx[idx] = orig_holds

        # 1. Healable GVWR advisory (ONLY when DOT_BRIDGE_OVERWEIGHT_HOLD is NOT present)
        if "DOT_BRIDGE_OVERWEIGHT_HOLD" not in orig_holds:
            for v in sc.vehicles:
                v_rep = compute_vehicle_axle_metrics(
                    v.gvwr_kg, v.curb_weight_kg, v.payload_kg,
                    v.axle_count, v.outer_axle_spacing_ft, v.is_tandem_axle,
                    v.max_axle_load_kg, v.oversize_permit_approved, eff_mode,
                )
                if v_rep["advisory"] and not v_rep["hard_hold"]:
                    target_gross = v.gvwr_kg * ((mode_max_gvwr - 2.0) / 100.0)
                    new_payload = max(0.0, target_gross - v.curb_weight_kg)
                    if new_payload < v.payload_kg:
                        scale = (v.curb_weight_kg + new_payload) / max(1.0, v.curb_weight_kg + v.payload_kg)
                        v.payload_kg = round(new_payload, 2)
                        v.max_axle_load_kg = round(v.max_axle_load_kg * scale, 2)

        # 2. Healable HOS advisory (ONLY when FMCSA_HOS_VIOLATION_HOLD is NOT present)
        if "FMCSA_HOS_VIOLATION_HOLD" not in orig_holds:
            hos = sc.driver_hos
            if (
                hos.driving_hours_today > mode_max_drv
                or hos.on_duty_hours_today > mode_max_duty
                or hos.off_duty_rest_hours < mode_min_rest
            ):
                hos.relief_driver_assigned = True
                hos.driving_hours_today = min(hos.driving_hours_today, mode_max_drv)
                hos.on_duty_hours_today = max(hos.driving_hours_today, min(hos.on_duty_hours_today, mode_max_duty))
                hos.rolling_7day_hours = max(hos.rolling_7day_hours, hos.on_duty_hours_today)
                hos.off_duty_rest_hours = max(hos.off_duty_rest_hours, mode_min_rest)

        # 3. Healable curb utilization advisory (ONLY when BASECAMP_ACCESS_BLOCKED_HOLD is NOT present)
        if "BASECAMP_ACCESS_BLOCKED_HOLD" not in orig_holds:
            if sc.basecamp.curb_utilization_pct > mode_max_curb:
                sc.basecamp.overflow_lot_secured = True

        # 4. Healable unit-move advisory (ONLY when UNIT_MOVE_CURFEW_HOLD is NOT present)
        if "UNIT_MOVE_CURFEW_HOLD" not in orig_holds:
            um = sc.unit_move
            if um.unit_move_total_min > um.curfew_window_min and not _parse_strict_bool(um.hard_curfew_locked, True, True):
                travel = (um.distance_km / max(1.0, um.avg_convoy_speed_kmh)) * 60.0
                if travel <= um.curfew_window_min:
                    um.staging_buffer_min = round(max(0.0, um.curfew_window_min - travel - 1.0), 2)
            if um.range_reserve_pct < mode_min_res:
                # Dispatch pre-move refueling / BESS top-off to reach Mode A/B reserve floor
                needed_range = um.distance_km / max(0.05, 1.0 - ((mode_min_res + 5.0) / 100.0))
                if needed_range > um.tank_or_battery_range_km:
                    um.tank_or_battery_range_km = round(needed_range, 1)

    evaluate_transportation_fleet_compliance(healed, storytelling_mode=eff_mode)

    # Hard invariant guarantee: preserve all original non-healable holds keyed by positional index
    for idx, sc in enumerate(healed.scenes):
        orig_holds = initial_holds_by_idx.get(idx, [])
        for h in orig_holds:
            if h not in sc.non_healable_holds:
                sc.non_healable_holds.append(h)
            if h not in healed.non_healable_holds:
                healed.non_healable_holds.append(h)
        sc.non_healable_holds = [h for h in HOLD_PRIORITY_ORDER if h in sc.non_healable_holds]
        if sc.non_healable_holds and sc.clearance_status in (
            TransportClearanceEnum.CLEARED,
            TransportClearanceEnum.ADVISORY_HOLD,
        ):
            sc.clearance_status = TransportClearanceEnum(sc.non_healable_holds[0].lower())
            sc.prompt_token = format_transportation_fleet_prompt_block(sc)
    if healed.non_healable_holds:
        healed.non_healable_holds = [h for h in HOLD_PRIORITY_ORDER if h in healed.non_healable_holds]
        healed.cleared = False
        healed.clearance_status = TransportClearanceEnum(healed.non_healable_holds[0].lower())
        healed.prompt_token = format_transportation_fleet_prompt_block(healed)

    return healed


# ---------------------------------------------------------------------------
# Manifest Compilation & Telemetry Extraction
# ---------------------------------------------------------------------------
def compile_transportation_fleet_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterTransportationFleetManifest:
    """Compiles and validates MasterTransportationFleetManifest across all scenes in MasterProductionBible."""
    dom = _resolve_domain_str(bible)
    prof = get_domain_transportation_fleet_profile(dom)
    if domain_profile:
        prof.update(domain_profile)

    eff_mode = normalize_storytelling_mode(bible)
    proj_title = str(getattr(bible, "project_title", "") or "Commercial Production")
    existing_m = (
        getattr(bible, "master_transportation_fleet", None)
        or getattr(bible, "transportation_fleet_manifest", None)
        or getattr(bible, "master_transport_fleet", None)
        or getattr(bible, "transportation_fleet", None)
    )
    raw_scenes = list(getattr(bible, "scenes", None) or [])

    scene_specs: List[SceneTransportationFleetSpec] = []
    if raw_scenes:
        existing_scenes_list: List[SceneTransportationFleetSpec] = (
            list(getattr(existing_m, "scenes", None) or []) if existing_m is not None else []
        )
        existing_by_num: Dict[int, List[SceneTransportationFleetSpec]] = {}
        existing_holds_by_id: Dict[int, List[str]] = {}
        for s in existing_scenes_list:
            if s is None:
                continue
            s_key = int(getattr(s, "scene_number", 0) or 0)
            existing_by_num.setdefault(s_key, []).append(s)
            rep_ex = evaluate_scene_transportation_fleet(s.model_copy(deep=True), storytelling_mode=eff_mode)
            ex_holds = list(rep_ex.get("non_healable_holds") or [])
            for ch in list(getattr(s, "non_healable_holds", None) or []):
                ch_u = str(ch).strip().upper()
                if ch_u in NON_HEALABLE_HOLD_CODES and ch_u not in ex_holds:
                    ex_holds.append(ch_u)
            existing_holds_by_id[id(s)] = ex_holds

        consumed_existing_ids: set[int] = set()
        raw_scene_nums: set[int] = set()

        for idx, sc in enumerate(raw_scenes, start=1):
            _raw_idx = getattr(sc, "scene_index", None)
            s_num = int(_raw_idx) if _raw_idx is not None else idx
            raw_scene_nums.add(s_num)
            s_title = str(getattr(sc, "scene_title", f"Scene {s_num}") or f"Scene {s_num}")
            sc_spec = getattr(sc, "transportation_fleet_spec", None)
            candidates = [c for c in existing_by_num.get(s_num, []) if id(c) not in consumed_existing_ids]

            if sc_spec is not None:
                spec_copy = sc_spec.model_copy(deep=True)
                # Mark first clean matching master scene as consumed (never silently drop a held master scene!)
                for c in candidates:
                    if not existing_holds_by_id.get(id(c)):
                        consumed_existing_ids.add(id(c))
                        break
            elif candidates:
                # Prioritize held duplicate scene over any later compliant duplicate
                held_candidates = [c for c in candidates if existing_holds_by_id.get(id(c))]
                chosen = held_candidates[0] if held_candidates else candidates[0]
                consumed_existing_ids.add(id(chosen))
                spec_copy = chosen.model_copy(deep=True)
                # Mark remaining clean duplicates for this scene_number consumed so only held duplicates persist
                for c in candidates:
                    if id(c) != id(chosen) and not existing_holds_by_id.get(id(c)):
                        consumed_existing_ids.add(id(c))
            else:
                veh_list = [FleetVehicleLoadSpec(**dict(vt)) for vt in prof["vehicles"]]
                prop_enum, _ = _parse_propulsion(prof.get("propulsion", FleetPropulsionEnum.HVO_RENEWABLE_DIESEL))
                design_v = max(veh_list, key=lambda v: v.min_turning_radius_m) if veh_list else FleetVehicleLoadSpec()
                spec_copy = SceneTransportationFleetSpec(
                    scene_number=s_num,
                    scene_title=s_title,
                    storytelling_mode=eff_mode,
                    vehicles=veh_list,
                    driver_hos=DriverHosShiftSpec(
                        driver_id=f"DRV-S{s_num:02d}",
                        cdl_class="Class A",
                        driving_hours_today=float(prof["driving_hours_today"]),
                        on_duty_hours_today=float(prof["on_duty_hours_today"]),
                        off_duty_rest_hours=float(prof["off_duty_rest_hours"]),
                        rolling_7day_hours=float(prof["rolling_7day_hours"]),
                        relief_driver_assigned=False,
                    ),
                    basecamp=BasecampSweptPathSpec(
                        basecamp_name=str(prof["basecamp_name"]),
                        center_lon=float(prof["center_lon"]),
                        center_lat=float(prof["center_lat"]),
                        corridor_width_m=float(prof["corridor_width_m"]),
                        overhead_clearance_m=float(prof["overhead_clearance_m"]),
                        allocated_curb_m=float(prof["allocated_curb_m"]),
                        overflow_lot_secured=False,
                        design_vehicle_min_turning_radius_m=design_v.min_turning_radius_m,
                        design_vehicle_width_m=design_v.width_m,
                        design_vehicle_wheelbase_m=design_v.wheelbase_m,
                        design_vehicle_front_overhang_m=design_v.front_overhang_m,
                        design_vehicle_height_m=design_v.height_m,
                    ),
                    unit_move=UnitMoveEnergySpec(
                        origin_name=str(prof["basecamp_name"]),
                        destination_name=f"Set S{s_num:02d} ({s_title[:36]})",
                        origin_lon=float(prof["center_lon"]),
                        origin_lat=float(prof["center_lat"]),
                        dest_lon=float(prof["dest_lon"]),
                        dest_lat=float(prof["dest_lat"]),
                        distance_km=float(prof["distance_km"]),
                        avg_convoy_speed_kmh=float(prof["avg_convoy_speed_kmh"]),
                        staging_buffer_min=float(prof["staging_buffer_min"]),
                        curfew_window_min=float(prof["curfew_window_min"]),
                        hard_curfew_locked=_parse_strict_bool(prof.get("hard_curfew_locked", True), True, True),
                        propulsion=prop_enum or FleetPropulsionEnum.HVO_RENEWABLE_DIESEL,
                        fuel_liters_consumed=float(prof["fuel_liters_consumed"]),
                        ev_energy_kwh=float(prof["ev_energy_kwh"]),
                        grid_carbon_intensity_kg_per_kwh=float(prof["grid_carbon_intensity_kg_per_kwh"]),
                        hybrid_ev_share_pct=float(prof["hybrid_ev_share_pct"]),
                        tank_or_battery_range_km=float(prof["tank_or_battery_range_km"]),
                    ),
                )
            evaluate_scene_transportation_fleet(spec_copy, storytelling_mode=eff_mode)
            try:
                sc.transportation_fleet_spec = spec_copy
            except Exception:
                pass
            scene_specs.append(spec_copy)

        # Preserve any unconsumed master-only orphan scenes AND any extra unconsumed held duplicate scenes
        for s in existing_scenes_list:
            if s is None or id(s) in consumed_existing_ids:
                continue
            s_key = int(getattr(s, "scene_number", 0) or 0)
            if (s_key not in raw_scene_nums) or bool(existing_holds_by_id.get(id(s))):
                orphan_copy = s.model_copy(deep=True)
                evaluate_scene_transportation_fleet(orphan_copy, storytelling_mode=eff_mode)
                scene_specs.append(orphan_copy)
    elif existing_m is not None and getattr(existing_m, "scenes", None):
        for s in existing_m.scenes:
            spec_copy = s.model_copy(deep=True)
            evaluate_scene_transportation_fleet(spec_copy, storytelling_mode=eff_mode)
            scene_specs.append(spec_copy)

    manifest = MasterTransportationFleetManifest(
        project_title=proj_title,
        domain_archetype=dom,
        storytelling_mode=eff_mode,
        scenes=scene_specs,
    )
    evaluate_transportation_fleet_compliance(manifest, storytelling_mode=eff_mode)

    try:
        setattr(bible, "master_transportation_fleet", manifest)
    except Exception:
        pass
    return manifest


synthesize_transportation_fleet_manifest = compile_transportation_fleet_manifest


def get_transportation_fleet_telemetry_metrics(manifest: MasterTransportationFleetManifest) -> Dict[str, Any]:
    """Returns exactly the 8 zero-leak SAFE_KEYS telemetry metrics for PM-FEAT-079 Production Transportation Fleet."""
    drv_vals = []
    for s in list(getattr(manifest, "scenes", None) or []):
        hos = getattr(s, "driver_hos", None)
        if hos is not None:
            v, ok = _safe_finite_float(getattr(hos, "driving_hours_today", None))
            if ok:
                drv_vals.append(v)
    max_hos_drive_hr = round(max(drv_vals, default=0.0), 2)
    min_h, ok_h = _safe_finite_float(getattr(manifest, "min_horizontal_clearance_m", 0.0))
    min_v, ok_v = _safe_finite_float(getattr(manifest, "min_vertical_clearance_m", 0.0))
    min_clearance_m = round(min(min_h, min_v), 3) if (ok_h and ok_v) else 0.0
    return {
        "transportation_fleet_token": str(manifest.transportation_fleet_token or ""),
        "fleet_vehicle_count": int(manifest.total_vehicles),
        "fleet_max_gvwr_util_pct": float(manifest.max_gvwr_utilization_pct),
        "fleet_max_hos_drive_hr": float(max_hos_drive_hr),
        "fleet_min_clearance_m": float(min_clearance_m),
        "fleet_max_unit_move_min": float(manifest.max_unit_move_min),
        "fleet_total_co2e_kg": float(manifest.total_fleet_co2e_kg),
        "transportation_fleet_cleared": bool(manifest.cleared),
    }


# ---------------------------------------------------------------------------
# Artifact Compilers & Exporters (JSON, RFC 7946 GeoJSON, CSV, Markdown)
# ---------------------------------------------------------------------------
def _resolve_manifest(
    manifest_or_bible: Union[MasterTransportationFleetManifest, MasterProductionBible],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterTransportationFleetManifest] = None,
) -> MasterTransportationFleetManifest:
    if manifest is not None:
        return manifest
    if isinstance(manifest_or_bible, MasterTransportationFleetManifest):
        return manifest_or_bible
    existing = (
        getattr(manifest_or_bible, "master_transportation_fleet", None)
        or getattr(manifest_or_bible, "transportation_fleet_manifest", None)
        or getattr(manifest_or_bible, "master_transport_fleet", None)
        or getattr(manifest_or_bible, "transportation_fleet", None)
    )
    if existing is not None and isinstance(existing, MasterTransportationFleetManifest):
        return existing
    return compile_transportation_fleet_manifest(manifest_or_bible, domain_profile=domain_profile)


def _resolve_export_path(output_dir: Union[str, Path], default_filename: str) -> Path:
    p = Path(output_dir)
    if p.suffix.lower() in (".json", ".geojson", ".csv", ".md") and not p.is_dir():
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    p.mkdir(parents=True, exist_ok=True)
    return p / default_filename


def compile_transportation_fleet_json(
    manifest_or_bible: Union[MasterTransportationFleetManifest, MasterProductionBible],
    manifest: Optional[MasterTransportationFleetManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles indented JSON string for transportation_fleet_manifest.json."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    return json.dumps(m.model_dump(mode="json"), indent=2, allow_nan=False)


def compile_basecamp_fleet_route_geojson(
    manifest_or_bible: Union[MasterTransportationFleetManifest, MasterProductionBible],
    manifest: Optional[MasterTransportationFleetManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles RFC 7946 GeoJSON FeatureCollection with basecamp polygon, vehicle stalls & unit-move corridors."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    features: List[Dict[str, Any]] = []

    for sc in m.scenes:
        bc = sc.basecamp
        c_lon, c_lat = _safe_lon_lat(bc.center_lon, bc.center_lat)
        # Approximate basecamp footprint polygon (~0.0005 deg half-span, clamped strictly within WGS84 bounds)
        lon_min, lat_min = _safe_lon_lat(c_lon - 0.0005, c_lat - 0.0003)
        lon_max, lat_max = _safe_lon_lat(c_lon + 0.0005, c_lat + 0.0003)
        ring = [
            [lon_min, lat_min],
            [lon_max, lat_min],
            [lon_max, lat_max],
            [lon_min, lat_max],
            [lon_min, lat_min],
        ]
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [ring]},
                "properties": {
                    "feature_role": "basecamp_footprint",
                    "scene_number": int(sc.scene_number),
                    "basecamp_name": str(bc.basecamp_name),
                    "allocated_curb_m": float(bc.allocated_curb_m),
                    "required_curb_m": float(bc.required_curb_m),
                    "curb_utilization_pct": float(bc.curb_utilization_pct),
                    "horizontal_clearance_margin_m": float(bc.horizontal_clearance_margin_m),
                    "vertical_clearance_margin_m": float(bc.vertical_clearance_margin_m),
                },
            }
        )

        for v in sc.vehicles:
            v_lon, v_lat = _safe_lon_lat(v.stall_lon, v.stall_lat, c_lon, c_lat)
            vc_val = v.vehicle_class.value if hasattr(v.vehicle_class, "value") else str(v.vehicle_class)
            vp_val = v.propulsion.value if hasattr(v.propulsion, "value") else str(v.propulsion)
            features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [v_lon, v_lat]},
                    "properties": {
                        "feature_role": "vehicle_stall",
                        "scene_number": int(sc.scene_number),
                        "vehicle_id": str(v.vehicle_id),
                        "vehicle_class": vc_val,
                        "propulsion": vp_val,
                        "gross_weight_kg": float(v.gross_weight_kg),
                        "gvwr_utilization_pct": float(v.gvwr_utilization_pct),
                    },
                }
            )

        um = sc.unit_move
        o_lon, o_lat = _safe_lon_lat(um.origin_lon, um.origin_lat, c_lon, c_lat)
        d_lon, d_lat = _safe_lon_lat(um.dest_lon, um.dest_lat, c_lon, c_lat)
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": [[o_lon, o_lat], [d_lon, d_lat]]},
                "properties": {
                    "feature_role": "unit_move_corridor",
                    "scene_number": int(sc.scene_number),
                    "origin_name": str(um.origin_name),
                    "destination_name": str(um.destination_name),
                    "distance_km": float(um.distance_km),
                    "unit_move_total_min": float(um.unit_move_total_min),
                    "curfew_window_min": float(um.curfew_window_min),
                    "fleet_co2e_kg": float(um.fleet_co2e_kg),
                },
            }
        )

    fc = {
        "type": "FeatureCollection",
        "properties": {
            "project_title": str(m.project_title or "Commercial Production"),
            "transportation_fleet_token": str(m.transportation_fleet_token or ""),
            "storytelling_mode": str(m.storytelling_mode),
            "cleared": bool(m.cleared),
        },
        "features": features,
    }
    return json.dumps(fc, indent=2, allow_nan=False)


def compile_fleet_hos_axle_csv(
    manifest_or_bible: Union[MasterTransportationFleetManifest, MasterProductionBible],
    manifest: Optional[MasterTransportationFleetManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles formula-neutralized CSV ledger for fleet axle loads, bridge limits, HOS & unit-move energy."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "Scene",
            "Scene Title",
            "Mode",
            "Vehicle ID",
            "Vehicle Class",
            "Propulsion",
            "GVWR (kg)",
            "Gross Weight (kg)",
            "GVWR Util (%)",
            "Axles",
            "Bridge Limit (kg)",
            "Max Axle Load (kg)",
            "Oversize Permit",
            "Driver ID",
            "Drive Hrs",
            "On-Duty Hrs",
            "Rest Hrs",
            "7-Day Hrs",
            "Swept Margin (m)",
            "Vert Margin (m)",
            "Curb Util (%)",
            "Unit Move (min)",
            "Range Reserve (%)",
            "Fleet CO2e (kg)",
            "Non-Healable Holds",
            "Clearance Status",
        ]
    )
    for sc in m.scenes:
        st_val = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        holds_str = ";".join(sc.non_healable_holds) if sc.non_healable_holds else "NONE"
        rows_v = sc.vehicles if sc.vehicles else [None]
        for v in rows_v:
            if v is not None:
                vc_val = v.vehicle_class.value if hasattr(v.vehicle_class, "value") else str(v.vehicle_class)
                vp_val = v.propulsion.value if hasattr(v.propulsion, "value") else str(v.propulsion)
                v_cols = [
                    neutralize_csv_cell(v.vehicle_id),
                    neutralize_csv_cell(vc_val),
                    neutralize_csv_cell(vp_val),
                    f"{v.gvwr_kg:.1f}",
                    f"{v.gross_weight_kg:.1f}",
                    f"{v.gvwr_utilization_pct:.1f}",
                    v.axle_count,
                    f"{v.bridge_limit_kg:.1f}",
                    f"{v.max_axle_load_kg:.1f}",
                    neutralize_csv_cell(str(v.oversize_permit_approved)),
                ]
            else:
                v_cols = ["NONE", "NONE", "NONE", "0.0", "0.0", "999.0", 0, "0.0", "999999.0", "False"]
            writer.writerow(
                [
                    sc.scene_number,
                    neutralize_csv_cell(sc.scene_title),
                    neutralize_csv_cell(sc.storytelling_mode),
                    *v_cols,
                    neutralize_csv_cell(sc.driver_hos.driver_id),
                    f"{sc.driver_hos.driving_hours_today:.2f}",
                    f"{sc.driver_hos.on_duty_hours_today:.2f}",
                    f"{sc.driver_hos.off_duty_rest_hours:.2f}",
                    f"{sc.driver_hos.rolling_7day_hours:.2f}",
                    f"{sc.basecamp.horizontal_clearance_margin_m:.2f}",
                    f"{sc.basecamp.vertical_clearance_margin_m:.2f}",
                    f"{sc.basecamp.curb_utilization_pct:.1f}",
                    f"{sc.unit_move.unit_move_total_min:.1f}",
                    f"{sc.unit_move.range_reserve_pct:.1f}",
                    f"{sc.unit_move.fleet_co2e_kg:.2f}",
                    neutralize_csv_cell(holds_str),
                    neutralize_csv_cell(st_val),
                ]
            )
    return output.getvalue()


def compile_transportation_captain_brief_md(
    manifest_or_bible: Union[MasterTransportationFleetManifest, MasterProductionBible],
    manifest: Optional[MasterTransportationFleetManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    """Compiles executive Transportation Captain Fleet, DOT Axle, FMCSA HOS & Basecamp Brief Markdown."""
    m = _resolve_manifest(manifest_or_bible, domain_profile=domain_profile, manifest=manifest)
    st_val = m.clearance_status.value if hasattr(m.clearance_status, "value") else str(m.clearance_status)
    lines: List[str] = [
        "# Transportation Captain Fleet, DOT Bridge & Basecamp Operations Brief",
        f"**Project**: {m.project_title or 'Commercial Production'}",
        f"**Fleet Token**: `{m.transportation_fleet_token}` | **Domain**: `{m.domain_archetype}` | **Mode**: `Mode {m.storytelling_mode}`",
        "",
        "## Executive Fleet Weight, FMCSA HOS & Sustainability KPIs",
        f"- **Total Fleet Vehicles**: `{m.total_vehicles}` (EV/HVO Clean Share: `{m.ev_hvo_fleet_share_pct:.1f}%`)",
        f"- **Max GVWR Utilization**: `{m.max_gvwr_utilization_pct:.1f}%` (Mode A <= `{MODE_A_MAX_GVWR_PCT:.0f}%`, Mode B <= `{MODE_B_MAX_GVWR_PCT:.0f}%`, Hold > `100%`)",
        f"- **Peak Driver On-Duty / Min Rest**: `{m.max_driver_on_duty_hours:.1f}h` / `{m.min_driver_rest_hours:.1f}h` (Federal Caps: `11h` Drv / `14h` Duty / `10h` Rest / `70h` 7-Day)",
        f"- **Min Basecamp Swept-Path / Vertical Margin**: `{m.min_horizontal_clearance_m:.2f}m` / `{m.min_vertical_clearance_m:.2f}m`",
        f"- **Max Curb Utilization**: `{m.max_curb_utilization_pct:.1f}%` (Mode A <= `{MODE_A_MAX_CURB_UTIL_PCT:.0f}%`, Mode B <= `{MODE_B_MAX_CURB_UTIL_PCT:.0f}%`)",
        f"- **Max Unit-Move Time / Min Range Reserve**: `{m.max_unit_move_min:.1f} min` / `{m.min_range_reserve_pct:.1f}%`",
        f"- **Total Fleet CO2e Emissions**: `{m.total_fleet_co2e_kg:.2f} kg`",
        f"- **Overall Clearance**: `{m.cleared}` (Status: `{st_val}`, Non-Healable Holds: `{', '.join(m.non_healable_holds) or 'NONE'}`)",
        "",
        "## Scene-by-Scene Transportation & Basecamp Ledger",
        "| Scene | Vehicles | Max GVWR (%) | HOS (Drv/Duty/Rest) | Horiz/Vert (m) | Curb (%) | Move (min) | Reserve (%) | CO2e (kg) | Status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for sc in m.scenes:
        sc_st = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        lines.append(
            f"| S{sc.scene_number:02d} | `{len(sc.vehicles)}` | `{sc.max_gvwr_utilization_pct:.1f}%` | "
            f"`{sc.driver_hos.driving_hours_today:.1f}/{sc.driver_hos.on_duty_hours_today:.1f}/{sc.driver_hos.off_duty_rest_hours:.1f}h` | "
            f"`{sc.basecamp.horizontal_clearance_margin_m:.2f}/{sc.basecamp.vertical_clearance_margin_m:.2f}` | "
            f"`{sc.basecamp.curb_utilization_pct:.1f}%` | `{sc.unit_move.unit_move_total_min:.1f}` | "
            f"`{sc.unit_move.range_reserve_pct:.1f}%` | `{sc.unit_move.fleet_co2e_kg:.2f}` | `{sc_st}` |"
        )
    if m.violations:
        lines.extend(["", "## Safety Violations & Non-Healable Holds (Fail-Closed)"])
        for v in m.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def export_transportation_fleet_json(
    manifest: Union[MasterTransportationFleetManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "transportation_fleet_manifest.json")
    path.write_text(compile_transportation_fleet_json(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_basecamp_fleet_route_geojson(
    manifest: Union[MasterTransportationFleetManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "basecamp_fleet_route.geojson")
    path.write_text(compile_basecamp_fleet_route_geojson(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_fleet_hos_axle_csv(
    manifest: Union[MasterTransportationFleetManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "fleet_hos_axle_ledger.csv")
    path.write_text(compile_fleet_hos_axle_csv(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_transportation_captain_brief_md(
    manifest: Union[MasterTransportationFleetManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "transportation_captain_brief.md")
    path.write_text(compile_transportation_captain_brief_md(manifest, domain_profile=domain_profile), encoding="utf-8")
    return path


def export_transportation_fleet_bundle(
    manifest_or_bible: Union[MasterTransportationFleetManifest, MasterProductionBible],
    output_dir: Union[str, Path],
    manifest: Optional[MasterTransportationFleetManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-079 Production Transportation Fleet artifacts to output_dir."""
    m = _resolve_manifest(manifest_or_bible, manifest=manifest, domain_profile=domain_profile)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    return {
        "transportation_fleet_manifest_json": str(
            export_transportation_fleet_json(m, out / "transportation_fleet_manifest.json")
        ),
        "basecamp_fleet_route_geojson": str(
            export_basecamp_fleet_route_geojson(m, out / "basecamp_fleet_route.geojson")
        ),
        "fleet_hos_axle_ledger_csv": str(
            export_fleet_hos_axle_csv(m, out / "fleet_hos_axle_ledger.csv")
        ),
        "transportation_captain_brief_md": str(
            export_transportation_captain_brief_md(m, out / "transportation_captain_brief.md")
        ),
    }


export_all_transportation_fleet_artifacts = export_transportation_fleet_bundle


__all__ = [
    "LB_TO_KG",
    "FEDERAL_BRIDGE_MAX_LB",
    "SINGLE_AXLE_LIMIT_KG",
    "TANDEM_AXLE_LIMIT_KG",
    "MODE_A_MAX_GVWR_PCT",
    "MODE_B_MAX_GVWR_PCT",
    "HARD_MAX_GVWR_PCT",
    "FMCSA_MAX_DRIVING_HOURS",
    "FMCSA_MAX_ON_DUTY_HOURS",
    "FMCSA_MIN_REST_HOURS",
    "FMCSA_MAX_7DAY_HOURS",
    "MODE_A_MAX_DRIVING_HOURS",
    "MODE_A_MAX_ON_DUTY_HOURS",
    "MODE_A_MIN_REST_HOURS",
    "MODE_B_MAX_DRIVING_HOURS",
    "MODE_B_MAX_ON_DUTY_HOURS",
    "MODE_B_MIN_REST_HOURS",
    "HARD_MIN_HORIZONTAL_CLEARANCE_M",
    "HARD_MIN_VERTICAL_CLEARANCE_M",
    "HARD_MAX_CURB_OVERFLOW_FACTOR",
    "VEHICLE_CURB_GAP_M",
    "MODE_A_MIN_HORIZONTAL_CLEARANCE_M",
    "MODE_B_MIN_HORIZONTAL_CLEARANCE_M",
    "MODE_A_MIN_VERTICAL_CLEARANCE_M",
    "MODE_B_MIN_VERTICAL_CLEARANCE_M",
    "MODE_A_MAX_CURB_UTIL_PCT",
    "MODE_B_MAX_CURB_UTIL_PCT",
    "HARD_MIN_RANGE_RESERVE_PCT",
    "MODE_A_MIN_RANGE_RESERVE_PCT",
    "MODE_B_MIN_RANGE_RESERVE_PCT",
    "CO2E_TIER4_DIESEL_KG_PER_L",
    "CO2E_HVO_RENEWABLE_KG_PER_L",
    "HOLD_PRIORITY_ORDER",
    "NON_HEALABLE_HOLD_CODES",
    "FleetVehicleClassEnum",
    "FleetPropulsionEnum",
    "TransportClearanceEnum",
    "FleetVehicleLoadSpec",
    "DriverHosShiftSpec",
    "BasecampSweptPathSpec",
    "UnitMoveEnergySpec",
    "SceneTransportationFleetSpec",
    "MasterTransportationFleetManifest",
    "normalize_storytelling_mode",
    "compute_bridge_weight_limit_kg",
    "compute_vehicle_axle_metrics",
    "evaluate_fmcsa_hos_compliance",
    "compute_swept_path_clearance_m",
    "compute_basecamp_curb_footprint_m",
    "compute_unit_move_and_energy_metrics",
    "format_transportation_fleet_prompt_block",
    "build_transportation_fleet_prompt_token",
    "render_transportation_fleet_prompt_token",
    "get_domain_transportation_fleet_profile",
    "evaluate_scene_transportation_fleet",
    "evaluate_transportation_fleet_compliance",
    "validate_transportation_fleet_manifest",
    "heal_transportation_fleet_manifest",
    "compile_transportation_fleet_manifest",
    "synthesize_transportation_fleet_manifest",
    "get_transportation_fleet_telemetry_metrics",
    "compile_transportation_fleet_json",
    "compile_basecamp_fleet_route_geojson",
    "compile_fleet_hos_axle_csv",
    "compile_transportation_captain_brief_md",
    "export_transportation_fleet_json",
    "export_basecamp_fleet_route_geojson",
    "export_fleet_hos_axle_csv",
    "export_transportation_captain_brief_md",
    "export_transportation_fleet_bundle",
    "export_all_transportation_fleet_artifacts",
]
