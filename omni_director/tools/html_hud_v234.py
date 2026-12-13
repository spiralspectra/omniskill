"""Modular Dark-Room Cinema HUD Components for PM-FEAT-067 (Underwater Cinematography & Marine Logistics)
and PM-FEAT-068 (Meteorological Tracking & Atmospheric Magic-Hour Forecasting).
"""

from __future__ import annotations

import json
import math
import re
from html import escape as html_escape
from typing import Any, Dict, List, Optional

from omni_director.schemas import MasterProductionBible, __version__


def _sanitize_csv_cell(value: Any) -> str:
    """Neutralizes CSV formula injection (including leading whitespace/tabs/CR) without mutating benign text."""
    if value is None:
        return ""
    raw = str(value)
    stripped = raw.lstrip(" \t\r\n")
    if stripped.startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\r")):
        return "'" + raw
    return raw


def _finite_float(value: Any, default: float = 0.0) -> float:
    """Preserves exact 0.0 values while replacing None/NaN/Inf with finite default."""
    if value is None or isinstance(value, bool):
        return default
    try:
        f = float(value)
        return f if math.isfinite(f) else default
    except (ValueError, TypeError):
        return default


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
        "</": r"<\/",
        "<!--": r"<\!--",
        "-->": r"--\>",
        "\u2028": r"\u2028",
        "\u2029": r"\u2029",
    }
    return re.sub(r"</|<!--|-->|\u2028|\u2029", lambda m: subs[m.group(0)], serialized)


def synthesize_v234_underwater_marine_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes real Underwater Cinematography, Submersible Optics & Marine Dive Safety state from bible."""
    manifest = getattr(bible, "master_underwater_marine", None)
    if manifest is None and hasattr(bible, "underwater_marine"):
        manifest = getattr(bible, "underwater_marine", None)

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(getattr(manifest, "scene_specs", None) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "underwater_marine_spec", None) or getattr(sc, "underwater_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for sp in raw_specs:
            opt = getattr(sp, "optics", None)
            dive = getattr(sp, "dive_logistics", None)
            wb_obj = getattr(sp, "water_body_type", "splash_trough_wading")
            st_obj = getattr(sp, "clearance_status", "cleared")
            ht_obj = getattr(opt, "housing_type", "splash_bag_surface_housing") if opt is not None else "splash_bag_surface_housing"

            scenes_payload.append({
                "scene_index": int(getattr(sp, "scene_index", 1)),
                "water_body_type": getattr(wb_obj, "value", str(wb_obj)),
                "is_submerged": bool(getattr(sp, "is_submerged", False)),
                "housing_type": getattr(ht_obj, "value", str(ht_obj)),
                "housing_model": str(getattr(opt, "housing_model", "Splash Bag / Rain Spinner IP67") if opt is not None else "Splash Bag / Rain Spinner IP67"),
                "port_type": str(getattr(opt, "port_type", "splash_shield") if opt is not None else "splash_shield"),
                "water_refraction_index": round(_finite_float(getattr(opt, "water_refraction_index", 1.333) if opt is not None else 1.333, 1.333), 3),
                "attenuation_alpha_m_inv": round(_finite_float(getattr(opt, "attenuation_alpha_m_inv", 0.05) if opt is not None else 0.05, 0.05), 4),
                "light_transmission_pct": round(_finite_float(getattr(opt, "light_transmission_pct", 98.0) if opt is not None else 98.0, 98.0), 1),
                "red_channel_loss_pct": round(_finite_float(getattr(opt, "red_channel_loss_pct", 5.0) if opt is not None else 5.0, 5.0), 1),
                "red_compensation_stops": round(_finite_float(getattr(opt, "red_compensation_stops", 0.0) if opt is not None else 0.0, 0.0), 2),
                "target_depth_m": round(_finite_float(getattr(dive, "target_depth_m", 0.0) if dive is not None else 0.0, 0.0), 2),
                "housing_depth_rating_m": round(_finite_float(getattr(dive, "housing_depth_rating_m", 5.0) if dive is not None else 5.0, 5.0), 1),
                "hydrostatic_pressure_bar": round(_finite_float(getattr(dive, "hydrostatic_pressure_bar", 1.013) if dive is not None else 1.013, 1.013), 3),
                "water_density_kg_m3": round(_finite_float(getattr(dive, "water_density_kg_m3", 1000.0) if dive is not None else 1000.0, 1000.0), 1),
                "bottom_time_minutes": round(_finite_float(getattr(dive, "bottom_time_minutes", 0.0) if dive is not None else 0.0, 0.0), 1),
                "no_decompression_limit_min": round(_finite_float(getattr(dive, "no_decompression_limit_min", 120.0) if dive is not None else 120.0, 120.0), 1),
                "water_temp_c": round(_finite_float(getattr(dive, "water_temp_c", 22.0) if dive is not None else 22.0, 22.0), 1),
                "current_speed_knots": round(_finite_float(getattr(dive, "current_speed_knots", 0.0) if dive is not None else 0.0, 0.0), 2),
                "vessel_required": bool(getattr(dive, "vessel_required", False) if dive is not None else False),
                "support_vessels_count": int(getattr(dive, "support_vessels_count", 0) if dive is not None else 0),
                "safety_diver_ratio": round(_finite_float(getattr(dive, "safety_diver_ratio", 1.0) if dive is not None else 1.0, 1.0), 2),
                "dive_team_count": int(getattr(dive, "dive_team_count", 0) if dive is not None else 0),
                "clearance_status": getattr(st_obj, "value", str(st_obj)),
                "prompt_token": str(getattr(sp, "prompt_token", "")),
                "violations": [str(v) for v in list(getattr(sp, "violations", None) or [])],
            })
    else:
        scenes_payload.append({
            "scene_index": 1,
            "water_body_type": "splash_trough_wading",
            "is_submerged": False,
            "housing_type": "splash_bag_surface_housing",
            "housing_model": "Splash Bag / Rain Spinner IP67",
            "port_type": "splash_shield",
            "water_refraction_index": 1.333,
            "attenuation_alpha_m_inv": 0.05,
            "light_transmission_pct": 98.0,
            "red_channel_loss_pct": 5.0,
            "red_compensation_stops": 0.0,
            "target_depth_m": 0.0,
            "housing_depth_rating_m": 5.0,
            "hydrostatic_pressure_bar": 1.013,
            "water_density_kg_m3": 1000.0,
            "bottom_time_minutes": 0.0,
            "no_decompression_limit_min": 120.0,
            "water_temp_c": 22.0,
            "current_speed_knots": 0.0,
            "vessel_required": False,
            "support_vessels_count": 0,
            "safety_diver_ratio": 1.0,
            "dive_team_count": 0,
            "clearance_status": "cleared",
            "prompt_token": "",
            "violations": [],
        })

    st_m = getattr(manifest, "clearance_status", "cleared") if manifest is not None else "cleared"
    wb_m = getattr(manifest, "water_body_type", "splash_trough_wading") if manifest is not None else "splash_trough_wading"

    max_d = max([s["target_depth_m"] for s in scenes_payload] if scenes_payload else [0.0])
    max_p = max([s["hydrostatic_pressure_bar"] for s in scenes_payload] if scenes_payload else [1.013])
    min_lt = min([s["light_transmission_pct"] for s in scenes_payload] if scenes_payload else [98.0])
    max_rc = max([s["red_compensation_stops"] for s in scenes_payload] if scenes_payload else [0.0])
    tot_dive = sum([s["dive_team_count"] for s in scenes_payload])
    vess_req = any([s["vessel_required"] for s in scenes_payload])

    return {
        "underwater_marine_token": str(getattr(manifest, "underwater_marine_token", "UM-DEFAULT") if manifest is not None else "UM-DEFAULT"),
        "domain_archetype": str(getattr(manifest, "domain_archetype", getattr(bible, "domain_archetype", "general")) if manifest is not None else getattr(bible, "domain_archetype", "general")),
        "storytelling_mode": str(getattr(manifest, "storytelling_mode", getattr(bible, "storytelling_mode", "A")) if manifest is not None else getattr(bible, "storytelling_mode", "A")),
        "water_body_type": getattr(wb_m, "value", str(wb_m)),
        "max_depth_m": round(_finite_float(getattr(manifest, "max_depth_m", max_d) if manifest is not None else max_d, 0.0), 2),
        "housing_depth_rating_m": round(_finite_float(getattr(manifest, "housing_depth_rating_m", 5.0) if manifest is not None else 5.0, 5.0), 1),
        "max_hydrostatic_pressure_bar": round(_finite_float(getattr(manifest, "max_hydrostatic_pressure_bar", max_p) if manifest is not None else max_p, 1.013), 3),
        "water_attenuation_alpha": round(_finite_float(getattr(manifest, "water_attenuation_alpha", 0.05) if manifest is not None else 0.05, 0.05), 4),
        "min_light_transmission_pct": round(_finite_float(getattr(manifest, "min_light_transmission_pct", min_lt) if manifest is not None else min_lt, 98.0), 1),
        "red_compensation_stops": round(_finite_float(getattr(manifest, "red_compensation_stops", max_rc) if manifest is not None else max_rc, 0.0), 2),
        "dive_team_count": int(getattr(manifest, "dive_team_count", tot_dive) if manifest is not None else tot_dive),
        "vessel_required": bool(getattr(manifest, "vessel_required", vess_req) if manifest is not None else vess_req),
        "open_safety_holds": int(getattr(manifest, "open_safety_holds", 0) if manifest is not None else 0),
        "underwater_marine_cleared": bool(getattr(manifest, "underwater_marine_cleared", True) if manifest is not None else True),
        "clearance_status": getattr(st_m, "value", str(st_m)),
        "violations": [str(v) for v in list(getattr(manifest, "violations", None) or [])] if manifest is not None else [],
        "scenes": scenes_payload,
    }


def synthesize_v234_meteorological_forecast_state(bible: MasterProductionBible) -> Dict[str, Any]:
    """Synthesizes real Meteorological Tracking, Atmospheric Conditions & Magic-Hour Forecasting state."""
    manifest = getattr(bible, "master_meteorological_forecast", None)
    if manifest is None and hasattr(bible, "meteorological_forecast"):
        manifest = getattr(bible, "meteorological_forecast", None)

    scenes_payload: List[Dict[str, Any]] = []
    raw_specs = list(getattr(manifest, "scene_specs", None) or [])
    if not raw_specs and getattr(bible, "scenes", None):
        for sc in list(getattr(bible, "scenes", None) or []):
            sp = getattr(sc, "meteorological_spec", None) or getattr(sc, "weather_spec", None)
            if sp is not None:
                raw_specs.append(sp)

    if raw_specs:
        for sp in raw_specs:
            micro = getattr(sp, "microclimate", None)
            magic = getattr(sp, "magic_hour", None)
            cond_obj = getattr(sp, "condition", "led_volume_virtual_sun")
            act_obj = getattr(sp, "weather_action", "studio_locked")
            phase_obj = getattr(magic, "phase", "studio_controlled") if magic is not None else "studio_controlled"

            scenes_payload.append({
                "scene_index": int(getattr(sp, "scene_index", 1)),
                "is_exterior": bool(getattr(sp, "is_exterior", False)),
                "solar_simulation_type": str(getattr(sp, "solar_simulation_type", "LED_VOLUME_VIRTUAL_SUN")),
                "condition": getattr(cond_obj, "value", str(cond_obj)),
                "barometric_pressure_hpa": round(_finite_float(getattr(micro, "barometric_pressure_hpa", 1013.25) if micro is not None else 1013.25, 1013.25), 2),
                "pressure_trend_hpa_per_h": round(_finite_float(getattr(micro, "pressure_trend_hpa_per_h", 0.0) if micro is not None else 0.0, 0.0), 2),
                "ambient_temp_c": round(_finite_float(getattr(micro, "ambient_temp_c", 21.0) if micro is not None else 21.0, 21.0), 1),
                "relative_humidity_pct": round(_finite_float(getattr(micro, "relative_humidity_pct", 45.0) if micro is not None else 45.0, 45.0), 1),
                "dew_point_c": round(_finite_float(getattr(micro, "dew_point_c", 8.6) if micro is not None else 8.6, 8.6), 1),
                "condensation_risk": bool(getattr(micro, "condensation_risk", False) if micro is not None else False),
                "wind_speed_mps": round(_finite_float(getattr(micro, "wind_speed_mps", 0.0) if micro is not None else 0.0, 0.0), 2),
                "wind_gust_mps": round(_finite_float(getattr(micro, "wind_gust_mps", 0.0) if micro is not None else 0.0, 0.0), 2),
                "cloud_cover_octas": round(_finite_float(getattr(micro, "cloud_cover_octas", 0.0) if micro is not None else 0.0, 0.0), 1),
                "precipitation_prob_pct": round(_finite_float(getattr(micro, "precipitation_prob_pct", 0.0) if micro is not None else 0.0, 0.0), 1),
                "wet_down_tankers_count": int(getattr(micro, "wet_down_tankers_count", 0) if micro is not None else 0),
                "rain_towers_lpm": round(_finite_float(getattr(micro, "rain_towers_lpm", 0.0) if micro is not None else 0.0, 0.0), 1),
                "magic_hour_phase": getattr(phase_obj, "value", str(phase_obj)),
                "solar_elevation_deg": round(_finite_float(getattr(magic, "solar_elevation_deg", 14.0) if magic is not None else 14.0, 14.0), 2),
                "solar_azimuth_deg": round(_finite_float(getattr(magic, "solar_azimuth_deg", 240.0) if magic is not None else 240.0, 240.0), 1),
                "window_start_smpte": str(getattr(magic, "window_start_smpte", "01:00:00:00") if magic is not None else "01:00:00:00"),
                "window_duration_minutes": round(_finite_float(getattr(magic, "window_duration_minutes", 35.0) if magic is not None else 35.0, 35.0), 1),
                "effective_cct_kelvin": round(_finite_float(getattr(magic, "effective_cct_kelvin", 3200.0) if magic is not None else 3200.0, 3200.0), 0),
                "cct_drift_kelvin_per_sec": round(_finite_float(getattr(magic, "cct_drift_kelvin_per_sec", 0.0) if magic is not None else 0.0, 0.0), 2),
                "aerosol_optical_depth": round(_finite_float(getattr(magic, "aerosol_optical_depth", 0.12) if magic is not None else 0.12, 0.12), 3),
                "lux_attenuation_factor": round(_finite_float(getattr(magic, "lux_attenuation_factor", 0.95) if magic is not None else 0.95, 0.95), 3),
                "estimated_lux": round(_finite_float(getattr(magic, "estimated_lux", 12000.0) if magic is not None else 12000.0, 12000.0), 1),
                "weather_action": getattr(act_obj, "value", str(act_obj)),
                "cover_set_standby": bool(getattr(sp, "cover_set_standby", False)),
                "prompt_token": str(getattr(sp, "prompt_token", "")),
                "violations": [str(v) for v in list(getattr(sp, "violations", None) or [])],
            })
    else:
        scenes_payload.append({
            "scene_index": 1,
            "is_exterior": False,
            "solar_simulation_type": "LED_VOLUME_VIRTUAL_SUN",
            "condition": "led_volume_virtual_sun",
            "barometric_pressure_hpa": 1013.25,
            "pressure_trend_hpa_per_h": 0.0,
            "ambient_temp_c": 21.0,
            "relative_humidity_pct": 45.0,
            "dew_point_c": 8.6,
            "condensation_risk": False,
            "wind_speed_mps": 0.0,
            "wind_gust_mps": 0.0,
            "cloud_cover_octas": 0.0,
            "precipitation_prob_pct": 0.0,
            "wet_down_tankers_count": 0,
            "rain_towers_lpm": 0.0,
            "magic_hour_phase": "studio_controlled",
            "solar_elevation_deg": 14.0,
            "solar_azimuth_deg": 240.0,
            "window_start_smpte": "01:00:00:00",
            "window_duration_minutes": 35.0,
            "effective_cct_kelvin": 3200.0,
            "cct_drift_kelvin_per_sec": 0.0,
            "aerosol_optical_depth": 0.12,
            "lux_attenuation_factor": 0.95,
            "estimated_lux": 12000.0,
            "weather_action": "studio_locked",
            "cover_set_standby": False,
            "prompt_token": "",
            "violations": [],
        })

    cond_m = getattr(manifest, "primary_condition", "led_volume_virtual_sun") if manifest is not None else "led_volume_virtual_sun"
    act_m = getattr(manifest, "weather_action", "studio_locked") if manifest is not None else "studio_locked"

    max_gust = max([s["wind_gust_mps"] for s in scenes_payload] if scenes_payload else [0.0])
    avg_cct = sum([s["effective_cct_kelvin"] for s in scenes_payload]) / len(scenes_payload) if scenes_payload else 3200.0

    return {
        "meteorological_token": str(getattr(manifest, "meteorological_token", "MF-DEFAULT") if manifest is not None else "MF-DEFAULT"),
        "domain_archetype": str(getattr(manifest, "domain_archetype", getattr(bible, "domain_archetype", "general")) if manifest is not None else getattr(bible, "domain_archetype", "general")),
        "storytelling_mode": str(getattr(manifest, "storytelling_mode", getattr(bible, "storytelling_mode", "A")) if manifest is not None else getattr(bible, "storytelling_mode", "A")),
        "primary_condition": getattr(cond_m, "value", str(cond_m)),
        "solar_simulation_type": str(getattr(manifest, "solar_simulation_type", "LED_VOLUME_VIRTUAL_SUN") if manifest is not None else "LED_VOLUME_VIRTUAL_SUN"),
        "solar_elevation_deg": round(_finite_float(getattr(manifest, "solar_elevation_deg", 14.0) if manifest is not None else 14.0, 14.0), 2),
        "cloud_cover_pct": round(_finite_float(getattr(manifest, "cloud_cover_pct", 0.0) if manifest is not None else 0.0, 0.0), 1),
        "magic_hour_duration_min": round(_finite_float(getattr(manifest, "magic_hour_duration_min", 35.0) if manifest is not None else 35.0, 35.0), 1),
        "effective_cct_kelvin": round(_finite_float(getattr(manifest, "effective_cct_kelvin", avg_cct) if manifest is not None else avg_cct, 3200.0), 0),
        "max_wind_gust_mps": round(_finite_float(getattr(manifest, "max_wind_gust_mps", max_gust) if manifest is not None else max_gust, 0.0), 2),
        "weather_delay_risk_pct": round(_finite_float(getattr(manifest, "weather_delay_risk_pct", 0.0) if manifest is not None else 0.0, 0.0), 1),
        "lightning_strike_risk": bool(getattr(manifest, "lightning_strike_risk", False) if manifest is not None else False),
        "weather_go_no_go": str(getattr(manifest, "weather_go_no_go", "GO") if manifest is not None else "GO"),
        "meteorological_cleared": bool(getattr(manifest, "meteorological_cleared", True) if manifest is not None else True),
        "weather_action": getattr(act_m, "value", str(act_m)),
        "violations": [str(v) for v in list(getattr(manifest, "violations", None) or [])] if manifest is not None else [],
        "scenes": scenes_payload,
    }


def build_v234_hud_css() -> str:
    """Returns CSS styles for Underwater Marine HUD and Meteorological Forecast HUD."""
    return """
    /* V234 Underwater Marine & Meteorological Forecast HUD CSS */
    #modal-underwater-marine, #modal-meteorological-forecast {
      display: none; position: fixed; z-index: 10050; left: 0; top: 0; width: 100%; height: 100%;
      background-color: rgba(8, 10, 16, 0.88); backdrop-filter: blur(10px);
    }
    #modal-underwater-marine.open, #modal-meteorological-forecast.open {
      display: flex; align-items: center; justify-content: center;
    }
    .v234-dialog {
      background: #12151f; color: #f1f5f9; padding: 22px 24px; border-radius: 10px;
      border: 1px solid #2a3347; width: min(920px, 92vw); max-height: 88vh; overflow: auto;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65);
    }
    .v234-dialog:focus-visible, .v234-btn:focus-visible, .v234-scene-select:focus-visible {
      outline: 2px solid #38bdf8; outline-offset: 2px;
    }
    .v234-header {
      display: flex; justify-content: space-between; align-items: center; gap: 12px;
      border-bottom: 1px solid #243045; padding-bottom: 12px; margin-bottom: 14px;
    }
    .v234-title { margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.03em; }
    .v234-meta-row {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; font-size: 12px;
      font-family: var(--font-mono, monospace);
    }
    .v234-pill {
      padding: 4px 10px; border-radius: 999px; background: #1e293b; border: 1px solid #334155;
      color: #e2e8f0;
    }
    .v234-pill.ok { border-color: #10b981; color: #6ee7b7; }
    .v234-pill.warn { border-color: #ef4444; color: #fca5a5; }
    .v234-svg-wrap {
      background: #0b0e15; border: 1px solid #1f2937; border-radius: 8px; padding: 12px;
      margin-bottom: 14px; overflow-x: auto;
    }
    .v234-actions {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    }
    .v234-btn {
      background: #1e293b; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 6px 12px; font-size: 12px; cursor: pointer; font-family: var(--font-mono, monospace);
    }
    .v234-btn:hover { background: #334155; border-color: #38bdf8; }
    .v234-scene-select {
      background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 6px;
      padding: 5px 10px; font-size: 12px; font-family: var(--font-mono, monospace);
    }
    """


def build_v234_hud_html(
    bible_or_underwater: Any,
    meteo_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds HTML markup for Underwater Marine HUD and Meteorological Forecast HUD modals."""
    if isinstance(bible_or_underwater, dict) and meteo_state is not None:
        uw_state = bible_or_underwater
        met_state = meteo_state
    else:
        uw_state = synthesize_v234_underwater_marine_state(bible_or_underwater)
        met_state = synthesize_v234_meteorological_forecast_state(bible_or_underwater)

    # Underwater state interpolation
    uw_tok = html_escape(str(uw_state.get("underwater_marine_token", "")))
    uw_status = html_escape(str(uw_state.get("clearance_status", "cleared")))
    uw_cls = "ok" if uw_state.get("underwater_marine_cleared", True) else "warn"
    uw_depth = _finite_float(uw_state.get("max_depth_m", 0.0), 0.0)
    uw_rating = _finite_float(uw_state.get("housing_depth_rating_m", 5.0), 5.0)
    uw_press = _finite_float(uw_state.get("max_hydrostatic_pressure_bar", 1.013), 1.013)
    uw_trans = _finite_float(uw_state.get("min_light_transmission_pct", 98.0), 98.0)
    uw_alpha = _finite_float(uw_state.get("water_attenuation_alpha", 0.05), 0.05)
    uw_team = int(uw_state.get("dive_team_count", 0))

    # Meteorological state interpolation
    met_tok = html_escape(str(met_state.get("meteorological_token", "")))
    met_status = html_escape(str(met_state.get("weather_go_no_go", "GO")))
    met_cls = "ok" if met_state.get("meteorological_cleared", True) else "warn"
    met_cond = html_escape(str(met_state.get("primary_condition", "led_volume_virtual_sun")))
    met_elev = _finite_float(met_state.get("solar_elevation_deg", 14.0), 14.0)
    met_cct = _finite_float(met_state.get("effective_cct_kelvin", 3200.0), 3200.0)
    met_gust = _finite_float(met_state.get("max_wind_gust_mps", 0.0), 0.0)
    met_act = html_escape(str(met_state.get("weather_action", "studio_locked")))

    uw_opts = "".join(
        f'<option value="{int(sc.get("scene_index", i))}">Scene {int(sc.get("scene_index", i))} '
        f'({html_escape(str(sc.get("water_body_type", "")))})</option>'
        for i, sc in enumerate(uw_state.get("scenes", []) or [], start=1)
    )
    met_opts = "".join(
        f'<option value="{int(sc.get("scene_index", i))}">Scene {int(sc.get("scene_index", i))} '
        f'({html_escape(str(sc.get("condition", "")))})</option>'
        for i, sc in enumerate(met_state.get("scenes", []) or [], start=1)
    )

    return f"""
    <!-- Underwater Cinematography, Submersible Optics & Dive Safety HUD (PM-FEAT-067) -->
    <div id="modal-underwater-marine" role="dialog" aria-modal="true" aria-labelledby="v234-marine-title" aria-live="polite" tabindex="-1">
      <div class="v234-dialog" role="document" tabindex="0">
        <div class="v234-header">
          <h2 id="v234-marine-title" class="v234-title">Underwater Cinematography, Submersible Optics &amp; Dive Safety [Shift+F5]</h2>
          <button type="button" class="v234-btn" onclick="closeAllV234HUDs('', true)" aria-label="Close Underwater Marine HUD">Close</button>
        </div>
        <div class="v234-meta-row">
          <span class="v234-pill {uw_cls}">Status: {uw_status}</span>
          <span class="v234-pill">Token: {uw_tok}</span>
          <span class="v234-pill">Max Depth: {uw_depth:.2f} m</span>
          <span class="v234-pill">Rating: {uw_rating:.1f} m</span>
          <span class="v234-pill">Pressure: {uw_press:.3f} bar</span>
          <span class="v234-pill">Light Trans: {uw_trans:.1f}%</span>
          <span class="v234-pill">&alpha;: {uw_alpha:.4f} m&#8315;&sup1;</span>
          <span class="v234-pill">Dive Team: {uw_team}</span>
        </div>
        <div class="v234-svg-wrap">
          <svg id="underwater-depth-svg" viewBox="0 0 760 220" width="100%" height="220" role="img" aria-label="Underwater Depth Gauge, Light Attenuation and Dive Safety Profile"></svg>
        </div>
        <div class="v234-actions">
          <label for="v234-marine-scene-select">Scene:
            <select id="v234-marine-scene-select" class="v234-scene-select" onchange="renderV234UnderwaterMarineSVG(parseInt(this.value, 10))">{uw_opts}</select>
          </label>
          <div>
            <button type="button" class="v234-btn" onclick="window.downloadV234UnderwaterCSV()">Download Marine CSV</button>
            <button type="button" class="v234-btn" onclick="window.downloadV234UnderwaterJSON()">Download Manifest JSON</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Meteorological Tracking & Atmospheric Magic-Hour Forecasting HUD (PM-FEAT-068) -->
    <div id="modal-meteorological-forecast" role="dialog" aria-modal="true" aria-labelledby="v234-meteo-title" aria-live="polite" tabindex="-1">
      <div class="v234-dialog" role="document" tabindex="0">
        <div class="v234-header">
          <h2 id="v234-meteo-title" class="v234-title">Meteorological Tracking &amp; Atmospheric Magic-Hour Forecasting [Shift+F6]</h2>
          <button type="button" class="v234-btn" onclick="closeAllV234HUDs('', true)" aria-label="Close Meteorological Forecast HUD">Close</button>
        </div>
        <div class="v234-meta-row">
          <span class="v234-pill {met_cls}">Go/No-Go: {met_status}</span>
          <span class="v234-pill">Token: {met_tok}</span>
          <span class="v234-pill">Condition: {met_cond}</span>
          <span class="v234-pill">Solar Elev: {met_elev:.1f}&deg;</span>
          <span class="v234-pill">CCT: {met_cct:.0f} K</span>
          <span class="v234-pill">Gust: {met_gust:.1f} m/s</span>
          <span class="v234-pill">Action: {met_act}</span>
        </div>
        <div class="v234-svg-wrap">
          <svg id="solar-ephemeris-svg" viewBox="0 0 760 220" width="100%" height="220" role="img" aria-label="Solar Altitude Ephemeris Arc, Magic Hour Bands and Microclimate Forecast"></svg>
        </div>
        <div class="v234-actions">
          <label for="v234-meteo-scene-select">Scene:
            <select id="v234-meteo-scene-select" class="v234-scene-select" onchange="renderV234MeteorologicalSVG(parseInt(this.value, 10))">{met_opts}</select>
          </label>
          <div>
            <button type="button" class="v234-btn" onclick="window.downloadV234MeteorologicalCSV()">Download Forecast CSV</button>
            <button type="button" class="v234-btn" onclick="window.downloadV234MeteorologicalJSON()">Download Manifest JSON</button>
          </div>
        </div>
      </div>
    </div>
    """


def build_v234_hud_js(
    bible_or_underwater: Any,
    meteo_state: Optional[Dict[str, Any]] = None,
) -> str:
    """Builds JavaScript scripts and interactive canvas logic for Underwater Marine & Meteorological HUDs."""
    if isinstance(bible_or_underwater, dict) and meteo_state is not None:
        uw_state = bible_or_underwater
        met_state = meteo_state
    else:
        uw_state = synthesize_v234_underwater_marine_state(bible_or_underwater)
        met_state = synthesize_v234_meteorological_forecast_state(bible_or_underwater)

    js_template = r"""
    window.v234UnderwaterData = __UNDERWATER_MARINE_JSON__;
    window.v234MeteorologicalData = __METEOROLOGICAL_FORECAST_JSON__;
    window.v234AppVersion = __APP_VERSION__;

    window.v234UnderwaterOpen = false;
    window.v234MeteorologicalOpen = false;
    window.v234LastFocus = null;
    window._v234Initialized = false;
    window.v234ActiveScene = 1;

    function _v234Num(v, fb) {
      if (v === null || v === '' || v === undefined || typeof v === 'boolean') return fb;
      const n = Number(v);
      return Number.isFinite(n) ? n : fb;
    }

    function _v234Esc(val) {
      return String(val == null ? '' : val)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    function _v234IsInsideV234Modal(el) {
      if (!el || typeof el.closest !== 'function') return false;
      return Boolean(
        el.closest('#modal-underwater-marine') ||
        el.closest('#modal-meteorological-forecast') ||
        el.closest('[role="dialog"][aria-modal="true"]')
      );
    }

    function _v234CaptureOpenerFocus() {
      const active = document.activeElement;
      if (active && !_v234IsInsideV234Modal(active)) {
        window.v234LastFocus = active;
      }
    }

    function _v234RestoreOpenerFocus() {
      const target = window.v234LastFocus;
      window.v234LastFocus = null;
      if (target && typeof target.focus === 'function' && document.contains(target) && !_v234IsInsideV234Modal(target)) {
        try { target.focus(); } catch (_) {}
      }
    }

    function _v234Notify(msg) {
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

    function renderV234UnderwaterMarineSVG(sceneIdx) {
      const svg = document.getElementById('underwater-depth-svg');
      if (!svg) return;
      const scenes = (window.v234UnderwaterData && window.v234UnderwaterData.scenes) || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="110" fill="#94a3b8" font-size="13">No underwater marine scenes configured</text>';
        return;
      }

      const targetDepth = _v234Num(sc.target_depth_m, 0.0);
      const rating = _v234Num(sc.housing_depth_rating_m, 5.0);
      const pressure = _v234Num(sc.hydrostatic_pressure_bar, 1.013);
      const trans = _v234Num(sc.light_transmission_pct, 98.0);
      const redLoss = _v234Num(sc.red_channel_loss_pct, 5.0);
      const redComp = _v234Num(sc.red_compensation_stops, 0.0);
      const bottomTime = _v234Num(sc.bottom_time_minutes, 0.0);
      const ndl = _v234Num(sc.no_decompression_limit_min, 120.0);
      const alpha = _v234Num(sc.attenuation_alpha_m_inv, 0.05);

      const cleared = String(sc.clearance_status || '').toUpperCase() === 'CLEARED';
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Depth bar scale (max 40m or rating * 1.2)
      const maxScale = Math.max(rating * 1.25, targetDepth * 1.25, 10.0);
      const depthW = Math.min(220, Math.round((targetDepth / maxScale) * 220));
      const ratingW = Math.min(220, Math.round((rating / maxScale) * 220));

      // Beer-Lambert attenuation curve points: x in [280, 520], y in [45, 140]
      // I = 100 * exp(-alpha * z), plot from z=0 to z=maxScale
      let curvePts = '';
      for (let i = 0; i <= 10; i++) {
        const curZ = (i / 10) * maxScale;
        const curI = Math.exp(-alpha * curZ);
        const px = 280 + Math.round((i / 10) * 230);
        const py = 145 - Math.round(curI * 95);
        curvePts += (i === 0 ? 'M ' : ' L ') + px + ' ' + py;
      }

      // Pressure bar & NDL bar width
      const pressW = Math.min(180, Math.round((Math.min(pressure, 6.0) / 6.0) * 180));
      const ndlPct = ndl > 0 ? Math.min(100, Math.round((bottomTime / ndl) * 100)) : 0;
      const ndlW = Math.min(180, Math.round((ndlPct / 100) * 180));

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="220" fill="#0b0e15"/>' +
        '<text x="24" y="26" fill="#38bdf8" font-size="13" font-family="monospace">SCENE ' + _v234Esc(sc.scene_index) + ' | ' + _v234Esc(sc.water_body_type).toUpperCase() + ' | ' + (sc.is_submerged ? 'SUBMERGED' : 'SURFACE WADING') + '</text>' +
        '<rect x="610" y="10" width="126" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="673" y="26" text-anchor="middle" fill="' + badgeColor + '" font-size="11" font-family="monospace">' + _v234Esc(sc.clearance_status) + '</text>' +
        
        // Depth Gauge & Rating Ceiling
        '<text x="24" y="58" fill="#cbd5e1" font-size="11" font-family="monospace">Target Depth: ' + targetDepth.toFixed(2) + 'm / Rating: ' + rating.toFixed(1) + 'm</text>' +
        '<rect x="24" y="66" width="220" height="12" rx="3" fill="#1e293b"/>' +
        '<rect x="24" y="66" width="' + Math.max(4, depthW) + '" height="12" rx="3" fill="#38bdf8"/>' +
        '<line x1="' + (24 + ratingW) + '" y1="62" x2="' + (24 + ratingW) + '" y2="82" stroke="#ef4444" stroke-width="2" stroke-dasharray="2 2"/>' +
        '<text x="' + (28 + ratingW) + '" y="60" fill="#ef4444" font-size="9" font-family="monospace">CEILING</text>' +

        // Beer-Lambert Light Attenuation Curve
        '<text x="280" y="44" fill="#93c5fd" font-size="11" font-family="monospace">Beer-Lambert Light Decay I=I&#8320;e^-&alpha;z (&alpha;=' + alpha.toFixed(4) + ')</text>' +
        '<rect x="280" y="48" width="230" height="100" fill="#0f172a" rx="4" stroke="#1e293b"/>' +
        '<path d="' + curvePts + '" fill="none" stroke="#38bdf8" stroke-width="2"/>' +
        '<text x="286" y="62" fill="#60a5fa" font-size="9" font-family="monospace">100%</text>' +
        '<text x="286" y="142" fill="#60a5fa" font-size="9" font-family="monospace">0%</text>' +
        '<text x="496" y="142" fill="#64748b" font-size="9" font-family="monospace">' + maxScale.toFixed(0) + 'm</text>' +

        // Pressure & NDL Safety
        '<text x="540" y="58" fill="#cbd5e1" font-size="11" font-family="monospace">Pressure: ' + pressure.toFixed(3) + ' bar</text>' +
        '<rect x="540" y="66" width="180" height="10" rx="3" fill="#1e293b"/>' +
        '<rect x="540" y="66" width="' + Math.max(4, pressW) + '" height="10" rx="3" fill="#f59e0b"/>' +

        '<text x="540" y="100" fill="#cbd5e1" font-size="11" font-family="monospace">Bottom Time: ' + bottomTime.toFixed(0) + 'm / NDL: ' + ndl.toFixed(0) + 'm</text>' +
        '<rect x="540" y="108" width="180" height="10" rx="3" fill="#1e293b"/>' +
        '<rect x="540" y="108" width="' + Math.max(4, ndlW) + '" height="10" rx="3" fill="#10b981"/>' +

        // Optics & Red Compensation Footer
        '<text x="24" y="112" fill="#e2e8f0" font-size="11" font-family="monospace">Light Trans: ' + trans.toFixed(1) + '% | Red Loss: ' + redLoss.toFixed(1) + '%</text>' +
        '<text x="24" y="132" fill="#fca5a5" font-size="11" font-family="monospace">Red Comp: +' + redComp.toFixed(2) + ' stops (Refraction n=' + _v234Num(sc.water_refraction_index, 1.333).toFixed(3) + ')</text>' +
        '<line x1="24" y1="165" x2="736" y2="165" stroke="#1f2937" stroke-width="1"/>' +
        '<text x="24" y="188" fill="#cbd5e1" font-size="11" font-family="monospace">Housing: ' + _v234Esc(sc.housing_model) + ' (' + _v234Esc(sc.port_type) + ')</text>' +
        '<text x="24" y="206" fill="#94a3b8" font-size="11" font-family="monospace">Dive Team: ' + _v234Esc(sc.dive_team_count) + ' divers | Safety Ratio: ' + _v234Esc(sc.safety_diver_ratio) + ':1 | Support Vessel: ' + (sc.vessel_required ? 'REQUIRED' : 'STANDBY') + '</text>';
    }

    function renderV234MeteorologicalSVG(sceneIdx) {
      const svg = document.getElementById('solar-ephemeris-svg');
      if (!svg) return;
      const scenes = (window.v234MeteorologicalData && window.v234MeteorologicalData.scenes) || [];
      const sc = scenes.find((s) => s.scene_index === sceneIdx) || scenes[0];
      if (!sc) {
        svg.innerHTML = '<text x="20" y="110" fill="#94a3b8" font-size="13">No meteorological forecast scenes configured</text>';
        return;
      }

      const elev = _v234Num(sc.solar_elevation_deg, 14.0);
      const az = _v234Num(sc.solar_azimuth_deg, 240.0);
      const cct = _v234Num(sc.effective_cct_kelvin, 3200.0);
      const gust = _v234Num(sc.wind_gust_mps, 0.0);
      const octas = _v234Num(sc.cloud_cover_octas, 0.0);
      const isExt = Boolean(sc.is_exterior);

      const cleared = String(sc.weather_action || '').toUpperCase() !== 'EVACUATE_TO_COVER_SET' && (!sc.violations || sc.violations.length === 0);
      const badgeColor = cleared ? '#10b981' : '#ef4444';

      // Solar altitude trajectory arc: horizon at y=125, angle from -15 deg to +75 deg
      // Elevation mapped to x in [50, 310], y in [135, 45]
      const sunX = Math.round(50 + ((((az % 360) + 360) % 360) / 360) * 260);
      const elevClamped = Math.max(-15, Math.min(85, elev));
      const sunY = Math.round(125 - (elevClamped / 85) * 80);

      // Kelvin CCT Bar width (range 2000K to 9000K) on 160px gradient bar
      const cctPct = Math.max(0, Math.min(100, Math.round(((cct - 2000) / 7000) * 100)));
      const cctW = Math.min(160, Math.round((cctPct / 100) * 160));

      // Wind Gust Bar (0 to 20 m/s, threshold 12 m/s)
      const gustPct = Math.min(100, Math.round((gust / 20.0) * 100));
      const gustW = Math.min(180, Math.round((gustPct / 100) * 180));
      const gustWarn = gust >= 12.0;

      // Octas blocks: 8 small rects
      let octasHtml = '';
      for (let o = 0; o < 8; o++) {
        const fill = o < octas ? '#94a3b8' : '#1e293b';
        octasHtml += '<rect x="' + (540 + o * 22) + '" y="132" width="18" height="12" rx="2" fill="' + fill + '"/>';
      }

      svg.innerHTML =
        '<rect x="0" y="0" width="760" height="220" fill="#0b0e15"/>' +
        '<text x="24" y="26" fill="#38bdf8" font-size="13" font-family="monospace">SCENE ' + _v234Esc(sc.scene_index) + ' | ' + (isExt ? 'EXTERIOR LOCATION' : 'INTERIOR / STAGE') + ' | ' + _v234Esc(sc.condition).toUpperCase() + '</text>' +
        '<rect x="610" y="10" width="126" height="24" rx="12" fill="' + badgeColor + '" fill-opacity="0.2" stroke="' + badgeColor + '"/>' +
        '<text x="673" y="26" text-anchor="middle" fill="' + badgeColor + '" font-size="11" font-family="monospace">' + _v234Esc(sc.weather_action) + '</text>' +

        // Solar Arc Box
        '<text x="24" y="46" fill="#fbbf24" font-size="11" font-family="monospace">Solar Ephemeris: ' + elev.toFixed(1) + '&deg; elev | ' + az.toFixed(1) + '&deg; az (' + _v234Esc(sc.magic_hour_phase) + ')</text>' +
        '<rect x="24" y="52" width="310" height="96" fill="#0f172a" rx="4" stroke="#1e293b"/>' +
        // Blue Hour band (-6 to 0)
        '<rect x="25" y="125" width="308" height="15" fill="#38bdf8" fill-opacity="0.15"/>' +
        // Golden Hour band (0 to +6)
        '<rect x="25" y="108" width="308" height="17" fill="#f59e0b" fill-opacity="0.2"/>' +
        // Horizon line
        '<line x1="25" y1="125" x2="333" y2="125" stroke="#64748b" stroke-dasharray="3 3"/>' +
        '<text x="30" y="121" fill="#fde68a" font-size="9" font-family="monospace">GOLDEN HR</text>' +
        '<text x="30" y="136" fill="#7dd3fc" font-size="9" font-family="monospace">BLUE HR</text>' +
        // Sun icon
        '<circle cx="' + sunX + '" cy="' + sunY + '" r="8" fill="#f59e0b" stroke="#fef08a" stroke-width="2"/>' +
        '<line x1="' + sunX + '" y1="' + (sunY - 12) + '" x2="' + sunX + '" y2="' + (sunY + 12) + '" stroke="#fde047" stroke-width="1.5"/>' +
        '<line x1="' + (sunX - 12) + '" y1="' + sunY + '" x2="' + (sunX + 12) + '" y2="' + sunY + '" stroke="#fde047" stroke-width="1.5"/>' +

        // Kelvin CCT Gauge
        '<text x="360" y="58" fill="#cbd5e1" font-size="11" font-family="monospace">Effective CCT: ' + cct.toFixed(0) + ' K</text>' +
        '<defs>' +
          '<linearGradient id="v234-cct-grad" x1="0%" y1="0%" x2="100%" y2="0%">' +
            '<stop offset="0%" stop-color="#f97316"/>' +
            '<stop offset="35%" stop-color="#fbbf24"/>' +
            '<stop offset="65%" stop-color="#f8fafc"/>' +
            '<stop offset="100%" stop-color="#60a5fa"/>' +
          '</linearGradient>' +
        '</defs>' +
        '<rect x="360" y="66" width="160" height="12" rx="3" fill="url(#v234-cct-grad)"/>' +
        '<polygon points="' + (360 + cctW) + ',84 ' + (355 + cctW) + ',92 ' + (365 + cctW) + ',92" fill="#38bdf8"/>' +
        '<text x="360" y="104" fill="#94a3b8" font-size="9" font-family="monospace">2000K &bull; Sunset &bull; 5600K Day &bull; 9000K Blue</text>' +

        // Wind Gust Bar
        '<text x="540" y="58" fill="#cbd5e1" font-size="11" font-family="monospace">Wind Gust: ' + gust.toFixed(1) + ' m/s (max 12 m/s)</text>' +
        '<rect x="540" y="66" width="180" height="10" rx="3" fill="#1e293b"/>' +
        '<rect x="540" y="66" width="' + Math.max(4, gustW) + '" height="10" rx="3" fill="' + (gustWarn ? '#ef4444' : '#10b981') + '"/>' +
        '<line x1="648" y1="62" x2="648" y2="80" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="2 2"/>' +

        // Cloud Cover Octas
        '<text x="540" y="122" fill="#cbd5e1" font-size="11" font-family="monospace">Cloud Cover: ' + octas.toFixed(1) + ' / 8 Octas</text>' +
        octasHtml +

        // Microclimate Details Footer
        '<line x1="24" y1="165" x2="736" y2="165" stroke="#1f2937" stroke-width="1"/>' +
        '<text x="24" y="188" fill="#cbd5e1" font-size="11" font-family="monospace">Simulation: ' + _v234Esc(sc.solar_simulation_type) + ' | Window: ' + _v234Esc(sc.window_start_smpte) + ' (' + _v234Num(sc.window_duration_minutes, 35).toFixed(0) + ' min)</text>' +
        '<text x="24" y="206" fill="#94a3b8" font-size="11" font-family="monospace">Baro: ' + _v234Num(sc.barometric_pressure_hpa, 1013.25).toFixed(1) + ' hPa | Temp: ' + _v234Num(sc.ambient_temp_c, 21).toFixed(1) + '&deg;C | RH: ' + _v234Num(sc.relative_humidity_pct, 45).toFixed(0) + '% | Precip Prob: ' + _v234Num(sc.precipitation_prob_pct, 0).toFixed(0) + '%</text>';
    }

    function toggleV234UnderwaterMarineHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-underwater-marine');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v234UnderwaterOpen;
      if (willOpen && !window.v234UnderwaterOpen) {
        _v234CaptureOpenerFocus();
        closeAllV234HUDs('underwater', false);
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('modal-underwater-marine');
        window.v234UnderwaterOpen = true;
        modal.classList.add('open');
        const sel = document.getElementById('v234-marine-scene-select');
        renderV234UnderwaterMarineSVG(sel ? parseInt(sel.value, 10) : window.v234ActiveScene || 1);
        const dlg = modal.querySelector('.v234-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v234UnderwaterOpen) {
        window.v234UnderwaterOpen = false;
        modal.classList.remove('open');
        if (restoreFocus !== false && !isV234HudOpen()) {
          _v234RestoreOpenerFocus();
        }
      }
    }

    function toggleV234MeteorologicalForecastHUD(force, restoreFocus) {
      const modal = document.getElementById('modal-meteorological-forecast');
      if (!modal) return;
      const willOpen = force !== undefined ? Boolean(force) : !window.v234MeteorologicalOpen;
      if (willOpen && !window.v234MeteorologicalOpen) {
        _v234CaptureOpenerFocus();
        closeAllV234HUDs('meteorological', false);
        if (typeof closeSecondaryOpenHUDs === 'function') closeSecondaryOpenHUDs('modal-meteorological-forecast');
        window.v234MeteorologicalOpen = true;
        modal.classList.add('open');
        const sel = document.getElementById('v234-meteo-scene-select');
        renderV234MeteorologicalSVG(sel ? parseInt(sel.value, 10) : window.v234ActiveScene || 1);
        const dlg = modal.querySelector('.v234-dialog');
        if (dlg) dlg.focus();
      } else if (!willOpen && window.v234MeteorologicalOpen) {
        window.v234MeteorologicalOpen = false;
        modal.classList.remove('open');
        if (restoreFocus !== false && !isV234HudOpen()) {
          _v234RestoreOpenerFocus();
        }
      }
    }

    function isV234HudOpen() {
      return Boolean(window.v234UnderwaterOpen || window.v234MeteorologicalOpen);
    }

    function closeAllV234HUDs(except, restoreFocus) {
      const shouldRestore = restoreFocus !== false;
      if (except !== 'underwater' && except !== 'modal-underwater-marine' && window.v234UnderwaterOpen) toggleV234UnderwaterMarineHUD(false, false);
      if (except !== 'meteorological' && except !== 'modal-meteorological-forecast' && window.v234MeteorologicalOpen) toggleV234MeteorologicalForecastHUD(false, false);
      if (shouldRestore && !isV234HudOpen()) {
        _v234RestoreOpenerFocus();
      }
    }

    function sanitizeCsvV234(val) {
      const raw = String(val == null ? '' : val);
      const trimmed = raw.replace(/^[ \t\r\n]+/, '');
      const needsPrefix =
        (trimmed.length > 0 && (trimmed[0] === '=' || trimmed[0] === '+' || trimmed[0] === '-' || trimmed[0] === '@')) ||
        raw.startsWith('\t') ||
        raw.startsWith('\r');
      const safe = needsPrefix ? ("'" + raw) : raw;
      if (/[",\r\n]/.test(safe)) {
        return '"' + safe.replace(/"/g, '""') + '"';
      }
      return safe;
    }

    function _v234DownloadBlob(filename, content, mimeType) {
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

    window.toggleV234UnderwaterMarineHUD = toggleV234UnderwaterMarineHUD;
    window.openV234UnderwaterMarineHUD = function() { toggleV234UnderwaterMarineHUD(true); };
    window.closeV234UnderwaterMarineHUD = function() { toggleV234UnderwaterMarineHUD(false); };

    window.toggleV234MeteorologicalForecastHUD = toggleV234MeteorologicalForecastHUD;
    window.openV234MeteorologicalForecastHUD = function() { toggleV234MeteorologicalForecastHUD(true); };
    window.closeV234MeteorologicalForecastHUD = function() { toggleV234MeteorologicalForecastHUD(false); };

    window.isV234HudOpen = isV234HudOpen;
    window.closeAllV234HUDs = closeAllV234HUDs;
    window.renderV234UnderwaterMarineSVG = renderV234UnderwaterMarineSVG;
    window.renderV234MeteorologicalSVG = renderV234MeteorologicalSVG;

    window.downloadV234UnderwaterCSV = function() {
      const scenes = (window.v234UnderwaterData && window.v234UnderwaterData.scenes) || [];
      const header = ['Scene', 'WaterBody', 'Submerged', 'Housing', 'Depth(m)', 'Rating(m)', 'Pressure(bar)', 'Alpha', 'LightTrans(%)', 'RedLoss(%)', 'RedStops', 'BottomTime(m)', 'NDL(m)', 'DiveTeam', 'Status'];
      const rows = [header.map(sanitizeCsvV234).join(',')];
      scenes.forEach((s) => {
        rows.push([
          s.scene_index, s.water_body_type, s.is_submerged, s.housing_model,
          s.target_depth_m, s.housing_depth_rating_m, s.hydrostatic_pressure_bar,
          s.attenuation_alpha_m_inv, s.light_transmission_pct, s.red_channel_loss_pct,
          s.red_compensation_stops, s.bottom_time_minutes, s.no_decompression_limit_min,
          s.dive_team_count, s.clearance_status
        ].map(sanitizeCsvV234).join(','));
      });
      _v234DownloadBlob('underwater_marine_dive_logistics.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v234Notify('Exported underwater_marine_dive_logistics.csv');
    };

    window.downloadV234UnderwaterJSON = function() {
      _v234DownloadBlob('underwater_marine_manifest.json', JSON.stringify(window.v234UnderwaterData || {}, null, 2), 'application/json;charset=utf-8');
      _v234Notify('Exported underwater_marine_manifest.json');
    };

    window.downloadV234MeteorologicalCSV = function() {
      const scenes = (window.v234MeteorologicalData && window.v234MeteorologicalData.scenes) || [];
      const header = ['Scene', 'Condition', 'Exterior', 'SolarElev(deg)', 'Phase', 'CCT(K)', 'Pressure(hPa)', 'Temp(C)', 'Humidity(%)', 'WindGust(m/s)', 'CloudOctas', 'PrecipProb(%)', 'Action'];
      const rows = [header.map(sanitizeCsvV234).join(',')];
      scenes.forEach((s) => {
        rows.push([
          s.scene_index, s.condition, s.is_exterior, s.solar_elevation_deg,
          s.magic_hour_phase, s.effective_cct_kelvin, s.barometric_pressure_hpa,
          s.ambient_temp_c, s.relative_humidity_pct, s.wind_gust_mps,
          s.cloud_cover_octas, s.precipitation_prob_pct, s.weather_action
        ].map(sanitizeCsvV234).join(','));
      });
      _v234DownloadBlob('meteorological_magic_hour_forecast.csv', rows.join('\n'), 'text/csv;charset=utf-8');
      _v234Notify('Exported meteorological_magic_hour_forecast.csv');
    };

    window.downloadV234MeteorologicalJSON = function() {
      _v234DownloadBlob('meteorological_forecast_manifest.json', JSON.stringify(window.v234MeteorologicalData || {}, null, 2), 'application/json;charset=utf-8');
      _v234Notify('Exported meteorological_forecast_manifest.json');
    };

    function initV234HUDs() {
      if (window._v234Initialized) return;
      window._v234Initialized = true;

      renderV234UnderwaterMarineSVG(1);
      renderV234MeteorologicalSVG(1);

      // Centralized Registry: register modals with registerHudModal or fallback into __omniHudModals
      const modalEntries = [
        {
          id: 'modal-underwater-marine',
          open: () => toggleV234UnderwaterMarineHUD(true),
          close: () => toggleV234UnderwaterMarineHUD(false),
          isOpen: () => Boolean(window.v234UnderwaterOpen),
          toggleFn: toggleV234UnderwaterMarineHUD,
          closeFn: () => toggleV234UnderwaterMarineHUD(false),
          isOpenFn: () => Boolean(window.v234UnderwaterOpen)
        },
        {
          id: 'modal-meteorological-forecast',
          open: () => toggleV234MeteorologicalForecastHUD(true),
          close: () => toggleV234MeteorologicalForecastHUD(false),
          isOpen: () => Boolean(window.v234MeteorologicalOpen),
          toggleFn: toggleV234MeteorologicalForecastHUD,
          closeFn: () => toggleV234MeteorologicalForecastHUD(false),
          isOpenFn: () => Boolean(window.v234MeteorologicalOpen)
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

      // Centralized Registry: register commands passing all of { id, name, label, hotkey, fn, action }
      if (typeof window.registerHudCommand === 'function') {
        window.registerHudCommand({
          id: 'underwatermarine',
          name: 'Underwater Cinematography & Marine Logistics',
          label: 'Underwater Cinematography & Marine Logistics',
          shortcut: 'Shift+F5',
          hotkey: 'Shift+F5',
          category: 'Safety & Marine',
          dept: 'Safety',
          fn: toggleV234UnderwaterMarineHUD,
          action: () => toggleV234UnderwaterMarineHUD()
        });
        window.registerHudCommand({
          id: 'meteorologicalforecast',
          name: 'Meteorological Tracking & Atmospheric Magic-Hour Forecasting',
          label: 'Meteorological Tracking & Atmospheric Magic-Hour Forecasting',
          shortcut: 'Shift+F6',
          hotkey: 'Shift+F6',
          category: 'Lighting & Environment',
          dept: 'Lighting',
          fn: toggleV234MeteorologicalForecastHUD,
          action: () => toggleV234MeteorologicalForecastHUD()
        });
      }

      // Hotkey registration
      if (typeof window.registerHudHotkey === 'function') {
        window.registerHudHotkey({
          key: 'F5',
          shiftKey: true,
          label: 'Underwater Cinematography & Marine Logistics HUD',
          fn: 'toggleV234UnderwaterMarineHUD'
        });
        window.registerHudHotkey({
          key: 'F6',
          shiftKey: true,
          label: 'Meteorological Tracking & Magic-Hour HUD',
          fn: 'toggleV234MeteorologicalForecastHUD'
        });
      }

      // Playhead sync hook: sync active scene highlight with current animatic scene
      window.__omniPlayheadListeners = window.__omniPlayheadListeners || [];
      window.__omniPlayheadListeners.push((evt) => {
        const sIdx = Number(evt && typeof evt === 'object' ? (evt.sceneIndex != null ? evt.sceneIndex : evt.scene) : evt);
        if (Number.isFinite(sIdx) && sIdx > 0) {
          window.v234ActiveScene = sIdx;
          if (window.v234UnderwaterOpen) {
            const sel = document.getElementById('v234-marine-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV234UnderwaterMarineSVG(sIdx);
          }
          if (window.v234MeteorologicalOpen) {
            const sel = document.getElementById('v234-meteo-scene-select');
            if (sel && Number(sel.value) !== sIdx && sel.querySelector('option[value="' + sIdx + '"]')) {
              sel.value = String(sIdx);
            }
            renderV234MeteorologicalSVG(sIdx);
          }
        }
      });

      // Keyboard listener for Escape (centralized Shift+F5 / Shift+F6 dispatch lives in html_compiler.py)
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && isV234HudOpen()) {
          closeAllV234HUDs('', true);
          e.stopPropagation();
          return;
        }
      });
    }

    window.initV234HUDs = initV234HUDs;
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initV234HUDs);
    } else {
      initV234HUDs();
    }
    """

    subs = {
        "__UNDERWATER_MARINE_JSON__": _escape_json_for_script(uw_state),
        "__METEOROLOGICAL_FORECAST_JSON__": _escape_json_for_script(met_state),
        "__APP_VERSION__": _escape_json_for_script(__version__),
    }
    return re.sub(
        r"__(?:UNDERWATER_MARINE_JSON|METEOROLOGICAL_FORECAST_JSON|APP_VERSION)__",
        lambda m: subs[m.group(0)],
        js_template,
    )


def build_v234_hud_assets(bible: MasterProductionBible) -> Dict[str, str]:
    """Builds complete dictionary of CSS, HTML, JS, and launcher toolbar buttons for HUDs."""
    uw_state = synthesize_v234_underwater_marine_state(bible)
    met_state = synthesize_v234_meteorological_forecast_state(bible)

    btn_uw = (
        '<button type="button" class="btn-animatic" id="btn-underwater-marine-animatic" '
        'data-dept="safety" onclick="toggleV234UnderwaterMarineHUD()" '
        'title="Underwater Cinematography &amp; Marine Logistics (Shift+F5)">'
        "Marine [Shift+F5]</button>"
    )
    btn_met = (
        '<button type="button" class="btn-animatic" id="btn-meteorological-animatic" '
        'data-dept="lighting" onclick="toggleV234MeteorologicalForecastHUD()" '
        'title="Meteorological Tracking &amp; Magic-Hour Forecasting (Shift+F6)">'
        "Meteo [Shift+F6]</button>"
    )

    css_content = build_v234_hud_css()
    html_content = build_v234_hud_html(uw_state, met_state)
    js_content = build_v234_hud_js(uw_state, met_state)

    return {
        "css": css_content,
        "html": html_content,
        "modals_html": html_content,
        "js": js_content,
        "scripts_html": js_content,
        "launcher_underwater_marine": btn_uw,
        "launcher_meteorological": btn_met,
        "toolbar_buttons": btn_uw + "\n" + btn_met,
    }


__all__ = [
    "synthesize_v234_underwater_marine_state",
    "synthesize_v234_meteorological_forecast_state",
    "build_v234_hud_css",
    "build_v234_hud_html",
    "build_v234_hud_js",
    "build_v234_hud_assets",
]
