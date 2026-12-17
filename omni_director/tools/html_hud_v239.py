"""Modular Dark-Room Cinema HUD Components for PM-FEAT-077 (Set Medic, WBGT/Wind-Chill, 3-dB Noise Dosimetry & EMS Trauma Readiness)
and PM-FEAT-078 (OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI Metamerism & AP1 Gamut Compression).
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, Iterable, List, Optional

from omni_director.schemas import MasterProductionBible, __version__, neutralize_csv_cell
from omni_director.tools.ocio_aces_pipeline import (
    ACES_VERSION,
    DEFAULT_WORKING_SPACE,
    HARD_MAX_AP1_EXCURSION,
    HARD_MIN_CODEC_BIT_DEPTH,
    HARD_MIN_CV_PER_STOP,
    HARD_MIN_SSI_EFFECTIVE,
    HARD_MIN_TLCI_EFFECTIVE,
    MODE_A_MAX_AP1_EXCURSION,
    MODE_A_MAX_IDT_COND,
    MODE_A_MAX_WP_ERR,
    MODE_A_MIN_CV_PER_STOP,
    MODE_A_MIN_SSI,
    MODE_A_MIN_TLCI,
    MODE_B_MAX_AP1_EXCURSION,
    MODE_B_MAX_IDT_COND,
    MODE_B_MAX_WP_ERR,
    MODE_B_MIN_CV_PER_STOP,
    MODE_B_MIN_SSI,
    MODE_B_MIN_TLCI,
    OCIO_PROFILE_VERSION,
    SINGULAR_IDT_DET_FLOOR,
    synthesize_ocio_aces_manifest,
)
from omni_director.tools.set_medic_health import (
    ACOUSTIC_TRAUMA_PEAK_DBC,
    CREW_PER_MEDIC_RATIO,
    EMS_TRAUMA_HARD_ETA_MIN,
    HEAT_STROKE_STOP_WORK_WBGT_C,
    HYPOTHERMIA_FROSTBITE_WIND_CHILL_C,
    MAX_AED_WALK_DISTANCE_M,
    MODE_A_MAX_NOISE_DOSE_PCT,
    MODE_A_MAX_TRAUMA_ETA_MIN,
    MODE_A_MAX_WBGT_EFF_C,
    MODE_A_MIN_WIND_CHILL_C,
    MODE_B_MAX_NOISE_DOSE_PCT,
    MODE_B_MAX_TRAUMA_ETA_MIN,
    MODE_B_MAX_WBGT_EFF_C,
    MODE_B_MIN_WIND_CHILL_C,
    synthesize_set_medic_manifest,
)

__version__ = __version__

_MISSING = object()
_MODE_B_RE = re.compile(
    r"^(?:MODE[\s_-]*B(?=[^a-zA-Z0-9]|$)|B(?=[^a-zA-Z0-9]|$))|(?:\b|_)(?:CONTINUOUS|EXTENSION|ONER|HYBRID)(?:\b|_)",
    re.IGNORECASE,
)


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
    """Normalizes Enum or scalar values to string."""
    if val is None:
        return default
    return str(getattr(val, "value", val))


def _is_mode_b(mode: Any) -> bool:
    """Returns True when storytelling mode is Mode B (Continuous Extension / Oner)."""
    s = _enum_val(mode, default="A").strip()
    return bool(_MODE_B_RE.search(s))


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
    return re.sub(r"[<>&\u2028\u2029]", lambda m: subs[m.group(0)], serialized)


# ---------------------------------------------------------------------------
# PM-FEAT-077: Set Medic, WBGT/Wind-Chill, 3-dB Noise Dosimetry & EMS Readiness
# ---------------------------------------------------------------------------


def _normalize_thermal_spec(thermal: Any) -> Dict[str, Any]:
    """Normalizes thermal WBGT/wind-chill spec or dict, strictly preserving finite 0.0 values."""
    if thermal is None:
        return {
            "ambient_temp_c": 22.0,
            "globe_temp_c": 24.5,
            "relative_humidity_pct": 48.0,
            "wind_speed_kmh": 8.0,
            "clothing_class": "cotton_standard",
            "wbgt_effective_c": 20.4,
            "wind_chill_c": 22.0,
            "work_rest_ratio_label": "Continuous (100% work)",
            "hydration_liters_per_hr": 16.0,
            "active_cooling_or_cover_set": False,
        }
    return {
        "ambient_temp_c": round(_safe_float(_first_present(thermal, ("ambient_temp_c",), 22.0), 22.0), 2),
        "globe_temp_c": round(_safe_float(_first_present(thermal, ("globe_temp_c",), 24.5), 24.5), 2),
        "relative_humidity_pct": round(_safe_float(_first_present(thermal, ("relative_humidity_pct",), 48.0), 48.0), 1),
        "wind_speed_kmh": round(_safe_float(_first_present(thermal, ("wind_speed_kmh",), 8.0), 8.0), 1),
        "clothing_class": _enum_val(_first_present(thermal, ("clothing_class",), "cotton_standard"), "cotton_standard"),
        "wbgt_effective_c": round(_safe_float(_first_present(thermal, ("wbgt_effective_c",), 20.4), 20.4), 2),
        "wind_chill_c": round(_safe_float(_first_present(thermal, ("wind_chill_c",), 22.0), 22.0), 2),
        "work_rest_ratio_label": str(_first_present(thermal, ("work_rest_ratio_label",), "Continuous (100% work)")),
        "hydration_liters_per_hr": round(_safe_float(_first_present(thermal, ("hydration_liters_per_hr",), 16.0), 16.0), 2),
        "active_cooling_or_cover_set": _strict_bool(
            _first_present(thermal, ("active_cooling_or_cover_set",), False), default=False
        ),
    }


def _normalize_noise_spec(noise: Any) -> Dict[str, Any]:
    """Normalizes NIOSH 3-dB noise dosimetry spec or dict, strictly preserving finite 0.0 values."""
    if noise is None:
        return {
            "ambient_spl_dba": 78.0,
            "peak_impulse_dbc": 108.0,
            "hearing_protection_nrr_db": 25.0,
            "effective_spl_dba": 69.0,
            "niosh_noise_dose_pct": 12.5,
        }
    return {
        "ambient_spl_dba": round(_safe_float(_first_present(noise, ("ambient_spl_dba",), 78.0), 78.0), 1),
        "peak_impulse_dbc": round(_safe_float(_first_present(noise, ("peak_impulse_dbc",), 108.0), 108.0), 1),
        "hearing_protection_nrr_db": round(_safe_float(_first_present(noise, ("hearing_protection_nrr_db",), 25.0), 25.0), 1),
        "effective_spl_dba": round(_safe_float(_first_present(noise, ("effective_spl_dba",), 69.0), 69.0), 1),
        "niosh_noise_dose_pct": round(_safe_float(_first_present(noise, ("niosh_noise_dose_pct",), 12.5), 12.5), 2),
    }


def _normalize_ems_spec(ems: Any) -> Dict[str, Any]:
    """Normalizes EMS trauma readiness & AED coverage spec or dict."""
    if ems is None:
        return {
            "crew_headcount": 32,
            "assigned_medic_count": 2,
            "medic_tier": "als_paramedic",
            "als_ambulance_on_site": True,
            "high_risk_activity": False,
            "nearest_level1_trauma_center": "Metro General Level-1 Trauma Center",
            "trauma_eta_min": 8.5,
            "aed_walk_distance_m": 35.0,
        }
    return {
        "crew_headcount": _finite_int(_first_present(ems, ("crew_headcount",), 32), 32),
        "assigned_medic_count": _finite_int(_first_present(ems, ("assigned_medic_count",), 2), 2),
        "medic_tier": _enum_val(_first_present(ems, ("medic_tier",), "als_paramedic"), "als_paramedic"),
        "als_ambulance_on_site": _strict_bool(_first_present(ems, ("als_ambulance_on_site",), True), default=True),
        "high_risk_activity": _strict_bool(_first_present(ems, ("high_risk_activity",), False), default=False),
        "nearest_level1_trauma_center": str(
            _first_present(ems, ("nearest_level1_trauma_center",), "Metro General Level-1 Trauma Center")
        ),
        "trauma_eta_min": round(_safe_float(_first_present(ems, ("trauma_eta_min",), 8.5), 8.5), 1),
        "aed_walk_distance_m": round(_safe_float(_first_present(ems, ("aed_walk_distance_m",), 35.0), 35.0), 1),
    }


def _eval_set_medic_scene_pass(scene: Dict[str, Any], default_mode_b: bool) -> bool:
    """Evaluates whether a normalized Set Medic scene passes all authoritative Mode A/B gates."""
    if str(scene.get("clearance_status", "")).strip().lower() != "cleared":
        return False
    if scene.get("non_healable_holds"):
        return False
    sc_mode_b = _is_mode_b(scene.get("storytelling_mode", "B" if default_mode_b else "A"))
    th = scene["thermal"]
    ns = scene["noise"]
    em = scene["ems"]

    wbgt = th["wbgt_effective_c"]
    active_cool = bool(th.get("active_cooling_or_cover_set", False))
    wbgt_gate = MODE_B_MAX_WBGT_EFF_C if sc_mode_b else MODE_A_MAX_WBGT_EFF_C
    if wbgt > HEAT_STROKE_STOP_WORK_WBGT_C + 1e-9 and not active_cool:
        return False
    if wbgt > wbgt_gate + 1e-9:
        return False

    wc = th["wind_chill_c"]
    wc_gate = MODE_B_MIN_WIND_CHILL_C if sc_mode_b else MODE_A_MIN_WIND_CHILL_C
    if wc < HYPOTHERMIA_FROSTBITE_WIND_CHILL_C - 1e-9 or wc < wc_gate - 1e-9:
        return False

    dose_gate = MODE_B_MAX_NOISE_DOSE_PCT if sc_mode_b else MODE_A_MAX_NOISE_DOSE_PCT
    if ns["niosh_noise_dose_pct"] > dose_gate + 1e-9:
        return False
    if ns["peak_impulse_dbc"] > ACOUSTIC_TRAUMA_PEAK_DBC + 1e-9:
        return False

    eta_gate = MODE_B_MAX_TRAUMA_ETA_MIN if sc_mode_b else MODE_A_MAX_TRAUMA_ETA_MIN
    tier = str(em.get("medic_tier", "")).strip().lower()
    qualified_als = bool(em.get("als_ambulance_on_site", False)) and tier != "emt_basic"
    if em["trauma_eta_min"] > EMS_TRAUMA_HARD_ETA_MIN + 1e-9 and not qualified_als:
        return False
    if not qualified_als and em["trauma_eta_min"] > eta_gate + 1e-9:
        return False
    if bool(em.get("high_risk_activity", False)) and tier == "emt_basic":
        return False
    if em["aed_walk_distance_m"] > MAX_AED_WALK_DISTANCE_M + 1e-9:
        return False
    req_medics = max(1, math.ceil(max(1, int(em["crew_headcount"])) / float(CREW_PER_MEDIC_RATIO)))
    if int(em["assigned_medic_count"]) < req_medics:
        return False
    return True


def synthesize_v239_set_medic_state(bible_or_bundle: Any) -> Dict[str, Any]:
    """Synthesizes PM-FEAT-077 Set Medic, WBGT/Wind-Chill, 3-dB Noise Dosimetry & EMS Trauma state."""
    bible = _unwrap_bible(bible_or_bundle)
    explicit_manifest = _first_present(bible, ("master_set_medic", "set_medic_manifest", "set_medic"), None)
    manifest = explicit_manifest
    if manifest is None and bible is not None:
        try:
            manifest = synthesize_set_medic_manifest(bible)
        except Exception:
            manifest = None

    storytelling_mode = _enum_val(
        _first_present(manifest, ("storytelling_mode",), _first_present(bible, ("storytelling_mode",), "A"))
        if manifest is not None
        else _first_present(bible, ("storytelling_mode",), "A"),
        "A",
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"

    raw_scenes = list(_first_present(manifest, ("scenes", "scene_specs"), []) or [])
    bible_scenes = list(_first_present(bible, ("scenes",), []) or [])

    scenes_payload: List[Dict[str, Any]] = []
    if raw_scenes:
        for i, sc in enumerate(raw_scenes, start=1):
            sc_num = _finite_int(_first_present(sc, ("scene_number", "scene_index"), i), i)
            sc_title = str(_first_present(sc, ("scene_title", "title"), f"Scene {sc_num}"))
            sc_mode = _enum_val(_first_present(sc, ("storytelling_mode",), mode_label), mode_label)
            thermal = _normalize_thermal_spec(_first_present(sc, ("thermal",), None))
            noise = _normalize_noise_spec(_first_present(sc, ("noise",), None))
            ems = _normalize_ems_spec(_first_present(sc, ("ems",), None))
            holds = _str_list(_first_present(sc, ("non_healable_holds",), []))
            for v in _str_list(_first_present(sc, ("violations",), [])):
                if v not in holds:
                    holds.append(v)
            notes = _str_list(_first_present(sc, ("remediation_notes",), []))
            status = _enum_val(_first_present(sc, ("clearance_status",), "cleared" if not holds else "remediation_required"), "cleared")
            scenes_payload.append({
                "scene_number": sc_num,
                "scene_index": sc_num,
                "scene_title": sc_title,
                "storytelling_mode": "B" if _is_mode_b(sc_mode) else "A",
                "thermal": thermal,
                "noise": noise,
                "ems": ems,
                "clearance_status": status,
                "non_healable_holds": holds,
                "remediation_notes": notes,
            })
    elif explicit_manifest is not None:
        # Fail-closed when an explicit manifest is attached with scenes=[]
        scenes_payload = []
    elif bible_scenes:
        for i, bsc in enumerate(bible_scenes, start=1):
            sc_num = _finite_int(_first_present(bsc, ("scene_number", "scene_index"), i), i)
            sc_title = str(_first_present(bsc, ("title", "scene_title", "setting"), f"Scene {sc_num}"))
            scenes_payload.append({
                "scene_number": sc_num,
                "scene_index": sc_num,
                "scene_title": sc_title,
                "storytelling_mode": mode_label,
                "thermal": _normalize_thermal_spec(None),
                "noise": _normalize_noise_spec(None),
                "ems": _normalize_ems_spec(None),
                "clearance_status": "cleared",
                "non_healable_holds": [],
                "remediation_notes": ["Standard set medic standby and shaded hydration station verified."],
            })
    else:
        scenes_payload.append({
            "scene_number": 1,
            "scene_index": 1,
            "scene_title": "Scene 1",
            "storytelling_mode": mode_label,
            "thermal": _normalize_thermal_spec(None),
            "noise": _normalize_noise_spec(None),
            "ems": _normalize_ems_spec(None),
            "clearance_status": "cleared",
            "non_healable_holds": [],
            "remediation_notes": ["Standard set medic standby and shaded hydration station verified."],
        })

    max_wbgt = max((s["thermal"]["wbgt_effective_c"] for s in scenes_payload), default=0.0)
    min_wc = min((s["thermal"]["wind_chill_c"] for s in scenes_payload), default=0.0)
    max_dose = max((s["noise"]["niosh_noise_dose_pct"] for s in scenes_payload), default=0.0)
    max_imp = max((s["noise"]["peak_impulse_dbc"] for s in scenes_payload), default=0.0)
    max_eta = max((s["ems"]["trauma_eta_min"] for s in scenes_payload), default=0.0)
    # thermal.hydration_liters_per_hr is already total crew L/hr from set_medic_health.py (no double-multiplication)
    total_hyd = round(max((s["thermal"]["hydration_liters_per_hr"] for s in scenes_payload), default=0.0), 2)

    manifest_holds: List[str] = []
    for h in _str_list(_first_present(manifest, ("non_healable_holds",), [])) + _str_list(_first_present(manifest, ("violations",), [])):
        if h not in manifest_holds:
            manifest_holds.append(h)
    for s in scenes_payload:
        for h in s["non_healable_holds"]:
            if h not in manifest_holds:
                manifest_holds.append(h)
    if not scenes_payload:
        empty_msg = "EMPTY_SET_MEDIC_MANIFEST_HOLD: Explicit master_set_medic manifest contains zero scenes."
        if empty_msg not in manifest_holds:
            manifest_holds.append(empty_msg)

    all_scenes_ok = bool(scenes_payload) and all(_eval_set_medic_scene_pass(s, mode_b) for s in scenes_payload)
    manifest_status = _enum_val(_first_present(manifest, ("clearance_status",), "cleared"), "cleared").strip().lower()
    manifest_cleared_flag = (
        _strict_bool(_first_present(manifest, ("cleared",), True), default=False)
        if manifest is not None
        else True
    )
    # Never trust spoofed cleared=True when scenes are empty, holds exist, or any scene fails gates
    effective_cleared = bool(
        scenes_payload
        and manifest_cleared_flag
        and manifest_status == "cleared"
        and not manifest_holds
        and all_scenes_ok
    )

    wbgt_gate = MODE_B_MAX_WBGT_EFF_C if mode_b else MODE_A_MAX_WBGT_EFF_C
    wc_gate = MODE_B_MIN_WIND_CHILL_C if mode_b else MODE_A_MIN_WIND_CHILL_C
    dose_gate = MODE_B_MAX_NOISE_DOSE_PCT if mode_b else MODE_A_MAX_NOISE_DOSE_PCT
    eta_gate = MODE_B_MAX_TRAUMA_ETA_MIN if mode_b else MODE_A_MAX_TRAUMA_ETA_MIN

    summary_default = (
        f"Set Medic & Physiology cleared across {len(scenes_payload)} scene(s): "
        f"max WBGT {max_wbgt:.1f}C, max NIOSH dose {max_dose:.1f}%, trauma ETA {max_eta:.1f} min."
        if effective_cleared
        else f"Set Medic HOLD: {len(manifest_holds) or 1} safety hold(s) require EHS remediation."
    )

    return {
        "project_title": str(_first_present(bible, ("project_title",), "Omni Production")),
        "domain_archetype": _enum_val(
            _first_present(manifest, ("domain_archetype",), _first_present(bible, ("domain_archetype",), "kinetic_action"))
            if manifest is not None
            else _first_present(bible, ("domain_archetype",), "kinetic_action"),
            "kinetic_action",
        ),
        "storytelling_mode": mode_label,
        "max_wbgt_effective_c": round(_safe_float(_first_present(manifest, ("max_wbgt_effective_c",), max_wbgt), max_wbgt), 2),
        "min_wind_chill_c": round(_safe_float(_first_present(manifest, ("min_wind_chill_c",), min_wc), min_wc), 2),
        "max_niosh_noise_dose_pct": round(_safe_float(_first_present(manifest, ("max_niosh_noise_dose_pct",), max_dose), max_dose), 2),
        "max_peak_impulse_dbc": round(_safe_float(_first_present(manifest, ("max_peak_impulse_dbc",), max_imp), max_imp), 1),
        "max_trauma_eta_min": round(_safe_float(_first_present(manifest, ("max_trauma_eta_min",), max_eta), max_eta), 1),
        "total_hydration_liters_hr": round(
            _safe_float(_first_present(manifest, ("total_hydration_liters_hr",), total_hyd), total_hyd), 2
        ),
        "cleared": effective_cleared,
        "non_healable_holds": manifest_holds,
        "summary": str(_first_present(manifest, ("summary",), summary_default)) if effective_cleared else (
            str(_first_present(manifest, ("summary",), "")) or summary_default
        ),
        "thresholds": {
            "mode_a_max_wbgt_c": MODE_A_MAX_WBGT_EFF_C,
            "mode_b_max_wbgt_c": MODE_B_MAX_WBGT_EFF_C,
            "max_wbgt_gate_c": wbgt_gate,
            "hard_wbgt_stop_work_c": HEAT_STROKE_STOP_WORK_WBGT_C,
            "mode_a_min_wind_chill_c": MODE_A_MIN_WIND_CHILL_C,
            "mode_b_min_wind_chill_c": MODE_B_MIN_WIND_CHILL_C,
            "min_wind_chill_gate_c": wc_gate,
            "wind_chill_frostbite_c": HYPOTHERMIA_FROSTBITE_WIND_CHILL_C,
            "mode_a_max_dose_pct": MODE_A_MAX_NOISE_DOSE_PCT,
            "mode_b_max_dose_pct": MODE_B_MAX_NOISE_DOSE_PCT,
            "max_dose_gate_pct": dose_gate,
            "niosh_impulse_ceiling_dbc": ACOUSTIC_TRAUMA_PEAK_DBC,
            "mode_a_max_trauma_eta_min": MODE_A_MAX_TRAUMA_ETA_MIN,
            "mode_b_max_trauma_eta_min": MODE_B_MAX_TRAUMA_ETA_MIN,
            "max_trauma_eta_gate_min": eta_gate,
            "hard_trauma_eta_min": EMS_TRAUMA_HARD_ETA_MIN,
            "max_aed_walk_m": MAX_AED_WALK_DISTANCE_M,
            "crew_per_medic_ratio": CREW_PER_MEDIC_RATIO,
        },
        "scenes": scenes_payload,
    }


# ---------------------------------------------------------------------------
# PM-FEAT-078: OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI & AP1 Gamut
# ---------------------------------------------------------------------------


def _normalize_idt_spec(idt: Any, default_working: str = DEFAULT_WORKING_SPACE) -> Dict[str, Any]:
    """Normalizes Camera IDT matrix conditioning & white-point neutrality spec."""
    if idt is None:
        return {
            "camera_space": "arri_logc4_awg4",
            "determinant": 0.9985,
            "condition_number": 2.45,
            "white_point_neutrality_err": 0.0008,
            "working_space": default_working,
        }
    return {
        "camera_space": _enum_val(_first_present(idt, ("camera_space",), "arri_logc4_awg4"), "arri_logc4_awg4"),
        "determinant": round(_safe_float(_first_present(idt, ("determinant",), 0.9985), 0.9985), 5),
        "condition_number": round(_safe_float(_first_present(idt, ("condition_number",), 2.45), 2.45), 3),
        "white_point_neutrality_err": round(_safe_float(_first_present(idt, ("white_point_neutrality_err",), 0.0008), 0.0008), 5),
        "working_space": str(_first_present(idt, ("working_space",), default_working)),
    }


def _normalize_spectral_spec(spectral: Any) -> Dict[str, Any]:
    """Normalizes SSI / TLCI spectral metamerism & CCT balance spec."""
    if spectral is None:
        return {
            "key_cct_k": 5600.0,
            "fill_cct_k": 5400.0,
            "ssi_effective": 86.0,
            "tlci_effective": 94.0,
            "mixed_camera_vendors": False,
        }
    return {
        "key_cct_k": round(_safe_float(_first_present(spectral, ("key_cct_k",), 5600.0), 5600.0), 1),
        "fill_cct_k": round(_safe_float(_first_present(spectral, ("fill_cct_k",), 5400.0), 5400.0), 1),
        "ssi_effective": round(_safe_float(_first_present(spectral, ("ssi_effective",), 86.0), 86.0), 1),
        "tlci_effective": round(_safe_float(_first_present(spectral, ("tlci_effective",), 94.0), 94.0), 1),
        "mixed_camera_vendors": _strict_bool(_first_present(spectral, ("mixed_camera_vendors",), False), default=False),
    }


def _normalize_gamut_spec(gamut: Any) -> Dict[str, Any]:
    """Normalizes AP1 gamut compression, RGC, codec bit-depth & CV/stop quantization spec."""
    if gamut is None:
        return {
            "peak_ap1_rgb": [0.92, 0.78, 0.64],
            "ap1_gamut_excursion_ratio": 0.40,
            "has_negative_ap1_channel": False,
            "rgc_enabled": True,
            "codec_bit_depth": 16,
            "is_half_float_exr": True,
            "dynamic_range_stops": 15.0,
            "cv_per_stop": 1024.0,
            "odt_display_target": "rec2020_pq_1000nit",
        }
    raw_rgb = _first_present(gamut, ("peak_ap1_rgb",), [0.92, 0.78, 0.64])
    rgb_list: List[float] = [0.92, 0.78, 0.64]
    if isinstance(raw_rgb, (list, tuple)) and len(raw_rgb) >= 3:
        rgb_list = [
            round(_safe_float(raw_rgb[0], 0.92), 4),
            round(_safe_float(raw_rgb[1], 0.78), 4),
            round(_safe_float(raw_rgb[2], 0.64), 4),
        ]
    return {
        "peak_ap1_rgb": rgb_list,
        "ap1_gamut_excursion_ratio": round(_safe_float(_first_present(gamut, ("ap1_gamut_excursion_ratio",), 0.40), 0.40), 4),
        "has_negative_ap1_channel": _strict_bool(
            _first_present(gamut, ("has_negative_ap1_channel",), min(rgb_list) < 0.0),
            default=min(rgb_list) < 0.0,
        ),
        "rgc_enabled": _strict_bool(_first_present(gamut, ("rgc_enabled",), True), default=True),
        "codec_bit_depth": _finite_int(_first_present(gamut, ("codec_bit_depth",), 16), 16),
        "is_half_float_exr": _strict_bool(_first_present(gamut, ("is_half_float_exr",), True), default=True),
        "dynamic_range_stops": round(_safe_float(_first_present(gamut, ("dynamic_range_stops",), 15.0), 15.0), 2),
        "cv_per_stop": round(_safe_float(_first_present(gamut, ("cv_per_stop",), 1024.0), 1024.0), 2),
        "odt_display_target": _enum_val(
            _first_present(gamut, ("odt_display_target",), "rec2020_pq_1000nit"),
            "rec2020_pq_1000nit",
        ),
    }


def _eval_ocio_scene_pass(scene: Dict[str, Any], default_mode_b: bool) -> bool:
    """Evaluates whether a normalized OCIO/ACES scene passes all authoritative Mode A/B gates."""
    if str(scene.get("clearance_status", "")).strip().lower() != "cleared":
        return False
    if scene.get("non_healable_holds"):
        return False
    sc_mode_b = _is_mode_b(scene.get("storytelling_mode", "B" if default_mode_b else "A"))
    idt = scene["idt"]
    sp = scene["spectral"]
    g = scene["gamut"]

    ssi_gate = MODE_B_MIN_SSI if sc_mode_b else MODE_A_MIN_SSI
    tlci_gate = MODE_B_MIN_TLCI if sc_mode_b else MODE_A_MIN_TLCI
    cond_gate = MODE_B_MAX_IDT_COND if sc_mode_b else MODE_A_MAX_IDT_COND
    wp_gate = MODE_B_MAX_WP_ERR if sc_mode_b else MODE_A_MAX_WP_ERR
    exc_gate = MODE_B_MAX_AP1_EXCURSION if sc_mode_b else MODE_A_MAX_AP1_EXCURSION
    cv_gate = MODE_B_MIN_CV_PER_STOP if sc_mode_b else MODE_A_MIN_CV_PER_STOP

    if sp["ssi_effective"] < HARD_MIN_SSI_EFFECTIVE - 1e-9 or sp["ssi_effective"] < ssi_gate - 1e-9:
        return False
    if sp["tlci_effective"] < HARD_MIN_TLCI_EFFECTIVE - 1e-9 or sp["tlci_effective"] < tlci_gate - 1e-9:
        return False
    if idt["determinant"] < SINGULAR_IDT_DET_FLOOR - 1e-9:
        return False
    if idt["condition_number"] > cond_gate + 1e-9:
        return False
    if idt["white_point_neutrality_err"] > wp_gate + 1e-9:
        return False
    if g["codec_bit_depth"] < HARD_MIN_CODEC_BIT_DEPTH or g["cv_per_stop"] < HARD_MIN_CV_PER_STOP - 1e-9:
        return False
    if g["cv_per_stop"] < cv_gate - 1e-9:
        return False
    if g["ap1_gamut_excursion_ratio"] > HARD_MAX_AP1_EXCURSION + 1e-9:
        return False
    if g["ap1_gamut_excursion_ratio"] > exc_gate + 1e-9:
        return False
    if g["has_negative_ap1_channel"] and not g["rgc_enabled"]:
        return False
    return True


def synthesize_v239_ocio_aces_state(bible_or_bundle: Any) -> Dict[str, Any]:
    """Synthesizes PM-FEAT-078 OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI & AP1 Gamut state."""
    bible = _unwrap_bible(bible_or_bundle)
    explicit_manifest = _first_present(bible, ("master_ocio_aces", "ocio_aces_manifest", "ocio_pipeline", "ocio_aces"), None)
    manifest = explicit_manifest
    if manifest is None and bible is not None:
        try:
            manifest = synthesize_ocio_aces_manifest(bible)
        except Exception:
            manifest = None

    storytelling_mode = _enum_val(
        _first_present(manifest, ("storytelling_mode",), _first_present(bible, ("storytelling_mode",), "A"))
        if manifest is not None
        else _first_present(bible, ("storytelling_mode",), "A"),
        "A",
    )
    mode_b = _is_mode_b(storytelling_mode)
    mode_label = "B" if mode_b else "A"

    ocio_ver = str(_first_present(manifest, ("ocio_profile_version",), OCIO_PROFILE_VERSION) if manifest is not None else OCIO_PROFILE_VERSION)
    aces_ver = str(_first_present(manifest, ("aces_version",), ACES_VERSION) if manifest is not None else ACES_VERSION)
    working_space = str(_first_present(manifest, ("working_space",), DEFAULT_WORKING_SPACE) if manifest is not None else DEFAULT_WORKING_SPACE)

    raw_scenes = list(_first_present(manifest, ("scenes", "scene_specs"), []) or [])
    bible_scenes = list(_first_present(bible, ("scenes",), []) or [])

    scenes_payload: List[Dict[str, Any]] = []
    if raw_scenes:
        for i, sc in enumerate(raw_scenes, start=1):
            sc_num = _finite_int(_first_present(sc, ("scene_number", "scene_index"), i), i)
            sc_title = str(_first_present(sc, ("scene_title", "title"), f"Scene {sc_num}"))
            sc_mode = _enum_val(_first_present(sc, ("storytelling_mode",), mode_label), mode_label)
            idt = _normalize_idt_spec(_first_present(sc, ("idt",), None), default_working=working_space)
            spectral = _normalize_spectral_spec(_first_present(sc, ("spectral",), None))
            gamut = _normalize_gamut_spec(_first_present(sc, ("gamut",), None))
            holds = _str_list(_first_present(sc, ("non_healable_holds",), []))
            for v in _str_list(_first_present(sc, ("violations",), [])):
                if v not in holds:
                    holds.append(v)
            notes = _str_list(_first_present(sc, ("remediation_notes",), []))
            status = _enum_val(_first_present(sc, ("clearance_status",), "cleared" if not holds else "remediation_required"), "cleared")
            scenes_payload.append({
                "scene_number": sc_num,
                "scene_index": sc_num,
                "scene_title": sc_title,
                "storytelling_mode": "B" if _is_mode_b(sc_mode) else "A",
                "idt": idt,
                "spectral": spectral,
                "gamut": gamut,
                "clearance_status": status,
                "non_healable_holds": holds,
                "remediation_notes": notes,
            })
    elif explicit_manifest is not None:
        # Fail-closed when an explicit manifest is attached with scenes=[]
        scenes_payload = []
    elif bible_scenes:
        for i, bsc in enumerate(bible_scenes, start=1):
            sc_num = _finite_int(_first_present(bsc, ("scene_number", "scene_index"), i), i)
            sc_title = str(_first_present(bsc, ("title", "scene_title", "setting"), f"Scene {sc_num}"))
            scenes_payload.append({
                "scene_number": sc_num,
                "scene_index": sc_num,
                "scene_title": sc_title,
                "storytelling_mode": mode_label,
                "idt": _normalize_idt_spec(None, default_working=working_space),
                "spectral": _normalize_spectral_spec(None),
                "gamut": _normalize_gamut_spec(None),
                "clearance_status": "cleared",
                "non_healable_holds": [],
                "remediation_notes": ["ACES 2.0 Reference Gamut Compress enabled in OCIO v2.4 config."],
            })
    else:
        scenes_payload.append({
            "scene_number": 1,
            "scene_index": 1,
            "scene_title": "Scene 1",
            "storytelling_mode": mode_label,
            "idt": _normalize_idt_spec(None, default_working=working_space),
            "spectral": _normalize_spectral_spec(None),
            "gamut": _normalize_gamut_spec(None),
            "clearance_status": "cleared",
            "non_healable_holds": [],
            "remediation_notes": ["ACES 2.0 Reference Gamut Compress enabled in OCIO v2.4 config."],
        })

    min_ssi_gate = MODE_B_MIN_SSI if mode_b else MODE_A_MIN_SSI
    min_tlci_gate = MODE_B_MIN_TLCI if mode_b else MODE_A_MIN_TLCI
    max_cond_gate = MODE_B_MAX_IDT_COND if mode_b else MODE_A_MAX_IDT_COND
    max_wp_gate = MODE_B_MAX_WP_ERR if mode_b else MODE_A_MAX_WP_ERR
    max_exc_gate = MODE_B_MAX_AP1_EXCURSION if mode_b else MODE_A_MAX_AP1_EXCURSION
    min_cv_gate = MODE_B_MIN_CV_PER_STOP if mode_b else MODE_A_MIN_CV_PER_STOP

    min_ssi = min((s["spectral"]["ssi_effective"] for s in scenes_payload), default=0.0)
    min_tlci = min((s["spectral"]["tlci_effective"] for s in scenes_payload), default=0.0)
    max_cond = max((s["idt"]["condition_number"] for s in scenes_payload), default=0.0)
    max_exc = max((s["gamut"]["ap1_gamut_excursion_ratio"] for s in scenes_payload), default=0.0)
    min_cv = min((s["gamut"]["cv_per_stop"] for s in scenes_payload), default=0.0)

    manifest_holds: List[str] = []
    for h in _str_list(_first_present(manifest, ("non_healable_holds",), [])) + _str_list(_first_present(manifest, ("violations",), [])):
        if h not in manifest_holds:
            manifest_holds.append(h)
    for s in scenes_payload:
        for h in s["non_healable_holds"]:
            if h not in manifest_holds:
                manifest_holds.append(h)
    if not scenes_payload:
        empty_msg = "EMPTY_OCIO_MANIFEST_HOLD: Explicit master_ocio_aces manifest contains zero scenes."
        if empty_msg not in manifest_holds:
            manifest_holds.append(empty_msg)

    all_scenes_ok = bool(scenes_payload) and all(_eval_ocio_scene_pass(s, mode_b) for s in scenes_payload)
    manifest_status = _enum_val(_first_present(manifest, ("clearance_status",), "cleared"), "cleared").strip().lower()
    manifest_cleared_flag = (
        _strict_bool(_first_present(manifest, ("cleared",), True), default=False)
        if manifest is not None
        else True
    )
    # Never trust spoofed cleared=True when scenes are empty, holds exist, or any scene fails gates
    effective_cleared = bool(
        scenes_payload
        and manifest_cleared_flag
        and manifest_status == "cleared"
        and not manifest_holds
        and all_scenes_ok
    )

    summary_default = (
        f"OCIO v{ocio_ver} / ACES {aces_ver} ({working_space}) cleared across {len(scenes_payload)} scene(s): "
        f"min SSI {min_ssi:.1f}, min TLCI {min_tlci:.1f}, max IDT cond {max_cond:.2f}."
        if effective_cleared
        else f"OCIO/ACES HOLD: {len(manifest_holds) or 1} color pipeline hold(s) require remediation."
    )

    return {
        "project_title": str(_first_present(bible, ("project_title",), "Omni Production")),
        "domain_archetype": _enum_val(
            _first_present(manifest, ("domain_archetype",), _first_present(bible, ("domain_archetype",), "luxury_fashion"))
            if manifest is not None
            else _first_present(bible, ("domain_archetype",), "luxury_fashion"),
            "luxury_fashion",
        ),
        "storytelling_mode": mode_label,
        "ocio_profile_version": ocio_ver,
        "aces_version": aces_ver,
        "working_space": working_space,
        "min_ssi_effective": round(_safe_float(_first_present(manifest, ("min_ssi_effective",), min_ssi), min_ssi), 1),
        "min_tlci_effective": round(_safe_float(_first_present(manifest, ("min_tlci_effective",), min_tlci), min_tlci), 1),
        "max_idt_condition_number": round(_safe_float(_first_present(manifest, ("max_idt_condition_number",), max_cond), max_cond), 3),
        "max_ap1_gamut_excursion": round(_safe_float(_first_present(manifest, ("max_ap1_gamut_excursion",), max_exc), max_exc), 4),
        "min_cv_per_stop": round(_safe_float(_first_present(manifest, ("min_cv_per_stop",), min_cv), min_cv), 2),
        "cleared": effective_cleared,
        "non_healable_holds": manifest_holds,
        "summary": str(_first_present(manifest, ("summary",), summary_default)) if effective_cleared else (
            str(_first_present(manifest, ("summary",), "")) or summary_default
        ),
        "thresholds": {
            "mode_a_min_ssi": MODE_A_MIN_SSI,
            "mode_b_min_ssi": MODE_B_MIN_SSI,
            "min_ssi_gate": min_ssi_gate,
            "hard_min_ssi": HARD_MIN_SSI_EFFECTIVE,
            "mode_a_min_tlci": MODE_A_MIN_TLCI,
            "mode_b_min_tlci": MODE_B_MIN_TLCI,
            "min_tlci_gate": min_tlci_gate,
            "hard_min_tlci": HARD_MIN_TLCI_EFFECTIVE,
            "mode_a_max_idt_cond": MODE_A_MAX_IDT_COND,
            "mode_b_max_idt_cond": MODE_B_MAX_IDT_COND,
            "max_idt_cond_gate": max_cond_gate,
            "mode_a_max_wp_err": MODE_A_MAX_WP_ERR,
            "mode_b_max_wp_err": MODE_B_MAX_WP_ERR,
            "max_wp_err_gate": max_wp_gate,
            "singular_idt_det_floor": SINGULAR_IDT_DET_FLOOR,
            "mode_a_max_ap1_excursion": MODE_A_MAX_AP1_EXCURSION,
            "mode_b_max_ap1_excursion": MODE_B_MAX_AP1_EXCURSION,
            "max_ap1_excursion_gate": max_exc_gate,
            "hard_max_ap1_excursion": HARD_MAX_AP1_EXCURSION,
            "mode_a_min_cv_per_stop": MODE_A_MIN_CV_PER_STOP,
            "mode_b_min_cv_per_stop": MODE_B_MIN_CV_PER_STOP,
            "min_cv_per_stop_gate": min_cv_gate,
            "hard_min_cv_per_stop": HARD_MIN_CV_PER_STOP,
            "hard_min_codec_bit_depth": HARD_MIN_CODEC_BIT_DEPTH,
        },
        "scenes": scenes_payload,
    }


def build_v239_hud_css() -> str:
    """Returns WCAG 2.2 AA dark-room cinema CSS styles for Set Medic HUD and OCIO ACES 2.0 HUD."""
    return """
    /* V239 Set Medic Physiology & OpenColorIO v2.4 ACES 2.0 Pipeline HUD CSS */
    #modal-set-medic-health, #modal-ocio-aces-pipeline {
      display: none; position: fixed; z-index: 10059; left: 0; top: 0; width: 100%; height: 100%;
      background-color: rgba(8, 10, 16, 0.88); backdrop-filter: blur(10px);
    }
    #modal-set-medic-health.open, #modal-ocio-aces-pipeline.open {
      display: flex; align-items: center; justify-content: center;
    }
    .v239-dialog {
      background: #12151f; color: #f1f5f9; padding: 22px 24px; border-radius: 10px;
      border: 1px solid #2a3347; width: min(980px, 93vw); max-height: 90vh; overflow: auto;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.68);
    }
    .v239-dialog:focus-visible, .v239-btn:focus-visible, .v239-scene-select:focus-visible, .v239-details summary:focus-visible {
      outline: 2px solid #38bdf8; outline-offset: 2px;
    }
    .v239-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      border-bottom: 1px solid #243045; padding-bottom: 12px; margin-bottom: 14px;
    }
    .v239-title { margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.03em; color: #f8fafc; }
    .v239-meta-row {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; font-size: 12px;
      font-family: var(--font-mono, monospace);
    }
    .v239-pill {
      padding: 4px 10px; border-radius: 999px; background: #1e293b; border: 1px solid #334155;
      color: #e2e8f0;
    }
    .v239-pill.ok { border-color: #10b981; color: #6ee7b7; }
    .v239-pill.caution { border-color: #f59e0b; color: #fcd34d; }
    .v239-pill.warn { border-color: #ef4444; color: #fca5a5; }
    .v239-svg-wrap {
      background: #0b0e15; border: 1px solid #1f2937; border-radius: 8px; padding: 12px;
      margin-bottom: 12px; overflow-x: auto;
    }
    .v239-notes-box {
      background: #0f172a; border: 1px solid #1e293b; border-radius: 6px; padding: 10px 12px;
      margin-bottom: 12px; font-size: 11.5px; color: #cbd5e1; font-family: var(--font-mono, monospace);
      line-height: 1.45;
    }
    .v239-details {
      margin-bottom: 12px; background: #0b0e15; border: 1px solid #1f2937; border-radius: 6px;
      padding: 8px 12px;
    }
    .v239-details summary {
      cursor: pointer; font-size: 12px; font-family: var(--font-mono, monospace); color: #38bdf8;
      font-weight: 600;
    }
    .v239-code-preview {
      margin: 10px 0 2px; padding: 10px; background: #07090e; border: 1px solid #1e293b;
      border-radius: 4px; color: #e2e8f0; font-size: 11px; font-family: var(--font-mono, monospace);
      max-height: 200px; overflow: auto; white-space: pre;
    }
    .v239-actions {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    }
    .v239-btn-group { display: flex; flex-wrap: wrap; gap: 8px; }
    .v239-btn {
      background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 6px 12px; font-size: 12px; cursor: pointer; font-family: var(--font-mono, monospace);
    }
    .v239-btn:hover { background: #334155; border-color: #38bdf8; }
    .v239-scene-select {
      background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 5px 10px; font-size: 12px; font-family: var(--font-mono, monospace);
    }
    .v239-live-status {
      margin-top: 8px; font-size: 11px; color: #cbd5e1; font-family: var(--font-mono, monospace);
      min-height: 16px;
    }
    """


def build_v239_hud_html(
    bible_or_sm: Any,
    ocio_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds WCAG 2.2 AA HTML markup for Set Medic HUD (#modal-set-medic-health) and OCIO ACES 2.0 HUD (#modal-ocio-aces-pipeline)."""
    if isinstance(bible_or_sm, dict) and ocio_state is not None:
        sm_state = bible_or_sm
        oc_state = ocio_state
    else:
        sm_state = synthesize_v239_set_medic_state(bible_or_sm)
        oc_state = synthesize_v239_ocio_aces_state(bible_or_sm)

    # PM-FEAT-077 Set Medic interpolation (aligned with authoritative set_medic_health.py thresholds)
    sm_th = sm_state.get("thresholds") or {}
    sm_mode_b = _is_mode_b(sm_state.get("storytelling_mode", "A"))
    sm_wbgt_gate = _safe_float(sm_th.get("max_wbgt_gate_c", MODE_B_MAX_WBGT_EFF_C if sm_mode_b else MODE_A_MAX_WBGT_EFF_C), MODE_A_MAX_WBGT_EFF_C)
    sm_wc_gate = _safe_float(sm_th.get("min_wind_chill_gate_c", MODE_B_MIN_WIND_CHILL_C if sm_mode_b else MODE_A_MIN_WIND_CHILL_C), MODE_A_MIN_WIND_CHILL_C)
    sm_dose_gate = _safe_float(sm_th.get("max_dose_gate_pct", MODE_B_MAX_NOISE_DOSE_PCT if sm_mode_b else MODE_A_MAX_NOISE_DOSE_PCT), MODE_A_MAX_NOISE_DOSE_PCT)
    sm_eta_gate = _safe_float(sm_th.get("max_trauma_eta_gate_min", MODE_B_MAX_TRAUMA_ETA_MIN if sm_mode_b else MODE_A_MAX_TRAUMA_ETA_MIN), MODE_A_MAX_TRAUMA_ETA_MIN)

    sm_holds = sm_state.get("non_healable_holds") or []
    sm_ok = _strict_bool(sm_state.get("cleared", False), default=False) and not sm_holds and bool(sm_state.get("scenes"))
    sm_cls = "ok" if sm_ok else "warn"
    sm_status = "CLEARED" if sm_ok else f"HOLD ({len(sm_holds) or 1})"
    sm_mode = html_escape(str(sm_state.get("storytelling_mode", "A")), quote=True)
    sm_wbgt = _safe_float(sm_state.get("max_wbgt_effective_c", 0.0), 0.0)
    sm_wbgt_cls = "ok" if sm_wbgt <= sm_wbgt_gate else ("caution" if sm_wbgt <= HEAT_STROKE_STOP_WORK_WBGT_C else "warn")
    sm_wc = _safe_float(sm_state.get("min_wind_chill_c", 0.0), 0.0)
    sm_wc_cls = "ok" if sm_wc >= sm_wc_gate else ("caution" if sm_wc >= HYPOTHERMIA_FROSTBITE_WIND_CHILL_C else "warn")
    sm_dose = _safe_float(sm_state.get("max_niosh_noise_dose_pct", 0.0), 0.0)
    sm_dose_cls = "ok" if sm_dose <= sm_dose_gate else "warn"
    sm_imp = _safe_float(sm_state.get("max_peak_impulse_dbc", 0.0), 0.0)
    sm_imp_cls = "ok" if sm_imp <= ACOUSTIC_TRAUMA_PEAK_DBC else "warn"
    sm_eta = _safe_float(sm_state.get("max_trauma_eta_min", 0.0), 0.0)
    sm_eta_cls = "ok" if sm_eta <= sm_eta_gate else "warn"
    sm_hyd = _safe_float(sm_state.get("total_hydration_liters_hr", 0.0), 0.0)
    sm_summary = html_escape(str(sm_state.get("summary", "")), quote=True)

    sm_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_number", sc.get("scene_index", i)), i)}">'
        f'Scene {_finite_int(sc.get("scene_number", sc.get("scene_index", i)), i)} '
        f'({html_escape(str(sc.get("scene_title", "")), quote=True)} &middot; '
        f'WBGT {_safe_float((sc.get("thermal") or {}).get("wbgt_effective_c", 0.0), 0.0):.1f}&deg;C &middot; '
        f'Dose {_safe_float((sc.get("noise") or {}).get("niosh_noise_dose_pct", 0.0), 0.0):.0f}%)</option>'
        for i, sc in enumerate(sm_state.get("scenes", []) or [], start=1)
    )

    # PM-FEAT-078 OCIO / ACES 2.0 interpolation (aligned with authoritative ocio_aces_pipeline.py thresholds)
    oc_th = oc_state.get("thresholds") or {}
    oc_mode_b = _is_mode_b(oc_state.get("storytelling_mode", "A"))
    oc_ssi_gate = _safe_float(oc_th.get("min_ssi_gate", MODE_B_MIN_SSI if oc_mode_b else MODE_A_MIN_SSI), MODE_A_MIN_SSI)
    oc_tlci_gate = _safe_float(oc_th.get("min_tlci_gate", MODE_B_MIN_TLCI if oc_mode_b else MODE_A_MIN_TLCI), MODE_A_MIN_TLCI)
    oc_cond_gate = _safe_float(oc_th.get("max_idt_cond_gate", MODE_B_MAX_IDT_COND if oc_mode_b else MODE_A_MAX_IDT_COND), MODE_A_MAX_IDT_COND)
    oc_exc_gate = _safe_float(oc_th.get("max_ap1_excursion_gate", MODE_B_MAX_AP1_EXCURSION if oc_mode_b else MODE_A_MAX_AP1_EXCURSION), MODE_A_MAX_AP1_EXCURSION)
    oc_cv_gate = _safe_float(oc_th.get("min_cv_per_stop_gate", MODE_B_MIN_CV_PER_STOP if oc_mode_b else MODE_A_MIN_CV_PER_STOP), MODE_A_MIN_CV_PER_STOP)

    oc_holds = oc_state.get("non_healable_holds") or []
    oc_ok = _strict_bool(oc_state.get("cleared", False), default=False) and not oc_holds and bool(oc_state.get("scenes"))
    oc_cls = "ok" if oc_ok else "warn"
    oc_status = "CLEARED" if oc_ok else f"HOLD ({len(oc_holds) or 1})"
    oc_ver = html_escape(str(oc_state.get("ocio_profile_version", OCIO_PROFILE_VERSION)), quote=True)
    oc_aces = html_escape(str(oc_state.get("aces_version", ACES_VERSION)), quote=True)
    oc_ws = html_escape(str(oc_state.get("working_space", DEFAULT_WORKING_SPACE)), quote=True)
    oc_mode = html_escape(str(oc_state.get("storytelling_mode", "A")), quote=True)
    oc_ssi = _safe_float(oc_state.get("min_ssi_effective", 0.0), 0.0)
    oc_ssi_cls = "ok" if oc_ssi >= oc_ssi_gate else "warn"
    oc_tlci = _safe_float(oc_state.get("min_tlci_effective", 0.0), 0.0)
    oc_tlci_cls = "ok" if oc_tlci >= oc_tlci_gate else "warn"
    oc_cond = _safe_float(oc_state.get("max_idt_condition_number", 0.0), 0.0)
    oc_cond_cls = "ok" if oc_cond <= oc_cond_gate else "warn"
    oc_exc = _safe_float(oc_state.get("max_ap1_gamut_excursion", 0.0), 0.0)
    oc_exc_cls = "ok" if oc_exc <= oc_exc_gate and oc_exc <= HARD_MAX_AP1_EXCURSION else "warn"
    oc_cv = _safe_float(oc_state.get("min_cv_per_stop", 0.0), 0.0)
    oc_cv_cls = "ok" if oc_cv >= oc_cv_gate and oc_cv >= HARD_MIN_CV_PER_STOP else "warn"
    oc_summary = html_escape(str(oc_state.get("summary", "")), quote=True)

    oc_opts = "".join(
        f'<option value="{_finite_int(sc.get("scene_number", sc.get("scene_index", i)), i)}">'
        f'Scene {_finite_int(sc.get("scene_number", sc.get("scene_index", i)), i)} '
        f'({html_escape(str(sc.get("scene_title", "")), quote=True)} &middot; '
        f'SSI {_safe_float((sc.get("spectral") or {}).get("ssi_effective", 0.0), 0.0):.0f} &middot; '
        f'TLCI {_safe_float((sc.get("spectral") or {}).get("tlci_effective", 0.0), 0.0):.0f})</option>'
        for i, sc in enumerate(oc_state.get("scenes", []) or [], start=1)
    )

    return f"""
    <!-- Set Medic, WBGT/Wind-Chill, 3-dB Noise Dosimetry & EMS Trauma Readiness HUD (PM-FEAT-077) -->
    <div id="modal-set-medic-health" role="dialog" aria-modal="true" aria-labelledby="v239-sm-title" aria-hidden="true" tabindex="-1">
      <div class="v239-dialog" role="document" tabindex="0">
        <div class="v239-header">
          <h2 id="v239-sm-title" class="v239-title">Set Medic, WBGT Thermal, 3-dB Noise Dosimetry &amp; EMS Trauma HUD [Alt+Shift+F3]</h2>
          <button type="button" class="v239-btn" onclick="closeAllV239HUDs(true)" aria-label="Close Set Medic and Physiology HUD">Close</button>
        </div>
        <div class="v239-meta-row">
          <span class="v239-pill {sm_cls}">Status: {sm_status}</span>
          <span class="v239-pill">Mode: {sm_mode}</span>
          <span class="v239-pill {sm_wbgt_cls}">Max WBGT: {sm_wbgt:.1f}&deg;C</span>
          <span class="v239-pill {sm_wc_cls}">Min Wind-Chill: {sm_wc:.1f}&deg;C</span>
          <span class="v239-pill {sm_dose_cls}">NIOSH Dose: {sm_dose:.1f}%</span>
          <span class="v239-pill {sm_imp_cls}">Peak Impulse: {sm_imp:.1f} dBC</span>
          <span class="v239-pill {sm_eta_cls}">Trauma ETA: {sm_eta:.1f} min</span>
          <span class="v239-pill">Crew Hydration: {sm_hyd:.1f} L/hr total</span>
        </div>
        <div class="v239-svg-wrap">
          <svg id="set-medic-physiology-svg" viewBox="0 0 760 270" width="100%" height="270" role="img" aria-label="WBGT Heat-Flag Thermometer Gauge, NIOSH 3-dB Noise Dosimetry Curve and Ceiling Bar, and AED Walk Distance and Level-1 Trauma ETA Readiness Indicator"></svg>
        </div>
        <div id="v239-sm-notes" class="v239-notes-box">{sm_summary}</div>
        <div class="v239-actions">
          <label for="v239-sm-scene-select">Scene:
            <select id="v239-sm-scene-select" class="v239-scene-select" onchange="renderV239SetMedicSVG(parseInt(this.value, 10))">{sm_opts}</select>
          </label>
          <div class="v239-btn-group">
            <button type="button" class="v239-btn" onclick="window.downloadV239SetMedicCSV()">Download Medic CSV</button>
            <button type="button" class="v239-btn" onclick="window.downloadV239SetMedicJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v239-sm-live-status" class="v239-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>

    <!-- OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI Metamerism & AP1 Gamut Compression HUD (PM-FEAT-078) -->
    <div id="modal-ocio-aces-pipeline" role="dialog" aria-modal="true" aria-labelledby="v239-ocio-title" aria-hidden="true" tabindex="-1">
      <div class="v239-dialog" role="document" tabindex="0">
        <div class="v239-header">
          <h2 id="v239-ocio-title" class="v239-title">OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI &amp; AP1 Gamut HUD [Alt+Shift+F4]</h2>
          <button type="button" class="v239-btn" onclick="closeAllV239HUDs(true)" aria-label="Close OpenColorIO ACES Pipeline HUD">Close</button>
        </div>
        <div class="v239-meta-row">
          <span class="v239-pill {oc_cls}">Status: {oc_status}</span>
          <span class="v239-pill">OCIO v{oc_ver} &middot; ACES {oc_aces}</span>
          <span class="v239-pill">Working: {oc_ws}</span>
          <span class="v239-pill">Mode: {oc_mode}</span>
          <span class="v239-pill {oc_ssi_cls}">Min SSI: {oc_ssi:.1f}</span>
          <span class="v239-pill {oc_tlci_cls}">Min TLCI: {oc_tlci:.1f}</span>
          <span class="v239-pill {oc_cond_cls}">IDT Cond: {oc_cond:.2f}</span>
          <span class="v239-pill {oc_exc_cls}">AP1 Excursion: {oc_exc:.3f}</span>
          <span class="v239-pill {oc_cv_cls}">Min CV/Stop: {oc_cv:.1f}</span>
        </div>
        <div class="v239-svg-wrap">
          <svg id="ocio-aces-gamut-svg" viewBox="0 0 760 270" width="100%" height="270" role="img" aria-label="CIE 1931 AP0, AP1, DCI-P3, and Rec.709 Gamut Triangles with Live RGC Excursion Marker, SSI and TLCI Spectral Meters, and Code Values Per Stop Quantization Bar"></svg>
        </div>
        <div id="v239-ocio-notes" class="v239-notes-box">{oc_summary}</div>
        <details class="v239-details">
          <summary>Preview Generated OpenColorIO (.ocio) Config</summary>
          <pre id="v239-ocio-config-preview" class="v239-code-preview"></pre>
        </details>
        <div class="v239-actions">
          <label for="v239-ocio-scene-select">Scene:
            <select id="v239-ocio-scene-select" class="v239-scene-select" onchange="renderV239OcioAcesSVG(parseInt(this.value, 10))">{oc_opts}</select>
          </label>
          <div class="v239-btn-group">
            <button type="button" class="v239-btn" onclick="window.downloadV239OcioConfig()">Download .ocio Config</button>
            <button type="button" class="v239-btn" onclick="window.downloadV239OcioAcesCSV()">Download Spectral CSV</button>
            <button type="button" class="v239-btn" onclick="window.downloadV239OcioAcesJSON()">Download Manifest JSON</button>
          </div>
        </div>
        <div id="v239-ocio-live-status" class="v239-live-status" role="status" aria-live="polite"></div>
      </div>
    </div>
    """


def build_v239_hud_js(sm_state: Dict[str, Any], oc_state: Dict[str, Any]) -> str:
    """Builds interactive JavaScript logic for Set Medic HUD and OpenColorIO ACES 2.0 HUD."""
    js_template = r"""
    // V239 Set Medic Physiology & OpenColorIO v2.4 ACES 2.0 Interactive HUD Engine
    window.v239SetMedicData = __SET_MEDIC_JSON__;
    window.v239OcioAcesData = __OCIO_ACES_JSON__;
    window.v239AppVersion = __APP_VERSION__;
    window.v239ActiveScene = 1;
    window.v239SetMedicOpen = false;
    window.v239OcioAcesOpen = false;
    window.v239LastFocus = null;

    function _v239Num(val, fallback) {
      const fb = typeof fallback === 'number' && Number.isFinite(fallback) ? fallback : 0.0;
      return typeof val === 'number' && Number.isFinite(val) ? val : fb;
    }

    function _v239Esc(str) {
      return String(str == null ? '' : str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function _v239IsModeB(modeStr) {
      const s = String(modeStr || 'A').trim().toUpperCase();
      return /^(?:MODE[\s_-]*B(?=[^a-zA-Z0-9]|$)|B(?=[^a-zA-Z0-9]|$))|(?:\b|_)(?:CONTINUOUS|EXTENSION|ONER|HYBRID)(?:\b|_)/.test(s);
    }

    function _v239SanitizeOcioYaml(val, fallback, maxLen) {
      const fb = String(fallback == null ? 'unspecified' : fallback);
      const limit = typeof maxLen === 'number' && maxLen > 0 ? maxLen : 72;
      let s = String(val == null ? '' : val);
      // Drop anything after CR/LF first so injected lines never bleed into YAML scalars
      s = s.split(/[\r\n]/)[0] || '';
      // Strip C0/C1 control chars, YAML structural/flow-mapping/directive/quote/escape/angle and OCIO $VAR chars
      s = s.replace(/[\x00-\x1f\x7f-\x9f]/g, ' ');
      s = s.replace(/[:\{\}\[\],#\?~&\*!\|<>'"%@`\\\$]/g, ' ');
      s = s.replace(/\s+/g, ' ').trim();
      s = s.replace(/^[-.]+/, '').trim();
      if (!s) return fb;
      return s.slice(0, limit);
    }

    function _v239YamlQuote(val, fallback, maxLen) {
      return '"' + _v239SanitizeOcioYaml(val, fallback, maxLen) + '"';
    }

    function _v239IsInsideV239Modal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(el.closest('#modal-set-medic-health') || el.closest('#modal-ocio-aces-pipeline'));
    }

    function _v239IsInsideAnyModal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(_v239IsInsideV239Modal(el) || el.closest('[role="dialog"]'));
    }

    function _v239IsUsableFocusTarget(el) {
      return Boolean(
        el &&
        el !== document.body &&
        el !== document.documentElement &&
        typeof el.focus === 'function' &&
        document.contains(el) &&
        !_v239IsInsideAnyModal(el)
      );
    }

    function _v239CaptureOpenerFocus(fallbackBtnId) {
      const active = document.activeElement;
      if (_v239IsUsableFocusTarget(active)) {
        window.v239LastFocus = active;
        return;
      }
      if (_v239IsUsableFocusTarget(window.v239LastFocus)) {
        return;
      }
      if (fallbackBtnId) {
        const fb = document.getElementById(fallbackBtnId);
        if (_v239IsUsableFocusTarget(fb)) {
          window.v239LastFocus = fb;
        }
      }
    }

    function _v239RestoreOpenerFocus(fallbackBtnId) {
      let target = window.v239LastFocus;
      window.v239LastFocus = null;
      if (!_v239IsUsableFocusTarget(target) && fallbackBtnId) {
        const fb = document.getElementById(fallbackBtnId);
        if (_v239IsUsableFocusTarget(fb)) {
          target = fb;
        }
      }
      if (_v239IsUsableFocusTarget(target)) {
        try { target.focus(); } catch (_) {}
      }
    }

    function _v239SyncLauncherBtn(btnId, isOpen) {
      const btn = document.getElementById(btnId);
      if (!btn) return;
      btn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      if (isOpen) btn.classList.add('active');
      else btn.classList.remove('active');
    }

    function _v239Announce(elId, msg) {
      const el = document.getElementById(elId);
      if (el) el.textContent = msg;
    }

    function _v239Notify(msg, liveElId) {
      if (liveElId) _v239Announce(liveElId, msg);
      if (typeof window.showToast === 'function') {
        window.showToast(msg);
      } else {
        const toast = document.createElement('div');
        toast.className = 'cinema-toast';
        toast.textContent = msg;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 2200);
      }
    }

    function _v239FindScene(scenes, sceneNum) {
      if (!Array.isArray(scenes) || !scenes.length) return null;
      const target = Number(sceneNum);
      return scenes.find((s) => Number(s.scene_number != null ? s.scene_number : s.scene_index) === target) || scenes[0];
    }

    function _v239SyncSelect(selectId, sceneNum) {
      const sel = document.getElementById(selectId);
      if (!sel || !sel.options) return;
      const strVal = String(sceneNum);
      if (sel.value === strVal) return;
      for (let i = 0; i < sel.options.length; i += 1) {
        if (sel.options[i] && sel.options[i].value === strVal) {
          sel.value = strVal;
          return;
        }
      }
    }

    function renderV239SetMedicSVG(sceneNum) {
      const svg = document.getElementById('set-medic-physiology-svg');
      if (!svg) return;
      const manifest = window.v239SetMedicData || {};
      const scenes = manifest.scenes || [];
      const sc = _v239FindScene(scenes, sceneNum);
      if (!sc) {
        svg.innerHTML = '<rect x="0" y="0" width="760" height="270" fill="#0b0e15"/><text x="24" y="135" fill="#fca5a5" font-size="13" font-family="monospace">HOLD: No set medic scenes configured (fail-closed)</text>';
        return;
      }
      const sNum = sc.scene_number != null ? sc.scene_number : (sc.scene_index || 1);
      _v239SyncSelect('v239-sm-scene-select', sNum);

      const th = manifest.thresholds || {};
      const isModeB = _v239IsModeB(sc.storytelling_mode || manifest.storytelling_mode || 'A');
      const wbgtGate = _v239Num(isModeB ? th.mode_b_max_wbgt_c : th.mode_a_max_wbgt_c, isModeB ? 26.0 : 28.0);
      const wbgtHard = _v239Num(th.hard_wbgt_stop_work_c, 32.2);
      const wcGate = _v239Num(isModeB ? th.mode_b_min_wind_chill_c : th.mode_a_min_wind_chill_c, isModeB ? -5.0 : -10.0);
      const wcFrostbite = _v239Num(th.wind_chill_frostbite_c, -27.0);
      const doseGate = _v239Num(isModeB ? th.mode_b_max_dose_pct : th.mode_a_max_dose_pct, isModeB ? 80.0 : 100.0);
      const impCeil = _v239Num(th.niosh_impulse_ceiling_dbc, 140.0);
      const etaGate = _v239Num(isModeB ? th.mode_b_max_trauma_eta_min : th.mode_a_max_trauma_eta_min, isModeB ? 12.0 : 15.0);
      const etaHard = _v239Num(th.hard_trauma_eta_min, 20.0);
      const maxAed = _v239Num(th.max_aed_walk_m, 90.0);
      const crewPerMedic = _v239Num(th.crew_per_medic_ratio, 50);

      const thermal = sc.thermal || {};
      const noise = sc.noise || {};
      const ems = sc.ems || {};
      const holds = Array.isArray(sc.non_healable_holds) ? sc.non_healable_holds : [];
      const notes = Array.isArray(sc.remediation_notes) ? sc.remediation_notes : [];

      const wbgt = _v239Num(thermal.wbgt_effective_c, 20.4);
      const ambC = _v239Num(thermal.ambient_temp_c, 22.0);
      const globeC = _v239Num(thermal.globe_temp_c, 24.5);
      const rhPct = _v239Num(thermal.relative_humidity_pct, 48.0);
      const windKmh = _v239Num(thermal.wind_speed_kmh, 8.0);
      const wcC = _v239Num(thermal.wind_chill_c, 22.0);
      const hydTotalL = _v239Num(thermal.hydration_liters_per_hr, 16.0);
      const activeCooling = Boolean(thermal.active_cooling_or_cover_set);

      const ambSpl = _v239Num(noise.ambient_spl_dba, 78.0);
      const peakDbc = _v239Num(noise.peak_impulse_dbc, 108.0);
      const nrrDb = _v239Num(noise.hearing_protection_nrr_db, 25.0);
      const effSpl = _v239Num(noise.effective_spl_dba, 69.0);
      const dosePct = _v239Num(noise.niosh_noise_dose_pct, 12.5);

      const headcount = _v239Num(ems.crew_headcount, 32);
      const medics = _v239Num(ems.assigned_medic_count, 2);
      const medicTier = String(ems.medic_tier || 'als_paramedic').toLowerCase();
      const traumaEta = _v239Num(ems.trauma_eta_min, 8.5);
      const aedDist = _v239Num(ems.aed_walk_distance_m, 35.0);
      const alsOnSite = Boolean(ems.als_ambulance_on_site);
      const highRisk = Boolean(ems.high_risk_activity);
      const qualifiedAls = alsOnSite && medicTier !== 'emt_basic';

      const wbgtHardHold = (wbgt > wbgtHard + 1e-9) && !activeCooling;
      const wbgtOk = !wbgtHardHold && (wbgt <= wbgtGate + 1e-9);
      let heatFlag = 'GREEN FLAG';
      let heatColor = '#10b981';
      if (wbgtHardHold) {
        heatFlag = 'BLACK FLAG';
        heatColor = '#ef4444';
      } else if (wbgt > wbgtGate + 1e-9) {
        heatFlag = 'RED FLAG';
        heatColor = '#f97316';
      } else if (wbgt >= wbgtGate - 2.0) {
        heatFlag = 'YELLOW FLAG';
        heatColor = '#f59e0b';
      }

      const wcOk = (wcC >= wcGate - 1e-9) && (wcC >= wcFrostbite - 1e-9);
      const doseOk = dosePct <= doseGate + 1e-9;
      const impOk = peakDbc <= impCeil + 1e-9;
      const etaHardHold = (traumaEta > etaHard + 1e-9) && !qualifiedAls;
      const etaOk = !etaHardHold && (qualifiedAls || (traumaEta <= etaGate + 1e-9));
      const aedOk = aedDist <= maxAed + 1e-9;
      const staffOk = medics >= Math.max(1, Math.ceil(Math.max(1, headcount) / Math.max(1, crewPerMedic)));
      const highRiskOk = !(highRisk && medicTier === 'emt_basic');
      const cleared = (
        String(sc.clearance_status || '').toLowerCase() === 'cleared' &&
        holds.length === 0 &&
        wbgtOk && wcOk && doseOk && impOk && etaOk && aedOk && staffOk && highRiskOk
      );
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Panel 1: WBGT Heat-Flag Thermometer Gauge (x=20..248, w=228)
      const p1X = 20;
      const p1W = 228;
      const thermX = p1X + 18;
      const thermTop = 64;
      const thermH = 148;
      const wbgtNorm = Math.min(1.0, Math.max(0.0, (wbgt - 10.0) / 28.0));
      const fillH = Math.max(6, Math.round(wbgtNorm * thermH));
      const fillY = thermTop + thermH - fillH;
      const gateY = thermTop + thermH - Math.round(((wbgtGate - 10.0) / 28.0) * thermH);
      const hardY = thermTop + thermH - Math.round(((wbgtHard - 10.0) / 28.0) * thermH);

      // Panel 2: NIOSH 3-dB Noise Dosimetry Curve & Bar (x=264..500, w=236)
      const p2X = 264;
      const p2W = 236;
      const doseMax = Math.max(150.0, dosePct * 1.15);
      const doseBarW = Math.min(p2W - 16, Math.max(4, Math.round((Math.max(0, dosePct) / doseMax) * (p2W - 16))));
      const pelX = p2X + 8 + Math.min(p2W - 16, Math.round((doseGate / doseMax) * (p2W - 16)));
      const doseCol = doseOk ? '#10b981' : '#ef4444';

      // 3-dB NIOSH exposure curve points (x: 76..106 dBA, y: 122..184)
      const cX0 = p2X + 12;
      const cW = p2W - 24;
      const cY0 = 122;
      const cH = 62;
      const curvePts = [];
      for (let spl = 76; spl <= 106; spl += 2) {
        const px = cX0 + Math.round(((spl - 76) / 30.0) * cW);
        const hrs = Math.min(8.0, 8.0 / Math.pow(2.0, (spl - 85.0) / 3.0));
        const py = cY0 + cH - Math.round((hrs / 8.0) * cH);
        curvePts.push(px + ',' + py);
      }
      const splClamped = Math.min(106.0, Math.max(76.0, effSpl));
      const dotX = cX0 + Math.round(((splClamped - 76.0) / 30.0) * cW);
      const dotHrs = Math.min(8.0, 8.0 / Math.pow(2.0, (splClamped - 85.0) / 3.0));
      const dotY = cY0 + cH - Math.round((dotHrs / 8.0) * cH);

      // Panel 3: EMS Trauma ETA & AED Walk-Distance Readiness (x=516..740, w=224)
      const p3X = 516;
      const p3W = 224;
      const etaBarMax = Math.max(30.0, traumaEta * 1.2);
      const etaBarW = Math.min(p3W - 16, Math.max(4, Math.round((Math.max(0, traumaEta) / etaBarMax) * (p3W - 16))));
      const etaGateX = p3X + 8 + Math.min(p3W - 16, Math.round((etaGate / etaBarMax) * (p3W - 16)));
      const aedBarMax = Math.max(150.0, aedDist * 1.2);
      const aedBarW = Math.min(p3W - 16, Math.max(4, Math.round((Math.max(0, aedDist) / aedBarMax) * (p3W - 16))));
      const aedGateX = p3X + 8 + Math.min(p3W - 16, Math.round((maxAed / aedBarMax) * (p3W - 16)));

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="270" fill="#0b0e15"/>' +
        '<text x="20" y="24" fill="#38bdf8" font-size="11.5" font-family="monospace">SCENE ' + _v239Esc(sNum) + ' | ' + _v239Esc(String(sc.scene_title || '').slice(0, 34)).toUpperCase() + ' | MODE ' + _v239Esc(sc.storytelling_mode || 'A') + '</text>' +
        '<rect x="602" y="8" width="138" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="671" y="24" text-anchor="middle" fill="' + badgeColor + '" font-size="10.5" font-family="monospace">' + _v239Esc(sc.clearance_status || (cleared ? 'cleared' : 'hold')) + '</text>' +

        // Panel 1: WBGT Heat-Flag Thermometer
        '<rect x="' + p1X + '" y="42" width="' + p1W + '" height="214" rx="6" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p1X + 10) + '" y="58" fill="#38bdf8" font-size="9.5" font-family="monospace">WBGT HEAT-FLAG &amp; THERMAL</text>' +
        '<rect x="' + thermX + '" y="' + thermTop + '" width="18" height="' + thermH + '" rx="9" fill="#1e293b" stroke="#475569"/>' +
        '<rect x="' + (thermX + 2) + '" y="' + fillY + '" width="14" height="' + fillH + '" rx="7" fill="' + heatColor + '"/>' +
        '<circle cx="' + (thermX + 9) + '" cy="' + (thermTop + thermH + 8) + '" r="13" fill="' + heatColor + '" stroke="#cbd5e1" stroke-width="1.2"/>' +
        '<line x1="' + (thermX - 4) + '" y1="' + gateY + '" x2="' + (thermX + 24) + '" y2="' + gateY + '" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="2 2"/>' +
        '<line x1="' + (thermX - 4) + '" y1="' + hardY + '" x2="' + (thermX + 24) + '" y2="' + hardY + '" stroke="#ef4444" stroke-width="1.4"/>' +
        '<text x="' + (thermX + 34) + '" y="82" fill="' + heatColor + '" font-size="11" font-weight="bold" font-family="monospace">' + wbgt.toFixed(1) + '&deg;C (' + heatFlag + ')</text>' +
        '<text x="' + (thermX + 34) + '" y="102" fill="#cbd5e1" font-size="9" font-family="monospace">Ambient / Globe: ' + ambC.toFixed(1) + ' / ' + globeC.toFixed(1) + '&deg;C</text>' +
        '<text x="' + (thermX + 34) + '" y="120" fill="#cbd5e1" font-size="9" font-family="monospace">RH / Wind: ' + rhPct.toFixed(0) + '% / ' + windKmh.toFixed(1) + ' km/h</text>' +
        '<text x="' + (thermX + 34) + '" y="138" fill="' + (wcOk ? '#cbd5e1' : '#ef4444') + '" font-size="9" font-family="monospace">Wind-Chill: ' + wcC.toFixed(1) + '&deg;C (&ge;' + wcGate.toFixed(0) + '&deg;)</text>' +
        '<text x="' + (thermX + 34) + '" y="156" fill="#cbd5e1" font-size="9" font-family="monospace">Garment: ' + _v239Esc(String(thermal.clothing_class || '').slice(0, 18)) + '</text>' +
        '<text x="' + (thermX + 34) + '" y="174" fill="#cbd5e1" font-size="9" font-family="monospace">Work/Rest: ' + _v239Esc(String(thermal.work_rest_ratio_label || '').slice(0, 18)) + '</text>' +
        '<text x="' + (thermX + 34) + '" y="192" fill="#38bdf8" font-size="9" font-family="monospace">Hydration: ' + hydTotalL.toFixed(1) + ' L/hr total</text>' +
        '<text x="' + (thermX + 34) + '" y="218" fill="#94a3b8" font-size="8.5" font-family="monospace">Gates: &le;' + wbgtGate.toFixed(1) + ' | Hold &gt;' + wbgtHard.toFixed(1) + '&deg;C</text>' +

        // Panel 2: NIOSH 3-dB Noise Dosimetry
        '<rect x="' + p2X + '" y="42" width="' + p2W + '" height="214" rx="6" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p2X + 10) + '" y="58" fill="#38bdf8" font-size="9.5" font-family="monospace">NIOSH 3-dB NOISE DOSIMETRY</text>' +
        '<text x="' + (p2X + 10) + '" y="76" fill="#cbd5e1" font-size="9.5" font-family="monospace">Dose: ' + dosePct.toFixed(1) + '% (Gate &le;' + doseGate.toFixed(0) + '%)</text>' +
        '<rect x="' + (p2X + 8) + '" y="82" width="' + (p2W - 16) + '" height="16" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + (p2X + 8) + '" y="82" width="' + doseBarW + '" height="16" rx="3" fill="' + doseCol + '" fill-opacity="0.9"/>' +
        '<line x1="' + pelX + '" y1="79" x2="' + pelX + '" y2="101" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +
        '<rect x="' + cX0 + '" y="' + cY0 + '" width="' + cW + '" height="' + cH + '" rx="3" fill="#0b0e15" stroke="#1e293b"/>' +
        '<polyline fill="none" stroke="#38bdf8" stroke-width="1.8" points="' + curvePts.join(' ') + '"/>' +
        '<circle cx="' + dotX + '" cy="' + dotY + '" r="4.5" fill="' + doseCol + '" stroke="#f8fafc" stroke-width="1.2"/>' +
        '<text x="' + (cX0 + 4) + '" y="' + (cY0 + 12) + '" fill="#94a3b8" font-size="8" font-family="monospace">3-dB Exchange Curve (85dBA=8h)</text>' +
        '<text x="' + (p2X + 10) + '" y="202" fill="#cbd5e1" font-size="9" font-family="monospace">Ambient: ' + ambSpl.toFixed(1) + ' dBA | NRR: ' + nrrDb.toFixed(0) + ' dB</text>' +
        '<text x="' + (p2X + 10) + '" y="219" fill="#cbd5e1" font-size="9" font-family="monospace">Effective SPL: ' + effSpl.toFixed(1) + ' dBA</text>' +
        '<text x="' + (p2X + 10) + '" y="236" fill="' + (impOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">Impulse: ' + peakDbc.toFixed(1) + ' / ' + impCeil.toFixed(0) + ' dBC</text>' +

        // Panel 3: EMS Trauma Readiness & AED
        '<rect x="' + p3X + '" y="42" width="' + p3W + '" height="214" rx="6" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p3X + 10) + '" y="58" fill="#38bdf8" font-size="9.5" font-family="monospace">EMS TRAUMA &amp; AED READINESS</text>' +
        '<text x="' + (p3X + 10) + '" y="76" fill="#cbd5e1" font-size="9.5" font-family="monospace">Trauma ETA: ' + traumaEta.toFixed(1) + 'm (' + (qualifiedAls ? 'ALS WAIVED' : '&le;' + etaGate.toFixed(0) + 'm') + ')</text>' +
        '<rect x="' + (p3X + 8) + '" y="82" width="' + (p3W - 16) + '" height="14" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + (p3X + 8) + '" y="82" width="' + etaBarW + '" height="14" rx="3" fill="' + (etaOk ? '#10b981' : '#ef4444') + '"/>' +
        '<line x1="' + etaGateX + '" y1="79" x2="' + etaGateX + '" y2="99" stroke="#f59e0b" stroke-width="1.6" stroke-dasharray="2 2"/>' +
        '<text x="' + (p3X + 10) + '" y="116" fill="#cbd5e1" font-size="9.5" font-family="monospace">AED Walk: ' + aedDist.toFixed(0) + ' m (&le;' + maxAed.toFixed(0) + 'm)</text>' +
        '<rect x="' + (p3X + 8) + '" y="122" width="' + (p3W - 16) + '" height="14" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + (p3X + 8) + '" y="122" width="' + aedBarW + '" height="14" rx="3" fill="' + (aedOk ? '#38bdf8' : '#ef4444') + '"/>' +
        '<line x1="' + aedGateX + '" y1="119" x2="' + aedGateX + '" y2="139" stroke="#f59e0b" stroke-width="1.6" stroke-dasharray="2 2"/>' +
        '<text x="' + (p3X + 10) + '" y="158" fill="' + (staffOk && highRiskOk ? '#cbd5e1' : '#ef4444') + '" font-size="9" font-family="monospace">Crew / Medics: ' + headcount + ' / ' + medics + ' (' + _v239Esc(String(ems.medic_tier || '').slice(0, 14)) + ')</text>' +
        '<text x="' + (p3X + 10) + '" y="176" fill="' + (qualifiedAls ? '#10b981' : '#f59e0b') + '" font-size="9" font-family="monospace">ALS Ambulance: ' + (qualifiedAls ? 'ON-SITE ALS' : (alsOnSite ? 'EMT-BASIC ONLY' : 'DISPATCH ONLY')) + '</text>' +
        '<text x="' + (p3X + 10) + '" y="194" fill="#cbd5e1" font-size="8.5" font-family="monospace">Level-1: ' + _v239Esc(String(ems.nearest_level1_trauma_center || '').slice(0, 24)) + '</text>' +
        '<text x="' + (p3X + 10) + '" y="216" fill="' + (holds.length ? '#ef4444' : '#10b981') + '" font-size="9" font-family="monospace">Holds: ' + (holds.length ? (holds.length + ' NON-HEALABLE') : 'NONE (CLEARED)') + '</text>' +
        '<text x="' + (p3X + 10) + '" y="236" fill="#94a3b8" font-size="8.5" font-family="monospace">EMS Ratio: 1:' + Math.max(1, Math.round(headcount / Math.max(1, medics))) + ' (max 1:' + crewPerMedic + ')</text>';

      const notesEl = document.getElementById('v239-sm-notes');
      if (notesEl) {
        const parts = [];
        if (holds.length) parts.push('HOLDS: ' + holds.join(' | '));
        if (notes.length) parts.push('REMEDIATION: ' + notes.join(' | '));
        notesEl.textContent = parts.length ? parts.join('  ||  ') : String(manifest.summary || '');
      }
    }

    function _v239BuildOcioConfigText(sceneNum) {
      const manifest = window.v239OcioAcesData || {};
      const sc = _v239FindScene(manifest.scenes || [], sceneNum) || {};
      const idt = sc.idt || {};
      const gamut = sc.gamut || {};
      const rawOcioVer = String(manifest.ocio_profile_version || '2.4').trim();
      const ocioVer = /^\d+(?:\.\d+)?$/.test(rawOcioVer) ? rawOcioVer : '2.4';
      const rawAcesVer = String(manifest.aces_version || '2.0').trim();
      const acesVer = /^\d+(?:\.\d+)?$/.test(rawAcesVer) ? rawAcesVer : '2.0';
      const working = _v239SanitizeOcioYaml(idt.working_space || manifest.working_space, 'ACEScg', 40);
      const camSpace = _v239SanitizeOcioYaml(idt.camera_space, 'arri_logc4_awg4', 48);
      const odtTarget = _v239SanitizeOcioYaml(gamut.odt_display_target, 'rec2020_pq_1000nit', 48);
      const projTitle = _v239SanitizeOcioYaml(manifest.project_title, 'Omni Production', 64);
      const sceneTitle = _v239SanitizeOcioYaml(sc.scene_title, 'Scene 1', 48);
      const cfgName = _v239SanitizeOcioYaml('Omni_Director_ACES_' + acesVer.replace(/[^0-9A-Za-z._-]/g, '_'), 'Omni_Director_ACES_2_0', 48);
      const rgcFlag = Boolean(gamut.rgc_enabled);
      const bitDepthStr = gamut.is_half_float_exr ? '16f' : (String(Math.max(8, Math.min(32, Math.round(_v239Num(gamut.codec_bit_depth, 12))))) + 'i');
      const detStr = _v239Num(idt.determinant, 1.0).toFixed(5);
      const condStr = _v239Num(idt.condition_number, 2.4).toFixed(3);
      const lines = [
        'ocio_profile_version: ' + ocioVer,
        'name: ' + _v239YamlQuote(cfgName, 'Omni_Director_ACES_2_0', 48),
        'description: ' + _v239YamlQuote('Synthesized ACES ' + acesVer + ' OCIO v' + ocioVer + ' Pipeline ' + projTitle + ' ' + sceneTitle, 'ACES Pipeline', 120),
        'environment: {}',
        'search_path: "luts"',
        'strictparsing: true',
        'roles:',
        '  color_picking: "ACEScct"',
        '  color_timing: "ACEScct"',
        '  compositing_linear: ' + _v239YamlQuote(working, 'ACEScg', 40),
        '  compositing_log: "ACEScct"',
        '  default: ' + _v239YamlQuote(working, 'ACEScg', 40),
        '  reference: ' + _v239YamlQuote(working, 'ACEScg', 40),
        '  rendering: ' + _v239YamlQuote(working, 'ACEScg', 40),
        '  scene_linear: ' + _v239YamlQuote(working, 'ACEScg', 40),
        'displays:',
        '  ACES_2_0_Display:',
        '    - !<View> {name: ' + _v239YamlQuote(odtTarget, 'rec2020_pq_1000nit', 48) + ', colorspace: ' + _v239YamlQuote(working, 'ACEScg', 40) + '}',
        '    - !<View> {name: "Raw", colorspace: "Raw"}',
        'active_displays: ["ACES_2_0_Display"]',
        'active_views: [' + _v239YamlQuote(odtTarget, 'rec2020_pq_1000nit', 48) + ', "Raw"]',
        'looks:',
        '  - !<Look>',
        '    name: "ACES_Reference_Gamut_Compress"',
        '    process_space: ' + _v239YamlQuote(working, 'ACEScg', 40),
        '    description: ' + _v239YamlQuote('Reference Gamut Compress ' + (rgcFlag ? 'ENABLED' : 'BYPASSED'), 'RGC', 48),
        'colorspaces:',
        '  - !<ColorSpace>',
        '    name: ' + _v239YamlQuote(working, 'ACEScg', 40),
        '    family: "ACES"',
        '    bitdepth: ' + _v239YamlQuote(bitDepthStr, '16f', 8),
        '    isdata: false',
        '  - !<ColorSpace>',
        '    name: "ACEScct"',
        '    family: "ACES"',
        '    bitdepth: "32f"',
        '    isdata: false',
        '    description: ' + _v239YamlQuote('ACEScct AP1 logarithmic grading space referenced to ' + working, 'ACEScct to ACEScg', 80),
        '  - !<ColorSpace>',
        '    name: ' + _v239YamlQuote(camSpace, 'arri_logc4_awg4', 48),
        '    family: "Camera_IDT"',
        '    isdata: false',
        '    description: ' + _v239YamlQuote('Camera IDT to ' + working + ' Determinant ' + detStr + ' Cond ' + condStr, 'Camera IDT', 96),
        '  - !<ColorSpace>',
        '    name: "Raw"',
        '    family: "Utility"',
        '    isdata: true'
      ];
      return lines.join('\n') + '\n';
    }

    function renderV239OcioAcesSVG(sceneNum) {
      const svg = document.getElementById('ocio-aces-gamut-svg');
      if (!svg) return;
      const manifest = window.v239OcioAcesData || {};
      const scenes = manifest.scenes || [];
      const sc = _v239FindScene(scenes, sceneNum);
      if (!sc) {
        svg.innerHTML = '<rect x="0" y="0" width="760" height="270" fill="#0b0e15"/><text x="24" y="135" fill="#fca5a5" font-size="13" font-family="monospace">HOLD: No OCIO/ACES scenes configured (fail-closed)</text>';
        const previewElEmpty = document.getElementById('v239-ocio-config-preview');
        if (previewElEmpty) previewElEmpty.textContent = _v239BuildOcioConfigText(1);
        return;
      }
      const sNum = sc.scene_number != null ? sc.scene_number : (sc.scene_index || 1);
      _v239SyncSelect('v239-ocio-scene-select', sNum);

      const th = manifest.thresholds || {};
      const isModeB = _v239IsModeB(sc.storytelling_mode || manifest.storytelling_mode || 'A');
      const ssiGate = _v239Num(isModeB ? th.mode_b_min_ssi : th.mode_a_min_ssi, isModeB ? 82.0 : 75.0);
      const ssiHard = _v239Num(th.hard_min_ssi, 60.0);
      const tlciGate = _v239Num(isModeB ? th.mode_b_min_tlci : th.mode_a_min_tlci, isModeB ? 90.0 : 85.0);
      const tlciHard = _v239Num(th.hard_min_tlci, 70.0);
      const condGate = _v239Num(isModeB ? th.mode_b_max_idt_cond : th.mode_a_max_idt_cond, isModeB ? 3.5 : 4.5);
      const wpGate = _v239Num(isModeB ? th.mode_b_max_wp_err : th.mode_a_max_wp_err, isModeB ? 0.005 : 0.010);
      const detFloor = _v239Num(th.singular_idt_det_floor, 0.05);
      const excGate = _v239Num(isModeB ? th.mode_b_max_ap1_excursion : th.mode_a_max_ap1_excursion, isModeB ? 0.92 : 1.00);
      const excHard = _v239Num(th.hard_max_ap1_excursion, 1.15);
      const cvGate = _v239Num(isModeB ? th.mode_b_min_cv_per_stop : th.mode_a_min_cv_per_stop, isModeB ? 128.0 : 64.0);
      const cvHard = _v239Num(th.hard_min_cv_per_stop, 32.0);
      const minBitDepth = _v239Num(th.hard_min_codec_bit_depth, 9);

      const idt = sc.idt || {};
      const spec = sc.spectral || {};
      const gam = sc.gamut || {};
      const holds = Array.isArray(sc.non_healable_holds) ? sc.non_healable_holds : [];
      const notes = Array.isArray(sc.remediation_notes) ? sc.remediation_notes : [];

      const det = _v239Num(idt.determinant, 0.9985);
      const cond = _v239Num(idt.condition_number, 2.45);
      const wpErr = _v239Num(idt.white_point_neutrality_err, 0.0008);
      const keyCct = _v239Num(spec.key_cct_k, 5600.0);
      const fillCct = _v239Num(spec.fill_cct_k, 5400.0);
      const ssi = _v239Num(spec.ssi_effective, 86.0);
      const tlci = _v239Num(spec.tlci_effective, 94.0);
      const mixedCam = Boolean(spec.mixed_camera_vendors);

      const peakRgb = Array.isArray(gam.peak_ap1_rgb) && gam.peak_ap1_rgb.length >= 3 ? gam.peak_ap1_rgb : [0.92, 0.78, 0.64];
      const excRatio = _v239Num(gam.ap1_gamut_excursion_ratio, 0.40);
      const hasNeg = Boolean(gam.has_negative_ap1_channel);
      const rgcOn = Boolean(gam.rgc_enabled);
      const bitDepth = _v239Num(gam.codec_bit_depth, 16);
      const isExr = Boolean(gam.is_half_float_exr);
      const drStops = _v239Num(gam.dynamic_range_stops, 15.0);
      const cvStop = _v239Num(gam.cv_per_stop, 1024.0);

      // Authoritative pass/fail gates aligned 100% with ocio_aces_pipeline.py
      const ssiOk = (ssi >= ssiHard - 1e-9) && (ssi >= ssiGate - 1e-9);
      const tlciOk = (tlci >= tlciHard - 1e-9) && (tlci >= tlciGate - 1e-9);
      const detOk = det >= detFloor - 1e-9;
      const condOk = detOk && (cond <= condGate + 1e-9);
      const wpOk = wpErr <= wpGate + 1e-9;
      const cvOk = (bitDepth >= minBitDepth) && (cvStop >= cvHard - 1e-9) && (cvStop >= cvGate - 1e-9);
      const gamutOk = (excRatio <= excGate + 1e-9) && (excRatio <= excHard + 1e-9) && (!hasNeg || rgcOn);
      const cleared = (
        String(sc.clearance_status || '').toLowerCase() === 'cleared' &&
        holds.length === 0 &&
        ssiOk && tlciOk && detOk && condOk && wpOk && cvOk && gamutOk
      );
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Panel 1: CIE 1931 xy Chromaticity Triangles (x=20..274, y=42..256)
      const p1X = 20;
      const p1W = 254;
      const plotX = p1X + 16;
      const plotY = 62;
      const plotW = 222;
      const plotH = 166;
      function _ciePt(cx, cy) {
        const nx = (Math.min(0.82, Math.max(-0.04, cx)) + 0.04) / 0.86;
        const ny = (Math.min(1.02, Math.max(-0.10, cy)) + 0.10) / 1.12;
        const sx = plotX + Math.round(nx * plotW);
        const sy = plotY + plotH - Math.round(ny * plotH);
        return sx + ',' + sy;
      }
      const ap0Pts = [_ciePt(0.7347, 0.2653), _ciePt(0.0000, 1.0000), _ciePt(0.0001, -0.0770)].join(' ');
      const ap1Pts = [_ciePt(0.713, 0.293), _ciePt(0.165, 0.830), _ciePt(0.128, 0.044)].join(' ');
      const p3Pts = [_ciePt(0.680, 0.320), _ciePt(0.265, 0.690), _ciePt(0.150, 0.060)].join(' ');
      const r709Pts = [_ciePt(0.640, 0.330), _ciePt(0.300, 0.600), _ciePt(0.150, 0.060)].join(' ');
      const d60Parts = _ciePt(0.32168, 0.33767).split(',');

      // Compute peak AP1 marker xy position (weighted primaries + excursion push)
      const rW = Math.max(0.01, _v239Num(peakRgb[0], 0.92));
      const gW = Math.max(0.01, _v239Num(peakRgb[1], 0.78));
      const bW = Math.max(0.01, _v239Num(peakRgb[2], 0.64));
      const sumW = rW + gW + bW;
      let mkCx = (rW * 0.713 + gW * 0.165 + bW * 0.128) / sumW;
      let mkCy = (rW * 0.293 + gW * 0.830 + bW * 0.044) / sumW;
      if (hasNeg || excRatio > 0.5) {
        const push = Math.min(0.30, Math.max(0.0, excRatio - 0.5) * 0.45 + (hasNeg ? 0.14 : 0.0));
        mkCx = Math.min(0.74, mkCx + (mkCx - 0.32168) * push * 2.2);
        mkCy = Math.max(-0.04, Math.min(0.95, mkCy + (mkCy - 0.33767) * push * 2.2));
      }
      const mkParts = _ciePt(mkCx, mkCy).split(',');
      const mkCol = gamutOk ? (rgcOn ? '#38bdf8' : '#10b981') : '#ef4444';

      // Panel 2: SSI / TLCI Spectral Meters & IDT Conditioning (x=290..514, w=224)
      const p2X = 290;
      const p2W = 224;
      const ssiBarW = Math.min(p2W - 16, Math.max(4, Math.round((Math.min(100, Math.max(0, ssi)) / 100.0) * (p2W - 16))));
      const ssiGateX = p2X + 8 + Math.round((ssiGate / 100.0) * (p2W - 16));
      const tlciBarW = Math.min(p2W - 16, Math.max(4, Math.round((Math.min(100, Math.max(0, tlci)) / 100.0) * (p2W - 16))));
      const tlciGateX = p2X + 8 + Math.round((tlciGate / 100.0) * (p2W - 16));

      // Panel 3: CV/Stop Quantization Bar & ODT Pipeline (x=530..740, w=210)
      const p3X = 530;
      const p3W = 210;
      const cvScaleMax = 1024.0;
      const cvLogNorm = Math.min(1.0, Math.max(0.0, Math.log2(Math.max(1.0, cvStop)) / Math.log2(cvScaleMax)));
      const cvGateNorm = Math.log2(Math.max(1.0, cvGate)) / Math.log2(cvScaleMax);
      const cvBarW = Math.min(p3W - 16, Math.max(4, Math.round(cvLogNorm * (p3W - 16))));
      const cvGateX = p3X + 8 + Math.round(cvGateNorm * (p3W - 16));

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="270" fill="#0b0e15"/>' +
        '<text x="20" y="24" fill="#38bdf8" font-size="11.5" font-family="monospace">SCENE ' + _v239Esc(sNum) + ' | ' + _v239Esc(String(idt.camera_space || 'IDT').slice(0, 22)) + ' &rarr; ' + _v239Esc(idt.working_space || manifest.working_space || 'ACEScg') + '</text>' +
        '<rect x="602" y="8" width="138" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="671" y="24" text-anchor="middle" fill="' + badgeColor + '" font-size="10.5" font-family="monospace">' + _v239Esc(sc.clearance_status || (cleared ? 'cleared' : 'hold')) + '</text>' +

        // Panel 1: CIE 1931 Gamut Triangles
        '<rect x="' + p1X + '" y="42" width="' + p1W + '" height="214" rx="6" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p1X + 10) + '" y="56" fill="#38bdf8" font-size="9.5" font-family="monospace">CIE 1931 GAMUT (AP0/AP1/P3/709)</text>' +
        '<rect x="' + plotX + '" y="' + plotY + '" width="' + plotW + '" height="' + plotH + '" rx="4" fill="#070a10" stroke="#1e293b"/>' +
        '<polygon points="' + ap0Pts + '" fill="#38bdf8" fill-opacity="0.08" stroke="#64748b" stroke-width="1.2" stroke-dasharray="3 2"/>' +
        '<polygon points="' + ap1Pts + '" fill="#10b981" fill-opacity="0.12" stroke="#10b981" stroke-width="1.6"/>' +
        '<polygon points="' + p3Pts + '" fill="#f59e0b" fill-opacity="0.10" stroke="#f59e0b" stroke-width="1.3"/>' +
        '<polygon points="' + r709Pts + '" fill="#a855f7" fill-opacity="0.12" stroke="#c084fc" stroke-width="1.2"/>' +
        '<circle cx="' + d60Parts[0] + '" cy="' + d60Parts[1] + '" r="2.8" fill="#f8fafc"/>' +
        '<line x1="' + d60Parts[0] + '" y1="' + d60Parts[1] + '" x2="' + mkParts[0] + '" y2="' + mkParts[1] + '" stroke="' + mkCol + '" stroke-width="1.2" stroke-dasharray="2 2"/>' +
        '<circle cx="' + mkParts[0] + '" cy="' + mkParts[1] + '" r="5" fill="' + mkCol + '" stroke="#f8fafc" stroke-width="1.4"/>' +
        '<text x="' + (p1X + 14) + '" y="246" fill="#94a3b8" font-size="8" font-family="monospace">AP0(dash) AP1(grn) P3(amb) 709(vio) | RGC: ' + (rgcOn ? 'ON' : 'OFF') + '</text>' +

        // Panel 2: SSI / TLCI Spectral Meters & IDT
        '<rect x="' + p2X + '" y="42" width="' + p2W + '" height="214" rx="6" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p2X + 10) + '" y="58" fill="#38bdf8" font-size="9.5" font-family="monospace">SPECTRAL METAMERISM &amp; IDT</text>' +
        '<text x="' + (p2X + 10) + '" y="76" fill="#cbd5e1" font-size="9.5" font-family="monospace">SSI: ' + ssi.toFixed(1) + ' / 100 (&ge;' + ssiGate.toFixed(0) + ')</text>' +
        '<rect x="' + (p2X + 8) + '" y="82" width="' + (p2W - 16) + '" height="14" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + (p2X + 8) + '" y="82" width="' + ssiBarW + '" height="14" rx="3" fill="' + (ssiOk ? '#10b981' : '#ef4444') + '"/>' +
        '<line x1="' + ssiGateX + '" y1="79" x2="' + ssiGateX + '" y2="99" stroke="#f59e0b" stroke-width="1.6" stroke-dasharray="2 2"/>' +
        '<text x="' + (p2X + 10) + '" y="116" fill="#cbd5e1" font-size="9.5" font-family="monospace">TLCI: ' + tlci.toFixed(1) + ' / 100 (&ge;' + tlciGate.toFixed(0) + ')</text>' +
        '<rect x="' + (p2X + 8) + '" y="122" width="' + (p2W - 16) + '" height="14" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + (p2X + 8) + '" y="122" width="' + tlciBarW + '" height="14" rx="3" fill="' + (tlciOk ? '#38bdf8' : '#ef4444') + '"/>' +
        '<line x1="' + tlciGateX + '" y1="119" x2="' + tlciGateX + '" y2="139" stroke="#f59e0b" stroke-width="1.6" stroke-dasharray="2 2"/>' +
        '<text x="' + (p2X + 10) + '" y="158" fill="#cbd5e1" font-size="9" font-family="monospace">Key / Fill CCT: ' + keyCct.toFixed(0) + 'K / ' + fillCct.toFixed(0) + 'K</text>' +
        '<text x="' + (p2X + 10) + '" y="176" fill="' + (mixedCam ? '#f59e0b' : '#10b981') + '" font-size="9" font-family="monospace">Camera Vendors: ' + (mixedCam ? 'MIXED (LUT MATCH)' : 'UNIFIED') + '</text>' +
        '<text x="' + (p2X + 10) + '" y="196" fill="' + (condOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">IDT Cond &kappa;: ' + cond.toFixed(3) + ' (&le;' + condGate.toFixed(1) + ')</text>' +
        '<text x="' + (p2X + 10) + '" y="214" fill="' + (detOk ? '#cbd5e1' : '#ef4444') + '" font-size="9" font-family="monospace">IDT Det: ' + det.toFixed(5) + ' (&ge;' + detFloor.toFixed(2) + ')</text>' +
        '<text x="' + (p2X + 10) + '" y="232" fill="' + (wpOk ? '#cbd5e1' : '#ef4444') + '" font-size="9" font-family="monospace">WP Err: ' + wpErr.toFixed(5) + ' (&le;' + wpGate.toFixed(3) + ')</text>' +

        // Panel 3: CV/Stop Quantization & ODT
        '<rect x="' + p3X + '" y="42" width="' + p3W + '" height="214" rx="6" fill="#0f172a" stroke="#1e293b"/>' +
        '<text x="' + (p3X + 10) + '" y="58" fill="#38bdf8" font-size="9.5" font-family="monospace">QUANTIZATION &amp; RGC ODT</text>' +
        '<text x="' + (p3X + 10) + '" y="76" fill="#cbd5e1" font-size="9.5" font-family="monospace">CV/Stop: ' + cvStop.toFixed(1) + ' (&ge;' + cvGate.toFixed(0) + ')</text>' +
        '<rect x="' + (p3X + 8) + '" y="82" width="' + (p3W - 16) + '" height="16" rx="3" fill="#1e293b" stroke="#334155"/>' +
        '<rect x="' + (p3X + 8) + '" y="82" width="' + cvBarW + '" height="16" rx="3" fill="' + (cvOk ? '#10b981' : '#ef4444') + '"/>' +
        '<line x1="' + cvGateX + '" y1="79" x2="' + cvGateX + '" y2="101" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2 2"/>' +
        '<text x="' + (p3X + 10) + '" y="118" fill="' + (bitDepth >= minBitDepth ? '#cbd5e1' : '#ef4444') + '" font-size="9" font-family="monospace">Codec: ' + bitDepth + '-bit ' + (isExr ? 'Half-Float EXR' : 'Log Int') + '</text>' +
        '<text x="' + (p3X + 10) + '" y="136" fill="#cbd5e1" font-size="9" font-family="monospace">Dynamic Range: ' + drStops.toFixed(1) + ' stops</text>' +
        '<text x="' + (p3X + 10) + '" y="154" fill="' + (gamutOk ? '#10b981' : '#ef4444') + '" font-size="9" font-family="monospace">AP1 Exc: ' + excRatio.toFixed(3) + ' (&le;' + excGate.toFixed(2) + ')</text>' +
        '<text x="' + (p3X + 10) + '" y="172" fill="' + (hasNeg ? (rgcOn ? '#f59e0b' : '#ef4444') : '#10b981') + '" font-size="9" font-family="monospace">Neg AP1 Ch: ' + (hasNeg ? 'DETECTED' : 'CLEAN') + '</text>' +
        '<text x="' + (p3X + 10) + '" y="190" fill="' + (rgcOn ? '#38bdf8' : '#94a3b8') + '" font-size="9" font-family="monospace">ACES 2.0 RGC: ' + (rgcOn ? 'ENABLED' : 'BYPASSED') + '</text>' +
        '<text x="' + (p3X + 10) + '" y="208" fill="#cbd5e1" font-size="8.5" font-family="monospace">Peak AP1: [' + _v239Num(peakRgb[0], 0).toFixed(2) + ', ' + _v239Num(peakRgb[1], 0).toFixed(2) + ', ' + _v239Num(peakRgb[2], 0).toFixed(2) + ']</text>' +
        '<text x="' + (p3X + 10) + '" y="226" fill="#94a3b8" font-size="8" font-family="monospace">ODT: ' + _v239Esc(String(gam.odt_display_target || '').slice(0, 26)) + '</text>' +
        '<text x="' + (p3X + 10) + '" y="244" fill="' + (holds.length ? '#ef4444' : '#10b981') + '" font-size="8.5" font-family="monospace">Holds: ' + (holds.length ? (holds.length + ' NON-HEALABLE') : 'NONE (CLEARED)') + '</text>';

      const previewEl = document.getElementById('v239-ocio-config-preview');
      if (previewEl) {
        previewEl.textContent = _v239BuildOcioConfigText(sNum);
      }
      const notesEl = document.getElementById('v239-ocio-notes');
      if (notesEl) {
        const parts = [];
        if (holds.length) parts.push('HOLDS: ' + holds.join(' | '));
        if (notes.length) parts.push('REMEDIATION: ' + notes.join(' | '));
        notesEl.textContent = parts.length ? parts.join('  ||  ') : String(manifest.summary || '');
      }
    }

    function toggleV239SetMedicHUD(forceOpen, restoreFocus) {
      const modal = document.getElementById('modal-set-medic-health');
      if (!modal) return;
      const willOpen = typeof forceOpen === 'boolean' ? forceOpen : !window.v239SetMedicOpen;
      if (willOpen && !window.v239SetMedicOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') {
          closeSecondaryOpenHUDs('modal-set-medic-health');
        }
        closeAllV239HUDs('modal-set-medic-health', false);
        _v239CaptureOpenerFocus('btn-set-medic-animatic');
        window.v239SetMedicOpen = true;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        _v239SyncLauncherBtn('btn-set-medic-animatic', true);
        renderV239SetMedicSVG(window.v239ActiveScene || 1);
        const dlg = modal.querySelector('.v239-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v239SetMedicOpen) {
        window.v239SetMedicOpen = false;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        _v239SyncLauncherBtn('btn-set-medic-animatic', false);
        if (restoreFocus !== false && !isV239HUDOpen()) {
          _v239RestoreOpenerFocus('btn-set-medic-animatic');
        }
      }
    }

    function toggleV239OcioAcesHUD(forceOpen, restoreFocus) {
      const modal = document.getElementById('modal-ocio-aces-pipeline');
      if (!modal) return;
      const willOpen = typeof forceOpen === 'boolean' ? forceOpen : !window.v239OcioAcesOpen;
      if (willOpen && !window.v239OcioAcesOpen) {
        if (typeof closeSecondaryOpenHUDs === 'function') {
          closeSecondaryOpenHUDs('modal-ocio-aces-pipeline');
        }
        closeAllV239HUDs('modal-ocio-aces-pipeline', false);
        _v239CaptureOpenerFocus('btn-ocio-aces-animatic');
        window.v239OcioAcesOpen = true;
        modal.classList.add('open');
        modal.setAttribute('aria-hidden', 'false');
        _v239SyncLauncherBtn('btn-ocio-aces-animatic', true);
        renderV239OcioAcesSVG(window.v239ActiveScene || 1);
        const dlg = modal.querySelector('.v239-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v239OcioAcesOpen) {
        window.v239OcioAcesOpen = false;
        modal.classList.remove('open');
        modal.setAttribute('aria-hidden', 'true');
        _v239SyncLauncherBtn('btn-ocio-aces-animatic', false);
        if (restoreFocus !== false && !isV239HUDOpen()) {
          _v239RestoreOpenerFocus('btn-ocio-aces-animatic');
        }
      }
    }

    function isV239HUDOpen() {
      return Boolean(window.v239SetMedicOpen || window.v239OcioAcesOpen);
    }

    function closeAllV239HUDs(exceptOrRestore, restoreFocus) {
      let except = '';
      let shouldRestore = true;
      if (typeof exceptOrRestore === 'boolean') {
        shouldRestore = exceptOrRestore;
      } else {
        except = exceptOrRestore || '';
        shouldRestore = restoreFocus !== false;
      }
      let closedFallbackBtn = '';
      if (except !== 'setmedichealth' && except !== 'modal-set-medic-health' && window.v239SetMedicOpen) {
        closedFallbackBtn = 'btn-set-medic-animatic';
        toggleV239SetMedicHUD(false, false);
      }
      if (except !== 'ocioacespipeline' && except !== 'modal-ocio-aces-pipeline' && window.v239OcioAcesOpen) {
        closedFallbackBtn = 'btn-ocio-aces-animatic';
        toggleV239OcioAcesHUD(false, false);
      }
      if (shouldRestore && !isV239HUDOpen()) {
        _v239RestoreOpenerFocus(closedFallbackBtn);
      }
    }

    function sanitizeCsvV239(val) {
      const raw = String(val == null ? '' : val);
      const trimmed = raw.replace(/^[\s\x00-\x20\u00a0\u1680\u2000-\u200f\u2028\u2029\u202f\u205f\u2060\u3000\ufeff]+/, '');
      const needsPrefix =
        (trimmed.length > 0 && (trimmed[0] === '=' || trimmed[0] === '+' || trimmed[0] === '-' || trimmed[0] === '@')) ||
        raw.startsWith('\t') ||
        raw.startsWith('\r') ||
        raw.startsWith('\n');
      const safe = needsPrefix ? ("'" + raw) : raw;
      if (/[",\r\n]/.test(safe)) {
        return '"' + safe.replace(/"/g, '""') + '"';
      }
      return safe;
    }

    function _v239DownloadBlob(filename, content, mimeType) {
      try {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (_) {}
    }

    window.toggleV239SetMedicHUD = toggleV239SetMedicHUD;
    window.openV239SetMedicHUD = function() { toggleV239SetMedicHUD(true); };
    window.closeV239SetMedicHUD = function() { toggleV239SetMedicHUD(false); };

    window.toggleV239OcioAcesHUD = toggleV239OcioAcesHUD;
    window.openV239OcioAcesHUD = function() { toggleV239OcioAcesHUD(true); };
    window.closeV239OcioAcesHUD = function() { toggleV239OcioAcesHUD(false); };

    window.isV239HUDOpen = isV239HUDOpen;
    window.isV239HudOpen = isV239HUDOpen;
    window.closeAllV239HUDs = closeAllV239HUDs;
    window.renderV239SetMedicSVG = renderV239SetMedicSVG;
    window.renderV239OcioAcesSVG = renderV239OcioAcesSVG;
    window.sanitizeCsvV239 = sanitizeCsvV239;

    window.downloadV239SetMedicCSV = function() {
      const scenes = (window.v239SetMedicData && window.v239SetMedicData.scenes) || [];
      const header = [
        'Scene', 'SceneTitle', 'Mode', 'AmbientC', 'GlobeC', 'RH_Pct', 'WindKmh',
        'ClothingClass', 'WBGT_EffectiveC', 'WindChillC', 'WorkRestRatio', 'CrewHydrationTotalLHr',
        'AmbientSPL_dBA', 'PeakImpulse_dBC', 'NRR_dB', 'EffectiveSPL_dBA', 'NIOSH_DosePct',
        'CrewHeadcount', 'AssignedMedics', 'MedicTier', 'ALS_OnSite', 'TraumaCenter',
        'TraumaETA_Min', 'AED_WalkM', 'Status', 'NonHealableHolds'
      ];
      const rows = [header.map(sanitizeCsvV239).join(',')];
      scenes.forEach((s) => {
        const t = s.thermal || {};
        const n = s.noise || {};
        const em = s.ems || {};
        rows.push([
          s.scene_number != null ? s.scene_number : s.scene_index,
          s.scene_title, s.storytelling_mode, t.ambient_temp_c, t.globe_temp_c,
          t.relative_humidity_pct, t.wind_speed_kmh, t.clothing_class,
          t.wbgt_effective_c, t.wind_chill_c, t.work_rest_ratio_label, t.hydration_liters_per_hr,
          n.ambient_spl_dba, n.peak_impulse_dbc, n.hearing_protection_nrr_db,
          n.effective_spl_dba, n.niosh_noise_dose_pct, em.crew_headcount,
          em.assigned_medic_count, em.medic_tier, em.als_ambulance_on_site,
          em.nearest_level1_trauma_center, em.trauma_eta_min, em.aed_walk_distance_m,
          s.clearance_status, (s.non_healable_holds || []).join('; ')
        ].map(sanitizeCsvV239).join(','));
      });
      _v239DownloadBlob('set_medic_physiology_ledger.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v239Notify('Exported set_medic_physiology_ledger.csv', 'v239-sm-live-status');
    };

    window.downloadV239SetMedicJSON = function() {
      _v239DownloadBlob('set_medic_health_manifest.json', JSON.stringify(window.v239SetMedicData || {}, null, 2), 'application/json;charset=utf-8');
      _v239Notify('Exported set_medic_health_manifest.json', 'v239-sm-live-status');
    };

    window.downloadV239OcioAcesCSV = function() {
      const scenes = (window.v239OcioAcesData && window.v239OcioAcesData.scenes) || [];
      const header = [
        'Scene', 'SceneTitle', 'Mode', 'CameraSpace', 'WorkingSpace', 'IDT_Determinant',
        'IDT_ConditionNumber', 'WhitePointErr', 'KeyCCT_K', 'FillCCT_K', 'SSI_Effective',
        'TLCI_Effective', 'MixedVendors', 'PeakAP1_R', 'PeakAP1_G', 'PeakAP1_B',
        'AP1_ExcursionRatio', 'HasNegativeAP1', 'RGC_Enabled', 'BitDepth',
        'HalfFloatEXR', 'DynamicRangeStops', 'CV_PerStop', 'ODT_Target', 'Status', 'NonHealableHolds'
      ];
      const rows = [header.map(sanitizeCsvV239).join(',')];
      scenes.forEach((s) => {
        const idt = s.idt || {};
        const sp = s.spectral || {};
        const g = s.gamut || {};
        const rgb = Array.isArray(g.peak_ap1_rgb) ? g.peak_ap1_rgb : [0, 0, 0];
        rows.push([
          s.scene_number != null ? s.scene_number : s.scene_index,
          s.scene_title, s.storytelling_mode, idt.camera_space, idt.working_space,
          idt.determinant, idt.condition_number, idt.white_point_neutrality_err,
          sp.key_cct_k, sp.fill_cct_k, sp.ssi_effective, sp.tlci_effective,
          sp.mixed_camera_vendors, rgb[0], rgb[1], rgb[2],
          g.ap1_gamut_excursion_ratio, g.has_negative_ap1_channel, g.rgc_enabled,
          g.codec_bit_depth, g.is_half_float_exr, g.dynamic_range_stops, g.cv_per_stop,
          g.odt_display_target, s.clearance_status, (s.non_healable_holds || []).join('; ')
        ].map(sanitizeCsvV239).join(','));
      });
      _v239DownloadBlob('ocio_aces_spectral_ledger.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v239Notify('Exported ocio_aces_spectral_ledger.csv', 'v239-ocio-live-status');
    };

    window.downloadV239OcioAcesJSON = function() {
      _v239DownloadBlob('ocio_aces_pipeline_manifest.json', JSON.stringify(window.v239OcioAcesData || {}, null, 2), 'application/json;charset=utf-8');
      _v239Notify('Exported ocio_aces_pipeline_manifest.json', 'v239-ocio-live-status');
    };

    window.downloadV239OcioConfig = function() {
      const sel = document.getElementById('v239-ocio-scene-select');
      const activeScene = sel ? parseInt(sel.value, 10) : (window.v239ActiveScene || 1);
      const cfg = _v239BuildOcioConfigText(activeScene);
      _v239DownloadBlob('aces_2_0_pipeline.ocio', cfg, 'text/plain;charset=utf-8');
      _v239Notify('Exported aces_2_0_pipeline.ocio', 'v239-ocio-live-status');
    };

    function initV239HUDs() {
      if (window._v239Initialized) return;
      window._v239Initialized = true;

      renderV239SetMedicSVG(1);
      renderV239OcioAcesSVG(1);

      const smModal = document.getElementById('modal-set-medic-health');
      if (smModal) {
        smModal.addEventListener('click', (e) => {
          if (e.target === smModal) toggleV239SetMedicHUD(false, true);
        });
      }
      const ocModal = document.getElementById('modal-ocio-aces-pipeline');
      if (ocModal) {
        ocModal.addEventListener('click', (e) => {
          if (e.target === ocModal) toggleV239OcioAcesHUD(false, true);
        });
      }

      const modalEntries = [
        {
          id: 'modal-set-medic-health',
          open: () => toggleV239SetMedicHUD(true),
          close: (restoreFocus) => toggleV239SetMedicHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v239SetMedicOpen),
          toggleFn: toggleV239SetMedicHUD,
          closeFn: (restoreFocus) => toggleV239SetMedicHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v239SetMedicOpen)
        },
        {
          id: 'modal-ocio-aces-pipeline',
          open: () => toggleV239OcioAcesHUD(true),
          close: (restoreFocus) => toggleV239OcioAcesHUD(false, restoreFocus),
          isOpen: () => Boolean(window.v239OcioAcesOpen),
          toggleFn: toggleV239OcioAcesHUD,
          closeFn: (restoreFocus) => toggleV239OcioAcesHUD(false, restoreFocus),
          isOpenFn: () => Boolean(window.v239OcioAcesOpen)
        }
      ];

      if (typeof window.registerHudModal === 'function') {
        modalEntries.forEach((m) => window.registerHudModal(m));
      } else {
        window.__omniHudModals = window.__omniHudModals || [];
        modalEntries.forEach((m) => {
          const idx = window.__omniHudModals.findIndex((e) => e && e.id === m.id);
          if (idx >= 0) window.__omniHudModals[idx] = m;
          else window.__omniHudModals.push(m);
        });
      }

      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand({
          id: 'setmedichealth',
          name: 'Set Medic, WBGT Thermal, 3-dB Noise Dosimetry & EMS Trauma HUD',
          label: 'Set Medic, WBGT Thermal, 3-dB Noise Dosimetry & EMS Trauma HUD',
          key: 'Alt+Shift+F3',
          shortcut: 'Alt+Shift+F3',
          hotkey: 'Alt+Shift+F3',
          category: 'Prep & Budget',
          dept: 'Prep',
          fn: 'toggleV239SetMedicHUD',
          action: () => toggleV239SetMedicHUD()
        });
        window.registerHudCommand({
          id: 'ocioacespipeline',
          name: 'OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI & AP1 Gamut HUD',
          label: 'OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI & AP1 Gamut HUD',
          key: 'Alt+Shift+F4',
          shortcut: 'Alt+Shift+F4',
          hotkey: 'Alt+Shift+F4',
          category: 'Color & VFX',
          dept: 'Color',
          fn: 'toggleV239OcioAcesHUD',
          action: () => toggleV239OcioAcesHUD()
        });
      }

      const hotkeyEntries = [
        {
          key: 'F3',
          shiftKey: true,
          altKey: true,
          label: 'Set Medic, WBGT Thermal, 3-dB Noise Dosimetry & EMS Trauma HUD',
          fn: 'toggleV239SetMedicHUD'
        },
        {
          key: 'F4',
          shiftKey: true,
          altKey: true,
          label: 'OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI & AP1 Gamut HUD',
          fn: 'toggleV239OcioAcesHUD'
        }
      ];
      if (typeof window.registerHudHotkey === 'function') {
        hotkeyEntries.forEach((h) => window.registerHudHotkey(h));
      } else {
        window.__OMNI_HOTKEY_REGISTRY__ = window.__OMNI_HOTKEY_REGISTRY__ || [];
        hotkeyEntries.forEach((entry) => {
          const idx = window.__OMNI_HOTKEY_REGISTRY__.findIndex((h) => (
            h && h.key === entry.key && Boolean(h.shiftKey) === Boolean(entry.shiftKey) && Boolean(h.altKey) === Boolean(entry.altKey)
          ));
          if (idx >= 0) window.__OMNI_HOTKEY_REGISTRY__[idx] = Object.assign({}, window.__OMNI_HOTKEY_REGISTRY__[idx], entry);
          else window.__OMNI_HOTKEY_REGISTRY__.push(entry);
        });
      }

      // Playhead sync hook (supports sceneNumber, sceneIndex, scene, or numeric payload)
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sNum = Number(
          evt && typeof evt === 'object'
            ? (evt.sceneNumber != null ? evt.sceneNumber : (evt.sceneIndex != null ? evt.sceneIndex : evt.scene))
            : evt
        );
        if (Number.isFinite(sNum) && sNum > 0) {
          window.v239ActiveScene = sNum;
          if (window.v239SetMedicOpen) {
            renderV239SetMedicSVG(sNum);
          }
          if (window.v239OcioAcesOpen) {
            renderV239OcioAcesSVG(sNum);
          }
        }
      });

      // Escape key listener only (global hotkey dispatch lives in html_compiler.py)
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isV239HUDOpen()) {
          closeAllV239HUDs(true);
          e.stopPropagation();
          return;
        }
      });
    }

    window.initV239HUDs = initV239HUDs;
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initV239HUDs);
    } else {
      initV239HUDs();
    }
    """

    subs = {
        "__SET_MEDIC_JSON__": _escape_json_for_script(sm_state),
        "__OCIO_ACES_JSON__": _escape_json_for_script(oc_state),
        "__APP_VERSION__": _escape_json_for_script(__version__),
    }
    return re.sub(
        r"__(?:SET_MEDIC_JSON|OCIO_ACES_JSON|APP_VERSION)__",
        lambda m: subs[m.group(0)],
        js_template,
    )


def build_v239_hud_assets(bible_or_bundle: Any) -> Dict[str, str]:
    """Builds complete dictionary of CSS, HTML, JS, and launcher toolbar buttons for v239 HUDs."""
    sm_state = synthesize_v239_set_medic_state(bible_or_bundle)
    oc_state = synthesize_v239_ocio_aces_state(bible_or_bundle)

    btn_sm = (
        '<button type="button" class="btn-animatic" id="btn-set-medic-animatic" '
        'data-dept="prep" onclick="toggleV239SetMedicHUD()" '
        'aria-expanded="false" aria-controls="modal-set-medic-health" '
        'title="Set Medic, WBGT Thermal, 3-dB Noise Dosimetry &amp; EMS Trauma HUD (Alt+Shift+F3)">'
        "Set Medic [Alt+Shift+F3]</button>"
    )
    btn_oc = (
        '<button type="button" class="btn-animatic" id="btn-ocio-aces-animatic" '
        'data-dept="color" onclick="toggleV239OcioAcesHUD()" '
        'aria-expanded="false" aria-controls="modal-ocio-aces-pipeline" '
        'title="OpenColorIO v2.4 ACES 2.0 Pipeline, SSI/TLCI &amp; AP1 Gamut HUD (Alt+Shift+F4)">'
        "OCIO ACES 2.0 [Alt+Shift+F4]</button>"
    )

    css_content = build_v239_hud_css()
    html_content = build_v239_hud_html(sm_state, oc_state)
    js_content = build_v239_hud_js(sm_state, oc_state)

    return {
        "css": css_content,
        "html": html_content,
        "modals_html": html_content,
        "js": js_content,
        "scripts_html": js_content,
        "launcher_set_medic": btn_sm,
        "launcher_ocio_aces": btn_oc,
        "btn_set_medic": btn_sm,
        "btn_ocio_aces": btn_oc,
        "toolbar_buttons": btn_sm + "\n" + btn_oc,
    }


compile_v239_hud_styles = build_v239_hud_css
compile_v239_hud_markup = build_v239_hud_html
compile_v239_hud_html = build_v239_hud_html
compile_v239_hud_script = build_v239_hud_js
compile_v239_hud_bundle = build_v239_hud_assets
build_v239_hud_bundle = build_v239_hud_assets

__all__ = [
    "synthesize_v239_set_medic_state",
    "synthesize_v239_ocio_aces_state",
    "build_v239_hud_css",
    "build_v239_hud_html",
    "build_v239_hud_js",
    "build_v239_hud_assets",
    "build_v239_hud_bundle",
    "compile_v239_hud_styles",
    "compile_v239_hud_markup",
    "compile_v239_hud_html",
    "compile_v239_hud_script",
    "compile_v239_hud_bundle",
]
