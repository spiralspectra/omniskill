"""Precision Stunt Choreography, Practical SFX Rigging Physics & OSHA/ANSI WLL Compliance Engine (PM-FEAT-061).

Pure-Python deterministic stunt and practical SFX engineering engine synthesizing:
- Vehicle stopping distance physics (`v * t_react + v^2 / (2 * mu * g)`) with perimeter setback verification.
- ANSI E1.47 / OSHA Working Load Limit (WLL) safety factor calculations for overhead & performer wire rigging
  (`(RBS_kN * 1000) / (mass_kg * g * arrest_g)` >= 10.0x floor).
- Mode A (discrete ventilation reset) vs Mode B (continuous cumulative `0.85^i` buildup) theatrical haze
  concentration tracking against the OSHA 5.0 mg/m3 8-hour PEL ceiling.
- SMPTE 24fps timecode-locked practical SFX cue sheets and stunt coordinator technical plans.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from omni_director.schemas import (
    MasterProductionBible,
    MasterStuntSfxManifest,
    PracticalSfxCueSpec,
    PracticalSfxTriggerModeEnum,
    RiggingLoadSpec,
    ScenePromptSpec,
    SceneStuntSfxSpec,
    StorytellingMode,
    StuntDisciplineEnum,
    StuntPhysicsClearanceEnum,
)

GRAVITY_M_S2: float = 9.80665
MIN_WLL_SAFETY_FACTOR: float = 10.0
MARGINAL_WLL_SAFETY_FACTOR: float = 11.0
OSHA_HAZE_PEL_MG_M3: float = 5.0
MARGINAL_HAZE_MG_M3: float = 4.0
MAX_SYNC_TOLERANCE_MS: float = 20.0
DEFAULT_REACTION_SEC: float = 0.25
INVALID_PHYSICS_SENTINEL: float = -1.0
HAZARD_HAZE_SENTINEL_MG_M3: float = 99.0

_FALLBACK_DOMAIN_STUNT_PROFILES: Dict[str, Dict[str, Any]] = {
    "automotive_robotics": {
        "discipline": StuntDisciplineEnum.PRECISION_DRIVING,
        "vehicle_speed_kmh": 65.0,
        "surface_friction_mu": 0.78,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 32.0,
        "rated_breaking_strength_kn": 85.0,
        "dynamic_load_kg": 240.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.85,
        "sync_tolerance_ms": 10.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.SMPTE_TIMECODE_PULSE,
        "effect_type": "Wetdown tire mist & tracking arm camera car sync",
        "anchor_point_label": "TRACK-GANTRY-A1 (Certified Steel I-Beam)",
        "exclusion_radius_m": 32.0,
        "requires_stunt_coi_rider": True,
    },
    "culinary_asmr": {
        "discipline": StuntDisciplineEnum.TABLETOP_FLUID_RIG,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.70,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 4.0,
        "rated_breaking_strength_kn": 22.0,
        "dynamic_load_kg": 35.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.35,
        "sync_tolerance_ms": 8.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.PNEUMATIC_SOLENOID,
        "effect_type": "High-speed pressurized steam & macro pour solenoid",
        "anchor_point_label": "TABLETOP-TRUSS-B1 (Speed-Rail Overhead Grid)",
        "exclusion_radius_m": 3.5,
        "requires_stunt_coi_rider": False,
    },
    "luxury_fashion": {
        "discipline": StuntDisciplineEnum.ATMOSPHERIC_WIND_HAZE,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.70,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 5.0,
        "rated_breaking_strength_kn": 30.0,
        "dynamic_load_kg": 60.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 1.10,
        "sync_tolerance_ms": 12.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.DMX_RELAY,
        "effect_type": "DMX silent turbine silk wind & MDG glycol atmosphere",
        "anchor_point_label": "STAGE-GRID-C2 (Rated Box-Truss Point)",
        "exclusion_radius_m": 4.5,
        "requires_stunt_coi_rider": False,
    },
    "kinetic_action": {
        "discipline": StuntDisciplineEnum.WIRE_RIGGING_STUNT,
        "vehicle_speed_kmh": 32.0,
        "surface_friction_mu": 0.72,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 15.0,
        "rated_breaking_strength_kn": 65.0,
        "dynamic_load_kg": 180.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.95,
        "sync_tolerance_ms": 10.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.MANUAL_DEADMAN_SWITCH,
        "effect_type": "2-axis high-speed performer wire arrest & air-mortar debris",
        "anchor_point_label": "FLY-RIG-PRIMARY-D1 (ANSI E1.47 Dual-Shackle Bridle)",
        "exclusion_radius_m": 15.0,
        "requires_stunt_coi_rider": True,
    },
    "tech_hardware": {
        "discipline": StuntDisciplineEnum.PNEUMATIC_ESD_BENCH,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.75,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 4.0,
        "rated_breaking_strength_kn": 25.0,
        "dynamic_load_kg": 40.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.20,
        "sync_tolerance_ms": 6.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.PNEUMATIC_SOLENOID,
        "effect_type": "Zero-static nitrogen air-knife & ESD motion gantry",
        "anchor_point_label": "CLEANROOM-GANTRY-E1 (Grounded Aluminum Truss)",
        "exclusion_radius_m": 3.0,
        "requires_stunt_coi_rider": False,
    },
    "architectural_sanctuary": {
        "discipline": StuntDisciplineEnum.STRUCTURAL_WATER_WEATHER,
        "vehicle_speed_kmh": 0.0,
        "surface_friction_mu": 0.68,
        "reaction_sec": 0.25,
        "perimeter_setback_m": 6.0,
        "rated_breaking_strength_kn": 45.0,
        "dynamic_load_kg": 110.0,
        "arrest_g_factor": 2.0,
        "haze_mg_m3": 0.65,
        "sync_tolerance_ms": 12.0,
        "trigger_mode": PracticalSfxTriggerModeEnum.DMX_RELAY,
        "effect_type": "Overhead rain-bar curtain & laminar wind louver",
        "anchor_point_label": "RAIN-TOWER-F1 (Ballasted Condors & Truss Span)",
        "exclusion_radius_m": 6.0,
        "requires_stunt_coi_rider": False,
    },
}


def _to_plain(obj: Any) -> Any:
    if obj is None:
        return None
    if hasattr(obj, "value"):
        return obj.value
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    return obj


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _pick_enum(enum_cls: Any, raw: Any, default: Any) -> Any:
    if isinstance(raw, enum_cls):
        return raw
    if raw is None:
        return default
    key = str(raw).strip().lower()
    for member in enum_cls:
        if member.name.lower() == key or str(member.value).lower() == key:
            return member
    for member in enum_cls:
        if key and (key in member.name.lower() or key in str(member.value).lower()):
            return member
    return default


def _try_float(val: Any) -> Tuple[bool, float]:
    if isinstance(val, bool) or val is None:
        return (False, 0.0)
    try:
        f = float(val)
    except (TypeError, ValueError):
        return (False, 0.0)
    if not math.isfinite(f):
        return (False, 0.0)
    return (True, f)


def _sanitize_csv_cell(val: Any) -> str:
    """Neutralizes spreadsheet formula injection (including leading whitespace/control chars) for CSV cells."""
    raw = str(val if val is not None else "")
    text = re.sub(r"[\r\n\x00-\x1f]+", " ", raw).strip()
    if not text:
        return ""
    if text[0] in ("=", "+", "-", "@"):
        # Allow pure signed numeric literals like "-1.5" or "+2.0"
        if not re.match(r"^[+-]?\d+(?:\.\d+)?$", text):
            return "'" + text
    return text


_csv_cell = _sanitize_csv_cell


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
    if arch_str in _FALLBACK_DOMAIN_STUNT_PROFILES:
        return arch_str
    corpus = f"{_get(bible, 'project_title', '')} {_get(bible, 'logline', '')}".lower()
    if any(k in corpus for k in ("car", "auto", "vehicle", "robot", "ev ", "motor", "hypercar", "drift")):
        return "automotive_robotics"
    if any(k in corpus for k in ("food", "culinary", "kitchen", "coffee", "chef", "matcha", "pour")):
        return "culinary_asmr"
    if any(k in corpus for k in ("fashion", "luxury", "couture", "perfume", "watch", "silk")):
        return "luxury_fashion"
    if any(k in corpus for k in ("stunt", "parkour", "action", "sport", "sprint", "kinetic", "wire")):
        return "kinetic_action"
    if any(k in corpus for k in ("phone", "laptop", "chip", "hardware", "device", "tech", "silicon")):
        return "tech_hardware"
    return "architectural_sanctuary"


def _parse_scene_duration_sec(scene: Any, default_sec: float = 8.0) -> float:
    ts = str(_get(scene, "timestamp_range", "") or "")
    m_ext = re.search(r"\+(\d+(?:\.\d+)?)\s*s", ts, re.IGNORECASE)
    if m_ext:
        return max(1.0, float(m_ext.group(1)))
    times = re.findall(r"(\d{1,2}):(\d{2})", ts)
    if len(times) >= 2:
        start_s = int(times[0][0]) * 60 + int(times[0][1])
        end_s = int(times[1][0]) * 60 + int(times[1][1])
        if end_s > start_s:
            return float(end_s - start_s)
    return default_sec


def _seconds_to_smpte(total_seconds: float, fps: int = 24, base_hour: int = 1) -> str:
    ok_fps, fps_f = _try_float(fps)
    safe_fps = max(1, int(fps_f) if ok_fps and fps_f > 0.0 else 24)
    ok_sec, sec_f = _try_float(total_seconds)
    sec = max(0.0, sec_f) if ok_sec else 0.0
    safe_hour = int(base_hour) if not isinstance(base_hour, bool) and isinstance(base_hour, int) else 1
    total_frames = int(round(sec * safe_fps))
    ff = total_frames % safe_fps
    rem_sec = total_frames // safe_fps
    ss = rem_sec % 60
    rem_min = rem_sec // 60
    mm = rem_min % 60
    hh = (safe_hour + (rem_min // 60)) % 24
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def compute_stopping_distance_m(
    speed_kmh: float,
    friction_mu: float,
    reaction_sec: float = DEFAULT_REACTION_SEC,
) -> float:
    """Computes total vehicle stopping distance in meters: d = v*t_react + v^2 / (2*mu*g).

    Returns ``INVALID_PHYSICS_SENTINEL`` (-1.0) on non-finite, negative speed, non-positive
    friction coefficient, or negative reaction time so callers can deterministically flag
    ``HOLD_RIGGING_VIOLATION`` without raising ``ZeroDivisionError`` or emitting NaN/Inf.
    """
    ok_s, spd = _try_float(speed_kmh)
    ok_mu, mu = _try_float(friction_mu)
    ok_r, react = _try_float(reaction_sec)
    if not (ok_s and ok_mu and ok_r):
        return INVALID_PHYSICS_SENTINEL
    if spd < 0.0 or mu <= 0.0 or react < 0.0:
        return INVALID_PHYSICS_SENTINEL
    if spd == 0.0:
        return 0.0
    v_ms = spd / 3.6
    d_react = v_ms * react
    d_brake = (v_ms * v_ms) / (2.0 * mu * GRAVITY_M_S2)
    total = d_react + d_brake
    if not math.isfinite(total):
        return INVALID_PHYSICS_SENTINEL
    return round(total, 3)


def compute_rigging_wll_safety_factor(
    rated_breaking_strength_kn: float,
    dynamic_load_kg: float,
    arrest_g_factor: float = 2.0,
) -> float:
    """Computes ANSI E1.47 / OSHA Working Load Limit safety factor for overhead/wire rigging.

    Formula: ``(rated_breaking_strength_kn * 1000.0) / (dynamic_load_kg * 9.80665 * arrest_g_factor)``.
    Returns ``0.0`` on any non-finite or non-positive input (never raises ``ZeroDivisionError``;
    guaranteed ``< 10.0`` so WLL verification fails safely).
    """
    ok_rbs, rbs = _try_float(rated_breaking_strength_kn)
    ok_load, mass = _try_float(dynamic_load_kg)
    ok_g, g_fac = _try_float(arrest_g_factor)
    if not (ok_rbs and ok_load and ok_g):
        return 0.0
    if rbs <= 0.0 or mass <= 0.0 or g_fac <= 0.0:
        return 0.0
    denom = mass * GRAVITY_M_S2 * g_fac
    if denom <= 0.0 or not math.isfinite(denom):
        return 0.0
    sf = (rbs * 1000.0) / denom
    if not math.isfinite(sf) or sf < 0.0:
        return 0.0
    return round(sf, 2)


def compute_cumulative_haze_mg_m3(
    scene_haze_values: List[float],
    continuous_mode: bool,
) -> float:
    """Computes peak theatrical haze concentration (mg/m3) against the OSHA 5.0 mg/m3 PEL.

    - Mode A (``continuous_mode=False``): discrete scenes with stage ventilation reset -> ``max(vals)``.
    - Mode B (``continuous_mode=True``): unbroken continuous shot buildup -> time-ordered accumulation
      ``cum = cum * 0.85 + v`` at each scene, returning ``max(cum_series)``.
    Non-finite or negative entries map to ``HAZARD_HAZE_SENTINEL_MG_M3`` (99.0) so OSHA PEL
    violation triggers fail-closed.
    """
    if not scene_haze_values:
        return 0.0
    clean_vals: List[float] = []
    for raw in scene_haze_values:
        ok, val = _try_float(raw)
        if not ok or val < 0.0:
            clean_vals.append(HAZARD_HAZE_SENTINEL_MG_M3)
        else:
            clean_vals.append(val)
    if not continuous_mode:
        return round(max(clean_vals, default=0.0), 3)
    cum = 0.0
    peak = 0.0
    for v in clean_vals:
        cum = cum * 0.85 + v
        if not math.isfinite(cum):
            return HAZARD_HAZE_SENTINEL_MG_M3
        if cum > peak:
            peak = cum
    return round(peak, 3)


def format_stunt_sfx_token(
    spec: Any,
    bible: Optional[MasterProductionBible] = None,
) -> str:
    """Formats the machine-parseable ``[STUNT_SFX: ...]`` telemetry token (PM-FEAT-061)."""
    if isinstance(spec, SceneStuntSfxSpec):
        if spec.stunt_sfx_token:
            return spec.stunt_sfx_token
        disc_val = spec.discipline.value if hasattr(spec.discipline, "value") else str(spec.discipline)
        st_val = spec.clearance_status.value if hasattr(spec.clearance_status, "value") else str(spec.clearance_status)
        return (
            f"[STUNT_SFX: RIG={disc_val} | WLL={float(spec.wll_safety_factor):.1f}x | "
            f"STOP={float(spec.stopping_distance_m):.1f}m | HAZE={float(spec.haze_mg_m3):.2f}mg/m3 | "
            f"SYNC=+/-{float(spec.sync_tolerance_ms):.0f}ms | {st_val}]"
        )

    if isinstance(spec, MasterStuntSfxManifest):
        if spec.stunt_sfx_token:
            return spec.stunt_sfx_token
        primary_disc = (
            spec.scene_specs[0].discipline.value
            if spec.scene_specs and hasattr(spec.scene_specs[0].discipline, "value")
            else str(spec.commercial_domain or "atmospheric_wind_haze")
        )
        st_val = spec.clearance_status.value if hasattr(spec.clearance_status, "value") else str(spec.clearance_status)
        return (
            f"[STUNT_SFX: RIG={primary_disc} | WLL={float(spec.min_wll_safety_factor):.1f}x | "
            f"STOP={float(spec.max_stopping_distance_m):.1f}m | HAZE={float(spec.peak_haze_mg_m3):.2f}mg/m3 | "
            f"SYNC=+/-{float(spec.max_sync_tolerance_ms):.0f}ms | {st_val}]"
        )

    if isinstance(spec, MasterProductionBible):
        existing = _get(spec, "master_stunt_sfx", None) or _get(spec, "stunt_sfx", None)
        manifest = existing if isinstance(existing, MasterStuntSfxManifest) else compile_stunt_sfx_manifest(spec)
        return format_stunt_sfx_token(manifest)

    sc_spec = _get(spec, "stunt_sfx_spec", None) or _get(spec, "stunt_sfx", None)
    if isinstance(sc_spec, SceneStuntSfxSpec):
        return format_stunt_sfx_token(sc_spec)

    sc_idx = int(_get(spec, "scene_index", None) or _get(spec, "scene_number", 1) or 1)
    if bible is not None:
        existing = _get(bible, "master_stunt_sfx", None)
        manifest = existing if isinstance(existing, MasterStuntSfxManifest) else compile_stunt_sfx_manifest(bible)
        matched = next((s for s in manifest.scene_specs if int(s.scene_number) == sc_idx), None)
        if matched is not None:
            return format_stunt_sfx_token(matched)

    return "[STUNT_SFX: RIG=atmospheric_wind_haze | WLL=12.0x | STOP=0.0m | HAZE=0.50mg/m3 | SYNC=+/-12ms | physics_cleared]"


def compile_stunt_sfx_manifest(
    bible: MasterProductionBible,
    domain_profile: Optional[Dict[str, Any]] = None,
    fps: int = 24,
) -> MasterStuntSfxManifest:
    """Compiles ``MasterStuntSfxManifest`` with rigging WLL physics, stopping distance & OSHA haze checks (PM-FEAT-061)."""
    arch = _resolve_domain_key(bible, domain_profile)
    base_prof = dict(_FALLBACK_DOMAIN_STUNT_PROFILES[arch])
    override = dict(domain_profile or {})
    merged = {**base_prof, **override}
    scene_overrides_raw = override.get("scene_overrides") or {}

    title = str(_get(bible, "project_title", "Omni Production") or "Omni Production")
    mode_obj = _get(bible, "storytelling_mode", StorytellingMode.MODE_A_PARALLEL_CUT)
    mode_val = mode_obj.value if hasattr(mode_obj, "value") else str(mode_obj)
    is_mode_b = (
        mode_obj == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        or str(mode_val).lower() == StorytellingMode.MODE_B_CONTINUOUS_CHAIN.value
    )

    scenes = list(_get(bible, "scenes", None) or [])
    attach_scenes = bool(scenes)
    if not scenes:
        scenes = [
            ScenePromptSpec(
                scene_index=1,
                timestamp_range="00:00 - 00:08",
                scene_title="Primary Stunt & SFX Setup",
                omni_prose_prompt=f"{title} physical choreography and practical SFX pass.",
            )
        ]

    scene_specs: List[SceneStuntSfxSpec] = []
    rigging_loads: List[RiggingLoadSpec] = []
    sfx_cues: List[PracticalSfxCueSpec] = []
    compliance_notes: List[str] = []
    raw_haze_inputs: List[float] = []

    cursor_sec = 0.0
    for idx, sc in enumerate(scenes, start=1):
        sc_num = int(_get(sc, "scene_index", idx) or idx)
        sc_ov = {}
        if isinstance(scene_overrides_raw, dict):
            sc_ov = dict(scene_overrides_raw.get(sc_num) or scene_overrides_raw.get(str(sc_num)) or {})
        cfg = {**merged, **sc_ov}

        discipline = _pick_enum(
            StuntDisciplineEnum,
            cfg.get("discipline"),
            base_prof["discipline"],
        )
        trigger_mode = _pick_enum(
            PracticalSfxTriggerModeEnum,
            cfg.get("trigger_mode"),
            base_prof["trigger_mode"],
        )

        raw_speed = cfg.get("vehicle_speed_kmh", base_prof["vehicle_speed_kmh"])
        raw_mu = cfg.get("surface_friction_mu", base_prof["surface_friction_mu"])
        raw_react = cfg.get("reaction_sec", base_prof["reaction_sec"])
        raw_rbs = cfg.get("rated_breaking_strength_kn", base_prof["rated_breaking_strength_kn"])
        raw_mass = cfg.get("dynamic_load_kg", base_prof["dynamic_load_kg"])
        raw_g = cfg.get("arrest_g_factor", base_prof["arrest_g_factor"])
        raw_haze = cfg.get("haze_mg_m3", base_prof["haze_mg_m3"])
        raw_sync = cfg.get("sync_tolerance_ms", base_prof["sync_tolerance_ms"])
        raw_setback = cfg.get("perimeter_setback_m", base_prof["perimeter_setback_m"])
        raw_excl = cfg.get("exclusion_radius_m", base_prof.get("exclusion_radius_m", raw_setback))

        invalid_reasons: List[str] = []

        stop_d_raw = compute_stopping_distance_m(raw_speed, raw_mu, raw_react)
        if stop_d_raw < 0.0:
            invalid_reasons.append("invalid kinematic stopping-distance input (speed/friction/reaction)")
            stop_d = 0.0
        else:
            stop_d = stop_d_raw

        ok_spd, safe_speed = _try_float(raw_speed)
        if not ok_spd or safe_speed < 0.0:
            safe_speed = 0.0
        ok_mu, safe_mu = _try_float(raw_mu)
        if not ok_mu or safe_mu <= 0.0:
            safe_mu = 0.0

        wll_sf = compute_rigging_wll_safety_factor(raw_rbs, raw_mass, raw_g)
        ok_rbs, safe_rbs = _try_float(raw_rbs)
        ok_mass, safe_mass = _try_float(raw_mass)
        ok_g, safe_g = _try_float(raw_g)
        if not (ok_rbs and safe_rbs > 0.0 and ok_mass and safe_mass > 0.0 and ok_g and safe_g > 0.0):
            invalid_reasons.append("invalid rigging load input (RBS/mass/arrest-G <= 0 or non-finite)")
        safe_rbs = max(0.0, safe_rbs) if ok_rbs else 0.0
        safe_mass = max(0.0, safe_mass) if ok_mass else 0.0
        safe_g = max(0.0, safe_g) if ok_g else 0.0

        wll_compliant = wll_sf >= MIN_WLL_SAFETY_FACTOR

        ok_haze, safe_haze = _try_float(raw_haze)
        if not ok_haze:
            safe_haze = HAZARD_HAZE_SENTINEL_MG_M3
            invalid_reasons.append("non-finite haze concentration")
            raw_haze_inputs.append(float("nan"))
        elif safe_haze < 0.0:
            invalid_reasons.append("negative haze concentration")
            raw_haze_inputs.append(safe_haze)
            safe_haze = HAZARD_HAZE_SENTINEL_MG_M3
        else:
            raw_haze_inputs.append(safe_haze)

        ok_sync, safe_sync = _try_float(raw_sync)
        if not ok_sync or safe_sync < 0.0:
            invalid_reasons.append("invalid SFX sync tolerance")
            safe_sync = MAX_SYNC_TOLERANCE_MS + 10.0

        ok_setback, safe_setback = _try_float(raw_setback)
        if not ok_setback or safe_setback < 0.0:
            invalid_reasons.append("invalid perimeter setback")
            safe_setback = 0.0

        ok_excl, safe_excl = _try_float(raw_excl)
        if not ok_excl or safe_excl < 0.0:
            safe_excl = max(3.0, safe_setback)

        # Also respect scene safety_risk exclusion zone if higher and caller didn't override setback down
        sc_safety = _get(sc, "safety_risk", None)
        if sc_safety is not None and "perimeter_setback_m" not in override and "perimeter_setback_m" not in sc_ov:
            ok_sz, sz_val = _try_float(_get(sc_safety, "max_exclusion_zone_m", 0.0))
            if ok_sz and sz_val > safe_setback:
                safe_setback = round(sz_val, 2)

        # Determine scene clearance status
        scene_violations: List[str] = list(invalid_reasons)
        scene_marginals: List[str] = []
        if not wll_compliant:
            scene_violations.append(f"WLL {wll_sf:.2f}x < {MIN_WLL_SAFETY_FACTOR:.1f}x ANSI/OSHA floor")
        elif wll_sf < MARGINAL_WLL_SAFETY_FACTOR:
            scene_marginals.append(f"WLL {wll_sf:.2f}x within marginal band (< {MARGINAL_WLL_SAFETY_FACTOR:.1f}x)")

        if safe_haze > OSHA_HAZE_PEL_MG_M3:
            scene_violations.append(f"Haze {safe_haze:.2f}mg/m3 > {OSHA_HAZE_PEL_MG_M3:.1f}mg/m3 OSHA PEL")
        elif safe_haze > MARGINAL_HAZE_MG_M3:
            scene_marginals.append(f"Haze {safe_haze:.2f}mg/m3 approaching OSHA PEL")

        if stop_d > safe_setback + 1e-6:
            scene_violations.append(
                f"Stopping distance {stop_d:.2f}m exceeds perimeter setback {safe_setback:.2f}m"
            )
        elif stop_d > 0.0 and safe_setback < stop_d * 1.15:
            scene_marginals.append(
                f"Perimeter setback {safe_setback:.2f}m has <15% margin over stopping distance {stop_d:.2f}m"
            )

        if safe_sync > MAX_SYNC_TOLERANCE_MS:
            scene_violations.append(f"SFX sync tolerance +/-{safe_sync:.1f}ms > {MAX_SYNC_TOLERANCE_MS:.0f}ms")

        if scene_violations:
            clearance = StuntPhysicsClearanceEnum.HOLD_RIGGING_VIOLATION
            note_txt = "HOLD: " + "; ".join(scene_violations)
            compliance_notes.append(f"SC{sc_num:02d}: {note_txt}")
        elif scene_marginals:
            clearance = StuntPhysicsClearanceEnum.MARGINAL_REVIEW
            note_txt = "REVIEW: " + "; ".join(scene_marginals)
            compliance_notes.append(f"SC{sc_num:02d}: {note_txt}")
        else:
            clearance = StuntPhysicsClearanceEnum.PHYSICS_CLEARED
            note_txt = (
                f"Cleared {discipline.value}: WLL={wll_sf:.1f}x, stop={stop_d:.1f}m/"
                f"setback={safe_setback:.1f}m, haze={safe_haze:.2f}mg/m3, sync=+/-{safe_sync:.0f}ms."
            )

        sc_spec = SceneStuntSfxSpec(
            scene_number=sc_num,
            discipline=discipline,
            vehicle_speed_kmh=round(safe_speed, 2),
            surface_friction_mu=round(safe_mu, 3),
            stopping_distance_m=round(stop_d, 3),
            perimeter_setback_m=round(safe_setback, 2),
            wll_safety_factor=round(wll_sf, 2),
            haze_mg_m3=round(safe_haze, 3),
            sync_tolerance_ms=round(safe_sync, 2),
            clearance_status=clearance,
            stunt_sfx_token="",
            notes=note_txt,
        )
        sc_spec.stunt_sfx_token = format_stunt_sfx_token(sc_spec)
        scene_specs.append(sc_spec)

        if attach_scenes and isinstance(sc, ScenePromptSpec):
            sc.stunt_sfx_spec = sc_spec

        rigging_loads.append(
            RiggingLoadSpec(
                rig_id=f"RIG-SC{sc_num:02d}-01",
                scene_number=sc_num,
                discipline=discipline,
                rated_breaking_strength_kn=round(safe_rbs, 2),
                dynamic_load_kg=round(safe_mass, 2),
                arrest_g_factor=round(safe_g, 2),
                wll_safety_factor=round(wll_sf, 2),
                wll_compliant=wll_compliant,
                anchor_point_label=str(cfg.get("anchor_point_label", base_prof["anchor_point_label"])),
                notes=note_txt,
            )
        )

        cue_tc = _seconds_to_smpte(cursor_sec + 1.5, fps=fps, base_hour=1)
        sfx_cues.append(
            PracticalSfxCueSpec(
                cue_id=f"SFX-SC{sc_num:02d}-01",
                scene_number=sc_num,
                effect_type=str(cfg.get("effect_type", base_prof["effect_type"])),
                trigger_tc_smpte=cue_tc,
                trigger_mode=trigger_mode,
                sync_tolerance_ms=round(safe_sync, 2),
                haze_mg_m3=round(safe_haze, 3),
                exclusion_radius_m=round(max(safe_excl, stop_d), 2),
                notes=f"Trigger via {trigger_mode.value} @ {cue_tc} (tolerance +/-{safe_sync:.0f}ms).",
            )
        )

        cursor_sec += _parse_scene_duration_sec(sc, default_sec=8.0)

    min_wll = round(min((s.wll_safety_factor for s in scene_specs), default=0.0), 2)
    max_stop = round(max((s.stopping_distance_m for s in scene_specs), default=0.0), 3)
    peak_haze = compute_cumulative_haze_mg_m3(raw_haze_inputs, continuous_mode=is_mode_b)
    max_sync = round(max((s.sync_tolerance_ms for s in scene_specs), default=12.0), 2)

    if is_mode_b and peak_haze > OSHA_HAZE_PEL_MG_M3:
        compliance_notes.append(
            f"Mode B cumulative haze {peak_haze:.2f}mg/m3 exceeds OSHA PEL {OSHA_HAZE_PEL_MG_M3:.1f}mg/m3 without ventilation reset."
        )

    any_hold = (
        any(s.clearance_status == StuntPhysicsClearanceEnum.HOLD_RIGGING_VIOLATION for s in scene_specs)
        or min_wll < MIN_WLL_SAFETY_FACTOR
        or peak_haze > OSHA_HAZE_PEL_MG_M3
        or max_sync > MAX_SYNC_TOLERANCE_MS
    )
    any_marginal = (
        any(s.clearance_status == StuntPhysicsClearanceEnum.MARGINAL_REVIEW for s in scene_specs)
        or peak_haze > MARGINAL_HAZE_MG_M3
    )
    if any_hold:
        master_status = StuntPhysicsClearanceEnum.HOLD_RIGGING_VIOLATION
    elif any_marginal:
        master_status = StuntPhysicsClearanceEnum.MARGINAL_REVIEW
    else:
        master_status = StuntPhysicsClearanceEnum.PHYSICS_CLEARED

    all_cleared = master_status == StuntPhysicsClearanceEnum.PHYSICS_CLEARED
    requires_coi_rider = bool(
        override.get("requires_stunt_coi_rider")
        if "requires_stunt_coi_rider" in override
        else (
            base_prof["requires_stunt_coi_rider"]
            or any(
                s.discipline in (StuntDisciplineEnum.PRECISION_DRIVING, StuntDisciplineEnum.WIRE_RIGGING_STUNT)
                for s in scene_specs
            )
            or max_stop > 0.0
        )
    )
    if not compliance_notes:
        compliance_notes.append(
            f"All {len(scene_specs)} scene rigging & practical SFX physics specs cleared (min WLL={min_wll:.1f}x, peak haze={peak_haze:.2f}mg/m3)."
        )

    manifest = MasterStuntSfxManifest(
        project_title=title,
        commercial_domain=arch,
        storytelling_mode=mode_val,
        stunt_sfx_token="",
        rig_count=len(rigging_loads),
        min_wll_safety_factor=min_wll,
        max_stopping_distance_m=max_stop,
        peak_haze_mg_m3=peak_haze,
        max_sync_tolerance_ms=max_sync,
        all_physics_cleared=all_cleared,
        requires_stunt_coi_rider=requires_coi_rider,
        clearance_status=master_status,
        scene_specs=scene_specs,
        rigging_loads=rigging_loads,
        sfx_cues=sfx_cues,
        compliance_notes=compliance_notes,
    )
    manifest.stunt_sfx_token = format_stunt_sfx_token(manifest)
    return manifest


synthesize_stunt_sfx_manifest = compile_stunt_sfx_manifest


def _resolve_manifest(
    manifest_or_bible: Union[MasterStuntSfxManifest, MasterProductionBible],
    fps: int = 24,
) -> MasterStuntSfxManifest:
    if isinstance(manifest_or_bible, MasterStuntSfxManifest):
        return manifest_or_bible
    existing = _get(manifest_or_bible, "master_stunt_sfx", None) or _get(manifest_or_bible, "stunt_sfx", None)
    if isinstance(existing, MasterStuntSfxManifest) and existing.scene_specs:
        return existing
    return compile_stunt_sfx_manifest(manifest_or_bible, fps=fps)


def export_stunt_sfx_json(
    manifest: Union[MasterStuntSfxManifest, MasterProductionBible],
    output_path: Union[str, Path],
) -> Path:
    """Exports ``MasterStuntSfxManifest`` to strict finite JSON (``allow_nan=False``)."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_path, "stunt_sfx_manifest.json")
    payload = json.dumps(resolved.model_dump(mode="json"), indent=2, allow_nan=False)
    target.write_text(payload, encoding="utf-8")
    return target


def export_rigging_load_physics_csv(
    manifest: Union[MasterStuntSfxManifest, MasterProductionBible],
    output_path: Union[str, Path],
) -> Path:
    """Exports per-rig ANSI E1.47 / OSHA WLL physics table to ``rigging_load_physics.csv``."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_path, "rigging_load_physics.csv")
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "rig_id",
        "scene_number",
        "discipline",
        "rated_breaking_strength_kn",
        "dynamic_load_kg",
        "arrest_g_factor",
        "wll_safety_factor",
        "wll_compliant",
        "anchor_point_label",
        "notes",
    ])
    for rig in resolved.rigging_loads:
        disc_val = rig.discipline.value if hasattr(rig.discipline, "value") else str(rig.discipline)
        writer.writerow([
            _csv_cell(rig.rig_id),
            int(rig.scene_number),
            _csv_cell(disc_val),
            f"{float(rig.rated_breaking_strength_kn):.2f}",
            f"{float(rig.dynamic_load_kg):.2f}",
            f"{float(rig.arrest_g_factor):.2f}",
            f"{float(rig.wll_safety_factor):.2f}",
            str(bool(rig.wll_compliant)),
            _csv_cell(rig.anchor_point_label),
            _csv_cell(rig.notes),
        ])
    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def export_sfx_cue_trigger_csv(
    manifest: Union[MasterStuntSfxManifest, MasterProductionBible],
    output_path: Union[str, Path],
) -> Path:
    """Exports SMPTE-locked practical SFX trigger cue sheet to ``sfx_cue_trigger_sheet.csv``."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_path, "sfx_cue_trigger_sheet.csv")
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "cue_id",
        "scene_number",
        "effect_type",
        "trigger_tc_smpte",
        "trigger_mode",
        "sync_tolerance_ms",
        "haze_mg_m3",
        "exclusion_radius_m",
        "notes",
    ])
    for cue in resolved.sfx_cues:
        tm_val = cue.trigger_mode.value if hasattr(cue.trigger_mode, "value") else str(cue.trigger_mode)
        writer.writerow([
            _csv_cell(cue.cue_id),
            int(cue.scene_number),
            _csv_cell(cue.effect_type),
            _csv_cell(cue.trigger_tc_smpte),
            _csv_cell(tm_val),
            f"{float(cue.sync_tolerance_ms):.2f}",
            f"{float(cue.haze_mg_m3):.3f}",
            f"{float(cue.exclusion_radius_m):.2f}",
            _csv_cell(cue.notes),
        ])
    target.write_text(buf.getvalue(), encoding="utf-8")
    return target


def export_stunt_tech_plan_markdown(
    manifest: Union[MasterStuntSfxManifest, MasterProductionBible],
    output_path: Union[str, Path],
) -> Path:
    """Exports Stunt Coordinator & Practical SFX Engineering Technical Plan to Markdown."""
    resolved = _resolve_manifest(manifest)
    target = _resolve_out_file(output_path, "stunt_coordinator_tech_plan.md")
    status_val = resolved.clearance_status.value if hasattr(resolved.clearance_status, "value") else str(resolved.clearance_status)

    lines: List[str] = [
        f"# Stunt Rigging & Practical SFX Engineering Tech Plan — {resolved.project_title}",
        "",
        f"- **Telemetry Token**: `{resolved.stunt_sfx_token}`",
        f"- **Commercial Domain**: `{resolved.commercial_domain}`",
        f"- **Storytelling Mode**: `{resolved.storytelling_mode}`",
        f"- **Clearance Status**: `{status_val}` (`all_physics_cleared={resolved.all_physics_cleared}`)",
        f"- **Minimum WLL Safety Factor**: `{resolved.min_wll_safety_factor:.2f}x` (ANSI E1.47 / OSHA Floor `>= {MIN_WLL_SAFETY_FACTOR:.1f}x`)",
        f"- **Max Vehicle Stopping Distance**: `{resolved.max_stopping_distance_m:.2f} m`",
        f"- **Peak Theatrical Haze**: `{resolved.peak_haze_mg_m3:.3f} mg/m3` (OSHA PEL `<= {OSHA_HAZE_PEL_MG_M3:.1f} mg/m3`)",
        f"- **Max SFX Sync Tolerance**: `+/-{resolved.max_sync_tolerance_ms:.1f} ms`",
        f"- **Stunt COI Rider Required**: `{resolved.requires_stunt_coi_rider}`",
        "",
        "## Per-Scene Stunt Physics & Clearance Matrix",
        "| Scene | Discipline | Speed (km/h) | Mu | Stopping (m) | Setback (m) | WLL SF | Haze (mg/m3) | Sync (ms) | Status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for sc in resolved.scene_specs:
        disc_v = sc.discipline.value if hasattr(sc.discipline, "value") else str(sc.discipline)
        st_v = sc.clearance_status.value if hasattr(sc.clearance_status, "value") else str(sc.clearance_status)
        lines.append(
            f"| SC{sc.scene_number:02d} | `{disc_v}` | {sc.vehicle_speed_kmh:.1f} | {sc.surface_friction_mu:.2f} | "
            f"{sc.stopping_distance_m:.2f} | {sc.perimeter_setback_m:.2f} | {sc.wll_safety_factor:.2f}x | "
            f"{sc.haze_mg_m3:.3f} | +/-{sc.sync_tolerance_ms:.0f} | `{st_v}` |"
        )

    lines.extend([
        "",
        "## Rigging Load Schedule (ANSI E1.47 / OSHA)",
        "| Rig ID | Scene | RBS (kN) | Dynamic Load (kg) | Arrest G | WLL SF | Compliant | Anchor Point |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for rig in resolved.rigging_loads:
        lines.append(
            f"| `{rig.rig_id}` | SC{rig.scene_number:02d} | {rig.rated_breaking_strength_kn:.1f} | "
            f"{rig.dynamic_load_kg:.1f} | {rig.arrest_g_factor:.1f}g | {rig.wll_safety_factor:.2f}x | "
            f"`{rig.wll_compliant}` | {rig.anchor_point_label} |"
        )

    lines.extend([
        "",
        "## SMPTE Practical SFX Trigger Cues",
        "| Cue ID | Scene | Trigger TC | Mode | Effect | Sync (ms) | Haze (mg/m3) | Exclusion (m) |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for cue in resolved.sfx_cues:
        tm_v = cue.trigger_mode.value if hasattr(cue.trigger_mode, "value") else str(cue.trigger_mode)
        lines.append(
            f"| `{cue.cue_id}` | SC{cue.scene_number:02d} | `{cue.trigger_tc_smpte}` | `{tm_v}` | "
            f"{cue.effect_type} | +/-{cue.sync_tolerance_ms:.0f} | {cue.haze_mg_m3:.3f} | {cue.exclusion_radius_m:.1f} |"
        )

    if resolved.compliance_notes:
        lines.extend(["", "## Compliance & Engineering Notes"])
        for note in resolved.compliance_notes:
            lines.append(f"- {note}")
    lines.append("")

    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def export_stunt_sfx_bundle(
    bible: MasterProductionBible,
    output_dir: Union[str, Path],
    fps: int = 24,
) -> Dict[str, str]:
    """Exports all 4 PM-FEAT-061 stunt rigging & practical SFX deliverables to ``output_dir``."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = _resolve_manifest(bible, fps=fps)
    return {
        "stunt_sfx_json": str(export_stunt_sfx_json(manifest, out_dir / "stunt_sfx_manifest.json")),
        "rigging_load_physics_csv": str(export_rigging_load_physics_csv(manifest, out_dir / "rigging_load_physics.csv")),
        "sfx_cue_trigger_csv": str(export_sfx_cue_trigger_csv(manifest, out_dir / "sfx_cue_trigger_sheet.csv")),
        "stunt_tech_plan_md": str(export_stunt_tech_plan_markdown(manifest, out_dir / "stunt_coordinator_tech_plan.md")),
    }


__all__ = [
    "GRAVITY_M_S2",
    "MIN_WLL_SAFETY_FACTOR",
    "MARGINAL_WLL_SAFETY_FACTOR",
    "OSHA_HAZE_PEL_MG_M3",
    "MAX_SYNC_TOLERANCE_MS",
    "DEFAULT_REACTION_SEC",
    "INVALID_PHYSICS_SENTINEL",
    "compute_stopping_distance_m",
    "compute_rigging_wll_safety_factor",
    "compute_cumulative_haze_mg_m3",
    "format_stunt_sfx_token",
    "compile_stunt_sfx_manifest",
    "synthesize_stunt_sfx_manifest",
    "export_stunt_sfx_json",
    "export_rigging_load_physics_csv",
    "export_sfx_cue_trigger_csv",
    "export_stunt_tech_plan_markdown",
    "export_stunt_sfx_bundle",
]
