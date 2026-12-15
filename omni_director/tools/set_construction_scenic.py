"""PM-FEAT-074: Scenic Construction, Structural Platform/Flat Engineering, NFPA 701 Fire-Marshal & Stage HVAC Thermal-Acoustic Engine.

Deterministic simply-supported scenic platform bending deflection (L/360 Mode A vs zero-creak L/480 Mode B)
and yield safety factor physics, scenic flat aerodynamic air-draft tipping & sandbag stage-brace ballast
equilibrium, fail-closed NFPA 701 / ASTM E84 Class-A flame-retardant & NFPA 140 1.22 m fire-lane enforcement,
soundstage HVAC cooling tonnage (1.15x margin) & Mode B 40-second silent pre-chill thermal-flywheel acoustics
(NC-20 <= 26.0 dBA, delta-T <= 1.5 C), and formula-neutralized construction coordinator exports.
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
    MasterProductionBible,
    MasterSetConstructionManifest,
    ScenicFlatFireSpec,
    ScenicMaterialClassEnum,
    ScenicPlatformLoadSpec,
    SceneSetConstructionSpec,
    SetConstructionClearanceEnum,
    StageHvacModeEnum,
    StageHvacThermalSpec,
    StorytellingMode,
    neutralize_csv_cell,
)

# Physical constants
GRAVITY_MPS2 = 9.80665
AIR_DENSITY_KG_M3 = 1.225
DRAFT_DRAG_COEFF = 1.30
STAGE_AIR_DENSITY_KG_M3 = 1.204
STAGE_AIR_CP_J_KG_K = 1005.0
CREW_HEAT_KW_PER_PERSON = 0.12
KW_PER_COOLING_TON = 3.517
MIN_FLAT_BALLAST_FLOOR_KG = 15.0

# Locked Mode A / Mode B & NFPA / HVAC thresholds
MODE_A_MIN_DEFLECTION_L_OVER = 360.0
MODE_B_MIN_DEFLECTION_L_OVER = 480.0
MODE_A_MIN_STRUCT_SF = 2.5
MODE_B_MIN_STRUCT_SF = 3.0
MODE_A_MIN_BALLAST_SF = 2.0
MODE_B_MIN_BALLAST_SF = 2.5
MIN_FIRE_LANE_CLEARANCE_M = 1.22
MAX_NFPA701_FSI = 25
MAX_NFPA701_SDI = 450
MAX_NFPA701_CERT_AGE_DAYS = 365
MIN_HVAC_TR_MARGIN_RATIO = 1.15
MODE_A_MAX_STAGE_TEMP_RISE_C = 2.5
MODE_B_MAX_STAGE_TEMP_RISE_C = 1.5
MODE_A_MAX_STAGE_NOISE_DBA = 32.0
MODE_B_MAX_STAGE_NOISE_DBA = 26.0
MODE_B_MIN_HVAC_HOLD_SEC = 40.0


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


def _parse_strict_bool(val: Any, default: bool = False) -> bool:
    """Fail-closed strict boolean parser rejecting arbitrary truthy strings like 'false' or '0'."""
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if not math.isfinite(val):
            return False
        if val == 1:
            return True
        if val == 0:
            return False
        return False
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in ("true", "1", "yes", "on"):
            return True
        if norm in ("false", "0", "no", "off"):
            return False
        return False
    return False


def _parse_material_class(val: Any) -> Optional[ScenicMaterialClassEnum]:
    if isinstance(val, ScenicMaterialClassEnum):
        return val
    if isinstance(val, str):
        try:
            return ScenicMaterialClassEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _parse_hvac_mode(val: Any) -> Optional[StageHvacModeEnum]:
    if isinstance(val, StageHvacModeEnum):
        return val
    if isinstance(val, str):
        try:
            return StageHvacModeEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _resolve_domain_str(domain_or_bible: Any) -> str:
    if domain_or_bible is None:
        return "general"
    if isinstance(domain_or_bible, str):
        return domain_or_bible.strip().lower() or "general"
    domain = getattr(domain_or_bible, "domain_archetype", None) or "general"
    return (domain.value if hasattr(domain, "value") else str(domain)).strip().lower()


_MODE_B_ONER_RE = re.compile(r"\bONER\b")


def _is_mode_b(bible_or_mode: Any) -> bool:
    mode = getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    mode_str = str(getattr(mode, "value", mode) or "A").strip().upper()
    return (
        mode_str in ("B", "MODE_B", "MODE B")
        or "MODE B" in mode_str
        or "MODE_B" in mode_str
        or "CONTINUOUS" in mode_str
        or "EXTENSION" in mode_str
        or bool(_MODE_B_ONER_RE.search(mode_str))
    )


def _dialogue_or_asmr_active(bible: Optional[MasterProductionBible], scene_index: int = 1) -> bool:
    """Returns True when dialogue or tactile ASMR sound capture requires quiet stage HVAC."""
    if bible is None:
        # Fail-closed default when evaluating standalone scene specs
        return True
    dom = _resolve_domain_str(bible)
    if dom in ("culinary_asmr", "architectural_sanctuary"):
        return True
    sonic = getattr(bible, "sonic_blueprint", None)
    if sonic is not None:
        if getattr(sonic, "dialogue_lines", None) or getattr(sonic, "foley_cues", None):
            return True
    for sc in list(getattr(bible, "scenes", None) or []):
        if int(getattr(sc, "scene_index", 0) or 0) == scene_index:
            prose = str(getattr(sc, "omni_prose_prompt", "") or "").lower()
            if any(tok in prose for tok in ("asmr", "whisper", "dialogue", "spoken", "foley")):
                return True
    return False


def _extract_bible_lighting_heat_kw(bible: Optional[MasterProductionBible], scene_index: int = 1) -> Optional[float]:
    """Reads live lighting/LED heat load (kW) from bible.master_power_dmx if present."""
    if bible is None:
        return None
    pm = getattr(bible, "master_power_dmx", None)
    if pm is None:
        return None
    for sc_p in list(getattr(pm, "scene_specs", None) or []):
        if int(getattr(sc_p, "scene_index", 0) or 0) == scene_index:
            lw, ok_l = _safe_finite_float(getattr(sc_p, "lighting_watts", None))
            tw, ok_t = _safe_finite_float(getattr(sc_p, "total_watts", None))
            if ok_l and lw > 0.0:
                return round(lw / 1000.0, 3)
            if ok_t and tw > 0.0:
                return round(tw / 1000.0, 3)
    kva, ok_k = _safe_finite_float(getattr(pm, "recommended_generator_kva", None))
    if ok_k and kva > 0.0:
        return round(kva * 0.80, 3)
    return None


def _compute_platform_beam_physics_raw(
    span_m: float,
    bay_area_m2: float,
    dead_load_kpa: float,
    live_load_kpa: float,
    concentrated_equip_kg: float,
    beam_ei_nm2: float,
    beam_yield_moment_nm: float,
) -> Tuple[float, float, float, float, bool]:
    """Raw unrounded platform beam physics: (total_kpa, delta_mm, l_over, sf, ok)."""
    L, ok_l = _safe_finite_float(span_m)
    A, ok_a = _safe_finite_float(bay_area_m2)
    w_d, ok_d = _safe_finite_float(dead_load_kpa)
    w_l, ok_lv = _safe_finite_float(live_load_kpa)
    m_eq, ok_eq = _safe_finite_float(concentrated_equip_kg)
    ei, ok_ei = _safe_finite_float(beam_ei_nm2)
    m_y, ok_my = _safe_finite_float(beam_yield_moment_nm)

    if (
        not (ok_l and ok_a and ok_d and ok_lv and ok_eq and ok_ei and ok_my)
        or L <= 0.0
        or A <= 0.0
        or ei <= 0.0
        or m_y <= 0.0
        or w_d < 0.0
        or w_l < 0.0
        or m_eq < 0.0
    ):
        return 999.0, 999.0, 0.0, 0.0, False

    total_kpa = w_d + w_l + ((m_eq * GRAVITY_MPS2) / (A * 1000.0))
    if total_kpa <= 0.0:
        return 0.0, 0.0, 0.0, 0.0, False

    q_n_per_m = total_kpa * 1000.0 * 1.0  # per 1.0 m tributary width
    delta_mm = ((5.0 * q_n_per_m * (L ** 4)) / (384.0 * ei)) * 1000.0
    if not math.isfinite(delta_mm) or delta_mm <= 0.0:
        return 999.0, 999.0, 0.0, 0.0, False

    l_over = (1000.0 * L) / delta_mm
    m_max = (q_n_per_m * (L ** 2)) / 8.0
    if not math.isfinite(m_max) or m_max <= 0.0:
        return 999.0, 999.0, 0.0, 0.0, False

    sf = m_y / m_max
    if not (math.isfinite(l_over) and math.isfinite(sf)):
        return 999.0, 999.0, 0.0, 0.0, False

    return total_kpa, delta_mm, min(l_over, 99999.0), min(sf, 99.0), True


def compute_platform_beam_physics(
    span_m: float,
    bay_area_m2: float,
    dead_load_kpa: float,
    live_load_kpa: float,
    concentrated_equip_kg: float,
    beam_ei_nm2: float,
    beam_yield_moment_nm: float,
) -> Tuple[float, float, float, float]:
    """Computes simply-supported scenic platform distributed load, mid-span deflection,
    stiffness ratio (L/delta), and yield bending safety factor.

    Returns (total_load_kpa, bending_deflection_mm, deflection_ratio_l_over, structural_safety_factor).
    Fails closed to (999.0, 999.0, 0.0, 0.0) on None, bool, non-finite, or non-physical bounds.
    """
    total_kpa, delta_mm, l_over, sf, ok = _compute_platform_beam_physics_raw(
        span_m, bay_area_m2, dead_load_kpa, live_load_kpa, concentrated_equip_kg, beam_ei_nm2, beam_yield_moment_nm
    )
    if not ok:
        return total_kpa, delta_mm, 0.0, 0.0
    return (
        round(total_kpa, 3),
        round(delta_mm, 3),
        round(l_over, 1),
        round(sf, 3),
    )


def _compute_flat_brace_ballast_raw(
    height_m: float,
    width_m: float,
    brace_lever_m: float,
    draft_velocity_mps: float,
    required_sf: float = 2.0,
) -> Tuple[float, float, bool]:
    """Raw unrounded flat brace required ballast & overturning moment: (req_kg, m_tip, ok)."""
    H, ok_h = _safe_finite_float(height_m)
    W, ok_w = _safe_finite_float(width_m)
    lever, ok_lv = _safe_finite_float(brace_lever_m)
    v_draft, ok_v = _safe_finite_float(draft_velocity_mps)
    sf_req, ok_sf = _safe_finite_float(required_sf)

    if (
        not (ok_h and ok_w and ok_lv and ok_v and ok_sf)
        or H <= 0.0
        or W <= 0.0
        or lever <= 0.0
        or v_draft < 0.0
        or sf_req <= 0.0
    ):
        return 9999.0, 0.0, False

    p_d = 0.5 * AIR_DENSITY_KG_M3 * (v_draft ** 2) * DRAFT_DRAG_COEFF
    m_tip = p_d * W * H * (H / 2.0)
    m_req = (sf_req * m_tip) / (GRAVITY_MPS2 * lever)
    if not (math.isfinite(m_tip) and math.isfinite(m_req)):
        return 9999.0, 0.0, False
    return max(MIN_FLAT_BALLAST_FLOOR_KG, m_req), m_tip, True


def compute_flat_brace_ballast_kg(
    height_m: float,
    width_m: float,
    brace_lever_m: float,
    draft_velocity_mps: float,
    required_sf: float = 2.0,
) -> float:
    """Computes required sandbag stage-brace ballast (kg) for a scenic flat under aerodynamic draft.

    Enforces a practical anchor floor of 15.0 kg per flat.
    Fails closed to 9999.0 kg on None, bool, non-finite, or invalid dimensions.
    """
    req_kg, _, ok = _compute_flat_brace_ballast_raw(
        height_m, width_m, brace_lever_m, draft_velocity_mps, required_sf=required_sf
    )
    if not ok:
        return 9999.0
    return round(req_kg, 2)


def _compute_flat_brace_sf_raw(
    height_m: float,
    width_m: float,
    brace_lever_m: float,
    draft_velocity_mps: float,
    provided_ballast_kg: float,
    required_sf: float,
) -> Tuple[float, float, bool]:
    """Raw unrounded (required_ballast_kg, actual_brace_sf, inputs_valid)."""
    req_kg, m_tip, ok_req = _compute_flat_brace_ballast_raw(
        height_m, width_m, brace_lever_m, draft_velocity_mps, required_sf=required_sf
    )
    lever, ok_lv = _safe_finite_float(brace_lever_m)
    prov, ok_p = _safe_finite_float(provided_ballast_kg)
    if not (ok_req and ok_lv and ok_p) or lever <= 0.0 or prov < 0.0:
        return 9999.0, 0.0, False

    if m_tip <= 1e-12:
        brace_sf = (prov / MIN_FLAT_BALLAST_FLOOR_KG) * required_sf
    else:
        brace_sf = (prov * GRAVITY_MPS2 * lever) / m_tip
    if not math.isfinite(brace_sf):
        return req_kg, 0.0, False
    return req_kg, min(brace_sf, 99.0), True


def _compute_flat_brace_sf(
    height_m: float,
    width_m: float,
    brace_lever_m: float,
    draft_velocity_mps: float,
    provided_ballast_kg: float,
    required_sf: float,
) -> Tuple[float, float, bool]:
    """Returns rounded (required_ballast_kg, actual_brace_sf, inputs_valid)."""
    req_kg, brace_sf, ok = _compute_flat_brace_sf_raw(
        height_m, width_m, brace_lever_m, draft_velocity_mps, provided_ballast_kg, required_sf
    )
    if not ok:
        return 9999.0, 0.0, False
    return round(req_kg, 2), round(brace_sf, 3), True


def _is_flat_nfpa701_clean(flat: Any) -> bool:
    """Fail-closed NFPA 701 / ASTM E84 / NFPA 140 check using safe finite parsers."""
    if flat is None:
        return False
    mat = _parse_material_class(getattr(flat, "material_class", None))
    if mat is None or mat == ScenicMaterialClassEnum.UNTREATED_RAW_FOAM_FABRIC:
        return False
    if not _parse_strict_bool(getattr(flat, "nfpa701_certified", False), default=False):
        return False
    fsi, ok_fsi = _safe_int(getattr(flat, "flame_spread_index", None), min_val=0, max_val=MAX_NFPA701_FSI)
    sdi, ok_sdi = _safe_int(getattr(flat, "smoke_developed_index", None), min_val=0, max_val=MAX_NFPA701_SDI)
    age, ok_age = _safe_int(getattr(flat, "cert_age_days", None), min_val=0, max_val=MAX_NFPA701_CERT_AGE_DAYS)
    lane, ok_lane = _safe_finite_float(getattr(flat, "fire_lane_clearance_m", None))
    return bool(ok_fsi and ok_sdi and ok_age and ok_lane and lane >= MIN_FIRE_LANE_CLEARANCE_M)


def evaluate_flat_fire_compliance(
    flat: ScenicFlatFireSpec,
    is_mode_b: bool = False,
) -> Tuple[bool, List[str]]:
    """Evaluates NFPA 701 / ASTM E84 Class-A fire safety, NFPA 140 1.22 m fire-lane clearance,
    and sandbag brace ballast safety factor for a scenic flat (fail-closed, recomputes exact raw physics).
    """
    violations: List[str] = []
    if flat is None:
        return False, ["ScenicFlatFireSpec is None (fail-closed)."]

    fid = str(getattr(flat, "flat_id", "FLAT") or "FLAT")
    mat = _parse_material_class(getattr(flat, "material_class", None))
    nfpa_cert = _parse_strict_bool(getattr(flat, "nfpa701_certified", False), default=False)
    fsi, ok_fsi = _safe_int(getattr(flat, "flame_spread_index", None), min_val=0)
    sdi, ok_sdi = _safe_int(getattr(flat, "smoke_developed_index", None), min_val=0)
    cert_age, ok_age = _safe_int(getattr(flat, "cert_age_days", None), min_val=0)
    lane_m, ok_lane = _safe_finite_float(getattr(flat, "fire_lane_clearance_m", None))

    if mat is None:
        violations.append(f"Flat {fid} has unrecognized scenic material class (fail-closed).")
    elif mat == ScenicMaterialClassEnum.UNTREATED_RAW_FOAM_FABRIC:
        violations.append(
            f"Flat {fid} uses prohibited untreated_raw_foam_fabric (FIRE_MARSHAL_NFPA701_HOLD)."
        )
    if not nfpa_cert:
        violations.append(f"Flat {fid} lacks NFPA 701 flame-retardant certification (FIRE_MARSHAL_NFPA701_HOLD).")
    if not ok_fsi or fsi > MAX_NFPA701_FSI:
        violations.append(
            f"Flat {fid} ASTM E84 flame_spread_index ({fsi if ok_fsi else 'invalid'}) exceeds Class-A limit ({MAX_NFPA701_FSI})."
        )
    if not ok_sdi or sdi > MAX_NFPA701_SDI:
        violations.append(
            f"Flat {fid} ASTM E84 smoke_developed_index ({sdi if ok_sdi else 'invalid'}) exceeds Class-A limit ({MAX_NFPA701_SDI})."
        )
    if not ok_age or cert_age > MAX_NFPA701_CERT_AGE_DAYS:
        violations.append(
            f"Flat {fid} NFPA 701 certificate age ({cert_age if ok_age else 'invalid'}d) exceeds {MAX_NFPA701_CERT_AGE_DAYS}d."
        )
    if not ok_lane or lane_m < MIN_FIRE_LANE_CLEARANCE_M:
        violations.append(
            f"Flat {fid} NFPA 140 fire-lane clearance ({lane_m:.2f}m) below {MIN_FIRE_LANE_CLEARANCE_M:.2f}m minimum."
        )

    req_sf = MODE_B_MIN_BALLAST_SF if is_mode_b else MODE_A_MIN_BALLAST_SF
    raw_req_kg, raw_brace_sf, ok_ballast = _compute_flat_brace_sf_raw(
        getattr(flat, "height_m", None),
        getattr(flat, "width_m", None),
        getattr(flat, "brace_lever_m", None),
        getattr(flat, "draft_velocity_mps", None),
        getattr(flat, "provided_ballast_kg", None),
        req_sf,
    )
    prov_kg, ok_prov = _safe_finite_float(getattr(flat, "provided_ballast_kg", None))
    if not ok_ballast or not ok_prov or raw_brace_sf < req_sf or prov_kg < raw_req_kg:
        violations.append(
            f"Flat {fid} sandbag ballast ({prov_kg:.2f}kg, SF={raw_brace_sf:.4f}x) below Mode "
            f"{'B' if is_mode_b else 'A'} requirement ({raw_req_kg:.2f}kg, SF>={req_sf:.1f}x)."
        )

    return len(violations) == 0, violations


def _compute_stage_hvac_thermal_physics_raw(
    stage_volume_m3: float,
    lighting_heat_kw: float,
    led_wall_heat_kw: float,
    crew_headcount: int,
    hvac_off_hold_sec: float,
) -> Tuple[float, float, float, bool]:
    """Raw unrounded HVAC physics: (total_heat_load_kw, required_cooling_tons, delta_t_c, ok)."""
    vol, ok_v = _safe_finite_float(stage_volume_m3)
    q_light, ok_l = _safe_finite_float(lighting_heat_kw)
    q_led, ok_led = _safe_finite_float(led_wall_heat_kw)
    crew, ok_c = _safe_int(crew_headcount, min_val=0)
    t_hold, ok_t = _safe_finite_float(hvac_off_hold_sec)

    if (
        not (ok_v and ok_l and ok_led and ok_c and ok_t)
        or vol <= 0.0
        or q_light < 0.0
        or q_led < 0.0
        or t_hold < 0.0
    ):
        return 999.0, 999.0, 99.0, False

    q_total = q_light + q_led + (CREW_HEAT_KW_PER_PERSON * float(crew))
    tr_req = q_total / KW_PER_COOLING_TON
    delta_t = (q_total * 1000.0 * t_hold) / (STAGE_AIR_DENSITY_KG_M3 * vol * STAGE_AIR_CP_J_KG_K)
    if not (math.isfinite(q_total) and math.isfinite(tr_req) and math.isfinite(delta_t)):
        return 999.0, 999.0, 99.0, False

    return q_total, tr_req, delta_t, True


def compute_stage_hvac_thermal_physics(
    stage_volume_m3: float,
    lighting_heat_kw: float,
    led_wall_heat_kw: float,
    crew_headcount: int,
    hvac_off_hold_sec: float,
) -> Tuple[float, float, float]:
    """Computes soundstage total heat load (kW), required cooling tonnage (TR), and
    adiabatic HVAC-off air-mass temperature rise (C) over `hvac_off_hold_sec`.

    Returns (total_heat_load_kw, required_cooling_tons, projected_stage_temp_rise_c).
    Fails closed to (999.0, 999.0, 99.0) on None, bool, non-finite, or invalid bounds.
    """
    q_total, tr_req, delta_t, ok = _compute_stage_hvac_thermal_physics_raw(
        stage_volume_m3, lighting_heat_kw, led_wall_heat_kw, crew_headcount, hvac_off_hold_sec
    )
    if not ok:
        return 999.0, 999.0, 99.0
    return round(q_total, 3), round(tr_req, 3), round(delta_t, 4)


def render_set_construction_prompt_token(spec: SceneSetConstructionSpec) -> str:
    """Formats the machine-readable [SET_CONSTRUCTION: ...] telemetry token (stripped before inference)."""
    plat = getattr(spec, "platform", None)
    hv = getattr(spec, "hvac_thermal", None)
    flats = list(getattr(spec, "flats", None) or [])

    total_ballast = 0.0
    for f in flats:
        val, ok = _safe_finite_float(getattr(f, "provided_ballast_kg", None))
        if ok and val > 0.0:
            total_ballast += val

    all_nfpa = bool(flats) and all(_is_flat_nfpa701_clean(f) for f in flats)
    plat_id = str(getattr(plat, "platform_id", "PLAT") or "PLAT")
    sf_val, ok_sf = _safe_finite_float(getattr(plat, "structural_safety_factor", None))
    defl_val, ok_df = _safe_finite_float(getattr(plat, "deflection_ratio_l_over", None))
    tons_val, ok_tr = _safe_finite_float(getattr(hv, "installed_cooling_tons", None))
    noise_val, ok_ns = _safe_finite_float(getattr(hv, "stage_noise_dba", None))
    st_obj = getattr(spec, "clearance_status", SetConstructionClearanceEnum.FIRE_MARSHAL_NFPA701_HOLD)
    st_str = str(getattr(st_obj, "value", st_obj) or "fire_marshal_nfpa701_hold")

    return (
        f"[SET_CONSTRUCTION: stage={plat_id} "
        f"struct_sf={(sf_val if ok_sf else 0.0):.2f}x "
        f"defl=L/{(defl_val if ok_df else 0.0):.0f} "
        f"ballast={total_ballast:.1f}kg "
        f"hvac={(tons_val if ok_tr else 0.0):.1f}TR "
        f"noise={(noise_val if ok_ns else 99.0):.1f}dBA "
        f"nfpa701={'pass' if all_nfpa else 'hold'} "
        f"status={st_str}]"
    )


format_set_construction_token = render_set_construction_prompt_token


def evaluate_scene_set_construction(
    spec: SceneSetConstructionSpec,
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
) -> SceneSetConstructionSpec:
    """Evaluates and recomputes all raw structural, fire-marshal, ballast, and HVAC physics for a scene."""
    if is_mode_b is False and bible is not None:
        is_mode_b = _is_mode_b(bible)

    violations: List[str] = []
    has_fire_hold = False
    has_struct_hold = False
    has_ballast_hold = False
    has_hvac_hold = False

    # 1. Simply-supported scenic platform beam physics (exact raw unrounded checks BEFORE serialization rounding)
    plat = spec.platform
    min_l_over = MODE_B_MIN_DEFLECTION_L_OVER if is_mode_b else MODE_A_MIN_DEFLECTION_L_OVER
    min_sf = MODE_B_MIN_STRUCT_SF if is_mode_b else MODE_A_MIN_STRUCT_SF
    raw_tot_kpa, raw_defl_mm, raw_l_over, raw_struct_sf, ok_plat = _compute_platform_beam_physics_raw(
        plat.span_m,
        plat.bay_area_m2,
        plat.dead_load_kpa,
        plat.live_load_kpa,
        plat.concentrated_equip_kg,
        plat.beam_ei_nm2,
        plat.beam_yield_moment_nm,
    )
    plat.total_load_kpa = round(raw_tot_kpa, 3) if ok_plat else raw_tot_kpa
    plat.bending_deflection_mm = round(raw_defl_mm, 3) if ok_plat else raw_defl_mm
    plat.deflection_ratio_l_over = round(raw_l_over, 1) if ok_plat else 0.0
    plat.structural_safety_factor = round(raw_struct_sf, 3) if ok_plat else 0.0

    plat_ok = ok_plat
    if not ok_plat or raw_l_over < min_l_over:
        plat_ok = False
        has_struct_hold = True
        violations.append(
            f"Platform {plat.platform_id} deflection ratio (L/{raw_l_over:.2f}) below Mode "
            f"{'B' if is_mode_b else 'A'} limit (L/{min_l_over:.0f})."
        )
    if not ok_plat or raw_struct_sf < min_sf:
        plat_ok = False
        has_struct_hold = True
        violations.append(
            f"Platform {plat.platform_id} structural safety factor ({raw_struct_sf:.4f}x) below Mode "
            f"{'B' if is_mode_b else 'A'} minimum ({min_sf:.1f}x)."
        )
    plat.platform_cleared = plat_ok

    # 2. Scenic flats: NFPA 701 / ASTM E84 / NFPA 140 fire-lane & sandbag ballast tipping
    req_ballast_sf = MODE_B_MIN_BALLAST_SF if is_mode_b else MODE_A_MIN_BALLAST_SF
    if not spec.flats:
        has_fire_hold = True
        violations.append(f"Scene {spec.scene_index} scenic construction has zero flats defined (fail-closed).")
    else:
        for fl in spec.flats:
            raw_req_kg, raw_brace_sf, ok_bal = _compute_flat_brace_sf_raw(
                fl.height_m,
                fl.width_m,
                fl.brace_lever_m,
                fl.draft_velocity_mps,
                fl.provided_ballast_kg,
                req_ballast_sf,
            )
            fl.required_ballast_kg = round(raw_req_kg, 2) if ok_bal else 9999.0
            fl.brace_safety_factor = round(raw_brace_sf, 3) if ok_bal else 0.0

            fl_ok, fl_viols = evaluate_flat_fire_compliance(fl, is_mode_b=is_mode_b)
            fl.flat_fire_cleared = fl_ok and ok_bal
            if not fl.flat_fire_cleared:
                for msg in fl_viols:
                    violations.append(msg)
                    low = msg.lower()
                    if any(k in low for k in ("nfpa", "untreated", "flame_spread", "smoke_developed", "fire-lane", "material")):
                        has_fire_hold = True
                    elif "ballast" in low:
                        has_ballast_hold = True
                    else:
                        has_fire_hold = True

    # 3. Soundstage HVAC thermal load & Mode B silent pre-chill thermal-flywheel acoustics (exact raw checks)
    hv = spec.hvac_thermal
    raw_q_tot, raw_tr_req, raw_delta_t, ok_hvac_phys = _compute_stage_hvac_thermal_physics_raw(
        hv.stage_volume_m3,
        hv.lighting_heat_kw,
        hv.led_wall_heat_kw,
        hv.crew_headcount,
        hv.hvac_off_hold_sec,
    )
    hv.total_heat_load_kw = round(raw_q_tot, 3) if ok_hvac_phys else 999.0
    hv.required_cooling_tons = round(raw_tr_req, 3) if ok_hvac_phys else 999.0
    hv.projected_stage_temp_rise_c = round(raw_delta_t, 4) if ok_hvac_phys else 99.0

    hv_ok = ok_hvac_phys
    hvac_mode = _parse_hvac_mode(hv.hvac_mode)
    max_temp = MODE_B_MAX_STAGE_TEMP_RISE_C if is_mode_b else MODE_A_MAX_STAGE_TEMP_RISE_C
    max_noise = MODE_B_MAX_STAGE_NOISE_DBA if is_mode_b else MODE_A_MAX_STAGE_NOISE_DBA
    inst_tons, ok_inst = _safe_finite_float(hv.installed_cooling_tons)
    noise_dba, ok_noise = _safe_finite_float(hv.stage_noise_dba)
    hold_sec, ok_hold = _safe_finite_float(hv.hvac_off_hold_sec)

    if hvac_mode is None:
        hv_ok = False
        has_hvac_hold = True
        violations.append(f"Scene {spec.scene_index} has unrecognized StageHvacModeEnum (fail-closed).")
    if not ok_hvac_phys or not ok_inst or inst_tons < (raw_tr_req * MIN_HVAC_TR_MARGIN_RATIO):
        hv_ok = False
        has_hvac_hold = True
        violations.append(
            f"Scene {spec.scene_index} installed HVAC ({inst_tons:.2f} TR) below 1.15x required "
            f"cooling capacity ({raw_tr_req * MIN_HVAC_TR_MARGIN_RATIO:.2f} TR)."
        )
    if not ok_hvac_phys or raw_delta_t > max_temp:
        hv_ok = False
        has_hvac_hold = True
        violations.append(
            f"Scene {spec.scene_index} HVAC-off stage temperature rise (+{raw_delta_t:.5f} C) exceeds Mode "
            f"{'B' if is_mode_b else 'A'} limit (+{max_temp:.1f} C)."
        )
    if not ok_noise or noise_dba < 0.0 or noise_dba > max_noise:
        hv_ok = False
        has_hvac_hold = True
        violations.append(
            f"Scene {spec.scene_index} stage HVAC noise ({noise_dba:.2f} dBA) exceeds Mode "
            f"{'B' if is_mode_b else 'A'} ceiling ({max_noise:.1f} dBA)."
        )
    if is_mode_b:
        if not ok_hold or hold_sec < MODE_B_MIN_HVAC_HOLD_SEC:
            hv_ok = False
            has_hvac_hold = True
            violations.append(
                f"Scene {spec.scene_index} Mode B silent thermal-flywheel hold ({hold_sec:.2f}s) "
                f"below {MODE_B_MIN_HVAC_HOLD_SEC:.0f}s continuous oner requirement."
            )
        if hvac_mode == StageHvacModeEnum.HIGH_VELOCITY_UNBAFFLED:
            hv_ok = False
            has_hvac_hold = True
            violations.append(
                f"Scene {spec.scene_index} Mode B forbids high_velocity_unbaffled HVAC."
            )
        elif hvac_mode == StageHvacModeEnum.CONTINUOUS_NC25_ACTIVE and noise_dba > MODE_B_MAX_STAGE_NOISE_DBA:
            hv_ok = False
            has_hvac_hold = True
            violations.append(
                f"Scene {spec.scene_index} Mode B forbids continuous_nc25_active above {MODE_B_MAX_STAGE_NOISE_DBA:.1f} dBA."
            )
    else:
        if hvac_mode == StageHvacModeEnum.HIGH_VELOCITY_UNBAFFLED and _dialogue_or_asmr_active(bible, spec.scene_index):
            hv_ok = False
            has_hvac_hold = True
            violations.append(
                f"Scene {spec.scene_index} forbids high_velocity_unbaffled HVAC during dialogue/ASMR capture."
            )

    hv.hvac_cleared = hv_ok

    if has_fire_hold:
        spec.clearance_status = SetConstructionClearanceEnum.FIRE_MARSHAL_NFPA701_HOLD
    elif has_struct_hold:
        spec.clearance_status = SetConstructionClearanceEnum.STRUCTURAL_DEFLECTION_HOLD
    elif has_ballast_hold:
        spec.clearance_status = SetConstructionClearanceEnum.FLAT_BALLAST_TIPPING_HOLD
    elif has_hvac_hold:
        spec.clearance_status = SetConstructionClearanceEnum.HVAC_THERMAL_ACOUSTIC_HOLD
    else:
        spec.clearance_status = SetConstructionClearanceEnum.CLEARED

    spec.violations = violations
    spec.prompt_token = render_set_construction_prompt_token(spec)
    return spec


def audit_set_construction_scene(
    spec: Optional[SceneSetConstructionSpec],
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
) -> Tuple[bool, List[str]]:
    """Non-mutating fail-closed audit of a SceneSetConstructionSpec recomputing raw physics."""
    if spec is None:
        return False, ["SceneSetConstructionSpec is None (fail-closed)."]
    copy_spec = spec.model_copy(deep=True)
    evaluate_scene_set_construction(copy_spec, is_mode_b=is_mode_b, bible=bible)
    errors = list(copy_spec.violations)
    raw_status = getattr(spec, "clearance_status", SetConstructionClearanceEnum.CLEARED)
    if getattr(raw_status, "value", str(raw_status)).lower() != "cleared":
        msg = f"Scene {spec.scene_index} set_construction clearance_status is '{getattr(raw_status, 'value', raw_status)}'."
        if msg not in errors:
            errors.append(msg)
    return (len(errors) == 0 and copy_spec.clearance_status == SetConstructionClearanceEnum.CLEARED), errors


def heal_set_construction_spec(
    spec: SceneSetConstructionSpec,
    is_mode_b: bool = False,
) -> SceneSetConstructionSpec:
    """Self-heals structural platform stiffness, flat sandbag ballast, NFPA 140 fire lane,
    and stage HVAC cooling/flywheel acoustic mode.

    SECURITY / LIFE-SAFETY INVARIANT: NEVER fabricates `nfpa701_certified=True` or overrides
    `UNTREATED_RAW_FOAM_FABRIC`, `FSI > 25`, `SDI > 450`, or `cert_age_days > 365`.
    `FIRE_MARSHAL_NFPA701_HOLD` remains strictly fail-closed until genuine AHJ certification!
    """
    min_l_over = MODE_B_MIN_DEFLECTION_L_OVER if is_mode_b else MODE_A_MIN_DEFLECTION_L_OVER
    min_sf = MODE_B_MIN_STRUCT_SF if is_mode_b else MODE_A_MIN_STRUCT_SF
    req_bal_sf = MODE_B_MIN_BALLAST_SF if is_mode_b else MODE_A_MIN_BALLAST_SF
    max_temp = MODE_B_MAX_STAGE_TEMP_RISE_C if is_mode_b else MODE_A_MAX_STAGE_TEMP_RISE_C
    max_noise = MODE_B_MAX_STAGE_NOISE_DBA if is_mode_b else MODE_A_MAX_STAGE_NOISE_DBA

    # 1. Heal platform beam stiffness & yield capacity (using exact raw physics)
    plat = spec.platform
    raw_tot_kpa, _, raw_l_over, raw_struct_sf, ok_plat_h = _compute_platform_beam_physics_raw(
        plat.span_m,
        plat.bay_area_m2,
        plat.dead_load_kpa,
        plat.live_load_kpa,
        plat.concentrated_equip_kg,
        plat.beam_ei_nm2,
        plat.beam_yield_moment_nm,
    )
    if ok_plat_h:
        q = max(raw_tot_kpa, 1.0) * 1000.0
        if raw_l_over < min_l_over:
            target_delta_m = plat.span_m / (min_l_over * 1.25)
            req_ei = (5.0 * q * (plat.span_m ** 4)) / (384.0 * max(target_delta_m, 1e-6))
            plat.beam_ei_nm2 = round(max(plat.beam_ei_nm2, req_ei), 1)
        if raw_struct_sf < min_sf:
            m_max = (q * (plat.span_m ** 2)) / 8.0
            req_my = m_max * (min_sf * 1.25)
            plat.beam_yield_moment_nm = round(max(plat.beam_yield_moment_nm, req_my), 1)

    # 2. Heal sandbag ballast (15 kg increments) and NFPA 140 fire-lane width (>= 1.50 m)
    #    LIFE-SAFETY INVARIANT: NEVER fabricate certified flats on empty spec.flats,
    #    and NEVER fabricate nfpa701_certified=True or alter raw foam / FSI / SDI / cert_age_days!
    for fl in list(spec.flats or []):
        raw_req_kg, raw_brace_sf, ok_bal_h = _compute_flat_brace_sf_raw(
            fl.height_m, fl.width_m, fl.brace_lever_m, fl.draft_velocity_mps, fl.provided_ballast_kg, req_bal_sf
        )
        prov_kg_h, ok_prov_h = _safe_finite_float(getattr(fl, "provided_ballast_kg", None))
        if ok_bal_h and (not ok_prov_h or prov_kg_h < raw_req_kg or raw_brace_sf < req_bal_sf):
            bags = math.ceil((raw_req_kg * 1.10) / 15.0)
            fl.provided_ballast_kg = float(max(15.0, bags * 15.0))
        fl_lane_h, ok_lane_h = _safe_finite_float(getattr(fl, "fire_lane_clearance_m", None))
        if not ok_lane_h or fl_lane_h < MIN_FIRE_LANE_CLEARANCE_M:
            fl.fire_lane_clearance_m = 1.50

    # 3. Heal stage HVAC cooling tonnage, flywheel hold duration, and acoustic mode
    hv = spec.hvac_thermal
    hold_sec_h, ok_hold_h = _safe_finite_float(getattr(hv, "hvac_off_hold_sec", None))
    noise_h, ok_noise_h = _safe_finite_float(getattr(hv, "stage_noise_dba", None))
    inst_tons_h, ok_inst_h = _safe_finite_float(getattr(hv, "installed_cooling_tons", None))
    vol_h, ok_vol_h = _safe_finite_float(getattr(hv, "stage_volume_m3", None))
    if is_mode_b:
        hv.hvac_mode = StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20
        hv.hvac_off_hold_sec = max(hold_sec_h if ok_hold_h else 0.0, MODE_B_MIN_HVAC_HOLD_SEC)
        if not ok_noise_h or noise_h < 0.0 or noise_h > max_noise:
            hv.stage_noise_dba = 23.0
    else:
        if hv.hvac_mode == StageHvacModeEnum.HIGH_VELOCITY_UNBAFFLED:
            hv.hvac_mode = StageHvacModeEnum.CONTINUOUS_NC25_ACTIVE
        if not ok_hold_h or hold_sec_h < 0.0:
            hv.hvac_off_hold_sec = 0.0
        if not ok_noise_h or noise_h < 0.0 or noise_h > max_noise:
            hv.stage_noise_dba = 26.0

    q_tot, tr_req, delta_t, ok_hv_h = _compute_stage_hvac_thermal_physics_raw(
        hv.stage_volume_m3,
        hv.lighting_heat_kw,
        hv.led_wall_heat_kw,
        hv.crew_headcount,
        hv.hvac_off_hold_sec,
    )
    if ok_hv_h:
        min_inst = tr_req * MIN_HVAC_TR_MARGIN_RATIO * 1.15
        if not ok_inst_h or inst_tons_h < min_inst:
            hv.installed_cooling_tons = round(max(10.0, min_inst), 1)
        if delta_t > max_temp and q_tot > 0.0:
            req_vol = (q_tot * 1000.0 * max(hv.hvac_off_hold_sec, 1.0)) / (
                STAGE_AIR_DENSITY_KG_M3 * STAGE_AIR_CP_J_KG_K * (max_temp * 0.75)
            )
            hv.stage_volume_m3 = round(max(vol_h if ok_vol_h else 0.0, req_vol), 1)

    return evaluate_scene_set_construction(spec, is_mode_b=is_mode_b)


_LOCAL_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "platform_id": "PLAT-AUTO-TURNTABLE",
        "span_m": 4.0,
        "bay_area_m2": 16.0,
        "dead_load_kpa": 1.0,
        "live_load_kpa": 5.0,
        "concentrated_equip_kg": 600.0,
        "beam_ei_nm2": 1.2e7,
        "beam_yield_moment_nm": 48000.0,
        "material_class": ScenicMaterialClassEnum.CLASS_A_TREATED_LAUAN_STEEL,
        "flat_height_m": 5.4,
        "flat_width_m": 4.0,
        "brace_lever_m": 2.2,
        "draft_velocity_mps": 3.5,
        "provided_ballast_kg": 90.0,
        "flame_spread_index": 10,
        "smoke_developed_index": 85,
        "cert_age_days": 30,
        "fire_lane_clearance_m": 1.60,
        "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
        "stage_volume_m3": 18000.0,
        "lighting_heat_kw": 55.0,
        "led_wall_heat_kw": 40.0,
        "crew_headcount": 42,
        "installed_cooling_tons": 45.0,
        "hvac_off_hold_sec": 45.0,
        "stage_noise_dba": 23.0,
        "flat_count": 2,
    },
    "culinary_asmr": {
        "platform_id": "PLAT-CULINARY-ISLAND",
        "span_m": 3.0,
        "bay_area_m2": 10.0,
        "dead_load_kpa": 0.9,
        "live_load_kpa": 3.5,
        "concentrated_equip_kg": 180.0,
        "beam_ei_nm2": 6.5e6,
        "beam_yield_moment_nm": 32000.0,
        "material_class": ScenicMaterialClassEnum.CLASS_A_TREATED_LAUAN_STEEL,
        "flat_height_m": 4.2,
        "flat_width_m": 3.6,
        "brace_lever_m": 2.0,
        "draft_velocity_mps": 2.5,
        "provided_ballast_kg": 45.0,
        "flame_spread_index": 8,
        "smoke_developed_index": 65,
        "cert_age_days": 25,
        "fire_lane_clearance_m": 1.50,
        "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
        "stage_volume_m3": 4500.0,
        "lighting_heat_kw": 22.0,
        "led_wall_heat_kw": 8.0,
        "crew_headcount": 18,
        "installed_cooling_tons": 20.0,
        "hvac_off_hold_sec": 45.0,
        "stage_noise_dba": 21.5,
        "flat_count": 2,
    },
    "luxury_fashion": {
        "platform_id": "PLAT-RUNWAY-CATWALK",
        "span_m": 3.6,
        "bay_area_m2": 14.0,
        "dead_load_kpa": 0.8,
        "live_load_kpa": 4.0,
        "concentrated_equip_kg": 220.0,
        "beam_ei_nm2": 9.0e6,
        "beam_yield_moment_nm": 36000.0,
        "material_class": ScenicMaterialClassEnum.FLAME_RETARDANT_CYCLORAMA_MUSLIN,
        "flat_height_m": 4.8,
        "flat_width_m": 4.0,
        "brace_lever_m": 2.0,
        "draft_velocity_mps": 3.0,
        "provided_ballast_kg": 60.0,
        "flame_spread_index": 10,
        "smoke_developed_index": 85,
        "cert_age_days": 35,
        "fire_lane_clearance_m": 1.60,
        "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
        "stage_volume_m3": 11000.0,
        "lighting_heat_kw": 38.0,
        "led_wall_heat_kw": 18.0,
        "crew_headcount": 32,
        "installed_cooling_tons": 32.0,
        "hvac_off_hold_sec": 45.0,
        "stage_noise_dba": 23.5,
        "flat_count": 2,
    },
    "kinetic_action": {
        "platform_id": "PLAT-STUNT-JUMPDECK",
        "span_m": 3.6,
        "bay_area_m2": 14.0,
        "dead_load_kpa": 1.1,
        "live_load_kpa": 5.5,
        "concentrated_equip_kg": 450.0,
        "beam_ei_nm2": 1.4e7,
        "beam_yield_moment_nm": 52000.0,
        "material_class": ScenicMaterialClassEnum.ALUMINUM_TRUSS_PLYWOOD_DECK,
        "flat_height_m": 5.0,
        "flat_width_m": 4.0,
        "brace_lever_m": 2.2,
        "draft_velocity_mps": 3.8,
        "provided_ballast_kg": 90.0,
        "flame_spread_index": 14,
        "smoke_developed_index": 120,
        "cert_age_days": 40,
        "fire_lane_clearance_m": 1.65,
        "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
        "stage_volume_m3": 16000.0,
        "lighting_heat_kw": 60.0,
        "led_wall_heat_kw": 35.0,
        "crew_headcount": 45,
        "installed_cooling_tons": 50.0,
        "hvac_off_hold_sec": 45.0,
        "stage_noise_dba": 24.0,
        "flat_count": 2,
    },
    "tech_hardware": {
        "platform_id": "PLAT-CLEANROOM-DECK",
        "span_m": 3.2,
        "bay_area_m2": 12.0,
        "dead_load_kpa": 0.8,
        "live_load_kpa": 4.0,
        "concentrated_equip_kg": 240.0,
        "beam_ei_nm2": 8.5e6,
        "beam_yield_moment_nm": 36000.0,
        "material_class": ScenicMaterialClassEnum.FLAME_RETARDANT_CYCLORAMA_MUSLIN,
        "flat_height_m": 4.5,
        "flat_width_m": 3.6,
        "brace_lever_m": 2.0,
        "draft_velocity_mps": 3.0,
        "provided_ballast_kg": 60.0,
        "flame_spread_index": 10,
        "smoke_developed_index": 90,
        "cert_age_days": 30,
        "fire_lane_clearance_m": 1.55,
        "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
        "stage_volume_m3": 9500.0,
        "lighting_heat_kw": 32.0,
        "led_wall_heat_kw": 30.0,
        "crew_headcount": 26,
        "installed_cooling_tons": 35.0,
        "hvac_off_hold_sec": 45.0,
        "stage_noise_dba": 24.5,
        "flat_count": 2,
    },
    "architectural_sanctuary": {
        "platform_id": "PLAT-SILENT-TRACKING",
        "span_m": 3.4,
        "bay_area_m2": 12.0,
        "dead_load_kpa": 0.9,
        "live_load_kpa": 3.8,
        "concentrated_equip_kg": 200.0,
        "beam_ei_nm2": 9.5e6,
        "beam_yield_moment_nm": 38000.0,
        "material_class": ScenicMaterialClassEnum.ARCHITECTURAL_PLASTER_GYPSUM,
        "flat_height_m": 4.8,
        "flat_width_m": 3.8,
        "brace_lever_m": 2.0,
        "draft_velocity_mps": 2.8,
        "provided_ballast_kg": 60.0,
        "flame_spread_index": 5,
        "smoke_developed_index": 40,
        "cert_age_days": 20,
        "fire_lane_clearance_m": 1.60,
        "hvac_mode": StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20,
        "stage_volume_m3": 10500.0,
        "lighting_heat_kw": 30.0,
        "led_wall_heat_kw": 15.0,
        "crew_headcount": 24,
        "installed_cooling_tons": 28.0,
        "hvac_off_hold_sec": 45.0,
        "stage_noise_dba": 23.0,
        "flat_count": 2,
    },
}


def get_domain_set_construction_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Returns calibrated scenic construction, NFPA 701, and HVAC profile for the commercial domain."""
    try:
        from omni_director import presets as _presets_mod

        fn = getattr(_presets_mod, "get_domain_set_construction_profile", None)
        if callable(fn) and fn is not get_domain_set_construction_profile:
            prof = fn(domain_or_bible)
            if isinstance(prof, dict) and prof:
                merged = dict(_LOCAL_DOMAIN_PROFILES.get(_resolve_domain_str(domain_or_bible), _LOCAL_DOMAIN_PROFILES["tech_hardware"]))
                merged.update(prof)
                return merged
    except Exception:
        pass
    dom = _resolve_domain_str(domain_or_bible)
    return dict(_LOCAL_DOMAIN_PROFILES.get(dom, _LOCAL_DOMAIN_PROFILES["tech_hardware"]))


def _build_default_scene_set_construction_spec(
    scene_index: int,
    profile: Dict[str, Any],
    is_mode_b: bool,
    bible: Optional[MasterProductionBible] = None,
) -> SceneSetConstructionSpec:
    mat_val = _parse_material_class(profile.get("material_class")) or ScenicMaterialClassEnum.CLASS_A_TREATED_LAUAN_STEEL
    hv_mode = _parse_hvac_mode(profile.get("hvac_mode")) or StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20
    if is_mode_b:
        hv_mode = StageHvacModeEnum.PRECHILL_SILENT_FLYWHEEL_NC20

    plat = ScenicPlatformLoadSpec(
        platform_id=f"{profile.get('platform_id', 'PLAT')}-S{scene_index:02d}",
        span_m=float(profile.get("span_m", 3.6)),
        bay_area_m2=float(profile.get("bay_area_m2", 12.0)),
        dead_load_kpa=float(profile.get("dead_load_kpa", 0.9)),
        live_load_kpa=float(profile.get("live_load_kpa", 4.0)),
        concentrated_equip_kg=float(profile.get("concentrated_equip_kg", 250.0)),
        beam_ei_nm2=float(profile.get("beam_ei_nm2", 9.0e6)),
        beam_yield_moment_nm=float(profile.get("beam_yield_moment_nm", 38000.0)),
    )

    flat_count = max(1, int(profile.get("flat_count", 2)))
    flats: List[ScenicFlatFireSpec] = []
    for f_idx in range(1, flat_count + 1):
        flats.append(
            ScenicFlatFireSpec(
                flat_id=f"FLAT-S{scene_index:02d}-{f_idx:02d}",
                material_class=mat_val,
                height_m=float(profile.get("flat_height_m", 4.8)),
                width_m=float(profile.get("flat_width_m", 3.6)),
                brace_lever_m=float(profile.get("brace_lever_m", 2.0)),
                draft_velocity_mps=float(profile.get("draft_velocity_mps", 3.0)),
                provided_ballast_kg=float(profile.get("provided_ballast_kg", 60.0)),
                nfpa701_certified=True,
                flame_spread_index=int(profile.get("flame_spread_index", 10)),
                smoke_developed_index=int(profile.get("smoke_developed_index", 85)),
                cert_age_days=int(profile.get("cert_age_days", 30)),
                fire_lane_clearance_m=float(profile.get("fire_lane_clearance_m", 1.55)),
            )
        )

    light_kw = float(profile.get("lighting_heat_kw", 35.0))
    live_light_kw = _extract_bible_lighting_heat_kw(bible, scene_index)
    if live_light_kw is not None and live_light_kw > 0.0:
        light_kw = max(light_kw, live_light_kw)

    led_kw = float(profile.get("led_wall_heat_kw", 20.0))
    crew_n = int(profile.get("crew_headcount", 28))
    hold_s = max(float(profile.get("hvac_off_hold_sec", 45.0)), MODE_B_MIN_HVAC_HOLD_SEC if is_mode_b else 30.0)
    vol_m3 = float(profile.get("stage_volume_m3", 10000.0))
    _, tr_req, _ = compute_stage_hvac_thermal_physics(vol_m3, light_kw, led_kw, crew_n, hold_s)
    inst_tons = max(float(profile.get("installed_cooling_tons", 35.0)), round(tr_req * 1.30, 1))
    noise_dba = float(profile.get("stage_noise_dba", 23.5))
    if is_mode_b:
        noise_dba = min(noise_dba, 24.5)

    hv = StageHvacThermalSpec(
        hvac_mode=hv_mode,
        stage_volume_m3=vol_m3,
        lighting_heat_kw=light_kw,
        led_wall_heat_kw=led_kw,
        crew_headcount=crew_n,
        installed_cooling_tons=inst_tons,
        hvac_off_hold_sec=hold_s,
        stage_noise_dba=noise_dba,
    )

    spec = SceneSetConstructionSpec(
        scene_index=scene_index,
        platform=plat,
        flats=flats,
        hvac_thermal=hv,
    )
    return evaluate_scene_set_construction(spec, is_mode_b=is_mode_b, bible=bible)


def compile_set_construction_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterSetConstructionManifest:
    """Compiles the MasterSetConstructionManifest across all scenes of a MasterProductionBible."""
    dom = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"
    profile = dict(domain_profile) if isinstance(domain_profile, dict) and domain_profile else get_domain_set_construction_profile(bible)

    scenes = list(getattr(bible, "scenes", None) or [])
    if not scenes:
        project_title = str(getattr(bible, "project_title", "") or "Untitled Project")
        sig_payload = f"{project_title}|{dom}|{mode_label}|0|EMPTY|False"
        token = f"SC-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:8].upper()}"
        empty_manifest = MasterSetConstructionManifest(
            set_construction_token=token,
            project_title=project_title,
            domain_archetype=dom,
            storytelling_mode=mode_label,
            total_flats_count=0,
            min_structural_sf=0.0,
            min_deflection_l_over=0.0,
            total_ballast_kg=0.0,
            peak_hvac_cooling_tons=0.0,
            max_stage_noise_dba=0.0,
            max_stage_temp_rise_c=0.0,
            all_nfpa701_cleared=False,
            all_hvac_cleared=False,
            set_construction_cleared=False,
            open_construction_holds=1,
            clearance_status=SetConstructionClearanceEnum.FIRE_MARSHAL_NFPA701_HOLD,
            violations=["No scenes defined in MasterProductionBible for scenic construction compilation (fail-closed)."],
            scene_specs=[],
        )
        empty_manifest.prompt_token = f"[SET_CONSTRUCTION_MASTER: token={token} flats=0 min_sf=0.00x defl=L/0 ballast=0.0kg hvac=0.0TR noise=0.0dBA nfpa701=False status={SetConstructionClearanceEnum.FIRE_MARSHAL_NFPA701_HOLD.value}]"
        try:
            bible.master_set_construction = empty_manifest
        except Exception:
            pass
        return empty_manifest

    scene_specs: List[SceneSetConstructionSpec] = []
    for idx, sc in enumerate(scenes, start=1):
        sc_num = int(getattr(sc, "scene_index", idx) or idx)
        existing = getattr(sc, "set_construction_spec", None)
        if isinstance(existing, SceneSetConstructionSpec):
            sp = evaluate_scene_set_construction(existing.model_copy(deep=True), is_mode_b=mode_b, bible=bible)
        else:
            sp = _build_default_scene_set_construction_spec(sc_num, profile, mode_b, bible=bible)
        scene_specs.append(sp)
        try:
            sc.set_construction_spec = sp
        except Exception:
            pass

    total_flats = sum(len(s.flats) for s in scene_specs)
    min_sf = min((s.platform.structural_safety_factor for s in scene_specs), default=0.0)
    min_l_over = min((s.platform.deflection_ratio_l_over for s in scene_specs), default=0.0)
    total_ballast = round(sum(f.provided_ballast_kg for s in scene_specs for f in s.flats), 2)
    peak_tons = max((s.hvac_thermal.installed_cooling_tons for s in scene_specs), default=0.0)
    max_noise = max((s.hvac_thermal.stage_noise_dba for s in scene_specs), default=0.0)
    max_temp = max((s.hvac_thermal.projected_stage_temp_rise_c for s in scene_specs), default=0.0)

    all_nfpa = all(
        bool(s.flats) and all(_is_flat_nfpa701_clean(f) for f in s.flats)
        for s in scene_specs
    )
    all_hvac = all(s.hvac_thermal.hvac_cleared for s in scene_specs)

    violations: List[str] = []
    open_holds = 0
    for s in scene_specs:
        if s.clearance_status != SetConstructionClearanceEnum.CLEARED:
            open_holds += 1
        violations.extend(s.violations)

    statuses = {s.clearance_status for s in scene_specs}
    if SetConstructionClearanceEnum.FIRE_MARSHAL_NFPA701_HOLD in statuses:
        overall_status = SetConstructionClearanceEnum.FIRE_MARSHAL_NFPA701_HOLD
    elif SetConstructionClearanceEnum.STRUCTURAL_DEFLECTION_HOLD in statuses:
        overall_status = SetConstructionClearanceEnum.STRUCTURAL_DEFLECTION_HOLD
    elif SetConstructionClearanceEnum.FLAT_BALLAST_TIPPING_HOLD in statuses:
        overall_status = SetConstructionClearanceEnum.FLAT_BALLAST_TIPPING_HOLD
    elif SetConstructionClearanceEnum.HVAC_THERMAL_ACOUSTIC_HOLD in statuses:
        overall_status = SetConstructionClearanceEnum.HVAC_THERMAL_ACOUSTIC_HOLD
    else:
        overall_status = SetConstructionClearanceEnum.CLEARED

    cleared = overall_status == SetConstructionClearanceEnum.CLEARED and open_holds == 0 and all_nfpa and all_hvac
    proj_title = str(getattr(bible, "project_title", "") or "Commercial Production")
    tok_seed = f"{proj_title}|{dom}|{mode_label}|{len(scene_specs)}|{total_flats}|{min_sf:.2f}|{peak_tons:.1f}"
    token = f"SC-{hashlib.sha256(tok_seed.encode('utf-8')).hexdigest()[:8].upper()}"

    master_prompt_token = (
        f"[SET_CONSTRUCTION_MASTER: token={token} flats={total_flats} "
        f"min_sf={min_sf:.2f}x defl=L/{min_l_over:.0f} ballast={total_ballast:.1f}kg "
        f"hvac={peak_tons:.1f}TR noise={max_noise:.1f}dBA nfpa701={all_nfpa} status={overall_status.value}]"
    )

    manifest = MasterSetConstructionManifest(
        set_construction_token=token,
        project_title=proj_title,
        domain_archetype=dom,
        storytelling_mode=mode_label,
        total_flats_count=total_flats,
        min_structural_sf=round(min_sf, 3),
        min_deflection_l_over=round(min_l_over, 1),
        total_ballast_kg=total_ballast,
        peak_hvac_cooling_tons=round(peak_tons, 2),
        max_stage_noise_dba=round(max_noise, 2),
        max_stage_temp_rise_c=round(max_temp, 4),
        all_nfpa701_cleared=all_nfpa,
        all_hvac_cleared=all_hvac,
        set_construction_cleared=cleared,
        open_construction_holds=open_holds,
        clearance_status=overall_status,
        violations=violations,
        scene_specs=scene_specs,
        prompt_token=master_prompt_token,
    )

    try:
        bible.master_set_construction = manifest
    except Exception:
        pass

    return manifest


synthesize_set_construction_manifest = compile_set_construction_manifest


def _resolve_manifest(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    manifest: Optional[MasterSetConstructionManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterSetConstructionManifest:
    if manifest is not None:
        return manifest
    if isinstance(bible_or_manifest, MasterSetConstructionManifest):
        return bible_or_manifest
    existing = getattr(bible_or_manifest, "master_set_construction", None)
    if isinstance(existing, MasterSetConstructionManifest) and existing.scene_specs:
        return existing
    return compile_set_construction_manifest(bible_or_manifest, domain_profile=domain_profile)


def get_set_construction_telemetry_metrics(
    bible_or_manifest: Any,
) -> Dict[str, Any]:
    """Extracts the 8 zero-leak telemetry SAFE_KEYS for PM-FEAT-074."""
    m: Optional[MasterSetConstructionManifest] = None
    if isinstance(bible_or_manifest, MasterSetConstructionManifest):
        m = bible_or_manifest
    elif bible_or_manifest is not None:
        m = getattr(bible_or_manifest, "master_set_construction", None)

    if m is None:
        return {
            "set_construction_token": "",
            "scenic_min_struct_sf": 0.0,
            "scenic_max_deflection_ratio": 0.0,
            "scenic_total_ballast_kg": 0.0,
            "scenic_hvac_cooling_tons": 0.0,
            "scenic_stage_noise_dba": 0.0,
            "scenic_nfpa701_cleared": False,
            "set_construction_cleared": False,
        }

    sf, ok_sf = _safe_finite_float(getattr(m, "min_structural_sf", 0.0))
    defl, ok_df = _safe_finite_float(getattr(m, "min_deflection_l_over", 0.0))
    bal, ok_bl = _safe_finite_float(getattr(m, "total_ballast_kg", 0.0))
    tons, ok_tn = _safe_finite_float(getattr(m, "peak_hvac_cooling_tons", 0.0))
    noise, ok_ns = _safe_finite_float(getattr(m, "max_stage_noise_dba", 99.0))
    nfpa_ok = bool(getattr(m, "all_nfpa701_cleared", False))
    cleared = bool(getattr(m, "set_construction_cleared", False)) and ok_sf and ok_df and ok_ns and nfpa_ok

    return {
        "set_construction_token": str(getattr(m, "set_construction_token", "") or "").strip(),
        "scenic_min_struct_sf": round(sf, 3) if ok_sf else 0.0,
        "scenic_max_deflection_ratio": round(defl, 1) if ok_df else 0.0,
        "scenic_total_ballast_kg": round(bal, 2) if ok_bl else 0.0,
        "scenic_hvac_cooling_tons": round(tons, 2) if ok_tn else 0.0,
        "scenic_stage_noise_dba": round(noise, 2) if ok_ns else 99.0,
        "scenic_nfpa701_cleared": nfpa_ok,
        "set_construction_cleared": cleared,
    }


def compile_set_construction_json(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    manifest: Optional[MasterSetConstructionManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    m = _resolve_manifest(bible_or_manifest, manifest=manifest, domain_profile=domain_profile)
    return m.model_dump_json(indent=2)


def compile_scenic_platform_flat_loads_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    manifest: Optional[MasterSetConstructionManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    m = _resolve_manifest(bible_or_manifest, manifest=manifest, domain_profile=domain_profile)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "Scene Index",
            "Platform ID",
            "Span (m)",
            "Bay Area (m2)",
            "Total Load (kPa)",
            "Deflection (mm)",
            "Stiffness Ratio (L/d)",
            "Structural SF",
            "Platform Cleared",
            "Flat ID",
            "Material Class",
            "Flat HxW (m)",
            "Draft Velocity (m/s)",
            "Provided Ballast (kg)",
            "Required Ballast (kg)",
            "Brace SF",
            "Scene Status",
        ]
    )
    for s in m.scene_specs:
        p = s.platform
        flats = s.flats or [None]
        for fl in flats:
            writer.writerow(
                [
                    neutralize_csv_cell(s.scene_index),
                    neutralize_csv_cell(p.platform_id),
                    neutralize_csv_cell(round(p.span_m, 2)),
                    neutralize_csv_cell(round(p.bay_area_m2, 2)),
                    neutralize_csv_cell(round(p.total_load_kpa, 3)),
                    neutralize_csv_cell(round(p.bending_deflection_mm, 3)),
                    neutralize_csv_cell(round(p.deflection_ratio_l_over, 1)),
                    neutralize_csv_cell(round(p.structural_safety_factor, 3)),
                    neutralize_csv_cell(p.platform_cleared),
                    neutralize_csv_cell(fl.flat_id if fl else "NONE"),
                    neutralize_csv_cell(fl.material_class.value if fl else "none"),
                    neutralize_csv_cell(f"{fl.height_m:.1f}x{fl.width_m:.1f}" if fl else "0x0"),
                    neutralize_csv_cell(round(fl.draft_velocity_mps, 2) if fl else 0.0),
                    neutralize_csv_cell(round(fl.provided_ballast_kg, 2) if fl else 0.0),
                    neutralize_csv_cell(round(fl.required_ballast_kg, 2) if fl else 0.0),
                    neutralize_csv_cell(round(fl.brace_safety_factor, 3) if fl else 0.0),
                    neutralize_csv_cell(s.clearance_status.value),
                ]
            )
    return out.getvalue()


def compile_nfpa701_hvac_thermal_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    manifest: Optional[MasterSetConstructionManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    m = _resolve_manifest(bible_or_manifest, manifest=manifest, domain_profile=domain_profile)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "Scene Index",
            "Flat ID",
            "Material Class",
            "NFPA 701 Certified",
            "Flame Spread Index",
            "Smoke Developed Index",
            "Cert Age (days)",
            "Fire Lane (m)",
            "Flat Fire Cleared",
            "HVAC Mode",
            "Stage Volume (m3)",
            "Total Heat (kW)",
            "Required TR",
            "Installed TR",
            "HVAC-Off Hold (s)",
            "Projected Temp Rise (C)",
            "Stage Noise (dBA)",
            "HVAC Cleared",
            "Scene Status",
        ]
    )
    for s in m.scene_specs:
        hv = s.hvac_thermal
        flats = s.flats or [None]
        for fl in flats:
            writer.writerow(
                [
                    neutralize_csv_cell(s.scene_index),
                    neutralize_csv_cell(fl.flat_id if fl else "NONE"),
                    neutralize_csv_cell(fl.material_class.value if fl else "none"),
                    neutralize_csv_cell(fl.nfpa701_certified if fl else False),
                    neutralize_csv_cell(fl.flame_spread_index if fl else 999),
                    neutralize_csv_cell(fl.smoke_developed_index if fl else 999),
                    neutralize_csv_cell(fl.cert_age_days if fl else 999),
                    neutralize_csv_cell(round(fl.fire_lane_clearance_m, 2) if fl else 0.0),
                    neutralize_csv_cell(fl.flat_fire_cleared if fl else False),
                    neutralize_csv_cell(hv.hvac_mode.value),
                    neutralize_csv_cell(round(hv.stage_volume_m3, 1)),
                    neutralize_csv_cell(round(hv.total_heat_load_kw, 3)),
                    neutralize_csv_cell(round(hv.required_cooling_tons, 3)),
                    neutralize_csv_cell(round(hv.installed_cooling_tons, 2)),
                    neutralize_csv_cell(round(hv.hvac_off_hold_sec, 1)),
                    neutralize_csv_cell(round(hv.projected_stage_temp_rise_c, 4)),
                    neutralize_csv_cell(round(hv.stage_noise_dba, 2)),
                    neutralize_csv_cell(hv.hvac_cleared),
                    neutralize_csv_cell(s.clearance_status.value),
                ]
            )
    return out.getvalue()


def compile_construction_coordinator_brief_md(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    manifest: Optional[MasterSetConstructionManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    m = _resolve_manifest(bible_or_manifest, manifest=manifest, domain_profile=domain_profile)
    lines = [
        f"# Construction Coordinator, NFPA 701 Fire-Marshal & Stage HVAC Brief — {m.project_title}",
        "",
        f"- **Manifest Token**: `{m.set_construction_token}`",
        f"- **Domain Archetype**: `{m.domain_archetype}` (Mode `{m.storytelling_mode}`)",
        f"- **Total Scenic Flats**: `{m.total_flats_count}` (Total Sandbag Ballast: `{m.total_ballast_kg:.1f} kg`)",
        f"- **Min Platform Structural Safety Factor**: `{m.min_structural_sf:.2f}x` (Mode A >= `{MODE_A_MIN_STRUCT_SF:.1f}x`, Mode B >= `{MODE_B_MIN_STRUCT_SF:.1f}x`)",
        f"- **Min Platform Stiffness Ratio**: `L/{m.min_deflection_l_over:.0f}` (Mode A >= `L/{MODE_A_MIN_DEFLECTION_L_OVER:.0f}`, Mode B >= `L/{MODE_B_MIN_DEFLECTION_L_OVER:.0f}`)",
        f"- **Peak Stage HVAC Capacity**: `{m.peak_hvac_cooling_tons:.1f} TR` (Max Noise: `{m.max_stage_noise_dba:.1f} dBA`, Max Hold ΔT: `+{m.max_stage_temp_rise_c:.2f} °C`)",
        f"- **NFPA 701 / NFPA 140 Cleared**: `{m.all_nfpa701_cleared}` | **HVAC Cleared**: `{m.all_hvac_cleared}`",
        f"- **Clearance Status**: `{m.clearance_status.value}` (Cleared: `{m.set_construction_cleared}`, Open Holds: `{m.open_construction_holds}`)",
        "",
        "## Scene Scenic Structural, Fire-Marshal & HVAC Summary",
        "| Scene | Platform | Deflection | Struct SF | Flats | Ballast (kg) | HVAC Mode | Installed TR | Noise (dBA) | Hold ΔT (°C) | Status |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in m.scene_specs:
        p = s.platform
        hv = s.hvac_thermal
        bal = sum(f.provided_ballast_kg for f in s.flats)
        lines.append(
            f"| {s.scene_index} | `{p.platform_id}` | `L/{p.deflection_ratio_l_over:.0f}` ({p.bending_deflection_mm:.2f}mm) | "
            f"{p.structural_safety_factor:.2f}x | {len(s.flats)} | {bal:.1f} | `{hv.hvac_mode.value}` | "
            f"{hv.installed_cooling_tons:.1f} | {hv.stage_noise_dba:.1f} | +{hv.projected_stage_temp_rise_c:.2f} | "
            f"`{s.clearance_status.value}` |"
        )
    if m.violations:
        lines.extend(["", "## Scenic Construction, Fire-Marshal & HVAC Violations (Fail-Closed)"])
        for v in m.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def _resolve_export_path(output_dir: Union[str, Path], default_filename: str) -> Path:
    p = Path(output_dir)
    if p.suffix.lower() in (".json", ".csv", ".md") and not p.is_dir():
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    p.mkdir(parents=True, exist_ok=True)
    return p / default_filename


def export_set_construction_json(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterSetConstructionManifest] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "set_construction_manifest.json")
    path.write_text(
        compile_set_construction_json(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return path


export_set_construction_manifest_json = export_set_construction_json


def export_scenic_platform_flat_loads_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterSetConstructionManifest] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "scenic_platform_flat_loads.csv")
    path.write_text(
        compile_scenic_platform_flat_loads_csv(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return path


def export_nfpa701_hvac_thermal_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterSetConstructionManifest] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "nfpa701_hvac_thermal_audit.csv")
    path.write_text(
        compile_nfpa701_hvac_thermal_csv(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return path


def export_construction_coordinator_brief_md(
    bible_or_manifest: Union[MasterProductionBible, MasterSetConstructionManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterSetConstructionManifest] = None,
) -> Path:
    path = _resolve_export_path(output_dir, "construction_coordinator_brief.md")
    path.write_text(
        compile_construction_coordinator_brief_md(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return path


def export_set_construction_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterSetConstructionManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-074 scenic construction, fire-marshal, and HVAC artifacts to `output_dir`."""
    m = _resolve_manifest(bible, manifest=manifest, domain_profile=domain_profile)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    return {
        "set_construction_json": str(
            export_set_construction_json(bible, out / "set_construction_manifest.json", manifest=m)
        ),
        "scenic_structural_csv": str(
            export_scenic_platform_flat_loads_csv(bible, out / "scenic_platform_flat_loads.csv", manifest=m)
        ),
        "nfpa_hvac_csv": str(
            export_nfpa701_hvac_thermal_csv(bible, out / "nfpa701_hvac_thermal_audit.csv", manifest=m)
        ),
        "construction_brief_md": str(
            export_construction_coordinator_brief_md(bible, out / "construction_coordinator_brief.md", manifest=m)
        ),
    }


__all__ = [
    "GRAVITY_MPS2",
    "AIR_DENSITY_KG_M3",
    "DRAFT_DRAG_COEFF",
    "STAGE_AIR_DENSITY_KG_M3",
    "STAGE_AIR_CP_J_KG_K",
    "CREW_HEAT_KW_PER_PERSON",
    "KW_PER_COOLING_TON",
    "MIN_FLAT_BALLAST_FLOOR_KG",
    "MODE_A_MIN_DEFLECTION_L_OVER",
    "MODE_B_MIN_DEFLECTION_L_OVER",
    "MODE_A_MIN_STRUCT_SF",
    "MODE_B_MIN_STRUCT_SF",
    "MODE_A_MIN_BALLAST_SF",
    "MODE_B_MIN_BALLAST_SF",
    "MIN_FIRE_LANE_CLEARANCE_M",
    "MAX_NFPA701_FSI",
    "MAX_NFPA701_SDI",
    "MAX_NFPA701_CERT_AGE_DAYS",
    "MIN_HVAC_TR_MARGIN_RATIO",
    "MODE_A_MAX_STAGE_TEMP_RISE_C",
    "MODE_B_MAX_STAGE_TEMP_RISE_C",
    "MODE_A_MAX_STAGE_NOISE_DBA",
    "MODE_B_MAX_STAGE_NOISE_DBA",
    "MODE_B_MIN_HVAC_HOLD_SEC",
    "ScenicMaterialClassEnum",
    "StageHvacModeEnum",
    "SetConstructionClearanceEnum",
    "ScenicPlatformLoadSpec",
    "ScenicFlatFireSpec",
    "StageHvacThermalSpec",
    "SceneSetConstructionSpec",
    "MasterSetConstructionManifest",
    "compute_platform_beam_physics",
    "compute_flat_brace_ballast_kg",
    "evaluate_flat_fire_compliance",
    "compute_stage_hvac_thermal_physics",
    "render_set_construction_prompt_token",
    "format_set_construction_token",
    "evaluate_scene_set_construction",
    "audit_set_construction_scene",
    "heal_set_construction_spec",
    "get_domain_set_construction_profile",
    "compile_set_construction_manifest",
    "synthesize_set_construction_manifest",
    "get_set_construction_telemetry_metrics",
    "compile_set_construction_json",
    "compile_scenic_platform_flat_loads_csv",
    "compile_nfpa701_hvac_thermal_csv",
    "compile_construction_coordinator_brief_md",
    "export_set_construction_json",
    "export_set_construction_manifest_json",
    "export_scenic_platform_flat_loads_csv",
    "export_nfpa701_hvac_thermal_csv",
    "export_construction_coordinator_brief_md",
    "export_set_construction_bundle",
]
