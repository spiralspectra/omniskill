"""PM-FEAT-073: Precision Grip, Telescoping Crane (Technocrane), Dolly Track & Stabilized Remote Head Structural Physics Engine.

Deterministic crane tip-over overturning/restoring moment equilibrium (including wind gust &
lateral slew inertial loads), outrigger ground-bearing pressure & floor-class utilization,
Euler-Bernoulli cantilever boom tip sag, single-DOF viscous-damped vibration isolation
transmissibility with resonance-band exclusion ([0.75, 1.35]), Mode A vs Mode B rig/head/
acoustic/track-level invariants, fail-closed self-healing (never overriding severe wind > 18 m/s),
telemetry metrics, and formula-neutralized Key Grip production exports.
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
    CraneBoomStabilitySpec,
    DollyStabilizedHeadSpec,
    FloorSurfaceClassEnum,
    GripCraneClearanceEnum,
    GripSupportSystemEnum,
    MasterGripCraneManifest,
    MasterProductionBible,
    SceneGripCraneSpec,
    StabilizedHeadTypeEnum,
    StorytellingMode,
    neutralize_csv_cell,
)

GRAVITY_MPS2 = 9.80665
AIR_DENSITY_KG_M3 = 1.225
BOOM_DRAG_COEFF = 1.2
BOOM_WIND_AREA_PER_M = 0.22
OUTRIGGER_DYNAMIC_LOAD_FACTOR = 1.25

MODE_A_MIN_TIP_OVER_SF = 2.0
MODE_B_MIN_TIP_OVER_SF = 2.5
MODE_A_MAX_FLOOR_UTIL_PCT = 95.0
MODE_B_MAX_FLOOR_UTIL_PCT = 80.0
MODE_A_MAX_BOOM_SAG_MM = 15.0
MODE_B_MAX_BOOM_SAG_MM = 8.0
MODE_A_MAX_HEAD_UTIL_PCT = 90.0
MODE_B_MAX_HEAD_UTIL_PCT = 80.0
MODE_A_MAX_TRANSMISSIBILITY = 0.35
MODE_B_MAX_TRANSMISSIBILITY = 0.20
MODE_A_MAX_TRACK_LEVEL_MM_M = 1.0
MODE_B_MAX_TRACK_LEVEL_MM_M = 0.5
MODE_A_MAX_HEAD_DBA = 34.0
MODE_B_MAX_HEAD_DBA = 28.0
RESONANCE_BAND_MIN = 0.75
RESONANCE_BAND_MAX = 1.35
MAX_SAFE_WIND_GUST_MPS = 18.0

MODE_B_FORBIDDEN_SUPPORTS = frozenset(
    {
        GripSupportSystemEnum.UNBRACED_PNEUMATIC_DOLLY,
    }
)
MODE_B_FORBIDDEN_HEADS = frozenset(
    {
        StabilizedHeadTypeEnum.NON_STABILIZED_FLUID_HEAD,
    }
)

FLOOR_SURFACE_ALLOWABLE_KPA: Dict[FloorSurfaceClassEnum, float] = {
    FloorSurfaceClassEnum.HISTORIC_MARBLE_WOOD_120KPA: 120.0,
    FloorSurfaceClassEnum.SOUNDSTAGE_STEEL_GRID_250KPA: 250.0,
    FloorSurfaceClassEnum.ASPHALT_TARMAC_400KPA: 400.0,
    FloorSurfaceClassEnum.REINFORCED_CONCRETE_600KPA: 600.0,
}

# Backwards-compatible internal alias to canonical schema CSV sanitizer
_neutralize_csv_cell = neutralize_csv_cell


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


def _resolve_domain_str(bible: MasterProductionBible) -> str:
    domain = getattr(bible, "domain_archetype", None) or "automotive_robotics"
    return domain.value if hasattr(domain, "value") else str(domain)


_MODE_B_ONER_WORD_RE = re.compile(r"\bONER\b")


def _is_mode_b(bible_or_mode: Any) -> bool:
    """Detects Mode B from a MasterProductionBible, StorytellingMode enum, or string without substring false positives."""
    if bible_or_mode is None or isinstance(bible_or_mode, bool):
        return False
    mode = (
        getattr(bible_or_mode, "storytelling_mode", bible_or_mode)
        if hasattr(bible_or_mode, "storytelling_mode")
        else bible_or_mode
    )
    if mode is None or isinstance(mode, bool):
        return False
    if mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN:
        return True
    raw_val = getattr(mode, "value", mode)
    if not isinstance(raw_val, str):
        return False
    mode_str = raw_val.strip().upper()
    return (
        mode_str in ("B", "MODE_B", "MODE B")
        or "MODE B" in mode_str
        or "MODE_B" in mode_str
        or "CONTINUOUS_CHAIN" in mode_str
        or "CONTINUOUS" in mode_str
        or "EXTENSION" in mode_str
        or bool(_MODE_B_ONER_WORD_RE.search(mode_str))
    )


def _parse_support_enum(val: Any) -> Optional[GripSupportSystemEnum]:
    if isinstance(val, GripSupportSystemEnum):
        return val
    if isinstance(val, str):
        try:
            return GripSupportSystemEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _parse_head_enum(val: Any) -> Optional[StabilizedHeadTypeEnum]:
    if isinstance(val, StabilizedHeadTypeEnum):
        return val
    if isinstance(val, str):
        try:
            return StabilizedHeadTypeEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _parse_floor_enum(val: Any) -> Optional[FloorSurfaceClassEnum]:
    if isinstance(val, FloorSurfaceClassEnum):
        return val
    if isinstance(val, str):
        try:
            return FloorSurfaceClassEnum(val.strip().lower())
        except ValueError:
            return None
    return None


def _compute_crane_tip_stability_raw(
    boom_extension_m: float,
    rear_lever_arm_m: float,
    camera_head_mass_kg: float,
    boom_mass_kg: float,
    counterweight_kg: float,
    chassis_mass_kg: float,
    outrigger_span_m: float,
    wind_gust_mps: float = 0.0,
    lateral_slew_accel_mps2: float = 0.0,
) -> Tuple[float, float, float, bool]:
    """Raw unrounded crane tip-over overturning/restoring moments (N*m) and safety factor."""
    ext, ok_ext = _safe_finite_float(boom_extension_m)
    rear, ok_rear = _safe_finite_float(rear_lever_arm_m)
    cam, ok_cam = _safe_finite_float(camera_head_mass_kg)
    boom, ok_boom = _safe_finite_float(boom_mass_kg)
    cw, ok_cw = _safe_finite_float(counterweight_kg)
    chas, ok_chas = _safe_finite_float(chassis_mass_kg)
    span, ok_span = _safe_finite_float(outrigger_span_m)
    wind, ok_wind = _safe_finite_float(wind_gust_mps)
    slew, ok_slew = _safe_finite_float(lateral_slew_accel_mps2)

    if not all((ok_ext, ok_rear, ok_cam, ok_boom, ok_cw, ok_chas, ok_span, ok_wind, ok_slew)):
        return 999999.0, 0.0, 0.0, False
    if (
        ext <= 0.0
        or rear <= 0.0
        or cam <= 0.0
        or boom < 0.0
        or cw < 0.0
        or chas <= 0.0
        or span <= 0.0
        or wind < 0.0
        or slew < 0.0
    ):
        return 999999.0, 0.0, 0.0, False

    half_span = span / 2.0
    k_dyn = 1.0 + (slew / GRAVITY_MPS2)
    m_grav = GRAVITY_MPS2 * k_dyn * (cam * ext + 0.5 * boom * ext)
    proj_area_m2 = BOOM_WIND_AREA_PER_M * ext + 0.35
    m_wind = 0.5 * AIR_DENSITY_KG_M3 * BOOM_DRAG_COEFF * (wind * wind) * proj_area_m2 * (0.5 * ext)
    overturning_nm = m_grav + m_wind
    restoring_nm = GRAVITY_MPS2 * (cw * (rear + half_span) + chas * half_span)

    if not (math.isfinite(overturning_nm) and math.isfinite(restoring_nm)) or overturning_nm <= 0.0:
        return 999999.0, 0.0, 0.0, False

    sf = restoring_nm / overturning_nm
    if not math.isfinite(sf) or sf < 0.0:
        return 999999.0, 0.0, 0.0, False
    return overturning_nm, restoring_nm, sf, True


def compute_crane_tip_stability(
    boom_extension_m: float,
    rear_lever_arm_m: float,
    camera_head_mass_kg: float,
    boom_mass_kg: float,
    counterweight_kg: float,
    chassis_mass_kg: float,
    outrigger_span_m: float,
    wind_gust_mps: float = 0.0,
    lateral_slew_accel_mps2: float = 0.0,
) -> Tuple[float, float, float]:
    """Computes (overturning_moment_nm, restoring_moment_nm, tip_over_safety_factor).

    Fail-closed to (999999.0, 0.0, 0.0) on None, bool, NaN, +/-Inf, or invalid physical bounds.
    """
    ot, res, sf, ok = _compute_crane_tip_stability_raw(
        boom_extension_m=boom_extension_m,
        rear_lever_arm_m=rear_lever_arm_m,
        camera_head_mass_kg=camera_head_mass_kg,
        boom_mass_kg=boom_mass_kg,
        counterweight_kg=counterweight_kg,
        chassis_mass_kg=chassis_mass_kg,
        outrigger_span_m=outrigger_span_m,
        wind_gust_mps=wind_gust_mps,
        lateral_slew_accel_mps2=lateral_slew_accel_mps2,
    )
    if not ok:
        return 999999.0, 0.0, 0.0
    return round(ot, 2), round(res, 2), round(sf, 3)


def _compute_outrigger_ground_pressure_raw(
    chassis_mass_kg: float,
    boom_mass_kg: float,
    counterweight_kg: float,
    camera_head_mass_kg: float,
    outrigger_pad_count: int,
    outrigger_pad_area_m2: float,
    floor_allowable_kpa: float,
) -> Tuple[float, float, bool]:
    """Raw unrounded outrigger ground bearing pressure (kPa) and floor utilization (%)."""
    chas, ok_chas = _safe_finite_float(chassis_mass_kg)
    boom, ok_boom = _safe_finite_float(boom_mass_kg)
    cw, ok_cw = _safe_finite_float(counterweight_kg)
    cam, ok_cam = _safe_finite_float(camera_head_mass_kg)
    pads, ok_pads = _safe_int(outrigger_pad_count, min_val=1)
    area, ok_area = _safe_finite_float(outrigger_pad_area_m2)
    allow, ok_allow = _safe_finite_float(floor_allowable_kpa)

    if not all((ok_chas, ok_boom, ok_cw, ok_cam, ok_pads, ok_area, ok_allow)):
        return 9999.0, 9999.0, False
    if chas <= 0.0 or boom < 0.0 or cw < 0.0 or cam <= 0.0 or area <= 0.0 or allow <= 0.0:
        return 9999.0, 9999.0, False

    total_mass_kg = chas + boom + cw + cam
    total_area_m2 = float(pads) * area
    ground_kpa = ((total_mass_kg * GRAVITY_MPS2 * OUTRIGGER_DYNAMIC_LOAD_FACTOR) / total_area_m2) / 1000.0
    util_pct = (ground_kpa / allow) * 100.0
    if not (math.isfinite(ground_kpa) and math.isfinite(util_pct)) or ground_kpa < 0.0 or util_pct < 0.0:
        return 9999.0, 9999.0, False
    return ground_kpa, util_pct, True


def compute_outrigger_ground_pressure_kpa(
    chassis_mass_kg: float,
    boom_mass_kg: float,
    counterweight_kg: float,
    camera_head_mass_kg: float,
    outrigger_pad_count: int,
    outrigger_pad_area_m2: float,
    floor_allowable_kpa: float,
) -> Tuple[float, float]:
    """Computes (ground_bearing_kpa, floor_utilization_pct).

    Fail-closed to (9999.0, 9999.0) on None, bool, NaN, +/-Inf, or non-positive bounds.
    """
    gnd, util, ok = _compute_outrigger_ground_pressure_raw(
        chassis_mass_kg=chassis_mass_kg,
        boom_mass_kg=boom_mass_kg,
        counterweight_kg=counterweight_kg,
        camera_head_mass_kg=camera_head_mass_kg,
        outrigger_pad_count=outrigger_pad_count,
        outrigger_pad_area_m2=outrigger_pad_area_m2,
        floor_allowable_kpa=floor_allowable_kpa,
    )
    if not ok:
        return 9999.0, 9999.0
    return round(gnd, 2), round(util, 2)


def _compute_boom_tip_sag_raw(
    camera_head_mass_kg: float,
    boom_extension_m: float,
    boom_ei_nm2: float,
) -> Tuple[float, bool]:
    """Raw unrounded Euler-Bernoulli cantilever boom tip sag (mm)."""
    cam, ok_cam = _safe_finite_float(camera_head_mass_kg)
    ext, ok_ext = _safe_finite_float(boom_extension_m)
    ei, ok_ei = _safe_finite_float(boom_ei_nm2)

    if not all((ok_cam, ok_ext, ok_ei)) or cam <= 0.0 or ext <= 0.0 or ei <= 0.0:
        return 999.0, False

    sag_mm = ((cam * GRAVITY_MPS2 * (ext ** 3)) / (3.0 * ei)) * 1000.0
    if not math.isfinite(sag_mm) or sag_mm < 0.0:
        return 999.0, False
    return sag_mm, True


def compute_boom_tip_sag_mm(
    camera_head_mass_kg: float,
    boom_extension_m: float,
    boom_ei_nm2: float,
) -> float:
    """Computes Euler-Bernoulli cantilever boom tip deflection in millimeters: delta = (P * L^3) / (3 * E * I).

    Fail-closed to 999.0 mm on None, bool, NaN, +/-Inf, or non-positive inputs.
    """
    sag, ok = _compute_boom_tip_sag_raw(camera_head_mass_kg, boom_extension_m, boom_ei_nm2)
    if not ok:
        return 999.0
    return round(sag, 3)


def _compute_vibration_transmissibility_raw(
    isolator_natural_freq_hz: float,
    excitation_freq_hz: float,
    damping_ratio_zeta: float,
) -> Tuple[float, bool, bool]:
    """Raw unrounded SDOF viscous-damped vibration transmissibility and resonance-band check."""
    fn, ok_fn = _safe_finite_float(isolator_natural_freq_hz)
    fe, ok_fe = _safe_finite_float(excitation_freq_hz)
    zeta, ok_z = _safe_finite_float(damping_ratio_zeta)

    if not all((ok_fn, ok_fe, ok_z)) or fn <= 0.0 or fe <= 0.0 or zeta < 0.0:
        return 99.0, True, False

    r = fe / fn
    if not math.isfinite(r) or r <= 0.0:
        return 99.0, True, False

    in_res = RESONANCE_BAND_MIN <= r <= RESONANCE_BAND_MAX
    two_z_r = 2.0 * zeta * r
    num = 1.0 + (two_z_r * two_z_r)
    den = ((1.0 - (r * r)) ** 2) + (two_z_r * two_z_r)
    if not (math.isfinite(num) and math.isfinite(den)) or den <= 1e-12:
        return 99.0, True, False

    tr = math.sqrt(num / den)
    if not math.isfinite(tr) or tr < 0.0:
        return 99.0, True, False
    return tr, in_res, True


def compute_vibration_transmissibility(
    isolator_natural_freq_hz: float,
    excitation_freq_hz: float,
    damping_ratio_zeta: float,
) -> Tuple[float, bool]:
    """Computes (vibration_transmissibility, in_resonance_band) for SDOF damped isolator.

    Fail-closed to (99.0, True) on None, bool, NaN, +/-Inf, non-positive freq, or undamped resonance.
    """
    tr, in_res, ok = _compute_vibration_transmissibility_raw(
        isolator_natural_freq_hz=isolator_natural_freq_hz,
        excitation_freq_hz=excitation_freq_hz,
        damping_ratio_zeta=damping_ratio_zeta,
    )
    if not ok:
        return 99.0, True
    return round(tr, 4), in_res


def _extract_wind_from_met_scene(sc_met: Any, out: List[float]) -> None:
    """Extracts non-negative finite wind speeds from SceneMeteorologicalSpec.microclimate and top-level fallbacks."""
    if sc_met is None:
        return
    mc = getattr(sc_met, "microclimate", None)
    if mc is not None:
        for attr in ("wind_gust_mps", "max_wind_gust_mps", "wind_speed_mps"):
            val, ok = _safe_finite_float(getattr(mc, attr, None))
            if ok and val >= 0.0:
                out.append(val)
    for attr in ("wind_gust_mps", "max_wind_gust_mps", "wind_speed_mps"):
        val, ok = _safe_finite_float(getattr(sc_met, attr, None))
        if ok and val >= 0.0:
            out.append(val)


def _resolve_external_wind_gust_mps(
    bible: Optional[MasterProductionBible],
    scene_index: int,
) -> Optional[float]:
    """Reads cross-department meteorological wind gust (m/s) from microclimate, scene, and master forecast."""
    if bible is None:
        return None
    candidates: List[float] = []
    for sc in list(getattr(bible, "scenes", None) or []):
        sc_idx, ok_idx = _safe_int(getattr(sc, "scene_index", None), min_val=1)
        if ok_idx and sc_idx == scene_index:
            _extract_wind_from_met_scene(getattr(sc, "meteorological_spec", None), candidates)
            break
    master_met = getattr(bible, "master_meteorological_forecast", None)
    if master_met is not None:
        for attr in ("max_wind_gust_mps", "wind_gust_mps", "wind_speed_mps"):
            val, ok = _safe_finite_float(getattr(master_met, attr, None))
            if ok and val >= 0.0:
                candidates.append(val)
        for sp in list(getattr(master_met, "scene_specs", None) or []):
            sp_idx, ok_sp = _safe_int(getattr(sp, "scene_index", None), min_val=1)
            if ok_sp and sp_idx == scene_index:
                _extract_wind_from_met_scene(sp, candidates)
                break
    return max(candidates) if candidates else None


def render_grip_crane_prompt_token(
    spec_or_manifest: Union[SceneGripCraneSpec, MasterGripCraneManifest, None],
) -> str:
    """Renders deterministic grip/crane prompt & telemetry token for a scene spec or master manifest."""
    if spec_or_manifest is None:
        return "[GRIP_CRANE: unconfigured]"
    if isinstance(spec_or_manifest, MasterGripCraneManifest) or hasattr(
        spec_or_manifest, "grip_crane_token"
    ):
        m = spec_or_manifest
        rig_val = (
            m.primary_support_system.value
            if hasattr(m.primary_support_system, "value")
            else str(m.primary_support_system)
        )
        st_val = (
            m.clearance_status.value
            if hasattr(m.clearance_status, "value")
            else str(m.clearance_status)
        )
        _sf_v, _sf_ok = _safe_finite_float(getattr(m, "min_tip_over_safety_factor", 0.0))
        sf_m = _sf_v if _sf_ok else 0.0
        _sag_v, _sag_ok = _safe_finite_float(getattr(m, "max_boom_tip_sag_mm", 999.0))
        sag_m = _sag_v if _sag_ok else 999.0
        _gnd_v, _gnd_ok = _safe_finite_float(getattr(m, "max_ground_bearing_kpa", 9999.0))
        gnd_m = _gnd_v if _gnd_ok else 9999.0
        _head_v, _head_ok = _safe_finite_float(getattr(m, "max_head_payload_util_pct", 999.0))
        head_m = _head_v if _head_ok else 999.0
        _tr_v, _tr_ok = _safe_finite_float(getattr(m, "max_vibration_transmissibility", 99.0))
        tr_m = _tr_v if _tr_ok else 99.0
        tok_m = getattr(m, "grip_crane_token", "GC-INVALID") or "GC-INVALID"
        return (
            f"[GRIP_CRANE_MASTER: token={tok_m} rig={rig_val} "
            f"tip_sf={sf_m:.2f}x sag={sag_m:.2f}mm "
            f"gnd={gnd_m:.1f}kPa head={head_m:.1f}% "
            f"tr={tr_m:.3f} status={st_val}]"
        )
    if isinstance(spec_or_manifest, SceneGripCraneSpec) or hasattr(spec_or_manifest, "boom_stability"):
        s = spec_or_manifest
        b = s.boom_stability
        h = s.dolly_head
        rig_val = (
            b.support_system.value
            if hasattr(b.support_system, "value")
            else str(b.support_system)
        )
        st_val = (
            s.clearance_status.value
            if hasattr(s.clearance_status, "value")
            else str(s.clearance_status)
        )
        reach_v, ok_reach = _safe_finite_float(getattr(b, "boom_extension_m", 0.0))
        sf_v, _ = _safe_finite_float(getattr(b, "tip_over_safety_factor", 0.0))
        sag_v, _ = _safe_finite_float(getattr(b, "boom_tip_sag_mm", 999.0))
        gnd_v, _ = _safe_finite_float(getattr(b, "ground_bearing_kpa", 9999.0))
        hu_v, _ = _safe_finite_float(getattr(h, "head_payload_util_pct", 9999.0))
        tr_v, _ = _safe_finite_float(getattr(h, "vibration_transmissibility", 99.0))
        return (
            f"[GRIP_CRANE: rig={rig_val} reach={(reach_v if ok_reach else 0.0):.1f}m "
            f"tip_sf={sf_v:.2f}x sag={sag_v:.2f}mm "
            f"gnd={gnd_v:.1f}kPa head={hu_v:.1f}% "
            f"tr={tr_v:.3f} status={st_val}]"
        )
    return "[GRIP_CRANE: unconfigured]"


format_grip_crane_token = render_grip_crane_prompt_token


def evaluate_scene_grip_crane(
    spec: SceneGripCraneSpec,
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
    extra_violations: Optional[List[str]] = None,
) -> Tuple[GripCraneClearanceEnum, List[str]]:
    """Deterministically recomputes all crane, ground-bearing, boom-sag, and head/vibration physics.

    NEVER trusts cached `stability_cleared`, `head_cleared`, or derived floats; compares exact
    unrounded raw floats against Mode A / Mode B limits (zero rounding-away of violations).
    Updates `spec` in-place and returns `(clearance_status, violations)`.
    """
    violations: List[str] = list(extra_violations or [])
    b = spec.boom_stability
    h = spec.dolly_head

    min_tip_sf = MODE_B_MIN_TIP_OVER_SF if is_mode_b else MODE_A_MIN_TIP_OVER_SF
    max_floor_util = MODE_B_MAX_FLOOR_UTIL_PCT if is_mode_b else MODE_A_MAX_FLOOR_UTIL_PCT
    max_boom_sag = MODE_B_MAX_BOOM_SAG_MM if is_mode_b else MODE_A_MAX_BOOM_SAG_MM
    max_head_util = MODE_B_MAX_HEAD_UTIL_PCT if is_mode_b else MODE_A_MAX_HEAD_UTIL_PCT
    max_tr = MODE_B_MAX_TRANSMISSIBILITY if is_mode_b else MODE_A_MAX_TRANSMISSIBILITY
    max_track_err = MODE_B_MAX_TRACK_LEVEL_MM_M if is_mode_b else MODE_A_MAX_TRACK_LEVEL_MM_M
    max_head_dba = MODE_B_MAX_HEAD_DBA if is_mode_b else MODE_A_MAX_HEAD_DBA
    mode_tag = "B" if is_mode_b else "A"

    # 1. Strict wind validation + cross-department meteorological wind sync (non-healable!)
    raw_wind_in = getattr(b, "wind_gust_mps", None)
    wind_val, ok_wind = _safe_finite_float(raw_wind_in)
    ext_wind = _resolve_external_wind_gust_mps(bible, spec.scene_index)
    wind_hold = False
    if not ok_wind or wind_val < 0.0:
        wind_hold = True
        effective_wind = ext_wind if (ext_wind is not None and ext_wind > MAX_SAFE_WIND_GUST_MPS) else 999.0
        violations.append(
            f"Invalid wind_gust_mps '{raw_wind_in}' (must be finite >= 0.0) — WEATHER_WIND_HOLD."
        )
    else:
        effective_wind = wind_val
        if ext_wind is not None and ext_wind > effective_wind:
            effective_wind = ext_wind
            b.wind_gust_mps = round(effective_wind, 2)
        if effective_wind > MAX_SAFE_WIND_GUST_MPS:
            wind_hold = True
            violations.append(
                f"Wind gust ({effective_wind:.2f} m/s) exceeds safe crane ceiling ({MAX_SAFE_WIND_GUST_MPS:.1f} m/s) — WEATHER_WIND_HOLD."
            )

    # 2. Strict support_system enum validation & Mode B forbidden support check
    raw_sup = getattr(b, "support_system", None)
    sup_enum = _parse_support_enum(raw_sup)
    support_mode_b_hold = False
    if sup_enum is None:
        support_mode_b_hold = True
        violations.append(
            f"Invalid or unknown support_system '{raw_sup}' (fail-closed)."
        )
    else:
        b.support_system = sup_enum
        spec.support_system = sup_enum
        if is_mode_b and sup_enum in MODE_B_FORBIDDEN_SUPPORTS:
            support_mode_b_hold = True
            violations.append(
                f"Mode B continuous chain forbids support system '{sup_enum.value}'."
            )

    # 3. Tip-over stability (strict fail-closed float parsing + exact unrounded check)
    raw_ot, raw_res, raw_sf, ok_tip = _compute_crane_tip_stability_raw(
        boom_extension_m=getattr(b, "boom_extension_m", None),
        rear_lever_arm_m=getattr(b, "rear_lever_arm_m", None),
        camera_head_mass_kg=getattr(b, "camera_head_mass_kg", None),
        boom_mass_kg=getattr(b, "boom_mass_kg", None),
        counterweight_kg=getattr(b, "counterweight_kg", None),
        chassis_mass_kg=getattr(b, "chassis_mass_kg", None),
        outrigger_span_m=getattr(b, "outrigger_span_m", None),
        wind_gust_mps=effective_wind if (ok_wind and wind_val >= 0.0) else -1.0,
        lateral_slew_accel_mps2=getattr(b, "lateral_slew_accel_mps2", None),
    )
    b.overturning_moment_nm = round(raw_ot, 2)
    b.restoring_moment_nm = round(raw_res, 2)
    b.tip_over_safety_factor = round(raw_sf, 3)

    tip_hold = False
    if not ok_tip or raw_sf < min_tip_sf:
        tip_hold = True
        violations.append(
            f"Crane tip-over safety factor ({raw_sf:.3f}x) below Mode {mode_tag} minimum ({min_tip_sf:.1f}x)."
        )

    # 4. Strict floor_surface enum validation & outrigger ground bearing pressure check
    raw_floor = getattr(b, "floor_surface", None)
    floor_enum = _parse_floor_enum(raw_floor)
    raw_allow_in = getattr(b, "floor_allowable_kpa", None)
    allow_val, ok_allow = _safe_finite_float(raw_allow_in)

    floor_hold = False
    if floor_enum is None:
        floor_hold = True
        effective_floor_allow = 0.0
        b.ground_bearing_kpa = 9999.0
        b.floor_utilization_pct = 9999.0
        violations.append(
            f"Invalid or unknown floor_surface '{raw_floor}' (fail-closed; cannot bypass canonical surface bearing cap)."
        )
    elif not ok_allow or allow_val <= 0.0:
        floor_hold = True
        effective_floor_allow = 0.0
        b.ground_bearing_kpa = 9999.0
        b.floor_utilization_pct = 9999.0
        violations.append(
            f"Invalid floor_allowable_kpa '{raw_allow_in}' (must be finite > 0.0; fail-closed)."
        )
    else:
        b.floor_surface = floor_enum
        surface_cap = FLOOR_SURFACE_ALLOWABLE_KPA[floor_enum]
        effective_floor_allow = min(allow_val, surface_cap)
        raw_gnd, raw_util, ok_gnd = _compute_outrigger_ground_pressure_raw(
            chassis_mass_kg=getattr(b, "chassis_mass_kg", None),
            boom_mass_kg=getattr(b, "boom_mass_kg", None),
            counterweight_kg=getattr(b, "counterweight_kg", None),
            camera_head_mass_kg=getattr(b, "camera_head_mass_kg", None),
            outrigger_pad_count=getattr(b, "outrigger_pad_count", None),
            outrigger_pad_area_m2=getattr(b, "outrigger_pad_area_m2", None),
            floor_allowable_kpa=effective_floor_allow,
        )
        b.ground_bearing_kpa = round(raw_gnd, 2)
        b.floor_utilization_pct = round(raw_util, 2)
        if not ok_gnd or raw_util > max_floor_util:
            floor_hold = True
            violations.append(
                f"Outrigger ground bearing utilization ({raw_util:.2f}%, {raw_gnd:.2f}/{effective_floor_allow:.1f} kPa) "
                f"exceeds Mode {mode_tag} cap ({max_floor_util:.1f}%)."
            )

    # 5. Euler-Bernoulli cantilever boom tip sag
    raw_sag, ok_sag = _compute_boom_tip_sag_raw(
        camera_head_mass_kg=getattr(b, "camera_head_mass_kg", None),
        boom_extension_m=getattr(b, "boom_extension_m", None),
        boom_ei_nm2=getattr(b, "boom_ei_nm2", None),
    )
    b.boom_tip_sag_mm = round(raw_sag, 3)

    sag_hold = False
    if not ok_sag or raw_sag > max_boom_sag:
        sag_hold = True
        violations.append(
            f"Boom tip deflection ({raw_sag:.3f} mm) exceeds Mode {mode_tag} limit ({max_boom_sag:.1f} mm)."
        )

    b.stability_cleared = not (wind_hold or support_mode_b_hold or tip_hold or floor_hold or sag_hold)

    # 6. Stabilized head enum, payload, track level, vibration transmissibility & acoustic dBA (all fail-closed)
    head_hold = False
    raw_head_t = getattr(h, "head_type", None)
    head_enum = _parse_head_enum(raw_head_t)
    if head_enum is None:
        head_hold = True
        violations.append(
            f"Invalid or unknown head_type '{raw_head_t}' (fail-closed)."
        )
    else:
        h.head_type = head_enum
        if is_mode_b and head_enum in MODE_B_FORBIDDEN_HEADS:
            head_hold = True
            violations.append(
                f"Mode B continuous chain forbids head type '{head_enum.value}'."
            )

    raw_cam_pkg = getattr(h, "camera_package_mass_kg", None)
    raw_head_max = getattr(h, "head_max_payload_kg", None)
    cam_pkg_val, ok_cam_pkg = _safe_finite_float(raw_cam_pkg)
    head_max_val, ok_head_max = _safe_finite_float(raw_head_max)
    if not (ok_cam_pkg and ok_head_max) or cam_pkg_val <= 0.0 or head_max_val <= 0.0:
        head_hold = True
        h.head_payload_util_pct = 9999.0
        violations.append(
            f"Invalid head payload parameters (camera_package_mass_kg='{raw_cam_pkg}', head_max_payload_kg='{raw_head_max}') — fail-closed."
        )
    else:
        raw_head_util = (cam_pkg_val / head_max_val) * 100.0
        h.head_payload_util_pct = round(raw_head_util, 2) if math.isfinite(raw_head_util) else 9999.0
        if not math.isfinite(raw_head_util) or raw_head_util > max_head_util:
            head_hold = True
            violations.append(
                f"Stabilized head payload utilization ({raw_head_util:.2f}%, {cam_pkg_val:.1f}/{head_max_val:.1f} kg) "
                f"exceeds Mode {mode_tag} limit ({max_head_util:.1f}%)."
            )

    raw_track_err_in = getattr(h, "track_level_error_mm_per_m", None)
    track_err_val, ok_track_err = _safe_finite_float(raw_track_err_in)
    if not ok_track_err or track_err_val < 0.0:
        head_hold = True
        violations.append(
            f"Invalid dolly track level error '{raw_track_err_in}' (must be finite >= 0.0; fail-closed)."
        )
    elif track_err_val > max_track_err:
        head_hold = True
        violations.append(
            f"Dolly track level error ({track_err_val:.3f} mm/m) exceeds Mode {mode_tag} limit ({max_track_err:.2f} mm/m)."
        )

    raw_fn_in = getattr(h, "isolator_natural_freq_hz", None)
    raw_fe_in = getattr(h, "excitation_freq_hz", None)
    raw_zeta_in = getattr(h, "damping_ratio_zeta", None)
    raw_tr, in_res, ok_tr = _compute_vibration_transmissibility_raw(
        isolator_natural_freq_hz=raw_fn_in,
        excitation_freq_hz=raw_fe_in,
        damping_ratio_zeta=raw_zeta_in,
    )
    h.vibration_transmissibility = round(raw_tr, 4)
    h.in_resonance_band = in_res
    if not ok_tr or in_res:
        head_hold = True
        fn_f, ok_fn_f = _safe_finite_float(raw_fn_in)
        fe_f, ok_fe_f = _safe_finite_float(raw_fe_in)
        if ok_fn_f and ok_fe_f and fn_f > 0.0 and fe_f > 0.0:
            ratio_str = f"{fe_f / fn_f:.3f}"
        else:
            ratio_str = f"invalid(fe={raw_fe_in}, fn={raw_fn_in})"
        violations.append(
            f"Isolator frequency ratio ({ratio_str}) lies inside forbidden resonance band [{RESONANCE_BAND_MIN:.2f}, {RESONANCE_BAND_MAX:.2f}]."
        )
    if not ok_tr or raw_tr > max_tr:
        head_hold = True
        violations.append(
            f"Vibration transmissibility ({raw_tr:.4f}) exceeds Mode {mode_tag} limit ({max_tr:.2f})."
        )

    raw_dba_in = getattr(h, "head_acoustic_dba", None)
    dba_val, ok_dba = _safe_finite_float(raw_dba_in)
    if not ok_dba or dba_val < 0.0:
        head_hold = True
        violations.append(
            f"Invalid stabilized head acoustic noise '{raw_dba_in}' (must be finite >= 0.0; fail-closed)."
        )
    elif dba_val > max_head_dba:
        head_hold = True
        violations.append(
            f"Stabilized head acoustic noise ({dba_val:.1f} dBA) exceeds Mode {mode_tag} ceiling ({max_head_dba:.1f} dBA)."
        )

    h.head_cleared = not head_hold

    # Priority-ordered fail-closed clearance status
    if wind_hold:
        status = GripCraneClearanceEnum.WEATHER_WIND_HOLD
    elif tip_hold or support_mode_b_hold:
        status = GripCraneClearanceEnum.TIP_OVER_STABILITY_HOLD
    elif floor_hold:
        status = GripCraneClearanceEnum.FLOOR_BEARING_OVERLOAD_HOLD
    elif sag_hold:
        status = GripCraneClearanceEnum.BOOM_DEFLECTION_HOLD
    elif head_hold:
        status = GripCraneClearanceEnum.HEAD_RESONANCE_PAYLOAD_HOLD
    elif violations:
        status = GripCraneClearanceEnum.TIP_OVER_STABILITY_HOLD
    else:
        status = GripCraneClearanceEnum.CLEARED

    spec.clearance_status = status
    spec.violations = violations
    spec.prompt_token = render_grip_crane_prompt_token(spec)
    return status, violations


def audit_grip_crane_scene(
    spec: SceneGripCraneSpec,
    is_mode_b: bool = False,
    bible: Optional[MasterProductionBible] = None,
) -> Tuple[bool, List[str]]:
    """Audits a SceneGripCraneSpec by recomputing all physics and returning `(cleared, violations)`."""
    status, violations = evaluate_scene_grip_crane(spec, is_mode_b=is_mode_b, bible=bible)
    return (status == GripCraneClearanceEnum.CLEARED and len(violations) == 0), violations


def heal_grip_crane_spec(
    spec: SceneGripCraneSpec,
    is_mode_b: bool = False,
) -> SceneGripCraneSpec:
    """Self-heals fixable grip/crane physics violations while NEVER overriding severe wind (> 18 m/s)."""
    healed = spec.model_copy(deep=True)
    b = healed.boom_stability
    h = healed.dolly_head

    min_tip_sf = MODE_B_MIN_TIP_OVER_SF if is_mode_b else MODE_A_MIN_TIP_OVER_SF
    max_floor_util = MODE_B_MAX_FLOOR_UTIL_PCT if is_mode_b else MODE_A_MAX_FLOOR_UTIL_PCT
    max_boom_sag = MODE_B_MAX_BOOM_SAG_MM if is_mode_b else MODE_A_MAX_BOOM_SAG_MM
    max_head_util = MODE_B_MAX_HEAD_UTIL_PCT if is_mode_b else MODE_A_MAX_HEAD_UTIL_PCT
    max_tr = MODE_B_MAX_TRANSMISSIBILITY if is_mode_b else MODE_A_MAX_TRANSMISSIBILITY
    max_track_err = MODE_B_MAX_TRACK_LEVEL_MM_M if is_mode_b else MODE_A_MAX_TRACK_LEVEL_MM_M
    max_head_dba = MODE_B_MAX_HEAD_DBA if is_mode_b else MODE_A_MAX_HEAD_DBA

    # 1. Enum repair & Mode B forbidden support / head upgrades
    sup_enum = _parse_support_enum(getattr(b, "support_system", None))
    if sup_enum is None or (is_mode_b and sup_enum in MODE_B_FORBIDDEN_SUPPORTS):
        b.support_system = GripSupportSystemEnum.FISHER_11_DOLLY_TRACK
    else:
        b.support_system = sup_enum
    healed.support_system = b.support_system

    head_enum = _parse_head_enum(getattr(h, "head_type", None))
    if head_enum is None or (is_mode_b and head_enum in MODE_B_FORBIDDEN_HEADS):
        h.head_type = StabilizedHeadTypeEnum.LIBRA_3AXIS_STABILIZED
    else:
        h.head_type = head_enum

    floor_enum = _parse_floor_enum(getattr(b, "floor_surface", None))
    if floor_enum is None:
        floor_enum = FloorSurfaceClassEnum.SOUNDSTAGE_STEEL_GRID_250KPA
    b.floor_surface = floor_enum
    allow_v, ok_allow = _safe_finite_float(getattr(b, "floor_allowable_kpa", None))
    surface_cap = FLOOR_SURFACE_ALLOWABLE_KPA[floor_enum]
    if not ok_allow or allow_v <= 0.0:
        b.floor_allowable_kpa = surface_cap
    else:
        b.floor_allowable_kpa = min(allow_v, surface_cap)

    # Sanitize non-wind corrupted/negative numeric inputs before physics healing
    def _ensure_pos(obj: Any, attr: str, default: float, gt_zero: bool = True) -> float:
        v, ok = _safe_finite_float(getattr(obj, attr, None))
        if not ok or (v <= 0.0 if gt_zero else v < 0.0):
            setattr(obj, attr, default)
            return default
        return v

    _ensure_pos(b, "boom_extension_m", 7.5, gt_zero=True)
    _ensure_pos(b, "rear_lever_arm_m", 2.4, gt_zero=True)
    _ensure_pos(b, "camera_head_mass_kg", 30.0, gt_zero=True)
    _ensure_pos(b, "boom_mass_kg", 180.0, gt_zero=False)
    _ensure_pos(b, "counterweight_kg", 620.0, gt_zero=False)
    _ensure_pos(b, "chassis_mass_kg", 480.0, gt_zero=True)
    _ensure_pos(b, "outrigger_span_m", 2.8, gt_zero=True)
    _ensure_pos(b, "outrigger_pad_area_m2", 0.36, gt_zero=True)
    _ensure_pos(b, "lateral_slew_accel_mps2", 1.5, gt_zero=False)
    _ensure_pos(b, "boom_ei_nm2", 8.5e6, gt_zero=True)
    pads_v, ok_pads = _safe_int(getattr(b, "outrigger_pad_count", None), min_val=1)
    if not ok_pads:
        b.outrigger_pad_count = 4

    # 2. Heal boom tip sag by upgrading boom flexural rigidity EI
    raw_sag, ok_sag = _compute_boom_tip_sag_raw(b.camera_head_mass_kg, b.boom_extension_m, b.boom_ei_nm2)
    if not ok_sag or raw_sag > max_boom_sag:
        target_sag_m = (max_boom_sag * 0.75) / 1000.0
        req_ei = (b.camera_head_mass_kg * GRAVITY_MPS2 * (b.boom_extension_m ** 3)) / (3.0 * target_sag_m)
        b.boom_ei_nm2 = round(max(b.boom_ei_nm2, req_ei), 1)

    # 3. Heal tip-over SF by adding rear counterweight (preserving actual wind_gust_mps!)
    wind_v, ok_wind_v = _safe_finite_float(getattr(b, "wind_gust_mps", None))
    eval_wind = wind_v if (ok_wind_v and wind_v >= 0.0) else 0.0
    raw_ot, _, raw_sf, ok_tip = _compute_crane_tip_stability_raw(
        boom_extension_m=b.boom_extension_m,
        rear_lever_arm_m=b.rear_lever_arm_m,
        camera_head_mass_kg=b.camera_head_mass_kg,
        boom_mass_kg=b.boom_mass_kg,
        counterweight_kg=b.counterweight_kg,
        chassis_mass_kg=b.chassis_mass_kg,
        outrigger_span_m=b.outrigger_span_m,
        wind_gust_mps=eval_wind,
        lateral_slew_accel_mps2=b.lateral_slew_accel_mps2,
    )
    if not ok_tip or raw_sf < min_tip_sf:
        if b.outrigger_span_m < 2.4:
            b.outrigger_span_m = 2.4
        half_span = b.outrigger_span_m / 2.0
        target_restoring = raw_ot * (min_tip_sf * 1.15)
        chassis_restoring = GRAVITY_MPS2 * b.chassis_mass_kg * half_span
        needed_cw_moment = max(0.0, target_restoring - chassis_restoring)
        req_cw = needed_cw_moment / (GRAVITY_MPS2 * (b.rear_lever_arm_m + half_span))
        b.counterweight_kg = round(max(b.counterweight_kg, req_cw + 10.0), 1)

    # 4. Heal floor bearing overload (recomputed AFTER counterweight additions!)
    eff_allow = min(b.floor_allowable_kpa, FLOOR_SURFACE_ALLOWABLE_KPA[b.floor_surface])
    raw_gnd, raw_util, ok_gnd = _compute_outrigger_ground_pressure_raw(
        chassis_mass_kg=b.chassis_mass_kg,
        boom_mass_kg=b.boom_mass_kg,
        counterweight_kg=b.counterweight_kg,
        camera_head_mass_kg=b.camera_head_mass_kg,
        outrigger_pad_count=b.outrigger_pad_count,
        outrigger_pad_area_m2=b.outrigger_pad_area_m2,
        floor_allowable_kpa=eff_allow,
    )
    if not ok_gnd or raw_util > max_floor_util:
        if b.outrigger_pad_count < 4:
            b.outrigger_pad_count = 4
        target_kpa = eff_allow * (max_floor_util * 0.75 / 100.0)
        tot_mass = b.chassis_mass_kg + b.boom_mass_kg + b.counterweight_kg + b.camera_head_mass_kg
        req_total_area = ((tot_mass * GRAVITY_MPS2 * OUTRIGGER_DYNAMIC_LOAD_FACTOR) / 1000.0) / max(target_kpa, 1e-6)
        b.outrigger_pad_area_m2 = round(max(b.outrigger_pad_area_m2, req_total_area / b.outrigger_pad_count), 3)

    # 5. Heal head payload utilization, track level, vibration transmissibility & acoustic dBA
    cam_pkg_v = _ensure_pos(h, "camera_package_mass_kg", 22.0, gt_zero=True)
    head_max_v = _ensure_pos(h, "head_max_payload_kg", 45.0, gt_zero=True)
    if (cam_pkg_v / max(head_max_v, 1e-6)) * 100.0 > max_head_util:
        h.head_max_payload_kg = round(cam_pkg_v / ((max_head_util * 0.75) / 100.0), 1)

    track_v, ok_track = _safe_finite_float(getattr(h, "track_level_error_mm_per_m", None))
    if not ok_track or track_v < 0.0 or track_v > max_track_err:
        h.track_level_error_mm_per_m = 0.25 if is_mode_b else 0.50

    fe_v, ok_fe = _safe_finite_float(getattr(h, "excitation_freq_hz", None))
    if not ok_fe or fe_v <= 0.0:
        h.excitation_freq_hz = 15.0
        h.isolator_natural_freq_hz = 3.0
        h.damping_ratio_zeta = 0.16
    else:
        raw_tr, in_res, ok_tr = _compute_vibration_transmissibility_raw(
            getattr(h, "isolator_natural_freq_hz", None),
            fe_v,
            getattr(h, "damping_ratio_zeta", None),
        )
        if not ok_tr or in_res or raw_tr > max_tr:
            # Target frequency ratio r >= 4.5 (always exits [0.75, 1.35] even at low excitation like 0.6 Hz -> fn=0.1333 Hz, T_r=0.095 < 0.20)
            fn_healed = max(0.05, round(fe_v / 4.5, 4))
            if fe_v / fn_healed < 4.0:
                fn_healed = round(fe_v / 4.5, 6)
            h.isolator_natural_freq_hz = fn_healed
            h.damping_ratio_zeta = 0.16

    dba_v, ok_dba = _safe_finite_float(getattr(h, "head_acoustic_dba", None))
    if not ok_dba or dba_v < 0.0 or dba_v > max_head_dba:
        h.head_acoustic_dba = 24.0 if is_mode_b else 28.0

    # NOTE: wind_gust_mps is intentionally NEVER modified — severe wind > 18.0 m/s stays WEATHER_WIND_HOLD!
    evaluate_scene_grip_crane(healed, is_mode_b=is_mode_b)
    return healed


_DEFAULT_DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "support_system": GripSupportSystemEnum.RUSSIAN_ARM_UCRANE,
        "boom_extension_m": 6.5,
        "rear_lever_arm_m": 2.2,
        "camera_head_mass_kg": 36.0,
        "boom_mass_kg": 165.0,
        "counterweight_kg": 620.0,
        "chassis_mass_kg": 1800.0,
        "outrigger_span_m": 2.6,
        "outrigger_pad_count": 4,
        "outrigger_pad_area_m2": 0.36,
        "floor_surface": FloorSurfaceClassEnum.ASPHALT_TARMAC_400KPA,
        "floor_allowable_kpa": 400.0,
        "wind_gust_mps": 7.0,
        "lateral_slew_accel_mps2": 2.2,
        "boom_ei_nm2": 1.2e7,
        "head_type": StabilizedHeadTypeEnum.FLIGHT_HEAD_APEX_GYRO,
        "head_max_payload_kg": 55.0,
        "camera_package_mass_kg": 26.0,
        "track_length_m": 0.0,
        "track_level_error_mm_per_m": 0.25,
        "isolator_natural_freq_hz": 3.2,
        "excitation_freq_hz": 16.0,
        "damping_ratio_zeta": 0.16,
        "head_acoustic_dba": 25.0,
    },
    "culinary_asmr": {
        "support_system": GripSupportSystemEnum.CHAPMAN_PEEWEE_SLIDER,
        "boom_extension_m": 3.0,
        "rear_lever_arm_m": 1.5,
        "camera_head_mass_kg": 18.0,
        "boom_mass_kg": 55.0,
        "counterweight_kg": 180.0,
        "chassis_mass_kg": 320.0,
        "outrigger_span_m": 1.8,
        "outrigger_pad_count": 4,
        "outrigger_pad_area_m2": 0.25,
        "floor_surface": FloorSurfaceClassEnum.SOUNDSTAGE_STEEL_GRID_250KPA,
        "floor_allowable_kpa": 250.0,
        "wind_gust_mps": 0.5,
        "lateral_slew_accel_mps2": 0.6,
        "boom_ei_nm2": 4.2e6,
        "head_type": StabilizedHeadTypeEnum.SCORPIO_STABILIZED_HEAD,
        "head_max_payload_kg": 40.0,
        "camera_package_mass_kg": 16.0,
        "track_length_m": 8.0,
        "track_level_error_mm_per_m": 0.20,
        "isolator_natural_freq_hz": 3.6,
        "excitation_freq_hz": 18.0,
        "damping_ratio_zeta": 0.15,
        "head_acoustic_dba": 21.5,
    },
    "luxury_fashion": {
        "support_system": GripSupportSystemEnum.TECHNOCRANE_30FT,
        "boom_extension_m": 7.5,
        "rear_lever_arm_m": 2.4,
        "camera_head_mass_kg": 30.0,
        "boom_mass_kg": 180.0,
        "counterweight_kg": 680.0,
        "chassis_mass_kg": 540.0,
        "outrigger_span_m": 2.8,
        "outrigger_pad_count": 4,
        "outrigger_pad_area_m2": 0.42,
        "floor_surface": FloorSurfaceClassEnum.HISTORIC_MARBLE_WOOD_120KPA,
        "floor_allowable_kpa": 120.0,
        "wind_gust_mps": 5.2,
        "lateral_slew_accel_mps2": 1.4,
        "boom_ei_nm2": 9.5e6,
        "head_type": StabilizedHeadTypeEnum.LIBRA_3AXIS_STABILIZED,
        "head_max_payload_kg": 45.0,
        "camera_package_mass_kg": 22.0,
        "track_length_m": 14.0,
        "track_level_error_mm_per_m": 0.30,
        "isolator_natural_freq_hz": 3.0,
        "excitation_freq_hz": 13.5,
        "damping_ratio_zeta": 0.16,
        "head_acoustic_dba": 23.5,
    },
    "kinetic_action": {
        "support_system": GripSupportSystemEnum.TECHNOCRANE_50FT,
        "boom_extension_m": 10.5,
        "rear_lever_arm_m": 3.2,
        "camera_head_mass_kg": 34.0,
        "boom_mass_kg": 240.0,
        "counterweight_kg": 1150.0,
        "chassis_mass_kg": 920.0,
        "outrigger_span_m": 3.6,
        "outrigger_pad_count": 4,
        "outrigger_pad_area_m2": 0.56,
        "floor_surface": FloorSurfaceClassEnum.REINFORCED_CONCRETE_600KPA,
        "floor_allowable_kpa": 600.0,
        "wind_gust_mps": 11.5,
        "lateral_slew_accel_mps2": 2.4,
        "boom_ei_nm2": 2.4e7,
        "head_type": StabilizedHeadTypeEnum.FLIGHT_HEAD_APEX_GYRO,
        "head_max_payload_kg": 55.0,
        "camera_package_mass_kg": 28.0,
        "track_length_m": 18.0,
        "track_level_error_mm_per_m": 0.35,
        "isolator_natural_freq_hz": 3.2,
        "excitation_freq_hz": 15.5,
        "damping_ratio_zeta": 0.17,
        "head_acoustic_dba": 26.0,
    },
    "tech_hardware": {
        "support_system": GripSupportSystemEnum.SUPERTECHNO_15FT,
        "boom_extension_m": 4.2,
        "rear_lever_arm_m": 1.8,
        "camera_head_mass_kg": 22.0,
        "boom_mass_kg": 95.0,
        "counterweight_kg": 310.0,
        "chassis_mass_kg": 420.0,
        "outrigger_span_m": 2.2,
        "outrigger_pad_count": 4,
        "outrigger_pad_area_m2": 0.32,
        "floor_surface": FloorSurfaceClassEnum.SOUNDSTAGE_STEEL_GRID_250KPA,
        "floor_allowable_kpa": 250.0,
        "wind_gust_mps": 0.5,
        "lateral_slew_accel_mps2": 0.9,
        "boom_ei_nm2": 6.5e6,
        "head_type": StabilizedHeadTypeEnum.SCORPIO_STABILIZED_HEAD,
        "head_max_payload_kg": 42.0,
        "camera_package_mass_kg": 18.0,
        "track_length_m": 10.0,
        "track_level_error_mm_per_m": 0.20,
        "isolator_natural_freq_hz": 3.8,
        "excitation_freq_hz": 20.0,
        "damping_ratio_zeta": 0.15,
        "head_acoustic_dba": 22.5,
    },
    "architectural_sanctuary": {
        "support_system": GripSupportSystemEnum.FISHER_11_DOLLY_TRACK,
        "boom_extension_m": 3.5,
        "rear_lever_arm_m": 1.6,
        "camera_head_mass_kg": 24.0,
        "boom_mass_kg": 75.0,
        "counterweight_kg": 240.0,
        "chassis_mass_kg": 380.0,
        "outrigger_span_m": 2.0,
        "outrigger_pad_count": 4,
        "outrigger_pad_area_m2": 0.36,
        "floor_surface": FloorSurfaceClassEnum.HISTORIC_MARBLE_WOOD_120KPA,
        "floor_allowable_kpa": 120.0,
        "wind_gust_mps": 4.0,
        "lateral_slew_accel_mps2": 0.8,
        "boom_ei_nm2": 5.0e6,
        "head_type": StabilizedHeadTypeEnum.LIBRA_3AXIS_STABILIZED,
        "head_max_payload_kg": 45.0,
        "camera_package_mass_kg": 20.0,
        "track_length_m": 16.0,
        "track_level_error_mm_per_m": 0.25,
        "isolator_natural_freq_hz": 2.8,
        "excitation_freq_hz": 12.5,
        "damping_ratio_zeta": 0.16,
        "head_acoustic_dba": 22.0,
    },
}


def get_domain_grip_crane_profile(domain_or_bible: Any = "general") -> Dict[str, Any]:
    """Retrieves default grip & crane rigging physics profile for a commercial domain archetype."""
    if isinstance(domain_or_bible, str) and domain_or_bible.strip().lower() == "general":
        resolved = "luxury_fashion"
    elif hasattr(domain_or_bible, "domain_archetype"):
        resolved = _resolve_domain_str(domain_or_bible)
    else:
        resolved = str(getattr(domain_or_bible, "value", domain_or_bible)).lower().strip().replace("-", "_")
    base = _DEFAULT_DOMAIN_PROFILES.get(resolved, _DEFAULT_DOMAIN_PROFILES["luxury_fashion"])
    return dict(base)


def _build_default_scene_grip_crane_spec(
    scene_index: int,
    prof: Dict[str, Any],
    mode_b: bool,
    bible: Optional[MasterProductionBible] = None,
) -> SceneGripCraneSpec:
    """Synthesizes a calibrated SceneGripCraneSpec with strict fail-closed parsing."""
    enum_violations: List[str] = []

    raw_sup = prof.get("support_system", GripSupportSystemEnum.TECHNOCRANE_30FT)
    sup = _parse_support_enum(raw_sup)
    if sup is None:
        enum_violations.append(f"Invalid support_system override '{raw_sup}' - failing closed.")
        sup = GripSupportSystemEnum.UNBRACED_PNEUMATIC_DOLLY

    raw_head = prof.get("head_type", StabilizedHeadTypeEnum.LIBRA_3AXIS_STABILIZED)
    head_t = _parse_head_enum(raw_head)
    if head_t is None:
        enum_violations.append(f"Invalid head_type override '{raw_head}' - failing closed.")
        head_t = StabilizedHeadTypeEnum.NON_STABILIZED_FLUID_HEAD

    raw_floor = prof.get("floor_surface", FloorSurfaceClassEnum.SOUNDSTAGE_STEEL_GRID_250KPA)
    floor_s = _parse_floor_enum(raw_floor)
    if floor_s is None:
        enum_violations.append(f"Invalid floor_surface override '{raw_floor}' - failing closed.")
        floor_s = FloorSurfaceClassEnum.HISTORIC_MARBLE_WOOD_120KPA

    def _f(key: str, default: float, fail_val: float, gt_zero: bool = True) -> float:
        val, ok = _safe_finite_float(prof.get(key, default))
        if not ok or (val <= 0.0 if gt_zero else val < 0.0):
            enum_violations.append(f"Invalid {key} override '{prof.get(key)}' - failing closed.")
            return fail_val
        return val

    ext = _f("boom_extension_m", 7.5, 25.0, gt_zero=True)
    rear = _f("rear_lever_arm_m", 2.4, 0.5, gt_zero=True)
    cam = _f("camera_head_mass_kg", 30.0, 200.0, gt_zero=True)
    boom_m = _f("boom_mass_kg", 180.0, 500.0, gt_zero=False)
    cw = _f("counterweight_kg", 680.0, 0.0, gt_zero=False)
    chas = _f("chassis_mass_kg", 540.0, 100.0, gt_zero=True)
    span = _f("outrigger_span_m", 2.8, 0.5, gt_zero=True)
    pad_area = _f("outrigger_pad_area_m2", 0.36, 0.01, gt_zero=True)
    allow_default = FLOOR_SURFACE_ALLOWABLE_KPA.get(floor_s, 250.0)
    floor_allow = _f("floor_allowable_kpa", allow_default, 10.0, gt_zero=True)
    wind = _f("wind_gust_mps", 3.0, 30.0, gt_zero=False)
    slew = _f("lateral_slew_accel_mps2", 1.4, 10.0, gt_zero=False)
    ei = _f("boom_ei_nm2", 9.5e6, 1.0e4, gt_zero=True)

    pad_count, ok_pads = _safe_int(prof.get("outrigger_pad_count", 4), min_val=1)
    if not ok_pads:
        enum_violations.append(f"Invalid outrigger_pad_count override '{prof.get('outrigger_pad_count')}' - failing closed.")
        pad_count = 1

    head_max = _f("head_max_payload_kg", 45.0, 10.0, gt_zero=True)
    cam_pkg = _f("camera_package_mass_kg", 22.0, 50.0, gt_zero=True)
    track_len = _f("track_length_m", 12.0, 0.0, gt_zero=False)
    track_err = _f("track_level_error_mm_per_m", 0.30, 5.0, gt_zero=False)
    fn_hz = _f("isolator_natural_freq_hz", 3.0, 10.0, gt_zero=True)
    fe_hz = _f("excitation_freq_hz", 13.5, 10.0, gt_zero=True)
    zeta = _f("damping_ratio_zeta", 0.16, 0.01, gt_zero=False)
    dba = _f("head_acoustic_dba", 23.5, 60.0, gt_zero=False)

    boom_spec = CraneBoomStabilitySpec(
        support_system=sup,
        boom_extension_m=ext,
        rear_lever_arm_m=rear,
        camera_head_mass_kg=cam,
        boom_mass_kg=boom_m,
        counterweight_kg=cw,
        chassis_mass_kg=chas,
        outrigger_span_m=span,
        outrigger_pad_count=pad_count,
        outrigger_pad_area_m2=pad_area,
        floor_surface=floor_s,
        floor_allowable_kpa=floor_allow,
        wind_gust_mps=wind,
        lateral_slew_accel_mps2=slew,
        boom_ei_nm2=ei,
    )
    head_spec = DollyStabilizedHeadSpec(
        head_type=head_t,
        head_max_payload_kg=head_max,
        camera_package_mass_kg=cam_pkg,
        track_length_m=track_len,
        track_level_error_mm_per_m=track_err,
        isolator_natural_freq_hz=fn_hz,
        excitation_freq_hz=fe_hz,
        damping_ratio_zeta=zeta,
        head_acoustic_dba=dba,
    )
    spec = SceneGripCraneSpec(
        scene_index=scene_index,
        support_system=sup,
        boom_stability=boom_spec,
        dolly_head=head_spec,
    )
    evaluate_scene_grip_crane(spec, is_mode_b=mode_b, bible=bible, extra_violations=enum_violations)
    return spec


def compile_grip_crane_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> MasterGripCraneManifest:
    """Compiles the deterministic MasterGripCraneManifest for a MasterProductionBible.

    Fail-closed on empty `scenes`, mutated scene specs, severe wind > 18 m/s, Mode B forbidden
    dolly/head systems, tip-over SF, ground bearing, boom deflection, or resonance violations.
    """
    domain = _resolve_domain_str(bible)
    mode_b = _is_mode_b(bible)
    mode_label = "B" if mode_b else "A"
    project_title = str(getattr(bible, "project_title", "") or "Untitled Project")

    prof = get_domain_grip_crane_profile(domain)
    if isinstance(domain_profile, dict):
        prof.update(domain_profile)

    raw_scenes = list(getattr(bible, "scenes", None) or [])
    scene_specs: List[SceneGripCraneSpec] = []
    all_violations: List[str] = []

    if not raw_scenes:
        all_violations.append("No scenes defined in MasterProductionBible for grip/crane compilation (fail-closed).")
        sig_payload = f"{project_title}|{domain}|{mode_label}|0|EMPTY|False"
        token = f"GC-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"
        manifest = MasterGripCraneManifest(
            grip_crane_token=token,
            project_title=project_title,
            domain_archetype=domain,
            storytelling_mode=mode_label,
            primary_support_system=GripSupportSystemEnum.TECHNOCRANE_30FT,
            min_tip_over_safety_factor=0.0,
            max_ground_bearing_kpa=9999.0,
            max_boom_tip_sag_mm=999.0,
            max_head_payload_util_pct=999.0,
            max_vibration_transmissibility=99.0,
            all_stability_cleared=False,
            all_heads_cleared=False,
            grip_crane_cleared=False,
            open_grip_holds=len(all_violations),
            clearance_status=GripCraneClearanceEnum.TIP_OVER_STABILITY_HOLD,
            violations=all_violations,
            scene_specs=[],
        )
        manifest.prompt_token = render_grip_crane_prompt_token(manifest)
        try:
            bible.master_grip_crane = manifest
        except Exception:
            pass
        return manifest

    for idx, scene in enumerate(raw_scenes, start=1):
        raw_s_idx = getattr(scene, "scene_index", None)
        s_idx = int(raw_s_idx) if raw_s_idx is not None and int(raw_s_idx) >= 1 else idx
        existing = getattr(scene, "grip_crane_spec", None)
        if existing is None or domain_profile is not None:
            spec = _build_default_scene_grip_crane_spec(s_idx, prof, mode_b=mode_b, bible=bible)
        else:
            spec = existing
            evaluate_scene_grip_crane(spec, is_mode_b=mode_b, bible=bible)
        scene.grip_crane_spec = spec
        scene_specs.append(spec)

    for s in scene_specs:
        for v in s.violations:
            all_violations.append(f"Scene {s.scene_index}: {v}")

    primary_sup = (
        _parse_support_enum(getattr(scene_specs[0], "support_system", None))
        or _parse_support_enum(getattr(scene_specs[0].boom_stability, "support_system", None))
        or GripSupportSystemEnum.TECHNOCRANE_30FT
    )
    min_tip_sf = min(s.boom_stability.tip_over_safety_factor for s in scene_specs)
    max_gnd = max(s.boom_stability.ground_bearing_kpa for s in scene_specs)
    max_sag = max(s.boom_stability.boom_tip_sag_mm for s in scene_specs)
    max_head_u = max(s.dolly_head.head_payload_util_pct for s in scene_specs)
    max_tr = max(s.dolly_head.vibration_transmissibility for s in scene_specs)
    all_stab_ok = all(s.boom_stability.stability_cleared for s in scene_specs)
    all_head_ok = all(s.dolly_head.head_cleared for s in scene_specs)

    open_holds = len(all_violations)
    cleared = open_holds == 0 and all_stab_ok and all_head_ok

    if cleared:
        overall_status = GripCraneClearanceEnum.CLEARED
    elif any(s.clearance_status == GripCraneClearanceEnum.WEATHER_WIND_HOLD for s in scene_specs):
        overall_status = GripCraneClearanceEnum.WEATHER_WIND_HOLD
    elif any(s.clearance_status == GripCraneClearanceEnum.TIP_OVER_STABILITY_HOLD for s in scene_specs):
        overall_status = GripCraneClearanceEnum.TIP_OVER_STABILITY_HOLD
    elif any(s.clearance_status == GripCraneClearanceEnum.FLOOR_BEARING_OVERLOAD_HOLD for s in scene_specs):
        overall_status = GripCraneClearanceEnum.FLOOR_BEARING_OVERLOAD_HOLD
    elif any(s.clearance_status == GripCraneClearanceEnum.BOOM_DEFLECTION_HOLD for s in scene_specs):
        overall_status = GripCraneClearanceEnum.BOOM_DEFLECTION_HOLD
    elif any(s.clearance_status == GripCraneClearanceEnum.HEAD_RESONANCE_PAYLOAD_HOLD for s in scene_specs):
        overall_status = GripCraneClearanceEnum.HEAD_RESONANCE_PAYLOAD_HOLD
    else:
        overall_status = GripCraneClearanceEnum.TIP_OVER_STABILITY_HOLD

    sig_payload = (
        f"{project_title}|{domain}|{mode_label}|{len(scene_specs)}|{primary_sup.value}|"
        f"{min_tip_sf:.3f}|{max_gnd:.2f}|{max_sag:.3f}|{max_head_u:.2f}|{max_tr:.4f}|{cleared}"
    )
    token = f"GC-{hashlib.sha256(sig_payload.encode('utf-8')).hexdigest()[:12].upper()}"

    manifest = MasterGripCraneManifest(
        grip_crane_token=token,
        project_title=project_title,
        domain_archetype=domain,
        storytelling_mode=mode_label,
        primary_support_system=primary_sup,
        min_tip_over_safety_factor=round(min_tip_sf, 3),
        max_ground_bearing_kpa=round(max_gnd, 2),
        max_boom_tip_sag_mm=round(max_sag, 3),
        max_head_payload_util_pct=round(max_head_u, 2),
        max_vibration_transmissibility=round(max_tr, 4),
        all_stability_cleared=all_stab_ok,
        all_heads_cleared=all_head_ok,
        grip_crane_cleared=cleared,
        open_grip_holds=open_holds,
        clearance_status=overall_status,
        violations=all_violations,
        scene_specs=scene_specs,
    )
    manifest.prompt_token = render_grip_crane_prompt_token(manifest)

    try:
        bible.master_grip_crane = manifest
    except Exception:
        pass

    return manifest


synthesize_grip_crane_manifest = compile_grip_crane_manifest


def _resolve_manifest(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest, None],
    manifest: Optional[MasterGripCraneManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Optional[MasterGripCraneManifest]:
    if manifest is not None:
        return manifest
    if bible_or_manifest is None:
        return None
    if isinstance(bible_or_manifest, MasterGripCraneManifest):
        return bible_or_manifest
    if domain_profile is not None:
        return compile_grip_crane_manifest(bible_or_manifest, domain_profile=domain_profile)
    existing = getattr(bible_or_manifest, "master_grip_crane", None)
    if isinstance(existing, MasterGripCraneManifest):
        return existing
    return compile_grip_crane_manifest(bible_or_manifest)


def get_grip_crane_telemetry_metrics(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest, None],
) -> Dict[str, Any]:
    """Returns exact 7 zero-leak telemetry SAFE_KEYS for PM-FEAT-073 grip & crane rigging."""
    m = _resolve_manifest(bible_or_manifest)
    if m is None:
        return {
            "grip_crane_token": "GC-UNCONFIGURED",
            "grip_crane_min_tip_sf": 0.0,
            "grip_crane_max_ground_kpa": 9999.0,
            "grip_crane_max_boom_sag_mm": 999.0,
            "grip_crane_max_head_util_pct": 999.0,
            "grip_crane_max_transmissibility": 99.0,
            "grip_crane_cleared": False,
        }
    return {
        "grip_crane_token": str(m.grip_crane_token),
        "grip_crane_min_tip_sf": round(float(m.min_tip_over_safety_factor), 3),
        "grip_crane_max_ground_kpa": round(float(m.max_ground_bearing_kpa), 2),
        "grip_crane_max_boom_sag_mm": round(float(m.max_boom_tip_sag_mm), 3),
        "grip_crane_max_head_util_pct": round(float(m.max_head_payload_util_pct), 2),
        "grip_crane_max_transmissibility": round(float(m.max_vibration_transmissibility), 4),
        "grip_crane_cleared": bool(m.grip_crane_cleared),
    }


def compile_grip_crane_json(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest],
    manifest: Optional[MasterGripCraneManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    m = _resolve_manifest(bible_or_manifest, manifest=manifest, domain_profile=domain_profile)
    assert m is not None
    return m.model_dump_json(indent=2)


def compile_crane_boom_stability_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest],
    manifest: Optional[MasterGripCraneManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    m = _resolve_manifest(bible_or_manifest, manifest=manifest, domain_profile=domain_profile)
    assert m is not None

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "Scene Index",
            "Support System",
            "Boom Extension (m)",
            "Rear Lever Arm (m)",
            "Camera Head Mass (kg)",
            "Boom Mass (kg)",
            "Counterweight (kg)",
            "Chassis Mass (kg)",
            "Outrigger Span (m)",
            "Outrigger Pads",
            "Pad Area (m2)",
            "Floor Surface",
            "Floor Allowable (kPa)",
            "Wind Gust (m/s)",
            "Lateral Slew Accel (m/s2)",
            "Boom EI (N*m2)",
            "Overturning Moment (N*m)",
            "Restoring Moment (N*m)",
            "Tip-Over SF",
            "Ground Bearing (kPa)",
            "Floor Util (%)",
            "Boom Tip Sag (mm)",
            "Stability Cleared",
            "Clearance Status",
        ]
    )
    for s in m.scene_specs:
        b = s.boom_stability
        writer.writerow(
            [
                neutralize_csv_cell(s.scene_index),
                neutralize_csv_cell(b.support_system.value if hasattr(b.support_system, "value") else b.support_system),
                neutralize_csv_cell(round(b.boom_extension_m, 2)),
                neutralize_csv_cell(round(b.rear_lever_arm_m, 2)),
                neutralize_csv_cell(round(b.camera_head_mass_kg, 1)),
                neutralize_csv_cell(round(b.boom_mass_kg, 1)),
                neutralize_csv_cell(round(b.counterweight_kg, 1)),
                neutralize_csv_cell(round(b.chassis_mass_kg, 1)),
                neutralize_csv_cell(round(b.outrigger_span_m, 2)),
                neutralize_csv_cell(b.outrigger_pad_count),
                neutralize_csv_cell(round(b.outrigger_pad_area_m2, 3)),
                neutralize_csv_cell(b.floor_surface.value if hasattr(b.floor_surface, "value") else b.floor_surface),
                neutralize_csv_cell(round(b.floor_allowable_kpa, 1)),
                neutralize_csv_cell(round(b.wind_gust_mps, 2)),
                neutralize_csv_cell(round(b.lateral_slew_accel_mps2, 2)),
                neutralize_csv_cell(round(b.boom_ei_nm2, 1)),
                neutralize_csv_cell(round(b.overturning_moment_nm, 2)),
                neutralize_csv_cell(round(b.restoring_moment_nm, 2)),
                neutralize_csv_cell(round(b.tip_over_safety_factor, 3)),
                neutralize_csv_cell(round(b.ground_bearing_kpa, 2)),
                neutralize_csv_cell(round(b.floor_utilization_pct, 2)),
                neutralize_csv_cell(round(b.boom_tip_sag_mm, 3)),
                neutralize_csv_cell(b.stability_cleared),
                neutralize_csv_cell(s.clearance_status.value if hasattr(s.clearance_status, "value") else s.clearance_status),
            ]
        )
    return out.getvalue()


def compile_dolly_stabilizer_head_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest],
    manifest: Optional[MasterGripCraneManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    m = _resolve_manifest(bible_or_manifest, manifest=manifest, domain_profile=domain_profile)
    assert m is not None

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "Scene Index",
            "Head Type",
            "Head Max Payload (kg)",
            "Camera Package Mass (kg)",
            "Head Payload Util (%)",
            "Track Length (m)",
            "Track Level Error (mm/m)",
            "Isolator Fn (Hz)",
            "Excitation Freq (Hz)",
            "Damping Ratio (zeta)",
            "Vibration Transmissibility",
            "In Resonance Band",
            "Head Acoustic (dBA)",
            "Head Cleared",
            "Clearance Status",
        ]
    )
    for s in m.scene_specs:
        h = s.dolly_head
        writer.writerow(
            [
                neutralize_csv_cell(s.scene_index),
                neutralize_csv_cell(h.head_type.value if hasattr(h.head_type, "value") else h.head_type),
                neutralize_csv_cell(round(h.head_max_payload_kg, 1)),
                neutralize_csv_cell(round(h.camera_package_mass_kg, 1)),
                neutralize_csv_cell(round(h.head_payload_util_pct, 2)),
                neutralize_csv_cell(round(h.track_length_m, 1)),
                neutralize_csv_cell(round(h.track_level_error_mm_per_m, 3)),
                neutralize_csv_cell(round(h.isolator_natural_freq_hz, 3)),
                neutralize_csv_cell(round(h.excitation_freq_hz, 3)),
                neutralize_csv_cell(round(h.damping_ratio_zeta, 3)),
                neutralize_csv_cell(round(h.vibration_transmissibility, 4)),
                neutralize_csv_cell(h.in_resonance_band),
                neutralize_csv_cell(round(h.head_acoustic_dba, 1)),
                neutralize_csv_cell(h.head_cleared),
                neutralize_csv_cell(s.clearance_status.value if hasattr(s.clearance_status, "value") else s.clearance_status),
            ]
        )
    return out.getvalue()


def compile_key_grip_crane_brief_md(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest],
    manifest: Optional[MasterGripCraneManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> str:
    m = _resolve_manifest(bible_or_manifest, manifest=manifest, domain_profile=domain_profile)
    assert m is not None

    lines = [
        f"# Key Grip, Telescoping Crane & Stabilized Head Structural Brief — {m.project_title}",
        "",
        f"- **Manifest Token**: `{m.grip_crane_token}`",
        f"- **Domain Archetype**: `{m.domain_archetype}` (Mode `{m.storytelling_mode}`)",
        f"- **Primary Support System**: `{m.primary_support_system.value}`",
        f"- **Min Tip-Over Safety Factor**: `{m.min_tip_over_safety_factor:.3f}x`",
        f"- **Max Ground Bearing Pressure**: `{m.max_ground_bearing_kpa:.2f} kPa`",
        f"- **Max Boom Tip Sag**: `{m.max_boom_tip_sag_mm:.3f} mm`",
        f"- **Max Head Payload Utilization**: `{m.max_head_payload_util_pct:.1f}%`",
        f"- **Max Vibration Transmissibility**: `{m.max_vibration_transmissibility:.4f}`",
        f"- **Clearance Status**: `{m.clearance_status.value}` (Cleared: `{m.grip_crane_cleared}`, Open Holds: `{m.open_grip_holds}`)",
        "",
        "## Scene Crane Stability, Ground Bearing & Head Isolation Summary",
        "| Scene | Rig | Reach (m) | Tip SF | Ground (kPa / %) | Sag (mm) | Head Util (%) | Transmissibility | dBA | Status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in m.scene_specs:
        b = s.boom_stability
        h = s.dolly_head
        lines.append(
            f"| {s.scene_index} | `{b.support_system.value}` | {b.boom_extension_m:.1f} | "
            f"{b.tip_over_safety_factor:.2f}x | {b.ground_bearing_kpa:.1f} ({b.floor_utilization_pct:.1f}%) | "
            f"{b.boom_tip_sag_mm:.2f} | {h.head_payload_util_pct:.1f}% | "
            f"{h.vibration_transmissibility:.3f} | {h.head_acoustic_dba:.1f} | "
            f"`{s.clearance_status.value}` |"
        )
    if m.violations:
        lines.extend(["", "## Grip & Crane Rigging Violations (Fail-Closed)"])
        for v in m.violations:
            lines.append(f"- {v}")
    lines.append("")
    return "\n".join(lines)


def _resolve_export_path(output_dir: Union[str, Path], default_filename: str, expected_suffix: str) -> Path:
    p = Path(output_dir)
    if p.suffix.lower() == expected_suffix.lower():
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    p.mkdir(parents=True, exist_ok=True)
    return p / default_filename


def export_grip_crane_json(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterGripCraneManifest] = None,
) -> str:
    path = _resolve_export_path(output_dir, "grip_crane_manifest.json", ".json")
    path.write_text(
        compile_grip_crane_json(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return str(path)


export_grip_crane_manifest_json = export_grip_crane_json


def export_crane_boom_stability_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterGripCraneManifest] = None,
) -> str:
    path = _resolve_export_path(output_dir, "crane_boom_stability_physics.csv", ".csv")
    path.write_text(
        compile_crane_boom_stability_csv(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return str(path)


def export_dolly_stabilizer_head_csv(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterGripCraneManifest] = None,
) -> str:
    path = _resolve_export_path(output_dir, "dolly_stabilizer_head_schedule.csv", ".csv")
    path.write_text(
        compile_dolly_stabilizer_head_csv(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return str(path)


def export_key_grip_crane_brief_md(
    bible_or_manifest: Union[MasterProductionBible, MasterGripCraneManifest],
    output_dir: Union[str, Path],
    domain_profile: Optional[Dict[str, Any]] = None,
    manifest: Optional[MasterGripCraneManifest] = None,
) -> str:
    path = _resolve_export_path(output_dir, "key_grip_crane_tech_brief.md", ".md")
    path.write_text(
        compile_key_grip_crane_brief_md(bible_or_manifest, manifest=manifest, domain_profile=domain_profile),
        encoding="utf-8",
    )
    return str(path)


def export_grip_crane_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    manifest: Optional[MasterGripCraneManifest] = None,
    domain_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-073 grip & crane rigging artifacts to `output_dir`."""
    resolved = _resolve_manifest(bible, manifest=manifest, domain_profile=domain_profile)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    return {
        "grip_crane_json": export_grip_crane_json(bible, out, manifest=resolved),
        "crane_physics_csv": export_crane_boom_stability_csv(bible, out, manifest=resolved),
        "dolly_head_csv": export_dolly_stabilizer_head_csv(bible, out, manifest=resolved),
        "key_grip_brief_md": export_key_grip_crane_brief_md(bible, out, manifest=resolved),
    }


__all__ = [
    "GRAVITY_MPS2",
    "AIR_DENSITY_KG_M3",
    "BOOM_DRAG_COEFF",
    "BOOM_WIND_AREA_PER_M",
    "OUTRIGGER_DYNAMIC_LOAD_FACTOR",
    "MODE_A_MIN_TIP_OVER_SF",
    "MODE_B_MIN_TIP_OVER_SF",
    "MODE_A_MAX_FLOOR_UTIL_PCT",
    "MODE_B_MAX_FLOOR_UTIL_PCT",
    "MODE_A_MAX_BOOM_SAG_MM",
    "MODE_B_MAX_BOOM_SAG_MM",
    "MODE_A_MAX_HEAD_UTIL_PCT",
    "MODE_B_MAX_HEAD_UTIL_PCT",
    "MODE_A_MAX_TRANSMISSIBILITY",
    "MODE_B_MAX_TRANSMISSIBILITY",
    "MODE_A_MAX_TRACK_LEVEL_MM_M",
    "MODE_B_MAX_TRACK_LEVEL_MM_M",
    "MODE_A_MAX_HEAD_DBA",
    "MODE_B_MAX_HEAD_DBA",
    "RESONANCE_BAND_MIN",
    "RESONANCE_BAND_MAX",
    "MAX_SAFE_WIND_GUST_MPS",
    "MODE_B_FORBIDDEN_SUPPORTS",
    "MODE_B_FORBIDDEN_HEADS",
    "FLOOR_SURFACE_ALLOWABLE_KPA",
    "GripSupportSystemEnum",
    "StabilizedHeadTypeEnum",
    "FloorSurfaceClassEnum",
    "GripCraneClearanceEnum",
    "CraneBoomStabilitySpec",
    "DollyStabilizedHeadSpec",
    "SceneGripCraneSpec",
    "MasterGripCraneManifest",
    "neutralize_csv_cell",
    "get_domain_grip_crane_profile",
    "compute_crane_tip_stability",
    "compute_outrigger_ground_pressure_kpa",
    "compute_boom_tip_sag_mm",
    "compute_vibration_transmissibility",
    "evaluate_scene_grip_crane",
    "audit_grip_crane_scene",
    "heal_grip_crane_spec",
    "compile_grip_crane_manifest",
    "synthesize_grip_crane_manifest",
    "render_grip_crane_prompt_token",
    "format_grip_crane_token",
    "get_grip_crane_telemetry_metrics",
    "compile_grip_crane_json",
    "compile_crane_boom_stability_csv",
    "compile_dolly_stabilizer_head_csv",
    "compile_key_grip_crane_brief_md",
    "export_grip_crane_json",
    "export_grip_crane_manifest_json",
    "export_crane_boom_stability_csv",
    "export_dolly_stabilizer_head_csv",
    "export_key_grip_crane_brief_md",
    "export_grip_crane_bundle",
]
